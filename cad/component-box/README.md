# Component Box

This is the box for the electronics. It **hangs on the glass of the 4 × 4 inch tank** using two glass clips, which work like the hook on the Feeder's main body. It is about **124 × 90 × 112 mm** (wide × deep × tall): the size that fits the 3.5 × 4 inch PCB, the 2-channel relay module and the LM2596 buck converter with its display. It is wider than the tank's 101.6 mm glass (11 mm past each side), but both clips sit on the glass.

- **Front door.** A flat 124 × 112 × 3 mm door covers the whole front. It hangs on two bought butt hinges on the left side (seen from the front), 20 mm and 92 mm up, and a bought magnetic cabinet catch holds it shut on the right side (a hook and eye fits the same spot). Both side panels keep their front 18 mm clear for them. The hinges, the catch and its strike plate are **yellow placeholders** named `PLACEHOLDER …` in Fusion: they only show where the real parts go and are not printed. Hide the door and the placeholders when you only want the box (for example before exporting to Creality).
- **Separate panels.** Every side is its own flat part: floor, back, left side, right side, top and door, plus a small fan holder. They screw together, and each one prints flat without supports.
- **Layers inside.** There's a layer for the **3.5 × 4 inch PCB**, a layer for the **relay module and DC-DC buck converter**, and space for wires around them.
- **Vents.** Each side panel has 6 slots, 27 mm long, high on the panel (75–102 mm up).
- **Sensor wire hole.** The top has one plain 11.2 mm hole near its back-left corner (seen from the front), the same size as the power jack's hole, for all the sensor wires to leave the box. Change `TOP_HOLES` in the script to move it or add more.
- **Power jack.** The **right side panel** (seen from the front) has a hole for a DC power jack, a little below its vent slots: a female 5.5 × 2.1 mm barrel jack with a green screw terminal. The jack goes in from inside, with its round nose out through an 11.2 mm hole (centred 45 mm from the back and 54 mm up, beside the buck converter), and its body sits in a 15.6 × 11.6 mm sleeve, 7 mm deep, on the inside of the panel. A drop of hot glue holds it.
- **Fan.** A **40 mm DC fan** (4010: 40 × 40 × 10 mm) sits **outside** the left side panel (seen from the front), under the slots, in a fan holder that sticks out 13 mm. It's outside because inside there's no room next to the PCB. Its wire leaves through a notch low in the holder's front wall and goes into the box through a 5 mm hole just in front of it, next to the boards on the floor.

The team's working copy is the Fusion file **"COMPONENT BOX EDITED"**. Changes are made there; see "Changing a size".

![Closed](preview_front.png) ![Left side](preview_left_side.png)

| Inside, top off | Layers, seen from the side | Panels pulled apart |
|---|---|---|
| ![Inside](preview_inside.png) | ![Layers](preview_layers.png) | ![Panels](preview_panels.png) |

![Back, showing the clips](preview_back_clips.png)

Green is the PCB, blue is the relay and buck converter, black is the fan, and yellow are the door's hinges and catch. These boards appear only in the pictures; they are not printed.

