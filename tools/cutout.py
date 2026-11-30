# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy"]
# ///
# SPDX-License-Identifier: GPL-3.0-or-later
"""Turn a Green Screen Tool cutout pair into one PNG with true transparency.

The addon's "Cutout pair" button saves the same view twice: the screen black, then white. Wherever the screen shows
through, the two pictures differ by exactly how see-through that pixel is, so the difference gives each pixel's alpha
and the black picture gives its colour. Soft edges, shadows and glows come out right, with no fringe of backdrop
colour. The result is cropped to the screen.

    uv run cutout.py SHOT_A SHOT_B   the pair, in either order
    uv run cutout.py FOLDER          the two newest pictures there (default: the current folder)

Writes <black picture's name>_cutout.png beside it. Needs Python 3.10+; `uv run` installs Pillow and NumPy itself.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

PICTURES = {".png", ".tga", ".jpg", ".jpeg"}
SHOWS_SCREEN = 0.75  # a pixel whose two pictures differ by this share of black-to-white is the screen itself
LINE_SHARE = 0.2  # a row or column of the screen has at least this share of the fullest one
MOVED = 12  # levels: white darker than black by more than this means the view changed between the two


def load(path: Path) -> np.ndarray:
    # the client saves some see-through pixels in its PNGs (alpha 0 on 3D edges): the colour is still there
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float64)


def newest_pair(folder: Path) -> tuple[Path, Path]:
    shots = [p for p in folder.iterdir() if p.suffix.lower() in PICTURES and not p.stem.endswith("_cutout")]
    shots.sort(key=lambda p: p.stat().st_mtime)
    if len(shots) < 2:
        sys.exit(f"Need two pictures in {folder}, found {len(shots)}.")
    return shots[-2], shots[-1]


def cutout(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, dict]:
    """The pair in either order -> RGBA uint8 cropped to the screen, plus what was measured."""
    if a.shape != b.shape:
        raise ValueError(f"the two pictures differ in size: {a.shape[1]}x{a.shape[0]} and {b.shape[1]}x{b.shape[0]}")
    black, white = (a, b) if a.mean() <= b.mean() else (b, a)
    diff = (white - black).mean(axis=2)
    # the backdrop's own levels (a white fill reads 254 in shots, not 255): measured where only the screen shows
    rough = diff > SHOWS_SCREEN * 255
    if not rough.any():
        raise ValueError("no screen found: are these a black and a white shot of the same view?")
    kb = np.median(black[rough], axis=0)
    kw = np.median(white[rough], axis=0)
    span = float((kw - kb).mean())
    screen = diff > SHOWS_SCREEN * span
    # the screen's rows and columns are full of such pixels; stray ones (something in the world moving between the
    # shots) only add a few, so they don't widen the crop
    rows = np.nonzero(screen.sum(axis=1) >= LINE_SHARE * screen.sum(axis=1).max())[0]
    cols = np.nonzero(screen.sum(axis=0) >= LINE_SHARE * screen.sum(axis=0).max())[0]
    top, bottom, left, right = rows.min(), rows.max() + 1, cols.min(), cols.max() + 1
    black, white, diff = black[top:bottom, left:right], white[top:bottom, left:right], diff[top:bottom, left:right]
    alpha = np.clip(1 - diff / span, 0, 1)
    # over black: shown = alpha * colour + (1 - alpha) * backdrop
    safe = np.maximum(alpha, 1 / 255)[..., None]
    colour = np.clip((black - (1 - alpha)[..., None] * kb) / safe, 0, 255)
    colour[alpha < 1 / 255] = 0
    out = np.dstack([colour, alpha * 255]).round().astype(np.uint8)
    info = {
        "black": kb.round().astype(int).tolist(),
        "white": kw.round().astype(int).tolist(),
        "box": (int(left), int(top), int(right - left), int(bottom - top)),
        "moved": int(((white - black).min(axis=2) < -MOVED).sum()),
        "black_first": a.mean() <= b.mean(),
    }
    return out, info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Combine a Green Screen Tool cutout pair into a transparent PNG.")
    ap.add_argument("paths", nargs="*", type=Path, help="two pictures, or one folder (default: this folder)")
    ap.add_argument("-o", "--out", type=Path, help="where to write the result")
    args = ap.parse_args(argv)
    if len(args.paths) == 2:
        first, second = args.paths
    elif len(args.paths) <= 1:
        first, second = newest_pair(args.paths[0] if args.paths else Path.cwd())
    else:
        ap.error("give two pictures or one folder")
    try:
        out, info = cutout(load(first), load(second))
    except ValueError as err:
        print(f"{first.name} + {second.name}: {err}", file=sys.stderr)
        return 1
    black = first if info["black_first"] else second
    target = args.out or black.with_name(black.stem + "_cutout.png")
    Image.fromarray(out, "RGBA").save(target)
    x, y, w, h = info["box"]
    print(
        f"{first.name} + {second.name} -> {target.name}: {w}x{h} from {x},{y}; "
        f"backdrop read {info['black']} and {info['white']}"
    )
    if info["moved"]:
        print(
            f"warning: {info['moved']} pixels changed between the two shots (something moved or animated); "
            "those parts of the cutout are wrong",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
