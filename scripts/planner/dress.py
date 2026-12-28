"""立面开口、附件与全部陈设的摆放。输出 items: [名称, x, y, z, 朝向角, 缩放, 色号]"""
import math, random
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely.prepared import prep
from planner import terrain as T, lots as LT

FOOT = dict(barrel=(.8,.8), sacks=(1.4,1.0), sack=(.7,.6), pots=(1.3,.8), pot_big=(.9,.9), firewood=(1.8,.7), crate=(.9,.6), basket=(.6,.6), cart=(4.4,1.9), cart_hay=(4.4,2.0), bench=(1.7,.5), tandoor=(1.3,1.3),
 trough=(2.6,.9), hay=(2.6,2.4), haybale=(1.4,1.2), ladder=(.7,.8), rack_hide=(2.0,.9), rack_carpet=(2.6,.8), rack_dry=(2.8,.7), rack_spear=(2.4,.7), rack_bow=(2.0,.7), rack_saddle=(2.3,.9), armor=(.8,.8), shield_wall=(1.8,.5),
 stall_a=(2.9,2.5), stall_b=(3.1,2.6), stall_ground=(2.8,2.2), well=(2.6,2.6), brazier=(.7,.7), banner=(.6,.6), tug=(.8,.8), ger_white=(6.6,6.6), ger_felt=(5.6,5.6), ger_small=(4.4,4.4), ger_cart=(7.4,5.4), tent=(5.6,4.4),
 horse=(2.5,.8), camel=(3.2,1.1), sheep=(1.2,.5), bales=(2.2,1.4), saddlebags=(1.4,1.0), firepit=(1.6,1.6), cauldron=(1.3,1.3), post=(.3,.3), bricks=(1.9,1.1), scaffold=(3.4,1.4), anvil=(.9,.7), grind=(1.2,.8), table=(1.3,.9), chest=(1.1,.7),
 target=(1.3,.9), dummy=(.8,.8), rubble=(1.8,1.6), felt_roll=(2.0,.9), jugs=(.9,.7), milk=(1.0,.9), drum=(1.6,1.6), mortar=(1.8,1.8), awn_pole=(3.4,2.6), kumis=(1.0,1.0), stool=(.45,.45), bucket=(.45,.45), wheel=(1.3,.5), man=(.62,.62))

