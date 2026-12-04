-- SPDX-License-Identifier: GPL-3.0-or-later
-- Test layer for Green Screen Tool: the client APIs its tests need that the kit's stub doesn't have (screenshots, the
-- screenshot CVars, the colour picker) and two details of the stub that are too thin for it (the resize grip's own
-- scripts, the wrap arguments of SetTexture). Run after the stub and before the addon, as chunk(addonName, ns).

-- The client settings a shot borrows. Tests read and set them as STUB.cvars.
STUB.cvars = { screenshotFormat = "jpg", screenshotQuality = "3" }
C_CVar = {
    GetCVar = function(name)
        return STUB.cvars[name]
    end,
    SetCVar = function(name, value)
        STUB.cvars[name] = tostring(value)
    end,
}
GetCVar, SetCVar = C_CVar.GetCVar, C_CVar.SetCVar

-- Screenshot() counts the shots; STUB.screenshotFails makes the call throw (a client that refuses).
STUB.screenshots, STUB.screenshotFails = 0, false
function Screenshot()
    if STUB.screenshotFails then
        error("Screenshot refused")
    end
    STUB.screenshots = STUB.screenshots + 1
end

-- The colour picker: a frame the client shows through SetupColorPickerAndShow. A test moves the colour by setting
-- ColorPickerFrame.rgb and calling ColorPickerFrame.info.swatchFunc(), or cancels with info.cancelFunc().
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

-- The client's revert arrow, so the reset icon takes the atlas path (a test deletes it to see the file fallback).
STUB.atlases["transmog-icon-revert"] = { width = 16, height = 16, file = 0 }

-- PanelResizeButtonTemplate: the stub's has only Init. The client's starts the sizing on mouse down and ends it on
-- mouse up; the addon hooks the mouse up to save where it ended.
local resizeGrip = STUB.templates.PanelResizeButtonTemplate
STUB.templates.PanelResizeButtonTemplate = function(f)
    resizeGrip(f)
    f:SetScript("OnMouseDown", function(self)
        STUB.state(self).target:StartSizing("BOTTOMRIGHT", true)
    end)
    f:SetScript("OnMouseUp", function(self)
        STUB.state(self).target:StopMovingOrSizing()
    end)
end

-- Texture:SetTexture(file, wrapH, wrapV): the stub drops the wrap modes; a tiled texture needs REPEAT. They are kept
-- as wrapH and wrapV in the texture's state.
local textures = getmetatable(UIParent:CreateTexture()).__index
local setTexture = textures.SetTexture
function textures.SetTexture(self, file, wrapH, wrapV)
    setTexture(self, file)
    local state = STUB.state(self)
    state.wrapH, state.wrapV = wrapH, wrapV
end
