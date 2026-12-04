-- SPDX-License-Identifier: GPL-3.0-or-later
local ADDON, ns = ...
local kit = ns.kit

-- The backdrop: one opaque fill you drag and resize, with a border and a resize grip that the screenshot hides.

local MEDIA = "Interface\\AddOns\\" .. ADDON .. "\\media\\"
local GRIP_ART = "Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-"
local SHOT_DELAY, SHOT_TIMEOUT = 0.1, 5
-- A cutout pair: the same view on black, then on white. The client names shots to the second, so the second shot
-- waits for a new name. tools/cutout.py turns the pair into one image with true transparency.
local PAIR = { { 0, 0, 0 }, { 1, 1, 1 } }
local PAIR_GAP = 1.1

local screen, fill, border, grip
local shot -- a token for the screenshot in progress; timers from an earlier shot hold an older one
local events = CreateFrame("Frame") -- watches for the result of a screenshot, and only while one is pending

-- A frame from a template, or a plain one when the client doesn't have it. Second result: the template worked.
local function make(parent, template)
    local ok, frame = pcall(CreateFrame, "Frame", nil, parent, template)
    if ok and frame then
        return frame, true
    end
    return CreateFrame("Frame", nil, parent), false
end

local function save()
    local w, h = screen:GetSize()
    ns.db.w = ns.Num(math.floor(w + 0.5), ns.db.w, ns.SIZE_MIN, ns.SIZE_MAX)
    ns.db.h = ns.Num(math.floor(h + 0.5), ns.db.h, ns.SIZE_MIN, ns.SIZE_MAX)
    ns.SaveCentre(screen, "x", "y")
end

