"""可探索性验证：以 0.34m 网格在真实几何上做射线检测的行走泛洪(身高1.75, 台阶≤0.5m)。
blender -b <City>.blend -P validate_walk.py -- <city>   输出 plan/<city>_walk.json / _walk.png"""
import bpy, sys, os, json, math, time
from collections import deque
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT+'/scripts')
from mathutils import Vector
from shapely.geometry import Polygon, Point, LineString
from shapely.ops import unary_union
city = sys.argv[sys.argv.index('--')+1]; J = json.load(open(f'{ROOT}/plan/{city}.json')); sc = bpy.context.scene; t0 = time.time()
from mathutils.bvhtree import BVHTree
from shapely.prepared import prep as prep_; inw = prep_(Polygon([p[:2] for p in J['wall']])); VV = []; FF = []; nb = 0; BOX = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
OPENKIT = ('stall', 'well_pavilion', 'awn', 'balcony', 'porch', 'kilim', 'carpet', 'banner', 'lantern', 'spout', 'viga', 'goods', 'roof_', 'chimney', 'merlon', 'man_', 'tree', 'poplar', 'pine', 'shrub', 'hauz', 'tug', 'ladder', 'chevaux', 'scaffold', 'platform', 'column')
for o in sc.objects:
    if o.type != 'MESH' or o.name.startswith(('草', '马粪', '碎石', '芦苇', '远山', '河面', '地形')): continue
    me = o.data; M = np.array(o.matrix_world)
    real = False
    if me.library: nm = me.name.split('__')[0]; real = nm.startswith(('door', 'shop')) and nm.endswith('_open') or nm.startswith('ger_') and inw.contains(Point(o.matrix_world.translation.x, o.matrix_world.translation.y))   # 城内毡帐用真实网格, 可入内
    if me.library and not real:                          # 库构件: 有向包围盒(敞开类构件跳过)
        nm = me.name.split('__')[0]
        PO = dict(man=[(0, 0, .22)], banner=[(0, 0, .10)], tug=[(0, 0, .10)], tree=[(0, 0, .42)], poplar=[(0, 0, .28)], pine=[(0, 0, .28)], awn=[(-1.21, -1.68, .06), (1.21, -1.68, .06)] if nm == 'awn_cloth' else [], brazier=[(0, 0, .30)]); pk = next((k for k in PO if nm.startswith(k) and not nm.startswith('banner_flat')), None)
        if pk:                                           # 人、旗杆、树干、棚柱: 细柱障碍
            for px, py, pr_ in PO[pk]:
                c_ = M@np.array([px, py, 0 if nm != 'awn_cloth' else -2.7, 1.]); w = np.array([(c_[0]+a*pr_, c_[1]+b*pr_, c_[2]+z) for z in (0, 1.9) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); VV.append(w); FF += [[q+nb for q in f] for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]; nb += 8
            continue
        if nm.startswith(OPENKIT): continue
        v = np.array(o.bound_box); f = BOX
        if np.ptp(v[:, 2])*o.scale.z < .25: continue
        if nm.startswith(('door', 'win_', 'shop', 'gate_keep', 'vent')): v[:, 1] = np.where(v[:, 1] > v[:, 1].mean(), max(v[:, 1].max(), .06), min(v[:, 1].min(), -.06))
        fl = f.tolist()
    else:
        v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', lv); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt); st_ = np.r_[0, np.cumsum(lt)]; lv = (lv+nb).tolist(); fl = None; ff = [lv[a:b] for a, b in zip(st_[:-1].tolist(), st_[1:].tolist())]
    w = v@M[:3, :3].T+M[:3, 3]; VV.append(w); FF += ff if fl is None else [[i+nb for i in q] for q in fl]; nb += len(w)
bvh = BVHTree.FromPolygons(np.concatenate(VV).tolist(), FF); print('BVH', nb, len(FF), round(time.time()-t0, 1), flush=True)
import importlib; from planner import terrain as T; C = importlib.import_module('cities.'+city); hz = np.load(f'{ROOT}/plan/{city}_height.npz'); ax_ = np.linspace(-float(hz['R']), float(hz['R']), hz['H'].shape[0]); H_ = T.flatten_gers(J['items'], *np.meshgrid(ax_, ax_), hz['H'].astype(float)).tolist(); R_ = float(hz['R']); n_ = len(H_)
def tz(x, y):
    u, v = min(max(x+R_, 0), 2*R_-1.001), min(max(y+R_, 0), 2*R_-1.001); i, j = int(v), int(u); a, b = v-i, u-j; return (H_[i][j]*(1-b)+H_[i][j+1]*b)*(1-a)+(H_[i+1][j]*(1-b)+H_[i+1][j+1]*b)*a
from planner.interior import hole as HL
from PIL import Image as PI_, ImageDraw as PD_                          # 有室内的房间: 地形已挖空, 落脚面只看几何
_im = PI_.new('L', (int(2*R_/.1),)*2); _d = PD_.Draw(_im); [_d.polygon([((x+R_)/.1, (y+R_)/.1) for x, y in g_.exterior.coords], fill=1) for h in J['houses'] for q in h.get('interiors', []) for g_ in [HL(q, h)] if g_.geom_type == 'Polygon']; HOLE = np.array(_im, bool); _tz = tz
def tz_(x, y): i, j = int((y+R_)/.1), int((x+R_)/.1); return -1e3 if 0 <= i < len(HOLE) and 0 <= j < len(HOLE) and HOLE[i, j] else _tz(x, y)
STEP = .34; UP = Vector((0, 0, 1)); DN = Vector((0, 0, -1)); ray = bvh.ray_cast
def floor(x, y, z):                      # 从 z+1.7 向下找落脚面(几何或地形取高者)
    p, n, *_ = ray(Vector((x, y, z+1.7)), DN, 3.2); t = tz_(x, y); t = t if t <= z+1.7 else None
    if p is not None and (t is None or p.z > t): return p.z if n.z > .45 or n.z < -.45 else None
    return t
g = next(q for q in J['gates'] if q['kind'] == 'main'); f = math.radians(g['face']); sx, sy = g['x']+math.cos(f)*18, g['y']+math.sin(f)*18
st = floor(sx, sy, g['z']+1.5) or g['z']; seen = {(0, 0): [st]}; Q = deque([(0, 0, st)]); ring = Polygon(J['wall'] and [p[:2] for p in J['wall']]).buffer(24); from shapely.prepared import prep; pr = prep(ring); lim = 230 if len(sys.argv) < 99 else 0
def flood():
    while Q:
        i, j, z = Q.popleft(); x, y = sx+i*STEP, sy+j*STEP
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = (i+a, j+b)
            zs_ = seen.get(k)
            if zs_ and any(abs(q-z) < .9 for q in zs_): continue
            nx, ny = x+a*STEP, y+b*STEP
            if not pr.contains(Point(nx, ny)): continue
            d = Vector((a, b, 0)); hit = False
            for h in (.75, 1.45):
                if ray(Vector((x, y, z+h)), d, STEP+.14)[0] is not None: hit = True; break
            if hit: continue
            nz = floor(nx, ny, z)
            if nz is None or abs(nz-z) > .5: continue
            if zs_ and any(abs(q-nz) < .9 for q in zs_): continue
            seen.setdefault(k, []).append(nz); Q.append((*k, nz))                     # 多层网格: 同一格可有地面与墙顶
flood()
# ---- 门口细查: 斜门用 0.34 m 网格会误判, 在门洞两侧用 0.1 m 网格、身宽 0.44 m 再走一遍, 走得通就从另一侧继续泛洪 ----
from planner import interior as IN
def fine(a, b, z0):
    """从 a 附近的可达格走到 b 附近, 返回落脚高程或 None"""
    c = seen_near(a, .6, z0)
    if c is None: return None
    x0, y0, z = c; st = {(0, 0): z}; q = deque([(0, 0)]); mx, my = (a[0]+b[0])/2, (a[1]+b[1])/2; lim2 = (math.hypot(a[0]-b[0], a[1]-b[1])/2+1.1)**2
    def ok(x, y, z):
        for h in (.62, 1.45):
            for k in range(8):
                t = k*math.pi/4
                if ray(Vector((x, y, z+h)), Vector((math.cos(t), math.sin(t), 0)), .22)[0] is not None: return False
        return True
    while q:
        k = q.popleft(); x, y, z = x0+k[0]*.1, y0+k[1]*.1, st[k]
        if math.hypot(x-b[0], y-b[1]) < .22: return x, y, z
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            m = (k[0]+d[0], k[1]+d[1]); u, v = x0+m[0]*.1, y0+m[1]*.1
            if m in st or (u-mx)**2+(v-my)**2 > lim2: continue
            w = floor(u, v, z)
            if w is None or abs(w-z) > .5 or not ok(u, v, w): continue
            st[m] = w; q.append(m)
def seen_near(p, r, z0):
    best = None; n = int(r/STEP)+1; ci, cj = round((p[0]-sx)/STEP), round((p[1]-sy)/STEP)
    for i in range(ci-n, ci+n+1):
        for j in range(cj-n, cj+n+1):
            for z in seen.get((i, j), ()):
                d = math.hypot(sx+i*STEP-p[0], sy+j*STEP-p[1])
                if d < r and abs(z-z0) < .7 and (best is None or d < best[0]): best = (d, sx+i*STEP, sy+j*STEP, z)
    return best and best[1:]
PT = []
for h in J['houses']:
    h['rooms_out'] = h['rooms']; I_ = h.get('interiors', [])
    for q in I_:
        nd = len(q['doors'])-q['nshop']
        for k_, d in enumerate(q['doors']): e = .85 if k_ < nd else 1.9; PT.append(((d[0]-d[2]*(q['t']+.75), d[1]-d[3]*(q['t']+.75)), (d[0]+d[2]*e, d[1]+d[3]*e), h['z']))
        for j_, e_, u_, g_ in q['pass']:
            if g_ > 0: a_, b_ = IN.inner_edges(q, h)[e_]; f_ = (b_-a_)/np.linalg.norm(b_-a_); m_ = a_+f_*u_; n_ = np.array([-f_[1], f_[0]]); PT.append((tuple(m_+n_*.7), tuple(m_-n_*(g_+.7)), h['z']))
    for g_ in h.get('yard_gates', []): r_ = h['rooms'][g_[0]]['ring']; a_, b_ = np.array(r_[g_[1]]), np.array(r_[(g_[1]+1) % len(r_)]); f_ = (b_-a_)/np.linalg.norm(b_-a_); m_ = a_+f_*g_[7]; n_ = np.array([-f_[1], f_[0]]); PT.append((tuple(m_-n_*.8), tuple(m_+n_*(g_[6]+1.0)), h['z']))
tried = set(); nf = 0
for _ in range(8):
    add_ = 0
    for i, (a, b, z0) in enumerate(PT):
        ra, rb = seen_near(a, .5, z0) is not None, seen_near(b, .5, z0) is not None
        if ra == rb or (i, ra) in tried: continue
        tried.add((i, ra)); r = fine(a, b, z0) if ra else fine(b, a, z0)
        if r is None: continue
        c0 = (round((r[0]-sx)/STEP), round((r[1]-sy)/STEP))
        for k in sorted(((c0[0]+u, c0[1]+v) for u in (-1, 0, 1) for v in (-1, 0, 1)), key=lambda k: math.hypot(sx+k[0]*STEP-r[0], sy+k[1]*STEP-r[1])):
            w = floor(sx+k[0]*STEP, sy+k[1]*STEP, r[2])
            if w is not None and abs(w-r[2]) < .3 and ray(Vector((*r[:2], r[2]+.9)), Vector((sx+k[0]*STEP-r[0], sy+k[1]*STEP-r[1], 0)).normalized(), .36)[0] is None: seen.setdefault(k, []).append(w); Q.append((*k, w)); add_ += 1; nf += 1; break
    if not add_: break
    flood()
print('门口细查放行', nf, flush=True)
up = [(k, z) for k, L in seen.items() for z in L]; R = np.array([k for k, _ in up])*STEP+np.array([sx, sy]); H = np.array([z for _, z in up]); from shapely import STRtree
if os.environ.get('KH_DUMP'): np.savez(os.environ['KH_DUMP'], R=R, H=H)
def near(x, y, r): return bool((np.hypot(R[:, 0]-x, R[:, 1]-y) < r).any())
rep = dict(city=J['name'], cells=len(seen), reachable_m2=round(len(seen)*STEP**2), seconds=round(time.time()-t0, 1), targets={})
for q in J['gates']: rep['targets']['城门·'+q['name']] = near(q['x'], q['y'], 1.5)
for o in J['opens']: c = Polygon(o['poly']).centroid; rep['targets'].setdefault('公共·'+o['name'], near(c.x, c.y, 9 if o['kind'] == 'hauz' else 5))
for i, s in enumerate(J['specials']):
    if s.get('outside'): continue
    f = math.radians(s['face']); rep['targets'][f"{s['name']}_{i}"] = near(s['at'][0]+math.cos(f)*(s['d']/2+1.4), s['at'][1]+math.sin(f)*(s['d']/2+1.4), 1.8)
for s in J['specials']:
    if s['type'] in ('audience', 'caravanserai', 'mansion'): rep['targets'].setdefault(f"进入·{s['name']}内部", near(*s['at'], 3.2 if s['type'] != 'audience' else 4.5))
def near3(p, r=1.0, dz=.75): return bool(((np.hypot(R[:, 0]-p[0], R[:, 1]-p[1]) < r) & (np.abs(H-p[2]) < dz)).any())
for i, s in enumerate(J['specials']):                                    # 主堡逐层与汗帐
    a = math.radians(s['face']+90); L3 = lambda x, y, z: (s['at'][0]+x*math.cos(a)-y*math.sin(a), s['at'][1]+x*math.sin(a)+y*math.cos(a), s['z']+z); W2, D2 = s['w']/2, s['d']/2
    if s['type'] == 'keep': rep['targets'].update({f"主堡·{k}": near3(L3(*p)) for k, p in {'一层大厅': (0, -D2+3.6, 1.62), '宝座前': (1.6, D2-4.9, 1.62), '二层': (.4, -1.4, 6.4), '三层起居': (.9, -1.7, 9.8), '侧面挑廊': (W2+.3, 1., 9.8), '屋顶': (-W2+5., -D2+3.4, 15.)}.items()})
    if s['type'] == 'royal_ger': rep['targets']['汗王大帐·帐内'] = near3(L3(0, -3.6, 1.02))
gs = [i for i in J['items'] if i[0] in T.GER_R and inw.contains(Point(i[1], i[2]))]; gin = [near3((i[1]+math.sin(math.radians(i[4]))*1.25*i[5], i[2]-math.cos(math.radians(i[4]))*1.25*i[5], i[3]+.06), .55) for i in gs]; rep['gers_enterable'] = f'{sum(gin)}/{len(gs)}'; rep['gers_blocked'] = [[i[0], i[1], i[2]] for i, g_ in zip(gs, gin) if not g_]
wz = np.array(J['wall']); D = STRtree([Point(*p[:2]) for p in wz]); wl = LineString([p[:2] for p in wz]).buffer(1.2); pw = prep(wl); on = sum(1 for p, h in zip(R, H) if h > g['z']+5 and pw.contains(Point(*p))); rep['wallwalk_m2'] = round(on*STEP**2); ws = np.array(J['s']); hi = R[H > g['z']+4.5]; cov = [bool(len(hi)) and bool((np.hypot(hi[:, 0]-p[0], hi[:, 1]-p[1]) < 1.6).any()) for p in wz[::3]]; rep['wallwalk_coverage'] = f'{100*sum(cov)/len(cov):.0f}%'
core = prep(LineString([p[:2] for p in wz]).buffer(.7)); lk = [i for i in range(len(R)) if core.contains(Point(*R[i])) and H[i] < tz(*R[i])+1.2 and not any(math.hypot(R[i][0]-q['x'], R[i][1]-q['y']) < 5 for q in J['gates'])]; rep['inside_wall_cells'] = len(lk); rep['leak_at'] = np.round(R[lk][:3], 1).tolist()
from shapely import contains_xy
def inroom(q, h):
    g = Polygon(q['inner']); x0, y0, x1, y1 = g.bounds; k = (R[:, 0] > x0) & (R[:, 0] < x1) & (R[:, 1] > y0) & (R[:, 1] < y1) & (np.abs(H-h['z']) < .6); return int(contains_xy(g, R[k, 0], R[k, 1]).sum()) >= 4
ri_ = [(q, h) for h in J['houses'] for q in h.get('interiors', [])]; ok_ = [inroom(q, h) for q, h in ri_]; rep['rooms_enterable'] = f'{sum(ok_)}/{len(ok_)}'; rep['rooms_blocked'] = [[round(q['doors'][0][0], 1), round(q['doors'][0][1], 1), h['id'], q['ri']] for (q, h), k in zip(ri_, ok_) if not k]; rep['houses_enterable'] = f"{len({h['id'] for (q, h), k in zip(ri_, ok_) if k})}/{len(J['houses'])}"
hs = 0; ds = [h['door'] for h in J['houses'] if h.get('door')]; bad = []
for d in ds:
    ok = near(d[0]+d[2]*1.0, d[1]+d[3]*1.0, 1.1); hs += ok
    if not ok: bad.append([d[0], d[1], round(tz(d[0]+d[2], d[1]+d[3]), 2)])
rep['house_doors_reachable'] = f"{hs}/{len(ds)}"; rep['doors_blocked'] = bad; so = [near(*p, 1.6) for s in J['streets'] for p in s['pts'][2:-2:2]]; rep['street_points_reachable'] = f'{sum(so)}/{len(so)}'
polys = [(h['id'], unary_union([Polygon(q['ring']).buffer(0) for q in h['rooms']])) for h in J['houses']]; T = STRtree([p for _, p in polys]); ov = 0
for i, (_, p) in enumerate(polys): ov += sum(1 for j in T.query(p) if j > i and p.intersection(polys[j][1]).area > .15)
rep['house_overlaps'] = ov; sp = [Polygon(s['poly']) for s in J['specials']]; rep['special_house_overlaps'] = sum(1 for s in sp for j in T.query(s) if s.intersection(polys[j][1]).area > .3)
# ---- 漫游路线: 经途经点的 Dijkstra, 贴障碍处加价 ----
import heapq
obst = {}
def clr(n):                                  # 离障碍的格数(上限4), 按楼层
    if n in obst: return obst[n]
    c = 4
    for r in (1, 2, 3):
        if any(not any(abs(v-n[2]) < .75 for v in seen.get((n[0]+a*r, n[1]+b*r), ())) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))): c = r; break
    obst[n] = c; return c
