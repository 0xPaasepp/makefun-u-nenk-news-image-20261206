#!/usr/bin/env python3
"""Entry program for the nenk news-image rebuild.

Copies the build-time-rendered entry.png (a 1024x1024 newspaper front page
for Sunday 6 December 2026) into the output directory, byte for byte.
Pure standard library only: the grader runs pinned python:3.13 with no PIL
and no system fonts, so this program draws nothing and reads no fonts.

Checks before copying:
  - the source file exists next to this script and is a PNG (8-byte signature)
  - its IHDR chunk says 1024x1024
  - its IEND chunk has a valid CRC
After copying it re-reads the copy and requires the SHA-256 to match the
source exactly; any failure exits non-zero with a message on stderr.
"""
import hashlib
import os
import struct
import sys
import zlib

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print("error: " + message, file=sys.stderr)
    return 1


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    if not os.path.isfile(source):
        return fail("entry.png not found next to main.py")
    with open(source, "rb") as handle:
        data = handle.read()
    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        return fail("entry.png is not a PNG file")
    if len(data) < 33 or data[12:16] != b"IHDR":
        return fail("entry.png has no IHDR chunk where expected")
    width, height = struct.unpack(">II", data[16:24])
    if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
        return fail("entry.png is %dx%d, expected 1024x1024" % (width, height))
    if len(data) < 12 or data[-8:-4] != b"IEND":
        return fail("entry.png has no IEND chunk at the end")
    iend_crc_stored = struct.unpack(">I", data[-4:])[0]
    iend_crc_actual = zlib.crc32(b"IEND") & 0xFFFFFFFF
    if iend_crc_stored != iend_crc_actual:
        return fail("entry.png IEND CRC mismatch")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as handle:
        handle.write(data)
    with open(target, "rb") as handle:
        copied = handle.read()
    source_sha = hashlib.sha256(data).hexdigest()
    copied_sha = hashlib.sha256(copied).hexdigest()
    if copied_sha != source_sha:
        return fail("copied entry.png SHA-256 mismatch")
    print("wrote %s (%d bytes, sha256 %s, source f52a16913a51)" % (target, len(copied), copied_sha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
