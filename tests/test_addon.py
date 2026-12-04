# SPDX-License-Identifier: GPL-3.0-or-later
"""Runs the addon (real Lua 5.1 through lupa) over the stubbed WoW API in wowstub.lua, loading files in .toc order."""

from pathlib import Path

import pytest
from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parent.parent
STUB = (Path(__file__).resolve().parent / "wowstub.lua").read_text(encoding="utf-8")
LAYERS = ["BACKGROUND", "LOW", "MEDIUM", "HIGH", "DIALOG", "FULLSCREEN", "FULLSCREEN_DIALOG"]
OWN_GLOBALS = {
    "GreenScreenToolDB",
    "SLASH_GREENSCREENTOOL1",
    "SLASH_GREENSCREENTOOL2",
    "GreenScreenToolControls",
    "GreenScreenTool_OnAddonCompartmentClick",
    "GreenScreenTool_OnAddonCompartmentEnter",
    "GreenScreenTool_OnAddonCompartmentLeave",
}
GREEN_FILL = [0, 1, 0, 1]


def toc_files():
    lines = (ROOT / "GreenScreenTool.toc").read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in lines if l.strip().endswith(".lua") and not l.startswith(("Libs", "Kit"))]


class Game:
    """One fresh client. ex() runs Lua, ev() evaluates a Lua expression; NS is the addon's shared table."""

    def __init__(self, saved=None, missing=(), no_picker=False, no_libs=False, cvar="jpg"):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.lua.execute(STUB)
        for template in missing:
            self.ex(f'MISSING["{template}"] = true')
        if no_picker:
            self.ex("ColorPickerFrame = nil")
        if no_libs:
            self.ex("LIBS = {}")
        self.ex(f'CVARS.screenshotFormat = "{cvar}"')
        self.before = set(self.lua.globals().keys())
        if saved is not None:
            self.ex(f"GreenScreenToolDB = {saved}")
        loadstring = self.lua.eval("function(src, name) return assert(loadstring(src, name)) end")
        for name in toc_files():
            chunk = loadstring((ROOT / name.replace("\\", "/")).read_text(encoding="utf-8"), "@" + name)
            chunk("GreenScreenTool", self.lua.globals().NS)
        self.ex('FIRE("ADDON_LOADED", "GreenScreenTool")')

    def ex(self, code):
        self.lua.execute(code)

    def ev(self, expr):
        return self.lua.eval(expr)

    def new_globals(self):
        return set(self.lua.globals().keys()) - self.before

    def says(self, text):
        return any(text in line for line in self.ev("CHAT").values())

    def both_shown(self):
        return self.ev("NS.screen:IsShown()") and self.ev("NS.controls:IsShown()")

    def both_hidden(self):
        return not self.ev("NS.screen:IsShown()") and not self.ev("NS.controls:IsShown()")


@pytest.fixture
def make():
    games = []

    def build(**kwargs):
        games.append(Game(**kwargs))
        return games[-1]

    yield build
    for game in games:
        assert game.ev("ERRORS()") == 0, "the addon reported an error: " + str(list(game.ev("CHAT").values()))


@pytest.fixture
def game(make):
    return make()


# Loading ------------------------------------------------------------------------------------------------------------


def test_loads_clean(game):
    assert game.ev("NS.screen:IsShown()") is False
    assert game.ev("NS.controls:IsShown()") is False
    assert game.ev("VISIBLE_COUNT()") == 0
    assert game.new_globals() == OWN_GLOBALS
    assert game.ev("SlashCmdList.GREENSCREENTOOL ~= nil")
    assert game.ev("ONUPDATE_COUNT()") == 0
    assert game.ev("WATCHERS('ADDON_LOADED')") == 0  # nothing is watched at rest
    assert game.ev("WATCHERS('SCREENSHOT_SUCCEEDED') + WATCHERS('SCREENSHOT_FAILED')") == 0


def test_defaults(game):
    db = "NS.db."
    assert [game.ev(db + k) for k in ("schema", "x", "y", "w", "h", "layer", "texture")] == [
        1,
        0,
        0,
        400,
        300,
        3,
        "solid",
    ]
    assert [game.ev(f"NS.db.colour[{i}]") for i in (1, 2, 3)] == [0, 1, 0]
    assert game.ev("NS.screen:GetFrameStrata()") == "MEDIUM"
    # the controls start to the right of the default screen, clear of it
    assert game.ev("NS.db.cx - NS.controls:GetSize() / 2") >= game.ev("NS.db.x + NS.db.w / 2")


