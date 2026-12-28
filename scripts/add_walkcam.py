"""把验证得到的可走路线做成漫游相机(关键帧动画)。 blender -b <City>.blend -P add_walkcam.py -- <city>"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT+'/scripts'); from scipy_free import gauss1d
from walk_geom import Geom
city = sys.argv[sys.argv.index('--')+1]; sc = bpy.context.scene; P = np.array(json.load(open(f'{ROOT}/plan/{city}_route.json')), float)
s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]; n = int(s[-1]/.4); u = np.linspace(0, s[-1], n); Q = np.c_[[np.interp(u, s, P[:, i]) for i in range(3)]].T; Q = np.c_[gauss1d(Q[:, 0], 2.2, False), gauss1d(Q[:, 1], 2.2, False), gauss1d(Q[:, 2], 3.0, False)]

def avoid(Q, want=.42, half=3., du=.2, dw=.1, levels=(.85, 1.25, 1.68)):
    """平滑后的路径会贴近凉棚立柱、货摊之类的物件。以原路线为中线, 在左右 half 米内列候选位置, 逐格测膝上/胸口/视线三个高度
    到真实网格的距离和脚下高度, 再用动态规划选一条整体代价最小、平滑的线。没有障碍的路段保持原样。"""
    G = Geom(sc); n = len(Q); t = np.arange(0, n-1+1e-6, du/.4); C = np.c_[[np.interp(t, range(n), Q[:, k]) for k in range(3)]].T; m = len(C)
    g = np.gradient(np.c_[gauss1d(C[:, 0], 3, False), gauss1d(C[:, 1], 3, False)], axis=0); g /= np.linalg.norm(g, axis=1)[:, None]+1e-9; N = np.c_[-g[:, 1], g[:, 0]]
    O = np.round(np.arange(-half, half+dw/2, dw), 3); c0 = len(O)//2
    def cost(i, o):
        b = np.array([*(C[i, :2]+N[i]*o), C[i, 2]]); r = want
        for z in levels:
            p = b+[0, 0, z]
            for k in G.near_ids(p, p, r): r = min(r, G.closest(k, p)[1])
        e = b+[0, 0, 1.68]; h = G.ground(e)[0]
        return (400 if r < .12 else 60 if r < .24 else 0)+120*(want-r)**2/want+(80 if not 1.33 < h < 2.05 else 0)
    base = np.array([cost(i, 0) for i in range(m)]); hot = np.convolve(base > .6, np.ones(61), 'same') > 0          # 问题点前后各 6 m 才展开候选
    E = np.full((m, len(O)), 1e6); E[:, c0] = base
    for i in np.where(hot)[0]:
        for j, o in enumerate(O): E[i, j] = cost(i, o) if j != c0 else base[i]
    E += .15*O**2; lam = 25.; A = E[0].copy(); B = np.zeros((m, len(O)), int); K = np.arange(-2, 3)                       # 每 .2 m 最多横移 .2 m
    for i in range(1, m):
        L = np.stack([np.r_[np.full(max(0, k), 1e9), A[max(0, -k):len(O)-max(0, k)], np.full(max(0, -k), 1e9)]+lam*(k*dw)**2 for k in K]); b = L.argmin(0); B[i] = np.arange(len(O))-K[b]; A = L[b, range(len(O))]+E[i]
    j = int(A.argmin()); J = np.zeros(m, int)
    for i in range(m-1, -1, -1): J[i] = j; j = B[i, j]
    off = gauss1d(O[J], 2., False); R = C.copy(); R[:, :2] += N*off[:, None]
    print('AVOID 问题点', int((base > 60).sum()), '->', int((E[range(m), J] > 60).sum()), '最大横移', round(float(np.abs(off).max()), 2), 'm, 改动路段', round(float((np.abs(off) > .05).mean()*100), 1), '%', flush=True)
    return np.c_[[np.interp(range(n), t, R[:, k]) for k in range(3)]].T
Q = avoid(Q)
old = bpy.data.objects.get('CAM_00_漫游')
if old: bpy.data.objects.remove(old)
cd = bpy.data.cameras.new('CAM_00_漫游'); cd.lens = 24; cd.clip_start = .08; cd.clip_end = 20000; o = bpy.data.objects.new('CAM_00_漫游', cd); next(c for c in bpy.data.collections if c.name.startswith('09_')).objects.link(o); o.rotation_mode = 'QUATERNION'
fps = 24; v = 2.6; step = 6; T = u[-1]/v*fps; q0 = None
for k in np.arange(0, T, step):
    d = k/fps*v; i = np.interp(d, u, range(n)); f = lambda t: np.array([np.interp(t, range(n), Q[:, j]) for j in range(3)]); p = f(i); a = f(min(n-1, i+13)); 
    if i > n-3: break
    dv = Vector((a[0]-p[0], a[1]-p[1], (a[2]-p[2])*.55+.12)); q = dv.to_track_quat('-Z', 'Y') if math.hypot(dv.x, dv.y) > .8 else q0; th = 0 if q0 is None else math.degrees(2*math.acos(min(1, abs(q0.dot(q))))); q1 = q if q0 is None else q0.slerp(q, min(.42, 22/max(th, 1))); q1 = -q1 if q0 is not None and q0.dot(q1) < 0 else q1; q0 = q1; fr = int(k)+1; o.location = (p[0], p[1], p[2]+1.68); o.rotation_quaternion = q0; o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_quaternion', frame=fr)
rc = bpy.data.objects.get('漫游路线'); rc and bpy.data.objects.remove(rc); sc.frame_start = 1; sc.frame_end = fr; sc.render.fps = fps; pts = bpy.data.curves.new('漫游路线', 'CURVE'); pts.dimensions = '3D'; sp = pts.splines.new('POLY'); m = Q[::3]; sp.points.add(len(m)-1); [setattr(sp.points[i], 'co', (*p[:2], p[2]+.15, 1)) for i, p in enumerate(m)]; oc = bpy.data.objects.new('漫游路线', pts); o.users_collection[0].objects.link(oc); oc.hide_render = True
bpy.ops.wm.save_mainfile(compress=True); print('WALKCAM', city, 'frames', fr, 'length', round(float(u[-1])))
