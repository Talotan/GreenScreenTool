-- SPDX-License-Identifier: GPL-3.0-or-later
local ADDON, ns = ...

-- The minimap button (LibDataBroker + LibDBIcon, bundled in Libs/) and the addon compartment entry from the .toc.
-- The libraries are called under pcall: if they are missing the button is just absent and the rest keeps working.

local NAME = "GreenScreenTool"

local function fillTooltip(tt)
    tt:SetText("Green Screen Tool", 1, 1, 1)
    tt:AddLine("|cff00ff00<Click: open or close>|r")
end

ns.inits[#ns.inits + 1] = function()
    local ok, err = pcall(function()
        local broker = LibStub("LibDataBroker-1.1", true)
        local icon = LibStub("LibDBIcon-1.0", true)
        if not (broker and icon) then
            error("LibDataBroker or LibDBIcon is missing", 0)
        end
        local object = broker:NewDataObject(NAME, {
            type = "launcher",
            icon = "Interface\\AddOns\\" .. ADDON .. "\\media\\icon",
            label = "Green Screen Tool",
            OnClick = ns.Safe(ns.Toggle), -- any button
            OnTooltipShow = fillTooltip,
        })
        icon:Register(NAME, object, ns.db.minimap)
    end)
    if not ok then
        ns.Fail("minimap button unavailable: " .. tostring(err))
    end
end

-- Addon compartment, wired from the .toc. These need no library.
GreenScreenTool_OnAddonCompartmentClick = ns.Safe(ns.Toggle)

function GreenScreenTool_OnAddonCompartmentEnter(_, menuButtonFrame)
    GameTooltip:SetOwner(menuButtonFrame, "ANCHOR_LEFT")
    fillTooltip(GameTooltip)
    GameTooltip:Show()
end

function GreenScreenTool_OnAddonCompartmentLeave()
    GameTooltip:Hide()
end
