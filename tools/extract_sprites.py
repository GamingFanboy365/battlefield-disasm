#!/usr/bin/env python3
"""Extract Battle Field's sprite graphics to PNG.

    python3 tools/extract_sprites.py [--rom baserom.nes] [--out build/extracted/sprites]
                                     [--overlay stage|alt|title|none] [--scale N]

Writes into OUT:
  sprite_tiles.png        the sprite tiles at $20000-$28FFF (576 tiles, 16 per
                          row, tile n at (n % 16 * 8, n // 16 * 8)); pixel 0
                          is transparent (alpha 0); $29000-$2BFFF is all $00
  metasprites/frame_XX.png  each MetaspriteTable frame (XX = hex frame number),
                          cropped to its tiles; transparent background
  metasprites.png         contact sheet of all frames with their numbers
  metasprites.txt         per frame: definition address, offset set, tiles,
                          size and where the object's position is in the PNG

Sprite format (checked pixel for pixel against Furbtendulator frames, see
docs/graphics.md):

* $201C = $22, $201D = 0, $201E = $18: sprites are 8x8 pixels at 8 bits per
  pixel, 64 bytes per tile (8 rows of 8 bytes, left pixel first).  There is
  no 4 bpp mode and no sprite palette number: OAM attribute bits 0-1 are
  ignored, and the byte is the colour.
* Tile address = $20000 + tile * 64, where tile = OAM tile byte | (attribute
  bits 2-4) << 8 ($2016 = 4, shifted by 13 + 2).  The game only ever sets
  attribute bit 2, so tiles $000-$1FF ($20000-$27FFF) are reachable.
* Pixel byte 0 is transparent; any other byte b is sprite colour 256 + b,
  i.e. the colour word at PPU $3E00 + 2b.  Those come from the DMA of ROM
  $4083E, except colours 384-399 (b = $80-$8F): LoadPalette's NES-style
  32-byte write to PPU $3F00 lands there after the DMA (StagePalette in
  stages 1-28, StagePaletteAlt in the last four; ClearScreen loads
  TitlePalette) and the sprites that use those bytes show those words.
  --overlay picks which one (default stage; none = the plain ROM block).
* Flips: the metasprite flip byte's bit 0 (H) and bit 1 (V) become OAM bits 6
  and 7 (DrawMetasprites), then CopyOamToDmaPage moves bit 6 to bit 2 and
  drops bits 0-1 and 6.  So a horizontal flip is not done by the PPU: it
  selects tile + $100, and tiles $100-$1FF are pre-mirrored copies of
  $000-$0FF (all but $1E8, which is different art).  V flip is real (bit 7).
* The OAM Y byte is drawn one line lower (screen line Y + 1); sprite 0 is in
  front of sprite 63.  Within a metasprite the first tile is in front.
* ObjPalette / SprPaletteTable only produce attribute bits 0-1, which the
  NMI copy discards: every frame looks the same with every ObjPalette, so
  each frame is rendered once.
* Tiles $200-$233 ($28000-$28CFF) hold data that no OAM value the game
  writes can reach (it would need attribute bit 3); they are included in
  sprite_tiles.png (rows $20-$23) but do not look like finished art.
* Frames $8E and $8F are a single $FF ("no sprite") tile: no PNG is written.
"""
import argparse, os, sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vt369 as V

SPR_BASE = 0x20000            # $2016 = 4 -> 4 << 13 << 2
SHEET_TILES = 0x240           # $20000-$28FFF (data ends at $28CFF)
BANK_3E = 0x7C000 - 0xC000    # CPU $C000-$DFFF
BANK_3D = 0x7A000 - 0xA000    # CPU $A000-$BFFF
META_TABLE = 0xC35C           # MetaspriteTable
OFFS_TABLE = 0xCC05           # SprOffsetTable
PAL_TABLE = 0xCE07            # SprPaletteTable (no visible effect)
SPR_COLOURS = 0x4083E         # DMA set 2 -> PPU $3E00
OVERLAYS = {                  # 32 bytes LoadPalette writes to PPU $3F00
    'stage': 0xA5C6,          # StagePalette (stages 1-28)
    'alt': 0xA5E6,            # StagePaletteAlt (last 4 stages)
    'title': 0xB9BC,          # TitlePalette (title, READY, results)
    'none': None,
}


