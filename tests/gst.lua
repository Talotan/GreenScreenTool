-- SPDX-License-Identifier: GPL-3.0-or-later
-- Test layer for Green Screen Tool, run after the kit's stub and before the addon. The stub has the client APIs the
-- tests need (C_CVar, Screenshot, ColorPickerFrame, the resize grip, SetTexture wraps); this only sets the screenshot
-- settings a shot borrows, as a player's client would have them. Tests read and set them as STUB.cvars.
STUB.cvars.screenshotFormat = "jpg"
STUB.cvars.screenshotQuality = "3"
