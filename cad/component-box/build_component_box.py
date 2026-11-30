"""Builds the AquaNode Component Box in Autodesk Fusion: a box for the electronics that hangs on the
tank's long glass wall with two glass clips (the same hook idea as the Feeder's main body).

Inside, on the back wall, there are raised mounts (standoffs) for:
  - the main PCB, 3 x 4 inches (76.2 x 101.6 mm)
  - the relay module and the DC-DC buck converter, mounted on their own, away from the PCB
plus zip-tie anchors and free space around everything for wires.

Run it from Fusion (Utilities > Scripts and Add-Ins, or through the Fusion MCP server):
    import runpy; runpy.run_path(r"<repo>\\cad\\component-box\\build_component_box.py")["run"]("")
It opens a new design with the assembled box and writes, next to this file:
    component_box.f3d                       the assembled design (open in Fusion)
    print/<part>.step + .stl, parts.txt     one file per part, already in its print orientation
    preview_front.png, preview_back_clips.png, preview_inside.png

To change a size, edit PARAMS / BOARDS / ANCHORS and run the script again.
Coordinates are in mm: X along the glass, Y away from the glass (the box's back is at Y=0), Z up.
"""
import math
import os

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "print")

PARAMS = {
    # Box
    "box_w": 205.0,        # outside width along the glass (fits a 220 mm print bed)
    "box_d": 75.0,         # outside depth, away from the glass
    "box_h": 130.0,        # outside height (without the lid)
    "wall": 2.4,
    "floor": 2.4,
    "corner_r": 4.0,       # rounded vertical corners
    # Lid
    "lid_t": 2.4,
    "lip_h": 6.0,          # lip that drops inside the box walls
    "lip_t": 1.6,
    "lid_clear": 0.3,      # gap between lip and box wall, each side
    # Cable holes in the floor
    "hole_d": 16.0,        # 16 mm grommet; the pH probe's BNC plug passes through
    "hole_pitch": 26.0,
    # Vents: vertical slots high on both short sides
    "vent_n": 4, "vent_w": 2.5, "vent_h": 22.0, "vent_pitch": 7.0, "vent_from_top": 12.0,
    # Standoffs (the raised mounts on the back wall)
    "post": 6.5,           # square post size
    "pilot_d": 2.5,        # pilot hole for M3 self-tapping screws (use 2.8 for plain M3 bolts + nuts)
    "min_floor_gap": 20.0, # free space between the floor and the lowest board, for cables coming in
    "board_gap": 8.0,      # minimum space between two boards
    # Glass clips (same idea as the Feeder's hook; Feeder uses glass_gap 6.4 too)
    "glass_gap": 6.4,      # MEASURE: glass thickness + 0.4
    "clip_t": 4.5,         # clip plate thickness (Feeder: 4.5)
    "clip_w": 24.0,        # clip width along the glass
    "clip_plate_h": 40.0,  # plate bolted to the box's back
    "hook_len": 40.0,      # inner plate inside the tank
    "lead_in": 1.5,        # chamfer on the plates' bottom inner edges so the clip slides onto the glass
    "clip_inset": 16.0,    # clip centre from each end of the box
    "bolt_d": 3.4,         # M3 clearance
    "bolt_pitch": 22.0,    # two bolts per clip, one above the other
    "nut_af": 5.8,         # M3 nut across flats + clearance (pocket on the clip's glass side)
    "nut_depth": 2.6,
}
globals().update(PARAMS)


def corners(w, h, inset):
    return [(inset, inset), (w - inset, inset), (inset, h - inset), (w - inset, h - inset)]


# Boards on the back wall. "at" is the board's corner nearest x=0, z=0 (seen from the front of the box,
# x=0 is the RIGHT end), "size" is (width along X, height along Z), "holes" are measured from that
# same corner, "standoff" is how far the board sits off the wall.
# MEASURE the real modules before printing: these hole positions are the common ones.
BOARDS = {
    "PCB 3x4 in": dict(size=(101.6, 76.2), at=(26.0, 30.0), standoff=10.0,
                       holes=corners(101.6, 76.2, 3.5)),
    "Relay module": dict(size=(26.0, 50.0), at=(148.0, 62.0), standoff=6.0,   # 1-channel, 50 x 26 mm
                         holes=corners(26.0, 50.0, 2.5)),
    "Buck converter": dict(size=(43.0, 21.0), at=(141.0, 30.0), standoff=6.0,  # LM2596 size, 43 x 21 mm
                           holes=corners(43.0, 21.0, 3.0)),
}
# Zip-tie anchors on the back wall: (x, z, direction the wires run).
ANCHORS = [(134.5, 52.0, "vertical"), (134.5, 90.0, "vertical"),
           (55.0, 14.0, "horizontal"), (110.0, 14.0, "horizontal"), (165.0, 14.0, "horizontal")]
