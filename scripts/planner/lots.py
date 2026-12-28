"""街区切分与户型生成。输入街区多边形，输出地块与每户的体块(room)、立面分类、门窗。"""
import math, random
import numpy as np
from shapely.geometry import Polygon, MultiPolygon, LineString, Point, box
from shapely.ops import unary_union, split
from shapely import affinity
from shapely.strtree import STRtree

_SB = {}
def sbuf(st, r):
    """街道缓冲区缓存 + 预处理, 避免逐户重算"""
    k = (id(st), r)
    if k not in _SB: from shapely.prepared import prep; _SB[k] = prep(st.buffer(r))
    return _SB[k]
def sdiff(a, b):
    from shapely import set_precision
    try: return a.difference(b)
    except Exception: return set_precision(a.buffer(0), .002).difference(set_precision(b.buffer(0), .002))
def polys(g):
    if g.is_empty: return []
    if g.geom_type == 'Polygon': return [g]
    return [p for p in getattr(g, 'geoms', []) if p.geom_type == 'Polygon' and p.area > .05]

def obb(p):
    c = list(p.minimum_rotated_rectangle.exterior.coords)[:4]
    a = math.dist(c[0], c[1]); b = math.dist(c[1], c[2])
    if a >= b: return a, b, math.atan2(c[1][1]-c[0][1], c[1][0]-c[0][0])
    return b, a, math.atan2(c[2][1]-c[1][1], c[2][0]-c[1][0])

def subdivide(block, target, rng, alley=2.6, alley_area=760):
    """递归切分。大街区之间留出巷道，小块之间为共用界墙。"""
    out = []; stack = [(block, 0)]
    while stack:
        p, depth = stack.pop()
        if p.area < 28: continue
        L, W, ang = obb(p); tgt = target(p.centroid.x, p.centroid.y)*rng.uniform(.75, 1.35)
        if p.area <= tgt or L < 8.5: out.append(p); continue
        c = p.minimum_rotated_rectangle.centroid; s = rng.uniform(-.12, .12)*L
        cx = c.x+math.cos(ang)*s; cy = c.y+math.sin(ang)*s; a2 = ang+math.pi/2+rng.uniform(-.12, .12)
        ln = LineString([(cx-math.cos(a2)*400, cy-math.sin(a2)*400), (cx+math.cos(a2)*400, cy+math.sin(a2)*400)])
        if p.area > alley_area:
            parts = polys(p.difference(ln.buffer(rng.uniform(.8, 1.2)*alley/2, cap_style=2)))
        else: parts = polys(split(p, ln))
        if len(parts) < 2: out.append(p); continue
        stack += [(q, depth+1) for q in parts]
    return out

def clean(p, tol=.25):
    q = p.simplify(tol).buffer(0)
    q = max(polys(q), key=lambda a: a.area) if polys(q) else p
    c = list(q.exterior.coords)[:-1]
    if not q.exterior.is_ccw: c = c[::-1]
    # 去掉过短边与几乎共线点
    ch = True
    while ch and len(c) > 3:
        ch = False
        for i in range(len(c)):
            a, b, d = c[i-1], c[i], c[(i+1) % len(c)]
            v1 = (b[0]-a[0], b[1]-a[1]); v2 = (d[0]-b[0], d[1]-b[1]); l1 = math.hypot(*v1); l2 = math.hypot(*v2)
            if l1 < .35 or abs(v1[0]*v2[1]-v1[1]*v2[0]) < .03*l1*l2: c.pop(i); ch = True; break
    r = Polygon(c)
    if not r.is_valid: r = max(polys(r.buffer(0)) or [p], key=lambda a: a.area)
    return r

def is_open(p, r): return not p.buffer(-r).is_empty

