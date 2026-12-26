"""Restricted RGB PNG profile for the local demo."""

import struct
import sys
import zlib

MAGIC = b"\x89PNG\r\n\x1a\n"


def chunk(kind, data):
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data))
    )


def image(width, height, rows):
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        MAGIC
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


def clean(data):
    if not data.startswith(MAGIC):
        raise ValueError
    pos = 8
    compressed = bytearray()
    for index in range(128):
        size, kind = struct.unpack(">I4s", data[pos : pos + 8])
        body = data[pos + 8 : pos + 8 + size]
        if data[pos : pos + 12 + size] != chunk(kind, body):
            raise ValueError
        pos += size + 12
        if index == 0:
            w, h = struct.unpack(">II", body[:8])
            if (
                kind != b"IHDR"
                or body[8:] != bytes([8, 2, 0, 0, 0])
                or not (1 <= w <= 1024 and 1 <= h <= 1024)
            ):
                raise ValueError
        elif kind == b"IDAT":
            compressed.extend(body)
        elif kind == b"IEND" and not body and pos == len(data):
            stride = 3 * w + 1
            decoder = zlib.decompressobj()
            rows = decoder.decompress(compressed, h * stride + 1)
            if (
                not decoder.eof
                or decoder.unused_data
                or len(rows) != h * stride
                or max(rows[::stride]) > 4
            ):
                raise ValueError
            return image(w, h, rows)
        elif kind != b"tEXt":
            raise ValueError
    raise ValueError


if __name__ == "__main__":
    sys.stdout.buffer.write(clean(sys.stdin.buffer.read(1000001)))
