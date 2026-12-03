"""Builds the AquaNode Component Box in Autodesk Fusion: a compact box for the electronics that hangs
on the glass of the 4 x 4 in tank with two glass clips (the same hook idea as the Feeder's main body).

The box is a kit of flat panels that screw together: floor, back, left side, right side and top. The
front has a flat door. It hangs on bought hinges on the left side (seen from the front), so the left
side panel keeps a clear strip along its front edge for the hinge leaves; a bought magnetic catch holds
it shut on the right side. The hinges and the catch are only PLACEHOLDERS (simple blocks showing where
the real parts go); they are not printed. Every panel prints flat without supports.

Inside it works in layers, from the glass side forward:
  1. PCB layer: the 3.5 x 4 inch PCB on standoffs on the back panel, 4 in side along the glass, facing
     the front. Its screws are reached through the open front.
  2. component layer: the relay module and the DC-DC buck converter on standoffs on the floor.
  3. wire space: behind the PCB, above the relay and buck converter, and a strip along the front.
A 40 mm DC fan sits outside the left side panel (seen from the front) in a printed fan holder.

Run it from Fusion (Utilities > Scripts and Add-Ins, or through the Fusion MCP server):
    import runpy; runpy.run_path(r"<repo>\\cad\\component-box\\build_component_box.py")["update_open_document"]()
replaces the parts inside the open design (the team's "COMPONENT BOX EDITED" file; it is not saved
for you). ["run"]("") builds the box in a new design instead. Both write, next to this file:
    component_box.f3d                       the assembled design (open in Fusion)
    print/<part>.step + .stl, parts.txt     one file per part, already in its print orientation
    preview_*.png                           pictures of the box, its inside, its layers and its panels

To change a size, edit PARAMS / BACK_BOARDS / FLOOR_BOARDS / ANCHORS and run the script again.
Coordinates are in mm: X along the glass, Y away from the glass (the box's back is at Y=0), Z up.
Seen from the front of the box, X=0 is the RIGHT end.
"""
import math
import os

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "print")

PARAMS = {
    # Box body (the door is a plain plate in front of it)
    "box_w": 124.0,        # outside width along the glass (the tank is 101.6 mm; the clips sit on the glass). 124: the
                           # buck converter and the 2-channel relay side by side on the floor
    "box_d": 90.0,         # outside depth from the back to the open front. 90: the relay (41 mm, screw terminals facing
                           # the front) in front of the PCB layer, plus the wire strip
    "box_h": 112.0,        # outside height. 112: the 88.9 mm tall PCB slides in between the side panels' joint blocks
    "t": 3.0,              # panel thickness
    # Panel joints: blocks ("cleats") inside the walls; an M3 screw goes through one panel into the block
    "cleat_in": 6.0,       # how far a block sticks out of its wall
    "cleat_l": 8.0,        # block length along the joint
    "cleat_h": 8.0,        # block size along the screw
    "side_floor_cleat_h": 11.0,  # side panels' blocks on the floor: 3 mm taller (resized by hand in Fusion)
    "back_floor_cleat_h": 10.0,  # back panel's blocks on the floor: 2 mm taller (resized by hand in Fusion)
    "side_back_cleat_h": 10.0,   # side panels' blocks for the back panel: 2 mm taller (resized by hand in Fusion)
    "back_top_cleat_h": 10.0,    # back panel's blocks under the top: 2 mm taller (resized by hand in Fusion)
    "top_cleat_h": 11.0,   # side panels' blocks under the top: as tall as their blocks on the floor (still clear of
                           # the PCB, which is between them)
    "side_floor_pilot": 7.0,  # pilot depth in the side panels' floor blocks (unchanged when the blocks grew)
    "top_pilot": 4.0,      # pilot depth in the side panels' blocks under the top (unchanged when the blocks grew)
    # Screw holes are printed UNDERSIZE on purpose: the screws aren't bought yet, so every hole is drilled out to
    # suit them. M3 self-tapping: drill the through holes 3.2-3.5 mm and the pilot holes 2.5 mm.
    "screw_clear": 2.0,    # through hole in the panel the screw passes through (drill out to the screw's size)
    "pilot_d": 1.5,        # pilot hole the screw bites into (drill out to about the screw's core)
    "fan_pilot_d": 2.0,    # the fan's 4 screw holes (side panel and fan holder): not made smaller
    "hinge_space": 18.0,   # clear strip along the front of the left side panel for the hinge leaves
    # Front door: a plain plate over the whole front. Bought hinges on the left, a bought magnetic catch on the
    # right. The hinges and the catch are PLACEHOLDERS only (not printed): typical sizes, check the real parts.
    "door_t": 3.0,
    "door_lip": 3.0,       # inner layer on the door's inside face that fits into the box's opening (like a cabinet
                           # door or the old lid), so the door closes properly
    "door_lip_gap": 0.5,   # clearance all round between the inner layer and the opening and joint blocks
    "hinge_len": 25.0,     # small butt hinge: length along the hinge pin
    "hinge_leaf": 14.0,    # width of each leaf
    "hinge_leaf_t": 1.0,
    "hinge_pin_d": 4.0,    # the knuckle (pin) at the box's front left corner
    "hinge_inset": 20.0,   # hinge centre from the box's bottom and from its top
    "catch_size": (12.0, 13.0, 30.0),  # magnetic catch body: into the box (x), front-back (y), tall (z)
    "strike_size": (12.0, 1.0, 20.0),  # its metal strike plate on the door's inside face
    # Standoffs
    "post_d": 6.0,
    "drill_post_d": 8.0,   # solid posts of "drill yourself" boards: wider, so a hole a little off still lands in it
    "board_gap": 4.0,      # minimum space between two boards
    "pcb_parts_h": 20.0,   # room for the parts on the PCB (ESP32 on headers etc.)
    "front_wire_gap": 12.0,  # free strip between the floor boards and the open front
    # Vents: one block of vertical slots, centred on each side panel
    "vent_n": 6, "vent_w": 3.0, "vent_h": 27.0, "vent_pitch": 7.0,
    "vent_top": 102.0,     # the slots run from vent_top - vent_h up to here (2 mm under the top joint blocks)
    # 40 mm DC fan (4010: 40 x 40 x 10 mm) OUTSIDE a side panel, under the slots, in a fan holder
    "fan_on_left": True,   # True: on the left side panel (seen from the front); False: on the right side
    "fan_size": 40.0, "fan_t": 10.0,
    "fan_hole": 36.0,      # round opening for the fan's air
    "fan_hole_pitch": 32.0,  # standard screw spacing of 40 mm fans
    "holder_wall": 2.0,    # fan holder: walls around the fan
    "holder_pad": 3.0,     # fan holder: plate between the fan and the panel
    "fan_wire_d": 5.0,     # hole in the side panel for the fan's wire, just in front of the holder, low down
    # Glass clips (same idea as the Feeder's hook)
    "glass_gap": 4.6,      # same gap as the Feeder's printed main body (Main_Body-FINAL), tested on the tank's glass
    "clip_t": 4.5,         # clip plate thickness (Feeder: 4.5): the bridge and the plate inside the tank
    "clip_back_t": 6.5,    # the plate screwed to the box: 2 mm thicker than the rest of the clip, so the screw's tip
                           # stops 1 mm short of the bottom of its pilot hole, and 1 mm of solid plastic stays between
                           # the pilot hole and the glass side
    "clip_w": 24.0,        # clip width along the glass
    "clip_plate_h": 50.0,  # plate bolted to the box's back, measured down from the top of the glass
    "box_drop": -14.5,     # how far the box's top is BELOW the top of the glass (negative: above it). -14.5:
                           # the clips' tops are 10 mm under the box's top, so the plant container can rest
                           # partly on the box's top
    "hook_len": 50.0,      # inner plate inside the tank
    "lead_in": 1.5,        # chamfer on the plates' bottom inner edges so the clip slides onto the glass
    "clip_inset": 34.0,    # clip centre from each end of the box: clips 56 mm apart, both on the 4 in glass
    "tank_w": 101.6,       # width of the tank's glass wall the box hangs on
    "bolt_d": 2.0,         # through hole for the clip screws in the back panel (drill out, like screw_clear)
    "bolt_pitch": 22.0,    # two bolts per clip, one above the other
    # Clip screws: M3 x 8 mm pan head self-tapping screw on a washer, from inside the box, through the back panel
    # into a pilot hole in the clip's plate (no nut, nothing in the glass gap). Its tip stays 1 mm short of the gap.
    "clip_bolt_len": 8.0,  # under the head
    "washer_d": 7.0, "washer_t": 0.5, "washer_hole": 3.2,
    "bolt_head_d": 5.6, "bolt_head_h": 2.4,  # pan head
    # DC power jack in the RIGHT side panel (seen from the front), just under that panel's vent slots: a female
    # 5.5 x 2.1 mm barrel jack with a screw terminal block (the common "DC female adapter"). It goes in from inside,
    # its square body sits TIGHTLY in the short square sleeve (guide) on the panel's inside face, and its narrower
    # ribbed part goes through a smaller square hole in the panel, so the body can't be pushed out (the ledge stops it).
    # The square body, the jack's widest part: about 14 x 13 mm (0.55 x 0.5 in) from typical specs found online; a
    # ruler measurement of the team's jack gave about 0.5 x 0.4 in, so check yours before printing.
    "jack_below_vents": 12.2,  # plastic between the vent slots and the sleeve's top
    "jack_nose_d": 11.2,       # round nose + clearance (the sensor wire hole in the top is this size)
    "jack_body": (14.2, 13.2), # square guide sleeve, across y (front-back) and z (up-down): 14 x 13 mm + 0.2 (tight)
    "jack_hole": (10.9, 8.4),  # hole through the panel for the narrower ribbed part (set by hand in Fusion): leaves a
                               # 1 mm ledge all round that the square body rests against
    "jack_sleeve_out": (19.6, 17.2),  # the sleeve's outside, front-back and up-down (walls at least 2 mm)
    "jack_sleeve_h": 7.0,      # how far the sleeve reaches into the box (stays clear of the PCB sliding in)
}
globals().update(PARAMS)
W, D, H = box_w, box_d, box_h

