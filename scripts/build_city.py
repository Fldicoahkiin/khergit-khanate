"""由 plan/<city>.json 生成完整城市 .blend（构件与材质链接自 library/khergit_kit.blend）。
用法: blender -b -P build_city.py -- <city>"""
import bpy, sys, os, json, math, random, time, importlib
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT+'/scripts')
from mathutils import Matrix, Vector
from kit import materials as MT, landmarks as LM
from kit.mesher import Mesher
from kit.shell import Shell
from planner import terrain as T
city = sys.argv[sys.argv.index('--')+1]; t0 = time.time(); C = importlib.import_module('cities.'+city); J = json.load(open(f'{ROOT}/plan/{city}.json')); hz = np.load(f'{ROOT}/plan/{city}_height.npz')
C.CAMS = [(a, tuple(b), tuple(c), d) for a, b, c, d in J['cams']]; hf = T.HeightField(C.base); hf.H = hz['H'].astype(float); log = lambda *a: print('[%.0fs]' % (time.time()-t0), *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = J['name']; sc.unit_settings.system = 'METRIC'
OUTP = f'{ROOT}/{J["name"]}.blend'; TMP = f'{ROOT}/_build_{J["name"]}.blend'; bpy.ops.wm.save_as_mainfile(filepath=TMP)      # 先写临时文件, 成功后再替换
KIT = ROOT+'/library/khergit_kit.blend'
with bpy.data.libraries.load(KIT, link=True, relative=True) as (a, b): b.objects = a.objects; b.materials = a.materials
SRC = {}
for o in bpy.data.objects:
    if o.library: nm, _, v = o.name.partition('__'); SRC.setdefault(nm, []).append(o.data)
LMAT = {m.name: m for m in bpy.data.materials if m.library}
def getmat(n): return LMAT.get(n) or MT.get(n)
# ------------------------------------------------ 层级
root = bpy.data.collections.new(J['name'].upper()); sc.collection.children.link(root); COL = {}
def coll(path):
    if path in COL: return COL[path]
    par, _, nm = path.rpartition('/'); p = coll(par) if par else root; c = bpy.data.collections.new(nm if nm not in bpy.data.collections else nm+'·'+path.split('/')[0][:2]); p.children.link(c); COL[path] = c; return c
PAL = [(.40, .085, .06, 1), (.60, .50, .37, 1), (.105, .155, .25, 1), (.53, .31, .09, 1), (.27, .19, .36, 1), (.17, .27, .23, 1), (.68, .62, .52, 1), (.33, .14, .085, 1)]
COAT = [(.185, .080, .034, 1), (.36, .245, .13, 1), (.085, .045, .028, 1), (.34, .30, .25, 1), (.27, .105, .040, 1), (.40, .29, .165, 1), (.026, .022, .020, 1), (.40, .37, .325, 1)]
ROBE = [(.15, .055, .038, 1), (.055, .070, .105, 1), (.20, .145, .085, 1), (.105, .080, .115, 1), (.075, .085, .060, 1), (.30, .25, .18, 1), (.095, .065, .045, 1), (.20, .105, .045, 1), (.16, .13, .10, 1), (.26, .20, .13, 1), (.05, .045, .042, 1)]
DOORC = [(.10, .20, .21, 1), (.30, .085, .055, 1), (.16, .21, .12, 1), (.36, .22, .09, 1), (.10, .13, .20, 1), (.24, .15, .10, 1), (.20, .15, .27, 1)]
MUD = (.33, .245, .16, 1); RAM = (.47, .33, .20, 1); TINTED = {'chimney', 'roof_hatch', 'porch', 'well_pavilion', 'forge', 'merlon'}
cnt = {}; rg = random.Random(J['seed']); GL = {}
def ger_light(M, col, k=1.):
    """每顶毡帐: 火塘暖光 + 天窗漫射光(共用两份灯数据)"""
    for nm, w, c, rad, z in (('帐内火塘光', 40., (1., .50, .22), .16, .62), ('帐内天光', 100., (1., .90, .78), .42, 2.25)):
        if nm not in GL: l = GL[nm] = bpy.data.lights.new(nm, 'POINT'); l.energy = w; l.color = c; l.shadow_soft_size = rad
        add(nm, GL[nm], M@Matrix.Translation((0, 0, z*k)), col)
def add(name, data, M, col, color=(1, 1, 1, 1), parent=None):
    o = bpy.data.objects.new(name, data); coll(col).objects.link(o); o.color = color
    if parent: o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    o.matrix_world = M; return o
def mw(x, y, z, rz=0, s=1.): s = (s,)*3 if np.isscalar(s) else s; return Matrix.Translation((x, y, z))@Matrix.Rotation(math.radians(rz), 4, 'Z')@Matrix.Diagonal((*s, 1))
def inst(nm, M, col, c=0, rng=rg, parent=None, tint=None):
    if nm in ('banner', 'banner_flat', 'kilim', 'carpet_flat'): nm = f'{nm}_{c % (6 if nm[0] in "kc" else 3)}'
    nm, _, vi = nm.partition('__'); L = SRC.get(nm); L = [L[int(vi)]] if L and vi else L                     # 名称后加 __n 可指定变体
    if not L: cnt['MISSING:'+nm] = cnt.get('MISSING:'+nm, 0)+1; return
    d = rng.choice(L); q = tint if tint else MUD if nm in TINTED else c if isinstance(c, tuple) else ROBE[rng.randrange(len(ROBE))] if nm.startswith('man_') else COAT[c % 8] if nm.startswith('horse') else (1, .98, .94, 1) if nm == 'sheep' and c % 6 else (.35, .28, .22, 1) if nm == 'sheep' else DOORC[c % 7] if nm.startswith(('door', 'win_', 'ger')) else PAL[c % 8]
    if nm in T.GER_R: ger_light(M, col, .84 if nm == 'ger_small' else 1.)
    if nm == 'ger_cart': ger_light(M@Matrix.Translation((0, 0, 1.32)), col)
    return add(nm, d, M, col, q, parent)
# ------------------------------------------------ 地形
log('terrain'); 
def axis(R0, R1, d0): 
    a = list(np.arange(-R0, R0+.01, d0)); d = d0; x = R0
    while x < R1: d = min(d*1.06, 9 if x < 700 else 26); x += d; a = [-x]+a+[x]
    return np.array(a)
FINE = max([232.]+[max(abs(i[1]), abs(i[2]))+7 for i in J['items'] if i[0] in T.GER_R]); ax = axis(FINE, 1500, 1.25);      # 细网格覆盖到最远的毡帐
X, Y = np.meshgrid(ax, ax); H = hf.sample(X.ravel(), Y.ravel()).reshape(X.shape)
H = T.flatten_gers(J['items'], X, Y, H)
for o in J['opens']:
    if o['kind'] == 'hauz': 
        from planner.lots import Polygon; p = Polygon(o['poly']); c = p.centroid
        it = [i for i in J['items'] if i[0] == 'hauz' and abs(i[1]-c.x) < 3 and abs(i[2]-c.y) < 3][0]; a = math.radians(it[4]); lx = (X-it[1])*math.cos(a)+(Y-it[2])*math.sin(a); ly = -(X-it[1])*math.sin(a)+(Y-it[2])*math.cos(a); H[(abs(lx) < 6.6) & (abs(ly) < 5.1)] -= 1.8
n = len(ax); vs = np.c_[X.ravel(), Y.ravel(), H.ravel()].astype(np.float32); i = np.arange(n*n).reshape(n, n); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
def gridmesh(name, vs, q, mat, uv=None, smooth=True):
    me = bpy.data.meshes.new(name); me.vertices.add(len(vs)); me.vertices.foreach_set('co', vs.astype(np.float32).ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, 4, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(len(q), 4, np.int32)); me.polygons.foreach_set('use_smooth', np.full(len(q), smooth))
    u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', (vs[q.ravel(), :2] if uv is None else uv[q.ravel()]).astype(np.float32).ravel()); me.materials.append(mat) if not isinstance(mat, list) else [me.materials.append(m) for m in mat]; me.update(calc_edges=True); return me
from shapely.geometry import Polygon as SP, box as sbox
from shapely.ops import unary_union
from shapely import STRtree as STR_, contains_xy, prepare
from planner.interior import hole
ROOMS = [hole(i_, h_) for h_ in J['houses'] for i_ in h_['interiors']]; ROOMU = unary_union(ROOMS); prepare(ROOMU)
ROOMC = STR_([SP(i_['inner']) for h_ in J['houses'] for i_ in h_['interiors']]); ROOMZ = [(h_['z'], h_['z']+i_['zc']) for h_ in J['houses'] for i_ in h_['interiors']]
def in_room(x, y, z):
    from shapely.geometry import Point
    p = Point(x, y); return any(ROOMZ[k][0]-.3 < z < ROOMZ[k][1]+.2 and contains_xy(ROOMC.geometries[k], x, y) for k in ROOMC.query(p))
def cut_rooms(vs, q):
    """屋内地面由民居自己提供: 把地形网格在每间屋的范围内精确挖空, 坡地上也不会顶进屋里"""
    m = n-1; gone = {}; cut = {}
    for g in ROOMS:
        x0, y0, x1, y1 = g.bounds; prepare(g)
        for i in range(np.searchsorted(ax, y0)-1, np.searchsorted(ax, y1)):
            for j in range(np.searchsorted(ax, x0)-1, np.searchsorted(ax, x1)):
                c = sbox(ax[j], ax[i], ax[j+1], ax[i+1])
                if g.contains(c): gone[i*m+j] = 1
                elif g.intersects(c): cut.setdefault((i, j), []).append(g)
    V_ = vs.tolist(); key = {}; tri = []
    from mathutils.geometry import tessellate_polygon
    for (i, j), L in cut.items():
        gone[i*m+j] = 1; d = sbox(ax[j], ax[i], ax[j+1], ax[i+1]).difference(unary_union(L)); z = H[i:i+2, j:j+2]
        for p in getattr(d, 'geoms', [d]):
            if p.geom_type != 'Polygon' or p.area < 1e-4: continue
            ids = []; co = list(p.exterior.coords)[:-1]
            for x, y in co:
                k = (round(x, 4), round(y, 4))
                if k not in key: a_, b_ = (y-ax[i])/(ax[i+1]-ax[i]), (x-ax[j])/(ax[j+1]-ax[j]); key[k] = (i+round(a_))*n+j+round(b_) if min(a_, 1-a_) < 1e-4 and min(b_, 1-b_) < 1e-4 else len(V_); (V_.append([x, y, float((z[0, 0]*(1-b_)+z[0, 1]*b_)*(1-a_)+(z[1, 0]*(1-b_)+z[1, 1]*b_)*a_)]) if key[k] == len(V_) else None)
                ids.append(key[k])
            for a_, b_, c_ in tessellate_polygon([[Vector((*c__, 0)) for c__ in co]]):
                p_ = [co[a_], co[b_], co[c_]]; up_ = (p_[1][0]-p_[0][0])*(p_[2][1]-p_[0][1])-(p_[1][1]-p_[0][1])*(p_[2][0]-p_[0][0]); tri.append([ids[a_], ids[b_], ids[c_]] if up_ > 0 else [ids[a_], ids[c_], ids[b_]])
    keep_ = np.ones(len(q), bool); keep_[list(gone)] = False; return np.array(V_, np.float32), q[keep_], np.array(tri, np.int64).reshape(-1, 3)
def mixmesh(name, vs, q, tr, mat):
    me = bpy.data.meshes.new(name); me.vertices.add(len(vs)); me.vertices.foreach_set('co', vs.ravel()); lv = np.r_[q.ravel(), tr.ravel()].astype(np.int32); me.loops.add(len(lv)); me.loops.foreach_set('vertex_index', lv); lt_ = np.r_[np.full(len(q), 4), np.full(len(tr), 3)].astype(np.int32); me.polygons.add(len(lt_)); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(lt_)[:-1]].astype(np.int32)); me.polygons.foreach_set('loop_total', lt_); me.polygons.foreach_set('use_smooth', np.ones(len(lt_), bool))
    u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', vs[lv, :2].astype(np.float32).ravel()); me.materials.append(mat); me.update(calc_edges=True); me.validate(); return me
