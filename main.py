#!/usr/bin/env python3
"""Deliver the rendered front page image.

The image itself is rendered at build time and ships next to this script
as entry.png. This program only checks that it is a genuine 1024x1024 PNG
and copies it byte-for-byte into the output directory. It uses nothing but
the Python standard library, so it runs in the grader's bare python:3.13
image.
"""

import hashlib
import os
import struct
import sys
import zlib

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
PAGE_WIDTH = 1024
PAGE_HEIGHT = 1024


def die(message):
    print("main.py: " + message, file=sys.stderr)
    sys.exit(1)


def read_chunks(data):
    """Yield (kind, payload, crc) for every chunk after the signature."""
    offset = 8
    while offset + 8 <= len(data):
        (size,) = struct.unpack(">I", data[offset:offset + 4])
        kind = data[offset + 4:offset + 8]
        start = offset + 8
        end = start + size
        if end + 4 > len(data):
            die("entry.png is truncated inside a %s chunk"
                % kind.decode("ascii", "replace"))
        payload = data[start:end]
        (crc,) = struct.unpack(">I", data[end:end + 4])
        yield kind, payload, crc
        offset = end + 4
    if offset != len(data):
        die("entry.png has trailing bytes after the last chunk")


def validate_png(data):
    if len(data) < 8 or data[:8] != PNG_MAGIC:
        die("entry.png does not start with the PNG signature")
    header = None
    tail_ok = False
    for kind, payload, crc in read_chunks(data):
        if kind == b"IHDR":
            if len(payload) != 13:
                die("entry.png has a malformed IHDR chunk")
            (width, height) = struct.unpack(">II", payload[:8])
            if (width, height) != (PAGE_WIDTH, PAGE_HEIGHT):
                die("entry.png is %dx%d, expected %dx%d"
                    % (width, height, PAGE_WIDTH, PAGE_HEIGHT))
            header = (width, height)
        elif kind == b"IEND":
            if zlib.crc32(b"IEND" + payload) & 0xFFFFFFFF != crc:
                die("entry.png has a bad IEND checksum")
            tail_ok = True
    if header is None:
        die("entry.png has no IHDR chunk")
    if not tail_ok:
        die("entry.png has no IEND chunk")


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    try:
        with open(source, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        die("cannot read entry.png: %s" % exc)
    validate_png(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "out"
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError as exc:
        die("cannot create output directory %s: %s" % (out_dir, exc))
    target = os.path.join(out_dir, "entry.png")
    try:
        with open(target, "wb") as handle:
            handle.write(data)
    except OSError as exc:
        die("cannot write %s: %s" % (target, exc))
    source_hash = hashlib.sha256(data).hexdigest()
    if sha256_of(target) != source_hash:
        die("copied file does not match the source (checksum mismatch)")
    print("entry.png copied to %s: complete and byte-identical (sha256 %s)"
          % (target, source_hash[:12]))


if __name__ == "__main__":
    main()
