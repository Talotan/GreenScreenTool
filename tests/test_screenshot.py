# SPDX-License-Identifier: GPL-3.0-or-later
"""Screenshots: a single shot and a cutout pair run as sequences that borrow the client's settings and always put
them back (on the result event, on a failure, on a timeout, or at the next login after a crash)."""

import pytest
from conftest import ROOT
from helpers import (
    GREEN,
    assert_restored,
    both_hidden,
    both_shown,
    cvar,
    ev,
    fill,
    fill_colour,
    menu,
    pick,
    says,
    shoot,
    shoot_pair,
    shown,
    watching,
)
from kitharness import Addon

# A single shot -------------------------------------------------------------------------------------------------------------


def test_screenshot_hides_the_extras_and_saves_a_png(tool):
    shoot(tool)
    assert ev(tool, "GameTooltip:IsShown()") is False
    assert shown(tool, "screen") and not shown(tool, "controls")
    assert not shown(tool, "grip") and not shown(tool, "border")
    assert cvar(tool, "screenshotFormat") == "png" and ev(tool, "ns.db.restoreFormat") == "jpg"
    assert watching(tool) and tool.registered_events()["SCREENSHOT_SUCCEEDED"] == 1
    assert tool.registered_events()["SCREENSHOT_FAILED"] == 1
    assert tool.STUB.screenshots == 0  # not yet: the hidden widgets must leave the rendered frame first
    tool.advance(0.1)
    assert tool.STUB.screenshots == 1
    tool.fire("SCREENSHOT_SUCCEEDED")
    assert_restored(tool)
    assert says(tool, "saved to the Screenshots folder as a PNG.")
    tool.advance(10)  # the fallback timer of a finished shot does nothing
    assert tool.STUB.screenshots == 1


def test_nothing_is_watched_or_pending_after_a_shot(tool):
    shoot(tool)
    tool.advance(0.1)
    tool.fire("SCREENSHOT_SUCCEEDED")
    tool.advance(10)
    assert tool.registered_events() == {} and tool.pending_timers() == 0


def test_screenshot_failure_event_restores(tool):
    shoot(tool)
    tool.advance(0.1)
    tool.fire("SCREENSHOT_FAILED")
    assert_restored(tool)
    assert says(tool, "the screenshot failed")


def test_screenshot_call_that_throws_restores(tool):
    tool.STUB.screenshotFails = True
    shoot(tool)
    tool.advance(0.1)
    assert_restored(tool)
    assert says(tool, "the screenshot failed")
    assert ev(tool, "ns.kit.errorCount") == 0  # a refused call is an outcome, not a bug


def test_screenshot_timeout_restores(tool):
    shoot(tool)
    tool.advance(4.9)
    assert cvar(tool, "screenshotFormat") == "png"
    tool.advance(0.2)
    assert_restored(tool)
    assert says(tool, "did not confirm")


def test_screenshot_ignored_while_in_progress_or_closed(tool):
    tool.run("ns.TakeScreenshot()")  # the screen is closed
    assert cvar(tool, "screenshotFormat") == "jpg" and tool.pending_timers() == 0
    shoot(tool)
    tool.run("ns.TakeScreenshot()")
    assert tool.pending_timers() == 2 and ev(tool, "ns.db.restoreFormat") == "jpg"
    tool.fire("SCREENSHOT_SUCCEEDED")
    assert_restored(tool)


def test_stale_timer_from_an_earlier_shot_does_not_end_a_later_one(tool):
    shoot(tool)
    tool.fire("SCREENSHOT_SUCCEEDED")
    tool.advance(1)  # shot 1 is done at once; its 5 s timer is still pending
    shoot(tool)
    tool.advance(4.05)  # now 5.05: shot 1's timer fires, shot 2 started at 1.0
    assert cvar(tool, "screenshotFormat") == "png" and not shown(tool, "controls")
    tool.advance(1)  # shot 2's own timer
    assert_restored(tool)