def sprite_words(prg, overlay='stage'):
    """The 256 sprite colours (palette RAM 256-511) as 15-bit words."""
    w = [prg[SPR_COLOURS + 2 * i] | prg[SPR_COLOURS + 2 * i + 1] << 8 for i in range(256)]
    if OVERLAYS[overlay] is not None:
        o = OVERLAYS[overlay] + BANK_3D
        w[0x80:0x90] = [prg[o + 2 * i] | prg[o + 2 * i + 1] << 8 for i in range(16)]
    return w


def sprite_palette(prg, overlay='stage'):
    """The 256 sprite colours as RGB tuples; index = pixel byte."""
    return [V.rgb555(w) for w in sprite_words(prg, overlay)]


def tile(prg, n):
    """Sprite tile n: 8 rows of 8 colour bytes (0 = transparent)."""
    return V.tile8(prg, SPR_BASE + n * 64)


def _b(prg, cpu):
    return prg[cpu + BANK_3E]


def _w(prg, cpu):
    return V.word(prg, cpu, BANK_3E)


def _table(prg, start):
    """A word-pointer table that ends where the lowest pointer starts."""
    out, end, a = [], 0x10000, start
    while a < end:
        p = _w(prg, a)
        out.append(p)
        end = min(end, p)
        a += 2
    return out


def frame_pointers(prg):
    return _table(prg, META_TABLE)


def frame_def(prg, frame):
    """(definition address, offset set, [(tile, flip), ...], [(dx, dy), ...]).

    dx/dy are the signed offsets from SprOffsetTable; tiles of $FF are kept
    (the game skips them)."""
    a = frame_pointers(prg)[frame]
    n, oset = _b(prg, a), _b(prg, a + 1)
    tiles = [(_b(prg, a + 2 + 2 * i), _b(prg, a + 3 + 2 * i)) for i in range(n)]
    o = _table(prg, OFFS_TABLE)[oset]
    s = lambda v: v - 256 if v >= 128 else v
    offs = [(s(_b(prg, o + 2 * i)), s(_b(prg, o + 2 * i + 1))) for i in range(n)]
    return a, oset, tiles, offs


def metasprite_oam(prg, frame, y, x, objpal=0):
    """The OAM entries (Y, tile, attr, X) DrawMetasprites writes to OamBuf for
    a SpriteList entry (ObjScreenY, ObjFrame, ObjPalette, ObjScreenX)."""
    _, _, tiles, offs = frame_def(prg, frame)
    # asl a / adc #$07: bit 7 of ObjPalette comes back in as the carry
    pal = _w(prg, PAL_TABLE + (objpal * 2 & 0xFF) + (objpal >> 7))
    out = []
    for i, ((t, fl), (dx, dy)) in enumerate(zip(tiles, offs)):
        if t == 0xFF:
            continue
        pb = _b(prg, pal + i)
        attr = (pb | (fl & 3) << 6 | (fl >> 3 & 3)) & 0xC3
        out.append(((y + dy) & 0xFF, t, attr, (x + dx) & 0xFF))
    return out


def hw_attr(attr):
    """CopyOamToDmaPage: OamBuf attribute -> the byte the PPU sees."""
    return (attr & 0xA0) | (attr & 0x40) >> 4


def draw_oam(img, prg, pal, y, t, attr, x, line_offset=1):
    """Draw one hardware OAM entry (attr already converted by hw_attr) the way
    the VT369 does in this mode, onto an RGB(A) image; returns pixels drawn."""
    n = t | (attr << 6 & 0x700)
    rows = tile(prg, n)
    if attr & 0x80:
        rows = rows[::-1]
    if attr & 0x40:                      # never set by the game
        rows = [r[::-1] for r in rows]
    px, (w, h), k = img.load(), img.size, 0
    for r in range(8):
        sy = y + line_offset + r
        for c in range(8):
            v, sx = rows[r][c], x + c
            if v and 0 <= sx < w and 0 <= sy < h:
                px[sx, sy] = pal[v] + ((255,) if img.mode == 'RGBA' else ())
                k += 1
    return k


