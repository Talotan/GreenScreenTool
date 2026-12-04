-- SPDX-License-Identifier: GPL-3.0-or-later
local ADDON, ns = ...

-- The control window: layer, texture, colour, screenshot format (and JPEG quality) and the screenshot button.

local NAME = "GreenScreenToolControls"
local WIDTH, HEIGHT, PAD, ROW = 290, 206, 16, 32 -- HEIGHT: without the quality row
local CONTROL_W = 200 -- the right-hand column
local LEVEL = 100 -- well above the screen's level 1, so the screen never covers this window
local GREEN = "|cff00ff00" -- click hints

local f
local ui = {} -- the widgets the tests and RefreshControls reach
ns.ui = ui

local function rowY(i)
    return -46 - (i - 1) * ROW -- centre line of row i, from the top of the window
end

local function extraHeight()
    return ns.db.format == "jpg" and ROW or 0
end

-- The saved spot is the centre of the short window, so the extra row grows downwards and the title stays put.
local function place()
    ns.PlaceCentre(f, ns.db.cx, ns.db.cy - extraHeight() / 2)
end

local function tip(widget, fill)
    widget:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        fill(GameTooltip)
        GameTooltip:Show()
        ns.tipOwner = self
    end)
    widget:SetScript("OnLeave", function()
        GameTooltip:Hide()
    end)
end

local function label(text, y)
    local fs = f:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    fs:SetPoint("LEFT", f, "TOPLEFT", PAD, y)
    fs:SetText(text)
    return fs
end

local function button(text, width, x, y, onClick)
    local b = CreateFrame("Button", nil, f, "UIPanelButtonTemplate")
    b:SetSize(width, 22)
    b:SetPoint("RIGHT", f, "TOPRIGHT", x, y)
    b:SetText(text)
    b:SetScript("OnClick", ns.Safe(onClick))
    return b
end

-- The window: the client's own, then a simpler one, then a plain frame with a close button and a title.
local function buildWindow()
    local used
    for _, template in ipairs({ "ButtonFrameTemplate", "BasicFrameTemplateWithInset", "BackdropTemplate" }) do
        local ok, made = pcall(CreateFrame, "Frame", NAME, UIParent, template)
        if ok and made then
            f, used = made, template
            break
        end
    end
    f = f or CreateFrame("Frame", NAME, UIParent)
    f:Hide() -- new frames start shown
    if ButtonFrameTemplate_HidePortrait then
        pcall(ButtonFrameTemplate_HidePortrait, f)
    end
    if ButtonFrameTemplate_HideButtonBar then
        pcall(ButtonFrameTemplate_HideButtonBar, f)
    end
    -- no row of filter buttons under the title, so the inset starts right below it
    if ButtonFrameTemplate_HideAttic then
        pcall(ButtonFrameTemplate_HideAttic, f)
    end
    if not f.CloseButton then
        local ok, close = pcall(CreateFrame, "Button", nil, f, "UIPanelCloseButton")
        if not (ok and close) then
            close = CreateFrame("Button", nil, f, "UIPanelButtonTemplate")
            close:SetText("X")
        end
        close:SetSize(24, 24)
        close:SetPoint("TOPRIGHT", f, "TOPRIGHT", -2, -2)
        f.CloseButton = close
    end
    if f.SetTitle then
        f:SetTitle("Green Screen Tool")
    else
        f.TitleText = f.TitleText or f:CreateFontString(nil, "OVERLAY", "GameFontNormal")
        f.TitleText:SetPoint("TOP", f, "TOP", 0, -6)
        f.TitleText:SetText("Green Screen Tool")
    end
    if used == "BackdropTemplate" then
        f:SetBackdrop({
            bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background",
            edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
            edgeSize = 16,
            insets = { left = 4, right = 4, top = 4, bottom = 4 },
        })
    elseif not used then
        local bg = f:CreateTexture(nil, "BACKGROUND")
        bg:SetAllPoints(f)
        bg:SetColorTexture(0.05, 0.05, 0.08, 0.92)
    end
    f:SetSize(WIDTH, HEIGHT)
    f:SetToplevel(true)
    f:SetMovable(true)
    f:SetClampedToScreen(true)
    f:EnableMouse(true) -- swallow clicks; dragging is the title bar's job
    table.insert(UISpecialFrames, NAME) -- Esc closes it
    -- the stock X calls HideUIPanel, which the client refuses addon code in combat
    f.CloseButton:SetScript("OnClick", function()
        ns.Close()
    end)
    -- Esc, the X and the minimap all end up here: closing the controls closes the screen, except for a screenshot
    f:SetScript("OnHide", function()
        f:StopMovingOrSizing()
        -- still "shown" here means a parent was hidden (Alt+Z, a cinematic): keep the tool open for its return
        if not ns.hidingForShot and not f:IsShown() then
            ns.Close()
        end
    end)
    local bar = CreateFrame("Frame", nil, f)
    ui.bar = bar
    bar:SetPoint("TOPLEFT", f, "TOPLEFT", 0, 0)
    bar:SetPoint("BOTTOMRIGHT", f, "TOPRIGHT", -28, -24)
    bar:EnableMouse(true)
    bar:RegisterForDrag("LeftButton")
    bar:SetScript("OnDragStart", function()
        f:StartMoving()
    end)
    bar:SetScript(
        "OnDragStop",
        ns.Safe(function()
            f:StopMovingOrSizing()
            ns.SaveCentre(f, "cx", "cy")
            ns.db.cy = ns.db.cy + extraHeight() / 2
        end)
    )
    ns.controls = f
