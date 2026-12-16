#!/usr/bin/env python3
"""Extract Battle Field's palettes, background tiles, metatiles and stage maps
to PNG (and the palettes also as GIMP .gpl / JASC .pal).

    python3 tools/extract_maps.py [--rom baserom.nes] [--out build/extracted]

Writes into OUT:
  palettes/<name>.png .gpl .pal   the 15-bit palettes in bank $20 (tools/vt369.py)
  bg_tiles.png                    the 256 background tiles (8 bpp, ROM $00000)
  metatiles.png                   the 256 16x16 metatiles (MetatileTiles, 3C:9ADB)
  screens/layout_XX.png           the 23 screen layouts (MapScreen00-16)
  stages/stage_XX.png             each of the 32 stages, 8 screens stacked with
                                  the first screen at the bottom (the map
                                  scrolls down, so the player flies up it)
  stages.png                      all 32 stages side by side

The data tables are read from bank $3C at their fixed addresses; tools/
disasm.py labels them in src/bank_3c.s.
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vt369 as V
from PIL import Image, ImageDraw

BANK3C = 0x3C * 0x2000 - 0x8000          # ROM offset = CPU address + BANK3C
STAGE_SCREEN_TABLE = 0x844B              # 256 bytes: layout of each map screen
MAP_SCREENS = 0x854B                     # 23 x 240 bytes: 15 rows x 16 metatiles
NUM_LAYOUTS = 0x17
METATILE_TILES = 0x9ADB                  # 256 x 4 tile numbers (TL, TR, BL, BR)
METATILE_PALETTES = 0x9EDB               # 256 attribute values (0-3)
BG_TILES = 0x00000                       # 8 bpp, 64 bytes per tile


def cpu(prg, addr, n):
    return prg[addr + BANK3C:addr + BANK3C + n]


class Maps:
    def __init__(self, prg, pal):
        self.prg, self.pal = prg, pal
        self.mt_tiles = cpu(prg, METATILE_TILES, 1024)
        self.mt_attr = cpu(prg, METATILE_PALETTES, 256)
        self.screen_table = cpu(prg, STAGE_SCREEN_TABLE, 256)
        self._tiles = {}
        self._metatiles = {}

    def tile(self, n, attr=0):
        """Background tile n (attribute attr picks the 16 KiB copy, all identical)."""
        key = (n, attr)
        if key not in self._tiles:
            im = Image.new('RGB', (8, 8))
            V.blit(im.load(), 0, 0, V.tile8(self.prg, BG_TILES + attr * 0x4000 + n * 64), self.pal)
            self._tiles[key] = im
        return self._tiles[key]

    def metatile(self, m):
        if m not in self._metatiles:
            im = Image.new('RGB', (16, 16))
            a = self.mt_attr[m] & 3
            for k in range(4):
                im.paste(self.tile(self.mt_tiles[m * 4 + k], a), ((k & 1) * 8, (k >> 1) * 8))
            self._metatiles[m] = im
        return self._metatiles[m]

    def layout(self, n):
        data = cpu(self.prg, MAP_SCREENS + n * 240, 240)
        im = Image.new('RGB', (256, 240))
        for i, m in enumerate(data):
            im.paste(self.metatile(m), ((i & 15) * 16, (i >> 4) * 16))
        return im

    def stage(self, s):
        im = Image.new('RGB', (256, 240 * 8))
        for k in range(8):
            im.paste(self.layout(self.screen_table[s * 8 + k]), (0, 240 * (7 - k)))
        return im


def sheet(images, cols, w, h, gap=0, bg=(40, 40, 40)):
    rows = (len(images) + cols - 1) // cols
    out = Image.new('RGB', (cols * (w + gap) - gap, rows * (h + gap) - gap), bg)
    for i, im in enumerate(images):
        out.paste(im, ((i % cols) * (w + gap), (i // cols) * (h + gap)))
    return out


def write_palette(prg, name, outdir):
    off, n, desc = V.PALETTES[name]
    cols = V.read_palette(prg, off, n)
    im = Image.new('RGB', (16 * 16, ((n + 15) // 16) * 16), (0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, c in enumerate(cols):
        x, y = (i % 16) * 16, (i // 16) * 16
        d.rectangle([x, y, x + 15, y + 15], fill=c)
    im.save(os.path.join(outdir, name + '.png'))
    with open(os.path.join(outdir, name + '.gpl'), 'w') as f:
        f.write('GIMP Palette\nName: Battle Field %s\nColumns: 16\n# ROM $%05X: %s\n' % (name, off, desc))
        for i, (r, g, b) in enumerate(cols):
            f.write('%3d %3d %3d\tcolour %d\n' % (r, g, b, i))
    with open(os.path.join(outdir, name + '.pal'), 'w', newline='\r\n') as f:
        f.write('JASC-PAL\n0100\n%d\n' % n)
        for r, g, b in cols:
            f.write('%d %d %d\n' % (r, g, b))


def extract(prg, out):
    os.makedirs(os.path.join(out, 'palettes'), exist_ok=True)
    for name in V.PALETTES:
        write_palette(prg, name, os.path.join(out, 'palettes'))
    m = Maps(prg, V.palette(prg, 'game'))
    sheet([m.tile(n) for n in range(256)], 16, 8, 8).resize((256, 256), Image.NEAREST).save(
        os.path.join(out, 'bg_tiles.png'))
    sheet([m.metatile(n) for n in range(256)], 16, 16, 16, gap=1).save(os.path.join(out, 'metatiles.png'))
    os.makedirs(os.path.join(out, 'screens'), exist_ok=True)
    for n in range(NUM_LAYOUTS):
        m.layout(n).save(os.path.join(out, 'screens', 'layout_%02X.png' % n))
    os.makedirs(os.path.join(out, 'stages'), exist_ok=True)
    stages = []
    for s in range(32):
        im = m.stage(s)
        im.save(os.path.join(out, 'stages', 'stage_%02d.png' % (s + 1)))
        stages.append(im)
    sheet(stages, 32, 256, 240 * 8, gap=8).save(os.path.join(out, 'stages.png'))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--rom', default=None)
    ap.add_argument('--out', default=os.path.join(V.ROOT, 'build', 'extracted'))
    a = ap.parse_args()
    print('wrote', extract(V.load_prg(a.rom), a.out))


if __name__ == '__main__':
    main()
