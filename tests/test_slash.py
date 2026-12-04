# SPDX-License-Identifier: GPL-3.0-or-later
"""The slash command: /greenscreentool and /gstool (the kit's standard set plus reset)."""

from helpers import PREFIX, both_hidden, both_shown, ev, says


def test_command_names(tool):
    assert tool.G.SLASH_GREENSCREENTOOL1 == "/greenscreentool"
    assert tool.G.SLASH_GREENSCREENTOOL2 == "/gstool"
    assert ev(tool, "SlashCmdList.GREENSCREENTOOL ~= nil")


def test_bare_command_toggles_the_tool(tool):
    tool.slash("")
    assert both_shown(tool)
    tool.slash("")
    assert both_hidden(tool)


def test_status_opens_the_status_window_with_the_screen_settings(tool):
    tool.slash("status")
    assert ev(tool, "GreenScreenToolStatusFrame:IsShown()")
    lines = tool.list(tool.run("return ns.kit.StatusLines()"))
    assert "Screen: layer medium, texture solid, colour #00FF00, size 400x300, format PNG" in lines
    assert "Minimap button: shown" in lines and "Errors this session: 0" in lines


def test_status_follows_the_settings(tool):
    tool.run(
        "ns.SetLayer(6) ns.SetTexture('snow') ns.SetColour(1, 0.5, 0) ns.SetShotFormat('jpg') ns.SetShotQuality(8)"
    )
    tool.run("ns.db.w, ns.db.h = 1280, 720")
    lines = tool.list(tool.run("return ns.kit.StatusLines()"))
    assert "Screen: layer fullscreen, texture snow, colour #FF8000, size 1280x720, format JPEG quality 8" in lines


def test_status_goes_to_chat_without_the_text_box_template(addon):
    addon.STUB.missing["ScrollingEditBoxTemplate"] = True
    addon.login()
    addon.slash("status")
    assert says(addon, "Screen: layer medium, texture solid, colour #00FF00, size 400x300, format PNG")


def test_help_lists_the_commands(tool):
    tool.slash("help")
    assert tool.chat[0] == PREFIX + "commands:"
    for line in (
        "  /greenscreentool - open or close the tool",
        "  /greenscreentool reset - colour, texture, layer and format back to the defaults",
        "  /greenscreentool minimap - on|off: show or hide the minimap button",
        "  /greenscreentool status - a copyable status report",
    ):
        assert PREFIX + line in tool.chat


def test_unknown_command_says_so(tool):
    tool.slash("bogus")
    assert tool.chat == [PREFIX + "unknown command 'bogus'. Try /greenscreentool help."]
    assert both_hidden(tool)


def test_commands_are_case_insensitive_and_trimmed(tool):
    tool.slash("  STATUS ")
    assert ev(tool, "GreenScreenToolStatusFrame:IsShown()")


def test_reset_command_opens_the_tool(tool):
    tool.slash("reset")
    assert both_shown(tool)
    assert says(tool, PREFIX + "colour, texture, layer and format are back to the defaults.")


def test_debug_switch(tool):
    tool.slash("debug on")
    assert ev(tool, "ns.db.debug") is True and says(tool, PREFIX + "debug log on.")
    tool.slash("debug off")
    assert ev(tool, "ns.db.debug") is False and says(tool, PREFIX + "debug log off.")
