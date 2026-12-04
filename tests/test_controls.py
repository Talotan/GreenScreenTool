# SPDX-License-Identifier: GPL-3.0-or-later
"""The control window: its frame (title, Esc, X, drag), and the rows for layer, texture, colour and format."""

from conftest import ROOT
from helpers import (
    GREEN,
    both_hidden,
    colour,
    drag_controls,
    ev,
    fill_colour,
    hover,
    menu,
    open_picker,
    pick,
    point,
    texture_of,
    tooltip,
)
from kitharness import Addon

# The window ---------------------------------------------------------------------------------------------------------------


def test_window_title(tool):
    assert ev(tool, "ns.controls.TitleContainer.TitleText:GetText()") == "Green Screen Tool"


def test_window_title_without_the_button_frame_template(addon):
    addon.STUB.missing["ButtonFrameTemplate"] = True
    addon.login()
    assert ev(addon, "ns.controls.TitleText:GetText()") == "Green Screen Tool"


def test_default_spot_is_right_of_the_screen_and_hangs_from_its_top(tool):
    assert tool.to_py(ev(tool, "ns.db.controlsPos")) == ["TOP", "CENTER", 360, 103]
    assert point(tool, "ns.controls") == ("TOP", "CENTER", 360, 103)
    assert (ev(tool, "ns.controls:GetTop()"), ev(tool, "ns.controls:GetCenter()")[0]) == (643, 1320)


def test_escape_closes_both(tool):
    assert "GreenScreenToolControls" in tool.list(ev(tool, "UISpecialFrames"))
    tool.run("ns.Open()")
    tool.STUB.escape()
    assert both_hidden(tool)


def test_close_button_has_its_own_handler(tool):
    tool.STUB.setCombat(True)  # the stock X calls HideUIPanel, which the client refuses in combat
    tool.run("ns.Open() ns.controls.CloseButton:Click()")
    assert both_hidden(tool)
    assert tool.list(tool.STUB.blocked) == []


def test_controls_drag_only_by_the_title_bar(tool):
    assert ev(tool, "STUB.state(ns.controls).scripts.OnDragStart") is None
    assert ev(tool, "ns.ui.bar == ns.controls.dragBar")
    tool.run("ns.Open()")
    drag_controls(tool, 1000, 700)
    assert ev(tool, "STUB.state(ns.controls).moving") is False
    assert tool.to_py(ev(tool, "ns.db.controlsPos")) == ["TOP", "CENTER", 40, 160]
    assert point(tool, "ns.controls") == ("TOP", "CENTER", 40, 160)
    state = "STUB.state(ns.controls)"
    assert ev(tool, f"{state}.toplevel") and ev(tool, f"{state}.clamped") and ev(tool, f"{state}.movable")


def test_dragged_spot_comes_back_next_session(tool):
    tool.run("ns.Open()")
    drag_controls(tool, 1000, 700)
    saved = tool.to_py(tool.G.GreenScreenToolDB)
    again = Addon(ROOT, layers=[ROOT / "tests" / "gst.lua"]).login({"GreenScreenToolDB": saved})
    assert point(again, "ns.controls") == ("TOP", "CENTER", 40, 160)
    assert again.errors == []


def test_top_edge_stays_put_when_the_format_switches_to_jpeg_and_back(tool):
    tool.run("ns.Open()")
    drag_controls(tool, 1000, 700)
    width, height = ev(tool, "ns.controls:GetSize()")
    tool.run("ns.SetShotFormat('jpg')")
    assert ev(tool, "ns.controls:GetTop()") == 700  # the extra row grows downwards
    assert ev(tool, "ns.controls:GetSize()") == (width, height + 32)
    assert point(tool, "ns.controls") == ("TOP", "CENTER", 40, 160)
    tool.run("ns.SetShotFormat('png')")
    assert ev(tool, "ns.controls:GetTop()") == 700
    assert ev(tool, "ns.controls:GetSize()") == (width, height)
    assert tool.to_py(ev(tool, "ns.db.controlsPos")) == ["TOP", "CENTER", 40, 160]