vs, q, tr_ = cut_rooms(vs, q); log('rooms cut', len(ROOMS), len(tr_))
add('地形_近景', mixmesh('terrain', vs, q, tr_, MT.terrain('M_Terrain_'+city, city, .6, getattr(C, 'ARID', 0.), getattr(C, 'SALT', False))), Matrix(), '01_地形与环境')
# 远山
th = np.linspace(0, math.tau, 1601)[:-1]; rr = np.r_[np.linspace(1350, 2600, 34), np.linspace(2660, 8200, 120)]; TH, RR = np.meshgrid(th, rr); MX, MY = RR*np.cos(TH), RR*np.sin(TH); mdir = getattr(C, 'MOUNTAIN', (-.6, -.8, .75)); lean = .5+.5*(np.cos(TH)*mdir[0]+np.sin(TH)*mdir[1]); amp = 80+1250*lean**2.2*mdir[2]
MZ = (T.ridged(MX/2300+.35*T.fbm(MX/1400, MY/1400, 3, 3), MY/2300+.35*T.fbm(MX/1400, MY/1400, 4, 3), 41, 5)*.72+T.fbm(MX/2600, MY/2600, 17, 6)*.22+.16+T.ridged(MX/620, MY/620, 77, 6)*.12)*amp*T.smooth(1500, 4600, RR)*1.15+T.fbm(MX/500, MY/500, 8, 5)*34*T.smooth(1350, 2200, RR); k = T.smooth(1350, 1500, RR); MZ = MZ+(hf.sample(MX.ravel(), MY.ravel()).reshape(MX.shape)-2)*(1-k)+4*k-2
m_, n_ = MX.shape; i = np.arange(m_*n_).reshape(m_, n_); q2 = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)[:, ::-1]; add('远山', gridmesh('mountains', np.c_[MX.ravel(), MY.ravel(), MZ.ravel()], q2, getmat('M_Mountain')), Matrix(), '01_地形与环境')
# 河
rv = np.array(C.RIVER, float); from planner.plan import catmull
P, _ = catmull(C.RIVER, 6, False); tn = np.gradient(P, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]; nr = np.c_[-tn[:, 1], tn[:, 0]]; rows = [np.c_[P+nr*w, np.full(len(P), C.RIVER_Z+.9)] for w in np.linspace(-26, 26, 7)]; vs2 = np.concatenate(rows); L = len(P); i = np.arange(7*L).reshape(7, L); q3 = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4); me = gridmesh('river', vs2, q3, getmat('M_Water')); 
if me.polygons[0].normal.z < 0: me.flip_normals()
add('河面', me, Matrix(), '01_地形与环境')
# ------------------------------------------------ 城墙
def wallmesh(name, W, Ztop, zbase_in, zbase_out, k, H0, closed, gaps, col):
    """W: N×2 路径(逆时针), k: 截面缩放; gaps: [(s,half)]"""
    N = len(W); seg = np.hypot(*np.diff(W, axis=0).T); s = np.r_[0, np.cumsum(seg)]; S = s[-1]; keep = np.ones(N, bool)
    for gs, hw in gaps: d = abs(s-gs); keep &= np.minimum(d, S-d if closed else d) > hw
    t = np.gradient(W, axis=0); 
    if closed: t[0] = t[-1] = W[1]-W[-2]
    t /= np.linalg.norm(t, axis=1)[:, None]; o = np.c_[t[:, 1], -t[:, 0]]; runs = []; cur = []
    for i in range(N): 
        if keep[i]: cur.append(i)
        elif cur: runs.append(cur); cur = []
    if cur: 
        if closed and runs and keep[0] and runs[0][0] == 0: runs[0] = cur[:-1]+runs[0]
        else: runs.append(cur)
    vv = []; ff = []; uu = []; wx = []; mi = []; b0 = 0; rngn = 0
    for run in runs:
        R = np.array(run); sr = s[R].copy(); sr[np.r_[False, np.diff(sr) < 0].cumsum() > 0] += S; zt = Ztop[R]; zi = zbase_in[R]-1.2; zo = zbase_out[R]-1.2; prof = []
        nh = 11
        for j in range(nh+1): f = j/nh; prof.append((2.75-1.0*f**.85, zo+(zt+.62-zo)*f, 0 if f*1. else 0, 'o'))
        prof += [(1.12, zt+.62, 1, 'p'), (1.06, zt, 1, 'p'), (-.2, zt, 2, 'w'), (-1.45, zt, 2, 'w'), (-1.62, zt-.12, 1, 'i')]
        for j in range(1, 9): f = j/8; prof.append((-1.62-.75*f, zt-.12+(zi-zt+.12)*f, 0, 'i'))
        M = len(prof); A = np.zeros((len(R), M, 3)); at = np.zeros((len(R), M, 4)); at[..., 3] = 1
        for j, (off, z, _, tg) in enumerate(prof):
            x = W[R, 0]+o[R, 0]*off*k; y = W[R, 1]+o[R, 1]*off*k; e = (T.fbm(sr*.35+j*0, z*.10+3, 5, 4)*.34+T.fbm(sr*1.4, z*.5, 9, 3)*.13)*(1 if tg in 'oi' else .25)*min(1, k); sg = 1 if tg != 'i' else -1; A[:, j, 0] = x+o[R, 0]*e*sg; A[:, j, 1] = y+o[R, 1]*e*sg; A[:, j, 2] = z+(T.fbm(sr*.6, sr*0+j, 3, 3)*.10 if tg in 'pw' else 0)
            gz = hf.sample(x, y); at[:, j, 0] = np.clip(1-(z-gz)/1.9, 0, 1); at[:, j, 1] = np.clip(1-(zt+.6-z)/3.2, 0, 1) if tg in 'oip' else .1; at[:, j, 2] = .8 if tg == 'p' else .0
        i = np.arange(len(R)*M).reshape(len(R), M)+b0; f = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1); pz = np.cumsum(np.r_[0, np.linalg.norm(np.diff(A.mean(0), axis=0), axis=1)]); U = np.zeros((len(R), M, 2)); U[..., 0] = sr[:, None]
        for j in range(M): U[:, j, 1] = A[:, j, 2] if prof[j][3] in 'oi' else pz[j]
        zc = A[:-1, :-1, 2]; mm = np.zeros(f.shape[:2], int); go = hf.sample(A[:-1, 0, 0], A[:-1, 0, 1]); mm[:, :nh] = (A[:-1, 1:nh+1, 2] < go[:, None]+1.45)*1; mm[:, nh+2:nh+5] = 2
        vv.append(A.reshape(-1, 3)); ff.append(f.reshape(-1, 4)); uu.append(U.reshape(-1, 2)); wx.append(at.reshape(-1, 4)); mi.append(mm.ravel()); b0 += len(R)*M
    vv = np.concatenate(vv); ff = np.concatenate(ff); me = gridmesh(name, vv, ff, [getmat('M_Rammed'), getmat('M_Stone_Base'), getmat('M_RoofMud')], np.concatenate(uu)); me.polygons.foreach_set('material_index', np.concatenate(mi).astype(np.int32)); a = me.color_attributes.new(name='wx', type='FLOAT_COLOR', domain='POINT'); a.data.foreach_set('color', np.concatenate(wx).astype(np.float32).ravel()); me.set_sharp_from_angle(angle=math.radians(46)); ob = add(name, me, Matrix(), col, RAM)
    return s, S, o, t, keep
