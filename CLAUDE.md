# Green Screen Tool: dev notes

A WoW Forever addon (`## Interface: 16001`, Lua 5.1): a movable solid backdrop for keying addon frames out of
screenshots. Small on purpose; decline features that don't serve that.

## Layout

| File | Job |
|---|---|
| `Core.lua` | Saved variables (`kit.InitDB` spec: defaults, ranges, migrations, what reset keeps), open/close/toggle/reset, `/greenscreentool` (`kit.InitSlash`), the status line |
| `Screen.lua` | The backdrop frame, fill, border, resize grip, layering, and `ns.TakeScreenshot` |
| `Controls.lua` | The control window (`kit.NewWindow`: layer, texture, colour, format, screenshot buttons) |
| `Minimap.lua` | `kit.InitMinimap`: LibDBIcon button (Shift + right-click hides it) and the addon compartment |
| `Options.lua` | The page in the game's Settings (Show minimap button) |
| `Kit/`, `Libs/`, `.luacheck/`, `tests/kitharness/` | Vendored by `kit.py sync` from the private forever-kit: never edit them here |
| `tests/` | The forever-kit harness (`kitharness/`, vendored: real Lua 5.1 via lupa over a strict fake WoW API, files loaded in .toc order), `gst.lua` (a stub layer for `Screenshot`, the screenshot CVars and the colour picker), `helpers.py` and feature-named `test_*.py` |
| `tools/make_textures.py` | Regenerates `media/` (`uv run python tools/make_textures.py`) |
| `tools/cutout.py` | For players: a black + white cutout pair -> transparent PNG (PEP 723 header, `uv run`) |
| `tools/keep_constant.py` | For players: template that keeps pixels equal in two shots, hard-edged (PEP 723) |

Built on the forever-kit, tier 2 (`kit.json`). Modules share state through `ns`; `ns.kit` is the kit. Setup that
needs the saved variables runs in `kit.OnLoad` handlers, in .toc order. Every handler runs under `kit.Safe`; errors are
counted and shown by `/greenscreentool status`. The only globals are `GreenScreenToolDB`, `SLASH_GREENSCREENTOOL1`/`2`,
`SlashCmdList.GREENSCREENTOOL`, the `GreenScreenToolControls` and `GreenScreenToolStatusFrame` frames and the three
addon compartment functions (the `.luacheckrc` `globals`); a standard test asserts nothing else leaks.

## Checks (all clean before a change is done)

`kit.py verify .` (from the forever-kit) runs StyLua, luacheck, forever-lint, kit check and pytest. CI
(`.github/workflows/ci.yml`) runs the same without the kit: pytest (which includes the kit's structural check),
forever-lint, luacheck and StyLua; a `v*` tag releases only after that passes.

## Things to know

- Screenshots run in a sequence: hide extras, set `screenshotFormat` (and for JPEG `screenshotQuality`) from the saved choice (the old value is kept in
  `db.restoreFormat` / `db.restoreQuality` so a crash can't strand it), call `Screenshot()` after 0.1 s, end on the result event or a 5 s
  timer. Each shot has a token; a stale timer from an earlier shot must not end a later one.
- A cutout pair is the same sequence with `token.fills` (black, white): each `SCREENSHOT_SUCCEEDED` moves to the next
  fill and shoots 1.1 s later (shot names are per second), each step with its own timeout. The fill override is never
  saved; `finish` puts the saved fill back.
- Closing the controls closes the screen, except while `ns.hidingForShot` is set.
- The control window hangs from its top edge (`db.controlsPos = { "TOP", "CENTER", x, y }`), so the JPEG row grows
  downwards; after a drag `saveTop` re-saves it that way. Schema 2 converted 1.1.0's centre (`cx`, `cy`).
- `reset` (`kit.ResetDB`) keeps the DB spec's `keep` keys: where the screen and window are, the screen's size, the
  minimap button and a pending CVar restore.
- The screen sits at frame level 1 of its strata so other frames in that strata draw over it; the controls sit at
  level 100. The colour picker is capped at `HIGH` while the picker is open (hooked, never modified).
- `TOOLTIP` strata is deliberately not offered, so tooltips can be captured on top.
- Never write to Blizzard frames; hook with `HookScript`/`hooksecurefunc` only.
- Public repo: no personal names, emails or local paths in any file.
