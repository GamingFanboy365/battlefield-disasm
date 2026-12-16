_This page is generated from [`docs/rom_map.md`](https://github.com/GamingFanboy365/battlefield-disasm/blob/main/docs/rom_map.md); edit that file instead._

# ROM map

The ROM is 1 MiB of PRG (no CHR), seen here as 128 banks of 8 KiB.  "Used" is
the share of bytes the recorded play touched (see [coverage.md](Coverage-and-Tools)).

| ROM | Banks | Contents | Used |
|---|---|---|---:|
| `$00000-$0FFFF` | `$00-$07` | background graphics, 8 bpp; one 16 KiB block stored four times | 24% (the first copy) |
| `$10000-$1FFFF` | `$08-$0F` | never fetched: 256 8 bpp tiles (a font, then art whose palette is not in the ROM) stored four times; the second copy has tiles mirrored ([unused.md](Unused-Content#graphics-never-fetched)) | 0% |
| `$20000-$29FFF` | `$10-$14` | sprite tiles, 8 bpp: `$20000` and its mirrored copy `$24000` (fetched); `$28000-$28CFF` never fetched (52 tiles, palette not in the ROM) | 35% |
| `$2A000-$2BFFF` | `$15` | empty (`$00`) | |
| `$2C000-$2DFFF` | `$16` | never fetched: `$28000-$28CFF` mirrored | 0% |
| `$2E000-$2FFFF` | `$17` | empty | |
| `$30000-$3FFFF` | `$18-$1F` | exact copy of `$10000-$1FFFF` | 0% |
| `$40000-$41FFF` | `$20` | three 15-bit palettes uploaded by DMA (`DmaToPpu`: game `$40204`, its sprite copy `$4083E`, title `$40002`, all zero), each after a colour-count word; two never-read name tables (`$403F8`, `$40A32`) between them; see [graphics.md](Graphics-and-Extraction) | 19% |
| `$42000-$73FFF` | `$21-$39` | empty | |
| `$74000-$75FFF` | `$3A` | code: power-on VT369 setup (rest of the bank is `$00`) | |
| `$76000-$77FFF` | `$3B` | code at `$6000`: ADPCM sample player and the sound-CPU program it uploads | |
| `$78000-$7FFFF` | `$3C-$3F` | code at `$8000-$FFFF`; vectors at `$7FFFA` | |
| `$80000-$BD3D7` | `$40-$5E` | VT369 ADPCM samples | 51% |
| `$BD3D8-$BFFFF` | `$5E-$5F` | empty | |
| `$C0000-$D1FFF` | `$60-$68` | **never read**: another game's 8 bpp screen tiles and 4 bpp sprite tiles, see [unused.md](Unused-Content#unread-rom-another-games-screen-sprites-and-samples) | 0% |
| `$D2000-$D2541` | `$69` | **never read**: that screen's palettes (15-bit RGB), name and attribute table | 0% |
| `$D4000-$E45D8` | `$6A-$72` | **never read**: 8 ADPCM samples in the game's own format | 0% |
| `$E45D9-$FFFFF` | `$72-$7F` | empty | |

Notes

- The repeated blocks look like the result of padding each graphics set to the
  address alignment the VT369 tile addressing wants; only one copy of each is
  addressed by the game.
- Code banks are mapped as described in [hardware.md](Hardware).  Bank `$3A`
  is paged into `$8000` only during power-on; everything after uses bank `$3C`.
- The authoritative list used by the build is `tools/romlayout.py`; per-bank
  identification percentages are in [PROGRESS.md](Progress).