def test_bad_saved_values_are_clamped(make):
    game = make(
        saved='{ x = "left", y = 1e999, w = 99999, h = -5, cx = 0/0, cy = {}, colour = { 2, "x", -1 }, '
        'texture = "lava", layer = 99, minimap = "no", restoreFormat = 5 }'
    )
    assert game.ev("NS.db.x") == 0
    assert game.ev("NS.db.y") == 20000
    assert (game.ev("NS.db.w"), game.ev("NS.db.h")) == (4000, 64)
    assert game.ev("NS.db.cx") == 360 and game.ev("NS.db.cy") == 0
    assert [game.ev(f"NS.db.colour[{i}]") for i in (1, 2, 3)] == [1, 1, 0]
    assert game.ev("NS.db.texture") == "solid"
    assert game.ev("NS.db.layer") == 7
    assert game.ev("type(NS.db.minimap)") == "table"
    assert game.ev("NS.db.restoreFormat") is None
    assert game.ev("NS.screen:GetSize()") == (4000, 64)
    game.ex("GreenScreenToolDB = nil")


def test_fractional_layer_is_rounded(make):
    assert make(saved="{ layer = 2.6 }").ev("NS.db.layer") == 3


# Open and close -----------------------------------------------------------------------------------------------------


def test_toggle_opens_and_closes_both(game):
    game.ex("NS.Toggle()")
    assert game.both_shown()
    game.ex("NS.Toggle()")
    assert game.both_hidden()
    game.ex("NS.Open()")
    assert game.both_shown()
    game.ex("NS.Close()")
    assert game.both_hidden()


@pytest.mark.parametrize("window", ["screen", "controls"])
def test_toggle_with_only_one_window_shown_closes_both(game, window):
    game.ex(f"NS.{window}:Show()")
    game.ex("NS.Toggle()")
    assert game.both_hidden()


def test_slash_command(game):
    game.ex('SlashCmdList.GREENSCREENTOOL("")')
    assert game.both_shown()
    game.ex('SlashCmdList.GREENSCREENTOOL("")')
    assert game.both_hidden()
    assert game.ev("SLASH_GREENSCREENTOOL1") == "/greenscreentool"
    game.ex('SlashCmdList.GREENSCREENTOOL("status")')
    assert game.says("layer medium, texture solid, colour #00FF00, size 400x300")
    game.ex('SlashCmdList.GREENSCREENTOOL("bogus")')
    assert game.says("usage: /greenscreentool")


def test_reset_restores_defaults_keeps_minimap_and_opens(game):
    game.ex("NS.db.minimap.minimapPos = 123")
    game.ex("NS.db.x, NS.db.w, NS.db.cx = 300, 900, 5")
    game.ex("NS.SetLayer(6) NS.SetTexture('sand') NS.SetColour(1, 0, 0)")
    game.ex('SlashCmdList.GREENSCREENTOOL("reset")')
    assert game.both_shown()
    assert [game.ev(f"NS.db.{k}") for k in ("x", "w", "cx", "layer", "texture")] == [0, 400, 360, 3, "solid"]
    assert [game.ev(f"NS.db.colour[{i}]") for i in (1, 2, 3)] == [0, 1, 0]
    assert game.ev("NS.db.minimap.minimapPos") == 123
    assert game.ev("NS.screen:GetSize()") == (400, 300)
    assert game.ev("NS.screen:GetFrameStrata()") == "MEDIUM"
    assert list(game.ev("NS.screen.textures[1].color").values()) == GREEN_FILL
    assert game.ev("NS.controls:GetCenter()") == (1320, 540)


def test_escape_closes_both(game):
    assert game.ev("UISpecialFrames[1]") == "GreenScreenToolControls"
    game.ex("NS.Open() ESCAPE()")
    assert game.both_hidden()


def test_close_button_has_its_own_handler(game):
    game.ex("NS.Open() NS.controls.CloseButton:Click()")
    assert game.both_hidden()
    assert game.ev("HIDEUIPANEL") == 0  # the stock X calls HideUIPanel, which is refused in combat


def test_controls_drag_only_by_title_bar(game):
    assert game.ev("NS.controls.scripts.OnDragStart") is None
    game.ex("NS.Open() NS.ui.bar:Fire('OnDragStart')")
    assert game.ev("NS.controls.moving")
    game.ex("NS.controls.cx, NS.controls.cy = 1000, 400 NS.ui.bar:Fire('OnDragStop')")
    assert (game.ev("NS.db.cx"), game.ev("NS.db.cy")) == (40, -140)
    assert game.ev("NS.controls.toplevel") and game.ev("NS.controls.clamped") and game.ev("NS.controls.movable")


# Screen -------------------------------------------------------------------------------------------------------------


