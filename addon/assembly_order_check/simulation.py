"""Orchestrates the step-by-step assembly-order check.

Conventions (all plain custom properties, settable from the panel or by hand):
  Parts live in the ASSEMBLY collection (or any mesh object with "aoc_order").
    aoc_order       int    placement order, 0 = first
    aoc_insert_dir  float[3]  direction the part slides in along (default (0,0,-1),
                              i.e. dropped in from above)
    aoc_after       string comma-separated part names that must be placed first
  Fasteners live in the FASTENERS collection (empties or meshes, local +Z is
  the drive axis pointing OUT of the part, i.e. where the tool comes from).
    aoc_stage       int    assembly step at which this fastener is driven
    aoc_reach       float  tool reach to keep clear, metres (default 0.2)
    aoc_radius      float  driver head radius for the corridor (default 0.005)
    aoc_clearance   float  how far out parts start their slide (default 0.5)
"""
import bpy
from mathutils import Vector

from . import collision, fasteners, report as report_mod
from .order_core import auto_order, topological_sort, validate_order, OrderError

DEFAULT_CLEARANCE = 0.5
SWEEP_STEPS = 16


def assembly_parts():
    return [o for o in bpy.data.objects
            if o.type == 'MESH' and "aoc_order" in o]


def fastener_objects():
    return [o for o in bpy.data.objects if "aoc_stage" in o]


def resolve_order(parts):
    """Return part names in placement order, honoring aoc_after deps."""
    names = [p.name for p in parts]
    deps = {}
    for p in parts:
        raw = p.get("aoc_after", "")
        if raw:
            deps[p.name] = [d.strip() for d in raw.split(",") if d.strip()]
    if deps:
        return topological_sort(names, deps)
    validate_order([{"name": p.name, "order": int(p["aoc_order"])} for p in parts])
    return [n for n, _ in sorted(((p.name, int(p["aoc_order"])) for p in parts),
                                 key=lambda kv: (kv[1], kv[0]))]


def run_check(context, clearance=DEFAULT_CLEARANCE, steps=SWEEP_STEPS):
    scene = context.scene
    depsgraph = context.evaluated_depsgraph_get()
    parts = assembly_parts()
    if len(parts) < 2:
        raise OrderError("need at least 2 assembly parts (mesh objects with aoc_order)")
    by_name = {p.name: p for p in parts}
    order = resolve_order(parts)

    placed_bvhs = {}
    placed_stage = {}   # part name -> stage index it was placed at
    step_results = []
    flagged = set()

    for stage, name in enumerate(order):
        part = by_name[name]
        direction = Vector(part.get("aoc_insert_dir", (0.0, 0.0, -1.0)))
        hits = collision.path_collisions(part, placed_bvhs, direction,
                                         clearance, steps=steps)
        rest = [n for n, bvh in placed_bvhs.items()
                if collision.bvhs_overlap(collision.bvh_from_object(part), bvh)]
        step_results.append({
            "stage": stage,
            "part": name,
            "insert_direction": list(direction),
            "path_collisions": [{"at_t": round(t, 3), "blocked_by": n} for t, n in hits],
            "interference_at_rest": rest,
        })
        if hits or rest:
            flagged.add(name)
            flagged.update(n for _t, n in hits)
            flagged.update(rest)
            report_mod.flag_object(part)
        placed_bvhs[name] = collision.bvh_from_object(part)
        placed_stage[name] = stage

    fastener_results = []
    for f in fastener_objects():
        stage = int(f["aoc_stage"])
        reach = float(f.get("aoc_reach", 0.2))
        radius = float(f.get("aoc_radius", 0.005))
        later = {n for n, s in placed_stage.items() if s > stage}
        blocked_by = fasteners.fastener_blocked(
            scene, depsgraph, f, reach, radius, later)
        fastener_results.append({
            "fastener": f.name,
            "stage": stage,
            "reach": reach,
            "blocked_by": blocked_by,
            "status": "BLOCKED" if blocked_by else "clear",
        })
        if blocked_by:
            flagged.add(f.name)
            flagged.update(blocked_by)

    report = {
        "summary": {
            "parts": len(order),
            "steps_with_collision": sum(1 for s in step_results
                                        if s["path_collisions"] or s["interference_at_rest"]),
            "fasteners_checked": len(fastener_results),
            "fasteners_blocked": sum(1 for f in fastener_results if f["blocked_by"]),
        },
        "order": order,
        "steps": step_results,
        "fasteners": fastener_results,
        "flagged_parts": sorted(flagged),
    }
    path = report_mod.write_report(report)
    report["report_path"] = path
    return report
