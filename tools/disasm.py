#!/usr/bin/env python3
"""Generate the ca65 sources of the Battle Field disassembly.

    python3 tools/disasm.py [--rom baserom.nes] [--cdl coverage/merged.cdl.gz]

Inputs
  baserom.nes                  the original ROM (not in the repository)
  coverage/merged.cdl.gz       code/data log recorded by the patched emulator
  data/annotations.toml        names, comments, data-table types, hints

Outputs
  src/bank_XX.s                one file per code bank (3A-3F)
  src/labels.inc               RAM / register symbols (from annotations)
  data/analysis.json           byte classification used by tools/progress.py

The code banks are disassembled by recursive descent, seeded with every
instruction the emulator saw execute (CDL) plus the vectors and annotated entry
points.  Code that is reachable by static flow but never executed is marked
"static" in the output: it is the first place to look for unused code.
"""
import argparse, gzip, json, os, sys, tomllib
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# ---------------------------------------------------------------- 6502 table
MODES = {  # size, ca65 format
    'imp': (1, ''), 'acc': (1, 'a'), 'imm': (2, '#{}'), 'zp': (2, '{}'),
    'zpx': (2, '{},x'), 'zpy': (2, '{},y'), 'abs': (3, '{}'), 'abx': (3, '{},x'),
    'aby': (3, '{},y'), 'ind': (3, '({})'), 'izx': (2, '({},x)'), 'izy': (2, '({}),y'),
    'rel': (2, '{}'),
}
_T = """
00 brk imp|01 ora izx|05 ora zp|06 asl zp|08 php imp|09 ora imm|0A asl acc|0D ora abs|0E asl abs
10 bpl rel|11 ora izy|15 ora zpx|16 asl zpx|18 clc imp|19 ora aby|1D ora abx|1E asl abx
20 jsr abs|21 and izx|24 bit zp|25 and zp|26 rol zp|28 plp imp|29 and imm|2A rol acc|2C bit abs|2D and abs|2E rol abs
30 bmi rel|31 and izy|35 and zpx|36 rol zpx|38 sec imp|39 and aby|3D and abx|3E rol abx
40 rti imp|41 eor izx|45 eor zp|46 lsr zp|48 pha imp|49 eor imm|4A lsr acc|4C jmp abs|4D eor abs|4E lsr abs
50 bvc rel|51 eor izy|55 eor zpx|56 lsr zpx|58 cli imp|59 eor aby|5D eor abx|5E lsr abx
60 rts imp|61 adc izx|65 adc zp|66 ror zp|68 pla imp|69 adc imm|6A ror acc|6C jmp ind|6D adc abs|6E ror abs
70 bvs rel|71 adc izy|75 adc zpx|76 ror zpx|78 sei imp|79 adc aby|7D adc abx|7E ror abx
81 sta izx|84 sty zp|85 sta zp|86 stx zp|88 dey imp|8A txa imp|8C sty abs|8D sta abs|8E stx abs
90 bcc rel|91 sta izy|94 sty zpx|95 sta zpx|96 stx zpy|98 tya imp|99 sta aby|9A txs imp|9D sta abx
A0 ldy imm|A1 lda izx|A2 ldx imm|A4 ldy zp|A5 lda zp|A6 ldx zp|A8 tay imp|A9 lda imm|AA tax imp|AC ldy abs|AD lda abs|AE ldx abs
B0 bcs rel|B1 lda izy|B4 ldy zpx|B5 lda zpx|B6 ldx zpy|B8 clv imp|B9 lda aby|BA tsx imp|BC ldy abx|BD lda abx|BE ldx aby
C0 cpy imm|C1 cmp izx|C4 cpy zp|C5 cmp zp|C6 dec zp|C8 iny imp|C9 cmp imm|CA dex imp|CC cpy abs|CD cmp abs|CE dec abs
D0 bne rel|D1 cmp izy|D5 cmp zpx|D6 dec zpx|D8 cld imp|D9 cmp aby|DD cmp abx|DE dec abx
E0 cpx imm|E1 sbc izx|E4 cpx zp|E5 sbc zp|E6 inc zp|E8 inx imp|E9 sbc imm|EA nop imp|EC cpx abs|ED sbc abs|EE inc abs
F0 beq rel|F1 sbc izy|F5 sbc zpx|F6 inc zpx|F8 sed imp|F9 sbc aby|FD sbc abx|FE inc abx
"""
OPS = {}
for item in _T.replace('\n', '|').split('|'):
    if item.strip():
        h, m, mode = item.split()
        OPS[int(h, 16)] = (m, mode)