def test_drag_saves_and_reanchors_by_centre(game):
    game.ex("NS.Open() NS.screen:Fire('OnDragStart')")
    assert game.ev("NS.screen.moving")
    game.ex("NS.screen.cx, NS.screen.cy = 1100, 500 NS.screen:Fire('OnDragStop')")
    assert (game.ev("NS.db.x"), game.ev("NS.db.y")) == (140, -40)
    assert game.ev("NS.screen.stopped")
    assert game.ev("NS.screen.points[1][1]") == "CENTER" and game.ev("#NS.screen.points") == 1
    assert game.ev("NS.screen.points[1][4]") == 140 and game.ev("NS.screen.points[1][5]") == -40


def test_resize_with_the_grip_saves_size_and_centre(game):
    game.ex("NS.Open() NS.grip:Fire('OnMouseDown', 'LeftButton')")
    assert game.ev("NS.screen.sizing") == "BOTTOMRIGHT"
    game.ex(
        "NS.screen:SetSize(500.4, 350) NS.screen.cx, NS.screen.cy = 1010, 500 NS.grip:Fire('OnMouseUp', 'LeftButton')"
    )
    assert (game.ev("NS.db.w"), game.ev("NS.db.h")) == (500, 350)
    assert (game.ev("NS.db.x"), game.ev("NS.db.y")) == (50, -40)
    assert game.ev("NS.screen.resizable") and list(game.ev("NS.screen.bounds").values()) == [64, 64, 4000, 4000]


def test_screen_never_takes_toplevel_or_mouse_from_the_border(game):
    assert not game.ev("NS.screen.toplevel")
    assert game.ev("NS.screen.mouse") is True and game.ev("NS.screen.clamped") is True
    assert game.ev("NS.border.mouse") is False
    assert game.ev("NS.screen.textures[1] ~= nil and #NS.screen.textures") == 1


def test_border_is_bronze_tooltip_frame_with_clear_centre(game):
    assert game.ev("NS.border.backdropColor[4]") == 0
    assert game.ev("NS.border.NineSlice.center[4]") == 0
    assert game.ev("NS.border.points[1][1]") == "TOPLEFT" and game.ev("NS.border.points[1][4]") == -4
    assert game.ev("NS.border.points[2][1]") == "BOTTOMRIGHT" and game.ev("NS.border.points[2][4]") == 4


# Layers -------------------------------------------------------------------------------------------------------------


def test_layer_buttons_clamp_at_the_ends(game):
    game.ex("NS.Open()")
    assert game.ev("NS.ui.layerText.text") == "Medium"
    for _ in range(10):
        game.ex("NS.ui.up:Click()")
    assert game.ev("NS.db.layer") == 7 and game.ev("NS.ui.layerText.text") == "Fullscreen dialog"
    assert game.ev("NS.ui.up:IsEnabled()") is False and game.ev("NS.ui.down:IsEnabled()") is True
    assert game.ev("NS.screen:GetFrameStrata()") == "FULLSCREEN_DIALOG"
    for _ in range(10):
        game.ex("NS.ui.down:Click()")
    assert game.ev("NS.db.layer") == 1 and game.ev("NS.ui.layerText.text") == "Background"
    assert game.ev("NS.ui.down:IsEnabled()") is False and game.ev("NS.ui.up:IsEnabled()") is True
    assert game.ev("NS.screen:GetFrameStrata()") == "BACKGROUND"


@pytest.mark.parametrize("layer", range(1, 8))
def test_controls_stay_above_the_screen(game, layer):
    game.ex(f"NS.SetLayer({layer})")
    screen, controls = game.ev("NS.screen:GetFrameStrata()"), game.ev("NS.controls:GetFrameStrata()")
    assert screen == LAYERS[layer - 1]
    assert LAYERS.index(controls) >= max(LAYERS.index(screen), LAYERS.index("DIALOG"))
    assert "TOOLTIP" not in LAYERS and game.ev("NS.screen:GetFrameLevel()") == 1
    assert (game.ev("NS.border:GetFrameLevel()"), game.ev("NS.grip:GetFrameLevel()")) == (2, 3)
    assert game.ev("NS.controls:GetFrameLevel()") > 3


# Colour -------------------------------------------------------------------------------------------------------------


def open_picker(game):
    game.ex("NS.Open() NS.ui.swatch:Click('LeftButton')")
    assert game.ev("ColorPickerFrame:IsShown()")


def test_picker_caps_the_screen_at_high_and_restores(game):
    game.ex("NS.SetLayer(6)")
    open_picker(game)
    assert game.ev("NS.screen:GetFrameStrata()") == "HIGH"
    assert game.ev("NS.controls:GetFrameStrata()") == "DIALOG"
    assert game.ev("NS.db.layer") == 6  # the choice itself is untouched
    game.ex("ColorPickerFrame:Hide()")
    assert game.ev("NS.screen:GetFrameStrata()") == "FULLSCREEN"
    assert game.ev("NS.controls:GetFrameStrata()") == "FULLSCREEN"


