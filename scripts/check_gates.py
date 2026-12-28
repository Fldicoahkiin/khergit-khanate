"""检查城墙、内城墙有没有漏缝: 城门两侧沿墙线每 0.15 m 打水平射线, 整圈墙每 0.3 m 自上而下找墙顶。
blender -b <City>.blend -P check_gates.py"""
import bpy, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); n = os.path.basename(bpy.data.filepath)[:-6]; J = json.load(open(f'{ROOT}/plan/{n.lower()}.json')); V = []; F = []; nb = 0
for o in bpy.context.scene.objects:
    if o.type != 'MESH' or not o.data or o.data.library or not any(c.name.startswith(('02_', '城', '塔', '03_', '宫', '内城')) for c in o.users_collection) and not o.name.startswith(('城墙', '内城', '宫墙', '城门', '角楼', '墙台', '塔')): continue
    M = np.array(o.matrix_world); v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)@M[:3, :3].T+M[:3, 3]; V.append(v); F += [[i+nb for i in p.vertices] for p in o.data.polygons]; nb += len(v)
T = BVHTree.FromPolygons(np.concatenate(V).tolist(), F)
def line(P): P = np.array(P)[:, :2]; P = np.r_[P, P[:1]]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = np.arange(0, s[-1], .15); return np.c_[np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])], u, s[-1]
out = []
G = [(g['name'], g['x'], g['y'], g['z'], g['face'], 2.6 if g['kind'] == 'main' else 1.95, J['wall']) for g in J['gates']]
if J['citadel']: c = J['citadel']; G.append(('宫门', *c['gate_at'], c['z'], c['face'], 1.95, c['poly']))
for nm, x, y, z, face, pw, P in G:
    L, u, S = line(P); f = math.radians(face); fx, fy = math.cos(f), math.sin(f); lat = (L[:, 0]-x)*-fy+(L[:, 1]-y)*fx; near = np.hypot(L[:, 0]-x, L[:, 1]-y) < 22; bad = []
    for i in np.where(near)[0]:
        if abs(lat[i]) < pw: continue                      # 门洞本身
        a = L[(i+3) % len(L)]-L[i-3]; a /= max(np.hypot(*a), 1e-6); q = np.array([a[1], -a[0]]); bz = []
        for h in (1.5, 3., 4.5):
            o_ = Vector((L[i][0]-q[0]*7, L[i][1]-q[1]*7, z+h)); d = Vector((q[0], q[1], 0))
            if T.ray_cast(o_, d, 14)[0] is None: bz.append(h)
        if len(bz) >= 2: bad.append(round(float(lat[i]), 1))
    out.append((nm, len(bad), (min(bad), max(bad)) if bad else None, sorted(set(bad))[:14]))
ring = []
for nm, P, gs in [('城墙整圈', J['wall'], [(g['x'], g['y'], g['face'], 2.6 if g['kind'] == 'main' else 1.95) for g in J['gates']])]+([('内城墙整圈', J['citadel']['poly'], [(*J['citadel']['gate_at'], J['citadel']['face'], 1.95)])] if J['citadel'] else []):
    L, u, S = line(P); bad = []
    for i in range(0, len(L), 2):
        if any(math.hypot(L[i][0]-x, L[i][1]-y) < 9 and abs((L[i][0]-x)*-math.sin(math.radians(f))+(L[i][1]-y)*math.cos(math.radians(f))) < pw for x, y, f, pw in gs): continue
        a = L[(i+3) % len(L)]-L[i-3]; a /= max(np.hypot(*a), 1e-6); q = np.array([a[1], -a[0]])
        if not any(T.ray_cast(Vector((L[i][0]+q[0]*k, L[i][1]+q[1]*k, 400)), Vector((0, 0, -1)), 800)[0] for k in (-1.2, -.6, 0, .6, 1.2)): bad.append([round(float(v), 1) for v in L[i]])   # 打不到墙顶 = 断口
    ring.append((nm, len(bad), bad[:6]))
print('GATES', n, out, ring, flush=True)
