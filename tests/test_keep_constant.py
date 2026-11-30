# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/keep_constant.py: what is drawn over the screen survives two different fills; the screen goes clear."""

import importlib.util
from pathlib import Path

import numpy as np
from PIL import Image

spec = importlib.util.spec_from_file_location(
    "keep_constant", Path(__file__).resolve().parent.parent / "tools" / "keep_constant.py"
)
assert spec and spec.loader
kc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kc)


def shot(fill):
    """A world at random, a screen at (40, 30) size 120x80 in `fill`, and an orange element on the screen."""
    pic = np.random.default_rng(1).integers(0, 256, (200, 240, 3)).astype(np.uint8)
    pic[30:110, 40:160] = fill
    pic[50:90, 70:130] = [200, 120, 40]
    return pic


def test_element_kept_and_screen_cleared():
    out, box = kc.keep_constant(shot([0, 255, 0]), shot([255, 0, 255]))
    assert box == (40, 30, 120, 80)
    assert (out[20:60, 30:90, 3] == 255).all() and (out[20:60, 30:90, :3] == [200, 120, 40]).all()
    clear = np.ones((80, 120), bool)
    clear[20:60, 30:90] = False
    assert (out[..., 3][clear] == 0).all()


def test_small_differences_count_as_the_same():
    a, b = shot([0, 255, 0]), shot([255, 0, 255])
    b[50:90, 70:130] += 2  # JPEG-like noise on the element
    out, _ = kc.keep_constant(a, b, tolerance=3)
    assert (out[20:60, 30:90, 3] == 255).all()
    out, _ = kc.keep_constant(a, b, tolerance=1)
    assert (out[20:60, 30:90, 3] == 0).all()


def test_whole_keeps_the_full_picture_and_cli_writes(tmp_path):
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    Image.fromarray(shot([0, 255, 0])).save(a)
    Image.fromarray(shot([255, 0, 255])).save(b)
    assert kc.main([str(a), str(b), "--whole"]) == 0
    assert Image.open(tmp_path / "a_constant.png").size == (240, 200)
    assert kc.main([str(a), str(a)]) == 1  # nothing changed
