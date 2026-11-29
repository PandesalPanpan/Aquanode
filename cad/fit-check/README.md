# Fit check: PCB and modules inside the Component Box

![Front wall cut away](fit_front.png)
![From above, lid off](fit_top.png)

**Result:** everything fits with no clashes (`fit_report.txt`). Module sizes marked **EST** are typical sizes, not measured: measure ours and update `build_fit_check.py`.

Placement:
- **PCB** upside down on the back wall, on 8 mm standoffs (clears the clip bolt heads). Its headers end up near the floor cable holes; the ESP32's USB end faces open space so a cable still plugs in for uploads.
- **Buck** low on the back wall, left. **Fan** (40 mm assumed) on the left end wall, over the vents.
- **pH, turbidity, relay and DS18B20 boards** on the inside of the front wall, ~20 mm in front of the ESP32 for cables.

The box now has DRAFT screw posts for the PCB and buck and fan holes (see `cad/component-box/README.md`); small boards use foam tape.

Rebuild (after `pcb/export.sh`):
```
Y:\Applications\FreeCAD\bin\freecadcmd.exe cad\fit-check\build_fit_check.py
Y:\Applications\Blender\blender.exe -b -P cad\fit-check\render.py
python cad\fit-check\label.py
```
Open `fit_check.FCStd` in FreeCAD to turn it around yourself.
