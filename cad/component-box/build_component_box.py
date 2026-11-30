"""Builds the AquaNode Component Box in Autodesk Fusion: a compact box for the electronics that hangs
on the glass of the 4 x 4 in tank with two glass clips (the same hook idea as the Feeder's main body).

Inside it works in layers, from the glass side forward:
  1. back wall (the clips are bolted to it), then a small gap for wires and the clip bolt heads
  2. PCB layer: a removable MOUNT PLATE slides down into slots in the side walls. It faces the hooks
     and carries the 3 x 4 inch PCB, 4 in side along the glass. Screw the PCB to the plate outside the
     box, then drop the plate in. The cables come up through the floor in front of it.
  3. component layer: the relay module and the DC-DC buck converter on standoffs on the floor, side
     by side. They are screwed in from above.
  4. wire space: above the relay and buck converter, and a strip along the front with zip-tie anchors.

Run it from Fusion (Utilities > Scripts and Add-Ins, or through the Fusion MCP server):
    import runpy; runpy.run_path(r"<repo>\\cad\\component-box\\build_component_box.py")["run"]("")
It opens a new design with the assembled box and writes, next to this file:
    component_box.f3d                       the assembled design (open in Fusion)
    print/<part>.step + .stl, parts.txt     one file per part, already in its print orientation
    preview_*.png                           pictures of the box, its inside and its layers

To change a size, edit PARAMS / PLATE_BOARDS / FLOOR_BOARDS / ANCHORS and run the script again.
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
    # Box
    "box_w": 112.0,        # outside width along the glass (the tank is 101.6 mm; the clips sit on the glass)
    "box_d": 100.0,        # outside depth, away from the glass
    "box_h": 98.0,         # outside height (without the lid)
    "wall": 2.4,
    "floor": 2.4,
    "corner_r": 4.0,       # rounded vertical corners
    # Lid
    "lid_t": 2.4,
    "lip_h": 6.0,          # lip that drops inside the box walls
    "lip_t": 1.6,
    "lid_clear": 0.3,      # gap between lip and box wall, each side
    # Mount plate (PCB layer) and the slots that hold it
    "plate_t": 3.0,
    "plate_gap": 6.0,      # gap between the back wall and the plate (clip bolt heads, wires)
    "slot_clear": 0.6,     # slot is plate_t + this
    "rib_in": 2.0,         # how far the slot's ribs stick out of the side walls
    "rib_t": 2.4,          # thickness of the front rib
    "plate_side_clear": 0.4,
    "plate_top_clear": 1.0,  # gap between the plate's top and the lid's lip, so the lid holds it down
    "pcb_parts_h": 25.0,   # room for the parts on the PCB (ESP32 on headers etc.)
    # Standoffs
    "post_d": 6.5,
    "pilot_d": 2.5,        # pilot hole for M3 self-tapping screws (2.8 for plain M3 bolts + nuts)
    "board_gap": 8.0,      # minimum space between two boards
    "front_wire_gap": 15.0,  # free strip between the floor boards and the front wall
    # Cable holes in the floor, in front of the PCB layer
    "hole_d": 16.0,        # 16 mm grommet; the pH probe's BNC plug passes through
    "hole_cols": 3, "hole_rows": 2, "hole_pitch_x": 26.0, "hole_pitch_y": 18.0,
    # Vents: vertical slots high on both short sides
    "vent_n": 4, "vent_w": 2.5, "vent_h": 20.0, "vent_pitch": 7.0, "vent_from_top": 12.0,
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


def corners(w, h, inset):
    return [(inset, inset), (w - inset, inset), (inset, h - inset), (w - inset, h - inset)]


# PCB layer, on the mount plate. "at" is the board's corner nearest x=0, z=0 (box coordinates),
# "size" is (width along X, height along Z), "holes" are measured from that corner.
PLATE_BOARDS = {
    "PCB 3x4 in": dict(size=(101.6, 76.2), at=(5.2, 14.0), standoff=8.0, holes=corners(101.6, 76.2, 3.5)),
}
# Component layer, on the floor. "at" is the corner nearest x=0, y=0, "size" is (along X, along Y).
# MEASURE the real modules before printing: these are the common sizes and hole positions.
FLOOR_BOARDS = {
    "Relay module": dict(size=(50.0, 26.0), at=(6.0, 54.0), standoff=6.0,     # 1-channel, 50 x 26 mm
                         holes=corners(50.0, 26.0, 2.5)),
    "Buck converter": dict(size=(43.0, 21.0), at=(64.0, 54.0), standoff=6.0,  # LM2596 size, 43 x 21 mm
                           holes=corners(43.0, 21.0, 3.0)),
}
# Zip-tie anchors on the floor along the front: (x, y). The tie goes through the tunnel under the bundle.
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
    for t in tools:
        assert tbm.booleanOperation(a, t, kind), "boolean operation failed"
    return a


def union(a, *t):
    return _bool(adsk.fusion.BooleanTypes.UnionBooleanType, a, t)


def cut(a, *t):
    return _bool(adsk.fusion.BooleanTypes.DifferenceBooleanType, a, t)


def common(a, *t):
    return _bool(adsk.fusion.BooleanTypes.IntersectionBooleanType, a, t)


def cut_halfspace(body, pt, n):
    """Removes the part of body on the side of the plane (through pt) that n points to."""
    n = _norm(n)
    u = _norm(_cross(n, (1, 0, 0) if abs(n[0]) < 0.9 else (0, 1, 0)))
    w = _cross(n, u)  # u x w = n, so the box's height runs along n
    s = 2000.0
    c = tuple(pt[i] + n[i] * s / 2 for i in range(3))
    obb = adsk.core.OrientedBoundingBox3D.create(P(*c), Vec(*u), Vec(*w), s * CM, s * CM, s * CM)
    return cut(body, tbm.createBox(obb))


def rounded_box(x0, y0, z0, w, d, h, r):
    if r <= 0:
        return box(x0, y0, z0, x0 + w, y0 + d, z0 + h)
    b = union(box(x0 + r, y0, z0, x0 + w - r, y0 + d, z0 + h),
              box(x0, y0 + r, z0, x0 + w, y0 + d - r, z0 + h))
    for cx in (x0 + r, x0 + w - r):
        for cy in (y0 + r, y0 + d - r):
            union(b, cyl((cx, cy, z0), (cx, cy, z0 + h), 2 * r))
    return b


def rect_circle_dist(x0, y0, x1, y1, cx, cy):
    return math.hypot(max(x0 - cx, 0, cx - x1), max(y0 - cy, 0, cy - y1))


# --- Layout -------------------------------------------------------------------------------------
plate_y0 = wall + plate_gap                 # plate's back face (it rests against the back rib)
plate_y1 = plate_y0 + plate_t               # plate's front face: the PCB standoffs start here
slot_y1 = plate_y1 + slot_clear             # front rib starts here
rib_y1 = slot_y1 + rib_t
plate_x0, plate_x1 = wall + plate_side_clear, box_w - wall - plate_side_clear
plate_top = box_h - lip_h - plate_top_clear
rib_top = box_h - lip_h - 0.5
post_xmin, post_xmax = wall + rib_in + 0.5, box_w - wall - rib_in - 0.5  # plate posts must pass the ribs
pcb_layer_y = plate_y1 + max(b["standoff"] for b in PLATE_BOARDS.values()) + 1.6 + pcb_parts_h

clip_xs = (clip_inset, box_w - clip_inset)
bolt_zs = (box_h - clip_t - clip_plate_h / 2 + bolt_pitch / 2,
           box_h - clip_t - clip_plate_h / 2 - bolt_pitch / 2)
assert clip_xs[1] - clip_xs[0] + clip_w <= tank_w - 4, "the clips don't both fit on the tank's glass"
assert plate_gap >= 3.5, "plate_gap must leave room for the clip bolt heads"

for name, b in PLATE_BOARDS.items():
    (bw, bh), (bx, bz) = b["size"], b["at"]
    assert bz >= floor + 8, f"{name} is too close to the floor"
    assert bz + bh <= plate_top, f"{name} sticks out above the mount plate"
    for hx, hz in b["holes"]:
        assert post_xmin <= bx + hx - post_d / 2 and bx + hx + post_d / 2 <= post_xmax, \
            f"{name}: a standoff hits the side-wall ribs; move the board or widen the box"

hx_span, hy_span = hole_pitch_x * (hole_cols - 1), hole_pitch_y * (hole_rows - 1)
hole_y_first = rib_y1 + 1 + hole_d / 2
hole_xy = [(box_w / 2 - hx_span / 2 + i * hole_pitch_x, hole_y_first + j * hole_pitch_y)
           for j in range(hole_rows) for i in range(hole_cols)]
assert len(hole_xy) >= len(HOLE_USES), "not enough cable holes"
assert hx_span + hole_d <= box_w - 2 * wall - 4, "cable holes don't fit across the floor"

rects = {}
for name, b in FLOOR_BOARDS.items():
    (bw, bd), (bx, by) = b["size"], b["at"]
    r = (bx, by, bx + bw, by + bd)
    assert r[0] >= wall + 1 and r[2] <= box_w - wall - 1, f"{name} is too wide for the box"
    assert r[1] >= pcb_layer_y, f"{name} is in the PCB layer; move it forward"
    assert r[3] <= box_d - wall - front_wire_gap, f"{name} leaves no wire space at the front"
    for hx, hy in hole_xy:
        assert rect_circle_dist(*r, hx, hy) >= hole_d / 2 + 2, f"{name} covers a cable hole"
    for other, o in rects.items():
        gap = max(o[0] - r[2], r[0] - o[2], o[1] - r[3], r[1] - o[3])
        assert gap >= board_gap, f"{name} and {other} are closer than {board_gap} mm"
    rects[name] = r

# --- Box -----------------------------------------------------------------------------------------
body = rounded_box(0, 0, 0, box_w, box_d, box_h, corner_r)
cut(body, rounded_box(wall, wall, floor, box_w - 2 * wall, box_d - 2 * wall, box_h, max(corner_r - wall, 0.5)))

# Ribs on both side walls: the back rib holds the plate off the back wall, the front rib keeps it there.
for x0, x1 in ((wall - 0.2, wall + rib_in), (box_w - wall - rib_in, box_w - wall + 0.2)):
    union(body, box(x0, wall - 0.2, floor - 0.2, x1, plate_y0, rib_top),
          box(x0, slot_y1, floor - 0.2, x1, rib_y1, rib_top))

# Component layer: standoffs on the floor (blind pilot holes, so the floor stays closed).
for name, b in FLOOR_BOARDS.items():
    bx, by = b["at"]
    for hx, hy in b["holes"]:
        union(body, cyl((bx + hx, by + hy, floor - 0.2), (bx + hx, by + hy, floor + b["standoff"]), post_d))
for name, b in FLOOR_BOARDS.items():
    bx, by = b["at"]
    for hx, hy in b["holes"]:
        cut(body, cyl((bx + hx, by + hy, 1.0), (bx + hx, by + hy, floor + b["standoff"] + 1), pilot_d))

# Zip-tie anchors on the floor: a small block with a tunnel along X under the wire bundle.
for ax, ay in ANCHORS:
    union(body, box(ax - 4, ay - 3, floor - 0.2, ax + 4, ay + 3, floor + 6))
for ax, ay in ANCHORS:
    cut(body, box(ax - 5, ay - 2.25, floor + 1.5, ax + 5, ay + 2.25, floor + 3.7))

for x, y in hole_xy[:len(HOLE_USES)]:
    cut(body, cyl((x, y, -1), (x, y, floor + 1), hole_d))

vz = box_h - vent_from_top - vent_h
vspan = vent_pitch * (vent_n - 1)
vent_y0 = (rib_y1 + box_d - wall) / 2 - vspan / 2  # in front of the ribs
for x0 in (-1, box_w - wall - 1):
    for i in range(vent_n):
        y = vent_y0 + i * vent_pitch - vent_w / 2
        cut(body, box(x0, y, vz, x0 + wall + 2, y + vent_w, vz + vent_h))

for x in clip_xs:  # bolt holes in the back wall, matching the clips; the heads sit behind the plate
    for z in bolt_zs:
        cut(body, cyl((x, -1, z), (x, wall + 1, z), bolt_d))

# --- Mount plate (PCB layer) -------------------------------------------------------------------
plate = box(plate_x0, plate_y0, floor, plate_x1, plate_y1, plate_top)
for name, b in PLATE_BOARDS.items():
    bx, bz = b["at"]
    for hx, hz in b["holes"]:
        union(plate, cyl((bx + hx, plate_y1 - 0.2, bz + hz), (bx + hx, plate_y1 + b["standoff"], bz + hz), post_d))
for name, b in PLATE_BOARDS.items():
    bx, bz = b["at"]
    for hx, hz in b["holes"]:
        cut(plate, cyl((bx + hx, plate_y0 - 1, bz + hz), (bx + hx, plate_y1 + b["standoff"] + 1, bz + hz), pilot_d))

# --- Lid -----------------------------------------------------------------------------------------
lid = rounded_box(0, 0, box_h, box_w, box_d, lid_t, corner_r)
c = wall + lid_clear
lip = rounded_box(c, c, box_h - lip_h, box_w - 2 * c, box_d - 2 * c, lip_h + 0.1, max(corner_r - c, 0.5))
cut(lip, rounded_box(c + lip_t, c + lip_t, box_h - lip_h - 0.5, box_w - 2 * (c + lip_t),
                     box_d - 2 * (c + lip_t), lip_h + 1, max(corner_r - c - lip_t, 0.5)))
union(lid, lip)
cut(lid, cyl((box_w / 2, box_d + 5, box_h - 1), (box_w / 2, box_d + 5, box_h + lid_t + 1), 18))  # finger notch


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
    x0, x1, top = xc - clip_w / 2, xc + clip_w / 2, box_h
    g, t = glass_gap, clip_t
    zb = top - t - clip_plate_h
    clip = union(box(x0, -t, zb, x1, 0, top),                    # plate on the box
                 box(x0, -(2 * t + g), top - t, x1, -t, top),    # bridge over the glass
                 box(x0, -(2 * t + g), top - t - hook_len, x1, -(t + g), top))  # plate inside the tank
    # Lead-in chamfers on the two bottom edges that face the glass slot.
    c1 = cut_halfspace(box(x0 - 1, -t - 1, zb - 1, x1 + 1, -t + lead_in + 1, zb + lead_in + 1),
                       (x0, -t + lead_in, zb), (0, 1, 1))
    zb2 = top - t - hook_len
    c2 = cut_halfspace(box(x0 - 1, -(t + g) - lead_in - 1, zb2 - 1, x1 + 1, -(t + g) + 1, zb2 + lead_in + 1),
                       (x0, -(t + g), zb2 + lead_in), (0, -1, 1))
    cut(clip, c1, c2)
    for z in bolt_zs:
        cut(clip, cyl((xc, -t - 1, z), (xc, 1, z), bolt_d))
        cut(clip, hex_prism(xc, z, -t - 0.01, -t + nut_depth, nut_af))  # nut sits flush on the glass side
    return clip


clips = [make_clip(x) for x in clip_xs]


# --- Fusion document, exports, previews ---------------------------------------------------------
def to_bed(sh, axis=None, deg=0):
    sh = tbm.copy(sh)
    if axis:
        m = adsk.core.Matrix3D.create()
        m.setToRotation(math.radians(deg), Vec(*axis), adsk.core.Point3D.create(0, 0, 0))
        tbm.transform(sh, m)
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
    cam.eye = P(*(target[i] + d[i] * 600 for i in range(3)))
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

    occs = {}
    for name, sh in [("Box", body), ("Mount Plate", plate), ("Lid", lid),
                     ("Clip Left", clips[0]), ("Clip Right", clips[1])]:
        occs[name] = add_part(name, sh)

    os.makedirs(OUT, exist_ok=True)
    em = design.exportManager
    prints = [
        ("box", to_bed(body), 1, "open side up"),
        ("mount_plate", to_bed(plate, (1, 0, 0), 90), 1, "back face down, standoffs up"),
        ("lid", to_bed(lid, (1, 0, 0), 180), 1, "top face down, lip up"),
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

    screws = [f"  {len(b['holes'])} x M3 x {screw_len(b, plate_t)} mm self-tapping screw for the {name} "
              f"(mount plate, {b['standoff']:g} mm standoffs)" for name, b in PLATE_BOARDS.items()]
    screws += [f"  {len(b['holes'])} x M3 x {screw_len(b, 1.4)} mm self-tapping screw for the {name} "
               f"(floor, {b['standoff']:g} mm standoffs)" for name, b in FLOOR_BOARDS.items()]
    lines += ["", "HARDWARE",
              "  4 x M3 x 10 mm bolt + 4 x M3 nut (clips: bolt head inside the box, nut in the clip's hex pocket)",
              *screws,
              f"  {len(HOLE_USES)} x 16 mm rubber grommet (optional) for the floor holes: {', '.join(HOLE_USES)}",
              f"  {len(ANCHORS)} x small zip tie (up to 4 mm wide) for the anchors on the floor",
              "", "LAYERS, FROM THE GLASS SIDE (Y, mm from the box's back)",
              f"  0-{plate_y0:g}  back wall + gap for the clip bolt heads and wires",
              f"  {plate_y0:g}-{pcb_layer_y:.0f}  PCB layer: mount plate, standoffs, PCB, parts on the PCB "
              f"(cable holes in the floor here)",
              f"  {pcb_layer_y:.0f}-{min(r[1] for r in rects.values()):g}  wire space",
              f"  {min(r[1] for r in rects.values()):g}-{max(r[3] for r in rects.values()):g}  component layer: "
              + ", ".join(FLOOR_BOARDS) + " on the floor (wire space above them)",
              f"  {max(r[3] for r in rects.values()):g}-{box_d - wall:g}  wire space along the front, with zip-tie anchors",
              "", "BOARDS (seen from the front; x is measured from the box's outside right end)"]
    for name, b in PLATE_BOARDS.items():
        (bw, bh), (bx, bz) = b["size"], b["at"]
        lines.append(f"  {name}: {bw:g} x {bh:g} mm on the mount plate, x {bx:g}, {bz:g} mm up, "
                     f"{b['standoff']:g} mm off the plate")
    for name, b in FLOOR_BOARDS.items():
        (bw, bd), (bx, by) = b["size"], b["at"]
        lines.append(f"  {name}: {bw:g} x {bd:g} mm on the floor, x {bx:g}, {by:g} mm from the back, "
                     f"{b['standoff']:g} mm off the floor")
    lines += ["", f"Inside: {box_w - 2 * wall:g} x {box_d - 2 * wall:g} x {box_h - floor:g} mm. "
              f"Glass gap {glass_gap:g} mm (fits glass up to {glass_gap - 0.4:g} mm; foam tape if thinner).",
              f"The box hangs {box_h - clip_t:g} mm below the top of the glass."]
    text = "\n".join(lines)
    with open(os.path.join(OUT, "parts.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")

    em.execute(em.createFusionArchiveExportOptions(os.path.join(HERE, "component_box.f3d"), root))

    # Previews. Stand-in boards (green PCB, blue modules) show where everything goes.
    stand_ins = []
    for name, b in PLATE_BOARDS.items():
        (bw, bh), (bx, bz) = b["size"], b["at"]
        y0 = plate_y1 + b["standoff"]
        stand_ins.append(add_part(f"tmp_{name}", box(bx, y0, bz, bx + bw, y0 + 1.6, bz + bh),
                                  "Paint - Enamel Glossy (Green)"))
    for name, b in FLOOR_BOARDS.items():
        (bw, bd), (bx, by) = b["size"], b["at"]
        z0 = floor + b["standoff"]
        stand_ins.append(add_part(f"tmp_{name}", box(bx, by, z0, bx + bw, by + bd, z0 + 1.6),
                                  "Paint - Enamel Glossy (Blue)"))
    vp = app.activeViewport
    centre = (box_w / 2, box_d / 2, box_h / 2)
    set_view(vp, centre, (0.7, -1, 0.5), os.path.join(HERE, "preview_back_clips.png"))
    occs["Lid"].isLightBulbOn = False
    set_view(vp, centre, (-0.3, 0.45, 1.4), os.path.join(HERE, "preview_inside.png"))
    set_view(vp, centre, (0, 0, 1), os.path.join(HERE, "preview_top.png"), ortho=True, up=(0, 1, 0))
    for name in ("Box", "Mount Plate"):
        occs[name].isLightBulbOn = False
    cuts = [add_part("tmp_box_cut", cut_halfspace(tbm.copy(body), (box_w * 0.75, 0, 0), (-1, 0, 0))),
            add_part("tmp_plate_cut", cut_halfspace(tbm.copy(plate), (box_w * 0.75, 0, 0), (-1, 0, 0)))]
    set_view(vp, centre, (-1, 0, 0), os.path.join(HERE, "preview_layers.png"), ortho=True)
    for o in cuts + stand_ins:
        o.deleteMe()
    for o in occs.values():
        o.isLightBulbOn = True
    set_view(vp, centre, (-0.6, 1, 0.5), os.path.join(HERE, "preview_front.png"))
    print(text)