@pytest.mark.parametrize("layer", [1, 2, 4])
def test_picker_leaves_lower_layers_alone(game, layer):
    game.ex(f"NS.SetLayer({layer})")
    open_picker(game)
    assert game.ev("NS.screen:GetFrameStrata()") == LAYERS[layer - 1]


def test_picker_is_hooked_once_and_never_replaced(game):
    assert game.ev("#ColorPickerFrame.hooks.OnHide") == 1 and game.ev("#ColorPickerFrame.hooks.OnShow") == 1
    assert game.ev("next(ColorPickerFrame.scripts)") is None


def test_picker_changes_colour_live_and_cancel_restores(game):
    open_picker(game)
    assert game.ev("ColorPickerFrame.info.hasOpacity") is False
    game.ex("ColorPickerFrame.rgb = { 0.2, 0.4, 0.6 } ColorPickerFrame.info.swatchFunc()")
    assert [round(game.ev(f"NS.db.colour[{i}]"), 3) for i in (1, 2, 3)] == [0.2, 0.4, 0.6]
    assert [round(v, 3) for v in game.ev("NS.screen.textures[1].color").values()] == [0.2, 0.4, 0.6, 1]
    game.ex("ColorPickerFrame.info.cancelFunc()")
    assert [game.ev(f"NS.db.colour[{i}]") for i in (1, 2, 3)] == [0, 1, 0]
    assert list(game.ev("NS.screen.textures[1].color").values()) == GREEN_FILL


def test_right_click_resets_to_green(game):
    game.ex("NS.Open() NS.SetColour(0.5, 0.5, 0.5) NS.ui.swatch:Click('RightButton')")
    assert [game.ev(f"NS.db.colour[{i}]") for i in (1, 2, 3)] == [0, 1, 0]
    assert game.ev("ColorPickerFrame:IsShown()") is False


def test_swatch_tooltip_has_hex_and_hint(game):
    game.ex("NS.Open() NS.SetColour(1, 0.5, 0) NS.ui.swatch:Fire('OnEnter')")
    lines = list(game.ev("GameTooltip.lines").values())
    assert any("#FF8000" in line for line in lines) and any("<Right-click: back to green>" in line for line in lines)


# Texture ------------------------------------------------------------------------------------------------------------


def pick(game, i):
    game.ex(f"NS.ui.dropdown.entries[{i}].select()")


def test_dropdown_lists_the_textures_and_marks_the_current_one(game):
    assert [game.ev(f"NS.ui.dropdown.entries[{i}].text") for i in range(1, 5)] == ["Solid", "Grass", "Snow", "Sand"]
    pick(game, 3)
    assert [game.ev(f"NS.ui.dropdown.entries[{i}].isSelected()") for i in range(1, 5)] == [False, False, True, False]


def test_ground_textures_tile_and_dim_the_colour_row(game):
    game.ex("NS.Open() NS.SetColour(1, 0, 0)")
    pick(game, 2)
    fill = "NS.screen.textures[1]"
    assert game.ev(fill + ".file") == "Interface\\AddOns\\GreenScreenTool\\media\\grass"
    assert (game.ev(fill + ".wrapH"), game.ev(fill + ".wrapV")) == ("REPEAT", "REPEAT")
    assert game.ev(fill + ".horizTile") is True and game.ev(fill + ".vertTile") is True
    assert list(game.ev(fill + ".vertex").values()) == [1, 1, 1, 1]
    assert game.ev("NS.ui.swatch:IsEnabled()") is False and game.ev("NS.ui.colourLabel.font") == "GameFontDisable"
    assert game.ev("NS.ui.swatch.alpha") < 1
    game.ex("NS.ui.swatch:Click('LeftButton')")
    assert game.ev("ColorPickerFrame:IsShown()") is False
    for i, key in ((3, "snow"), (4, "sand")):
        pick(game, i)
        assert game.ev(fill + ".file").endswith("\\media\\" + key)
    pick(game, 1)  # back to solid: the colour, no tiling, no tint, the row alive again
    assert list(game.ev(fill + ".color").values()) == [1, 0, 0, 1] and game.ev(fill + ".file") is None
    assert game.ev(fill + ".horizTile") is False and game.ev(fill + ".vertTile") is False
    assert list(game.ev(fill + ".vertex").values()) == [1, 1, 1, 1]
    assert game.ev("NS.ui.swatch:IsEnabled()") is True and game.ev("NS.ui.colourLabel.font") == "GameFontNormal"
    assert game.ev("NS.ui.swatch.alpha") == 1


def test_dropdown_fallback_cycles(make):
    game = make(missing=["WowStyle1DropdownTemplate"])
    assert game.ev("NS.ui.dropdown") is None and game.ev("NS.ui.cycle.text") == "Solid"
    seen = []
    for _ in range(5):
        game.ex("NS.ui.cycle:Click()")
        seen.append(game.ev("NS.ui.cycle.text"))
    assert seen == ["Grass", "Snow", "Sand", "Solid", "Grass"]
    assert game.ev("NS.db.texture") == "grass"


