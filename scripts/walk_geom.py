"""漫游镜头用的几何查询: 按包围盒筛选、缓存 BVH。add_walkcam.py(避让)和 check_walkcam.py(检查)共用。"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
SKIP = ('草', '芦苇', '远山', '河面', '碎石', '马粪', '漫游')          # 植被散布与远景

class Geom:
    def __init__(s, sc):
        s.O = [o for o in sc.objects if o.type == 'MESH' and o.data and len(o.data.polygons) and not o.name.startswith(SKIP)]
        s.lo = np.empty((len(s.O), 3)); s.hi = s.lo.copy(); s.T = {}; s.M = {}
        for i, o in enumerate(s.O):
            b = np.c_[np.array(o.bound_box), np.ones(8)]@np.array(o.matrix_world).T
            s.lo[i], s.hi[i] = b[:, :3].min(0), b[:, :3].max(0)
    def name(s, i): return s.O[i].data.name.split('__')[0]
    def near_ids(s, a, b, r=0.): return np.where((s.lo <= np.maximum(a, b)+r).all(1) & (s.hi >= np.minimum(a, b)-r).all(1))[0]
    def tree(s, i):
        me = s.O[i].data
        if me.name_full not in s.T:
            v = np.empty(len(me.vertices)*3, np.float32); me.vertices.foreach_get('co', v)
            s.T[me.name_full] = BVHTree.FromPolygons(v.reshape(-1, 3).tolist(), [tuple(p.vertices) for p in me.polygons])
        if i not in s.M: s.M[i] = s.O[i].matrix_world.inverted()
        return s.T[me.name_full], s.M[i]
    def crosses(s, i, a, b):
        t, m = s.tree(i); p, q = m@Vector(a), m@Vector(b); d = q-p
        return t.ray_cast(p, d.normalized(), d.length)[0] is not None
    def closest(s, i, a):
        """物体 i 上离 a 最近的点(世界坐标)、距离、a 是否在小件物体的里面"""
        t, m = s.tree(i); l = m@Vector(a); h, n, _, _ = t.find_nearest(l)
        if h is None: return None, 9e9, False
        w = np.array(s.O[i].matrix_world@h); small = (s.hi[i]-s.lo[i]).max() < 5
        return w, float(np.linalg.norm(w-a)), small and (l-h).dot(n) < 0
    def ground(s, a, depth=4.):
        """a 正下方第一个面: (落差, 物体名)"""
        b = np.array(a)-[0, 0, depth]; best = (9., '空')
        for i in s.near_ids(np.array(a), b):
            t, m = s.tree(i); p, q = m@Vector(a), m@Vector(b); d = q-p; h = t.ray_cast(p, d.normalized(), d.length)[0]
            if h is not None: best = min(best, (float(a[2]-(s.O[i].matrix_world@h).z), s.name(i)))
        return best
