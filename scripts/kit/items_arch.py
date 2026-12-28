"""建筑模块：门窗、椽头、雨篷、凉棚、垛口、梯、井、栅栏……  局部坐标：X 沿墙，-Y 朝外，Z 向上，原点在贴墙/落地处。"""
import math, random
import numpy as np
from .mesher import Mesher, V, unit
ITEMS = {}
def item(name, cat, n=1):
    def d(f): ITEMS[name] = (f, cat, n); return f
    return d
R = lambda r, a, b: r.uniform(a, b)
def planks(m, x0, x1, z0, z1, y, t, mat, r, vert=True, w=.16, gap=.006):
    a, b = (x0, x1) if vert else (z0, z1); n = max(1, round((b-a)/w)); s = (b-a)/n
    for i in range(n):
        c = a+(i+.5)*s; q = R(r, -.006, .006)
        if vert: m.beam((c, y+q, z0+R(r, 0, .012)), (c, y+q, z1-R(r, 0, .012)), s-gap, t, mat, up=(0, 1, 0), cham=.12)
        else: m.beam((x0, y+q, c), (x1, y+q, c), t, s-gap, mat, cham=.12)
def frame(m, w, h, y, t, mat, sill=True, d=.14):
    for k in (-1, 1): m.beam((k*(w/2-t/2), y, 0), (k*(w/2-t/2), y, h), t, d, mat, up=(0, 1, 0))
    m.beam((-w/2-.16, y-.02, h+t*.4), (w/2+.16, y-.02, h+t*.4), d+.06, t*1.25, mat)
    if sill: m.beam((-w/2, y, t*.3), (w/2, y, t*.3), d+.04, t*.7, mat)
def ring(m, x, y, z, r=.055): m.tube([(x+math.cos(a)*r, y-.02, z+math.sin(a)*r) for a in np.linspace(0, math.tau, 11)], .009, 'M_Iron', 5)
def studs(m, xs, zs, y, r=.022, mat='M_Iron'):
    for x in xs:
        for z in zs: m.lathe([(r, 0), (r*.7, .012), (.002, .02)], 6, mat, (0, 0, 0)) if False else m.cyl((x, y, z), (x, y-.018, z), r, r*.45, 6, mat)
@item('door_a', 'Openings', 2)
def _(m, r, v):
    w, h = 1.0, 2.05; frame(m, w, h-.1, -.05, .11, 'M_Wood_Beam'); planks(m, -w/2+.11, w/2-.11, .08, h-.13, -.03, .04, 'M_Wood_Door' if v else 'M_Wood_Plank', r)
    for z in (.42, 1.55): m.beam((-w/2+.13, -.065, z), (w/2-.13, -.065, z), .03, .13, 'M_Wood_Beam')
    ring(m, .26, -.08, 1.05)
@item('door_b', 'Openings', 2)
def _(m, r, v):
    w, h = 1.05, 2.1; frame(m, w, h-.1, -.05, .10, 'M_Wood_Dark'); a = w/2-.10
    for k in (-1, 1):
        x0, x1 = (0.004, a) if k > 0 else (-a, -.004); planks(m, x0, x1, .08, h-.13, -.025, .035, 'M_WoodPaint', r, w=.3)
        for z0, z1 in ((.16, .72), (.82, 1.25), (1.35, h-.22)): m.box(((x0+x1)/2, -.055, (z0+z1)/2), (x1-x0-.12, .03, z1-z0), 'M_WoodPaint', cham=.25); (m.box(((x0+x1)/2, -.072, (z0+z1)/2), (x1-x0-.2, .015, z1-z0-.09), 'M_WoodCarved') if v else None)
        ring(m, k*.07, -.07, 1.02, .045); studs(m, [k*.07], [1.10], -.04, .03, 'M_Bronze')
@item('door_dbl', 'Openings', 2)
def _(m, r, v):
    w, h = 1.7, 2.4; frame(m, w, h-.12, -.06, .14, 'M_Wood_Dark', d=.2)
    for k in (-1, 1):
        x0, x1 = (.005, w/2-.14) if k > 0 else (-w/2+.14, -.005); planks(m, x0, x1, .09, h-.16, -.03, .05, 'M_Wood_Door', r, w=.18)
        for z in (.35, 1.15, 1.95): m.beam((x0+.02, -.07, z), (x1-.02, -.07, z), .025, .07, 'M_Iron'); studs(m, np.linspace(x0+.08, x1-.08, 5), [z], -.08)
        ring(m, k*.12, -.09, 1.25, .07)
    if v: m.box((0, -.16, h-.02), (w+.3, .05, .2), 'M_WoodCarved')
