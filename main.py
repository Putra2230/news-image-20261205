#!/usr/bin/env python3
"""Entry program for make.fun news-image-20261205.

Copies the poster committed next to this file to the output directory
the harness provides. Standard library only, no network, deterministic:
the same bytes are written on every run.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.environ.get(
        "OUTPUT_DIR") or "/output"
    src = os.path.join(HERE, "poster.png")
    with open(src, "rb") as fh:
        head = fh.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        sys.exit("poster.png is not a PNG file")
    width = int.from_bytes(head[16:20], "big")
    height = int.from_bytes(head[20:24], "big")
    if (width, height) != (1024, 1024):
        sys.exit("poster.png is %dx%d, expected 1024x1024" % (width, height))
    if os.path.getsize(src) > 1048576:
        sys.exit("poster.png is larger than 1 MiB")
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(src, os.path.join(out_dir, "entry.png"))
    print("wrote entry.png (%dx%d)" % (width, height))


if __name__ == "__main__":
    main()
