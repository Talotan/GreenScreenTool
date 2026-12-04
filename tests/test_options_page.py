# SPDX-License-Identifier: GPL-3.0-or-later
"""The Settings page (Esc > Options > AddOns > Green Screen Tool): one tickbox for the minimap button."""

from helpers import ev

BOX = "ns.ui.minimapBox"
BUTTON = "STUB.icons.GreenScreenTool.button"


def show_page(addon):
    addon.run("ns.ui.settingsPage:Hide() ns.ui.settingsPage:Show()")  # the panel shows it afresh each time


def ticked(addon):
    return ev(addon, f"{BOX}.box:GetChecked()")


def test_the_page_is_registered_in_the_addons_settings(tool):
    category = tool.STUB.settingsCategory
    assert category.name == "Green Screen Tool"
    assert ev(tool, "STUB.settingsCategory.frame == ns.ui.settingsPage")


def test_the_page_is_built_and_registered_once(addon):
    addon.run(
        "REGISTERED = 0 local register = Settings.RegisterCanvasLayoutCategory "
        "Settings.RegisterCanvasLayoutCategory = function(...) REGISTERED = REGISTERED + 1 return register(...) end"
    )
    addon.login()
    assert ev(addon, "REGISTERED") == 1


def test_the_tickbox_shows_the_minimap_state(tool):
    assert ev(tool, f"{BOX}.label:GetText()") == "Show minimap button"
    show_page(tool)
    assert ticked(tool) is True
    assert ev(tool, f"{BOX}.box:IsEnabled()") is True


def test_ticking_and_unticking_shows_and_hides_the_button(tool):
    show_page(tool)
    tool.run(f"{BOX}.box:Click()")  # a click flips the box, then the page reads it
    assert ticked(tool) is False
    assert ev(tool, "ns.db.minimap.hide") is True and not ev(tool, f"{BUTTON}:IsShown()")
    tool.run(f"{BOX}.box:Click()")
    assert ticked(tool) is True
    assert ev(tool, "ns.db.minimap.hide") is False and ev(tool, f"{BUTTON}:IsShown()")


def test_clicking_the_label_ticks_it_too(tool):
    show_page(tool)
    tool.run(f"{BOX}.hit:Click()")
    assert ticked(tool) is False and ev(tool, "ns.db.minimap.hide") is True


def test_hiding_the_button_with_shift_right_click_updates_the_box_when_the_page_opens(tool):
    show_page(tool)
    assert ticked(tool) is True
    tool.run("ns.ui.settingsPage:Hide()")
    tool.STUB.mods.shift = True
    tool.run("STUB.icons.GreenScreenTool.object.OnClick(nil, 'RightButton')")
    tool.STUB.mods.shift = False
    assert ev(tool, "ns.db.minimap.hide") is True
    show_page(tool)
    assert ticked(tool) is False


def test_bringing_the_button_back_with_the_slash_command_updates_the_box(tool):
    tool.run("ns.kit.SetMinimapShown(false)")
    show_page(tool)
    assert ticked(tool) is False
    tool.run("ns.ui.settingsPage:Hide()")
    tool.slash("minimap on")
    show_page(tool)
    assert ticked(tool) is True


def test_the_box_is_off_when_the_button_is_hidden_at_login(addon):
    addon.login({"GreenScreenToolDB": {"schema": 2, "minimap": {"hide": True}}})
    show_page(addon)
    assert ticked(addon) is False


def test_the_tickbox_is_disabled_without_the_minimap_libraries(addon):
    addon.STUB.libs["LibDBIcon-1.0"] = None
    addon.login()
    show_page(addon)
    assert ev(addon, f"{BOX}.box:IsEnabled()") is False