def make_house(lot, street, rng, kind, hid):
    """返回 dict(rooms=[...], court=poly|None)。street 为街道+巷道的可通行区域。"""
    lot = clean(lot.buffer(-.06, join_style=2), .3)
    if lot.area < 24 or not is_open(lot, 2.0): return None
    c = list(lot.exterior.coords)[:-1]; n = len(c)
    # 临街边
    best = None
    st = sbuf(street, 1.3)
    for i in range(n):
        a, b = c[i], c[(i+1) % n]; L = math.dist(a, b)
        if L < 2.6: continue
        nx, ny = (b[1]-a[1])/L, -(b[0]-a[0])/L; hit = 0
        for t in (.25, .5, .75):
            q = Point(a[0]+(b[0]-a[0])*t+nx*.8, a[1]+(b[1]-a[1])*t+ny*.8); hit += st.contains(q)
        sc = L*hit
        if hit >= 2 and (best is None or sc > best[0]): best = (sc, a, b, L, nx, ny)
    if best is None: return None
    _, a, b, L, nx, ny = best; ux, uy = (b[0]-a[0])/L, (b[1]-a[1])/L; vx, vy = -nx, -ny
    def loc(p): return ((p[0]-a[0])*ux+(p[1]-a[1])*uy, (p[0]-a[0])*vx+(p[1]-a[1])*vy)
    lc = [loc(p) for p in c]; u0, u1 = min(p[0] for p in lc), max(p[0] for p in lc); D = max(p[1] for p in lc)
    def strip(ua, ub, va, vb):
        pts = [(ua, va), (ub, va), (ub, vb), (ua, vb)]
        return Polygon([(a[0]+p[0]*ux+p[1]*vx, a[1]+p[0]*uy+p[1]*vy) for p in pts])
    h1 = rng.uniform(3.1, 3.9)*(1.12 if kind in ('rich', 'noble') else 1); h2 = h1+rng.uniform(2.7, 3.2)*(1.1 if kind in ('rich', 'noble') else 1)
    W = u1-u0; rooms = []; court = None; BIG = 200
    A = lot.area
    if A > 105 and D > 9.5 and W > 8:
        d1 = min(rng.uniform(4.0, 5.2), D*.42); d2 = min(rng.uniform(3.8, 4.8), D*.36); w1 = min(rng.uniform(3.4, 4.6), W*.36); w2 = min(rng.uniform(3.2, 4.2), W*.32)
        side = rng.random() < .5
        front = lot.intersection(strip(-BIG, BIG, -1, d1)); back = lot.intersection(strip(-BIG, BIG, D-d2, D+BIG))
        rest = lot.difference(front).difference(back)
        both = A > 210 and rng.random() < .55
        s1 = rest.intersection(strip(-BIG, u0+w1, -1, BIG)) if side or both else Polygon()
        s2 = rest.intersection(strip(u1-w2, BIG, -1, BIG)) if (not side) or both else Polygon()
        cp = rest.difference(s1).difference(s2)
        # 前翼：可能只占一段，另一段是院墙与院门
        full = kind == 'shop' or rng.random() < .55
        cut = rng.uniform(.42, .62)*W+u0
        def add(g, h, tag):
            for q in polys(g):
                if is_open(q, .9): rooms.append([q, h, tag])
        if full: 
            up = rng.random()
            fa = front.intersection(strip(-BIG, cut, -1, BIG)); fb = front.difference(fa)
            two = kind in ('rich', 'noble', 'shop') and up < .75 or up < .38
            if two and rng.random() < .5: fa, fb = fb, fa
            add(fa, h2 if two else h1, 'front'); add(fb, h1, 'front')
        else:
            fa = front.intersection(strip(-BIG, cut, -1, BIG)) if side else front.intersection(strip(cut, BIG, -1, BIG))
            add(fa, h2 if rng.random() < .4 else h1, 'front'); cp = unary_union([cp, front.difference(fa)])
        up = rng.random()
        ba = back.intersection(strip(-BIG, u0+W*rng.uniform(.4, .65), -1, BIG)); bb = back.difference(ba)
        if rng.random() < .5: ba, bb = bb, ba
        add(ba, h2+rng.uniform(-.2, .3) if up < (.75 if kind in ('rich', 'noble') else .4) else h1+rng.uniform(-.1, .4), 'back'); add(bb, h1+rng.uniform(-.3, .3), 'back')
        add(s1, h1-rng.uniform(.1, .7), 'side'); add(s2, h1-rng.uniform(.1, .7), 'side')
        cps = [q for q in polys(cp.buffer(-.02)) if q.area > 9]
        court = max(cps, key=lambda q: q.area) if cps else None
        # 院墙：院子直接临外的边
        if court is not None:
            allr = unary_union([r[0] for r in rooms])
            ring = sdiff(sdiff(lot, lot.buffer(-.42, join_style=2)), allr.buffer(.01))
            wh = rng.uniform(2.45, 2.8)
            for q in polys(ring):
                if q.area > .5: rooms.append([q, wh, 'wall'])
    else:
        two = rng.random() < (.5 if kind in ('shop', 'rich', 'noble') else .33)
        if W > 6.5 and rng.random() < .8:
            cut = u0+W*rng.uniform(.4, .62); g1 = lot.intersection(strip(-BIG, cut, -5, BIG)); g2 = lot.difference(g1)
            if rng.random() < .5: g1, g2 = g2, g1
            for g, h in ((g1, h2 if two else h1), (g2, h1+rng.uniform(-.5, .3))):
                for q in polys(g):
                    if is_open(q, .9): rooms.append([q, h, 'front'])
        else: rooms.append([lot, h2 if two else h1+rng.uniform(-.3, .5), 'front'])
    q5 = lambda v: round(v*20)/20
    rooms = [[r[0], q5(r[1]), r[2]] for r in rooms if r[0].area > .4]; h1 = q5(h1)
    if not rooms: return None
    return dict(id=hid, kind=kind, lot=lot, rooms=rooms, court=court, h1=h1, front=(a, b), n=(nx, ny))

