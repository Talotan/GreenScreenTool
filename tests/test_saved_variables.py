# SPDX-License-Identifier: GPL-3.0-or-later
"""SavedVariables: defaults, clamping, the upgrade from older saves and what /gstool reset keeps."""

import pytest
from conftest import ROOT
from helpers import (
    GREEN,
    PREFIX,
    colour,
    db,
    drag_controls,
    drag_screen,
    ev,
    fill,
    fill_colour,
    pick,
    point,
    resize_screen,
    says,
    strata,
)
from kitharness import Addon, standard

DEFAULT_POS = ["TOP", "CENTER", 360, 103]

# A real 1.1.0 save (schema 1: the control window's centre was saved as cx, cy).
SAVE_1_1_0 = {
    "colour": [0.549, 0.549, 0.549],
    "h": 1026,
    "layer": 1,
    "w": 1652,
    "minimap": {"minimapPos": 196.26},
    "y": 63,
    "x": -130,
    "cy": -472,
    "cx": 879,
    "texture": "solid",
    "format": "png",
    "schema": 1,
    "quality": 10,
}


def test_defaults(tool):
    saved = db(tool)
    assert saved["schema"] == 2
    assert [saved[k] for k in ("x", "y", "w", "h", "layer", "texture", "format", "quality")] == [
        0,
        0,
        400,
        300,
        3,
        "solid",
        "png",
        10,
    ]
    assert saved["colour"] == GREEN and saved["controlsPos"] == DEFAULT_POS and saved["minimap"] == {"hide": False}
    assert saved["debug"] is False
    assert not {"cx", "cy", "restoreFormat", "restoreQuality"} & set(saved)


# Upgrades ------------------------------------------------------------------------------------------------------------------


def test_upgrade_from_1_1_0(addon):
    saved = standard.sv_upgrade(addon, SAVE_1_1_0)
    assert saved["schema"] == 2
    assert saved["controlsPos"] == ["TOP", "CENTER", 879, -369]  # the window's top edge, where its centre was
    assert "cx" not in saved and "cy" not in saved
    assert saved["minimap"] == {"minimapPos": 196.26, "hide": False}
    for key, value in SAVE_1_1_0.items():
        if key not in ("cx", "cy", "schema", "minimap"):
            assert saved[key] == value, key
    assert point(addon, "ns.controls") == ("TOP", "CENTER", 879, -369)
    assert ev(addon, "ns.screen:GetSize()") == (1652, 1026)
    assert point(addon, "ns.screen") == ("CENTER", "CENTER", -130, 63)
    assert strata(addon, "screen") == "BACKGROUND"
    assert fill_colour(addon) == [0.549, 0.549, 0.549, 1]
    assert addon.errors == [] and ev(addon, "ns.kit.errorCount") == 0
    assert ev(addon, "STUB.icons.GreenScreenTool.db == ns.db.minimap")  # LibDBIcon keeps the very same table


def test_upgrade_from_1_0_x_with_no_schema(addon):
    old = {
        "x": 10,
        "y": -20,
        "w": 500,
        "h": 250,
        "cx": 100,
        "cy": 0,
        "colour": [0, 1, 0],
        "texture": "grass",
        "layer": 4,
    }
    saved = standard.sv_upgrade(addon, old)
    assert saved["schema"] == 2
    assert saved["controlsPos"] == ["TOP", "CENTER", 100, 103]
    assert "cx" not in saved and "cy" not in saved
    assert (saved["format"], saved["quality"], saved["minimap"]) == ("png", 10, {"hide": False})
    assert (saved["x"], saved["y"], saved["w"], saved["h"], saved["texture"], saved["layer"]) == (
        10,
        -20,
        500,
        250,
        "grass",
        4,
    )
    assert addon.errors == []


NAN, INF = float("nan"), float("inf")


