"""生成资产库 library/khergit_kit.blend。 blender -b -P build_kit.py"""
import bpy, sys, os, math, random, time
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT+'/scripts')
from kit import materials as MT
from kit.mesher import Mesher, V, unit
from kit.items_arch import ITEMS, item, R
from kit import items_props as IP, items_interior as II
t0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# ---- 动物 ----
def animal(npz, ratio):
    d = np.load(f'{ROOT}/assets/animals/{npz}.npz'); me = bpy.data.meshes.new('tmp'); me.from_pydata(d['v'].tolist(), [], d['f'].tolist()); a = me.color_attributes.new(name='wx', type='FLOAT_COLOR', domain='POINT'); q = np.zeros((len(d['v']), 4), np.float32); z = d['v'][:, 2]; dk = d['dark'];
    if dk.ndim == 2: q[:, :3] = dk
    else: q[:, 0] = np.clip(dk, 0, 1); q[:, 1] = np.clip((.95-z)/.25, 0, 1)*(np.abs(d['v'][:, 0]) < .5)
    q[:, 3] = 1; a.data.foreach_set('color', q.ravel())
    o = bpy.data.objects.new('tmp', me); sc.collection.objects.link(o); m = o.modifiers.new('s', 'SMOOTH'); m.iterations = 3; m.factor = .5; m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio; dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg).to_mesh(); n = len(e.vertices); v = np.zeros(n*3, np.float32); e.vertices.foreach_get('co', v); c = np.zeros(n*4, np.float32); e.color_attributes['wx'].data.foreach_get('color', c); f = np.array([tuple(p.vertices) for p in e.polygons if len(p.vertices) == 3]); o.evaluated_get(dg).to_mesh_clear(); bpy.data.objects.remove(o); return v.reshape(-1, 3), f, c.reshape(-1, 4)
AN = {}
def put_animal(m, npz, ratio, mat):
    if npz not in AN: AN[npz] = animal(npz, ratio)
    v, f, c = AN[npz]; m.raw(v, f, mat, c)
import json
RIG = json.load(open(f'{ROOT}/assets/animals/horse_rig.json'))
def horse_hair(m, pose, r):
    """鬃、尾、额发: 发束; 眼: 小球"""
    N = [V(q) for q in RIG['neck'][pose]]; H0, H1, H2, lat, ed = [V(q) for q in RIG['head'][pose]]; D = (1, 0, 0)
    for i in range(230):
        t = r.random(); c = N[0]*(1-t*2)+N[1]*t*2 if t < .5 else N[1]*(2-t*2)+N[2]*(t*2-1); d = unit((N[1]-N[0]) if t < .5 else (N[2]-N[1])); up = V(-d[2], 0, d[0]); up = up if up[2] > 0 or pose == 'graze' else -up; up = up*(1 if up[2] >= -.2 else -1); up = unit(up-d*(up@d)); rr = float(np.interp(t, [0, .5, 1], [.200, .134, .103])); sd = unit(np.cross(d, up)); L = r.uniform(.17, .30); th = rr*.75; p0 = c+up*(rr*.97)+sd*r.uniform(-.012, .012); P = [p0, p0+up*.02+sd*(th*.42)*(1)+d*r.uniform(-.01, .01)]
        a = p0+sd*(th*.93)-up*(L*.42)+V(r.gauss(0, .008), 0, 0); e = a+V(0, 0, -L*.62)+sd*r.uniform(-.004, .02); P += [a, (a+e)/2+sd*.012, e]; m.strand(P, .011, 'M_Horse', d, D)
    for i in range(150):                                              # 尾
        a = r.uniform(0, math.tau); q = r.random()**.5*.035; x, y = -.815+q*math.cos(a)*.6, q*math.sin(a); L = r.uniform(.62, .92); sp = r.uniform(.02, .075); P = [(x, y, 1.235), (x-.085, y*1.5, 1.14), (x-.13-sp*.3*math.cos(a), y+sp*math.sin(a), 1.235-L*.55), (x-.11-sp*.4*math.cos(a), y+sp*.8*math.sin(a), 1.235-L)]; m.strand(P, .010, 'M_Horse', (0, 1, 0) if i % 2 else (1, 0, 0), D)
    hv = unit(H2-H0)
    for i in range(26): p0 = H0+ed*.62+lat*r.uniform(-.03, .03); m.strand([p0, p0+hv*.05+ed*.12, p0+hv*r.uniform(.12, .19)+ed*.02], .008, 'M_Horse', lat, D)
    for s_ in (-1, 1):
        e = H0*.52+H1*.48+lat*s_*.077+unit(ed)*.028; b = len(m.f); m.ico(tuple(e), .019, 'M_Hair_Black', .02); n_ = H2+hv*.028+lat*s_*.030+unit(ed)*.010; m.ico(tuple(n_), .011, 'M_Hair_Black', .02)
