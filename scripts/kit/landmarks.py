"""专用建筑：城门、主堡、大殿、汗帐台、驿站、马厩、营房、拱廊、鼓楼、作坊、府邸、粮仓、桥。
局部坐标：正面朝 -Y，X 为面宽，原点为地面中心。"""
import math, random
import numpy as np
from .mesher import Mesher, V, unit
from .shell import Shell
from .items_arch import planks, _column, _pot
from . import items_props as IP
tau = math.tau; lin = np.linspace
rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]        # 边序: 前(-Y) 右 后 左
op = lambda u, w, z, h, fill=None, arch=False, depth=.22, **k: dict(u=u, w=w, z=z, h=h, fill=fill, arch=arch, depth=depth, **k)

def timber_top(m, w, d, z, r, h=2.9, cx=0, cy=0):
    """原版标志：塔顶裸木架棚——立柱 + 稀疏板条，外挑"""
    for x in (-w/2+.25, 0, w/2-.25):
        for y in (-d/2+.25, d/2-.25): m.beam((cx+x, cy+y, z), (cx+x, cy+y, z+h), .2, .2, 'M_Wood_Beam', up=(0, 1, 0))
    for y in (-d/2+.25, d/2-.25): m.beam((cx-w/2-.7, cy+y, z+h+.08), (cx+w/2+.7, cy+y, z+h+.08), .2, .22, 'M_Wood_Beam'); [m.beam((cx+x, cy+y, z+h-.75), (cx+x+k*.7, cy+y, z+h), .12, .12, 'M_Wood_Beam') for x, k in ((-w/2+.25, 1), (w/2-.25, -1))]
    for x in lin(-w/2, w/2, 5): m.beam((cx+x, cy-d/2-.8, z+h+.26), (cx+x, cy+d/2+.8, z+h+.26), .13, .15, 'M_Wood_Beam')
    n = int((d+1.8)/.42)
    for i in range(n):
        if r.random() < .07: continue
        y = cy-d/2-.9+(d+1.8)*(i+.5)/n; m.beam((cx-w/2-r.uniform(.5, 1.1), y+r.uniform(-.04, .04), z+h+.38), (cx+w/2+r.uniform(.5, 1.1), y+r.uniform(-.05, .05), z+h+.38+r.uniform(-.03, .03)), .24, .05, 'M_Wood_Grey')
def merlons(B, ring, z, step=1.45, sc=1., skip=(), batter=None):
    n = len(ring)
    for i in range(n):
        if i in skip: continue
        a, b = np.array(ring[i], float), np.array(ring[(i+1) % n], float); L = np.linalg.norm(b-a); k = max(1, round(L/step)); d = (b-a)/L; nr = np.array([d[1], -d[0]])
        for j in range(k): p = a+d*L*(j+.5)/k-nr*.30*sc; B.inst('merlon', (*p, z-.06), math.degrees(math.atan2(d[1], d[0])), sc, tint=True)
def shr(ring, s, z, z0=0, R=6., c=(0, 0)): k = 1-s*(z-z0)/R; return [(c[0]+(x-c[0])*k, c[1]+(y-c[1])*k) for x, y in ring]
def stairs(m, x0, y0, x1, y1, z0, z1, w, mat='M_Stone_Dressed', solid=True):
    """由 (x0,y0,z0) 上到 (x1,y1,z1) 的实心踏步"""
    n = max(2, int((z1-z0)/.19)); d = np.array([x1-x0, y1-y0]); L = np.linalg.norm(d); u = d/L; s = np.array([-u[1], u[0]])*w/2
    for i in range(n):
        a = np.array([x0, y0])+d*i/n; b = np.array([x1, y1]) if solid else np.array([x0, y0])+d*(i+1.4)/n; zt = z0+(z1-z0)*(i+1)/n; zb = z0-.4 if solid else zt-.12
        zl = z0+(z1-z0)*i/n if solid and i else zb; m.loft([[(*(a-s), zl-.03), (*(a+s), zl-.03), (*(a+s), zt), (*(a-s), zt)], [(*(b-s), zl-.03), (*(b+s), zl-.03), (*(b+s), zt), (*(b-s), zt)]], mat, smooth=False)
def carpet(B, x, y, z, rz=0, c=0, s=1.3): B.inst(f'carpet_flat_{c % 6}', (x, y, z), rz, s)
# ============================================================ 城门
def gatehouse(B, sp):
    r = B.r; main = sp['kind'] == 'main'; W, D, H, tw, pw, ph = (6.4, 9.6, 9.6, 6.0, 4.8, 6.0) if main else (4.8, 7.2, 7.6, 4.4, 3.4, 4.6); s = Shell(batter=.02, amp=.07, seed=B.seed, bevel=.10, mat='M_Rammed', cell=1.1); s.R = 8.
    zt = H+3.2 if main else H+1.6
    s.prism(rect(-W/2-.02, -D/2, W/2+.02, D/2), -1.2, H, [dict(open=[op(W/2, pw, -1.2, ph+1.2, None, True, D, rise=pw*.5, point=.18, rmat='M_Rammed')]+([op(W/2-1.3, .7, H-2.2, 1.0, 'win_small'), op(W/2+1.3, .7, H-2.2, 1.0, 'win_small')] if main else []), par=True), dict(par=False), dict(open=[op(W/2, pw, -1.2, ph+1.2, None, True, 0, rise=pw*.5, point=.18)], par=True), dict(par=False)], ph=.6, t=.6)
    for k in (-1, 1):
        x0, x1 = (W/2-.45, W/2+tw) if k > 0 else (-W/2-tw, -W/2+.45);                    # 内侧咬合, 免得收分后与门洞脱缝
        ring = [(x0, -D/2-1.6), (x1, -D/2-1.6), (x1, D/2-.6), (x0, D/2-.6)]; wo = [op(tw/2, .55, 4.4, 1.1, 'win_small'), op(tw/2, .55, 8.3, 1.1, 'win_small')] if main else [op(tw/2, .5, 4.2, 1., 'win_small')]
        ts = Shell(center=((x0+x1)/2, -1.1), batter=.075, amp=.07, seed=B.seed+k, bevel=.12, mat='M_Rammed', cell=1.1); ts.R = 6.; ts.prism(ring, -1.2, zt, [dict(open=wo), {}, dict(open=[op(tw/2, .95, 0, 1.95, 'door_a')]), {}], ph=.55, t=.6, plinth=1.1); B.shell(ts, f'城门塔_{k}', tint=B.rammed); merlons(B, shr(ring, .075, zt, 0, 6., ((x0+x1)/2, -1.1)), zt+.5, 1.35, .95)
    B.shell(s, '城门洞', tint=B.rammed); merlons(B, rect(-W/2, -D/2, W/2, D/2), H+.55, 1.35, .95, skip=(1, 3)); m = Mesher(B.seed)
    if main:                                                              # 门楼: 木构敌楼
        z = H+.02; timber_top(m, W-.6, 5.2, z, r, 3.0, 0, 0); y0 = -2.3; planks(m, -W/2+.4, W/2-.4, z, z+1.1, y0, .06, 'M_Wood_Plank', r, w=.24); planks(m, -W/2+.4, W/2-.4, z, z+1.1, 2.3, .06, 'M_Wood_Plank', r, w=.24); timber_top(m, tw-1.2, 5.6, zt, r, 2.6, W/2+tw/2, -1.1); B.inst('drum', (0, .4, z), 15); B.inst('rack_spear', (-1.9, 1.5, z), 180); B.inst('rack_bow', (1.7, 1.5, z), 180)
        for x in lin(-W/2+.4, W/2-.4, 5): m.beam((x, -D/2+.4, ph+.9), (x, -D/2-1.0, ph+.9), .2, .24, 'M_Wood_Beam'); m.beam((x, -D/2, ph+.2), (x, -D/2-.8, ph+.8), .13, .13, 'M_Wood_Beam')       # 挑台
        [m.beam((-W/2+.1, -D/2-.1-.17*i, ph+1.05), (W/2-.1, -D/2-.1-.17*i, ph+1.05), .16, .05, 'M_Wood_Plank') for i in range(6)]; planks(m, -W/2+.1, W/2-.1, ph+1.08, ph+2.0, -D/2-.98, .05, 'M_Wood_Plank', r, w=.22)
    for k in (-1, 1):                                                      # 门扇敞开
        q = Mesher(3+k); w = pw/2-.08; gh = ph-pw*.28; planks(q, 0, w, .05, gh, 0, .12, 'M_Wood_Door', r, w=.28); [q.beam((0, -.09, z), (w, -.09, z), .05, .16, 'M_Iron') for z in (.6, 1.7, 2.8, gh-.4)]; IP.studs(q, lin(.2, w-.2, 6), (.6, 1.7, 2.8, gh-.4), -.12, .05); m.merge(q, m.at((k*(pw/2-.10), -D/2+1.0, 0), 90-k*8 if k < 0 else 90+8, (1, 1, 1)))
        B.inst('banner_flat_0' if main else 'banner_flat_2', (k*(W/2+tw/2), -D/2-1.75, zt-1.0), 0, 1.35 if main else 1.0)
        B.inst('brazier', (k*(pw/2+.7), -D/2-1.0, 0), 0)
    m.beam((-pw/2-.6, -D/2+.7, ph-pw*.5-.2), (pw/2+.6, -D/2+.7, ph-pw*.5-.2), .3, .3, 'M_Wood_Beam') if False else None
    m.poly([(-pw/2, -D/2-2, .04), (pw/2, -D/2-2, .04), (pw/2, D/2+2, .04), (-pw/2, D/2+2, .04)], 'M_Flagstone'); B.mesh(m, '城门木构')
# ============================================================ 汗宫
def deck(m, x0, y0, x1, y1, z, hole=None, step=.9, thick=.05, joist=True):
    """木楼板: 面板 + 苇席 + 圆木搁栅; hole=(x0,y0,x1,y1) 为楼梯洞"""
    n = max(1, round((y1-y0)/.27)); w = (y1-y0)/n
    def run(a, b, lo, hi, h0, h1): return [(a, b)] if hole is None or hi <= lo or h1 <= h0 else [(a, h0), (h1, b)]
    for i in range(n):
        y = y0+(i+.5)*w; segs = [(x0, x1)] if hole is None or not (hole[1] < y < hole[3]) else [(x0, hole[0]), (hole[2], x1)]
        [m.beam((p, y, z-thick/2), (q, y, z-thick/2), w-.006, thick, 'M_Wood_Plank') for p, q in segs if q-p > .05]
    R4 = [(x0, y0, x1, y1)] if hole is None else [(x0, y0, x1, hole[1]), (x0, hole[3], x1, y1), (x0, hole[1], hole[0], hole[3]), (hole[2], hole[1], x1, hole[3])]
    [m.box(((p+q)/2, (u+v)/2, z-thick-.02), (q-p, v-u, .03), 'M_Reed') for p, u, q, v in R4 if q-p > .05 and v-u > .05]
    if joist:
        for x in np.arange(x0+step/2, x1, step):
            segs = [(y0, y1)] if hole is None or not (hole[0] < x < hole[2]) else [(y0, hole[1]), (hole[3], y1)]
            [m.cyl((x, p, z-thick-.115), (x, q, z-thick-.115), .08, .075, 8, 'M_Log') for p, q in segs if q-p > .3]
    if hole:
        x0, y0, x1, y1 = hole; [m.beam((*p, z-.13), (*q, z-.13), .12, .30, 'M_Wood_Dark') for p, q in (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)))]