log('walls'); from scipy_free import gauss1d
W = np.array(J['wall']); Wp = W[:, :2]; t_ = np.gradient(Wp, axis=0); t_ /= np.linalg.norm(t_, axis=1)[:, None]; o_ = np.c_[t_[:, 1], -t_[:, 0]]; zi = hf.sample(*(Wp-o_*2.6).T); zo = hf.sample(*(Wp+o_*3.0).T); HW = getattr(C, 'WALL_H', 8.2); Zt = gauss1d(np.maximum(zi, zo-1), 14, True)+HW
gaps = [(g['s'], 7.0 if g['kind'] == 'main' else 5.0) for g in J['gates']]; s, S, o, t, keep = wallmesh('城墙', Wp, Zt, zi, zo, 1.0, HW, True, gaps, '02_城防/城墙')
def tw_near(si, m): return any(min(abs(si-q['s']), S-abs(si-q['s'])) < (3.6 if q['kind'] == 'bastion' else 4.0)+m for q in J['towers'])
def merl(Wp, s, S, o, t, keep, Zt, k, col, skip, step=1.62):
    for si in np.arange(.4, S-.4, step):
        i = int(np.searchsorted(s, si)); 
        if not keep[min(i, len(keep)-1)] or skip(si): continue
        i = min(i, len(Wp)-1); p = Wp[i]+t[i]*(si-s[i])+o[i]*1.42*k; inst('merlon', mw(p[0], p[1], Zt[i]+.52, math.degrees(math.atan2(t[i][1], t[i][0])), rg.uniform(.95, 1.06)), col)
