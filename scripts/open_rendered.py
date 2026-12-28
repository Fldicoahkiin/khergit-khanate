"""打开城市后直接进入渲染视图, 画面与 F12 一致。由 打开城市.command 调用, 也可以:
blender Tulga.blend --python scripts/open_rendered.py"""
import bpy
P = bpy.context.preferences.addons['cycles'].preferences
for t in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
    try: P.compute_device_type = t
    except TypeError: continue
    P.get_devices()
    if any(d.type == t for d in P.devices): [setattr(d, 'use', d.type == t) for d in P.devices]; bpy.context.scene.cycles.device = 'GPU'; break
else: bpy.context.scene.cycles.device = 'CPU'
def go():      # Blender 载入文件时会把渲染预览强制改回实体模式, 所以要等界面出来后再切换
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            for s in a.spaces:
                if s.type == 'VIEW_3D': s.shading.type = 'RENDERED'; s.overlay.show_overlays = False; s.region_3d.view_perspective = 'CAMERA'
bpy.app.timers.register(go, first_interval=1.0)
