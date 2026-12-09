"""Renders assembled and exploded black-and-white 3D previews of the AquaNode Feeder.

Run headless:
    Y:\\Applications\\Blender\\blender.exe -b -P cad\\feeder\\render_feeder.py

Reads the actual printed part meshes from cad/feeder/ and cad/feeder/original/
and writes:
    cad/feeder/preview_assembled.png  (3/4 front hero view)
    cad/feeder/preview_rear.png       (3/4 rear view showing glass hook & servo)
    cad/feeder/preview_exploded.png   (exploded parts view)

Color scheme matches the physical AquaNode print (black & white, replacing the
blue parts in the original Aquassist Instructables build with black).
"""
import math
import os
import struct
import xml.etree.ElementTree as ET
import zipfile

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ORIG = os.path.join(HERE, "original")
S = 0.01  # mm -> Blender units (1 unit = 100 mm)


def load_3mf_mesh(path):
    """Return (verts, faces) in mm from the first mesh object inside a 3MF file."""
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.endswith(".model"):
                continue
            root = ET.fromstring(z.read(name))
            v_elems = root.findall(".//{*}vertex")
            if not v_elems:
                continue
            verts = [
                (float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"]))
                for v in v_elems
            ]
            faces = [
                (int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"]))
                for t in root.findall(".//{*}triangle")
            ]
            return verts, faces
    raise RuntimeError(f"No mesh geometry found in {path}")


def load_stl_mesh(path):
    """Return (verts, faces) in mm from a binary STL file."""
    with open(path, "rb") as f:
        f.read(80)
        count = struct.unpack("<I", f.read(4))[0]
        verts = []
        faces = []
        vmap = {}
        for _ in range(count):
            d = struct.unpack("<12fH", f.read(50))
            tri = []
            for i in (3, 6, 9):
                key = (round(d[i], 5), round(d[i + 1], 5), round(d[i + 2], 5))
                idx = vmap.get(key)
                if idx is None:
                    idx = len(verts)
                    vmap[key] = idx
                    verts.append((d[i], d[i + 1], d[i + 2]))
                tri.append(idx)
            faces.append(tuple(tri))
    return verts, faces


def to_upright(verts, offset=(0.0, 0.0, 0.0)):
    """Map CAD assembly coords (X=up, Y=forward, Z=width) -> Blender (X=width, Y=forward, Z=up), scaled by S."""
    ox, oy, oz = offset
    return [((z + oz) * S, (y + oy) * S, (x + ox) * S) for (x, y, z) in verts]


def make_material(name, color, roughness=0.42, metallic=0.0, coat=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def make_object(name, verts, faces, mat, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj


def add_box(name, center_mm, size_mm, mat):
    """Create a box in Blender upright coordinates (center & size in mm)."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=tuple(c * S for c in center_mm))
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = tuple(s * S for s in size_mm)
    obj.data.materials.append(mat)
    return obj


def add_cylinder(name, center_mm, radius_mm, depth_mm, rot_euler, mat):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=32,
        radius=radius_mm * S,
        depth=depth_mm * S,
        location=tuple(c * S for c in center_mm),
        rotation=rot_euler,
    )
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def build_scene(exploded=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1400, 1050
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - High Contrast"
    except Exception:
        pass

    # Balanced cool-gray studio backdrop so both crisp white PLA and deep black PLA stand out
    world = bpy.data.worlds.new("Studio")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.58, 0.62, 0.67, 1.0)
    bg.inputs[1].default_value = 0.55
    sc.world = world

    # Materials (true black & white AquaNode print colors + bought SGD90-360 servo)
    mat_white = make_material("PLA_White", (0.94, 0.94, 0.93), roughness=0.42)
    mat_white_screw = make_material("PLA_White_Screw", (0.90, 0.91, 0.90), roughness=0.38)
    mat_black = make_material("PLA_Black", (0.014, 0.015, 0.018), roughness=0.38, coat=0.06)
    mat_servo_blue = make_material("SG90_Blue", (0.02, 0.09, 0.38), roughness=0.30, coat=0.15)
    mat_servo_label = make_material("SG90_Label", (0.015, 0.015, 0.02), roughness=0.55)
    mat_servo_shaft = make_material("SG90_Shaft", (0.92, 0.92, 0.90), roughness=0.40)

    # Load meshes
    mb_v, mb_f = load_3mf_mesh(os.path.join(HERE, "Main_Body-FINAL.3mf"))
    sc_v, sc_f = load_3mf_mesh(os.path.join(ORIG, "archimedes_screw_cover.3mf"))
    fs_v, fs_f = load_3mf_mesh(os.path.join(ORIG, "Feeder_storage.3mf"))
    cap_v, cap_f = load_3mf_mesh(os.path.join(ORIG, "storage_box_cap.3mf"))
    screw_v, screw_f = load_stl_mesh(os.path.join(ORIG, "archimedes_screw.stl"))
    adp_v, adp_f = load_stl_mesh(os.path.join(HERE, "servo_adapter.stl"))

    # Reference coordinates in CAD space (X=up, Y=forward, Z=width):
    # Main_Body-FINAL: X=[68.58, 154.45], spine top X=117.09; Y=[81.74, 140.54], servo inner face Y=86.15; Z=[0.00, 42.14], midZ=21.07
    # Center everything around origin in Blender (X=0 centered width, Y=0 servo inner face, Z=0 spine top)
    mb_off = (-117.09, -86.15, -21.07)

    # Original Aquassist assembly (screw_cover, Feeder_storage, storage_box_cap) share one frame:
    # screw_cover: bottom X=-11.08, back Y=27.77, midZ=27.875
    orig_off = (11.08, -27.77, -27.875)

    # Exploded offsets in Blender (X=width, Y=forward, Z=up) mm
    e_body = (0, 0, -24 if exploded else 0)
    e_cover = (0, 0, 0)
    e_hopper = (0, 0, 22 if exploded else 0)
    e_cap = (0, 0, 40 if exploded else 0)
    e_screw = (0, 82 if exploded else 0, 0)
    e_adapter = (0, 58 if exploded else 0, 0)
    e_servo = (0, -30 if exploded else 0, 0)

    def shift(verts, d_mm):
        dx, dy, dz = d_mm[0] * S, d_mm[1] * S, d_mm[2] * S
        return [(x + dx, y + dy, z + dz) for (x, y, z) in verts]

    # 1. Main Body (White)
    make_object("Main_Body", shift(to_upright(mb_v, mb_off), e_body), mb_f, mat_white)

    # 2. Screw Cover (Black — replaces blue)
    make_object("Screw_Cover", shift(to_upright(sc_v, orig_off), e_cover), sc_f, mat_black)

    # 3. Food Hopper (White)
    make_object("Food_Hopper", shift(to_upright(fs_v, orig_off), e_hopper), fs_f, mat_white)

    # 4. Food Hopper Cap (Black — replaces blue)
    make_object("Hopper_Cap", shift(to_upright(cap_v, orig_off), e_cap), cap_f, mat_black)

    # 5. Archimedes Screw (White): local STL has axis along Z=[0..50], centered at X=105, Y=105
    # Place horizontally along Blender +Y inside tunnel bore (centered at Blender X=0, Z=12.88 mm)
    # In assembled state, adapter is at Y=[2.5..6.5], screw runs Y=[6.5..56.5] (tip peeks 0.5 mm past cover at Y=56.0)
    bore_z = 12.9
    screw_y0 = 6.8
    screw_verts_b = [
        ((vx - 105.0) * S, (vz + screw_y0) * S, (vy - 105.0 + bore_z) * S)
        for (vx, vy, vz) in screw_v
    ]
    make_object("Archimedes_Screw", shift(screw_verts_b, e_screw), screw_f, mat_white_screw, smooth=True)

    # 6. Servo Adapter (White): local STL has axis along Z=[0..4], centered at X=100, Y=0
    adp_y0 = 2.6
    adp_verts_b = [
        ((vx - 100.0) * S, (vz + adp_y0) * S, (vy + bore_z) * S)
        for (vx, vy, vz) in adp_v
    ]
    make_object("Servo_Adapter", shift(adp_verts_b, e_adapter), adp_f, mat_white_screw)

    # 7. SGD90-360 Continuous Servo placeholder (bought hardware, not printed)
    # Servo plate outer face is at Blender Y=-4.41, inner face at Y=0.0.
    # Window sits around Z=[7.2..29.6] (center Z=18.4 mm), shaft near lower end at Z=12.9 mm.
    sy_shift = e_servo[1]
    sz_shift = e_body[2] if not exploded else 0.0
    # Main servo body (12.2 x 22.5 x 22.8 mm) sticking out behind servo plate
    add_box("Servo_Body", (0.0, -15.6 + sy_shift, 18.6 + sz_shift), (12.0, 22.2, 22.4), mat_servo_blue)
    # Mounting ears flange flush against back of servo plate (Y=-4.41..-6.81)
    add_box("Servo_Flange", (0.0, -5.61 + sy_shift, 18.6 + sz_shift), (12.0, 2.4, 32.0), mat_servo_blue)
    # Gear housing boss projecting slightly through window toward screw
    add_cylinder("Servo_GearBoss", (0.0, -1.8 + sy_shift, bore_z + sz_shift), 5.8, 5.5, (math.radians(90), 0, 0), mat_servo_blue)
    # Output shaft stub
    add_cylinder("Servo_Shaft", (0.0, 1.5 + sy_shift, bore_z + sz_shift), 2.4, 3.2, (math.radians(90), 0, 0), mat_servo_shaft)
    # Side label sticker detail on servo (cleanly inset from flange)
    add_box("Servo_Label", (6.05, -16.8 + sy_shift, 18.6 + sz_shift), (0.15, 13.0, 14.5), mat_servo_label)
    add_box("Servo_Label2", (-6.05, -16.8 + sy_shift, 18.6 + sz_shift), (0.15, 13.0, 14.5), mat_servo_label)

    # Subtle matte studio floor plane below the lowest point of the hook to catch soft shadows
    floor_z = (-48.5 + e_body[2] - 2.0) * S
    bpy.ops.mesh.primitive_plane_add(size=16.0, location=(0.0, 0.25, floor_z))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(make_material("Floor", (0.64, 0.67, 0.71), roughness=0.92))

    # Three-point studio area lights balanced for crisp white + deep black contrast
    def add_area(name, loc_mm, target_mm, energy, size_mm):
        ldata = bpy.data.lights.new(name, "AREA")
        ldata.energy = energy
        ldata.size = size_mm * S
        lobj = bpy.data.objects.new(name, ldata)
        sc.collection.objects.link(lobj)
        lobj.location = Vector(loc_mm) * S
        d = Vector(target_mm) * S - lobj.location
        lobj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    add_area("Key", (220, 200, 280), (0, 25, 10), 75, 160)
    add_area("Fill", (-260, 160, 150), (0, 25, 10), 38, 220)
    add_area("Rim", (-120, -240, 240), (0, 20, 15), 55, 160)
    return sc


def render_view(filename, cam_loc_mm, target_mm, lens=55, exploded=False):
    sc = build_scene(exploded=exploded)
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = lens
    cam = bpy.data.objects.new("Cam", cam_data)
    sc.collection.objects.link(cam)
    cam.location = Vector(cam_loc_mm) * S
    d = Vector(target_mm) * S - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam

    out = os.path.join(HERE, filename)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("Wrote", out)


if __name__ == "__main__":
    # 1. 3/4 Front-Right Hero View (shows hopper, black cap, black cover, white screw peeking out, white body/hook, servo behind)
    render_view(
        "preview_assembled.png",
        cam_loc_mm=(210, 235, 130),
        target_mm=(0, 20, 12),
        lens=56,
        exploded=False,
    )
    # 2. 3/4 Rear-Left View (shows 4.6 mm glass hook slot, no Wemos box, SGD90-360 servo mounted in back)
    render_view(
        "preview_rear.png",
        cam_loc_mm=(-225, -185, 115),
        target_mm=(0, 16, 12),
        lens=56,
        exploded=False,
    )
    # 3. Exploded View (shows all 6 printed parts + servo clearly separated)
    render_view(
        "preview_exploded.png",
        cam_loc_mm=(310, 245, 175),
        target_mm=(0, 36, 18),
        lens=50,
        exploded=True,
    )
