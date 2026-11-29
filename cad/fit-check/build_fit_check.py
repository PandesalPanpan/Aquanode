"""Fit check: the PCB, ESP32 and every module placed inside the Component Box.

Run headless:  Y:\\Applications\\FreeCAD\\bin\\freecadcmd.exe cad\\fit-check\\build_fit_check.py
Needs:         pcb/out/aquanode_pcb.step (pcb/export.sh makes it) and cad/component-box/print/box.step
Writes:        fit_check.FCStd (open in FreeCAD), fit_report.txt (clashes + gaps), .cache/*.stl (for render.py)

Box frame (same as build_component_box.py): X along the glass, Y away from the glass (0 = back wall
against the glass), Z up. Inside: X 2.4..177.6, Y 2.4..67.6, Z 2.4..120 (lid lip reaches down to Z 114).

Parts named "NOT FINAL - ..." use typical or assumed sizes, not measured ones. Their sizes and the buck/fan
mounting live in cad/component-box/draft_mounts.py; module sizes are here. Measure ours and fix them.
"""
import os
import FreeCAD as App
import Part
import Mesh
import MeshPart

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
CACHE = os.path.join(HERE, ".cache")
os.makedirs(CACHE, exist_ok=True)

INSIDE = dict(x0=2.4, x1=177.6, y0=2.4, y1=67.6, z0=2.4, z1=114.0)   # z1 = bottom of the lid lip
BOLT_HEAD = dict(d=5.6, h=3.0, xs=(28.0, 152.0), zs=(84.5, 106.5))    # clip bolts, heads inside on the back wall

# ---------------- PCB (from KiCad) ----------------
STANDOFF = 8.0          # M3 standoffs between the back wall and the PCB
PCB_X = 75.0            # board's left edge (design x=0) -> box X
PCB_Z_BOTTOM = 28.0     # board's connector edge (design y=-4) sits here; board is upside down
# KiCad STEP: x = 100 + design_x, y = -(54 + design_y), components point +Z, board top face at z=0.
# Rotate -90 deg about X: STEP (x, y, z) -> (x, z, -y). Then shift into the box.
pcb_raw = Part.read(os.path.join(ROOT, "pcb", "out", "aquanode_pcb.step"))
m = App.Matrix()
m.rotateX(-1.5707963267948966)
pcb = pcb_raw.transformGeometry(m)
# board body is STEP z -1.6..0 -> Y; put its back face STANDOFF mm off the back wall
pcb.translate(V(PCB_X - 100.0, INSIDE["y0"] + STANDOFF + 1.6, PCB_Z_BOTTOM - 50.0))


def box(name, x, y, z, dx, dy, dz):
    return name, Part.makeBox(dx, dy, dz, V(x, y, z))


# ESP32 DevKitC on its sockets: sockets 8.5 mm tall, board 1.6, module ~3.3 (EST)
esp_x0 = PCB_X + 20.66                     # USB end (design x 20.66) .. antenna end (design x 75.06)
rows_mid = PCB_Z_BOTTOM + 4.0 + (45.0 + 70.4) / 2
# the DevKitC rests on top of the sockets: take the socket model's real height
_fp = Part.makeBox(54.4, 100, 27.9, V(esp_x0, 0, rows_mid - 27.9 / 2)).BoundBox
esp_y = max(s.BoundBox.YMax for s in pcb.Solids if s.BoundBox.intersect(_fp)) + 0.05
items = []
items.append(box("ESP32 DevKitC", esp_x0, esp_y, rows_mid - 27.9 / 2, 54.4, 1.6 + 3.3, 27.9))
# USB plug + cable strain relief when uploading (EST 30 mm long beyond the board end)
items.append(box("USB plug (uploads)", esp_x0 - 30.0, esp_y, rows_mid - 5.5, 30.0, 8.0, 11.0))

# ---------------- Modules: every size here is NOT FINAL (not measured) ----------------
import sys
sys.path.insert(0, os.path.join(ROOT, "cad", "component-box"))
import draft_mounts as DM
NF = "NOT FINAL - "
bw, bh, bd = DM.BUCK_SIZE
items.append(box(NF + f"Buck {bw:g}x{bh:g}x{bd:g} (not measured)", 5.0, INSIDE["y0"] + 6.0, 30.0, bw, bd, bh))
fs, ft = DM.FAN_SIZE
items.append(box(f"Fan 4010, 12 V ({fs:g}x{fs:g}x{ft:g})", INSIDE["x0"], 35.0 - fs / 2, DM.FAN_CENTRE_Z - fs / 2, ft, fs, fs))
# Modules on the inside of the front wall (Y 67.6), components facing back
FW = INSIDE["y1"]
items.append(box(NF + "pH board 42x32x20", 16.0, FW - 20.0, 75.0, 42.0, 20.0, 32.0))
items.append(box(NF + "Turbidity board 38x28x10", 62.0, FW - 10.0, 78.0, 38.0, 10.0, 28.0))
items.append(box(NF + "Relay module 50x26x19", 110.0, FW - 19.0, 80.0, 50.0, 19.0, 26.0))
items.append(box(NF + "DS18B20 board 30x14x8", 125.0, FW - 8.0, 55.0, 30.0, 8.0, 14.0))
# Buck posts (NOT FINAL positions), shown separately so the renders can stripe them
draft_posts = [Part.makeCylinder(DM.POST_D / 2, h, V(x, INSIDE["y0"], z), V(0, 1, 0)) for x, z, h in DM.BUCK_POSTS]
# Clip bolt heads on the inside of the back wall
for bx in BOLT_HEAD["xs"]:
    for bz in BOLT_HEAD["zs"]:
        c = Part.makeCylinder(BOLT_HEAD["d"] / 2, BOLT_HEAD["h"], V(bx, INSIDE["y0"], bz), V(0, 1, 0))
        items.append((f"Clip bolt head x{bx:g} z{bz:g}", c))

