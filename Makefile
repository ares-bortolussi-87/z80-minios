SJASMPLUS ?= sjasmplus
PYTHON ?= python3

.PHONY: all test run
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

run: all
	$(PYTHON) tools/emulator.py