def rail(m, p0, p1, z, h=.95):
    d = math.dist(p0, p1); n = max(1, round(d/1.3)); L = lambda t: (p0[0]+(p1[0]-p0[0])*t, p0[1]+(p1[1]-p0[1])*t)
    [m.beam((*L(i/n), z), (*L(i/n), z+h+.06), .09, .09, 'M_Wood_Dark', up=(1, 0, 0)) for i in range(n+1)]; [m.beam((*p0, z+k), (*p1, z+k), .06, .075, 'M_Wood_Dark') for k in (.45, h)]; [m.beam((*L(t), z), (*L(t), z+h), .035, .035, 'M_Wood_Plank', up=(1, 0, 0)) for t in np.arange(.5, d/.17)/(d/.17)]
def keep(B, sp):
    """主堡：1.5 m 厚墙, 三层可上下——一层大厅, 二层按城市职能, 三层起居并通侧面挑廊, 梯道直上屋顶"""
    r = B.r; W, D = sp['w'], sp['d']; H = 15.; t = 1.5; A, Bz, Cz = 1.62, 6.40, 9.80; KZ = lambda z: 1-.055*z/9.; X = lambda z: (W/2-t)*KZ(z); Y = lambda z: (D/2-t)*KZ(z); th = getattr(B, 'theme', 'royal')
    s = Shell(batter=.055, amp=.06, seed=B.seed, bevel=.12, cell=1.1); s.R = 9.; R = rect(-W/2, -D/2, W/2, D/2)
    wins = lambda L: [op(u, .9 if z > 10 else .55, z, 1.5 if z > 10 else 1.0, 'win_arch_open' if z > 10 else 'win_small_open', z > 10, t, proud=t-.26) for z in (4.6, 7.8, 10.9) for u in lin(2.6, L-2.6, 5 if z > 10 else 4)]
    f = [o for o in wins(W) if not (o['z'] < 7 and abs(o['u']-W/2) < 3)]+[op(W/2, 2.3, 1.6, 3.4, None, True, t, rise=1.1, point=.2)]
    rt = [o for o in wins(D) if not (o['z'] > 10 and abs(o['u']-D/2) < 1.2)]+[op(D/2, 1.1, Cz-.01, 2.15, None, True, t, rise=.5)]
    E = [f, rt, [o for o in wins(W) if not (o['z'] < 7 and abs(o['u']-W/2) < 2.6)], wins(D)]
    s.prism(R, -1.5, H, [dict(open=o) for o in E], ph=.7, t=.7, plinth=1.7, roof=False)
    Rn = rect(-W/2+t, -D/2+t, W/2-t, D/2-t)
    for z0, z1 in ((A-.12, Bz-.1), (Bz-.12, Cz-.1), (Cz-.12, H-.3)):                                  # 各层内墙
        for i in range(4): ia, ib = Rn[i], Rn[(i+1) % 4]; L = math.dist(ia, ib); s.panel(ib, ia, z0, z1, [dict(o, u=L-(o['u']-t), depth=0, fill=None) for o in E[i] if z0 < o['z'] and o['z']+o['h'] < z1], 'M_Inner', 199., reveal=False, comps=False)
    B.shell(s, '主堡'); top = shr(R, .055, H, 0, 9.); merlons(B, top, H+.62, 1.5, 1.12)
    hx0, hx1, hy0, hy1 = W/2-9, W/2-1.6, D/2-8, D/2-1.4; ti = .4                                       # 屋顶梯间(空心)
    s2 = Shell(center=(W/2-5, D/2-4.6), batter=.03, seed=B.seed+3, bevel=.1); s2.z0 = H; O2 = [[op(3.7, 1.05, H+.02, 2.1, None, depth=ti), op(1.5, 1., H+2.6, 1.2, 'win_lat_open', depth=ti, proud=.2), op(5.8, 1., H+2.6, 1.2, 'win_lat_open', depth=ti, proud=.2)], [op(3.3, 1., H+2.6, 1.2, 'win_lat_open', depth=ti, proud=.2)], [], [op(3.3, 1., H+2.6, 1.2, 'win_lat_open', depth=ti, proud=.2)]]
    R2 = rect(hx0, hy0, hx1, hy1); s2.prism(R2, H-.35, H+5.2, [dict(open=o) for o in O2], ph=.5, t=.4); Rm = rect(hx0+ti, hy0+ti, hx1-ti, hy1-ti)
    for i in range(4): ia, ib = Rm[i], Rm[(i+1) % 4]; L = math.dist(ia, ib); s2.panel(ib, ia, H-.05, H+4.95, [dict(o, u=L-(o['u']-ti), depth=0, fill=None) for o in O2[i]], 'M_Inner', 199., reveal=False, comps=False)
    B.shell(s2, '主堡顶楼'); merlons(B, R2, H+5.6, 1.4, .8); B.inst('leaf_a', (W/2-5.3-.50, hy0-.02, H+.02), -98)
    m = Mesher(B.seed); stairs(m, 0, -D/2-4.6, 0, -D/2-.9, 0, 1.6, 4.2); m.box((0, -D/2-.3, .75), (4.6, 1.8, 1.7), 'M_Stone_Dressed'); timber_top(m, 6.4, 5.6, H+5.2, r, 2.7, W/2-5.3, D/2-4.7)
    for x in (-2.2, 2.2): _column(m, (x, -D/2-2.6, .55), 4.2, .15, r); m.beam((x, -D/2-3.4, 4.9), (x, -D/2+.3, 5.1), .2, .24, 'M_WoodCarved')
    m.beam((-3, -D/2-2.6, 4.75), (3, -D/2-2.6, 4.75), .22, .28, 'M_WoodCarved'); [m.cyl((x, -D/2-3.5, 5.12), (x, -D/2+.3, 5.3), .07, .07, 7, 'M_Log') for x in lin(-2.8, 2.8, 11)]; m.box((0, -D/2-1.6, 5.38), (6.2, 4.0, .16), 'M_RoofMud', cham=.3)
    for z in (6.7, 13.9):                                                  # 椽头一圈
        q = shr(R, .055, z, 0, 9.)
        for i in range(4): a, b = np.array(q[i]), np.array(q[(i+1) % 4]); L = np.linalg.norm(b-a); d = (b-a)/L; nr = np.array([d[1], -d[0]]); [m.cyl((*(a+d*u-nr*.3), z), (*(a+d*u+nr*r.uniform(.5, .75)), z), .085, .075, 8, 'M_Log') for u in np.arange(1., L-.6, 1.25)]
    for y in lin(-4, 4, 5): m.beam((W/2-1.6, y, 9.6), (W/2+1.1, y, 9.6), .2, .24, 'M_Wood_Beam'); m.beam((W/2-.7, y, 8.5), (W/2+.9, y, 9.5), .14, .14, 'M_Wood_Beam'); m.beam((W/2+1.0, y, 9.7), (W/2+1.0, y, 12.2), .13, .13, 'M_Wood_Beam', up=(0, 1, 0)); m.beam((W/2-1.4, y, 12.7), (W/2+1.5, y, 12.2), .12, .14, 'M_Wood_Beam')
    [m.beam((W/2-.9+.3*i, -4.4, 9.76), (W/2-.9+.3*i, 4.4, 9.76), .28, .05, 'M_Wood_Plank') for i in range(7)]; [m.beam((W/2+1.0, -4.3, z), (W/2+1.0, 4.3, z), .08, .1, 'M_Wood_Dark') for z in (10.1, 10.75, 12.1)]; [m.beam((W/2+1., y, 10.1), (W/2+1., y, 10.75), .05, .05, 'M_Wood_Plank', up=(1, 0, 0)) for y in np.arange(-4.2, 4.3, .22)]; [m.beam((W/2-1.3+.33*i, -4.8, 12.84-.055*i*1.6), (W/2-1.3+.33*i, 4.8, 12.84-.055*i*1.6), .3, .04, 'M_Wood_Grey') for i in range(9)]
    for k in (-1, 1): rail(m, (W/2-.35, k*4.3), (W/2+1.0, k*4.3), 9.79, .95)
    # —— 三段梯道 ——
    fx = -X(Bz)+.60; y0 = -Y(A)+1.5; y1 = y0+6.9; stairs(m, fx, y0, fx, y1, A, Bz, 2.1, 'M_Stone_Dressed'); xe = fx+1.05; hB = (-X(Bz)-.12, y0+2.9, xe+.03, y1)
    xa = -X(Bz)+2.95; xb = xa+5.1; gy = -Y(Cz)+.60; stairs(m, xa, gy, xb, gy, Bz, Cz, 2.1, 'M_Wood_Plank'); ye = gy+1.05; hC = (xa+1.05, -Y(Cz)-.12, xb, ye+.03)
    xd = W/2-3.1; xc = xd-7.3; by = Y(H)-.60; stairs(m, xc, by, xd, by, Cz, H, 2.1, 'M_Wood_Plank'); yf = by-1.05; hR = (xc+2.9, yf-.03, xd, Y(H)+.12)
    rail(m, (xe+.03, y0+2.9), (xe+.03, y1), Bz); rail(m, (hB[0]+.15, y0+2.9), (xe+.03, y0+2.9), Bz); rail(m, (xa+1.05, ye+.03), (xb, ye+.03), Cz); rail(m, (xa+1.05, -Y(Cz)+.05), (xa+1.05, ye+.03), Cz); rail(m, (hR[0], yf-.03), (xd-.05, yf-.03), H); rail(m, (hR[0], yf-.03), (hR[0], hy1-ti-.05), H)
    # —— 楼地面 ——
    m.poly([(-X(A)-.2, -Y(A)-.2, A), (X(A)+.2, -Y(A)-.2, A), (X(A)+.2, Y(A)+.2, A), (-X(A)-.2, Y(A)+.2, A)], 'M_Flagstone')
    deck(m, -X(Bz)-.2, -Y(Bz)-.2, X(Bz)+.2, Y(Bz)+.2, Bz, hB); deck(m, -X(Cz)-.2, -Y(Cz)-.2, X(Cz)+.2, Y(Cz)+.2, Cz, hC); ex, ey = (W/2-.5)*KZ(H), (D/2-.5)*KZ(H); [m.box(((p+q)/2, (u+v)/2, H-.13), (q-p, v-u, .26), 'M_RoofMud', cham=.02) for p, u, q, v in ((-ex, -ey, ex, hR[1]), (-ex, hR[3], ex, ey), (-ex, hR[1], hR[0], hR[3]), (hR[2], hR[1], ex, hR[3])) if v-u > .03]; deck(m, -X(H)-.2, -Y(H)-.2, X(H)+.2, Y(H)+.2, H-.27, hR)
    cx = min(4.0, X(A)*.44); cys = (-Y(A)*.40, Y(A)*.36)
    for z0, z1 in ((A, Bz), (Bz, Cz), (Cz, H-.27)):                                                     # 柱列与大梁
        hc = z1-z0-.50
        for x in (-cx, cx):
            if z0 == Bz and x < 0 and False: continue
            [_column(m, (x, y, z0), hc, .17 if z0 == A else .14, r) for y in cys]; ym = Y(z1)+.3; m.beam((x, -ym if not (z0 == Bz and hC[0]-.3 < x < hC[2]+.3) else ye+.1, z0+hc+.16), (x, ym if not (z0 == Cz and x > hR[0]-.3) else yf-.1, z0+hc+.16), .24, .30, 'M_WoodCarved')
    B.mesh(m, '主堡木构')
    for k in (-1, 1): B.inst('gate_leaf', (k*1.15, -D/2+t+.02, A), 90+k*(-12), (1, k, 1))              # 大门内开
    for x in (-5.2, 5.2): B.inst('banner_flat_0', (x, -D/2+.30, 12.6), 0, 2.0)
    for x in (-W/2+2, W/2-2): B.inst('tug', (x, -D/2+1.8, H), 0, 1.3)
    for x in (-3.4, 3.4): B.inst('brazier', (x, -D/2-4.2, 0), 0, 1.3); B.inst('armor', (x*1.3, -D/2-1.0, 0), 0)
    B.inst('shield_wall', (-3.9, -D/2-.05, 1.0), 0, 1.2); B.inst('shield_wall', (3.9, -D/2-.05, 1.0), 0, 1.2)
    # ================= 一层: 大厅 =================
    af = 1.12*(W*D/320.)**1.2; Lt = lambda p_, w_, c_=(1., .74, .47), r_=.25: B.light(p_, w_*af, c_, r_)
    mx = [(a+b)/2-W/2 for a, b in zip(lin(2.6, W-2.6, 4)[:-1], lin(2.6, W-2.6, 4)[1:])]; my = [(a+b)/2-D/2 for a, b in zip(lin(2.6, D-2.6, 4)[:-1], lin(2.6, D-2.6, 4)[1:])]; m5 = lambda L: [(a+b)/2-L/2 for a, b in zip(lin(2.6, L-2.6, 5)[:-1], lin(2.6, L-2.6, 5)[1:])]
    I = B.inst; Yb = Y(A); Xr = X(A); wl = lambda z: X(z)-.07; wb = lambda z: Y(z)-.07; z = A; kz = lambda c: f'kilim_{c}'; warm = (1., .74, .47); cool = (.70, .83, 1.)
    q = Mesher(B.seed+5); dw = min(5.2, 2*cx-1.6); q.box((0, Yb-1.15, z+.13), (dw, 2.3, .26), 'M_Wood_Dark', cham=.03); q.box((0, Yb-2.31, z+.13), (dw-.1, .03, .2), 'M_WoodCarved'); nb = round(dw/.27); [q.beam((-dw/2+(i+.5)*dw/nb, Yb-2.3, z+.275), (-dw/2+(i+.5)*dw/nb, Yb, z+.275), dw/nb-.006, .03, 'M_Wood_Plank') for i in range(nb)]; B.mesh(q, '大厅台基')
    I('throne' if th == 'royal' else 'hall_seat', (0, Yb-1.0, z+.29), 0, 1. if th == 'royal' else 1.15, color=1); I('drape', (0, wb(z+2.2)+.02, z+.1), 0, (dw/5.3, 1, .98), color=4); I('wolf_pelt', (0, Yb-1.95, z+.30), 0, .8)
    for k in (-1, 1): I('lampstand', (k*(dw/2-.35), Yb-1.9, z+.29), 20, 1.15); I('tug', (k*(dw/2-.35), Yb-.6, z+.29), 0, .82); I('banner_flat_%d' % (0 if k < 0 else 2), (k*(dw/2+.75), wb(z+3.7)+.06, z+3.75), 0, 1.05)
    I('hearth_hall', (0, -.55, z), 90); Lt((0, -.55, z+1.15), 300, (1., .56, .26), .5); Lt((0, -Yb+1.6, z+2.2), 130, cool, 1.1); Lt((Xr-2.6, Yb*.1, z+2.8), 80, cool, 1.2); carpet(B, 0, Yb-3.6, z+.012, 0, 0, 1.15); carpet(B, 0, -Yb+1.9, z+.012, 0, 4, 1.05)
    for k in (-1, 1): I('long_table', (k*2.25, -.45, z), 90, .95); [I('cushion', (k*(2.25+dx), y_, z), k*7*i, 1.1) for i, y_ in enumerate((-1.55, -.75, .05, .85)) for dx in ((.82, -.72) if cx > 3.3 else (.80,))]; carpet(B, k*2.25, -.45, z+.010, 0, 1+k, 1.35)
    xg = (3.75+Xr-1.15)/2; yg = -.15; G = lambda u, v, dz=0.: (xg+u, yg+v, z+dz)                                        # 右侧一组照原版大厅的家具: 软榻圆桌 / 长桌九椅 / 圆桌六凳 / 席地围坐
    if th == 'royal': I('sofa_takht', (Xr-.62, yg, z), -90); I('round_table__0', (Xr-1.95, yg, z), 20); carpet(B, Xr-1.9, yg, z+.014, 0, 5, 1.0); [I('cushion', (Xr-1.95+1.0*math.cos(a), yg+1.0*math.sin(a), z+.03), 30*i, 1.05) for i, a in enumerate((2.0, 3.0, 4.2))]
    if th == 'trade': I('table_high', G(0, 0), 90); [I('chair_steppe__0', G(k*.78, v), k*90+r.uniform(-6, 6)) for k in (-1, 1) for v in (-1.08, -.36, .36, 1.08)]; I('chair_steppe__0', G(0, 1.85), 0)
    if th == 'salt': I('round_table__1', G(0, 0), 10); [I('chair_steppe__1', G(1.02*math.cos(a), 1.02*math.sin(a)), 40*i) for i, a in enumerate(np.linspace(.2, math.tau+.2, 6, endpoint=False))]; carpet(B, xg, yg, z+.014, 90, 1, 1.05)
    if th == 'war': carpet(B, xg, yg, z+.014, 0, 4, 1.3); I('round_table__0', G(0, 0, .03), 40); [I('cushion', G(1.02*math.cos(a), 1.02*math.sin(a), .03), 50*i, 1.1) for i, a in enumerate(np.linspace(.5, math.tau+.5, 6, endpoint=False))]; I('man_sit', G(1.02*math.cos(.5), 1.02*math.sin(.5), .11), 118); I('basket', G(.5, 1.75), 20); I('jugs', G(-.5, 1.75), 0)
    for y_ in (-Yb*.52, Yb*.36): I('chandelier', (0, y_, Bz-.36), 30, 1.15); Lt((0, y_, Bz-1.75), 210, warm, .5)
    rk = dict(war=['rack_spear', 'rack_bow', 'rack_spear'], trade=['avdar', 'shelf', 'avdar'], salt=['rack_bow', 'avdar', 'rack_spear'], royal=['rack_spear', None, 'rack_bow'])[th]          # 右墙
    for nm, y_ in [q_ for q_ in zip(rk, (-Yb*.55, 0., Yb*.52)) if q_[0]]: d_ = 0. if nm == 'shelf' else .52 if nm.startswith('rack') else .34; I(nm, (wl(z+1)-d_, y_, z), -90, 1.)
    for i, y_ in enumerate(my): I(kz((i*2+B.seed) % 6), (wl(z+3.3)-.02, y_*KZ(z+3), z+3.75), -90, 1.15)
    I('shield_wall', (Xr*.62, wb(z+1.6), z+1.05), 0, 1.15); I('armor', (Xr*.60, Yb-.55, z), 0); I('armor', (Xr*.60+.95, Yb-.55, z), 0); I('pot_big', (Xr-.7, Yb-.7, z), 0); I('barrel', (Xr-.65, -Yb+.7, z), 0); I('barrel', (Xr-1.55, -Yb+.65, z), 40); I('sacks', (Xr-2.7, -Yb+.7, z), 180); I('firewood', (2.6, -Yb+.55, z), 180); I('bench', (-2.7, -Yb+.45, z), 180); I('rack_saddle', (xe+1.05, -Yb*.05, z), 90, .95); I('jugs', (xe+.7, Yb-.8, z), 90); I('avdar', (xe+1.35, Yb-.45, z), 0, 1.05); I(kz(3), (-Xr*.60, wb(z+3.4)-.02, z+3.4), 0, 1.1)
    [I('man_guard', (k*(dw/2+.75), Yb-1.75, z), k*8) for k in (-1, 1)]; dxs = .82 if cx > 3.3 else .80                    # 侍卫、围坐的客人、近侍
    [I('man_sit', (k*(2.25+dxs), y_, z+.09), k*-90) for k, y_ in ((-1, -1.50), (-1, .10), (1, -.72), (1, .88))]; I('man_talk', (-1.5, Yb-3.3, z), 170); I('man_stand', (Xr*.62, -Yb*.46, z), -150)
    # ================= 二层: 按城市职能 =================
    z = Bz; Yb = Y(z); Xr = X(z); yk = y1+.4
    I('map_table', (.4, .55, z), 0, 1.05); carpet(B, .4, .55, z+.012, 90, 3, 1.6); I('chandelier_low', (.4, .55, Cz-.34), 10, .95); Lt((.4, .55, Cz-1.4), 280, warm, .45); I('chandelier_low', (Xr*.62, -Yb*.12, Cz-.34), 40, .85); Lt((Xr*.62, -Yb*.12, Cz-1.35), 210, warm, .45); [Lt(p_, 105, cool, 1.3) for p_ in ((Xr-2.5, Yb*.32, z+1.7), (-Xr*.15, Yb-2.5, z+1.7), (Xr*.40, -Yb+2.5, z+1.7))]; [I('stool', (.4+x_, .55+y_, z), 30*x_) for x_, y_ in ((-1.45, .1), (1.5, -.1), (.35, 1.05))]; I('lampstand', (-cx+.6, Yb-.9, z), 0, 1.15); Lt((-cx+.6, Yb-.9, z+1.7), 70, warm)
    I('man_talk', (.2, 1.62, z), 5); I('man_stand', (1.15, 1.66, z), -12); I('man_stand' if th != 'war' else 'man_guard', (Xr*.40, -Yb*.28, z), 120)
    slots = [(x_, Yb-.50, 0) for x_ in np.arange(-Xr*.42, Xr-1.2, 2.55)]+[(Xr-.52, y_, -90) for y_ in np.arange(Yb*.52, -Yb*.55, -2.5)]                                                  # 后墙与右墙
    fill = dict(war=['rack_spear', 'rack_bow', 'armor2', 'rack_spear', 'rack_bow', 'armor2', 'shield', 'rack_saddle'], royal=['avdar2', 'chest2', 'rack_bow', 'shelf', 'armor2', 'avdar2', 'rack_spear', 'chest2'], trade=['silk', 'carpets', 'chest2', 'bales', 'silk', 'shelf', 'bales', 'carpets'], salt=['salt_slabs', 'salt_slabs', 'sacks', 'shelf', 'salt_slabs', 'sacks', 'rack_bow', 'chest2'])[th]
    for (x_, y_, a_), nm in zip(slots, fill):
        c_, s_ = math.cos(math.radians(a_)), math.sin(math.radians(a_)); P = lambda u, v: (x_+c_*u-s_*v, y_+s_*u+c_*v, z)
        if nm == 'armor2': [I('armor', P(u, .02), a_) for u in (-.62, .62)]
        elif nm == 'avdar2': [I('avdar', P(u, .16), a_, 1.05) for u in (-.55, .55)]
        elif nm == 'chest2': [I('chest', P(u, .12), a_, 1.1) for u in (-.62, .62)]
        elif nm == 'shield': I('shield_wall', (*P(0, .45)[:2], z+.55), a_, 1.15); I('barrel', P(0, 0), 0)
        elif nm == 'silk': I('goods_silk_g', P(0, .0), a_, 1.); I('avdar', P(0, -.95), a_) if False else None
        elif nm == 'carpets': I('goods_carpet_g', P(0, .1), a_, .95)
        elif nm == 'shelf': I('shelf', P(0, .47), a_, 1.1); I('jugs', P(-.4, .1), a_); I('basket', P(.45, .1), a_)
        else: I(nm, P(0, 0), a_)
    if th in ('war', 'royal'): [I('sleep_mat', (xa+.6+i*1.05 if False else Xr-1.15, -Yb+1.0+.95*i, z), 0, 1.) for i in range(2)]
    if th in ('trade', 'salt'): I('scales', (Xr-1.4, -Yb+1.2, z), 180); I('bales' if th == 'trade' else 'sacks', (xb+.9, -Yb+.8, z), 0)
    mid = dict(war=[('rack_spear', .50, -.52, 90), ('rack_bow', .50, .02, 90), ('grind', .24, -.60, 20), ('crate', .30, -.36, 80), ('crate', .30, -.36, 95), ('barrel', .72, -.62, 0), ('sleep_mat', -.40, .80, 0), ('sleep_mat', -.40, .60, 0)], royal=[('long_table', .56, -.20, 90), ('cushion', .68, -.32, 0), ('cushion', .68, -.08, 9), ('cushion', .44, -.30, 4), ('cushion', .44, -.06, -8), ('drum', .84, -.74, 230), ('chest', .30, -.74, 28), ('chest', .40, -.60, -14), ('chest', .27, -.56, 80), ('goods_metal_g', .50, -.74, 180), ('armor', .16, -.80, 180), ('bales', -.40, .52, 90), ('goods_silk_g', .34, .34, 90), ('avdar', -.42, .84, 0), ('lampstand', .62, -.52, 0), ('stool', .16, .50, 0)],
        trade=[('bales', .50, -.50, 90), ('bales', .52, -.05, 84), ('rack_carpet', .30, -.62, 12), ('crate', .70, -.30, 80), ('basket', .70, -.06, 0), ('goods_spice_g', .56, .36, 90), ('barrel', .30, -.32, 0), ('avdar', -.42, .84, 0)], salt=[('salt_slabs', .48, -.50, 90), ('salt_slabs', .48, -.12, 90), ('salt_slabs', .72, -.32, 90), ('sacks', .28, -.62, 10), ('sacks', .50, .30, 80), ('barrel', .72, .04, 0), ('bucket', .30, -.36, 0), ('avdar', -.42, .84, 0)])[th]
    for nm, u, v, a_ in mid: I(nm, (Xr*u, Yb*v, z), a_)
    carpet(B, Xr*.52, -Yb*.22, z+.014, 0, dict(war=4, royal=0, trade=5, salt=1)[th], 1.7); carpet(B, -Xr*.36, Yb*.70, z+.012, 90, 2, 1.15)
    for i, x_ in enumerate(mx): I(kz((i+B.seed) % 6), (x_*KZ(z), wb(z+2.5)-.02, z+2.72), 0, .82)
    for i, y_ in enumerate(my): I(kz((i+3+B.seed) % 6), (wl(z+2.5)-.02, y_*KZ(z), z+2.72), -90, .82)
    [I(kz(i), (-wl(z+2.4)+.02, y_, z+2.35), 90, .9) for i, y_ in ((1, yk+.9),)]; I('bench', (-Xr+.45, yk+1.6, z), 90) if yk+2.6 < Yb else None
    # ================= 三层: 起居 =================
    z = Cz; Yb = Y(z); Xr = X(z); I('couch_khan', (-Xr+.95, Yb*.18, z), 90, .95); I('drape', (-Xr+.12, Yb*.18, z+.02), 90, (.92, 1, .86), color=4); I('wolf_pelt', (-Xr+3.0, Yb*.18, z+.02), 90, 1.0); I('lampstand', (-Xr+.6, Yb*.18+2.35, z), 0, 1.1); I('avdar', (-Xr+.5, Yb-1.0, z), 90, 1.05); I('avdar', (-Xr+1.5, Yb-.36, z), 0, 1.05); I('avdar', (-Xr+2.55, Yb-.36, z), 0, 1.05)
    for c_, (x_, y_, a_) in enumerate(((-.2, .2, 0), (1.9, .2, 0), (-Xr+3.0, .3, 0))): carpet(B, x_, y_, z+.012+.002*c_, a_, (0, 2, 5)[c_], 1.5)
    for c_, (x_, y_, a_) in enumerate(((3.9, -1.2, 0), (-Xr+4.1, Yb*.72, 90), (-.4, Yb*.62, 90), (Xr*.55, -Yb*.66, 90), (Xr-1.3, .6, 0))): carpet(B, x_, y_, z+.008+.0015*c_, a_, (4, 1, 3, 2, 0)[c_], 1.35)
    I('screen', (-Xr+4.15, Yb*.18-2.0, z), 78, 1.); I('armor', (-Xr+.6, Yb*.18-2.5, z), 90); I('rack_bow', (-Xr+.55, -Yb*.62 if hC[0] > -Xr+1.6 else Yb*.6, z), 90, .9); I('low_table', (3.9, -1.5, z+.02), 90, .9, color=3); I('cushion', (3.9, -.55, z+.02), 5); I('cushion', (3.2, -1.5, z+.02), -8); I('chest', (Xr-.55, -Yb*.12, z), -90, 1.1); I('avdar', (xb+1.5, -Yb+.4, z), 180, 1.05); I('avdar', (xb+2.6, -Yb+.4, z), 180, 1.05); I('pot_big', (Xr-.6, Yb*.12-1.9, z), 0) if False else None
    [Lt(p_, w_, cool, 1.4) for p_, w_ in (((Xr-2.7, -Yb*.3, z+2.0), 150), ((-Xr+2.8, -Yb*.42, z+2.0), 130), ((-Xr*.3, Yb-2.7, z+2.0), 130), ((Xr*.35, -Yb+2.7, z+2.0), 130))]
    I('low_table', (.85, .25, z+.02), 0, 1.15); [I('cushion', (.85+x_, .25+y_, z+.02), a_, 1.15) for x_, y_, a_ in ((-1.15, 0, 5), (1.15, .1, -7), (-.35, .95, 12), (.45, .98, -9), (.05, -.92, 3))]; I('man_sit', (2.02, .35, z+.11), -90); I('man_sit', (.45, 1.24, z+.11), 0); I('chandelier', (.85, .25, H-.62), 0, .95); Lt((.85, .25, H-2.1), 330, warm, .5); Lt((-Xr+1.3, Yb*.18+1.9, z+1.9), 110, warm)
    I('loom', (Xr-1.0, -Yb+1.25, z), 218, 1.); I('felt_roll', (Xr-.65, -Yb*.38, z), 90, .8); I('shelf', (min(xc-1.2, -cx+2.2), wb(z+1.3)+.05, z), 0, 1.) if xc > -1.0 else None; I('jugs', (Xr-.6, Yb*.36, z), -90); I('tandoor', (0, 0, -50)) if False else None; [I(kz((i*2+4) % 6), (wl(z+3.1)-.02, y_*KZ(z), z+3.25), -90, 1.1) for i, y_ in enumerate(m5(D)[:1]+m5(D)[-1:])]; [I(kz((i*2+1) % 6), (x_*KZ(z), wb(z+3.1)-.02, z+3.25), 0, 1.1) for i, x_ in enumerate(m5(W)[:2])]; I('banner_flat_0', (-Xr+.09, Yb*.18+2.9, z+3.5), 90, 1.) if False else None
    # ================= 屋顶 =================
    I('roof_canopy', (-W/2+4.6, .8, H), 0, 1., color=4); I('brazier', (-W/2+2.6, -D/2+4.4, H), 0); I('rack_bow', (hx0-.9, hy0+3.6, H), -90); I('bench', (W/2-5.3+2.3, hy0-.5, H), 0); Lt((W/2-5.3, D/2-4.6, H+3.6), 60, warm); I('lantern_hang', (W/2-5.3, D/2-5.2, H+4.9), 0)