local function buildBorder()
    local frame, ok = make(screen, "TooltipBackdropTemplate") -- the client's bronze tooltip border
    if not ok then
        frame, ok = make(screen, "BackdropTemplate")
        if ok then
            frame:SetBackdrop({ edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", edgeSize = 16 })
        end
    end
    -- the centre of the frame must never tint the fill
    if frame.SetBackdropColor then
        pcall(frame.SetBackdropColor, frame, 0, 0, 0, 0)
    end
    if frame.NineSlice and frame.NineSlice.SetCenterColor then
        pcall(frame.NineSlice.SetCenterColor, frame.NineSlice, 0, 0, 0, 0)
    end
    frame:SetPoint("TOPLEFT", screen, "TOPLEFT", -4, 4)
    frame:SetPoint("BOTTOMRIGHT", screen, "BOTTOMRIGHT", 4, -4)
    frame:EnableMouse(false)
    return frame
end

local function buildGrip()
    local ok, button = pcall(CreateFrame, "Button", nil, screen, "PanelResizeButtonTemplate")
    if
        ok
        and button
        and button.Init
        and pcall(button.Init, button, screen, ns.SIZE_MIN, ns.SIZE_MIN, ns.SIZE_MAX, ns.SIZE_MAX)
    then
        -- the template ends the resize; this saves where it ended
        button:HookScript("OnMouseUp", kit.Safe("resize save", save))
    else
        button = CreateFrame("Button", nil, screen)
        button:SetNormalTexture(GRIP_ART .. "Up")
        button:SetHighlightTexture(GRIP_ART .. "Highlight")
        button:SetPushedTexture(GRIP_ART .. "Down")
        button:SetScript("OnMouseDown", function()
            screen:StartSizing("BOTTOMRIGHT")
        end)
        button:SetScript(
            "OnMouseUp",
            kit.Safe("resize save", function()
                screen:StopMovingOrSizing()
                save()
            end)
        )
    end
    button:SetSize(16, 16)
    button:SetPoint("BOTTOMRIGHT", screen, "BOTTOMRIGHT", -2, 2)
    return button
end

-- Layer -----------------------------------------------------------------------------------------------------------

-- The layer in use: the chosen one, held at High while the colour picker is open so it can't be covered.
function ns.EffectiveLayer()
    local layer = ns.db.layer
    if layer > ns.LAYER_HIGH and ColorPickerFrame and ColorPickerFrame:IsShown() then
        return ns.LAYER_HIGH
    end
    return layer
end

-- The screen sits at the bottom of its layer so other frames in the same layer draw over it.
function ns.ApplyLayer()
    if not screen then
        return
    end
    screen:SetFrameStrata(ns.LAYERS[ns.EffectiveLayer()])
    screen:SetFrameLevel(1)
    border:SetFrameLevel(2)
    grip:SetFrameLevel(3)
    if ns.ApplyControlsLayer then
        ns.ApplyControlsLayer()
    end
end

-- colour: a solid colour for this moment only (a cutout pair's black and white), else the saved fill
function ns.ApplyFill(colour)
    local db = ns.db
    fill:SetVertexColor(1, 1, 1, 1) -- no tint, first: the colour texture below may set its own
    fill:SetTexCoord(0, 1, 0, 1)
    if colour or db.texture == "solid" then
        local c = colour or db.colour
        fill:SetHorizTile(false)
        fill:SetVertTile(false)
        fill:SetColorTexture(c[1], c[2], c[3], 1)
    else
        fill:SetTexture(MEDIA .. db.texture, "REPEAT", "REPEAT")
        fill:SetHorizTile(true) -- tiles at its own size, so resizing never stretches it
        fill:SetVertTile(true)
    end
end

function ns.ApplyScreen()
    if screen then
        screen:SetSize(ns.db.w, ns.db.h)
        ns.PlaceCentre(screen, ns.db.x, ns.db.y)
        ns.ApplyLayer()
        ns.ApplyFill()
    end
end

local function changed()
    if ns.RefreshControls then
        ns.RefreshControls()
    end
end

function ns.SetLayer(index)
    ns.db.layer = math.floor(ns.Num(index, ns.db.layer, 1, #ns.LAYERS) + 0.5)
    ns.ApplyLayer()
    changed()
end

function ns.SetTexture(key)
    ns.db.texture = key
    ns.ApplyFill()
    changed()
end

function ns.SetColour(r, g, b)
    ns.db.colour = { ns.Num(r, 0, 0, 1), ns.Num(g, 1, 0, 1), ns.Num(b, 0, 0, 1) }
    ns.ApplyFill()
    changed()
end

function ns.SetShotFormat(key)
    if ns.Label(ns.FORMATS, key) then
        ns.db.format = key
        changed()
    end
end

function ns.SetShotQuality(value)
    local quality = math.floor(ns.Num(value, ns.db.quality, ns.QUALITY_MIN, ns.QUALITY_MAX) + 0.5)
    if quality ~= ns.db.quality then
        ns.db.quality = quality
        changed()
    end
end

-- Screenshot ------------------------------------------------------------------------------------------------------

local SAID = {
    saved = "saved to the Screenshots folder as a %s.",
    failed = "the screenshot failed.",
    timeout = "the game did not confirm the screenshot. Check the Screenshots folder.",
    pair = "saved a black and a white %s of the same view. tools/cutout.py on GitHub turns them into one image with "
        .. "true transparency.",
}

-- Ends the shot once, whichever of the result events or the timeout comes first; a stale token does nothing.
local function finish(token, outcome)
    if not token or shot ~= token then
        return
    end
    shot = nil
    events:UnregisterEvent("SCREENSHOT_SUCCEEDED")
    events:UnregisterEvent("SCREENSHOT_FAILED")
    ns.RestoreCVars()
    if token.fills then
        ns.ApplyFill() -- back to the saved fill
    end
    border:Show()
    grip:Show()
    if ns.controls and screen:IsShown() then -- not when the tool was closed meanwhile
        ns.controls:Show()
    end
    if outcome == "saved" and token.fills then
        outcome = "pair"
    end
    kit.Print(SAID[outcome]:format(ns.Label(ns.FORMATS, token.format)))
end

-- Each step of a shot gets its own fallback timer; one left over from an earlier step or shot does nothing.
local function arm(token)
    local step = token.step
    C_Timer.After(
        SHOT_TIMEOUT,
        kit.Safe("shot timeout", function()
            if token.step == step then
                finish(token, "timeout")
            end
        end)
    )
end

-- shoot after a moment, so the hidden widgets (or the pair's new fill) have left the rendered frame
local function snap(token, wait)
    C_Timer.After(
        wait,
        kit.Safe("shot snap", function()
            if shot == token and not pcall(Screenshot) then
                finish(token, "failed")
            end
        end)
    )
end

events:SetScript(
    "OnEvent",
    kit.Safe("shot event", function(_, event)
        local token = shot
        if not token then
            return
        end
        if event == "SCREENSHOT_SUCCEEDED" and token.fills and token.step < #token.fills then
            token.step = token.step + 1
            ns.ApplyFill(token.fills[token.step])
            snap(token, PAIR_GAP)
            arm(token)
            return
        end
        finish(token, event == "SCREENSHOT_SUCCEEDED" and "saved" or "failed")
    end)
)

-- The image should hold the pure fill: no controls, grip, border or tooltip, in the format picked in the window
-- (PNG by default: JPEG, the client's default, smears the edges you want to key out). pair: two shots, on black then
-- on white, always lossless (JPEG becomes PNG: the pair is compared pixel by pixel).
local function start(pair)
    if shot or not (screen and screen:IsShown()) then
        return
    end
    local format = ns.db.format
    if pair and format == "jpg" then
        format = "png"
    end
    local token = { format = format, step = 1, fills = pair and PAIR or nil } -- the choice when the button was pressed
    shot = token
    if ns.tipOwner and GameTooltip:IsOwned(ns.tipOwner) then
        GameTooltip:Hide()
    end
    if ns.controls then
        ns.hidingForShot = true -- hiding the controls closes the tool, except for this
        ns.controls:Hide()
        ns.hidingForShot = false
    end
    border:Hide()
    grip:Hide()
    if token.fills then
        ns.ApplyFill(token.fills[1])
    end
    ns.Borrow("screenshotFormat", token.format)
    if token.format == "jpg" then
        ns.Borrow("screenshotQuality", tostring(ns.db.quality))
    end
    pcall(events.RegisterEvent, events, "SCREENSHOT_SUCCEEDED")
    pcall(events.RegisterEvent, events, "SCREENSHOT_FAILED")
    snap(token, SHOT_DELAY)
    arm(token)
end

function ns.TakeScreenshot()
    start(false)
end

function ns.TakeCutoutPair()
    start(true)
end

-- Build -----------------------------------------------------------------------------------------------------------

kit.OnLoad(function()
    screen = CreateFrame("Frame", nil, UIParent)
    screen:Hide() -- new frames start shown
    ns.screen = screen
    screen:SetMovable(true)
    screen:SetResizable(true)
    screen:SetClampedToScreen(true)
    screen:EnableMouse(true)
    screen:RegisterForDrag("LeftButton")
    if screen.SetResizeBounds then
        screen:SetResizeBounds(ns.SIZE_MIN, ns.SIZE_MIN, ns.SIZE_MAX, ns.SIZE_MAX)
    end
    screen:SetScript("OnDragStart", screen.StartMoving)
    screen:SetScript(
        "OnDragStop",
        kit.Safe("screen drag", function()
            screen:StopMovingOrSizing()
            save()
        end)
    )
    fill = screen:CreateTexture(nil, "BACKGROUND")
    fill:SetAllPoints(screen)
    border = buildBorder()
    grip = buildGrip()
    ns.border, ns.grip = border, grip
    -- the picker is Blizzard's: watch it, never touch it
    if ColorPickerFrame and ColorPickerFrame.HookScript then
        local relayer = kit.Safe("picker relayer", ns.ApplyLayer)
        ColorPickerFrame:HookScript("OnShow", relayer)
        ColorPickerFrame:HookScript("OnHide", relayer)
    end
    ns.ApplyScreen()
end)
