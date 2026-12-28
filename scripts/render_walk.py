"""把漫游相机渲成序列帧(可中断续渲)，再用 ffmpeg 合成:
blender -b Tulga.blend -P render_walk.py -- 输出目录 步长 宽 高 采样 [起始帧:步长]
末项可选, 从该帧起换用另一个步长(例如进内城后放慢)。
ffmpeg -framerate 15 -pattern_type glob -i '输出目录/*.png' -vf scale=1280:720:flags=lanczos -c:v libx264 -crf 18 -pix_fmt yuv420p walk.mp4"""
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
a = sys.argv[sys.argv.index('--')+1:]; out, step, W, H, spp = a[0], *map(int, a[1:5]); sc = bpy.context.scene; sc.camera = bpy.data.objects['CAM_00_漫游']; sc.render.resolution_x, sc.render.resolution_y = W, H; c = sc.cycles; c.samples = spp; c.max_bounces = 4; c.diffuse_bounces = 2; c.adaptive_threshold = .12; c.use_animated_seed = False; sc.render.use_persistent_data = True; os.makedirs(out, exist_ok=True); t = time.time(); n = 0
fs, st2 = map(int, a[5].split(':')) if len(a) > 5 else (sc.frame_end+1, step)
for f in [*range(sc.frame_start, min(fs, sc.frame_end+1), step), *range(fs, sc.frame_end+1, st2)]:
    p = f'{out}/{f:05d}.png'
    if os.path.exists(p) and os.path.getsize(p) > 2000: continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); n += 1
    if n % 20 == 0: print('WALK', f, '/', sc.frame_end, round((time.time()-t)/n, 2), 's/帧', flush=True)
print('WALKDONE', flush=True)
