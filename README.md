# Green Screen

A solid backdrop for clean screenshots of addon frames and effects. Park it behind the thing you want to show, take
the shot, and key the backdrop out afterwards.

Made for WoW Forever (interface 16001).

## Using it

- Open it with the minimap button, the addon compartment entry or `/greenscreen`. Use the same again to close it.
  Nothing opens at login.
- Drag the screen anywhere to move it. Drag the grip in its bottom-right corner to resize it. It remembers both.
- The control window has:
  - **Layer**: how much of the UI the screen covers. Up draws it over more of the UI, Down tucks it under more of it.
    Pick the layer your frame lives in; anything in the same layer draws on top of the screen. Tooltips can still be
    captured on top of every layer.
  - **Texture**: solid, or a tiling grass, snow or sand ground.
  - **Colour**: the fill colour (solid only). The arrow beside it (or right-clicking the swatch) goes back to pure green.
  - **Format**: the file type the screenshot button saves: PNG (default), TGA or JPEG.
- **Quality** (JPEG only): 1 to 10. 10 (default) is far cleaner than the client's usual 3, at several times the
  file size. Even then, PNG or TGA are the better choice for keying.
- **Take screenshot**: saves a clean picture of the game with the tool's extras hidden (see below).
- Closing the control window (the X or Esc) closes the screen too.

### Slash commands

| Command | What it does |
|---|---|
| `/greenscreen` | Open or close the tool |
| `/greenscreen reset` | Put the screen and window back to their default place, size, colour, texture and layer, and open them |
| `/greenscreen status` | Print the current layer, texture, colour and size |

## Screenshots

**Take screenshot** hides the control window, the resize grip, the border and any tooltip it owns, switches the
client to your chosen format for that one shot, and saves it to the client's `Screenshots` folder. The format is put back straight
afterwards, even if the game is closed mid-shot (it is restored on the next login). Use PNG or TGA for keying: JPEG (the
client's default) smears the edges you want to key out.

The client writes PNGs with a transparency channel, and parts of the 3D world can be see-through in it (they
look like pale specks in some viewers). The screen itself is fully opaque; flatten the image if they matter.

The Print Screen key takes the screen exactly as you see it, border and window included, in your normal format.

## Keying tip

Pick a colour the element you are capturing does not use. Pure green suits most things, but for a green effect use
blue or magenta instead. Keep the fill solid when you plan to key it; the ground textures are there for showing an
element against a realistic surface (they matter for blend modes that vanish on bright or dark ground).

## Install

Copy the `GreenScreen` folder into `World of Warcraft\_forever_\Interface\AddOns\` and restart the game or `/reload`.

## Licence

GPL-3.0-or-later; see `LICENSE`. The libraries in `Libs/` (LibStub, CallbackHandler-1.0, LibDataBroker-1.1,
LibDBIcon-1.0) are bundled unmodified for the minimap button and keep their own licences; see `Libs/README.md`.
