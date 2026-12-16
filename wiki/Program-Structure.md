_This page is generated from [`docs/program.md`](https://github.com/GamingFanboy365/battlefield-disasm/blob/main/docs/program.md); edit that file instead._

# How the program works

An overview of the program's structure.  Routine-level detail is in the comments of
`src/bank_*.s` and in the generated [routine index](Routine-Index); RAM is in the
[RAM map](RAM-Map).

## Boot

1. **`Reset`** (`3F:FDA3`) turns the Cube Tech opcode scrambling off (`$4169 = 1`),
   silences the APU, puts the VT369 in its enhanced modes (8 bpp background, CPU
   ×3 speed, ROM at `$6000`) and pages in banks `$3A`/`$3D`/`$3B`.
2. If RAM `$0FFF` is not `$55` (power-on), it calls **`VT369_InitHardware`** in
   bank `$3A` (`$8000`) and sets `$410B`/`$4165`/`$41B4`.
3. It calls the bank `$3B` code at `$60E2` and `$6000` (A = 4), pages bank `$3C`
   into `$8000` for good, and jumps to **`GameStart`** (`3D:BD5C`).
4. `GameStart` waits for vertical blank, clears RAM unless the warm-boot
   signature `$55 $AA` is at `WarmBootSig`, resets the PPU shadows, the sprite
   buffer and the row streamer, starts tasks 6 and 2, and enters the scheduler.

The IRQ vector also points at `GameStart`; IRQs are never enabled.

## Tasks

The game is written as up to 16 cooperative **tasks** (slots `$02`-`$20`, step 2),
each with its own stack area in page 1:

| RAM (indexed by slot) | |
|---|---|
| `TaskStatus` `$02,x` | `$80` runnable, `$C0` sleeping, `$00` free |
| `TaskSP` `$03,x` | saved stack pointer |
| `TaskTimer` `$22,x` | 16-bit sleep counter, counted down by the NMI |
| `TaskSaveX/Y` `$42,x`/`$43,x` | saved X and Y |

| Routine | |
|---|---|
| `TaskStart` (A = slot) | start a task at `TaskEntry[slot]` unless it is running |
| `TaskYield` | let the other tasks run, resume next pass |
| `TaskSleep` (`SleepFrames`) | wait a number of frames |
| `TaskExit` | end the current task (never returns) |
| `TaskKill` (A = slot) | stop another task |

The **`Scheduler`** (`3E:C0B7`) gives every runnable task one turn, then waits
until `FrameCounter` reaches 3 and starts the next pass, so the game logic runs at
20 Hz while the NMI runs at 60 Hz.

Task entry points (`TaskEntry`, `3E:C1A1`):

| Slot | Entry | Name | Role |
|---|---|---|---|
| `$02` | `3D:B4B5` | `Task_Title` | title screen (menu patched out), then starts task 4 |
| `$04` | `3D:B62B` | `Task_Game` | one game: lives, stages (`RunStage`, `3E:D598`), game over |
| `$06` | `3E:C1C1` | `SpriteTask` | builds `SpriteList` and the sprite buffer at `$0200` |
| `$08` | `3E:CE61` | `PlayerTask` | the player's plane (object 0) and the side fighters (1, 2) |
| `$0A`-`$18` | `3F:EA05` ... `3F:EB41` | `EnemyTask0`-`7` | enemies, objects `$0E`-`$15`; `EnemyTask0` also runs the boss |
| `$1A` | `3D:B22B` | `Task_PlayerShots` | player shots, objects `$0B`-`$0D` |
| `$1C` | `3D:B35F` | `Task_EnemyShots` | enemy shots, objects 3-`$0A` |
| `$1E` | `3D:B3DE` | `Task_BonusPlane` | bonus target, object `$18` (after 200 kills, then every 150) |

## Objects

Moving things are **objects**: 25 slots whose properties are stored as parallel
tables of 25 bytes (`ObjFlags` `$048E`, `ObjScreenY`, `ObjScreenX`, `ObjFrame`,
`ObjPalette`, `ObjDir`, world position `ObjYHi/Lo/Frac` and `ObjXHi/Lo/Frac`,
`ObjSpeed`, `ObjType`, `ObjVar`, a target point and `ObjTimer`; see the
[RAM map](RAM-Map)).  Slot 0 is the player, 1-2 the side fighters, 3-`$0A`
enemy shots, `$0B`-`$0D` player shots, `$0E`-`$15` enemies and `$18` the bonus
item.  `SpriteTask` turns every object with `ObjFlags` bit 7 into an entry of
`SpriteList` and expands it into hardware sprites via the metasprite table.

## Stages

`ScrollScreen` (`$03A1`) counts down as the map scrolls (one per 240 lines); its
top five bits are the stage number (`$1F` = first of 32 stages, counting down as
in 1942), its low three bits the screen inside the stage.  The map is built from
the screen tables in bank `$3C` (`StageScreenTable`, `MapScreen00`-`16`) made of
16×16 metatiles (`MetatileTiles`).  `StageLoop` (`3E:D7A9`) runs once per pass:
controls, power-ups, the boss sequence (`BossState`) and the end of the stage
(`StageClear`, `3E:DC96`: landing, hit-rate results, bonus).

After the 32nd stage `StageClear_Ending` (`3E:DF56`) clears the screen,
prints "CONGRATULATION", waits 30 frames, sets the lives to 0, removes the
continue and ends the game as if the last life had been lost, so the game
over screen follows and the game starts again from the first stage.  The
last four stages use `StagePaletteAlt`.

## Sound

Two engines are used side by side:

* **APU engine** in bank `$3D` (`Sound_Update`, `3D:A0EA`, called from the NMI):
  sound numbers `$00`-`$16`, streams in `SoundStreams` (`3D:A419`).
* **ADPCM sample player** in bank `$3B` (`Adpcm_*`): 15 samples in ROM
  `$80000`-`$BD3D7` (`SampleTable`, `3B:6187`), played by the VT369's sound CPU,
  whose program is uploaded by the bank `$3B` code.  Requests for some sound
  numbers are routed to samples by `3F:FF74`.

## NMI

`NMI` (`3D:BDFC`) saves A/X/Y and, unless `NmiMode` is 1, runs `NMI_Game`:

1. sprite DMA from RAM page `$0A` (`CopyOamToDmaPage` copies the buffer at `$0200` there) (VT369 DMA, 256 bytes to `$2004`);
2. if `VramBufPending`, copies the `VramBuf` list (address, count, bytes) to the PPU;
3. streams one 32-byte nametable row from `RowSrcPtr` to `RowVramAddr` (the
   vertical scroll feeds new rows in this way);
4. writes the backdrop colour, scroll and `PPU_CTRL`/`PPU_MASK` shadows;
5. switches to a private stack, calls `Sound_Update` (`3D:A0EA`) and
   `ReadJoypads`, increments `FrameCounter` and counts down the timers of
   sleeping tasks, waking those that reach zero.

`NmiMode = 1` selects `NMI_Title` (`3F:FE1F`), set by `EnterTitlePalette` for the
title screen: it hides all sprites and then runs `NMI_Game`.

## Title screen (disabled)

Task 2 (`3D:B4B5`) is the title screen and mode select, but this release skips
it: each pass the loop at `3D:B51B` stores `$10` (Start) into `JoyHeld`, turns
rendering off and jumps over the menu code, so the game starts at once.  The
menu code is still there; see [unused.md](Unused-Content#title-screen-and-mode-select).