STOP = {'rts', 'rti', 'jmp', 'brk'}

# ---------------------------------------------------------------- ROM layout
BANK_SIZE = 0x2000
CODE_BANKS = {0x3A: 0x8000, 0x3B: 0x6000, 0x3C: 0x8000, 0x3D: 0xA000, 0x3E: 0xC000, 0x3F: 0xE000}
FIXED = {0x6000: 0x3B, 0xA000: 0x3D, 0xC000: 0x3E, 0xE000: 0x3F}   # windows that never change in game code
SWITCH_8000 = (0x3A, 0x3C)

F_OP, F_DATA, F_PPU, F_DMA, F_SND, F_OAM = 1, 2, 4, 8, 0x10, 0x20


def parse_addr(s):
    """'3F:FDA3' -> (bank, cpu)."""
    b, a = s.split(':')
    return int(b, 16), int(a, 16)


class Disasm:
    def __init__(self, rom, cdl, ann):
        self.rom = rom
        n = len(rom)
        self.cdl = cdl[:n] if cdl else bytes(n)
        self.win = cdl[n:2 * n] if cdl else bytes(n)
        self.ann = ann
        self.kind = {}          # rom offset -> 'code' | 'operand' | 'data'
        self.istart = {}        # rom offset -> (mnemonic, mode, size, executed:boolean)
        self.labels = {}        # rom offset -> name
        self.refs = defaultdict(set)   # rom offset -> set(rom offsets of referencing instr)
        self.label_kind = {}    # rom offset -> 'sub' | 'loc' | 'dat'
        self.comments = defaultdict(list)
        self.block_comments = defaultdict(list)
        self.ranges = []        # annotated data ranges: (start, end, type, opts)
        self.code_ranges = set()  # offsets forced to be treated as code
        self.noreturn = set()
        self.conflicts = []
        self.static_code = set()
        self.bank_hint = {}     # rom offset of instruction -> bank for $8000 operand
        self.ram = {}
        self.consts = {}
        self.load_annotations()

    # ---------------------------------------------------------- addressing
    @staticmethod
    def off(bank, cpu):
        return bank * BANK_SIZE + (cpu & (BANK_SIZE - 1))

    @staticmethod
    def bank_of(off):
        return off // BANK_SIZE

    def cpu_of(self, off):
        return CODE_BANKS[self.bank_of(off)] | (off & (BANK_SIZE - 1))

    def resolve(self, from_off, target):
        """CPU address seen from code at from_off -> rom offset (or None)."""
        if target < 0x6000:
            return None
        w = target & 0xE000
        if w in FIXED:
            return self.off(FIXED[w], target)
        if w == 0x8000:
            b = self.bank_hint.get(from_off)
            if b is None:
                fb = self.bank_of(from_off)
                if fb in SWITCH_8000:
                    b = fb
                else:
                    b = self.recent_4107(from_off)
                if b is None and fb not in SWITCH_8000:
                    # pick the $8000 bank where the CDL saw the target used
                    cands = [x for x in SWITCH_8000 if self.cdl[self.off(x, target)] & F_OP]
                    if len(cands) != 1:
                        cands = [x for x in SWITCH_8000 if self.cdl[self.off(x, target)]]
                    # bank $3C is the one paged in during the game; $3A only at power-on
                    b = cands[0] if len(cands) == 1 else 0x3C
            return None if b is None else self.off(b, target)
        return None

    def dummy_read(self, i):
        """True if a data flag on byte i is explained by a 6502 dummy read:
        the byte after an executed one-byte instruction (rts, rti, implied ops,
        which read the next byte), or the byte just before an executed opcode
        (rts dummy-reads the pulled address, entry-1)."""
        c = self.cdl
        if c[i] & (F_DMA | F_OAM | F_PPU | F_SND):
            return False
        prev = c[i - 1] if i > 0 else 0
        nxt = c[i + 1] if i + 1 < len(c) else 0
        if prev & F_OP and self.rom[i - 1] in OPS and MODES[OPS[self.rom[i - 1]][1]][0] == 1:
            return True
        if nxt & F_OP and not (prev & F_DATA and not prev & F_OP):
            return True
        return False

    def recent_4107(self, from_off):
        """Bank last stored to $4107 by `lda #n / sta $4107` shortly before from_off."""
        lo = max(from_off - 48, self.bank_of(from_off) * BANK_SIZE)
        for p in range(from_off - 5, lo - 1, -1):
            if self.rom[p] == 0xA9 and self.rom[p + 2:p + 5] == b'\x8D\x07\x41':
                return self.rom[p + 1] if self.rom[p + 1] in SWITCH_8000 else None
        return None

    # ---------------------------------------------------------- annotations
    def load_annotations(self):
        a = self.ann
        for k, v in a.get('ram', {}).items():
            self.ram[int(k, 16)] = v if isinstance(v, dict) else {'name': v}
        for k, v in a.get('const', {}).items():
            self.consts[k] = v
        for item in a.get('label', []):
            b, c = parse_addr(item['addr'])
            o = self.off(b, c)
            if 'name' in item:
                self.labels[o] = item['name']
            if item.get('noreturn'):
                self.noreturn.add(o)
            if 'comment' in item:
                self.block_comments[o].append(item['comment'])
            if 'type' in item:
                self.label_kind[o] = item['type']
        for item in a.get('comment', []):
            b, c = parse_addr(item['addr'])
            self.comments[self.off(b, c)].append(item['text'])
        for item in a.get('range', []):
            b, c = parse_addr(item['start'])
            s = self.off(b, c)
            e = self.off(b, int(item['end'], 16)) + 1
            self.ranges.append((s, e, item.get('type', 'byte'), item))
        # code ranges: bytes the CDL marks as read (e.g. by a stray data pointer)
        # that are nevertheless code; static tracing ignores their data flags
        for item in a.get('coderange', []):
            b, c = parse_addr(item['start'])
            self.code_ranges.update(range(self.off(b, c), self.off(b, int(item['end'], 16)) + 1))
        for item in a.get('bankhint', []):
            b, c = parse_addr(item['addr'])
            self.bank_hint[self.off(b, c)] = int(item['bank'], 16)

    def code_seeds(self):
        seeds = []
        for b in CODE_BANKS:
            base = b * BANK_SIZE
            for i in range(BANK_SIZE):
                if self.cdl[base + i] & F_OP:
                    seeds.append((base + i, True))
        # vectors
        vb = 0x3F * BANK_SIZE + 0x1FFA
        for i in range(3):
            v = self.rom[vb + 2 * i] | self.rom[vb + 2 * i + 1] << 8
            o = self.resolve(vb, v)
            if o is not None:
                seeds.append((o, False))
        self.forced = set()
        for item in self.ann.get('label', []):
            if item.get('type') in ('sub', 'loc', 'code'):
                b, c = parse_addr(item['addr'])
                seeds.append((self.off(b, c), False))
                self.forced.add(self.off(b, c))
        for item in self.ann.get('jumptable', []):
            b, c = parse_addr(item['addr'])
            s = self.off(b, c)
            for k in range(item['count']):
                lo = self.rom[s + 2 * k] if item.get('split') is None else self.rom[s + k]
                hi = self.rom[s + 2 * k + 1] if item.get('split') is None else self.rom[s + item['split'] + k]
                t = (lo | hi << 8) + item.get('add', 0)
                o = self.resolve(s, t)
                if o is not None:
                    seeds.append((o, False))
        for s, e, t, it in self.ranges:
            if t in ('ptr', 'rtsptr') and it.get('code', t == 'rtsptr'):
                for k in range(s, e, 2):
                    v = (self.rom[k] | self.rom[k + 1] << 8) + (1 if t == 'rtsptr' else 0)
                    o = self.resolve(s, v)
                    if o is not None and v != (1 if t == 'rtsptr' else 0):
                        seeds.append((o, False))
                        self.refs[o].add(s)
                        self.label_kind.setdefault(o, 'sub' if t == 'rtsptr' else 'loc')
        return seeds

    def range_start(self, o):
        """Start of the annotated range strictly containing o (not at its start)."""
        for s, e, t, _ in self.ranges:
            if s < o < e:
                return s
        return None

    def in_annotated_data(self, o):
        for s, e, t, _ in self.ranges:
            if s <= o < e:
                return True
        return False

    # ---------------------------------------------------------- tracing
    def trace(self):
        work = self.code_seeds()
        while work:
            o, executed = work.pop()
            # an annotated entry point overrides a data flag on its first byte (the 6502
            # dummy-reads the byte after rts/rti/jmp, which the CDL logs as data)
            fallthrough = o in self.forced
            while True:
                if o in self.istart or self.bank_of(o) not in CODE_BANKS:
                    break
                op = self.rom[o]
                if op not in OPS:
                    if self.cdl[o] & F_OP:
                        self.conflicts.append((o, 'executed unofficial opcode %02X' % op))
                    break
                m, mode = OPS[op]
                size = MODES[mode][0]
                if (o + size - 1) // BANK_SIZE != o // BANK_SIZE:
                    break
                ex = bool(self.cdl[o] & F_OP)
                if not ex:
                    # static flow must not run into data the CPU read, or annotated data
                    # (the 6502 does a dummy read of the byte after a branch or an implied
                    # instruction, so a data flag on the first fallthrough byte means nothing)
                    bad = any((self.cdl[o + k] & (F_DATA | F_DMA | F_OAM)) and not (self.cdl[o + k] & F_OP)
                              and not self.dummy_read(o + k) and (o + k) not in self.code_ranges
                              for k in range(1 if fallthrough else 0, size)) or self.in_annotated_data(o)
                    if bad:
                        break
                    if any(self.kind.get(o + k) for k in range(size)):
                        break
                self.istart[o] = (m, mode, size, ex)
                if not ex:
                    self.static_code.add(o)
                self.kind[o] = 'code'
                for k in range(1, size):
                    self.kind.setdefault(o + k, 'operand')
                val = None
                if size == 2:
                    val = self.rom[o + 1]
                elif size == 3:
                    val = self.rom[o + 1] | self.rom[o + 2] << 8
                if mode == 'rel':
                    t = (self.cpu_of(o) + 2 + (val - 256 if val >= 128 else val)) & 0xFFFF
                    to = self.resolve(o, t)
                    if to is not None:
                        self.refs[to].add(o)
                        self.label_kind.setdefault(to, 'loc')
                        work.append((to, False))
                elif m in ('jsr', 'jmp') and mode == 'abs':
                    to = self.resolve(o, val)
                    if to is not None:
                        self.refs[to].add(o)
                        self.label_kind.setdefault(to, 'sub' if m == 'jsr' else 'loc')
                        work.append((to, False))
                        if m == 'jsr' and to in self.noreturn:
                            break
                if m in STOP:
                    break
                o += size
                fallthrough = True

    def find_data_refs(self):
        for o, (m, mode, size, ex) in self.istart.items():
            if mode in ('abs', 'abx', 'aby', 'ind') and not (m in ('jsr', 'jmp') and mode == 'abs'):
                val = self.rom[o + 1] | self.rom[o + 2] << 8
                to = self.resolve(o, val)
                if to is not None and self.bank_of(to) in CODE_BANKS:
                    self.refs[to].add(o)
                    if self.kind.get(to) == 'code':
                        self.label_kind.setdefault(to, 'loc')
                    else:
                        self.label_kind.setdefault(to, 'dat')

    # ---------------------------------------------------------- naming
    def name(self, o):
        if o in self.labels:
            return self.labels[o]
        b = self.bank_of(o)
        c = self.cpu_of(o)
        k = self.label_kind.get(o, 'dat')
        pre = {'sub': 'sub', 'loc': 'loc', 'dat': 'dat', 'code': 'loc'}.get(k, k)
        if b in SWITCH_8000:
            return '%s_%02X_%04X' % (pre, b, c)
        return '%s_%04X' % (pre, c)

    def operand_text(self, o, m, mode, val, size):
        fmt = MODES[mode][1]
        if mode in ('imp',):
            return ''
        if mode == 'acc':
            return 'a'
        if mode == 'imm':
            return fmt.format('$%02X' % val)
        if mode == 'rel':
            t = (self.cpu_of(o) + 2 + (val - 256 if val >= 128 else val)) & 0xFFFF
            to = self.resolve(o, t)
            if to is not None and to in self.labelled:
                if self.bank_of(to) != self.bank_of(o):
                    # branch into the next/previous bank: ca65 cannot relate two segments
                    d = (val - 256 if val >= 128 else val) + 2
                    return '*%+d  ; -> %s' % (d, self.name(to))
                return self.name(to)
            return '$%04X' % t
        # memory operand
        txt = None
        to = self.resolve(o, val) if val >= 0x6000 else None
        if to is not None and to in self.labelled:
            txt = self.name(to)
        elif to is not None and self.range_start(to) is not None:
            rs = self.range_start(to)
            txt = '%s+%d' % (self.name(rs), to - rs)
        elif to is not None:
            # inside an instruction or a data label: label+n
            base = to
            while base not in self.labelled and base > to - 3 and self.bank_of(base) == self.bank_of(to):
                base -= 1
            if base in self.labelled:
                txt = '%s+%d' % (self.name(base), to - base)
        if txt is None:
            txt = self.sym(val, size == 2)
        if size == 3 and val < 0x100 and mode != 'ind':
            txt = 'a:' + txt
        return fmt.format(txt)

    def sym(self, val, zp):
        if val in self.ram:
            return self.ram[val]['name']
        if val in HWREG:
            return HWREG[val]
        # name+offset for multi-byte RAM variables (tables, buffers)
        if not hasattr(self, '_ram_inside'):
            self._ram_inside = {}
            for a, r in sorted(self.ram.items()):
                for d in range(1, r.get('size', 1)):
                    self._ram_inside.setdefault(a + d, (r['name'], d))
        if val in self._ram_inside:
            return '%s+%d' % self._ram_inside[val]
        return ('$%02X' % val) if zp else ('$%04X' % val)

    # ---------------------------------------------------------- output
    def write_bank(self, b, path):
        base = b * BANK_SIZE
        org = CODE_BANKS[b]
        out = []
        out.append('; ' + '-' * 76)
        out.append('; Bank $%02X  (ROM $%05X-$%05X, mapped at CPU $%04X-$%04X)' % (
            b, base, base + BANK_SIZE - 1, org, org + BANK_SIZE - 1))
        for line in BANK_NOTES.get(b, []):
            out.append('; ' + line)
        out.append('; Generated by tools/disasm.py from data/annotations.toml; see docs/contributing.md')
        out.append('; ' + '-' * 76)
        out.append('')
        out.append('.segment "BANK_%02X"' % b)
        out.append('')
        i = base
        end = base + BANK_SIZE
        pending = []

        def flush():
            if pending:
                for k in range(0, len(pending), 16):
                    out.append('    .byte ' + ','.join('$%02X' % x for x in pending[k:k + 16]))
                pending.clear()

        rng = {}
        for s, e, t, it in self.ranges:
            if self.bank_of(s) == b:
                rng[s] = (e, t, it)
        while i < end:
            if i in rng:
                flush()
                e, t, it = rng[i]
                self.emit_label(out, i)
                out.extend(self.emit_range(i, e, t, it))
                i = e
                continue
            if i in self.labelled or i in self.block_comments:
                flush()
                self.emit_label(out, i)
            if i in self.istart:
                flush()
                m, mode, size, ex = self.istart[i]
                # an instruction overlapped by a label/another instruction is emitted as bytes
                inner = [i + k for k in range(1, size) if (i + k) in self.labelled or (i + k) in self.istart]
                if inner:
                    out.append('    .byte $%02X%s; overlapping: %s %s' % (self.rom[i], ' ' * 21, m, 'executed' if ex else 'static'))
                    i += 1
                    continue
                val = None
                if size == 2:
                    val = self.rom[i + 1]
                elif size == 3:
                    val = self.rom[i + 1] | self.rom[i + 2] << 8
                txt = '    %s %s' % (m, self.operand_text(i, m, mode, val, size))
                txt = txt.rstrip()
                cm = []
                if not ex:
                    cm.append('[static]')
                cm.extend(self.comments.get(i, []))
                if cm:
                    txt = txt.ljust(36) + '; ' + ' '.join(cm)
                out.append(txt)
                if m in STOP or (m == 'jsr' and self.resolve(i, val) in self.noreturn):
                    out.append('')
                i += size
                continue
            if self.kind.get(i) == 'operand':
                # operand of an overlapped instruction emitted as .byte
                pending.append(self.rom[i])
                i += 1
                continue
            # data / unknown: run of bytes until the next label/instruction/range
            pending.append(self.rom[i])
            i += 1
            if len(pending) >= 16 or i in self.labelled or i in self.istart or i in rng:
                flush()
        flush()
        with open(path, 'w') as f:
            f.write('\n'.join(out) + '\n')

    def emit_label(self, out, i):
        for c in self.block_comments.get(i, []):
            out.append('')
            for line in c.rstrip().split('\n'):
                out.append(('; ' + line).rstrip())
        if i in self.labelled:
            k = self.label_kind.get(i)
            if k == 'sub' and not self.block_comments.get(i):
                out.append('')
            out.append('%s:%s; %02X:%04X' % (self.name(i), ' ' * max(1, 34 - len(self.name(i))),
                                             self.bank_of(i), self.cpu_of(i)))

    def emit_range(self, s, e, t, it):
        out = []
        per = it.get('per_line', 16)
        if t in ('word', 'ptr', 'rtsptr'):
            adj = 1 if t == 'rtsptr' else 0
            for k in range(s, e, 2):
                v = self.rom[k] | self.rom[k + 1] << 8
                to = self.resolve(s, v + adj) if t != 'word' else None
                if to is not None and to in self.labelled:
                    out.append('    .word %s%s' % (self.name(to), '-1' if adj else ''))
                else:
                    out.append('    .word $%04X' % v)
        elif t in ('ptrlo', 'ptrhi'):
            n = it['count']
            other = self.off(*parse_addr(it['pair']))
            for k in range(n):
                lo = self.rom[s + k] if t == 'ptrlo' else self.rom[other + k]
                hi = self.rom[s + k] if t == 'ptrhi' else self.rom[other + k]
                v = (lo | hi << 8) + it.get('add', 0)
                to = self.resolve(s, v)
                op = '<' if t == 'ptrlo' else '>'
                if to is not None and to in self.labelled:
                    ex = '-%d' % it['add'] if it.get('add') else ''
                    out.append('    .byte %s(%s%s)' % (op, self.name(to), ex))
                else:
                    out.append('    .byte $%02X' % self.rom[s + k])
        elif t == 'text':
            out.append('    .byte ' + ','.join('$%02X' % x for x in self.rom[s:e]))
        else:
            for k in range(s, e, per):
                out.append('    .byte ' + ','.join('$%02X' % x for x in self.rom[k:min(k + per, e)]))
        return out

    def run(self):
        self.trace()
        self.find_data_refs()
        # labels: referenced targets + annotated names
        self.labelled = set(o for o in self.refs if self.bank_of(o) in CODE_BANKS) | set(self.labels)
        self.labelled = set(o for o in self.labelled if self.range_start(o) is None)
        for s, e, t, _ in self.ranges:
            self.labelled.add(s)
        # never emit a label inside an instruction's operand
        for o in list(self.labelled):
            if self.kind.get(o) == 'operand':
                pass  # kept: the instruction becomes .byte (overlap handling)
        # vectors
        vb = 0x3F * BANK_SIZE + 0x1FFA