@pytest.mark.parametrize(
    "bad",
    [
        {"cx": NAN, "cy": 5},
        {"cx": "left", "cy": "up"},
        {"cx": INF, "cy": -INF},
        {"cx": 7},
        {"cx": {}, "cy": {}},
    ],
    ids=["nan", "strings", "infinite", "half", "tables"],
)
def test_upgrade_with_a_bad_old_window_spot_uses_the_default(addon, bad):
    saved = standard.sv_upgrade(addon, {"schema": 1, "x": 5, **bad})
    assert saved["controlsPos"] == DEFAULT_POS
    assert "cx" not in saved and "cy" not in saved and saved["x"] == 5
    assert point(addon, "ns.controls") == ("TOP", "CENTER", 360, 103)
    assert addon.errors == []


def test_upgrade_clamps_a_huge_old_window_spot(addon):
    saved = standard.sv_upgrade(addon, {"schema": 1, "cx": 1e9, "cy": -1e9})
    assert saved["controlsPos"] == ["TOP", "CENTER", 20000, -19897]


def test_a_current_save_loads_unchanged(addon):
    first = standard.sv_upgrade(addon, SAVE_1_1_0)
    second = standard.sv_upgrade(Addon(ROOT, layers=[ROOT / "tests" / "gst.lua"]), first)
    assert second == first


def test_fresh_install_has_the_defaults(addon):
    saved = standard.sv_upgrade(addon, {})
    assert saved["schema"] == 2 and saved["controlsPos"] == DEFAULT_POS


# Bad values ----------------------------------------------------------------------------------------------------------------


def test_bad_saved_values_are_clamped(addon):
    standard.sv_upgrade(
        addon,
        {
            "x": "left",
            "y": float("inf"),
            "w": 99999,
            "h": -5,
            "cx": float("nan"),
            "cy": {},
            "colour": [2, "x", -1],
            "texture": "lava",
            "layer": 99,
            "minimap": "no",
            "restoreFormat": 5,
        },
    )
    assert ev(addon, "ns.db.x") == 0
    assert ev(addon, "ns.db.y") == 20000
    assert (ev(addon, "ns.db.w"), ev(addon, "ns.db.h")) == (4000, 64)
    assert tuple(addon.to_py(ev(addon, "ns.db.controlsPos"))[2:]) == (360, 103)
    assert colour(addon) == [1, 1, 0]
    assert ev(addon, "ns.db.texture") == "solid"
    assert ev(addon, "ns.db.layer") == 7
    assert ev(addon, "type(ns.db.minimap)") == "table"
    assert ev(addon, "ns.db.restoreFormat") is None
    assert ev(addon, "ns.screen:GetSize()") == (4000, 64)


def test_fractional_layer_is_rounded(addon):
    addon.login({"GreenScreenToolDB": {"layer": 2.6, "quality": 6.4}})
    assert ev(addon, "ns.db.layer") == 3 and ev(addon, "ns.db.quality") == 6


@pytest.mark.parametrize(
    ("bad", "expected"),
    [
        ("up", DEFAULT_POS),
        ([], DEFAULT_POS),
        (["TOP", "CENTER"], DEFAULT_POS),
        (["TOP", "CENTER", "a", 1], ["TOP", "CENTER", 360, 1]),  # a bad part is replaced by its default
        ([5, "CENTER", 1, 1], ["TOP", "CENTER", 1, 1]),
        (["TOP", "NOWHERE", 5, 5], DEFAULT_POS),  # an anchor the client refuses
        (["TOP", "CENTER", float("nan"), 5], ["TOP", "CENTER", 360, 5]),
    ],
    ids=["string", "empty", "short", "text-offset", "number-anchor", "unknown-anchor", "nan-offset"],
)
def test_bad_window_spot_is_repaired_and_the_window_is_placed(addon, bad, expected):
    saved = standard.sv_upgrade(addon, {"schema": 2, "controlsPos": bad})
    assert saved["controlsPos"] == expected
    assert point(addon, "ns.controls") == tuple(expected)
    assert addon.errors == []