@item('win_shut', 'Openings', 2)
def _(m, r, v):
    w, h = .75, .9; frame(m, w, h-.07, -.04, .07, 'M_Wood_Beam', d=.1); a = w/2-.07
    if v == 0:                                                   # 原版标志性 X 撑木窗
        planks(m, -a, a, .05, h-.09, -.02, .03, 'M_Wood_Plank', r, w=.15); m.beam((-a, -.05, .07), (a, -.05, h-.11), .025, .07, 'M_Wood_Beam', up=(0, 1, 0)); m.beam((a, -.055, .07), (-a, -.055, h-.11), .025, .07, 'M_Wood_Beam', up=(0, 1, 0))
        [m.beam((-a, -.05, z), (a, -.05, z), .028, .065, 'M_Wood_Beam') for z in (.09, h-.13)]
    else:
        m.box((0, .02, h/2), (w-.1, .01, h-.1), 'M_Dark')
        for k in (-1, 1): q = Mesher(3+k); planks(q, 0, .34, .04, h-.08, 0, .03, 'M_WoodPaint', r, w=.17); [q.beam((.03, -.025, z), (.31, -.025, z), .02, .06, 'M_WoodPaint') for z in (.2, .62)]; m.merge(q, m.at((k*(w/2-.04), -.09, 0), (180 if k < 0 else 0)-k*R(r, 18, 60)+(0 if k > 0 else 0)))
@item('win_lat', 'Openings', 2)
def _(m, r, v):
    w, h = 1.0, 1.2; frame(m, w, h-.08, -.05, .08, 'M_Wood_Dark', d=.12); a, b0, b1 = w/2-.08, .06, h-.1; m.box((0, .03, h/2), (w-.1, .01, h-.12), 'M_Dark'); st = .13
    if v == 0:
        for x in np.arange(-a+st/2, a, st): m.beam((x, -.04, b0), (x, -.04, b1), .022, .026, 'M_Wood_Plank', up=(0, 1, 0))
        for z in np.arange(b0+st/2, b1, st): m.beam((-a, -.052, z), (a, -.052, z), .026, .022, 'M_Wood_Plank')
    else:
        H = b1-b0; W = 2*a
        for sg in (-1, 1):
            for k in range(-9, 18):
                x = -a+k*st*1.25; P = []                                 # 斜格 panjara
                for t in np.linspace(0, 1, 2): P.append((x+sg*(t-.5)*H*.9+0, b0+t*H))
                (xa, za), (xb, zb) = P
                def clip(xa, za, xb, zb):
                    for lim, s_ in ((-a, 1), (a, -1)):
                        da, db = (xa-lim)*s_, (xb-lim)*s_
                        if da < 0 and db < 0: return None
                        if da < 0: t = da/(da-db); xa, za = xa+(xb-xa)*t, za+(zb-za)*t
                        elif db < 0: t = da/(da-db); xb, zb = xa+(xb-xa)*t, za+(zb-za)*t
                    return xa, za, xb, zb
                q = clip(xa, za, xb, zb)
                if q and math.hypot(q[2]-q[0], q[3]-q[1]) > .08: m.beam((q[0], -.045-.012*sg, q[1]), (q[2], -.045-.012*sg, q[3]), .02, .024, 'M_Wood_Plank', up=(0, 1, 0))
@item('win_small', 'Openings', 1)
def _(m, r, v):
    w, h = .5, .5; frame(m, w, h-.05, -.03, .06, 'M_Wood_Beam', d=.09); m.box((0, .04, h/2), (w-.06, .01, h-.06), 'M_Dark')
    for x in (-.12, 0, .12): m.beam((x, -.03, .04), (x, -.03, h-.06), .03, .03, 'M_Wood_Beam', up=(0, 1, 0))
@item('win_arch', 'Openings', 1)
def _(m, r, v):
    w, h = .9, 1.5; m.box((0, .05, h/2), (w+.05, .01, h), 'M_Dark'); m.beam((-w/2, -.03, .04), (w/2, -.03, .04), .14, .07, 'M_Wood_Dark'); st = .12; top = h-w/2
    for x in np.arange(-w/2+.06, w/2, st): z1 = top+math.sqrt(max(0, (w/2)**2-x*x)); m.beam((x, -.02, .06), (x, -.02, z1), .022, .026, 'M_Wood_Plank', up=(0, 1, 0))
    for z in np.arange(.15, h-.03, st): x = w/2 if z < top else math.sqrt(max(0, (w/2)**2-(z-top)**2)); (m.beam((-x, -.032, z), (x, -.032, z), .026, .022, 'M_Wood_Plank') if x > .06 else None)
    m.box((0, -.05, .42), (w, .05, .08), 'M_WoodCarved')
@item('win_arch_open', 'Openings', 1)
def _(m, r, v):     # 透光花格拱窗(大殿用, 双面可见)
    w, h = .9, 1.5; m.beam((-w/2, 0, .04), (w/2, 0, .04), .16, .07, 'M_Wood_Dark'); st = .12; top = h-w/2
    for x in np.arange(-w/2+.06, w/2, st): z1 = top+math.sqrt(max(0, (w/2)**2-x*x)); m.beam((x, 0, .06), (x, 0, z1), .024, .028, 'M_Wood_Plank', up=(0, 1, 0))
    for z in np.arange(.15, h-.03, st): x = w/2 if z < top else math.sqrt(max(0, (w/2)**2-(z-top)**2)); (m.beam((-x, -.012, z), (x, -.012, z), .028, .024, 'M_Wood_Plank') if x > .06 else None)
