"""Functional Z80 emulator for the ROM milestone."""

import argparse
from collections import deque
from pathlib import Path
import sys

import z80

from transfer import ACK, NAK, frame, upload

PROMPT = b'B disk | E echo | L load | G go | M modem | ? help\r\n> '


class CompactFlash:
    def __init__(self, image, stuck=False):
        self.image = image
        self.registers = bytearray(8)
        self.status = 0x80 if stuck else 0x50
        self.data = deque()
        self.mode_8bit = False

    def read(self, register):
        if register == 7:
            return self.status
        if register == 0:
            value = self.data.popleft() if self.data else 0xff
            if not self.data:
                self.status = 0x50
            return value
        return self.registers[register]

    def write(self, register, value):
        self.registers[register] = value
        if register != 7:
            return
        if value == 0xef and self.registers[1] == 1:
            self.mode_8bit = True
            self.status = 0x50
            return
        lba = int.from_bytes(self.registers[3:6], 'little')
        if value == 0x20 and self.mode_8bit and self.registers[2] == 1:
            sector = self.image[lba * 512:(lba + 1) * 512]
            if len(sector) == 512:
                self.data.extend(sector)
                self.status = 0x58
                return
        self.status = 0x51


class SlowCompactFlash(CompactFlash):
    def __init__(self, image):
        super().__init__(image)
        self.pending_status = deque([0] * 8 + [0x80] * 8)
        self.commands = []

    def read(self, register):
        if register == 7 and self.pending_status:
            return self.pending_status.popleft()
        if register == 0 and len(self.data) == 1:
            # One command finished; the card can briefly drop DRDY before the next.
            self.pending_status.extend([0x10] * 8)
        return super().read(register)

    def write(self, register, value):
        if register == 7:
            assert not self.pending_status, 'Command issued while the card was busy'
            self.commands.append(value)
        super().write(register, value)
        if register == 7:
            # CLEAR BSY before DRQ to exercise both stages of the read wait.
            self.pending_status.extend([0x80] * 6)
            if value == 0x20:
                self.pending_status.extend([0x50] * 6)


class FaultyCompactFlash(CompactFlash):
    def __init__(self, image, reject_mode=False):
        super().__init__(image)
        self.reject_mode = reject_mode

    def write(self, register, value):
        if register == 7 and value == 0xef and self.reject_mode:
            self.status = 0x51
            return
        super().write(register, value)

    def read(self, register):
        value = super().read(register)
        if register == 0 and not self.data and self.registers[3] != 0:
            # Data was delivered, but the device reports that the command failed.
            self.status = 0x51
        return value


