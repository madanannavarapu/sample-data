import bpy

# Frame all objects in viewport
bpy.ops.view3d.view_all(use_all_regions=False)

# Force depsgraph update
dg = bpy.context.evaluated_depsgraph_update()

# Tag all 3D viewports for redraw
for window in bpy.context.window_manager.windows:
    for area in window.screen.areas:
        if area.type == 'VIEW_3D':
            area.tag_redraw()

# Verify
objs = [o.name for o in bpy.data.objects]
print('Objects:', objs)
print('File:', bpy.data.filepath)

# Now screenshot
bpy.ops.screen.screenshot(filepath='C:/Users/Admin/OneDrive/Documents/house_shell_v3.png')
print('Screenshot saved')
