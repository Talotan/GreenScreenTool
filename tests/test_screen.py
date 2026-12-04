# SPDX-License-Identifier: GPL-3.0-or-later
"""The screen: dragging, resizing, the border, the fill and the textures, and the layers it sits in."""

import pytest
from helpers import (
    LAYERS,
    drag_screen,
    ev,
    fill,
    fill_colour,
    hover,
    open_picker,
    pick,
    place,
    point,
    resize_screen,
    strata,
    tooltip,
)

MEDIA = "Interface\\AddOns\\GreenScreenTool\\media\\"


def test_screen_defaults(tool):
    assert [ev(tool, f"ns.db.{k}") for k in ("x", "y", "w", "h", "layer", "texture")] == [0, 0, 400, 300, 3, "solid"]
    assert ev(tool, "ns.screen:GetSize()") == (400, 300)
    assert point(tool, "ns.screen") == ("CENTER", "CENTER", 0, 0)
    assert strata(tool, "screen") == "MEDIUM"
    assert fill_colour(tool) == [0, 1, 0, 1]


def test_controls_start_clear_of_the_default_screen(tool):
    tool.run("ns.Open()")
    assert ev(tool, "ns.controls:GetLeft()") >= ev(tool, "ns.screen:GetRight()")


# Dragging and resizing -----------------------------------------------------------------------------------------------


def test_drag_saves_and_reanchors_by_centre(tool):
    tool.run("ns.Open()")
    drag_screen(tool, 1100, 500)
    assert (ev(tool, "ns.db.x"), ev(tool, "ns.db.y")) == (140, -40)
    assert ev(tool, "STUB.state(ns.screen).moving") is False
    assert ev(tool, "ns.screen:GetNumPoints()") == 1
    assert point(tool, "ns.screen") == ("CENTER", "CENTER", 140, -40)


def test_resize_with_the_grip_saves_size_and_centre(tool):
    tool.run("ns.Open()")
    tool.run("STUB.run(ns.grip, 'OnMouseDown', 'LeftButton')")
    assert ev(tool, "STUB.state(ns.screen).sizing") == "BOTTOMRIGHT"
    tool.run("ns.screen:SetSize(500.4, 350)")
    place(tool, "ns.screen", 1010, 500)
    tool.run("STUB.run(ns.grip, 'OnMouseUp', 'LeftButton')")
    assert (ev(tool, "ns.db.w"), ev(tool, "ns.db.h")) == (500, 350)
    assert (ev(tool, "ns.db.x"), ev(tool, "ns.db.y")) == (50, -40)
    assert ev(tool, "STUB.state(ns.screen).sizing") is None
    assert point(tool, "ns.screen") == ("CENTER", "CENTER", 50, -40)


def test_resize_limits_are_the_saved_range(tool):
    assert ev(tool, "STUB.state(ns.screen).resizable") is True
    assert tool.to_py(ev(tool, "STUB.state(ns.screen).resizeBounds")) == [64, 64, 4000, 4000]
    assert ev(tool, "STUB.state(ns.grip).target == ns.screen")
    assert tool.to_py(ev(tool, "STUB.state(ns.grip).limits")) == [64, 64, 4000, 4000]


def test_resize_grip_falls_back_to_the_chat_grabber(addon):
    addon.STUB.missing["PanelResizeButtonTemplate"] = True
    addon.login()
    art = "Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-"
    assert ev(addon, "STUB.state(STUB.state(ns.grip).normal).file") == art + "Up"
    assert ev(addon, "STUB.state(STUB.state(ns.grip).pushed).file") == art + "Down"
    resize_screen(addon, 300, 200, 1000, 600)
    assert (ev(addon, "ns.db.w"), ev(addon, "ns.db.h")) == (300, 200)
    assert (ev(addon, "ns.db.x"), ev(addon, "ns.db.y")) == (40, 60)
    assert ev(addon, "STUB.state(ns.screen).sizing") is None


