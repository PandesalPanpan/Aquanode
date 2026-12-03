# Component Box

This is the box for the electronics. It **hangs on the glass of the 4 × 4 inch tank** on two glass clips, which work like the hook on the Feeder's main body. The box is **124 × 90 × 112 mm** (wide × deep × tall), or 93 mm deep with its door. That's the size that fits the 3.5 × 4 inch PCB, the 2-channel relay module and the LM2596 buck converter with its display. It's wider than the tank's 101.6 mm glass (11 mm past each side), but both clips sit on the glass. The clips hold the box's top 14.5 mm above the glass, so the plant container can rest partly on it.

The pictures show the current model in **"COMPONENT BOX EDITED"**, including the team's hand edits (3 December 2026).

![Closed, from the front](preview_front.png) ![Door open](preview_door_open.png)

| Left side: fan and hinges | Back: the glass clips | Inside, top and door off |
|---|---|---|
| ![Left side](preview_left_side.png) | ![Back](preview_back_clips.png) | ![Inside](preview_inside.png) |

| Layers, seen from the side | Panels pulled apart | Screws and washers (reference only) |
|---|---|---|
| ![Layers](preview_layers.png) | ![Panels](preview_panels.png) | ![Hardware](preview_hardware.png) |

The pictures use these colours:
- **green:** the PCB, with the room for its parts in **orange**
- **blue:** the relay module
- **red:** the buck converter, whose size is NOT FINAL
- **black:** the fan
- **yellow:** bought hardware: the door's hinges and catch, and the modeled screws and washers (reference only; the real ones are metal)

The boards and the fan appear only in the pictures; they're not printed.

## What it is

- **Separate flat panels.** The floor, back, left side, right side, top and door are separate parts, plus a small fan holder and two glass clips. Each one prints flat without supports. The panels screw together from outside (see "Putting it together"), into small joint blocks on the inside of the next panel. The blocks are 10–11 mm tall; the side panels' blocks are 11 mm at the floor and under the top.
- **Front door.** A 124 × 112 × 3 mm door covers the whole front.
  - Its inside face has a 3 mm thick **inner layer** that fits into the box's opening, like a cabinet door or the old lid, so the door closes properly. It's 0.5 mm smaller than the opening all round, with its corners notched around the joint blocks. The door is 6 mm thick there.
  - It hangs on two bought butt hinges on the left side (seen from the front), 20 mm and 92 mm up.
  - A bought magnetic cabinet catch holds it shut on the right side. A hook and eye fits the same spot.
  - Both side panels keep their front 18 mm clear for the hinges and the catch.
  - The hinges, the catch and its strike plate are yellow placeholders named `PLACEHOLDER …` in Fusion. They only show where the real parts go. The catch sits 3 mm further back than the box's front, so its strike plate lands on the inner layer's face. The catch and strike plate placeholders are hidden in Fusion; turn them on to see them.
- **Layers inside.** There's a layer for the **3.5 × 4 inch PCB** on the back panel and a layer for the **relay module and buck converter** on the floor, with space for wires around them (see "Inside the box").
- **Vents.** Each side panel has 6 slots, 3 × 27 mm, high on the panel (75–102 mm up).
- **Fan.** A **40 mm DC fan** (4010: 40 × 40 × 10 mm) sits **outside** the left side panel, under the slots, in a fan holder that sticks out 13 mm. It's outside because there's no room inside next to the PCB. Its wire leaves through a notch low in the holder's front wall and goes into the box through a 5 mm hole just in front of it.
- **Power jack.** The **right side panel** has a square 10.9 × 8.4 mm hole for a DC power jack, 45 mm from the back and 54 mm up, a little below the vents.
  - It's a female 5.5 × 2.1 mm barrel jack with a green screw terminal.
  - Its square body, the widest part (about 14 × 13 mm from typical specs online), fits **tightly** in the 14.2 × 13.2 mm square guide sleeve, 7 mm deep, on the inside of the panel. A ruler measurement of the team's jack gave about 0.5 × 0.4 in (12.7 × 10.2 mm), which would be loose in this guide, so measure yours with calipers before printing. The hole through the panel is smaller (10.9 × 8.4 mm) for the jack's narrower ribbed part, which leaves a ledge all round that the square body rests against, so plugging in can't push the jack out. If the ribbed part doesn't fit, file the hole; if the body is loose in the guide, add a drop of hot glue.
