"""Build the MiniOS raw boot image from a flat kernel binary."""

import argparse
import binascii
from pathlib import Path
import struct

SECTOR_SIZE = 512
MAX_SECTORS = 16


def build_image(kernel):
    if not 1 <= len(kernel) <= MAX_SECTORS * SECTOR_SIZE:
        raise ValueError('Kernel must contain 1–8192 bytes')
    sectors = (len(kernel) + SECTOR_SIZE - 1) // SECTOR_SIZE
    content = kernel.ljust(sectors * SECTOR_SIZE, b'\0')
    crc = binascii.crc_hqx(content, 0xffff)
    header = struct.pack('<4sBH', b'Z8K1', sectors, crc)
    return header.ljust(SECTOR_SIZE, b'\0') + content


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kernel', type=Path)
    parser.add_argument('image', type=Path)
    args = parser.parse_args()
    args.image.write_bytes(build_image(args.kernel.read_bytes()))


if __name__ == '__main__':
    main()
