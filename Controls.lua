-- SPDX-License-Identifier: GPL-3.0-or-later
local ADDON, ns = ...
local kit = ns.kit

-- The control window: layer, texture, colour, screenshot format (and JPEG quality) and the screenshot buttons. The
-- window itself is the kit's (kit.NewWindow: ButtonFrameTemplate, Esc, its own close OnClick, dragged by the title).

local NAME = "GreenScreenToolControls"
local WIDTH, HEIGHT, PAD, ROW = ns.CONTROLS_W, ns.CONTROLS_H, 16, 32 -- HEIGHT: without the quality row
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

-- The window hangs from its top edge, so the JPEG row grows downwards and the title stays put.
local function place()
    local p = ns.db.controlsPos
    f:ClearAllPoints()
    if not pcall(f.SetPoint, f, p[1], UIParent, p[2], p[3], p[4]) then
        ns.db.controlsPos = kit.Default("controlsPos")
        p = ns.db.controlsPos
        f:ClearAllPoints()
        f:SetPoint(p[1], UIParent, p[2], p[3], p[4])
    end
end

-- After a drag the client anchors the window its own way (and the kit saves that). Save its top edge instead.
local function saveTop()
    local x = f:GetCenter()
    local top = f:GetTop()
    local ux, uy = UIParent:GetCenter()
    if x and top and ux then
        ns.db.controlsPos = { "TOP", "CENTER", math.floor(x - ux + 0.5), math.floor(top - uy + 0.5) }
        place()
    end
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
    b:SetScript("OnClick", kit.Safe("button " .. text, onClick))
    return b
end

local function buildWindow()
    f = kit.NewWindow({ name = NAME, title = kit.title, width = WIDTH, height = HEIGHT, posKey = "controlsPos" })
    -- Esc, the X and the minimap all end up here: closing the controls closes the screen, except for a screenshot
    f:SetScript("OnHide", function()
        f:StopMovingOrSizing()
        -- still "shown" here means a parent was hidden (Alt+Z, a cinematic): keep the tool open for its return
        if not ns.hidingForShot and not f:IsShown() then
            ns.Close()
        end
    end)
    ui.bar = f.dragBar
    f.dragBar:HookScript("OnDragStop", kit.Safe("controls drag", saveTop))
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
            kit.Safe("quality slider", function(_, value)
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
        kit.Safe("quality slider", function(_, value)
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
        swatchFunc = kit.Safe("colour picker", function()
            ns.SetColour(ColorPickerFrame:GetColorRGB())
        end),
        cancelFunc = kit.Safe("colour picker cancel", function()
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
        kit.Safe("colour reset", function()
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
        kit.Safe("swatch click", function(_, mouse)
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
    b:SetScript("OnClick", kit.Safe("shot button", onClick))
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

kit.OnLoad(function()
    buildWindow()
    layerRow(rowY(1))
    textureRow(rowY(2))
    colourRow(rowY(3))
    resetIcon(rowY(3))
    formatRow(rowY(4))
    qualityRow(rowY(5))
    shotRow()
    ns.ApplyControls()
end)
