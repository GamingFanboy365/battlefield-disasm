#!/usr/bin/env python3
"""Add a code/data logger (CDL) to a copy of Furbtendulator's VT369 core.

usage: patch_cdl.py PATH/TO/Furbtendulator-src/src-main/src/OneBus_VT369.cpp
       (also patches OneBus.cpp in the same folder)

Run furb_cli with FURB_CDL=out.cdl: on exit it ORs its log into out.cdl, which
holds 2*PRGsize bytes: per-ROM-byte usage flags, then per-byte CPU window masks.
See docs/coverage.md.
"""
import re, sys
p = sys.argv[1]
s = open(p, encoding='latin-1').read()
assert 'g_cdl' not in s
hdr = r'''
#include <stdlib.h>
#include <stdio.h>
// ---- CDL (code/data logger) added for the Battle Field disassembly ----
// flags: 01 opcode fetch, 02 CPU data read, 04 PPU pattern fetch, 08 VT369 DMA source,
//        10 sound sample fetch, 20 OAM DMA source
static uint8_t g_cdl[0x400000];
static uint8_t g_cdlwin[0x400000];   // bit n: read while mapped at CPU $n000 window (n = addr>>13 in 0..7)
static bool g_opfetch = false;
static size_t g_cdlsize = 0;   // RI is cleared before exit, so remember the size
static void cdl_dump(void) {
	const char *fn = getenv("FURB_CDL");
	if (!fn) return;
	size_t n = g_cdlsize; if (!n) return;
	uint8_t *old = (uint8_t*)calloc(n*2, 1);
	FILE *f = fopen(fn, "rb");
	if (f) { fread(old, 1, n*2, f); fclose(f); }
	for (size_t i = 0; i < n; i++) { old[i] |= g_cdl[i]; old[n+i] |= g_cdlwin[i]; }
	f = fopen(fn, "wb");
	if (f) { fwrite(old, 1, n*2, f); fclose(f); }
	free(old);
}
static struct CDLInit { CDLInit() { atexit(cdl_dump); } } g_cdlinit;
static inline uint8_t cdlr(size_t i, uint8_t fl) { g_cdlsize = RI.PRGROMSize; i &= RI.PRGROMSize -1; g_cdl[i] |= fl; return RI.PRGROMData[i]; }
static inline unsigned long cdlr32(size_t i) { g_cdlsize = RI.PRGROMSize; size_t b = (i*4) & (RI.PRGROMSize-1); for (int k=0;k<4;k++) g_cdl[b+k] |= 4; return ((unsigned long *)RI.PRGROMData)[i]; }
static inline void cdl_cpu(CPU::CPU_RP2A03 *c, unsigned int Addr, uint8_t fl) {
	if (Addr < 0x6000) return;
	g_cdlsize = RI.PRGROMSize;
	uint8_t *ptr = c->PRGPointer[(Addr >> 12) & 0xF];
	if (!ptr) return;
	ptrdiff_t off = (ptr + (Addr & 0xFFF)) - RI.PRGROMData;
	if (off < 0 || (size_t)off >= RI.PRGROMSize) return;
	g_cdl[off] |= fl; g_cdlwin[off] |= 1 << (Addr >> 13);
}
'''
s = s.replace('#include "ADPCM_VT369.hpp"\n', '#include "ADPCM_VT369.hpp"\n' + hdr, 1)

# 32-bit 8bpp reads
s, n32 = re.subn(r'\(\(unsigned long \*\) RI\.PRGROMData\)\[([^\]]+)\]', r'cdlr32(\1)', s)

# byte reads: decide flag by enclosing function
out = []; i = 0; cnt = {}
func = ''
lines = s.split('\n')
for ln in lines:
    m = re.match(r'^\S.*?(\w+::\w+)\s*\(', ln)
    if m: func = m.group(1)
    if 'RI.PRGROMData[' in ln and 'static inline' not in ln:
        if 'PPU_VT369' in func: fl = '0x04'
        elif 'APU_VT369' in func: fl = '0x10'
        else: fl = '0x02'
        # replace RI.PRGROMData[expr] with balanced brackets
        res = ''; j = 0
        while True:
            k = ln.find('RI.PRGROMData[', j)
            if k < 0: res += ln[j:]; break
            res += ln[j:k]; d = 1; q = k + len('RI.PRGROMData[')
            while d:
                if ln[q] == '[': d += 1
                elif ln[q] == ']': d -= 1
                q += 1
            res += 'cdlr(' + ln[k+len('RI.PRGROMData['):q-1] + ', ' + fl + ')'
            cnt[fl] = cnt.get(fl, 0) + 1
            j = q
        ln = res
    out.append(ln)
s = '\n'.join(out)

# CPU reads in CPU_VT369::MemGet
old = '''	//if (buf != -1)
		LastRead = (unsigned char)buf;'''
assert s.count(old) == 1
s = s.replace(old, '''	cdl_cpu(this, Addr, g_opfetch ? 0x01 : 0x02);
	//if (buf != -1)
		LastRead = (unsigned char)buf;''')
old = 'OAMByte =MemGetA((DMAPage << 8) | DMAMiddleAddr | OAMCount++);'
assert s.count(old) == 1
s = s.replace(old, '{ unsigned int a_ = (DMAPage << 8) | DMAMiddleAddr | OAMCount; OAMByte =MemGetA(a_); OAMCount++; cdl_cpu(this, a_, 0x20); }')
old = 'uint8_t val =ReadHandler[dr.fromAddress >>12](dr.fromAddress >>12, dr.fromAddress &0xFFF);'
assert s.count(old) == 1
s = s.replace(old, old + ' cdl_cpu(this, dr.fromAddress, 0x08);')
# opcode-fetch flag is set by CPU_OneBus::GetOpcode (OneBus.cpp)
s += '\nvoid cdl_set_opfetch(bool b) { g_opfetch = b; }\n'
open(p, 'w', encoding='latin-1').write(s)
print('32bit', n32, 'byte', cnt)

p2 = p.replace('OneBus_VT369.cpp', 'OneBus.cpp')
t = open(p2, encoding='latin-1').read()
old = '''uint8_t	CPU_OneBus::GetOpcode(void) {
	uint8_t result =CPU_RP2A03::GetOpcode();'''
assert t.count(old) == 1 and 'cdl_set_opfetch' not in t
t = 'void cdl_set_opfetch(bool b);\n' + t.replace(old, '''uint8_t	CPU_OneBus::GetOpcode(void) {
	cdl_set_opfetch(true);
	uint8_t result =CPU_RP2A03::GetOpcode();
	cdl_set_opfetch(false);''')
open(p2, 'w', encoding='latin-1').write(t)
print('ok')
