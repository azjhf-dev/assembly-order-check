bl_info = {
    "name": "Assembly Order Check",
    "author": "azjhf-dev",
    "version": (0, 1, 0),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > Assembly Check",
    "description": ("Simulate step-by-step assembly order: flag collisions and "
                    "blocked fasteners in red before you print or build."),
    "category": "Object",
}

import bpy

from . import operators
from .mcp_bridge import start_server, stop_server


class AOC_OT_bridge_start(bpy.types.Operator):
    bl_idname = "aoc.bridge_start"
    bl_label = "Start AI bridge (127.0.0.1:9107)"

    def execute(self, context):
        start_server()
        self.report({'INFO'}, "Assembly Order Check bridge listening on 127.0.0.1:9107")
        return {'FINISHED'}


class AOC_OT_bridge_stop(bpy.types.Operator):
    bl_idname = "aoc.bridge_stop"
    bl_label = "Stop AI bridge"

    def execute(self, context):
        stop_server()
        return {'FINISHED'}


class AOC_PT_panel(bpy.types.Panel):
    bl_label = "Assembly Order Check"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Assembly Check"

    def draw(self, context):
        col = self.layout.column(align=True)
        col.operator("aoc.mark_parts")
        col.operator("aoc.mark_fastener")
        col.separator()
        col.operator("aoc.run_check", icon='PLAY')
        col.operator("aoc.clear_flags", icon='X')
        col.separator()
        col.operator("aoc.bridge_start", icon='LINKED')
        col.operator("aoc.bridge_stop", icon='UNLINKED')


classes = operators.classes + (AOC_OT_bridge_start, AOC_OT_bridge_stop, AOC_PT_panel)


def register():
    for c in classes:
        bpy.utils.register_class(c)


def unregister():
    stop_server()
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
