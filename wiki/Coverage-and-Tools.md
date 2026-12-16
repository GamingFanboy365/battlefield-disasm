_This page is generated from [`docs/coverage.md`](https://github.com/GamingFanboy365/battlefield-disasm/blob/main/docs/coverage.md); edit that file instead._

# Coverage (code/data log)

`coverage/merged.cdl.gz` records, for every byte of the ROM, how the console used
it while the game was played in an emulator.  `tools/disasm.py` uses it to tell
code from data, and the unused-content analysis ([unused.md](Unused-Content)) uses it to
find what the game never touches.

## Format

Uncompressed, the file is `2 × 1048576` bytes:

1. one flag byte per ROM byte

   | Bit | Meaning |
   |---|---|
   | `$01` | fetched as an opcode by the main CPU |
   | `$02` | read by the main CPU as data (includes operand bytes and the 6502's dummy reads) |
   | `$04` | fetched by the PPU as pattern (tile) data |
   | `$08` | read by the VT369 fast DMA (graphics/nametable uploads) |
   | `$10` | read by the sound hardware as ADPCM sample data |
   | `$20` | read by the sprite DMA |

2. one window byte per ROM byte: bit *n* set = the CPU read it while it was
   mapped at `$n×$2000` (so bank `$3D` shows bit 5, `$A000`).

## Recording more

The emulator is **Furbtendulator** built for Linux (`furb_cli`, the headless
build).  `tools/patch_cdl.py` adds the logger to a copy of its source:

```bash
python3 tools/patch_cdl.py /path/to/Furbtendulator-src/src-main/src/OneBus_VT369.cpp
```

```bash
python3 build.py --no-gui
```

Then run the game with `FURB_CDL` set; on exit the log is OR-ed into that file:

```bash
FURB_CDL=new.cdl build/furb_cli baserom.nes --frames 30000 --input "$(python3 tools/randplay.py 1 30000)" --no-save
```

`tools/randplay.py SEED FRAMES` writes a random-play input script (random
directions, auto-fire, occasional bombs/Start).  Merge logs and recompress:

```bash
python3 tools/cdlmerge.py merged.cdl new.cdl old.cdl
```

```bash
gzip -9 -c merged.cdl > coverage/merged.cdl.gz
```

then `make disasm && make && make progress`.

## What the current log covers

* eight 30,000-frame random-play sessions (about 8 minutes each) and a short
  start-up run;
* four 24,000-frame sessions with the disabled title menu restored (a cheat
  that removes the forced Start at `3D:B51E`, see [unused.md](Unused-Content))
  choosing each menu option, which covers the menu and the two-player mode.
  The cheat's own bytes (`3D:B51E-B529`) were masked out of the merged log;
* eight 60,000-frame sessions with the "Infinite lives" cheat (RAM only);
* five 80,000-120,000-frame and two 340,000-frame sessions with the
  "Invincible" cheats, which skip the two `jmp PlayerHit` at `3E:CFCB` and
  `3E:D015`.  The long ones play all 32 stages through to the ending
  ("CONGRATULATION"), with stage clears, results screens, bosses and the bonus
  plane.  The patched jumps keep their opcode, so the log stays valid.

The cheats are in `tools/cheats/battlefield.cfg`; the input scripts come from
`tools/randplay.py` (seeds 1-8, 21-28, 41-48).  Anything that needs precise
play (a 100% hit rate, collecting the bonus plane's item) is still missing; every `[static]`
instruction in the sources is a candidate for more play-testing before it is
called unused.
