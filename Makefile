SJASMPLUS ?= sjasmplus
PYTHON ?= python3

.PHONY: all test run
all: build/boot.rom build/hello.bin

build:
	mkdir -p $@

build/boot.rom: rom/boot.asm | build
	$(SJASMPLUS) --raw=$@ $<

build/hello.bin: rom/hello.asm | build
	$(SJASMPLUS) --raw=$@ $<

test: all
	$(PYTHON) tools/emulator.py --test

run: all
	$(PYTHON) tools/emulator.py