def audience(B, sp):
    """议事大殿：高台 + 双排雕花榆木柱敞廊(ayvan) + 可进入的厚墙正殿"""
    r = B.r; W, D = sp['w'], sp['d']; zt = 1.5; m = Mesher(B.seed); hy = 0.; Hh = 7.6
    m.box((0, 0, zt/2-.5), (W, D, zt+1.), 'M_Stone_Dressed', cham=.03); m.box((0, 0, zt+.0), (W+.35, D+.35, .22), 'M_Stone_Dressed', cham=.2); m.poly([(-W/2, -D/2, zt+.115), (W/2, -D/2, zt+.115), (W/2, D/2, zt+.115), (-W/2, D/2, zt+.115)], 'M_Flagstone'); z = zt+.11
    stairs(m, 0, -D/2-3.2, 0, -D/2, 0, zt, 7.5)
    s = Shell(center=(0, 4), batter=.012, seed=B.seed, bevel=.08, mat='M_Adobe_Fine'); s.R = 10.; ring = rect(-W/2+.8, hy, W/2-.8, D/2-.5); L = W-1.6; Ls = D/2-.5
    s.hall(ring, .85, z, z+Hh, [[op(L/2, 3.0, z, 4.6, 'open', True, rise=1.4, point=.25)]+[op(L/2+k*7.4, 1.8, z, 3.1, 'open', True, rise=.9, point=.2) for k in (-1, 1)]+[op(L/2+k*3.9, 1.0, z+1.1, 1.5, 'win_arch_open', True) for k in (-1, 1)]+[op(L/2+k*10.7, .9, z+1.1, 1.5, 'win_arch_open', True) for k in (-1, 1)], [op(Ls/2, .9, z+3.6, 1.5, 'win_arch_open', True)], [op(u, .9, z+4.2, 1.5, 'win_arch_open', True) for u in lin(4, L-4, 5)], [op(Ls/2, .9, z+3.6, 1.5, 'win_arch_open', True)]], ph=.7); B.shell(s, '大殿')
    merlons(B, ring, z+Hh+.6, 1.6, .8, skip=(0,)); hc = Hh-.75
    for row, y in enumerate((-D/2+.9, -D/2+4.6)):
        for x in lin(-W/2+1.6, W/2-1.6, 7): _column(m, (x, y, z), hc, .21, r)
        m.beam((-W/2+.5, y, z+hc+.14), (W/2-.5, y, z+hc+.14), .30, .36, 'M_WoodCarved'); m.beam((-W/2+.4, y, z+hc+.42), (W/2-.4, y, z+hc+.42), .36, .2, 'M_Wood_Dark')
    for x in lin(-W/2+.6, W/2-.6, 27): m.beam((x, -D/2-.75, z+hc+.62), (x, hy+.4, z+hc+.62), .16, .2, 'M_Wood_Dark')
    n = 34
    for i in range(n): m.beam((-W/2+.1, -D/2-.8+(D/2+1.2)*(i+.5)/n, z+hc+.75), (W/2-.1, -D/2-.8+(D/2+1.2)*(i+.5)/n, z+hc+.75), (D/2+1.2)/n-.01, .05, 'M_Wood_Plank')
    m.box((0, -D/4-.3, z+hc+.93), (W-.1, D/2+1.0, .3), 'M_RoofMud', cham=.25); m.beam((-W/2+.05, -D/2-.86, z+hc+.80), (W/2-.05, -D/2-.86, z+hc+.80), .08, .42, 'M_WoodCarved')
    for k in (-1, 1):                                                       # 顶上小毡亭
        B.inst('banner_flat_1', (k*5.6, hy-.06, z+Hh-1.0), 0, 1.5)
    y1 = D/2-1.6
    for w_, d_, y_, z0_, h_ in ((8.2, 3.5, y1-1.45, 0, .30), (5.0, 2.1, y1-.85, .30, .28)):          # 两级木台: 板面 + 雕花边
        m.box((0, y_, z+z0_+h_/2-.02), (w_-.08, d_-.08, h_-.04), 'M_Wood_Dark'); n_ = int(d_/.24); [m.beam((-w_/2, y_-d_/2+d_*(q+.5)/n_, z+z0_+h_), (w_/2, y_-d_/2+d_*(q+.5)/n_, z+z0_+h_), d_/n_-.008, .045, 'M_Wood_Plank') for q in range(n_)]; m.beam((-w_/2, y_-d_/2-.01, z+z0_+h_*.45), (w_/2, y_-d_/2-.01, z+z0_+h_*.45), .05, h_*.78, 'M_WoodCarved'); [m.beam((k*w_/2, y_-d_/2, z+z0_+h_*.45), (k*w_/2, y_+d_/2, z+z0_+h_*.45), .05, h_*.78, 'M_WoodCarved') for k in (-1, 1)]
    B.inst('throne', (0, y1-.35, z+.655), 0); B.inst('drape', (0, D/2-1.38, z+.6), 0, (1.12, 1, 1.12), color=4)
    [_column(m, (x, 3.4, z), Hh-.78, .16, r) for x in (-7.4, 7.4)]; m.beam((-W/2+1.7, 3.4, z+Hh-.62), (W/2-1.7, 3.4, z+Hh-.62), .26, .30, 'M_WoodCarved'); [m.beam((x, .8, z+Hh-.42), (x, D/2-1.2, z+Hh-.42), .15, .16, 'M_Wood_Dark') for x in np.arange(-W/2+2.1, W/2-1.7, .98)]; B.mesh(m, '大殿木构'); [B.inst(f'kilim_{i % 6}', (x, D/2-1.42, z+3.9), 0, 1.25) for i, x in enumerate((-10.2, -7.6, -5.0, 5.0, 7.6, 10.2))]; carpet(B, 0, y1-1.55, z+.612, 90, 0, .62); carpet(B, 0, y1-2.55, z+.335, 90, 2, .62); [carpet(B, k*3.1, y1-1.5, z+.335, 0, 1+k, 1.0) for k in (-1, 1)]
    for i, (x, y) in enumerate([(0, 2.2), (0, -2.2), (-3.4, 3.2), (3.4, 3.2), (-6.6, 3.2), (6.6, 3.2), (-9.4, 3.4), (9.4, 3.4), (0, -5.4), (-6, -2.4), (6, -2.4)]): carpet(B, x, y, z+.035, 90 if abs(x) > 3 else 0, i, 1.55)
    for x in (-4.6, 4.6): B.inst('brazier', (x*1.1, 4.6, z), 0, 1.2); B.inst('tug', (x*.78, y1-.9, z+.32), 0, .92); B.inst('armor', (x*1.7, 6.2, z), 180)
    for x in (-4.6, 4.6): B.light((x*1.1, 4.6, z+1.8), 210); B.inst('lantern_hang', (x*.8, 2.6, z+Hh-.4), 20, 1.5); B.light((x*.8, 2.4, z+Hh-2.4), 200, (1., .66, .38), .4)
    for x in (-10.5, 10.5): B.inst('chest', (x, 6.2, z), 0, 1.3); B.inst('pot_big', (x, 1.6, z), 0)
    for x in (-4.4, 4.4): B.inst('brazier', (x, -D/2-2.6, 0), 0, 1.3); B.inst('banner_0', (x*1.5, -D/2-2.2, 0), 0, 1.25)
