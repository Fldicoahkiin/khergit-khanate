"""城市规划主流程: python3 plan.py <city>  → plan/<city>.json / _height.npz / _masks.png / _debug.png"""
import sys, os, json, math, random, importlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union
from shapely.prepared import prep
from planner import terrain as T, lots as LT, dress as DR
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def catmull(pts, step=1.2, closed=True):
    P = np.array(pts, float); n = len(P); out = []
    for i in range(n if closed else n-1):
        p0, p1, p2, p3 = (P[(i+k-1) % n] for k in range(4)) if closed else (P[max(i-1, 0)], P[i], P[i+1], P[min(i+2, n-1)])
        m = max(2, int(np.linalg.norm(p2-p1)/.4))
        t = np.linspace(0, 1, m, endpoint=False)[:, None]; a = .5
        out.append(a*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t**2+(-p0+3*p1-3*p2+p3)*t**3))
    C = np.vstack(out)
    if closed: C = np.vstack([C, C[:1]])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; m = int(s[-1]/step)
    u = np.linspace(0, s[-1], m+1); return np.c_[np.interp(u, s, C[:, 0]), np.interp(u, s, C[:, 1])], u

def rect(at, face, w, d, grow=0):
    f = math.radians(face); fx, fy = math.cos(f), math.sin(f); rx, ry = -fy, fx
    x, y = at; w2, d2 = w/2+grow, d/2+grow
    return Polygon([(x+rx*a*w2+fx*b*d2, y+ry*a*w2+fy*b*d2) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]).buffer(0)

