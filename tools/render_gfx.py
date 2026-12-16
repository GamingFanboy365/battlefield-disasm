#!/usr/bin/env python3
"""Render ROM regions as VT369 tiles, raw colour numbers (for inspecting graphics, used or not).

    python3 tools/render_gfx.py START END out.png [--cols 32] [--cdl] [--scale 2]

START/END are ROM offsets (hex, PRG only, header excluded).
  --bpp 4  VT369 packed 4bpp: a tile row is 4 bytes, two pixels per byte (low
           nibble = left pixel), 32 bytes per 8x8 tile (not used by this game;
           the other game's sprites at $CE000 are in this format).
  --bpp 8  one byte per pixel (palette index), 64 bytes per 8x8 tile; the
           game's background and sprites are both in this format.
Colours are a fixed ramp (pixel values, not the game's palette); with --cdl, tiles the PPU fetched in the recorded play are tinted green and
never-fetched tiles red (coverage/merged.cdl.gz).

Images are written outside the repository by default; they are derived from the
ROM and should not be committed.
"""
import argparse, gzip, os, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('start'); ap.add_argument('end'); ap.add_argument('out')
    ap.add_argument('--rom', default=os.path.join(ROOT, 'baserom.nes'))
    ap.add_argument('--cols', type=int, default=32)
    ap.add_argument('--scale', type=int, default=2)
    ap.add_argument('--cdl', action='store_true')
    ap.add_argument('--bpp', type=int, default=4, choices=(4, 8))
    a = ap.parse_args()
    prg = open(a.rom, 'rb').read()[16:]
    s, e = int(a.start, 16), int(a.end, 16)
    cdl = gzip.decompress(open(os.path.join(ROOT, 'coverage', 'merged.cdl.gz'), 'rb').read()) if a.cdl else None
    tsz = 64 if a.bpp == 8 else 32
    n = (e - s) // tsz
    rows = (n + a.cols - 1) // a.cols
    img = Image.new('RGB', (a.cols * 8, rows * 8))
    px = img.load()
    for t in range(n):
        base = s + t * tsz
        used = cdl and any(cdl[base + k] & 4 for k in range(tsz))
        tx, ty = (t % a.cols) * 8, (t // a.cols) * 8
        for y in range(8):
            for x in range(8):
                if a.bpp == 8:
                    v = prg[base + y * 8 + x]
                    g = ((v * 37) & 0xFF) if v else 0
                else:
                    b = prg[base + y * 4 + x // 2]
                    v = (b >> 4) if x & 1 else (b & 15)
                    g = v * 17
                if cdl is None:
                    c = (g, g, g)
                elif used:
                    c = (g // 2, g, g // 2)
                else:
                    c = (g, g // 2, g // 2)
                px[tx + x, ty + y] = c
    img = img.resize((img.width * a.scale, img.height * a.scale), Image.NEAREST)
    img.save(a.out)
    print('%d tiles -> %s' % (n, a.out))


if __name__ == '__main__':
    main()
