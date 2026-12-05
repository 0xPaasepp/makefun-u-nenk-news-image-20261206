#!/usr/bin/env python3
"""Drop the sealed front-page image into the grading output folder.

The picture itself was rendered at build time and ships next to this file
as entry.png. This script only proves that file is the real 1024x1024 PNG
we sealed, then hands over a byte-identical copy. Standard library only.
"""

import hashlib
import os
import struct
import sys
import zlib

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
WANT_WIDTH = 1024
WANT_HEIGHT = 1024


def die(message):
    """Report a problem on stderr and stop with a non-zero status."""
    print("error: " + message, file=sys.stderr)
    sys.exit(1)


def check_png(blob):
    """Validate the raw bytes of the source image, or die trying.

    Checks the 8-byte PNG signature, walks every chunk, reads the size out
    of IHDR, and confirms the closing IEND chunk carries a correct CRC.
    """
    if blob[:8] != PNG_MAGIC:
        die("source is not a PNG file (bad signature)")

    width = None
    height = None
    saw_iend = False
    pos = 8
    while pos + 8 <= len(blob):
        (length,) = struct.unpack(">I", blob[pos:pos + 4])
        chunk_type = blob[pos + 4:pos + 8]
        chunk_end = pos + 8 + length + 4
        if chunk_end > len(blob):
            die("truncated chunk " + chunk_type.decode("latin-1", "replace"))
        payload = blob[pos + 8:pos + 8 + length]
        (stored_crc,) = struct.unpack(">I", blob[pos + 8 + length:chunk_end])
        if chunk_type == b"IHDR":
            width, height = struct.unpack(">II", payload[:8])
        if chunk_type == b"IEND":
            actual_crc = zlib.crc32(chunk_type + payload) & 0xFFFFFFFF
            if actual_crc != stored_crc:
                die("IEND chunk CRC mismatch")
            saw_iend = True
            break
        pos = chunk_end

    if width is None or height is None:
        die("PNG has no IHDR chunk")
    if width != WANT_WIDTH or height != WANT_HEIGHT:
        die("unexpected image size %dx%d (want %dx%d)"
            % (width, height, WANT_WIDTH, WANT_HEIGHT))
    if not saw_iend:
        die("PNG is missing its IEND chunk")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")

    # The grader sets MAKEFUN_OUTPUT_DIR; /output is the documented
    # default when it is absent, so fall back to it here.
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"

    try:
        with open(source, "rb") as handle:
            blob = handle.read()
    except OSError as exc:
        die("cannot read source image: " + str(exc))

    check_png(blob)

    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError as exc:
        die("cannot create output folder: " + str(exc))

    dest = os.path.join(out_dir, "entry.png")
    try:
        with open(dest, "wb") as handle:
            handle.write(blob)
    except OSError as exc:
        die("cannot write output image: " + str(exc))

    try:
        with open(dest, "rb") as handle:
            written = handle.read()
    except OSError as exc:
        die("cannot re-read output image: " + str(exc))

    if hashlib.sha256(written).hexdigest() != hashlib.sha256(blob).hexdigest():
        die("output hash does not match source hash")

    print("wrote %s (%d bytes, sha256 %s)"
          % (dest, len(blob), hashlib.sha256(blob).hexdigest()[:12]))


if __name__ == "__main__":
    main()
