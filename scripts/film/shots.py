"""演示片分镜与镜头路径。坐标写法:
  (x, y, h)                 世界坐标, h 为离地高
  ('keep'|'royal_ger'|'audience', x, y, z)   专用建筑的局部坐标(正面朝 -Y)
  ('ger_white'|'ger_felt', 参考x, 参考y, x, y, z)   离参考点最近的毡帐
  ('house', 户号, 房间号, 进深, 横移, 高)     民居: 以门口内墙面为原点, 进深向里为正"""
import json, math, os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FPS = 24
def S(name, city, secs, lens, cam, tgt, keys, ease=.25, ev=(0, 0)): return dict(ev=ev, name=name, city=city, secs=secs, lens=lens if isinstance(lens, tuple) else (lens, lens), cam=cam, tgt=tgt, keys=keys, ease=ease)
SHOTS = [
 # —— 图尔加 ——
 S('T01_鸟瞰', 'tulga', 7.5, (27, 30), [(-345, 262, 150), (-250, 214, 112), (-165, 160, 72)], [(-30, 10, 0), (0, -8, 0), (6, -18, 0)], 9),
 S('T02_斡耳朵', 'tulga', 4.5, 28, [(-338, 57, 2.5), (-318, 65, 2.2)], [(-200, 88, 5), (-190, 92, 5)], 9),
 S('T03_苍狼门', 'tulga', 6.0, (23, 21), [(-170, 97, 3.2), (-150, 81.4, 2.6), (-138, 72, 2.3), (-130.5, 66.1, 2.2)], [(-138, 72, 5.5), (-126, 62.6, 3.8), (-112, 50.5, 3.2), (-98, 42, 3.2)], 13),
 S('T04_大巴扎', 'tulga', 5.5, 23, [(-34, 25, 11), (-20, 23, 6), (-8, 21.8, 2.6)], [(20, 20, 1), (38, 20.5, 2), (46, 20.5, 2.4)], 11),
 S('T05_汗阶', 'tulga', 4.5, 22, [(-36, -16, 2.0), (-44, -30, 2.2)], [(-58, -62, 6), (-61, -70, 7)], 8),
 S('T06_金帐殿', 'tulga', 6.5, (20, 18), [('audience', -6.5, -21, 2.3), ('audience', -1.3, -12.6, 3.1), ('audience', -1.05, -7, 3.35), ('audience', -.95, -2.8, 3.35), ('audience', -.35, 1.0, 3.3)], [('audience', 0, 0, 3.6), ('audience', 0, 3, 3.4), ('audience', .2, 7, 3.2), ('audience', .2, 9, 3.2)], 12, ev=(0, .5)),
 S('T07_主堡大厅', 'tulga', 5.5, 18, [('keep', .9, -6.9, 3.3), ('keep', 1.25, -3.6, 3.2), ('keep', 1.35, .4, 3.1)], [('keep', .2, 4, 3.0), ('keep', .1, 6, 2.9), ('keep', 0, 8, 2.8)], 8),
 S('T08_汗王大帐', 'tulga', 4.5, 17, [('royal_ger', 1.1, -5.0, 2.8), ('royal_ger', -.4, -3.3, 2.5)], [('royal_ger', -.2, 2.6, 2.4), ('royal_ger', .2, 3.0, 2.2)], 5),
 S('T09_起居层', 'tulga', 3.5, 18, [('keep', 2.7, -6.4, 11.5), ('keep', 1.5, -5.0, 11.4)], [('keep', -6.6, 1.5, 10.5), ('keep', -6.9, 1.6, 10.4)], 4),
 S('T10_贵族宅', 'tulga', 7.0, (19, 17), [('house', 171, 1, -7.5, .5, 1.9), ('house', 171, 1, -3.2, .1, 1.72), ('house', 171, 1, .1, 0, 1.62), ('house', 171, 1, 1.5, .15, 1.6)], [('house', 171, 1, .5, 0, 1.7), ('house', 171, 1, 3.5, -.2, 1.45), ('house', 171, 1, 4.6, -2.4, 1.2), ('house', 171, 1, 4.6, -4.0, 1.1)], 14, ev=(0, .65)),
 # —— 纳拉 ——
 S('N01_鸟瞰', 'narra', 6.0, 30, [(-245, -140, 112), (-170, -185, 88), (-95, -200, 70)], [(0, 12, 8), (4, 14, 10), (2, 20, 10)], 9),
 S('N02_盘道', 'narra', 4.0, 21, [(-67.6, 48.6, 2.0), (-55, 54, 3.4)], [(-28, 62, 6), (-22, 68, 8)], 8),
 S('N03_堡院', 'narra', 4.5, 18, [(-15, 70, 2.0), (-14, 68, 7), (-12, 64, 13)], [(-24, 104, 7), (-23, 104, 8), (-22, 106, 7)], 10),
 S('N04_武备层', 'narra', 3.5, 18, [('keep', -3.2, -4.4, 8.0), ('keep', -1.4, -3.2, 7.9)], [('keep', 4.4, 2.9, 7.0), ('keep', 5.4, 2.6, 7.0)], 5),
 S('N05_牧民毡帐', 'narra', 3.5, 16, [('ger_white', -212, 78, .95, -2.15, 1.55), ('ger_white', -212, 78, .1, -1.55, 1.45)], [('ger_white', -212, 78, -.4, 1.5, .75), ('ger_white', -212, 78, .1, 1.6, .75)], 5),
 S('N06_富户宅', 'narra', 6.0, (19, 17), [('house', 72, 1, -6.5, -.6, 1.9), ('house', 72, 1, -2.8, -.1, 1.7), ('house', 72, 1, .2, 0, 1.6), ('house', 72, 1, 2.2, 0, 1.55)], [('house', 72, 1, .5, 0, 1.7), ('house', 72, 1, 3.5, 0, 1.4), ('house', 72, 1, 7.0, .2, 1.1)], 12, ev=(0, .65)),
 # —— 哈尔玛 ——
 S('H01_鸟瞰', 'halmar', 5.5, 30, [(-250, -190, 122), (-170, -165, 84), (-105, -130, 52)], [(0, 6, 0), (6, 4, 0), (8, 0, 0)], 9),
 S('H02_天马大市', 'halmar', 4.5, 21, [(-80, -60.5, 1.9), (-71, -55.8, 1.9)], [(-30, -32, 3.6), (-26, -30, 3.4)], 8),
 S('H03_驿站', 'halmar', 4.0, 18, [(-73, 7, 1.9), (-67, 11.5, 3.2)], [(-52, 22, 4), (-48, 24, 3.4)], 8),
 S('H04_三连广场', 'halmar', 5.0, 27, [(-104, -62, 27), (-66, -44, 18)], [(30, 24, 0), (40, 28, 0)], 10),
 S('H05_长桌大厅', 'halmar', 3.5, 18, [('keep', 2.0, -5.3, 3.35), ('keep', 3.0, -4.5, 3.2)], [('keep', 5.0, .3, 2.35), ('keep', 5.2, .6, 2.3)], 5, ev=(.6, .6)),
 # —— 伊查穆尔 ——
 S('I01_盐滩', 'ichamur', 5.0, 32, [(-385, -138, 3.0), (-340, -122, 7.5)], [(-60, 0, 9), (-40, 2, 9)], 8),
 S('I02_盐市广场', 'ichamur', 4.5, 21, [(-45, -8, 1.9), (-37, -5.8, 2.5)], [(14, 13, 4), (20, 12, 4)], 8),
 S('I03_中轴', 'ichamur', 4.0, 30, [(-54, 1.5, 2.0), (-34, 2.0, 3.6)], [(110, 6, 10), (110, 8, 10)], 8),
 S('I04_堡顶', 'ichamur', 4.0, 24, [('keep', 6.2, -4.6, 19.8), ('keep', 4.0, -7.0, 19.7)], [('keep', -14, -70, 2), ('keep', -26, -70, 0)], 7),
 S('I05_军户宅', 'ichamur', 3.5, 17, [('house', 139, 0, .5, .1, 1.62), ('house', 139, 0, 1.5, -.1, 1.58)], [('house', 139, 0, 3.5, -2.2, 1.05), ('house', 139, 0, 4.4, -2.0, 1.05)], 5, ev=(.6, .6)),
 # —— 资产库 ——
 S('Z01_资产库', 'kit', 7.0, (30, 27), [(-6, 7.5, 2.1), (4, 4.5, 3.2), (14, 1.5, 7.5), (22, -4, 15)], [(6, -5, .8), (13, -8, .6), (20, -16, .4), (24, -26, 0)], 14),
]
_c = {}
def city(c):
    if c not in _c: J = json.load(open(f'{ROOT}/plan/{c}.json')); z = np.load(f'{ROOT}/plan/{c}_height.npz'); _c[c] = (J, z['H'].astype(float), float(z['R']))
    return _c[c]
