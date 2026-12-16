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
| `3C:83AE`-`8430` | `Unused_StepByDirection` | move a point 8 px by a joypad direction; ends in a broken jump to `$0004` |
| `3D:A606`-`A689` | `Inc16_ClearPtr` ... | 16-bit and decimal maths helpers; no caller |
| `3D:A704` | `CalcStageKillPercent` | hit rate of the current stage (the game only shows the total) |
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

## Unread ROM

`$C0000`-`$E45D8` (about 145 KiB) is never read and no pointer in the program
can reach it.  Rendered as graphics it contains:

* `$C0000`-about `$CD000`: an **8 bpp background picture** stored tile by tile in
  screen order: a town of buildings, roofs and walls.  Nothing like it appears
  in the game, whose stages are sea and islands;
* about `$CD000`-`$D2000`: **4 bpp sprite-like tiles** (debris, sparks, parts of
  vehicles) and some 8 bpp tiles that look like text;
* `$D2000`-`$E45D8`: high-entropy data with the same statistics as the ADPCM
  samples, but no frame structure was found.

None of these bytes occur anywhere else in the ROM.  They are most likely
left over from another game built on the same hardware.  To look at them:

```bash
python3 tools/render_gfx.py --bpp 8 --cols 32 0xC0000 0xCD000 build/town.png
```

The graphics blocks at `$10000`-`$1FFFF` (and their copy at `$30000`) and bank
`$16` (`$2C000`) were not fetched in the recorded play either; they are left
under "not reached" until longer play (later stages, the boss, the ending)
has been recorded.

## Not reached in play

Reachable but never seen in the recorded play (which, with an invincibility
cheat, now reaches about the eighth stage, including stage clears, the boss
and the bonus plane), so not confirmed as unused:

* `StagePaletteAlt` (`3D:A5A8` path): the palette of the last four stages;
* `StageClear_Ending` (`3E:DF56`): the "CONGRATULATION" screen after the last stage;
* `StageClear_Perfect`: the 100% hit-rate bonus;
* collecting the bonus plane's item (`Task_BonusPlane_Collected`, `3D:B49B`);
* `AddLoop` wrapping at 10 loops (see [bugs.md](Bugs)).
