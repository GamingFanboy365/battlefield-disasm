_This page is generated from [`docs/graphics.md`](https://github.com/GamingFanboy365/battlefield-disasm/blob/main/docs/graphics.md); edit that file instead._

# Graphics, palettes and maps

How Battle Field stores what it draws, and how to extract it.  Every claim
here was checked against Furbtendulator's VT369 renderer
(`src-main/src/OneBus_VT369.cpp`) and against frames it rendered from save
states; [hardware.md](Hardware) has the register settings.

## Extracting everything

```
make extract                      # = python3 tools/extract_all.py
```

writes to `build/extracted/` (gitignored: the files are derived from the ROM
and must not be committed):

| Folder | Tool | Contents |
|---|---|---|
| `maps/` | `tools/extract_maps.py` | palettes (`.png` swatch, GIMP `.gpl`, JASC `.pal`), the 256 background tiles, the 256 metatiles, the 23 screen layouts, the 32 stage maps and a sheet of all stages |
| `sprites/` | `tools/extract_sprites.py` | the sprite tiles and every metasprite frame |
| `samples/` | `tools/export_samples.py` | the 23 ADPCM samples as WAV |
| `unused/` | `tools/render_unused_screen.py` | the other game's screen at `$C0000` ([unused.md](Unused-Content)) |

Each tool also runs on its own with `--rom` and `--out`.  `tools/vt369.py`
holds the shared decoding (colours, tile formats, palette locations).

## Colours and palettes

Palette RAM is PPU `$3C00-$3FFF`: 512 colours of two bytes each,
little-endian `0RRRRRGGGGGBBBBB`.  A 5-bit channel `c` is shown as
`c * 255 / 31`, which reproduces the emulator's RGB output exactly.  Entries
0-255 are the background colours, 256-511 the sprite colours.

Bank `$20` (`$40000-$41FFF`) holds three palette blocks, each a big-endian
colour count followed by the colours:

| ROM | Count | Used for | Loaded by |
|---|---|---|---|
| `$40000` (colours from `$40002`) | 255 | title screen; every colour is `$0000` (black) | `UploadTitlePalette`, to `$3C00` and `$3E00` |
| `$40202` (colours from `$40204`) | 250 | gameplay, background | `SetupGameVideo`, to `$3C00` |
| `$4083C` (colours from `$4083E`) | 250 | gameplay, sprites (same colours) | `SetupGameVideo`, to `$3E00` |

`DmaToPpu` always copies 512 bytes, so colours past the count are filled with
whatever follows; the background tiles use colours 0-249 only.

After each gameplay block comes a name table that nothing reads (`$403F8`,
1024 tile numbers counting 0-255 four times with attribute bytes between
the screen halves; `$40A32`, 512 tile numbers).  They look like converter
output that was included with the palettes.

`LoadPalette` (`3D:A5B0`) still writes an NES-style 32-byte palette
(`StagePalette`, `StagePaletteAlt` in the last four stages, `TitlePalette`)
to `$3F00`.  In this video mode that address is palette RAM entries 384-399,
which are sprite colours `$80-$8F`, so the bytes are read as 15-bit colours:
`$02,$12` becomes colour `$1202`, and so on.  Many sprite tiles use those
colour numbers, and frames rendered with the ROM palette alone differ from
the emulator in 6-90 pixels; with `StagePalette` laid over them every frame
matches.  The background never uses them.  In the last four stages `StagePaletteAlt` changes sprite colours `$81`, `$82`, `$89`.

## Background tiles

8 bits per pixel: 64 bytes per 8×8 tile, one byte per pixel, each byte a
colour number (0-255).  The tile for name-table byte `t` with attribute `a`
is at ROM `a × $4000 + t × 64` (`$2012 = 0`).  The 16 KiB at `$00000-$03FFF`
is stored four times, so all four attribute values give the same tile, and
the attribute data the map code keeps up to date (`MetatilePalettes`,
`Map_UpdateAttribute`) has no visible effect.  The 256 tiles include the font
(digits and the letters the game prints).

## Metatiles and maps

All in bank `$3C` (see `src/bank_3c.s`):

- `MetatileTiles` (`3C:9ADB`): 256 metatiles of 16×16 pixels, four tile
  numbers each (top-left, top-right, bottom-left, bottom-right).
- `MapScreen00`-`16` (`3C:854B`): 23 screen layouts of 240 bytes, 15 rows of
  16 metatile numbers from the top.
- `StageScreenTable` (`3C:844B`): the layout of each of the 256 map screens,
  8 per stage.  The map scrolls down, so the first screen of a stage is at the
  bottom; every stage starts on layout `$00`, the aircraft carrier.

`tools/extract_maps.py` stacks each stage's eight screens with screen 0 at
the bottom.  The result was compared with a frame from stage 29: apart from
sprites and the row being streamed in, every pixel matches.

## Sprites

All checked against the emulator: 103 frames of recorded play (from power-on,
since the emulator's save states do not keep `$2012-$2017`), 80,025 sprite
pixels, every one the right colour, and the OAM rebuilt from `SpriteList`
equal byte for byte to the game's.

- **Tiles**: 8×8 pixels, 8 bpp, 64 bytes, at `$20000 + tile × 64`.  The
  tile number is OAM byte 1 plus attribute bits 2-4 as bits 8-10.
- **Colour**: pixel byte 0 is transparent; any other byte `b` is sprite
  colour `256 + b` (PPU `$3E00 + 2b`).  There is no palette number.
- **Flips**: `DrawMetasprites` puts the definition's flip bits into OAM
  attribute bits 6 (H) and 7 (V); `CopyOamToDmaPage` then moves bit 6 to bit
  2 and drops bits 0, 1 and 5.  A horizontal flip therefore picks tile
  `+$100`: tiles `$100-$1FF` (`$24000`) are ready-mirrored copies of
  `$000-$0FF`, all except `$1E8`, which is different art.  Vertical flips
  are done by the hardware.
- **Order**: a sprite appears one line below its OAM Y; lower-numbered
  sprites and the first tile of a metasprite are in front.
- **Reachable tiles**: `$000-$1FF` only.  `$200-$233` (`$28000`) would need
  attribute bit 3, which nothing sets (see [unused.md](Unused-Content#graphics-never-fetched)).

Metasprites (bank `$3E`): `MetaspriteTable` (`3E:C35C`) has 199 frame
numbers pointing to 179 definitions (count, offset set, then a tile number
and flip bits per tile; tile `$FF` = no sprite).  `SprOffsetTable`
(`3E:CC05`) gives each tile's signed X and Y offset.  `ObjPalette` and
`SprPaletteTable` only produce attribute bits 0-1, which the NMI copy
throws away, so they have no visible effect (all five values give identical
hardware sprites for all 199 frames): another NES leftover.

`tools/extract_sprites.py` writes the tile sheet, one PNG per frame, a
contact sheet and `metasprites.txt` (definition address, offset set, tiles,
size and the object's origin within each PNG).  `--overlay stage|alt|title|none`
chooses which `LoadPalette` palette covers colours 384-399.
