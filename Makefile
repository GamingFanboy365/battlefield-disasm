# Battle Field disassembly
#   make          assemble build/battlefield.nes and check it matches the original
#   make assets   extract graphics/samples from baserom.nes (done automatically)
#   make disasm   regenerate src/bank_*.s from data/annotations.toml
#   make extract  write PNG/WAV/palette files of all graphics, maps and sounds to build/extracted
#   make progress update PROGRESS.md, the README badge, generated docs and wiki/

CA65  ?= ca65
LD65  ?= ld65
PY    ?= python3
SHA1  := bc3faf961afef1b5c6df7a901b3b1634c2c1c78b

ROM   := build/battlefield.nes
SRC   := $(wildcard src/*.s src/*.inc)

.PHONY: all compare assets extract disasm progress clean

all: compare

assets/.stamp: baserom.nes tools/extract_assets.py tools/romlayout.py
	$(PY) tools/extract_assets.py baserom.nes
	@touch $@

assets: assets/.stamp

build/battlefield.o: $(SRC) assets/.stamp
	@mkdir -p build
	$(CA65) -I src -I . -l build/battlefield.lst -o $@ src/main.s

$(ROM): build/battlefield.o battlefield.cfg
	$(LD65) -C battlefield.cfg -o $@ -m build/battlefield.map --dbgfile build/battlefield.dbg $<

compare: $(ROM)
	@echo "$(SHA1)  $(ROM)" | sha1sum -c -

extract:
	$(PY) tools/extract_all.py --rom baserom.nes --out build/extracted

disasm:
	$(PY) tools/disasm.py

progress:
	$(PY) tools/gendocs.py
	$(PY) tools/find_unused.py
	$(PY) tools/progress.py
	$(PY) tools/genwiki.py

clean:
	rm -rf build
