# SPDX-License-Identifier: GPL-3.0-or-later
"""Opening and closing the tool: the screen and the control window always go together."""

import pytest
from helpers import both_hidden, both_shown, ev


def test_nothing_is_open_at_login(tool):
    assert both_hidden(tool)
    assert ev(tool, "ns.screen:IsShown()") is False and ev(tool, "ns.controls:IsShown()") is False


def test_toggle_opens_and_closes_both(tool):
    tool.run("ns.Toggle()")
    assert both_shown(tool)
    tool.run("ns.Toggle()")
    assert both_hidden(tool)
    tool.run("ns.Open()")
    assert both_shown(tool)
    tool.run("ns.Close()")
    assert both_hidden(tool)


@pytest.mark.parametrize("window", ["screen", "controls"])
def test_toggle_with_only_one_window_shown_closes_both(tool, window):
    tool.run(f"ns.{window}:Show()")
    tool.run("ns.Toggle()")
    assert both_hidden(tool)


def test_hiding_the_whole_ui_does_not_close_the_tool(tool):
    # Alt+Z hides a parent: OnHide fires although the window itself is still "shown"
    tool.run("ns.Open() STUB.run(ns.controls, 'OnHide')")
    assert both_shown(tool)


def test_closing_the_controls_closes_the_screen(tool):
    tool.run("ns.Open() ns.controls:Hide()")
    assert both_hidden(tool)
