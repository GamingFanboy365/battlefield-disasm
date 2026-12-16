# How the program works

An overview of the program's structure.  Routine-level detail is in the comments of
`src/bank_*.s` and in the generated [routine index](routines.md); RAM is in the
[RAM map](ram_map.md).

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

| Slot | Entry | Role (as far as identified) |
|---|---|---|
| `$02` | `3D:B4B5` | title / game flow (see below) |
| `$04` | `3D:B62B` | |
| `$06` | `3E:C1C1` | builds the sprite list from the object tables |
| `$08` | `3E:CE61` | |
| `$0A`-`$18` | `3F:EA05` ... `3F:EB41` | |
| `$1A` | `3D:B22B` | |
| `$1C` | `3D:B35F` | |
| `$1E` | `3D:B3DE` | |

## NMI

`NMI` (`3D:BDFC`) saves A/X/Y and, unless `NmiMode` is 1, runs `NMI_Game`:

1. sprite DMA from RAM page `$0A` (VT369 DMA, 256 bytes to `$2004`);
2. if `VramBufPending`, copies the `VramBuf` list (address, count, bytes) to the PPU;
3. streams one 32-byte nametable row from `RowSrcPtr` to `RowVramAddr` (the
   vertical scroll feeds new rows in this way);
4. writes the backdrop colour, scroll and `PPU_CTRL`/`PPU_MASK` shadows;
5. switches to a private stack, calls `3D:A0EA` (not yet identified) and
   `ReadJoypads`, increments `FrameCounter` and counts down the timers of
   sleeping tasks, waking those that reach zero.

`NmiMode = 1` selects `NMI_Alt` (`3F:FE1F`), used while graphics are re-uploaded.

## Title screen (disabled)

Task 2 (`3D:B4B5`) is the title screen and mode select, but this release skips
it: each pass the loop at `3D:B51B` stores `$10` (Start) into `JoyHeld`, turns
rendering off and jumps over the menu code, so the game starts at once.  The
menu code is still there; see [unused.md](unused.md#title-screen-and-mode-select).
