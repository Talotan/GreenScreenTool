-- SPDX-License-Identifier: GPL-3.0-or-later
local ADDON, ns = ...

-- Green Screen Tool: a solid backdrop for clean screenshots of addon frames and effects. Core holds the saved settings,
-- the open/close logic and the slash command. Screen.lua is the backdrop (and the screenshot), Controls.lua the
-- window that drives it, Minimap.lua the launcher.

local SCHEMA = 1
local POS_MAX = 20000
-- the client settings a shot changes, and the saved field that remembers each one until it is put back
local CVARS = { screenshotFormat = "restoreFormat", screenshotQuality = "restoreQuality" }

ns.SIZE_MIN, ns.SIZE_MAX = 64, 4000
ns.QUALITY_MIN, ns.QUALITY_MAX = 1, 10 -- screenshotQuality, JPEG only
ns.LAYERS = { "BACKGROUND", "LOW", "MEDIUM", "HIGH", "DIALOG", "FULLSCREEN", "FULLSCREEN_DIALOG" }
ns.LAYER_NAMES = { "Background", "Low", "Medium", "High", "Dialog", "Fullscreen", "Fullscreen dialog" }
ns.LAYER_HIGH, ns.LAYER_DIALOG = 4, 5
ns.TEXTURES = { { "solid", "Solid" }, { "grass", "Grass" }, { "snow", "Snow" }, { "sand", "Sand" } }
ns.FORMATS = { { "png", "PNG" }, { "tga", "TGA" }, { "jpg", "JPEG" } } -- screenshot file formats
ns.inits = {} -- functions run once the saved variables are loaded

local function defaults()
    return {
        schema = SCHEMA,
        x = 0,
        y = 0,
        w = 400,
        h = 300, -- the screen: centre offset from the middle of the UI, and size
        cx = 360,
        cy = 0, -- the controls: just right of the default screen
        colour = { 0, 1, 0 },
        texture = "solid",
        layer = 3, -- Medium
        format = "png", -- lossless
        quality = 10, -- for JPEG: the best
        minimap = {}, -- LibDBIcon's own table
    }
end

-- Errors ---------------------------------------------------------------------------------------------------------

local failed = false

function ns.Print(text)
    print("|cff33ff99Green Screen Tool|r: " .. text)
end

-- Never throw into the game: the first error is shown once, then it is quiet.
function ns.Fail(err)
    if not failed then
        failed = true
        ns.Print("an error occurred (" .. tostring(err) .. "). Further errors are not shown.")
    end
end

function ns.Safe(fn)
    return function(...)
        local ok, err = pcall(fn, ...)
        if not ok then
            ns.Fail(err)
        end
    end
end

-- Saved variables ------------------------------------------------------------------------------------------------

local function num(v, default, lo, hi)
    if type(v) ~= "number" or v ~= v then
        return default
    end
    return math.max(lo, math.min(hi, v))
end
ns.Num = num

-- The shown name of a key in a { key, name } list, or nil for an unknown key.
function ns.Label(list, key)
    for _, entry in ipairs(list) do
        if entry[1] == key then
            return entry[2]
        end
    end
end