def camel_hair(m, k, r):
    v, f, c = AN[k]; w = c[f, 0].mean(1); P = v[f]; ar = np.linalg.norm(np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]), axis=1); pr_ = ar*np.clip((w-.10)*3, 0, 1); pr_ /= pr_.sum(); rs = np.random.RandomState(5)
    for i in rs.choice(len(f), 1500, p=pr_):
        a, b, q = P[i]; u = rs.dirichlet((1, 1, 1)); p = a*u[0]+b*u[1]+q*u[2]; n_ = unit(np.cross(b-a, q-a)); L = rs.uniform(.06, .15); e = p+n_*L*.35+V(rs.normal(0, .02), rs.normal(0, .02), -L); m.strand([p, (p+e)/2+n_*L*.16, e], .008, 'M_Camel', None, (.95, 0, 0))
def bridle(m, pose): 
    if pose != 'stand': return
    for a, b, rr in (((.87, 1.77), (.90, 1.56), .088), ((1.10, 1.52), (1.05, 1.40), .073)):
        c = V((a[0]+b[0])/2, 0, (a[1]+b[1])/2); d = V(a[0]-b[0], 0, a[1]-b[1])/2*1.12; m.tube([c+d*math.cos(t)+V(0, rr*math.sin(t), 0) for t in np.linspace(0, math.tau, 15)], .010, 'M_Leather_Dark', 4)
    for s in (-1, 1): m.tube([(.96, s*.086, 1.63), (1.08, s*.076, 1.46)], .009, 'M_Leather_Dark', 4); m.tube([(1.08, s*.07, 1.42), (.75, s*.13, 1.28), (.34, s*.10, 1.44)], .008, 'M_Leather_Dark', 4)
for p in ('stand', 'graze', 'look', 'walk', 'drink'):
    @item('horse_'+p, 'Animals', 1)
    def _(m, r, v, p=p): put_animal(m, 'horse_'+p, .30, 'M_Horse'); horse_hair(m, p, r)
@item('horse_armor', 'Animals', 2)
def _(m, r, v):
    put_animal(m, 'horse_stand', .30, 'M_Horse'); horse_hair(m, 'stand', r); q = Mesher(2); IP.saddle(q, (0, 0, 0), 0, 1.02, col='M_Leather' if v else 'M_Leather_Dark'); m.merge(q, m.at((.02, 0, 1.305))); bridle(m, 'stand'); [m.tube([(.02+.0*t, .29*math.cos(t), 1.03+.36*math.sin(t)) for t in np.linspace(math.pi, math.tau, 12)], .012, 'M_Leather_Dark', 4)]
    m.tube([(-.25, .2, 1.28), (-.70, .19, 1.18), (-.86, .0, 1.12), (-.70, -.19, 1.18), (-.25, -.2, 1.28)], .012, 'M_Leather_Dark', 4)
    if v: IP.arrows(m, (-.28, -.33, .78), r, 12, tilt=14, rz=90); IP.bow(m, (.05, .40, 1.05), r, .75, 0)
@item('camel_stand', 'Animals', 2)
def _(m, r, v):
    put_animal(m, 'camel_stand', .4, 'M_Camel'); camel_hair(m, 'camel_stand', r)
    if v: m.sheet(lambda u, t: (-.25+.5*u, .47*math.sin((t-.5)*3.4)*1.02, 1.36+.44*math.cos((t-.5)*3.4)), 6, 14, 'M_Shyrdak', (1, 2), thick=.03); [m.blob((-.05, s*.55, 1.28), (.42, .18, .34), 'M_Sack' if s > 0 else 'M_Shyrdak', 12, 8, .05, sq=3) for s in (-1, 1)]; m.tube([(-.05, .62*math.cos(t), 1.35+.52*math.sin(t)) for t in np.linspace(-.2, math.pi+.2, 14)], .014, 'M_Rope', 4)
