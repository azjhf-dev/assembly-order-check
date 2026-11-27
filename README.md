# Assembly Order Check

A Blender add-on that answers the question flat-pack furniture and 3D prints
keep asking: **this design looks finished — can it actually be built in the
order I plan to build it?**

Import your CAD assembly, set the build order, and the add-on simulates the
step-by-step assembly: each part slides in along its insertion direction while
already-placed parts are collision-checked, and every fastener gets a tool
access check along its drive axis. Anything that collides or blocks a screw
gets flagged **in red**, with a JSON report listing exactly which part blocked
what — before you print or manufacture a single part.

Inspired by David Zedan's Short
["Why 'Approved' CAD Designs Fail to Build (And How to Test Assembly Order in Blender)"](https://youtube.com/shorts/Had8Ooej7QQ).

## What it checks

- **Insertion path collisions** — a part that has to pass *through* an
  already-placed part to reach its final position (BVH sweep, 16 samples).
- **Interference at rest** — two parts occupying the same space in the final
  assembly (classic clash check).
- **Blocked fasteners** — after later parts go in, can the screwdriver or hex
  key still reach each fastener head along its axis? Corridor rays (central +
  4 offset by driver radius) are cast against every part placed *after* the
  fastener's stage.
- **Build-order sanity** — manual order, `aoc_after` dependencies
  (topological sort with cycle detection), or an auto base-first heuristic.

## Install

1. Copy `addon/assembly_order_check` into your Blender add-ons folder, or zip
   it and use *Edit > Preferences > Add-ons > Install from Disk*.
2. Enable **Assembly Order Check**. The panel appears in the 3D viewport
   sidebar under *Assembly Check*.

Blender 4.0+. No other dependencies for the checks themselves.

## Getting CAD in: STEP

Blender does not import STEP natively, so bring parts in as meshes first:

- **Any STEP importer add-on** — e.g. a Blender STEP/STP importer from the
  community — then mark the imported meshes as assembly parts.
- **Headless FreeCAD** (included): `tools/step_to_stl.py` converts one STEP
  file into per-part STL files, keeping CAD part names:
  `FreeCADCmd tools/step_to_stl.py input.step out_dir/`
  Then *File > Import > STL* the folder.

## Use

1. Select meshes in the order you plan to build them → **Mark selected as
   assembly parts**. Each gets `aoc_order` and `aoc_insert_dir` (default:
   dropped in from above, `(0,0,-1)`; edit per part in Object Properties >
   Custom Properties).
2. For screws/bolts: add an empty (or the fastener mesh) at the fastener head
   with local **+Z pointing out** (where the tool comes from) → **Mark
   selected as fasteners** with the assembly stage it is driven at.
3. **Run assembly order check**. Flagged parts turn red; the report lands in
   `aoc_report.json` next to the .blend and in a `AOC_REPORT` text block.
4. **Clear red flags** to reset.

Custom properties per part: `aoc_order` (int), `aoc_insert_dir` (vec3),
`aoc_after` (comma-separated part names that must be placed first).
Per fastener: `aoc_stage` (int), `aoc_reach` (m, default 0.2),
`aoc_radius` (driver head radius, default 5 mm).

## AI bridge (MCP-style)

The short drives Blender from an AI assistant over MCP. This add-on ships a
minimal JSON-lines bridge on `127.0.0.1:9107` (**Start AI bridge** in the
panel) exposing: `ping`, `list_parts`, `list_fasteners`, `set_order`,
`set_insert_dir`, `run_check`, `get_report`, `clear_flags`.

Example session:

```
{"cmd": "list_parts"}
{"cmd": "set_order", "params": {"part": "cover", "order": 7}}
{"cmd": "run_check", "params": {"clearance": 0.5}}
{"cmd": "get_report"}
```

Point any agent that can open a TCP socket at it, or front it with an MCP
server wrapper (e.g. alongside
[ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender),
which this complements — that project is general Blender control; this repo
is the assembly-order analysis).

## Report format

```json
{
  "summary": {"parts": 6, "steps_with_collision": 1,
              "fasteners_checked": 8, "fasteners_blocked": 1},
  "order": ["base", "wall_left", "..."],
  "steps": [{"stage": 3, "part": "cover",
             "path_collisions": [{"at_t": 0.438, "blocked_by": "wall_left"}],
             "interference_at_rest": []}],
  "fasteners": [{"fastener": "m4_corner", "stage": 5, "blocked_by": ["cover"],
                 "status": "BLOCKED"}],
  "flagged_parts": ["cover", "wall_left"]
}
```

## Limits

- Base meshes only; apply modifiers first if they change the shape.
- Collision is polygon overlap (BVH), not full physics; a part that *just
  grazes* on a diagonal path may need a finer `SWEEP_STEPS`.
- Fastener corridor is 5 rays, an approximation of the driver cylinder.
- Runtime-tested status: unit tests cover the ordering core
  (`tests/test_sequencing.py`, 5/5 passing). The bpy runtime paths are
  written against the Blender 4.x API but **not yet exercised inside a live
  Blender** — first live run is on you; please open an issue with what breaks.

## Safety

As the short says: **back up your file first**, and inspect every flagged
issue yourself. The check narrows where to look; it does not approve a design.

## License

MIT
