-- SPDX-License-Identifier: GPL-3.0-or-later
-- A small stand-in for the WoW API, just enough for Green Screen Tool. It is strict on purpose: a method the real client
-- would not have is a nil here too, an unknown template or event raises, and a hidden parent hides its children.

SCREEN_W, SCREEN_H = 1920, 1080
MISSING = {} -- templates this "client" does not have
CVARS = { screenshotFormat = "jpg", screenshotQuality = "3" }
SCREENSHOTS, SCREENSHOT_FAILS = 0, false
CHAT, FRAMES, HIDEUIPANEL = {}, {}, 0
NOW = 0
local timers = {}

local KNOWN_TEMPLATES = {
    TooltipBackdropTemplate = true,
    BackdropTemplate = true,
    PanelResizeButtonTemplate = true,
    ButtonFrameTemplate = true,
    BasicFrameTemplateWithInset = true,
    UIPanelButtonTemplate = true,
    UIPanelCloseButton = true,
    WowStyle1DropdownTemplate = true,
    MinimalSliderWithSteppersTemplate = true,
}
local KNOWN_EVENTS = { ADDON_LOADED = true, SCREENSHOT_SUCCEEDED = true, SCREENSHOT_FAILED = true }

function print(...)
    local parts = {}
    for i = 1, select("#", ...) do
        parts[i] = tostring((select(i, ...)))
    end
    CHAT[#CHAT + 1] = table.concat(parts, " ")
end

-- Timers: ADVANCE(seconds) moves the clock and runs what came due, earliest first.
C_Timer = {
    After = function(delay, fn)
        timers[#timers + 1] = { at = NOW + delay, fn = fn }
    end,
}
function ADVANCE(dt)
    NOW = NOW + dt
    while true do
        local pick
        for i, t in ipairs(timers) do
            if t.at <= NOW and (not pick or t.at < timers[pick].at) then
                pick = i
            end
        end
        if not pick then
            return
        end
        table.remove(timers, pick).fn()
    end
end
function PENDING_TIMERS()
    return #timers
end

C_CVar = {
    GetCVar = function(name)
        return CVARS[name]
    end,
    SetCVar = function(name, value)
        CVARS[name] = value
    end,
}
GetCVar, SetCVar = C_CVar.GetCVar, C_CVar.SetCVar
function Screenshot()
    if SCREENSHOT_FAILS then
        error("Screenshot refused")
    end
    SCREENSHOTS = SCREENSHOTS + 1
end

-- Textures and font strings ---------------------------------------------------------------------------------------

local Region = {}
Region.__index = Region
function Region:SetAllPoints() end
function Region:SetShown(on)
    self.shown = on and true or false
end
function Region:SetHeight(h)
    self.h = h
end
function Region:SetPoint(...)
    self.point = { ... }
end
function Region:SetAlpha(a)
    self.alpha = a
end
function Region:SetText(text)
    self.text = text
end
function Region:GetText()
    return self.text
end
function Region:SetFontObject(font)
    self.font = font
end
function Region:SetColorTexture(r, g, b, a)
    self.color, self.file = { r, g, b, a }, nil
end
function Region:SetTexture(file, wrapH, wrapV)
    self.file, self.wrapH, self.wrapV, self.color = file, wrapH, wrapV, nil
end
function Region:SetTexCoord(...)
    self.coords = { ... }
end
function Region:SetVertexColor(r, g, b, a)
    self.vertex = { r, g, b, a }
end
function Region:SetHorizTile(on)
    self.horizTile = on
end
function Region:SetVertTile(on)
    self.vertTile = on
end

-- Frames ----------------------------------------------------------------------------------------------------------

local Frame = {}
Frame.__index = Frame

function Frame:Fire(name, ...)
    if self.scripts[name] then
        self.scripts[name](self, ...)
    end
    for _, hook in ipairs(self.hooks[name] or {}) do
        hook(self, ...)
    end
end
function Frame:SetScript(name, fn)
    self.scripts[name] = fn
end
function Frame:GetScript(name)
    return self.scripts[name]
end
function Frame:HookScript(name, fn)
    self.hooks[name] = self.hooks[name] or {}
    table.insert(self.hooks[name], fn)
end
function Frame:Show()
    if not self.shown then
        self.shown = true
        self:Fire("OnShow")
    end
end
function Frame:Hide()
    if self.shown then
        self.shown = false
        self:Fire("OnHide")
    end
end
function Frame:IsShown()
    return self.shown
end
function Frame:SetShown(on)
    if on then
        self:Show()
    else
        self:Hide()
    end
end
function Frame:SetOrientation(o)
    self.orientation = o
end
function Frame:SetThumbTexture(file)
    self.thumb = file
end
function Frame:SetMinMaxValues(lo, hi)
    self.lo, self.hi = lo, hi
end
function Frame:SetValueStep(step)
    self.step = step
end
function Frame:SetObeyStepOnDrag(on)
    self.obey = on
end
function Frame:SetValue(v)
    if v ~= self.value then
        self.value = v
        self:Fire("OnValueChanged", v)
    end
end
function Frame:SetAlpha(a)
    self.alpha = a
end
function Frame:IsVisible()
    return self.shown and self.parent ~= nil and self.parent:IsVisible()
end
function Frame:RegisterEvent(event)
    if not KNOWN_EVENTS[event] then
        error("unknown event " .. tostring(event))
    end
    self.ev[event] = true
end
function Frame:UnregisterEvent(event)
    self.ev[event] = nil
end
function Frame:SetSize(w, h)
    self.w, self.h = w, h
end
function Frame:SetWidth(w)
    self.w = w
end
function Frame:SetHeight(h)
    self.h = h
end
function Frame:GetSize()
    return self.w, self.h
end
function Frame:ClearAllPoints()
    self.points = {}
end
function Frame:SetPoint(point, rel, relPoint, x, y)
    table.insert(self.points, { point, rel, relPoint, x, y })
    if point == "CENTER" and rel == UIParent and relPoint == "CENTER" then
        self.cx, self.cy = SCREEN_W / 2 + x, SCREEN_H / 2 + y
    end
end
function Frame:GetCenter()
    return self.cx, self.cy
end
function Frame:SetFrameStrata(strata)
    self.strata = strata
end
function Frame:GetFrameStrata()
    return self.strata
end
function Frame:SetFrameLevel(level)
    self.level = level
end
function Frame:GetFrameLevel()
    return self.level
end
function Frame:SetToplevel(on)
    self.toplevel = on
end
function Frame:SetMovable(on)
    self.movable = on
end
function Frame:SetResizable(on)
    self.resizable = on
end
function Frame:SetClampedToScreen(on)
    self.clamped = on
end
function Frame:EnableMouse(on)
    self.mouse = on
end
function Frame:RegisterForDrag() end
function Frame:RegisterForClicks() end
function Frame:SetResizeBounds(...)
    self.bounds = { ... }
end
function Frame:StartMoving()
    self.moving = true
end
function Frame:StartSizing(point)
    self.sizing = point
end
function Frame:StopMovingOrSizing()
    self.moving, self.sizing, self.stopped = false, nil, true
end
function Frame:SetAllPoints() end
function Frame:CreateTexture()
    local t = setmetatable({}, Region)
    table.insert(self.textures, t)
    return t
end
function Frame:CreateFontString(_, _, font)
    local fs = setmetatable({ font = font }, Region)
    table.insert(self.fontStrings, fs)
    return fs
end

-- buttons
function Frame:SetText(text)
    self.text = text
end
function Frame:SetEnabled(on)
    self.enabled = on and true or false
end
function Frame:IsEnabled()
    return self.enabled
end
function Frame:SetNormalTexture(file)
    self.normal = file
end
function Frame:SetHighlightTexture(file)
    self.highlight = file
end
function Frame:SetPushedTexture(file)
    self.pushed = file
end
function Frame:Click(button)
    if self.enabled then
        self:Fire("OnClick", button or "LeftButton")
    end
end

local function menuRoot()
    local root = { entries = {} }
    function root:CreateRadio(text, isSelected, select)
        table.insert(self.entries, { text = text, isSelected = isSelected, select = select })
    end
    return root
end

local function applyTemplate(f, template)
    if template == "TooltipBackdropTemplate" or template == "BackdropTemplate" then
        f.SetBackdrop = function(self, info)
            self.backdrop = info
        end
        f.SetBackdropColor = function(self, r, g, b, a)
            self.backdropColor = { r, g, b, a }
        end
        if template == "TooltipBackdropTemplate" then
            f.NineSlice = {
                SetCenterColor = function(self, r, g, b, a)
                    self.center = { r, g, b, a }
                end,
            }
        end
    elseif template == "PanelResizeButtonTemplate" then
        f.Init = function(self, target, ...)
            self.target, self.limits = target, { ... }
        end
        f.scripts.OnMouseDown = function(self)
            self.target:StartSizing("BOTTOMRIGHT", true)
        end
        f.scripts.OnMouseUp = function(self)
            self.target:StopMovingOrSizing()
        end
    elseif template == "ButtonFrameTemplate" or template == "BasicFrameTemplateWithInset" then
        f.CloseButton = CreateFrame("Button", nil, f, "UIPanelCloseButton")
        if template == "ButtonFrameTemplate" then
            f.SetTitle = function(self, title)
                self.title = title
            end
        else
            f.TitleText = f:CreateFontString()
        end
    elseif template == "UIPanelCloseButton" then
        f.scripts.OnClick = function()
            HIDEUIPANEL = HIDEUIPANEL + 1
        end -- the stock X: HideUIPanel
    elseif template == "MinimalSliderWithSteppersTemplate" then
        local slider = { value = nil }
        function slider:SetValue(v)
            if v ~= self.value then
                self.value = v
                if f.callback then
                    f.callback(f.owner, v)
                end
            end
        end
        f.Slider = slider
        f.Init = function(self, value, lo, hi, steps)
            slider.value, self.limits = value, { lo, hi, steps }
        end
        f.RegisterCallback = function(self, _, fn, owner)
            self.callback, self.owner = fn, owner
        end
    elseif template == "WowStyle1DropdownTemplate" then
        f.SetupMenu = function(self, generator)
            self.generator = generator
            self:GenerateMenu()
        end
        f.GenerateMenu = function(self)
            local root = menuRoot()
            self.generator(self, root)
            self.entries = root.entries
        end
    end
    if
        template == "UIPanelButtonTemplate"
        or template == "UIPanelCloseButton"
        or template == "PanelResizeButtonTemplate"
    then
        f.enabled = true
    end
end

function CreateFrame(kind, name, parent, template)
    if template and (MISSING[template] or not KNOWN_TEMPLATES[template]) then
        error("unknown template " .. template)
    end
    local f = setmetatable({
        kind = kind,
        parent = parent,
        shown = true,
        scripts = {},
        hooks = {},
        ev = {},
        points = {},
        textures = {},
        fontStrings = {},
        enabled = true,
    }, Frame)
    if template then
        applyTemplate(f, template)
    end
    table.insert(FRAMES, f)
    if name then
        _G[name] = f
    end
    return f
end

UIParent = CreateFrame("Frame")
UIParent.GetCenter = function()
    return SCREEN_W / 2, SCREEN_H / 2
end
UIParent.IsVisible = function()
    return true
end
UISpecialFrames = {}
SlashCmdList = {}
ButtonFrameTemplate_HidePortrait = function() end
ButtonFrameTemplate_HideButtonBar = function() end

ColorPickerFrame = CreateFrame("Frame", "ColorPickerFrame", UIParent)
ColorPickerFrame:Hide()
ColorPickerFrame.rgb = { 1, 1, 1 }
function ColorPickerFrame:SetupColorPickerAndShow(info)
    self.info = info
    self.rgb = { info.r, info.g, info.b }
    self:Show()
end
function ColorPickerFrame:GetColorRGB()
    return self.rgb[1], self.rgb[2], self.rgb[3]
end

GameTooltip = { lines = {}, shown = false }
function GameTooltip:SetOwner(owner)
    self.owner, self.lines = owner, {}
end
function GameTooltip:IsOwned(owner)
    return self.owner == owner
end
function GameTooltip:Show()
    self.shown = true
end
function GameTooltip:Hide()
    self.shown, self.owner = false, nil
end
function GameTooltip:SetText(text)
    self.lines = { text }
end
function GameTooltip:AddLine(text)
    table.insert(self.lines, text)
end
function GameTooltip:AddDoubleLine(left, right)
    table.insert(self.lines, left .. " " .. right)
end

LIBS, ICONS = {}, {}
LIBS["LibDataBroker-1.1"] = {
    NewDataObject = function(_, name, object)
        object.name = name
        return object
    end,
}
LIBS["LibDBIcon-1.0"] = {
    Register = function(_, name, object, db)
        ICONS[name] = { object = object, db = db }
    end,
}
LibStub = setmetatable({}, {
    __call = function(_, name, silent)
        if not LIBS[name] and not silent then
            error("Cannot find a library instance of " .. name)
        end
        return LIBS[name]
    end,
})

NS = {} -- what every addon file receives as its second argument

-- Test helpers ----------------------------------------------------------------------------------------------------

function FIRE(event, ...)
    for _, f in ipairs(FRAMES) do
        if f.ev[event] and f.scripts.OnEvent then
            f.scripts.OnEvent(f, event, ...)
        end
    end
end

function WATCHERS(event)
    local n = 0
    for _, f in ipairs(FRAMES) do
        if f.ev[event] then
            n = n + 1
        end
    end
    return n
end

-- Frames made after the stub itself (index > BASE) that are on screen / have an OnUpdate.
BASE = #FRAMES
function VISIBLE_COUNT()
    local n = 0
    for i = BASE + 1, #FRAMES do
        if FRAMES[i]:IsVisible() then
            n = n + 1
        end
    end
    return n
end
function ONUPDATE_COUNT()
    local n = 0
    for _, f in ipairs(FRAMES) do
        if f.scripts.OnUpdate or (f.hooks.OnUpdate and #f.hooks.OnUpdate > 0) then
            n = n + 1
        end
    end
    return n
end

-- Esc: the client hides every frame named in UISpecialFrames.
function ESCAPE()
    for _, name in ipairs(UISpecialFrames) do
        if _G[name] and _G[name]:IsShown() then
            _G[name]:Hide()
        end
    end
end

function ERRORS()
    local n = 0
    for _, line in ipairs(CHAT) do
        if line:find("an error occurred", 1, true) then
            n = n + 1
        end
    end
    return n
end

MinimalSliderWithSteppersMixin = { Event = { OnValueChanged = "OnValueChanged" } }