def render_frame(prg, frame, pal):
    """Metasprite frame as an RGBA image cropped to its tiles, plus the
    object's position (ObjScreenX, ObjScreenY + 1) inside it, or None if the
    frame has no tiles."""
    _, _, tiles, offs = frame_def(prg, frame)
    vis = [(t, fl, dx, dy) for (t, fl), (dx, dy) in zip(tiles, offs) if t != 0xFF]
    if not vis:
        return None, None
    x0 = min(v[2] for v in vis); y0 = min(v[3] for v in vis)
    w = max(v[2] for v in vis) + 8 - x0; h = max(v[3] for v in vis) + 8 - y0
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    for t, fl, dx, dy in reversed(vis):  # first tile ends up in front
        attr = hw_attr((fl & 3) << 6)
        draw_oam(img, prg, pal, dy - y0, t, attr, dx - x0, line_offset=0)
    return img, (-x0, -y0)


def _scaled(img, s):
    return img if s == 1 else img.resize((img.width * s, img.height * s), Image.NEAREST)


def extract(prg, outdir, overlay='stage', scale=1):
    pal = sprite_palette(prg, overlay)
    os.makedirs(os.path.join(outdir, 'metasprites'), exist_ok=True)

    sheet = Image.new('RGBA', (128, SHEET_TILES // 16 * 8), (0, 0, 0, 0))
    for n in range(SHEET_TILES):
        draw_oam(sheet, prg, pal, n // 16 * 8, n & 0xFF, (n >> 8) << 2, n % 16 * 8, line_offset=0)
    _scaled(sheet, scale).save(os.path.join(outdir, 'sprite_tiles.png'))

    ptrs = frame_pointers(prg)
    first = {}
    lines = ['# frame  def    set  size   origin  tiles (tile/flip; +100 = H flip via tile+$100, v = V flip)']
    cells = []
    for f, p in enumerate(ptrs):
        a, oset, tiles, offs = frame_def(prg, f)
        img, org = render_frame(prg, f, pal)
        shared = ' same definition as %02X' % first[p] if p in first else ''
        first.setdefault(p, f)
        desc = ' '.join('--' if t == 0xFF else '%03X%s' % (t | (fl & 1) << 8, 'v' if fl & 2 else '')
                        for t, fl in tiles)
        if img is None:
            lines.append('%02X     %04X   %02X   empty%s' % (f, a, oset, shared))
            cells.append((f, None))
            continue
        img2 = _scaled(img, scale)
        img2.save(os.path.join(outdir, 'metasprites', 'frame_%02X.png' % f))
        lines.append('%02X     %04X   %02X   %2dx%-2d  %3d,%-3d %s%s'
                     % (f, a, oset, img.width, img.height, org[0], org[1], desc, shared))
        cells.append((f, img2))

    with open(os.path.join(outdir, 'metasprites.txt'), 'w') as fh:
        fh.write('\n'.join(lines) + '\n')

    cw = max(c[1].width for c in cells if c[1]) + 4
    ch = max(c[1].height for c in cells if c[1]) + 14
    cols = 16
    rows = (len(cells) + cols - 1) // cols
    cs = Image.new('RGB', (cols * cw, rows * ch), (48, 48, 56))
    d = ImageDraw.Draw(cs)
    for i, (f, img) in enumerate(cells):
        cx, cy = i % cols * cw, i // cols * ch
        d.rectangle([cx, cy, cx + cw - 1, cy + ch - 1], outline=(80, 80, 90))
        d.text((cx + 2, cy + 1), '%02X' % f, fill=(230, 230, 230))
        if img is not None:
            cs.paste(img, (cx + (cw - img.width) // 2, cy + 12 + (ch - 12 - img.height) // 2), img)
    cs.save(os.path.join(outdir, 'metasprites.png'))
    return len(ptrs)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--rom', default=os.path.join(V.ROOT, 'baserom.nes'))
    ap.add_argument('--out', default=os.path.join(V.ROOT, 'build', 'extracted', 'sprites'))
    ap.add_argument('--overlay', default='stage', choices=sorted(OVERLAYS),
                    help='palette written to PPU $3F00 (sprite colours $80-$8F)')
    ap.add_argument('--scale', type=int, default=1)
    a = ap.parse_args()
    prg = V.load_prg(a.rom)
    n = extract(prg, a.out, a.overlay, a.scale)
    print('%d sprite tiles and %d metasprite frames written to %s' % (SHEET_TILES, n, a.out))


if __name__ == '__main__':
    main()
