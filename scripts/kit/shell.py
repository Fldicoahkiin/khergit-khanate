"""土坯壳体生成器：真实开洞、墙厚、女儿墙、收分、圆角、手抹起伏，以及供材质使用的磨损遮罩(wx)。"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
from planner.terrain import fbm

from planner.interior import offs_line

class Shell:
    def __init__(s, center=(0, 0), batter=.018, amp=.045, seed=0, bevel=.06, cell=.95, mat='M_Adobe', roof='M_RoofMud'):
        s.c = np.array(center, float); s.batter = batter; s.amp = amp; s.seed = seed; s.bevel = bevel; s.cell = cell; s.mat = mat; s.roof = roof; s.V = []; s.K = {}; s.F = []; s.M = []; s.T = []; s.mats = []; s.comps = []; s.z0 = 0; s.R = 6.; s.pl = None
    def vid(s, x, y, z):
        if s.pl is not None and abs(z-s.pl) < 2e-3: z = z+.11*math.sin(x*2.3+y*1.9+s.seed)*math.sin(x*.9-y*1.3+2.)+.05*math.sin(x*5.1+y*4.3)
        k = (round(x*500), round(y*500), round(z*500)); i = s.K.get(k)
        if i is None: i = s.K[k] = len(s.V); s.V.append((x, y, z))
        return i
    def f(s, pts, mat, top):
        ids = []; 
        for p in pts:
            i = s.vid(*p)
            if not ids or ids[-1] != i: ids.append(i)
        if len(ids) > 1 and ids[0] == ids[-1]: ids.pop()
        if len(set(ids)) < 3 or len(set(ids)) != len(ids): return
        if mat not in s.mats: s.mats.append(mat)
        s.F.append(ids); s.M.append(s.mats.index(mat)); s.T.append(top)
    def warp(s, x, y, z):
        k = 1-s.batter*np.maximum(z-s.z0, 0)/s.R; return s.c[0]+(x-s.c[0])*k, s.c[1]+(y-s.c[1])*k
    # —— 墙板 ——
    def cuts(s, a, b, ex, cell, soft=()):
        n = max(1, int(math.ceil((b-a)/cell))); base = [a+(b-a)*i/n for i in range(1, n)]; c = [a, b]+sorted(x for x in ex if a+.02 < x < b-.02); out = []
        for x in sorted(set(round(x, 4) for x in c)):
            if not out or x-out[-1] > .012: out.append(x)
        if out[-1] < round(b, 4): out[-1] = round(b, 4)
        for x in soft:                                     # 拱弧采样点: 与已有切线太近则合并, 避免极窄面片
            if a < x < b and min(abs(x-y) for y in out) > .11: out.append(x)
        for x in base:
            if min(abs(x-y) for y in out) > cell*.33: out.append(x)
        return sorted(out)
    def panel(s, p0, p1, z0, z1, opens=(), mat=None, top=None, plinth=None, inner=False, reveal=True, comps=True):
        s.pl = plinth if plinth is not None else s.pl; mat = mat or s.mat; top = z1 if top is None else top; p0 = np.array(p0[:2], float); p1 = np.array(p1[:2], float); d = p1-p0; L = np.linalg.norm(d); d = d/L; nr = np.array([d[1], -d[0]]); ux = []; us_ = []; zx = [] if plinth is None else [plinth]; arcs = {}
        for i, o in enumerate(opens):
            u0, u1 = o['u']-o['w']/2, o['u']+o['w']/2; ux += [u0, u1]; zx += [o['z'], o['z']+o['h']]
            if o.get('arch'):
                r = o.get('rise', min(o['w']/2, o['h']*.6)); zs = o['z']+o['h']-r; zx.append(zs); m = max(4, int(o['w']/.28)); m += m % 2; th = np.linspace(math.pi, 0, m+1); us = o['u']+np.cos(th)*o['w']/2; pt = o.get('point', 0.); us_ += us[1:-1].tolist()
                arcs[i] = (us, zs, r, pt)
        U = s.cuts(0, L, ux, s.cell, us_); Z = s.cuts(z0, z1, zx, s.cell); P = lambda u, z, dp=0.: (*(p0+d*u-nr*dp), z)
        def arcz(i, u): us, zs, r, pt = arcs[i]; o = opens[i]; t = min(1, abs(u-o['u'])/(o['w']/2)); return zs+r*((1-t**2)**.5*(1-pt)+pt*(1-t)**.72)
        for a in range(len(U)-1):
            for b in range(len(Z)-1):
                um, zm = (U[a]+U[a+1])/2, (Z[b]+Z[b+1])/2; hit = None
                for i, o in enumerate(opens):
                    if abs(um-o['u']) < o['w']/2 and o['z'] < zm < o['z']+o['h']: hit = i; break
                mt = 'M_Stone_Base' if plinth is not None and zm < plinth else mat
                if hit is None: s.f([P(U[a], Z[b]), P(U[a+1], Z[b]), P(U[a+1], Z[b+1]), P(U[a], Z[b+1])], mt, top)
                elif hit in arcs and zm > arcs[hit][1]:
                    lo, hi = Z[b], Z[b+1]; za, zb = arcz(hit, U[a]), arcz(hit, U[a+1]); qa, qb = min(max(za, lo), hi), min(max(zb, lo), hi)
                    if qa < hi-1e-4 or qb < hi-1e-4: s.f([P(U[a], qa), P(U[a+1], qb), P(U[a+1], hi), P(U[a], hi)], mt, top)
        for i, o in enumerate(opens):
            dp = o.get('depth', .22); us = [u for u in U if o['u']-o['w']/2-1e-3 <= u <= o['u']+o['w']/2+1e-3]; zt = arcs[i][1] if i in arcs else o['z']+o['h']; zs = [z for z in Z if o['z']-1e-3 <= z <= zt+1e-3]; rm = o.get('rmat', mat)
            if reveal and dp > 0:
                nd = max(1, int(dp/1.4)); ds = [dp*k/nd for k in range(nd+1)]
                for q0, q1 in zip(ds[:-1], ds[1:]):
                    for a, b in zip(zs[:-1], zs[1:]): u = us[0]; s.f([P(u, a, q0), P(u, b, q0), P(u, b, q1), P(u, a, q1)], rm, top); u = us[-1]; s.f([P(u, a, q1), P(u, b, q1), P(u, b, q0), P(u, a, q0)], rm, top)
                    for a, b in zip(us[:-1], us[1:]):
                        za, zb = (arcz(i, a), arcz(i, b)) if i in arcs else (o['z']+o['h'],)*2; s.f([P(a, za, q0), P(b, zb, q0), P(b, zb, q1), P(a, za, q1)], rm, top)
                        if o['z'] > z0+.02 or o.get('sill'): s.f([P(a, o['z'], q1), P(b, o['z'], q1), P(b, o['z'], q0), P(a, o['z'], q0)], rm, top)
                if o.get('back'):                                          # 封底(壁龛)
                    for a, b in zip(us[:-1], us[1:]):
                        for c_, e in zip(zs[:-1], zs[1:]): s.f([P(a, c_, dp), P(b, c_, dp), P(b, e, dp), P(a, e, dp)], rm, top)
                        if i in arcs: s.f([P(a, zs[-1], dp), P(b, zs[-1], dp), P(b, arcz(i, b), dp), P(a, arcz(i, a), dp)], rm, top)
            if comps and o.get('fill') and o['fill'] != 'open': q = P(o['u'], o['z'], dp-o.get('proud', .03)); s.comps.append((o['fill'], q, math.degrees(math.atan2(d[1], d[0])), o))
        return d, nr, U
    # —— 体块 ——
    def prism(s, ring, z0, h, edges=None, ph=.45, t=.28, roof=True, plinth=None, mat=None):
        """ring 逆时针; edges[i]: dict(open=[], z0=起始高, wall=bool, par=bool)"""
        n = len(ring); E = [dict(e) if e else {} for e in (edges or [{}]*n)]; ts = [t if (e.get('wall', True) and e.get('par', True) and ph > 0) else 0. for e in E]; inn, N, D = offs_line(ring, ts); loop = []
        for i, e in enumerate(E):
            a, b = np.array(ring[i][:2], float), np.array(ring[(i+1) % n][:2], float); ia, ib = inn[i]; H = h+(ph if ts[i] else 0)
            if e.get('wall', True):
                _, _, U = s.panel(a, b, e.get('z0', z0), H, e.get('open', ()), mat, H, plinth if e.get('z0', z0) <= z0+.01 else None)
            else: U = [0., float(np.linalg.norm(b-a))]
            L = U[-1]; pi = [ia+(ib-ia)*(u/L) for u in U]
            if ts[i]:
                po = [a+(b-a)*(u/L) for u in U]
                for k in range(len(U)-1):
                    s.f([(*po[k], H), (*po[k+1], H), (*pi[k+1], H), (*pi[k], H)], mat or s.mat, H); s.f([(*pi[k], h), (*pi[k], H), (*pi[k+1], H), (*pi[k+1], h)], mat or s.mat, H)
            for q in pi:
                if not loop or np.linalg.norm(q-loop[-1]) > .004: loop.append(q)
        if np.linalg.norm(loop[0]-loop[-1]) < .004: loop.pop()
        if roof:
            tri = tessellate_polygon([[Vector((*q, 0)) for q in loop]]); 
            for a, b, c in tri:
                q = [loop[a], loop[b], loop[c]]; ar = (q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[1][1]-q[0][1])*(q[2][0]-q[0][0]); q = q if ar > 0 else q[::-1]; s.f([(*p, h) for p in q], s.roof if roof is True else roof, h+99)
        return loop
    def hall(s, ring, t, z0, h, opens, ph=.5, plinth=None, floor='M_Flagstone', ceil='M_Reed', inner='M_Inner', roof=True):
        """厚墙大厅: 内外双面墙, 洞口贯通, 带内部空间。opens[i]=该边开口(以外边 u 计)"""
        n = len(ring); inn, N, D = offs_line(ring, [t]*n)
        s.prism(ring, z0, h, [dict(open=[dict(o, depth=t) for o in opens[i]]) for i in range(n)], ph=ph, plinth=plinth, roof=roof)
        for i in range(n):
            ia, ib = inn[i]; a = np.array(ring[i][:2], float); L = np.linalg.norm(ib-ia); u0 = (ia-a)@D[i]; oo = [dict(o, u=L-(o['u']-u0), depth=0, fill=None) for o in opens[i]]; s.panel(ib, ia, z0, h-.35, oo, inner, h+99, reveal=False, comps=False)
        pts = [q[0] for q in inn]
        for z, mt, up in ((z0+.03, floor, True), (h-.35, ceil, False)):
            for tri in tessellate_polygon([[Vector((*q, 0)) for q in pts]]):
                q = [pts[k] for k in tri]; ar = (q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[1][1]-q[0][1])*(q[2][0]-q[0][0]); q = q if (ar > 0) == up else q[::-1]; s.f([(*p, z) for p in q], mt, h+99)
        return inn
    def room(s, ring, t, zc, opens, floor='M_Adobe', ceil='M_Reed', inner='M_Inner', niches=(), sufa=None, box=None, passes=()):
        """民居室内: 只加内墙、地面、顶棚和土炕, 外墙由 prism 负责。opens[i]=外边 i 上贯通的洞口(以外边 u 计); niches=[(边, 内墙 u, z)]"""
        n = len(ring); inn, N, D = offs_line(ring, [t]*n)
        if box: q = [np.array(p, float) for p in box['inner']]; inn = [(q[k], q[(k+1) % 4]) for k in range(4)]; n = 4
        for i in range(n):
            ia, ib = inn[i]; L = np.linalg.norm(ib-ia)
            if box: oo = [dict(o, u=L-box['u'], depth=0, fill=None) for o in opens] if i == 0 else []
            else: a = np.array(ring[i][:2], float); u0 = (ia-a)@D[i]; oo = [dict(o, u=L-(o['u']-u0), depth=0, fill=None) for o in opens[i]]
            oo += [dict(u=L-q[1], w=.5, z=q[2], h=.62, arch=True, rise=.2, depth=min(.17, t*.5), back=True, fill=None, rmat=inner, sill=True) for q in niches if q[0] == i]      # 壁龛
            oo += [dict(u=L-u, w=.95, z=.0, h=2.02, arch=True, rise=.28, depth=gap, fill=None, rmat=inner, sill=True) for _, e, u, gap in passes if e == i]                    # 通隔壁的内门
            s.panel(ib, ia, -.02, zc, oo, inner, 199, comps=False)
        from shapely.geometry import Polygon
        g = Polygon([q[0] for q in inn]).buffer(.10, join_style=2); pts = [np.array(q) for q in g.exterior.coords[:-1]][::1 if g.exterior.is_ccw else -1]; s.flat(pts, .02, floor, True); s.flat(pts, zc, ceil, False)      # 地面和顶棚伸进墙里, 墙面起伏时不漏缝
        if sufa:
            p = [np.array(q, float) for q in sufa['poly']]
            for a, b in zip(p, p[1:]+p[:1]): (s.panel(a, b, 0., sufa['h'], (), 'M_Adobe_Fine', 199, reveal=False, comps=False) if np.linalg.norm(b-a) > .04 else None)
            s.flat(p, sufa['h'], 'M_Adobe_Fine', True)
    def flat(s, pts, z, mat, up):
        for tri in tessellate_polygon([[Vector((*q, 0)) for q in pts]]):
            q = [pts[k] for k in tri]; ar = (q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[1][1]-q[0][1])*(q[2][0]-q[0][0]); q = q if (ar > 0) == up else q[::-1]; s.f([(*p, z) for p in q], mat, 199)
    # —— 收尾 ——
    def finish(s, name, getmat, hf=None, M=None, ground=0., col=None):
        bm = bmesh.new(); vs = [bm.verts.new(v) for v in s.V]; bm.verts.ensure_lookup_table(); lt = bm.faces.layers.float.new('rt')
        for ids, m, t in zip(s.F, s.M, s.T):
            try: f = bm.faces.new([vs[i] for i in ids])
            except ValueError: continue
            f.material_index = m; f[lt] = t; f.smooth = True
        loose = [v for v in bm.verts if not v.link_faces]; [bm.verts.remove(v) for v in loose]; bm.normal_update()
        if s.bevel:
            E = [e for e in bm.edges if len(e.link_faces) == 2 and e.link_faces[0].normal.dot(e.link_faces[1].normal) < .72 and e.calc_length() > .09]; bmesh.ops.bevel(bm, geom=E, offset=s.bevel, segments=2, profile=.6, affect='EDGES', clamp_overlap=False, material=-1)
        bm.normal_update(); bm.verts.index_update(); n = len(bm.verts); P = np.empty((n, 3)); Nn = np.empty((n, 3)); calm = np.ones(n); top = np.full(n, -99.); wear = np.zeros(n); wall = np.zeros(n, bool)
        for i, v in enumerate(bm.verts):
            P[i] = v.co; nn = v.normal; Nn[i] = nn; md = 1
            for f in v.link_faces:
                t = f[lt]
                if t < 90: top[i] = max(top[i], t)
                if t > 190: calm[i] = .3
                md = min(md, nn.dot(f.normal))
            wear[i] = min(1, (1-md)*3.2)
        x, y, z = P.T; n1 = fbm(x*.42+z*.31+s.seed*7.1, y*.42-z*.27+s.seed*3.3, 5, 3); n2 = fbm(x*1.5+z*1.1, y*1.5-z*1.3+s.seed, 11, 3); dd = (n1*s.amp*1.7+n2*s.amp*.55)*(np.abs(Nn[:, 2]) < .8)+n2*s.amp*.4*(np.abs(Nn[:, 2]) >= .8); dd = dd*calm
        wx, wy = s.warp(x, y, z); Q = np.c_[wx+Nn[:, 0]*dd, wy+Nn[:, 1]*dd, z+Nn[:, 2]*dd]; 
        W = np.array(M) if M is not None else np.eye(4); G = Q@W[:3, :3].T+W[:3, 3]; gz = hf.sample(G[:, 0], G[:, 1]) if hf is not None else ground; base = np.clip(1-(G[:, 2]-gz)/1.35, 0, 1); tp = np.where(top > -90, np.clip(1-(top-z)/1.5, 0, 1), 0)
        for i, v in enumerate(bm.verts): v.co = Q[i]
        # UV: 按面法线展开, 单位米; 水平面用 xy
        uvl = bm.loops.layers.uv.new('UVMap'); 
        for f in bm.faces:
            nx, ny, nz = f.normal; h = math.hypot(nx, ny)
            if h < .55:
                for l in f.loops: c = l.vert.co; l[uvl].uv = (c.x, c.y)
            else:
                a = round(math.atan2(ny, nx)/.12)*.12; tx, ty = -math.sin(a), math.cos(a)
                for l in f.loops: c = l.vert.co; l[uvl].uv = (c.x*tx+c.y*ty+a*3.7, c.z)
        me = bpy.data.meshes.new(name); bm.faces.layers.float.remove(lt); bm.to_mesh(me); bm.free()
        for m in s.mats: me.materials.append(getmat(m))
        a = me.color_attributes.new(name='wx', type='FLOAT_COLOR', domain='POINT'); a.data.foreach_set('color', np.c_[base, tp, wear, np.ones(n)].astype(np.float32).ravel()); me.set_sharp_from_angle(angle=math.radians(50)); return me