# Screenshot ---------------------------------------------------------------------------------------------------------


def shoot(game):
    game.ex("NS.Open() NS.ui.shot:Fire('OnEnter') NS.ui.shot:Click()")


def assert_restored(game, shown=True):
    assert game.ev("CVARS.screenshotFormat") == "jpg" and game.ev("NS.db.restoreFormat") is None
    assert game.ev("WATCHERS('SCREENSHOT_SUCCEEDED') + WATCHERS('SCREENSHOT_FAILED')") == 0
    assert game.ev("NS.border:IsShown()") and game.ev("NS.grip:IsShown()")
    assert game.ev("NS.controls:IsShown()") is shown
    assert game.ev("ONUPDATE_COUNT()") == 0


def test_screenshot_hides_the_extras_and_saves_a_png(game):
    shoot(game)
    assert game.ev("GameTooltip.shown") is False
    assert game.ev("NS.screen:IsShown()") and not game.ev("NS.controls:IsShown()")
    assert not game.ev("NS.grip:IsShown()") and not game.ev("NS.border:IsShown()")
    assert game.ev("CVARS.screenshotFormat") == "png" and game.ev("NS.db.restoreFormat") == "jpg"
    assert game.ev("WATCHERS('SCREENSHOT_SUCCEEDED')") == 1 and game.ev("WATCHERS('SCREENSHOT_FAILED')") == 1
    assert game.ev("SCREENSHOTS") == 0  # not yet: the hidden widgets must leave the rendered frame first
    game.ex("ADVANCE(0.1)")
    assert game.ev("SCREENSHOTS") == 1
    game.ex("FIRE('SCREENSHOT_SUCCEEDED')")
    assert_restored(game)
    assert game.says("saved to the Screenshots folder")
    game.ex("ADVANCE(10)")  # the fallback timer of a finished shot does nothing
    assert game.ev("SCREENSHOTS") == 1 and game.ev("ERRORS()") == 0


def test_screenshot_failure_event_restores(game):
    shoot(game)
    game.ex("ADVANCE(0.1) FIRE('SCREENSHOT_FAILED')")
    assert_restored(game)
    assert game.says("the screenshot failed")


def test_screenshot_call_that_throws_restores(game):
    game.ex("SCREENSHOT_FAILS = true")
    shoot(game)
    game.ex("ADVANCE(0.1)")
    assert_restored(game)
    assert game.says("the screenshot failed")


def test_screenshot_timeout_restores(game):
    shoot(game)
    game.ex("ADVANCE(4.9)")
    assert game.ev("CVARS.screenshotFormat") == "png"
    game.ex("ADVANCE(0.2)")
    assert_restored(game)
    assert game.says("did not confirm")


def test_screenshot_ignored_while_in_progress_or_closed(game):
    game.ex("NS.TakeScreenshot()")  # screen is closed
    assert game.ev("CVARS.screenshotFormat") == "jpg" and game.ev("PENDING_TIMERS()") == 0
    shoot(game)
    game.ex("NS.TakeScreenshot()")
    assert game.ev("PENDING_TIMERS()") == 2 and game.ev("NS.db.restoreFormat") == "jpg"
    game.ex("FIRE('SCREENSHOT_SUCCEEDED')")
    assert_restored(game)


def test_stale_timer_from_an_earlier_shot_does_not_end_a_later_one(game):
    shoot(game)
    game.ex("FIRE('SCREENSHOT_SUCCEEDED') ADVANCE(1)")  # shot 1 done at once; its 5 s timer is still pending
    shoot(game)
    game.ex("ADVANCE(4.05)")  # now 5.05: shot 1's timer fires, shot 2 started at 1.0
    assert game.ev("CVARS.screenshotFormat") == "png" and not game.ev("NS.controls:IsShown()")
    game.ex("ADVANCE(1)")  # shot 2's own timer
    assert_restored(game)


def test_closing_the_tool_during_a_shot_is_not_undone(game):
    shoot(game)
    game.ex("NS.Toggle()")  # the minimap button: the screen is still up, so this closes
    assert game.both_hidden()
    game.ex("FIRE('SCREENSHOT_SUCCEEDED')")
    assert_restored(game, shown=False)
    assert game.both_hidden()


def test_controls_hidden_for_a_shot_do_not_close_the_screen(game):
    shoot(game)
    assert game.ev("NS.screen:IsShown()")
    game.ex("ADVANCE(6)")
    assert game.both_shown()


FILL = "NS.screen.textures[1]"


def pair(game):
    game.ex("NS.Open() NS.ui.pair:Fire('OnEnter') NS.ui.pair:Click()")


