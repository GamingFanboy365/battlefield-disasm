# Building

The disassembly assembles with **cc65** (`ca65` + `ld65`) into a ROM identical to the
original (SHA-1 `bc3faf961afef1b5c6df7a901b3b1634c2c1c78b`).

1. Install cc65, GNU make and Python 3.11 or newer (Debian/Ubuntu: `sudo apt install cc65 make python3`).
2. Copy your own dump of the game to `baserom.nes` in the repository root.
3. Run `make`.

`make` first runs `tools/extract_assets.py`, which checks the ROM's SHA-1 and copies
the graphics, sample and unidentified banks into `assets/` (they are not stored in
the repository).  It then assembles `src/main.s` and links it with
`battlefield.cfg`.  The last line should be

```
build/battlefield.nes: OK
```

## Changing names and comments

The bank sources `src/bank_3a.s` ... `src/bank_3f.s` are generated from
`data/annotations.toml` and `data/annotations/*.toml` by `tools/disasm.py`.  Edit the
annotations, then:

```
make disasm
make
make progress
```

The format is described in `docs/contributing.md`.

## Making a modified ROM

Once you edit the assembly by hand the build will (deliberately) stop matching; use
`ld65 -C battlefield.cfg -o mod.nes build/battlefield.o` directly, or drop the
`compare` step.  Keep code in its bank: each bank is its own `ld65` memory area of
exactly 8 KiB, and the linker reports an overflow.