merl(Wp, s, S, o, t, keep, Zt, 1., '02_城防/垛口', lambda si: tw_near(si, .4))
class B_:
    """专用建筑构造上下文"""
    theme = getattr(C, 'KEEP_THEME', 'royal')
    def __init__(s, x, y, z, face, col, seed, tint=None): s.M = mw(x, y, z, face+90); s.col = col; s.seed = seed; s.r = random.Random(seed); s.tint = tint or tuple(np.array(MUD[:3])*s.r.uniform(.9, 1.12))+(1,); s.rammed = RAM; s.o = None
    def shell(s, sh, name, tint=None):
        o = add(name, sh.finish(name, getmat, hf, s.M), s.M, s.col, tint or s.tint)
        s.o = s.o or o
        for f, (x, y, z), rz, op in sh.comps: 
            wx, wy = sh.warp(x, y, z); inst(f, s.M@mw(wx, wy, z, rz, (op['w']/2.5, 1, 1) if f == 'shop' else (op['w']/{'win_lat': 1., 'win_arch': .9, 'door_b': 1.05, 'door_a': 1.}.get(f, op['w']), 1, 1)), s.col, s.r.randrange(7), s.r)
        return o
    def mesh(s, m, name, color=None, tint=False): return add(name, m.mesh(name, getmat), s.M, s.col, color or s.tint)
    def inst(s, nm, p, rz=0, sc=1., color=0, tint=False): return inst(nm, s.M@mw(*p, rz, sc), s.col, color if isinstance(color, tuple) or color else s.r.randrange(8), s.r, tint=(RAM if nm == 'merlon' else s.tint) if tint else None)
    def light(s, p, w, col=(1., .55, .25), rad=.25): l = bpy.data.lights.new('火光', 'POINT'); l.energy = w; l.color = col; l.shadow_soft_size = rad; add('火光', l, s.M@mw(*p), s.col)
    def scatter(s, L, x0, y0, x1, y1, z, avoid=()):
        from planner.dress import Occ, orect, FOOT; oc = Occ(); [oc.add(orect((a+c)/2, (b+d)/2, 0, c-a, d-b)) for a, b, c, d in avoid]
        for nm, n in L:
            for _ in range(n):
                for _ in range(14):
                    f = FOOT.get(nm) or FOOT.get(nm.split('_')[0]) or (1, 1); x, y, a = s.r.uniform(x0, x1), s.r.uniform(y0, y1), s.r.uniform(0, 360); g = orect(x, y, a, *f, .1)
                    if not oc.hit(g): oc.add(g); s.inst(nm, (x, y, z), a); break
for i_, g in enumerate(J['gates']): B = B_(g['x'], g['y'], g['z'], g['face'], '02_城防/城门_'+g['name'], 100+i_); LM.gatehouse(B, dict(kind=g['kind']))
for i_, q in enumerate(J['towers']):
    i = q['i']; z0 = min(zi[i], zo[i]); ztop = Zt[i]-z0; B = B_(q['x'], q['y'], z0, q['face'], '02_城防/塔楼', 300+i_, RAM)
    if q['kind'] == 'bastion':
        sh = Shell(batter=.06, amp=.09, seed=i_, bevel=.13, mat='M_Rammed', cell=1.15); sh.R = 4.6; ring = [(-3.3, .1), (-3.3, -1.0)]+[(3.3*math.cos(a), -1.0-3.6*math.sin(-a)) for a in np.linspace(-math.pi*.94, -math.pi*.06, 9)]+[(3.3, -1.0), (3.3, .1)]; ring = [(x, y if y > -1.01 else y) for x, y in ring]; n = len(ring); h = ztop+.35; sh.prism(ring, -1.6, h, [dict(open=[LM.op(LM.np.hypot(ring[(k+1) % n][0]-ring[k][0], ring[(k+1) % n][1]-ring[k][1])/2, .34, h-2.6, .8, None, depth=.35, back=True)] if k in (4, 7) else []) if k != n-1 else dict(par=False) for k in range(n)], ph=.55, t=.45, plinth=1.3); B.shell(sh, '马面', RAM); LM.merlons(B, LM.shr(ring, .06, h, 0, 4.6), h+.45, 1.45, .92, skip=(0, n-1, n-2))
    else:
        hT = ztop+4.6; w = 7.4; sh = Shell(batter=.05, amp=.08, seed=i_, bevel=.12, mat='M_Rammed', cell=1.1); sh.R = 5.; ring = LM.rect(-w/2, -w/2-1.3, w/2, w/2-1.3); wn = lambda: [LM.op(w/2, .5, z, .95, 'win_small') for z in (ztop+1.4, ztop-2.6)]
        sh.prism(ring, -1.6, hT, [dict(open=wn()), dict(open=[LM.op(w/2+1.3, 1.25, ztop+.05, 2.2, None, True, w, rise=.5, rmat='M_Rammed')]), dict(open=wn()[:1]+[LM.op(1.6, 1., 0, 2.05, 'door_a')]), dict(open=[LM.op(w/2-1.3, 1.25, ztop+.05, 2.2, None, True, 0, rise=.5)])], ph=.55, t=.5, plinth=1.3); B.shell(sh, '角楼', RAM); top = LM.shr(ring, .05, hT, 0, 5.); LM.merlons(B, top, hT+.45, 1.35, .9); m = Mesher(i_); LM.timber_top(m, w-1.7, w-1.7, hT, B.r, 3.0, 0, -1.3)
        [m.cyl((x, -w/2-1.0, hT-.5), (x, -w/2-1.9, hT-.55), .08, .07, 8, 'M_Log') for x in np.arange(-w/2+.8, w/2-.4, 1.05)]; B.mesh(m, '角楼木架'); B.inst('rack_spear', (-1.2, .8, hT), 0); B.inst('brazier', (1.6, -2.6, hT), 0); B.inst('banner_flat_%d' % (i_ % 3), (0, -w/2-1.02, hT-.9), 0, 1.5)
# 马道(登城踏步)
m = Mesher(9)
for g in J['gates']:
    for sd in (1, -1):
        s0 = g['s']+sd*(10.5 if g['kind'] == 'main' else 8.2); s1 = s0+sd*13.; a, b = (int(np.searchsorted(s, q % S)) % (len(Wp)-1) for q in (s0, s1)); pa = Wp[a]-o[a]*3.45; pb = Wp[b]-o[b]*2.75; za = hf.z(*pa); LM.stairs(m, pa[0], pa[1], pb[0], pb[1], za, Zt[b]-.05, 2.3, 'M_Rammed'); dv = pb-pa; dv /= np.linalg.norm(dv); w_ = -o[b]; c_ = Wp[b]+dv*1.25; q_ = c_+w_*3.8; e = c_+w_*.4; m.beam((*q_, Zt[b]-.12), (*e, Zt[b]-.08), 2.6, .16, 'M_Rammed'); [m.beam((*(c_+w_*3.6+dv*k), hf.z(*(c_+w_*3.6))-.5), (*(c_+w_*3.6+dv*k), Zt[b]-.15), .3, .3, 'M_Wood_Beam', up=(0, 1, 0)) for k in (-1.0, 1.0)]
