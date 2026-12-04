# SPDX-License-Identifier: GPL-3.0-or-later
"""Test setup for GreenScreenTool: the forever-kit harness (tests/kitharness, vendored by kit.py sync).

Each test gets a fresh Lua 5.1 runtime over the strict WoW stub with the addon's .toc files ready to load:
`addon.login()` loads them and fires ADDON_LOADED, PLAYER_LOGIN and PLAYER_ENTERING_WORLD. `tool` is the same addon
already logged in, for the tests that need nothing set up first.
tests/gst.lua stubs what the kit's stub lacks (Screenshot, the screenshot CVars, the colour picker).
After every test nothing may have reached the game's error handler, tainted or been counted by kit.Error (the
addon's own handlers all run under kit.Safe, so their errors are only counted); a test that provokes errors on
purpose sets `addon.errors_expected = True`.
"""

from pathlib import Path

import pytest
from kitharness import Addon

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def addon():
    loaded = Addon(ROOT, layers=[ROOT / "tests" / "gst.lua"])
    yield loaded
    assert loaded.errors == [], "an error reached the game's error handler"
    assert loaded.taint == [], "the addon tainted"
    if loaded.loaded and not getattr(loaded, "errors_expected", False):
        assert loaded.run("return ns.kit.errorCount") == 0, "kit.Error counted an error: " + str(loaded.chat)


@pytest.fixture
def tool(addon):
    return addon.login()