@item('vent', 'Openings', 1)
def _(m, r, v): m.box((0, .04, .16), (.3, .01, .34), 'M_Dark'); m.beam((-.16, -.02, .33), (.16, -.02, .33), .1, .05, 'M_Wood_Beam')
@item('shop', 'Openings', 2)
def _(m, r, v):     # 店面: 2.5×2.25×1.5 深, 含柜台与货架
    w, h = 2.5, 2.25; d = 1.5
    for k in (-1, 1): m.beam((k*(w/2-.07), -d+.12, 0), (k*(w/2-.07), -d+.12, h), .14, .14, 'M_Wood_Beam', up=(0, 1, 0))
    m.beam((-w/2-.12, -d+.1, h-.06), (w/2+.12, -d+.1, h-.06), .2, .16, 'M_Wood_Beam'); m.box((-.35, -d+.32, .78), (w-.95, .5, .07), 'M_Wood_Plank'); planks(m, -w/2+.12, w/2-.82, .02, .74, -d+.12, .035, 'M_Wood_Plank', r, w=.2)
    for z in (.95, 1.45): m.box((0, -.2, z), (w-.2, .32, .04), 'M_Wood_Plank')
    for z in (.97, 1.47):
        x = -w/2+.25
        while x < w/2-.2:
            k = r.random()
            if k < .5: _pot(m, (x, -.2, z), R(r, .13, .24), r.choice(['M_Terracotta', 'M_Pot_Dark', 'M_Glaze_Blue', 'M_Copper', 'M_Glaze_Cream']), r)
            elif k < .85: m.beam((x-.02, -.34, z+.09), (x-.02, -.06, z+.09), .16, .16, r.choice(['M_Cloth', 'M_Silk', 'M_Fur', 'M_Sack']), cham=.35)
            x += R(r, .22, .34)
    for x in (-.8, -.3, .15): m.blob((x, -d+.32, .90), (.16, .15, .12), 'M_Sack', 9, 6, flat=.75); m.blob((x, -d+.32, .97), (.12, .11, .05), r.choice(['M_Spice_Red', 'M_Spice_Yellow', 'M_Grain', 'M_Spice_Green', 'M_Fruit_Gold']), 9, 5)
    if v: m.beam((-w/2+.1, -d+.45, h-.3), (w/2-.1, -d+.45, h-.3), .035, .035, 'M_Wood_Beam'); [m.blob((x, -d+.45, h-.52), (.07, .07, .16), r.choice(['M_Meat', 'M_Leather', 'M_Straw']), 7, 6) for x in np.linspace(-1, 1, 7)]
@item('shop_open', 'Openings', 2)
def _(m, r, v):     # 可穿行的店面: 柜台右侧留 1 m 缺口通往里屋, 货架改靠两侧
    w, h = 2.5, 2.25; d = 1.5
    for k in (-1, 1): m.beam((k*(w/2-.07), -d+.12, 0), (k*(w/2-.07), -d+.12, h), .14, .14, 'M_Wood_Beam', up=(0, 1, 0))
    m.beam((-w/2-.12, -d+.1, h-.06), (w/2+.12, -d+.1, h-.06), .2, .16, 'M_Wood_Beam'); m.box((-.45, -d+.32, .78), (w-1.15, .5, .07), 'M_Wood_Plank'); planks(m, -w/2+.12, w/2-1.05, .02, .74, -d+.12, .035, 'M_Wood_Plank', r, w=.2)
    x0 = -w/2+.20
    for z in (.55, 1.0, 1.5): m.box((x0, -.52, z), (.30, .92, .04), 'M_Wood_Plank', axis=1) if False else m.beam((x0, -.98, z), (x0, -.06, z), .30, .04, 'M_Wood_Plank')
    for z in (.57, 1.02, 1.52):
        y = -.88
        while y < -.12:
            k = r.random()
            if k < .5: _pot(m, (x0, y, z), R(r, .13, .24), r.choice(['M_Terracotta', 'M_Pot_Dark', 'M_Glaze_Blue', 'M_Copper', 'M_Glaze_Cream']), r)
            elif k < .85: m.beam((x0-.13, y, z+.08), (x0+.13, y, z+.08), .15, .15, r.choice(['M_Cloth', 'M_Silk', 'M_Fur', 'M_Sack']), cham=.35)
            y += R(r, .20, .30)
    for x in (-.9, -.45, 0.): m.blob((x, -d+.32, .90), (.16, .15, .12), 'M_Sack', 9, 6, flat=.75); m.blob((x, -d+.32, .97), (.12, .11, .05), r.choice(['M_Spice_Red', 'M_Spice_Yellow', 'M_Grain', 'M_Spice_Green', 'M_Fruit_Gold']), 9, 5)
    if v: m.beam((-w/2+.1, -d+.45, h-.3), (w/2-.1, -d+.45, h-.3), .035, .035, 'M_Wood_Beam'); [m.blob((x, -d+.45, h-.52), (.07, .07, .16), r.choice(['M_Meat', 'M_Leather', 'M_Straw']), 7, 6) for x in np.linspace(-1.0, .2, 6)]
def _pot(m, c, h, mat, r, n=12, wide=1.):
    k = r.choice([0, 1, 2]); q = h; w = h*.38*wide
    P = [[(w*.5, 0), (w*.95, q*.28), (w*1.05, q*.5), (w*.75, q*.78), (w*.45, q*.88), (w*.55, q), (w*.43, q), (w*.33, q*.88)], [(w*.45, 0), (w*.8, q*.3), (w*.85, q*.6), (w*.5, q*.8), (w*.28, q*.9), (w*.36, q), (w*.24, q), (w*.18, q*.9)], [(w*.7, 0), (w*1.1, q*.2), (w*1.2, q*.55), (w*1.0, q*.85), (w*1.08, q*.93), (w*.92, q*.93), (w*.85, q*.8)]][k]
    m.lathe(P, n, mat, c, rj=.012, caps=True)
