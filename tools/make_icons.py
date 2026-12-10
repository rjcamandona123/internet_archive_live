#!/usr/bin/env python3
"""Generate the pixel-art floppy-disk icons used by Internet Archive Live.

The script is intentionally dependency-free: it writes PNG files with stored
DEFLATE blocks and a hand-rolled CRC-32/Adler-32 implementation. That keeps it
working even in environments where Python's zlib binding is unavailable.

Run from the extension folder:

    python3 tools/make_icons.py
"""

import os
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICON_DIR = os.path.join(ROOT, "icons")

TRANSPARENT = (0, 0, 0, 0)
BLACK = (0, 0, 0, 255)
BODY = (43, 79, 214, 255)
LIGHT = (112, 144, 255, 255)
DARK = (20, 42, 133, 255)
SILVER = (198, 198, 198, 255)
SILVER_DARK = (105, 105, 105, 255)
LABEL = (246, 242, 210, 255)
LABEL_LINE = (110, 110, 110, 255)

SIZES = (16, 32, 48, 128)


def make_icon():
    """Draw a 16x16 floppy disk (the classic 2000s save symbol)."""
    px = [[TRANSPARENT for _ in range(16)] for _ in range(16)]

    # Blue body, inset one pixel from each edge.
    for y in range(1, 15):
        for x in range(2, 14):
            px[y][x] = BODY

    # Black outer outline.
    for x in range(2, 14):
        px[1][x] = BLACK
        px[14][x] = BLACK
    for y in range(1, 15):
        px[y][2] = BLACK
        px[y][13] = BLACK

    # Bevel: light top/left, dark bottom/right.
    for x in range(3, 13):
        px[2][x] = LIGHT
        px[13][x] = DARK
    for y in range(2, 14):
        px[y][3] = LIGHT
        px[y][12] = DARK

    # Metal shutter near the top-right.
    for y in range(2, 5):
        for x in range(8, 13):
            px[y][x] = SILVER
    px[3][9] = SILVER_DARK
    px[3][10] = SILVER_DARK
    for x in range(8, 13):
        px[5][x] = SILVER_DARK

    # Paper label in the lower half.
    for y in range(9, 13):
        for x in range(4, 12):
            px[y][x] = LABEL
    for x in range(5, 11):
        px[10][x] = LABEL_LINE
    for x in range(5, 9):
        px[11][x] = LABEL_LINE

    return px


def scale(pixels, factor):
    return [
        [pixel for pixel in row for _ in range(factor)]
        for row in pixels
        for _ in range(factor)
    ]


CRC_TABLE = []
for _n in range(256):
    _c = _n
    for _ in range(8):
        _c = (0xEDB88320 ^ (_c >> 1)) if (_c & 1) else (_c >> 1)
    CRC_TABLE.append(_c)


def crc32(data):
    crc = 0xFFFFFFFF
    for byte in data:
        crc = CRC_TABLE[(crc ^ byte) & 0xFF] ^ (crc >> 8)
    return crc ^ 0xFFFFFFFF


def adler32(data):
    a = 1
    b = 0
    for byte in data:
        a = (a + byte) % 65521
        b = (b + a) % 65521
    return (b << 16) | a


def zlib_store(data):
    """Wrap bytes in a zlib stream made of uncompressed DEFLATE blocks."""
    out = bytearray(b"\x78\x01")
    position = 0
    total = len(data)
    if total == 0:
        out += b"\x01\x00\x00\xff\xff"
        out += struct.pack(">I", 1)
        return bytes(out)
    while position < total:
        chunk = data[position : position + 65535]
        position += len(chunk)
        final = 1 if position >= total else 0
        out.append(final)
        out += struct.pack("<HH", len(chunk), len(chunk) ^ 0xFFFF)
        out += chunk
    out += struct.pack(">I", adler32(data))
    return bytes(out)


def png_chunk(tag, data):
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", crc32(tag + data) & 0xFFFFFFFF)
    )


def encode_png(pixels):
    height = len(pixels)
    width = len(pixels[0])
    raw = bytearray()
    for row in pixels:
        raw.append(0)  # filter type: none
        for pixel in row:
            raw.extend(pixel)

    compressed = zlib_store(bytes(raw))
    return (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + png_chunk(b"IDAT", compressed)
        + png_chunk(b"IEND", b"")
    )


def main():
    os.makedirs(ICON_DIR, exist_ok=True)
    base = make_icon()
    for size in SIZES:
        factor = size // 16
        pixels = scale(base, factor)
        path = os.path.join(ICON_DIR, "icon%d.png" % size)
        with open(path, "wb") as handle:
            handle.write(encode_png(pixels))
        print("wrote %s (%dx%d)" % (os.path.relpath(path, ROOT), size, size))


if __name__ == "__main__":
    main()