- **Sensor wire hole.** The top has one plain 11.2 mm hole near its back-left corner (99 mm from the right end, 31 mm from the back), the size of the power jack's round nose. All the sensor wires leave the box through it. Change `TOP_HOLES` in the script to move it or add more.
- **Glass clips.** Each clip is an upside-down U over the top edge of the glass.
  - One plate is screwed to the box's back and reaches 50 mm down from the top of the glass. The other plate reaches 50 mm down inside the tank.
  - The glass gap is 4.6 mm, the same as the Feeder's main body.
  - The clips are 56 mm apart, so both sit on the tank's 4-inch glass.
  - They're separate parts, so if the glass is thicker or thinner than expected, you only reprint the clips.

The team's working copy is the Fusion file **"COMPONENT BOX EDITED"**. Changes are made there; see "Changing a size".

> ⚠️ **NOT FINAL: the buck converter's size** (66 × 36 mm, from sellers' listings). It is **red** in the pictures; measure it before printing. The relay module is measured (1.6 × 1.6 in, 40.6 mm) and the PCB is 3.5 × 4 in.
>
> **Drill-yourself mounting.** None of the board supports has a hole; you drill them to match your boards.
> - The relay module and the buck converter sit on solid printed posts, 12 mm tall and 8 mm wide.
> - The PCB sits on four solid L-shaped corner supports, 10 mm tall. Each arm is 14 mm long and 7 mm wide, runs along the board's edge and has a round end.
> - The supports are where the boards' holes are expected, and each board's outline is engraved around them (1 mm wide, 0.6 mm deep).
> - Set each board on its outline, mark where its holes land on the supports, and drill 2.5 mm. Use M3 self-tapping screws: 12 mm for the PCB and for the modules.

## Parts

`print/parts.txt` is rewritten every time the script runs. Everything prints in PLA or PETG with no supports. To print only the box, hide the door, the `PLACEHOLDER` parts and the loose screws and washers in Fusion before exporting, or use the files in `print/`.

| Print | Qty | Size | How it sits on the bed |
|---|---|---|---|
| `print/floor.stl` | 1 | 124 × 90 × 15 mm | As it sits in the box, posts up |
| `print/back.stl` | 1 | 124 × 106 × 13 mm | Outside face down |
| `print/side_left.stl` | 1 | 106 × 87 × 9 mm | Outside face down |
| `print/side_right.stl` | 1 | 106 × 87 × 10 mm | Outside face down, jack sleeve up |
| `print/top.stl` | 1 | 124 × 90 × 3 mm | Outside face down |
| `print/door.stl` | 1 | 124 × 112 × 6 mm | Outside face down, inner layer up |
| `print/fan_holder.stl` | 1 | 44 × 44 × 13 mm | Plate down, open side up |
| `print/glass_clip.stl` | 2 | 54 × 16 × 24 mm | On its side, with the U shape flat |

**The screws and washers aren't printed.** The team uses real metal screws and washers it already has. The ones modeled beside the box only show their size and where they go.

### Hardware

All the screws are **M3 pan head self-tapping screws** (5.6 mm head, 2.4 mm tall), and none of them needs a nut. Each one ends at least 1 mm short of the bottom of its pilot hole, so it never bottoms out or pokes through. **Don't use longer screws.**

**Every screw hole is printed undersize, so you drill it out to suit the screws you buy.** The panel joints and the clips are printed tight: the holes a screw passes through are 2 mm, and the pilot holes it bites into are 1.5 mm. The fan's screw holes are 2 mm. For M3 self-tapping screws, drill the through holes 3.2–3.5 mm and the pilot holes 2.5 mm. Don't drill a pilot hole deeper than it already is, especially in the clips, whose pilot holes stop short of the glass side.

