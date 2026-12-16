"""Shared helpers for reading Battle Field's graphics and palettes (VT369).

Facts used here (see docs/graphics.md for the evidence):

* Colours are 16-bit little-endian words 0RRRRRGGGGGBBBBB; a 5-bit channel c
  becomes c*255//31 (the same scaling Furbtendulator uses, checked against its
  frame output).
* Palette RAM is PPU $3C00-$3FFF: 512 colours, background colours 0-255 at
  $3C00, sprite colours at $3E00.  The game fills it by DMA from bank $20.
* Background tiles are 8 bpp (one byte per pixel = colour index), 64 bytes per
  8x8 tile.  The tile's address is attr*$4000 + tile*64 + $2012*$8000, where
  attr is the tile's 2-bit attribute field.
* Sprite tiles are also 8 bpp 8x8, 64 bytes per tile, at $20000 + tile*64
  (read them with tile8).  Pixel byte b != 0 is sprite colour 256 + b (PPU
  $3E00 + 2b); 0 is transparent; there is no sprite palette number.  Tiles
  $100-$1FF are horizontally mirrored copies of $000-$0FF: the game's H flip
  selects tile + $100.  Colours 384-399 (b = $80-$8F) are overwritten by the
  32-byte NES-style palette LoadPalette writes to $3F00.  Details and the
  emulator check are in tools/extract_sprites.py.
"""
import hashlib, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHA1 = 'bc3faf961afef1b5c6df7a901b3b1634c2c1c78b'


def load_prg(path=None, check=True):
    """Return the 1 MiB PRG-ROM (header stripped)."""
    path = path or os.path.join(ROOT, 'baserom.nes')
    data = open(path, 'rb').read()
    if check and hashlib.sha1(data).hexdigest() != SHA1:
        raise SystemExit('%s is not the expected Battle Field ROM (SHA-1 %s)' % (path, SHA1))
    return data[16:]


def rgb555(word):
    """0RRRRRGGGGGBBBBB -> (r, g, b) 0-255."""
    return ((word >> 10 & 31) * 255 // 31, (word >> 5 & 31) * 255 // 31, (word & 31) * 255 // 31)


def read_palette(prg, offset, count=256):
    """`count` colours as RGB tuples from little-endian words at `offset`."""
    return [rgb555(prg[offset + 2 * i] | prg[offset + 2 * i + 1] << 8) for i in range(count)]


# Palette blocks in bank $20.  Each is a big-endian colour count followed by
# the colours; the game DMAs 512 bytes starting after the count word, so the
# colours past the count are whatever follows (unused by the graphics).
PALETTES = {
    'game': (0x40204, 250, 'gameplay, DMA set 0 to PPU $3C00 (background)'),
    'game_spr': (0x4083E, 250, 'gameplay, DMA set 2 to PPU $3E00 (sprites); same colours as game'),
    'title': (0x40002, 255, 'title screen, DMA set 6 to $3C00 and $3E00 (EnterTitlePalette); all colours are 0'),
}


def palette(prg, name, pad=True):
    off, n, _ = PALETTES[name]
    return read_palette(prg, off, 256 if pad else n)


def tile8(prg, addr):
    """8x8 tile, 8 bpp: list of 8 rows of 8 colour indexes."""
    return [list(prg[addr + y * 8:addr + y * 8 + 8]) for y in range(8)]


def tile4w(prg, addr):
    """16x8 tile, 4 bpp packed (low nibble left): 8 rows of 16 indexes.

    Not the format of this game's sprites (those are 8 bpp, see tile8)."""
    rows = []
    for y in range(8):
        r = []
        for b in prg[addr + y * 8:addr + y * 8 + 8]:
            r += [b & 15, b >> 4]
        rows.append(r)
    return rows


def tile4(prg, addr):
    """8x8 tile, 4 bpp packed (low nibble left): 32 bytes."""
    rows = []
    for y in range(8):
        r = []
        for b in prg[addr + y * 4:addr + y * 4 + 4]:
            r += [b & 15, b >> 4]
        rows.append(r)
    return rows


def blit(px, x0, y0, rows, pal, base=0, transparent=None, hflip=False, vflip=False):
    """Draw index rows onto a PIL pixel access object with colour pal[base+i]."""
    h = len(rows)
    for y in range(h):
        row = rows[h - 1 - y] if vflip else rows[y]
        w = len(row)
        for x in range(w):
            i = row[w - 1 - x] if hflip else row[x]
            if transparent is not None and i == transparent:
                continue
            px[x0 + x, y0 + y] = pal[base + i]


def word(prg, cpu_addr, bank_off):
    """Little-endian word at CPU address in a bank mapped with ROM offset bank_off."""
    o = cpu_addr + bank_off
    return prg[o] | prg[o + 1] << 8
