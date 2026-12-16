# Battle Field disassembly wiki

Plain Markdown pages, readable right here in the repository.  Most of them are
generated from [`docs/`](../docs) by [`tools/genwiki.py`](../tools/genwiki.py)
(run by `make progress`), so edit the file in `docs/` rather than the page; only
[Home](Home.md), [Building](Building.md) and this index are written by hand.

**Battle Field**

- [Home](Home.md): what the game is, quick facts
- [Building](Building.md): assembling a byte-identical ROM
- [Progress](Progress.md): how complete the disassembly is

**Technical**

- [Hardware](Hardware.md): VT369, Cube Tech opcode scrambling, banking, DMA
- [Graphics and Extraction](Graphics-and-Extraction.md): tile, palette, map and sprite formats; `make extract`
- [ROM Map](ROM-Map.md): what is where in the 1 MiB ROM
- [Program Structure](Program-Structure.md): boot, NMI, tasks, game flow
- [RAM Map](RAM-Map.md): RAM variables
- [Routine Index](Routine-Index.md): every named routine

**Findings**

- [Unused Content](Unused-Content.md): the disabled title menu, 2-player mode, pause, leftover graphics and sounds
- [Bugs](Bugs.md): bugs and oddities, including a softlock after game over
- [Unused Candidates](Unused-Candidates.md): generated list of unused-content leads

**Project**

- [Coverage and Tools](Coverage-and-Tools.md): how code was told from data; the emulator patch
- [Contributing](Contributing.md): naming things and regenerating the sources