def test_closing_the_tool_during_a_shot_is_not_undone(tool):
    shoot(tool)
    tool.run("ns.Toggle()")  # the minimap button: the screen is still up, so this closes
    assert both_hidden(tool)
    tool.fire("SCREENSHOT_SUCCEEDED")
    assert_restored(tool, shown_controls=False)
    assert both_hidden(tool)


def test_controls_hidden_for_a_shot_do_not_close_the_screen(tool):
    shoot(tool)
    assert shown(tool, "screen")
    tool.advance(6)
    assert both_shown(tool)


def test_a_shot_hides_only_its_own_tooltip(tool):
    tool.run("ns.Open() GameTooltip:SetOwner(UIParent, 'ANCHOR_RIGHT') GameTooltip:Show()")
    tool.run("ns.ui.shot:Click()")
    assert ev(tool, "GameTooltip:IsShown()")  # someone else's tooltip stays


# The chosen format ---------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("name", "key"), [("PNG", "png"), ("TGA", "tga"), ("JPEG", "jpg")])
def test_chosen_format_is_used_for_the_shot_then_restored(addon, name, key):
    addon.login()
    addon.STUB.cvars.screenshotFormat = "jpeg"
    addon.run("ns.Open()")
    pick(addon, "ns.ui.formatDropdown", name)
    assert ev(addon, "ns.db.format") == key
    assert cvar(addon, "screenshotFormat") == "jpeg"  # choosing alone changes nothing in the client
    addon.run("ns.TakeScreenshot()")
    assert cvar(addon, "screenshotFormat") == key
    addon.fire("SCREENSHOT_SUCCEEDED")
    assert cvar(addon, "screenshotFormat") == "jpeg"
    assert says(addon, f"as a {name}.")


def test_jpeg_shot_borrows_the_quality_too_then_restores_both(tool):
    tool.run("ns.Open() ns.SetShotFormat('jpg') ns.ui.quality.Slider:SetValue(7)")
    tool.run("ns.TakeScreenshot()")
    assert cvar(tool, "screenshotFormat") == "jpg" and cvar(tool, "screenshotQuality") == "7"
    assert ev(tool, "ns.db.restoreQuality") == "3"
    tool.fire("SCREENSHOT_SUCCEEDED")
    assert cvar(tool, "screenshotQuality") == "3" and ev(tool, "ns.db.restoreQuality") is None
    assert ev(tool, "ns.db.restoreFormat") is None
    assert says(tool, "as a JPEG.")


def test_lossless_shot_leaves_quality_alone(tool):
    tool.run("ns.Open() ns.TakeScreenshot()")
    assert cvar(tool, "screenshotQuality") == "3" and ev(tool, "ns.db.restoreQuality") is None


def test_format_menu_is_not_a_shot(tool):
    pick(tool, "ns.ui.formatDropdown", "TGA")
    assert menu(tool, "ns.ui.formatDropdown")[1] == [False, True, False]
    assert tool.STUB.screenshots == 0 and not watching(tool)


# A cutout pair -----------------------------------------------------------------------------------------------------------------


def test_cutout_pair_shoots_black_then_white_then_restores(tool):
    tool.run("ns.SetTexture('grass')")
    shoot_pair(tool)
    assert fill_colour(tool) == [0, 0, 0, 1] and not shown(tool, "border")
    assert cvar(tool, "screenshotFormat") == "png"
    tool.advance(0.1)
    assert tool.STUB.screenshots == 1
    tool.fire("SCREENSHOT_SUCCEEDED")
    assert fill_colour(tool) == [1, 1, 1, 1] and not shown(tool, "controls")
    tool.advance(1.05)
    assert tool.STUB.screenshots == 1  # not yet: the client names shots to the second
    tool.advance(0.1)
    assert tool.STUB.screenshots == 2
    tool.fire("SCREENSHOT_SUCCEEDED")
    assert_restored(tool)
    assert fill(tool, "file") == "Interface\\AddOns\\GreenScreenTool\\media\\grass"
    assert ev(tool, "ns.db.texture") == "grass"
    assert says(tool, "a black and a white PNG")
    tool.advance(10)
    assert tool.STUB.screenshots == 2


