std = "lua51"
max_line_length = 120
unused_args = false -- WoW callback signatures carry arguments we do not always use
ignore = { "211/ADDON" } -- every file opens with `local ADDON, ns = ...`, and not all of them need ADDON
exclude_files = { "Libs/", "tests/", "tools/", ".venv/" }

globals = {
    "GreenScreenToolDB",
    "SLASH_GREENSCREENTOOL1",
    "SLASH_GREENSCREENTOOL2",
    "SlashCmdList.GREENSCREENTOOL",
    "GreenScreenTool_OnAddonCompartmentClick",
    "GreenScreenTool_OnAddonCompartmentEnter",
    "GreenScreenTool_OnAddonCompartmentLeave",
}

read_globals = {
    "ButtonFrameTemplate_HideAttic", "ButtonFrameTemplate_HideButtonBar", "ButtonFrameTemplate_HidePortrait", "C_CVar", "C_Texture", "C_Timer", "ColorPickerFrame",
    "CreateFrame", "GameTooltip", "GetCVar", "LibStub", "MinimalSliderWithSteppersMixin", "Screenshot", "SetCVar", "SlashCmdList", "UIParent",
    "UISpecialFrames",
}