HOLE_USES = ["pH", "turbidity", "temperature", "pump", "servo", "USB / power"]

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


def wedge_below(x0, x1, z_top, depth):
    """45-degree support under something sticking out of the back wall, so it prints without supports."""
    w = box(x0, wall - 0.2, z_top - depth, x1, wall + depth, z_top)
    return cut_halfspace(w, (x0, wall + depth, z_top), (0, 1, -1))


def standoff(xc, zc, h):
    s = post / 2
    return union(box(xc - s, wall - 0.2, zc - s, xc + s, wall + h, zc + s), wedge_below(xc - s, xc + s, zc - s, h))


def anchor(xc, zc, direction):
    """A small block with a tunnel for a zip tie, so a wire bundle can be tied to the back wall."""
    depth, tw, tt = 6.0, 4.5, 2.2  # how far it sticks out, tunnel width, tunnel thickness
    if direction == "vertical":
        a = union(box(xc - 5, wall - 0.2, zc - 4, xc + 5, wall + depth, zc + 4), wedge_below(xc - 5, xc + 5, zc - 4, depth))
        tunnel = box(xc - tw / 2, wall + 1.5, zc - 4 - depth - 1, xc + tw / 2, wall + 1.5 + tt, zc + 5)
    else:
        a = union(box(xc - 4, wall - 0.2, zc - 5, xc + 4, wall + depth, zc + 5), wedge_below(xc - 4, xc + 4, zc - 5, depth))
        tunnel = box(xc - 5, wall + 1.5, zc - tw / 2, xc + 5, wall + 1.5 + tt, zc + tw / 2)
    return a, tunnel


def rect_circle_dist(x0, z0, x1, z1, cx, cz):
    dx = max(x0 - cx, 0, cx - x1)
    dz = max(z0 - cz, 0, cz - z1)
    return math.hypot(dx, dz)


# --- Layout checks -------------------------------------------------------------------------------
clip_xs = (clip_inset, box_w - clip_inset)
bolt_zs = (box_h - clip_t - clip_plate_h / 2 + bolt_pitch / 2,
           box_h - clip_t - clip_plate_h / 2 - bolt_pitch / 2)
rects = {}
for name, b in BOARDS.items():
    (bw, bh), (bx, bz) = b["size"], b["at"]
    r = (bx, bz, bx + bw, bz + bh)
    assert r[0] >= wall + 2 and r[2] <= box_w - wall - 2, f"{name} is too wide for the box"
    assert r[1] >= floor + min_floor_gap, f"{name} is too close to the floor (cables need space)"
    assert r[3] <= box_h - lip_h - 3, f"{name} reaches the lid's lip"
    assert b["standoff"] + 1.6 + 15 < box_d - 2 * wall, f"{name}: box too shallow"
    for cx in clip_xs:
        for cz in bolt_zs:
            assert rect_circle_dist(*r, cx, cz) >= 5, f"{name} covers a clip bolt"
    for other, o in rects.items():
        gap = max(o[0] - r[2], r[0] - o[2], o[1] - r[3], r[1] - o[3])
        assert gap >= board_gap, f"{name} and {other} are closer than {board_gap} mm"
    rects[name] = r

# --- Box -----------------------------------------------------------------------------------------
body = rounded_box(0, 0, 0, box_w, box_d, box_h, corner_r)
cut(body, rounded_box(wall, wall, floor, box_w - 2 * wall, box_d - 2 * wall, box_h, max(corner_r - wall, 0.5)))

for name, b in BOARDS.items():
    bx, bz = b["at"]
    for hx, hz in b["holes"]:
        union(body, standoff(bx + hx, bz + hz, b["standoff"]))
tunnels = []
for ax, az, direction in ANCHORS:
    a, t = anchor(ax, az, direction)
    union(body, a)
    tunnels.append(t)
cut(body, *tunnels)
for name, b in BOARDS.items():  # pilot holes stop at the wall, so the back stays closed
    bx, bz = b["at"]
    for hx, hz in b["holes"]:
        cut(body, cyl((bx + hx, wall, bz + hz), (bx + hx, wall + b["standoff"] + 1, bz + hz), pilot_d))

span = hole_pitch * (len(HOLE_USES) - 1)
assert span + hole_d < box_w - 2 * wall - 6, "cable holes don't fit: lower hole_pitch"
for i in range(len(HOLE_USES)):
    x = box_w / 2 - span / 2 + i * hole_pitch
    cut(body, cyl((x, box_d / 2, -1), (x, box_d / 2, floor + 1), hole_d))