add('登城马道', m.mesh('ramps', getmat), Matrix(), '02_城防/城墙', RAM)
# ------------------------------------------------ 内城
if J['citadel']:
    log('citadel'); cp = J['citadel']; P = np.array(cp['poly']+cp['poly'][:1]); area = sum(P[i][0]*P[i+1][1]-P[i+1][0]*P[i][1] for i in range(len(P)-1)); P = P if area > 0 else P[::-1]; sg = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.linspace(0, sg[-1], int(sg[-1]/1.2)+1); CW = np.c_[np.interp(u, sg, P[:, 0]), np.interp(u, sg, P[:, 1])]; CW[:-1] = np.c_[gauss1d(CW[:-1, 0], 1.6, True), gauss1d(CW[:-1, 1], 1.6, True)]; CW[-1] = CW[0]
    ct = np.gradient(CW, axis=0); ct /= np.linalg.norm(ct, axis=1)[:, None]; co_ = np.c_[ct[:, 1], -ct[:, 0]]; ci = hf.sample(*(CW-co_*1.9).T); cx = hf.sample(*(CW+co_*2.2).T); gi = int(np.argmin(np.hypot(*(CW-np.array(cp['gate_at'])).T))); CZ = np.full(len(CW), cp['z']+4.6); gz = hf.z(*CW[gi]); face = cp['face']; sG = float(np.hypot(*np.diff(CW, axis=0).T)[:gi].sum()); cs, CS, co2, ct2, ck = wallmesh('内城墙', CW, CZ, np.minimum(ci, cp['z']), cx, .74, 4.6, True, [(sG, 4.4)], '03_内城_汗宫/宫墙')      # 断口按平滑后的墙线弧长定位, 墙端埋进门塔
    corners = [sg[i] for i in range(len(sg)-1)]
    cskip = lambda si: any(min(abs(si-c), CS-abs(si-c)) < 3.4 for c in corners)
    d_ = np.abs(cs-u[gi]); had = set(bpy.data.objects); merl(CW, cs, CS, co2, ct2, np.minimum(d_, CS-d_) > 5., CZ, .74, '03_内城_汗宫/宫墙', cskip, 1.5); [bpy.data.objects.remove(o__) for o__ in set(bpy.data.objects)-had]; st_ = rg.getstate()   # 先按旧断口空走一遍, 保持后续随机序列不变
    merl(CW, cs, CS, co2, ct2, ck, CZ, .74, '03_内城_汗宫/宫墙', lambda si: cskip(si) or min(abs(si-sG), CS-abs(si-sG)) < 6.4, 1.5); rg.setstate(st_); B = B_(CW[gi][0], CW[gi][1], gz, face, '03_内城_汗宫/宫门', 77); LM.gatehouse(B, dict(kind='minor'))
    for i_, c in enumerate(corners):
        if min(abs(c-u[gi]), CS-abs(c-u[gi])) < 9: continue
        i = min(int(np.searchsorted(cs, c)), len(CW)-1); z0 = min(ci[i], cx[i]); B = B_(CW[i][0], CW[i][1], z0, math.degrees(math.atan2(co_[i][1], co_[i][0])), '03_内城_汗宫/宫墙', 500+i_, RAM); sh = Shell(batter=.055, amp=.07, seed=i_+40, bevel=.11, mat='M_Rammed', cell=1.1); sh.R = 3.4; ring = [(2.9*math.cos(a), -.5+2.9*math.sin(a)) for a in np.linspace(0, math.tau, 12, endpoint=False)]; h = cp['z']+6.6-z0; sh.prism(ring, -1.6, h, None, ph=.5, t=.42, plinth=1.2); B.shell(sh, '宫墙角楼', RAM); LM.merlons(B, LM.shr(ring, .055, h, 0, 3.4, (0, -.5)), h+.4, 1.3, .8); m = Mesher(i_); LM.timber_top(m, 3.4, 3.4, h, B.r, 2.5, 0, -.5) if i_ % 2 else None; B.mesh(m, '角楼木架') if i_ % 2 else None; B.inst('tug', (0, -.5, h), 0, 1.3) if not i_ % 2 else None
# ------------------------------------------------ 民居
log('houses'); DIST = dict(common='居民区', rich='富商居所', noble='贵族区', shop='临街商铺', work='工匠区', soldier='军户区'); TW = dict(win_lat=1., win_arch=.9)
for hs in J['houses']:
    r = random.Random(hs['id']*7+1); pts = np.array([p for q in hs['rooms'] for p in q['ring']]); c = (pts.min(0)+pts.max(0))/2; z0 = hs['z']; col = '04_街区/'+DIST[hs['kind']]; sh = Shell(batter=r.uniform(.012, .035), amp=dict(rich=.035, noble=.03).get(hs['kind'], .055), seed=hs['id'], bevel=r.uniform(.05, .085), cell=1.05); sh.R = max(4, np.ptp(pts, axis=0).max()/2); tm = Mesher(hs['id']); zb = hs['zmin']-z0; pl = r.choice([.4, .5, .6, .7]) if r.random() < .42 else None; tint = tuple(hs['tint'][:3])+(1,); at = []; ph0 = r.uniform(.32, .6)
    INR = {i_['ri']: i_ for i_ in hs['interiors']}; SEE = dict(win_small='win_small_see', win_lat='win_lat_see', win_arch='win_arch_open')
    for ri_, q in enumerate(hs['rooms']):
        ring = [(x-c[0], y-c[1]) for x, y in q['ring']]; E = []; n = len(ring); IR = INR.get(ri_); thru = [[] for _ in ring]
        def opening(ei, o_):
            """有室内的房间: 门打开, 窗透光, 洞口贯穿整面墙"""
            g_ = next((g for g in hs['yard_gates'] if g[0] == ri_ and g[1] == ei and abs(g[7]-o_['u']) < .01), None)
            if g_: return dict(o_, depth=g_[6], fill=o_['fill']+'_open', proud=g_[6]-.17)
            if not IR: return dict(o_)
            t = IR['t']; dr = o_['fill'].startswith('door') and o_['z'] == 0
            if IR['box']: hit = dr and IR['box'][0] == ei and abs(IR['box'][1]-o_['u']) < .01
            else: hit = dr or (o_['fill'] in SEE and o_['z']+o_['h'] <= IR['zc']-.08)
            if hit: thru[ei].append(o_); return dict(o_, depth=t, fill=o_['fill']+'_open' if dr else SEE[o_['fill']], proud=t-.17)
            if o_['fill'] == 'shop' and not IR['box']: thru[ei].append(o_); return dict(o_, fill='shop_open')
            return dict(o_)
        for ei, e in enumerate(q['edges']):
            k = e['kind']; w = k != 'hidden'; E.append(dict(wall=w, par=w, z0=zb if k != 'roof' else e['zl']-.2, open=[opening(ei, o_) for o_ in e['open']]+[dict(u=g[3], w=g[4], z=0, h=g[5], depth=0, fill=None) for g in hs['yard_gates'] if g[0] == ri_ and g[2] == ei]))
            a, b = np.array(ring[ei]), np.array(ring[(ei+1) % n]); [at.append((x, a, b, q)) for x in e['att']]
        sh.prism(ring, zb, q['h'], E, ph=0 if q['tag'] == 'wall' else ph0+r.uniform(-.08, .1), t=.27, plinth=pl, roof='M_Adobe' if q['tag'] == 'wall' else True)
        if IR:
            sf = IR['sufa'] and dict(IR['sufa'], poly=[(x-c[0], y-c[1]) for x, y in IR['sufa']['poly']]); inr = [(x-c[0], y-c[1]) for x, y in IR['inner']]
            sh.room(ring, IR['t'], IR['zc'], thru if not IR['box'] else thru[IR['box'][0]], IR['floor'], niches=IR['niches'], sufa=sf, box=dict(inner=inr, u=IR['box'][2]) if IR['box'] else None, passes=IR['pass'])
            for ax_, ay_, bx_, by_ in IR['beams']: tm.cyl((ax_-c[0], ay_-c[1], IR['zc']-.06), (bx_-c[0], by_-c[1], IR['zc']-.06), .075, .068, 7, 'M_Log')
    for x, a, b, q in at:
        L = np.linalg.norm(b-a); d = (b-a)/L; nr = np.array([d[1], -d[0]])
        if x['t'] == 'viga':
            z = x['z']; rad = r.uniform(.055, .078)
            for u in np.arange(.45+r.uniform(0, .3), L-.4, x['step']):
                if r.random() < .06: continue
                p = np.array(sh.warp(*(a+d*u), z)); tm.cyl((*(p-nr*.12), z), (*(p+nr*r.uniform(.28, .62)), z+r.uniform(-.04, .01)), rad*r.uniform(.85, 1.1), rad*.85, 7, 'M_Log')
        elif x['t'] == 'spout': p = np.array(sh.warp(*(a+d*x['u']), x['z'])); [tm.beam((*(p-nr*.1+d*k*.07), x['z']+.05), (*(p+nr*.72+d*k*.07), x['z']-.02), .03, .12, 'M_Wood_Grey') for k in (-1, 1)]; tm.beam((*(p-nr*.1), x['z']), (*(p+nr*.72), x['z']-.07), .15, .03, 'M_Wood_Grey')
    ob = add(f"民居_{hs['kind']}_{hs['id']:03d}", sh.finish('house', getmat, hf, mw(c[0], c[1], z0)), mw(c[0], c[1], z0), col, tint); bpy.context.view_layer.update() if False else None; dc = r.randrange(7); cc = r.randrange(8); PM = mw(c[0], c[1], z0)
    def kid(nm, x, y, z, rz, s_=1., c_=0, tn=None): 
        o2 = inst(nm, PM@mw(x, y, z, rz, s_), col, c_, r, tint=tn)
        if o2: o2.parent = ob; o2.matrix_parent_inverse = PM.inverted()
    if tm.f: o2 = add('木构', tm.mesh('timber', getmat), PM, col); o2.parent = ob; o2.matrix_parent_inverse = PM.inverted()
    for f, (x, y, z), rz, o_ in sh.comps: wx, wy = sh.warp(x, y, z); kid(f, wx, wy, z, rz, (o_['w']/2.5, 1, 1) if f.startswith('shop') else 1., dc)
    for x, a, b, q in at:
        if x['t'] in ('viga', 'spout'): continue
        L = np.linalg.norm(b-a); d = (b-a)/L; rz = math.degrees(math.atan2(d[1], d[0])); px, py = sh.warp(*(a+d*x['u']), x['z']);
        nr_ = np.array([d[1], -d[0]]); q_ = [(px+c[0]+nr_[0]*k_+d[0]*u_, py+c[1]+nr_[1]*k_+d[1]*u_) for k_ in (.6, 1.2, 1.7) for u_ in (-.9, 0, .9)] if x['t'] != 'kilim' else [(px+c[0]+nr_[0]*.15, py+c[1]+nr_[1]*.15)]
        if x['t'] in ('awn_cloth', 'awn_plank', 'balcony', 'porch', 'kilim') and any(in_room(*k_, z0+x['z']-.6) for k_ in q_): cnt['伸进屋的棚廊已去掉'] = cnt.get('伸进屋的棚廊已去掉', 0)+1; continue
        s_ = dict(awn_plank=1.8, awn_cloth=2.5, balcony=3., porch=4.).get(x['t']); s_ = (x['w']/s_, 1, 1) if s_ else 1.; kid(x['t'] if x['t'] != 'kilim' else f"kilim_{x['c']}", px, py, x['z'], rz, s_, x.get('c', cc), tint if x['t'] == 'porch' else None)
    for IR in hs['interiors']:                                             # 室内陈设与油灯
        for nm, x, y, z, rot, s_, ci__ in IR['items']: kid(nm, x-c[0], y-c[1], z, rot, tuple(s_) if isinstance(s_, list) else s_, ci__)
        if '民居灯' not in GL: l = GL['民居灯'] = bpy.data.lights.new('民居灯', 'POINT'); l.energy = 125.; l.color = (1., .62, .32); l.shadow_soft_size = .10
        for x, y in IR['lamps']: kid('lantern_hang', x-c[0], y-c[1], IR['zc']-.02, 0, .75); add('民居灯', GL['民居灯'], mw(x, y, z0+IR['zc']-.88), col)
