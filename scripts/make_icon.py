"""
Build assets/codex-usage.ico from the same code that draws the tray gauge:
a ring in ChatGPT green. Only the standard library is needed.

    python scripts/make_icon.py
"""

from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from codex_usage.tray import gauge_pixels  # noqa: E402

SIZES = (16, 20, 24, 32, 48, 64, 128, 256)
FRACTION = 0.72
COLOR = "#10a37f"
TRACK = (0x2c, 0x31, 0x45)
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "codex-usage.ico"


def dib(size):
    pixels = gauge_pixels(size, FRACTION, COLOR, TRACK)
    stride = size * 4
    xor = b"".join(reversed([pixels[y * stride:(y + 1) * stride] for y in range(size)]))
    mask = b"\x00" * (((size + 31) // 32) * 4 * size)
    header = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0,
                         len(xor) + len(mask), 0, 0, 0, 0)
    return header + xor + mask


def build(path=OUTPUT):
    images = [dib(size) for size in SIZES]
    offset = 6 + 16 * len(images)
    out = bytearray(struct.pack("<HHH", 0, 1, len(images)))
    for size, image in zip(SIZES, images):
        side = 0 if size >= 256 else size
        out += struct.pack("<BBBBHHII", side, side, 0, 0, 1, 32, len(image), offset)
        offset += len(image)
    path.write_bytes(bytes(out) + b"".join(images))
    return path


if __name__ == "__main__":
    print(build())