def royal_ger(B, sp):
    r = B.r; m = Mesher(B.seed); R0 = 8.6
    m.lathe([(R0, -1.5), (R0, .5), (R0-.7, .5), (R0-.7, .95), (.01, .95)], 40, 'M_Stone_Dressed', smooth=False, caps=False); stairs(m, 0, -R0-2.0, 0, -R0+.6, 0, .95, 4.4)
    for a in lin(0, tau, 26, endpoint=False):
        if abs(math.sin(a)+1) < .12: continue
        m.beam(((R0-.9)*math.cos(a), (R0-.9)*math.sin(a), .95), ((R0-.9)*math.cos(a), (R0-.9)*math.sin(a), 1.75), .1, .1, 'M_WoodPaint', up=(1, 0, 0))
    P = [((R0-.9)*math.cos(a), (R0-.9)*math.sin(a), 1.7) for a in lin(-math.pi/2+.34, 1.5*math.pi-.34, 60)]; m.tube(P, .05, 'M_WoodPaint', 6); m.tube([(x, y, 1.32) for x, y, z in P], .035, 'M_WoodPaint', 5); B.mesh(m, '汗帐台', color=(.42, .09, .06, 1)); B.inst('ger_royal', (0, 0, .95), 0, 1.0, color=(.42, .09, .06, 1))
    B.light((0, 0, .95+1.3), 260, (1., .50, .20), .5); [B.light((k*1.95, 2.8, .95+2.0), 90, (1., .62, .32), .3) for k in (-1, 1)]; [B.light((k*2.0, -2.2, .95+2.0), 70, (1., .62, .32), .3) for k in (-1, 1)]
    [B.inst('man_sit', (k*3.42, y_, 1.10), k*-90) for k, y_ in ((-1, .05), (-1, 1.92), (1, -.92), (1, .97))]; [B.inst('man_guard', (k*1.75, -4.75, 1.01), k*-20) for k in (-1, 1)]; B.inst('man_talk', (-.75, 3.0, 1.03), 190)                      # 帐内宾客与怯薛
    for x in (-2.6, 2.6): B.inst('tug', (x, -R0+1.0, .95), 0, 1.35); B.inst('brazier', (x*1.2, -R0-1.2, 0), 0, 1.2); B.inst('horse_armor', (x*2.3, -R0-2.6, 0), 90-x*8, 1, color=3)
    carpet(B, 0, -7.2, .97, 0, 2, 1.3); carpet(B, 0, -R0-3.6, .05, 0, 0, 1.4)
