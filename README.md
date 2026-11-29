# Green Screen

A World of Warcraft addon for the Forever client that puts a solid backdrop behind whatever you want to screenshot.

Getting a clean picture of an addon frame or a visual effect is awkward when the game world is moving behind it. Green
Screen gives you a movable, resizable rectangle of one flat colour. Park it behind the element, take the shot, and
remove the colour in an image editor to leave the element on its own. It is meant for addon authors and anyone else
who reviews, documents or shows off UI work.

## Quick start

1. Open it with the minimap button, the addon compartment or `/greenscreen`. A green screen and a small control window
   appear.
2. Drag the screen behind the element. Drag the grip in its bottom-right corner to resize it.
3. If the element is hidden behind the screen, press **Down**. If other UI shows over the screen and you don't want
   it there, press **Up**.
4. Press **Take screenshot**.
5. Open the file from the client's `Screenshots` folder, crop to the screen and key out the colour.

Use the minimap button or `/greenscreen` again to close it. Closing the control window (the X or Esc) closes the
screen too. Nothing opens at login, and the screen's position, size and settings are remembered.

## Controls

| Control | What it does |
|---|---|
| **Layer** | Where the screen sits in the UI, from Background to Fullscreen dialog. Anything in the same layer or above draws over the screen. Tooltips always draw over it. |
| **Texture** | Solid, or a tiling grass, snow or sand ground. |
| **Colour** | The fill colour (solid only). The arrow beside it, or right-clicking the swatch, returns to pure green `#00FF00`. |
| **Format** | PNG (default), TGA or JPEG. |
| **Quality** | JPEG only, 1 to 10 (default 10). |
| **Take screenshot** | Saves the shot with the control window, border and resize grip hidden. |

| Command | What it does |
|---|---|
| `/greenscreen` | Open or close the tool |
| `/greenscreen reset` | Restore the default position, size, colour, texture, layer and format, and open |
| `/greenscreen status` | Print the current settings |

## Screenshots

**Take screenshot** captures the whole game window, as any screenshot does, but first hides the control window, the
screen's border and resize grip, and the button's tooltip. The rest of your UI stays as it is.

It sets the client's screenshot format (and for JPEG, quality) for that one shot and puts your own settings back
afterwards. If the game closes mid-shot, they are restored at the next login.

The Print Screen key still works as normal: it takes what you see, border and control window included, with your own
settings.

### Which format

| Format | Use it for |
|---|---|
| **PNG** | Keying. Lossless, and the usual choice. |
| **TGA** | The same picture as PNG in a much larger, uncompressed file. |
| **JPEG** | Quick sharing. It is lossy: flat colours drift and edges smear, badly at low quality and slightly even at 10. |

## Removing the backdrop

1. Crop to the screen.
2. In your editor, remove the image's transparency channel if it has one. The client's PNGs can be see-through in
   parts of the 3D world, which shows as pale specks. The screen itself is fully opaque.
3. Select or remove the backdrop colour. GIMP's **Color to Alpha** also copes with soft shadows and glows; a plain
   select-by-colour leaves a fringe around them.

Sample the backdrop colour from the image rather than typing it in: a shot can read one level lower than the swatch
(254 rather than 255), and a small tolerance helps for the same reason.

### Choosing a backdrop

- **Pick a colour the element doesn't use.** Green suits most things, but not a green health bar or nature effect: try
  magenta or blue.
- **Glows drawn with additive blending** wash out on a bright backdrop. Set the colour to black, then layer the result
  in your editor with an Add or Screen blend mode.
- **Grass, snow and sand** are not for keying. They show how an effect reads against a realistic surface, which is
  worth checking: some blend modes vanish on bright or dark ground.

## Install

1. Download this repository (**Code**, then **Download ZIP**) and unpack it.
2. Rename the folder to `GreenScreen` and put it in `World of Warcraft\_forever_\Interface\AddOns\`.
3. Restart the game.

Made for WoW Forever (`## Interface: 16001`). It has not been tested on Retail or the Classic clients.

## Licence

GPL-3.0-or-later; see `LICENSE`. The libraries in `Libs/` (LibStub, CallbackHandler-1.0, LibDataBroker-1.1,
LibDBIcon-1.0) are bundled unmodified for the minimap button and keep their own licences; see `Libs/README.md`.
