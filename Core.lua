-- SPDX-License-Identifier: GPL-3.0-or-later
local ADDON, ns = ...
local kit = ns.kit

-- Green Screen Tool: a solid backdrop for clean screenshots of addon frames and effects (forever-kit tier 2).
-- Core holds the saved settings, the open/close logic and the slash command. Screen.lua is the backdrop (and the
-- screenshot), Controls.lua the window that drives it, Minimap.lua the launcher and the Settings page.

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
ns.CONTROLS_W, ns.CONTROLS_H = 290, 206 -- the control window, without the JPEG quality row

local function keys(list)
    local out = {}
    for i, entry in ipairs(list) do
        out[i] = entry[1]
    end
    return out
end

local function finite(v)
    return type(v) == "number" and v == v and v > -math.huge and v < math.huge
end

local DB_SPEC = {
    name = "GreenScreenToolDB",
    schema = 2,
    defaults = {
        x = 0,
        y = 0,
        w = 400,
        h = 300, -- the screen: centre offset from the middle of the UI, and size
        -- the controls' top edge, just right of the default screen (kit.NewWindow's saved anchor)
        controlsPos = { "TOP", "CENTER", 360, ns.CONTROLS_H / 2 },
        colour = { 0, 1, 0 },
        texture = "solid",
        layer = 3, -- Medium
        format = "png", -- lossless
        quality = 10, -- for JPEG: the best
        minimap = { hide = false }, -- LibDBIcon's own table
    },
    ranges = {
        x = { -POS_MAX, POS_MAX },
        y = { -POS_MAX, POS_MAX },
        w = { ns.SIZE_MIN, ns.SIZE_MAX },
        h = { ns.SIZE_MIN, ns.SIZE_MAX },
        ["colour.1"] = { 0, 1 },
        ["colour.2"] = { 0, 1 },
        ["colour.3"] = { 0, 1 },
        layer = { 1, #ns.LAYERS },
        quality = { ns.QUALITY_MIN, ns.QUALITY_MAX },
    },
    choices = { texture = keys(ns.TEXTURES), format = keys(ns.FORMATS) },
    -- Reset keeps what the player placed (the screen's spot and size, the window's spot, the minimap button) and a
    -- shot's pending CVar restore.
    keep = { "x", "y", "w", "h", "controlsPos", "minimap", "restoreFormat", "restoreQuality" },
    migrations = {
        -- 1.1.0 saved the control window's centre as cx, cy (offsets from the middle of the UI, the window then
        -- CONTROLS_H high); the kit's window saves an anchor. Its top edge stays where it was.
        [2] = function(db)
            local cx, cy = db.cx, db.cy
            if finite(cx) and finite(cy) then
                local x = math.floor(math.max(-POS_MAX, math.min(POS_MAX, cx)) + 0.5)
                local y = math.floor(math.max(-POS_MAX, math.min(POS_MAX, cy)) + ns.CONTROLS_H / 2 + 0.5)
                db.controlsPos = { "TOP", "CENTER", x, y }
            end
            db.cx, db.cy = nil, nil
        end,
    },
}

-- A number clamped to lo..hi, else the default (NaN and non-numbers too).
function ns.Num(v, default, lo, hi)
    if type(v) ~= "number" or v ~= v then
        return default
    end
    return math.max(lo, math.min(hi, v))
end

-- The shown name of a key in a { key, name } list, or nil for an unknown key.
function ns.Label(list, key)
    for _, entry in ipairs(list) do
        if entry[1] == key then
            return entry[2]
        end
    end
end

-- What the kit's InitDB leaves to the addon: whole numbers for the steps, and the kept keys (which InitDB fills
-- only when missing, never retypes).
local function tidy(db)
    for _, k in ipairs({ "x", "y", "w", "h" }) do
        if type(db[k]) ~= "number" then
            db[k] = kit.Default(k)
        end
    end
    local pos = db.controlsPos
    if type(pos) ~= "table" or type(pos[1]) ~= "string" or not finite(pos[3]) or not finite(pos[4]) then
        db.controlsPos = kit.Default("controlsPos")
    end
    db.layer = math.floor(db.layer + 0.5)
    db.quality = math.floor(db.quality + 0.5)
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
    local x = ns.Num(math.floor(cx - ux + 0.5), 0, -POS_MAX, POS_MAX)
    local y = ns.Num(math.floor(cy - uy + 0.5), 0, -POS_MAX, POS_MAX)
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

-- Colour, texture, layer and format back to the defaults; where things are (and how big the screen is) stays.
-- Leaves the tool open.
function ns.Reset()
    kit.ResetDB()
    tidy(ns.db)
    if ns.ApplyScreen then
        ns.ApplyScreen()
    end
    if ns.ApplyControls then
        ns.ApplyControls()
    end
    ns.Open()
    kit.Print("colour, texture, layer and format are back to the defaults.")
end

-- Load -----------------------------------------------------------------------------------------------------------

local function settingsLine()
    local db = ns.db
    local format = ns.Label(ns.FORMATS, db.format) .. (db.format == "jpg" and " quality " .. db.quality or "")
    return string.format(
        "Screen: layer %s, texture %s, colour %s, size %.0fx%.0f, format %s",
        ns.LAYER_NAMES[db.layer]:lower(),
        db.texture,
        ns.Hex(db.colour),
        db.w,
        db.h,
        format
    )
end

kit.OnLoad(function()
    ns.db = kit.InitDB(DB_SPEC)
    tidy(ns.db)
    ns.RestoreCVars() -- a shot was cut short by a crash or logout: the client's settings come back now
    kit.InitSlash({
        commands = { "/greenscreentool", "/gstool" },
        open = ns.Toggle,
        openHelp = "open or close the tool",
    })
    kit.AddCommand("reset", "colour, texture, layer and format back to the defaults", ns.Reset)
    kit.AddStatus(settingsLine)
end)