# Where the panel joints are (each is one M3 screw into a block).
SIDE_FLOOR_Y = (20.0, 84.0)    # side panels to the floor
SIDE_TOP_Y = (13.0, 84.0)      # side panels to the top. The back pair sits 7 mm further back than the floor's, so
                               # its blocks under the top stay well clear of the vent slots
SIDE_BACK_Z = (35.0, 80.0)     # side panels to the back panel
BACK_FLOOR_X = (44.0, 80.0)    # back panel to the floor and to the top


def corners(w, h, inset):
    return [(inset, inset), (w - inset, inset), (inset, h - inset), (w - inset, h - inset)]


# PCB layer, on the back panel. "at" is the board's corner nearest x=0, z=0, "size" is (along X, along Z).
# drill=True: the board's outline is engraved on the panel and its posts are printed SOLID (drill_post_d wide, no
# hole): the team sets the board on its outline, marks where its holes land and drills the posts (2.5 mm, M3
# self-tapping screws). The posts are at the expected hole positions. "h" is how tall the board's parts are.
BACK_BOARDS = {
    # 3.5 x 4 in, 4 in side along the glass. Holes: drilled to match the board.
    # corner_l=(arm length, arm width): instead of round posts, an L-shaped support in each corner, its arms running
    # along the board's two edges, so a corner hole up to about 5 mm in and 10 mm along still lands on plastic
    # (the PCB's holes are expected 3.5 mm in).
    "PCB 3.5x4 in": dict(size=(101.6, 88.9), at=(11.2, 12.5), standoff=10.0, h=20.0, drill=True,
                         corner_l=(14.0, 7.0), holes=corners(101.6, 88.9, 3.5)),
}
# Component layer, on the floor. "at" is the corner nearest x=0, y=0, "size" is (along X, along Y).
# final=False: NOT FINAL, the size is not measured yet.
FLOOR_BOARDS = {
    # HL-52 V1.0 2-channel relay module (JQC3F-03VDC-C relays). MEASURED 2026-12-01: 1.6 x 1.6 in (40.6 mm);
    # sellers list this compact version as 41 x 41 mm. Screw terminals face the front, pin header faces the PCB.
    "Relay module": dict(size=(40.6, 40.6), at=(78.4, 36.0), standoff=12.0, h=17.0, drill=True,
                         holes=corners(40.6, 40.6, 2.75)),
    # LM2596 buck converter with the 3-digit voltmeter display: 66 x 36 x 13 mm in sellers' listings (holes 61 x 31 mm
    # apart). Its IN and OUT screw terminals are at the two short ends, so keep room there for the wires.
    "Buck converter": dict(size=(66.0, 36.0), at=(8.0, 36.0), standoff=12.0, h=15.0, drill=True, final=False,
                           todo="size from sellers' listings (66 x 36 mm); measure yours",
                           holes=corners(66.0, 36.0, 2.5)),
}
# Wire holes in the top, in a row near the front, listed left to right seen from the front: (name, diameter).
# The pH probe's BNC plug needs 16 mm; the others pass a small 2-4 pin plug. Rubber grommets are optional.
WIRE_HOLES = []   # removed 2026-12-01: the sensor wires don't leave through the top
WIRE_HOLE_Y = 60.0      # distance of the row from the box's back
WIRE_HOLE_GAP = 7.0     # plastic left between two holes
# Single plain holes in the top: (name, x, y from the box's back, diameter). x is from the box's right end
# (seen from the front), so a big x is on the left.
TOP_HOLES = [("Sensor wires", 99.0, 31.0, jack_nose_d)]   # top left (moved to x 99 by hand in Fusion), 11.2 mm

# Zip-tie anchors on the floor near the front: (x, y). The tie goes through the tunnel under the bundle.
# None: the team adds its own wire holders after printing.
ANCHORS = []

# ------------------------------------------------------------------------------------------------
tbm = adsk.fusion.TemporaryBRepManager.get()
CM = 0.1  # Fusion's API works in cm


def P(x, y, z):
    return adsk.core.Point3D.create(x * CM, y * CM, z * CM)


def Vec(x, y, z):
    return adsk.core.Vector3D.create(x, y, z)


