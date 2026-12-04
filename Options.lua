-- SPDX-License-Identifier: GPL-3.0-or-later
local ADDON, ns = ...
local kit = ns.kit

-- The options page in the game's Settings (Esc > Options > AddOns > Green Screen Tool). The tool's own settings
-- live in its control window, next to the screen they change; this page holds what belongs to the addon as a whole.

local PAD, WIDTH = 16, 600

local function build()
    local UI = kit.UI
    local page = CreateFrame("Frame", nil, UIParent)
    page:Hide() -- the Settings panel shows it

    local title = UI.Heading(page, kit.title)
    pcall(title.SetFontObject, title, "GameFontHighlightHuge")
    title:SetPoint("TOPLEFT", page, "TOPLEFT", PAD, -PAD)

    local note = UI.Note(
        page,
        "A solid backdrop for clean screenshots of addon frames and effects. Open it with /gstool, the minimap "
            .. "button or the addon compartment; its colour, texture, layer and format are set in its own window.",
        WIDTH - 2 * PAD
    )
    note:SetPoint("TOPLEFT", title, "BOTTOMLEFT", 0, -10)

    local stack = UI.Stack(page, PAD - 6, 96, 30)
    local minimap = stack:Add(UI.Checkbox(page, {
        label = "Show minimap button",
        tooltip = "Shift + right-click the button also hides it.",
        rowWidth = WIDTH - 2 * PAD,
        get = kit.MinimapShown,
        set = kit.SetMinimapShown,
    }))
    ns.ui.settingsPage, ns.ui.minimapBox = page, minimap -- for the tests

    page:HookScript("OnShow", function()
        minimap:SetEnabled(kit.minimapError == nil)
        stack:Refresh()
    end)
    UI.RegisterSettings(page, kit.title)
end

kit.OnLoad(function()
    kit.Call("settings page", build)
end)
