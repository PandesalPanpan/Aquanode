# Component Box

This is the box for the electronics. It **hangs on the tank's long glass wall** using two glass clips, which work like the hook on the Feeder's main body. The **lid lifts off**. The tank is about 400 × 200 mm and 350–400 mm tall.

Inside, the back wall has **raised mounts** for the main **3 × 4 inch PCB**, and separate mounts for the **relay module** and the **DC-DC buck converter**. There is free space around all of them for wires.

![Hanging on the glass](preview_front.png) ![Back, showing the clips](preview_back_clips.png)

![Inside, front half cut away](preview_inside.png)

**Draft:** nothing has been measured yet. The sizes and hole positions of the relay and buck converter are the common ones for those modules (see "Before printing").

## Parts

`print/parts.txt` is rewritten every time the script runs.

| Print (PLA or PETG, no supports) | Qty | Size | How it sits on the bed |
|---|---|---|---|
| `print/box.stl` | 1 | 205 × 75 × 130 mm | Open side up |
| `print/lid.stl` | 1 | 205 × 75 × 8 mm | Top face down |
| `print/glass_clip.stl` | 2 | 44 × 15 × 24 mm | On its side, with the U shape flat |

The box is 205 mm long, so it needs a print bed of at least 210 mm (a 220 × 220 mm Creality bed is fine).

Hardware:
- 4 × M3 × 10 mm bolts and 4 × M3 nuts for the clips. The bolt head goes inside the box, and the nut drops into a hex pocket on the clip so nothing scratches the glass.
- 4 × M3 × 8 mm self-tapping screws for the PCB.
- 4 × M3 × 6 mm self-tapping screws for the relay module, and up to 4 more for the buck converter.
- 5 small zip ties (up to 4 mm wide) for the wire anchors.
- Optional: 6 × 16 mm rubber grommets.

## Inside the box

Seen from the front, with the lid off. X = 0 is the box's right end:

| Mount | Board size | Position (board's lower-right corner) | Height off the wall |
|---|---|---|---|
| Main PCB | 101.6 × 76.2 mm (4 × 3 in), landscape | 26 mm from the right, 30 mm up | 10 mm |
| Relay module | 26 × 50 mm, standing up | 148 mm from the right, 62 mm up | 6 mm |
| Buck converter | 43 × 21 mm, lying flat | 141 mm from the right, 30 mm up | 6 mm |

- **Standoffs.** Each board sits on four square posts with a 2.5 mm pilot hole for an M3 self-tapping screw. The PCB stands 10 mm off the wall, so there is room behind it for solder joints and wires. The relay and buck converter stand 6 mm off the wall. Each post has a 45° support underneath, so the box prints without supports.
- **Space for wires.**
  - There are 20+ mm between the floor and the lowest board, so the cables coming up through the floor holes can bend.
  - A 13 mm channel runs between the PCB and the relay/buck column.
  - About 35 mm is left in front of the boards.
  - The relay and buck converter are 11 mm apart.
- **Zip-tie anchors.** There are two in the channel between the PCB and the modules, for wires running up and down. Three more run along the bottom, for wires running from side to side.
- The clip bolts (top corners of the back wall) are kept clear of all boards.

## How it works

- **Clips.** Each clip is an upside-down U that sits over the top edge of the glass. One plate is bolted to the box's back, and the other reaches 35 mm down inside the tank. The top of the clip is level with the top of the box. The two clips are separate parts, so if the glass is thicker or thinner than expected you only reprint the clips.
- **Cables.** They leave through six 16 mm holes in the **floor**: pH, turbidity, temperature, pump, servo, and USB/power (the DC barrel connector). Water running down a cable drips off underneath instead of getting in. A BNC plug fits through a 16 mm hole.
- **Vents.** There are four slots high on each short side.
- **Lid.** It has a lip that drops inside the walls, and a finger notch on the front edge for lifting it.
- **Space inside.** 200 × 70 × 127 mm.

## Before printing

- **Measure the relay module and buck converter.** Check their size and where their mounting holes are, then change `BOARDS` in the script if needed. The defaults are a 1-channel 50 × 26 mm relay module with holes 2.5 mm from each edge, and an LM2596-size 43 × 21 mm buck converter with holes 3 mm from each edge. Many LM2596 boards have only two holes, on opposite corners; the other two posts then just hold the board flat.
- **Measure the PCB's mounting holes.** The default is 3.5 mm from each edge.
- **`glass_gap`:** the glass thickness + 0.4 mm. It's 6.4 mm by default, the same as the Feeder. If the glass is thinner, stick foam tape inside the clip.
- **Plastic rim:** check whether the tank has a plastic rim on top. If it does, the clips need a bigger gap or a different shape.

## Changing a size

The model is built by `build_component_box.py`, a script that runs inside **Autodesk Fusion**. Edit `PARAMS`, `BOARDS` or `ANCHORS` at the top of the script. The script checks that every board fits, clears the floor, the lid and the clip bolts, and keeps 8 mm from the other boards. If something doesn't fit, it stops and says why.

To run it, open Fusion and run this through the Fusion MCP server, or paste it into a new script under **Utilities → Scripts and Add-Ins**:

```python
import runpy

def run(_context: str):
    runpy.run_path(r"C:\path\to\Aquanode\cad\component-box\build_component_box.py")["run"]("")
```

It opens a new design with the assembled box. It also rewrites `component_box.f3d`, the files in `print/`, and the three preview images.