local function sanitise(db)
    local d = defaults()
    db.schema = SCHEMA
    db.x, db.y = num(db.x, d.x, -POS_MAX, POS_MAX), num(db.y, d.y, -POS_MAX, POS_MAX)
    db.cx, db.cy = num(db.cx, d.cx, -POS_MAX, POS_MAX), num(db.cy, d.cy, -POS_MAX, POS_MAX)
    db.w, db.h = num(db.w, d.w, ns.SIZE_MIN, ns.SIZE_MAX), num(db.h, d.h, ns.SIZE_MIN, ns.SIZE_MAX)
    local c = type(db.colour) == "table" and db.colour or {}
    db.colour = { num(c[1], d.colour[1], 0, 1), num(c[2], d.colour[2], 0, 1), num(c[3], d.colour[3], 0, 1) }
    db.layer = math.floor(num(db.layer, d.layer, 1, #ns.LAYERS) + 0.5)
    if not ns.Label(ns.TEXTURES, db.texture) then
        db.texture = d.texture
    end
    if not ns.Label(ns.FORMATS, db.format) then
        db.format = d.format
    end
    if type(db.minimap) ~= "table" then
        db.minimap = d.minimap
    end
    db.quality = math.floor(num(db.quality, d.quality, ns.QUALITY_MIN, ns.QUALITY_MAX) + 0.5)
    for _, key in pairs(CVARS) do
        if type(db[key]) ~= "string" or #db[key] > 12 then
            db[key] = nil
        end
    end
end

function ns.Hex(c)
    return string.format(
        "#%02X%02X%02X",
        math.floor(c[1] * 255 + 0.5),
        math.floor(c[2] * 255 + 0.5),
        math.floor(c[3] * 255 + 0.5)
    )
end

-- CVars ----------------------------------------------------------------------------------------------------------

local function getCVar(name)
    local get = (C_CVar and C_CVar.GetCVar) or GetCVar
    local ok, value = pcall(get, name)
    return ok and value or nil
end

local function setCVar(name, value)
    local set = (C_CVar and C_CVar.SetCVar) or SetCVar
    pcall(set, name, value)
end

-- Sets a client setting for the length of a shot, remembering what it was.
function ns.Borrow(name, value)
    local current = getCVar(name)
    if type(current) == "string" and current ~= "" then
        ns.db[CVARS[name]] = current
    end
    setCVar(name, value)
end

-- Puts back whatever a shot changed, and forgets it.
function ns.RestoreCVars()
    for name, key in pairs(CVARS) do
        if ns.db and ns.db[key] then
            setCVar(name, ns.db[key])
            ns.db[key] = nil
        end
    end
end

-- Positions -----------------------------------------------------------------------------------------------------

function ns.PlaceCentre(frame, x, y)
    frame:ClearAllPoints()
    frame:SetPoint("CENTER", UIParent, "CENTER", x, y)
end

-- After a drag or a resize the client has anchored the frame its own way. Read where it ended up, save that as an
-- offset from the middle of the UI and anchor it by its centre again, so what is saved is what comes back.
function ns.SaveCentre(frame, keyX, keyY)
    local cx, cy = frame:GetCenter()
    local ux, uy = UIParent:GetCenter()
    if not (cx and ux) then
        return
    end
    local x = num(math.floor(cx - ux + 0.5), 0, -POS_MAX, POS_MAX)
    local y = num(math.floor(cy - uy + 0.5), 0, -POS_MAX, POS_MAX)
    ns.db[keyX], ns.db[keyY] = x, y
    ns.PlaceCentre(frame, x, y)
end

-- Open and close ------------------------------------------------------------------------------------------------

local function shown(frame)
    return frame ~= nil and frame:IsShown()
end

function ns.Open()
    if ns.screen then
        ns.screen:Show()
    end
    if ns.controls then
        ns.controls:Show()
    end
end

function ns.Close()
    if ns.screen then
        ns.screen:Hide()
    end
    if ns.controls then
        ns.controls:Hide()
    end
end

function ns.Toggle()
    if shown(ns.screen) or shown(ns.controls) then
        ns.Close()
    else
        ns.Open()
    end
end

-- Everything back to the defaults except the minimap button's place; leaves the tool open.
function ns.Reset()
    for k, v in pairs(defaults()) do
        if k ~= "minimap" then
            ns.db[k] = v
        end
    end
    if ns.ApplyScreen then
        ns.ApplyScreen()
    end
    if ns.ApplyControls then
        ns.ApplyControls()
    end
    ns.Open()
end

-- Slash command ------------------------------------------------------------------------------------------------

local function status()
    local db = ns.db
    local layer = ns.LAYER_NAMES[db.layer]:lower()
    ns.Print(
        string.format(
            "layer %s, texture %s, colour %s, size %.0fx%.0f, format %s",
            layer,
            db.texture,
            ns.Hex(db.colour),
            db.w,
            db.h,
            ns.Label(ns.FORMATS, db.format) .. (db.format == "jpg" and " quality " .. db.quality or "")
        )
    )
end

SLASH_GREENSCREENTOOL1 = "/greenscreentool"
SLASH_GREENSCREENTOOL2 = "/gstool"
SlashCmdList.GREENSCREENTOOL = ns.Safe(function(msg)
    if not ns.db then
        return
    end
    local arg = (msg or ""):match("^%s*(%S*)"):lower()
    if arg == "" then
        ns.Toggle()
    elseif arg == "reset" then
        ns.Reset()
    elseif arg == "status" then
        status()
    else
        ns.Print("usage: /greenscreentool (open or close), /greenscreentool reset, /greenscreentool status")
    end
end)

-- Load -----------------------------------------------------------------------------------------------------------

local loader = CreateFrame("Frame")
loader:RegisterEvent("ADDON_LOADED")
loader:SetScript(
    "OnEvent",
    ns.Safe(function(self, _, name)
        if name ~= ADDON then
            return
        end
        self:UnregisterEvent("ADDON_LOADED") -- nothing else is watched at rest
        if type(GreenScreenToolDB) ~= "table" then
            GreenScreenToolDB = {}
        end
        ns.db = GreenScreenToolDB
        sanitise(ns.db)
        ns.RestoreCVars() -- a shot was cut short by a crash or logout: the client's settings come back now
        for _, init in ipairs(ns.inits) do
            local ok, err = pcall(init)
            if not ok then
                ns.Fail(err)
            end
        end
    end)
)