vz = box_h - vent_from_top - vent_h
vspan = vent_pitch * (vent_n - 1)
for x0 in (-1, box_w - wall - 1):
    for i in range(vent_n):
        y = box_d / 2 - vspan / 2 + i * vent_pitch - vent_w / 2
        cut(body, box(x0, y, vz, x0 + wall + 2, y + vent_w, vz + vent_h))

for x in clip_xs:  # bolt holes in the back wall, matching the clips
    for z in bolt_zs:
        cut(body, cyl((x, -1, z), (x, wall + 1, z), bolt_d))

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
    zb = top - t - clip_plate_h  # bottom of both plates (hook_len == clip_plate_h)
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


def set_view(vp, target, direction, path, ortho=False):
    cam = vp.camera
    cam.isSmoothTransition = False
    cam.cameraType = (adsk.core.CameraTypes.OrthographicCameraType if ortho
                      else adsk.core.CameraTypes.PerspectiveCameraType)
    d = _norm(direction)
    cam.target = P(*target)
    cam.eye = P(*(target[i] + d[i] * 600 for i in range(3)))
    cam.upVector = Vec(0, 0, 1)
    cam.isFitView = True
    vp.camera = cam
    vp.refresh()
    vp.saveAsImageFile(path, 1200, 800)


def run(_context: str):
    app = adsk.core.Application.get()
    app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.DirectDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    root = design.rootComponent

    def add_part(name, sh):
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = name
        occ.component.bRepBodies.add(sh)
        return occ

    occs = {}
    for name, sh in [("Box", body), ("Lid", lid), ("Clip Left", clips[0]), ("Clip Right", clips[1])]:
        occs[name] = add_part(name, sh)

    os.makedirs(OUT, exist_ok=True)
    em = design.exportManager
    prints = [
        ("box", to_bed(body), 1, "open side up"),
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

    screws = []
    for name, b in BOARDS.items():
        screws.append(f"  {len(b['holes'])} x M3 x {6 if b['standoff'] < 8 else 8} mm self-tapping screw for the {name} "
                      f"({b['standoff']:g} mm standoffs)")
    lines += ["", "HARDWARE",
              "  4 x M3 x 10 mm bolt + 4 x M3 nut (clips: bolt head inside the box, nut in the clip's hex pocket)",
              *screws,
              f"  {len(HOLE_USES)} x 16 mm rubber grommet (optional) for the floor holes: {', '.join(HOLE_USES)}",
              f"  {len(ANCHORS)} x small zip tie (up to 4 mm wide) for the wire anchors",
              "", "BOARDS ON THE BACK WALL (seen from the front; positions are the board's lower-right corner,",
              "measured from the box's outside right end and bottom)"]
    for name, b in BOARDS.items():
        (bw, bh), (bx, bz) = b["size"], b["at"]
        lines.append(f"  {name}: {bw:g} x {bh:g} mm, {bx:g} mm from the right, {bz:g} mm up, "
                     f"{b['standoff']:g} mm off the wall")
    lines += ["", f"Inside: {box_w - 2 * wall:g} x {box_d - 2 * wall:g} x {box_h - floor:g} mm. "
              f"Glass gap {glass_gap:g} mm (fits glass up to {glass_gap - 0.4:g} mm; foam tape if thinner)."]
    text = "\n".join(lines)
    with open(os.path.join(OUT, "parts.txt"), "w", encoding="utf-8") as f:
        f.write(text + "\n")

    em.execute(em.createFusionArchiveExportOptions(os.path.join(HERE, "component_box.f3d"), root))

    vp = app.activeViewport
    centre = (box_w / 2, box_d / 2, box_h / 2)
    set_view(vp, centre, (-0.55, 1, 0.55), os.path.join(HERE, "preview_front.png"))
    set_view(vp, centre, (0.6, -1, 0.45), os.path.join(HERE, "preview_back_clips.png"))
    # Inside: the box with its front half cut away, looking straight at the back wall.
    section = cut_halfspace(tbm.copy(body), (0, box_d / 2, 0), (0, 1, 0))
    for occ in occs.values():
        occ.isLightBulbOn = False
    tmp = add_part("tmp_section", section)
    set_view(vp, (box_w / 2, 0, box_h / 2), (0, 1, 0), os.path.join(HERE, "preview_inside.png"), ortho=True)
    tmp.deleteMe()
    for occ in occs.values():
        occ.isLightBulbOn = True
    set_view(vp, centre, (-0.55, 1, 0.55), os.path.join(HERE, "preview_front.png"))
    print(text)
