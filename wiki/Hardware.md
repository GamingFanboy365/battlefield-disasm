_This page is generated from [`docs/hardware.md`](https://github.com/GamingFanboy365/battlefield-disasm/blob/main/docs/hardware.md); edit that file instead._

# Hardware: VT369 and the Cube Tech cartridge

Battle Field runs on a **VT369** system-on-chip, one of V.R. Technology's "OneBus"
famiclone chips.  The VT369 runs NES/Famicom software but adds a faster CPU mode,
a 4/8-bits-per-pixel PPU that fetches graphics straight from program ROM, a fast
DMA unit, a hardware multiplier/divider, and a second 6502 for sound.

Everything here was checked against the Furbtendulator source (the emulator used
to record the coverage: `OneBus.cpp`, `OneBus_VT369.cpp`, `h_OneBus.cpp`,
`mapper256.cpp`) and the NESdev wiki pages listed at the end.

## ROM header

| Byte | Value | Meaning |
|---|---|---|
| 4 | `$40` | 64 × 16 KiB = 1 MiB PRG-ROM |
| 5 | `$00` | no CHR-ROM: the PPU reads tiles from PRG-ROM |
| 7 | `$0B` | NES 2.0 header, console type 3 = "extended" |
| 8 | `$D1` | mapper bits 8-11 = 1 → **mapper 256** (OneBus); **submapper 13** (Cube Tech) |
| 12 | `$00` | NTSC |
| 13 | `$0A` | extended console type `$A` = **VT369** |
| 15 | `$01` | standard controllers |

## Cube Tech opcode scrambling (submapper 13)

On a Cube Tech cartridge the CPU sees **opcode bytes with data bits 1 and 4
swapped** (operand bytes and data reads are not affected).  The scrambling is on
at reset and is switched off by writing a value with bit 0 set to `$4169`.

Battle Field turns it off with its very first instruction:

```
Reset:  lda #$01        ; A9 01   - bits 1 and 4 of $A9 and $8D are both 0,
        sta $4169       ; 8D 69 41  so these two opcodes read the same either way
```

Because the scrambling never comes back on, the whole program is plain 6502 code
and the disassembly needs no decoding step.  (The emulator implements it in
`CPU_OneBus::Unscramble`; NESdev lists it under mapper 256 submapper 13.)

## Memory map as used by the game

| CPU | What | Set by |
|---|---|---|
| `$0000-$0FFF` | 4 KiB RAM (page 1 = task stacks, page `$0A` = sprite buffer) | |
| `$2000-$2007` | standard PPU registers | |
| `$2010-$204F` | VT369 PPU extensions (video modes, graphics base addresses, palette) | |
| `$4000-$4017` | APU and controllers | |
| `$4100-$41FF` | VT369 control registers (banking, DMA, ALU, GPIO, sound CPU) | |
| `$6000-$7FFF` | ROM bank `$3B` | `$4112 = $3B`, `$411C` bit 6 = ROM at `$6000` |
| `$8000-$9FFF` | ROM bank `$3C` (`$3A` at power-on, `$20` during DMA) | `$4107` |
| `$A000-$BFFF` | ROM bank `$3D` (`$21` during DMA) | `$4108` |
| `$C000-$DFFF` | ROM bank `$3E` (fixed) | OneBus default `$FE` |
| `$E000-$FFFF` | ROM bank `$3F` (fixed) | always the last bank |

Bank numbers are 8 KiB units inside the 512 KiB window selected by `$4100`
(left at 0) and `$410B` (`PS` = 0 → 6-bit bank numbers), so bank `n` is at ROM
offset `n × $2000`.  The upper 512 KiB of the ROM (the samples, and data left over from another game)
is never mapped into CPU space; only the sound hardware and the PPU address it.

## Registers the game writes at reset

From `Reset` (`3F:FDA3`) and `VT369_InitHardware` (`3A:8000`):

| Register | Value | Effect |
|---|---|---|
| `$4169` | `$01` | Cube Tech opcode scrambling off |
| `$201C` | `$22` | background in 8 bpp mode (`&3 = 2`) |
| `$4106` | `$01` | mirroring: horizontal |
| `$411C` | `$C0` | bit 7: CPU ×3 speed mode; bit 6: ROM at `$6000` |
| `$201E` | `$18` | VT369 video configuration (bit 0 clear: tile base from `$2012-$2017`) |
| `$412D` | `$03` | DMA configuration (0 would reset the DMA middle address) |
| `$2010` | `$9E` | extended video: 16-colour background/sprites, extended addressing |
| `$4107/$4108` | `$3A`/`$3D` | `$8000`/`$A000` banks |
| `$4112` | `$3B` | bank at `$6000` |
| `$410B` | `$88` | PRG window size / write enable |
| `$4165` | `$0D` | VT369 register, purpose not confirmed |
| `$2040-$2049` | table at `3A:8007` | VT369 PPU setup (power-on only) |

A RAM marker at `$0FFF` = `$55` skips the power-on part on a soft reset.

## Graphics

There is no CHR-ROM.  The PPU fetches pattern data directly from PRG-ROM.  In
the mode the game sets (`$201C = $22`, `$201E = $18`) the addresses are
(Furbtendulator `OneBus_VT369.cpp`, checked against its frame output and the
code/data log):

- **Background**: 8 bits per pixel, one byte per pixel = colour index, 64
  bytes per 8×8 tile, at `$2012 × $8000 + attribute × $4000 + tile × 64`.
  The game sets `$2012 = 0`, and the four 16 KiB copies at `$00000-$0FFFF`
  are identical, so the 2-bit attribute values the map code writes
  (`MetatilePalettes`) make no visible difference.
- **Sprites**: also 8 bits per pixel, 8×8, 64 bytes per tile, at
  `$2016 × $8000 + tile × 64` = `$20000 + tile × 64` (`$2016 = 4`).  The
  tile number's bits 8-10 come from attribute bits 2-4.  Pixel byte 0 is
  transparent; there is no sprite palette number.  See
  [graphics.md](Graphics-and-Extraction#sprites).
- `$2013-$2015` and `$2017` are written too but do not affect addressing in
  this mode, and `$2020-$2023` are never written.

**Colours** come from palette RAM at PPU `$3C00-$3FFF`: 512 entries of two
bytes, little-endian `0RRRRRGGGGGBBBBB` (5 bits per channel).  Entries 0-255
(`$3C00`) are the background colours and entries 256-511 (`$3E00`) the
sprite colours.  The game fills it by DMA from bank `$20` (see Fast DMA).
`LoadPalette` (`3D:A5B0`) still writes an NES-style 32-byte palette to
`$3F00`.  In this mode that is palette RAM entries 384-399, i.e. sprite
colours `$80-$8F`, so those 32 bytes are read as sixteen 15-bit colours and
do show on sprites; see [graphics.md](Graphics-and-Extraction#sprites).

`tools/render_gfx.py` renders raw tile data; `tools/extract_all.py` (`make
extract`) writes every palette, tile sheet, metatile, stage map, sprite frame
and sample to `build/extracted/`.

## Fast DMA

The VT369 DMA unit (`$4014`/`$4024`/`$4034`) is used two ways:

- **Sprites**, every NMI: `$4034 = 0` (target `$2004`), `$4024 = 0`, `$4014 = $0A`
  copies 256 bytes from RAM page `$0A` to OAM.
- **Palette uploads** (`DmaToPpu`, `3F:FE92`): banks `$20`/`$21` are paged
  into `$8000`/`$A000`, `$2006` is pointed at the destination, `$4034 = 1`
  selects `$2007` as the target and two writes to `$4014` copy 512 bytes; then
  `RestoreCodeBanks` pages `$3C`/`$3D` back in.  Writes through `$2007` to
  `$3C00-$3FFF` go to palette RAM.  `SetupGameVideo` loads the game palette
  (ROM `$40204` to `$3C00`, `$4083E` to `$3E00`); `UploadTitlePalette` loads
  the title palette (`$40002`) into both halves.

## Sound

The VT369 has no DPCM channel in its enhanced modes; instead a second 6502 (the
"sound CPU", started by writing `$0D` to `$4162`) plays 4-bit ADPCM samples that
it reads from ROM.  Battle Field's samples occupy roughly ROM `$80000-$BDFFF`.  The sound
code that drives it is in bank `$3B` (see `src/bank_3b.s`).

## References

- NESdev wiki, [NES 2.0 Mapper 256](https://www.nesdev.org/wiki/NES_2.0_Mapper_256) and its
  [submapper table](https://www.nesdev.org/wiki/NES_2.0_Mapper_256/Submapper_table)
- NESdev wiki, [VTxx](https://www.nesdev.org/wiki/VT03) and [VT02+ Registers](https://www.nesdev.org/wiki/VT02+_Registers)
- NESdev wiki, [NES 2.0](https://www.nesdev.org/wiki/NES_2.0) (header, extended console types)
- MAME, `nes_vt369_vtunknown_soc.cpp` (VT369 register handlers)
- Furbtendulator (NintendulatorNRS fork), `src-main/src/OneBus*.cpp`, `src-mappers/src/Hardware/h_OneBus.cpp`
