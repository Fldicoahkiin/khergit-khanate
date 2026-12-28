"""规划后处理(不消耗随机数, 不改变城市面貌)：毡帐门前净空自动转向, 民居门前清障。"""
import math
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from .terrain import GER_R
from .dress import FOOT, orect
SOFT = ('goods', 'man', 'carpet', 'kilim', 'banner', 'roof', 'chimney', 'ladder', 'shrub')
def foot(i):
    f = FOOT.get(i[0]) or FOOT.get(i[0].split('_')[0]) or (.6, .6); return orect(i[1], i[2], i[4], f[0]*i[5], f[1]*i[5])
def refine(items, houses, specials, wall, hf, doors):
    blk = [Polygon(r['ring']).buffer(0) for h in houses for r in h['rooms_out']]+[s['g'] for s in specials]+[LineString(wall).buffer(2.6)]; T = STRtree(blk)
    gi = [k for k, i in enumerate(items) if i[0] in GER_R]; ring = Polygon(wall); turned = 0; stuck = []
    ob = [(k, foot(i)) for k, i in enumerate(items) if not i[0].startswith(SOFT) and abs(hf.z(i[1], i[2])-i[3]) < .6]; O = STRtree([p for _, p in ob])
    for k in gi:
        i = items[k]; R = GER_R[i[0]]*i[5]; best = None
        def clear(rot):
            a = math.radians(rot); dx, dy = math.sin(a), -math.cos(a); L = LineString([(i[1]+dx*(R+.25), i[2]+dy*(R+.25)), (i[1]+dx*(R+2.5), i[2]+dy*(R+2.5))]).buffer(.72, cap_style=2)
            return sum(blk[j].intersection(L).area for j in T.query(L))*3+sum(ob[j][1].intersection(L).area for j in O.query(L) if ob[j][0] != k)
        for d in (0, 20, -20, 40, -40, 60, -60, 85, -85, 110, -110, 140, -140, 180):
            c = clear(i[4]+d)
            if best is None or c < best[0]-.02: best = (c, d)
            if c < .02: break
        if best[1]: items[k] = i[:4]+[round((i[4]+best[1]) % 360, 1)]+i[5:]; turned += 1
        if best[0] > .3 and ring.contains(Point(i[1], i[2])): stuck.append((round(i[1], 1), round(i[2], 1), round(best[0], 2)))
    drop = set(); ob = [(k, foot(i)) for k, i in enumerate(items) if not i[0].startswith(('goods', 'man', 'roof', 'chimney', 'ger', 'tree'))]; O = STRtree([p for _, p in ob])
    for dx, dy, nx, ny in doors:                       # 正门前 1.3×1.5 m 不得有杂物
        L = LineString([(dx+nx*.1, dy+ny*.1), (dx+nx*1.6, dy+ny*1.6)]).buffer(.62, cap_style=2)
        for j in O.query(L):
            k, p = ob[j]
            if p.intersection(L).area > .04 and items[k][3] < hf.z(dx+nx, dy+ny)+1.: drop.add(k)
    return [i for k, i in enumerate(items) if k not in drop], turned, len(drop), stuck

def fix_doors(houses, specials, street_area):
    """正门朝着自家房间(出不去)的, 移到真正临街的墙段; 与新门冲突的窗洞让位"""
    from . import lots as LT
    main = max(LT.polys(street_area.buffer(-.5)), key=lambda q: q.area).buffer(.14); bl = [Polygon(r['ring']).buffer(0) for h in houses for r in h['rooms_out']]+[s['g'] for s in specials]; T = STRtree(bl); moved = 0; bad = []
    def free(x, y, nx, ny): L = LineString([(x+nx*.12, y+ny*.12), (x+nx*1.25, y+ny*1.25)]).buffer(.3, cap_style=2); return main.contains(Point(x+nx*1.05, y+ny*1.05)) and all(bl[j].intersection(L).area < .02 for j in T.query(L))
    for h in houses:
        d = h.get('door')
        if not d or free(*d): continue
        best = None
        for r in h['rooms_out']:
            n = len(r['ring'])
            for ei, e in enumerate(r['edges']):
                a, b = r['ring'][ei], r['ring'][(ei+1) % n]; L = math.dist(a, b)
                if e['kind'] not in ('street', 'party', 'court') or L < 1.95 or r['h'] < 2.36: continue
                nx, ny = (b[1]-a[1])/L, -(b[0]-a[0])/L
                for t in (.5, .4, .6, .3, .7, .22, .78):
                    u = round(L*t*20)/20
                    if u < .95 or u > L-.95: continue
                    x, y = a[0]+(b[0]-a[0])*u/L, a[1]+(b[1]-a[1])*u/L
                    if free(x, y, nx, ny): c = L+(4 if e['kind'] == 'street' else 0); best = max(best, (c, id(e), e, u, x, y, nx, ny), key=lambda q: q[0]) if best else (c, id(e), e, u, x, y, nx, ny); break
        for r in h['rooms_out']:                       # 拆掉原来的门
            n = len(r['ring'])
            for ei, e in enumerate(r['edges']):
                a, b = r['ring'][ei], r['ring'][(ei+1) % n]; L = max(math.dist(a, b), 1e-6)
                for o in [o for o in e.get('open', []) if o['fill'].startswith('door') and o['z'] == 0]:
                    if math.hypot(a[0]+(b[0]-a[0])*o['u']/L-d[0], a[1]+(b[1]-a[1])*o['u']/L-d[1]) < .1: e['open'].remove(o); e['att'] = [x for x in e['att'] if not (x['t'].startswith('awn') and abs(x['u']-o['u']) < .2)]
        if best:
            _, _, e, u, x, y, nx, ny = best; e['open'] = [o for o in e['open'] if not (abs(o['u']-u) < (o['w']+1.)/2+.32 and o['z'] < 2.35)]+[dict(u=round(u, 3), w=1.0, z=0, h=2.05, fill='door_a', arch=False, depth=.22)]; h['door'] = [round(x, 2), round(y, 2), round(nx, 3), round(ny, 3)]; moved += 1
        else: h['door'] = None; bad.append(h['id'])                # 四面被围: 视作邻户附屋, 不留假门
    return moved, bad
