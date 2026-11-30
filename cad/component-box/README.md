# Component Box

This is the box for the electronics. It **hangs on the glass of the 4 × 4 inch tank** using two glass clips, which work like the hook on the Feeder's main body. It is about **112 × 103 × 98 mm**, roughly a cube. It is a little wider than the tank's 101.6 mm glass, but both clips sit on the glass.

- **Front door.** It's a plain plate with a lip on its inside that drops into the opening to seal it. The **hinges** (left side, seen from the front) and the **lock or latch** (right side) are bought hardware that you fit by hand. The left side panel keeps its front 22 mm clear for the hinge leaves.
- **Separate panels.** Every side is its own flat part: floor, back, left side, right side, top and door. They screw together, and each one prints flat without supports.
- **Layers inside.** There's a layer for the **3 × 4 inch PCB**, a layer for the **relay module and DC-DC buck converter**, and space for wires around them.
- **Vents.** Each side panel has one block of 8 slots in its middle.

The team's working copy is the Fusion file **"COMPONENT BOX EDITED"**. Changes are made there; see "Changing a size".

![Closed](preview_front.png) ![Left side](preview_left_side.png)

| Inside, top and door off | Layers, seen from the side | Panels pulled apart |
|---|---|---|
| ![Inside](preview_inside.png) | ![Layers](preview_layers.png) | ![Panels](preview_panels.png) |

![Door open](preview_open.png) ![Back, showing the clips](preview_back_clips.png)

Green is the PCB and blue is the relay and buck converter. These boards appear only in the pictures; they are not printed. In "Door open", the door is shown turned on its left front edge, where the hinges go.

**Draft:** nothing has been measured or printed yet. The relay and buck converter use the common sizes and hole positions for those modules (see "Before printing").

## Parts

`print/parts.txt` is rewritten every time the script runs. Everything prints in PLA or PETG with no supports.

| Print | Qty | Size | How it sits on the bed |
|---|---|---|---|
| `print/floor.stl` | 1 | 112 × 100 × 9 mm | As it sits in the box, standoffs up |
| `print/back.stl` | 1 | 112 × 92 × 13 mm | Outside face down |
| `print/side_left.stl` | 1 | 92 × 97 × 9 mm | Outside face down |
| `print/side_right.stl` | 1 | 92 × 97 × 9 mm | Outside face down |
| `print/top.stl` | 1 | 112 × 100 × 3 mm | As it sits on the box |
| `print/door.stl` | 1 | 112 × 98 × 9 mm | Outside face down, lip up |
| `print/glass_clip.stl` | 2 | 44 × 15 × 24 mm | On its side, with the U shape flat |

Hardware:
- 16 × M3 × 10 mm self-tapping screws to join the panels.
- Hinges for the door (left side) and a lock or latch (right side), bought and fitted by hand. The panels are 3 mm thick, so use short screws or small bolts with nuts.
- Clips: 4 × M3 × 12 mm bolts and 4 × M3 nuts. The bolt head goes inside the box, and the nut drops into a hex pocket on the clip so nothing scratches the glass.
- 4 × M3 × 12 mm self-tapping screws for the PCB.
- 8 × M3 × 8 mm self-tapping screws for the relay module and the buck converter.
- 3 small zip ties (up to 4 mm wide).
- Optional: 3 mm foam tape on the inside edge of the door for a tighter seal.

## Inside the box: layers

From the glass side forward (distance from the box's back):

| mm | Layer | What's there |
|---|---|---|
| 0–40 | **PCB layer** | The 3 × 4 in PCB on 10 mm standoffs on the back panel, with its 4-inch side along the glass, facing the door. Open the door and the screws are right in front of you. Wires can also run in the 10 mm behind the PCB. |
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
4. Fit the hinges between the left side panel and the door's left edge, then the lock or latch on the right side.

## How it works

- **Clips.** Each clip is an upside-down U that sits over the top edge of the glass. One plate is bolted to the box's back, and the other reaches 35 mm down inside the tank. The top of the clip is level with the top of the box. The two clips are 68 mm apart, so both are on the tank's 4-inch glass. They are separate parts, so if the glass is thicker or thinner than expected you only reprint the clips.
- **Seal.** The door's lip drops into the opening, close to the walls, and the door closes against the front edges of the floor, sides and top. Put foam tape there if it needs to be dust-tight.
- **Space inside.** 106 × 97 × 92 mm.

## Before printing

- **Tank height.** The box hangs 93.5 mm below the top of the glass. A 4-inch (101.6 mm) tall tank leaves about 8 mm between the box and the table.
- **Measure the relay module and buck converter.** Check their size and where their mounting holes are, then change `FLOOR_BOARDS` in the script if needed. The defaults are a 1-channel 50 × 26 mm relay module with holes 2.5 mm from each edge, and an LM2596-size 43 × 21 mm buck converter with holes 3 mm from each edge. Many LM2596 boards have only two holes, on opposite corners; the other two posts then just hold the board flat.
- **Measure the PCB's mounting holes.** The default is 3.5 mm from each edge (`BACK_BOARDS`).
- **`glass_gap`:** the glass thickness + 0.4 mm. It's 6.4 mm by default, the same as the Feeder. If the glass is thinner, stick foam tape inside the clip.
- **Plastic rim:** check whether the tank has a plastic rim on top. If it does, the clips need a bigger gap or a different shape.

## Changing a size

The model is built by `build_component_box.py`, a script that runs inside **Autodesk Fusion**. Edit `PARAMS`, `BACK_BOARDS`, `FLOOR_BOARDS` or `ANCHORS` at the top of the script. Before building anything, the script checks the layout and stops with a message if something doesn't fit. It checks that:

- both clips sit on the tank's glass
- the PCB's standoffs clear the joint blocks
- the relay and buck converter stay out of the PCB layer and off the joint blocks, and leave wire space behind the door
- the boards are at least 8 mm apart
- the vents clear the joint blocks and the hinge strip

Open **"COMPONENT BOX EDITED"** in Fusion. Then run this through the Fusion MCP server, or paste it into a new script under **Utilities → Scripts and Add-Ins**:

```python
import runpy

def run(_context: str):
    runpy.run_path(r"C:\path\to\Aquanode\cad\component-box\build_component_box.py")["update_open_document"]()
```

It replaces each part's body inside the open file, keeping the components and their colors, and doesn't save the file. Use `["run"]("")` instead to build the box in a new design. Both also rewrite `component_box.f3d`, the files in `print/`, and the preview images.

Changes made by hand in Fusion are lost when the script replaces that part, so either make changes in the script or tell whoever runs it.
