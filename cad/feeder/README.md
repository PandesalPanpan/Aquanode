# Feeder: 3D-printed parts

Adapted from Aquassist (credits and license in [`original/CREDITS.md`](original/CREDITS.md)). Changes from the original:

1. **The Wemos D1 mini box is removed.** The Feeder holds only the SGD90-360 continuous servo. Its cable (5V, GND, signal → GPIO13) runs to the ESP32.
2. **Glass gap tuned for the tank.** Carl's `Main_Body-FINAL` uses the tested **4.6 mm** glass gap (98% scale); the parametric FreeCAD rebuild (`feeder.FCStd`) also exposes `glass_gap` as a spreadsheet parameter (default **6.4 mm**; original Aquassist was 4.7 mm).
3. **New servo adapter**, because the original (`original/Servoattaxcher.f3d`) was only a Fusion file. Its horn pocket sizes are **placeholders** until the real horn is measured.

![Assembled feeder (3/4 front view)](preview_assembled.png)

| Rear view: 4.6 mm glass hook & servo | Exploded view: all printed parts |
|---|---|
| ![Rear view](preview_rear.png) | ![Exploded view](preview_exploded.png) |

The previews match the AquaNode **black & white** print colors (replacing the blue parts in the original Aquassist build with black):
- **white:** main body, food hopper (`Feeder_storage`), Archimedes screw, servo adapter
- **black:** screw cover (`archimedes_screw_cover`) and food hopper lid (`storage_box_cap`)
- **blue:** SGD90-360 continuous servo placeholder (bought hardware; not printed)

## What to print

| Part | File | Color | Notes |
|---|---|---|---|
| Main body (final, Fusion) | `Main_Body-FINAL.3mf` *(also `Main_Body-FINAL.f3d`, `Main_Body-FINAL-2mm.stl`)* | White | Carl's FINAL body (98% scale, 4.6 mm glass gap, +2 mm servo-plate revision) |
| Main body (Carl's Creality Print project) | `Main_Body-FINAL-creality.3mf` | White | Carl's Creality Print slicer export (`Ender-3 V3 SE`, PLA, 0.20 mm, 15% infill, 4.6 mm gap, pre-+2 mm mesh) |
| Main body (parametric FreeCAD) | `main_body.stl` | White | Parameterized rebuild (`glass_gap` default 6.4 mm); use if resizing in FreeCAD |
| Servo adapter | `servo_adapter.stl` | White | Measure the horn first (see below) |
| Archimedes screw | `original/archimedes_screw.stl` | White | As-is |
| Screw cover | `original/archimedes_screw_cover.3mf` | Black | As-is |
| Food box (hopper) | `original/Feeder_storage.3mf` | White | As-is |
| Food box lid | `original/storage_box_cap.3mf` | Black | As-is |

The original authors printed in PLA on a Prusa; our team prints in PLA on a Creality Ender-3 V3 SE (0.20 mm layer height, 15% infill, 2 walls, no supports). Glue the adapter to the screw with instant glue (super glue); the servo pushes tightly into its window.

## Before printing: two measurements

| Setting | How to measure | Then set it to |
|---|---|---|
| `glass_gap` | Thickness of the aquarium glass where the Feeder hangs (also check for a plastic rim) | thickness + 0.4 mm |
| `horn_hub_d`, `horn_len`, `horn_arm_w`, `horn_depth` | The single-arm horn that comes with the servo | values in the sheet's notes (each includes a little clearance) |

If the glass hasn't been measured, print at 6.4 mm and stick **double-sided foam mounting tape** inside the gap to take up the slack.

## Changing a size

**FreeCAD** (free, no login; installed at `Y:\Applications\FreeCAD`): open `feeder.FCStd` → double-click **Params** → change the value in column B → close the sheet → **Edit ▸ Refresh** (Ctrl+R). Select `MainBody` or `ServoAdapter` → **File ▸ Export** → STL (for Creality Print) or STEP (for Fusion).

**Or rebuild everything from the script:** change the number in `PARAMS` in `build_feeder.py`, then run:

```
Y:\Applications\FreeCAD\bin\freecadcmd.exe cad\feeder\build_feeder.py
```

**Fusion:** open `main_body.step` / `servo_adapter.step`. They come in as solid bodies you can edit with Press Pull etc., but not with FreeCAD's parameter sheet.

## Re-rendering previews

```
Y:\Applications\Blender\blender.exe -b -P cad\feeder\render_feeder.py
```

Writes `preview_assembled.png`, `preview_rear.png`, and `preview_exploded.png` directly from `Main_Body-FINAL.3mf`, `servo_adapter.stl`, and the four unchanged meshes in `original/`.

## Checks done

- **2026-11-27:** Rebuilt parametric body at gap 4.7 mm vs. the original `Main_Body.stl` with the Wemos box cut away: same outer size (85.58 × 60 × 43 mm). The only real difference is the original's 2 mm pocket in the hook plate under the Wemos box (≈2,250 mm³), which our version leaves solid.
- **2026-12-01:** Added Carl's `Main_Body-FINAL` (98% scale, 4.6 mm tested glass gap) and aligned Component Box glass clips to the same 4.6 mm gap.
- **2026-12-09:** Imported Carl's Creality Print slicer export (`Main_Body-FINAL-creality.3mf`) and rendered black-and-white 3D assembly previews.
