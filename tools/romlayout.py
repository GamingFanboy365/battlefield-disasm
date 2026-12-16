"""ROM layout of Battle Field (1 MiB PRG, no CHR; graphics and samples live in PRG).

Every 8 KiB bank of the ROM is one of
  code   disassembled into src/bank_XX.s
  blank  all $00, emitted as .res
  asset  copied from the base ROM into assets/ by tools/extract_assets.py and
         included with .incbin (graphics, ADPCM samples, unidentified data)

KIND describes what the bytes are, as far as is known (see docs/rom_map.md).
"""

BANK_SIZE = 0x2000
NUM_BANKS = 0x80

CODE = {0x3A, 0x3B, 0x3C, 0x3D, 0x3E, 0x3F}

# (first bank, last bank, kind, folder, description)
REGIONS = [
    (0x00, 0x07, 'gfx',     'gfx',   '8bpp background graphics (one 16 KiB block stored four times)'),
    (0x08, 0x0F, 'gfx',     'gfx',   'never fetched: 8bpp tiles (font + art without palette), 4 copies, the 2nd partly mirrored'),
    (0x10, 0x14, 'gfx',     'gfx',   '8bpp sprite tiles ($20000, mirrored copy $24000); $28000-$28CFF never fetched'),
    (0x15, 0x15, 'blank',   None,    'empty'),
    (0x16, 0x16, 'gfx',     'gfx',   'never fetched: mirrored copy of $28000-$28CFF'),
    (0x17, 0x17, 'blank',   None,    'empty'),
    (0x18, 0x1F, 'gfx',     'gfx',   'never fetched: exact copy of banks $08-$0F'),
    (0x20, 0x20, 'data',    'data',  '15-bit palettes read by DMA (game $40204, sprite copy $4083E, title $40002, all zero) and two never-read name tables'),
    (0x21, 0x39, 'blank',   None,    'empty'),
    (0x3A, 0x3F, 'code',    None,    '6502 program'),
    (0x40, 0x5E, 'sound',   'sound', 'VT369 ADPCM sample data'),
    (0x5F, 0x5F, 'blank',   None,    'empty'),
    (0x60, 0x68, 'gfx', 'unused_gfx', "never read: another game's screen (8bpp tiles $C0000-$CD3BF) and 4bpp sprite tiles (see docs/unused.md)"),
    (0x69, 0x69, 'data', 'unused_data', 'never read: palettes, name and attribute table of that screen ($D2000-$D2541)'),
    (0x6A, 0x72, 'sound', 'unused_sound', 'never read: 8 ADPCM samples, $D4000-$E45D8 (see docs/unused.md)'),
    (0x73, 0x7F, 'blank',   None,    'empty'),
]


def bank_info(b):
    for s, e, kind, folder, desc in REGIONS:
        if s <= b <= e:
            return kind, folder, desc
    raise KeyError(b)


def asset_path(b):
    kind, folder, desc = bank_info(b)
    if kind in ('code', 'blank'):
        return None
    return 'assets/%s/bank_%02x.bin' % (folder, b)
