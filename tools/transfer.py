"""Host-side encoding for the ROM's stop-and-wait serial loader."""

import binascii
import struct

ACK = b'\x06'
NAK = b'\x15'


def frame(payload):
    if not 1 <= len(payload) <= 0x4800:
        raise ValueError('Program must contain 1–18432 bytes')
    return struct.pack('<HH', len(payload), binascii.crc_hqx(payload, 0xffff)) + payload


def upload(payload, exchange):
    for index, value in enumerate(b'L' + frame(payload)):
        response = exchange(bytes((value,)))
        if response == NAK:
            raise ValueError(f'ROM rejected byte {index}')
        if response != ACK:
            raise TimeoutError(f'No ACK from ROM for byte {index}')