@item('camel_sit', 'Animals', 1)
def _(m, r, v): put_animal(m, 'camel_sit', .4, 'M_Camel'); camel_hair(m, 'camel_sit', r)
@item('sheep', 'Animals', 2)
def _(m, r, v):
    p = 'sheep_graze' if v else 'sheep_stand'
    if p not in AN: AN[p] = animal(p, .4)
    v_, f, c = AN[p]; d = c[f, 0].mean(1) > .45; m.raw(v_, f[~d], 'M_Wool_Sheep', c); m.raw(v_, f[d], 'M_Skin_Sheep', c)
for _n, _k in (('man_stand', ('man_stand', 'man_stand1', 'man_fold')), ('man_talk', ('man_talk', 'man_talk1')), ('man_walk', ('man_walk', 'man_walk1')), ('man_sit', ('man_sit',)), ('man_carry', ('man_carry',)), ('man_guard', ('man_guard',))):
    @item(_n, 'People', len(_k))
    def _(m, r, v, k=_k):
        q = Mesher(1); put_animal(q, k[v], .28, 'M_Person')
        z_ = -.70 if k[v] == 'man_sit' else 0.; hat = {'man_stand1': 2, 'man_talk1': 2, 'man_carry': 2, 'man_fold': 1, 'man_walk': 1, 'man_guard': 3}.get(k[v], 0); c0 = (.018, 0, z_)
        if hat == 0: f0 = len(q.f); q.lathe([(.098, 1.690), (.120, 1.708), (.124, 1.742), (.108, 1.764)], 18, 'M_Fur', c0, squash=.93, caps=False); q.fuzz(f0, 420, .028, 'M_Fur', .0028, .1); q.lathe([(.106, 1.758), (.088, 1.82), (.045, 1.885), (.012, 1.93), (.010, 1.945)], 16, 'M_FeltObj', c0, squash=.93); q.ico((.018, 0, z_+1.95), .014, 'M_Spice_Red', .02)
        if hat == 1: f0 = len(q.f); q.lathe([(.112, 1.655), (.128, 1.69), (.128, 1.745), (.105, 1.80), (.05, 1.835), (.005, 1.845)], 18, 'M_Fur', (.004, 0, z_), squash=.95, caps=False); [q.blob((-.005, s_*.105, z_+1.60), (.045, .022, .075), 'M_Fur', 9, 6) for s_ in (-1, 1)]; q.fuzz(f0, 700, .03, 'M_Fur', .0028, .15)
        if hat == 2: [q.tube([(.012+(.104-.012*j)*math.cos(a), (.098-.012*j)*math.sin(a), z_+1.712+.028*j+.012*math.sin(a*2+j)) for a in np.linspace(0, math.tau, 19)], .026-.002*j, 'M_Cloth', 7) for j in range(4)]; q.lathe([(.08, 1.80), (.05, 1.835), (.005, 1.842)], 12, 'M_Cloth', c0, caps=False)
        q.lathe([(.176, .996), (.181, 1.010), (.181, 1.052), (.176, 1.066)], 22, 'M_Leather_Dark', (0, 0, z_), squash=1.22, caps=False); q.box((.182, 0, z_+1.031), (.018, .055, .05), 'M_Bronze')
        q.tube([(.112, .035, z_+1.452), (.150, -.055, z_+1.375), (.150, -.150, z_+1.26), (.110, -.196, z_+1.12)], .0095, 'M_Fruit_Gold' if v % 2 else 'M_White', 5); q.lathe([(.082, 1.448), (.076, 1.492)], 14, 'M_Fur', (.004, 0, z_), squash=1.02, caps=False)
        if z_ == 0: q.beam((.03, -.205, .98), (.09, -.24, .70), .045, .02, 'M_Leather_Dark')
        if k[v] == 'man_carry': q.blob((.02, -.10, 1.66), (.22, .20, .15), 'M_Sack', 11, 7, .07)
        if k[v] == 'man_guard':
            IP.spear(q, (.30, -.28, .02), (.30, -.28, 2.25), r); IP.shield(q, (-.02, .33, 1.05), r, .30, rz=180); IP.arrows(q, (-.17, .06, .72), r, 10, .7, 90, 12); IP.helmet(q, (.01, 0, 1.70), r, 1.02)
            for z, w in ((1.36, .195), (1.27, .20), (1.18, .195), (1.09, .19)): q.lathe([(w+.012, z-.095), (w, z)], 18, 'M_Steel' if z != 1.18 else 'M_Leather_Dark', (0, 0, 0), smooth=False, squash=1.18, caps=False)
        m.merge(q, m.at((0, 0, 0), -90))                          # 面朝 -Y
