"""渲染机位: blender -b <City>.blend -P render.py -- 输出目录 宽 高 采样 机位前缀(逗号分隔|all) [线程]"""
import bpy, sys, os, time
def device():
    """有显卡就用显卡(Metal/OptiX/CUDA/HIP/oneAPI), 否则用处理器"""
    P = bpy.context.preferences.addons['cycles'].preferences
    for t in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: P.compute_device_type = t
        except TypeError: continue
        P.get_devices(); L = [d for d in P.devices if d.type == t]
        if L: [setattr(d, 'use', d.type == t) for d in P.devices]; bpy.context.scene.cycles.device = 'GPU'; return t
    bpy.context.scene.cycles.device = 'CPU'; return 'CPU'
print('DEVICE', device(), flush=True)
a = sys.argv[sys.argv.index('--')+1:]; out, W, H, spp, sel = a[0], int(a[1]), int(a[2]), int(a[3]), a[4]; sc = bpy.context.scene
if len(a) > 5: sc.render.threads_mode = 'FIXED'; sc.render.threads = int(a[5])
sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples = W, H, spp; sc.render.resolution_percentage = 100
if spp < 40: sc.cycles.adaptive_threshold = .1 if spp < 20 else .055; sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2
sc.render.use_persistent_data = True                                 # 同一城的多个机位复用场景数据
os.makedirs(out, exist_ok=True); cams = sorted(o.name for o in sc.objects if o.type == 'CAMERA')
for c in cams:
    if c.startswith('CAM_00') and sel == 'all': continue
    if sel != 'all' and not any(c[4:].startswith(p) for p in sel.split(',')): continue
    t = time.time(); sc.camera = bpy.data.objects[c]; sc.cycles.samples = int(spp*1.15) if c.endswith('内') and spp > 24 else spp; sc.cycles.max_bounces = 5 if c.endswith('内') and spp > 24 else (4 if spp < 40 else 6); sc.cycles.diffuse_bounces = 3 if c.endswith('内') and spp > 24 else 2; sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = f'{out}/{c[4:]}.png'; bpy.ops.render.render(write_still=True); print('OUT', c, round(time.time()-t, 1), 's', flush=True)
