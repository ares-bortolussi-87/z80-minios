SJASMPLUS ?= sjasmplus
PYTHON ?= python3
KICAD_CLI ?= kicad-cli
SCHEMATIC = docs/kicad/Z80-RevA.kicad_sch

.PHONY: all test check-hardware run
all: build/boot.rom build/hello.bin build/cf.img

build:
	mkdir -p $@

build/boot.rom: rom/boot.asm rom/ata.asm | build
	$(SJASMPLUS) --raw=$@ $<

build/hello.bin: rom/hello.asm | build
	$(SJASMPLUS) --raw=$@ $<

build/kernel.bin: rom/kernel.asm | build
	$(SJASMPLUS) --raw=$@ $<

build/cf.img: build/kernel.bin tools/disk_image.py
	$(PYTHON) tools/disk_image.py $< $@

test: all
	$(PYTHON) tools/emulator.py --test

check-hardware: | build
	"$(KICAD_CLI)" sch erc --exit-code-violations -o build/board.erc "$(SCHEMATIC)"
	"$(KICAD_CLI)" sch export netlist --format kicadxml -o build/board.xml "$(SCHEMATIC)"
	$(PYTHON) tools/check_hardware.py build/board.xml

run: all
	$(PYTHON) tools/emulator.py
