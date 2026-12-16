#!/usr/bin/env python3
"""Measure how far the disassembly has come and write PROGRESS.md plus the
progress block of README.md.

    python3 tools/progress.py        (or: make progress)

Metrics (all computed from the sources, nothing is entered by hand)
  ROM identified   share of the 1 MiB ROM whose role is known: code, data tables
                   the code reads, graphics, samples, empty fill.  Banks listed as
                   'unknown' in tools/romlayout.py count as unidentified; in code
                   banks a byte counts if it is code, was read as data, lies in an
                   annotated data table ([[range]]) or in a run of 16+ $00/$FF.
  Labels named     code-bank labels with a real name instead of sub_/loc_/dat_XXXX.
  RAM named        RAM addresses used by the code that have a name in
                   data/annotations.toml.
  Routines commented  subroutines (sub labels) with a comment block.

Overall = 25% ROM identified + 40% labels named + 20% RAM named + 15% routines commented.
"""
import gzip, json, os, re, sys, tomllib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import romlayout as L

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEIGHTS = {'rom': 0.25, 'labels': 0.40, 'ram': 0.20, 'comments': 0.15}


def bar(p, width=20):
    n = int(round(p * width))
    return '`' + '#' * n + '-' * (width - n) + '`'


def main():
    an = json.load(open(os.path.join(ROOT, 'data', 'analysis.json')))
    from disasm import load_annotations
    ann = load_annotations(os.path.join(ROOT, 'data', 'annotations.toml'))
    cdl = gzip.decompress(open(os.path.join(ROOT, 'coverage', 'merged.cdl.gz'), 'rb').read())
    size = L.NUM_BANKS * L.BANK_SIZE
    code = set(an['code_offsets'])

    # bytes covered by annotated data tables
    ranged = set()
    for r in ann.get('range', []):
        b, c = r['start'].split(':')
        b = int(b, 16)
        lo = int(c, 16) & 0x1FFF
        hi = int(r['end'].split(':')[-1], 16) & 0x1FFF
        ranged.update(range(b * L.BANK_SIZE + lo, b * L.BANK_SIZE + hi + 1))
    # padding: runs of at least 16 identical $00/$FF bytes never touched
    rom = open(os.path.join(ROOT, 'baserom.nes'), 'rb').read()[16:]
    filler = set()
    i = 0
    while i < len(rom):
        j = i
        while j < len(rom) and rom[j] == rom[i]:
            j += 1
        if rom[i] in (0x00, 0xFF) and j - i >= 16:
            filler.update(range(i, j))
        i = j

    # ---- ROM identified, per bank
    rows = []
    known_total = 0
    for b in range(L.NUM_BANKS):
        kind, folder, desc = L.bank_info(b)
        base = b * L.BANK_SIZE
        if kind == 'code':
            known = sum(1 for i in range(base, base + L.BANK_SIZE)
                        if i in code or cdl[i] & 0x3E or i in ranged or i in filler)
        elif kind == 'unknown':
            known = 0
        else:
            known = L.BANK_SIZE
        known_total += known
        rows.append((b, kind, known, desc))
    rom_p = known_total / size

    # ---- labels
    kinds = an['label_kind']
    labels = an['labels']
    named = set(an['named_labels'])
    lab_total = len(labels)
    lab_named = sum(1 for o in labels if o in named)
    lab_p = lab_named / lab_total if lab_total else 0

    # ---- subroutine comments
    subs = [o for o, k in kinds.items() if k == 'sub']
    commented = set()
    for item in ann.get('label', []):
        if item.get('comment'):
            b, c = item['addr'].split(':')
            commented.add(str(int(b, 16) * L.BANK_SIZE + (int(c, 16) & 0x1FFF)))
    sub_com = sum(1 for o in subs if o in commented)
    com_p = sub_com / len(subs) if subs else 0

    # ---- RAM
    used = set()
    names = {}
    for k, v in ann.get('ram', {}).items():
        a = int(k, 16)
        v = v if isinstance(v, dict) else {'name': v}
        names[v['name']] = a
        for d in range(v.get('size', 1)):
            used.add(a + d)
    raw = set()
    named_used = set()
    sym = re.compile(r'\b([A-Za-z_][A-Za-z0-9_]*)(?:\+(\d+))?')
    for fn in sorted(os.listdir(os.path.join(ROOT, 'src'))):
        if not re.match(r'bank_3[a-f]\.s$', fn):
            continue
        for line in open(os.path.join(ROOT, 'src', fn)):
            line = line.split(';')[0]
            m = re.match(r'\s+([a-z]{3})\s+(.*)$', line)
            if not m or m.group(2).startswith('#'):
                continue
            arg = m.group(2)
            for h in re.findall(r'\$([0-9A-F]{2,4})\b', arg):
                a = int(h, 16)
                if a < 0x1000:
                    raw.add(a)
            for s, off in sym.findall(arg):
                if s in names:
                    named_used.add(names[s] + int(off or 0))
    ram_total = len(raw | named_used)
    ram_named = len(named_used - raw)
    ram_p = ram_named / ram_total if ram_total else 0

    overall = (WEIGHTS['rom'] * rom_p + WEIGHTS['labels'] * lab_p +
               WEIGHTS['ram'] * ram_p + WEIGHTS['comments'] * com_p)

    # ---- PROGRESS.md
    out = ['# Progress', '',
           '_Generated by `tools/progress.py` (`make progress`); do not edit by hand._', '',
           '**Overall: %.1f%%** %s' % (overall * 100, bar(overall)), '',
           '| Metric | Done | Total | % | Weight |', '|---|---:|---:|---:|---:|',
           '| ROM bytes identified | %d | %d | %.1f%% | %d%% |' % (known_total, size, rom_p * 100, WEIGHTS['rom'] * 100),
           '| Code labels named | %d | %d | %.1f%% | %d%% |' % (lab_named, lab_total, lab_p * 100, WEIGHTS['labels'] * 100),
           '| RAM addresses named | %d | %d | %.1f%% | %d%% |' % (ram_named, ram_total, ram_p * 100, WEIGHTS['ram'] * 100),
           '| Subroutines commented | %d | %d | %.1f%% | %d%% |' % (sub_com, len(subs), com_p * 100, WEIGHTS['comments'] * 100),
           '',
           'Instructions: %d (%d seen executing in the emulator, %d found only by static flow).' % (
               an['instructions'], an['executed_instructions'], len(an['static_instructions'])),
           '', '## Code banks', '',
           '| Bank | CPU | Identified | Labels named |', '|---|---|---:|---:|']
    per_bank_named = {}
    per_bank_total = {}
    for o in labels:
        b = int(o) // L.BANK_SIZE
        per_bank_total[b] = per_bank_total.get(b, 0) + 1
        if o in named:
            per_bank_named[b] = per_bank_named.get(b, 0) + 1
    orgs = {0x3A: '$8000', 0x3B: '$6000', 0x3C: '$8000', 0x3D: '$A000', 0x3E: '$C000', 0x3F: '$E000'}
    for b, kind, known, desc in rows:
        if kind == 'code':
            t = per_bank_total.get(b, 0)
            n = per_bank_named.get(b, 0)
            out.append('| $%02X | %s | %.1f%% | %d / %d |' % (b, orgs[b], known / L.BANK_SIZE * 100, n, t))
    out += ['', '## ROM regions', '', '| Banks | ROM | Kind | Notes |', '|---|---|---|---|']
    for s, e, kind, folder, desc in L.REGIONS:
        out.append('| $%02X-$%02X | $%05X-$%05X | %s | %s |' % (
            s, e, s * L.BANK_SIZE, (e + 1) * L.BANK_SIZE - 1, kind, desc))
    open(os.path.join(ROOT, 'PROGRESS.md'), 'w').write('\n'.join(out) + '\n')

    # ---- README block
    rp = os.path.join(ROOT, 'README.md')
    readme = open(rp).read()
    pct = '%.1f' % (overall * 100)
    color = 'red' if overall < 0.25 else 'orange' if overall < 0.5 else 'yellow' if overall < 0.75 else 'green'
    block = ('<!-- progress:start -->\n'
             '![progress](https://img.shields.io/badge/disassembly-%s%%25-%s)\n\n'
             '| Overall | ROM identified | Labels named | RAM named | Routines commented |\n'
             '|---:|---:|---:|---:|---:|\n'
             '| **%s%%** | %.1f%% | %.1f%% | %.1f%% | %.1f%% |\n\n'
             'Details: [PROGRESS.md](PROGRESS.md)\n'
             '<!-- progress:end -->') % (pct, color, pct, rom_p * 100, lab_p * 100, ram_p * 100, com_p * 100)
    if '<!-- progress:start -->' in readme:
        readme = re.sub(r'<!-- progress:start -->.*?<!-- progress:end -->', block, readme, flags=re.S)
    else:
        readme = readme.rstrip() + '\n\n## Progress\n\n' + block + '\n'
    open(rp, 'w').write(readme)
    print('overall %s%%  rom %.1f%%  labels %d/%d  ram %d/%d  comments %d/%d' % (
        pct, rom_p * 100, lab_named, lab_total, ram_named, ram_total, sub_com, len(subs)))


if __name__ == '__main__':
    main()