# ---- 生成 ----
cats = {}
def coll(c):
    if c not in cats: cats[c] = bpy.data.collections.new('KIT_'+c); sc.collection.children.link(cats[c])
    return cats[c]
only = [a for a in sys.argv[sys.argv.index('--')+1:]] if '--' in sys.argv else None
stat = {}; err = 0
def register(o, cat): 
    o.data.name = o.name; coll(cat).objects.link(o); stat[cat] = stat.get(cat, 0)+1
for nm, (fn, cat, n) in ITEMS.items():
    for v in range(n):
        m = Mesher(hash((nm, v)) & 0xffff if False else sum(map(ord, nm))*31+v); r = random.Random(sum(map(ord, nm))*17+v)
        try: fn(m, r, v); register(bpy.data.objects.new(f'{nm}__{v}', m.mesh(nm, MT.get)), cat)
        except Exception as e: import traceback; err += 1; print('KITERR', nm, v, repr(e)); traceback.print_exc()
print('procedural', len(bpy.data.objects), 'err', err, round(time.time()-t0, 1), 's')
# ---- Poly Haven CC0 导入 ----
def imp(asset, pick, name, cat, sc_=1., tint=None, rot=0, center=True, disp=False):
    with bpy.data.libraries.load(f'{ROOT}/assets/{asset}/{asset}.blend') as (a, b): b.objects = [o for o in a.objects if pick(o)]
    obs = [o for o in b.objects if o and o.type == 'MESH']; bm_objs = []
    if not obs: print('IMPERR', asset); return
    from mathutils import Matrix
    for o in obs: sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    for o in obs:
        o.modifiers.clear(); mw = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(mw); o.matrix_world = Matrix(); o.select_set(True)
        if o.data.uv_layers: o.data.uv_layers.active.name = 'UVMap'
    bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.join() if len(obs) > 1 else None; o = bpy.context.view_layer.objects.active; o.select_set(False); me = o.data
    P = np.zeros(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3)
    if center: q = P[P[:, 2] < P[:, 2].min()+.12*np.ptp(P[:, 2])]; P -= np.array([q[:, 0].mean(), q[:, 1].mean(), P[:, 2].min()])
    P *= sc_; me.vertices.foreach_set('co', P.ravel()); me.update(); sc.collection.objects.unlink(o); o.name = name; register(o, cat)
    for ms in me.materials:
        if ms and ms.name.startswith('PH_'): continue
        if ms: ms.name = 'PH_'+ms.name; tune(ms, tint)
    return o
def tune(m, tint):
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type == 'OUTPUT_MATERIAL':
            for l in list(nd.inputs['Displacement'].links): nt.links.remove(l)
        if nd.type == 'BSDF_PRINCIPLED' and tint:
            l = nd.inputs['Base Color'].links
            if l: s = l[0].from_socket; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; nt.links.new(s, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); nt.links.new(mx.outputs[2], nd.inputs['Base Color'])