@item('viga', 'Structure', 4)
def _(m, r, v): L = R(r, .42, .75); a = R(r, .055, .08); m.cyl((0, .25, 0), (R(r, -.03, .03), -L, R(r, -.05, .02)), a, a*.88, 8, 'M_Log', seg=2, wob=.01); m.v = m.v
@item('spout', 'Structure', 1)
def _(m, r, v): [m.beam((k*.07, .1, 0), (k*.07, -.75, -.06), .03, .12, 'M_Wood_Grey') for k in (-1, 1)]; m.beam((0, .1, -.05), (0, -.75, -.11), .15, .03, 'M_Wood_Grey')
@item('awn_plank', 'Awnings', 2)
def _(m, r, v):     # 原版标志性木板雨篷; 单位宽 1.8 (按 x 缩放)
    w, d = 1.8, 1.05
    for x in (-w/2+.12, 0, w/2-.12): m.beam((x, .05, .10), (x, -d, -.12), .09, .11, 'M_Wood_Beam'); m.beam((x, .02, -.55), (x, -d*.72, -.10), .08, .08, 'M_Wood_Beam')
    m.beam((-w/2-.05, -.03, .06), (w/2+.05, -.03, .06), .08, .1, 'M_Wood_Beam')
    n = 7
    for i in range(n): t = (i+.5)/n; y = -d*1.08*t+.02; z = .17-.22*1.08*t; m.beam((-w/2-R(r, .02, .14), y, z+R(r, -.01, .01)), (w/2+R(r, .02, .14), y, z+R(r, -.01, .01)), d*1.08/n-.012, .03, 'M_Wood_Grey')
def _cloth_canopy(m, w, d, z0, z1, sag, mat, r, scallop=.16, y0=0.):
    f = lambda u, v: (-w/2+w*u, y0-d*v, z0+(z1-z0)*v-sag*(math.sin(math.pi*u)*.5+.5)*math.sin(math.pi*v)+.02*math.sin(u*9+v*5)); m.sheet(f, 12, 8, mat, (w, d), thick=.012)
    g = lambda u, v: (-w/2+w*u, y0-d-.01-.03*math.sin(u*21), z1-v*(scallop*(.6+.4*abs(math.sin(u*math.pi*6))))+.02*math.sin(u*9+5)); m.sheet(g, 36, 1, mat, (w, scallop))
@item('awn_cloth', 'Awnings', 2)
def _(m, r, v):     # 单位宽 2.5
    w, d = 2.5, 1.7; _cloth_canopy(m, w, d, .12, -.28, .16, 'M_Cloth', r)
    for k in (-1, 1): m.cyl((k*(w/2-.04), -d+.02, -2.7), (k*(w/2-.04), -d+.02, -.25), .035, .03, 7, 'M_Log', seg=3, wob=.015); m.tube([(k*(w/2-.04), -d, -.28), (k*(w/2+.10), -d-.22, -1.4), (k*(w/2+.16), -d-.36, -2.65)], .009, 'M_Rope', 4)
    m.cyl((-w/2-.05, -.03, .12), (w/2+.05, -.03, .12), .03, .03, 7, 'M_Log'); m.cyl((-w/2-.1, -d, -.28), (w/2+.1, -d, -.28), .028, .028, 7, 'M_Log')
for _c in range(6):
    @item(f'kilim_{_c}', 'Textiles', 1)
    def _(m, r, v, c=_c):
        w, L = 1.25, 2.1; f = lambda u, t: (-w/2+w*u, .28 if t < .08 else (-.02-.035*math.sin(u*7+c)*t-.02 if t > .12 else .28-(t-.08)/.04*.3), .06*min(1, t/.08)*0+(.02 if t < .12 else .02-(t-.12)/.88*(L-.4))+.012*math.sin(u*5)); m.sheet(f, 10, 24, f'M_Kilim_{c}', (1, 1), thick=.012)
        [m.tube([(-w/2+w*(i+.5)/22, -.05, -(L-.42)), (-w/2+w*(i+.5)/22+R(r, -.01, .01), -.055, -(L-.42)-.10)], .005, 'M_Rope', 3) for i in range(22)]
    @item(f'carpet_flat_{_c}', 'Textiles', 1)
    def _(m, r, v, c=_c): m.sheet(lambda u, t: (-.8+1.6*u, -1.3+2.6*t, .018+.008*math.sin(u*8+t*5)), 6, 10, f'M_Kilim_{c}', (1, 1), thick=.014)
