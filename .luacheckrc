-- luacheck config for GreenScreenTool. Generated once by `kit.py new`/`sync`; edit freely above the marker.
-- Forever's API (forever-lint --export-luacheck) plus common FrameXML names are vendored in .luacheck/forever.lua
-- by `kit.py sync`; this file adds the addon's own globals and one-off read globals.
local function vendored(path)
    local env = {}
    local chunk = assert(loadfile(path, "t", env), "missing " .. path .. ": run kit.py sync")
    if setfenv then
        setfenv(chunk, env)
    end
    chunk()
    return env.read_globals
end

std = "lua51"
max_line_length = 120
unused_args = false -- WoW callback signatures carry arguments we do not always use
ignore = { "211/ADDON", "211/ns" } -- every file opens with `local ADDON, ns = ...`; not every file needs both
exclude_files = { "Libs/", "Kit/", "tests/", "tools/", ".venv/", ".luacheck/" }

-- The addon's own globals: SavedVariables, slash commands, compartment callbacks, named frames.
globals = {
    "GreenScreenToolDB",
    "SLASH_GREENSCREENTOOL1",
    "SLASH_GREENSCREENTOOL2",
    "SlashCmdList.GREENSCREENTOOL",
    "GreenScreenToolStatusFrame",
    "GreenScreenToolControls",
    "GreenScreenTool_OnAddonCompartmentClick",
    "GreenScreenTool_OnAddonCompartmentEnter",
    "GreenScreenTool_OnAddonCompartmentLeave",
}

read_globals = vendored(".luacheck/forever.lua")
-- One-off read globals (another addon's API, a rare FrameXML table):
local extra = {
}
for _, name in ipairs(extra) do
    read_globals[#read_globals + 1] = name
end

-- Pure logic must not touch any WoW global.
files["logic/"] = { read_globals = {} }
