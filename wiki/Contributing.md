_This page is generated from [`docs/contributing.md`](https://github.com/GamingFanboy365/battlefield-disasm/blob/main/docs/contributing.md); edit that file instead._

# Contributing

The files in `src/bank_*.s` and `src/labels.inc` are **generated**: names, comments
and data-table formats live in `data/annotations.toml` and `data/annotations/*.toml`,
and `make disasm` (`tools/disasm.py`) writes the sources from them.  Do not edit the
generated files by hand; edit the annotations, run `make disasm && make`, and check
that the build still prints `build/battlefield.nes: OK`.

Then run `make progress` to update the tracker, and commit the annotations, the
regenerated sources, `README.md` and `PROGRESS.md` together.

## Addresses

Code-bank addresses are written `BANK:CPU`, the 8 KiB bank number and the CPU address
it is mapped at:

| Bank | CPU window | |
|---|---|---|
| `3A` | `$8000` | power-on hardware init (paged in by Reset only) |
| `3B` | `$6000` | mapped through VT369 register `$4112` |
| `3C` | `$8000` | main switchable bank |
| `3D` | `$A000` | |
| `3E` | `$C000` | fixed |
| `3F` | `$E000` | fixed, vectors |

## Annotation keys

```toml
[[label]]                 # name / describe an address
addr = "3E:C02E"
name = "TaskExit"         # CamelCase for code and data, see below
type = "sub"              # sub | loc | dat  (sub/loc also make it a code entry point)
noreturn = true           # the routine never returns: stop tracing after `jsr`
comment = "Text shown above the label.\nMultiple lines with \\n."

[[comment]]               # end-of-line comment on one instruction
addr = "3D:BD70"
text = "warm boot?"

[[range]]                 # format a data table
start = "3E:C1A1"
end = "C1C0"              # last byte, CPU address in the same bank
type = "rtsptr"           # byte | word | ptr | rtsptr | ptrlo | ptrhi | text
per_line = 8              # bytes per .byte line (byte tables)
# ptr: .word label        rtsptr: .word label-1 (pushed and taken with rts)
# ptrlo/ptrhi: split pointer tables, give count = N and pair = "BANK:ADDR" of the other half

[[coderange]]             # code the CDL marks as read data (a stray pointer read it);
start = "3D:A73B"         # static tracing then ignores those data flags
end = "A827"

[[bankhint]]              # a $8000 operand seen from a fixed bank that is NOT bank $3C
addr = "3F:FDF0"
bank = "3A"

[ram]                     # RAM ($0000-$0FFF)
"0x62" = { name = "FrameCounter", size = 1, comment = "incremented every NMI" }
```

Every name must be unique across all annotation files; `tools/disasm.py` refuses
duplicates.  A `[ram]` address may be defined in one file only.

## Naming conventions

- Routines: verb first, `CamelCase`: `ReadJoypads`, `TaskSleep`, `Enemy_UpdateAll`.
  A prefix with an underscore groups a subsystem (`Sound_`, `Player_`, `Enemy_`, `Hud_`).
- Branch targets inside a routine: `RoutineName_What` (`Scheduler_SwitchTo`).
- Data: what it holds, `CamelCase`: `TaskEntry`, `StagePalettes`.
- RAM: `CamelCase`; tables indexed by object/slot say so in the comment.
- Unnamed labels keep the generator's form `sub_XXXX`, `loc_XXXX`, `dat_XXXX`
  (`sub_3C_XXXX` in the switchable `$8000` banks).  They count as not done in the
  progress tracker.

Only name what you have understood; a wrong name is worse than `sub_C124`.

## Marks in the output

- `; [static]` the instruction was reached by static flow analysis but never seen
  executing in the recorded play (see [coverage.md](Coverage-and-Tools)); it may be
  unused, or simply not reached yet.
- `.byte` runs inside code banks are bytes that were never executed; the ones the
  CPU read are data, the rest are unidentified.
