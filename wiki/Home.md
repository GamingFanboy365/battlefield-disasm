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

This wiki documents the game and its disassembly.  The disassembly rebuilds a
byte-identical ROM; see [[Building]].

## Pages

- [[Building]]: assembling the disassembly
- [[Hardware]]: VT369, Cube Tech opcode scrambling, banking, DMA
- [[ROM Map]]: what is where in the 1 MiB ROM
- [[Program Structure]]: boot, NMI, the task scheduler, the main game flow
- [[RAM Map]]: RAM variables
- [[Routine Index]]: every named routine
- [[Unused Content]]: the disabled title screen and other leftovers
- [[Bugs]]: bugs and oddities in this release, including a softlock after game over
- [[Unused Candidates]]: the generated list of unused-content leads
- [[Coverage and Tools]]: how code was told from data; the emulator patch
- [[Progress]]: how the completion percentage is measured

## Quick facts

| | |
|---|---|
| ROM size | 1 MiB PRG, no CHR (tiles are read from PRG by the PPU) |
| Header | NES 2.0, mapper 256 submapper 13 (Cube Tech), VT369, NTSC |
| Code | 48 KiB in six 8 KiB banks (`$3A`-`$3F`) |
| Graphics | 8 bpp background tiles, 4 bpp sprites |
| Sound | VT369 ADPCM samples (`$80000`-`$BD3D7`) |
| Game loop | 16 cooperative tasks, logic at 20 Hz |

## Sources

- 1942 background: [Arcade Museum: 1942](https://arcade-museum.com/Videogame/1942--capcom),
  [StrategyWiki: 1942/Gameplay](https://strategywiki.org/wiki/1942/Gameplay),
  [Wikipedia: 1942 (video game)](https://en.wikipedia.org/wiki/1942_(video_game))
- Hardware: see [[Hardware]]