# Texture --------------------------------------------------------------------------------------------------------------------


def test_dropdown_lists_the_textures_and_marks_the_current_one(tool):
    assert menu(tool, "ns.ui.dropdown") == (["Solid", "Grass", "Snow", "Sand"], [True, False, False, False])
    pick(tool, "ns.ui.dropdown", "Snow")
    assert menu(tool, "ns.ui.dropdown")[1] == [False, False, True, False]
    assert ev(tool, "ns.db.texture") == "snow"


def test_texture_falls_back_to_a_cycling_button(addon):
    addon.STUB.missing["WowStyle1DropdownTemplate"] = True
    addon.login()
    assert ev(addon, "ns.ui.dropdown") is None and ev(addon, "ns.ui.cycle:GetText()") == "Solid"
    seen = []
    for _ in range(5):
        addon.run("ns.ui.cycle:Click()")
        seen.append(ev(addon, "ns.ui.cycle:GetText()"))
    assert seen == ["Grass", "Snow", "Sand", "Solid", "Grass"]
    assert ev(addon, "ns.db.texture") == "grass"


# Format ---------------------------------------------------------------------------------------------------------------------


def test_format_dropdown_lists_the_formats(tool):
    assert menu(tool, "ns.ui.formatDropdown") == (["PNG", "TGA", "JPEG"], [True, False, False])


def test_format_falls_back_to_a_cycling_button(addon):
    addon.STUB.missing["WowStyle1DropdownTemplate"] = True
    addon.login()
    seen = [ev(addon, "ns.ui.formatCycle:GetText()")]
    for _ in range(3):
        addon.run("ns.ui.formatCycle:Click()")
        seen.append(ev(addon, "ns.ui.formatCycle:GetText()"))
    assert seen == ["PNG", "TGA", "JPEG", "PNG"]


# JPEG quality ---------------------------------------------------------------------------------------------------------------


def test_quality_row_shows_for_jpeg_only_and_the_title_stays_put(tool):
    tool.run("ns.Open()")
    top = ev(tool, "ns.controls:GetTop()")
    assert not ev(tool, "ns.ui.quality:IsShown()")
    tool.run("ns.SetShotFormat('jpg')")
    assert ev(tool, "ns.ui.quality:IsShown()") and ev(tool, "ns.ui.qualityText:GetText()") == "10"
    assert ev(tool, "ns.ui.qualityLabel:IsShown()") and ev(tool, "ns.ui.qualityText:IsShown()")
    assert ev(tool, "select(2, ns.controls:GetSize())") == 238
    assert ev(tool, "ns.controls:GetTop()") == top
    tool.run("ns.SetShotFormat('tga')")
    assert not ev(tool, "ns.ui.quality:IsShown()") and not ev(tool, "ns.ui.qualityLabel:IsShown()")
    assert ev(tool, "select(2, ns.controls:GetSize())") == 206


def test_slider_sets_the_quality(tool):
    tool.run("ns.Open() ns.SetShotFormat('jpg') ns.ui.quality.Slider:SetValue(7)")
    assert ev(tool, "ns.db.quality") == 7 and ev(tool, "ns.ui.qualityText:GetText()") == "7"
    assert tool.to_py(ev(tool, "STUB.state(ns.ui.quality).limits")) == [1, 10, 9]


def test_slider_ignores_values_outside_the_range(tool):
    tool.run("ns.Open() ns.SetShotFormat('jpg') ns.SetShotQuality(55) ns.SetShotQuality(0/0)")
    assert ev(tool, "ns.db.quality") == 10
    tool.run("ns.SetShotQuality(-3)")
    assert ev(tool, "ns.db.quality") == 1


def test_bare_slider_fallback(addon):
    addon.STUB.missing["MinimalSliderWithSteppersTemplate"] = True
    addon.login()
    addon.run("ns.Open() ns.SetShotFormat('jpg') ns.ui.quality:SetValue(4)")
    assert ev(addon, "ns.db.quality") == 4 and ev(addon, "ns.ui.qualityText:GetText()") == "4"


