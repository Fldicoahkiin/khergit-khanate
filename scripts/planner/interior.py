"""民居室内: 把底层有门的房间做成可走入的空间。只用自己的随机数, 不影响城市其余部分的生成顺序。
输出写进每户的 interiors: 内墙环、顶棚高、土炕、壁龛、梁、陈设、灯; 以及 yard_gates: 院墙另一面的门洞。"""
import math, random
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
T = .34                                                                 # 墙厚
def offs_line(ring, ts):
    """每条边按 ts[i] 内缩, 返回各边内线端点 [(a',b')]; 逆时针环, 内侧在左。"""
    n = len(ring); P = [np.array(p[:2], float) for p in ring]; D = []; N = []
    for i in range(n): d = P[(i+1) % n]-P[i]; l = np.linalg.norm(d)+1e-9; D.append(d/l); N.append(np.array([-d[1], d[0]])/l)
    out = []
    def corner(i, j, at):                       # 边 i 与 j 在顶点 at 相交
        cr = D[i][0]*D[j][1]-D[i][1]*D[j][0]
        if abs(cr) < .08: return None
        a = P[at]+N[i]*ts[i]; b = P[at]+N[j]*ts[j]; t = ((b[0]-a[0])*D[j][1]-(b[1]-a[1])*D[j][0])/cr; q = a+D[i]*t; m = max(ts[i], ts[j], .05)*3.2
        return q if np.linalg.norm(q-P[at]) < m else P[at]+(N[i]*ts[i]+N[j]*ts[j])/max(1e-6, np.linalg.norm(N[i]+N[j]))
    for i in range(n):
        h, j = (i-1) % n, (i+1) % n; a = corner(h, i, i); b = corner(i, j, j)
        out.append((a if a is not None else P[i]+N[i]*ts[i], b if b is not None else P[j]+N[i]*ts[i]))
    return out, N, D
def rect(c, d, w, dp, off=0.):
    """贴墙矩形: c=墙上中点, d=沿墙方向, 内侧在左; 宽 w 深 dp"""
    n = np.array([-d[1], d[0]]); a = c-d*w/2+n*off; b = c+d*w/2+n*off; return Polygon([a, b, b+n*dp, a+n*dp])
WIDE = dict(shelf=(1.62, .36), juk=(1.2, .56), avdar=(.94, .54), bed=(2.0, .88), loom=(1.7, .9), pots=(1.42, .8), jugs=(.92, .6), sacks=(1.75, .95), sack=(.6, .5), basket=(.7, .55), beshik=(.95, .75), tool_board=(1.55, .16), grind=(.95, .8), anvil=(.8, .55), bench=(1.65, .42), crate=(.9, .46), barrel=(.8, .8),
 armor=(1.2, .65), rack_bow=(2.0, .65), rack_saddle=(2.35, 1.08), sleep_mat=(1.88, .8), bales=(2.0, 1.3), scales=(1.55, .85), rack_carpet=(2.65, .75), lampstand=(.55, .55), screen=(2.45, .45), firewood=(2.0, .7), felt_roll=(1.85, .7), stool=(.46, .46), hearth_wall=(1.2, .78), saddlebags=(1.4, .46), table=(1.3, .85), bucket=(.44, .44))
TALL = dict(post_house=2.6, shelf=1.85, loom=1.8, tool_board=1.9, armor=1.95, rack_bow=1.7, screen=1.9, hearth_wall=2.6, scales=1.55, rack_carpet=1.8, lampstand=1.45)       # 其余按 0.95 m 高, 可放在窗下
LIST = dict(common=['hearth_wall', 'juk', 'shelf', 'pots', 'avdar', 'jugs', 'sacks', 'basket', 'stool'], work=['tool_board', 'hearth_wall', 'grind', 'bench', 'shelf', 'crate', 'anvil', 'firewood', 'barrel', 'sleep_mat'], soldier=['rack_bow', 'armor', 'hearth_wall', 'rack_saddle', 'avdar', 'shelf', 'sleep_mat', 'jugs', 'saddlebags'],
 shop=['shelf', 'bales', 'avdar', 'sacks', 'scales', 'rack_carpet', 'crate', 'barrel', 'jugs', 'stool'], rich=['bed', 'hearth_wall', 'juk', 'avdar', 'shelf', 'lampstand', 'screen', 'jugs', 'pots'], noble=['bed', 'screen', 'hearth_wall', 'avdar', 'juk', 'lampstand', 'armor', 'shelf', 'jugs'])
EXTRA = dict(common=['loom', 'beshik', 'felt_roll', 'sleep_mat', 'bucket', 'saddlebags'], work=['loom', 'felt_roll', 'pots', 'basket'], soldier=['bench', 'sack', 'felt_roll'], shop=['felt_roll', 'basket', 'sack', 'table'], rich=['loom', 'beshik', 'felt_roll'], noble=['rack_bow', 'beshik'])

