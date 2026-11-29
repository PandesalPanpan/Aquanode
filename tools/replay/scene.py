"""Blender: builds the AquaNode tank scene and animates it from timeline.json, then renders PNG frames.

Run:  Y:\\Applications\\Blender\\blender.exe -b -P tools\\replay\\scene.py            (all frames)
      Y:\\Applications\\Blender\\blender.exe -b -P tools\\replay\\scene.py -- 1 90 300  (only these frames, for checks)
Needs: timeline.json (parse_log.py), .cache/feeder_body.stl (export_meshes.py), cad/fit-check/.cache/*.stl.

Real CAD: Component Box + its contents (fit check), Feeder main body. Simplified: tank, fish, pump, the feeder's
screw / screw cover / food box (the originals are 3MF files without an assembly), the food pellets (illustrative).
Tank frame (mm): X along the long glass wall, Y into the tank (front glass Y 0..6), Z up (glass top Z 350).
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
FIT = os.path.join(ROOT, "cad", "fit-check", ".cache")
TL = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
FPS = TL["fps"]
S = 0.01                     # 1 Blender unit = 100 mm
TANK = (400.0, 200.0, 350.0)
GLASS = 6.0
WATER_Z = 300.0


def fr(t):
    return int(round(t * FPS)) + 1


def beat(kind):
    return next(b for b in TL["beats"] if b["kind"] == kind)


# ---------------- setup ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 24
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, fr(TL["duration"])
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.80, 0.84, 0.88, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sc.world = world


def mat(name, rgba, rough=0.5, alpha=1.0, emit=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = rgba
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if emit:
        b.inputs["Emission Color"].default_value = emit
        b.inputs["Emission Strength"].default_value = 1.5
    if alpha < 1:
        m.surface_render_method = "BLENDED"
    return m


def stripes(name):
    """Yellow/black caution stripes = NOT FINAL size (same look as the fit-check pictures)."""
    m = mat(name, (1, 0.78, 0, 1))
    nt = m.node_tree
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "DIAGONAL"
    wave.inputs["Scale"].default_value = 0.12
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (0.02, 0.02, 0.02, 1)
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = (1, 0.78, 0, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def box(name, x0, y0, z0, dx, dy, dz, m, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    o = bpy.context.object
    o.name = name
    if parent is None:
        o.scale = (dx * S, dy * S, dz * S)
        o.location = ((x0 + dx / 2) * S, (y0 + dy / 2) * S, (z0 + dz / 2) * S)
    else:
        o.parent = parent
        o.scale = (dx, dy, dz)
        o.location = (x0 + dx / 2, y0 + dy / 2, z0 + dz / 2)
    o.data.materials.append(m)
    return o


def cyl(name, r, length, loc, rot, m, parent=None, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=length, vertices=verts)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = rot
    if parent is None:
        o.scale = (S, S, S)
        o.location = Vector(loc) * S
    else:
        o.parent = parent
        o.location = loc
    o.data.materials.append(m)
    return o


def stl(path, name, m, parent=None, matrix=None):
    bpy.ops.wm.stl_import(filepath=path)
    o = bpy.context.selected_objects[0]
    o.name = name
    o.data.materials.append(m)
    if parent is not None:
        o.parent = parent
    if matrix is not None:
        o.matrix_world = matrix
    return o


def hide(o, frame, hidden):
    o.hide_render = hidden
    o.keyframe_insert("hide_render", frame=frame)


# ---------------- room + tank ----------------
M_TABLE = mat("table", (0.36, 0.25, 0.16, 1), 0.7)
M_GLASS = mat("glass", (0.85, 0.95, 1.0, 1), 0.05, alpha=0.10)
M_GRAVEL = mat("gravel", (0.45, 0.40, 0.33, 1), 0.9)
box("table", -300, -400, -30, 1000, 900, 30, M_TABLE)
for n, args in {"glass_front": (0, 0, 0, TANK[0], GLASS, TANK[2]), "glass_back": (0, TANK[1] - GLASS, 0, TANK[0], GLASS, TANK[2]),
                "glass_left": (0, 0, 0, GLASS, TANK[1], TANK[2]), "glass_right": (TANK[0] - GLASS, 0, 0, GLASS, TANK[1], TANK[2]),
                "glass_bottom": (0, 0, 0, TANK[0], TANK[1], GLASS)}.items():
    box(n, *args, M_GLASS)
box("gravel", GLASS, GLASS, GLASS, TANK[0] - 2 * GLASS, TANK[1] - 2 * GLASS, 14, M_GRAVEL)
M_WATER = mat("water", (0.30, 0.62, 0.80, 1), 0.05, alpha=0.22)
water = box("water", GLASS, GLASS, 20, TANK[0] - 2 * GLASS, TANK[1] - 2 * GLASS, WATER_Z - 20, M_WATER)

# Water goes cloudy during the "cloudy" beat (turbidity from the log)
wb = M_WATER.node_tree.nodes["Principled BSDF"]
c = beat("cloudy")
for t, col, a in [(0, (0.30, 0.62, 0.80, 1), 0.22), (c["t"] + 0.5, (0.30, 0.62, 0.80, 1), 0.22),
                  (c["t"] + 3.5, (0.48, 0.40, 0.24, 1), 0.80)]:
    wb.inputs["Base Color"].default_value = col
    wb.inputs["Alpha"].default_value = a
    wb.inputs["Base Color"].keyframe_insert("default_value", frame=fr(t))
    wb.inputs["Alpha"].keyframe_insert("default_value", frame=fr(t))

# Plants (simple)
M_PLANT = mat("plant", (0.15, 0.55, 0.20, 1), 0.6)
for i, (x, y, h) in enumerate([(60, 160, 170), (90, 170, 120), (360, 120, 150), (230, 175, 190)]):
    cyl(f"plant{i}", 5, h, (x, y, 20 + h / 2), (0, 0, 0), M_PLANT, verts=12)

# Fish (simple), swimming loops
M_FISH = mat("fish", (1.0, 0.45, 0.10, 1), 0.4)
for k in range(2):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1)
    f = bpy.context.object
    f.name = f"fish{k}"
    f.scale = (22 * S, 7 * S, 11 * S)
    f.data.materials.append(M_FISH)
    bpy.ops.mesh.primitive_cone_add(radius1=1, depth=1.2, vertices=16)
    tail = bpy.context.object
    tail.parent = f
    tail.location, tail.rotation_euler, tail.scale = (-1.2, 0, 0), (0, math.radians(90), 0), (0.6, 0.5, 0.8)
    tail.data.materials.append(M_FISH)
    for fi in range(sc.frame_start, sc.frame_end + 1, 4):
        a = fi / FPS * (0.35 + 0.1 * k) + k * 2.5
        f.location = Vector((200 + (120 - 30 * k) * math.cos(a), 105 + 45 * math.sin(a), 120 + 40 * k + 15 * math.sin(2 * a))) * S
        f.rotation_euler = (0, 0, a + math.pi / 2)
        f.keyframe_insert("location", frame=fi)
        f.keyframe_insert("rotation_euler", frame=fi)

# ---------------- pump (simplified) + bubbles while the relay is on ----------------
M_DARK = mat("dark", (0.08, 0.08, 0.09, 1), 0.5)
box("pump", 320, 150, 20, 40, 30, 32, M_DARK)
cyl("pump_tube", 4, 250, (350, 175, 52 + 125), (0, 0, 0), mat("tube", (0.9, 0.9, 0.9, 1), 0.3, alpha=0.6), verts=16)
M_BUBBLE = mat("bubble", (0.9, 0.97, 1.0, 1), 0.05, alpha=0.7)
on, off = beat("pump_on")["t"], beat("pump_off")["t"]
for i in range(18):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=3 * S, segments=12, ring_count=6)
    b = bpy.context.object
    b.data.materials.append(M_BUBBLE)
    hide(b, 1, True)
    hide(b, fr(on), False)
    hide(b, fr(off) + 6, True)
    for fi in range(fr(on), fr(off) + 7, 3):
        ph = ((fi - fr(on)) / FPS * 0.9 + i / 18) % 1.0
        b.location = Vector((350 + 25 * ph * math.sin(i * 2.1), 175 + 25 * ph * math.cos(i * 1.3), 300 - 40 * ph)) * S
        b.keyframe_insert("location", frame=fi)

# ---------------- Component Box on the front glass (real CAD, from the fit check) ----------------
BOX_X0, BOX_Z0 = 230.0, 350.0 + 4.5 - 120.0          # box top level with the clips over the glass top
box_m = Matrix.Translation(Vector((BOX_X0, 0, BOX_Z0)) * S) @ Matrix.Rotation(math.pi, 4, "Z") @ Matrix.Scale(S, 4)
COLORS = {"box": (0.42, 0.47, 0.50, 1), "pcb": (0.10, 0.45, 0.22, 1), "esp32": (0.08, 0.08, 0.10, 1),
          "fan": (0.2, 0.2, 0.22, 1), "bolts": (0.75, 0.75, 0.75, 1)}
for g in ("box", "pcb", "esp32", "buck", "fan", "modules_front", "draft_posts", "bolts"):
    p = os.path.join(FIT, f"{g}.stl")
    if os.path.exists(p):
        m = stripes(f"nf_{g}") if g in ("buck", "modules_front", "draft_posts") else mat(g, COLORS[g])
        stl(p, f"cbox_{g}", m, matrix=box_m)

# Glass clips (simplified U over the glass top: outer plate on the box, bridge, inner plate in the tank)
M_CLIP = mat("clip", (0.35, 0.40, 0.43, 1), 0.5)
for cx in (28.0, 152.0):
    x = BOX_X0 - cx - 12
    box(f"clip_out_{cx:g}", x, -4.5, 310, 24, 4.5, 44.5, M_CLIP)
    box(f"clip_top_{cx:g}", x, -4.5, 350, 24, 15.4, 4.5, M_CLIP)
    box(f"clip_in_{cx:g}", x, 6.4, 315, 24, 4.5, 39.5, M_CLIP)

# ---------------- Feeder on the front glass (real main body + simplified screw/cover/food box) ----------------
# feeder frame (fx up, fy along the spine, fz extrusion) -> tank: (fz + FX0, 35.9 - fy, fx + 350)
FX0 = 300.0
R = Matrix(((0, 0, 1, 0), (0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
feeder_m = Matrix.Translation(Vector((FX0, 35.9, 350.0)) * S) @ R @ Matrix.Scale(S, 4)
fe = bpy.data.objects.new("FeederFrame", None)
sc.collection.objects.link(fe)
fe.matrix_world = feeder_m
stl(os.path.join(HERE, ".cache", "feeder_body.stl"), "feeder_body", mat("feeder", (0.92, 0.92, 0.95, 1), 0.4), parent=fe)
AX, AZ = 27.6, 21.5                                      # servo shaft / screw axis (feeder frame)
box("servo", 11.1, 4.5, 15.4, 22.4, 22.5, 12.2, mat("servo", (0.10, 0.20, 0.55, 1), 0.5), parent=fe)
Y_AX = (math.radians(90), 0, 0)
cyl("screw_cover", 14, 106, (AX, -4 - 53, AZ), Y_AX, mat("cover", (0.95, 0.95, 0.95, 1), 0.2, alpha=0.30), parent=fe)
box("food_box", AX + 14, -78, AZ - 25, 48, 46, 50, mat("hopper", (1.0, 0.6, 0.25, 1), 0.3, alpha=0.45), parent=fe)
box("food", AX + 15, -77, AZ - 24, 18, 44, 48, mat("food", (0.45, 0.22, 0.08, 1), 0.8), parent=fe)
pivot = bpy.data.objects.new("AugerPivot", None)
sc.collection.objects.link(pivot)
pivot.parent = fe
pivot.location = (AX, 0, AZ)
M_AUG = mat("auger", (0.95, 0.75, 0.2, 1), 0.4)
cyl("adapter", 12, 4, (0, -2, 0), Y_AX, M_AUG, parent=pivot)
cyl("shaft", 3, 104, (0, -6 - 52, 0), Y_AX, M_AUG, parent=pivot, verts=16)
# helical blade (Archimedes screw)
verts, faces = [], []
steps, pitch, r_in, r_out = 220, 16.0, 3.0, 12.0
for i in range(steps + 1):
    a = i / steps * (104 / pitch) * 2 * math.pi
    y = -6 - i / steps * 104
    for r in (r_in, r_out):
        verts.append((r * math.cos(a), y, r * math.sin(a)))
for i in range(steps):
    faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
me = bpy.data.meshes.new("blade")
me.from_pydata(verts, [], faces)
blade = bpy.data.objects.new("blade", me)
sc.collection.objects.link(blade)
blade.parent = pivot
blade.data.materials.append(M_AUG)
blade.modifiers.new("thick", "SOLIDIFY").thickness = 1.5

feed = beat("feed")
t0, spin = feed["t"] + 0.6, feed["spin_s"]
for t, ang in [(0, 0), (t0, 0), (t0 + spin, -spin * 0.9 * 2 * math.pi)]:   # ~0.9 rev/s (illustrative speed)
    pivot.rotation_euler = (0, ang, 0)
    pivot.keyframe_insert("rotation_euler", frame=fr(t))

# Food pellets: leave the screw's outlet only while the servo turns (illustrative amount)
M_PELLET = mat("pellet", (0.55, 0.25, 0.08, 1), 0.7)
for i in range(22):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=2.6 * S, segments=10, ring_count=6)
    p = bpy.context.object
    p.data.materials.append(M_PELLET)
    ts = t0 + 0.3 + i / 22 * (spin - 0.3)
    start = feeder_m @ Vector((AX - 12, -108, AZ + ((i * 7) % 9 - 4)))
    surf = Vector((start.x + ((i * 5) % 11 - 5) * S, start.y + ((i * 3) % 13 - 6) * S, WATER_Z * S))
    sink = Vector((surf.x + ((i * 7) % 9 - 4) * S, surf.y + ((i * 11) % 9 - 4) * S, (WATER_Z - 60 - (i % 5) * 15) * S))
    hide(p, 1, True)
    hide(p, fr(ts), False)
    for t, loc in [(ts, start), (ts + 0.45, surf), (ts + 6.0, sink)]:
        p.location = loc
        p.keyframe_insert("location", frame=fr(t))

# ---------------- lights + camera ----------------
for loc, e, size in [((-200, -500, 900), 6.0, 6), ((700, -300, 700), 3.5, 4), ((200, 600, 800), 2.0, 5)]:
    L = bpy.data.lights.new("area", "AREA")
    L.energy, L.size = e * 100, size
    o = bpy.data.objects.new("area", L)
    o.location = Vector(loc) * S
    o.rotation_euler = (Vector((200, 100, 150)) * S - o.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)
cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
target = bpy.data.objects.new("target", None)
sc.collection.objects.link(target)
tr = cam.constraints.new("TRACK_TO")
tr.target, tr.track_axis, tr.up_axis = target, "TRACK_NEGATIVE_Z", "UP_Y"
VIEWS = {
    "wide": ((760, -620, 640), (200, 60, 210), 32),
    "feeder": ((560, -300, 560), (322, 70, 330), 40),
    "pump": ((700, -420, 520), (300, 120, 220), 34),
    "box": ((40, -330, 700), (140, -35, 300), 36),
}
SHOTS = [("intro", "wide"), ("feed", "feeder"), ("pump_on", "pump"), ("hot", "pump"), ("pump_off", "wide"),
         ("cloudy", "wide"), ("skip", "feeder"), ("outro", "box")]
for kind, v in SHOTS:
    b = beat(kind)
    (cl, tg, lens) = VIEWS[v]
    for t in (b["t"] + min(1.0, b["dur"] * 0.3), b["t"] + b["dur"] - 0.05):
        cam.location, target.location, cam_d.lens = Vector(cl) * S, Vector(tg) * S, lens
        cam.keyframe_insert("location", frame=fr(t))
        target.keyframe_insert("location", frame=fr(t))
        cam_d.keyframe_insert("lens", frame=fr(t))

# ---------------- render ----------------
frames_dir = os.path.join(HERE, "frames")
os.makedirs(frames_dir, exist_ok=True)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if argv:
    for f in map(int, argv):
        sc.frame_set(f)
        sc.render.filepath = os.path.join(frames_dir, f"check_{f:04d}.png")
        bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = os.path.join(frames_dir, "")
    bpy.ops.render.render(animation=True)
print("done")