def treasury(B, sp):
    W, D = sp['w'], sp['d']; s = Shell(batter=.03, seed=B.seed, bevel=.1); s.prism(rect(-W/2, -D/2, W/2, D/2), -1.2, 5.2, [dict(open=[op(W/2, 1.7, 0, 2.4, 'door_dbl', depth=.5)]+[op(u, .5, 3.2, .5, 'win_small') for u in (2, W-2)]), {}, {}, {}], ph=.6, t=.5, plinth=2.6); B.shell(s, '宝库'); merlons(B, rect(-W/2, -D/2, W/2, D/2), 5.7, 1.4, .8)
    for x in (-2, 2): B.inst('rack_spear', (x*1.4, -D/2-.6, 0), 0); B.inst('brazier', (x*.75, -D/2-.9, 0), 0)
    B.inst('chest', (3.9, -D/2-1.6, 0), 10); B.inst('chest', (4.9, -D/2-1.2, 0), -20)
def guardhouse(B, sp): longhouse(B, sp, 3.9, 3, 'porch')
def longhouse(B, sp, H=4., bays=6, porch='porch', two=False):
    r = B.r; W, D = sp['w'], sp['d']; s = Shell(batter=.015, seed=B.seed); b = W/bays; f = []
    for i in range(bays): f.append(op((i+.5)*b, 1.05, 0, 2.1, 'door_b' if i % 2 else 'door_a') if i % 2 == 0 or bays < 4 else op((i+.5)*b, .75, .95, .9, 'win_shut'))
    cut = W*.38; s.prism(rect(-W/2, -D/2, W/2, D/2), -1.2, H, [dict(open=f), {}, dict(open=[op((i+.5)*b, .5, H-1.2, .5, 'win_small') for i in range(bays)]), {}], ph=.5, t=.32, plinth=.55 if r.random() < .6 else None)
    if two: s.prism(rect(-W/2+.6, -D/2+1.6, -W/2+cut, D/2-.2), H-.1, H+3.1, [dict(open=[op(1.6, 1.0, H+.05, 2.05, 'door_a')]+[op(u, .75, H+.95, .9, 'win_shut') for u in np.arange(3.6, cut-1.4, 2.)]), dict(open=[op(3, .75, H+.95, .9, 'win_shut')]), {}, {}], ph=.45, t=.3)
    B.shell(s, sp['name']); m = Mesher(B.seed)
    if porch: k = max(1, round(W/5.2)); [B.inst('porch', (-W/2+W*(i+.5)/k, -D/2, 2.75), 0, (W/k/4.05, 1.25, 1.075), tint=True) for i in range(k)]
    [m.cyl((x, D/2-.2, H-.3), (x, D/2+.6, H-.32), .07, .06, 8, 'M_Log') for x in np.arange(-W/2+.7, W/2-.4, 1.05)]; B.mesh(m, sp['name']+'_木')
def barracks(B, sp):
    longhouse(B, sp, 4., 8, 'porch', True); W, D = sp['w'], sp['d']; r = B.r
    for nm, x in (('rack_spear', -12), ('rack_bow', -5), ('rack_saddle', 2), ('armor', 7), ('armor', 8.4), ('rack_spear', 12.5)): B.inst(nm, (x, -D/2-3.2, 0), r.uniform(-6, 6))
    for x in (-14.5, 5, 15): B.inst('banner_%d' % r.randrange(3), (x, -D/2-3.4, 0), 0)
def armory(B, sp):
    r = B.r; W, D = sp['w'], sp['d']; s = Shell(batter=.02, seed=B.seed); n = 5; b = (W-1)/n; s.prism(rect(-W/2, -D/2, W/2, D/2), -1.2, 4.4, [dict(open=[op(.5+(i+.5)*b, 2.7, 0, 3.1, None, True, 1.6, rise=1.1, point=.2, back=True) for i in range(n)]), {}, {}, dict(open=[op(D/2, 1.05, 0, 2.1, 'door_b')])], ph=.5, t=.34, plinth=None)
    s.prism(rect(-W/2+4, -D/2+2.2, W/2-3, D/2-.3), 4.3, 7.6, [dict(open=[op(1.4, 1., 4.45, 2.05, 'door_a')]+[op(u, .9, 5.1, 1.5, 'win_arch', True) for u in (3.7, 6., 8.3, 10.4)]), dict(open=[op(3.8, 1, 5.1, 1.2, 'win_lat')]), {}, {}], ph=.45, t=.3); B.shell(s, '甲仗库'); m = Mesher(1)
    for i in range(n): x = -W/2+.5+(i+.5)*b; B.inst(['rack_bow', 'rack_spear', 'shield_wall', 'rack_bow', 'rack_spear'][i], (x, -D/2+.95 if i != 2 else -D/2+1.55, 0 if i != 2 else .3), 0, .92)
    [m.cyl((x, -D/2+.2, 4.2), (x, -D/2-.6, 4.18), .07, .06, 8, 'M_Log') for x in np.arange(-W/2+.6, W/2, .95)]; B.mesh(m, '甲仗库_木'); B.inst('awn_plank', (-W/2+.5+1.5*b, -D/2, 3.4), 0, (1.7, 1.3, 1)); B.inst('table', (-6, -D/2-1.8, 0), 8); B.inst('grind', (6.5, -D/2-1.6, 0), 30); B.inst('armor', (3.6, -D/2-1.3, 0), 0); B.inst('haybale', (8.4, -D/2-1.2, 0), 0)