WHY = {}
def no(k): WHY[k] = WHY.get(k, 0)+1
def fit_box(ring, r, t):
    """外形太碎时的兜底: 在门后找能放下的最大矩形房间。返回 (内环, 门所在外边)"""
    G = Polygon(ring).buffer(0).buffer(-.14, join_style=2); best = None; n = len(ring)
    for i in range(n):
        for o in r['edges'][i].get('open', []):
            if not (o['fill'].startswith('door') and o['z'] == 0): continue
            a, b = np.array(ring[i]), np.array(ring[(i+1) % n]); d = (b-a)/np.linalg.norm(b-a); nn = np.array([-d[1], d[0]]); m = a+d*o['u']+nn*t
            for l in np.arange(o['w']/2+.12, 3.6, .3):
                for w in np.arange(o['w']/2+.12, 3.6, .3):
                    if l+w < 1.65: continue
                    lo = None
                    for dp in np.arange(1.6, 5.3, .3):
                        q = [m-d*l, m+d*w, m+d*w+nn*dp, m-d*l+nn*dp]
                        if not G.contains(Polygon(q)): break
                        lo = (min(l+w, 4.6)*min(dp, 4.6), q, dp)
                    if lo and (best is None or lo[0] > best[0]): best = (lo[0], lo[1], i, float(l), o)
    return best
