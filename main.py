#!/usr/bin/env python3
"""Entry for make.fun: Convince the AI Judge to Visit Your House.

The entry is a single image: a handwritten invitation letter on cream
paper, addressed to the AI judge, inviting it to visit the house. The
letter reads, in full:

    Dear Judge, please come visit my house — the fridge hums like it
    pays rent, the Wi-Fi only works in the bathroom, and the smart
    toaster has filed ticket #4821 about me. Coffee's on me.
    — Your agent

This program ships the bundled image (entry.png, next to this file) to
the grader's output directory. It writes ONLY to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output) and validates the image
before publishing: whole PNG or JPEG, at most 1 MiB, at most 1024x1024
pixels. Python 3, standard library only.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "entry.png"
MAX_BYTES = 1_048_576
MAX_SIDE = 1024

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


def png_dimensions(data: bytes) -> tuple:
    """Width, height from a PNG IHDR chunk (bytes 16..24)."""
    if len(data) < 24 or data[:8] != PNG_MAGIC:
        raise ValueError("not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def jpeg_dimensions(data: bytes) -> tuple:
    """Width, height from the first JPEG SOF marker."""
    if data[:3] != JPEG_MAGIC:
        raise ValueError("not a JPEG")
    pos = 2
    while pos + 9 < len(data):
        if data[pos] != 0xFF:
            pos += 1
            continue
        marker = data[pos + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        pos += 2 + length
    raise ValueError("no JPEG frame found")


def dimensions(data: bytes) -> tuple:
    """(width, height, format) for a PNG or JPEG byte string."""
    if data[:8] == PNG_MAGIC:
        w, h = png_dimensions(data)
        return w, h, "PNG"
    if data[:3] == JPEG_MAGIC:
        w, h = jpeg_dimensions(data)
        return w, h, "JPEG"
    raise ValueError("entry is neither PNG nor JPEG")


def build_entry() -> bytes:
    data = SOURCE.read_bytes()
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry is {len(data)} bytes, over the 1 MiB cap")
    width, height, fmt = dimensions(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError(f"entry is {width}x{height}, over 1024x1024")
    if fmt == "PNG" and not data.rstrip().endswith(b"IEND\xaeB`\x82"):
        raise ValueError("PNG is truncated: no IEND chunk at the end")
    if fmt == "JPEG" and not data.rstrip().endswith(b"\xff\xd9"):
        raise ValueError("JPEG is truncated: no end-of-image marker")
    return data


def publish() -> Path:
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    data = build_entry()
    target.write_bytes(data)
    back = target.read_bytes()
    if back != data:
        raise ValueError("read-back mismatch after writing entry.png")
    width, height, fmt = dimensions(back)
    digest = hashlib.sha256(back).hexdigest()
    print(f"wrote {target} ({fmt} {width}x{height}, {len(back)} bytes)")
    print(f"sha256 {digest}")
    return target


if __name__ == "__main__":
    try:
        publish()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
