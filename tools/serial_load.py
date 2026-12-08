"""Load a flat Z80 binary from a computer connected to the ROM prompt."""

import argparse
from pathlib import Path
import sys

import serial

from transfer import upload

PROMPT_SUFFIX = b'\r\n> '


def wait_for_prompt(connection, message, limit=4096):
    response = connection.read_until(PROMPT_SUFFIX, size=limit)
    if not response.endswith(PROMPT_SUFFIX):
        raise TimeoutError(message)
    return response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('port', help='Serial device, e.g. /dev/cu.usbserial-0001')
    parser.add_argument('program', type=Path)
    parser.add_argument('--go', action='store_true', help='Run the uploaded program')
    args = parser.parse_args()
    try:
        payload = args.program.read_bytes()
        with serial.Serial(args.port, 9600, timeout=1, write_timeout=1) as connection:
            connection.reset_input_buffer()
            connection.write(b'?')
            wait_for_prompt(
                connection,
                'ROM prompt did not answer. Use R at the MiniOS prompt or reset without CF.',
                limit=256,
            )

            def exchange(byte):
                connection.write(byte)
                return connection.read(1)

            upload(payload, exchange)
            ready = wait_for_prompt(connection, 'Upload was acknowledged, but the ROM prompt did not return.')
            sys.stdout.buffer.write(ready)
            if args.go:
                connection.write(b'G')
                response = wait_for_prompt(connection, 'Program was started, but did not return to the ROM prompt.')
                sys.stdout.buffer.write(response)
            sys.stdout.buffer.flush()
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')


if __name__ == '__main__':
    main()
