_This page is generated from [`docs/bugs.md`](https://github.com/GamingFanboy365/battlefield-disasm/blob/main/docs/bugs.md); edit that file instead._

# Bugs and oddities

Defects found while disassembling, from serious to cosmetic.  "Seen" means it
happened in the recorded play; the others follow from the code alone.

## Softlock after game over with A held (seen)

After a game over the program goes back to `Task_Title`.  There the patched
title loop (see [unused.md](Unused-Content#title-screen-and-mode-select)) forces
Start on every pass, and `Title_CheckStart` (`3D:B593`) then does:

```
lda PlayerButtonLatch
bne Title_Blink        ; still latched: don't start yet
jmp Title_StartGame
```

In the original design `PlayerButtonLatch` (`$0388`) worked as a "button still
held" latch, cleared by `Title_NoStart` once Start was released.  Because the
patch makes Start look held forever, `Title_NoStart` never runs.  If the latch
was not zero when the last life was lost (bit 0 = A, the loop button, was held),
the game never starts again.  Every pass also calls `UploadGameGraphics`, so the
screen shows garbage (a repeated text tile and the plane sprite) and the
program loops for ever.

Reproduced in the recorded play: the run that held A at the moment of the last
death stayed stuck with `$0388 = $01`; the same run with the inputs cut a few
seconds before the game over restarted normally.  The same happened after
the ending in a full 32-stage run: the ending sets the lives to 0, and A was
held at that moment.  **Workaround:** release all
buttons before the last life is lost, or reset.

## Pause does not work

`StageLoop_CheckPause` (`3E:DAB4`) replaces the joypad value with 0 before it
tests Start, so the game cannot be paused.  The pause code is intact (see
[unused.md](Unused-Content#pause)).  This was probably done on purpose together with
the title patch, since Start is how the title screen is left.

## Sound_Stop points into code

`Sound_Stop` (`3D:A094`) points the stopped channel's stream at `$A73B`, which
is the operand of a `bne` inside `CalcPercent`, not sound data.  The first event
read there is a silent note held for `$A9` frames, after which the driver keeps
reading code bytes as notes (seen up to about `$A774`).  It is used for the
take-off engine sound (`$0A`) and on the title.  Most likely a stale pointer
from an earlier build.

## Bad sound streams

In `SoundStreams` (`3D:A419`):

* sounds 4, 6, `$0C` and `$0D` do not start with a valid 4-byte header (their
  first bytes are `$43`, `$33`, `$43`, `$71`), so the driver reads note bytes as
  the header;
* sound `$12` has no end marker and runs on into the data of sound `$13`.

## Loops counter wraps into the stage state

`AddLoop` (`3F:E022`, the "one more loop" power-up) adds one to `Loops`; on
reaching 10 it sets `Loops` to 0 and increments `StageState` instead of
keeping a tens digit.  Collecting the power-up with 9 loops left would lose
them all and change the stage state.  Not seen in play.

## Smaller oddities

* In the long full-game runs the background code reads bytes `3C:8400`-`854A`
  as map data.  That is the end of the program code, just before the first
  screen layout `MapScreen00` (`$854B`), so some rows are built from code
  bytes.  It first shows up in runs that reach the boss fights (when the
  screen also scrolls back down); the exact path has not been traced yet.
* `ClearSpawnQueue` (`3E:DC8B`) fills 61 bytes (`ldx #$3C` ... `dex`/`bpl`) but
  `SpawnQueue` (`$06CD`) is 60 bytes long, so `StageTimerSel` (`$0709`) is
  overwritten with `$FF` until the stage script sets it again.
* The dive animation of enemy type 7 has two slips:
  `EnemyDiveAnim_Type07` (`3F:F331`) tests the carry with `bcs` after an
  `and`, but the carry still holds the result of the earlier `cmp #$07` and is
  always set, so frame base `$4C` is never chosen; and
  `EnemyDiveAnim_Type07Frame` (`3F:F5AA`) does `inc ObjTimer` without `,x`,
  advancing the player's timer instead of the enemy's.
* `PlayerShotSetPos` (`3E:D560`) puts a new shot 16 lines above the player.
  When that crosses into the previous 240-line page, it computes the page
  from the shot object's own leftover `ObjYHi,y` instead of the player's
  `ObjYHi`, so a shot fired right at a page boundary can start on the wrong
  page.
* `SideFightersLeave` (`3E:DC55`) returns as soon as side fighter 1 is already
  leaving, so fighter 2 and the player's bit 2 are left alone in that case
  (code not reached in play).
* `Unused_StepByDirection` (`3C:83AE`) ends with a jump to `$0004` (RAM),
  probably meant to be `jmp $8431`; it is never called.
* The unused subtraction helper `Sub16_ClearPtr` (`3D:A632`) borrows twice (the high byte
  is decremented and the second `sbc` starts with `sec`).
* When the sound-CPU program restarts a looping sample it writes the nibble
  position to `$4805+ch*8` (the main CPU's view of sound RAM) instead of
  `$1805+ch*8`; harmless, because the value is already `$30` when a sample ends.
* `DemoRecord` (`3E:DA49`) writes to `$6FFE`/`$7000`, which is ROM in this
  build.
* `Pos_NormalizeHi` (`3D:AD03`) only acts when two page bytes add up to 7,
  which cannot happen (they are 0 or 1), so it does nothing.
