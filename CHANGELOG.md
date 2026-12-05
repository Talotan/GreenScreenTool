# Changelog

## 1.2.1

- Listed under **Development Tools** in the AddOns list (was Miscellaneous).

## 1.2.0

- **The minimap button can be hidden:** Shift + right-click it, or untick **Show minimap button** on the new page in
  Esc > Options > AddOns > Green Screen Tool. `/greenscreentool minimap on` brings it back.
- Right-click the minimap button to open that page.
- `/greenscreentool reset` now keeps where the screen and the control window are, and the screen's size. It puts
  back the colour, texture, layer and format.
- `/greenscreentool status` opens a report you can copy into a bug report: version, settings and any errors.
  `/greenscreentool help` lists the commands.
- Errors are caught and counted instead of interrupting you, and `status` shows them.
- Chat messages start with the addon's name in gold, like other addons.

## 1.1.0

- **Cutout pair:** one button takes the same view on black and then on white. The new `tools/cutout.py` (on GitHub)
  turns the pair into one PNG with real transparency, so soft edges, shadows and glows keep their shape.
- `tools/keep_constant.py` (on GitHub): a short template script that keeps whatever is the same in two shots on
  different colours and clears the rest. A starting point for your own scripts.
- The screenshot button is now just **Screenshot**, to make room beside it.

## 1.0.1

- Renamed to Green Screen Tool, as another addon already uses the old name. The command is now `/greenscreentool`
  (or `/gstool`). If you had 1.0.0, delete its `GreenScreen` folder; settings start fresh.

## 1.0.0

First release.

- A movable, resizable backdrop in solid colour (pure green by default), grass, snow or sand.
- Choose which layer of the UI it sits in, so your frame can draw on top of it.
- Pick the fill colour with the game's colour picker; one click puts it back to green.
- A screenshot button that hides the border, resize grip and control window. Save as PNG (default), TGA or JPEG, with
  a quality slider for JPEG. Your own screenshot settings are put back afterwards.
- Open it from the minimap button, the addon compartment or `/greenscreentool` (`reset` and `status` also work).