def test_cutout_pair_is_never_jpeg(tool):
    tool.run("ns.SetShotFormat('jpg')")
    shoot_pair(tool)
    assert cvar(tool, "screenshotFormat") == "png"
    tool.run("ns.SetShotFormat('tga')")  # a change mid-pair applies to the next one
    tool.advance(0.1)
    tool.fire("SCREENSHOT_SUCCEEDED")
    tool.advance(1.1)
    tool.fire("SCREENSHOT_SUCCEEDED")
    assert_restored(tool)
    assert says(tool, "a black and a white PNG")
    shoot_pair(tool)
    assert cvar(tool, "screenshotFormat") == "tga"


def test_cutout_pair_failure_on_the_second_shot_restores(tool):
    tool.run("ns.SetColour(1, 0, 0)")
    shoot_pair(tool)
    tool.advance(0.1)
    tool.fire("SCREENSHOT_SUCCEEDED")
    tool.advance(1.1)
    tool.fire("SCREENSHOT_FAILED")
    assert_restored(tool)
    assert fill_colour(tool) == [1, 0, 0, 1]
    assert says(tool, "the screenshot failed")


def test_cutout_pair_times_out_per_shot(tool):
    shoot_pair(tool)
    tool.advance(4)
    tool.fire("SCREENSHOT_SUCCEEDED")  # the first shot's timer must not end the second
    tool.advance(1.5)
    assert tool.STUB.screenshots == 2 and not shown(tool, "border")
    tool.advance(5)
    assert_restored(tool)
    assert says(tool, "did not confirm") and fill_colour(tool) == GREEN + [1]


def test_screenshot_ignored_during_a_pair(tool):
    shoot_pair(tool)
    tool.run("ns.TakeScreenshot() ns.TakeCutoutPair()")
    tool.advance(0.1)
    assert tool.STUB.screenshots == 1


# A shot cut short ----------------------------------------------------------------------------------------------------------------


def test_leftover_format_is_restored_at_load(addon):
    addon.STUB.cvars.screenshotFormat = "png"
    addon.login({"GreenScreenToolDB": {"restoreFormat": "jpg"}})
    assert cvar(addon, "screenshotFormat") == "jpg" and ev(addon, "ns.db.restoreFormat") is None


def test_leftover_quality_is_restored_at_load(addon):
    addon.STUB.cvars.screenshotQuality = "7"
    addon.login({"GreenScreenToolDB": {"quality": 55, "restoreQuality": "3"}})
    assert cvar(addon, "screenshotQuality") == "3" and ev(addon, "ns.db.restoreQuality") is None
    assert ev(addon, "ns.db.quality") == 10


def test_junk_leftover_format_is_ignored_at_load(addon):
    addon.STUB.cvars.screenshotFormat = "png"
    addon.login({"GreenScreenToolDB": {"restoreFormat": 7}})
    assert cvar(addon, "screenshotFormat") == "png" and ev(addon, "ns.db.restoreFormat") is None


def test_a_crash_during_a_shot_is_put_right_at_the_next_login(tool):
    shoot(tool)
    saved = tool.to_py(tool.G.GreenScreenToolDB)  # what the client wrote when the game died
    assert saved["restoreFormat"] == "jpg"
    again = Addon(ROOT, layers=[ROOT / "tests" / "gst.lua"])
    again.STUB.cvars.screenshotFormat = "png"  # the client kept the borrowed setting
    again.login({"GreenScreenToolDB": saved})
    assert again.STUB.cvars.screenshotFormat == "jpg"
    assert ev(again, "ns.db.restoreFormat") is None
    assert again.errors == [] and ev(again, "ns.kit.errorCount") == 0