HWREG = {
    0x2000: 'PPU_CTRL', 0x2001: 'PPU_MASK', 0x2002: 'PPU_STATUS', 0x2003: 'OAM_ADDR',
    0x2004: 'OAM_DATA', 0x2005: 'PPU_SCROLL', 0x2006: 'PPU_ADDR', 0x2007: 'PPU_DATA',
    0x4000: 'SQ1_VOL', 0x4001: 'SQ1_SWEEP', 0x4002: 'SQ1_LO', 0x4003: 'SQ1_HI',
    0x4004: 'SQ2_VOL', 0x4005: 'SQ2_SWEEP', 0x4006: 'SQ2_LO', 0x4007: 'SQ2_HI',
    0x4008: 'TRI_LINEAR', 0x400A: 'TRI_LO', 0x400B: 'TRI_HI', 0x400C: 'NOISE_VOL',
    0x400E: 'NOISE_LO', 0x400F: 'NOISE_HI', 0x4010: 'DMC_FREQ', 0x4011: 'DMC_RAW',
    0x4012: 'DMC_START', 0x4013: 'DMC_LEN', 0x4014: 'OAM_DMA', 0x4015: 'APU_STATUS',
    0x4016: 'JOY1', 0x4017: 'JOY2',
}
# VT369 extended registers: named VT_xxxx generically; see docs/hardware.md
for _a in list(range(0x2010, 0x2040)):
    HWREG.setdefault(_a, 'VT_%04X' % _a)