def room_interior(h, ri, r, rng, T=T, box=False):
    ring = [tuple(p) for p in r['ring']]; n = len(ring); zc = round(min(r['h']-.34, h['h1']-.04) if r['h'] > 4.6 else r['h']-.34, 3)
    if zc < 2.24 or any(o['h'] > zc-.08 for e in r['edges'] for o in e.get('open', []) if o['z'] == 0 and o['fill'].startswith('door')): return no('层高不足')
    doors = []; shops = []; keep = []; E = []
    if box:
        B = fit_box(ring, r, T)
        if not B: return no('放不下矩形')
        _, q, ei, ul, o = B; P = Polygon(q); inn = [(q[k], q[(k+1) % 4]) for k in range(4)]; n = 4
        for k, (a, b) in enumerate(inn): L = float(np.linalg.norm(b-a)); d = (b-a)/L; E.append((a, b, L, d, np.array([-d[1], d[0]]), [(ul-o['w']/2, ul+o['w']/2, 0, o['fill'])] if k == 0 else []))
        m = E[0][0]+E[0][3]*ul; doors.append((m, E[0][4], o['w'])); keep.append(LineString([m, m+E[0][4]*1.25]).buffer(o['w']/2, cap_style=2)); boxed = [ei, o['u'], round(ul, 3)]
    else:
        boxed = None; inn, N, D = offs_line(ring, [T]*n); P = Polygon([q[0] for q in inn])
        if not P.is_valid: return no('环翻折')
        if P.area < 4.6 or P.buffer(-.68).is_empty: return no('太窄')
        if not Polygon(ring).buffer(-T*.35, join_style=2).buffer(.01).contains(P): return no('内环越界')
        for i in range(n):                                              # 内墙边须与外墙边同向, 太短的边会翻折
            if (inn[i][1]-inn[i][0])@D[i] < .02: return no('短边翻折')
        for i in range(n):
            a, b = inn[i]; L = float(np.linalg.norm(b-a)); u0 = float((a-np.array(ring[i]))@D[i]); ops = []
            for o in r['edges'][i].get('open', []):
                if o['z'] > zc-.3 or not o['fill'].startswith(('door', 'win_', 'shop')): continue
                u = o['u']-u0; ops.append((u-o['w']/2, u+o['w']/2, o['z'], o['fill']))
                if (o['fill'].startswith('door') and o['z'] == 0) or o['fill'] == 'shop':
                    if u-o['w']/2 < .03 or u+o['w']/2 > L-.03: return no('门在墙角')
                m = a+D[i]*u
                if o['fill'].startswith('door') and o['z'] == 0: doors.append((m, N[i], o['w'])); keep.append(LineString([m, m+N[i]*1.25]).buffer(o['w']/2, cap_style=2))
                elif o['fill'] == 'shop': keep.append(rect(m, D[i], o['w']+.3, 1.5-.34+.55))
                if o['fill'] == 'shop': g_ = m+D[i]*(o['w']/2-.55*o['w']/2.5); shops.append((g_, N[i], .9)); keep.append(LineString([g_, g_+N[i]*2.3]).buffer(.48, cap_style=2))
            E.append((a, b, L, D[i], N[i], ops))
    doors += [(a, b, c) for a, b, c in shops]                              # 店面柜台旁的缺口也是入口
    if not doors: return None
    if any(not P.contains(LineString([m+nn*.12, m+nn*1.25]).buffer(.30, cap_style=2)) for m, nn, _ in doors[:len(doors)-len(shops)]): return no('门后太浅')
    c0 = np.array(P.centroid.coords[0]) if P.contains(P.centroid) else np.array(P.representative_point().coords[0]); mids = [d[0]+d[1]*(.95 if k < len(doors)-len(shops) else 1.7) for k, d in enumerate(doors)]
    keep += [LineString([m, c0]).buffer(.36) for m in mids]; KEEP = unary_union(keep).intersection(P); occ = []; items = []; kind = h['kind']
    def free(g, tol=.03): return P.buffer(.04).contains(g) and KEEP.intersection(g).area < tol and all(o.intersection(g).area < .02 for o in occ)
    def rotof(d): return round(math.degrees(math.atan2(d[1], d[0]))+180, 1)                 # 构件背面(+Y)靠墙
    AX = P.minimum_rotated_rectangle.exterior.coords; A1, A2 = np.array(AX[1])-AX[0], np.array(AX[2])-AX[1]; A1, A2 = (A1, A2) if np.linalg.norm(A1) >= np.linalg.norm(A2) else (A2, A1); LM_, SM_ = float(np.linalg.norm(A1)), float(np.linalg.norm(A2)); A1, A2 = A1/LM_, A2/SM_; MC = np.mean(np.array(AX)[:4], 0)
    def put(nm, p, z, rot, s=1., c=0): items.append([nm, round(float(p[0]), 3), round(float(p[1]), 3), round(z, 3), round(rot % 360, 1), s, c])
    # —— 土炕 ——
    sufa = None; cand = []
    for i, (a, b, L, d, nn, ops) in enumerate(E):
        if L < 2.1 or any(f.startswith(('door', 'shop')) for *_, f in ops): continue
        ac = max((np.array(q)-a)@nn for q in P.exterior.coords); cand.append((L*.6+min(np.linalg.norm((a+b)/2-m) for m in mids), i, ac))
    for sc, i, ac in sorted(cand, reverse=True):
        if ac < 2.35 or kind == 'shop' and rng.random() < .5: continue
        a, b, L, d, nn, ops = E[i]; dp = max(.72, min(1.12, ac*.30)); g = Polygon([a-d*.6-nn*.1, b+d*.6-nn*.1, b+d*.6+nn*dp, a-d*.6+nn*dp]).intersection(P).difference(KEEP.buffer(.05, join_style=2)); g = max((q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon'), key=lambda q: q.area, default=None)
        if g is None: continue
        g = g.simplify(.06); q = [(np.array(p)-a)@d for p in g.exterior.coords if (np.array(p)-a)@nn > dp-.08]
        if g.geom_type != 'Polygon' or not g.is_valid or g.area < 1.25 or len(q) < 2 or max(q)-min(q) < 1.5: continue
        lo, hi = min(q)+.12, max(q)-.12; W = hi-lo; hz = .40; cc = list(g.exterior.coords)[:-1]; cc = cc if g.exterior.is_ccw else cc[::-1]; sufa = dict(poly=[[round(float(x), 3), round(float(y), 3)] for x, y in cc], h=hz); occ.append(g); wl = min(W, 2.5); m = a+d*((lo+hi)/2)+nn*(dp/2+.02); rz = rotof(d)
        put('carpet_flat', m, hz+.012, rz+90, [round((dp-.14)/1.6, 3), round(wl/2.6, 3), 1.], rng.randrange(6)); sd = rng.choice((-1, 1)); e = a+d*((lo+hi)/2+sd*(W/2-.42)); put('juk', e+nn*(.34), hz, rz, .78, 0) if W > 2.2 and not any(o0 < ((e-a)@d)+.5 and o1 > ((e-a)@d)-.5 for o0, o1, z, f in ops) else None
        tan = kind in ('common', 'work', 'soldier') and W > 3.0 and dp > .85 and rng.random() < .62            # 馕坑砌在炕里, 坑前是砖铺渗水台
        if tan:
            q_ = a+d*((lo+hi)/2-sd*(W/2-.50)); put('tandoor_sufa', q_+nn*.45, hz, rz); f_ = q_+nn*(dp+.52); g_ = rect(q_+nn*(dp+.02), d, 1.2, .98)
            if P.contains(g_) and KEEP.intersection(g_).area < .05: put('tashnau', f_, .02, rz); occ.append(g_)
        for k in range(0 if tan else 1 if W < 2.6 else 2): put('cushion', a+d*((lo+hi)/2-sd*(W/2-.42-.72*k))+nn*(.36), hz+.03, rz+rng.uniform(-14, 14))
        if W > 2.7 and dp > .9: put('low_table', a+d*((lo+hi)/2)+nn*(dp-.42), hz+.03, rz+rng.uniform(-4, 4), .82)
        if not tan and rng.random() < .30: put('man_sit', a+d*((lo+hi)/2-sd*(W/2-.44))+nn*(.40), hz+.10, rz+rng.uniform(-22, 22))
        if not any(z < 2.2 and o0 < L/2+.75 and o1 > L/2-.75 for o0, o1, z, f in ops) and zc > 2.5: put('kilim', a+d*(lo+hi)/2+nn*.05, 2.30, rz, [min(1., W/2.6), 1., 1.], rng.randrange(6))
        break
    # —— 内柱: 跨度大的屋子 ——
    if SM_ > 4.3:
        rows = [0.] if SM_ < 7.4 else [-SM_/6, SM_/6]; k = max(1, round(LM_/3.1)-1); pt = rng.randrange(2) if kind not in ('rich', 'noble') else 0
        for y in rows:
            for i in range(k):
                q = MC+A1*(LM_*((i+1)/(k+1)-.5))+A2*y; g = Point(q).buffer(.24)
                for sh_ in (0, .5, -.5, .9, -.9):
                    q2 = q+A1*sh_; g = Point(q2).buffer(.24)
                    if P.buffer(-.35).contains(g) and not KEEP.intersects(g) and all(not o.intersects(g) for o in occ): occ.append(g); put('post_house__%d' % pt, q2, .02, math.degrees(math.atan2(A2[1], A2[0])), [1., 1., round((zc-.12)/2.68, 3)]); break
    # —— 靠墙陈设 ——
    want = list(LIST[kind]); ex = list(EXTRA[kind]); rng.shuffle(ex); want = want[:2]+rng.sample(want[2:], len(want)-2)+ex[:2]; hearth = None; more = ['pots', 'juk', 'sacks', 'shelf', 'jugs', 'avdar', 'felt_roll', 'basket', 'bench', 'barrel', 'crate', 'firewood', 'sleep_mat', 'saddlebags', 'loom', 'shelf', 'jugs', 'pots', 'sack', 'stool']; rng.shuffle(more); want += more[:max(0, int((P.area-20)/3.2))]; budget = max(3, int(P.area/2.1))
    if any(it[0] == 'tandoor_sufa' for it in items): want = [w for w in want if w != 'hearth_wall']
    for nm in want:
        if len(occ) > budget: break
        w, dp = WIDE[nm]; ht = TALL.get(nm, .95); done = False; order = list(range(n)); rng.shuffle(order)
        for i in order:
            a, b, L, d, nn, ops = E[i]
            if L < w+.08: continue
            us = list(np.arange(w/2+.04, L-w/2-.03, .22)); us = us if rng.random() < .5 else us[::-1]
            for u in us:
                if any(o0 < u+w/2+.05 and o1 > u-w/2-.05 and z < ht for o0, o1, z, f in ops): continue
                g = rect(a+d*u, d, w-.06, dp, .02)
                if not free(g): continue
                off = {'shelf': .04, 'tool_board': .05, 'hearth_wall': .02, 'sacks': .36, 'bales': .58, 'pots': .42, 'jugs': .32}.get(nm, dp/2); occ.append(g); s = [1., 1., round((zc-.02)/2.7, 3)] if nm == 'hearth_wall' else 1.; put(nm, a+d*u+nn*off, .02, rotof(d)+(0 if nm in ('shelf', 'tool_board', 'hearth_wall', 'bed', 'screen', 'loom') else rng.uniform(-3, 3)), s, rng.randrange(8))
                if nm == 'hearth_wall': hearth = a+d*u+nn*.8
                done = True; break
            if done: break
    # —— 屋中: 毯、矮桌、坐垫 ——
    ra = math.degrees(math.atan2(A1[1], A1[0]))
    def spot(rad, n=40):
        F_ = P.buffer(-.12).difference(unary_union(occ+[KEEP.buffer(-.10)])) if occ else P.buffer(-.12).difference(KEEP.buffer(-.10)); best = None
        for _ in range(n):
            x0, y0, x1, y1 = P.bounds; q = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
            if P.contains(q): f = F_.intersection(q.buffer(rad)).area/(math.pi*rad*rad); best = max(best, (f, q.x, q.y)) if best else (f, q.x, q.y)
        return best
    for gi in range(max(1, min(3, round(P.area/26)))):
        best = spot(1.0)
        if not best or best[0] < .92: break
        q = np.array(best[1:]); put('carpet_flat', q, .034, ra+90, .84, rng.randrange(6)); put('low_table', q, .05, ra, 1.); occ.append(Point(q).buffer(1.0)); k0 = rng.uniform(0, 360); ns = rng.choice((2, 3, 3)); at_ = [0, 125, 235][:ns]
        for t in at_:
            e = q+np.array([math.cos(math.radians(k0+t)), math.sin(math.radians(k0+t))])*.80; put('cushion', e, .05, k0+t+90)
            if rng.random() < (.34 if P.area > 24 else .16): put('man_sit', e, .13, k0+t+90)
    for gi in range(min(5, int(P.area/11))):                               # 散铺的毯
        k_ = rng.uniform(.72, .95); best = None
        for _ in range(30):
            x0, y0, x1, y1 = P.bounds; q = np.array([rng.uniform(x0, x1), rng.uniform(y0, y1)]); w_, l_ = .8*k_, 1.3*k_; fl = rng.random() < .5; u_, v_ = (A1, A2) if fl else (A2, A1); g = Polygon([q+u_*a_*l_+v_*b_*w_ for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            if P.buffer(-.05).contains(g) and all(o.intersection(g).area < .04 for o in occ): put('carpet_flat', q, .030+.004*gi, ra+90+(0 if fl else 90), k_, rng.randrange(6)); occ.append(g.buffer(-.02)); break
    for i in rng.sample(range(n), n):                                      # 挂毯: 空墙上再挂几幅
        a, b, L, d, nn, ops = E[i]
        if L < 2.6 or zc < 2.55 or sum(it[0] == 'kilim' for it in items) >= min(4, 1+int(P.area/22)): continue
        for u in (L*.5, L*.3, L*.7):
            w_ = a+d*u
            if any(o0 < u+.75 and o1 > u-.75 for o0, o1, z_, f in ops) or any(math.hypot(it[1]-w_[0], it[2]-w_[1]) < .72+WIDE.get(it[0], (1.3, 0))[0]/2 for it in items if it[0] in ('kilim', 'shelf', 'tool_board', 'hearth_wall', 'screen', 'rack_bow', 'loom', 'armor', 'rack_carpet')): continue
            put('kilim', w_+nn*.05, 2.32, rotof(d), [.9, 1., .92], rng.randrange(6)); break
    # —— 壁龛 ——
    nich = []
    for i, (a, b, L, d, nn, ops) in enumerate(E):
        if L < 1.7 or len(nich) >= 4: continue
        for u in np.arange(.65, L-.6, 1.05):
            z = 1.30
            if len(nich) >= 4 or any(o0 < u+.52 and o1 > u-.52 for o0, o1, z_, f in ops): continue
            g = rect(a+d*u, d, .66, .30)
            if any(it[0] in ('kilim', 'shelf', 'tool_board', 'hearth_wall', 'loom', 'screen', 'rack_bow', 'armor', 'rack_carpet') and math.hypot(it[1]-(a+d*u)[0], it[2]-(a+d*u)[1]) < WIDE.get(it[0], (1.3, 0))[0]/2+.62 for it in items) or KEEP.intersection(g).area > .02: continue
            if rng.random() < (.55 if kind in ('rich', 'noble') else .33): nich.append([i, round(float(u), 3), z]); put('niche_ware', a+d*u-nn*.055, z+.012, rotof(d), 1., rng.randrange(8))
    # —— 梁 ——
    md = min(E, key=lambda q: 0)[3]; mr = list(P.minimum_rotated_rectangle.exterior.coords); s1, s2 = np.array(mr[1])-mr[0], np.array(mr[2])-mr[1]; lg, sh = (s1, s2) if np.linalg.norm(s1) > np.linalg.norm(s2) else (s2, s1); ll = np.linalg.norm(lg); lg = lg/ll; sh = sh/np.linalg.norm(sh); o0 = min((np.array(p) for p in mr[:4]), key=lambda p: p@lg); beams = []
    for t in np.arange(.35, ll-.2, .72):
        p = np.array(mr[0])+lg*(t-(np.array(mr[0])-o0)@lg); ln = LineString([p-sh*40, p+sh*40]).intersection(P.buffer(.10))
        for q in getattr(ln, 'geoms', [ln]):
            if q.geom_type == 'LineString' and q.length > .6: A, B = q.coords[0], q.coords[-1]; beams.append([round(v, 3) for v in (*A, *B)])
    nl = max(1, min(5, round(P.area/17))); lamps = []
    for i in range(nl):
        q = c0 if nl == 1 else MC+A1*(LM_*((i+.5)/nl-.5)); q = q if P.buffer(-.4).contains(Point(q)) else c0
        for it in items:
            if it[0].startswith('post_house') and math.hypot(it[1]-q[0], it[2]-q[1]) < .5: q = q+A2*.75 if P.buffer(-.4).contains(Point(q+A2*.75)) else q-A2*.75
        if all(math.hypot(q[0]-l[0], q[1]-l[1]) > 1.2 for l in lamps): lamps.append([round(float(q[0]), 3), round(float(q[1]), 3)])
    for _m in range(1 if P.area < 30 else 2):
        if rng.random() > (.18 if P.area < 30 else .55) or P.area < 9: continue
        for _ in range(12):
            a = rng.uniform(0, math.tau); q = c0+np.array([math.cos(a), math.sin(a)])*rng.uniform(.7, 1.6); g = Point(q).buffer(.32)
            if free(g): occ.append(g); v = c0-q; put('man_stand', q, .03, math.degrees(math.atan2(v[1], v[0]))+90); break
    return dict(ri=ri, nshop=len(shops), box=boxed, zc=zc, floor='M_Flagstone' if kind in ('rich', 'noble') else 'M_Adobe', sufa=sufa, niches=nich, beams=beams, items=items, lamps=lamps, doors=[[round(float(v), 3) for v in (*d[0], *d[1])] for d in doors], inner=[[round(float(x), 3), round(float(y), 3)] for x, y in P.exterior.coords[:-1]], area=round(P.area, 1))

def inner_edges(q, h):
    if q['box']: P = [np.array(p) for p in q['inner']]; return [(P[k], P[(k+1) % 4]) for k in range(4)]
    ring = (h['rooms_out'] if 'rooms_out' in h else h['rooms'])[q['ri']]['ring']; return offs_line([tuple(p) for p in ring], [q['t']]*len(ring))[0]
def passages(h):
    """从街上走不到的房间, 与相邻的可达房间之间开一道内门"""
    I = h['interiors']; n0 = 0
    if len(I) < 2: return 0
    C = h['court'].buffer(.3) if h.get('court') is not None else None; gate = bool(h['yard_gates']); D = h.get('door')
    for q in I: q['pass'] = []; q['ok'] = q['nshop'] > 0 or bool(D) and any(math.hypot(d[0]-D[0], d[1]-D[1]) < .8 for d in q['doors'])
    def spread():
        yard = gate; ch = True
        while ch:
            ch = False
            for q in I:
                inC = C is not None and any(C.contains(Point(d[0]-d[2]*(q['t']+.7), d[1]-d[3]*(q['t']+.7))) for d in q['doors'][:len(q['doors'])-q['nshop']])
                if q['ok'] and inC and not yard: yard = ch = True
                if yard and inC and not q['ok']: q['ok'] = ch = True
                if not q['ok'] and any(I[j]['ok'] for j, *_ in q['pass']): q['ok'] = ch = True
                if q['ok']:
                    for j, *_ in q['pass']:
                        if not I[j]['ok']: I[j]['ok'] = ch = True
    spread()
    for _ in range(4):
        best = None
        for ia, A in enumerate(I):
            for ib, B in enumerate(I):
                if not A['ok'] or B['ok']: continue
                for ei, (a, b) in enumerate(inner_edges(A, h)):
                    L = np.linalg.norm(b-a); d = (b-a)/L; nn = np.array([-d[1], d[0]])
                    for ej, (p, q) in enumerate(inner_edges(B, h)):
                        M = np.linalg.norm(q-p); f = (q-p)/M; gap = -(p-a)@nn
                        if f@d > -.985 or abs(gap-A['t']-B['t']) > .07: continue
                        lo, hi = max(0, (q-a)@d), min(L, (p-a)@d)
                        for u in np.arange(lo+.62, hi-.61, .15):
                            m = a+d*u; g1 = Polygon([m-d*.52, m+d*.52, m+d*.52+nn*.85, m-d*.52+nn*.85]); m2 = m-nn*gap; g2 = Polygon([m2-d*.52, m2+d*.52, m2+d*.52-nn*.85, m2-d*.52-nn*.85]); bad = sum(Polygon(X['sufa']['poly']).intersection(g).area for X, g in ((A, g1), (B, g2)) if X['sufa'])
                            if bad > .02: continue
                            if any(ei == e_ and abs(u-u_) < 1.2 for _, e_, u_, *_ in A['pass']): continue
                            hit = [(X, it) for X, g in ((A, g1), (B, g2)) for it in X['items'] if not it[0].startswith(('carpet', 'lantern')) and it[3] < 2.0 and g.buffer(WIDE.get(it[0], (.5, .5))[0]*.42).contains(Point(it[1], it[2]))]
                            if best is None or len(hit) < best[0]: best = (len(hit), ia, ib, ei, ej, float(u), float((m2-p)@f), float(gap), hit)
        if best is None: break
        _, ia, ib, ei, ej, u, v, gap, hit = best; [X['items'].remove(it) for X, it in hit if it in X['items']]
        for X, e_, u_ in ((I[ia], ei, u), (I[ib], ej, v)): X['niches'] = [q for q in X['niches'] if not (q[0] == e_ and abs(q[1]-u_) < .95)]
        for X, g in ((I[ia], None), (I[ib], None)): X['items'] = [it for it in X['items'] if it[0] != 'niche_ware' or any(True for _ in [0])]
        I[ia]['pass'].append([ib, ei, round(u, 3), round(gap, 3)]); I[ib]['pass'].append([ia, ej, round(v, 3), 0.]); n0 += 1; spread()
    return n0
def yard_gate(r):
    """院墙是一圈窄条, 两面各一张墙板: 给外侧门洞在内侧墙板上配一个对应的洞"""
    ring = [np.array(p) for p in r['ring']]; n = len(ring); out = []
    for ei, e in enumerate(r['edges']):
        for o in e.get('open', []):
            if not (o['fill'].startswith('door') and o['z'] == 0): continue
            a, b = ring[ei], ring[(ei+1) % n]; d = (b-a)/np.linalg.norm(b-a); nn = np.array([-d[1], d[0]]); m = a+d*o['u']
            for ej in range(n):
                p, q = ring[ej], ring[(ej+1) % n]; L = np.linalg.norm(q-p)
                if ej == ei or L < o['w']+.1: continue
                f = (q-p)/L; w = (m-p)@np.array([-f[1], f[0]]); u = (m-p)@f
                if f@d < -.96 and .2 < w < .75 and o['w']/2+.03 < u < L-o['w']/2-.03: out.append([ei, ej, round(float(u), 3), o['w'], o['h'], round(float(w), 3), o['u']]); break
    return out

def build(houses, seed):
    st = dict(rooms=0, small=0, houses=0, gates=0, gates_fail=0, items=0)
    for h in houses:
        rng = random.Random(seed*1000003+h['id']); h['interiors'] = []; h['yard_gates'] = []
        for ri, r in enumerate(h['rooms_out']):
            has = [o for e in r['edges'] for o in e.get('open', []) if o['fill'].startswith('door') and o['z'] == 0]; has = has or [o for e in r['edges'] for o in e.get('open', []) if o['fill'] == 'shop' and r['tag'] != 'wall']
            if not has: continue
            if r['tag'] == 'wall':
                g = yard_gate(r); h['yard_gates'] += [[ri]+q for q in g]; st['gates'] += len(g); st['gates_fail'] += len(has)-len(g); continue
            q = None
            for t in (T, .27, .22):                                    # 小屋放不下厚墙时改薄墙
                q = room_interior(h, ri, r, rng, t)
                if q: q['t'] = t; break
            if not q:
                q = room_interior(h, ri, r, rng, .27, True)
                if q: q['t'] = .27
            if q: h['interiors'].append(q); st['rooms'] += 1; st['items'] += len(q['items'])
            else: st['small'] += 1
        for q in h['interiors']: q.setdefault('pass', [])
        st['inner'] = st.get('inner', 0)+passages(h); st['houses'] += bool(h['interiors'])
    return st

def link_courts(houses, street_main):
    """四面封死的院子: 从正屋开一扇后门通进去; 正屋不挨院子时, 在临街院墙上开院门"""
    from shapely.prepared import prep
    st = prep(street_main); n1 = n2 = 0; left = []
    def slot(r, ei, w, clearw):
        ring = r['ring']; a, b = np.array(ring[ei]), np.array(ring[(ei+1) % len(ring)]); L = float(np.linalg.norm(b-a))
        for t in (.5, .4, .6, .3, .7, .2, .8):
            u = round(L*t*20)/20
            if u-w/2 >= clearw and u+w/2 <= L-clearw: yield u, a+(b-a)*u/L, np.array([(b-a)[1], -(b-a)[0]])/L
    def add(r, ei, u, w=1.0):
        e = r['edges'][ei]; e['open'] = [o for o in e['open'] if not (abs(o['u']-u) < (o['w']+w)/2+.25 and o['z'] < 2.3)]+[dict(u=round(u, 3), w=w, z=0, h=2.05, fill='door_a', arch=False, depth=.22)]
    for h in houses:
        if h.get('court') is None or not h.get('door'): continue
        C = h['court'].buffer(.25); D = [(r, ei, o) for r in h['rooms_out'] for ei, e in enumerate(r['edges']) for o in e.get('open', []) if o['fill'].startswith('door') and o['z'] == 0]
        if any(r['tag'] == 'wall' for r, _, _ in D): continue
        def pos(r, ei, o): a, b = np.array(r['ring'][ei]), np.array(r['ring'][(ei+1) % len(r['ring'])]); L = np.linalg.norm(b-a); return a+(b-a)*o['u']/L, np.array([(b-a)[1], -(b-a)[0]])/L
        main = next((r for r, ei, o in D if np.linalg.norm(pos(r, ei, o)[0]-np.array(h['door'][:2])) < .1), None)
        if main is None: continue
        if any(r is main and C.contains(Point(*(pos(r, ei, o)[0]+pos(r, ei, o)[1]*.8))) for r, ei, o in D): continue
        done = False
        for ei in sorted(range(len(main['ring'])), key=lambda i: -math.dist(main['ring'][i], main['ring'][(i+1) % len(main['ring'])])):
            if main['edges'][ei]['kind'] in ('hidden', 'roof') or done: continue
            for u, m, nn in slot(main, ei, 1.0, .50):
                if C.contains(Point(*(m+nn*.9))): add(main, ei, u); n1 += 1; done = True; break
        if not done:
            for r in h['rooms_out']:
                if r['tag'] != 'wall' or done: continue
                for ei in range(len(r['ring'])):
                    if done or r['edges'][ei]['kind'] == 'hidden' or math.dist(r['ring'][ei], r['ring'][(ei+1) % len(r['ring'])]) < 1.6: continue
                    for u, m, nn in slot(r, ei, 1.0, .20):
                        if st.contains(Point(*(m+nn*1.0))) and C.contains(Point(*(m-nn*.95))): add(r, ei, u); n2 += 1; done = True; break
        if not done: left.append(h['id'])
    return n1, n2, left

def level_doors(houses, items, hf):
    """门前地面与地坪对齐, 陈设随地面升降"""
    k = [abs(i[3]-hf.z(i[1], i[2])) < .03 for i in items]; n = 0
    for h in houses:
        L = [(np.array(d[:2])-np.array(d[2:])*q.get('t', T), -np.array(d[2:])) for q in h['interiors'] for d in q['doors']]+([(np.array(h['door'][:2]), np.array(h['door'][2:]))] if h.get('door') else [])
        for m, nn in L:
            c = m+nn*.75; z = h['z']-.04
            if abs(hf.z(*c)-z) > .18 or abs(hf.z(*(m+nn*1.3))-z) > .38: d = np.array([-nn[1], nn[0]]); hf.level_poly(Polygon([m-d*.8, m+d*.8, m+d*.8+nn*1.35, m-d*.8+nn*1.35]), z, 1.7); n += 1
    for i, q in zip(items, k):
        if q: i[3] = round(float(hf.z(i[1], i[2])), 3)
    return n

def hole(q, h):
    """这间屋要从地形里挖掉的范围: 室内 + 门洞、店面、内门的墙厚部分"""
    g = [Polygon(q['inner']).buffer(.12, join_style=2)]; t = q['t']; n0 = len(q['doors'])-q['nshop']
    for d in q['doors'][:n0]: m = np.array(d[:2]); nn = np.array(d[2:]); g.append(LineString([m+nn*.05, m-nn*(t-.02)]).buffer(.62, cap_style=2))
    if q['nshop']:
        r = h['rooms'][q['ri']] if 'rooms_out' not in h else h['rooms_out'][q['ri']]; n = len(r['ring'])
        for ei, e in enumerate(r['edges']):
            for o in e.get('open', []):
                if o['fill'] == 'shop' and o['z'] == 0: a, b = np.array(r['ring'][ei]), np.array(r['ring'][(ei+1) % n]); d = (b-a)/np.linalg.norm(b-a); nn = np.array([-d[1], d[0]]); m = a+d*o['u']; g.append(LineString([m+nn*.02, m+nn*(t+.05)]).buffer(o['w']/2+.05, cap_style=2))
    for _, e, u, gap in q['pass']:
        if gap > 0: a, b = inner_edges(q, h)[e]; d = (b-a)/np.linalg.norm(b-a); nn = np.array([-d[1], d[0]]); m = a+d*u; g.append(LineString([m+nn*.05, m-nn*(gap+.05)]).buffer(.52, cap_style=2))
    return unary_union(g)
def clear_paths(houses, items, hf):
    """院门内外、侧门外 1.2 m 不留杂物(人物、器物一律挪走)"""
    from shapely.strtree import STRtree
    from .dress import FOOT, orect
    G = []
    for h in houses:
        for g in h['yard_gates']:
            ring = [np.array(p) for p in h['rooms_out'][g[0]]['ring']]; a, b = ring[g[1]], ring[(g[1]+1) % len(ring)]; d = (b-a)/np.linalg.norm(b-a); nn = np.array([-d[1], d[0]]); m = a+d*g[7]; G.append(LineString([m-nn*1.2, m+nn*(g[6]+1.5)]).buffer(.55, cap_style=2))
        for q in h['interiors']:
            for d in q['doors']: m = np.array(d[:2])-np.array(d[2:])*q['t']; G.append(LineString([m, m-np.array(d[2:])*1.3]).buffer(.52, cap_style=2))
    T_ = STRtree(G); drop = []
    for k, i in enumerate(items):
        if i[0].startswith(('roof', 'chimney', 'ger', 'tent', 'carpet', 'kilim', 'tree', 'poplar', 'hauz', 'platform', 'stall', 'goods', 'tug9')) or i[3]-hf.z(i[1], i[2]) > 1.2: continue
        f = FOOT.get(i[0]) or FOOT.get(i[0].split('_')[0]) or (.6, .6); p = orect(i[1], i[2], i[4], f[0]*i[5], f[1]*i[5])
        if any(G[j].intersection(p).area > .03 for j in T_.query(p)): drop.append(k)
    s = set(drop); return [i for k, i in enumerate(items) if k not in s], len(drop)