> ⚠️ **NOT FINAL: the buck converter's size** (66 × 36 mm, from sellers' listings). It is **red** in the pictures; measure it before printing. The relay module is measured (1.6 × 1.6 in, 40.6 mm), the PCB is 3.5 × 4 in, and the clips' 4.6 mm glass gap is the Feeder's, which fits the tank.
>
> **Drill-yourself mounting.** The relay module and buck converter sit on printed posts (6 mm tall, 8 mm wide), and the PCB on four **rounded L-shaped corner supports** (10 mm tall, each arm 14 mm long and 7 mm wide along the board's edges, with round arm ends; both corners of the L stay square), all **solid: no hole**. They're where the boards' holes are expected, and each board's outline is engraved around them (1 mm wide, 0.6 mm deep). Set the board on its outline, mark where its holes land on the posts, drill 2.5 mm, and use M3 self-tapping screws (12 mm for the PCB, 8 mm for the modules).

## Parts

`print/parts.txt` is rewritten every time the script runs. Everything prints in PLA or PETG with no supports.

| Print | Qty | Size | How it sits on the bed |
|---|---|---|---|
| `print/floor.stl` | 1 | 124 × 90 × 9 mm | As it sits in the box, posts up |
| `print/back.stl` | 1 | 124 × 106 × 13 mm | Outside face down |
| `print/side_left.stl` | 1 | 106 × 87 × 9 mm | Outside face down |
| `print/side_right.stl` | 1 | 106 × 87 × 10 mm | Outside face down, jack sleeve up |
| `print/top.stl` | 1 | 124 × 90 × 3 mm | Outside face down |
| `print/fan_holder.stl` | 1 | 44 × 44 × 13 mm | Plate down, open side up |
| `print/glass_clip.stl` | 2 | 54 × 14 × 24 mm | On its side, with the U shape flat |
| `print/door.stl` | 1 | 124 × 112 × 3 mm | Flat |
| `print/clip_screw.stl` | 4 | 6 × 6 × 10 mm | Head down (or buy metal ones) |
| `print/clip_washer.stl` | 4 | 7 × 7 × 0.5 mm | Flat (or buy metal ones) |
| `print/joint_screw_m3x8.stl` | 12 | 6 × 6 × 10 mm | Head down (or buy metal ones) |
| `print/joint_screw_m3x6.stl` | 4 | 6 × 6 × 8 mm | Head down (or buy metal ones) |

Hardware:
- 16 pan head self-tapping screws to join the panels: 12 × M3 × 8 mm, plus 4 × M3 × 6 mm for the top into the side panels (those blocks are shorter so they stay above the PCB). Each one ends at least 1 mm short of the bottom of its pilot hole, so it never bottoms out or pokes through its block; don't use longer ones. They're modeled beside the box as `Joint Screw 01–16`, one component each, and exported as `print/joint_screw_m3x8` and `print/joint_screw_m3x6`. If you move them in Fusion, the script keeps them where you put them.
- Door: 2 small butt hinges (about 25 mm long, 14 mm leaves) and 1 small magnetic cabinet catch (about 12 × 13 × 30 mm) with its strike plate. Check the real parts against the yellow placeholders. The panels are 3 mm thick, so use short screws or M2 bolts with nuts for the hinges, and glue or screw the catch.
- Fan: one 40 mm DC fan (4010) and 4 × M3 × 16 mm self-tapping screws. They go through the fan and the holder into the side panel.
- Clips: 4 × M3 × 8 mm pan head self-tapping screws and 4 × M3 washers, **no nut**. Each screw goes in from inside the box, through its washer and the back panel, into a blind 2.5 mm pilot hole in the clip, so there's nothing to fit in the glass gap and the clip's glass side stays solid. **Don't use longer screws**: an 8 mm screw goes 4.5 mm into the clip and ends 1 mm short of the bottom of its pilot hole, with another 1 mm of solid plastic before the clip's glass side (2 mm from the tip to the glass gap). That's why the clip's plate against the box is 6.5 mm thick (the rest of the clip is 4.5 mm). The screws (with M3 threads) and washers are modeled beside the box as `Clip Screw 1–4` and `Clip Washer 1–4`, one component each, and exported as `print/clip_screw` and `print/clip_washer`. Metal screws are much stronger than printed ones.
- 4 × M3 × 12 mm self-tapping screws for the PCB.
- 8 × M3 × 8 mm self-tapping screws for the relay module and the buck converter.

## Inside the box: layers

From the glass side forward (distance from the box's back):

| mm | Layer | What's there |
|---|---|---|
| 0–35 | **PCB layer** | The 3.5 × 4 in PCB (101.6 × 88.9 mm) on 10 mm solid L-shaped corner supports on the back panel (drill yourself), with its 4-inch side along the glass, facing the front. There's 20 mm of room for the parts on the PCB. Its screws are reached through the open front. Wires can also run in the 10 mm behind the PCB. |
| 36–77 | **Component layer** | The **2-channel relay module** (40.6 × 40.6 mm, screw terminals facing the front) and the **LM2596 buck converter with display** (66 × 36 mm, NOT FINAL) on 6 mm solid posts on the floor (drill yourself), side by side, right in front of the PCB's parts. The buck's screw terminals at its two ends have about 5 mm of room each: connect its wires before screwing it down. Above the boards, there's about 75 mm of space for wires. |
| 62–72 | Wire space | Along the open front. The team adds its own wire holders after printing. |

## Putting it together

1. Screw the two glass clips to the back panel first (from inside the box, washer under each screw head), because the screw heads end up behind the PCB.
2. Drill the board holes (see "Drill-yourself mounting" above), then screw the PCB to the back panel, and the relay module and the buck converter to the floor. Connect the buck converter's wires first.
3. Join the panels. Every joint screw goes in from **outside**: through a 3.5 mm hole in one panel (a little loose, since printed holes come out a bit small) into a 2.5 mm pilot hole in a small block on the inside of the next panel. Nothing has to be reached from inside, so the top can go on last:
   - floor to the back and both sides, screws from below
   - back to both sides, screws from behind
   - top to the back and both sides, screws from above
4. Put the fan in the fan holder and screw both to the outside of the left side panel, with the fan's wire through the notch in the holder's front wall and the hole next to it. Keep the hinge leaf clear of that hole. Turn the fan so it blows air out of the box; cool air then comes in through the vents.
5. Fit the door: the hinges on the left side panel's front strip and the door's front, the magnetic catch inside on the right side panel's front strip, and its strike plate on the door's inside face.

## How it works

- **Clips.** Each clip is an upside-down U that sits over the top edge of the glass. One plate is screwed to the box's back, reaching 50 mm down from the top of the glass, and the other reaches 50 mm down inside the tank. The clips sit 10 mm below the top of the box, so the box's top stands 14.5 mm above the glass and the plant container can rest partly on it. The two clips are 56 mm apart, so both are on the tank's 4-inch glass. They are separate parts, so if the glass is thicker or thinner than expected you only reprint the clips.
- **Space inside.** 106 × 72 × 92 mm.

## Before printing

- **Tank height.** The box hangs 97.5 mm below the top of the glass. A 4-inch (101.6 mm) tall tank leaves only about 4 mm between the box and the table. If the tank sits on a mat or has a rim at the bottom, raise the box (`box_drop`).
- **Measure the buck converter.** Its size (66 × 36 mm) comes from sellers' listings; change `FLOOR_BOARDS` in the script if yours differs. The boards' holes are drilled to match the real boards, so no hole positions need measuring.
- **Measure the power jack.** Measure the round nose's diameter and the body's width and thickness, then change `jack_nose_d` and `jack_body` (each about 0.5 mm bigger than the part).
- **Measure the PCB's mounting holes.** The default is 3.5 mm from each edge (`BACK_BOARDS`).
- **`glass_gap`:** 4.6 mm, the same gap as the Feeder's printed main body (`Main_Body-FINAL`), which was tried on the tank's glass and fits well. Change it only if the box goes on different glass.
- **Plastic rim:** check whether the tank has a plastic rim on top. If it does, the clips need a bigger gap or a different shape.

## Changing a size

The model is built by `build_component_box.py`, a script that runs inside **Autodesk Fusion**. Edit `PARAMS`, `BACK_BOARDS`, `FLOOR_BOARDS` or `ANCHORS` (zip-tie anchors on the floor, none for now) at the top of the script. Set `fan_on_left` to `False` to put the fan on the right side instead. Before building anything, the script checks the layout and stops with a message if something doesn't fit. It checks that:

- both clips sit on the tank's glass
- the PCB's posts clear the joint blocks, and the PCB can slide in from the front past the side panels' blocks
- the relay and buck converter stay out of the PCB layer and off the joint blocks, and leave wire space at the front
- the boards are at least 8 mm apart
- the vents, the fan holder and the fan's wire hole clear the joint blocks and the front strip

Open **"COMPONENT BOX EDITED"** in Fusion. Then run this through the Fusion MCP server, or paste it into a new script under **Utilities → Scripts and Add-Ins**:

```python
import runpy

def run(_context: str):
    runpy.run_path(r"C:\path\to\Aquanode\cad\component-box\build_component_box.py")["update_open_document"]()
```

It replaces each part's body inside the open file, keeping the components and their colors, and doesn't save the file. Use `["run"]("")` instead to build the box in a new design. Both also rewrite `component_box.f3d`, the files in `print/`, and the preview images.

Changes made by hand in Fusion are lost when the script replaces that part, so either make changes in the script or tell whoever runs it.
