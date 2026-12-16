# Battle Field disassembly

A disassembly of **Battle Field**, a vertical-scrolling World War II air shooter
(1942-style) for VT369-based plug-and-play / handheld famiclones.

| | |
|---|---|
| ROM | `Battle Field.nes`, 1,048,592 bytes |
| SHA-1 | `bc3faf961afef1b5c6df7a901b3b1634c2c1c78b` |
| CRC32 (PRG) | `09885887` |
| Format | NES 2.0, mapper 256 (OneBus), submapper 13 (Cube Tech), console type VT369, NTSC |
| Program | 48 KiB of 6502 code in banks `$3A`-`$3F`; the rest is graphics (8 bpp backgrounds and sprites), ADPCM samples and empty fill |

`make` assembles the sources back into a ROM that is **byte-for-byte identical**
to the original, and checks it.

## Progress

<!-- progress:start -->
![progress](https://img.shields.io/badge/disassembly-100.0%25-green)

| Overall | ROM identified | Labels named | RAM named | Routines commented |
|---:|---:|---:|---:|---:|
| **100.0%** | 100.0% | 100.0% | 100.0% | 100.0% |

Details: [PROGRESS.md](PROGRESS.md)
<!-- progress:end -->

## Building

You need [cc65](https://cc65.github.io/) (`ca65`, `ld65`), Python 3.11+ and GNU make.

```bash
sudo apt install cc65 make python3
```

```bash
cp "/path/to/Battle Field.nes" baserom.nes
```

```bash
make
```

`make` extracts the graphics and sample banks from `baserom.nes` into `assets/`
(they are not in the repository), assembles `src/main.s` and prints
`build/battlefield.nes: OK` when the result matches the original.

| Target | What it does |
|---|---|
| `make` | build and compare |
| `make disasm` | regenerate `src/bank_*.s` and `src/labels.inc` from `data/annotations.toml` |
| `make progress` | recompute the progress figures (README and [PROGRESS.md](PROGRESS.md)) |
| `make extract` | write every palette, tile sheet, metatile, stage map, sprite frame and sample to `build/extracted/` ([docs/graphics.md](docs/graphics.md)) |

## Layout

| Path | Contents |
|---|---|
| `src/main.s` | NES 2.0 header and the list of banks |
| `src/bank_3a.s` ... `src/bank_3f.s` | the program, one file per 8 KiB bank |
| `src/data_banks.s` | graphics / sample / empty banks (`.incbin` from `assets/`) |
| `src/labels.inc` | hardware registers and RAM names |
| `data/annotations.toml` | names, comments and data-table types; the source of the labels in `src/` |
| `coverage/merged.cdl.gz` | code/data log recorded in the emulator (which bytes ran, were read, were drawn) |
| `tools/` | disassembler, progress tracker, emulator CDL patch; asset extractors: `extract_all.py` (`make extract`: everything below into `build/extracted/`), `extract_maps.py` (palettes, tiles, metatiles, stage maps), `extract_sprites.py` (sprite tiles, metasprite frames), `export_samples.py` (ADPCM samples to WAV), `render_unused_screen.py`, `render_gfx.py` (raw tiles) |
| `docs/` | technical documentation |
| `wiki/` | the wiki: plain Markdown pages browsable in the repository, mostly generated from `docs/` by `tools/genwiki.py` |

## Documentation

- [docs/hardware.md](docs/hardware.md): the VT369 console, Cube Tech opcode scrambling, banking and DMA
- [docs/graphics.md](docs/graphics.md): tile, palette, metatile, map and sprite formats, and how to extract them (`make extract`)
- [docs/rom_map.md](docs/rom_map.md): what is where in the 1 MiB ROM
- [docs/ram_map.md](docs/ram_map.md): RAM variables
- [docs/program.md](docs/program.md): how the program is organised (boot, NMI, main loop, tasks)
- [docs/unused.md](docs/unused.md): unused content (disabled title menu and 2-player mode, pause, unused sounds, and another game's screen, sprites and samples left in the ROM)
- [docs/bugs.md](docs/bugs.md): bugs, including a softlock after game over
- [docs/routines.md](docs/routines.md) and [docs/unused_report.md](docs/unused_report.md): generated indexes
- [docs/coverage.md](docs/coverage.md): how the code/data log is recorded
- [docs/contributing.md](docs/contributing.md): how to name things and regenerate the sources
- [wiki/](wiki/README.md): the wiki (start at [wiki/Home.md](wiki/Home.md))

## Credits and licence

The disassembly tooling and documentation are released under CC0 (see `LICENSE`).
The game itself is not included; bring your own ROM.  The emulator used for coverage
is Furbtendulator (GPL v2), a fork of NintendulatorNRS; only a patch to it is kept here
(`tools/patch_cdl.py`).