# ------------------------------------------------ 专用建筑
log('landmarks'); GRP = dict(keep='03_内城_汗宫', audience='03_内城_汗宫', royal_ger='03_内城_汗宫', treasury='03_内城_汗宫', guardhouse='03_内城_汗宫', caravanserai='05_地标/商贸', arcade='05_地标/商贸', stable='05_地标/马政', barracks='05_地标/军事', armory='05_地标/军事', granary='05_地标/军事', drumtower='05_地标/军事', smithy='05_地标/作坊', kilns='05_地标/作坊', tannery='05_地标/作坊', mansion='05_地标/府邸')
for i_, sp in enumerate(J['specials']):
    B = B_(*sp['at'], sp['z'], sp['face'], GRP[sp['type']]+'/'+sp['name']+('' if sum(q['name'] == sp['name'] for q in J['specials']) == 1 else f'_{i_}'), 700+i_, (.43, .325, .215, 1) if sp['type'] in ('keep', 'audience', 'mansion', 'treasury') else None); LM.TABLE[sp['type']](B, sp)
for b in J['bridges']: B = B_(*b['at'], C.RIVER_Z+4.4, b['dir']+90, '01_地形与环境', 1); LM.bridge(B, b)
# ------------------------------------------------ 陈设
log('dressing'); ZN = lambda n: '人物' if n.startswith('man_') else '马匹牲畜' if n.startswith(('horse', 'camel', 'sheep')) else '树木' if n.startswith(('tree', 'poplar', 'pine')) else '灌木岩石' if n.startswith(('shrub', 'boulder')) else '毡帐' if n.startswith(('ger', 'tent')) else '集市' if n.startswith(('stall', 'goods')) else '旗纛' if n.startswith(('banner', 'tug')) else '军械' if n.startswith(('rack_s', 'rack_b', 'armor', 'drum', 'target', 'dummy', 'chevaux', 'brazier', 'shield')) else '屋顶' if n.startswith(('roof', 'chimney')) else '杂物'
from shapely_free import inside
UPRIGHT = ('man', 'banner', 'tug', 'tree', 'poplar', 'pine', 'ger', 'tent', 'stall', 'goods', 'well', 'brazier', 'ladder', 'roof', 'chimney', 'hauz', 'ovoo', 'balbal', 'platform', 'fence', 'scaffold', 'rack_spear', 'kiln', 'horse_armor__')
def lay(nm, x, y, z, rot, s_):
    """地面陈设贴合坡面: 按地形法线倾斜(上限 14°), 直立物只下沉补足坡差"""
    if abs(hf.z(x, y)-z) > .15: return mw(x, y, z, rot, s_)
    d = .55; gx = (hf.z(x+d, y)-hf.z(x-d, y))/(2*d); gy = (hf.z(x, y+d)-hf.z(x, y-d))/(2*d); g_ = math.hypot(gx, gy)
    if nm in T.GER_R: return mw(x, y, z, rot, s_)
    if nm.startswith(UPRIGHT) or g_ < .015: return mw(x, y, z-min(.22, g_*(.12 if nm.startswith('man') else .5 if nm.startswith(('stall', 'rack', 'goods')) else .25)), rot, s_)
    k = min(1, .25/g_); return Matrix.Translation((x, y, z))@Vector((0, 0, 1)).rotation_difference(Vector((-gx*k, -gy*k, 1)).normalized()).to_matrix().to_4x4()@mw(0, 0, 0, rot, s_)
