"""Fastener access checks: can the driver reach the fastener head along its
axis after later parts are placed?"""
import bpy
from mathutils import Vector


def _corridor_rays(fastener, radius):
    """Yield (origin, direction) rays for the access corridor: one central ray
    plus four rays offset by `radius` around the fastener head."""
    mw = fastener.matrix_world
    origin = mw.translation
    axis = (mw.to_3x3() @ Vector((0, 0, 1))).normalized()  # local +Z is the drive axis
    yield origin, axis
    if radius > 0:
        side = axis.orthogonal().normalized() * radius
        side2 = axis.cross(side).normalized() * radius
        for off in (side, -side, side2, -side2):
            yield origin + off, axis


def fastener_blocked(scene, depsgraph, fastener, reach, radius, blocker_names):
    """Cast the corridor rays. Returns the sorted names of parts in
    `blocker_names` that any ray hits within `reach`."""
    blocked_by = set()
    for origin, axis in _corridor_rays(fastener, radius):
        hit, _loc, _n, _i, obj, _m = scene.ray_cast(depsgraph, origin, axis, distance=reach)
        if hit and obj and obj.name in blocker_names:
            blocked_by.add(obj.name)
    return sorted(blocked_by)
