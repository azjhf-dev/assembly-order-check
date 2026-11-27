"""Report writing: JSON on disk plus a text datablock in the .blend."""
import json
import time
import bpy

FLAG_MATERIAL = "AOC_FLAG_RED"


def flag_material():
    mat = bpy.data.materials.get(FLAG_MATERIAL)
    if mat is None:
        mat = bpy.data.materials.new(FLAG_MATERIAL)
        mat.diffuse_color = (1.0, 0.05, 0.05, 1.0)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (1.0, 0.05, 0.05, 1.0)
            bsdf.inputs["Emission"].default_value = (1.0, 0.0, 0.0, 1.0)
    return mat


def flag_object(obj):
    obj.color = (1.0, 0.05, 0.05, 1.0)
    if not any(m and m.name == FLAG_MATERIAL for m in obj.data.materials):
        obj.data.materials.append(flag_material())


def clear_flags(objects):
    for obj in objects:
        obj.color = (1.0, 1.0, 1.0, 1.0)
        if obj.type == 'MESH':
            for i, m in enumerate(obj.data.materials):
                if m and m.name == FLAG_MATERIAL:
                    obj.data.materials.pop(index=i)


def write_report(report, filepath="//aoc_report.json"):
    report["generated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    path = bpy.path.abspath(filepath)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    text = bpy.data.texts.get("AOC_REPORT") or bpy.data.texts.new("AOC_REPORT")
    text.clear()
    text.write(json.dumps(report, indent=2))
    return path