def fill_colour(game):
    return list(game.ev(FILL + ".color").values())


def test_cutout_pair_shoots_black_then_white_then_restores(game):
    game.ex("NS.SetTexture('grass')")
    pair(game)
    assert fill_colour(game) == [0, 0, 0, 1] and not game.ev("NS.border:IsShown()")
    assert game.ev("CVARS.screenshotFormat") == "png"
    game.ex("ADVANCE(0.1)")
    assert game.ev("SCREENSHOTS") == 1
    game.ex("FIRE('SCREENSHOT_SUCCEEDED')")
    assert fill_colour(game) == [1, 1, 1, 1] and not game.ev("NS.controls:IsShown()")
    game.ex("ADVANCE(1.05)")
    assert game.ev("SCREENSHOTS") == 1  # not yet: the client names shots to the second
    game.ex("ADVANCE(0.1)")
    assert game.ev("SCREENSHOTS") == 2
    game.ex("FIRE('SCREENSHOT_SUCCEEDED')")
    assert_restored(game)
    assert game.ev(FILL + ".file").endswith(r"\media\grass") and game.ev("NS.db.texture") == "grass"
    assert game.says("a black and a white PNG")
    game.ex("ADVANCE(10)")
    assert game.ev("SCREENSHOTS") == 2 and game.ev("ERRORS()") == 0


def test_cutout_pair_is_never_jpeg(game):
    game.ex("NS.SetShotFormat('jpg')")
    pair(game)
    assert game.ev("CVARS.screenshotFormat") == "png"
    game.ex("NS.SetShotFormat('tga')")  # a change mid-pair applies to the next one
    game.ex("ADVANCE(0.1) FIRE('SCREENSHOT_SUCCEEDED') ADVANCE(1.1) FIRE('SCREENSHOT_SUCCEEDED')")
    assert_restored(game)
    game.ex("NS.SetShotFormat('tga')")
    pair(game)
    assert game.ev("CVARS.screenshotFormat") == "tga"


def test_cutout_pair_failure_on_the_second_shot_restores(game):
    game.ex("NS.SetColour(1, 0, 0)")
    pair(game)
    game.ex("ADVANCE(0.1) FIRE('SCREENSHOT_SUCCEEDED') ADVANCE(1.1) FIRE('SCREENSHOT_FAILED')")
    assert_restored(game)
    assert fill_colour(game) == [1, 0, 0, 1]
    assert game.says("the screenshot failed")


def test_cutout_pair_times_out_per_shot(game):
    pair(game)
    game.ex("ADVANCE(4) FIRE('SCREENSHOT_SUCCEEDED')")  # the first shot's timer must not end the second
    game.ex("ADVANCE(1.5)")
    assert game.ev("SCREENSHOTS") == 2 and not game.ev("NS.border:IsShown()")
    game.ex("ADVANCE(5)")
    assert_restored(game)
    assert game.says("did not confirm") and fill_colour(game) == GREEN_FILL


def test_screenshot_ignored_during_a_pair(game):
    pair(game)
    game.ex("NS.TakeScreenshot() NS.TakeCutoutPair() ADVANCE(0.1)")
    assert game.ev("SCREENSHOTS") == 1


def test_leftover_format_is_restored_at_load(make):
    game = make(saved='{ restoreFormat = "jpg" }', cvar="png")
    assert game.ev("CVARS.screenshotFormat") == "jpg" and game.ev("NS.db.restoreFormat") is None


def test_junk_leftover_format_is_ignored_at_load(make):
    game = make(saved="{ restoreFormat = 7 }", cvar="png")
    assert game.ev("CVARS.screenshotFormat") == "png"


# Minimap ------------------------------------------------------------------------------------------------------------


def test_minimap_launcher_and_compartment_toggle(game):
    assert game.ev("ICONS.GreenScreenTool.object.type") == "launcher"
    assert game.ev("ICONS.GreenScreenTool.db == NS.db.minimap")
    assert game.ev("ICONS.GreenScreenTool.object.icon") == "Interface\\AddOns\\GreenScreenTool\\media\\icon"
    game.ex("ICONS.GreenScreenTool.object.OnClick(nil, 'RightButton')")
    assert game.both_shown()
    game.ex("GreenScreenTool_OnAddonCompartmentClick()")
    assert game.both_hidden()
    game.ex("GameTooltip:SetOwner(nil) ICONS.GreenScreenTool.object.OnTooltipShow(GameTooltip)")
    assert game.ev("GameTooltip.lines[1]") == "Green Screen Tool"
    assert "<Click: open or close>" in game.ev("GameTooltip.lines[2]")
    game.ex("GreenScreenTool_OnAddonCompartmentEnter(nil, {}) ")
    assert game.ev("GameTooltip.shown")
    game.ex("GreenScreenTool_OnAddonCompartmentLeave()")
    assert not game.ev("GameTooltip.shown")


