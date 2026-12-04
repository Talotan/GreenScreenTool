# SPDX-License-Identifier: GPL-3.0-or-later
"""An error in a handler is counted and announced once, never thrown into the game."""

from helpers import both_shown, says


def count(addon):
    return addon.run("return ns.kit.errorCount")


def announcements(addon):
    return [line for line in addon.chat if "an error occurred" in line]


def break_layer_buttons(addon):
    addon.errors_expected = True
    addon.run("ns.Open() ns.SetLayer = function() error('boom') end")


def test_a_failing_button_is_counted_not_thrown(tool):
    break_layer_buttons(tool)
    tool.run("ns.ui.up:Click()")
    assert count(tool) == 1
    assert tool.errors == []  # nothing reached the game's error handler
    assert tool.run("return ns.kit.errorsByWhere['button Up']") == 1
    assert both_shown(tool)


def test_the_player_is_told_once_per_session(tool):
    break_layer_buttons(tool)
    tool.run("ns.ui.up:Click() ns.ui.up:Click() ns.ui.up:Click()")
    assert count(tool) == 3  # every error is counted
    assert len(announcements(tool)) == 1  # but said once
    assert says(tool, "Type /greenscreentool status for details.")


def test_errors_in_different_handlers_are_all_counted(tool):
    break_layer_buttons(tool)
    tool.run("ns.SaveCentre = function() error('boom') end")
    tool.run("ns.ui.up:Click()")
    tool.run("STUB.run(ns.screen, 'OnDragStart') STUB.run(ns.screen, 'OnDragStop')")
    assert count(tool) == 2
    assert tool.run("return ns.kit.errorsByWhere['screen drag']") == 1
    assert len(announcements(tool)) == 1


def test_the_errors_show_in_the_status_and_are_saved(tool):
    break_layer_buttons(tool)
    tool.run("ns.ui.up:Click()")
    lines = tool.list(tool.run("return ns.kit.StatusLines()"))
    assert "Errors this session: 1" in lines
    assert any("button Up" in line and "boom" in line for line in lines)
    saved = tool.to_py(tool.G.GreenScreenToolDB)
    assert len(saved["errors"]) == 1 and "button Up" in saved["errors"][0]


def test_a_failing_slash_command_is_counted_not_thrown(tool):
    tool.errors_expected = True
    tool.run("ns.kit.AddCommand('boom', 'fails', function() error('boom') end)")
    tool.slash("boom")
    assert count(tool) == 1 and tool.errors == []
    assert tool.run("return ns.kit.errorsByWhere['slash boom']") == 1


def test_a_failing_screenshot_setup_is_counted_not_thrown(tool):
    tool.errors_expected = True
    tool.run("ns.Open()")
    tool.run("ns.Borrow = function() error('boom') end")  # the shot's setup fails
    tool.run("ns.ui.shot:Click()")
    assert count(tool) == 1 and tool.errors == []
