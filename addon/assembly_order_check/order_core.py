"""Pure-Python assembly ordering logic. No bpy imports, so it is unit-testable
outside Blender."""

class OrderError(ValueError):
    pass


def validate_order(parts):
    """parts: list of {"name": str, "order": int}. Reject duplicate orders."""
    seen = {}
    for p in parts:
        o = p["order"]
        if o in seen:
            raise OrderError(
                "duplicate order %s on parts %r and %r" % (o, seen[o], p["name"]))
        seen[o] = p["name"]
    return True


def auto_order(parts):
    """Default heuristic order: lowest bounding-box bottom first (base plate
    first), ties broken by name. parts: list of {"name", "min_z"}.
    Returns list of names in placement order."""
    return [p["name"] for p in sorted(parts, key=lambda p: (p["min_z"], p["name"]))]


def topological_sort(names, deps):
    """names: iterable of part names. deps: {name: [names that must be placed
    first]}. Returns placement order or raises OrderError on a cycle or an
    unknown dependency."""
    names = list(names)
    known = set(names)
    for n, ds in deps.items():
        if n not in known:
            raise OrderError("dependency declared on unknown part %r" % n)
        for d in ds:
            if d not in known:
                raise OrderError("part %r depends on unknown part %r" % (n, d))
    placed, order = set(), []
    remaining = list(names)
    while remaining:
        progressed = False
        for n in list(remaining):
            if all(d in placed for d in deps.get(n, [])):
                order.append(n)
                placed.add(n)
                remaining.remove(n)
                progressed = True
        if not progressed:
            raise OrderError("cyclic dependency among: %s" % ", ".join(remaining))
    return order