| What | Qty | Where it goes |
|---|---|---|
| M3 × 8 mm screw | 12 | Joins the panels: floor, back, and the top into the back panel |
| M3 × 6 mm screw | 4 | Joins the top to the side panels, whose blocks under the top have shallower pilot holes (4 mm) |
| M3 × 8 mm screw + M3 washer | 4 + 4 | Clips. Each goes from inside the box, through its washer and the back panel, into a blind pilot hole in the clip (printed 1.5 mm, drilled to 2.5 mm for M3). It goes 4.5 mm into the clip and stops 1 mm short of the bottom of its pilot hole, with another 1 mm of solid plastic before the clip's glass side. Nothing reaches into the glass gap, and nothing has to fit inside it. That's why the clip's plate against the box is 6.5 mm thick; the rest of the clip is 4.5 mm. |
| M3 × 12 mm screw | 4 | The PCB, into its corner supports (drill yourself) |
| M3 × 12 mm screw | 8 | The relay module and the buck converter, into their 12 mm posts (drill yourself) |
| M3 × 16 mm screw | 4 | Through the fan and the fan holder into the left side panel |
| Small butt hinge | 2 | The door, on the left (about 25 mm long, 14 mm leaves). The panels are 3 mm thick, so use short screws, or M2 bolts with nuts. |
| Small magnetic cabinet catch with its strike plate | 1 | The door, on the right (about 12 × 13 × 30 mm). Glue or screw it. |
| 40 mm DC fan (4010) | 1 | In the fan holder |

The joint screws, clip screws and washers are modeled **beside the box** in Fusion: `Joint Screw 01–16`, `Clip Screw 1–4` and `Clip Washer 1–4`, one component each, for reference only: the real ones are metal. They're hidden in Fusion; turn them on to see them. If you move them, the script keeps them where you put them. The hinge and catch sizes are typical; check the real parts against the yellow placeholders.

## Inside the box

Measured from the box's back (the glass side) towards the door. The inside is 118 × 87 × 106 mm.

| mm | Layer | What's there |
|---|---|---|
| 0–35 | **PCB layer** | The 3.5 × 4 in PCB (101.6 × 88.9 mm) on its 10 mm corner supports on the back panel, with its 4-inch side along the glass and its parts facing the door. There's 20 mm of room for the parts on the PCB. Its screws are reached through the door. Wires can also run in the 10 mm behind the PCB. |
| 35–36 | Wire space | Between the PCB's parts and the boards on the floor. |
| 36–77 | **Component layer** | The **2-channel relay module** (40.6 × 40.6 mm, screw terminals facing the door) and the **LM2596 buck converter with display** (66 × 36 mm, NOT FINAL), side by side on 12 mm posts on the floor. The buck's screw terminals at its two ends have about 5 mm of room each, so connect its wires before screwing it down. Above the boards there's about 75 mm of space for wires. |
| 77–87 | Wire space | Along the front, behind the door. The team adds its own wire holders after printing. |

## Putting it together

1. Screw the two glass clips to the back panel first, from inside the box with a washer under each screw head. The screw heads end up behind the PCB, so this comes first.
2. Drill the board holes (see "Drill-yourself mounting" above). Then screw the PCB to the back panel, and the relay module and the buck converter to the floor. Connect the buck converter's wires first.
3. Join the panels. Every joint screw goes in from **outside**: through a hole in one panel into a pilot hole in a small block on the inside of the next panel. Drill both out first (see "Hardware"). Nothing has to be reached from inside, so the top goes on last:
   - the floor to the back and both sides, 6 screws from below
   - the back to both sides, 4 screws from behind
   - the top to the back and both sides, 6 screws from above
4. Put the fan in the fan holder and screw both to the outside of the left side panel. Run the fan's wire through the notch in the holder's front wall and the hole next to it, and keep the bottom hinge clear of that hole. Turn the fan so it blows air out of the box; cool air then comes in through the vents.
5. Fit the door:
   - the hinges on the left side panel's front strip and on the door's front
   - the magnetic catch inside on the right side panel's front strip
   - its strike plate on the face of the door's inner layer, 3 mm back from the box's front