al = lambda n: True; ex = lambda *k: (lambda n: n in k)
imp('wine_barrel_01', al, 'barrel__0', 'Goods'); imp('wooden_crate_01', al, 'crate__0', 'Goods', 1.05); imp('wicker_basket_01', al, 'basket__0', 'Goods', 1.25); imp('wicker_basket_02', al, 'basket__1', 'Goods', 2.0); imp('wooden_bucket_01', al, 'bucket__0', 'Goods', 1.1); imp('treasure_chest', al, 'chest__0', 'Goods'); imp('wooden_stool_01', al, 'stool__0', 'Yard'); imp('stone_fire_pit', al, 'firepit__0', 'Yard'); imp('wooden_lantern_01', al, 'lantern__0', 'Yard')
imp('island_tree_01', ex('island_tree_01_LOD1'), 'tree_elm__0', 'Flora', 1.55, (.95, .98, .80)); imp('island_tree_02', ex('island_tree_02_LOD1'), 'tree_mulberry__0', 'Flora', 1.7, (.85, .98, .75))
imp('searsia_burchellii', ex('searsia_burchellii_small_LOD2'), 'shrub_b__0', 'Flora', .85, (1.1, 1.02, .75)); imp('wild_rooibos_bush', ex('wild_rooibos_bush_a_LOD1'), 'shrub_a__0', 'Flora', 1.8, (1.15, 1., .7)); imp('wild_rooibos_bush', ex('wild_rooibos_bush_c_LOD1'), 'shrub_a__1', 'Flora', 2., (1.15, 1., .7)); imp('searsia_lucida', ex('searsia_lucida_e_LOD2'), 'shrub_b__1', 'Flora', 1.2, (1.1, 1.05, .8))
imp('namaqualand_boulder_02', ex('namaqualand_boulder_02_LOD3'), 'boulder_a__0', 'Rocks', 1.4); imp('namaqualand_boulder_03', ex('namaqualand_boulder_03_LOD3'), 'boulder_b__0', 'Rocks', 1.2); imp('namaqualand_boulder_05', ex('namaqualand_boulder_05_LOD2'), 'boulder_c__0', 'Rocks', 1.8); imp('rock_moss_set_01', ex('rock_moss_set_01_rock03'), 'boulder_b__1', 'Rocks', 1., (1.2, 1.05, .85)); imp('rock_moss_set_01', ex('rock_moss_set_01_rock04'), 'boulder_a__1', 'Rocks', .9, (1.2, 1.05, .85))
for i, k in enumerate('abcde'): imp('namaqualand_stones_01', ex(f'namaqualand_stones_01_{k}_LOD3'), f'stone__{i}', 'Rocks', 1.2)
for i, k in enumerate('abcde'): imp('grass_medium_02', ex(f'grass_medium_02_{k}'), f'grass_dry__{i}', 'Flora', 1.15, (2.5, 1.75, .85))
for i, k in enumerate(['small_a', 'small_b', 'small_c']): imp('grass_medium_01', ex(f'grass_medium_01_{k}_LOD1'), f'grass_green__{i}', 'Flora', 1.2, (1.7, 1.25, .55))
with bpy.data.libraries.load(f'{ROOT}/assets/pine_tree_01/pine_tree_01.blend') as (a, b): PN = sorted(a.objects)
print('PINE', PN[:60]); big = [n for n in PN if n.endswith(('LOD2', 'LOD1')) and 'twig' not in n and 'branch' not in n]
print('PINEBIG', big)
if big: imp('pine_tree_01', ex(sorted(big, key=lambda n: ('LOD2' not in n, n))[0]), 'pine__0', 'Flora', 1.)
# ---- 展示排布 ----
for nm in list(MT.REG): MT.get(nm).use_fake_user = True
y = 0
for c in sorted(cats):
    x = 0; rowh = 0
    for o in cats[c].objects:
        bb = np.array(o.bound_box); w = np.ptp(bb[:, 0]); d = np.ptp(bb[:, 1])
        if x > 46: x = 0; y -= rowh+1; rowh = 0
        o.location = (x+w/2, y-d/2, 0); x += w+.8; rowh = max(rowh, d); o.color = (.72, .58, .42, 1); o['kit_category'] = c
    y -= rowh+3
bpy.ops.outliner.orphans_purge(do_recursive=True); os.makedirs(ROOT+'/library', exist_ok=True)
bpy.context.preferences.filepaths.use_relative_paths = True; P = ROOT+'/library/khergit_kit.blend'; bpy.ops.wm.save_as_mainfile(filepath=P, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
tot = sum(len(o.data.polygons) for o in bpy.data.objects); print('KIT', len(bpy.data.objects), 'objs', tot, 'faces', 'mats', len(bpy.data.materials), stat, round(time.time()-t0, 1), 's', round(os.path.getsize(P)/1e6, 1), 'MB'); print('BIG', sorted(((len(o.data.polygons), o.name) for o in bpy.data.objects), reverse=True)[:14])
