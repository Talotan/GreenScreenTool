std = "lua51"
max_line_length = 120
unused_args = false -- WoW callback signatures carry arguments we do not always use
ignore = { "211/ADDON" } -- every file opens with `local ADDON, ns = ...`, and not all of them need ADDON
exclude_files = { "Libs/", "tests/", "tools/", ".venv/" }

globals = {
    "GreenScreenDB",
    "SLASH_GREENSCREEN1",
    "SlashCmdList.GREENSCREEN",
    "GreenScreen_OnAddonCompartmentClick",
    "GreenScreen_OnAddonCompartmentEnter",
    "GreenScreen_OnAddonCompartmentLeave",
}

read_globals = {
    "ButtonFrameTemplate_HideAttic", "ButtonFrameTemplate_HideButtonBar", "ButtonFrameTemplate_HidePortrait", "C_CVar", "C_Texture", "C_Timer", "ColorPickerFrame",
    "CreateFrame", "GameTooltip", "GetCVar", "LibStub", "MinimalSliderWithSteppersMixin", "Screenshot", "SetCVar", "SlashCmdList", "UIParent",
    "UISpecialFrames",
}
