"""Builds the AquaNode Component Box in Autodesk Fusion: a compact box for the electronics that hangs
on the glass of the 4 x 4 in tank with two glass clips (the same hook idea as the Feeder's main body).

The box is a kit of flat panels that screw together: floor, back, left side, right side, top, and a
front DOOR. The door swings on a printed knuckle hinge (left side, seen from the front), seals with a
lip that drops inside the opening, and is held shut by a slide bolt on the top that can be locked
with a pin. Every panel prints flat without supports.

Inside it works in layers, from the glass side forward:
  1. PCB layer: the 3 x 4 inch PCB on standoffs on the back panel, 4 in side along the glass, facing
     the door. With the door open you reach its screws from the front. The cables come up through
     the floor right in front of it.
  2. component layer: the relay module and the DC-DC buck converter on standoffs on the floor.
  3. wire space: behind the PCB, above the relay and buck converter, and a strip behind the door
     with zip-tie anchors.

Run it from Fusion (Utilities > Scripts and Add-Ins, or through the Fusion MCP server):
    import runpy; runpy.run_path(r"<repo>\\cad\\component-box\\build_component_box.py")["run"]("")
It opens a new design with the assembled box and writes, next to this file:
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
    # Box body (without the door)
    "box_w": 112.0,        # outside width along the glass (the tank is 101.6 mm; the clips sit on the glass)
    "box_d": 100.0,        # outside depth from the back to the door
    "box_h": 98.0,         # outside height
    "t": 3.0,              # panel thickness
    # Panel joints: blocks ("cleats") inside the walls; an M3 screw goes through one panel into the block
    "cleat_in": 6.0,       # how far a block sticks out of its wall
    "cleat_l": 8.0,        # block length along the joint
    "cleat_h": 8.0,        # block size along the screw
    "screw_clear": 3.4,    # M3 clearance hole in the panel the screw passes through
    "pilot_d": 2.5,        # pilot hole for M3 self-tapping screws
    # Door
    "door_t": 3.0,
    "lip_h": 6.0,          # lip on the door's inside that drops into the opening and seals it
    "lip_t": 1.6,
    "lip_clear": 0.3,
    "knuckle_r": 3.5,      # hinge knuckles
    "hinge_n": 5,          # knuckles along the hinge: walls get 1st, 3rd, 5th; the door gets the others
    "knuckle_gap": 0.4,
    "knuckle_clear": 0.5,
    "pin_d": 3.4,          # hinge pin: M3 threaded rod (or a 3 mm rod)
    "finger_r": 9.0,       # finger notch on the door's free edge
    # Slide bolt on the top (the lock)
    "bolt_x": 24.0,        # bolt centre, near the door's free edge
    "bolt_w": 8.0, "bolt_th": 4.0, "bolt_len": 46.0, "bolt_clear": 0.4, "bolt_throw": 7.0,
    "lock_pin_d": 3.4,     # lock pin through the front guide and the bolt (M3 screw, or a small padlock shackle)
    # Standoffs
    "post_d": 6.0,
    "board_gap": 8.0,      # minimum space between two boards
    "pcb_parts_h": 25.0,   # room for the parts on the PCB (ESP32 on headers etc.)
    "front_wire_gap": 15.0,  # free strip between the floor boards and the door
    # Cable holes in the floor, in front of the PCB
    "hole_d": 16.0,        # 16 mm grommet; the pH probe's BNC plug passes through
    "hole_cols": 3, "hole_rows": 2, "hole_pitch_x": 26.0, "hole_pitch_y": 18.0, "hole_y0": 26.0,
    # Vents: vertical slots on both side panels
    "vent_n": 4, "vent_w": 2.5, "vent_h": 20.0, "vent_pitch": 7.0, "vent_z0": 62.0, "vent_y": 66.0,
    # Glass clips (same idea as the Feeder's hook; Feeder uses glass_gap 6.4 too)
    "glass_gap": 6.4,      # MEASURE: glass thickness + 0.4
    "clip_t": 4.5,         # clip plate thickness (Feeder: 4.5)
    "clip_w": 24.0,        # clip width along the glass
    "clip_plate_h": 40.0,  # plate bolted to the box's back
    "hook_len": 40.0,      # inner plate inside the tank
    "lead_in": 1.5,        # chamfer on the plates' bottom inner edges so the clip slides onto the glass
    "clip_inset": 22.0,    # clip centre from each end of the box (keeps both clips on the 4 in glass)
    "tank_w": 101.6,       # width of the tank's glass wall the box hangs on
    "bolt_d": 3.4,         # M3 clearance
    "bolt_pitch": 22.0,    # two bolts per clip, one above the other
    "nut_af": 5.8,         # M3 nut across flats + clearance (pocket on the clip's glass side)
    "nut_depth": 2.6,
}
globals().update(PARAMS)
W, D, H = box_w, box_d, box_h

# Where the panel joints are (each is one M3 screw into a block).
SIDE_FLOOR_Y = (45.0, 88.0)    # side panels to the floor and to the top
SIDE_BACK_Z = (30.0, 65.0)     # side panels to the back panel
BACK_FLOOR_X = (40.0, 72.0)    # back panel to the floor and to the top


def corners(w, h, inset):
    return [(inset, inset), (w - inset, inset), (inset, h - inset), (w - inset, h - inset)]


# PCB layer, on the back panel. "at" is the board's corner nearest x=0, z=0, "size" is (along X, along Z).
BACK_BOARDS = {
    "PCB 3x4 in": dict(size=(101.6, 76.2), at=(5.2, 14.0), standoff=10.0, holes=corners(101.6, 76.2, 3.5)),
}
# Component layer, on the floor. "at" is the corner nearest x=0, y=0, "size" is (along X, along Y).
# MEASURE the real modules before printing: these are the common sizes and hole positions.
FLOOR_BOARDS = {
    "Relay module": dict(size=(50.0, 26.0), at=(6.0, 54.0), standoff=6.0,     # 1-channel, 50 x 26 mm
                         holes=corners(50.0, 26.0, 2.5)),
    "Buck converter": dict(size=(43.0, 21.0), at=(64.0, 54.0), standoff=6.0,  # LM2596 size, 43 x 21 mm
                           holes=corners(43.0, 21.0, 3.0)),
}
# Zip-tie anchors on the floor behind the door: (x, y). The tie goes through the tunnel under the bundle.
ANCHORS = [(22.0, 89.0), (56.0, 89.0), (90.0, 89.0)]
HOLE_USES = ["pH", "turbidity", "temperature", "pump", "servo", "power (DC barrel)"]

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


def rect_circle_dist(x0, y0, x1, y1, cx, cy):
    return math.hypot(max(x0 - cx, 0, cx - x1), max(y0 - cy, 0, cy - y1))


def rects_gap(a, b):
    return max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3])


def segments(z0, z1, n, gap):
    L = (z1 - z0 - (n - 1) * gap) / n
    return [(z0 + i * (L + gap), z0 + i * (L + gap) + L) for i in range(n)]


# --- Layout and checks --------------------------------------------------------------------------
clip_xs = (clip_inset, W - clip_inset)
bolt_zs = (H - clip_t - clip_plate_h / 2 + bolt_pitch / 2, H - clip_t - clip_plate_h / 2 - bolt_pitch / 2)
assert clip_xs[1] - clip_xs[0] + clip_w <= tank_w - 4, "the clips don't both fit on the tank's glass"

hinge_x, axis_y = W - knuckle_r, D - knuckle_r          # hinge axis (left side, seen from the front)
hinge_segs = segments(t, H - t, hinge_n, knuckle_gap)
wall_segs, door_segs = hinge_segs[0::2], hinge_segs[1::2]
notch_x = hinge_x - knuckle_r - 0.9                      # door material left of this would hit the wall knuckles

side_back_cleats = [(t, t + cleat_in, z - cleat_l / 2, z + cleat_l / 2) for z in SIDE_BACK_Z] + \
                   [(W - t - cleat_in, W - t, z - cleat_l / 2, z + cleat_l / 2) for z in SIDE_BACK_Z]
back_cleats_xz = [(x - cleat_l / 2, t, x + cleat_l / 2, t + cleat_h) for x in BACK_FLOOR_X] + \
                 [(x - cleat_l / 2, H - t - cleat_h, x + cleat_l / 2, H - t) for x in BACK_FLOOR_X]
back_blocks_xz = [(c[0], c[2], c[1], c[3]) for c in side_back_cleats] + back_cleats_xz  # (x0, z0, x1, z1)

for name, b in BACK_BOARDS.items():
    (bw, bh), (bx, bz) = b["size"], b["at"]
    assert bx >= t + 1 and bx + bw <= W - t - 1, f"{name} is too wide for the box"
    assert bz >= t + 8 and bz + bh <= H - t - 2, f"{name} doesn't fit between the floor and the top"
    for hx, hz in b["holes"]:
        post = (bx + hx - post_d / 2, bz + hz - post_d / 2, bx + hx + post_d / 2, bz + hz + post_d / 2)
        for blk in back_blocks_xz:
            assert rects_gap(post, blk) >= 1, f"{name}: a standoff hits a joint block on the back"
    assert b["standoff"] > cleat_in + 1, f"{name}: standoff too short to clear the joint blocks behind the PCB"
pcb_layer_y = t + max(b["standoff"] for b in BACK_BOARDS.values()) + 1.6 + pcb_parts_h

hx_span = hole_pitch_x * (hole_cols - 1)
hole_xy = [(W / 2 - hx_span / 2 + i * hole_pitch_x, hole_y0 + j * hole_pitch_y)
           for j in range(hole_rows) for i in range(hole_cols)][:len(HOLE_USES)]
assert len(hole_xy) == len(HOLE_USES), "not enough cable holes"
floor_screws = [(t + cleat_in / 2, y) for y in SIDE_FLOOR_Y] + [(W - t - cleat_in / 2, y) for y in SIDE_FLOOR_Y] + \
               [(x, t + cleat_in / 2) for x in BACK_FLOOR_X]
side_floor_blocks = [(t, y - cleat_l / 2, t + cleat_in, y + cleat_l / 2) for y in SIDE_FLOOR_Y] + \
                    [(W - t - cleat_in, y - cleat_l / 2, W - t, y + cleat_l / 2) for y in SIDE_FLOOR_Y]
for hx, hy in hole_xy:
    for blk in side_floor_blocks:
        assert rect_circle_dist(*blk, hx, hy) >= hole_d / 2 + 1, "a cable hole hits a joint block"
rects = {}
for name, b in FLOOR_BOARDS.items():
    (bw, bd), (bx, by) = b["size"], b["at"]
    r = (bx, by, bx + bw, by + bd)
    assert r[0] >= t + 1 and r[2] <= W - t - 1, f"{name} is too wide for the box"
    assert r[1] >= pcb_layer_y, f"{name} is in the PCB layer; move it forward"
    assert r[3] <= D - lip_h - front_wire_gap + 6, f"{name} leaves no wire space behind the door"
    for hx, hy in hole_xy:
        assert rect_circle_dist(*r, hx, hy) >= hole_d / 2 + 2, f"{name} covers a cable hole"
    for blk in side_floor_blocks:
        assert rects_gap(r, blk) >= 1, f"{name} hits a joint block"
    for other, o in rects.items():
        assert rects_gap(r, o) >= board_gap, f"{name} and {other} are closer than {board_gap} mm"
    rects[name] = r


def cleat_with_pilot(x0, y0, z0, x1, y1, z1, pilot_from, pilot_axis):
    """A joint block, and the pilot hole for its screw (starting at pilot_from, going along pilot_axis)."""
    blk = box(x0, y0, z0, x1, y1, z1)
    end = tuple(pilot_from[i] + pilot_axis[i] * (cleat_h - 1) for i in range(3))
    return blk, cyl(pilot_from, end, pilot_d)


# --- Floor ---------------------------------------------------------------------------------------
floor_p = box(0, 0, 0, W, D, t)
for name, b in FLOOR_BOARDS.items():
    bx, by = b["at"]
    for hx, hy in b["holes"]:
        union(floor_p, cyl((bx + hx, by + hy, t - 0.2), (bx + hx, by + hy, t + b["standoff"]), post_d))
for ax, ay in ANCHORS:  # zip-tie anchor: a small block with a tunnel along X under the wire bundle
    union(floor_p, box(ax - 4, ay - 3, t - 0.2, ax + 4, ay + 3, t + 6))
for ax, ay in ANCHORS:
    cut(floor_p, box(ax - 5, ay - 2.25, t + 1.5, ax + 5, ay + 2.25, t + 3.7))
for name, b in FLOOR_BOARDS.items():
    bx, by = b["at"]
    for hx, hy in b["holes"]:
        cut(floor_p, cyl((bx + hx, by + hy, 1.0), (bx + hx, by + hy, t + b["standoff"] + 1), pilot_d))
for x, y in hole_xy:
    cut(floor_p, cyl((x, y, -1), (x, y, t + 1), hole_d))
for x, y in floor_screws:
    cut(floor_p, cyl((x, y, -1), (x, y, t + 1), screw_clear))
cut(floor_p, cyl((hinge_x, axis_y, -1), (hinge_x, axis_y, t + 1), pin_d))  # hinge pin goes in from below

# --- Top -----------------------------------------------------------------------------------------
top_p = box(0, 0, H - t, W, D, H)
for x, y in floor_screws:
    cut(top_p, cyl((x, y, H - t - 1), (x, y, H + 1), screw_clear))
cut(top_p, cyl((hinge_x, axis_y, H - t - 1), (hinge_x, axis_y, H + 1), pin_d))
# Slide bolt guides (two bridges) on the top, near the door's free edge.
bolt_ch = (bolt_x - bolt_w / 2 - bolt_clear, bolt_x + bolt_w / 2 + bolt_clear, H + bolt_th + bolt_clear)
guide_ys = (D - 34.0, D - 14.0)
for gy in guide_ys:
    g = box(bolt_ch[0] - 4, gy, H - 0.2, bolt_ch[1] + 4, gy + 6, bolt_ch[2] + 2.4)
    cut(g, box(bolt_ch[0], gy - 1, H - 1, bolt_ch[1], gy + 7, bolt_ch[2]))
    union(top_p, g)
lock_y = guide_ys[1] + 3  # lock pin: through the front guide's roof and the bolt, blind into the top
cut(top_p, cyl((bolt_x, lock_y, H - 1), (bolt_x, lock_y, bolt_ch[2] + 3), lock_pin_d))

# The slide bolt (separate part). Locked: its front end is in the door's tab; unlocked: pulled back.
bolt_y1 = D + door_t + 3.0   # front end when locked
bolt_y0 = bolt_y1 - bolt_len
assert bolt_y0 + 3 < guide_ys[0] - 0.5, "the bolt's handle hits the rear guide"
assert bolt_y1 - bolt_throw < D - 0.5 and bolt_y0 + 3 - bolt_throw < guide_ys[0], "bolt throw too short"
slide_bolt = box(bolt_x - bolt_w / 2, bolt_y0, H, bolt_x + bolt_w / 2, bolt_y1, H + bolt_th)
union(slide_bolt, box(bolt_x - bolt_w / 2, bolt_y0, H, bolt_x + bolt_w / 2, bolt_y0 + 3, H + bolt_th + 8))  # handle
cut(slide_bolt, cyl((bolt_x, lock_y, H - 1), (bolt_x, lock_y, H + bolt_th + 1), lock_pin_d))

# --- Back panel ----------------------------------------------------------------------------------
back_p = box(0, 0, t, W, t, H - t)
for x in BACK_FLOOR_X:
    for z0, z1, pz, sgn in ((t, t + cleat_h, t, 1), (H - t - cleat_h, H - t, H - t, -1)):
        blk, pil = cleat_with_pilot(x - cleat_l / 2, t - 0.2, z0, x + cleat_l / 2, t + cleat_in, z1,
                                    (x, t + cleat_in / 2, pz - sgn * 0.01), (0, 0, sgn))
        union(back_p, blk)
        cut(back_p, pil)
for name, b in BACK_BOARDS.items():
    bx, bz = b["at"]
    for hx, hz in b["holes"]:
        union(back_p, cyl((bx + hx, t - 0.2, bz + hz), (bx + hx, t + b["standoff"], bz + hz), post_d))
for name, b in BACK_BOARDS.items():
    bx, bz = b["at"]
    for hx, hz in b["holes"]:
        cut(back_p, cyl((bx + hx, 1.0, bz + hz), (bx + hx, t + b["standoff"] + 1, bz + hz), pilot_d))
for x in (t + cleat_in / 2, W - t - cleat_in / 2):  # screws into the side panels' blocks
    for z in SIDE_BACK_Z:
        cut(back_p, cyl((x, -1, z), (x, t + 1, z), screw_clear))
for x in clip_xs:  # clip bolts
    for z in bolt_zs:
        cut(back_p, cyl((x, -1, z), (x, t + 1, z), bolt_d))


# --- Side panels ---------------------------------------------------------------------------------
def side_panel(hinge):
    """Right side (x=0, the door's free edge) or left side (x=W, the hinge)."""
    x0, x1 = (W - t, W) if hinge else (0, t)
    xi, s = (W - t, -1) if hinge else (t, 1)  # inner face, and the direction into the box
    p = box(x0, t, t, x1, D, H - t)
    bx0, bx1 = (xi - cleat_in, xi + 0.2) if hinge else (xi - 0.2, xi + cleat_in)
    xc = xi + s * cleat_in / 2
    for y in SIDE_FLOOR_Y:
        for z0, z1, pz, sgn in ((t, t + cleat_h, t, 1), (H - t - cleat_h, H - t, H - t, -1)):
            blk, pil = cleat_with_pilot(bx0, y - cleat_l / 2, z0, bx1, y + cleat_l / 2, z1,
                                        (xc, y, pz - sgn * 0.01), (0, 0, sgn))
            union(p, blk)
            cut(p, pil)
    for z in SIDE_BACK_Z:
        blk, pil = cleat_with_pilot(bx0, t, z - cleat_l / 2, bx1, t + cleat_h, z + cleat_l / 2,
                                    (xc, t - 0.01, z), (0, 1, 0))
        union(p, blk)
        cut(p, pil)
    vspan = vent_pitch * (vent_n - 1)
    for i in range(vent_n):
        y = vent_y - vspan / 2 + i * vent_pitch - vent_w / 2
        cut(p, box(x0 - 1, y, vent_z0, x1 + 1, y + vent_w, vent_z0 + vent_h))
    if hinge:
        for a, b_ in wall_segs:
            union(p, cyl((hinge_x, axis_y, a), (hinge_x, axis_y, b_), 2 * knuckle_r))
        for a, b_ in door_segs:  # room for the door's knuckles to turn
            cut(p, box(W - t - 1, axis_y - knuckle_r - knuckle_clear, a - knuckle_gap, W + 1, D + 1, b_ + knuckle_gap))
        cut(p, cyl((hinge_x, axis_y, 0), (hinge_x, axis_y, H), pin_d))
    return p


side_left = side_panel(hinge=True)
side_right = side_panel(hinge=False)

# --- Door ----------------------------------------------------------------------------------------
door = box(0, D, 0, W, D + door_t, H)
c = t + lip_clear
lip = box(c, D - lip_h, c, W - c, D + 0.1, H - c)
cut(lip, box(c + lip_t, D - lip_h - 1, c + lip_t, W - c - lip_t, D + 1, H - c - lip_t))
union(door, lip)
union(door, box(bolt_ch[0] - 6, D, H - 0.1, bolt_ch[1] + 6, D + door_t, H + bolt_th + 6))  # tab for the bolt
cut(door, box(bolt_ch[0], D - 1, H - 1, bolt_ch[1], D + door_t + 1, bolt_ch[2]))
for a, b_ in door_segs:
    union(door, cyl((hinge_x, axis_y, a), (hinge_x, axis_y, b_), 2 * knuckle_r))
for a, b_ in wall_segs:  # make room for the wall's knuckles
    cut(door, box(notch_x, D - lip_h - 1, a - knuckle_gap, W + 1, D + door_t + 1, b_ + knuckle_gap))
cut(door, box(notch_x, D - 1, -1, W + 1, D + door_t + 1, t + knuckle_gap),       # clear the floor and the top
    box(notch_x, D - 1, H - t - knuckle_gap, W + 1, D + door_t + 1, H + 1))     # as the door swings
cut(door, cyl((hinge_x, axis_y, 0), (hinge_x, axis_y, H), pin_d))
cut(door, cyl((0, D - 0.5, H / 2), (0, D + door_t + 1, H / 2), 2 * finger_r))  # finger notch on the free edge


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


def make_clip(xc):
    """Inverted-U hook: plate on the box's back, bridge over the glass, inner plate down into the tank.
    The bridge's top is level with the box's top edge."""
    x0, x1, top = xc - clip_w / 2, xc + clip_w / 2, H
    g, tt = glass_gap, clip_t
    zb = top - tt - clip_plate_h
    clip = union(box(x0, -tt, zb, x1, 0, top),
                 box(x0, -(2 * tt + g), top - tt, x1, -tt, top),
                 box(x0, -(2 * tt + g), top - tt - hook_len, x1, -(tt + g), top))
    c1 = cut_halfspace(box(x0 - 1, -tt - 1, zb - 1, x1 + 1, -tt + lead_in + 1, zb + lead_in + 1),
                       (x0, -tt + lead_in, zb), (0, 1, 1))
    zb2 = top - tt - hook_len
    c2 = cut_halfspace(box(x0 - 1, -(tt + g) - lead_in - 1, zb2 - 1, x1 + 1, -(tt + g) + 1, zb2 + lead_in + 1),
                       (x0, -(tt + g), zb2 + lead_in), (0, -1, 1))
    cut(clip, c1, c2)
    for z in bolt_zs:
        cut(clip, cyl((xc, -tt - 1, z), (xc, 1, z), bolt_d))
        cut(clip, hex_prism(xc, z, -tt - 0.01, -tt + nut_depth, nut_af))
    return clip


clips = [make_clip(x) for x in clip_xs]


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


def run(_context: str):
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.DirectDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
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

    parts = [("Floor", floor_p), ("Back", back_p), ("Side Left (hinge)", side_left),
             ("Side Right", side_right), ("Top", top_p), ("Door", door), ("Slide Bolt", slide_bolt),
             ("Clip Left", clips[0]), ("Clip Right", clips[1])]
    occs = {name: add_part(name, sh) for name, sh in parts}

    os.makedirs(OUT, exist_ok=True)
    em = design.exportManager
    prints = [
        ("floor", to_bed(floor_p), 1, "as it sits in the box, standoffs up"),
        ("back", to_bed(back_p, (1, 0, 0), 90), 1, "outside face down"),
        ("side_left_hinge", to_bed(side_left, (0, 1, 0), 90), 1, "outside face down"),
        ("side_right", to_bed(side_right, (0, 1, 0), -90), 1, "outside face down"),
        ("top", to_bed(top_p), 1, "as it sits on the box, bolt guides up"),
        ("door", to_bed(door, (1, 0, 0), -90), 1, "outside face down, lip up"),
        ("slide_bolt", to_bed(slide_bolt), 1, "flat, handle up"),
        ("glass_clip", to_bed(clips[0], (0, 1, 0), 90), 2, "on its side, U shape flat on the bed"),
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
        lines.append(f"  {qty} x {stem}.stl  {size[0]:.0f} x {size[1]:.0f} x {size[2]:.0f} mm, "
                     f"{sh.volume:.1f} cm3, {how}")

    n_joint = len(floor_screws) * 2 + len(SIDE_BACK_Z) * 2
    screws = [f"  {len(b['holes'])} x M3 x {screw_len(b, t)} mm self-tapping screw for the {name} "
              f"(back panel, {b['standoff']:g} mm standoffs)" for name, b in BACK_BOARDS.items()]
    screws += [f"  {len(b['holes'])} x M3 x {screw_len(b, 1.4)} mm self-tapping screw for the {name} "
               f"(floor, {b['standoff']:g} mm standoffs)" for name, b in FLOOR_BOARDS.items()]
    lines += ["", "HARDWARE",
              f"  {n_joint} x M3 x 10 mm self-tapping screw to join the panels",
              f"  1 x M3 threaded rod, {H + 6:.0f} mm, + 2 M3 nuts: the hinge pin (or a 3 mm rod)",
              "  1 x M3 x 12 mm screw: the lock pin (or a small padlock with a shackle up to 3 mm)",
              "  4 x M3 x 12 mm bolt + 4 x M3 nut (clips: bolt head inside the box, nut in the clip's hex pocket)",
              *screws,
              f"  {len(HOLE_USES)} x 16 mm rubber grommet (optional) for the floor holes: {', '.join(HOLE_USES)}",
              f"  {len(ANCHORS)} x small zip tie (up to 4 mm wide) for the anchors on the floor",
              "  Optional: 3 mm foam tape on the door's inside edge, for a tighter seal",
              "", "LAYERS, FROM THE GLASS SIDE (Y, mm from the box's back)",
              f"  0-{pcb_layer_y:.0f}  PCB layer: back panel, standoffs, PCB, parts on the PCB "
              "(cable holes in the floor here; wires can also run behind the PCB)",
              f"  {pcb_layer_y:.0f}-{min(r[1] for r in rects.values()):g}  wire space",
              f"  {min(r[1] for r in rects.values()):g}-{max(r[3] for r in rects.values()):g}  component layer: "
              + ", ".join(FLOOR_BOARDS) + " on the floor (wire space above them)",
              f"  {max(r[3] for r in rects.values()):g}-{D - lip_h:g}  wire space behind the door, with zip-tie anchors",
              f"  {D - lip_h:g}-{D + door_t:g}  door (its lip drops {lip_h:g} mm into the opening)",
              "", "BOARDS (seen from the front; x is measured from the box's outside right end)"]
    for name, b in BACK_BOARDS.items():
        (bw, bh), (bx, bz) = b["size"], b["at"]
        lines.append(f"  {name}: {bw:g} x {bh:g} mm on the back panel, x {bx:g}, {bz:g} mm up, "
                     f"{b['standoff']:g} mm off the back")
    for name, b in FLOOR_BOARDS.items():
        (bw, bd), (bx, by) = b["size"], b["at"]
        lines.append(f"  {name}: {bw:g} x {bd:g} mm on the floor, x {bx:g}, {by:g} mm from the back, "
                     f"{b['standoff']:g} mm off the floor")
    lines += ["", f"Outside: {W:g} x {D + door_t:g} x {H:g} mm with the door. "
              f"Inside: {W - 2 * t:g} x {D - t:g} x {H - 2 * t:g} mm.",
              f"Glass gap {glass_gap:g} mm (fits glass up to {glass_gap - 0.4:g} mm; foam tape if thinner). "
              f"The box hangs {H - clip_t:g} mm below the top of the glass."]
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
    for name, b in FLOOR_BOARDS.items():
        (bw, bd), (bx, by) = b["size"], b["at"]
        z0 = t + b["standoff"]
        stand_ins.append(add_part(f"tmp_{name}", box(bx, by, z0, bx + bw, by + bd, z0 + 1.6),
                                  "Paint - Enamel Glossy (Blue)"))
    vp = app.activeViewport
    centre = (W / 2, D / 2, H / 2)

    def show(names):
        for n, o in occs.items():
            o.isLightBulbOn = n in names

    everything = [n for n, _ in parts]
    show(everything)
    set_view(vp, centre, (0.7, -1, 0.5), os.path.join(HERE, "preview_back_clips.png"))
    # Door open (turned 110 degrees on its hinge).
    show([n for n in everything if n != "Door"])
    door_open = add_part("tmp_door_open", moved(door, (0, 0, 1), -110, (hinge_x, axis_y, 0)))
    set_view(vp, (W / 2, D, H / 2), (-0.35, 1, 0.45), os.path.join(HERE, "preview_open.png"))
    door_open.deleteMe()
    # Inside, from above, without the top and the door.
    show([n for n in everything if n not in ("Top", "Door", "Slide Bolt")])
    set_view(vp, centre, (-0.3, 0.45, 1.4), os.path.join(HERE, "preview_inside.png"))
    # Layers: cut through the box, seen from the side.
    show(["Clip Left", "Clip Right"])
    cuts = [add_part(f"tmp_cut_{n}", cut_halfspace(tbm.copy(sh), (W * 0.75, 0, 0), (-1, 0, 0)))
            for n, sh in parts if n not in ("Clip Left", "Clip Right", "Slide Bolt")]
    set_view(vp, centre, (-1, 0, 0), os.path.join(HERE, "preview_layers.png"), ortho=True)
    for o in cuts + stand_ins:
        o.deleteMe()
    # Panels pulled apart.
    show([])
    gap = 30.0
    shifts = {"Floor": (0, 0, -gap), "Top": (0, 0, gap), "Slide Bolt": (0, 0, gap), "Back": (0, -gap, 0),
              "Side Left (hinge)": (gap, 0, 0), "Side Right": (-gap, 0, 0), "Door": (0, gap, 0),
              "Clip Left": (0, -2 * gap, 0), "Clip Right": (0, -2 * gap, 0)}
    exploded = [add_part(f"tmp_x_{n}", moved(sh, shift=shifts[n])) for n, sh in parts]
    set_view(vp, centre, (-0.8, 1, 0.7), os.path.join(HERE, "preview_panels.png"))
    for o in exploded:
        o.deleteMe()
    show(everything)
    set_view(vp, centre, (-0.6, 1, 0.5), os.path.join(HERE, "preview_front.png"))
    print(text)
