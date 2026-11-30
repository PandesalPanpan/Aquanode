# Component Box

This is the box for the electronics. It **hangs on the glass of the 4 × 4 inch tank** using two glass clips, which work like the hook on the Feeder's main body. It is about **112 × 103 × 98 mm**, roughly a cube. It is a little wider than the tank's 101.6 mm glass, but both clips sit on the glass.

- **Front door.** It swings open on a hinge on the left side (seen from the front). A lip on its inside drops into the opening to seal it. A **slide bolt** on the top holds it shut, and a pin through the bolt locks it.
- **Separate panels.** Every side is its own flat part: floor, back, left side, right side, top and door. They screw together, and each one prints flat without supports.
- **Layers inside.** There's a layer for the **3 × 4 inch PCB**, a layer for the **relay module and DC-DC buck converter**, and space for wires around them.

![Closed](preview_front.png) ![Door open](preview_open.png)

| Inside, top and door off | Layers, seen from the side | Panels pulled apart |
|---|---|---|
| ![Inside](preview_inside.png) | ![Layers](preview_layers.png) | ![Panels](preview_panels.png) |

![Back, showing the clips](preview_back_clips.png)

Green is the PCB and blue is the relay and buck converter. These boards appear only in the pictures; they are not printed.

**Draft:** nothing has been measured or printed yet. The relay and buck converter use the common sizes and hole positions for those modules (see "Before printing").

## Parts

`print/parts.txt` is rewritten every time the script runs. Everything prints in PLA or PETG with no supports.

| Print | Qty | Size | How it sits on the bed |
|---|---|---|---|
| `print/floor.stl` | 1 | 112 × 100 × 9 mm | As it sits in the box, standoffs up |
| `print/back.stl` | 1 | 112 × 92 × 13 mm | Outside face down |
| `print/side_left_hinge.stl` | 1 | 92 × 97 × 9 mm | Outside face down |
| `print/side_right.stl` | 1 | 92 × 97 × 9 mm | Outside face down |
| `print/top.stl` | 1 | 112 × 100 × 10 mm | As it sits on the box, bolt guides up |
| `print/door.stl` | 1 | 112 × 108 × 10 mm | Outside face down, lip up |
| `print/slide_bolt.stl` | 1 | 8 × 46 × 12 mm | Flat, handle up |
| `print/glass_clip.stl` | 2 | 44 × 15 × 24 mm | On its side, with the U shape flat |

Hardware:
- 16 × M3 × 10 mm self-tapping screws to join the panels.
- Hinge pin: 1 × M3 threaded rod, 104 mm, with 2 M3 nuts (or a 3 mm metal rod).
- Lock pin: 1 × M3 × 12 mm screw (or a small padlock with a shackle up to 3 mm thick).
- Clips: 4 × M3 × 12 mm bolts and 4 × M3 nuts. The bolt head goes inside the box, and the nut drops into a hex pocket on the clip so nothing scratches the glass.
- 4 × M3 × 12 mm self-tapping screws for the PCB.
- 8 × M3 × 8 mm self-tapping screws for the relay module and the buck converter.
- 3 small zip ties (up to 4 mm wide).
- Optional: 6 × 16 mm rubber grommets, and 3 mm foam tape on the inside edge of the door for a tighter seal.

## The door

- **Hinge.** Knuckles on the left side panel and on the door fit together. The left panel has the 1st, 3rd and 5th knuckles, and the door has the 2nd and 4th. The pin goes up through the floor, all the knuckles and the top, with a nut at each end. The door opens to at least 110°.
- **Seal.** A 6 mm lip on the inside of the door drops into the opening, close to the walls, like the old lid's lip. The door's edge closes against the front edges of the floor, the sides and the top. Put foam tape there if it needs to be dust-tight.
- **Closing and locking.** The slide bolt runs in two guides on the top. Pushed forward, its front end goes through a tab on the top of the door and holds the door shut. To lock it, put the lock pin down through the hole in the front guide and the bolt; then the bolt can't slide back. To open the door, pull the pin, slide the bolt back 7 mm, and use the finger notch on the right edge of the door.

## Inside the box: layers