class Occ:
    """占位检测：网格散列 + shapely 精确判断。"""
    def __init__(s): s.g = {}; s.c = 4.0
    def _k(s, p):
        a, b, c, d = p.bounds
        for i in range(int(a//s.c), int(c//s.c)+1):
            for j in range(int(b//s.c), int(d//s.c)+1): yield i, j
    def hit(s, p):
        seen = set()
        for k in s._k(p):
            for q in s.g.get(k, ()):
                if id(q) not in seen:
                    seen.add(id(q))
                    if q.intersects(p): return True
        return False
    def add(s, p):
        for k in s._k(p): s.g.setdefault(k, []).append(p)

def orect(x, y, rot, w, d, grow=0):
    r = math.radians(rot); c, s = math.cos(r), math.sin(r); w = w/2+grow; d = d/2+grow
    return Polygon([(x+c*a*w-s*b*d, y+s*a*w+c*b*d) for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))])

# ------------------------------------------------------------------ 立面
SZ = dict(door_a=(1.0,2.05), door_b=(1.05,2.1), door_dbl=(1.7,2.4), win_shut=(.75,.9), win_lat=(1.0,1.2), win_small=(.5,.5), win_arch=(.9,1.5), vent=(.28,.32))
def facade(rm, e, L, house, rng, main, us=None):
    k, h, kind, h1 = e['kind'], rm['h'], house['kind'], house['h1']; op = []; att = []; rich = kind in ('rich','noble','shop')
    def add(fill, u, z, **kw):
        w, hh = SZ.get(fill, (kw.pop('w', 1), kw.pop('h', 1))); w = kw.pop('w', w); hh = kw.pop('h', hh); z = round(z*20)/20; u = round(u*20)/20; w = round(w*20)/20
        if u-w/2 < .42 or u+w/2 > L-.42 or z+hh > h-.28: return False
        for o in op:
            if abs(o['u']-u) < (o['w']+w)/2+.32 and z < o['z']+o['h']+.25 and o['z'] < z+hh+.25: return False
        op.append(dict(u=round(u, 3), w=w, z=round(z, 3), h=hh, fill=fill, arch=kw.get('arch', 'arch' in fill), depth=kw.get('depth', .22))); return True
    if rm['tag'] == 'wall':
        if main and L > 2: 
            f = 'door_dbl' if L > 2.8 and h > 2.75 else 'door_a'; add(f, (rng.choice(us) if us and L > 2.4 else .5)*L, 0) or add('door_a', L/2, 0) or any(add('door_a', L*t_, 0) for t_ in (.4, .6))
        return op, att
    if k == 'hidden': return op, att
    two = h > 5.0
    if k == 'street':
        if kind == 'shop' and L > 3.3:
            n = max(1, int((L-.7)/3.0)); st = L/n; dn = (min(n-1, int(rng.choice(us)*n)) if us else rng.randrange(n)) if (main and n > 1) else -1
            for i in range(n):
                u = (i+.5)*st
                if i == dn: add('door_b', u, 0); att.append(dict(t='awn_plank', u=u, z=2.35, w=1.8)) if rng.random() < .5 else None
                else:
                    w = min(2.5, st-.8)
                    if add('shop', u, .0, w=w, h=2.25, depth=1.5) and rng.random() < .8: att.append(dict(t=rng.choice(['awn_cloth','awn_cloth','awn_plank']), u=u, z=2.5, w=w+.5, c=rng.randrange(8)))
        else:
            if main:
                u = (rng.choice(us)*L if us else L*rng.uniform(.3, .7)) if L > 3 else L/2; f = 'door_dbl' if kind in ('rich','noble') and L > 4 else rng.choice(['door_a','door_b'])
                add(f, u, 0) or add('door_a', u, 0) or any(add('door_a', L*t_, 0) for t_ in [*(us or []), .5, .4, .6, .3, .7])
                r = rng.random()
                if r < .45: att.append(dict(t='awn_plank', u=u, z=SZ[f][1]+.28, w=SZ[f][0]+.9))
                elif r < .58: att.append(dict(t='awn_cloth', u=u, z=SZ[f][1]+.3, w=SZ[f][0]+1.2, c=rng.randrange(8)))
            for i in range(int(L/2.4)):
                if rng.random() < .55: add('win_small' if rng.random() < .75 else 'win_shut', (i+.5)*L/max(1, int(L/2.4))+rng.uniform(-.3, .3), rng.uniform(1.55, 1.8))
    elif k == 'court':
        add('door_a' if rng.random() < .6 else 'door_b', L*rng.uniform(.25, .75), 0)
        for i in range(int(L/2.0)): add('win_shut' if rng.random() < .6 else 'win_lat', (i+.5)*L/max(1, int(L/2.0)), .95)
        if rich and L > 4 and rng.random() < .7: att.append(dict(t='porch', u=L/2, z=2.55, w=L-.6))
    elif k == 'roof':
        z = e['zl']
        if h-z > 2.35 and L > 1.8: add('door_a', L*rng.uniform(.3, .7), z+.08)
        if h-z > 1.7 and L > 2.6:
            for i in range(int(L/2.2)): add('win_shut', (i+.5)*L/max(1, int(L/2.2)), z+.95)
    elif k == 'party' and L > 2.5 and rng.random() < .3: add('vent', L*rng.uniform(.3, .7), h-1.0)
    if two and k in ('street','court'):
        zf = h1+.25; n = max(1, int(L/2.1)); balc = k == 'street' and L > 3.4 and rng.random() < (.42 if rich else .16)
        if balc and add('door_b', L/2, zf+.05): att.append(dict(t='balcony', u=L/2, z=zf, w=min(3.2, L-1)))
        f = 'win_arch' if rich and rng.random() < .55 else 'win_lat' if rng.random() < .45 else 'win_shut'
        for i in range(n):
            if rng.random() < .85: add(f, (i+.5)*L/n, zf+(.65 if f == 'win_arch' else .85))
        if rng.random() < .55: att.append(dict(t='viga', z=h1-.12, step=rng.uniform(.75, 1.0)))
    if k in ('street','court') and rng.random() < .72 or (k in ('party','roof') and rng.random() < .3): att.append(dict(t='viga', z=h-.38, step=rng.uniform(.7, 1.0)))
    if k in ('street','court','party') and rng.random() < .5: att.append(dict(t='spout', u=L*rng.uniform(.15, .85), z=h-.02))
    if k in ('street','roof') and L > 2.6 and h > 2.8 and rng.random() < (.12 if rich else .06): att.append(dict(t='kilim', u=L*rng.uniform(.3, .7), z=h+.42, c=rng.randrange(6)))
    return op, att

TINT = dict(common=[(.70,.57,.43),(.63,.53,.42),(.75,.63,.49),(.58,.48,.37),(.68,.56,.45),(.79,.69,.56),(.66,.51,.37),(.55,.47,.39)], rich=[(.80,.67,.52),(.86,.77,.64),(.72,.57,.43),(.79,.65,.49)],
 noble=[(.86,.76,.62),(.80,.62,.46),(.85,.72,.55)], shop=[(.76,.60,.43),(.82,.70,.54),(.70,.52,.38),(.74,.62,.48)], work=[(.58,.47,.37),(.62,.50,.38),(.55,.45,.37)], soldier=[(.64,.53,.42),(.68,.55,.42)])

def dress(ctx):
    C, rng, hf = ctx['C'], ctx['rng'], ctx['hf']; items = []; occ = Occ(); X = ctx
    clear = unary_union([LineString(st['pts']).buffer(max(1.5, st['w']*.30)) for st in X['streets']]+[Point(g['x'], g['y']).buffer(7) for g in X['gates']]); pclear = prep(clear)
    built = unary_union([h['lot'] for h in X['houses']]+[s['g'] for s in X['specials']]); wallb = LineString(X['wall']).buffer(3.3); pwall = prep(wallb)
    for h in X['houses']:
        for r in h['rooms']: occ.add(r[0].buffer(-.05))
    for s in X['specials']: occ.add(s['g'].buffer(.2))
    lowcam = [(q[1][0], q[1][1], q[2][0]-q[1][0], q[2][1]-q[1][1]) for q in C.CAMS if q[1][2] < 5]
    def near_cam(name, x, y):
        for cx, cy, dx, dy in lowcam:
            d = math.hypot(x-cx, y-cy)
            if d < 2.6: return True
            if d < (11. if name.startswith('man') else 7.5 if name.startswith(('horse', 'camel', 'banner', 'cart', 'tent', 'ger', 'hay')) else 0) and ((x-cx)*dx+(y-cy)*dy)/(d*math.hypot(dx, dy)) > .55: return True
        return False
    def put(name, x, y, rot=0, sc=1., c=0, z=None, foot=None, force=False, grow=.05, keep_clear=True):
        f = foot or FOOT.get(name.split(':')[0]) or FOOT.get(name.split('_')[0]) or (.6, .6); p = orect(x, y, rot, f[0]*sc, f[1]*sc, grow)
        if not force and ((keep_clear and pclear.intersects(p)) or occ.hit(p) or pwall.intersects(p)): return False
        if not name.startswith(('stall', 'goods', 'hauz', 'fence')) and near_cam(name, x, y): return False
        occ.add(p); items.append([name, round(x, 3), round(y, 3), round(hf.z(x, y) if z is None else z, 3), round(rot % 360, 1), round(sc, 3), c]); return True
    X['put'] = put; pmain = prep(max(LT.polys(X['street_area'].buffer(-.5)), key=lambda q: q.area).buffer(.12)); pwide = prep(unary_union([X['sgeo'], X['ogeo']])); pst = prep(X['street_area'])
    # ================= 民居 =================
    for h in X['houses']:
        base = rng.choice(TINT[h['kind']]); j = rng.uniform(.92, 1.08); h['tint'] = [round(min(1, (a*rng.uniform(.98, 1.02))**1.5*.62*j), 3) for a in base]+[round(rng.uniform(0, 1), 2)]
        cand = []
        for ri, r in enumerate(h['rooms_out']):
            n = len(r['ring'])
            for ei, e in enumerate(r['edges']):
                if e['kind'] == 'street': 
                    A, B = r['ring'][ei], r['ring'][(ei+1) % n]; L = math.dist(A, B)
                    if L < 1.95: continue
                    g_ = [t for t in (.25, .35, .5, .65, .75) if pmain.contains(Point(A[0]+(B[0]-A[0])*t+(B[1]-A[1])/L*1.05, A[1]+(B[1]-A[1])*t-(B[0]-A[0])/L*1.05))]
                    cand.append((L+(3 if r['tag'] == 'wall' and L > 2.4 else 0)+(100 if g_ else 0), ri, ei, g_))
        mc = max(cand) if cand else (0, -1, -1, None); main = mc[1:3]; has_court = h['court'] is not None
        for ri, r in enumerate(h['rooms_out']):
            n = len(r['ring'])
            for ei, e in enumerate(r['edges']):
                a, b = r['ring'][ei], r['ring'][(ei+1) % n]; L = math.dist(a, b)
                if L < .8: e['open'], e['att'] = [], []; continue
                e['open'], e['att'] = facade(r, e, L, h, rng, (ri, ei) == main, mc[3] if (ri, ei) == main else None)
                if (ri, ei) == main:
                    dr = [o_ for o_ in e['open'] if o_['fill'].startswith('door') and o_['z'] == 0]
                    if dr: q_ = dr[0]['u']/L; dx, dy = a[0]+(b[0]-a[0])*q_, a[1]+(b[1]-a[1])*q_; nx, ny = (b[1]-a[1])/L, -(b[0]-a[0])/L; h['door'] = [round(dx, 2), round(dy, 2), round(nx, 3), round(ny, 3)]; occ.add(orect(dx+nx*.75, dy+ny*.75, math.degrees(math.atan2(b[1]-a[1], b[0]-a[0])), 1.3, 1.3))
    for h in X['houses']:                                              # 第二遍: 门前已预留, 再摆杂物
        has_court = h['court'] is not None
        for ri, r in enumerate(h['rooms_out']):
            n = len(r['ring'])
            for ei, e in enumerate(r['edges']):
                a, b = r['ring'][ei], r['ring'][(ei+1) % n]; L = math.dist(a, b)
                if e['kind'] == 'street' and r['tag'] != 'wall' and L > 2.2:   # 临街杂物, 贴墙
                    ux, uy = (b[0]-a[0])/L, (b[1]-a[1])/L; nx, ny = uy, -ux; rot = math.degrees(math.atan2(uy, ux))
                    choice = dict(work=['firewood','barrel','rack_hide','pots','bricks','crate','wheel','grind'], shop=['sacks','barrel','pots','crate','basket','jugs','bench','rack_carpet','bales'], soldier=['rack_spear','barrel','hay','rack_saddle','bench','crate'], noble=['bench','pot_big','jugs'], rich=['bench','pots','barrel','jugs','pot_big'], common=['firewood','pots','barrel','bench','sacks','basket','jugs','haybale','rubble','bucket','cart','wheel'])[h['kind']]
                    for _ in range(rng.choice([0, 1, 1, 2, 3]) if L > 4 else rng.choice([0, 1])):
                        it = rng.choice(choice); w, d = FOOT[it]
                        if w > L-.8: continue
                        u = rng.uniform(w/2+.3, L-w/2-.3)
                        if any(abs(o['u']-u) < (o['w']+w)/2+.1 and o['z'] < 1.0 for o in e['open']): continue
                        off = d/2+.12
                        if not pwide.contains(Point(a[0]+ux*u+nx*1.6, a[1]+uy*u+ny*1.6)):        # 窄巷: 只放浅物且保留通道
                            if d > .72 or rng.random() < .55: continue
                            occ.add(orect(a[0]+ux*u+nx*(d+.85), a[1]+uy*u+ny*(d+.85), rot, w+.8, 1.2))
                        put(it, a[0]+ux*u+nx*off, a[1]+uy*u+ny*off, rot+rng.uniform(-4, 4), c=rng.randrange(8))
        # 屋顶
        for r in h['rooms_out']:
            if r['tag'] == 'wall': continue
            p = Polygon(r['ring']).buffer(-.75)
            if p.is_empty or p.area < 4: continue
            z = h['z']+r['h']; e0 = max(range(len(r['ring'])), key=lambda i: math.dist(r['ring'][i], r['ring'][(i+1) % len(r['ring'])])); a, b = r['ring'][e0], r['ring'][(e0+1) % len(r['ring'])]; rot = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
            ro = Occ(); top = r['h'] >= max(q['h'] for q in h['rooms_out'])-.5
            def rput(name, w, d, tries=8, c=0, inset=0, sc=1):
                bx = p.bounds
                for _ in range(tries):
                    x, y = rng.uniform(bx[0], bx[2]), rng.uniform(bx[1], bx[3]); g = orect(x, y, rot, w, d)
                    if p.buffer(.3).contains(g) and not ro.hit(g): ro.add(g); items.append([name, round(x, 3), round(y, 3), round(z, 3), round(rot+(180 if rng.random() < .5 else 0), 1), sc, c]); return True
            q = rng.random()
            if q < .17: rput('roof_canopy', 3.0, 2.5, c=rng.choice([0, 0, 0, 1, 2, 5]))
            elif q < .30: rput('roof_pergola', 3.4, 3.0)
            elif q < .46: rput('roof_shed', 2.2, 1.9)
            if rng.random() < .5: rput('chimney', .6, .6)
            if rng.random() < .22: rput('roof_hatch', 1.2, 1.2)
            for nm, pr in (('hay', .12), ('pots', .16), ('rack_dry', .12), ('basket', .15), ('firewood', .12), ('felt_roll', .06), ('sacks', .07), ('jugs', .1)):
                if rng.random() < pr: rput(nm, *FOOT[nm], c=rng.randrange(8), sc=.9)
            for e_i, e in enumerate(r['edges']):                      # 由矮屋顶上高屋顶的梯子
                if e['kind'] == 'hidden' and e['zl'] and 1.8 < e['zl']-r['h'] < 3.6 and rng.random() < .3:
                    a, b = r['ring'][e_i], r['ring'][(e_i+1) % len(r['ring'])]; L = math.dist(a, b)
                    if L > 2.2:
                        t = rng.uniform(.3, .7); nx, ny = -(b[1]-a[1])/L, (b[0]-a[0])/L
                        items.append(['ladder', round(a[0]+(b[0]-a[0])*t+nx*.62, 3), round(a[1]+(b[1]-a[1])*t+ny*.62, 3), round(z, 3), round(math.degrees(math.atan2(b[1]-a[1], b[0]-a[0])), 1), 1, 0])
        # 院子
        if h['court'] is not None:
            cp = h['court'].buffer(-.35); zc = h['z']-.05
            if not cp.is_empty:
                L_, W_, ang = LT.obb(cp); rot = math.degrees(ang)
                pc = prep(cp)
                def cput(nm, tries=10, c=0, sc=1., edge=False, **kw):
                    f = FOOT.get(nm.split(':')[0]) or FOOT.get(nm.split('_')[0]) or (1.2, 1.2); bx = cp.bounds
                    for _ in range(tries):
                        x, y = rng.uniform(bx[0], bx[2]), rng.uniform(bx[1], bx[3]); rr = rot+rng.choice([0, 90, 180, 270])
                        g = orect(x, y, rr, f[0]*sc, f[1]*sc)
                        if pc.contains(g) and (not edge or not cp.buffer(-1.6).contains(Point(x, y))) and put(nm, x, y, rr, sc, c, z=zc, **kw): return True
                if cp.area > 42 and rng.random() < .5: cput('ger_small', 14)
                if cp.area > 16 and rng.random() < .55: cput(rng.choice(['tree_elm','tree_mulberry']), foot=(1, 1), sc=rng.uniform(.55, .85))
                if rng.random() < .55: cput('tandoor', edge=True)
                if rng.random() < .3: cput('well', sc=.7)
                for nm, pr in (('firewood', .5), ('pots', .6), ('jugs', .4), ('hay', .3), ('rack_dry', .35), ('rack_carpet', .2), ('sacks', .3), ('basket', .5), ('bench', .35), ('haybale', .3), ('bucket', .4), ('horse_stand', .22), ('sheep', .3), ('sheep', .3), ('milk', .25), ('trough', .15)):
                    if rng.random() < pr: cput(nm, c=rng.randrange(8), edge=nm not in ('horse_stand', 'sheep'))
    # ================= 闲置地块 =================
    for v in X['vacant']:
        if v.area < 9 or X['cit'].distance(v) < 1: continue
        p = v.buffer(-.7); c = v.centroid
        if p.is_empty: continue
        P = max(LT.polys(p), key=lambda a: a.area); pp = prep(P); bx = P.bounds
        def vput(nm, tries=10, sc=1., c=0, foot=None, rot=None):
            f = foot or FOOT.get(nm) or FOOT.get(nm.split('_')[0]) or (1, 1)
            for _ in range(tries):
                x, y = rng.uniform(bx[0], bx[2]), rng.uniform(bx[1], bx[3]); r = rng.uniform(0, 360) if rot is None else rot
                if pp.contains(orect(x, y, r, f[0]*sc, f[1]*sc)) and put(nm, x, y, r, sc, c, foot=f): return True
        k = rng.random()
        if P.area > 60:
            if k < .4:
                for _ in range(int(P.area/70)+1): vput(rng.choice(['ger_white','ger_felt','ger_small']), 25)
                vput('cauldron'); vput('horse_stand', c=rng.randrange(8)); vput('rack_dry'); vput('cart'); vput('firewood')
            elif k < .7:
                for _ in range(int(P.area/35)+1): vput(rng.choice(['tree_elm','tree_mulberry']), foot=(2, 2), sc=rng.uniform(.6, 1))
                vput('well'); vput('bench'); [vput('shrub_a', foot=(1, 1)) for _ in range(4)]
            else:                                                        # 施工/修缮
                vput('bricks'); vput('bricks'); vput('scaffold'); vput('mortar'); vput('rubble'); vput('ladder'); vput('cart'); vput('hay')
        else:
            for nm in rng.sample(['firewood','hay','rubble','pots','barrel','haybale','bricks','cart','sacks'], 3): vput(nm, c=rng.randrange(8))
            if k < .5: vput(rng.choice(['tree_elm','tree_mulberry']), foot=(1, 1), sc=rng.uniform(.5, .8))
    # ================= 公共空间 =================
    for o in X['opens']: zone(o, ctx, put, rng, hf)
    if not X['cit'].is_empty: citadel(X, put, rng, hf)
    for fn in getattr(C, 'EXTRA', []): fn(ctx, put, rng, hf)
    # ================= 街道树、火盆、旗 =================
    for st in X['streets']:
        P = st['pts']; d = 0
        for i in range(1, len(P)):
            d += math.dist(P[i], P[i-1])
            if d > 13:
                d = rng.uniform(-3, 2); t = P[i]-P[i-1]; t = t/np.linalg.norm(t); sd = rng.choice([-1, 1]); q = P[i]+np.array([-t[1], t[0]])*sd*(st['w']/2-.45)
                r = math.degrees(math.atan2(t[1], t[0])); k = rng.random()
                if st['surf'] == 'stone': put('banner' if k < .55 else 'brazier', q[0], q[1], r, c=rng.randrange(3), keep_clear=False)
                elif k < .3: put('tree_elm', q[0], q[1], rng.uniform(0, 360), rng.uniform(.5, .75), foot=(.7, .7), keep_clear=False)
                elif k < .4: put('horse_stand', *(P[i]+np.array([-t[1], t[0]])*sd*(st['w']/2-.7)), r, c=rng.randrange(8), keep_clear=False)
                elif k < .5: put('cart', *(P[i]+np.array([-t[1], t[0]])*sd*(st['w']/2-1.1)), r, keep_clear=True)
    for st in X['streets']:                                            # 行人、驮马、贴边杂物
        P = st['pts']; n = len(P)
        for i in range(2, n-2):
            t = P[i+1]-P[i-1]; t = t/np.linalg.norm(t); nn = np.array([-t[1], t[0]]); r = math.degrees(math.atan2(t[1], t[0])); hw = st['w']/2
            if rng.random() < (.30 if st['surf'] == 'stone' else .17):
                o = rng.uniform(-hw+.9, hw-.9); q = P[i]+nn*o; dr = rng.choice([90, -90]); put(rng.choice(['man_walk','man_walk','man_walk','man_carry','man_stand','man_talk']), q[0], q[1], r+dr+rng.uniform(-14, 14), keep_clear=False)
            if rng.random() < .028: o = rng.uniform(-hw*.4, hw*.4); q = P[i]+nn*o; d2 = rng.choice([0, 180]); put(rng.choice(['horse_walk','horse_walk','camel_stand']), q[0], q[1], r+d2, c=rng.randrange(8), keep_clear=False) and put('man_walk', q[0]+t[0]*2*(1 if d2 == 0 else -1), q[1]+t[1]*2*(1 if d2 == 0 else -1), r+(90 if d2 == 0 else -90), keep_clear=False)
            if rng.random() < .20: sd = rng.choice([-1, 1]); nm = rng.choice(['sacks','barrel','basket','pots','jugs','crate','bucket','haybale','firewood','bench','sack','rubble']); q = P[i]+nn*sd*(hw-FOOT[nm][1]/2-.05); put(nm, q[0], q[1], r+(180 if sd > 0 else 0)+rng.uniform(-9, 9), c=rng.randrange(8), keep_clear=False)
    # ================= 城门 =================
    for g in X['gates']:
        f = math.radians(g['face']); fx, fy = math.cos(f), math.sin(f); sx, sy = -fy, fx
        for side in (-1, 1):
            for nm, a, b in (('brazier', 8.5, 5.2), ('banner', 10, 6.0), ('rack_spear', -9.5, 6.2), ('barrel', -12, 6.6), ('horse_armor', 13, 7.4), ('banner', -8.6, 5.0), ('man_guard', 7.2, 3.4), ('man_guard', -7.4, 3.6)):
                if g['kind'] == 'main' or nm in ('brazier', 'banner', 'man_guard'): put(nm, g['x']+fx*a+sx*b*side, g['y']+fy*a+sy*b*side, g['face']+90, c=rng.randrange(3), keep_clear=False)
        if g['kind'] == 'main':                                         # 门外拒马与查验棚
            for k in (-1, 1):
                for a in (16, 21, 26): put('chevaux', g['x']+fx*a+sx*(6.6+a*.1)*k, g['y']+fy*a+sy*(6.6+a*.1)*k, g['face'], foot=(3, 1.2), keep_clear=False)
            put('stall_b', g['x']+fx*15+sx*11, g['y']+fy*15+sy*11, g['face']+90, c=1); put('table', g['x']+fx*11.6+sx*9.6, g['y']+fy*11.6+sy*9.6, g['face'])
    outside(ctx, put, rng, hf, items, occ)
    return items

THEME = dict(spice=['goods_spice','goods_spice','goods_grain','goods_fruit'], silk=['goods_silk','goods_silk','goods_carpet'], fur=['goods_fur','goods_leather','goods_fur'], arms=['goods_arms','goods_arms','goods_bow','goods_armor'], pot=['goods_pots','goods_metal','goods_pots'], food=['goods_fruit','goods_bread','goods_grain','goods_dairy'], tack=['goods_saddle','goods_leather','goods_saddle'], mix=['goods_pots','goods_spice','goods_silk','goods_fur','goods_metal','goods_fruit'])

def zone(o, ctx, put, rng, hf):
    g = o['g']; k = o['kind']; C = ctx['C']; b = g.bounds; pg = prep(g.buffer(-.6)); L, W, ang = LT.obb(g); rot = math.degrees(ang); c = g.centroid
    def rnd(nm, n, tries=12, inner=0, rotf=None, **kw):
        for _ in range(n):
            for _ in range(tries):
                x, y = rng.uniform(b[0], b[2]), rng.uniform(b[1], b[3])
                if pg.contains(Point(x, y)) and (not inner or g.buffer(-inner).contains(Point(x, y))) and put(nm() if callable(nm) else nm, x, y, rotf() if rotf else rng.uniform(0, 360), c=rng.randrange(8), **kw): break
    def crowd(n, g_=0):
        rnd(lambda: rng.choice(['man_walk','man_stand','man_talk','man_carry','man_walk']), n, keep_clear=False)
        for _ in range(g_):                                        # 三两成群交谈
            for _ in range(12):
                x, y = rng.uniform(b[0], b[2]), rng.uniform(b[1], b[3])
                if pg.contains(Point(x, y)) and put('man_talk', x, y, (q0 := rng.uniform(0, 360)), keep_clear=False):
                    for i in range(rng.choice([1, 2, 2, 3])): a = math.radians(q0-90)+rng.uniform(-.8, .8); put(rng.choice(['man_stand','man_talk']), x+math.cos(a)*1.05, y+math.sin(a)*1.05, math.degrees(a)-90+rng.uniform(-20, 20), keep_clear=False, grow=0)
                    break
    if k == 'plaza':
        for row in getattr(C, 'ROWS', []):
            (x0, y0), (x1, y1), face, themes = row; R = math.dist((x0, y0), (x1, y1)); n = int(R/3.5); r = math.degrees(math.atan2(y1-y0, x1-x0)); f = math.radians(face)
            for i in range(n):
                if rng.random() < .1: continue
                t = (i+.5)/n; x = x0+(x1-x0)*t+rng.uniform(-.25, .25); y = y0+(y1-y0)*t+rng.uniform(-.35, .35); th = themes[min(len(themes)-1, int(t*len(themes)))]
                gd = rng.choice(THEME[th]); kind = rng.choices(['stall_a','stall_b','stall_ground'], [5, 4, 2])[0]; rr = math.degrees(f)+90+rng.uniform(-6, 6)
                if put(kind, x, y, rr, c=rng.randrange(8)):
                    h = .0 if kind == 'stall_ground' else 1; ctx.setdefault('goods', []); z = hf.z(x, y)
                    put(gd+('_g' if not h else ''), x, y, rr, c=rng.randrange(8), force=True, foot=(.1, .1), z=z)
                    if rng.random() < .8: put(rng.choice(['man_stand','man_talk','man_talk']) if h else 'man_sit', x-math.cos(f)*(.35 if h else .75), y-math.sin(f)*(.35 if h else .75), rr, force=True, foot=(.3, .3))
                    for _ in range(rng.choice([0, 1, 1, 2, 3])):
                        a = f+rng.uniform(-.7, .7); d = rng.uniform(1.9, 2.7); put(rng.choice(['man_stand','man_talk','man_walk','man_stand','man_carry']), x+math.cos(a)*d, y+math.sin(a)*d, rr+180+rng.uniform(-35, 35), grow=0, keep_clear=False)
                    for _ in range(rng.choice([1, 2, 2])):                  # 摊位后方存货
                        a = f+math.pi+rng.uniform(-.5, .5); put(rng.choice(['sacks','crate','barrel','basket','bales','jugs']), x+math.cos(a)*2.05, y+math.sin(a)*2.05, rr, c=rng.randrange(8), grow=0)
        for nm, x, y, r in getattr(C, 'PLAZA_FIX', []): put(nm, x, y, r, force=True)
        rnd('cart', 4); rnd('horse_stand', 5); rnd('horse_armor', 2); rnd('camel_sit', 3); rnd('camel_stand', 3); rnd('bales', 9); rnd('sacks', 9); rnd('basket', 9); rnd('barrel', 7); rnd('saddlebags', 6); rnd('stall_ground', 6); rnd('haybale', 4); rnd('jugs', 6); crowd(16, 8)
    elif k == 'maidan':
        put('tug9', c.x, c.y, rot, force=True, foot=(5, 5)); 
        for i in range(8):
            a = i/8*math.tau; put('banner', c.x+math.cos(a)*7.4, c.y+math.sin(a)*6.2, math.degrees(a), c=i % 3)
        crowd(4, 3); rnd('man_guard', 7); rnd('drum', 2); rnd('rack_spear', 4, rotf=lambda: rot); rnd('rack_bow', 2, rotf=lambda: rot); rnd('horse_armor', 5); rnd('brazier', 4)
    elif k == 'horse':
        spf = unary_union([q_['g'] for q_ in ctx['specials']]).buffer(3.6); gg = g.difference(spf); q = gg.buffer(-2.4); a = max(LT.polys(q), key=lambda t: t.area); mr = a.minimum_rotated_rectangle; cs = list(mr.exterior.coords)[:4]; e1 = np.array(cs[1])-cs[0]; e2 = np.array(cs[3])-cs[0]
        if np.linalg.norm(e1) < np.linalg.norm(e2): cs = cs[1:]+cs[:1]; e1 = np.array(cs[1])-cs[0]; e2 = np.array(cs[3] if len(cs) > 3 else cs[-1])-cs[0]
        o0 = np.array(cs[0]); L1, L2 = np.linalg.norm(e1), np.linalg.norm(e2); u, v = e1/L1, e2/L2; r1 = math.degrees(math.atan2(u[1], u[0]))
        pens = [(L1*.04, L1*.30, L2*.05, L2*.40), (L1*.36, L1*.62, L2*.05, L2*.40), (L1*.68, L1*.95, L2*.05, L2*.40), (L1*.04, L1*.30, L2*.62, L2*.95), (L1*.68, L1*.95, L2*.62, L2*.95)]
        for (a0, a1, b0, b1) in pens:
            P = [o0+u*x+v*y for x, y in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
            if not all(gg.buffer(.6).contains(Point(p)) for p in P): 
                P = None; continue
            pen(P, put, rng, gate=rng.choice([0, 2])); cc = sum(P)/4
            for _ in range(rng.randint(3, 5)):
                for _ in range(10):
                    p = cc+u*rng.uniform(-.4, .4)*(a1-a0)+v*rng.uniform(-.36, .36)*(b1-b0)
                    if put(rng.choice(['horse_stand','horse_graze','horse_look','horse_walk']), p[0], p[1], rng.uniform(0, 360), rng.uniform(.94, 1.04), c=rng.randrange(8), keep_clear=False): break
            p = P[1]+(P[2]-P[1])*.5-u*1.0; put('trough', p[0], p[1], r1+90, keep_clear=False)
        m = o0+u*L1*.5+v*L2*.78; put('platform', m[0], m[1], r1, foot=(5, 4)); put('horse_armor', m[0], m[1], r1+20, z=hf.z(*m)+.62, force=True, c=3)
        crowd(10, 6); rnd('hay', 5); rnd('haybale', 10); rnd('rack_saddle', 5, rotf=lambda: r1); rnd('cart_hay', 2); rnd('horse_stand', 9); rnd('horse_look', 5); rnd('horse_armor', 4); rnd('firepit', 1); rnd('sacks', 4); rnd('bench', 3); rnd('bucket', 5); rnd('tent', 2); rnd('trough', 2, rotf=lambda: r1); rnd('barrel', 3); rnd('banner', 4)
    elif k == 'train':
        ux, uy = math.cos(ang), math.sin(ang); n = 5
        for i in range(n):
            t = (i-(n-1)/2)*3.1; x = c.x+ux*(L/2-3.5)-uy*t; y = c.y+uy*(L/2-3.5)+ux*t; put('target', x, y, rot-90, keep_clear=False)
        for i in range(5):
            t = (i-2)*3.0; put('dummy', c.x-ux*2-uy*t*.9+rng.uniform(-1, 1), c.y-uy*2+ux*t*.9, rng.uniform(0, 360), keep_clear=False)
        rnd('man_guard', 5); crowd(3, 2); rnd('rack_bow', 3); rnd('rack_spear', 3); rnd('horse_armor', 6); rnd('haybale', 5); rnd('horse_stand', 3); rnd('banner', 3)
    elif k == 'hauz':
        put('hauz', c.x, c.y, rot, force=True, foot=(15, 12))
        for i in range(10):
            a = i/10*math.tau+.2; put('tree_elm' if i % 3 else 'tree_mulberry', c.x+math.cos(a)*10.6, c.y+math.sin(a)*9.4, rng.uniform(0, 360), rng.uniform(.9, 1.25), foot=(1.2, 1.2), keep_clear=False)
        crowd(6, 4); rnd('man_sit', 3); rnd('bench', 5); rnd('jugs', 5); rnd('bucket', 4); rnd('trough', 1); rnd('horse_drink', 2); rnd('stall_ground', 2)
    elif k == 'gers':
        crowd(4, 3); rnd('man_sit', 4); rnd('ger_white', 2, 30, 3); rnd('ger_felt', 5, 30, 2.5); rnd('ger_small', 3, 20, 2); rnd('cauldron', 3); rnd('horse_stand', 5); rnd('horse_graze', 3); rnd('cart', 3); rnd('rack_dry', 4); rnd('rack_hide', 2); rnd('hay', 3); rnd('sheep', 9); rnd('firewood', 4); rnd('milk', 4); rnd('felt_roll', 3); rnd('banner', 3)

def citadel(ctx, put, rng, hf):
    g = ctx['cit'].buffer(-7); b = g.bounds; sp = unary_union([s['g'].buffer(2.6) for s in ctx['specials']]); ax = unary_union([orect(s['at'][0]+math.cos(math.radians(s['face']))*(s['d']/2+9), s['at'][1]+math.sin(math.radians(s['face']))*(s['d']/2+9), s['face']-90, min(s['w'], 13), 18) for s in ctx['specials'] if s['type'] in ('keep', 'audience', 'royal_ger')]+[Point(ctx['C'].CITADEL['gate_at']).buffer(12)]); free = prep(g.difference(sp)); clearax = prep(ax); g2 = prep(g.difference(sp).difference(ax)); z0 = {}
    def rnd(nm, n, **kw):
        for _ in range(n):
            for _ in range(18):
                x, y = rng.uniform(b[0], b[2]), rng.uniform(b[1], b[3]); q = nm() if callable(nm) else nm
                if (g2 if not q.startswith(('man', 'horse', 'brazier', 'banner')) else free).contains(Point(x, y)) and put(q, x, y, rng.uniform(0, 360), kw.get('sc', 1.) if not callable(kw.get('sc')) else kw['sc'](), c=rng.randrange(8), foot=kw.get('foot'), grow=kw.get('grow', .1)): break
    rnd('ger_white', 3, grow=1.); rnd('ger_felt', 3, grow=.8); rnd('tree_elm', 6, foot=(2, 2), sc=lambda: rng.uniform(.8, 1.15)); rnd('tree_mulberry', 4, foot=(2, 2), sc=lambda: rng.uniform(.8, 1.1))
    for nm, n in (('man_guard', 14), ('man_talk', 6), ('man_walk', 7), ('man_stand', 6), ('horse_armor', 9), ('rack_spear', 5), ('rack_bow', 4), ('rack_saddle', 3), ('armor', 3), ('brazier', 9), ('banner', 10), ('trough', 3), ('haybale', 6), ('cart', 2), ('barrel', 5), ('bench', 6), ('well', 1), ('chest', 3), ('cauldron', 2), ('drum', 1), ('target', 2), ('ger_cart', 1), ('firewood', 3), ('sacks', 4), ('pot_big', 4)): rnd(nm, n)
def pen(P, put, rng, gate=0, step=2.4):
    for i in range(4):
        a, b = np.array(P[i]), np.array(P[(i+1) % 4]); L = np.linalg.norm(b-a); n = max(1, round(L/step)); r = math.degrees(math.atan2(*(b-a)[::-1]))
        for j in range(n):
            if i == gate and j == n//2: continue
            m = a+(b-a)*(j+.5)/n; put('fence', m[0], m[1], r, force=True, foot=(L/n, .15)); 
            if abs(L/n-step) > 1.3: pass

def outside(ctx, put, rng, hf, items, occ):
    C = ctx['C']; ring = ctx['ring']; far = prep(ring.buffer(9)); river = LineString(C.RIVER); roads = unary_union([LineString(p).buffer(w/2+.4) for p, w in C.ROADS]); pr = prep(roads); rv = prep(river.buffer(C.RIVER_W*.62)); fields = prep(unary_union([Polygon(f) for f in C.FIELDS]))
    def ok(x, y, r=1, road=True):
        q = Point(x, y).buffer(r); return not far.intersects(q) and not rv.intersects(q) and not (road and pr.intersects(q))
    for cp in C.CAMPS:
        x0, y0 = cp['at']; R = cp['r']
        if cp['kind'] == 'ordu':                                     # 古列延: 环形列帐, 首领大帐居中
            put('ger_white', x0, y0, rng.uniform(0, 360), 1.25); put('tug', x0+5.6, y0+2.5); put('ger_cart', x0-8, y0-7, rng.uniform(0, 360))
            for i in range(cp['n']):
                a = i/cp['n']*math.tau+rng.uniform(-.08, .08); r = R*rng.uniform(.62, .84); x, y = x0+math.cos(a)*r, y0+math.sin(a)*r*.86
                if ok(x, y, 4) and put(rng.choices(['ger_white','ger_felt','ger_small'], [3, 5, 3])[0], x, y, math.degrees(math.atan2(y0-y, x0-x))+90, rng.uniform(.92, 1.08), c=rng.randrange(3)):
                    for nm in rng.sample(['cart','firewood','rack_dry','milk','cauldron','felt_roll','rack_hide','rack_saddle','horse_stand','horse_graze','haybale','banner','bucket','sacks'], 6):
                        for _ in range(5):
                            q = rng.uniform(0, math.tau); d = rng.uniform(4.2, 6.6)
                            if ok(x+math.cos(q)*d, y+math.sin(q)*d) and put(nm, x+math.cos(q)*d, y+math.sin(q)*d, rng.uniform(0, 360), c=rng.randrange(8)): break
            for _ in range(int(R*.45)):
                a = rng.uniform(0, math.tau); r = R*rng.uniform(.15, 1.0); x, y = x0+math.cos(a)*r, y0+math.sin(a)*r
                if ok(x, y): put(rng.choice(['man_walk','man_stand','man_talk','man_sit','man_carry']), x, y, rng.uniform(0, 360))
            for s in range(2 if R > 45 else 1):                         # 围栏
                a = rng.uniform(0, math.tau); cx, cy = x0+math.cos(a)*R*.36, y0+math.sin(a)*R*.36
                P = [(cx-7, cy-5.6), (cx+7, cy-5.6), (cx+7, cy+5.6), (cx-7, cy+5.6)]
                if all(ok(*p) for p in P): pen(P, put, rng, 0); [put('sheep' if s else rng.choice(['horse_stand','horse_graze']), cx+rng.uniform(-6, 6), cy+rng.uniform(-4.6, 4.6), rng.uniform(0, 360), c=rng.randrange(8)) for _ in range(12 if s else 6)]
            for _ in range(int(R*.55)):
                a = rng.uniform(0, math.tau); r = R*rng.uniform(1.05, 2.1); x, y = x0+math.cos(a)*r, y0+math.sin(a)*r
                if ok(x, y, 2): put(rng.choices(['horse_graze','horse_stand','horse_walk','sheep'], [5, 2, 2, 5])[0], x, y, rng.uniform(0, 360), c=rng.randrange(8))
        else:
            for i in range(cp['n']):
                a = i/cp['n']*math.tau; x, y = x0+math.cos(a)*R*.7, y0+math.sin(a)*R*.7
                if ok(x, y, 3): put('tent', x, y, math.degrees(a)-90, c=rng.randrange(8))
            for nm, n in (('man_stand', 6), ('man_talk', 7), ('man_sit', 5), ('man_carry', 4), ('camel_sit', 9), ('camel_stand', 7), ('bales', 12), ('saddlebags', 12), ('cart', 4), ('firepit', 3), ('cauldron', 2), ('horse_stand', 4), ('sacks', 6), ('trough', 2), ('banner', 3), ('chest', 4), ('rack_carpet', 2)):
                for _ in range(n):
                    for _ in range(8):
                        a = rng.uniform(0, math.tau); r = R*math.sqrt(rng.random()); x, y = x0+math.cos(a)*r, y0+math.sin(a)*r
                        if ok(x, y, 1.5) and put(nm, x, y, rng.uniform(0, 360), c=rng.randrange(8)): break
    ox, oy = C.OVOO; put('ovoo', ox, oy, 0, foot=(8, 8)); [put('horse_stand', ox+9+i*2, oy+6, 80, c=i) for i in range(2)]
    for x, y in C.BALBAL: put('balbal', x, y, rng.uniform(0, 360), foot=(1, 1), sc=rng.uniform(.9, 1.2))
    for ln in C.POPLARS:
        l = LineString(ln); d = 0
        while d < l.length:
            p = l.interpolate(d); 
            if ok(p.x, p.y, 1.5): put('poplar', p.x+rng.uniform(-.6, .6), p.y+rng.uniform(-.6, .6), rng.uniform(0, 360), rng.uniform(.75, 1.2), foot=(1.2, 1.2))
            d += rng.uniform(4.2, 7)
    for f in C.FIELDS:                                                # 田埂旁草垛
        p = Polygon(f)
        for _ in range(7):
            x, y = rng.uniform(p.bounds[0], p.bounds[2]), rng.uniform(p.bounds[1], p.bounds[3])
            if p.contains(Point(x, y)) and ok(x, y, 2): put('hay', x, y, rng.uniform(0, 360), rng.uniform(1, 1.6))
    L = river.length                                                  # 河岸柳榆与灌丛
    for _ in range(170):
        p = river.interpolate(rng.uniform(0, L)); a = rng.uniform(0, math.tau); r = C.RIVER_W*.6+abs(rng.gauss(0, 9)); x, y = p.x+math.cos(a)*r, p.y+math.sin(a)*r
        if abs(x) < 700 and abs(y) < 700 and ok(x, y, 1.5): put(rng.choices(['tree_elm','tree_mulberry','poplar','shrub_b'], [4, 2, 2, 5])[0], x, y, rng.uniform(0, 360), rng.uniform(.7, 1.35), foot=(1.6, 1.6))
    for _ in range(260):                                              # 草原上的零星松、灌木、巨石
        a = rng.uniform(0, math.tau); r = 190+520*rng.random()**1.3; x, y = math.cos(a)*r, math.sin(a)*r
        if ok(x, y, 3) and not fields.contains(Point(x, y)):
            z = hf.z(x, y); put(rng.choices(['pine','shrub_a','shrub_b','boulder_a','boulder_b','boulder_c','tree_elm'], [3 if z > 7 else 1, 6, 5, 4, 4, 4, 1])[0], x, y, rng.uniform(0, 360), rng.uniform(.7, 1.5), foot=(2, 2))
