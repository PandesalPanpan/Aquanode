"""Renders the fit check (run build_fit_check.py first).

Run:  Y:\\Applications\\Blender\\blender.exe -b -P cad\\fit-check\\render.py
Writes cad/fit-check/fit_top.png (lid off, looking down) and fit_front.png (front wall cut away),
then labels them (labels are drawn by label.py with Pillow, using the 2D positions saved here).
"""
import json
import math
import os

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
S = 0.01  # mm -> Blender units (1 unit = 100 mm keeps the camera numbers small)

COLORS = {
    "box": (0.42, 0.47, 0.50, 1), "box_cut": (0.42, 0.47, 0.50, 1),
    "pcb": (0.10, 0.45, 0.22, 1), "esp32": (0.08, 0.08, 0.10, 1), "usb": (0.85, 0.85, 0.85, 1),
    "buck": (0.10, 0.30, 0.75, 1), "fan": (0.20, 0.20, 0.22, 1), "modules_front": (0.80, 0.25, 0.15, 1),
    "bolts": (0.75, 0.75, 0.75, 1), "draft_posts": (0.9, 0.8, 0.1, 1),
}
# NOT FINAL parts get yellow/black caution stripes so nobody mistakes them for measured parts
NOT_FINAL = {"buck", "fan", "modules_front", "draft_posts"}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1100
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.92, 0.93, 0.95, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sc.world = world
    return sc


def load(name):
    bpy.ops.wm.stl_import(filepath=os.path.join(CACHE, f"{name}.stl"))
    ob = bpy.context.selected_objects[0]
    ob.name = name
    ob.scale = (S, S, S)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    if name in NOT_FINAL:
        nt = mat.node_tree
        tc = nt.nodes.new("ShaderNodeTexCoord")
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "BANDS"
        wave.bands_direction = "DIAGONAL"
        wave.inputs["Scale"].default_value = 0.12
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        ramp.color_ramp.elements[0].color = (0.02, 0.02, 0.02, 1)
        ramp.color_ramp.elements[1].position = 0.5
        ramp.color_ramp.elements[1].color = (1.0, 0.78, 0.0, 1)
        nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
        nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = COLORS[name]
    bsdf.inputs["Roughness"].default_value = 0.6
    ob.data.materials.append(mat)
    return ob


def camera(sc, loc, target, lens=40):
    cam = bpy.data.cameras.new("cam")
    cam.lens = lens
    ob = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(ob)
    ob.location = Vector(loc) * S
    d = Vector(target) * S - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = ob
    return ob


def lights(sc):
    for loc, e in [((-200, 300, 500), 900000), ((400, 400, 300), 500000), ((90, -300, 400), 300000)]:
        L = bpy.data.lights.new("l", "POINT")
        L.energy = e * S * S
        L.shadow_soft_size = 0.5
        o = bpy.data.objects.new("l", L)
        o.location = Vector(loc) * S
        sc.collection.objects.link(o)
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 2.5
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (math.radians(35), math.radians(-20), 0)
    sc.collection.objects.link(so)


def render(view, groups, cam_loc, target, lens):
    sc = reset()
    for g in groups:
        load(g)
    lights(sc)
    cam = camera(sc, cam_loc, target, lens)
    out = os.path.join(HERE, f"fit_{view}.png")
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    anchors = json.load(open(os.path.join(CACHE, "anchors.json")))
    pos = {}
    for n, (x, y, z) in anchors.items():
        p = world_to_camera_view(sc, cam, Vector((x, y, z)) * S)
        pos[n] = [p.x * sc.render.resolution_x, (1 - p.y) * sc.render.resolution_y, p.z]
    json.dump(pos, open(os.path.join(CACHE, f"labels_{view}.json"), "w"), indent=1)


# Top: lid off, looking straight down (Y = away from the glass points down the image)
render("top", ["box", "pcb", "esp32", "usb", "buck", "fan", "modules_front", "draft_posts", "bolts"],
       (90, 35, 520), (90, 35, 0), 95)
# Front: front wall cut away, looking at the back wall from the room side, a little from above
render("front", ["box_cut", "pcb", "esp32", "usb", "buck", "fan", "draft_posts", "bolts"],
       (90, 330, 190), (90, 20, 60), 38)
print("rendered")