def test_screen_never_takes_toplevel_or_mouse_from_the_border(tool):
    assert not ev(tool, "STUB.state(ns.screen).toplevel")
    assert ev(tool, "ns.screen:IsMouseEnabled()") is True and ev(tool, "STUB.state(ns.screen).clamped") is True
    assert ev(tool, "ns.border:IsMouseEnabled()") is False
    assert tool.to_py(ev(tool, "STUB.state(ns.screen).drag")) == ["LeftButton"]


def test_the_fill_is_one_texture(tool):
    count = tool.run(
        "local n = 0 "
        "for _, c in ipairs(STUB.state(ns.screen).children) do if STUB.isA(c, 'Texture') then n = n + 1 end end "
        "return n"
    )
    assert count == 1


# Border ----------------------------------------------------------------------------------------------------------------


def test_border_is_the_bronze_tooltip_frame_with_a_clear_centre(tool):
    assert ev(tool, "STUB.state(ns.border).backdropColor[4]") == 0
    assert ev(tool, "STUB.state(ns.border.NineSlice).center[4]") == 0
    assert point(tool, "ns.border", 1) == ("TOPLEFT", "TOPLEFT", -4, 4)
    assert point(tool, "ns.border", 2) == ("BOTTOMRIGHT", "BOTTOMRIGHT", 4, -4)
    assert ev(tool, "select(2, ns.border:GetPoint(1)) == ns.screen")


def test_border_falls_back_to_a_backdrop_edge(addon):
    addon.STUB.missing["TooltipBackdropTemplate"] = True
    addon.login()
    assert ev(addon, "STUB.state(ns.border).backdrop.edgeFile") == "Interface\\Tooltips\\UI-Tooltip-Border"
    assert ev(addon, "STUB.state(ns.border).backdrop.edgeSize") == 16
    assert ev(addon, "STUB.state(ns.border).backdrop.bgFile") is None
    assert ev(addon, "STUB.state(ns.border).backdropColor[4]") == 0


# Layers ------------------------------------------------------------------------------------------------------------------


def test_layer_buttons_clamp_at_the_ends(tool):
    tool.run("ns.Open()")
    assert ev(tool, "ns.ui.layerText:GetText()") == "Medium"
    for _ in range(10):
        tool.run("ns.ui.up:Click()")
    assert ev(tool, "ns.db.layer") == 7 and ev(tool, "ns.ui.layerText:GetText()") == "Fullscreen dialog"
    assert ev(tool, "ns.ui.up:IsEnabled()") is False and ev(tool, "ns.ui.down:IsEnabled()") is True
    assert strata(tool, "screen") == "FULLSCREEN_DIALOG"
    for _ in range(10):
        tool.run("ns.ui.down:Click()")
    assert ev(tool, "ns.db.layer") == 1 and ev(tool, "ns.ui.layerText:GetText()") == "Background"
    assert ev(tool, "ns.ui.down:IsEnabled()") is False and ev(tool, "ns.ui.up:IsEnabled()") is True
    assert strata(tool, "screen") == "BACKGROUND"


@pytest.mark.parametrize("layer", range(1, 8))
def test_controls_stay_above_the_screen(tool, layer):
    tool.run(f"ns.SetLayer({layer})")
    screen, controls = strata(tool, "screen"), strata(tool, "controls")
    assert screen == LAYERS[layer - 1]
    assert LAYERS.index(controls) >= max(LAYERS.index(screen), LAYERS.index("DIALOG"))
    assert ev(tool, "ns.screen:GetFrameLevel()") == 1
    assert (ev(tool, "ns.border:GetFrameLevel()"), ev(tool, "ns.grip:GetFrameLevel()")) == (2, 3)
    assert ev(tool, "ns.controls:GetFrameLevel()") > 3


def test_tooltip_strata_is_not_offered(tool):
    assert "TOOLTIP" not in tool.list(ev(tool, "ns.LAYERS"))