# ============================================================ 商业
def caravanserai(B, sp):
    r = B.r; W, D = sp['w'], sp['d']; dp = 5.4; H = 4.7; pw = 9.; s = Shell(batter=.012, amp=.05, seed=B.seed, bevel=.08, cell=1.1); s.R = 22; x0, x1, y0, y1 = -W/2, W/2, -D/2, D/2; cw = W-2*dp; cd = D-2*dp
    def arcs(L, skip=None, w=2.7, h=3.4):
        n = int(L/3.7); b = L/n; return [op((i+.5)*b, w, .25, h, 'door_a' if i % 3 else 'door_b', True, 2.1, rise=1.25, point=.25, back=True) for i in range(n) if not (skip and abs((i+.5)*b-L/2) < skip)]
    s.prism([(x0, y1-dp), (x0+dp, y1-dp), (x1-dp, y1-dp), (x1, y1-dp), (x1, y1), (x0, y1)], -1.5, H+3.3, [dict(wall=True, z0=H-.1, open=[op(dp/2, 1., H+.05, 2.05, 'door_a')]), dict(open=arcs(cw)+[dict(op(u, 2.2, H+.25, 2.3, 'win_lat', True, 1.2, rise=1.0, point=.25), back=True) for u in np.arange(cw/int(cw/3.7)/2, cw, cw/int(cw/3.7))]), dict(wall=True, z0=H-.1, open=[op(dp/2, 1., H+.05, 2.05, 'door_a')]), {}, dict(open=[op(u, .5, H+1.4, .5, 'win_small') for u in np.arange(3, W-2, 4.4)]), {}], ph=.5, t=.35)
    for k in (-1, 1):
        a, b = (x0, x0+dp) if k < 0 else (x1-dp, x1); E = [{}, dict(open=arcs(cd)), dict(wall=False, par=False), dict(open=[op(u, .5, 3.4, .5, 'win_small') for u in np.arange(4, cd+dp-2, 5)])] if k < 0 else [{}, dict(open=[op(u, .5, 3.4, .5, 'win_small') for u in np.arange(4, cd+dp-2, 5)]), dict(wall=False, par=False), dict(open=arcs(cd))]
        if k < 0: ring = [(a, y0), (b, y0), (b, y0+dp), (b, y1-dp), (a, y1-dp)]; E = [{}, dict(wall=False, par=False), dict(open=arcs(cd)), dict(wall=False, par=False), dict(open=[op(u, .5, 3.4, .5, 'win_small') for u in np.arange(4, cd+dp-2, 5)])]
        else: ring = [(a, y0), (b, y0), (b, y1-dp), (a, y1-dp), (a, y0+dp)]; E = [{}, dict(open=[op(u, .5, 3.4, .5, 'win_small') for u in np.arange(4, cd+dp-2, 5)]), dict(wall=False, par=False), dict(open=arcs(cd)), dict(wall=False, par=False)]
        s.prism(ring, -1.5, H, E, ph=.55, t=.35)
        c, d = (x0+dp, -pw/2) if k < 0 else (pw/2, x1-dp); s.prism(rect(c, y0, d, y0+dp), -1.5, H, [dict(open=[op(u, 2.5, 0, 2.25, 'shop', depth=1.5) for u in np.arange(1.9, d-c-1.2, 3.4)]), dict(wall=False, par=False), dict(open=arcs(d-c)), dict(wall=False, par=False)], ph=.55, t=.35)
    s.prism(rect(-pw/2, y0-1.5, pw/2, y0+dp+.6), -1.5, 8.8, [dict(open=[op(pw/2, 4.2, -1.5, 6.9, None, True, dp+2.1, rise=2.1, point=.3)]+[op(pw/2+k*3.1, .9, 5.6, 1.5, 'win_arch', True) for k in (-1, 1)]), {}, dict(open=[op(pw/2, 4.2, -1.5, 6.9, None, True, 0, rise=2.1, point=.3)]+[op(pw/2+k*3.1, .9, 5.6, 1.5, 'win_arch', True) for k in (-1, 1)]), {}], ph=.7, t=.5)
    B.shell(s, '驿站'); merlons(B, rect(-pw/2, y0-1.5, pw/2, y0+dp+.6), 9.4, 1.5, .85); m = Mesher(B.seed)
    for cx, cy in ((x0+1.55, y0+1.55), (x1-1.55, y0+1.55), (x1-1.55, y1-1.55), (x0+1.55, y1-1.55)):          # 角楼内收, 不堵两侧巷道
        t = Shell(center=(cx, cy), batter=.10, amp=.05, seed=int(cx*3+cy), bevel=.1); t.R = 3.; ring = [(cx+2.3*math.cos(a), cy+2.3*math.sin(a)) for a in lin(0, tau, 12, endpoint=False)]; t.prism(ring, -1.5, 8.6 if cy > 0 else 6.6, None, ph=.5, t=.4); B.shell(t, '驿站角楼'); merlons(B, shr(ring, .10, 7, 0, 3., (cx, cy)), 9.0 if cy > 0 else 7.0, 1.2, .72)
    m.poly([(-W/2+dp, -D/2+dp, .06), (W/2-dp, -D/2+dp, .06), (W/2-dp, D/2-dp, .06), (-W/2+dp, D/2-dp, .06)], 'M_Flagstone'); m.poly([(-2.1, y0-3.5, .07), (2.1, y0-3.5, .07), (2.1, y0+dp+1, .07), (-2.1, y0+dp+1, .07)], 'M_Flagstone')
    stairs(m, x0+dp+.8, y1-dp-5.6, x0+dp+.8, y1-dp-.1, .06, 0.3, 1.2) if False else None
    for k in (-1, 1): q = Mesher(k+2); planks(q, 0, 2.0, .1, 4.4, 0, .1, 'M_Wood_Door', r, w=.25); [q.beam((0, -.08, z), (2, -.08, z), .05, .13, 'M_Iron') for z in (.6, 2.2, 3.8)]; m.merge(q, m.at((k*2.02, y0+.2, 0), 90+k*8))
    [m.beam((x, y1-dp+.4, H+.0), (x, y1-dp-1.7, H+.0), .14, .18, 'M_Wood_Beam') for x in np.arange(x0+dp+.4, x1-dp, 1.85)]; [m.beam((x0+dp, y1-dp-.15-.2*i, H+.12), (x1-dp, y1-dp-.15-.2*i, H+.12), .19, .05, 'M_Wood_Plank') for i in range(8)]                       # 二层外廊
    for x in np.arange(x0+dp+.4, x1-dp, 3.7): _column(m, (x, y1-dp-1.55, .06), H-.15, .1, r, True); m.beam((x, y1-dp-1.6, H+.1), (x, y1-dp-1.6, H+1.05), .1, .1, 'M_Wood_Dark', up=(0, 1, 0))
    [m.beam((x0+dp, y1-dp-1.6, z), (x1-dp, y1-dp-1.6, z), .07, .08, 'M_Wood_Dark') for z in (H+.5, H+1.05)]; [m.beam((x, y1-dp-1.6, H+.5), (x, y1-dp-1.6, H+1.03), .035, .035, 'M_Wood_Plank', up=(0, 1, 0)) for x in np.arange(x0+dp+.2, x1-dp, .24)]
    xs = x1-dp-1.0; stairs(m, xs, y1-dp-10.2, xs, y1-dp-1.5, .06, H+.1, 1.3, 'M_Rammed'); B.mesh(m, '驿站木构')
    B.inst('well', (0, 1.5, .06), 20); B.inst('trough', (2.6, 1.6, .06), 90); B.inst('trough', (-2.6, 1.2, .06), 90)
    place = [('camel_sit', 7), ('camel_stand', 5), ('bales', 9), ('saddlebags', 7), ('cart', 2), ('horse_stand', 3), ('sacks', 5), ('haybale', 4), ('chest', 3), ('brazier', 2), ('barrel', 4), ('rack_carpet', 2), ('tree_elm', 1)]; B.scatter(place, -cw/2+1, -cd/2+1, cw/2-2.4, cd/2-3, .06, [(-2.8, -cd/2-3, 2.8, 4)])
    [B.inst('banner_%d' % (i % 3), (x, y0-2.2, 0), 0) for i, x in enumerate((-5.4, 5.4))]; [B.inst('awn_cloth', (k*u, y0, 2.6), 0, (1.05, 1, 1), color=c) for k, u, c in ((-1, 7.6, 0), (-1, 14.4, 3), (1, 7.6, 1), (1, 14.4, 5))]
def arcade(B, sp):
    """丝绸拱廊: 临广场一排厚拱, 内有可步行的荫廊与连排店铺, 上层货栈"""
    r = B.r; W, D = sp['w'], sp['d']; n = round(W/4.4); b = W/n; H = 5.0; s = Shell(batter=.004, seed=B.seed, bevel=.08); s.R = 20; wl = D-3.6; f = [op((i+.5)*b, 3.2, -1.2, 5.3, None, True, .95, rise=1.6, point=.3) for i in range(n)]
    s.prism(rect(-W/2, -D/2, W/2, D/2), -1.2, H, [dict(open=f), dict(open=[op(1.95+.35, 2.6, -1.2, 5.1, None, True, .7, rise=1.3, point=.3)]), {}, dict(open=[op(D-1.95-.35, 2.6, -1.2, 5.1, None, True, .7, rise=1.3, point=.3)])], ph=.55, t=.4)
    s.panel((W/2-.7, -D/2+.95), (-W/2+.7, -D/2+.95), 0, H-.3, [dict(o, u=W-.7-o['u'], z=0, h=o['h']-1.2, depth=0) for o in f], 'M_Adobe', H+99, reveal=False)
    s.panel((-W/2+.7, -D/2+3.9), (W/2-.7, -D/2+3.9), 0, H-.3, [op((i+.5)*b-.7, 2.5, 0, 2.25, 'shop', depth=1.5) for i in range(n)], 'M_Adobe', H+99)
    s.f([(-W/2+.6, -D/2+.9, H-.3), (-W/2+.6, -D/2+3.95, H-.3), (W/2-.6, -D/2+3.95, H-.3), (W/2-.6, -D/2+.9, H-.3)], 'M_Reed', H+99)
    s.prism(rect(-W/2+3, -D/2+4.2, W/2-3, D/2-.2), H-.1, H+3.2, [dict(open=[op((i+.5)*b, 2.1, H+.1, 2.5, 'win_lat' if i % 3 else 'door_b', True, .9, rise=.95, point=.3, back=True) for i in range(1, n-2)]), {}, {}, {}], ph=.5, t=.32); B.shell(s, '拱廊'); m = Mesher(B.seed)
    [m.cyl((x, -D/2+.8, H-.42), (x, -D/2+4, H-.42), .085, .085, 8, 'M_Log') for x in np.arange(-W/2+1, W/2-.5, .8)]; m.poly([(-W/2+.3, -D/2-.4, .05), (W/2-.3, -D/2-.4, .05), (W/2-.3, -D/2+4, .05), (-W/2+.3, -D/2+4, .05)], 'M_Flagstone'); [m.cyl((x, -D/2+.3, H-.15), (x, -D/2-.55, H-.17), .07, .065, 8, 'M_Log') for x in np.arange(-W/2+.6, W/2-.3, 1.1)]
    for i in range(n):
        x = -W/2+(i+.5)*b
        if i % 2 == 0: B.inst(f'kilim_{i % 6}', (x+b/2-.02, -D/2-.03, H-1.0), 0, .9)
        if r.random() < .7: B.inst('lantern_hang', (x, -D/2+2.4, H-.5), r.uniform(0, 90))
        B.inst(r.choice(['sacks', 'bales', 'jugs', 'basket', 'rack_carpet', 'stool']), (x+r.uniform(-.7, .7), -D/2+1.5, .05), r.uniform(-10, 10), color=r.randrange(8)) if i % 3 == 1 else None
    B.mesh(m, '拱廊木构')