for _a in list(range(0x4100, 0x4200)):
    HWREG.setdefault(_a, 'VT_%04X' % _a)

BANK_NOTES = {
    0x3A: ['Switchable $8000 bank, alternate to $3C.  Mostly empty (filled with $00).'],
    0x3B: ['Mapped at $6000 through VT369 register $4112 ($411C bit 6 = ROM at $6000).'],
    0x3C: ['Main switchable $8000 bank ($4107).'],
    0x3D: ['$A000 bank ($4108), effectively fixed during the game.'],
    0x3E: ['$C000 bank: the OneBus default second-to-last bank ($FE), fixed.'],
    0x3F: ['$E000 bank: fixed last bank; holds the reset code and the vectors.'],
}


def write_labels_inc(d, path):
    out = ['; RAM and hardware symbols.  Generated by tools/disasm.py from data/annotations.toml.', '']
    out.append('; ---- hardware registers (see docs/hardware.md)')
    used = set()
    for a, n in sorted(HWREG.items()):
        out.append('%s = $%04X' % (n.ljust(16), a))
    out.append('')
    out.append('; ---- RAM')
    for a, r in sorted(d.ram.items()):
        line = '%s = $%04X' % (r['name'].ljust(24), a) if a >= 0x100 else '%s = $%02X' % (r['name'].ljust(24), a)
        if r.get('comment'):
            line = line.ljust(40) + '; ' + r['comment']
        out.append(line)
    out.append('')
    for k, v in d.consts.items():
        out.append('%s = %s' % (k.ljust(24), v))
    with open(path, 'w') as f:
        f.write('\n'.join(out) + '\n')


