"""Headless STEP -> per-part STL conversion using FreeCAD's command line.

Usage:
  FreeCADCmd step_to_stl.py input.step output_dir/

Each solid in the STEP file becomes output_dir/<part_name>.stl, named from the
CAD tree so assembly order metadata survives the trip into Blender. Import the
STLs in Blender (File > Import > STL), then mark them as assembly parts.

FreeCAD is free: https://www.freecad.org/downloads.php
"""
import os
import sys

import FreeCAD  # noqa: F401  (provided by FreeCADCmd)
import Import
import Mesh


def main():
    argv = [a for a in sys.argv if not a.startswith("-")]
    # argv: [FreeCADCmd, step_to_stl.py, input.step, output_dir]
    step_path, out_dir = argv[-2], argv[-1]
    os.makedirs(out_dir, exist_ok=True)
    doc = FreeCAD.newDocument("aoc_import")
    Import.insert(step_path, doc.Name)
    count = 0
    for obj in doc.Objects:
        if hasattr(obj, "Shape") and obj.Shape and obj.Shape.Solids:
            safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in obj.Label)
            Mesh.export([obj], os.path.join(out_dir, safe + ".stl"))
            count += 1
    print("exported %d parts to %s" % (count, out_dir))


main()
