# Component Box

This is the box for the electronics. It **hangs on the glass of the 4 × 4 inch tank** using two glass clips, which work like the hook on the Feeder's main body. The **lid lifts off**. The box is about **112 × 100 × 98 mm**, roughly a cube. It is a little wider than the tank's 101.6 mm glass, but both clips sit on the glass.

Inside, there is a layer for the **3 × 4 inch PCB**, a layer for the **relay module and DC-DC buck converter**, and space for wires around them.

![Hanging on the glass](preview_front.png) ![Back, showing the clips](preview_back_clips.png)

| Inside, lid off | From above | Layers, seen from the side |
|---|---|---|
| ![Inside](preview_inside.png) | ![Top](preview_top.png) | ![Layers](preview_layers.png) |

Green is the PCB and blue is the relay and buck converter. These boards appear only in the pictures; they are not printed. In the top view, the glass side is at the bottom.

**Draft:** nothing has been measured yet. The relay and buck converter use the common sizes and hole positions for those modules (see "Before printing").

## Parts

`print/parts.txt` is rewritten every time the script runs.

| Print (PLA or PETG, no supports) | Qty | Size | How it sits on the bed |
|---|---|---|---|
| `print/box.stl` | 1 | 112 × 100 × 98 mm | Open side up |
| `print/mount_plate.stl` | 1 | 106 × 89 × 11 mm | Back face down, standoffs up |
| `print/lid.stl` | 1 | 112 × 100 × 8 mm | Top face down |
| `print/glass_clip.stl` | 2 | 44 × 15 × 24 mm | On its side, with the U shape flat |

Hardware:
- 4 × M3 × 10 mm bolts and 4 × M3 nuts for the clips. The bolt head goes inside the box, and the nut drops into a hex pocket on the clip so nothing scratches the glass.
- 4 × M3 × 10 mm self-tapping screws for the PCB.
- 8 × M3 × 8 mm self-tapping screws for the relay module and the buck converter.
- 3 small zip ties (up to 4 mm wide).
- Optional: 6 × 16 mm rubber grommets.

## Inside the box: layers

From the glass side forward (distance from the box's back):

| mm | Layer | What's there |
|---|---|---|
| 0–8 | Back | Back wall, and a 6 mm gap for the clip bolt heads and wires |
| 8–46 | **PCB layer** | The removable **mount plate**, facing the hooks. The 3 × 4 in PCB sits on it 8 mm off the plate, with its 4-inch side along the glass. This layer also leaves room for the parts on the PCB (ESP32 on headers etc.). The **cable holes** are in the floor here, so cables come up right in front of the PCB. |
| 46–54 | Wire space | Between the PCB layer and the components |
| 54–80 | **Component layer** | The **relay module** (50 × 26 mm) and the **buck converter** (43 × 21 mm) on 6 mm standoffs on the floor, side by side. Above them, there's about 60 mm of space for wires. |
| 80–98 | Wire space | A strip along the front wall with 3 zip-tie anchors on the floor |

- **Mount plate.** It slides down into slots formed by ribs on the side walls, and rests on the floor. The lid's lip stops 1 mm above it, so it can't lift out once the lid is on. Screw the PCB to the plate on the table, then drop the plate in.
- **Relay and buck converter.** They are screwed straight down into the floor standoffs from above, with the lid off.
- **Zip-tie anchors.** Each one is a small block on the floor with a tunnel. The tie goes through the tunnel and around the wire bundle on top.

## How it works

- **Clips.** Each clip is an upside-down U that sits over the top edge of the glass. One plate is bolted to the box's back, and the other reaches 35 mm down inside the tank. The top of the clip is level with the top of the box. The two clips are 68 mm apart, so both are on the tank's 4-inch glass. They are separate parts, so if the glass is thicker or thinner than expected you only reprint the clips. Fit the clip bolts **before** putting the mount plate in.
- **Cables.** They leave through six 16 mm holes in the **floor**: pH, turbidity, temperature, pump, servo, and power (DC barrel connector). Water running down a cable drips off underneath instead of getting in. A BNC plug fits through a 16 mm hole.
- **Vents.** There are four slots high on each short side.
- **Lid.** It has a lip that drops inside the walls, and a finger notch on the front edge for lifting it.
- **Space inside.** 107 × 95 × 95 mm.

## Before printing

- **Tank height.** The box hangs 93.5 mm below the top of the glass. A 4-inch (101.6 mm) tall tank leaves about 8 mm between the box and the table.
- **Measure the relay module and buck converter.** Check their size and where their mounting holes are, then change `FLOOR_BOARDS` in the script if needed. The defaults are a 1-channel 50 × 26 mm relay module with holes 2.5 mm from each edge, and an LM2596-size 43 × 21 mm buck converter with holes 3 mm from each edge. Many LM2596 boards have only two holes, on opposite corners; the other two posts then just hold the board flat.
- **Measure the PCB's mounting holes.** The default is 3.5 mm from each edge (`PLATE_BOARDS`).
- **`glass_gap`:** the glass thickness + 0.4 mm. It's 6.4 mm by default, the same as the Feeder. If the glass is thinner, stick foam tape inside the clip.
- **Plastic rim:** check whether the tank has a plastic rim on top. If it does, the clips need a bigger gap or a different shape.

## Changing a size

The model is built by `build_component_box.py`, a script that runs inside **Autodesk Fusion**. Edit `PARAMS`, `PLATE_BOARDS`, `FLOOR_BOARDS` or `ANCHORS` at the top of the script. Before building anything, the script checks the layout and stops with a message if something doesn't fit. It checks that:

- both clips sit on the tank's glass
- the PCB's standoffs clear the side-wall ribs
- the relay and buck converter stay out of the PCB layer, off the cable holes, and leave wire space at the front
- the boards are at least 8 mm apart

To run it, open Fusion and run this through the Fusion MCP server, or paste it into a new script under **Utilities → Scripts and Add-Ins**:

```python
import runpy

def run(_context: str):
    runpy.run_path(r"C:\path\to\Aquanode\cad\component-box\build_component_box.py")["run"]("")
```

It opens a new design with the assembled box. It also rewrites `component_box.f3d`, the files in `print/`, and the preview images.