def ground(c, x, y):
    _, H, R = city(c); n = len(H); u, v = (min(max((q+R)/(2*R)*(n-1), 0), n-1.001) for q in (y, x)); i, j = int(u), int(v); a, b = u-i, v-j
    return (H[i, j]*(1-b)+H[i, j+1]*b)*(1-a)+(H[i+1, j]*(1-b)+H[i+1, j+1]*b)*a
def loc(c, p):
    if c == 'kit': return np.array(p, float)
    J = city(c)[0]
    if not isinstance(p[0], str): return np.array([p[0], p[1], ground(c, p[0], p[1])+p[2]])
    def at(o, z, rot, q): a = math.radians(rot); return np.array([o[0]+q[0]*math.cos(a)-q[1]*math.sin(a), o[1]+q[0]*math.sin(a)+q[1]*math.cos(a), z+q[2]])
    if p[0].startswith('ger_'): g = min((q for q in J['items'] if q[0] == p[0]), key=lambda q: math.hypot(q[1]-p[1], q[2]-p[2])); return at(g[1:3], g[3], g[4], np.array(p[3:])*g[5])
    if p[0] == 'house':
        h = next(q for q in J['houses'] if q['id'] == p[1]); r = next(q for q in h['interiors'] if q['ri'] == p[2]); d = r['doors'][0]; return np.array([d[0]+d[2]*p[3]-d[3]*p[4], d[1]+d[3]*p[3]+d[2]*p[4], h['z']+p[5]])
    s = next(q for q in J['specials'] if q['type'] == p[0]); return at(s['at'], s['z'], s['face']+90, p[1:])
