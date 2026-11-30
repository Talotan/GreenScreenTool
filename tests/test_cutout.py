# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/cutout.py: a known half-transparent element over black and white comes back exact, cropped to the screen."""

import importlib.util
from pathlib import Path

import numpy as np
from PIL import Image

spec = importlib.util.spec_from_file_location("cutout", Path(__file__).resolve().parent.parent / "tools" / "cutout.py")
assert spec and spec.loader
cutout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cutout)


def scene(seed=1):
    """A world picture with a screen at (40, 30) size 120x80, and an element on it with soft alpha."""
    rng = np.random.default_rng(seed)
    world = rng.integers(0, 256, (200, 240, 3)).astype(np.float64)
    element = np.zeros((80, 120, 4))
    element[20:60, 30:90, :3] = [200, 120, 40]
    element[20:60, 30:90, 3] = 1.0
    ramp = np.linspace(0, 1, 30)  # a soft shadow fading out to the right
    element[20:60, 90:120, :3] = [10, 10, 10]
    element[20:60, 90:120, 3] = ramp[::-1] * 0.6
    return world, element


def shoot(world, element, level):
    pic = world.copy()
    a = element[..., 3:4]
    pic[30:110, 40:160] = a * element[..., :3] + (1 - a) * level
    return pic.round()


def test_pair_gives_back_the_element():
    world, element = scene()
    black, white = shoot(world, element, 0), shoot(world, element, 254)  # white reads 254 in real shots
    for a, b in ((black, white), (white, black)):  # either order
        out, info = cutout.cutout(a, b)
        assert info["box"] == (40, 30, 120, 80) and info["moved"] == 0
        assert info["black"] == [0, 0, 0] and info["white"] == [254, 254, 254]
        alpha = out[..., 3] / 255
        assert np.abs(alpha - element[..., 3]).max() < 0.01
        solid = element[..., 3] > 0.2
        assert np.abs(out[..., :3][solid] - element[..., :3][solid]).max() <= 3
        assert (out[..., 3][element[..., 3] == 0] == 0).all()


def test_stray_pixels_outside_the_screen_do_not_widen_the_crop():
    world, element = scene()
    black, white = shoot(world, element, 0), shoot(world, element, 254)
    white[5:8, 200:203] = 255  # something bright moved into view, outside the screen, between the shots
    black[5:8, 200:203] = 0
    _, info = cutout.cutout(black, white)
    assert info["box"] == (40, 30, 120, 80)


def test_a_change_between_the_shots_is_reported():
    world, element = scene()
    black = shoot(world, element, 0)
    element[25:30, 35:40, :3] = 0  # something darkened before the white shot
    white = shoot(world, element, 254)
    _, info = cutout.cutout(black, white)
    assert info["moved"] == 25


def test_cli_writes_beside_the_black_shot(tmp_path):
    world, element = scene()
    a, b = tmp_path / "WoWScrnShot_1.png", tmp_path / "WoWScrnShot_2.png"
    Image.fromarray(shoot(world, element, 0).astype(np.uint8)).save(a)
    Image.fromarray(shoot(world, element, 254).astype(np.uint8)).save(b)
    assert cutout.main([str(tmp_path)]) == 0
    result = Image.open(tmp_path / "WoWScrnShot_1_cutout.png")
    assert result.mode == "RGBA" and result.size == (120, 80)
    assert cutout.main([str(a), str(a)]) == 1  # the same picture twice: no screen to find
