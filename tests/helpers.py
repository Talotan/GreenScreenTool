# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared helpers for Green Screen Tool's tests. `addon` is a kitharness Addon; Lua runs with `ns` and `STUB` in scope."""

LAYERS = ["BACKGROUND", "LOW", "MEDIUM", "HIGH", "DIALOG", "FULLSCREEN", "FULLSCREEN_DIALOG"]
GREEN = [0, 1, 0]
PREFIX = "|cffffd100Green Screen Tool|r: "
UI_CENTRE = (960, 540)  # the middle of the stub's 1920x1080 UIParent

# The screen's fill texture: the one Texture child of the screen frame (its state, as the stub records it).
FILL = (
    "local fill\n"
    "for _, c in ipairs(STUB.state(ns.screen).children) do\n"
    "    if STUB.isA(c, 'Texture') then fill = STUB.state(c) end\n"
    "end\n"
)


def ev(addon, expr):
    """Evaluate a Lua expression."""
    return addon.run(f"return {expr}")


def fill(addon, field):
    """A field of the screen's fill texture (colour, file, horizTile, wrapH, vertex ...) as Python values."""
    return addon.to_py(addon.run(FILL + f"return fill.{field}"))


def fill_colour(addon):
    return fill(addon, "color")


def colour(addon):
    return addon.to_py(ev(addon, "ns.db.colour"))


def db(addon):
    return addon.to_py(ev(addon, "ns.db"))


def says(addon, text):
    """True when a chat line holds the text."""
    return any(text in line for line in addon.chat)


def shown(addon, name):
    return ev(addon, f"ns.{name}:IsShown()")


def both_shown(addon):
    return shown(addon, "screen") and shown(addon, "controls")


def both_hidden(addon):
    return not shown(addon, "screen") and not shown(addon, "controls")


def strata(addon, name):
    return ev(addon, f"ns.{name}:GetFrameStrata()")


def point(addon, frame_expr, index=1):
    """A frame's anchor as (point, relative point, x, y), the relative frame being UIParent."""
    p, _rel, rel_point, x, y = addon.run(f"return {frame_expr}:GetPoint({index})")
    return p, rel_point, x, y


def place(addon, frame_expr, cx, cy, point="CENTER"):
    """Anchor a frame the way the client leaves it after a drag: `point` at (cx, cy) from the screen's bottom left."""
    addon.run(f"local f = {frame_expr} f:ClearAllPoints() f:SetPoint('{point}', UIParent, 'BOTTOMLEFT', {cx}, {cy})")


def tooltip(addon):
    """The game tooltip's lines as strings."""
    return addon.list(addon.run("return STUB.tooltipLines(GameTooltip)"))


def hover(addon, widget_expr):
    addon.run(f"STUB.run({widget_expr}, 'OnEnter')")


def menu(addon, dropdown_expr):
    """A dropdown's entries as ([texts], [is-selected flags])."""
    texts = addon.list(addon.run(f"return STUB.menuTexts({dropdown_expr})"))
    flags = addon.list(
        addon.run(
            f"local out = {{}} for i, e in ipairs(STUB.state({dropdown_expr}).menu) do out[i] = e.a() and true or false end "
            "return out"
        )
    )
    return texts, flags


def pick(addon, dropdown_expr, text):
    addon.run(f"STUB.pick({dropdown_expr}, '{text}')")


def cvar(addon, name):
    return addon.STUB.cvars[name]


def watching(addon):
    """True while a frame listens for the screenshot result."""
    events = addon.registered_events()
    return "SCREENSHOT_SUCCEEDED" in events or "SCREENSHOT_FAILED" in events


def shoot(addon):
    """Open the tool, hover the Screenshot button (so its tooltip is up) and press it."""
    addon.run("ns.Open()")
    hover(addon, "ns.ui.shot")
    addon.run("ns.ui.shot:Click()")


def shoot_pair(addon):
    addon.run("ns.Open()")
    hover(addon, "ns.ui.pair")
    addon.run("ns.ui.pair:Click()")


def assert_restored(addon, shown_controls=True):
    """After a shot: the client's settings back, nothing watched, the screen's furniture and the controls back."""
    assert cvar(addon, "screenshotFormat") == "jpg"
    assert ev(addon, "ns.db.restoreFormat") is None
    assert not watching(addon)
    assert shown(addon, "border") and shown(addon, "grip")
    assert shown(addon, "controls") is shown_controls
    assert addon.on_update_count() == 0


def drag_screen(addon, cx, cy):
    """Drag the screen so its centre ends at (cx, cy) from the bottom left: the client moves it, the addon saves it."""
    addon.run("STUB.run(ns.screen, 'OnDragStart')")
    assert ev(addon, "STUB.state(ns.screen).moving")
    place(addon, "ns.screen", cx, cy)
    addon.run("STUB.run(ns.screen, 'OnDragStop')")


def resize_screen(addon, w, h, cx, cy):
    """Resize with the grip; the client leaves the screen at the new size around (cx, cy)."""
    addon.run("STUB.run(ns.grip, 'OnMouseDown', 'LeftButton')")
    addon.run(f"ns.screen:SetSize({w}, {h})")
    place(addon, "ns.screen", cx, cy)
    addon.run("STUB.run(ns.grip, 'OnMouseUp', 'LeftButton')")


def drag_controls(addon, x, top):
    """Drag the control window by its title so its top edge ends at `top` and its middle at x (from the bottom left)."""
    addon.run("STUB.run(ns.ui.bar, 'OnDragStart')")
    assert ev(addon, "STUB.state(ns.controls).moving")
    place(addon, "ns.controls", x, top, "TOP")
    addon.run("STUB.run(ns.ui.bar, 'OnDragStop')")


def open_picker(addon):
    addon.run("ns.Open() ns.ui.swatch:Click('LeftButton')")
    assert ev(addon, "ColorPickerFrame:IsShown()")


def texture_of(addon, frame_expr):
    """The state of a frame's first texture (a button's art)."""
    return addon.run(
        f"for _, c in ipairs(STUB.state({frame_expr}).children) do\n"
        "    if STUB.isA(c, 'Texture') then return STUB.state(c) end\n"
        "end"
    )
