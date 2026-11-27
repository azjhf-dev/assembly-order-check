import bpy
from bpy.props import FloatProperty, IntProperty

from . import report as report_mod
from .order_core import OrderError


def _meshes_in_context(context):
    return [o for o in context.selected_objects if o.type == 'MESH']


class AOC_OT_mark_parts(bpy.types.Operator):
    """Give selected meshes the next aoc_order values (selection order)."""
    bl_idname = "aoc.mark_parts"
    bl_label = "Mark selected as assembly parts (in selection order)"

    def execute(self, context):
        meshes = _meshes_in_context(context)
        if not meshes:
            self.report({'ERROR'}, "Select at least one mesh object")
            return {'CANCELLED'}
        base = max([int(o.get("aoc_order", -1)) for o in bpy.data.objects] + [-1]) + 1
        for i, o in enumerate(meshes):
            o["aoc_order"] = base + i
            if "aoc_insert_dir" not in o:
                o["aoc_insert_dir"] = (0.0, 0.0, -1.0)
        self.report({'INFO'}, "Marked %d part(s) from order %d" % (len(meshes), base))
        return {'FINISHED'}


class AOC_OT_mark_fastener(bpy.types.Operator):
    """Mark selected objects as fasteners driven at a given assembly stage.
    Local +Z must point OUT of the assembly (where the tool approaches from)."""
    bl_idname = "aoc.mark_fastener"
    bl_label = "Mark selected as fasteners"

    stage: IntProperty(name="Stage", default=0, min=0)
    reach: FloatProperty(name="Tool reach (m)", default=0.2, min=0.0)
    radius: FloatProperty(name="Driver radius (m)", default=0.005, min=0.0)

    def execute(self, context):
        sel = context.selected_objects
        if not sel:
            self.report({'ERROR'}, "Select at least one object")
            return {'CANCELLED'}
        for o in sel:
            o["aoc_stage"] = self.stage
            o["aoc_reach"] = self.reach
            o["aoc_radius"] = self.radius
        self.report({'INFO'}, "Marked %d fastener(s) at stage %d" % (len(sel), self.stage))
        return {'FINISHED'}


class AOC_OT_run(bpy.types.Operator):
    """Simulate the assembly order and flag collisions / blocked fasteners in red."""
    bl_idname = "aoc.run_check"
    bl_label = "Run assembly order check"

    clearance: FloatProperty(name="Slide-in clearance (m)", default=0.5, min=0.01)

    def execute(self, context):
        from .simulation import run_check
        try:
            report = run_check(context, clearance=self.clearance)
        except OrderError as e:
            self.report({'ERROR'}, str(e))
            return {'CANCELLED'}
        s = report["summary"]
        self.report({'INFO'},
                    "Done: %d steps with collision, %d/%d fasteners blocked. Report: %s"
                    % (s["steps_with_collision"], s["fasteners_blocked"],
                       s["fasteners_checked"], report["report_path"]))
        return {'FINISHED'}


class AOC_OT_clear(bpy.types.Operator):
    bl_idname = "aoc.clear_flags"
    bl_label = "Clear red flags"

    def execute(self, context):
        report_mod.clear_flags(list(bpy.data.objects))
        return {'FINISHED'}


classes = (AOC_OT_mark_parts, AOC_OT_mark_fastener, AOC_OT_run, AOC_OT_clear)