@item('balcony', 'Structure', 2)
def _(m, r, v):     # 单位宽 3
    w, d = 3.0, 1.15
    for x in np.linspace(-w/2+.15, w/2-.15, 4): m.beam((x, .3, -.08), (x, -d, -.08), .13, .16, 'M_Wood_Beam'); m.beam((x, 0, -.75), (x, -d*.75, -.16), .09, .1, 'M_Wood_Beam')
    [m.beam((-w/2, -d*(i+.5)/7, .02), (w/2, -d*(i+.5)/7, .02), d/7-.01, .035, 'M_Wood_Plank') for i in range(7)]
    for x in np.linspace(-w/2+.07, w/2-.07, 3): _column(m, (x, -d+.08, .03), 2.35, .055, r, small=True)
    rail = .85; [m.beam((-w/2+.05, -d+.08, z), (w/2-.05, -d+.08, z), .06, .07, 'M_Wood_Dark') for z in (.16, rail)]
    for x in np.arange(-w/2+.18, w/2-.1, .13): m.beam((x, -d+.08, .18), (x, -d+.08, rail), .032, .032, 'M_Wood_Plank', up=(0, 1, 0))
    for k in (-1, 1): [m.beam((k*(w/2-.05), 0, z), (k*(w/2-.05), -d+.08, z), .06, .07, 'M_Wood_Dark') for z in (.16, rail)]; [m.beam((k*(w/2-.05), y, .18), (k*(w/2-.05), y, rail), .03, .03, 'M_Wood_Plank', up=(0, 1, 0)) for y in np.arange(-d+.2, -.05, .14)]
    m.beam((-w/2-.1, -d+.08, 2.42), (w/2+.1, -d+.08, 2.42), .11, .13, 'M_Wood_Dark')
    for x in np.linspace(-w/2, w/2, 7): m.beam((x, .1, 2.68), (x, -d-.35, 2.46), .07, .09, 'M_Wood_Beam')
    [m.beam((-w/2-.2, .02-(d+.4)*(i+.5)/8, 2.74-.21*(i+.5)/8), (w/2+.2, .02-(d+.4)*(i+.5)/8, 2.74-.21*(i+.5)/8), (d+.4)/8-.012, .03, 'M_Wood_Grey') for i in range(8)]
    if v: m.merge(_kil(r.randrange(6)), m.at((R(r, -.6, .6), -d-.0, rail+.03), 0, .8))
def _kil(c):
    q = Mesher(5); ITEMS[f'kilim_{c}'][0](q, random.Random(1), 0); return q
def _column(m, c, h, r0, r, small=False, mat='M_Wood_Dark'):
    """花剌子模式榆木柱：石础—收颈—球形根部—收分柱身—托座"""
    x, y, z = c; k = r0/.13; n = 10 if small else 16
    if not small: m.lathe([(r0*2.1, 0), (r0*2.1, .16), (r0*1.7, .26), (r0*1.25, .34)], 8, 'M_Stone_Dressed', c, smooth=False); z += .32; h -= .32
    b = r0*4.2 if not small else r0*3; P = [(r0*.62, 0), (r0*.7, b*.10), (r0*1.25, b*.35), (r0*1.42, b*.6), (r0*1.22, b*.88), (r0*.80, b*1.12), (r0*1.02, b*1.25), (r0*1.02, b*1.38), (r0*.92, b*1.5)]; top = h-.34*k**.5; P += [(r0*.88, b*1.5+(top-b*1.5)*.5), (r0*.70, top), (r0*.95, top+.03), (r0*.95, top+.08)]
    m.lathe(P, n, 'M_WoodCarved' if not small else mat, (x, y, z))
    if small: m.beam((x-r0*4, y, z+top+.11), (x+r0*4, y, z+top+.11), r0*1.9, .12, mat, cham=.3)
    else:                                                       # 双向雀替/牛舌托
        for L, zz, t in ((r0*3.4, top+.13, .13), (r0*6.2, top+.27, .14)): m.beam((x-L, y, z+zz), (x+L, y, z+zz), r0*2.0, t, 'M_WoodCarved', cham=.32)
@item('column_big', 'Structure', 1)
def _(m, r, v): _column(m, (0, 0, 0), 5.6, .19, r)
@item('column_mid', 'Structure', 1)
def _(m, r, v): _column(m, (0, 0, 0), 3.3, .115, r)
@item('porch', 'Structure', 1)
def _(m, r, v):     # 内院廊 ayvan; 单位宽 4
    w, d, h = 4.0, 1.9, 2.55
    for x in np.linspace(-w/2+.12, w/2-.12, 3): _column(m, (x, -d+.15, -h), h, .085, r)
    m.beam((-w/2-.1, -d+.15, .08), (w/2+.1, -d+.15, .08), .15, .18, 'M_Wood_Dark')
    for x in np.linspace(-w/2+.05, w/2-.05, 10): m.cyl((x, .1, .26), (x, -d-.25, .22), .055, .05, 7, 'M_Log')
    m.box((0, -d/2-.05, .34), (w+.1, d+.35, .06), 'M_Reed'); m.box((0, -d/2-.05, .43), (w+.16, d+.4, .14), 'M_RoofMud', cham=.35)
@item('ladder', 'Structure', 2)
def _(m, r, v):
    h, w = 3.5, .5
    for k in (-1, 1): m.cyl((k*w/2, -.42, 0), (k*w*.42, .42, h), .04, .032, 7, 'M_Log', seg=3, wob=.012)
    for i in range(10): t = (i+.7)/10.4; m.cyl((-w/2-.05, -.42+.84*t, h*t), (w/2+.05, -.42+.84*t, h*t+R(r, -.02, .02)), .024, .024, 6, 'M_Log')
