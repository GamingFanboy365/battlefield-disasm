_This page is generated from [`docs/unused.md`](https://github.com/GamingFanboy365/battlefield-disasm/blob/main/docs/unused.md); edit that file instead._

# Unused content

What the game contains but never uses, as far as the disassembly and the
recorded play show.  "Unused" here means one of:

* **unreferenced**: nothing in the program points at it (checked statically);
* **unreachable**: code that is referenced only from places that can never run
  (for example right after an unconditional `jmp`);
* **not reached**: reachable in principle but never touched in the recorded
  play ([coverage.md](Coverage-and-Tools)); these are listed separately because a
  longer or better player may reach them.

The machine-generated list of candidates is [unused_report.md](Unused-Candidates).
Game-play side effects of the leftovers are in [bugs.md](Bugs).

## Title screen and mode select

`Task_Title` (`3D:B4B5`) still draws a title screen and has a full menu, but the
release patches it out.  Every pass, `Title_Loop` (`3D:B51B`) does:

```
jsr TaskYield
lda #$10          ; pretend Start is held
sta JoyHeld
lda #$00
sta PPU_MASK      ; rendering off
jmp Title_NoSelect
```

so the screen is never shown and the game starts with menu entry 0 (one player).
The skipped code, `Title_Menu` (`3D:B52A`-`3D:B592`), lets Select move a cursor
(object `$0B`, Y = `$7F`/`$8F`/`$9F`) over three entries stored in `TitleCursor`
(`$07BB`):

| Entry | Meaning |
|---|---|
| 0 | 1 player |
| 1 | 2 players (alternating) |
| 2 | continue (only offered when `ContinueAvailable` is set) |

Replacing the 12 patch bytes at `3D:B51E` with `nop`s (the "Title screen" cheat
in `tools/cheats/battlefield.cfg`) brings the menu back.  The screen stays black,
because the title text strings at `3D:BA1C`-`3D:BA51` are all `$FF` (blank) in
this build, but the menu works: choosing entry 1 starts a working **two-player
game**, with a "2UP" score and the players taking turns (`Task_Game`,
`Game_TwoPlayers`, `3D:B6AA`).  None of this can be reached in the released game.

## Pause

Start does not pause the game.  `StageLoop_CheckPause` (`3E:DAB4`) loads
`JoyHeld` and then overwrites it with `lda #$00` before testing the Start bit,
so `StageLoop_Pause` (`3E:DAC4`) never runs.  That code is complete: it shows
the word **PAUSE** from the sprite template `PauseSprites` (`3F:E044`), suspends
tasks 6-`$1E`, plays sound 3 (an ADPCM sample heard nowhere else, see
[Unused sounds](#unused-sounds)) and waits for Start to be pressed and
released.

## Demo recorder

After the `jmp` that ends `StageLoop_Demo` (`3E:DA25`) sits `DemoRecord`
(`3E:DA49`), a debug routine that recorded joypad changes as (duration,
buttons) pairs to `$6FFE`/`$7000+DemoInputIndex`.  In the release that address
range is ROM (bank `$3B` at `$6000`), so it could not work even if reached.
The playback half reads from `StageScriptTable+1`, which does not look like
demo data; a demo game is never started in the recorded play.

## Unused code

| Address | Name | What it is |
|---|---|---|
| `3B:6034`-`604B` | `Adpcm_StopCh0`-`3` | stop one sample channel; no caller |
| `3B:60BA` | `Adpcm_StopChannel` | only reached from the four wrappers above |
| `3B:60DB` | `Adpcm_IsPlaying` | "is channel X playing"; no caller |
| `3B:613C` | | six stray bytes, not valid code |
| `3B:6183` | | `lda $4854 / rts` getter; no caller |
| `3C:8336` | `Map_GetMetatileAtObject` | map metatile under an object; no caller |
| `3C:83AE`-`8430` | `Unused_StepByDirection` | move a point 8 px by a joypad direction; ends in a broken jump to `$0004` (`TaskStatus+2`) |
| `3D:A606`-`A689` | `Inc16_ClearPtr` ... | 16-bit and decimal maths helpers; no caller |
| `3D:A774` | `HideScreenAndYield` | rendering off + yield |
| `3D:A77D` | `ShowScreen` | rendering on |
| `3D:A784` | `MovePoint8Way` | move and clamp a point in 8 directions |
| `3D:AE84`-`B024` | | several alternate entry points of the position helpers (with fractions, reverse direction, copy object to object) |
| `3E:C32F` | `IncSprListPtr` | 16-bit increment; no caller |
| `3E:C34C` | `UnusedIncPtr88` | two more increment helpers |
| `3E:DA49` | `DemoRecord` | see above |
| `3E:DAC4` | `StageLoop_Pause` | see above |
| `3B:651F` | `SndCpu_NullIrq` | sound-CPU `nop / rti` vectors (never taken) |

Smaller leftovers: single unreachable `jsr TaskYield` / `rts` bytes after
`jmp`s in banks `$3E`/`$3F`, and RAM variables that are written but never read
(`VramBufPtr` `$6B`, `DemoFinished` `$0383`, `VramLock` `$0723`,
`StageTimerDone` `$070C`).

## Unused data

| Address | What it is |
|---|---|
| `3D:BD1A` | text **"TODY'S TOP"** (sic), probably a "TODAY'S TOP" high-score label; no reference |
| `3D:B5E7` | 4 bytes, then `UnusedPalettes` (`3D:B5EB`-`B62A`): an exact copy of the stage palettes |
| `3C:9ADB` | metatiles `$5E`, `$5F`, `$83`, `$86` of `MetatileTiles` appear in no map screen |

## Unused sounds

From the sample table (`SampleTable`, `3B:6187`) and the sound streams
(`SoundStreams`, `3D:A419`):

| Sound | Sample | Status |
|---|---|---|
| `$03` | 0 (`$80000`-`$813BA`, 5050 bytes) | **unused**: only the disabled pause code (`StageLoop_PauseSuspendTasks`, `3E:DADD`) requests it, so this is the pause sound |
| `$0C` | 6 (`$A8989`-`$AA9F5`, 8300 bytes) | **never heard**: the stage-clear code (`StageClear_WaitMusic`, `3E:DF15`) requests `$0B`, `$0C` and `$0D` in a row, and `$0D` takes over sample channel 0 at once (only 2 bytes of sample 6 are ever fetched) |

Sound `$0F` (sample 9) is the "item collected" sound: played when a POW is
picked up, and also by the bonus plane's item, which was not collected in the
recorded play.

The APU streams of sounds 4, 6, `$0C` and `$0D` have no valid header, and sound
`$12` has no terminator (see [bugs.md](Bugs)).

## Unread ROM: another game's screen, sprites and samples

`$C0000`-`$E45D8` (about 145 KiB) is never read, no pointer in the program can
reach it, and none of it occurs anywhere else in the ROM.  It is complete,
working data for a **different VT369 game**: one full play screen with its
palettes, a set of sprites, and eight sound samples.  The data is generic, so
it does not identify that game.

| ROM | Contents |
|---|---|
| `$C0000`-`$CD3BF` | 8 bpp background tiles (847 tiles of 64 bytes) |
| about `$CE000`-`$D1077` | 4 bpp sprite tiles (32 bytes each, used as 16×16 sprites) |
| `$D2000`-`$D20E1` | background palette: 113 colours, 15-bit RGB |
| `$D20E2`-`$D24A1` | name table: 32 × 30 tile numbers, one full 256×240 screen |
| `$D24A2`-`$D24E1` | attribute table, used as bits 8-9 of the tile numbers |
| `$D24E2`-`$D2541` | sprite palettes: 3 × 16 colours, 15-bit RGB |
| `$D4000`-`$E45D8` | 8 ADPCM samples |

**The screen.**  Drawn with its own palette it is a complete play field.  A
frame of orange steel girders runs down both sides and across the bottom, with
ledges and ladders on each side.  Behind it is a sunny European town square: a
town hall with a clock tower, red roofs, street lamps, a balustrade with
flowers.  Two pipe-like shapes stand on the bottom girder.  Battle Field is
a sea-and-islands shooter and has nothing like it.

Battle Field itself uses NES-style 6-bit palette entries (e.g. `StagePalette`,
`3D:A5C6`).  This screen uses the VT369's direct-colour palette instead: 16-bit
little-endian words `0RRRRRGGGGGBBBBB`, an 8 bpp pixel value *v* selecting
colour *v*.  That bit order is how MAME (`ppu2c0x_vt.cpp`) and Furbtendulator
decode VT369 colours.  Swapping red and blue gives an orange sky, which
confirms it.  The attribute bits extending the tile number follow the NESdev
wiki's "VT02+ Video Modes" page.  Without them the picture comes out scrambled.

**The sprites.**  With the three sprite palettes they show a small character in
a red cap and blue clothes in several poses, digits 0-9, water drops, sparkles,
potted plants, fireballs, and the words **VICTORY** and **GAME OVER**.  The
"8 bpp tiles that look like text" mentioned in earlier versions of this page
were these 4 bpp letters read in the wrong format.

**The samples.**  `$D4000`-`$E45D8` is eight samples in exactly the format of
the game's own `SampleTable`: 25-byte frames, the last header `$FF`, stored back
to back.  The same chaining method reproduces all 15 boundaries of
`SampleTable`, and here it lands exactly on `$E45D8`.  Decoded with the VT369
ADPCM model they are clean audio.  Shuffled headers, misaligned frames or
random data decode as clipped noise instead.

| # | ROM | Frames | Length | Sounds like |
|---|---|---:|---:|---|
| 0 | `$D4000`-`$DBDFA` | 1290 | 7.7 s | rhythmic music loop |
| 1 | `$DBDFB`-`$DF63B` | 576 | 3.5 s | jingle: building chords, then a long fade |
| 2 | `$DF63C`-`$E0145` | 113 | 0.7 s | noise (rumble or crash) |
| 3 | `$E0146`-`$E05F6` | 48 | 0.3 s | impact or shot |
| 4 | `$E05F7`-`$E0804` | 21 | 0.1 s | short decaying tone (~500 Hz) |
| 5 | `$E0805`-`$E08E6` | 9 | 0.05 s | click or beep (~1.2 kHz) |
| 6 | `$E08E7`-`$E40C3` | 572 | 3.4 s | plucked melody, 13 notes in F major |
| 7 | `$E40C4`-`$E45D8` | 52 | 0.3 s | quiet tick |

Lengths are at about 8 kHz, the rate the reference emulator plays samples at
(see `Adpcm_Init`).  Samples 0-5 are normalised to the full 8-bit range, while
the game's own samples peak around 110.  This suggests a different encoder,
which fits the idea that they come from another project.

To look and listen:

```bash
python3 tools/render_unused_screen.py
```

```bash
python3 tools/export_samples.py
```

These write `build/unused_screen.png` and `build/samples/*.wav` (the 15 used
samples too).

## Graphics never fetched

Three blocks of tiles are never fetched, even in the recorded play of all 32
stages, and the program cannot fetch them: the tile base registers are fixed
(`$2012 = 0`, `$2016 = 4`), nothing writes `$2020-$2023`, and the attribute
byte the NMI builds for sprites never sets the tile bit that would reach
`$28000`.  All three are 8 bpp tiles (64 bytes, one byte per pixel) like the
graphics the game does use, and each comes with a copy in which tiles are
mirrored left-right, the same scheme as the used sprites (`$24000` is the
mirrored copy of `$20000`; the hardware picks the copy through the H-flip
bit).  Their palettes are not in the ROM, so what most of them show is not
known.  `tools/render_gfx.py --bpp 8` draws them in raw index colours.

| ROM | What it is |
|---|---|
| `$10000-$13FFF` | 256 tiles.  Tiles 0-38 are a complete font (0-9, A-Z, two dashes, `=`): the same glyphs in the same order as the sprite font at `$20000`, and 24 of them are pixel-identical to the background font with the same greys.  Tiles 39-255 are many-coloured art (205 colour numbers, up to 253) that matches no tile anywhere in the ROM. |
| `$14000-$17FFF` | that block again, with 94 of tiles 128-250 mirrored (88 exactly, 6 with small edits) and 34 non-symmetric tiles left as they were: a hand-made mirrored set, unlike the sprite copies where every tile is mirrored |
| `$18000-$1FFFF` | two more exact copies of `$10000-$13FFF` |
| `$28000-$28CFF` | 52 tiles with transparent (colour 0) borders, so probably sprites.  Their colour numbers first appear in strictly increasing order (0-237), i.e. they were converted with a 238-colour palette of their own, which is not in the ROM.  They match nothing else in the ROM. |
| `$2C000-$2CCFF` | `$28000` mirrored: 39 tiles mirrored exactly, the other 13 symmetric or empty |
| `$30000-$3FFFF` | exact copy of `$10000-$1FFFF` |

The font ties `$10000` to Battle Field's own development rather than to the
other game's data at `$C0000`, which shares no tile with it.  Drawing the
game's own maps with these tiles gives garbage, so it is not an older version
of the stage graphics.

The title palette block (`$40000`, used by `UploadTitlePalette`) is all zero:
restored, the title screen draws everything in black.

## Sprite leftovers

From `tools/extract_sprites.py` and the code/data log:

* **Sprite palettes do nothing.**  `ObjPalette` and `SprPaletteTable` give each
  sprite an NES palette number, but `CopyOamToDmaPage` drops those bits before
  the hardware sees them, and on the VT369 the pixel byte is the colour.  All
  five palette lists give identical sprites for all 199 frames.
* **Offset sets never used:** `SprOffsetTable` has 47 sets; no metasprite
  definition uses sets `$21`, `$23-$26` or `$2C` (33, 35-38 and 44).
* **Sprite tiles never used:** `$00F`, `$013`, `$014`, `$023`, `$026`,
  `$068-$06B` and `$153` are drawn in the ROM but used by no metasprite
  definition and never fetched in play.
* **Tile `$1E8`** is not the mirror image of `$0E8`, unlike every other tile
  of the mirrored set.
* **Frames not seen in play:** 67 of the 199 frame numbers were never read in
  the recorded play: `$0B`, `$0C`, `$0E`, `$0F`, `$18-$1F`, `$28-$2B`,
  `$30-$41`, `$47`, `$4D-$4F`, `$58-$5F`, `$68-$6F`, `$75-$78`, `$7E`, `$7F`,
  `$9F`, `$A9`, `$B2`, `$C2`, `$C4-$C6`.  Some are probably rare animation
  phases or scores, so this is not proof that they are unused; see
  `build/extracted/sprites/metasprites.png` after `make extract`.

## Not reached in play

Reachable but never seen in the recorded play (which, with an invincibility
cheat, plays through all 32 stages to the ending), so not confirmed as unused:

* `StageClear_Perfect`: the 100% hit-rate bonus;
* collecting the bonus plane's item (`Task_BonusPlane_Collected`, `3D:B49B`);
* `AddLoop` wrapping at 10 loops (see [bugs.md](Bugs)).