box_shape = Part.read(os.path.join(ROOT, "cad", "component-box", "print", "box.step"))

# ---------------- Checks ----------------
report = []
pb = pcb.BoundBox
report.append(f"PCB + parts: X {pb.XMin:.1f}..{pb.XMax:.1f}  Y {pb.YMin:.1f}..{pb.YMax:.1f}  Z {pb.ZMin:.1f}..{pb.ZMax:.1f}")
named = [("PCB (with sockets, C1, terminal, resistors)", pcb)] + items


def inside_margin(shape):
    b = shape.BoundBox
    return min(b.XMin - INSIDE["x0"], INSIDE["x1"] - b.XMax, b.YMin - INSIDE["y0"], INSIDE["y1"] - b.YMax,
               b.ZMin - INSIDE["z0"], INSIDE["z1"] - b.ZMax)


clashes = 0
for i, (na, sa) in enumerate(named):
    if not na.startswith("Clip bolt"):
        mg = inside_margin(sa)
        report.append(f"  {na:44s} closest wall/lid gap {mg:6.1f} mm" + ("   <-- OUTSIDE" if mg < 0 else ""))
        if mg < 0:
            clashes += 1
    for nb, sb in named[i + 1:]:
        if not sa.BoundBox.intersect(sb.BoundBox):
            continue
        vol = sa.common(sb).Volume
        if vol > 0.5:
            clashes += 1
            report.append(f"  CLASH: {na} <-> {nb}: {vol:.0f} mm^3")
    if sa.BoundBox.intersect(box_shape.BoundBox):
        vol = sa.common(box_shape).Volume
        if vol > 0.5:
            clashes += 1
            report.append(f"  CLASH with the box walls: {na}: {vol:.0f} mm^3")
report.append(f"RESULT: {'fits, no clashes' if clashes == 0 else f'{clashes} problem(s)'}")
with open(os.path.join(HERE, "fit_report.txt"), "w", encoding="utf-8") as f:
    f.write("Component Box fit check (generated by build_fit_check.py)\n")
    f.write("NOT FINAL = typical/assumed size, not measured yet. Measure before relying on it.\n\n")
    f.write("\n".join(report) + "\n")
print("\n".join(report))

# ---------------- Outputs: FreeCAD file + meshes for the renderer ----------------
doc = App.newDocument("fit_check")
for na, sh in [("Component_Box", box_shape), ("PCB", pcb)] + items:
    o = doc.addObject("Part::Feature", "".join(ch if ch.isalnum() else "_" for ch in na)[:40])
    o.Label = na
    o.Shape = sh
doc.saveAs(os.path.join(HERE, "fit_check.FCStd"))

# Cutaway box: front wall removed (keeps the floor), for the front view
front_cut = box_shape.cut(Part.makeBox(200, 40, 200, V(-10, 45.0, 6.0)))
groups = {
    "box": [box_shape],
    "box_cut": [front_cut],
    "pcb": [pcb],
    "esp32": [items[0][1]],
    "usb": [items[1][1]],
    "buck": [items[2][1]],
    "fan": [items[3][1]],
    "modules_front": [s for n, s in items[4:8]],
    "draft_posts": draft_posts,
    "bolts": [s for n, s in items if n.startswith("Clip bolt")],
}
for g, shapes in groups.items():
    mesh = Mesh.Mesh()
    for s in shapes:
        mesh.addMesh(MeshPart.meshFromShape(Shape=s, LinearDeflection=0.1, AngularDeflection=0.3))
    mesh.write(os.path.join(CACHE, f"{g}.stl"))
import json
anchors = {n: [round(c, 1) for c in (sh.BoundBox.Center.x, sh.BoundBox.Center.y, sh.BoundBox.Center.z)]
           for n, sh in [("PCB", pcb)] + items if not n.startswith("Clip bolt")}
anchors[NF + "Buck posts (hole positions guessed)"] = [38.0, 5.0, 33.0]
with open(os.path.join(CACHE, "anchors.json"), "w") as f:
    json.dump(anchors, f, indent=1)
print("wrote fit_check.FCStd, fit_report.txt, .cache/*.stl")