## Before printing

- **Tank height.** The box's bottom hangs 97.5 mm below the top of the glass. A 4-inch (101.6 mm) tall tank leaves only about 4 mm between the box and the table. If the tank sits on a mat or has a rim at the bottom, raise the box (`box_drop`).
- **Measure the buck converter.** Its size (66 × 36 mm) comes from sellers' listings; change `FLOOR_BOARDS` in the script if yours differs. The boards' holes are drilled to match the real boards, so no hole positions need measuring.
- **Measure the power jack.** Measure the round nose's diameter and the square body's width and height. Then change `jack_body` (0.2 mm bigger than the square body, for a tight fit) and `jack_hole` (about 0.2 mm bigger than the ribbed part).
- **Measure the PCB's mounting holes.** The default is 3.5 mm from each edge (`BACK_BOARDS`). A hole up to about 5 mm in from the edge still lands on a corner support.
- **Check the hinges and the catch** against the yellow placeholders once you've bought them.
- **`glass_gap`:** 4.6 mm, the same gap as the Feeder's printed main body (`Main_Body-FINAL`), which was tried on the tank's glass and fits well. Change it only if the box goes on different glass.
- **Plastic rim:** check whether the tank has a plastic rim on top. If it does, the clips need a bigger gap or a different shape.

## Changing a size

The model is built by `build_component_box.py`, a script that runs inside **Autodesk Fusion**. To change something, edit these at the top of the script:
- `PARAMS`
- `BACK_BOARDS` and `FLOOR_BOARDS`
- `TOP_HOLES`
- `ANCHORS` (zip-tie anchors on the floor; none for now)

Set `fan_on_left` to `False` to put the fan on the right side instead.

Before building anything, the script checks the layout and stops with a message if something doesn't fit. It checks that:

- both clips sit on the tank's glass
- the clip screws stay out of the glass gap but still bite into the clip
- every joint screw ends short of the bottom of its pilot hole
- the PCB's supports clear the joint blocks, and the PCB can slide in from the front past the side panels' blocks
- the relay and the buck converter stay out of the PCB layer and off the joint blocks, and leave wire space at the front
- the boards are at least 8 mm apart
- these clear the joint blocks and the front strip:
  - the vents, the power jack, the fan holder and the fan's wire hole
  - the sensor wire hole
  - the door's catch
- the hinges keep clear of the fan's wire hole

Open **"COMPONENT BOX EDITED"** in Fusion. Then run this through the Fusion MCP server, or paste it into a new script under **Utilities → Scripts and Add-Ins**:

```python
import runpy

def run(_context: str):
    runpy.run_path(r"C:\path\to\Aquanode\cad\component-box\build_component_box.py")["update_open_document"]()
```

What the script does:
- It replaces each part's body inside the open file and keeps the components and their colours.
- It doesn't save the file, so press Ctrl+S afterwards.
- It also rewrites `component_box.f3d`, the files in `print/`, and the preview pictures, from the parts as they are in Fusion.
- To build the box in a new design instead, use `["run"]("")`.

**Changes made by hand in Fusion are kept.** The team resizes parts by hand in Fusion (for example the joint blocks and the board posts), so the script never overwrites them:
- If a part no longer matches what the script last built, the script leaves it as it is, prints `KEPT (changed by hand in Fusion)`, and exports that version to `print/`.
- Components the script didn't make are left alone.
- The loose screws and washers stay wherever they were moved.
- To only re-export the print files and pictures without touching any part, run `["update_open_document"](keep=g["KEEP_ALL"])`, with `g` the result of `runpy.run_path(...)`.
- To replace a hand-changed part on purpose, first copy the change into the script, then name the part: `["update_open_document"](rebuild=["Floor"])`.

Small changes, such as the hole sizes or the power jack's hole, can also be made straight in the Fusion parts, then copied into the script so the two stay the same.

Don't add Fusion's thread feature, or create and close documents, from scripts that run on this file. Both crashed Fusion while the screws were being made, which is why the screws' threads are built as plain shapes: rings at the 0.5 mm M3 pitch.