def nearest(p):
    i = int(np.argmin(np.hypot(R[:, 0]-p[0], R[:, 1]-p[1])+.8*np.abs(H-(p[2] if len(p) > 2 else tz(*p))))); return (*up[i][0], up[i][1])
route = []; W_ = getattr(C, 'WALK', None)
if W_:
    kp = next((s for s in J['specials'] if s['type'] == 'keep'), None); wp = list(W_)+[('keep', *q) for q in getattr(C, 'WALK_KEEP', [])]; q2 = []
    for p in wp:
        if p[0] == 'keep': a = math.radians(kp['face']+90); q2.append((kp['at'][0]+p[1]*math.cos(a)-p[2]*math.sin(a), kp['at'][1]+p[1]*math.sin(a)+p[2]*math.cos(a), kp['z']+p[3]))
        else: q2.append(p)
    ks = [(0, 0, seen[(0, 0)][0])]+[nearest(p) for p in q2]
    for a, b in zip(ks[:-1], ks[1:]):
        D_ = {a: 0}; P_ = {}; q = [(0, a)]
        while q:
            d, k = heapq.heappop(q)
            if k == b: break
            if d > D_.get(k, 1e9): continue
            for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for v in seen.get((k[0]+x, k[1]+y), ()):
                    if abs(v-k[2]) > .5: continue
                    m = (k[0]+x, k[1]+y, v); nd = d+(1+4/clr(m)**2)
                    if nd < D_.get(m, 1e9): D_[m] = nd; P_[m] = k; heapq.heappush(q, (nd, m))
        if b not in P_ and a != b: rep['route_broken'] = [list(a), list(b)]; break
        L_ = [b]
        while L_[-1] != a: L_.append(P_[L_[-1]])
        route += L_[::-1][:-1]
    out = [[round(sx+k[0]*STEP, 2), round(sy+k[1]*STEP, 2), round(k[2], 2)] for k in route]
    json.dump(out, open(f'{ROOT}/plan/{city}_route.json', 'w')); sm = np.array(out)[::5]; rep['route_length_m'] = round(float(np.linalg.norm(np.diff(sm, axis=0), axis=1).sum()))
json.dump(rep, open(f'{ROOT}/plan/{city}_walk.json', 'w'), ensure_ascii=False, indent=1); print('WALK', json.dumps(rep, ensure_ascii=False))
W = 900; im = np.full((W, W, 3), 40, np.uint8); s_ = W/440
for h in J['houses']: pass
u = ((R[:, 0]+220)*s_).astype(int); v = ((220-R[:, 1])*s_).astype(int); ok = (u >= 0) & (u < W-1) & (v >= 0) & (v < W-1); hh = np.clip((H-H.min())/(H.max()-H.min()+1e-6), 0, 1)
for a, b, c in zip(u[ok], v[ok], hh[ok]): im[b:b+2, a:a+2] = (90+165*c, 200-60*c, 110)
from PIL import Image; Image.fromarray(im).save(f'{ROOT}/plan/{city}_walk.png')