def main(city, doors=None):
    C = importlib.import_module('cities.'+city); rng = random.Random(C.SEED); np.random.seed(C.SEED)
    hf = T.HeightField(C.base)
    W0 = C.WALL if Polygon(C.WALL).exterior.is_ccw else C.WALL[::-1]
    wall, s = catmull(W0, 1.2); ring = Polygon(wall[:-1])
    # ---- 街道 / 开放空间 / 特殊建筑 ----
    streets = []; 
    for nm, pts, w, surf, zs in C.STREETS:
        P, _ = catmull(pts, 1.5, False); P = np.vstack([P, [pts[-1]]])
        streets.append(dict(name=nm, pts=P, w=w, surf=surf, zs=zs, ctrl=pts))
        if zs:
            _, t = T.dist_polyline(P[:, 0], P[:, 1], pts, True); z = np.interp(t, range(len(zs)), zs); streets[-1]['z'] = z
            hf.grade_street(P[::3].tolist()+[P[-1].tolist()], w, z[::3].tolist()+[z[-1]], blend=8)
    sgeo = unary_union([LineString(st['pts']).buffer(st['w']/2, cap_style=2, join_style=1) for st in streets])
    opens = [dict(o, g=Polygon(o['poly']).buffer(0)) for o in C.OPEN]; ogeo = unary_union([o['g'] for o in opens]) if opens else Polygon()
    def mask_of(g):
        n = hf.X.shape[0]; im = Image.new('1', (n, n)); d = ImageDraw.Draw(im)
        for p in LT.polys(g):
            d.polygon([((x+hf.R)/hf.res, (y+hf.R)/hf.res) for x, y in p.exterior.coords], fill=1)
        return np.array(im)
    for o in opens:                                       # 广场内平整(带微坡)
        if o.get('grade', True) and o['kind'] in ('plaza', 'hauz', 'horse', 'train'):
            m = mask_of(o['g'].buffer(1)); hf.blur_mask(m, 16)
    for o in opens:
        if 'level' in o: hf.flatten_mask(mask_of(o['g'].buffer(.8)), o['level'], 3.5)
    if getattr(C, 'CITADEL', None):
        cit = Polygon(C.CITADEL['poly']).buffer(0)
        for x, y, z in C.CITADEL['z']: hf.flatten_mask(mask_of(cit.buffer(-5)), z, 9.0)
    else: cit = Polygon()
    specials = []
    for sp in C.SPECIALS:
        g = rect(sp['at'], sp['face'], sp['w'], sp['d']); fz = hf.z(*sp['at']); f = math.radians(sp['face'])
        fr = (sp['at'][0]+math.cos(f)*sp['d']*.5, sp['at'][1]+math.sin(f)*sp['d']*.5)
        z = sp.get('z', max(hf.z(*fr), fz-.6)); hf.flatten_mask(mask_of(g.buffer(1.0)), z, 4.0)
        specials.append(dict(sp, z=round(z, 3), g=g, poly=[list(p) for p in g.exterior.coords][:4]))
    if streets and any(st['zs'] for st in streets):
        for st in streets:
            if st['zs']: hf.grade_street(st['pts'][::3].tolist()+[st['pts'][-1].tolist()], st['w'], st['z'][::3].tolist()+[st['z'][-1]], blend=3.5)
    spgeo = unary_union([sp['g'] for sp in specials]) if specials else Polygon()
    # ---- 地块 ----
    inner = ring.buffer(-7.4)
    citz = cit.buffer(4.2) if not cit.is_empty else Polygon()
    free = inner.difference(sgeo).difference(ogeo).difference(spgeo.buffer(1.7, join_style=2)).difference(citz)
    front = []                                            # 大型建筑门前通道: 直通最近街道/广场
    for sp in specials:
        if sp.get('outside') or (not cit.is_empty and cit.contains(Point(sp['at']))): continue
        f = math.radians(sp['face']); fx, fy = math.cos(f), math.sin(f); a = (sp['at'][0]+fx*sp['d']/2, sp['at'][1]+fy*sp['d']/2); seg = LineString([a, (a[0]+fx*18, a[1]+fy*18)]); hit = seg.intersection(sgeo.union(ogeo)); L = 18 if hit.is_empty else Point(a).distance(hit)+1
        if hit.is_empty: print('  ! 门前无街', sp['name'])
        front.append(LineString([a, (a[0]+fx*min(L, 18), a[1]+fy*min(L, 18))]).buffer(max(3.2, min(sp['w']*.32, 7)) if sp['type'] in ('caravanserai', 'mansion', 'barracks', 'stable') else max(2.2, sp['w']*.4), cap_style=2))
    front = unary_union(front) if front else Polygon(); free = free.difference(front); free = free.buffer(-.3).buffer(.3)
    lots = []
    for b in LT.polys(free):
        if b.area > 40: lots += LT.subdivide(b, C.target, rng)
    from shapely.ops import nearest_points
    for it in range(60):                                  # 断头/孤立巷道: 打通到主路网
        street_area = ring.buffer(-4.2).difference(unary_union(lots)).difference(spgeo.buffer(.3)).difference(cit)
        cs = sorted(LT.polys(street_area.buffer(-.55)), key=lambda q: -q.area); iso = [q for q in cs[1:] if q.area > 1.5]
        if not iso: break
        a, b = nearest_points(iso[0], cs[0]); d = max(a.distance(b), .01); ux, uy = (b.x-a.x)/d, (b.y-a.y)/d
        cut = LineString([(a.x-ux*1.2, a.y-uy*1.2), (b.x+ux*1.2, b.y+uy*1.2)]).buffer(1.25, cap_style=2); lots = [q for L in lots for q in LT.polys(L.difference(cut)) if q.area > 14]
    street_area = ring.buffer(-4.2).difference(unary_union(lots)).difference(spgeo).difference(cit); pst = street_area
    houses = []; vacant = []; hid = 0
    vac = getattr(C, 'VACANT', .1)
    for L in lots:
        c = L.centroid; k = C.kind(c.x, c.y, rng)
        near = L.distance(ogeo) < 1.5 and any(o['kind'] == 'plaza' and L.distance(o['g']) < 1.5 for o in opens)
        main_st = any(st['surf'] == 'stone' and L.distance(LineString(st['pts'])) < st['w']/2+1 for st in streets)
        if near or (main_st and rng.random() < .6): k = 'shop'
        if not LT.is_open(L, 2.3) or (k != 'shop' and L.area > 60 and rng.random() < vac): vacant.append(L); continue
        h = LT.make_house(L, pst, rng, k, hid)
        if h is None: vacant.append(L); continue
        h['rooms_out'] = LT.node_edges(h, pst, rng); houses.append(h); hid += 1
    citface = None
    if not cit.is_empty:
        gx, gy = C.CITADEL['gate_at']; cc = list((cit.exterior if cit.exterior.is_ccw else Polygon(list(cit.exterior.coords)[::-1]).exterior).coords); k = min(range(len(cc)-1), key=lambda i: LineString(cc[i:i+2]).distance(Point(gx, gy))); ex, ey = cc[k+1][0]-cc[k][0], cc[k+1][1]-cc[k][1]; citface = math.degrees(math.atan2(-ex, ey)); hf.flatten_mask(mask_of(rect((gx, gy), citface, 5.4, 12.5)), hf.z(gx, gy), 2.6)
    # ---- 冲突告警 ----
    for i, sp in enumerate(specials):
        for st in streets:
            a = sp['g'].intersection(LineString(st['pts']).buffer(st['w']/2-.4)).area
            if a > 1: print('  ! 街道穿建筑', st['name'], sp['name'], round(a, 1))
        for o in specials[i+1:]:
            if sp['g'].intersection(o['g']).area > .5: print('  ! 建筑重叠', sp['name'], o['name'])
        if not ring.buffer(-4.5).contains(sp['g']) and not sp.get('outside'): print('  ! 出墙', sp['name'])
        if not cit.is_empty and .5 < sp['g'].intersection(cit).area < sp['g'].area-.5: print('  ! 压宫墙', sp['name'])
        for o in opens:
            if o['kind'] in ('plaza', 'hauz') and sp['g'].intersection(o['g']).area > 3: print('  ! 压广场', sp['name'], o['name'])
    cams = []; walk = unary_union([street_area, cit.buffer(-3).difference(spgeo) if not cit.is_empty else Polygon()]).buffer(-.35); outw = ring.buffer(5)
    for nm, (x, y, h), t, l in C.CAMS:                    # 地面机位自动校位: 站在通行面上, 前方 9m 无建筑
        if h < 5 and outw.contains(Point(x, y)) and not nm.endswith(('庭院', '内')):
            def good(a, b, need):
                d = math.hypot(t[0]-a, t[1]-b); s_ = LineString([(a, b), (a+(t[0]-a)/d*need, b+(t[1]-b)/d*need)]); return walk.contains(Point(a, b)) and walk.buffer(.3).contains(s_.buffer(.45))
            for need in (12, 9, 6, 4):
                c_ = [(r_, x+r_*math.cos(q_), y+r_*math.sin(q_)) for r_ in np.arange(0, 11, .75) for q_ in np.linspace(0, math.tau, 1 if r_ == 0 else 20, endpoint=False)]; c_ = next((q for q in c_ if good(q[1], q[2], need)), None)
                if c_: break
            if c_ is None: print('  ! 机位无合格站点', nm)
            else:
                if c_[0] > 0: print('  · 机位校位', nm, 'Δ%.1fm' % c_[0], '净视距', need)
                x, y = round(c_[1], 2), round(c_[2], 2)
        cams.append([nm, [x, y, h], list(t), l])
    C.CAMS = [(a, tuple(b), tuple(c), d) for a, b, c, d in cams]
    # ---- 户内标高 ----
    for h in houses:
        (ax, ay), (bx, by) = h['front']; nx, ny = h['n']
        h['z'] = round(hf.z((ax+bx)/2+nx*1.0, (ay+by)/2+ny*1.0)+.10, 3)
        q_ = (doors or {}).get(h['id'])
        if q_: h['z'] = round(hf.z(q_[0]+q_[2]*1.0, q_[1]+q_[3]*1.0)+.05, 3)              # 第二遍: 地坪按正门门前的地面定
        if h['court'] is not None: hf.flatten_mask(mask_of(h['court'].buffer(-.4)), h['z']-.06, 1.2)
        xs = np.array(h['lot'].exterior.coords); h['zmin'] = float(min(hf.sample(xs[:, 0], xs[:, 1]).min(), h['z'])-.7)
    # ---- 城墙 ----
    wz = hf.sample(wall[:, 0], wall[:, 1]); gates = []
    for g in C.GATES:
        i = int(np.argmin(np.hypot(wall[:, 0]-g['at'][0], wall[:, 1]-g['at'][1]))); t = wall[(i+3) % (len(wall)-1)]-wall[i-3]; t /= np.linalg.norm(t)
        gates.append(dict(id=g['id'], name=g['name'], kind=g['kind'], x=float(wall[i, 0]), y=float(wall[i, 1]), s=float(s[i]), face=math.degrees(math.atan2(-t[0], t[1])), z=float(hf.z(*wall[i]))))
        o = gates[-1]; hf.flatten_mask(mask_of(rect((o['x'], o['y']), o['face'], 9, 16)), o['z'], 5)
    towers = []
    def near_gate(si, m): return any(min(abs(si-g['s']), s[-1]-abs(si-g['s'])) < m for g in gates)
    for p in C.SQUARE_TOWERS:
        i = int(np.argmin(np.hypot(wall[:, 0]-p[0], wall[:, 1]-p[1])))
        if not near_gate(s[i], 16): towers.append(dict(kind='square', s=float(s[i]), i=i))
    sp_ = getattr(C, 'BASTION_SPACING', 27.)
    for k in range(int(s[-1]/sp_)):
        si = (k+.5)*s[-1]/int(s[-1]/sp_)
        if near_gate(si, 15) or any(min(abs(si-t['s']), s[-1]-abs(si-t['s'])) < 15 for t in towers if t['kind'] == 'square'): continue
        towers.append(dict(kind='bastion', s=float(si), i=int(si/s[-1]*(len(s)-1))))
    for t in towers:
        i = t['i']; d = wall[(i+3) % (len(wall)-1)]-wall[i-3]; t.update(x=float(wall[i, 0]), y=float(wall[i, 1]), z=float(wz[i]), face=math.degrees(math.atan2(-d[0], d[1])))
    # ---- 陈设 ----
    ctx = dict(C=C, rng=rng, hf=hf, ring=ring, streets=streets, opens=opens, specials=specials, houses=houses, vacant=vacant, gates=gates, towers=towers, cit=cit, sgeo=sgeo, ogeo=ogeo, street_area=street_area, wall=wall, lots=lots)
    items = DR.dress(ctx)
    from planner.refine import refine, fix_doors
    mv, bd = fix_doors(houses, specials, unary_union([street_area]+[v.buffer(.35) for v in vacant]).difference(unary_union([r[0] for h in houses for r in h["rooms"]]).buffer(.05))); print(f'  · 正门改位 {mv}'+(f', 并作邻户附屋 {bd}' if bd else ''))
    items, turned, dropped, stuck = refine(items, houses, specials, wall, hf, [h['door'] for h in houses if h.get('door')]); print(f'  · 毡帐转向 {turned}, 门前清障 {dropped}'+(f', 帐门仍受阻 {stuck}' if stuck else ''))
    from planner import interior as IN
    print('  · 封闭院子 后门/院门/仍封闭', IN.link_courts(houses, max(LT.polys(street_area.buffer(-.5)), key=lambda q: q.area).buffer(.14)))
    print('  · 民居室内', IN.build(houses, C.SEED))
    items, dr_ = IN.clear_paths(houses, items, hf); print('  · 院门侧门清障', dr_)
    print('  · 门前整平', IN.level_doors(houses, items, hf))
    # ---- 遮罩: 近景 R=铺石 G=踩踏泥地 B=院内/杂草抑制 ; 远景 R=道路 G=营地踩踏 B=耕地 ----
    N = 2048
    def ras(geoms, R, blur=1.0, val=255):
        im = Image.new('L', (N, N)); d = ImageDraw.Draw(im)
        for g in geoms:
            for p in LT.polys(g):
                d.polygon([((x+R)/(2*R)*N, (y+R)/(2*R)*N) for x, y in p.exterior.coords], fill=val)
                for h in p.interiors: d.polygon([((x+R)/(2*R)*N, (y+R)/(2*R)*N) for x, y in h.coords], fill=0)
        return gaussian_filter(np.array(im, float), blur)
    R1 = 260.; R2 = 900.
    stone = [LineString(st['pts']).buffer(st['w']/2-.3) for st in streets if st['surf'] == 'stone']+[o['g'] for o in opens if o['surf'] == 'stone']+([cit.buffer(-6)] if not cit.is_empty else [])
    citpave = []
    trod = [sgeo.buffer(.3), ogeo, street_area]
    outer_roads = [LineString(catmull(p, 3, False)[0]).buffer(w/2) for p, w in C.ROADS]
    camps = [Point(c['at']).buffer(c['r']*1.05) for c in C.CAMPS]
    for c, g in zip(C.CAMPS, camps): pass
    m1 = np.dstack([ras(stone, R1, 2.0), np.maximum(ras(trod+outer_roads, R1, 3), .55*ras(camps, R1, 14)), ras([ring.buffer(3)], R1, 8)])
    m2 = np.dstack([ras(outer_roads, R2, 1.2), np.maximum(ras([ring.buffer(5)], R2, 5), .75*ras(camps, R2, 8)), ras([Polygon(f) for f in C.FIELDS], R2, 1.2)])
    Image.fromarray(np.clip(m1, 0, 255).astype(np.uint8)[::-1]).save(f'{ROOT}/textures/masks/{city}_near.png'); Image.fromarray(np.clip(m2, 0, 255).astype(np.uint8)[::-1]).save(f'{ROOT}/textures/masks/{city}_far.png')
    np.savez_compressed(f'{ROOT}/plan/{city}_height.npz', H=hf.H.astype(np.float32), R=hf.R, res=hf.res)
    J = dict(name=C.NAME, cn=C.CN, seed=C.SEED, wall=np.c_[wall, wz].round(3).tolist(), s=s.round(3).tolist(), gates=gates, towers=towers,
        citadel=dict(poly=[list(p) for p in cit.exterior.coords][:-1], gate_at=C.CITADEL['gate_at'], z=C.CITADEL['z'][0][2], face=citface) if not cit.is_empty else None,
        streets=[dict(name=st['name'], pts=st['pts'].round(2).tolist(), w=st['w'], surf=st['surf']) for st in streets],
        opens=[dict(kind=o['kind'], name=o['name'], poly=o['poly']) for o in opens],
        specials=[{k: v for k, v in sp.items() if k != 'g'} for sp in specials],
        houses=[dict(id=h['id'], kind=h['kind'], z=h['z'], zmin=h['zmin'], h1=h['h1'], rooms=h['rooms_out'], tint=h['tint'], front=h['front'], n=h['n'], door=h.get('door'), interiors=h['interiors'], yard_gates=h['yard_gates']) for h in houses],
        items=items, river=C.RIVER, river_w=C.RIVER_W, river_z=C.RIVER_Z, bridges=C.BRIDGES, roads=C.ROADS, fields=C.FIELDS, camps=C.CAMPS, cams=cams)
    json.dump(J, open(f'{ROOT}/plan/{city}.json', 'w'), ensure_ascii=False)
    # ---- 调试图 ----
    S = 4; W = 2*300*S; im = Image.new('RGB', (W, W), (120, 122, 84)); d = ImageDraw.Draw(im); X = lambda x, y: ((x+300)*S, (300-y)*S)
    def P(g, f=None, o=None):
        for p in LT.polys(g): d.polygon([X(*q) for q in p.exterior.coords], fill=f, outline=o)
    P(ring, (150, 132, 100)); P(ogeo, (178, 160, 130)); P(sgeo, (190, 172, 140)); P(cit, (170, 140, 110), (90, 50, 30))
    for v in vacant: P(v, (140, 146, 96))
    KC = dict(common=(205, 180, 140), rich=(215, 170, 110), noble=(200, 120, 90), shop=(222, 196, 90), work=(150, 130, 120), soldier=(150, 150, 170))
    for h in houses:
        P(h['lot'], (170, 160, 120))
        for r in h['rooms_out']: k = KC[h['kind']]; f = .72+.045*r['h']; P(Polygon(r['ring']), tuple(int(min(255, a*f)) for a in k), (70, 50, 30))
    for sp in specials: P(sp['g'], (190, 70, 50), (60, 10, 0)); d.text(X(*sp['at']), sp['type'], fill=(255, 255, 255))
    d.line([X(*p) for p in wall], fill=(80, 50, 30), width=int(5*S))
    for t in towers: x, y = X(t['x'], t['y']); r = 14 if t['kind'] == 'square' else 9; d.rectangle((x-r, y-r, x+r, y+r), fill=(60, 30, 20))
    for g in gates: x, y = X(g['x'], g['y']); d.ellipse((x-16, y-16, x+16, y+16), fill=(230, 60, 40))
    for it in items:
        x, y = X(it[1], it[2]); c = (30, 60, 200) if it[0].startswith('horse') else (20, 90, 30) if it[0].startswith(('tree', 'poplar', 'shrub')) else (240, 240, 240) if it[0].startswith('ger') else (60, 40, 40); r = 11 if it[0].startswith('ger') else 3; d.ellipse((x-r, y-r, x+r, y+r), fill=c)
    im.resize((1500, 1500), Image.LANCZOS).save(f'{ROOT}/plan/{city}_debug.png')
    print(C.NAME, 'houses', len(houses), 'rooms', sum(len(h['rooms_out']) for h in houses), 'vacant', len(vacant), 'items', len(items), 'wall len %.0f' % s[-1], 'area %.0f' % ring.area, 'built %.0f%%' % (100*sum(r[0].area for h in houses for r in h['rooms'])/ring.area))
if __name__ == '__main__':
    if '--pass2' in sys.argv: J_ = json.load(open(f'{ROOT}/plan/{sys.argv[1]}.json')); main(sys.argv[1], {h['id']: h['door'] for h in J_['houses'] if h.get('door')})
    else: main(sys.argv[1]); sys.stdout.flush(); os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), sys.argv[1], '--pass2'])      # 正门位置要先算一遍才知道