TV = {}
def poke(nm, M):
    """树冠有多少顶点伸进了可进入的房间"""
    d = SRC[nm][0]
    if d not in TV: v = np.empty(len(d.vertices)*3, np.float32); d.vertices.foreach_get('co', v); TV[d] = v.reshape(-1, 3)[::3]
    M = np.array(M); w = TV[d]@M[:3, :3].T+M[:3, 3]; b = sbox(*w[:, :2].min(0), *w[:, :2].max(0)); n_ = 0
    for k in ROOMC.query(b): z0, z1 = ROOMZ[k]; q = w[(w[:, 2] > z0) & (w[:, 2] < z1)]; n_ += int(contains_xy(ROOMC.geometries[k], q[:, 0], q[:, 1]).sum())
    return n_
trees = [0, 0]
for nm, x, y, z, rot, s_, c in J['items']:
    if nm.startswith(('tree', 'poplar', 'pine')) and poke(nm, mw(x, y, z, rot, s_)):
        trees[0] += 1; best = None
        for dr in range(0, 360, 45):                                       # 先试着转个方向
            if not poke(nm, mw(x, y, z, rot+dr, s_)): best = (rot+dr, s_); break
        if not best:
            for k_ in (.85, .7, .55):
                if not poke(nm, mw(x, y, z, rot, s_*k_)): best = (rot, s_*k_); break
        if not best: trees[1] += 1; continue
        rot, s_ = best
    out = not inside(x, y, Wp); inst(nm, lay(nm, x, y, z-(.05 if nm.startswith(('tree', 'poplar', 'pine', 'shrub', 'boulder')) else 0), rot, s_), ('07_城外/' if out else '06_陈设/')+ZN(nm), c)
log('trees 伸进屋/移除', trees)
# ------------------------------------------------ 草与碎石 (几何节点按点实例化)
log('scatter'); R_ = np.random.RandomState(J['seed'])
def off_pool(x, y):
    k = ~contains_xy(ROOMU, x, y)
    for i in J['items']:
        if i[0] in T.GER_R: k &= np.hypot(x-i[1], y-i[2]) > T.GER_R[i[0]]*i[5]+.12                     # 帐内不长草
        if i[0] == 'hauz': a = math.radians(i[4]); u, v = x-i[1], y-i[2]; k &= ~((abs(u*math.cos(a)+v*math.sin(a)) < 7.6) & (abs(-u*math.sin(a)+v*math.cos(a)) < 6.1))
    return k