class Board:
    def __init__(self, rom, broken_ram=False, disk=None, modem=False):
        if len(rom) != 0x8000:
            raise ValueError('EEPROM image must contain 32768 bytes')
        self.cpu = z80.Z80Machine()
        self.cpu.set_memory_block(0, rom)
        self.rx = deque()
        self.tx = bytearray()
        self.uart = bytearray(8)
        self.divisor = bytearray(2)
        self.broken_ram = broken_ram
        self.disk = disk
        self.modem = bytearray(8) if modem else None
        self.modem_rx = deque()
        self.modem_tx = bytearray()
        self.modem_tx_blocked = False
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
        if 0x10 <= port <= 0x17 and self.disk is not None:
            return self.disk.read(port - 0x10)
        if 0x88 <= port <= 0x8f and self.modem is not None:
            register = port - 0x88
            if register == 0:
                return self.modem_rx.popleft() if self.modem_rx else 0
            if register == 5:
                tx_ready = 0 if self.modem_tx_blocked else 0x60
                return tx_ready | bool(self.modem_rx)
            return self.modem[register]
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
        if 0x10 <= port <= 0x17 and self.disk is not None:
            self.disk.write(port - 0x10, value)
            return
        if 0x88 <= port <= 0x8f and self.modem is not None:
            register = port - 0x88
            if register == 0 and not self.modem[3] & 0x80:
                self.modem_tx.append(value)
            else:
                self.modem[register] = value
            return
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
    # In this fault, two addresses mapped to one cell have the same H XOR L.
    aliased = Board(rom)

    def aliased_address(address):
        return address ^ 0x0101 if address & 0x0100 else address

    def write_aliased(address, value):
        if address >= 0x8000:
            aliased.cpu.memory[aliased_address(address)] = value

    aliased.cpu.set_read_callback(lambda address: aliased.cpu.memory[aliased_address(address)])
    aliased.cpu.set_write_callback(write_aliased)
    aliased.cpu.mark_addrs(0x8000, 0x8000, aliased.cpu.READ_MARK | aliased.cpu.WRITE_MARK)
    aliased.until(lambda: aliased.cpu.halted)
    assert aliased.tx == b'!'

    # Exercise the entire serial window without transferring control to it.
    limit = 0x4800
    boundary = Board(rom)
    boundary.until(lambda: boundary.tx.endswith(PROMPT))
    stop = boundary.cpu.memory[0xe800]
    largest = bytes((0x01, 0x7f, 0x80, 0xfe)) * (limit // 4)
    upload(largest, boundary.exchange)
    assert boundary.cpu.memory[0xa000:0xe800] == largest
    assert boundary.cpu.memory[0xe800] == stop
    assert boundary.cpu.memory[0:0x8000] == rom

    print('OK: reset, UART, echo, invalid length, CRC, timeout, 18 KiB load, RET, faulty RAM and A0/A8 alias')


def disk_and_modem_test(rom, image):
    from disk_image import build_image

    boot = Board(rom, disk=CompactFlash(image), modem=True)
    boot.until(lambda: boot.tx.endswith(b'os> '))
    assert b'Z80 MiniOS / CF' in boot.tx
    boot.rx.extend(b'RM')
    boot.until(lambda: b'UART B 9600 8N1' in boot.tx)
    boot.rx.extend(b'AT\r')
    boot.until(lambda: boot.modem_tx == b'AT\r')
    boot.modem_rx.extend(b'OK\r\n')
    boot.until(lambda: boot.tx.endswith(b'OK\r\n'))
    boot.rx.extend(b'\x1d')
    boot.until(lambda: boot.tx.endswith(PROMPT))

    slow_disk = SlowCompactFlash(image)
    slow_boot = Board(rom, disk=slow_disk)
    slow_boot.until(lambda: slow_boot.tx.endswith(b'os> '))
    assert slow_disk.commands == [0xef, 0x20, 0x20]

    blocked_modem = Board(rom, modem=True)
    blocked_modem.modem_tx_blocked = True
    blocked_modem.until(lambda: blocked_modem.tx.endswith(PROMPT))
    blocked_modem.rx.extend(b'MA')
    blocked_modem.until(lambda: blocked_modem.tx.endswith(PROMPT) and b'transmit timeout' in blocked_modem.tx)
    assert not blocked_modem.modem_tx

    # A successful disk boot transfers ownership of application RAM to MiniOS.
    reuse = Board(rom)
    reuse.until(lambda: reuse.tx.endswith(PROMPT))
    upload(b'\x3eZ\xd3\x80\xc9', reuse.exchange)
    reuse.disk = CompactFlash(image)
    reuse.rx.extend(b'BR')
    reuse.until(lambda: b'os> ' in reuse.tx and reuse.tx.endswith(PROMPT))
    pos = len(reuse.tx)
    reuse.rx.extend(b'G')
    reuse.until(lambda: len(reuse.tx) > pos and reuse.tx.endswith(PROMPT))
    assert reuse.tx[pos:] == PROMPT

    invalid = bytearray(image)
    invalid[-1] ^= 1
    max_kernel = b'\xc3\x08\x00' + bytes(8192 - 3)
    maximum = Board(rom, disk=CompactFlash(build_image(max_kernel)))
    maximum.until(lambda: maximum.tx.endswith(PROMPT))
    assert maximum.cpu.memory[0x8000:0xa000] == max_kernel
    assert b'Z80 MiniOS / CF' not in maximum.tx

    for disk in (CompactFlash(b''), CompactFlash(invalid),
                 CompactFlash(image, stuck=True), FaultyCompactFlash(image, reject_mode=True),
                 FaultyCompactFlash(image)):
        failed = Board(rom, disk=disk)
        failed.until(lambda: failed.tx.endswith(PROMPT))
        assert b'Z80 MiniOS / CF' not in failed.tx
        failed.rx.extend(b'B')
        failed.until(lambda: b'CF boot failed' in failed.tx)
    pending_disk = CompactFlash(image)
    pending_disk.status = 0x58  # DRDY + DRQ: an earlier command still owns the data port.
    recovery = Board(rom, disk=pending_disk)
    recovery.until(lambda: recovery.tx.endswith(PROMPT))
    recovery.rx.extend(b'B')
    recovery.until(lambda: recovery.tx.endswith(PROMPT) and b'CF boot failed' in recovery.tx)
    assert pending_disk.registers == bytes(8), 'The ROM wrote to the task file while DRQ was asserted'

    print('OK: CF boot, delayed DRQ, 16 sectors, read and 8-bit mode failure, CRC, BSY/DRQ recovery, UART B bridge and timeout, warm boot RAM')


def interactive(board, program):
    import termios
    import tty

    board.until(lambda: board.tx.endswith((PROMPT, b'os> ')))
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
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument('--load', type=Path)
    inputs.add_argument('--disk', type=Path)
    args = parser.parse_args()
    rom = Path('build/boot.rom').read_bytes()
    if args.test:
        smoke_test(rom, Path('build/hello.bin').read_bytes())
        disk_and_modem_test(rom, Path('build/cf.img').read_bytes())
    else:
        disk = CompactFlash(args.disk.read_bytes()) if args.disk else None
        interactive(Board(rom, disk=disk), args.load.read_bytes() if args.load else None)


if __name__ == '__main__':
    main()
