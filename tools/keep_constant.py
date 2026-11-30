# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy"]
# ///
# SPDX-License-Identifier: GPL-3.0-or-later
"""Keep what stays the same between two pictures; make everything that changed see-through.

A simple template to start your own scripts from. Take the same view twice with two different screen colours (any
two: green and magenta work well), and whatever is drawn over the screen is the same in both while the screen itself
changes. The result is cropped to the screen. Edges are hard: a pixel is either kept or dropped. For soft edges and
shadows use a black and white pair with cutout.py instead.

    uv run keep_constant.py SHOT_A SHOT_B          writes SHOT_A's name + _constant.png
    uv run keep_constant.py SHOT_A SHOT_B -t 8     allow up to 8 levels of difference (JPEG needs more)
    uv run keep_constant.py SHOT_A SHOT_B --whole  keep the whole picture, not just the screen
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

TOLERANCE = 3  # levels (0-255) a pixel may differ by and still count as the same
LINE_SHARE = 0.2  # a row or column of the screen has at least this share of the fullest one


def keep_constant(a: np.ndarray, b: np.ndarray, tolerance: int = TOLERANCE, whole: bool = False):
    """Two RGB pictures -> RGBA uint8 (same pixels kept, changed ones clear) and the crop box (x, y, w, h)."""
    if a.shape != b.shape:
        raise ValueError("the two pictures differ in size")
    a, b = a.astype(np.int16), b.astype(np.int16)
    changed = np.abs(a - b).max(axis=2) > tolerance
    if not changed.any():
        raise ValueError("nothing changed between the two pictures")
    # change this part to pick the region differently; by default it's the screen, where most pixels changed
    if whole:
        top, bottom, left, right = 0, a.shape[0], 0, a.shape[1]
    else:
        rows = np.nonzero(changed.sum(axis=1) >= LINE_SHARE * changed.sum(axis=1).max())[0]
        cols = np.nonzero(changed.sum(axis=0) >= LINE_SHARE * changed.sum(axis=0).max())[0]
        top, bottom, left, right = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    colour = ((a + b) // 2)[top:bottom, left:right]
    alpha = np.where(changed[top:bottom, left:right], 0, 255)
    out = np.dstack([colour, alpha]).astype(np.uint8)
    out[alpha == 0, :3] = 0
    return out, (int(left), int(top), int(right - left), int(bottom - top))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Keep what is the same in two pictures, clear what changed.")
    ap.add_argument("first", type=Path)
    ap.add_argument("second", type=Path)
    ap.add_argument(
        "-t", "--tolerance", type=int, default=TOLERANCE, help=f"levels of difference (default {TOLERANCE})"
    )
    ap.add_argument("--whole", action="store_true", help="keep the whole picture instead of cropping to the screen")
    ap.add_argument("-o", "--out", type=Path, help="where to write the result")
    args = ap.parse_args(argv)
    try:
        a = np.asarray(Image.open(args.first).convert("RGB"))
        b = np.asarray(Image.open(args.second).convert("RGB"))
        out, (x, y, w, h) = keep_constant(a, b, args.tolerance, args.whole)
    except ValueError as err:
        print(f"{args.first.name} + {args.second.name}: {err}", file=sys.stderr)
        return 1
    target = args.out or args.first.with_name(args.first.stem + "_constant.png")
    Image.fromarray(out, "RGBA").save(target)
    print(f"{args.first.name} + {args.second.name} -> {target.name}: {w}x{h} from {x},{y}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