def scatter(name, pts, rots, scl, idx, srcs):
    k = off_pool(pts[:, 0], pts[:, 1]); pts, rots, scl, idx = pts[k], rots[k], scl[k], idx[k]           # 避开水池
    c = bpy.data.collections.new('SRC_'+name); 
    for n_, d in enumerate(srcs): c.objects.link(bpy.data.objects.new(f'{name}_{n_}', d))
    me = bpy.data.meshes.new(name); me.vertices.add(len(pts)); me.vertices.foreach_set('co', pts.astype(np.float32).ravel()); 
    for nm, ar, ty in (('rot', rots, 'FLOAT'), ('scl', scl, 'FLOAT'), ('idx', idx, 'INT')): a = me.attributes.new(nm, ty, 'POINT'); a.data.foreach_set('value', ar.astype(np.int32 if ty == 'INT' else np.float32))
    o2 = add(name, me, Matrix(), '08_植被散布'); g = bpy.data.node_groups.new('GN_'+name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes.new; gi_, go_, ip, ci_ = N('NodeGroupInput'), N('NodeGroupOutput'), N('GeometryNodeInstanceOnPoints'), N('GeometryNodeCollectionInfo'); ci_.inputs[0].default_value = c; ci_.inputs[1].default_value = True; ci_.inputs[2].default_value = True
    def att(nm, ty): a = N('GeometryNodeInputNamedAttribute'); a.data_type = ty; a.inputs[0].default_value = nm; return a.outputs[0]
    cb = N('ShaderNodeCombineXYZ'); g.links.new(att('rot', 'FLOAT'), cb.inputs[2]); g.links.new(gi_.outputs[0], ip.inputs['Points']); g.links.new(ci_.outputs[0], ip.inputs['Instance']); ip.inputs['Pick Instance'].default_value = True; g.links.new(att('idx', 'INT'), ip.inputs['Instance Index']); g.links.new(cb.outputs[0], ip.inputs['Rotation']); g.links.new(att('scl', 'FLOAT'), ip.inputs['Scale']); g.links.new(ip.outputs[0], go_.inputs[0]); md = o2.modifiers.new('散布', 'NODES'); md.node_group = g; return o2
from PIL_free import loadmask
m1 = loadmask(f'{ROOT}/textures/masks/{city}_near.png'); m2 = loadmask(f'{ROOT}/textures/masks/{city}_far.png')
def msk(m, x, y, R): n = m.shape[0]; u = np.clip(((x+R)/(2*R)*n).astype(int), 0, n-1); v = np.clip(((y+R)/(2*R)*n).astype(int), 0, n-1); q = m[v, u].copy(); q[(abs(x) > R) | (abs(y) > R)] = 0; return q
def field(N, rmin, rmax, pw):
    a = R_.rand(N)*math.tau; r_ = rmin+(rmax-rmin)*R_.rand(N)**pw; return np.cos(a)*r_, np.sin(a)*r_
x, y = field(getattr(C, 'GRASS', 300000), 90, 620, .8); cx_ = [q[1] for q in C.CAMS if not inside(q[1][0], q[1][1], Wp) and q[1][2] < 12]; ex = [(R_.normal(0, 26, (30000, 2))+np.array(q[:2])) for q in cx_]; x = np.r_[x, *[e_[:, 0] for e_ in ex]]; y = np.r_[y, *[e_[:, 1] for e_ in ex]]; a1 = msk(m1, x, y, 260.); a2 = msk(m2, x, y, 900.); z = hf.sample(x, y); den = np.clip(T.fbm(x*.05, y*.05, 31, 4)*1.7+.62, .04, 1); den *= (1-np.clip(a1[:, 1]*1.6, 0, 1))*(1-np.clip(a1[:, 2]*1.4, 0, 1))*(1-np.clip(a2[:, 0]*1.8, 0, 1))*(1-.8*np.clip(a2[:, 1]*1.2, 0, 1))*(1-.85*a2[:, 2])*(z > -4.3); ok = R_.rand(len(x)) < den; x, y, z = x[ok], y[ok], z[ok]; wet = np.clip((1.5-z)/5, 0, .9); idx = np.where(R_.rand(len(x)) < .12+.7*wet, 5+R_.randint(0, len(SRC['grass_green']), len(x)), R_.randint(0, 5, len(x)))
GS = SRC['grass_dry'][:5]+SRC['grass_green']; scatter('草丛_城外', np.c_[x, y, z-.03], R_.rand(len(x))*6.28, .55+R_.rand(len(x))*.95, idx, GS); ng = len(x)
x, y = (R_.rand(2, 90000)-.5)*380; ins = np.array([inside(a, b, Wp) for a, b in zip(x[:90000:1], y[:90000:1])]) if False else (msk(m1, x, y, 260.)[:, 2] > .8); a1 = msk(m1, x, y, 260.); den = ins*(np.clip(1-a1[:, 0]*3, 0, 1))*(np.clip(1.02-a1[:, 1], 0, 1)**1.5*.9+.018); ok = R_.rand(len(x)) < den; x, y = x[ok], y[ok]; scatter('草丛_城内', np.c_[x, y, hf.sample(x, y)-.04], R_.rand(len(x))*6.28, .3+R_.rand(len(x))*.55, R_.randint(0, 5, len(x)), GS)
hz_ = [np.array([i_[1], i_[2]]) for i_ in J['items'] if i_[0].startswith(('horse', 'trough', 'hay', 'cart_hay', 'rack_saddle', 'camel'))]; hz_ = np.array(hz_); k_ = R_.randint(0, len(hz_), 9000); P_ = hz_[k_]+R_.normal(0, 2.1, (9000, 2)); Q_ = (R_.rand(52000, 2)-.5)*400; Q_ = Q_[(msk(m1, Q_[:, 0], Q_[:, 1], 260.)[:, 1] > .55)][:9000]
for nm_, PP_, sr_, sc_ in (('草屑', np.r_[P_, Q_], SRC['litter'], (.45, .6)), ('马粪', np.r_[P_[:750], Q_[:160]], SRC['dung'], (.55, .4))):
    x, y = PP_.T; q4 = msk(m1, x, y, 260.); ok = ((q4[:, 1] > .3) & (q4[:, 0] < (.35 if nm_ == '马粪' else 1.1))) | (np.hypot(x, y) > 150); x, y = x[ok], y[ok]; scatter(nm_, np.c_[x, y, hf.sample(x, y)+.004], R_.rand(len(x))*6.28, sc_[0]+R_.rand(len(x))*sc_[1], R_.randint(0, len(sr_), len(x)), sr_)
x, y = (R_.rand(2, 60000)-.5)*900; z = hf.sample(x, y); ok = (z > -5.2) & (R_.rand(len(x)) < np.where(z < -2.2, 1, .28)) & (msk(m1, x, y, 260.)[:, 0] < .1); x, y, z = x[ok], y[ok], z[ok]; scatter('碎石', np.c_[x, y, z-.02], R_.rand(len(x))*6.28, .7+R_.rand(len(x))**3*2.6, R_.randint(0, 5, len(x)), SRC['stone'])
rv = catmull(C.RIVER, 2.2, False)[0]; pp = []; 
for p in rv[(abs(rv[:, 0]) < 420) & (abs(rv[:, 1]) < 420)]:
    for sd in (-1, 1):
        for _ in range(2):
            a = R_.uniform(8.5, 15); q_ = p+R_.normal(0, 1.2, 2); i = np.argmin(np.hypot(*(rv-p).T)); d = rv[min(i+1, len(rv)-1)]-rv[max(i-1, 0)]; d /= np.linalg.norm(d); q_ = q_+np.array([-d[1], d[0]])*sd*a; zz = hf.z(*q_)
            if -5.9 < zz < -3.9 and T.vnoise(np.array([q_[0]*.04]), np.array([q_[1]*.04]), 5)[0] > .42: pp.append((*q_, zz-.05))
if pp: pp = np.array(pp); scatter('芦苇', pp, R_.rand(len(pp))*6.28, .7+R_.rand(len(pp))*.6, R_.randint(0, 2, len(pp)), SRC['reeds'])
# ------------------------------------------------ 光照 / 相机 / 渲染设置
log('light & cameras'); LG = getattr(C, 'LIGHT', dict(hdri='kloofendal_48d_partly_cloudy_puresky', az=226, el=29, sun=5.2, sky=.86, col=(1., .885, .73), exp=.1))
w = bpy.data.worlds.new('World_'+city); sc.world = w; w.use_nodes = True; nt = w.node_tree; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(f'{ROOT}/textures/hdri/{LG["hdri"]}.hdr'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = LG['sky']
im = e.image; wd, ht = im.size; px = np.empty(wd*ht*4, np.float32); im.pixels.foreach_get(px); lum = px.reshape(ht, wd, 4)[..., :3].sum(-1); lum[:ht//2] = 0; v_, u_ = np.unravel_index(np.argmax(lum), lum.shape); az_tex = -((u_+.5)/wd-.5)*360; mp.inputs['Rotation'].default_value[2] = math.radians(az_tex-LG['az'])
sl = bpy.data.lights.new('太阳', 'SUN'); sl.energy = LG['sun']; sl.angle = math.radians(.6); sl.color = LG['col']; a, el = math.radians(LG['az']), math.radians(LG['el']); d = Vector((math.cos(a)*math.cos(el), math.sin(a)*math.cos(el), math.sin(el))); so = add('太阳', sl, d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), '09_灯光与相机')
def camloc(p):
    """机位坐标: (x,y,离地高) 或 ('keep'|'royal_ger', 局部x,y,z) 或 ('ger_*', 参考x,参考y, 帐内局部x,y,z)"""
    if not isinstance(p[0], str): return Vector((p[0], p[1], hf.z(p[0], p[1])+p[2]))
    if p[0].startswith('ger_'): g_ = min((q for q in J['items'] if q[0] == p[0]), key=lambda q: math.hypot(q[1]-p[1], q[2]-p[2])); return mw(g_[1], g_[2], g_[3], g_[4], g_[5])@Vector(p[3:])
    q = next(q for q in J['specials'] if q['type'] == p[0]); return mw(*q['at'], q['z'], q['face']+90)@Vector(p[1:])
for nm, p_, t_, lens in list(C.CAMS)+list(getattr(C, 'CAMS_IN', [])): p_, t_ = getattr(C, 'CAM_FIX', {}).get(nm, (p_, t_)); cd = bpy.data.cameras.new(nm); cd.lens = lens; cd.clip_start = .1; cd.clip_end = 20000; p = camloc(p_); q_ = camloc(t_); cd.passepartout_alpha = .8; co = add('CAM_'+nm, cd, Matrix.Translation(p)@(q_-p).to_track_quat('-Z', 'Y').to_matrix().to_4x4(), '09_灯光与相机'); sc.camera = sc.camera or co
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = 96; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.transparent_max_bounces = 16; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = LG.get('exp', .0); sc.render.use_persistent_data = True
# 视口渲染预览与 F12 用同一套 Cycles 设置、光照与色彩管理。Blender 载入时会把渲染预览退回实体模式, 见 open_rendered.py
cy.device = 'GPU'; cy.use_preview_denoising = True; cy.preview_denoiser = 'OPENIMAGEDENOISE'; cy.preview_samples = 96; cy.use_preview_adaptive_sampling = True; cy.preview_adaptive_threshold = .03; cy.denoising_use_gpu = True
sc.camera = next((o for o in sc.objects if o.type == 'CAMERA' and o.name.startswith('CAM_04')), sc.camera)
for scr in bpy.data.screens:
    for ar in scr.areas:
        for sp_ in ar.spaces:
            if sp_.type != 'VIEW_3D': continue
            sp_.shading.type = 'RENDERED'; sp_.shading.use_scene_lights_render = sp_.shading.use_scene_world_render = True; sp_.clip_start = .1; sp_.clip_end = 20000; sp_.overlay.show_overlays = False; sp_.show_gizmo = False
            if sp_.region_3d: sp_.region_3d.view_perspective = 'CAMERA'
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=TMP, compress=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True); os.replace(TMP, OUTP)
obs = [o for o in sc.objects if o.type == 'MESH']; uniq = {o.data for o in obs}; log('DONE', J['name'], 'objects', len(obs), 'unique meshes', len(uniq), 'unique faces', sum(len(m.polygons) for m in uniq), 'instanced faces', sum(len(o.data.polygons) for o in obs), 'grass', ng, 'MB %.0f' % (os.path.getsize(OUTP)/1e6), {k: v for k, v in cnt.items()})
