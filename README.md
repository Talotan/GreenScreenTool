# Green Screen Tool

A World of Warcraft addon for the Forever client that puts a solid backdrop behind whatever you want to screenshot.

![A unit frame on the green screen, next to the Green Screen Tool control window](docs/images/hero.png)

Getting a clean picture of an addon frame or a visual effect is awkward when the game world is moving behind it. Green
Screen gives you a movable, resizable rectangle of one flat colour. Park it behind the element, take the shot, and
remove the colour in an image editor to leave the element on its own. It is meant for addon authors and anyone else
who reviews, documents or shows off UI work.

## Quick start

1. Open it with the minimap button, the addon compartment or `/greenscreentool`. A green screen and a small control window
   appear.
2. Drag the screen behind the element. Drag the grip in its bottom-right corner to resize it.
3. If the element is hidden behind the screen, press **Down**. If other UI shows over the screen and you don't want
   it there, press **Up**.
4. Press **Take screenshot**.
5. Open the file from the client's `Screenshots` folder, crop to the screen and key out the colour.

Use the minimap button or `/greenscreentool` again to close it. Closing the control window (the X or Esc) closes the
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
| `/greenscreentool` or `/gstool` | Open or close the tool |
| `/greenscreentool reset` | Restore the default position, size, colour, texture, layer and format, and open |
| `/greenscreentool status` | Print the current settings |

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
2. Select or remove the backdrop colour. GIMP's **Color to Alpha** also copes with soft shadows and glows; a plain
   select-by-colour leaves a fringe around them.

Sample the backdrop colour from the image rather than typing it in: a shot can read one level lower than the swatch
(254 rather than 255), and a small tolerance helps for the same reason.

### White outlines in PNG and TGA shots

The client saves PNG and TGA files with an alpha (transparency) channel, and leaves some pixels of the 3D world fully
see-through, mostly along the edges of leaves, trunks and other scenery. A viewer then shows whatever is behind the
image there, which on a white page looks like white outlines. The colour is still stored in those pixels.

![The same crop on white, on magenta, as its alpha channel alone, and with alpha removed](docs/images/png-transparency.png)

This doesn't affect keying: the screen itself is fully opaque, so cropping to it is enough. JPEG has no alpha channel.

To repair a whole shot, drop the alpha channel without touching the colours. With Python and
[Pillow](https://pypi.org/project/pillow/) installed, replacing the two file names:

```
python -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2])" in.png out.png
```

Don't rely on an editor's "remove alpha channel" or "flatten" for this: some fill the see-through pixels with the
background colour, which makes the outlines permanent.

### Choosing a backdrop

- **Pick a colour the element doesn't use.** Green suits most things, but not a green health bar or nature effect: try
  magenta or blue.
- **Glows drawn with additive blending** wash out on a bright backdrop. Set the colour to black, then layer the result
  in your editor with an Add or Screen blend mode.
- **Grass, snow and sand** are not for keying. They show how an effect reads against a realistic surface, which is
  worth checking: some blend modes vanish on bright or dark ground.

## Install

1. Download `GreenScreenTool-v<version>-forever.zip` from the [latest release](https://github.com/Talotan/GreenScreenTool/releases/latest).
2. Unpack it into `World of Warcraft\_forever_\Interface\AddOns\`, which gives you a `GreenScreenTool` folder there.
3. Restart the game.

Made for WoW Forever (`## Interface: 16001`). It has not been tested on Retail or the Classic clients.

## Licence

GPL-3.0-or-later; see `LICENSE`. The libraries in `Libs/` (LibStub, CallbackHandler-1.0, LibDataBroker-1.1,
LibDBIcon-1.0) are bundled unmodified for the minimap button and keep their own licences; see `Libs/README.md`.
