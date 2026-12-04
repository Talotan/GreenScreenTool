# SPDX-License-Identifier: GPL-3.0-or-later
"""A client that lacks a template the addon prefers: every fallback still opens, works and closes."""

import pytest
from helpers import assert_restored, both_hidden, both_shown, ev, shoot

FALLBACKS = {
    "no-tooltip-border": ["TooltipBackdropTemplate"],
    "no-border-at-all": ["TooltipBackdropTemplate", "BackdropTemplate"],
    "no-resize-button": ["PanelResizeButtonTemplate"],
    "basic-window": ["ButtonFrameTemplate"],
    "plain-window": ["ButtonFrameTemplate", "BasicFrameTemplateWithInset"],
    "bare-window": ["ButtonFrameTemplate", "BasicFrameTemplateWithInset", "TooltipBackdropTemplate"],
    "no-close-button": ["ButtonFrameTemplate", "BasicFrameTemplateWithInset", "UIPanelCloseButton"],
    "no-dropdown": ["WowStyle1DropdownTemplate"],
    "no-slider": ["MinimalSliderWithSteppersTemplate"],
    "everything-optional": [
        "TooltipBackdropTemplate",
        "BackdropTemplate",
        "PanelResizeButtonTemplate",
        "ButtonFrameTemplate",
        "BasicFrameTemplateWithInset",
        "UIPanelCloseButton",
        "WowStyle1DropdownTemplate",
        "MinimalSliderWithSteppersTemplate",
        "SettingsCheckboxTemplate",
    ],
}


@pytest.mark.parametrize("missing", FALLBACKS.values(), ids=FALLBACKS.keys())
def test_missing_templates_still_work(addon, missing):
    for template in missing:
        addon.STUB.missing[template] = True
    addon.login()
    addon.run("ns.Toggle()")
    assert both_shown(addon)
    addon.run("ns.ui.up:Click() ns.ui.down:Click() ns.ui.swatch:Click('LeftButton') ColorPickerFrame:Hide()")
    addon.run("ns.SetTexture('snow') ns.SetTexture('solid') ns.SetShotFormat('jpg') ns.SetShotFormat('png')")
    addon.run("STUB.run(ns.grip, 'OnMouseDown', 'LeftButton') STUB.run(ns.grip, 'OnMouseUp', 'LeftButton')")
    assert ev(addon, "STUB.state(ns.screen).sizing") is None
    shoot(addon)
    addon.advance(0.1)
    addon.fire("SCREENSHOT_SUCCEEDED")
    assert_restored(addon)
    if ev(addon, "ns.controls.CloseButton") is not None:
        addon.STUB.setCombat(True)  # the stock X would call HideUIPanel, which the client refuses in combat
        addon.run("ns.controls.CloseButton:Click()")
        assert addon.list(addon.STUB.blocked) == []
    else:
        addon.STUB.escape()
    assert both_hidden(addon)
    assert addon.on_update_count() == 0


def test_no_dropdown_template_leaves_the_cycling_buttons(addon):
    addon.STUB.missing["WowStyle1DropdownTemplate"] = True
    addon.login()
    assert ev(addon, "ns.ui.dropdown") is None and ev(addon, "ns.ui.formatDropdown") is None
    assert ev(addon, "ns.ui.cycle") is not None and ev(addon, "ns.ui.formatCycle") is not None
