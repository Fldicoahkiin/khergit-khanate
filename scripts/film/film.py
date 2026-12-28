"""渲染某些镜头的关键帧(颜色 + 深度), 并写出 warp 需要的相机文件。可中断续渲。
blender -b <City>.blend -P scripts/film/film.py -- 输出目录 宽 高 采样 镜头前缀(逗号分隔) [模式] [关键帧倍率]
模式: beauty(默认) | clay 素模 | wire 线框 | check 只查穿模 | first 每镜头只渲首/中/尾三帧预览"""
import bpy, sys, os, time
import numpy as np
from mathutils import Matrix, Vector
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import shots as SH
a = sys.argv[sys.argv.index('--')+1:]; out, W, H, spp, sel = a[0], int(a[1]), int(a[2]), int(a[3]), a[4].split(','); mode = a[5] if len(a) > 5 else 'beauty'; mul = float(a[6]) if len(a) > 6 else 1.; sc = bpy.context.scene; SUB = 4
def device():
    P = bpy.context.preferences.addons['cycles'].preferences
    for t in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try: P.compute_device_type = t
        except TypeError: continue
        P.get_devices(); L = [d for d in P.devices if d.type == t]
        if L: [setattr(d, 'use', d.type == t) for d in P.devices]; sc.cycles.device = 'GPU'; return t
    sc.cycles.device = 'CPU'; return 'CPU'
def kit_stage():
    """资产库镜头: 按大小重新排成紧凑的展示阵列, 配地面和天光"""
    O = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith(('tree', 'pine', 'poplar', 'grass', 'reeds', 'hauz', 'tug9', 'drape', 'litter', 'dung', 'viga', 'spout', 'vent', 'merlon'))]
    rank = {k: i for i, k in enumerate(('Goods', 'Interior', 'Textiles', 'Horse', 'Yard', 'Military', 'Market', 'Openings', 'Animals', 'People', 'Transport', 'Construction', 'Workshop', 'Banners', 'Rocks', 'Awnings', 'Roof', 'Water', 'Landmark', 'Nomad'))}
    keep = set(O); [setattr(o, 'hide_render', True) for o in sc.objects if o not in keep]; B = lambda o: np.array(o.bound_box); O.sort(key=lambda o: (rank.get(o.get('kit_category'), 30), o.name)); x, y, row, dep = 0., 0., [], 0.
    def flush():
        for o_, x_, b_ in row: o_.location = (x_-b_[:, 0].min(), y-dep-b_[:, 1].min()+(dep-np.ptp(b_[:, 1]))/2, max(0., -b_[:, 2].min()))
    for o in O:
        b = B(o); w = np.ptp(b[:, 0])
        if x+w > 46: flush(); y -= dep+.55; x, row, dep = 0., [], 0.
        row.append((o, x, b)); x += w+.45; dep = max(dep, np.ptp(b[:, 1]))
    flush(); print('KITSTAGE', len(O), '件, 纵深', round(-y+dep, 1), flush=True)
    bpy.ops.mesh.primitive_plane_add(size=600, location=(22, -30, -.005)); m = bpy.data.materials.new('stage'); m.use_nodes = True; q = m.node_tree.nodes['Principled BSDF'].inputs; q['Base Color'].default_value = (.105, .092, .078, 1); q['Roughness'].default_value = .72; bpy.context.object.data.materials.append(m)
    w = bpy.data.worlds.new('stage'); sc.world = w; w.use_nodes = True; N = w.node_tree; e = N.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.join(SH.ROOT, 'textures/hdri/kloofendal_48d_partly_cloudy_puresky.hdr')); N.links.new(e.outputs[0], N.nodes['Background'].inputs[0]); N.nodes['Background'].inputs[1].default_value = .55
    l = bpy.data.lights.new('key', 'SUN'); l.energy = 4.2; l.angle = .03; l.color = (1, .9, .76); k = bpy.data.objects.new('key', l); k.matrix_world = Vector((.55, .55, .62)).to_track_quat('Z', 'Y').to_matrix().to_4x4(); sc.collection.objects.link(k); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.engine = 'CYCLES'; sc.name = 'kit'; bpy.context.view_layer.update()
if 'KIT_Goods' in bpy.data.collections and sc.name == 'Scene': kit_stage()
S = [s for s in SH.SHOTS if s['city'] == sc.name.lower() and any(s['name'].startswith(p) for p in sel)]
if mode == 'check':
    from walk_geom import Geom
    G = Geom(sc)
    for s in S:
        n = SH.frames(s); P = np.array([SH.pose(s, i/(n-1))[0][:, 3] for i in range(n)]); bad = []; mn = (9, '', 0)
        for i in range(n):
            if i:
                for k in G.near_ids(P[i-1], P[i]):
                    if np.abs(P[i]-P[i-1]).max() > 1e-4 and G.crosses(k, P[i-1], P[i]): bad.append((i, G.name(k)))
            for k in G.near_ids(P[i], P[i], .5): r = G.closest(k, P[i])[1]; mn = min(mn, (round(r, 2), G.name(k), i))
        print('SHOTCHECK', s['name'], '帧', n, '行程', round(float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()), 1), 'm 穿过', bad[:4], '最近', mn, flush=True)
    sys.exit()