# Missing templates and libraries ------------------------------------------------------------------------------------

FALLBACKS = {
    "no-tooltip-border": ["TooltipBackdropTemplate"],
    "no-border-at-all": ["TooltipBackdropTemplate", "BackdropTemplate"],
    "no-resize-button": ["PanelResizeButtonTemplate"],
    "basic-window": ["ButtonFrameTemplate"],
    "backdrop-window": ["ButtonFrameTemplate", "BasicFrameTemplateWithInset"],
    "plain-window": ["ButtonFrameTemplate", "BasicFrameTemplateWithInset", "BackdropTemplate"],
    "no-dropdown": ["WowStyle1DropdownTemplate"],
    "no-close-button": ["ButtonFrameTemplate", "BasicFrameTemplateWithInset", "BackdropTemplate", "UIPanelCloseButton"],
    "everything-optional": [
        "TooltipBackdropTemplate",
        "BackdropTemplate",
        "PanelResizeButtonTemplate",
        "ButtonFrameTemplate",
        "BasicFrameTemplateWithInset",
        "WowStyle1DropdownTemplate",
        "UIPanelCloseButton",
    ],
}


@pytest.mark.parametrize("missing", FALLBACKS.values(), ids=FALLBACKS.keys())
def test_missing_templates_still_work(make, missing):
    game = make(missing=missing)
    game.ex("NS.Toggle()")
    assert game.both_shown()
    game.ex("NS.ui.up:Click() NS.ui.down:Click() NS.ui.swatch:Click('LeftButton') ColorPickerFrame:Hide()")
    game.ex("NS.SetTexture('snow') NS.SetTexture('solid')")
    game.ex("NS.grip:Fire('OnMouseDown', 'LeftButton') NS.grip:Fire('OnMouseUp', 'LeftButton')")
    assert game.ev("NS.screen.sizing") is None and game.ev("NS.screen.stopped")
    shoot(game)
    game.ex("ADVANCE(0.1) FIRE('SCREENSHOT_SUCCEEDED')")
    assert_restored(game)
    game.ex("NS.controls.CloseButton:Click()")
    assert game.both_hidden()
    assert game.ev("HIDEUIPANEL") == 0
    assert game.ev("ONUPDATE_COUNT()") == 0


def test_backdrop_fallback_border(make):
    game = make(missing=["TooltipBackdropTemplate"])
    info = game.ev("NS.border.backdrop")
    assert info.edgeFile == "Interface\\Tooltips\\UI-Tooltip-Border" and info.edgeSize == 16 and info.bgFile is None
    assert game.ev("NS.border.backdropColor[4]") == 0


def test_resize_grip_fallback_uses_the_chat_grabber(make):
    game = make(missing=["PanelResizeButtonTemplate"])
    assert game.ev("NS.grip.normal") == "Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Up"
    assert game.ev("NS.grip.pushed") == "Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Down"
    game.ex("NS.Open() NS.grip:Fire('OnMouseDown', 'LeftButton')")
    assert game.ev("NS.screen.sizing") == "BOTTOMRIGHT"
    game.ex("NS.screen:SetSize(300, 200) NS.grip:Fire('OnMouseUp', 'LeftButton')")
    assert (game.ev("NS.db.w"), game.ev("NS.db.h")) == (300, 200)


def test_window_titles(make):
    assert make().ev("NS.controls.title") == "Green Screen Tool"
    assert make(missing=["ButtonFrameTemplate"]).ev("NS.controls.TitleText.text") == "Green Screen Tool"


def test_no_color_picker_is_safe(make):
    game = make(no_picker=True)
    game.ex("NS.Open() NS.SetLayer(7) NS.ui.swatch:Click('LeftButton') NS.ui.swatch:Click('RightButton')")
    assert game.ev("NS.screen:GetFrameStrata()") == "FULLSCREEN_DIALOG"


def test_no_libraries_is_safe(make):
    game = make(no_libs=True)
    game.ex("NS.Toggle()")
    assert game.both_shown()
    assert game.ev("ERRORS()") == 1  # said once, quietly
    game.ex("CHAT = {}")  # the fixture would otherwise count that one line


def test_errors_are_reported_once(make):
    game = make()
    game.ex("NS.Reset = function() error('boom') end")
    game.ex('SlashCmdList.GREENSCREENTOOL("reset") SlashCmdList.GREENSCREENTOOL("reset")')
    assert game.ev("ERRORS()") == 1
    game.ex("CHAT = {}")


def test_hiding_the_whole_ui_does_not_close_the_tool(game):
    # Alt+Z hides a parent: OnHide fires although the window itself is still "shown"
    game.ex('NS.Open() NS.controls:Fire("OnHide")')
    assert game.both_shown()