# Colour ---------------------------------------------------------------------------------------------------------------------


def test_picker_changes_colour_live_and_cancel_restores(tool):
    open_picker(tool)
    assert ev(tool, "ColorPickerFrame.info.hasOpacity") is False
    tool.run("ColorPickerFrame.rgb = { 0.2, 0.4, 0.6 } ColorPickerFrame.info.swatchFunc()")
    assert [round(v, 3) for v in colour(tool)] == [0.2, 0.4, 0.6]
    assert [round(v, 3) for v in fill_colour(tool)] == [0.2, 0.4, 0.6, 1]
    assert ev(tool, "ns.ui.hex:GetText()") == "#336699"
    tool.run("ColorPickerFrame.info.cancelFunc()")
    assert colour(tool) == GREEN
    assert fill_colour(tool) == [0, 1, 0, 1]


def test_picker_starts_from_the_current_colour(tool):
    tool.run("ns.SetColour(0.5, 0.25, 0.75)")
    open_picker(tool)
    assert tool.to_py(ev(tool, "ColorPickerFrame.rgb")) == [0.5, 0.25, 0.75]


def test_right_click_resets_to_green(tool):
    tool.run("ns.Open() ns.SetColour(0.5, 0.5, 0.5) ns.ui.swatch:Click('RightButton')")
    assert colour(tool) == GREEN
    assert ev(tool, "ColorPickerFrame:IsShown()") is False


def test_swatch_tooltip_has_hex_and_hint(tool):
    tool.run("ns.Open() ns.SetColour(1, 0.5, 0)")
    hover(tool, "ns.ui.swatch")
    lines = tooltip(tool)
    assert any("#FF8000" in line for line in lines)
    assert any("<Left-click: pick a colour>" in line for line in lines)
    assert any("<Right-click: back to green>" in line for line in lines)


def test_swatch_tooltip_says_why_it_is_dim(tool):
    tool.run("ns.Open() ns.SetTexture('sand')")
    hover(tool, "ns.ui.swatch")
    assert "Only the solid texture uses it." in tooltip(tool)


def test_leaving_a_control_hides_its_tooltip(tool):
    tool.run("ns.Open()")
    hover(tool, "ns.ui.swatch")
    assert ev(tool, "GameTooltip:IsShown()")
    tool.run("STUB.run(ns.ui.swatch, 'OnLeave')")
    assert not ev(tool, "GameTooltip:IsShown()")


def test_reset_icon_returns_to_green_and_dims_when_already_there(tool):
    tool.run("ns.Open()")
    assert ev(tool, "ns.ui.reset:IsEnabled()") is False and ev(tool, "ns.ui.reset:GetAlpha()") < 1
    tool.run("ns.SetColour(0.07, 1, 0)")
    assert ev(tool, "ns.ui.reset:IsEnabled()") is True and ev(tool, "ns.ui.reset:GetAlpha()") == 1
    tool.run("ns.ui.reset:Click()")
    assert colour(tool) == GREEN
    assert ev(tool, "ns.ui.reset:IsEnabled()") is False
    tool.run("ns.SetColour(1, 0, 0) ns.SetTexture('snow')")
    assert ev(tool, "ns.ui.reset:IsEnabled()") is False


def test_reset_icon_uses_the_clients_revert_arrow(tool):
    art = texture_of(tool, "ns.ui.reset")
    assert art.atlas == "transmog-icon-revert"


def test_reset_icon_falls_back_to_a_file(addon):
    del addon.STUB.atlases["transmog-icon-revert"]
    addon.login()
    art = texture_of(addon, "ns.ui.reset")
    assert art.atlas is None and art.file == "Interface\\Buttons\\UI-RefreshButton"


def test_the_shown_hex_follows_the_colour(tool):
    tool.run("ns.SetColour(1, 0.5, 0)")
    assert ev(tool, "ns.ui.hex:GetText()") == "#FF8000"
    assert tool.chat == []  # changing a colour says nothing
