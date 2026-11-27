"""BVH-based collision checks inside Blender."""
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector


def bvh_from_object(obj, matrix=None):
    """Build a BVHTree from the object's base mesh transformed by `matrix`
    (defaults to its world matrix). Modifiers are not evaluated; document or
    apply them first."""
    mw = matrix if matrix is not None else obj.matrix_world
    verts = [mw @ v.co for v in obj.data.vertices]
    polys = [tuple(p.vertices) for p in obj.data.polygons]
    return BVHTree.FromPolygons(verts, polys)


def bvhs_overlap(bvh_a, bvh_b):
    """True if the two trees share at least one intersecting polygon pair."""
    return len(bvh_a.overlap(bvh_b)) > 0


def path_collisions(mover, placed_bvhs, direction, clearance, steps=16):
    """Slide `mover` from (placed pose - direction * clearance) into its placed
    pose along +direction in `steps` samples. placed_bvhs: {name: BVHTree}.
    Returns [(t, blocking_part_name), ...] for the first sample that hits each
    blocking part. t is 0..1 along the insertion path."""
    hits = {}
    start = -Vector(direction).normalized() * clearance
    for i in range(steps + 1):
        t = i / steps
        offset = start * (1.0 - t)
        from mathutils import Matrix
        mw = Matrix.Translation(offset) @ mover.matrix_world
        mover_bvh = bvh_from_object(mover, mw)
        for name, bvh in placed_bvhs.items():
            if name in hits:
                continue
            if bvhs_overlap(mover_bvh, bvh):
                hits[name] = t
    return [(t, n) for n, t in sorted(hits.items(), key=lambda kv: kv[1])]