@pytest.mark.parametrize("key", ["x", "y", "w", "h"])
def test_wrong_typed_screen_numbers_get_the_defaults(addon, key):
    addon.login({"GreenScreenToolDB": {"schema": 2, key: "big"}})
    assert ev(addon, f"ns.db.{key}") == {"x": 0, "y": 0, "w": 400, "h": 300}[key]


def test_saved_quality_is_clamped(addon):
    addon.login({"GreenScreenToolDB": {"quality": 55}})
    assert ev(addon, "ns.db.quality") == 10


def test_format_defaults_validates_and_resets(addon):
    addon.login({"GreenScreenToolDB": {"format": "bmp"}})
    assert ev(addon, "ns.db.format") == "png"
    addon.run("ns.SetShotFormat('gif')")
    assert ev(addon, "ns.db.format") == "png"
    addon.run("ns.SetShotFormat('tga') ns.Reset()")
    assert ev(addon, "ns.db.format") == "png"


# Reset ---------------------------------------------------------------------------------------------------------------------


def test_reset_restores_defaults_and_keeps_where_things_are(tool):
    tool.run("ns.Open()")
    drag_screen(tool, 1260, 640)
    resize_screen(tool, 900, 500, 1260, 640)
    drag_controls(tool, 1500, 900)
    tool.run("ns.SetLayer(6) ns.SetTexture('sand') ns.SetColour(1, 0, 0) ns.SetShotFormat('jpg') ns.SetShotQuality(4)")
    tool.run("ns.db.minimap.minimapPos = 123 kit = ns.kit kit.SetMinimapShown(false)")
    before = {k: db(tool)[k] for k in ("x", "y", "w", "h", "controlsPos")}
    assert before == {"x": 300, "y": 100, "w": 900, "h": 500, "controlsPos": ["TOP", "CENTER", 540, 360]}
    tool.slash("reset")
    after = db(tool)
    for key, value in before.items():
        assert after[key] == value, key
    assert after["minimap"] == {"hide": True, "minimapPos": 123}
    assert (after["colour"], after["texture"], after["layer"], after["format"], after["quality"]) == (
        GREEN,
        "solid",
        3,
        "png",
        10,
    )
    assert after["schema"] == 2
    # the tool is open, still where and as big as it was, and shows the defaults
    assert ev(tool, "ns.screen:IsShown() and ns.controls:IsShown()")
    assert ev(tool, "ns.screen:GetSize()") == (900, 500)
    assert point(tool, "ns.screen") == ("CENTER", "CENTER", 300, 100)
    assert point(tool, "ns.controls") == ("TOP", "CENTER", 540, 360)
    assert strata(tool, "screen") == "MEDIUM"
    assert fill_colour(tool) == [0, 1, 0, 1] and fill(tool, "file") is None
    assert ev(tool, "ns.ui.layerText:GetText()") == "Medium" and not ev(tool, "ns.ui.quality:IsShown()")
    assert says(tool, PREFIX + "colour, texture, layer and format are back to the defaults.")


def test_reset_keeps_the_minimap_button_hidden_and_in_step_with_libdbicon(tool):
    tool.run("ns.kit.SetMinimapShown(false)")
    tool.slash("reset")
    assert ev(tool, "ns.db.minimap.hide") is True
    assert ev(tool, "STUB.icons.GreenScreenTool.button:IsShown()") is False
    assert ev(tool, "STUB.icons.GreenScreenTool.db == ns.db.minimap")  # LibDBIcon keeps the very same table


def test_reset_keeps_a_pending_client_setting_restore(tool):
    tool.run("ns.db.restoreFormat = 'jpg'")
    tool.slash("reset")
    assert ev(tool, "ns.db.restoreFormat") == "jpg"


def test_reset_keeps_the_debug_state(tool):
    tool.slash("debug on")
    tool.slash("reset")
    assert ev(tool, "ns.db.debug") is True


def test_reset_then_pick_works_as_before(tool):
    tool.slash("reset")
    pick(tool, "ns.ui.dropdown", "Grass")
    assert ev(tool, "ns.db.texture") == "grass"
