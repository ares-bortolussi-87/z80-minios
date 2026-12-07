"""Functional Z80 emulator for the ROM milestone."""

import argparse
from collections import deque
from pathlib import Path
import sys
import termios
import tty

import z80

from transfer import ACK, NAK, frame, upload

PROMPT = b'E echo | L load | G go | ? help\r\n> '


class Board:
    def __init__(self, rom, broken_ram=False):
        if len(rom) != 0x8000:
            raise ValueError('EEPROM image must contain 32768 bytes')
        self.cpu = z80.Z80Machine()
        self.cpu.set_memory_block(0, rom)
        self.rx = deque()
        self.tx = bytearray()
        self.uart = bytearray(8)
        self.divisor = bytearray(2)
        self.broken_ram = broken_ram
        self.cpu.set_input_callback(self.read_port)
        self.cpu.set_output_callback(self.write_port)
        self.cpu.set_write_callback(self.write_memory)
        self.cpu.mark_addrs(0, 0x8000, self.cpu.WRITE_MARK)
        if broken_ram:
            self.cpu.mark_addr(0x8000, self.cpu.WRITE_MARK)

    def write_memory(self, address, value):
        if address >= 0x8000:
            if self.broken_ram and address == 0x8000:
                value &= 0xfe
            self.cpu.memory[address] = value

    def read_port(self, port):
        port &= 0xff
        if not 0x80 <= port <= 0x87:
            return 0xff
        register = port - 0x80
        if register < 2 and self.uart[3] & 0x80:
            return self.divisor[register]
        if register == 0:
            return self.rx.popleft() if self.rx else 0
        if register == 5:
            return 0x60 | bool(self.rx)
        return self.uart[register]

    def write_port(self, port, value):
        port &= 0xff
        if not 0x80 <= port <= 0x87:
            return
        register = port - 0x80
        if register < 2 and self.uart[3] & 0x80:
            self.divisor[register] = value
        elif register == 0:
            self.tx.append(value)
        else:
            self.uart[register] = value
            if register == 2 and value & 2:
                self.rx.clear()

    def until(self, condition, max_frames=160):
        for _ in range(max_frames):
            if condition():
                return
            self.cpu.run()
        if not condition():
            raise TimeoutError('No expected response from the emulated board')

    def exchange(self, byte):
        offset = len(self.tx)
        self.rx.extend(byte)
        self.until(lambda: len(self.tx) > offset)
        return bytes(self.tx[offset:offset + 1])


def smoke_test(rom, payload):
    board = Board(rom)
    board.until(lambda: board.tx.endswith(PROMPT))
    assert board.tx == b'Z80 ROM / RAM OK\r\n' + PROMPT
    assert board.divisor == bytes((12, 0))
    board.rx.extend(b'E')
    assert board.exchange(b'x') == b'x'
    board.rx.extend(b'\x1d')
    board.until(lambda: board.tx.count(PROMPT) == 2)

    assert board.exchange(b'L') == ACK
    assert board.exchange(b'\0') == ACK
    assert board.exchange(b'\0') == NAK

    assert board.exchange(b'L') == ACK
    assert board.exchange(b'\x01') == ACK
    assert board.exchange(b'\x48') == NAK

    invalid = bytearray(frame(payload))
    invalid[-1] ^= 1
    assert board.exchange(b'L') == ACK
    for value in invalid[:-1]:
        assert board.exchange(bytes((value,))) == ACK
    assert board.exchange(invalid[-1:]) == NAK
    assert b'HELLO FROM RAM' not in board.tx
    board.rx.extend(b'G')
    board.until(lambda: board.tx.count(PROMPT) == 6)
    assert b'HELLO FROM RAM' not in board.tx

    assert board.exchange(b'L') == ACK
    board.until(lambda: board.tx.endswith(NAK + PROMPT))
    upload(payload, board.exchange)
    assert board.cpu.memory[0xa000:0xa000 + len(payload)] == payload
    board.rx.extend(b'G')
    board.until(lambda: b'HELLO FROM RAM\r\n' + PROMPT in board.tx)

    faulty_board = Board(rom, broken_ram=True)
    faulty_board.until(lambda: faulty_board.cpu.halted)
    assert faulty_board.tx == b'!'
    print('OK: reset, UART, echo, invalid length, CRC, timeout, load, RET, faulty RAM')


def interactive(board, program):
    board.until(lambda: board.tx.endswith(PROMPT))
    print('Ctrl-C exits. Ctrl-] leaves echo mode. Use --load to send a binary.', flush=True)
    if program is not None:
        startup = bytes(board.tx)
        upload(program, board.exchange)
        offset = len(board.tx)
        board.rx.extend(b'G')
        board.until(lambda: board.tx.count(PROMPT) >= 3)
        board.tx[:] = startup + board.tx[offset:]
    fd = sys.stdin.fileno()
    settings = termios.tcgetattr(fd)
    tty.setcbreak(fd)
    try:
        shown = 0
        while True:
            sys.stdout.buffer.write(board.tx[shown:])
            sys.stdout.buffer.flush()
            shown = len(board.tx)
            byte = sys.stdin.buffer.read(1)
            if not byte:
                break
            board.rx.extend(byte)
            board.cpu.run()
    except KeyboardInterrupt:
        print()
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, settings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--test', action='store_true')
    parser.add_argument('--load', type=Path)
    args = parser.parse_args()
    rom = Path('build/boot.rom').read_bytes()
    if args.test:
        smoke_test(rom, Path('build/hello.bin').read_bytes())
    else:
        interactive(Board(rom), args.load.read_bytes() if args.load else None)


if __name__ == '__main__':
    main()
