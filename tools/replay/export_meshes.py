"""FreeCAD: writes the meshes the Blender replay needs into tools/replay/.cache/.
Run: Y:\Applications\FreeCAD\bin\freecadcmd.exe tools\replay\export_meshes.py
(The Component Box and its contents come from cad/fit-check/.cache: run cad/fit-check/build_fit_check.py first.)
"""
import os
import Part
import MeshPart

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
CACHE = os.path.join(HERE, ".cache")
os.makedirs(CACHE, exist_ok=True)
# Feeder main body in its design frame: X up when hung, Y along the spine (servo end y=0), Z extrusion.
body = Part.read(os.path.join(ROOT, "cad", "feeder", "main_body.step"))
MeshPart.meshFromShape(Shape=body, LinearDeflection=0.05, AngularDeflection=0.2).write(
    os.path.join(CACHE, "feeder_body.stl"))
print("wrote", os.path.join(CACHE, "feeder_body.stl"))
