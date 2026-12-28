"""轻量网格构造器：所有构件都用它拼装，UV 以米为单位随构件纹理方向展开。"""
import bpy, math, random
import numpy as np
from mathutils import Matrix, Vector
V = lambda *a: np.array(a if len(a) > 1 else a[0], float)
def unit(v): v = np.asarray(v, float); return v/(np.linalg.norm(v)+1e-12)

class Mesher:
    def __init__(s, seed=0): s.v = []; s.f = []; s.uv = []; s.m = []; s.sm = []; s.mats = []; s.rng = random.Random(seed); s.col = {}
    def mat(s, n):
        if n not in s.mats: s.mats.append(n)
        return s.mats.index(n)
    def face(s, idx, uv, mat, smooth=False): s.f.append(tuple(idx)); s.uv.append(uv); s.m.append(s.mat(mat)); s.sm.append(smooth)
    def add(s, pts): i = len(s.v); s.v += [tuple(p) for p in pts]; return i
    # —— 基元 ——
    def loft(s, rings, mat, caps=True, smooth=True, us=None, closed=True, uoff=None):
        """rings: [N×3]*K；u 沿放样方向(木纹向)，v 沿周长。"""
        rings = [np.asarray(r, float) for r in rings]; n = len(rings[0]); b = [s.add(r) for r in rings]; o = (s.rng.random()*7, s.rng.random()*7) if uoff is None else uoff
        per = np.r_[0, np.cumsum(np.linalg.norm(np.roll(rings[0], -1, 0)-rings[0], axis=1))]; mid = [r.mean(0) for r in rings]
        L = np.r_[0, np.cumsum([max(np.linalg.norm(mid[i+1]-mid[i]), np.linalg.norm(rings[i+1]-rings[i], axis=1).mean() if n < 12 else 0) for i in range(len(rings)-1)])] if us is None else us
        dv = np.abs(mid[-1]-mid[0]); swap = (dv.max() < .02 and n < 12 and mat.startswith('M_Stone')) or mat.startswith(('M_Stone', 'M_Brick', 'M_Rammed', 'M_Adobe', 'M_Clay', 'M_Flag', 'M_Sack')) and dv[2] >= max(dv[0], dv[1])
        for k in range(len(rings)-1):
            for i in range(n if closed else n-1):
                j = (i+1) % n; q = [(L[k]+o[0], per[i]+o[1]), (L[k]+o[0], per[i+1]+o[1]), (L[k+1]+o[0], per[i+1]+o[1]), (L[k+1]+o[0], per[i]+o[1])]
                s.face((b[k]+i, b[k]+j, b[k+1]+j, b[k+1]+i), [(y, x) for x, y in q] if swap else q, mat, smooth)
        if caps:
            for k, rev in ((0, True), (len(rings)-1, False)):
                r = rings[k]; c = r.mean(0); e1 = unit(r[0]-c); nrm = np.cross(r[1]-r[0], r[2]-r[0]) if n > 2 else V(0, 0, 1); e2 = unit(np.cross(unit(nrm), e1)); q = [((p-c)@e1+o[0], (p-c)@e2+o[1]) for p in r]
                idx = [b[k]+i for i in range(n)]
                if rev: idx = idx[::-1]; q = q[::-1]
                s.face(idx, q, mat, False)
        return b
    def beam(s, p0, p1, w, h=None, mat='M_Wood_Beam', up=(0, 0, 1), cham=.12, taper=1., wob=0., seg=1):
        """带倒角的方料，w 为水平宽，h 为高。"""
        p0, p1 = V(p0), V(p1); h = h or w; d = unit(p1-p0); up = V(up)
        if abs(d@unit(up)) > .98: up = V(1, 0, 0) if abs(d[0]) < .9 else V(0, 1, 0)
        x = unit(np.cross(d, up)); y = np.cross(x, d); c = min(w, h)*cham; a, b = w/2, h/2
        prof = [(a, -b+c), (a, b-c), (a-c, b), (-a+c, b), (-a, b-c), (-a, -b+c), (-a+c, -b), (a-c, -b)]; R = []
        for k in range(seg+1):
            t = k/seg; q = p0+(p1-p0)*t; sc = 1+(taper-1)*t
            if wob and 0 < k < seg: q = q+x*s.rng.uniform(-wob, wob)+y*s.rng.uniform(-wob, wob)
            R.append([q+x*u*sc+y*v*sc for u, v in prof])
        s.loft(R, mat, smooth=False)
    def box(s, c, sz, mat='M_Wood_Plank', rz=0, cham=.06, axis=0):
        c = V(c); r = math.radians(rz); e = [V(math.cos(r), math.sin(r), 0), V(-math.sin(r), math.cos(r), 0), V(0, 0, 1)]; a = e[axis]*sz[axis]/2
        if axis == 0: s.beam(c-a, c+a, sz[1], sz[2], mat, cham=cham)
        elif axis == 1: s.beam(c-a, c+a, sz[0], sz[2], mat, cham=cham)
        else: s.beam(c-a, c+a, sz[0], sz[1], mat, up=e[1], cham=cham)
    def cyl(s, p0, p1, r0, r1=None, n=10, mat='M_Log', caps=True, smooth=True, seg=1, wob=0., rj=0.):
        p0, p1 = V(p0), V(p1); r1 = r0 if r1 is None else r1; d = unit(p1-p0); up = V(0, 0, 1) if abs(d[2]) < .9 else V(1, 0, 0); x = unit(np.cross(d, up)); y = np.cross(d, x); R = []
        for k in range(seg+1):
            t = k/seg; q = p0+(p1-p0)*t+(x*s.rng.uniform(-wob, wob)+y*s.rng.uniform(-wob, wob) if wob and 0 < k < seg else 0); r = (r0+(r1-r0)*t)*(1+s.rng.uniform(-rj, rj))
            R.append([q+x*r*math.cos(a)+y*r*math.sin(a) for a in np.linspace(0, math.tau, n, endpoint=False)])
        s.loft(R, mat, caps=caps, smooth=smooth)
    def tube(s, pts, r, mat='M_Rope', n=6, taper=None):
        P = [V(p) for p in pts]; R = []; x = None
        for k, p in enumerate(P):
            d = unit(P[min(k+1, len(P)-1)]-P[max(k-1, 0)])
            if x is None: x = unit(np.cross(d, V(0, 0, 1) if abs(d[2]) < .9 else V(1, 0, 0)))
            x = unit(x-d*(x@d)); y = np.cross(d, x); rr = r*(1 if taper is None else taper(k/(len(P)-1))); R.append([p+x*rr*math.cos(a)+y*rr*math.sin(a) for a in np.linspace(0, math.tau, n, endpoint=False)])
        s.loft(R, mat)
    def lathe(s, prof, n=20, mat='M_Terracotta', c=(0, 0, 0), smooth=True, squash=1., rj=0., caps=True):
        c = V(c); R = [[c+V(r*math.cos(a)*(1+s.rng.uniform(-rj, rj)), r*squash*math.sin(a), z) for a in np.linspace(0, math.tau, n, endpoint=False)] for r, z in prof]
        L = np.r_[0, np.cumsum([math.dist(prof[i], prof[i+1]) for i in range(len(prof)-1)])]; s.loft(R, mat, caps=caps, smooth=smooth, us=L)
    def sheet(s, fn, nu, nv, mat, uvsize=(1, 1), smooth=True, thick=0., uvoff=(0, 0)):
        """fn(u,v)->xyz，u,v∈[0,1]；uvsize 为贴图尺寸(米或 0-1)。"""
        def one(off, flip):
            P = [[V(fn(i/nu, j/nv)) for i in range(nu+1)] for j in range(nv+1)]
            if off:
                Q = [[None]*(nu+1) for _ in range(nv+1)]
                for j in range(nv+1):
                    for i in range(nu+1): a = P[j][min(i+1, nu)]-P[j][max(i-1, 0)]; b = P[min(j+1, nv)][i]-P[max(j-1, 0)][i]; Q[j][i] = P[j][i]-unit(np.cross(a, b))*off
                P = Q
            b0 = s.add([p for r in P for p in r])
            for j in range(nv):
                for i in range(nu):
                    a, b, c, d = b0+j*(nu+1)+i, b0+j*(nu+1)+i+1, b0+(j+1)*(nu+1)+i+1, b0+(j+1)*(nu+1)+i; q = [((i+x)/nu*uvsize[0]+uvoff[0], (j+y)/nv*uvsize[1]+uvoff[1]) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))]
                    if flip: s.face((d, c, b, a), q[::-1], mat, smooth)
                    else: s.face((a, b, c, d), q, mat, smooth)
            return b0
        a = one(0, False)
        if thick:
            b = one(thick, True); rim = [i for i in range(nu+1)]+[j*(nu+1)+nu for j in range(1, nv+1)]+[nv*(nu+1)+i for i in range(nu-1, -1, -1)]+[j*(nu+1) for j in range(nv-1, 0, -1)]
            for k in range(len(rim)): i, j = rim[k], rim[(k+1) % len(rim)]; s.face((a+j, a+i, b+i, b+j), [(0, 0), (.1, 0), (.1, thick), (0, thick)], mat, False)
    def blob(s, c, r, mat, n=12, m=8, jit=.06, flat=None, sq=2.0, uvs=1.):
        """软包(麻袋/毛团)：超椭球 + 抖动，可压平底部。"""
        c = V(c); R = []; ph = s.rng.random()*9
        f = lambda x: math.copysign(abs(x)**(2/sq), x)
        for j in range(m+1):
            t = -math.pi/2+math.pi*j/m; row = []
            for i in range(n):
                a = math.tau*i/n; k = 1+jit*math.sin(a*3+ph+t*2)+jit*.7*math.sin(a*5-ph*2+t*3); p = V(r[0]*f(math.cos(t))*f(math.cos(a))*k, r[1]*f(math.cos(t))*f(math.sin(a))*k, r[2]*f(math.sin(t))*(1+jit*.5*math.sin(a*2+ph)))
                if flat is not None: p[2] = max(p[2], -r[2]*flat)
                row.append(c+p)
            R.append(row)
        s.loft(R, mat, caps=False, us=[k*uvs*math.pi*max(r)/m for k in range(m+1)])
    def poly(s, pts, mat, uvs=None, smooth=False):
        P = [V(p) for p in pts]; b = s.add(P); e1 = unit(P[1]-P[0]); nn = unit(np.cross(P[1]-P[0], P[2]-P[0])); e2 = np.cross(nn, e1); s.face(range(b, b+len(P)), uvs or [((p-P[0])@e1, (p-P[0])@e2) for p in P], mat, smooth)
    def fuzz(s, f0, n, L=.22, mat='M_Straw', w=.0032, droop=.35):
        """在 f0 之后的面上长出草茎/毛束"""
        F = s.f[f0:]; A = []; 
        for f in F: P = [V(s.v[i]) for i in f]; A.append(np.linalg.norm(np.cross(P[1]-P[0], P[2]-P[0])))
        A = np.array(A); A = A/A.sum(); r = s.rng; ch = np.random.RandomState(r.randrange(1 << 30)).choice(len(F), n, p=A)
        for k in ch:
            P = [V(s.v[i]) for i in F[k]]; a, b = r.random(), r.random(); p = P[0]*(1-a)*(1-b)+P[1]*a*(1-b)+P[2 % len(P)]*a*b+P[-1]*(1-a)*b; nn = unit(np.cross(P[1]-P[0], P[2 % len(P)]-P[0])); d = unit(nn*.55+V(r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .7))); l = L*r.uniform(.5, 1.3); t = unit(np.cross(d, V(r.random(), r.random(), r.random())))*w; e = p+d*l; e[2] -= droop*l; q = p+d*l*.5; i = s.add([p-t, p+t, q+t*.8, e, q-t*.8]); u = r.random()*3; s.face((i, i+1, i+2, i+3, i+4), [(u, u), (u, u+.02), (u+l*.5, u+.02), (u+l, u+.01), (u+l*.5, u)], mat, True)
    def strand(s, pts, w, mat, side=None, col=None, taper=.25):
        """发束/毛束: 沿 pts 的渐细带状面"""
        P = [V(p) for p in pts]; n = len(P); d = unit(P[-1]-P[0]); t = V(side) if side is not None else unit(np.cross(d, V(s.rng.gauss(0, 1), s.rng.gauss(0, 1), s.rng.gauss(0, 1)))); L = []
        for i, p in enumerate(P): k = w*(1-(1-taper)*i/(n-1)); L += [p-t*k, p+t*k]
        b = s.add(L); u = s.rng.random()*3
        for i in range(n-1): s.face((b+2*i, b+2*i+1, b+2*i+3, b+2*i+2), [(u+i*.1, u), (u+i*.1, u+.02), (u+i*.1+.1, u+.02), (u+i*.1+.1, u)], mat, True)
        if col is not None: s.col[b] = np.tile(np.array(col, np.float32), (len(L), 1))
    def ico(s, c, r, mat, jit=.1, sq=(1, 1, 1)): s.blob(c, (r*sq[0], r*sq[1], r*sq[2]), mat, 8, 5, jit)
    def raw(s, v, f, mat, col=None, smooth=True, uvs=1.):
        b = s.add(v); k = s.mat(mat)
        for t in f.tolist(): s.f.append(tuple(i+b for i in t)); s.uv.append([(v[i][0]*uvs, v[i][2]*uvs) for i in t]); s.m.append(k); s.sm.append(smooth)
        if col is not None: s.col[b] = col
    # —— 组合 ——
    def merge(s, o, M=None, matmap=None):
        M = np.array(M if M is not None else np.eye(4), float); P = np.array(o.v) if o.v else np.zeros((0, 3)); P = P@M[:3, :3].T+M[:3, 3]; b = s.add(P); mm = [s.mat((matmap or {}).get(n, n)) for n in o.mats]; fl = np.linalg.det(M[:3, :3]) < 0
        for i0, arr in o.col.items(): s.col[b+i0] = arr
        for f, u, m, k in zip(o.f, o.uv, o.m, o.sm):
            f = [i+b for i in f]; u = list(u)
            if fl: f = f[::-1]; u = u[::-1]
            s.f.append(tuple(f)); s.uv.append(u); s.m.append(mm[m]); s.sm.append(k)
    def at(s, loc=(0, 0, 0), rz=0, sc=1., rx=0, ry=0): 
        sc = (sc,)*3 if np.isscalar(sc) else sc
        return np.array(Matrix.Translation(Vector(loc))@Matrix.Rotation(math.radians(rz), 4, 'Z')@Matrix.Rotation(math.radians(rx), 4, 'X')@Matrix.Rotation(math.radians(ry), 4, 'Y')@Matrix.Diagonal((*sc, 1)))
    def mesh(s, name, getmat):
        me = bpy.data.meshes.new(name); P = np.array(s.v, np.float32) if s.v else np.zeros((0, 3), np.float32); ln = np.array([len(f) for f in s.f], np.int32); lv = np.fromiter((i for f in s.f for i in f), np.int32)
        me.vertices.add(len(P)); me.vertices.foreach_set('co', P.ravel()); me.loops.add(len(lv)); me.loops.foreach_set('vertex_index', lv); me.polygons.add(len(ln))
        me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(ln)[:-1]].astype(np.int32)); me.polygons.foreach_set('loop_total', ln)
        uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.fromiter((x for f in s.uv for q in f for x in q), np.float32))
        for n in s.mats: me.materials.append(getmat(n))
        if s.col:
            a = me.color_attributes.new(name='wx', type='FLOAT_COLOR', domain='POINT'); q = np.zeros((len(P), 4), np.float32); q[:, 3] = 1
            for i0, arr in s.col.items(): q[i0:i0+len(arr), :arr.shape[1]] = arr
            a.data.foreach_set('color', q.ravel())
        me.polygons.foreach_set('material_index', np.array(s.m, np.int32)); me.polygons.foreach_set('use_smooth', np.array(s.sm, bool)); me.update(calc_edges=True); me.validate(); return me
