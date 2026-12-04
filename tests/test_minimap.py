# SPDX-License-Identifier: GPL-3.0-or-later
"""The minimap button (LibDBIcon) and the addon compartment entry."""

from helpers import PREFIX, both_hidden, both_shown, ev, says, tooltip

BUTTON = "STUB.icons.GreenScreenTool"
HINTS = [
    "Green Screen Tool",
    "<Left-click: open or close>",
    "<Right-click: options>",
    "<Shift + right-click: hide this button>",
]


def click(addon, mouse, shift=False):
    addon.STUB.mods.shift = shift
    addon.run(f"{BUTTON}.object.OnClick(nil, '{mouse}')")
    addon.STUB.mods.shift = False


def button_shown(addon):
    return ev(addon, f"{BUTTON}.button:IsShown()")


def test_the_launcher_is_registered_with_its_icon_and_the_saved_table(tool):
    assert ev(tool, f"{BUTTON}.object.type") == "launcher"
    assert ev(tool, f"{BUTTON}.db == ns.db.minimap")
    assert ev(tool, f"{BUTTON}.object.icon") == "Interface\\AddOns\\GreenScreenTool\\media\\icon"
    assert button_shown(tool)


def test_left_click_toggles_the_tool(tool):
    click(tool, "LeftButton")
    assert both_shown(tool)
    click(tool, "LeftButton")
    assert both_hidden(tool)


def test_right_click_opens_the_settings_page(tool):
    click(tool, "RightButton")
    assert tool.list(tool.STUB.settingsOpened) == [ev(tool, "STUB.settingsCategory.ID")]
    assert both_hidden(tool)  # it doesn't open the tool
    assert button_shown(tool)


def test_shift_right_click_hides_the_button_and_says_how_to_bring_it_back(tool):
    click(tool, "RightButton", shift=True)
    assert ev(tool, "ns.db.minimap.hide") is True
    assert not button_shown(tool)
    assert tool.list(tool.STUB.settingsOpened) == []
    assert says(tool, PREFIX + "minimap button hidden. Bring it back with /greenscreentool minimap on.")


def test_slash_brings_the_button_back(tool):
    click(tool, "RightButton", shift=True)
    tool.slash("minimap on")
    assert ev(tool, "ns.db.minimap.hide") is False and button_shown(tool)
    assert says(tool, PREFIX + "minimap button shown.")
    tool.slash("minimap off")
    assert ev(tool, "ns.db.minimap.hide") is True and not button_shown(tool)
    assert says(tool, PREFIX + "minimap button hidden.")


def test_minimap_without_an_argument_reports_the_state(tool):
    tool.slash("minimap")
    assert says(tool, PREFIX + "minimap button shown.")
    assert button_shown(tool)


def test_the_button_keeps_its_position_and_hidden_state_across_sessions(addon):
    addon.login({"GreenScreenToolDB": {"schema": 2, "minimap": {"minimapPos": 196.26, "hide": True}}})
    assert not button_shown(addon)
    assert ev(addon, "ns.db.minimap.minimapPos") == 196.26


def test_the_button_tooltip(tool):
    tool.run(f"GameTooltip:SetOwner(UIParent, 'ANCHOR_LEFT') {BUTTON}.object.OnTooltipShow(GameTooltip)")
    assert tooltip(tool) == HINTS


def test_compartment_click_toggles_the_tool(tool):
    tool.G.GreenScreenTool_OnAddonCompartmentClick(None, "LeftButton")
    assert both_shown(tool)
    tool.G.GreenScreenTool_OnAddonCompartmentClick(None, "LeftButton")
    assert both_hidden(tool)


def test_compartment_tooltip(tool):
    tool.run("GreenScreenTool_OnAddonCompartmentEnter(nil, UIParent)")
    assert ev(tool, "GameTooltip:IsShown()")
    assert tooltip(tool) == HINTS
    tool.run("GreenScreenTool_OnAddonCompartmentLeave()")
    assert not ev(tool, "GameTooltip:IsShown()")


def test_the_compartment_works_without_the_minimap_libraries(addon):
    addon.STUB.libs["LibDBIcon-1.0"] = None
    addon.login()
    assert isinstance(ev(addon, "ns.kit.minimapError"), str)
    addon.G.GreenScreenTool_OnAddonCompartmentClick(None, "LeftButton")
    assert both_shown(addon)
    addon.run("GreenScreenTool_OnAddonCompartmentEnter(nil, UIParent)")
    assert tooltip(addon)[:2] == ["Green Screen Tool", "<Left-click: open or close>"]
    assert "<Shift + right-click: hide this button>" not in tooltip(addon)  # there is no button to hide
    addon.slash("minimap on")
    assert any("button unavailable" in line for line in addon.chat)