def node_edges(house, street, rng):
    """把每个体块的外环按邻接关系打断并分类：street / party / court / roof(高出邻屋) / hidden"""
    rooms = house['rooms']; out = []
    P = [clean(r[0], .02) if r[2] != 'wall' else Polygon(list(r[0].exterior.coords)) for r in rooms]
    P = [p if p.exterior.is_ccw else Polygon(list(p.exterior.coords)[::-1]) for p in P]
    allpts = [q for p in P for q in list(p.exterior.coords)[:-1]]
    lot = house['lot']; court = house['court']; st = sbuf(street, 1.6)
    for i, p in enumerate(P):
        c = list(p.exterior.coords)[:-1]; ring = []
        for k in range(len(c)):
            a, b = c[k], c[(k+1) % len(c)]; L = math.dist(a, b); ring.append(a)
            if L < .05: continue
            ts = []
            for q in allpts:
                t = ((q[0]-a[0])*(b[0]-a[0])+(q[1]-a[1])*(b[1]-a[1]))/L/L
                if .25/L < t < 1-.25/L:
                    d = math.hypot(a[0]+(b[0]-a[0])*t-q[0], a[1]+(b[1]-a[1])*t-q[1])
                    if d < .05: ts.append(t)
            last = 0
            for t in sorted(ts):
                if t-last > .2/L: ring.append((a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)); last = t
        rr = []
        for q in ring:                                    # 去除零长边
            if not rr or math.dist(q, rr[-1]) > .03: rr.append(q)
        while len(rr) > 3 and math.dist(rr[0], rr[-1]) <= .03: rr.pop()
        ring = rr; edges = []; h = rooms[i][1]
        for k in range(len(ring)):
            a, b = ring[k], ring[(k+1) % len(ring)]; L = max(math.dist(a, b), 1e-6)
            m = Point((a[0]+b[0])/2+(b[1]-a[1])/L*.12, (a[1]+b[1])/2-(b[0]-a[0])/L*.12)
            kind = None; zl = None
            for j, q in enumerate(P):
                if j != i and q.contains(m):
                    hj = rooms[j][1]
                    if hj >= h-.05: kind, zl = 'hidden', hj
                    else: kind, zl = 'roof', hj
                    if rooms[j][2] == 'wall' and kind == 'roof': kind = 'court' if not st.contains(Point(m.x+(b[1]-a[1])/L, m.y-(b[0]-a[0])/L)) else 'party'; zl = None
                    break
            if kind is None:
                far = Point((a[0]+b[0])/2+(b[1]-a[1])/L*.9, (a[1]+b[1])/2-(b[0]-a[0])/L*.9)
                if lot.contains(m) : kind = 'court'
                elif st.contains(far): kind = 'street'
                else: kind = 'party'
            edges.append(dict(kind=kind, zl=zl))
        out.append(dict(ring=[(round(x, 3), round(y, 3)) for x, y in ring], h=round(h, 3), tag=rooms[i][2], edges=edges))
    return out