@item('merlon', 'Defence', 4)
def _(m, r, v):     # 原版圆顶指形垛口
    w, t, h = .98, .62, 1.32; N = 9; pts = [(-w/2, -.1), (w/2, -.1), (w/2*.97, h*.55)]+[(math.cos(a)*w/2*.93, h*.62+math.sin(a)*(h*.38)) for a in np.linspace(.12, math.pi-.12, N)]+[(-w/2*.97, h*.55)]
    j = [(R(r, -.035, .035), R(r, -.04, .04)) for _ in pts]; j[0] = j[1] = (0, 0); P = [(x+a, z+b) for (x, z), (a, b) in zip(pts, j)]
    if v == 3: P = [(x, min(z, h*.62+R(r, -.1, .12))) for x, z in P]
    def rg(y, s): cx, cz = 0, h*.4; return [(cx+(x-cx)*s, y, cz+(z-cz)*s if z > .02 else z) for x, z in P]
    m.loft([rg(t/2, .9), rg(t/2-.07, 1), rg(-t/2+.07, 1), rg(-t/2, .9)], 'M_Rammed', smooth=True)
@item('roof_canopy', 'Roof', 2)
def _(m, r, v):     # 原版屋顶白布凉棚
    w, d, h = 2.7, 2.2, 2.0; P = [(-w/2, -d/2, h*.92), (w/2, -d/2, h), (w/2, d/2, h*1.06), (-w/2, d/2, h)]
    for x, y, z in P: m.cyl((x, y, 0), (x*1.01, y*1.01, z+.08), .035, .028, 7, 'M_Log', seg=2, wob=.02); m.tube([(x, y, z), (x*1.22, y*1.3, .02)], .008, 'M_Rope', 4)
    f = lambda u, t: tuple((np.array(P[0])*(1-u)+np.array(P[1])*u)*(1-t)+(np.array(P[3])*(1-u)+np.array(P[2])*u)*t+np.array([0, 0, -.28*math.sin(math.pi*u)*math.sin(math.pi*t)-.06*math.sin(math.pi*u)*(1-math.sin(math.pi*t))+.012*math.sin(u*13+t*7)])); m.sheet(f, 14, 12, 'M_Cloth', (w, d), thick=.01); m.merge(_carp(r.randrange(6)), m.at((0, 0, 0), 90, .7))
def _carp(c): q = Mesher(6); ITEMS[f'carpet_flat_{c}'][0](q, random.Random(1), 0); return q
@item('roof_pergola', 'Roof', 2)
def _(m, r, v):     # 原版裸木架棚
    w, d, h = 3.3, 2.8, 2.05
    for x in (-w/2+.1, w/2-.1):
        for y in (-d/2+.1, d/2-.1): m.cyl((x, y, 0), (x, y, h), .065, .055, 8, 'M_Log', seg=2, wob=.02)
        m.beam((x, -d/2-.2, h+.05), (x, d/2+.2, h+.05), .11, .13, 'M_Wood_Beam')
    for i in range(12):
        if r.random() < .1: continue
        y = -d/2-.1+(d+.2)*(i+.5)/12; m.beam((-w/2-R(r, .1, .35), y+R(r, -.03, .03), h+.15), (w/2+R(r, .1, .35), y+R(r, -.05, .05), h+.15+R(r, -.02, .02)), .10, .05, 'M_Wood_Grey')
    if v: m.sheet(lambda u, t: (-w*.42+w*.5*u, -d*.35+d*.7*t, h+.19+.03*math.sin(u*9)*math.sin(t*7)), 8, 8, 'M_Reed', (w*.5, d*.7), thick=.03)
@item('roof_shed', 'Roof', 2)
def _(m, r, v):     # 原版屋顶小木板棚
    w, d, h0, h1 = 2.1, 1.7, 1.35, 1.85
    for x in (-w/2, w/2): m.beam((x, -d/2, 0), (x, -d/2, h0), .09, .09, 'M_Wood_Beam', up=(0, 1, 0)); m.beam((x, d/2, 0), (x, d/2, h1), .09, .09, 'M_Wood_Beam', up=(0, 1, 0)); m.beam((x, -d/2-.2, h0+.0), (x, d/2+.15, h1+.08), .08, .1, 'M_Wood_Beam')
    [m.beam((-w/2-.18+R(r, -.05, .05), -d/2-.15+(d+.3)*(i+.5)/9, h0+.08+(h1-h0)*(i+.5)/9), (w/2+.18+R(r, -.05, .05), -d/2-.15+(d+.3)*(i+.5)/9, h0+.08+(h1-h0)*(i+.5)/9), (d+.3)/9+.02, .03, 'M_Wood_Grey') for i in range(9)]
    planks(m, -w/2, w/2, .02, h1-.05, d/2, .03, 'M_Wood_Grey', r, w=.2)
    if v: m.blob((-.4, .2, .3), (.5, .45, .45), 'M_Straw', 10, 7, .14, flat=.6)
    else: [_pot(m, (x, .3, 0), R(r, .35, .6), 'M_Terracotta', r) for x in (-.6, -.1, .45)]
