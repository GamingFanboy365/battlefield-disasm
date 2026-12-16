; Battle Field (VT369 / NES 2.0 mapper 256.13) - disassembly
; Assemble with: make   (see README.md)

.include "labels.inc"

; ---------------------------------------------------------------- iNES header
.segment "HEADER"
    .byte "NES", $1A
    .byte $40           ; PRG-ROM: 64 x 16 KiB = 1 MiB
    .byte $00           ; CHR-ROM: none (graphics are fetched from PRG-ROM)
    .byte $00           ; flags 6: mapper bits 0-3 = 0, vertical arrangement
    .byte $0B           ; flags 7: NES 2.0, console type 3 (extended)
    .byte $D1           ; mapper bits 8-11 = 1 (mapper 256), submapper 13 (Cube Tech)
    .byte $00           ; PRG/CHR-ROM size MSBs
    .byte $00           ; PRG-RAM: none
    .byte $00           ; CHR-RAM: none
    .byte $00           ; timing: NTSC
    .byte $0A           ; extended console type $A: VT369
    .byte $00           ; miscellaneous ROMs: none
    .byte $01           ; default expansion device: standard controllers

; ---------------------------------------------------------------- code banks
.include "bank_3a.s"
.include "bank_3b.s"
.include "bank_3c.s"
.include "bank_3d.s"
.include "bank_3e.s"
.include "bank_3f.s"

; ---------------------------------------------------------------- data banks
.include "data_banks.s"
