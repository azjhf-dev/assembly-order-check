# Example: flat-pack box with a screw-down lid

Six parts: `base`, `wall_front`, `wall_back`, `wall_left`, `wall_right`, `lid`.
Eight M4 fasteners hold the lid down from the top.

1. Convert the STEP: `FreeCADCmd ../tools/step_to_stl.py box.step stl/` and
   import the STLs.
2. Select in build order — base, the four walls, then the lid — and press
   **Mark selected as assembly parts**.
3. Walls slide in horizontally, so set each wall's `aoc_insert_dir` to point
   inward, e.g. `wall_left` gets `(1, 0, 0)`.
4. Place an empty at each lid screw head, +Z up, and **Mark selected as
   fasteners** with stage 5 (after the lid, order 5, is placed).
5. **Run assembly order check.**

What a failure looks like: if `wall_back`'s insertion direction is wrong
(`(-1,0,0)` instead of `(1,0,0)`), the sweep reports
`{"at_t": 0.5, "blocked_by": "wall_left"}` and both parts go red — the wall
cannot reach its slot because the opposite wall is already there. If the lid
is marked order 2 instead of 5, the four top fasteners report
`"blocked_by": ["lid"]` — the lid covers the screws you still need to drive.