# Screenshot format ----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("index", "key", "name"), [(1, "png", "PNG"), (2, "tga", "TGA"), (3, "jpg", "JPEG")])
def test_chosen_format_is_used_for_the_shot_then_restored(make, index, key, name):
    game = make(cvar="jpeg")
    game.ex(f"NS.Open() NS.ui.formatDropdown.entries[{index}].select()")
    assert game.ev("NS.db.format") == key
    assert game.ev("CVARS.screenshotFormat") == "jpeg"  # choosing alone changes nothing in the client
    game.ex("NS.TakeScreenshot()")
    assert game.ev("CVARS.screenshotFormat") == key
    game.ex('FIRE("SCREENSHOT_SUCCEEDED")')
    assert game.ev("CVARS.screenshotFormat") == "jpeg"
    assert game.says(f"as a {name}.")


def test_format_defaults_validates_and_resets(make):
    game = make(saved='{ format = "bmp" }')
    assert game.ev("NS.db.format") == "png"
    game.ex("NS.SetShotFormat('gif')")
    assert game.ev("NS.db.format") == "png"
    game.ex("NS.SetShotFormat('tga') NS.Reset()")
    assert game.ev("NS.db.format") == "png"


def test_format_falls_back_to_a_cycling_button(make):
    game = make(missing=["WowStyle1DropdownTemplate"])
    seen = [game.ev("NS.ui.formatCycle.text")]
    for _ in range(3):
        game.ex("NS.ui.formatCycle:Click()")
        seen.append(game.ev("NS.ui.formatCycle.text"))
    assert seen == ["PNG", "TGA", "JPEG", "PNG"]


# JPEG quality ---------------------------------------------------------------------------------------------------------


def test_quality_row_shows_for_jpeg_only_and_the_title_stays_put(game):
    game.ex("NS.Open()")
    top = "NS.controls.points[#NS.controls.points][5] + select(2, NS.controls:GetSize()) / 2"
    before = game.ev(top)
    assert not game.ev("NS.ui.quality:IsShown()")
    game.ex("NS.SetShotFormat('jpg')")
    assert game.ev("NS.ui.quality:IsShown()") and game.ev("NS.ui.qualityText.text") == "10"
    assert game.ev("select(2, NS.controls:GetSize())") == 238
    assert game.ev(top) == before
    game.ex("NS.SetShotFormat('tga')")
    assert not game.ev("NS.ui.quality:IsShown()")
    assert game.ev("select(2, NS.controls:GetSize())") == 206


def test_slider_sets_quality_used_for_the_shot_then_restored(game):
    game.ex("NS.Open() NS.SetShotFormat('jpg') NS.ui.quality.Slider:SetValue(7)")
    assert game.ev("NS.db.quality") == 7 and game.ev("NS.ui.qualityText.text") == "7"
    game.ex("NS.TakeScreenshot()")
    assert game.ev("CVARS.screenshotQuality") == "7"
    game.ex("FIRE('SCREENSHOT_SUCCEEDED')")
    assert game.ev("CVARS.screenshotQuality") == "3" and game.ev("NS.db.restoreQuality") is None


def test_lossless_shot_leaves_quality_alone(game):
    game.ex("NS.Open() NS.TakeScreenshot()")
    assert game.ev("CVARS.screenshotQuality") == "3" and game.ev("NS.db.restoreQuality") is None


def test_saved_quality_is_clamped_and_a_stranded_one_restored(make):
    game = make(saved='{ quality = 55, restoreQuality = "3" }')
    assert game.ev("NS.db.quality") == 10 and game.ev("CVARS.screenshotQuality") == "3"
    assert game.ev("NS.db.restoreQuality") is None


def test_bare_slider_fallback(make):
    game = make(missing=["MinimalSliderWithSteppersTemplate"])
    game.ex("NS.Open() NS.SetShotFormat('jpg') NS.ui.quality:SetValue(4)")
    assert game.ev("NS.db.quality") == 4


def test_reset_icon_returns_to_green_and_dims_when_already_there(game):
    game.ex("NS.Open()")
    assert game.ev("NS.ui.reset:IsEnabled()") is False and game.ev("NS.ui.reset.alpha") < 1
    game.ex("NS.SetColour(0.07, 1, 0)")
    assert game.ev("NS.ui.reset:IsEnabled()") is True
    game.ex("NS.ui.reset:Click()")
    assert [game.ev(f"NS.db.colour[{i}]") for i in (1, 2, 3)] == [0, 1, 0]
    assert game.ev("NS.ui.reset:IsEnabled()") is False
    game.ex("NS.SetColour(1, 0, 0) NS.SetTexture('snow')")
    assert game.ev("NS.ui.reset:IsEnabled()") is False