@item('chimney', 'Roof', 2)
def _(m, r, v): h = R(r, .7, 1.2); m.loft([[(sx*a, sy*a, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, z in ((.30, -.1), (.25, h*.5), (.21, h))], 'M_Adobe', smooth=False); m.loft([[(sx*.15, sy*.15, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (h, h+.01)], 'M_Dark', smooth=False); [m.box((k*.17, 0, h+.1), (.09, .4, .24), 'M_Brick_Loose') for k in (-1, 1)]; m.box((0, 0, h+.25), (.5, .48, .07), 'M_Adobe')
@item('roof_hatch', 'Roof', 1)
def _(m, r, v): m.loft([[(sx*a, sy*a, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, z in ((.58, -.1), (.52, .35))], 'M_Adobe', smooth=False); planks(m, -.45, .45, 0, .9, 0, .04, 'M_Wood_Plank', r) if False else [m.box((-.36+.18*i, 0, .38), (.17, .95, .04), 'M_Wood_Plank', axis=1) for i in range(5)]; [m.beam((-.45, y, .42), (.45, y, .42), .08, .04, 'M_Wood_Beam') for y in (-.3, .3)]
@item('fence', 'Yard', 3)
def _(m, r, v):     # 单位长 2.4
    L = 2.4; [m.cyl((x, 0, -.3), (x+R(r, -.04, .04), R(r, -.04, .04), R(r, 1.25, 1.45)), .06, .05, 7, 'M_Log', seg=2, wob=.015) for x in (-L/2, 0)]
    for z in (.4, .8, 1.18): m.cyl((-L/2-.15, R(r, -.05, .05), z+R(r, -.06, .06)), (L/2+.15, R(r, -.05, .05), z+R(r, -.06, .06)), .042, .034, 7, 'M_Log', seg=4, wob=.025)
@item('chevaux', 'Defence', 2)
def _(m, r, v): 
    L = 2.8; m.cyl((-L/2, 0, .72), (L/2, 0, .72), .09, .08, 8, 'M_Log')
    for i in range(9): x = -L/2+.18+i*.3; k = 1 if i % 2 else -1; m.cyl((x, k*.62, 0), (x+R(r, -.04, .04), -k*.68, 1.5), .045, .035, 6, 'M_Log'); m.cyl((x+0, -k*.68, 1.5), (x, -k*.82, 1.66), .035, .004, 6, 'M_Wood_New')
@item('platform', 'Yard', 1)
def _(m, r, v):     # 相马台
    planks(m, -2.3, 2.3, -.001, .0, 0, .01, 'M_Wood_Plank', r) if False else None
    for y in np.linspace(-1.7, 1.7, 4): m.beam((-2.3, y, .5), (2.3, y, .5), .14, .16, 'M_Wood_Beam')
    for x in (-2.15, -.7, .7, 2.15): [m.beam((x, y, -.3), (x, y, .45), .16, .16, 'M_Wood_Beam', up=(0, 1, 0)) for y in (-1.7, 1.7)]
    for i in range(23): x = -2.3+4.6*(i+.5)/23; m.beam((x, -1.85, .6), (x, 1.85, .6), .19, .045, 'M_Wood_Plank')
    for i in range(3): m.box((0, -2.05-.32*i, .42-.2*i), (1.6, .34, .08), 'M_Wood_Plank')
@item('well', 'Water', 1)
def _(m, r, v):
    m.lathe([(1.05, -.4), (1.05, .62), (.98, .72), (.72, .72), (.70, .6), (.70, -.3)], 14, 'M_Stone_Rubble', smooth=False, rj=.03); m.lathe([(.7, -.28), (.01, -.28)], 14, 'M_Water', caps=False)
    for k in (-1, 1): m.cyl((k*1.0, 0, -.2), (k*.92, 0, 2.25), .085, .07, 8, 'M_Log', seg=3, wob=.02); m.beam((k*.92, -.5, 1.5), (k*.92, 0, 2.05), .06, .07, 'M_Wood_Beam')
    m.cyl((-1.15, 0, 2.2), (1.15, 0, 2.2), .07, .06, 8, 'M_Log'); m.cyl((-.8, 0, 1.5), (1.25, 0, 1.5), .085, .085, 10, 'M_Log'); [m.beam((1.2, -.32*math.cos(a), 1.5-.32*math.sin(a)), (1.2, .32*math.cos(a), 1.5+.32*math.sin(a)), .04, .05, 'M_Wood_Beam') for a in (.3, 1.87)]
    m.tube([(.08*math.sin(i*.9)*0+(-.3+i*.05), .1*math.cos(i*2.1), 1.5+.1*math.sin(i*2.1)) for i in range(14)], .014, 'M_Rope', 5); m.tube([(.1, -.09, 1.5), (.1, -.09, .95)], .012, 'M_Rope', 5); _bucket(m, (.1, -.09, .68), r)
def _bucket(m, c, r, s=1.): m.lathe([(.12*s, 0), (.155*s, .27*s), (.14*s, .27*s), (.11*s, .03*s)], 12, 'M_Wood_Plank', c); [m.lathe([(q*s, z*s), (q*s+.006, z*s+.012), (q*s, z*s+.024)], 12, 'M_Iron', c, caps=False) for q, z in ((.131, .05), (.151, .20))]; m.tube([(c[0]+.145*s*math.cos(a), c[1], c[2]+.26*s+.17*s*math.sin(a)) for a in np.linspace(0, math.pi, 9)], .008, 'M_Iron', 5)
@item('well_pavilion', 'Water', 1)
def _(m, r, v):     # 市集井亭
    m.merge(_sub('well')); [_column(m, (x, y, 0), 3.1, .12, r) for x in (-2.1, 2.1) for y in (-2.1, 2.1)]
    m.lathe([(3.5, -.3), (3.5, .06), (3.42, .12), (1.2, .12)], 8, 'M_Flagstone', smooth=False, caps=False)
    for y in (-2.1, 2.1): m.beam((-2.7, y, 3.2), (2.7, y, 3.2), .18, .22, 'M_WoodCarved')
    for x in (-2.1, 2.1): m.beam((x, -2.7, 3.4), (x, 2.7, 3.4), .18, .2, 'M_WoodCarved')
    for i in range(13): m.cyl((-3+.5*i, -2.9, 3.56), (-3+.5*i, 2.9, 3.56), .06, .06, 7, 'M_Log')
    m.box((0, 0, 3.66), (6.4, 6.1, .07), 'M_Reed'); m.loft([[(sx*a, sy*a, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, z in ((3.15, 3.69), (3.2, 3.82), (3.1, 3.95), (1.2, 4.12))], 'M_RoofMud', smooth=False)
def _sub(n, seed=7, v=0): q = Mesher(seed); ITEMS[n][0](q, random.Random(seed), v); return q
@item('hauz', 'Water', 1)
def _(m, r, v):     # 方池 14×11，阶梯石岸
    A, B = 7.0, 5.5; steps = [(0, .14), (.55, .14), (.56, -.10), (1.05, -.10), (1.06, -.36), (1.55, -.36), (1.56, -1.3)]
    rg = lambda d, z: [(-A+d, -B+d, z), (A-d, -B+d, z), (A-d, B-d, z), (-A+d, B-d, z)]
    m.loft([rg(-.5, -.5), rg(-.5, .14)]+[rg(d, z) for d, z in steps], 'M_Stone_Dressed', caps=False, smooth=False); m.poly(rg(1.5, -.5), 'M_Water')
@item('trough', 'Yard', 2)
def _(m, r, v):
    if v: L = 2.4; m.beam((-L/2, 0, .28), (L/2, 0, .28), .62, .52, 'M_Wood_Beam', cham=.1); m.box((0, 0, .53), (L-.24, .42, .03), 'M_Water')
    else: L = 2.3; [m.box((0, k*.31, .3), (L, .13, .6), 'M_Stone_Dressed', cham=.2) for k in (-1, 1)]; [m.box((k*(L/2-.07), 0, .3), (.14, .55, .6), 'M_Stone_Dressed', cham=.2) for k in (-1, 1)]; m.box((0, 0, .44), (L-.2, .5, .04), 'M_Water')
@item('scaffold', 'Construction', 1)
def _(m, r, v):
    for x in (-1.5, 0, 1.5): [m.cyl((x, y, -.2), (x+R(r, -.05, .05), y, 4.2), .055, .045, 7, 'M_Log', seg=3, wob=.02) for y in (-.5, .5)]
    for z in (1.4, 2.9): [m.cyl((-1.8, y, z), (1.8, y, z), .045, .045, 6, 'M_Log') for y in (-.55, .55)]; [m.cyl((x, -.75, z+.06), (x, .75, z+.06), .04, .04, 6, 'M_Log') for x in (-1.5, 0, 1.5)]; [m.beam((-1.7, y, z+.13), (1.7+R(r, -.2, .2), y+R(r, -.03, .03), z+.13), .24, .045, 'M_Wood_Grey') for y in (-.3, -.03, .25)]
    m.cyl((-1.7, -.6, .1), (1.6, -.6, 2.9), .04, .035, 6, 'M_Log')
@item('bricks', 'Construction', 3)
def _(m, r, v):
    for k in range(5):
        for i in range(5-(k > 3)):
            for j in range(3):
                if r.random() < .06*k: continue
                m.box((-.72+i*.36+R(r, -.01, .01), -.36+j*.36+R(r, -.01, .01), .06+k*.115), (.33, .33, .10), 'M_Brick_Loose', rz=R(r, -4, 4), cham=.18)
    [m.box((R(r, -.9, .9), -.75+R(r, -.15, .1), .05), (.33, .33, .1), 'M_Brick_Loose', rz=R(r, 0, 90), cham=.18) for _ in range(3)]
@item('mortar', 'Construction', 1)
def _(m, r, v): m.lathe([(.95, -.05), (.85, .16), (.62, .2), (.5, .09), (.01, .08)], 16, 'M_Clay_Raw', rj=.05, caps=False); m.cyl((.3, 0, .1), (.55, .2, 1.4), .02, .02, 6, 'M_Log'); _bucket(m, (-1.0, .3, 0), r); m.blob((.9, -.5, .2), (.45, .4, .3), 'M_Straw', 10, 6, .15, flat=.6)
@item('rubble', 'Construction', 3)
def _(m, r, v): [m.blob((R(r, -.7, .7)*(1-i/40), R(r, -.6, .6)*(1-i/40), R(r, .02, .3)*(1-abs(i-14)/30)), [R(r, .07, .2)]*3, r.choice(['M_Brick_Loose', 'M_Stone_Rubble', 'M_Clay_Raw']), 6, 4, .2, sq=3) for i in range(24)]; m.blob((0, 0, 0), (.95, .8, .22), 'M_Clay_Raw', 12, 6, .12)
