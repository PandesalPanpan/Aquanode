"""Fit-test prints for the Component Box: the floor's relay module and buck converter areas, cut out of the real
floor (same posts, same engraved outlines), so the boards can be tried on a small, quick print before the whole box.

Run it from Fusion like build_component_box.py:
    import runpy; runpy.run_path(r"<repo>\\cad\\component-box\\build_fit_tests.py")["run"]("")
It builds the box geometry from build_component_box.py (nothing else changes), opens a new design with the test
pieces and writes print/fit-test/<piece>.stl + .step.
"""
import os
import runpy

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "print", "fit-test")
MARGIN = 3.0   # floor kept around each board's outline, mm

BOX = runpy.run_path(os.path.join(HERE, "build_component_box.py"))
tbm, box, CM = BOX["tbm"], BOX["box"], BOX["CM"]
TESTS = {"Relay module": "relay_test", "Buck converter": "buck_test"}


def pieces():
    """(file stem, board name, solid) for each test piece: the floor inside the board's outline + MARGIN."""
    out = []
    for name, stem in TESTS.items():
        b = BOX["FLOOR_BOARDS"][name]
        (bw, bd), (bx, by) = b["size"], b["at"]
        keep = box(bx - MARGIN, by - MARGIN, -1, bx + bw + MARGIN, by + bd + MARGIN, BOX["t"] + b["standoff"] + 1)
        sh = tbm.copy(BOX["floor_p"])
        assert tbm.booleanOperation(sh, keep, adsk.fusion.BooleanTypes.IntersectionBooleanType), stem
        assert sh.isSolid and sh.lumps.count == 1, f"{stem}: expected one solid piece"
        out.append((stem, name, sh))
    return out


def run(_context: str):
    app = adsk.core.Application.get()
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    doc.name = "Component Box fit tests"
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.DirectDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    root = design.rootComponent
    em = design.exportManager
    os.makedirs(OUT, exist_ok=True)
    for stem, name, sh in pieces():
        b = BOX["FLOOR_BOARDS"][name]
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = stem
        occ.component.bRepBodies.add(sh)
        em.execute(em.createSTEPExportOptions(os.path.join(OUT, f"{stem}.step"), occ.component))
        stl = em.createSTLExportOptions(occ.component.bRepBodies.item(0), os.path.join(OUT, f"{stem}.stl"))
        stl.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
        em.execute(stl)
        bb = sh.boundingBox
        size = [(getattr(bb.maxPoint, a) - getattr(bb.minPoint, a)) / CM for a in "xyz"]
        print(f"{stem}.stl  {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm, {sh.volume:.1f} cm3: {name} "
              f"{b['size'][0]:g} x {b['size'][1]:g} mm outline, {len(b['holes'])} solid posts "
              f"{b['standoff']:g} mm tall")
    app.activeViewport.fit()
