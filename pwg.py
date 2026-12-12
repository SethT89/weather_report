"""Turns a grayscale picture into PWG raster, the format the Brother printer accepts."""
import struct

import numpy as np


def _header(width, height, dpi):
    """The 1796-byte page header (big-endian)."""
    h = bytearray(1796)

    def put_str(offset, text):
        h[offset:offset + len(text)] = text.encode()

    def put_u32(offset, value):
        struct.pack_into(">I", h, offset, value)

    put_str(0, "PwgRaster")                       # MediaClass
    put_u32(276, dpi); put_u32(280, dpi)          # HWResolution
    put_u32(340, 1)                               # NumCopies
    put_u32(352, round(width * 72 / dpi))         # PageSize in points
    put_u32(356, round(height * 72 / dpi))
    put_u32(372, width); put_u32(376, height)     # Width, Height (pixels)
    put_u32(384, 8); put_u32(388, 8)              # BitsPerColor, BitsPerPixel
    put_u32(392, width)                           # BytesPerLine
    put_u32(400, 18)                              # ColorSpace 18 = sGray
    put_u32(420, 1)                               # NumColors
    put_u32(452, 1)                               # TotalPageCount
    put_u32(456, 1); put_u32(460, 1)              # CrossFeed/FeedTransform
    put_u32(476, 0xFFFFFF)                        # AlternatePrimary
    put_str(1732, "na_letter_8.5x11in")           # PageSizeName
    return bytes(h)


def _encode_line(line):
    """PackBits-style compression of one line of 1-byte pixels."""
    out = bytearray()
    n = len(line)
    starts = np.concatenate(([0], np.flatnonzero(np.diff(line)) + 1))
    lengths = np.diff(np.concatenate((starts, [n])))
    literal = []

    def flush():
        while literal:
            chunk = literal[:128]
            del literal[:128]
            if len(chunk) == 1:
                out.append(0)
                out.append(chunk[0])
            else:
                out.append(257 - len(chunk))
                out.extend(chunk)

    for start, length in zip(starts, lengths):
        value = int(line[start])
        if length == 1:
            literal.append(value)
            continue
        flush()
        while length > 0:
            k = min(length, 128)
            out.append(k - 1)
            out.append(value)
            length -= k
    flush()
    return bytes(out)


def encode(pixels, dpi=600):
    """pixels: 2-D uint8 array, 0 = black, 255 = white. Returns the PWG file as bytes."""
    height, width = pixels.shape
    data = bytearray(b"RaS2")
    data += _header(width, height, dpi)
    y = 0
    while y < height:
        line = pixels[y]
        repeat = 1
        while y + repeat < height and repeat < 256 and np.array_equal(pixels[y + repeat], line):
            repeat += 1
        data.append(repeat - 1)
        data += _encode_line(line)
        y += repeat
    return bytes(data)


def decode(data):
    """Reads a PWG file back into pixels (used to check our own files)."""
    assert data[:4] == b"RaS2"
    width, height = struct.unpack_from(">II", data, 4 + 372)
    p = 4 + 1796
    rows = []
    while len(rows) < height:
        repeat = data[p] + 1
        p += 1
        line = bytearray()
        while len(line) < width:
            c = data[p]
            p += 1
            if c < 128:
                line += bytes([data[p]]) * (c + 1)
                p += 1
            else:
                n = 257 - c
                line += data[p:p + n]
                p += n
        rows += [bytes(line)] * repeat
    return np.frombuffer(b"".join(rows), np.uint8).reshape(height, width)
