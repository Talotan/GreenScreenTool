-- SPDX-License-Identifier: GPL-3.0-or-later
local ADDON, ns = ...
local kit = ns.kit

-- The minimap button and the addon compartment entry (kit.InitMinimap: LibDataBroker + LibDBIcon from Libs/).
-- Left-click opens or closes the tool, right-click opens the Settings page, Shift + right-click hides the button
-- (`/gstool minimap on` brings it back). Without the libraries the compartment entry still works.

kit.OnLoad(function()
    kit.InitMinimap({
        icon = "Interface\\AddOns\\" .. ADDON .. "\\media\\icon",
        left = ns.Toggle,
        leftHint = "<Left-click: open or close>",
        right = function()
            kit.UI.ToggleSettings()
        end,
        hints = { "<Right-click: options>" },
    })
end)