def spline(P, t):
    n = len(P)-1
    if n == 1: return P[0]*(1-t)+P[1]*t
    s = np.r_[0, np.cumsum([max(1e-3, np.linalg.norm(b-a)) for a, b in zip(P[:-1], P[1:])])]; u = t*s[-1]; i = min(int(np.searchsorted(s, u, 'right'))-1, n-1); i = max(i, 0); h = s[i+1]-s[i]; x = (u-s[i])/h
    def tan(k): return (P[1]-P[0])/(s[1]-s[0]) if k == 0 else (P[n]-P[n-1])/(s[n]-s[n-1]) if k == n else ((P[k+1]-P[k])/(s[k+1]-s[k])*(s[k]-s[k-1])+(P[k]-P[k-1])/(s[k]-s[k-1])*(s[k+1]-s[k]))/(s[k+1]-s[k-1])
    return (2*x**3-3*x**2+1)*P[i]+(x**3-2*x**2+x)*h*tan(i)+(-2*x**3+3*x**2)*P[i+1]+(x**3-x**2)*h*tan(i+1)
def tspline(P, t):                                                     # 目标点按等分参数走, 与机位分段无关
    n = len(P)-1
    if n == 1: return P[0]*(1-t)+P[1]*t
    u = t*n; i = min(int(u), n-1); x = u-i; T = lambda k: (P[min(k+1, n)]-P[max(k-1, 0)])/(2 if 0 < k < n else 1); return (2*x**3-3*x**2+1)*P[i]+(x**3-2*x**2+x)*T(i)+(-2*x**3+3*x**2)*P[i+1]+(x**3-x**2)*T(i+1)
def ease(t, e):
    """两端各用 e 的时长加减速, 中间匀速"""
    if e <= 0: return t
    v = 1/(1-e); return v*t*t/(2*e) if t < e else 1-v*(1-t)**2/(2*e) if t > 1-e else v*(t-e/2)
def pose(s, t):
    """t∈[0,1] → (相机→世界 3x4, 焦距 mm)"""
    if 'P' not in s: s['P'] = [loc(s['city'], p) for p in s['cam']]; s['Q'] = [loc(s['city'], p) for p in s['tgt']]
    e = s['ease']*.5; k = .35*t+.65*ease(t, max(e, 1e-3)) if e else t; p = spline(s['P'], k); q = tspline(s['Q'], k); f = q-p; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, f); return np.c_[r, u, -f, p], s['lens'][0]*(1-k)+s['lens'][1]*k
def ev(s, t): k = min(1, max(0, (t-.35)/.4)); k = k*k*(3-2*k); return s['ev'][0]*(1-k)+s['ev'][1]*k
def get(name): return next(s for s in SHOTS if s['name'].startswith(name))
def frames(s): return round(s['secs']*FPS)