def _norm(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def box(x0, y0, z0, x1, y1, z1):
    obb = adsk.core.OrientedBoundingBox3D.create(P((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                                                 Vec(1, 0, 0), Vec(0, 1, 0),
                                                 (x1 - x0) * CM, (y1 - y0) * CM, (z1 - z0) * CM)
    return tbm.createBox(obb)


def cyl(p0, p1, d):
    return tbm.createCylinderOrCone(P(*p0), d / 2 * CM, P(*p1), d / 2 * CM)


def _bool(kind, a, tools):
    for t_ in tools:
        assert tbm.booleanOperation(a, t_, kind), "boolean operation failed"
    return a


def union(a, *t_):
    return _bool(adsk.fusion.BooleanTypes.UnionBooleanType, a, t_)


def cut(a, *t_):
    return _bool(adsk.fusion.BooleanTypes.DifferenceBooleanType, a, t_)


def common(a, *t_):
    return _bool(adsk.fusion.BooleanTypes.IntersectionBooleanType, a, t_)


def cut_halfspace(body, pt, n):
    """Removes the part of body on the side of the plane (through pt) that n points to."""
    n = _norm(n)
    u = _norm(_cross(n, (1, 0, 0) if abs(n[0]) < 0.9 else (0, 1, 0)))
    w = _cross(n, u)  # u x w = n, so the box's height runs along n
    s = 2000.0
    c = tuple(pt[i] + n[i] * s / 2 for i in range(3))
    obb = adsk.core.OrientedBoundingBox3D.create(P(*c), Vec(*u), Vec(*w), s * CM, s * CM, s * CM)
    return cut(body, tbm.createBox(obb))


def rects_gap(a, b):
    return max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3])


OUTLINE_W, OUTLINE_DEPTH = 1.0, 0.6   # engraved outline of a "drill yourself" board on the panel's inside face


def corner_l_rects(b, edge=0.5):
    """The two arms of each corner support of a board with corner_l, as (u0, v0, u1, v1) in the panel's plane."""
    (bw, bh), (bx, bv) = b["size"], b["at"]
    arm, wid = b["corner_l"]
    out = []
    for cu, su in ((bx + edge, 1), (bx + bw - edge, -1)):
        for cv, sv in ((bv + edge, 1), (bv + bh - edge, -1)):
            for du, dv in ((arm, wid), (wid, arm)):
                u0, u1 = sorted((cu, cu + su * du))
                v0, v1 = sorted((cv, cv + sv * dv))
                out.append((u0, v0, u1, v1))
    return out


CORNER_R_OUT = 0.0   # rounding of a corner support's outer corner (under the board's corner); 0 = sharp
CORNER_R_IN = 0.0    # fillet in the inside corner where the two arms meet; 0 = sharp


def rounded_corner_l(b, y0, y1, edge=0.5):
    """The corner supports of a board with corner_l as smooth solids standing on the back panel (Y from y0
    to y1): each is an L with round arm ends; its inside corner is filleted by CORNER_R_IN and its outer
    corner rounded by CORNER_R_OUT (sharp when 0)."""
    (bw, bh), (bx, bv) = b["size"], b["at"]
    arm, wid = b["corner_l"]
    r_end = wid / 2

    def prism(cu, su, cv, sv, a0, b0, a1, b1):  # a/b: local distances along the two arms
        u0, u1 = sorted((cu + su * a0, cu + su * a1))
        v0, v1 = sorted((cv + sv * b0, cv + sv * b1))
        return box(u0, y0, v0, u1, y1, v1)

    def disc(cu, su, cv, sv, a, b_, r, grow=0.0):
        u, v = cu + su * a, cv + sv * b_
        return cyl((u, y0 - grow, v), (u, y1 + grow, v), 2 * r)

    out = []
    for cu, su in ((bx + edge, 1), (bx + bw - edge, -1)):
        for cv, sv in ((bv + edge, 1), (bv + bh - edge, -1)):
            sh = prism(cu, su, cv, sv, 0, 0, arm - r_end, wid)
            union(sh, prism(cu, su, cv, sv, 0, 0, wid, arm - r_end),
                  disc(cu, su, cv, sv, arm - r_end, r_end, r_end),
                  disc(cu, su, cv, sv, r_end, arm - r_end, r_end))
            if CORNER_R_IN > 0:
                fillet = prism(cu, su, cv, sv, wid - 0.01, wid - 0.01, wid + CORNER_R_IN, wid + CORNER_R_IN)
                cut(fillet, disc(cu, su, cv, sv, wid + CORNER_R_IN, wid + CORNER_R_IN, CORNER_R_IN, 1))
                union(sh, fillet)
            if CORNER_R_OUT > 0:
                corner = prism(cu, su, cv, sv, -1, -1, CORNER_R_OUT, CORNER_R_OUT)
                cut(corner, disc(cu, su, cv, sv, CORNER_R_OUT, CORNER_R_OUT, CORNER_R_OUT, 1))
                cut(sh, corner)
            out.append(sh)
    return out


def outline_cutters(u0, v0, u1, v1, make):
    """Four thin bars along a board's edges; make(u0, v0, u1, v1) turns a rectangle into a cutter."""
    w = OUTLINE_W / 2
    return [make(u0 - w, v0 - w, u1 + w, v0 + w), make(u0 - w, v1 - w, u1 + w, v1 + w),
            make(u0 - w, v0 - w, u0 + w, v1 + w), make(u1 - w, v0 - w, u1 + w, v1 + w)]


# --- Layout and checks --------------------------------------------------------------------------
clip_xs = (clip_inset, W - clip_inset)
glass_top = H + box_drop                                   # the top of the glass, in the box's frame
# Bolts in the middle of where the clip's plate overlaps the back panel (which runs from t to H - t).
_lap = (max(glass_top - clip_plate_h, t), H - t)
bolt_zs = ((_lap[0] + _lap[1]) / 2 + bolt_pitch / 2, (_lap[0] + _lap[1]) / 2 - bolt_pitch / 2)
assert bolt_zs[0] + washer_d / 2 + 1 <= _lap[1] and bolt_zs[1] - washer_d / 2 - 1 >= _lap[0],     "the clip bolts don't fit on the back panel; make clip_plate_h longer"
assert clip_xs[1] - clip_xs[0] + clip_w <= tank_w - 4, "the clips don't both fit on the tank's glass"

side_back_cleats = [(t, t + cleat_in, z - cleat_l / 2, z + cleat_l / 2) for z in SIDE_BACK_Z] + \
                   [(W - t - cleat_in, W - t, z - cleat_l / 2, z + cleat_l / 2) for z in SIDE_BACK_Z]
back_cleats_xz = [(x - cleat_l / 2, t, x + cleat_l / 2, t + back_floor_cleat_h) for x in BACK_FLOOR_X] + \
                 [(x - cleat_l / 2, H - t - back_top_cleat_h, x + cleat_l / 2, H - t) for x in BACK_FLOOR_X]
back_blocks_xz = [(c[0], c[2], c[1], c[3]) for c in side_back_cleats] + back_cleats_xz  # (x0, z0, x1, z1)

for name, b in BACK_BOARDS.items():
    (bw, bh), (bx, bz) = b["size"], b["at"]
    assert bx >= t + 1 and bx + bw <= W - t - 1, f"{name} is too wide for the box"
    assert bz >= t + 8 and bz + bh <= H - t - 2, f"{name} doesn't fit between the floor and the top"
    _d = drill_post_d if b.get("drill") else post_d
    supports = corner_l_rects(b) if b.get("corner_l") else         [(bx + hx - _d / 2, bz + hz - _d / 2, bx + hx + _d / 2, bz + hz + _d / 2) for hx, hz in b["holes"]]
    for post in supports:
        for blk in back_blocks_xz:
            assert rects_gap(post, blk) >= 1, f"{name}: a standoff hits a joint block on the back"
    assert b["standoff"] > cleat_in + 1, f"{name}: standoff too short to clear the joint blocks behind the PCB"
pcb_layer_y = t + max(b["standoff"] for b in BACK_BOARDS.values()) + 1.6 + pcb_parts_h

top_screws = [(t + cleat_in / 2, y) for y in SIDE_TOP_Y] + [(W - t - cleat_in / 2, y) for y in SIDE_TOP_Y] + \
             [(x, t + cleat_in / 2) for x in BACK_FLOOR_X]
floor_screws = [(t + cleat_in / 2, y) for y in SIDE_FLOOR_Y] + [(W - t - cleat_in / 2, y) for y in SIDE_FLOOR_Y] + \
               [(x, t + cleat_in / 2) for x in BACK_FLOOR_X]
side_floor_blocks = [(t, y - cleat_l / 2, t + cleat_in, y + cleat_l / 2) for y in SIDE_FLOOR_Y] + \
                    [(W - t - cleat_in, y - cleat_l / 2, W - t, y + cleat_l / 2) for y in SIDE_FLOOR_Y]
rects = {}
for name, b in FLOOR_BOARDS.items():
    (bw, bd), (bx, by) = b["size"], b["at"]
    r = (bx, by, bx + bw, by + bd)
    assert r[0] >= t + 1 and r[2] <= W - t - 1, f"{name} is too wide for the box"
    assert r[1] >= pcb_layer_y, f"{name} is in the PCB layer; move it forward"
    assert r[3] <= D - front_wire_gap, f"{name} leaves no wire space at the front"
    for blk in side_floor_blocks:
        assert rects_gap(r, blk) >= 1, f"{name} hits a joint block"
    for other, o in rects.items():
        assert rects_gap(r, o) >= board_gap, f"{name} and {other} are closer than {board_gap} mm"
    rects[name] = r
    top_of_parts = t + b["standoff"] + 1.6 + b["h"]
    assert top_of_parts + 5 <= H - t, f"{name} is too tall for the box"

# Vents: the same block of slots on both side panels, in the upper half, between the side-to-back blocks
# and the front strip (hinges on the left, lock on the right). The fan sits under one side's slots.
vent_span = vent_pitch * (vent_n - 1) + vent_w
side_y0, side_y1 = t + cleat_h + 2, D - hinge_space        # usable part of a side panel, front to back
fan_y = (side_y0 + side_y1) / 2                             # slots and fan share this centre line
vent_y0, vent_z0 = fan_y - vent_span / 2, vent_top - vent_h
side_blocks_yz = [(y - cleat_l / 2, t, y + cleat_l / 2, t + side_floor_cleat_h) for y in SIDE_FLOOR_Y] +                  [(y - cleat_l / 2, H - t - top_cleat_h, y + cleat_l / 2, H - t) for y in SIDE_TOP_Y] +                  [(t, z - cleat_l / 2, t + side_back_cleat_h, z + cleat_l / 2) for z in SIDE_BACK_Z]
# The PCB goes in through the open front: the side panels' blocks in front of it must be above or below it.
for name, b in BACK_BOARDS.items():
    (bw, bh), (bx, bz) = b["size"], b["at"]
    if bx < t + cleat_in or bx + bw > W - t - cleat_in:
        for y0_, z0_, y1_, z1_ in side_blocks_yz:
            if y1_ > t + b["standoff"]:
                assert z1_ + 1 <= bz or z0_ - 1 >= bz + bh,                     f"{name}: a joint block on a side panel is in the way when the PCB goes in from the front"
vent_rect = (vent_y0, vent_z0, vent_y0 + vent_span, vent_top)
assert side_y0 <= vent_rect[0] and vent_rect[2] <= side_y1, "the vents don't fit; use fewer slots"
for blk in side_blocks_yz:
    assert rects_gap(vent_rect, blk) >= 2, "the vents hit a joint block inside the side panel"

# Power jack on the right side panel: centred under the slots (moved forward if needed so its sleeve stays in front
# of the PCB layer), its sleeve's top jack_below_vents under the slots.
_jbw, _jbh = jack_body
_jow, _joh = jack_sleeve_out
assert jack_hole[0] <= _jbw and jack_hole[1] <= _jbh and jack_hole != (_jbw, _jbh), \
    "the power jack's hole must be smaller than its sleeve, or the jack can be pushed out"
assert _jow - _jbw >= 4 and _joh - _jbh >= 4, "the power jack's sleeve walls are too thin"
jack_y = max((vent_rect[0] + vent_rect[2]) / 2, pcb_layer_y + _jow / 2 + 1)
jack_z = vent_z0 - jack_below_vents - _joh / 2
jack_sleeve = (jack_y - _jow / 2, jack_z - _joh / 2, jack_y + _jow / 2, jack_z + _joh / 2)  # y/z
assert jack_sleeve[2] <= side_y1, "the power jack reaches into the lock strip at the front"
for blk in side_blocks_yz:
    assert rects_gap(jack_sleeve, blk) >= 1, "the power jack hits a joint block inside the right side panel"
for name, b in BACK_BOARDS.items():
    assert t + jack_sleeve_h + 1 <= b["at"][0], f"the power jack's sleeve is in the way when the {name} slides in"

holder_size = fan_size + 2 * holder_wall
fan_z = vent_z0 - 1 - holder_size / 2                      # holder top 1 mm under the slots
holder_rect = (fan_y - holder_size / 2, fan_z - holder_size / 2, fan_y + holder_size / 2, fan_z + holder_size / 2)
fan_bolts = [(fan_y + dy, fan_z + dz) for dy in (-fan_hole_pitch / 2, fan_hole_pitch / 2)
             for dz in (-fan_hole_pitch / 2, fan_hole_pitch / 2)]
# The fan's wire leaves the holder through a notch low in its front wall and enters the box through a hole
# just in front of it (away from the PCB, next to the boards on the floor). The hole is in the front strip.
fan_wire = (holder_rect[2] + 1 + fan_wire_d / 2, fan_z - 15)
assert holder_rect[0] >= t and holder_rect[2] <= side_y1, "the fan holder reaches into the hinge strip"
assert holder_rect[1] >= t + 2, "the fan holder hangs below the side panel"
assert fan_wire[0] + fan_wire_d / 2 <= D - 3, "no room for the fan's wire hole in front of the holder"
for blk in side_blocks_yz:
    hole = (fan_wire[0] - fan_wire_d / 2, fan_wire[1] - fan_wire_d / 2,
            fan_wire[0] + fan_wire_d / 2, fan_wire[1] + fan_wire_d / 2)
    assert rects_gap(hole, blk) >= 1, "the fan's wire hole hits a joint block"


def cleat_with_pilot(x0, y0, z0, x1, y1, z1, pilot_from, pilot_axis, depth=None):
    """A joint block, and the pilot hole for its screw (starting at pilot_from, going along pilot_axis)."""
    blk = box(x0, y0, z0, x1, y1, z1)
    depth = (cleat_h if depth is None else depth) - 1
    end = tuple(pilot_from[i] + pilot_axis[i] * depth for i in range(3))
    return blk, cyl(pilot_from, end, pilot_d)


# --- Floor ---------------------------------------------------------------------------------------
floor_p = box(0, 0, 0, W, D, t)
for name, b in FLOOR_BOARDS.items():
    bx, by = b["at"]
    if b.get("drill"):  # no posts: its outline is engraved, the team drills the holes and uses bought spacers
        (bw, bd) = b["size"]
        cut(floor_p, *outline_cutters(bx, by, bx + bw, by + bd,
                                      lambda a, c, e, f: box(a, c, t - OUTLINE_DEPTH, e, f, t + 1)))
    for hx, hy in b["holes"]:
        union(floor_p, cyl((bx + hx, by + hy, t - 0.2), (bx + hx, by + hy, t + b["standoff"]),
                           drill_post_d if b.get("drill") else post_d))
for ax, ay in ANCHORS:  # zip-tie anchor: a small block with a tunnel along X under the wire bundle
    union(floor_p, box(ax - 4, ay - 3, t - 0.2, ax + 4, ay + 3, t + 6))
for ax, ay in ANCHORS:
    cut(floor_p, box(ax - 5, ay - 2.25, t + 1.5, ax + 5, ay + 2.25, t + 3.7))
for name, b in FLOOR_BOARDS.items():
    bx, by = b["at"]
    for hx, hy in ([] if b.get("drill") else b["holes"]):
        cut(floor_p, cyl((bx + hx, by + hy, 1.0), (bx + hx, by + hy, t + b["standoff"] + 1), pilot_d))
for x, y in floor_screws:
    cut(floor_p, cyl((x, y, -1), (x, y, t + 1), screw_clear))

# --- Top -----------------------------------------------------------------------------------------
top_p = box(0, 0, H - t, W, D, H)
# Wire holes: a row centred across the top, listed from the left (high x) to the right (low x).
_span = sum(d for _, d in WIRE_HOLES) + WIRE_HOLE_GAP * (len(WIRE_HOLES) - 1)
wire_holes, _x = [], W / 2 + _span / 2
for name, d in WIRE_HOLES:
    wire_holes.append((name, _x - d / 2, WIRE_HOLE_Y, d))
    _x -= d + WIRE_HOLE_GAP
_keep_out = [(t - 1, y - cleat_l / 2 - 1, t + cleat_in + 1, y + cleat_l / 2 + 1)
             for y in SIDE_TOP_Y] +             [(W - t - cleat_in - 1, y - cleat_l / 2 - 1, W - t + 1, y + cleat_l / 2 + 1) for y in SIDE_TOP_Y] +             [(x - cleat_l / 2 - 1, 0, x + cleat_l / 2 + 1, t + cleat_in + 1) for x in BACK_FLOOR_X] 
for name, x, y, d in wire_holes + TOP_HOLES:
    r = (x - d / 2, y - d / 2, x + d / 2, y + d / 2)
    assert r[0] >= t + 1 and r[2] <= W - t - 1 and r[1] >= t + 1 and r[3] <= D - 2, f"wire hole {name} is off the top"
    for k in _keep_out:
        assert rects_gap(r, k) >= 0.5, f"wire hole {name} hits a joint block"
    cut(top_p, cyl((x, y, H - t - 1), (x, y, H + 1), d))
for x, y in top_screws:
    cut(top_p, cyl((x, y, H - t - 1), (x, y, H + 1), screw_clear))

# --- Back panel ----------------------------------------------------------------------------------
back_p = box(0, 0, t, W, t, H - t)
for x in BACK_FLOOR_X:
    for z0, z1, pz, sgn in ((t, t + back_floor_cleat_h, t, 1), (H - t - back_top_cleat_h, H - t, H - t, -1)):
        blk, pil = cleat_with_pilot(x - cleat_l / 2, t - 0.2, z0, x + cleat_l / 2, t + cleat_in, z1,
                                    (x, t + cleat_in / 2, pz - sgn * 0.01), (0, 0, sgn))  # pilot 7 mm deep
        union(back_p, blk)
        cut(back_p, pil)
for name, b in BACK_BOARDS.items():
    bx, bz = b["at"]
    if b.get("drill"):
        (bw, bh) = b["size"]
        cut(back_p, *outline_cutters(bx, bz, bx + bw, bz + bh,
                                     lambda a, c, e, f: box(a, t - OUTLINE_DEPTH, c, e, t + 1, f)))
    if b.get("corner_l"):
        union(back_p, *rounded_corner_l(b, t - 0.2, t + b["standoff"]))
        continue
    for hx, hz in b["holes"]:
        union(back_p, cyl((bx + hx, t - 0.2, bz + hz), (bx + hx, t + b["standoff"], bz + hz),
                          drill_post_d if b.get("drill") else post_d))
for name, b in BACK_BOARDS.items():
    bx, bz = b["at"]
    for hx, hz in ([] if b.get("drill") else b["holes"]):
        cut(back_p, cyl((bx + hx, 1.0, bz + hz), (bx + hx, t + b["standoff"] + 1, bz + hz), pilot_d))
for x in (t + cleat_in / 2, W - t - cleat_in / 2):  # screws into the side panels' blocks
    for z in SIDE_BACK_Z:
        cut(back_p, cyl((x, -1, z), (x, t + 1, z), screw_clear))
for x in clip_xs:  # clip bolts
    for z in bolt_zs:
        cut(back_p, cyl((x, -1, z), (x, t + 1, z), bolt_d))


# --- Side panels ---------------------------------------------------------------------------------
def side_panel(hinge):
    """Right side (x=0, where the door's lock goes) or left side (x=W, where its hinges go)."""
    x0, x1 = (W - t, W) if hinge else (0, t)
    xi, s = (W - t, -1) if hinge else (t, 1)  # inner face, and the direction into the box
    p = box(x0, t, t, x1, D, H - t)
    bx0, bx1 = (xi - cleat_in, xi + 0.2) if hinge else (xi - 0.2, xi + cleat_in)
    xc = xi + s * cleat_in / 2
    for y, z0, z1, pz, sgn, pd in ([(y, t, t + side_floor_cleat_h, t, 1, side_floor_pilot) for y in SIDE_FLOOR_Y]
                                   + [(y, H - t - top_cleat_h, H - t, H - t, -1, top_pilot) for y in SIDE_TOP_Y]):
        blk, pil = cleat_with_pilot(bx0, y - cleat_l / 2, z0, bx1, y + cleat_l / 2, z1,
                                    (xc, y, pz - sgn * 0.01), (0, 0, sgn), pd + 1)
        union(p, blk)
        cut(p, pil)
    for z in SIDE_BACK_Z:
        blk, pil = cleat_with_pilot(bx0, t, z - cleat_l / 2, bx1, t + side_back_cleat_h, z + cleat_l / 2,
                                    (xc, t - 0.01, z), (0, 1, 0))  # pilot 7 mm deep
        union(p, blk)
        cut(p, pil)
    for i in range(vent_n):
        y = vent_y0 + i * vent_pitch
        cut(p, box(x0 - 1, y, vent_z0, x1 + 1, y + vent_w, vent_top))
    if not hinge:  # the power jack, under the slots: sleeve on the inside face, nose hole through the panel
        (y0_, z0_, y1_, z1_) = jack_sleeve
        union(p, box(t - 0.2, y0_, z0_, t + jack_sleeve_h, y1_, z1_))
        cut(p, box(t, jack_y - _jbw / 2, jack_z - _jbh / 2, t + jack_sleeve_h + 1, jack_y + _jbw / 2, jack_z + _jbh / 2))
        _jhw, _jhh = jack_hole
        cut(p, box(-1, jack_y - _jhw / 2, jack_z - _jhh / 2, t + 0.01, jack_y + _jhw / 2, jack_z + _jhh / 2))
    if hinge == fan_on_left:  # the fan: round opening, 4 pilot holes for its screws, and the hole for its wire
        cut(p, cyl((x0 - 1, fan_y, fan_z), (x1 + 1, fan_y, fan_z), fan_hole))
        for by, bz in fan_bolts:
            cut(p, cyl((x0 - 1, by, bz), (x1 + 1, by, bz), fan_pilot_d))
        cut(p, cyl((x0 - 1, *fan_wire), (x1 + 1, *fan_wire), fan_wire_d))
    return p


# The fan side's outer face, and the direction pointing out of the box there.
fan_x0, fan_out = (W, 1) if fan_on_left else (0, -1)
fan_side = "left" if fan_on_left else "right"


def out_x(a, b):
    """X range from a to b mm outside the fan side's outer face."""
    xa, xb = fan_x0 + fan_out * a, fan_x0 + fan_out * b
    return min(xa, xb), max(xa, xb)


def box_out(a, y0, z0, b, y1, z1):
    xa, xb = out_x(a, b)
    return box(xa, y0, z0, xb, y1, z1)


def fan_holder():
    """A square cup on the outside of the fan side: a plate with the air opening, and walls around the fan.
    The fan's 4 screws go through the fan and the plate into the panel, which holds all three together."""
    h = box_out(0, holder_rect[0], holder_rect[1], holder_pad + fan_t, holder_rect[2], holder_rect[3])
    cut(h, box_out(holder_pad, holder_rect[0] + holder_wall, holder_rect[1] + holder_wall,
                   holder_pad + fan_t + 1, holder_rect[2] - holder_wall, holder_rect[3] - holder_wall))
    xa, xb = out_x(-1, holder_pad + 1)
    cut(h, cyl((xa, fan_y, fan_z), (xb, fan_y, fan_z), fan_hole))
    for by, bz in fan_bolts:
        cut(h, cyl((xa, by, bz), (xb, by, bz), fan_pilot_d))
    # notch in the front wall, level with the wire hole, for the fan's wire
    cut(h, box_out(holder_pad, holder_rect[2] - holder_wall - 1, fan_wire[1] - 3, holder_pad + fan_t + 1,
                   holder_rect[2] + 1, fan_wire[1] + 3))
    return h


side_left = side_panel(hinge=True)
side_right = side_panel(hinge=False)
holder = fan_holder()


# --- Door and its placeholders ------------------------------------------------------------------
door = box(0, D, 0, W, D + door_t, H)
# The inner layer: door_lip_gap smaller than the opening all round, notched around the joint blocks near the front.
_lip = box(t + door_lip_gap, D - door_lip, t + door_lip_gap, W - t - door_lip_gap, D + 0.1, H - t - door_lip_gap)
_front_blocks = ([(x0_, z0_, x1_, z1_) for y0_, z0_, y1_, z1_ in side_blocks_yz if y1_ > D - door_lip - door_lip_gap
                  for x0_, x1_ in ((t, t + cleat_in), (W - t - cleat_in, W - t))])
for x0_, z0_, x1_, z1_ in _front_blocks:
    cut(_lip, box(x0_ - door_lip_gap, D - door_lip - 1, z0_ - door_lip_gap, x1_ + door_lip_gap, D + 1, z1_ + door_lip_gap))
union(door, _lip)
hinge_zs = (hinge_inset, H - hinge_inset)
for hz in hinge_zs:  # the hinge leaf on the left side panel must stay clear of the fan's wire hole
    assert (abs(hz - fan_wire[1]) >= hinge_len / 2 + fan_wire_d / 2 + 1
            or D - hinge_leaf >= fan_wire[0] + fan_wire_d / 2 + 1), "a door hinge covers the fan's wire hole"


def hinge_placeholder(zc):
    """Butt hinge, open 90 degrees: one leaf flat on the left side panel's outside, one on the door's front,
    the knuckle at the corner between them."""
    z0, z1, lt, r = zc - hinge_len / 2, zc + hinge_len / 2, hinge_leaf_t, hinge_pin_d / 2
    kx, ky = W + r - 0.5, D + door_t + r - 0.5
    return union(box(W, D + door_t - hinge_leaf + 2, z0, W + lt, ky, z1),          # leaf on the side panel
                 box(W - hinge_leaf + 2, D + door_t, z0, kx, D + door_t + lt, z1),  # leaf on the door
                 cyl((kx, ky, z0), (kx, ky, z1), hinge_pin_d))


hinges = [hinge_placeholder(z) for z in hinge_zs]
# Magnetic catch: body on the right side panel's inside face, its magnet facing the door; strike plate on the face
# of the door's inner layer (so both sit door_lip further back than the box's front).
_cx, _cy, _cz = catch_size
_df = D - door_lip  # the door's inner face when closed
catch_p = box(t, _df - strike_size[1] - _cy, H / 2 - _cz / 2, t + _cx, _df - strike_size[1], H / 2 + _cz / 2)
strike_p = box(t, _df - strike_size[1], H / 2 - strike_size[2] / 2, t + strike_size[0], _df, H / 2 + strike_size[2] / 2)
assert _df - strike_size[1] - _cy >= side_y1 - 1, "the magnetic catch reaches past the lock strip at the front"



# --- Clips ---------------------------------------------------------------------------------------
def hex_prism(xc, zc, y0, y1, af):
    h = None
    for ang in (90, 150, 30):
        d = (math.cos(math.radians(ang)), 0, math.sin(math.radians(ang)))
        obb = adsk.core.OrientedBoundingBox3D.create(P(xc, (y0 + y1) / 2, zc), Vec(0, 1, 0), Vec(*d),
                                                     (y1 - y0) * CM, af * CM, 20 * CM)
        slab = tbm.createBox(obb)
        h = slab if h is None else common(h, slab)
    return h


# The clip screw (M3 x 8 on a washer, from inside the box) and its blind pilot hole in the clip's plate.
bolt_tip_y = t + washer_t - clip_bolt_len            # the screw's tip (the clip's glass face is at -clip_back_t)
clip_pilot_end = bolt_tip_y - 1.0                    # the pilot hole goes 1 mm past the tip, so the screw never bottoms out


def make_clip(xc):
    """Inverted-U hook: plate on the box's back (clip_back_t thick), bridge over the glass, inner plate down into
    the tank. The bridge sits on the glass; its top is box_drop + clip_t above the box's top edge."""
    x0, x1, top = xc - clip_w / 2, xc + clip_w / 2, glass_top + clip_t
    g, tt, tb = glass_gap, clip_t, clip_back_t
    zb = glass_top - clip_plate_h
    clip = union(box(x0, -tb, zb, x1, 0, top),
                 box(x0, -(tb + g + tt), top - tt, x1, -tb, top),
                 box(x0, -(tb + g + tt), top - tt - hook_len, x1, -(tb + g), top))
    c1 = cut_halfspace(box(x0 - 1, -tb - 1, zb - 1, x1 + 1, -tb + lead_in + 1, zb + lead_in + 1),
                       (x0, -tb + lead_in, zb), (0, 1, 1))
    zb2 = top - tt - hook_len
    c2 = cut_halfspace(box(x0 - 1, -(tb + g) - lead_in - 1, zb2 - 1, x1 + 1, -(tb + g) + 1, zb2 + lead_in + 1),
                       (x0, -(tb + g), zb2 + lead_in), (0, -1, 1))
    cut(clip, c1, c2)
    for z in bolt_zs:
        cut(clip, cyl((xc, clip_pilot_end, z), (xc, 1, z), pilot_d))  # blind pilot hole: the glass side stays solid
    return clip


clips = [make_clip(x) for x in clip_xs]

# The clip screws must not reach the gap where the glass goes, but must bite well into the clip's plate.
assert clip_pilot_end >= -clip_back_t + 1.0, "less than 1 mm of plastic between the clip's pilot hole and the glass side"
assert -bolt_tip_y >= 3.5, "the clip screw barely bites into the clip: use a longer screw"


# Four clip screws and four washers, beside the box (to the right, seen from the front), each its own component so
# they can be hidden or exported one by one (see threaded_screw).
CLIP_SCREWS = [f"Clip Screw {i + 1} (M3x8)" for i in range(4)]
CLIP_WASHERS = [f"Clip Washer {i + 1} (M3)" for i in range(4)]
SAMPLE_XS = [-15.0 - 12 * i for i in range(4)]
SAMPLE_Y = D / 2


def washer_at(x, y):
    w = cyl((x, y, 0), (x, y, washer_t), washer_d)
    cut(w, cyl((x, y, -1), (x, y, washer_t + 1), washer_hole))
    return w


def screw_head(L):
    """M3 pan head with a cross recess, on top of a shank L long."""
    h = bolt_head_h
    hd = cyl((0, 0, L), (0, 0, L + h), bolt_head_d)
    cut(hd, box(-1.6, -0.4, L + h - 1.3, 1.6, 0.4, L + h + 1), box(-0.4, -1.6, L + h - 1.3, 0.4, 1.6, L + h + 1))
    return hd


# --- Fusion document, exports, previews ---------------------------------------------------------
def moved(sh, axis=None, deg=0, origin=(0, 0, 0), shift=(0, 0, 0)):
    sh = tbm.copy(sh)
    if axis:
        m = adsk.core.Matrix3D.create()
        m.setToRotation(math.radians(deg), Vec(*axis), P(*origin))
        tbm.transform(sh, m)
    if any(shift):
        m = adsk.core.Matrix3D.create()
        m.translation = Vec(*(s * CM for s in shift))
        tbm.transform(sh, m)
    return sh


def to_bed(sh, axis=None, deg=0):
    sh = moved(sh, axis, deg)
    bb = sh.boundingBox
    m = adsk.core.Matrix3D.create()
    m.translation = Vec(-(bb.minPoint.x + bb.maxPoint.x) / 2, -(bb.minPoint.y + bb.maxPoint.y) / 2, -bb.minPoint.z)
    tbm.transform(sh, m)
    return sh


def set_view(vp, target, direction, path, ortho=False, up=(0, 0, 1)):
    cam = vp.camera
    cam.isSmoothTransition = False
    cam.cameraType = (adsk.core.CameraTypes.OrthographicCameraType if ortho
                      else adsk.core.CameraTypes.PerspectiveCameraType)
    d = _norm(direction)
    cam.target = P(*target)
    cam.eye = P(*(target[i] + d[i] * 800 for i in range(3)))
    cam.upVector = Vec(*up)
    cam.isFitView = True
    vp.camera = cam
    vp.refresh()
    vp.saveAsImageFile(path, 1200, 900)


def screw_len(b, below):  # longest standard M3 screw that doesn't poke out of what's below the board
    return max(s for s in (6, 8, 10, 12, 16) if s <= 1.6 + b["standoff"] + below - 1)


def threaded_screw(L):
    """M3 pan head screw, L long under the head, standing on its tip at the origin. The thread is built from plain solids (Fusion's
    thread feature crashed Fusion here): a 2.4 mm core with a V-shaped ridge every 0.5 mm (the M3 pitch) out to
    3 mm. The ridges are rings, not one spiral, but the shape and size match a real M3 screw."""
    pitch, r_min, r_maj = 0.5, 1.2, 1.5
    P0 = adsk.core.Point3D.create
    parts = [cyl((0, 0, 0), (0, 0, L + 0.1), 2 * r_min)]
    z = 0.0
    while z + pitch <= L + 1e-6:
        r0 = r_min + 0.15 if z == 0 else r_min  # the first ridge is smaller: a lead-in at the tip
        parts += [tbm.createCylinderOrCone(P0(0, 0, z * CM), r0 * CM, P0(0, 0, (z + pitch / 2) * CM), r_maj * CM),
                  tbm.createCylinderOrCone(P0(0, 0, (z + pitch / 2) * CM), r_maj * CM, P0(0, 0, (z + pitch) * CM),
                                           r_min * CM)]
        z += pitch
    return union(*parts, screw_head(L))


# The 16 screws that join the panels (pan head self-tapping, from outside through a hole in one panel into a pilot
# hole in a block on the other; both printed undersize and drilled out): floor 6 and top 6 (into the side and back
# panels' blocks),
# back 4 (into the side panels' blocks). Each screw ends at least 1 mm short of the bottom of its pilot hole, so it
# never bottoms out or pokes through its block: 8 mm screws into the 8 mm blocks (pilot 7 mm deep), 6 mm screws for
# the top into the side panels' 5 mm blocks (pilot 4 mm deep). Modeled beside the box, each its own component.
JOINT_LEN, TOP_SIDE_LEN = 8.0, 6.0
assert JOINT_LEN - t <= (cleat_h - 1) - 1 and JOINT_LEN - t >= 4, "joint screw length doesn't suit the blocks"
assert TOP_SIDE_LEN - t <= top_pilot - 1 and TOP_SIDE_LEN - t >= 2.5, "top screw length doesn't suit the blocks"
assert JOINT_LEN - t <= side_floor_pilot - 1, "floor screw length doesn't suit the side panels' blocks"
JOINT_SCREWS = ([(f"Joint Screw {i + 1:02d} (M3x{JOINT_LEN:g})", JOINT_LEN) for i in range(12)]
                + [(f"Joint Screw {i + 13:02d} (M3x{TOP_SIDE_LEN:g})", TOP_SIDE_LEN) for i in range(4)])
assert len(JOINT_SCREWS) == len(floor_screws) * 2 + len(SIDE_BACK_Z) * 2
clip_screw_shape = threaded_screw(clip_bolt_len)
joint_screw_shapes = {L: threaded_screw(L) for L in {L for _, L in JOINT_SCREWS}}


def joint_screw_at(i, L):
    return moved(joint_screw_shapes[L], shift=(SAMPLE_XS[0] - 10 * (i % 8), SAMPLE_Y + 30 + 14 * (i // 8), 0))


def sample_key(name):  # "Joint Screw 03 (M3x8)" -> "Joint Screw 03": the size can change, the place stays
    return name.split(" (")[0]


def sample_local(name):
    """A loose screw or washer at the origin, axis +Z, and the point on its axis that marks where it is: the
    screw's tip (so a shorter screw still stands where the old one stood), or the washer's centre."""
    for n, L in JOINT_SCREWS + [(c, clip_bolt_len) for c in CLIP_SCREWS]:
        if n == name:
            return threaded_screw(L) if n in dict(JOINT_SCREWS) else tbm.copy(clip_screw_shape), (0, 0, 0)
    return washer_at(0, 0), (0, 0, washer_t / 2)


def read_placement(body, is_screw):
    """Where the user put a loose screw or washer in Fusion: (marker point, axis), in cm. A screw is found by its
    head top (its biggest flat face), and its marker is its tip; a washer's marker is its centre."""
    flat = max((f for f in body.faces if f.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType),
               key=lambda f: f.area)
    ok, normal = flat.evaluator.getNormalAtPoint(flat.pointOnFace)
    if is_screw:
        bb = body.boundingBox
        c, top = flat.centroid, max(abs((getattr(bb.maxPoint, a) - getattr(bb.minPoint, a))) for a in "xyz")
        return P(*[(getattr(c, a) - getattr(normal, a) * top) / CM for a in "xyz"]), normal
    bb = body.boundingBox
    return P(*[(getattr(bb.minPoint, a) + getattr(bb.maxPoint, a)) / 2 / CM for a in "xyz"]), normal


def placed(name, placement):
    sh, mark = sample_local(name)
    point, axis = placement
    axis.normalize()
    ref = Vec(1, 0, 0) if abs(axis.x) < 0.9 else Vec(0, 1, 0)
    xa = ref.crossProduct(axis); xa.normalize()
    ya = axis.crossProduct(xa)
    origin = P(point.x / CM - axis.x * mark[2], point.y / CM - axis.y * mark[2], point.z / CM - axis.z * mark[2])
    m = adsk.core.Matrix3D.create()
    m.setToAlignCoordinateSystems(P(0, 0, 0), Vec(1, 0, 0), Vec(0, 1, 0), Vec(0, 0, 1), origin, xa, ya, axis)
    tbm.transform(sh, m)
    return sh


PARTS = [("Floor", floor_p), ("Back", back_p), ("Side Left (hinge)", side_left), ("Side Right", side_right),
         ("Top", top_p), ("Fan Holder", holder), ("Clip Left", clips[0]), ("Clip Right", clips[1]),
         ("Door", door), ("PLACEHOLDER Hinge Bottom", hinges[0]), ("PLACEHOLDER Hinge Top", hinges[1]),
         ("PLACEHOLDER Magnetic Catch", catch_p), ("PLACEHOLDER Catch Strike Plate", strike_p),
         *[(n, moved(clip_screw_shape, shift=(x, SAMPLE_Y, 0))) for n, x in zip(CLIP_SCREWS, SAMPLE_XS)],
         *[(n, washer_at(x, SAMPLE_Y + 12)) for n, x in zip(CLIP_WASHERS, SAMPLE_XS)],
         *[(n, joint_screw_at(i, L)) for i, (n, L) in enumerate(JOINT_SCREWS)]]
SAMPLES = CLIP_SCREWS + CLIP_WASHERS + [n for n, _ in JOINT_SCREWS]  # beside the box
PLACEHOLDERS = [n for n, _ in PARTS if n.startswith("PLACEHOLDER")]   # bought parts: shown, never printed
COLORS = {n: "Paint - Enamel Glossy (Yellow)" for n in PLACEHOLDERS + SAMPLES}
KEEP_ALL = [n for n, _ in PARTS]


def run(_context: str):
    """Builds the box in a NEW Fusion document."""
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.DirectDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    _publish(app, design, {})


STAMP = ("AquaNode", "built")  # attribute on each body: the fingerprint of what the script built


def fingerprint(body):
    bb = body.boundingBox
    return "%.3f|" % body.volume + "|".join("%.3f" % (v * 10) for v in (
        bb.minPoint.x, bb.minPoint.y, bb.minPoint.z, bb.maxPoint.x, bb.maxPoint.y, bb.maxPoint.z))


KEPT = set()  # parts left exactly as they are in Fusion during this run


def update_open_document(_context: str = "", rebuild=(), keep=()):
    """Rebuilds the box INSIDE the open Fusion document (e.g. "COMPONENT BOX EDITED"): each part's
    body is replaced in the component with the same name, components for parts that no longer exist
    are deleted, and missing ones are added. Doesn't save the document.

    Parts changed BY HAND in Fusion are KEPT: a body that no longer matches the fingerprint the script
    stamped on it (or, with no stamp, doesn't match what the script builds now) is left as it is, and
    the print files and pictures use it. Bring the change into the script, then name the part in
    `rebuild` to replace it anyway. Parts named in `keep` are never replaced (keep=KEEP_ALL: only re-export the
    print files and pictures from what's in Fusion)."""
    global PARTS
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    assert design.designType == adsk.fusion.DesignTypes.DirectDesignType, "expected a direct-modeling design"
    root = design.rootComponent
    names = {n for n, _ in PARTS}
    # Loose screws and washers stay where the user put them (matched by "Joint Screw 03" etc., even if the size changed)
    sample_names = {sample_key(n): n for n in SAMPLES}
    placements = {}
    for occ in root.occurrences:
        key = sample_key(occ.component.name)
        if key in sample_names and occ.component.bRepBodies.count:
            body = occ.component.bRepBodies.item(0)
            if occ.transform2.translation.length > 1e-9:
                body = body.createForAssemblyContext(occ)
            placements[sample_names[key]] = read_placement(body, "Washer" not in key)
    PARTS = [(n, placed(n, placements[n]) if n in placements else sh) for n, sh in PARTS]
    kept = set()
    for occ in root.occurrences:
        n = occ.component.name
        if n in keep and n in names and occ.component.bRepBodies.count == 1:
            kept.add(n)
            continue
        if n not in names or n in SAMPLES or n in rebuild or occ.component.bRepBodies.count != 1:
            continue
        body = occ.component.bRepBodies.item(0)
        attr = body.attributes.itemByName(*STAMP)
        if fingerprint(body) != (attr.value if attr else fingerprint(dict(PARTS)[n])):
            kept.add(n)
            print("KEPT (changed by hand in Fusion):", n)
    PARTS = [(n, tbm.copy(root.occurrences.itemByName(n + ":1").component.bRepBodies.item(0)) if n in kept else sh)
             for n, sh in PARTS]
    KEPT.clear()
    KEPT.update(kept)
    existing = {}
    for occ in list(root.occurrences):
        if occ.component.name in names:
            existing[occ.component.name] = occ
        elif occ.component.name.startswith(("print_", "tmp_")):  # leftovers of an interrupted run
            print("removed", occ.component.name)
            occ.deleteMe()
        else:  # something the user added by hand: leave it
            print("left alone (not built by the script):", occ.component.name)
    _publish(app, design, existing)


def _publish(app, design, existing):
    root = design.rootComponent

    def add_part(name, sh, color=None):
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = name
        b = occ.component.bRepBodies.add(sh)
        if color:
            lib = app.materialLibraries.itemByName("Fusion Appearance Library")
            src = lib.appearances.itemByName(color) if lib else None
            if src:
                b.appearance = design.appearances.itemByName(color) or design.appearances.addByCopy(src, color)
        return occ

    occs = {}
    for name, sh in PARTS:
        occ = existing.get(name)
        if name in KEPT and occ is not None:  # left untouched
            occs[name] = occ
            continue
        if occ is None:
            occs[name] = add_part(name, sh, COLORS.get(name))
            b = occs[name].component.bRepBodies.item(0)
            b.attributes.add(*STAMP, fingerprint(b))
            continue
        comp = occ.component
        old = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)]
        appearance = old[0].appearance if old else None
        body_name = old[0].name if old else name
        new = comp.bRepBodies.add(sh)
        for b in old:
            b.deleteMe()
        if appearance:
            new.appearance = appearance
        new.name = body_name
        new.attributes.add(*STAMP, fingerprint(new))
        occs[name] = occ

    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):  # stale print files from earlier versions
        if f.endswith((".stl", ".step")):
            os.remove(os.path.join(OUT, f))
    em = design.exportManager
    P_ = dict(PARTS)
    prints = [
        ("floor", to_bed(P_["Floor"]), 1, "as it sits in the box, posts up"),
        ("back", to_bed(P_["Back"], (1, 0, 0), 90), 1, "outside face down"),
        ("side_left", to_bed(P_["Side Left (hinge)"], (0, 1, 0), 90), 1, "outside face down"),
        ("side_right", to_bed(P_["Side Right"], (0, 1, 0), -90), 1, "outside face down"),
        ("top", to_bed(P_["Top"], (1, 0, 0), 180), 1, "outside face down"),
        ("fan_holder", to_bed(P_["Fan Holder"], (0, 1, 0), -90 * fan_out), 1, "plate down, open side up"),
        ("glass_clip", to_bed(P_["Clip Left"], (0, 1, 0), 90), 2, "on its side, U shape flat on the bed"),
        ("door", to_bed(P_["Door"], (1, 0, 0), -90), 1, "outside face down, inner layer up"),
        # No screws or washers: the team uses real metal ones. The modeled ones beside the box only show their size.
    ]
    lines = ["PRINT (PLA or PETG, 3 walls, 20% infill, no supports)"]
    for stem, sh, qty, how in prints:
        assert sh.isSolid and sh.lumps.count == 1, stem
        occ = add_part(f"print_{stem}", sh)
        em.execute(em.createSTEPExportOptions(os.path.join(OUT, f"{stem}.step"), occ.component))
        stl = em.createSTLExportOptions(occ.component.bRepBodies.item(0), os.path.join(OUT, f"{stem}.stl"))
        stl.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        em.execute(stl)
        occ.deleteMe()
        bb = sh.boundingBox
        size = [(getattr(bb.maxPoint, a) - getattr(bb.minPoint, a)) / CM for a in "xyz"]
        mm = [f"{v:.0f}" if v >= 1 else f"{v:.1f}" for v in size]
        vol = f"{sh.volume:.1f}" if sh.volume >= 1 else f"{sh.volume:.2g}"
        lines.append(f"  {qty} x {stem}.stl  {mm[0]} x {mm[1]} x {mm[2]} mm, {vol} cm3, {how}")

    n_joint = len(floor_screws) * 2 + len(SIDE_BACK_Z) * 2
    def drill_line(name, b, where):
        return (f"  {len(b['holes'])} x M3 x {screw_len(b, 1.4 if where == 'floor' else t)} mm self-tapping screw for "
                f"the {name} ({where}, {b['standoff']:g} mm solid " + ("L-shaped corner supports" if b.get("corner_l") else "posts")
                + "): DRILL YOURSELF. Set the board on its engraved outline, mark where its holes land, drill 2.5 mm")
    screws = [drill_line(name, b, "back panel") if b.get("drill") else
              f"  {len(b['holes'])} x M3 x {screw_len(b, t)} mm self-tapping screw for the {name} "
              f"(back panel, {b['standoff']:g} mm standoffs)" for name, b in BACK_BOARDS.items()]
    screws += [drill_line(name, b, "floor") if b.get("drill") else
               f"  {len(b['holes'])} x M3 x {screw_len(b, 1.4)} mm self-tapping screw for the {name} "
               f"(floor, {b['standoff']:g} mm standoffs)" for name, b in FLOOR_BOARDS.items()]
    lines += ["", "HARDWARE",
              f"  ALL SCREW HOLES ARE PRINTED UNDERSIZE (through holes {screw_clear:g} mm, pilot holes {pilot_d:g} mm): "
              "drill them out to suit the screws you buy. For M3 self-tapping screws: through holes 3.2-3.5 mm, "
              "pilot holes 2.5 mm (not deeper than they are).",
              f"  {n_joint - 2 * len(SIDE_FLOOR_Y)} x M3 x {JOINT_LEN:g} mm pan head self-tapping screw to join the panels",
              f"  {2 * len(SIDE_FLOOR_Y)} x M3 x {TOP_SIDE_LEN:g} mm pan head self-tapping screw: top into the side panels (their pilot holes are {top_pilot:g} mm deep)",
              "  (All 16 are modeled beside the box as Joint Screw 01-16, for reference only: real metal screws are "
              f"used, not printed ones.) Every joint screw goes in from OUTSIDE: through a {screw_clear:g} mm hole in one "
              f"panel into a {pilot_d:g} mm pilot hole in a block "
              "on the next panel, so the box can be closed last. Order: floor (from below), back (from behind), top "
              "(from above) last.",
              f"  2 x small butt hinge for the door (about {hinge_len:g} mm long, {hinge_leaf:g} mm leaves), on the left "
              "side (seen from the front): one leaf on the side panel's front strip, one on the door. The panels are "
              f"{t:g} mm thick: use short screws or M2 bolts with nuts. (Yellow placeholders in the model.)",
              f"  1 x small magnetic cabinet catch (about {_cx:g} x {_cy:g} x {_cz:g} mm) with its strike plate, on "
              "the right side: catch inside on the side panel's front strip, strike plate on the face of the door's inner layer; "
              "glue or screw them. A hook and eye fits the same spot. (Yellow placeholders in the model.)",
              *(["  Optional: rubber grommets for the wire holes in the top ("
                 + ", ".join(f"{d:g} mm" for _, d in WIRE_HOLES) + ")"] if WIRE_HOLES else []),
              f"  4 x M3 x {clip_bolt_len:g} mm pan head self-tapping screw + 4 x M3 washer (clips: from inside the box "
              f"through the back panel into a {pilot_d:g} mm pilot hole in the clip; no nut). Not longer: the tip ends "
              f"{bolt_tip_y + clip_back_t:g} mm short of the clip's glass face, so nothing pokes into the glass gap. "
              "(Modeled beside the box as Clip Screw 1-4 and Clip Washer 1-4, for reference only: real metal screws "
              "and washers are used, not printed ones.)",
              f"  1 x {fan_size:g} mm DC fan (4010, {fan_size:g} x {fan_size:g} x {fan_t:g} mm) in the fan holder "
              f"outside the {fan_side} side panel, + 4 x M3 x 16 mm self-tapping screw (through the fan and the holder "
              "into the panel)",
              *screws,
              *([f"  {len(ANCHORS)} x small zip tie (up to 4 mm wide) for the anchors on the floor"] if ANCHORS else []),
              "", "LAYERS, FROM THE GLASS SIDE (Y, mm from the box's back)",
              f"  0-{pcb_layer_y:.0f}  PCB layer: back panel, standoffs, PCB, parts on the PCB "
              "(wires can also run behind the PCB)",
              f"  {pcb_layer_y:.0f}-{min(r[1] for r in rects.values()):g}  wire space",
              f"  {min(r[1] for r in rects.values()):g}-{max(r[3] for r in rects.values()):g}  component layer: "
              + ", ".join(FLOOR_BOARDS) + " on the floor (wire space above them)",
              f"  {max(r[3] for r in rects.values()):g}-{D - t:g}  wire space along the open front"
              + (", with zip-tie anchors" if ANCHORS else ""),
              *(["", "TOP", f"  Wire holes, {WIRE_HOLE_Y:g} mm from the back, left to right seen from the front: "
                 + ", ".join(f"{n} {d:g} mm" for n, _, _, d in wire_holes)] if wire_holes else []),
              *(([] if wire_holes else ["", "TOP"])
                + [f"  {n}: {d:g} mm hole, {x:g} mm from the box's right end, {y:g} mm from the back"
                   for n, x, y, d in TOP_HOLES]),
              "", "SIDES",
              f"  Right side: power jack, {jack_hole[0]:g} x {jack_hole[1]:g} mm square hole centred {jack_y:g} mm from the back and {jack_z:g} mm up, "
              f"just under the slots; the jack's square body fits tightly in the {_jbw:g} x {_jbh:g} mm, {jack_sleeve_h:g} mm deep "
              "sleeve behind it, and the ledge where the hole is smaller stops it being pushed out",
              f"  Vents: {vent_n} slots {vent_w:g} x {vent_h:g} mm on each side panel, {vent_rect[0]:g}-"
              f"{vent_rect[2]:g} mm from the back, {vent_z0:g}-{vent_top:g} mm up",
              f"  {fan_side.capitalize()} side: {fan_size:g} mm fan under the slots, centred {fan_y:g} mm from the back and {fan_z:g} mm "
              f"up ({fan_hole:g} mm opening, screws {fan_hole_pitch:g} mm apart), in a holder that sticks out "
              f"{holder_pad + fan_t:g} mm; its wire leaves through a notch low in the holder's front wall and goes in through a "
              f"{fan_wire_d:g} mm hole just in front of it",
              f"  Both sides: the front {D - side_y1:.0f} mm is left clear (hinges on the left, magnetic catch on the right)",
              "", "DOOR",
              f"  A {W:g} x {H:g} x {door_t:g} mm plate over the whole front, with a {door_lip:g} mm inner layer on its "
              f"inside face that fits into the box's opening ({door_lip_gap:g} mm clearance all round, notched around "
              "the joint blocks), so the door closes properly like a cabinet door. "
              f"Hinges {hinge_zs[0]:g} and "
              f"{hinge_zs[1]:g} mm up on the left; magnetic catch centred {H / 2:g} mm up on the right. Hide the "
              "door and the PLACEHOLDER parts before exporting the panels for printing.",
              "", "BOARDS (seen from the front; x is measured from the box's outside right end)"]
    for name, b in BACK_BOARDS.items():
        (bw, bh), (bx, bz) = b["size"], b["at"]
        lines.append(f"  {name}: {bw:g} x {bh:g} mm on the back panel, x {bx:g}, {bz:g} mm up, "
                     f"{b['standoff']:g} mm off the back"
                     + ("" if b.get("final", True) else "  << NOT FINAL: mounting holes assumed, measure them"))
    for name, b in FLOOR_BOARDS.items():
        (bw, bd), (bx, by) = b["size"], b["at"]
        lines.append(f"  {name}: {bw:g} x {bd:g} mm on the floor, x {bx:g}, {by:g} mm from the back, "
                     f"{b['standoff']:g} mm off the floor, parts {b['h']:g} mm tall"
                     + ("" if b.get("final", True) else "  << NOT FINAL: " + b.get("todo", "size and holes estimated, measure them")))
    lines += ["", f"Outside: {W:g} x {D:g} x {H:g} mm without the door, {W:g} x {D + door_t:g} x {H:g} mm with it. "
              f"Inside: {W - 2 * t:g} x {D - t:g} x {H - 2 * t:g} mm.",
              f"Glass gap {glass_gap:g} mm (fits glass up to {glass_gap - 0.4:g} mm; foam tape if thinner). "
              f"The clips' tops are {-box_drop - clip_t:g} mm under the box's top; the box's top is {-box_drop:g} mm above "
              f"the glass and its bottom "
              f"{H + box_drop:g} mm below the top of the glass; the clips reach {clip_plate_h:g} mm down "
              f"the box's back and {hook_len:g} mm down inside the tank."]
    text = "\n".join(lines)
    with open(os.path.join(OUT, "parts.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")

    em.execute(em.createFusionArchiveExportOptions(os.path.join(HERE, "component_box.f3d"), root))

    # Previews. Stand-in boards (green PCB, blue modules) show where everything goes.
    stand_ins = []
    for name, b in BACK_BOARDS.items():
        (bw, bh), (bx, bz) = b["size"], b["at"]
        y0 = t + b["standoff"]
        stand_ins.append(add_part(f"tmp_{name}", box(bx, y0, bz, bx + bw, y0 + 1.6, bz + bh),
                                  "Paint - Enamel Glossy (Green)"))
        stand_ins.append(add_part(f"tmp_{name}_parts", box(bx + 8, y0 + 1.6, bz + 8, bx + bw - 8, y0 + 1.6 + b["h"],
                                                           bz + bh - 8), "Paint - Enamel Glossy (Yellow)"))
    for name, b in FLOOR_BOARDS.items():
        (bw, bd), (bx, by) = b["size"], b["at"]
        z0 = t + b["standoff"]
        stand_ins.append(add_part(f"tmp_{name}", box(bx, by, z0, bx + bw, by + bd, z0 + 1.6 + b["h"]),
                                  "Paint - Enamel Glossy (Blue)" if b.get("final", True) else "Paint - Enamel Glossy (Red)"))
    stand_ins.append(add_part("tmp_fan", box_out(holder_pad, fan_y - fan_size / 2, fan_z - fan_size / 2,
                                                 holder_pad + fan_t, fan_y + fan_size / 2, fan_z + fan_size / 2),
                              "Paint - Enamel Glossy (Black)"))
    vp = app.activeViewport
    centre = (W / 2, D / 2, H / 2)
    # Anything else in the design (not a part of this script, not a preview stand-in) stays hidden in the pictures.
    foreign = [o for o in root.occurrences if o.isLightBulbOn and not any(o == x for x in list(occs.values()) + stand_ins)]
    for o in foreign:
        o.isLightBulbOn = False

    def show(names):
        for n, o in occs.items():
            o.isLightBulbOn = n in names

    everything = [n for n, _ in PARTS if n not in SAMPLES]
    show(everything)
    set_view(vp, centre, (0.7, -1, 0.5), os.path.join(HERE, "preview_back_clips.png"))
    # Door open (swung out on its hinges' pin), boards inside. The hinges are left out of this one.
    show([n for n in everything if n not in ("Door", "PLACEHOLDER Catch Strike Plate", *PLACEHOLDERS)]
         + ["PLACEHOLDER Magnetic Catch"])
    pivot = (W + hinge_pin_d / 2 - 0.5, D + door_t + hinge_pin_d / 2 - 0.5, 0)
    swung = [add_part(f"tmp_open_{n}", moved(sh, (0, 0, 1), -100, pivot), COLORS.get(n))
             for n, sh in PARTS if n in ("Door", "PLACEHOLDER Catch Strike Plate")]
    set_view(vp, centre, (-0.5, 1, 0.45), os.path.join(HERE, "preview_door_open.png"))
    for o in swung:
        o.deleteMe()
    # Inside, from above, without the top and the door.
    show([n for n in everything if n not in ("Top", "Door", "PLACEHOLDER Catch Strike Plate")])
    set_view(vp, centre, (-0.3, 0.45, 1.4), os.path.join(HERE, "preview_inside.png"))
    # Layers: cut through the box, seen from the side.
    show(["Clip Left", "Clip Right"])
    cuts = [add_part(f"tmp_cut_{n}", cut_halfspace(tbm.copy(sh), (W * 0.75, 0, 0), (-1, 0, 0)))
            for n, sh in PARTS if n not in ("Clip Left", "Clip Right", *PLACEHOLDERS, *SAMPLES)]
    set_view(vp, centre, (-1, 0, 0), os.path.join(HERE, "preview_layers.png"), ortho=True)
    for o in cuts + stand_ins:
        o.deleteMe()
    # Panels pulled apart.
    show([])
    gap = 30.0
    shifts = {"Floor": (0, 0, -gap), "Top": (0, 0, gap), "Back": (0, -gap, 0),
              "Side Left (hinge)": (gap, 0, 0), "Side Right": (-gap, 0, 0),
              "Fan Holder": (2 * gap * fan_out, 0, 0), "Clip Left": (0, -2 * gap, 0), "Clip Right": (0, -2 * gap, 0),
              "Door": (0, gap, 0)}
    exploded = [add_part(f"tmp_x_{n}", moved(sh, shift=shifts[n])) for n, sh in PARTS if n in shifts]
    set_view(vp, centre, (-0.8, 1, 0.7), os.path.join(HERE, "preview_panels.png"))
    for o in exploded:
        o.deleteMe()
    show(everything)
    set_view(vp, centre, (1, 0.9, 0.5), os.path.join(HERE, "preview_left_side.png"))
    set_view(vp, centre, (-0.6, 1, 0.5), os.path.join(HERE, "preview_front.png"))
    # The loose screws and washers, close up (wherever they were put in Fusion).
    show(SAMPLES)
    # their bodies may be hidden in Fusion (the team uses real screws): shown only for this picture
    hidden_bodies = [b for n in SAMPLES for b in occs[n].component.bRepBodies if not b.isLightBulbOn]
    for b in hidden_bodies:
        b.isLightBulbOn = True
    bbs = [sh.boundingBox for n, sh in PARTS if n in SAMPLES]
    hw_centre = tuple((min(getattr(b.minPoint, a) for b in bbs) + max(getattr(b.maxPoint, a) for b in bbs)) / 2 / CM
                      for a in "xyz")
    set_view(vp, hw_centre, (-0.35, 1, 0.9), os.path.join(HERE, "preview_hardware.png"))
    for b in hidden_bodies:
        b.isLightBulbOn = False
    show([n for n, _ in PARTS])
    for o in foreign:
        o.isLightBulbOn = True
    print(text)

