#!/usr/bin/env python3
"""Render the never-read screen at ROM $C0000-$D2541 (see docs/unused.md).

    python3 tools/render_unused_screen.py [--out build/unused_screen.png]

Layout of the data (ROM offsets):
  $C0000-$CD3BF  8 bpp background tiles, 64 bytes each (tiles 0-846)
  $D2000-$D20E1  background palette: 113 colours, 16-bit little-endian
                 0RRRRRGGGGGBBBBB (VT369 15-bit colour, as MAME and
                 Furbtendulator decode it)
  $D20E2-$D24A1  name table, 32 x 30 tile numbers (low 8 bits)
  $D24A2-$D24E1  attribute table; on the VT369 in this mode the 2 attribute
                 bits are bits 8-9 of the tile number
  $D24E2-$D2541  sprite palettes: 3 x 16 colours, same format
"""
import argparse, os
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILES, PAL, NPAL, MAP = 0xC0000, 0xD2000, 113, 0xD20E2
ATTR = MAP + 960


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--rom', default=os.path.join(ROOT, 'baserom.nes'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'unused_screen.png'))
    ap.add_argument('--scale', type=int, default=2)
    a = ap.parse_args()
    d = open(a.rom, 'rb').read()[16:]

    def colour(i):
        v = d[PAL + 2 * i] | d[PAL + 2 * i + 1] << 8
        e = lambda x: x << 3 | x >> 2
        return e(v >> 10 & 31), e(v >> 5 & 31), e(v & 31)

    pal = [colour(i) for i in range(NPAL)]
    img = Image.new('RGB', (256, 240))
    px = img.load()
    for ty in range(30):
        for tx in range(32):
            at = d[ATTR + (ty // 4) * 8 + tx // 4] >> (((ty // 2) & 1) * 4 + ((tx // 2) & 1) * 2) & 3
            base = TILES + (at * 256 + d[MAP + ty * 32 + tx]) * 64
            for y in range(8):
                for x in range(8):
                    v = d[base + y * 8 + x]
                    px[tx * 8 + x, ty * 8 + y] = pal[v] if v < NPAL else (255, 0, 255)
    if a.scale > 1:
        img = img.resize((256 * a.scale, 240 * a.scale), Image.NEAREST)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    img.save(a.out)
    print(a.out)


if __name__ == '__main__':
    main()
