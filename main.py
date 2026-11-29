"""Validate entry.png and copy it to the make.fun output folder.

Runs with no network and only the Python standard library. It
reads entry.png next to this file, checks it is one whole PNG of
at most 1,048,576 bytes and exactly 1024 by 1024 pixels, then
writes the same bytes to MAKEFUN_OUTPUT_DIR (default /output).
"""

import os
import struct
import sys
import zlib
from pathlib import Path

LIMIT = 1_048_576
SIDE = 1024
MAGIC = b"\x89PNG\r\n\x1a\n"


def fail(message):
    raise ValueError(message)


def check_png(blob):
    """Return (width, height) or raise ValueError on any defect."""
    if len(blob) > LIMIT:
        fail(f"entry.png is {len(blob)} bytes, over the {LIMIT} limit")
    if blob[:8] != MAGIC:
        fail("entry.png does not start with the PNG signature")
    pos = 8
    seen_header = False
    seen_end = False
    size = (None, None)
    while pos + 8 <= len(blob):
        (length,) = struct.unpack(">I", blob[pos:pos + 4])
        kind = blob[pos + 4:pos + 8]
        body = blob[pos + 8:pos + 8 + length]
        if len(body) != length or pos + 8 + length + 4 > len(blob):
            fail(f"PNG chunk {kind!r} is truncated")
        (stored,) = struct.unpack(
            ">I", blob[pos + 8 + length:pos + 12 + length])
        if zlib.crc32(kind + body) & 0xFFFFFFFF != stored:
            fail(f"PNG chunk {kind!r} has a bad CRC")
        if kind == b"IHDR":
            if length != 13:
                fail("IHDR chunk has the wrong length")
            size = struct.unpack(">II", body[:8])
            seen_header = True
        elif kind == b"IEND":
            if pos + 12 + length != len(blob):
                fail("extra bytes after the PNG IEND chunk")
            seen_end = True
            break
        pos += 12 + length
    if not seen_header:
        fail("PNG is missing its IHDR chunk")
    if not seen_end:
        fail("PNG is missing its IEND chunk")
    if size != (SIDE, SIDE):
        fail(f"entry.png is {size[0]}x{size[1]}, expected {SIDE}x{SIDE}")
    return size


def run():
    folder = Path(__file__).resolve().parent
    source = folder / "entry.png"
    blob = source.read_bytes()
    width, height = check_png(blob)
    target_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "entry.png"
    target.write_bytes(blob)
    if target.read_bytes() != blob:
        fail("output bytes do not match entry.png")
    print(f"wrote {target} ({len(blob)} bytes, {width}x{height})")


if __name__ == "__main__":
    try:
        run()
    except (OSError, ValueError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        raise SystemExit(1)
