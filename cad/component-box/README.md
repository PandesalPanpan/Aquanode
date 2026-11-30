# Component Box

This is the box for the electronics. It **hangs on the tank's glass wall** using two glass clips, which work like the hook on the Feeder's main body. The **lid lifts off**. The tank is 4 × 4 inches, so the box is **narrow along the glass (88 mm) and tall (196 mm)**.

Inside, the electronics sit on a **removable mount plate** that faces the hooks. The plate holds the **3 × 4 inch PCB**, standing upright on top, with the **relay module** and the **DC-DC buck converter** next to each other below it.

![Hanging on the glass](preview_front.png) ![Back, showing the clips](preview_back_clips.png)

| Inside, front half cut away | Layers, seen from the side |
|---|---|
| ![Inside](preview_inside.png) | ![Layers](preview_layers.png) |

Green is the PCB and blue is the relay and buck converter. These boards appear only in the pictures; they are not printed.

**Draft:** nothing has been measured yet. The relay and buck converter use the common sizes and hole positions for those modules (see "Before printing").

## Parts

`print/parts.txt` is rewritten every time the script runs.

| Print (PLA or PETG, no supports) | Qty | Size | How it sits on the bed |
|---|---|---|---|
| `print/box.stl` | 1 | 88 × 75 × 196 mm | Open side up |
| `print/mount_plate.stl` | 1 | 82 × 187 × 11 mm | Back face down, standoffs up |
| `print/lid.stl` | 1 | 88 × 75 × 8 mm | Top face down |
| `print/glass_clip.stl` | 2 | 44 × 15 × 24 mm | On its side, with the U shape flat |

Hardware:
- 4 × M3 × 10 mm bolts and 4 × M3 nuts for the clips. The bolt head goes inside the box, and the nut drops into a hex pocket on the clip so nothing scratches the glass.
- 4 × M3 × 10 mm self-tapping screws for the PCB.
- 8 × M3 × 8 mm self-tapping screws for the relay module and the buck converter.
- 5 small zip ties (up to 4 mm wide).
- Optional: 6 × 16 mm rubber grommets.

## Inside the box: layers

From the glass side forward:

1. **Back wall.** The clips are bolted to it.
2. **Wire gap, 6 mm.** It holds wires running behind the plate, and the clip bolt heads.
3. **Mount plate, 3 mm.** It slides down into slots formed by ribs on the side walls, and rests on the floor. The lid's lip stops 1 mm above it, so it can't lift out once the lid is on.
4. **Standoffs and boards.** The PCB stands 8 mm off the plate. The relay and buck converter stand 6 mm off it.
5. **Front space, about 50 mm.** This is for the parts on the boards (ESP32 on headers, relay, terminals) and for the wires running down to the cable holes in the floor.

From top to bottom on the plate:

| Zone | What goes there | Position (board's lower-right corner, seen from the front) |
|---|---|---|
| Top | PCB, 76.2 × 101.6 mm, 4-inch side upright | 5.9 mm from the right, 86 mm up |
| Gap, 12 mm | Rounded opening for wires to pass behind the plate | — |
| Middle | Relay module, 26 × 50 mm, standing up | 12 mm from the right, 24 mm up |
| Middle | Buck converter, 21 × 43 mm, standing up | 55 mm from the right, 24 mm up |
| Bottom, 20+ mm | Wire space above the cable holes | — |

Zip-tie slots go through the plate. There are two pairs between the relay and the buck converter, for wires running up and down, and three pairs along the bottom, for wires running from side to side. The tie goes in one slot, behind the plate and out the other.

**Putting it together:** screw the boards to the plate on the table, wire them, then lower the plate into the box along the slots.

## How it works

- **Clips.** Each clip is an upside-down U that sits over the top edge of the glass. One plate is bolted to the box's back, and the other reaches 35 mm down inside the tank. The top of the clip is level with the top of the box. The two clips are separate parts, so if the glass is thicker or thinner than expected you only reprint the clips. Fit the clip bolts **before** putting the mount plate in.
- **Cables.** They leave through six 16 mm holes in the **floor**, in front of the plate: pH, turbidity, temperature, pump, servo, and power (DC barrel connector). Water running down a cable drips off underneath instead of getting in. A BNC plug fits through a 16 mm hole.
- **Vents.** There are four slots high on each short side.
- **Lid.** It has a lip that drops inside the walls, and a finger notch on the front edge for lifting it.
- **Space inside.** 83 × 70 × 193 mm.

## Before printing

- **Tank height.** The box is 196 mm tall and hangs from the top edge of the glass. If the tank is shorter than that, the box will hit the table, so the tank needs to stand on something, or the box must be made shorter (`box_h`, and move the boards).
- **Measure the relay module and buck converter.** Check their size and where their mounting holes are, then change `BOARDS` in the script if needed. The defaults are a 1-channel 50 × 26 mm relay module with holes 2.5 mm from each edge, and an LM2596-size 43 × 21 mm buck converter with holes 3 mm from each edge. Many LM2596 boards have only two holes, on opposite corners; the other two posts then just hold the board flat.
- **Measure the PCB's mounting holes.** The default is 3.5 mm from each edge.
- **`glass_gap`:** the glass thickness + 0.4 mm. It's 6.4 mm by default, the same as the Feeder. If the glass is thinner, stick foam tape inside the clip.
- **Plastic rim:** check whether the tank has a plastic rim on top. If it does, the clips need a bigger gap or a different shape.

## Changing a size

The model is built by `build_component_box.py`, a script that runs inside **Autodesk Fusion**. Edit `PARAMS`, `BOARDS`, `TIES` or `PASS_THROUGH` at the top of the script. Before building anything, the script checks the layout and stops with a message if something doesn't fit. It checks that:

- every board is clear of the floor and stays on the plate
- the standoffs clear the side-wall ribs as the plate slides in
- the boards are at least 8 mm apart
- the box is deep enough

To run it, open Fusion and run this through the Fusion MCP server, or paste it into a new script under **Utilities → Scripts and Add-Ins**:

```python
import runpy

def run(_context: str):
    runpy.run_path(r"C:\path\to\Aquanode\cad\component-box\build_component_box.py")["run"]("")
```

It opens a new design with the assembled box. It also rewrites `component_box.f3d`, the files in `print/`, and the preview images.