EV0 = sc.view_settings.exposure
print('DEVICE', device(), flush=True)
cd = bpy.data.cameras.new('FILM'); cam = bpy.data.objects.new('FILM', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.clip_start = .05; cd.clip_end = 20000
r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100; r.use_persistent_data = True; c = sc.cycles; c.samples = spp; c.adaptive_threshold = .02 if spp > 40 else .04; c.max_bounces = 5; c.diffuse_bounces = 3; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_use_gpu = True; c.use_animated_seed = False; vl = sc.view_layers[0]; vl.use_pass_z = True
r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'; r.image_settings.color_mode = 'RGB'; r.image_settings.compression = 5; r.use_stamp = False; r.stamp_note_text = ''
sc.use_nodes = True; nt = sc.node_tree; rl = next(n for n in nt.nodes if n.type == 'R_LAYERS') if any(n.type == 'R_LAYERS' for n in nt.nodes) else nt.nodes.new('CompositorNodeRLayers'); fo = nt.nodes.new('CompositorNodeOutputFile'); fo.format.file_format = 'OPEN_EXR'; fo.format.color_depth = '32'; fo.format.color_mode = 'RGB'; nt.links.new(rl.outputs['Depth'], fo.inputs[0])
if mode in ('clay', 'wire'):
    m = bpy.data.materials.new('OVR'); m.use_nodes = True; N = m.node_tree; b = N.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.42, .40, .38, 1) if mode == 'clay' else (.035, .045, .06, 1); b.inputs['Roughness'].default_value = .85
    if mode == 'wire': w = N.nodes.new('ShaderNodeWireframe'); w.use_pixel_size = True; w.inputs[0].default_value = .9*W/2560; e = N.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (.35, .75, 1., 1); e.inputs[1].default_value = 1.4; mx = N.nodes.new('ShaderNodeMixShader'); N.links.new(w.outputs[0], mx.inputs[0]); N.links.new(b.outputs[0], mx.inputs[1]); N.links.new(e.outputs[0], mx.inputs[2]); N.links.new(mx.outputs[0], N.nodes['Material Output'].inputs[0])
    vl.material_override = m
def pix(p):
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; v = np.empty(W*H*im.channels, np.float32); im.pixels.foreach_get(v); v = v.reshape(H, W, im.channels)[::-1]; bpy.data.images.remove(im); return v
row = lambda M: ' '.join('%.9g' % v for v in M.ravel()); fx = lambda l: l/36*W
for s in S:
    d = f"{out}/{s['name']}{'' if mode in ('beauty', 'first') else '_'+mode}"; os.makedirs(d, exist_ok=True); nk = 3 if mode == 'first' else max(2, round(s['keys']*mul)); n = SH.frames(s); T = [i/(nk-1) for i in range(nk)]
    if mode != 'first':
        with open(d+'/keys.txt', 'w') as f:
            for i, t in enumerate(T): M, l = SH.pose(s, t); f.write(f'{t:.8f} {d}/k{i:03d}.rgb {d}/k{i:03d}.z {fx(l):.6f} {row(M)}\n')
        with open(d+'/cams.txt', 'w') as f:
            for i in range(n):
                for q in range(SUB): t = min(1, max(0, (i+(q+.5)/SUB*.5)/(n-.5))); M, l = SH.pose(s, t); f.write(f'{t:.8f} {fx(l):.6f} {row(M)}\n')      # 180° 快门
    for i, t in enumerate(T):
        p = f'{d}/k{i:03d}'
        if os.path.exists(p+('.png' if mode == 'first' else '.z')): continue
        t0 = time.time(); M, l = SH.pose(s, t); cd.lens = l; sc.view_settings.exposure = EV0+SH.ev(s, t); cam.matrix_world = Matrix([*M.tolist(), [0, 0, 0, 1]]); r.filepath = p+'.png'; fo.base_path = d; fo.file_slots[0].path = f'd{i:03d}_'; bpy.ops.render.render(write_still=True); z = f'{d}/d{i:03d}_{sc.frame_current:04d}.exr'
        if mode != 'first': (np.clip(pix(p+'.png')[..., :3], 0, 1)*65535+.5).astype('<u2').tofile(p+'.rgb'); pix(z)[..., 0].astype('<f4').tofile(p+'.z'); os.remove(p+'.png')
        os.remove(z); print('KEY', s['name'], i+1, '/', nk, round(time.time()-t0, 1), 's', flush=True)
print('FILMDONE', flush=True)
