# Fit check: PCB and modules inside the Component Box

> **Older study.** This fit check was made for an earlier version of the box. The current Component Box (door, glass clips, drill-yourself board supports, screw holes printed tight) is described in [`cad/component-box/README.md`](../component-box/README.md).

> [!WARNING]
> **NOT FINAL sizes in this design:** the buck's size and screw posts (hole positions guessed), and the pH, turbidity, relay and DS18B20 board sizes (typical sizes, not measured). In the pictures they are **yellow/black striped with red labels**. Change them in `cad/component-box/draft_mounts.py` (buck) and `cad/fit-check/build_fit_check.py` (boards).

![Front wall cut away](fit_front.png)
![From above, lid off](fit_top.png)

**Result:** everything fits with no clashes (`fit_report.txt`). Parts marked **NOT FINAL** use typical or assumed sizes, not measured ones.

Placement:
- **PCB** upside down on the back wall, on 8 mm standoffs (clears the clip bolt heads). Its headers end up near the floor cable holes; the ESP32's USB end faces open space so a cable still plugs in for uploads.
- **Buck** low on the back wall, left. **Fan** (4010, 40 × 40 × 10 mm, 12 V) on the left end wall, over the vents.
- **pH, turbidity, relay and DS18B20 boards** on the inside of the front wall, ~20 mm in front of the ESP32 for cables.

The box now has screw posts for the PCB and the buck (buck: NOT FINAL) and fan holes (see `cad/component-box/README.md`); small boards use foam tape.

Rebuild (after `pcb/export.sh`):
```
Y:\Applications\FreeCAD\bin\freecadcmd.exe cad\fit-check\build_fit_check.py
Y:\Applications\Blender\blender.exe -b -P cad\fit-check\render.py
python cad\fit-check\label.py
```
Open `fit_check.FCStd` in FreeCAD to turn it around yourself.