From the glass side forward (distance from the box's back):

| mm | Layer | What's there |
|---|---|---|
| 0–40 | **PCB layer** | The 3 × 4 in PCB on 10 mm standoffs on the back panel, with its 4-inch side along the glass, facing the door. Open the door and the screws are right in front of you. Wires can also run in the 10 mm behind the PCB. The **cable holes** are in the floor here, so the cables come up right in front of the PCB. |
| 40–54 | Wire space | Between the PCB and the components |
| 54–80 | **Component layer** | The **relay module** (50 × 26 mm) and the **buck converter** (43 × 21 mm) on 6 mm standoffs on the floor, side by side. Above them, there's about 75 mm of space for wires. |
| 80–94 | Wire space | Behind the door, with 3 zip-tie anchors on the floor |
| 94–103 | Door | The lip drops 6 mm into the opening |

## Putting it together

1. Bolt the two glass clips to the back panel first, because the bolt heads end up behind the PCB.
2. Screw the PCB to the back panel, and the relay module and the buck converter to the floor.
3. Join the panels. Each joint is an M3 self-tapping screw through one panel into a small block on the other:
   - floor to the back and both sides, screws from below
   - back to both sides, screws from behind
   - top to the back and both sides, screws from above
4. Fit the door. Hold its knuckles between the left panel's knuckles, then push the hinge pin up through the floor, the knuckles and the top, and put a nut on each end.
5. Slide the bolt into its guides from behind, handle last.

## How it works

- **Clips.** Each clip is an upside-down U that sits over the top edge of the glass. One plate is bolted to the box's back, and the other reaches 35 mm down inside the tank. The top of the clip is level with the top of the box. The two clips are 68 mm apart, so both are on the tank's 4-inch glass. They are separate parts, so if the glass is thicker or thinner than expected you only reprint the clips.
- **Cables.** They leave through six 16 mm holes in the **floor**: pH, turbidity, temperature, pump, servo, and power (DC barrel connector). Water running down a cable drips off underneath instead of getting in. A BNC plug fits through a 16 mm hole.
- **Vents.** There are four slots on each side panel.
- **Space inside.** 106 × 97 × 92 mm.

## Before printing

- **Tank height.** The box hangs 93.5 mm below the top of the glass. A 4-inch (101.6 mm) tall tank leaves about 8 mm between the box and the table.
- **Measure the relay module and buck converter.** Check their size and where their mounting holes are, then change `FLOOR_BOARDS` in the script if needed. The defaults are a 1-channel 50 × 26 mm relay module with holes 2.5 mm from each edge, and an LM2596-size 43 × 21 mm buck converter with holes 3 mm from each edge. Many LM2596 boards have only two holes, on opposite corners; the other two posts then just hold the board flat.
- **Measure the PCB's mounting holes.** The default is 3.5 mm from each edge (`BACK_BOARDS`).
- **`glass_gap`:** the glass thickness + 0.4 mm. It's 6.4 mm by default, the same as the Feeder. If the glass is thinner, stick foam tape inside the clip.
- **Plastic rim:** check whether the tank has a plastic rim on top. If it does, the clips need a bigger gap or a different shape.
- **Hinge fit.** The knuckles have a 0.4 mm gap between them and the pin hole is 3.4 mm. If your printer makes them too tight, raise `knuckle_gap` or `pin_d`.

## Changing a size

The model is built by `build_component_box.py`, a script that runs inside **Autodesk Fusion**. Edit `PARAMS`, `BACK_BOARDS`, `FLOOR_BOARDS` or `ANCHORS` at the top of the script. Before building anything, the script checks the layout and stops with a message if something doesn't fit. It checks that:

- both clips sit on the tank's glass
- the PCB's standoffs clear the joint blocks
- the relay and buck converter stay out of the PCB layer, off the cable holes and joint blocks, and leave wire space behind the door
- the boards are at least 8 mm apart
- the slide bolt clears the door when it's pulled back

To run it, open Fusion and run this through the Fusion MCP server, or paste it into a new script under **Utilities → Scripts and Add-Ins**:

```python
import runpy

def run(_context: str):
    runpy.run_path(r"C:\path\to\Aquanode\cad\component-box\build_component_box.py")["run"]("")
```

It opens a new design with the assembled box. It also rewrites `component_box.f3d`, the files in `print/`, and the preview images.