def test_layer_buttons_explain_themselves(tool):
    tool.run("ns.Open()")
    hover(tool, "ns.ui.up")
    assert tooltip(tool)[0] == "Layer"


# The colour picker and the layers ------------------------------------------------------------------------------------------


def test_picker_caps_the_screen_at_high_and_restores(tool):
    tool.run("ns.SetLayer(6)")
    open_picker(tool)
    assert strata(tool, "screen") == "HIGH"
    assert strata(tool, "controls") == "DIALOG"
    assert ev(tool, "ns.db.layer") == 6  # the choice itself is untouched
    tool.run("ColorPickerFrame:Hide()")
    assert strata(tool, "screen") == "FULLSCREEN"
    assert strata(tool, "controls") == "FULLSCREEN"


@pytest.mark.parametrize("layer", [1, 2, 4])
def test_picker_leaves_lower_layers_alone(tool, layer):
    tool.run(f"ns.SetLayer({layer})")
    open_picker(tool)
    assert strata(tool, "screen") == LAYERS[layer - 1]


def test_picker_is_hooked_once_and_never_replaced(tool):
    assert ev(tool, "#STUB.state(ColorPickerFrame).hooks.OnHide") == 1
    assert ev(tool, "#STUB.state(ColorPickerFrame).hooks.OnShow") == 1
    assert ev(tool, "next(STUB.state(ColorPickerFrame).scripts)") is None


def test_no_colour_picker_is_safe(addon):
    addon.run("ColorPickerFrame = nil")
    addon.login()
    addon.run("ns.Open() ns.SetLayer(7) ns.ui.swatch:Click('LeftButton') ns.ui.swatch:Click('RightButton')")
    assert strata(addon, "screen") == "FULLSCREEN_DIALOG"


# Textures ----------------------------------------------------------------------------------------------------------------------


def pick_texture(tool, name):
    pick(tool, "ns.ui.dropdown", name)


def test_ground_textures_tile_and_dim_the_colour_row(tool):
    tool.run("ns.Open() ns.SetColour(1, 0, 0)")
    pick_texture(tool, "Grass")
    assert fill(tool, "file") == MEDIA + "grass"
    assert (fill(tool, "wrapH"), fill(tool, "wrapV")) == ("REPEAT", "REPEAT")
    assert fill(tool, "horizTile") is True and fill(tool, "vertTile") is True
    assert fill(tool, "vertex") == [1, 1, 1, 1]
    assert ev(tool, "ns.ui.swatch:IsEnabled()") is False
    assert ev(tool, "ns.ui.colourLabel:GetFontObject()") == "GameFontDisable"
    assert ev(tool, "ns.ui.swatch:GetAlpha()") < 1
    tool.run("ns.ui.swatch:Click('LeftButton')")
    assert ev(tool, "ColorPickerFrame:IsShown()") is False
    for name, key in (("Snow", "snow"), ("Sand", "sand")):
        pick_texture(tool, name)
        assert fill(tool, "file") == MEDIA + key
    pick_texture(tool, "Solid")  # back to solid: the colour, no tiling, no tint, the row alive again
    assert fill_colour(tool) == [1, 0, 0, 1] and fill(tool, "file") is None
    assert fill(tool, "horizTile") is False and fill(tool, "vertTile") is False
    assert fill(tool, "vertex") == [1, 1, 1, 1]
    assert ev(tool, "ns.ui.swatch:IsEnabled()") is True
    assert ev(tool, "ns.ui.colourLabel:GetFontObject()") == "GameFontNormal"
    assert ev(tool, "ns.ui.swatch:GetAlpha()") == 1


def test_picked_colour_shows_when_back_on_solid(tool):
    tool.run("ns.SetColour(0.5, 0.25, 0.75)")
    pick_texture(tool, "Sand")
    assert fill_colour(tool) is None
    pick_texture(tool, "Solid")
    assert fill_colour(tool) == [0.5, 0.25, 0.75, 1]
