# Green Screen Tool: dev notes

A WoW Forever addon (`## Interface: 16001`, Lua 5.1): a movable solid backdrop for keying addon frames out of
screenshots. Small on purpose; decline features that don't serve that.

## Layout

| File | Job |
|---|---|
| `Core.lua` | Saved variables (defaults, clamping, `SCHEMA`), open/close/toggle/reset, `/greenscreentool`, error guard |
| `Screen.lua` | The backdrop frame, fill, border, resize grip, layering, and `ns.TakeScreenshot` |
| `Controls.lua` | The control window (layer, texture, colour, screenshot button) |
| `Minimap.lua` | LibDataBroker + LibDBIcon launcher and the addon compartment functions |
| `tests/` | `wowstub.lua` (a strict fake WoW API) and `test_addon.py` (real Lua 5.1 via lupa, files loaded in .toc order) |
| `tools/make_textures.py` | Regenerates `media/` (`uv run python tools/make_textures.py`) |
| `tools/cutout.py` | For players: a black + white cutout pair -> transparent PNG (PEP 723 header, `uv run`) |
| `tools/keep_constant.py` | For players: template that keeps pixels equal in two shots, hard-edged (PEP 723) |

Modules share state through `ns`; setup that needs the saved variables is queued in `ns.inits`. The only globals are
`GreenScreenToolDB`, `SLASH_GREENSCREENTOOL1`/`2`, `SlashCmdList.GREENSCREENTOOL`, the `GreenScreenToolControls` frame and the three
addon compartment functions; a test asserts nothing else leaks.

## Checks (all three clean before a change is done)

```
uv run pytest -q
uv run forever-lint . --fail-on error --no-color
luacheck . -q
```

`luacheck` is 1.2.0 with the `.luacheckrc` here (Lua 5.1, 120 columns, `Libs/`, `tests/`, `tools/` excluded).

## Things to know

- Screenshots run in a sequence: hide extras, set `screenshotFormat` (and for JPEG `screenshotQuality`) from the saved choice (the old value is kept in
  `db.restoreFormat` / `db.restoreQuality` so a crash can't strand it), call `Screenshot()` after 0.1 s, end on the result event or a 5 s
  timer. Each shot has a token; a stale timer from an earlier shot must not end a later one.
- A cutout pair is the same sequence with `token.fills` (black, white): each `SCREENSHOT_SUCCEEDED` moves to the next
  fill and shoots 1.1 s later (shot names are per second), each step with its own timeout. The fill override is never
  saved; `finish` puts the saved fill back.
- Closing the controls closes the screen, except while `ns.hidingForShot` is set.
- The screen sits at frame level 1 of its strata so other frames in that strata draw over it; the controls sit at
  level 100. The colour picker is capped at `HIGH` while the picker is open (hooked, never modified).
- `TOOLTIP` strata is deliberately not offered, so tooltips can be captured on top.
- Never write to Blizzard frames; hook with `HookScript`/`hooksecurefunc` only.
- Public repo: no personal names, emails or local paths in any file.