def drumtower(B, sp):
    r = B.r; W = sp['w']; H = 16.5; s = Shell(batter=.095, amp=.05, seed=B.seed, bevel=.11, cell=1.1); s.R = 7.; R = rect(-W/2, -W/2, W/2, W/2); wn = lambda k: [op(W/2, .55, z+k, 1.0, 'win_small') for z in (4.4, 8.2, 12.)]; s.prism(R, -1.5, H, [dict(open=[op(W/2, 1.2, .5, 2.3, 'door_b', depth=.5)]+wn(1.5)[1:]), dict(open=wn(0)), dict(open=wn(1)), dict(open=wn(.4))], ph=.5, t=.5, plinth=1.8); B.shell(s, '鼓楼'); k = 1-.095*H/7; w = W*k; m = Mesher(B.seed)
    for x in lin(-w/2-.1, w/2+.1, 6): m.beam((x, -w/2-1.4, H-.55), (x, w/2+1.4, H-.55), .2, .24, 'M_Wood_Beam'); m.beam((-w/2-1.4, x, H-.32), (w/2+1.4, x, H-.32), .2, .22, 'M_Wood_Beam')
    for x in lin(-w/2, w/2, 4): [m.beam((x, q*(w/2+.1), H-1.8), (x, q*(w/2+1.2), H-.6), .13, .13, 'M_Wood_Beam') for q in (-1, 1)]; [m.beam((q*(w/2+.1), x, H-1.8), (q*(w/2+1.2), x, H-.6), .13, .13, 'M_Wood_Beam') for q in (-1, 1)]
    g = w/2+1.45; [m.beam((-g, -g+2*g*(i+.5)/28, H-.17), (g, -g+2*g*(i+.5)/28, H-.17), 2*g/28-.01, .06, 'M_Wood_Plank') for i in range(28)]
    for q in (-1, 1):
        for z in (H+.35, H+.95): m.beam((-g, q*(g-.08), z), (g, q*(g-.08), z), .08, .1, 'M_Wood_Dark'); m.beam((q*(g-.08), -g, z), (q*(g-.08), g, z), .08, .1, 'M_Wood_Dark')
        [m.beam((x, q*(g-.08), H-.1), (x, q*(g-.08), H+.95), .06, .06, 'M_Wood_Plank', up=(0, 1, 0)) for x in np.arange(-g+.1, g, .3)]; [m.beam((q*(g-.08), x, H-.1), (q*(g-.08), x, H+.95), .06, .06, 'M_Wood_Plank', up=(1, 0, 0)) for x in np.arange(-g+.1, g, .3)]
    timber_top(m, 2*g-.9, 2*g-.9, H, r, 3.1); B.mesh(m, '鼓楼木构'); B.inst('drum', (0, 0, H-.1), 25, 1.7); [B.inst('tug', (x*(g-.5), y*(g-.5), H-.1), 0, 1.35) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; [B.inst('banner_flat_%d' % i, p, a, 1.7) for i, (p, a) in enumerate((((0, -w/2-1.1, H-1.6), 0), ((w/2+1.1, 0, H-1.6), 90), ((-w/2-1.1, 0, H-1.6), -90)))]
    mm = Mesher(2); stairs(mm, 0, -W/2-1.6, 0, -W/2, 0, .5, 1.6); B.mesh(mm, '鼓楼踏步')
# ============================================================ 作坊与马厩
def shed(m, r, W, D, h0, h1, bays, roof='M_RoofMud', x0=0, y0=0, back=False):
    """敞棚: 前檐柱列, 前低后高, 椽+苇箔+泥顶"""
    for i in range(bays+1): x = x0-W/2+.15+(W-.3)*i/bays; m.cyl((x, y0-D/2+.15, -.3), (x, y0-D/2+.15, h0), .10, .085, 8, 'M_Log', seg=2, wob=.02); m.beam((x-.45, y0-D/2+.15, h0-.02), (x+.45, y0-D/2+.15, h0-.02), .13, .12, 'M_Wood_Beam')
    m.beam((x0-W/2-.2, y0-D/2+.15, h0+.12), (x0+W/2+.2, y0-D/2+.15, h0+.12), .16, .18, 'M_Wood_Beam'); n = int(W/.72); th = math.atan2(h1-h0, D)
    if back: [m.cyl((x0-W/2+.15+(W-.3)*i/bays, y0+D/2-.1, -.3), (x0-W/2+.15+(W-.3)*i/bays, y0+D/2-.1, h1), .10, .09, 8, 'M_Log') for i in range(bays+1)]; m.beam((x0-W/2-.2, y0+D/2-.1, h1+.1), (x0+W/2+.2, y0+D/2-.1, h1+.1), .16, .18, 'M_Wood_Beam')
    for i in range(n+1): x = x0-W/2+W*i/n; m.cyl((x, y0-D/2-.45, h0+.24), (x, y0+D/2+.1, h1+.24), .065, .06, 7, 'M_Log')
    for z, t, mt, e in ((.33, .06, 'M_Reed', .1), (.44, .18, roof, .15)): m.beam((x0, y0-D/2-.5, h0+z), (x0, y0+D/2+.12, h1+z), W+2*e, t, mt, up=(0, 0, 1), cham=.2)
def stable(B, sp):
    r = B.r; W, D = sp['w'], sp['d']; s = Shell(batter=.01, seed=B.seed); h = 4.1; nb = round(W/3.4); t = .5
    s.prism(rect(-W/2, D/2-t, W/2, D/2), -1.2, h, [dict(), {}, dict(open=[op(u, .5, 2.4, .5, 'win_small') for u in np.arange(2, W-1, 3.4)]), {}], ph=0); s.prism(rect(-W/2, -D/2+1, -W/2+t, D/2-t+.02), -1.2, h-.5, None, ph=0); s.prism(rect(W/2-t, -D/2+1, W/2, D/2-t+.02), -1.2, h-.5, None, ph=0); B.shell(s, '马厩墙'); m = Mesher(B.seed); shed(m, r, W, D, 3.0, h, nb); b = (W-1.2)/nb
    m.beam((-W/2+.5, D/2-1.2, .75), (W/2-.5, D/2-1.2, .75), .6, .4, 'M_Wood_Plank'); m.beam((-W/2+.6, D/2-1.2, .92), (W/2-.6, D/2-1.2, .92), .45, .12, 'M_Straw'); [m.beam((x, D/2-1.2, -.1), (x, D/2-1.2, .6), .12, .4, 'M_Wood_Beam', up=(0, 1, 0)) for x in np.arange(-W/2+.8, W/2, 1.9)]
    for i in range(nb):
        x = -W/2+.6+(i+.5)*b
        if i: xx = x-b/2; [m.cyl((xx, y, -.2), (xx, y, 1.5), .07, .06, 7, 'M_Log') for y in (-D/2+1.4, 0, D/2-1.7)]; [m.cyl((xx, -D/2+1.3, z), (xx, D/2-1.7, z), .05, .045, 7, 'M_Log') for z in (.55, 1., 1.42)]
        if r.random() < .85: B.inst(r.choice(['horse_stand', 'horse_look', 'horse_stand', 'horse_walk']), (x+r.uniform(-.2, .2), .25, .02), 90+r.uniform(-7, 7), color=r.randrange(8))
        m.blob((x, r.uniform(-1.5, 1), .0), (b*.4, 1.6, .07), 'M_Straw', 12, 5, .18)
    B.mesh(m, '马厩木构'); [B.inst(nm, (x, -D/2-1.1, 0), r.uniform(-8, 8), color=r.randrange(8)) for nm, x in (('trough', -W*.3), ('rack_saddle', W*.05), ('haybale', W*.22), ('trough', W*.38))]; B.inst('hay', (-W/2+2.6, -1.2, h+.05), 0, .7); B.inst('hay', (W/2-5, -.6, h), 0, .8)
def smithy(B, sp):
    r = B.r; W, D = sp['w'], sp['d']; s = Shell(batter=.012, seed=B.seed); hx = -W/2+W*.36; s.prism(rect(-W/2, -D/2, hx, D/2), -1.2, 3.9, [dict(open=[op((hx+W/2)/2, 1.05, 0, 2.1, 'door_b')]), dict(open=[op(D*.7, .75, .95, .9, 'win_shut')]), {}, dict(open=[op(D/2, .5, 1.7, .5, 'win_small')])], ph=.45, t=.3); s.prism(rect(hx-.02, D/2-.5, W/2, D/2), -1.2, 3.8, None, ph=0); s.prism(rect(W/2-.5, -D/2+3, W/2, D/2-.48), -1.2, 3.4, None, ph=0); B.shell(s, sp['name']); m = Mesher(B.seed); w = W/2-hx; cx = (W/2+hx)/2; shed(m, r, w, D, 2.9, 3.75, 3, x0=cx); B.mesh(m, sp['name']+'_木')
    B.inst('forge', (cx+1.2, D/2-1.7, 0), 0, tint=True); B.inst('anvil', (cx-.6, .2, 0), 20); B.inst('anvil', (cx+2.4, -.8, 0), -40); B.inst('grind', (cx+w/2-1.3, -D/2+1.2, 0), 0); B.inst('bucket', (cx-.1, .9, 0), 0); B.inst('vat', (cx-2.4, D/2-1.6, 0), 0, .62); B.inst('table', (cx-2.4, -D/2+1.3, 0), 90); B.inst('rack_spear', (hx+.9, .6, 0), -90, .9); B.inst('firewood', (W/2+.6, 0, 0), 90); B.inst('shield_wall', (-W/2+1.4, -D/2-.05, .4), 0); [B.inst(n, (x, -D/2-1.1, 0), r.uniform(-15, 15)) for n, x in (('barrel', cx-1), ('wheel', cx+w/2-.2), ('crate', cx+1.6), ('goods_metal_g', cx))]
    B.inst('horse_stand', (cx-.4, -D/2-3.0, 0), 5, color=2)
def kilns(B, sp):
    r = B.r; W, D = sp['w'], sp['d']; B.inst('kiln', (-W/2+3, 1.6, 0), 0); B.inst('kiln', (1.4, 2.0, 0), 12, .85); m = Mesher(B.seed); shed(m, r, 4.6, D-2, 2.5, 3.1, 2, x0=W/2-2.3, y0=0, back=True)
    for z in (.5, 1.1, 1.7): m.box((W/2-2.3, D/2-1.9, z), (4., .7, .05), 'M_Wood_Plank'); [_pot(m, (x, D/2-1.9+r.uniform(-.12, .12), z+.03), r.uniform(.22, .45), r.choice(['M_Terracotta', 'M_Terracotta', 'M_Clay_Raw', 'M_Glaze_Blue']), r) for x in np.arange(W/2-4.1, W/2-.4, .33)]
    B.mesh(m, '陶窑棚'); [B.inst(n, (x, y, 0), r.uniform(0, 360)) for n, x, y in (('firewood', -W/2+1, -D/2+1.4), ('firewood', -2.5, -D/2+.9), ('pots', 1, -D/2+1.2), ('pots', 2.6, -D/2+.8), ('pot_big', W/2-3.4, -1), ('mortar', W/2-1.6, -.6), ('pots', W/2-2, -D/2+.4), ('rubble', -W/2+.9, D/2-.7), ('bucket', 0, -1.4), ('cart', -1, -D/2-.8))]
def tannery(B, sp):
    r = B.r; W, D = sp['w'], sp['d']; s = Shell(batter=.01, seed=B.seed); s.prism(rect(-W/2, D/2-4.2, W/2, D/2), -1.2, 3.6, [dict(open=[op(2.2, 1., 0, 2.05, 'door_a'), op(W/2, 2.5, 0, 2.25, 'shop', depth=1.5), op(W-2.4, 1.7, 0, 2.4, 'door_dbl')]), {}, {}, {}], ph=.42, t=.3)
    for a, b in ((rect(-W/2, -D/2, -W/2+.4, D/2-4.2), 1.7), (rect(W/2-.4, -D/2, W/2, D/2-4.2), 1.7), (rect(-W/2+.4, -D/2, -2, -D/2+.4), 1.7), (rect(2, -D/2, W/2-.4, -D/2+.4), 1.7)): s.prism(a, -1.2, b, None, ph=0, roof=s.mat)
    B.shell(s, '制革坊'); [B.inst('vat', (-W/2+2+i*2.05, -D/2+2+j*2.1, 0), r.uniform(0, 360)) for i in range(4) for j in range(2)]; [B.inst('rack_hide', (x, y, 0), a) for x, y, a in ((3.2, -1.2, 80), (5.2, -3.6, 20), (6.6, -.6, 95), (4.2, -4.8, -10))]; [B.inst('goods_fur_g', (W/2-3, 0.2, 0), 0), B.inst('barrel', (-W/2+1, 1.3, 0), 0), B.inst('firewood', (0, 1.6, 0), 0), B.inst('rack_hide', (-4, D/2-2, 3.62), 10), B.inst('rack_hide', (3, D/2-2, 3.62), -8)]
def granary(B, sp):
    r = B.r; m = Mesher(B.seed); R0 = 3.7; P = [(R0+.35, -1.2), (R0+.32, .7), (R0+.05, .75), (R0, 2.4), (R0-.12, 3.6)]+[(R0*math.cos(a)*.965, 3.6+R0*.86*math.sin(a)) for a in lin(.12, 1.36, 8)]+[(.55, 7.0), (.5, 7.45), (.22, 7.55)]; m.lathe(P[:3], 30, 'M_Stone_Base', smooth=False, caps=False); m.lathe(P[2:], 34, 'M_Adobe', rj=.006); m.beam((0, -R0-.25, -.3), (0, -R0-.25, 2.6), 1.9, .9, 'M_Adobe', up=(0, 1, 0), cham=.1); B.mesh(m, sp['name'], tint=True); B.inst('door_a', (0, -R0-.71, .3), 0); m2 = Mesher(2)
    for z in (2.2, 4.4): [m2.cyl(((R0-.5-(z-2.2)*.16)*math.cos(a), (R0-.5-(z-2.2)*.16)*math.sin(a), z), ((R0+.5-(z-2.2)*.16)*math.cos(a), (R0+.5-(z-2.2)*.16)*math.sin(a), z), .07, .06, 7, 'M_Log') for a in lin(0, tau, 12, endpoint=False)]
    B.mesh(m2, '粮仓木'); B.inst('ladder', (R0+.35, 0, 0), 90, 1.1); [B.inst(n, (x, -R0-1.3, 0), r.uniform(-20, 20)) for n, x in (('sacks', -1.7), ('sacks', 1.9), ('basket', 3), ('cart', -4.2))]
def mansion(B, sp):
    """诺颜府邸: 高门楼 + 柱廊正房 + 厢房 + 院中毡帐"""
    r = B.r; W, D = sp['w'], sp['d']; s = Shell(batter=.012, seed=B.seed, mat='M_Adobe_Fine'); s.R = 12; d1, d2, ws = 4.6, 6.2, 4.4; h = 4.3; gp = 4.4; x0, x1, y0, y1 = -W/2, W/2, -D/2, D/2; g0 = -gp/2+W*.12*(1 if r.random() < .5 else -1); g1 = g0+gp; cl = D-d1-d2
    s.prism(rect(x0, y0, g0, y0+d1), -1.2, h, [dict(open=[op(u, .5, 1.8, .5, 'win_small') for u in np.arange(2, g0-x0-1, 3.)]), dict(wall=False, par=False), dict(open=[op(u, 1., .95, 1.2, 'win_lat') for u in np.arange(ws+1.2, g0-x0-1, 2.4)]), {}], ph=.5, t=.32)
    s.prism(rect(g1, y0, x1, y0+d1), -1.2, h+2.9, [dict(open=[op(u, .9, h+.7, 1.5, 'win_arch', True) for u in np.arange(1.6, x1-g1-1, 2.2)]+[op((x1-g1)/2, .5, 1.8, .5, 'win_small')]), {}, dict(open=[op(u, 1., h+.6, 1.2, 'win_lat') for u in np.arange(1.6, x1-g1-1, 2.2)]), {}], ph=.5, t=.32)
    s.prism(rect(g0, y0-.7, g1, y0+d1+.1), -1.2, 7.0, [dict(open=[op(gp/2, 2.7, -1.2, 5.2, None, True, d1+.8, rise=1.3, point=.3)]), {}, dict(open=[op(gp/2, 2.7, -1.2, 5.2, None, True, 0, rise=1.3, point=.3)]), {}], ph=.6, t=.42)
    for k in (-1, 1): a, b = (x0, x0+ws) if k < 0 else (x1-ws, x1); o = dict(open=[op(u, 1.05, 0, 2.1, 'door_b') if i % 2 else op(u, 1., .95, 1.2, 'win_lat') for i, u in enumerate(np.arange(1.5, cl-1, 2.2))]); s.prism(rect(a, y0+d1, b, y1-d2), -1.2, h-.5, [dict(wall=False, par=False), o if k < 0 else {}, dict(wall=False, par=False), {} if k < 0 else o], ph=.45, t=.3)
    s.prism(rect(x0, y1-d2+2.6, x1, y1), -1.2, h+2.2, [dict(open=[op(W/2, 1.7, .5, 2.6, 'door_dbl', depth=.35)]+[op(W/2+k*u, 1., 1.3, 1.5, 'win_arch', True, depth=.3) for k in (-1, 1) for u in (2.6, 4.8)]+[op(W/2+k*(W/2-2.2), 1., 1.3, 1.2, 'win_lat') for k in (-1, 1)]), {}, {}, {}], ph=.55, t=.35)
    for k in (-1, 1): a, b = (x0, x0+ws) if k < 0 else (x1-ws, x1); s.prism(rect(a, y1-d2, b, y1-d2+2.62), -1.2, h+2.2, [dict(open=[op(ws/2, 1., 1.2, 1.2, 'win_lat'), op(ws/2, .9, h+.2, 1.5, 'win_arch', True)]), {}, dict(wall=False, par=False), {}], ph=.55, t=.35)
    B.shell(s, '府邸'); merlons(B, rect(g0, y0-.7, g1, y0+d1), 7.5, 1.4, .72); m = Mesher(B.seed); wi = W-2*ws; zc = h+1.6; m.box((0, y1-d2+1.1, .22), (wi+.02, 3.4, .5), 'M_Stone_Dressed')
    for x in lin(-wi/2+.4, wi/2-.4, 5): _column(m, (x, y1-d2-.2, .46), zc-.6, .16, r)
    m.beam((-wi/2, y1-d2-.2, zc), (wi/2, y1-d2-.2, zc), .24, .3, 'M_WoodCarved'); [m.cyl((x, y1-d2-1., zc+.24), (x, y1-d2+2.8, zc+.3), .075, .07, 8, 'M_Log') for x in np.arange(-wi/2+.2, wi/2, .62)]; m.box((0, y1-d2+.9, zc+.38), (wi, 3.9, .06), 'M_Reed'); m.box((0, y1-d2+.9, zc+.50), (wi, 4., .18), 'M_RoofMud', cham=.3); m.poly([(x0+ws, y0+d1, .05), (x1-ws, y0+d1, .05), (x1-ws, y1-d2, .05), (x0+ws, y1-d2, .05)], 'M_Flagstone'); gx = (g0+g1)/2; m.poly([(gx-1.3, y0-1.5, .06), (gx+1.3, y0-1.5, .06), (gx+1.3, y0+d1+.5, .06), (gx-1.3, y0+d1+.5, .06)], 'M_Flagstone')
    for k in (-1, 1): q = Mesher(k+5); planks(q, 0, 1.3, .1, 2.8, 0, .08, 'M_WoodPaint', r, w=.3); [q.beam((0.05, -.07, z), (1.25, -.07, z), .04, .1, 'M_Bronze') for z in (.5, 1.5, 2.5)]; m.merge(q, m.at((gx+k*1.3, y0+.3, 0), 90+k*10))
    B.mesh(m, '府邸木构', color=(.10, .22, .24, 1)); B.inst('kilim_%d' % r.randrange(6), (x1-3, y0-.05, h+2.6), 0, 1.1); [B.inst(f'carpet_flat_{i}', (x, y1-d2+1.1, .49), 90, 1.2) for i, x in enumerate((-4, 0, 4))]; B.inst('ger_white', (x0+ws+4.0, y0+d1+3.9, .05), 0, .9, color=1); B.inst('tree_mulberry', (x1-ws-2.2, y0+d1+2.2, 0), 40, 1.0); [B.inst(n, (x, y, .05), a, color=r.randrange(8)) for n, x, y, a in (('horse_armor', x1-ws-1.6, y1-d2-2.4, 180), ('trough', x1-ws-.8, y0+d1+4.6, 90), ('jugs', -wi/2+.7, y1-d2-1.2, 0), ('pot_big', wi/2-.8, y1-d2-1., 0), ('bench', x0+ws+.5, y1-d2-1.6, 90), ('rack_bow', 1.2, y0+d1+.6, 180), ('brazier', 2.2, y1-d2-1., 0), ('brazier', -2.2, y1-d2-1., 0))]; [B.inst('banner_%d' % i, (gx+k*2.6, y0-1.4, 0), 0) for i, k in enumerate((-1, 1))]
def bridge(B, sp):
    r = B.r; L = sp['len']; w = 5.2; m = Mesher(B.seed); n = 4; zt = lambda x: .35+1.1*math.cos(math.pi*x/L)*.9
    for i in range(1, n): x = -L/2+L*i/n; m.loft([[(x-1.2, -w/2-1.3, z), (x+1.2, -w/2-1.3, z), (x+1.5, 0, z), (x+1.2, w/2+1.3, z), (x-1.2, w/2+1.3, z), (x-1.5, 0, z)] for z in (-9, zt(x)-.6)], 'M_Stone_Base', smooth=False)
    for k in (-1, 1): x = k*L/2; m.box((x, 0, -3), (4.5, w+1.4, 6.4), 'M_Stone_Base', cham=.05)
    for i in range(12):
        a, b = -L/2-1+(L+2)*i/12, -L/2-1+(L+2)*(i+1)/12; [m.beam((a, y, zt(a)-.35), (b, y, zt(b)-.35), .28, .36, 'M_Wood_Beam') for y in (-w/2+.3, 0, w/2-.3)]; [m.beam((a, k*w/2, zt(a)+z), (b, k*w/2, zt(b)+z), .10, .12, 'M_Wood_Beam') for k in (-1, 1) for z in (.55, 1.05)]; [m.beam((a, k*w/2, zt(a)-.3), (a, k*w/2, zt(a)+1.15), .14, .14, 'M_Wood_Beam', up=(0, 1, 0)) for k in (-1, 1)]
    for i in range(int((L+2)/.32)): x = -L/2-1+.32*(i+.5); m.beam((x, -w/2-.1, zt(x)-.12), (x, w/2+.1, zt(x)-.12+r.uniform(-.015, .015)), .30, .1, 'M_Wood_Grey')
    B.mesh(m, '桥')
TABLE = dict(keep=keep, audience=audience, royal_ger=royal_ger, treasury=treasury, guardhouse=guardhouse, caravanserai=caravanserai, stable=stable, barracks=barracks, armory=armory, arcade=arcade, drumtower=drumtower, smithy=smithy, kilns=kilns, tannery=tannery, granary=granary, mansion=mansion)