def load_annotations(path):
    """data/annotations.toml plus every data/annotations/*.toml, merged."""
    files = [path] if os.path.exists(path) else []
    d = os.path.join(os.path.dirname(path), 'annotations')
    if os.path.isdir(d):
        files += [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith('.toml')]
    out = {}
    names = {}
    for fn in files:
        t = tomllib.load(open(fn, 'rb'))
        for k, v in t.items():
            if isinstance(v, list):
                out.setdefault(k, []).extend(v)
            elif isinstance(v, dict):
                tgt = out.setdefault(k, {})
                for kk, vv in v.items():
                    if kk in tgt and tgt[kk] != vv:
                        sys.exit('%s: [%s] %s defined twice' % (fn, k, kk))
                    tgt[kk] = vv
    for item in out.get('label', []):
        n = item.get('name')
        if n:
            if n in names and names[n] != item['addr']:
                sys.exit('label name %s used for %s and %s' % (n, names[n], item['addr']))
            names[n] = item['addr']
    return out


def load_cdl(path):
    if not path or not os.path.exists(path):
        return None
    data = open(path, 'rb').read()
    if path.endswith('.gz'):
        data = gzip.decompress(data)
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rom', default=os.path.join(ROOT, 'baserom.nes'))
    ap.add_argument('--cdl', default=os.path.join(ROOT, 'coverage', 'merged.cdl.gz'))
    ap.add_argument('--ann', default=os.path.join(ROOT, 'data', 'annotations.toml'))
    args = ap.parse_args()
    raw = open(args.rom, 'rb').read()
    rom = raw[16:]
    cdl = load_cdl(args.cdl)
    ann = load_annotations(args.ann)
    d = Disasm(rom, cdl, ann)
    d.run()
    for b in CODE_BANKS:
        d.write_bank(b, os.path.join(ROOT, 'src', 'bank_%02x.s' % b))
    write_labels_inc(d, os.path.join(ROOT, 'src', 'labels.inc'))
    # classification for the progress tracker
    cls = {}
    for b in CODE_BANKS:
        for i in range(b * BANK_SIZE, (b + 1) * BANK_SIZE):
            k = d.kind.get(i)
            if k in ('code', 'operand'):
                cls[i] = 'code'
    analysis = {
        'code_bytes': sum(1 for v in cls.values()),
        'static_instructions': sorted(d.static_code),
        'executed_instructions': sum(1 for v in d.istart.values() if v[3]),
        'instructions': len(d.istart),
        'labels': {str(o): d.name(o) for o in sorted(d.labelled)},
        'label_kind': {str(o): d.label_kind.get(o, 'dat') for o in sorted(d.labelled)},
        'named_labels': sorted(str(o) for o in d.labels),
        'code_offsets': sorted(o for o, v in cls.items()),
        'conflicts': [[o, s] for o, s in d.conflicts],
    }
    with open(os.path.join(ROOT, 'data', 'analysis.json'), 'w') as f:
        json.dump(analysis, f)
    print('instructions %d (executed %d, static %d), labels %d, named %d, conflicts %d' % (
        len(d.istart), analysis['executed_instructions'], len(d.static_code), len(d.labelled),
        len(d.labels), len(d.conflicts)))


if __name__ == '__main__':
    main()
