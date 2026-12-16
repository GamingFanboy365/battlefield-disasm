# Battle Field disassembly wiki

**Battle Field** is a vertical-scrolling World War II air combat shooter for VT369
famiclone hardware (the plug-and-play / handheld systems built around V.R.
Technology's "OneBus" chips).  You fly a fighter off an aircraft carrier over the
sea and islands, shooting down waves of enemy planes.

The design follows Capcom's *1942* (1984) closely: the stage counter counts *down*
from `LAST 32 STAGE`, as 1942's 32 stages do; the HUD's `R` counter starts at 3,
which matches 1942's three evasive rolls (its exact rule here is still to be
confirmed in the code); and a results screen reports `SHOOTING DOWN` and a hit
`PERCENTAGE`, as 1942 does after each stage.  The program itself is written for the
VT369 and uses its enhanced modes (8-bit-per-pixel backgrounds, ADPCM sample sound).

This wiki documents the game and its disassembly.  It is a folder of plain
Markdown pages in the repository; start here or at the [index](README.md).  The disassembly rebuilds a
byte-identical ROM; see [Building](Building.md).

## Pages

- [Building](Building.md): assembling the disassembly
- [Hardware](Hardware.md): VT369, Cube Tech opcode scrambling, banking, DMA
- [Graphics and Extraction](Graphics-and-Extraction.md): tile, palette, map and sprite formats; extracting them with `make extract`
- [ROM Map](ROM-Map.md): what is where in the 1 MiB ROM
- [Program Structure](Program-Structure.md): boot, NMI, the task scheduler, the main game flow
- [RAM Map](RAM-Map.md): RAM variables
- [Routine Index](Routine-Index.md): every named routine
- [Unused Content](Unused-Content.md): the disabled title screen and other leftovers
- [Bugs](Bugs.md): bugs and oddities in this release, including a softlock after game over
- [Unused Candidates](Unused-Candidates.md): the generated list of unused-content leads
- [Coverage and Tools](Coverage-and-Tools.md): how code was told from data; the emulator patch
- [Progress](Progress.md): how the completion percentage is measured
- [Contributing](Contributing.md): naming things and regenerating the sources

## Quick facts

| | |
|---|---|
| ROM size | 1 MiB PRG, no CHR (tiles are read from PRG by the PPU) |
| Header | NES 2.0, mapper 256 submapper 13 (Cube Tech), VT369, NTSC |
| Code | 48 KiB in six 8 KiB banks (`$3A`-`$3F`) |
| Graphics | 8 bpp background and sprite tiles, 15-bit colour palettes |
| Sound | VT369 ADPCM samples (`$80000`-`$BD3D7`) |
| Game loop | 16 cooperative tasks, logic at 20 Hz |

## Sources

- 1942 background: [Arcade Museum: 1942](https://arcade-museum.com/Videogame/1942--capcom),
  [StrategyWiki: 1942/Gameplay](https://strategywiki.org/wiki/1942/Gameplay),
  [Wikipedia: 1942 (video game)](https://en.wikipedia.org/wiki/1942_(video_game))
- Hardware: see [Hardware](Hardware.md)
