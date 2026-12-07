"""Load a flat Z80 binary from a computer connected to the ROM prompt."""

import argparse
from pathlib import Path
import sys

import serial

from transfer import upload

PROMPT_SUFFIX = b'\r\n> '


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('port', help='Serial device, e.g. /dev/cu.usbserial-0001')
    parser.add_argument('program', type=Path)
    parser.add_argument('--go', action='store_true', help='Run the uploaded program')
    args = parser.parse_args()
    payload = args.program.read_bytes()

    try:
        with serial.Serial(args.port, 9600, timeout=1, write_timeout=1) as connection:
            connection.reset_input_buffer()
            connection.write(b'?')
            if not connection.read_until(PROMPT_SUFFIX, size=256).endswith(PROMPT_SUFFIX):
                raise TimeoutError('ROM prompt did not answer. Reset the board and retry.')

            def exchange(byte):
                connection.write(byte)
                return connection.read(1)

            upload(payload, exchange)
            if args.go:
                connection.write(b'G')
            sys.stdout.buffer.write(connection.read_until(PROMPT_SUFFIX, size=4096))
            if args.go:
                sys.stdout.buffer.write(connection.read_until(PROMPT_SUFFIX, size=4096))
            sys.stdout.buffer.flush()
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