end

local function layerRow(y)
    label("Layer", y)
    ui.up = button("Up", 44, -PAD, y, function()
        ns.SetLayer(ns.db.layer + 1)
    end)
    ui.down = button("Down", 44, -PAD - CONTROL_W + 44, y, function()
        ns.SetLayer(ns.db.layer - 1)
    end)
    ui.layerText = f:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    ui.layerText:SetPoint("LEFT", ui.down, "RIGHT", 0, 0)
    ui.layerText:SetPoint("RIGHT", ui.up, "LEFT", 0, 0)
    local function explain(tt)
        tt:SetText("Layer", 1, 1, 1)
        tt:AddLine("Up draws the screen over more of the UI.", 1, 0.82, 0, true)
        tt:AddLine("Down tucks it under more of it.", 0.7, 0.7, 0.7, true)
    end
    if ui.layerText.SetWordWrap then
        ui.layerText:SetWordWrap(false) -- a wider replacement font truncates instead of wrapping
    end
    tip(ui.up, explain)
    tip(ui.down, explain)
end

-- A WowStyle1 dropdown with radio entries, else a button that cycles through them. Returns the dropdown or the
-- button (the other is nil) and a function that shows the current choice.
local function chooser(text, y, list, current, choose)
    label(text, y)
    local function setup(_, root)
        for _, t in ipairs(list) do
            root:CreateRadio(t[2], function()
                return current() == t[1]
            end, function()
                choose(t[1])
            end)
        end
    end
    local ok, dd = pcall(CreateFrame, "DropdownButton", nil, f, "WowStyle1DropdownTemplate")
    if ok and dd and dd.SetupMenu and pcall(dd.SetupMenu, dd, setup) then
        dd:SetSize(CONTROL_W, 26)
        dd:SetPoint("RIGHT", f, "TOPRIGHT", -PAD, y)
        return dd,
            nil,
            function()
                if dd.GenerateMenu then
                    dd:GenerateMenu()
                end
            end
    end
    if ok and dd then
        dd:Hide()
    end
    local cycle = button("", CONTROL_W, -PAD, y, function()
        for i, t in ipairs(list) do
            if t[1] == current() then
                return choose(list[i % #list + 1][1])
            end
        end
        choose(list[1][1])
    end)
    return nil, cycle, function()
        cycle:SetText(ns.Label(list, current()))
    end
end

local function textureRow(y)
    ui.dropdown, ui.cycle, ui.refreshTexture = chooser("Texture", y, ns.TEXTURES, function()
        return ns.db.texture
    end, ns.SetTexture)
end

local function formatRow(y)
    ui.formatDropdown, ui.formatCycle, ui.refreshFormat = chooser("Format", y, ns.FORMATS, function()
        return ns.db.format
    end, ns.SetShotFormat)
end

-- The client's slider with arrows (the Settings panel's), else a bare one. Returns the frame to show and hide,
-- and a function that moves the slider to a value.
local function newSlider(width, onChange)
    local lo, hi = ns.QUALITY_MIN, ns.QUALITY_MAX
    local mixin = MinimalSliderWithSteppersMixin
    local ok, host = pcall(CreateFrame, "Frame", nil, f, "MinimalSliderWithSteppersTemplate")
    if ok and host and host.Slider and mixin and pcall(host.Init, host, ns.db.quality, lo, hi, hi - lo, {}) then
        host:SetSize(width, 20)
        host:RegisterCallback(
            mixin.Event.OnValueChanged,
            ns.Safe(function(_, value)
                onChange(value)
            end),
            host
        )
        return host, function(value)
            host.Slider:SetValue(value)
        end
    end
    if ok and host then
        host:Hide()
    end
    local slider = CreateFrame("Slider", nil, f)
    slider:SetSize(width, 18)
    slider:SetOrientation("HORIZONTAL")
    slider:SetThumbTexture("Interface\\Buttons\\UI-SliderBar-Button-Horizontal")
    local track = slider:CreateTexture(nil, "BACKGROUND")
    track:SetPoint("LEFT")
    track:SetPoint("RIGHT")
    track:SetHeight(6)
    track:SetColorTexture(0, 0, 0, 0.5)
    slider:SetMinMaxValues(lo, hi)
    slider:SetValueStep(1)
    slider:SetObeyStepOnDrag(true)
    slider:SetScript(
        "OnValueChanged",
        ns.Safe(function(_, value)
            onChange(value)
        end)
    )
    return slider, function(value)
        slider:SetValue(value)
    end
end

local function qualityRow(y)
    ui.qualityLabel = label("Quality", y)
    ui.quality, ui.setQuality = newSlider(CONTROL_W - 28, ns.SetShotQuality)
    ui.quality:SetPoint("LEFT", f, "TOPLEFT", WIDTH - PAD - CONTROL_W, y)
    ui.qualityText = f:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    ui.qualityText:SetPoint("RIGHT", f, "TOPRIGHT", -PAD, y)
end

-- Shows the quality row for JPEG only, with the screenshot button and the window's foot below it.
local function layout()
    local jpg = ns.db.format == "jpg"
    ui.quality:SetShown(jpg)
    ui.qualityLabel:SetShown(jpg)
    ui.qualityText:SetShown(jpg)
    local y = rowY(jpg and 6 or 5) - 4
    ui.shot:ClearAllPoints()
    ui.shot:SetPoint("LEFT", f, "TOPLEFT", PAD, y)
    ui.shot:SetPoint("RIGHT", f, "TOP", -2, y)
    ui.pair:ClearAllPoints()
    ui.pair:SetPoint("LEFT", f, "TOP", 2, y)
    ui.pair:SetPoint("RIGHT", f, "TOPRIGHT", -PAD, y)
    f:SetHeight(HEIGHT + extraHeight())
    place()
end

local function openPicker()
    if not (ColorPickerFrame and ColorPickerFrame.SetupColorPickerAndShow) then
        return
    end
    local r, g, b = ns.db.colour[1], ns.db.colour[2], ns.db.colour[3]
    ColorPickerFrame:SetupColorPickerAndShow({
        r = r,
        g = g,
        b = b,
        hasOpacity = false,
        swatchFunc = ns.Safe(function()
            ns.SetColour(ColorPickerFrame:GetColorRGB())
        end),
        cancelFunc = ns.Safe(function()
            ns.SetColour(r, g, b)
        end),
    })
end

-- The client's revert arrow: one click back to the default green, so every shot can use the same one.
local function resetIcon(y)
    local b = CreateFrame("Button", nil, f)
    ui.reset = b
    b:SetSize(20, 20)
    b:SetPoint("RIGHT", f, "TOPRIGHT", -PAD, y)
    local art = b:CreateTexture(nil, "ARTWORK")
    art:SetAllPoints(b)
    local atlas = C_Texture and C_Texture.GetAtlasInfo and C_Texture.GetAtlasInfo("transmog-icon-revert")
    if not (atlas and pcall(art.SetAtlas, art, "transmog-icon-revert")) then
        art:SetTexture("Interface\\Buttons\\UI-RefreshButton")
    end
    b:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    b:SetScript(
        "OnClick",
        ns.Safe(function()
            ns.SetColour(0, 1, 0)
        end)
    )
    if b.SetMotionScriptsWhileDisabled then
        b:SetMotionScriptsWhileDisabled(true)
    end
    tip(b, function(tt)
        tt:SetText("Reset colour", 1, 1, 1)
        tt:AddLine("Back to pure green (#00FF00).", 1, 0.82, 0, true)
    end)
end

local function colourRow(y)
    ui.colourLabel = label("Colour", y)
    local swatch = CreateFrame("Button", nil, f)
    ui.swatch = swatch
    swatch:SetSize(22, 22)
    swatch:SetPoint("LEFT", f, "TOPLEFT", WIDTH - PAD - CONTROL_W, y)
    ui.hex = f:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    ui.hex:SetPoint("LEFT", swatch, "RIGHT", 8, 0)
    swatch:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    if swatch.SetMotionScriptsWhileDisabled then
        swatch:SetMotionScriptsWhileDisabled(true) -- so the greyed swatch can still say why
    end
    swatch:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    local edge = swatch:CreateTexture(nil, "BACKGROUND")
    edge:SetAllPoints(swatch)
    edge:SetColorTexture(0.75, 0.75, 0.75, 1)
    ui.face = swatch:CreateTexture(nil, "ARTWORK")
    ui.face:SetPoint("TOPLEFT", swatch, "TOPLEFT", 2, -2)
    ui.face:SetPoint("BOTTOMRIGHT", swatch, "BOTTOMRIGHT", -2, 2)
    swatch:SetScript(
        "OnClick",
        ns.Safe(function(_, mouse)
            if ns.db.texture ~= "solid" then
                return
            elseif mouse == "RightButton" then
                ns.SetColour(0, 1, 0)
            else
                openPicker()
            end
        end)
    )
    tip(swatch, function(tt)
        tt:SetText("Colour", 1, 1, 1)
        if ns.db.texture == "solid" then
            tt:AddDoubleLine("Hex", ns.Hex(ns.db.colour), 1, 1, 1, 1, 1, 1)
            tt:AddLine(GREEN .. "<Left-click: pick a colour>|r")
            tt:AddLine(GREEN .. "<Right-click: back to green>|r")
        else
            tt:AddLine("Only the solid texture uses it.", 0.7, 0.7, 0.7, true)
        end
    end)
end

local function shotButton(text, onClick, explain)
    local b = CreateFrame("Button", nil, f, "UIPanelButtonTemplate")
    b:SetHeight(26)
    b:SetText(text)
    b:SetScript("OnClick", ns.Safe(onClick))
    tip(b, function(tt)
        tt:SetText(text, 1, 1, 1)
        explain(tt)
    end)
    return b
end

local function shotRow()
    ui.shot = shotButton("Screenshot", function()
        ns.TakeScreenshot()
    end, function(tt)
        tt:AddLine("Saves a picture with this window and the screen's border and grip hidden.", 1, 0.82, 0, true)
    end)
    ui.pair = shotButton("Cutout pair", function()
        ns.TakeCutoutPair()
    end, function(tt)
        tt:AddLine("Two pictures a second apart: the screen black, then white.", 1, 0.82, 0, true)
        tt:AddLine(
            "tools/cutout.py on GitHub makes them one image with true transparency, soft edges and "
                .. "shadows included. Keep the view still between the two.",
            0.7,
            0.7,
            0.7,
            true
        )
    end)
end

function ns.ApplyControlsLayer()
    if f then
        f:SetFrameStrata(ns.LAYERS[math.max(ns.LAYER_DIALOG, ns.EffectiveLayer())])
        f:SetFrameLevel(LEVEL)
    end
end

function ns.RefreshControls()
    if not f then
        return
    end
    local db = ns.db
    local solid = db.texture == "solid"
    ui.layerText:SetText(ns.LAYER_NAMES[db.layer])
    ui.down:SetEnabled(db.layer > 1)
    ui.up:SetEnabled(db.layer < #ns.LAYERS)
    ui.refreshTexture()
    ui.refreshFormat()
    ui.setQuality(db.quality)
    ui.qualityText:SetText(tostring(db.quality))
    layout()
    ui.face:SetColorTexture(db.colour[1], db.colour[2], db.colour[3], 1)
    ui.swatch:SetAlpha(solid and 1 or 0.35) -- the edge too, or a dimmed green still looks picked
    ui.hex:SetText(ns.Hex(db.colour))
    local canReset = solid and ns.Hex(db.colour) ~= "#00FF00"
    ui.reset:SetEnabled(canReset)
    ui.reset:SetAlpha(canReset and 1 or 0.35)
    ui.hex:SetFontObject(solid and "GameFontHighlight" or "GameFontDisable")
    ui.swatch:SetEnabled(solid)
    ui.colourLabel:SetFontObject(solid and "GameFontNormal" or "GameFontDisable")
end

function ns.ApplyControls()
    if f then
        ns.ApplyControlsLayer()
        ns.RefreshControls()
    end
end

ns.inits[#ns.inits + 1] = function()
    buildWindow()
    layerRow(rowY(1))
    textureRow(rowY(2))
    colourRow(rowY(3))
    resetIcon(rowY(3))
    formatRow(rowY(4))
    qualityRow(rowY(5))
    shotRow()
    ns.ApplyControls()
end
