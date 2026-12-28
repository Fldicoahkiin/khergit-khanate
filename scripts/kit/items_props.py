"""陈设：毡帐、车、兵器、集市、生活用具、旗纛、石人与敖包。"""
import math, random
import numpy as np
from .mesher import Mesher, V, unit
from .items_arch import ITEMS, item, R, planks, _pot, _bucket, _column, _sub, _cloth_canopy, _kil, _carp, studs
tau = math.tau; lin = np.linspace
# ------------------------------------------------------------------ 毡帐
def ger(m, r, Rw, H, Rh, felt, band, door='M_WoodPaint', lux=0, seg=44, inside=None):
    ph = R(r, 0, 9); fold = lambda a, k=1: 1+.007*k*math.sin(a*seg/2+ph)+.006*math.sin(a*7+ph)
    h = 1.82 if lux < 2 else H-.2; lift = max(0., h+.20-(H-.13)) if lux < 2 else 0.                             # 门净高; 门头上方抬檐
    def shell(prof, mat, a0=0, a1=tau, n=seg, off=0, us=None, lift=0.): 
        L = np.r_[0, np.cumsum([math.dist(prof[i], prof[i+1]) for i in range(len(prof)-1)])]; T = L[-1]
        def f(u, v):
            a = a0+(a1-a0)*u; q = v*T; i = min(len(prof)-2, int(np.searchsorted(L, q, 'right')-1)); t = (q-L[i])/max(1e-6, L[i+1]-L[i]); rr = prof[i][0]*(1-t)+prof[i+1][0]*t+off; z = prof[i][1]*(1-t)+prof[i+1][1]*t; k = fold(a); z += lift*math.exp(-(((a+1.5*math.pi) % tau-math.pi)/(1.45*da))**2)*min(1., max(0., (rr-Rw*.86)/(Rw*.14))) if lift else 0.; return (rr*k*math.cos(a), rr*k*math.sin(a), z)
        m.sheet(f, n, max(3, int(T/.32)), mat, us or (Rw*(a1-a0), T))
    da = .62/Rw if lux < 2 else 1.1/Rw; d0 = -math.pi/2+da; d1 = -math.pi/2-da+tau; cr = .24*Rw if Rw > 2 else .48
    shell([(Rw+.03, -.12), (Rw+.05, .35), (Rw+.055, H*.6), (Rw+.02, H)], felt, d0, d1)                       # 围毡
    shell([(Rw+.10, -.12), (Rw+.085, .30)], 'M_FeltGrey', d0, d1, off=.0)                                   # 底部护毡
    roof = [(Rw+.17, H-.13), (Rw+.10, H+.04), (Rw*.74, H+Rh*.40), (Rw*.44, H+Rh*.74), (cr, H+Rh)]; shell(roof, felt, 0, tau, us=(Rw*tau*.8, Rw*1.15), lift=lift)
    for k in range(2):                                                                                       # 上层交叠顶毡
        a = -math.pi/2+math.pi*k+.25; shell([(Rw*.99, H+.075), (Rw*.74, H+Rh*.40+.02), (Rw*.44, H+Rh*.74+.02), (cr+.03, H+Rh+.015)], felt, a, a+2.7, n=22, off=.03)
    if band: shell([(Rw+.075, H-.44), (Rw+.075, H-.02)], band, d0, d1, us=(Rw*(d1-d0), .6)); 
    if lux: shell([(Rw+.20, H-.14), (Rw+.205, H-.42)], band, *((0, tau) if lux > 1 else (d0, d1)), us=(Rw*tau, .6))
    for z, rr in ((.55, Rw+.075), (H-.62, Rw+.085)): m.tube([(rr*math.cos(a)*fold(a), rr*math.sin(a)*fold(a), z+.012*math.sin(a*9)) for a in lin(d0, d1, 40)], .014, 'M_Rope', 4)
    for i in range(12 if lux < 2 else 20):                                                                       # 压顶斜绳
        a = tau*i/(12 if lux < 2 else 20)+.1; P = []; tw = .42*(1 if i % 2 else -1); e_ = (a+tw+1.5*math.pi) % tau-math.pi; tw += (math.copysign(da*1.35, e_ or 1)-e_) if abs(e_) < da*1.35 else 0.
        for t in lin(0, 1, 9):
            rr = np.interp(t, [0, .28, .62, 1], [cr+.05, Rw*.46, Rw*.78, Rw+.19]); z = np.interp(rr, [cr, Rw*.44, Rw*.74, Rw+.10, Rw+.19], [H+Rh+.05, H+Rh*.74+.055, H+Rh*.40+.055, H+.075, H-.1]); b = a+tw*t; P.append((rr*math.cos(b), rr*math.sin(b), z))
        b = a+tw; P += [((Rw+.10)*math.cos(b), (Rw+.10)*math.sin(b), H-.55), ((Rw+.13)*math.cos(b), (Rw+.13)*math.sin(b), .45)]; m.tube(P, .011, 'M_Rope', 4)
    z = H+Rh; m.tube([(cr*math.cos(a), cr*math.sin(a), z+.04) for a in lin(0, tau, 25)], .055, 'M_WoodPaint', 6)       # 陶脑(天窗)
    for a in lin(0, math.pi, 4, endpoint=False): m.tube([(cr*math.cos(a)*t, cr*math.sin(a)*t, z+.05+.13*Rw*.2*(1-t*t)) for t in lin(-1, 1, 7)], .026, 'M_WoodPaint', 5)
    s = cr*1.5; m.sheet(lambda u, v: ((u-.5)*2*s+.08, .02+v*s*1.45, z+.12-.62*v*v-.10*abs(u-.5)*2*v+.03*math.sin(u*8)), 8, 7, felt, (s*2, s*1.4), thick=.02)  # 天窗盖毡(掀开一半)
    y = -Rw+.02; w = .98 if lux < 2 else 1.7                       # 门
    for k in (-1, 1): m.beam((k*w/2, y-.05, -.1), (k*w/2, y-.05, h), .10, .22, door, up=(0, 1, 0))
    m.beam((-w/2-.1, y-.05, h+.03), (w/2+.1, y-.05, h+.03), .24, .12, door); m.beam((-w/2, y-.05, .05), (w/2, y-.05, .05), .24, .1, door)
    if lux < 2:
        for k in (-1, 1):                                                                                     # 双扇彩绘门, 向外敞开
            q = Mesher(5+k); L = w/2-.055; q.box((L/2, 0, h/2+.03), (L, .035, h-.14), door); [(q.box((L/2, s_*.022, h*.68), (L-.12, .016, h*.40), 'M_WoodCarved'), q.box((L/2, s_*.022, h*.25), (L-.12, .016, h*.28), 'M_WoodCarved')) for s_ in (-1, 1)]; m.merge(q, m.at((k*(w/2-.05), y-.17, 0), 180+112 if k > 0 else -112))
        m.beam((-w/2-.02, y-.16, h+.10), (w/2+.02, y-.16, h+.10), .17, .17, 'M_Shyrdak', cham=.35)
    else:
        for k in (-1, 1): m.sheet(lambda u, v: (k*(w/2-.02-.27*u*(1-.35*math.sin(v*math.pi))), y-.03-.05*math.sin(u*14), h*(1-v)), 10, 10, 'M_Shyrdak', (1, 2), thick=.012)
        pass
    if inside: from .items_interior import ger_inside; ger_inside(m, Rw, H, Rh, cr, da, *inside)
@item('ger_white', 'Nomad', 2)
def _(m, r, v): ger(m, r, 2.85, 1.86, 1.25, 'M_Felt', 'M_Band_Felt' if v else 'M_Band_Red', inside=('white', v))
@item('ger_felt', 'Nomad', 2)
def _(m, r, v): ger(m, r, 2.45, 1.76, 1.12, 'M_FeltGrey' if v else 'M_Felt', None, 'M_Wood_Plank', inside=('felt', v)); m.sheet(lambda u, t: ((2.62-1.0*t)*math.cos(.3+u*1.1), (2.62-1.0*t)*math.sin(.3+u*1.1), 1.88+.60*t), 9, 5, 'M_Hide', (2, 1.2))
@item('ger_small', 'Nomad', 2)
def _(m, r, v): ger(m, r, 1.9, 1.66, .95, 'M_FeltGrey' if v else 'M_Felt', 'M_Band_Felt' if v else None, 'M_Wood_Plank', seg=32, inside=('small', v))
@item('ger_royal', 'Nomad', 1)
def _(m, r, v): ger(m, r, 6.4, 3.0, 2.9, 'M_Felt', 'M_Band_Royal', lux=2, seg=84, inside=('royal', v)); m.lathe([(.09, 5.95), (.13, 6.2), (.3, 6.4), (.1, 6.62), (.05, 7.1), (.005, 7.5)], 12, 'M_Gilt')
def wheel(m, c, rad, r, n=12, rot=0, tilt=0.):
    q = Mesher(3); q.loft([[((rad+a)*math.cos(t), y, (rad+a)*math.sin(t)) for a, y in ((-.055, -.035), (-.055, .035), (.02, .04), (.02, -.04))] for t in lin(0, tau, 29)], 'M_Wood_Beam', caps=False, smooth=False)
    q.cyl((0, -.14, 0), (0, .14, 0), .10, .10, 10, 'M_Wood_Beam'); [q.beam((.08*math.cos(t), 0, .08*math.sin(t)), ((rad-.05)*math.cos(t), 0, (rad-.05)*math.sin(t)), .045, .05, 'M_Wood_Beam', up=(0, 1, 0)) for t in lin(0, tau, n, endpoint=False)]; m.merge(q, m.at(c, rot, 1, tilt))
def cart(m, r, L=2.5, rad=.82, side=True):
    zb = rad+.06
    for k in (-1, 1): m.beam((-1.15, k*.46, zb), (2.65, k*.40, zb-.12), .085, .11, 'M_Wood_Beam'); wheel(m, (0, k*.83, rad), rad, r)
    m.cyl((0, -.92, rad), (0, .92, rad), .06, .06, 8, 'M_Wood_Beam'); [m.beam((-1.1+L*.9*(i+.5)/12, -.58, zb+.08), (-1.1+L*.9*(i+.5)/12, .58, zb+.08), L*.9/12-.01, .035, 'M_Wood_Plank') for i in range(12)]
    if side:
        for k in (-1, 1): [m.beam((x, k*.57, zb+.08), (x, k*.66, zb+.62), .05, .05, 'M_Wood_Beam') for x in (-1.05, -.35, .35, 1.05)]; [m.beam((-1.1, k*(.60+.05*j), zb+.25+.22*j), (1.1, k*(.60+.05*j), zb+.25+.22*j), .03, .13, 'M_Wood_Plank') for j in range(2)]
    m.beam((2.6, -.45, zb-.12), (2.6, .45, zb-.12), .07, .07, 'M_Wood_Beam'); m.cyl((1.9, .1, zb-.1), (1.95, .12, 0), .04, .035, 6, 'M_Log'); return zb
@item('cart', 'Transport', 3)
def _(m, r, v):
    z = cart(m, r)
    if v == 1: [m.blob((R(r, -.8, .8), R(r, -.3, .3), z+.32), (.34, .28, .24), 'M_Sack', 10, 7, flat=.7) for _ in range(5)]
    if v == 2: [m.lathe([(.24, 0), (.30, .3), (.24, .62)], 14, 'M_Wood_Plank', (x, y, z+.1)) for x in (-.7, -.05, .6) for y in (-.28, .28)]
@item('cart_hay', 'Transport', 1)
def _(m, r, v): z = cart(m, r); f0 = len(m.f); m.blob((-.05, 0, z+.62), (1.25, .78, .70), 'M_Straw', 16, 9, .10, flat=.6); m.fuzz(f0, 5200, .30); m.tube([(-.1, -.9, z+.2), (-.1, -.55, z+1.32), (-.1, .55, z+1.32), (-.1, .9, z+.2)], .015, 'M_Rope', 4)
@item('ger_cart', 'Nomad', 1)
def _(m, r, v):     # 鲁布鲁克所记"车载斡耳朵"
    for y in (-1.5, 1.5): m.beam((-3.6, y, 1.12), (3.6, y, 1.12), .2, .22, 'M_Wood_Beam')
    for x in (-2.4, 0, 2.4): m.cyl((x, -2.35, .95), (x, 2.35, .95), .1, .1, 8, 'M_Wood_Beam'); [wheel(m, (x, k*2.15, .95), .95, r, 14) for k in (-1, 1)]
    for i in range(26): m.beam((-3.6+7.2*(i+.5)/26, -2.6, 1.27), (-3.6+7.2*(i+.5)/26, 2.6, 1.27), .26, .06, 'M_Wood_Plank')
    q = Mesher(9); ger(q, r, 2.45, 1.76, 1.15, 'M_Felt', 'M_Band_Royal', lux=1, inside=('cart', v)); m.merge(q, m.at((0, 0, 1.32), -90)); [m.beam((3.5, y, 1.1), (6.2, y*.5, .5), .12, .12, 'M_Wood_Beam') for y in (-1.1, 1.1)]
    for i in range(3): m.box((-3.85-.3*i, 0, 1.0-.3*i), (.3, 1.2, .06), 'M_Wood_Plank', axis=1)
@item('tent', 'Nomad', 2)
def _(m, r, v):     # 商队布帐 maikhan
    w, L, h = 1.9, 2.2, 2.1
    for k in (-1, 1):
        m.sheet(lambda u, t: (-L+2*L*u, k*(w*(1-t)**1.12), h*t-.05*math.sin(math.pi*u)*math.sin(math.pi*t)*4*.4), 12, 10, 'M_Cloth', (4.4, 2.8), thick=.008)
        for i in range(4): x = -L+2*L*i/3; m.tube([(x, k*w*.96, .06), (x*1.05, k*(w+.6), .0)], .009, 'M_Rope', 4)
    m.cyl((-L, 0, 0), (-L, 0, h+.12), .045, .04, 7, 'M_Log'); m.cyl((L, 0, 0), (L, 0, h+.12), .045, .04, 7, 'M_Log'); m.cyl((-L-.1, 0, h+.0), (L+.1, 0, h+.0), .04, .04, 7, 'M_Log')
    m.poly([(L-.02, -w*.97, 0), (L-.02, w*.97, 0), (L-.02, 0, h-.02)], 'M_Canvas'); m.merge(_carp(r.randrange(6)), m.at((-.5, 0, 0), 90)); m.blob((-.9, .7, .25), (.4, .3, .25), 'M_Sack', flat=.7)
# ------------------------------------------------------------------ 旗纛
def tail(m, c, L, mat, r, n=34, spread=.16):
    for i in range(n):
        a = R(r, 0, tau); q = R(r, .3, 1)*spread; l = L*R(r, .75, 1.05); m.tube([(c[0]+.03*math.cos(a), c[1]+.03*math.sin(a), c[2]), (c[0]+q*math.cos(a), c[1]+q*math.sin(a), c[2]-l*.3), (c[0]+q*1.15*math.cos(a)+.05, c[1]+q*1.1*math.sin(a), c[2]-l*.7), (c[0]+q*.8*math.cos(a)+.10, c[1]+q*.8*math.sin(a), c[2]-l)], .013, mat, 3, taper=lambda t: 1.3-t)
def tug(m, r, h, mat, x=0, y=0, s=1.):
    m.cyl((x, y, 0), (x, y, h), .05*s, .035*s, 8, 'M_WoodPaint'); m.lathe([(.05*s, h-.12), (.22*s, h-.05), (.24*s, h), (.05*s, h+.06)], 14, 'M_Gilt', (x, y, 0)); tail(m, (x, y, h-.02), .95*s, mat, r, int(38*s), .20*s)
    m.lathe([(.035*s, h+.05), (.06*s, h+.14), (.03*s, h+.2)], 8, 'M_Gilt', (x, y, 0)); [m.tube([(x, y, h+.18), (x+k*.13*s, y, h+.28*s), (x+k*.10*s, y, h+.55*s)], .018*s, 'M_Gilt', 5, taper=lambda t: 1.1-t) for k in (-1, 0, 1)]
@item('tug', 'Banners', 1)
def _(m, r, v): tug(m, r, 4.2, 'M_Hair_Black')
@item('tug9', 'Banners', 1)
def _(m, r, v):     # 九斿白纛
    m.lathe([(2.9, -.5), (2.9, .28), (2.25, .28), (2.25, .58), (1.6, .58), (1.6, .88), (.02, .88)], 24, 'M_Stone_Dressed', smooth=False, caps=False)
    q = Mesher(4); tug(q, r, 6.4, 'M_Hair_White' if False else 'M_Feather', s=1.6); m.merge(q, m.at((0, 0, .85)))
    for i in range(8): a = tau*i/8; q = Mesher(5+i); tug(q, r, 3.9, 'M_Feather', s=.95); m.merge(q, m.at((1.92*math.cos(a), 1.92*math.sin(a), .56)))
for _c in range(3):
    @item(f'banner_{_c}', 'Banners', 2)
    def _(m, r, v, c=_c):
        h = 4.6; m.cyl((0, 0, -.2), (0, 0, h), .042, .032, 8, 'M_Log'); m.cyl((-.52, 0, h-.25), (.52, 0, h-.25), .02, .02, 6, 'M_Log'); m.lathe([(.05, h-.05), (.075, h+.03), (.02, h+.1), (.035, h+.2), (.002, h+.42)], 8, 'M_Bronze'); p = R(r, 0, 6)
        f = lambda u, t: (-.48+.96*u, -.06-.16*t*math.sin(2.6*t+u*3+p)-.05*math.sin(u*9+t*4+p)*t, h-.27-1.95*t+.03*math.sin(u*math.pi)); m.sheet(f, 12, 16, f'M_Banner_{c}', (1, 1), uvoff=(0, 0)); m.uv[-192:] = [[(1-a if False else a, 1-b) for a, b in q] for q in m.uv[-192:]]; tail(m, (0, .02, h-.06), .5, 'M_Hair_Black', r, 14, .09)
    @item(f'banner_flat_{_c}', 'Banners', 1)
    def _(m, r, v, c=_c): m.cyl((-.62, -.06, .04), (.62, -.06, .04), .028, .028, 7, 'M_Log'); f = lambda u, t: (-.52+1.04*u, -.08-.05*math.sin(u*8+t*5)*t, -2.15*t); m.sheet(f, 12, 16, f'M_Banner_{c}', (1, 1)); m.uv[-192:] = [[(a, 1-b) for a, b in q] for q in m.uv[-192:]]
@item('gate_keep', 'Openings', 1)
def _(m, r, v):
    for k in (-1, 1): x0, x1 = (.01, 1.14) if k > 0 else (-1.14, -.01); planks(m, x0, x1, .02, 3.3, 0, .1, 'M_Wood_Door', r, w=.22); [m.beam((x0+.03, -.08, z), (x1-.03, -.08, z), .05, .13, 'M_Iron') for z in (.4, 1.3, 2.2)]; studs(m, lin(x0+.12, x1-.12, 5), (.4, 1.3, 2.2), -.11, .035, 'M_Bronze')
@item('lantern_hang', 'Yard', 1)
def _(m, r, v): m.tube([(0, 0, 0), (0, 0, -.55)], .007, 'M_Iron', 4); m.lathe([(.02, -.55), (.12, -.62), (.13, -.68), (.10, -.92), (.12, -.96), (.02, -1.0)], 8, 'M_Bronze', smooth=False)
# ------------------------------------------------------------------ 兵器
def bow(m, c, r, s=1.15, rz=0, mat='M_Horn'):
    q = Mesher(2); P = [(.0+.0, 0, -.62), (-.10, 0, -.56), (-.02, 0, -.42), (.10, 0, -.22), (.06, 0, 0), (.10, 0, .22), (-.02, 0, .42), (-.10, 0, .56), (.0, 0, .62)]; Z = [p[2] for p in P]; zz = lin(-.62, .62, 41); xx = np.interp(zz, Z, [p[0] for p in P]); ker = np.array([1, 3, 5, 6, 5, 3, 1])/24.; xs = np.convolve(np.pad(xx, 3, mode='edge'), ker, 'valid'); q.tube([(x*1.2, 0, z) for x, z in zip(xs, zz)], .017, 'M_Wood_Dark', 6, taper=lambda t: 1.15-.55*abs(2*t-1)); q.tube([(-.12, 0, -.56), (-.12, 0, .56)], .003, 'M_Rope', 3); q.cyl((.072, 0, -.07), (.072, 0, .07), .024, .024, 7, 'M_Leather'); m.merge(q, m.at(c, rz, s))
def arrows(m, c, r, n=12, L=.75, rz=0, tilt=0):
    q = Mesher(2); q.lathe([(.055, 0), (.075, .1), (.085, .58), (.075, .58), (.05, .05)], 9, 'M_Leather', squash=.6)
    for i in range(n): x, y = R(r, -.05, .05), R(r, -.03, .03); q.cyl((x*.4, y*.4, .1), (x, y, .1+L), .005, .005, 4, 'M_Wood_New'); q.poly([(x-.02, y, L-.08), (x+.02, y, L-.08), (x+.02, y, L+.08), (x-.02, y, L+.08)], 'M_Feather')
    m.merge(q, m.at(c, rz, 1, tilt))
def shield(m, c, r, rad=.38, rz=0, rx=0):
    q = Mesher(2); pr = [(rad, 0), (rad*.98, .03), (rad*.6, .085), (rad*.22, .11)]; q.lathe(pr, 20, r.choice(['M_Leather', 'M_WoodPaint', 'M_Wood_Plank'])); q.lathe([(rad*.24, .10), (rad*.2, .15), (.01, .185)], 12, 'M_Bronze'); q.lathe([(rad*1.0, -.005), (rad*1.03, .015), (rad*.98, .04)], 20, 'M_Iron', caps=False); [q.lathe([(.02, .06), (.002, .085)], 6, 'M_Bronze', (rad*.72*math.cos(a), rad*.72*math.sin(a), 0)) for a in lin(0, tau, 8, endpoint=False)]; m.merge(q, m.at(c, rz, 1, 90+rx))
def helmet(m, c, r, s=1.): m.lathe([(.125*s, 0), (.13*s, .03*s), (.122*s, .10*s), (.085*s, .18*s), (.03*s, .245*s), (.015*s, .30*s), (.02*s, .32*s), (.002, .40*s)], 14, 'M_Steel', c); m.lathe([(.132*s, -.005), (.136*s, .02*s), (.130*s, .045*s)], 14, 'M_Bronze', c, caps=False); m.lathe([(.135*s, .0), (.16*s, -.18*s)], 14, 'M_Leather_Dark', c, caps=False); tail(m, (c[0], c[1], c[2]+.38*s), .16*s, 'M_Hair_Black', r, 8, .04)
def spear(m, p0, p1, r): d = unit(V(p1)-V(p0)); p1 = V(p1); m.cyl(p0, p1, .017, .015, 6, 'M_Wood_New'); m.loft([[p1+d*t+V(a, b, 0)*w for a, b in ((1, 0), (0, .25), (-1, 0), (0, -.25))] for t, w in ((0, .016), (.08, .038), (.28, .003))], 'M_Steel', smooth=False); tail(m, tuple(p1-d*.05), .2, 'M_Hair_Black', r, 7, .03)
def saber(m, c, r, rz=0, rx=0, sheath=True): q = Mesher(1); P = [(t*.8, 0, .10*t*t) for t in lin(0, 1, 8)]; q.loft([[(x, .010, z+.022*(1-.5*i/7)), (x, .012, z-.022*(1-.5*i/7)), (x, -.012, z-.022*(1-.5*i/7)), (x, -.010, z+.022*(1-.5*i/7))] for i, (x, y, z) in enumerate(P)], 'M_Leather_Dark' if sheath else 'M_Steel', smooth=False); q.cyl((-.16, 0, .02), (0, 0, 0), .014, .016, 6, 'M_Leather'); q.beam((-.0, 0, -.06), (.0, 0, .06), .03, .02, 'M_Bronze'); m.merge(q, m.at(c, rz, 1, rx))
def armor(m, c, r):
    x, y, z = c; m.cyl((x, y, z), (x, y, z+1.5), .035, .03, 7, 'M_Log'); m.beam((x-.27, y, z+1.36), (x+.27, y, z+1.36), .05, .05, 'M_Wood_Beam'); [m.beam((x+a, y+b, z+.02), (x-a, y-b, z+.02), .06, .05, 'M_Wood_Beam') for a, b in ((.3, 0), (0, .3))]
    for k in range(9):                                                                       # 札甲片层
        z0 = z+1.40-k*.105; w = np.interp(k, [0, 1.5, 4, 8], [.17, .235, .205, .29]); m.lathe([(w+.012, z0-.115), (w+.004, z0)], 22, 'M_Leather_Dark' if k % 3 == 2 else 'M_Steel', (x, y, 0), smooth=False, squash=.66, caps=False)
    for s in (-1, 1): [m.lathe([(.115-.004*k, z+1.36-.09*k-.10), (.108-.004*k, z+1.36-.09*k)], 10, 'M_Steel', (x+s*(.27+.012*k), y, 0), smooth=False, squash=.7, caps=False) for k in range(4)]
    helmet(m, (x, y, z+1.52), r); m.lathe([(.185, z+1.36), (.10, z+1.46)], 14, 'M_Fur', (x, y, 0), squash=.75, caps=False)
def saddle(m, c, rz=0, s=1., blanket=True, col='M_Leather'):
    q = Mesher(2); q.sheet(lambda u, v: (-.26+.52*u, (v-.5)*.62, .10+.05*(2*u-1)**2*4*.6-.62*(v-.5)**2), 8, 8, col, (.5, .7), thick=.035)
    for x, h in ((.27, .25), (-.27, .19)): q.loft([[(x+d*np.sign(x), y, z-.02) for y, z in [(.17*math.cos(a), .06+h*math.sin(a)) for a in lin(-.2, math.pi+.2, 9)]] for d in (0, .045)], 'M_Wood_Dark', smooth=False); q.tube([(x+.02*np.sign(x), .175*math.cos(a), .06+(h+.01)*math.sin(a)) for a in lin(-.1, math.pi+.1, 11)], .014, 'M_Gilt', 5)
    if blanket: q.sheet(lambda u, v: (-.40+.80*u, (v-.5)*1.05, .055-1.05*(v-.5)**2*1.1), 8, 12, 'M_Shyrdak', (1, 1.3), thick=.02)
    for k in (-1, 1): q.tube([(.05, k*.28, -.0), (.05, k*.36, -.42)], .012, 'M_Leather_Dark', 4); q.tube([(.05+.065*math.sin(a), k*.36, -.49-.07*math.cos(a)) for a in lin(0, tau, 12)], .009, 'M_Iron', 4)
    m.merge(q, m.at(c, rz, s))
@item('rack_spear', 'Military', 2)
def _(m, r, v):
    for x in (-1.1, 1.1): m.beam((x, .2, 0), (x, .2, 1.25), .08, .08, 'M_Wood_Beam', up=(0, 1, 0)); m.beam((x, -.25, .04), (x, .3, .04), .08, .07, 'M_Wood_Beam')
    m.beam((-1.2, .2, 1.18), (1.2, .2, 1.18), .06, .08, 'M_Wood_Beam'); m.beam((-1.2, -.15, .12), (1.2, -.15, .12), .1, .06, 'M_Wood_Beam')
    for x in lin(-1, 1, 9): spear(m, (x, -.15, .12), (x+R(r, -.04, .04), .24, 2.35+R(r, -.1, .15)), r)
    [shield(m, (x, -.08, .55), r, .33, rx=-14) for x in (-.75, .05, .8)]
@item('rack_bow', 'Military', 2)
def _(m, r, v):
    for x in (-.9, .9): m.beam((x, 0, 0), (x, 0, 1.65), .08, .08, 'M_Wood_Beam', up=(0, 1, 0)); m.beam((x, -.3, .04), (x, .3, .04), .08, .07, 'M_Wood_Beam')
    for z in (.62, 1.58): m.beam((-.98, 0, z), (.98, 0, z), .06, .07, 'M_Wood_Beam')
    [bow(m, (x, -.06, 1.05), r, .95, 90+R(r, -8, 8)) for x in lin(-.75, .75, 6)]; [arrows(m, (x, -.10, .10), r, tilt=8) for x in (-.6, -.2, .25, .65)]
@item('shield_wall', 'Military', 1)
def _(m, r, v): [shield(m, (x, 0, z), r, .33) for x, z in ((-.6, 1.4), (.1, 1.55), (.75, 1.3))]; saber(m, (-.5, -.06, .85), r); saber(m, (.2, -.06, .7), r)
@item('armor', 'Military', 2)
def _(m, r, v): armor(m, (0, 0, 0), r); (bow(m, (.42, -.02, .8), r, 1, 60) if v else shield(m, (.35, -.12, .36), r, .34, rx=-12))
@item('rack_saddle', 'Horse', 2)
def _(m, r, v):
    for x in (-1, 1): [m.beam((x, k*.32, 0), (x, 0, 1.0), .08, .08, 'M_Wood_Beam') for k in (-1, 1)]
    m.cyl((-1.15, 0, 1.0), (1.15, 0, 1.0), .075, .075, 8, 'M_Log'); [saddle(m, (x, 0, 1.0), 0, 1., col=c) for x, c in ((-.62, 'M_Leather'), (.55, 'M_Leather_Dark'))]; [m.tube([(1.1, .02, .98), (1.12, -.08+.1*i, .6), (1.1, .02+.08*i, .35), (1.08, .1, .62), (1.1, .02, .96)], .012, 'M_Leather_Dark', 4) for i in range(3)]
@item('target', 'Military', 1)
def _(m, r, v): 
    q = Mesher(1); q.lathe([(.58, -.14), (.62, 0), (.58, .14), (.4, .15), (.01, .15)], 22, 'M_Straw'); q.lathe([(.44, .152), (.30, .156)], 22, 'M_Spice_Red', caps=False); q.lathe([(.14, .154), (.001, .158)], 14, 'M_Spice_Red', caps=False); m.merge(q, m.at((0, 0, 1.15), 0, 1, 80)); [m.cyl((k*.55, .1, 0), (k*.12, .18, 1.9), .045, .04, 7, 'M_Log') for k in (-1, 1)]; m.cyl((0, .95, 0), (0, .2, 1.8), .045, .04, 7, 'M_Log')
    for _ in range(6): x, z = R(r, -.4, .4), R(r, .8, 1.5); m.cyl((x, -.1, z), (x+R(r, -.04, .04), -.72, z+.10), .005, .005, 4, 'M_Wood_New'); m.poly([(x-.018, -.62, z+.09), (x+.018, -.62, z+.09), (x+.018, -.72, z+.105), (x-.018, -.72, z+.105)], 'M_Feather')
@item('dummy', 'Military', 1)
def _(m, r, v): m.cyl((0, 0, -.2), (0, 0, 1.75), .06, .05, 8, 'M_Log'); m.cyl((-.6, 0, 1.35), (.6, 0, 1.35), .04, .04, 7, 'M_Log'); m.blob((0, 0, 1.1), (.25, .2, .42), 'M_Straw', 10, 7, .1); m.blob((0, 0, 1.72), (.14, .14, .18), 'M_Sack', 9, 6); helmet(m, (0, 0, 1.78), r); [m.tube([(.26*math.cos(a), .21*math.sin(a), z) for a in lin(0, tau, 12)], .012, 'M_Rope', 4) for z in (.9, 1.25)]; shield(m, (-.55, -.05, 1.15), r, .3)
@item('drum', 'Military', 1)
def _(m, r, v): 
    q = Mesher(1); q.lathe([(.55, -.42), (.68, -.2), (.70, 0), (.68, .2), (.55, .42)], 22, 'M_WoodPaint'); [q.lathe([(.56, s*.42), (.01, s*.425)], 22, 'M_Hide', caps=False) for s in (-1, 1)]; [q.lathe([(.60, z), (.62, z+.03), (.60, z+.06)], 22, 'M_Bronze', caps=False) for z in (-.40, .34)]; m.merge(q, m.at((0, 0, 1.25), 0, 1, 90))
    for k in (-1, 1): m.beam((-.75, k*.3, 0), (.0, k*.3, .78), .1, .1, 'M_Wood_Dark'); m.beam((.75, k*.3, 0), (0, k*.3, .78), .1, .1, 'M_Wood_Dark')
    m.beam((-.6, 0, .12), (.6, 0, .12), .1, .1, 'M_Wood_Dark')
@item('brazier', 'Military', 1)
def _(m, r, v): 
    for a in lin(0, tau, 3, endpoint=False): m.tube([(.30*math.cos(a), .30*math.sin(a), 0), (.10*math.cos(a), .10*math.sin(a), .5), (.29*math.cos(a), .29*math.sin(a), 1.0)], .017, 'M_Iron', 5)
    m.lathe([(.08, .82), (.24, .88), (.32, 1.04), (.30, 1.04), (.22, .92), (.02, .90)], 14, 'M_Iron'); m.blob((0, 0, 1.0), (.25, .25, .09), 'M_Ember', 10, 5, .15); [m.cyl((R(r, -.2, .2), R(r, -.2, .2), 1.0), (R(r, -.2, .2), R(r, -.2, .2), 1.18), .025, .02, 5, 'M_Charcoal') for _ in range(5)]
# ------------------------------------------------------------------ 生活/货物
@item('sacks', 'Goods', 3)
def _(m, r, v):
    P = [(-.42, 0, 0), (.12, .05, 0), (.5, -.12, 0), (-.15, .02, .36)][:3+(v > 0)]
    for x, y, z in P: s = R(r, .85, 1.1); m.blob((x, y, z+.22*s), (.33*s, .24*s, .24*s), 'M_Sack', 12, 8, .08, flat=.85); m.tube([(x+.31*s, y, z+.24*s), (x+.42*s, y+.02, z+.30*s)], .05, 'M_Sack', 6)
    x = -.55; y = -.38; m.lathe([(.2, 0), (.25, .15), (.23, .38), (.26, .42), (.22, .43), (.19, .36)], 12, 'M_Sack', (x, y, 0), rj=.04, caps=False); m.blob((x, y, .34), (.20, .20, .07), r.choice(['M_Grain', 'M_Salt', 'M_Spice_Brown']), 10, 5)
@item('sack', 'Goods', 2)
def _(m, r, v): m.blob((0, 0, .24), (.27, .22, .30), 'M_Sack', 12, 8, .08, flat=.8); m.cyl((0, 0, .5), (.02, 0, .66), .05, .10, 8, 'M_Sack')
@item('pots', 'Goods', 4)
def _(m, r, v): [_pot(m, (x, y, 0), h, mt, r) for x, y, h, mt in [(-.42, .1, R(r, .5, .8), 'M_Terracotta'), (.05, .15, R(r, .4, .65), r.choice(['M_Terracotta', 'M_Pot_Dark'])), (.42, .05, R(r, .45, .75), 'M_Terracotta'), (-.12, -.22, R(r, .22, .35), 'M_Pot_Dark'), (.28, -.25, R(r, .2, .3), r.choice(['M_Glaze_Blue', 'M_Terracotta']))]]; _pot(m, (-.55, -.25, .1), .28, 'M_Terracotta', r) if v % 2 else None
@item('pot_big', 'Goods', 2)
def _(m, r, v): m.lathe([(.20, 0), (.36, .25), (.44, .6), (.38, .95), (.24, 1.12), (.28, 1.2), (.22, 1.2), (.19, 1.1)], 18, 'M_Terracotta', rj=.012); (m.lathe([(.27, 1.2), (.26, 1.24), (.02, 1.25)], 14, 'M_Wood_Plank') if v else None); m.tube([(.41*math.cos(a), .41*math.sin(a), .78) for a in lin(0, tau, 18)], .012, 'M_Rope', 4)
@item('jugs', 'Goods', 3)
def _(m, r, v): [_pot(m, (R(r, -.3, .3), R(r, -.2, .2), 0), R(r, .3, .5), r.choice(['M_Terracotta', 'M_Copper', 'M_Glaze_Blue', 'M_Pot_Dark']), r) for _ in range(1)]; _pot(m, (-.28, .05, 0), .42, 'M_Terracotta', r); _pot(m, (.27, -.06, 0), .34, 'M_Copper' if v else 'M_Terracotta', r)
@item('firewood', 'Goods', 3)
def _(m, r, v):
    for j in range(6):
        for i in range(12-j//2):
            if j == 5 and r.random() < .5: continue
            a = R(r, .045, .07); x = -.82+.145*i+.07*(j % 2); z = .06+j*.118; m.cyl((x, -.28+R(r, -.05, .05), z), (x+R(r, -.02, .02), .28+R(r, -.05, .05), z+R(r, -.01, .01)), a, a*.9, 6, 'M_Log')
    [m.cyl((k*.92, y, 0), (k*.95, y, .95), .035, .03, 6, 'M_Log') for k in (-1, 1) for y in (-.2, .2)]
@item('haybale', 'Goods', 2)
def _(m, r, v): f0 = len(m.f); m.blob((0, 0, .26), (.56, .45, .36), 'M_Straw', 14, 8, .13, flat=.7); m.blob((.35, -.2, .10), (.4, .4, .15), 'M_Straw', 11, 6, .2, flat=.6); m.fuzz(f0, 2600, .26)
@item('hay', 'Goods', 3)
def _(m, r, v): f0 = len(m.f); m.lathe([(1.05, -.05), (1.18, .35), (1.05, .95), (.7, 1.5), (.28, 1.9), (.03, 2.02)], 18, 'M_Straw', rj=.06, caps=False); m.blob((.6, -.75, .06), (.55, .45, .2), 'M_Straw', 11, 6, .2, flat=.5); m.fuzz(f0, 7500, .34); m.cyl((0, 0, 1.6), (.03, 0, 2.5), .035, .03, 6, 'M_Log'); (m.cyl((-.9, -.6, .05), (-.35, -.35, 1.75), .02, .018, 6, 'M_Log') if v else None)
@item('bales', 'Goods', 3)
def _(m, r, v):
    for i, (x, y, z) in enumerate([(-.6, .2, 0), (.35, .22, 0), (-.1, .2, .46), (-.55, -.42, 0), (.45, -.4, 0)][:3+v]): L = .86; m.blob((x, y, z+.225), (L/2, .27, .235), r.choice(['M_Sack', 'M_FeltGrey', 'M_Canvas', 'M_Hide']), 18, 10, .035, sq=3.6); [m.tube([(x+k, y+.268*math.cos(a)*(1.08 if abs(math.sin(2*a)) < .8 else .94), z+.23+.232*math.sin(a)*(1.08 if abs(math.sin(2*a)) < .8 else .94)) for a in lin(0, tau, 13)], .012, 'M_Rope', 4) for k in (-.22, .22)]
@item('felt_roll', 'Goods', 2)
def _(m, r, v): [m.cyl((-.9, y, z), (.9, y, z), .16, .16, 12, mt, rj=.03, seg=3) for y, z, mt in ((-.17, .16, 'M_Felt'), (.17, .16, 'M_FeltGrey'), (0, .44, 'M_Felt'))]
@item('saddlebags', 'Goods', 2)
def _(m, r, v): [m.blob((x, 0, .3), (.28, .2, .32), 'M_Shyrdak' if v else 'M_Leather', 12, 8, .05, sq=3, flat=.85) for x in (-.38, .38)]; m.sheet(lambda u, t: (-.3+.6*u, -.12+.24*t, .60+.03*math.sin(u*3.14)), 5, 3, 'M_Leather', (.6, .3), thick=.02)
@item('bench', 'Yard', 2)
def _(m, r, v): 
    m.beam((-.8, 0, .43), (.8, 0, .43), .38, .07, 'M_Wood_Grey'); [m.beam((x+.06*k*0, k*.13, 0), (x, k*.09, .41), .07, .07, 'M_Wood_Beam') for x in (-.62, .62) for k in (-1, 1)]
    if v: _pot(m, (.5, 0, .47), .22, 'M_Copper', r)
@item('tandoor', 'Yard', 1)
def _(m, r, v): m.lathe([(.68, -.05), (.62, .4), (.48, .82), (.30, .92), (.27, .9), (.33, .6)], 16, 'M_Clay_Raw', rj=.025); m.lathe([(.27, .62), (.01, .62)], 12, 'M_Smoke_Black', caps=False); m.box((-.75, .1, .2), (.5, .8, .5), 'M_Clay_Raw', cham=.2); [m.lathe([(.14, .47+.035*i), (.15, .485+.035*i), (.12, .50+.035*i), (.01, .505+.035*i)], 12, 'M_Dough', (-.75, .1, 0)) for i in range(4)]
@item('cauldron', 'Yard', 1)
def _(m, r, v):
    for a in lin(0, tau, 3, endpoint=False): m.cyl((.62*math.cos(a), .62*math.sin(a), 0), (.03*math.cos(a), .03*math.sin(a), 1.55), .03, .025, 6, 'M_Log')
    m.tube([(0, 0, 1.5), (0, 0, .95)], .009, 'M_Iron', 4); m.lathe([(.05, .33), (.28, .42), (.36, .62), (.32, .76), (.37, .80), (.34, .80), (.29, .74), (.30, .6)], 16, 'M_Iron'); m.lathe([(.30, .70), (.01, .70)], 14, 'M_Milk' if r.random() < .5 else 'M_Spice_Brown', caps=False); m.tube([(.35*math.cos(a), 0, .78+.2*math.sin(a)) for a in lin(0, math.pi, 9)], .01, 'M_Iron', 4); m.blob((0, 0, .04), (.42, .42, .09), 'M_Ember', 10, 5, .2); [m.cyl((.55*math.cos(a), .55*math.sin(a), .05), (.08*math.cos(a), .08*math.sin(a), .16), .04, .03, 6, 'M_Charcoal') for a in lin(0, tau, 7, endpoint=False)]; [m.blob((.62*math.cos(a), .62*math.sin(a), .05), (.12, .1, .09), 'M_Rock', 7, 4, .15) for a in lin(.2, tau+.2, 9, endpoint=False)]
@item('milk', 'Nomad', 1)
def _(m, r, v): m.lathe([(.18, 0), (.2, .5), (.15, .95), (.17, 1.0), (.14, 1.0), (.12, .9)], 12, 'M_Wood_Plank', (-.25, 0, 0)); m.cyl((-.25, 0, .6), (-.23, .02, 1.5), .018, .018, 6, 'M_Log'); m.blob((.32, .05, .34), (.22, .17, .36), 'M_Leather', 12, 8, .06, flat=.9); m.cyl((.32, .05, .66), (.34, .05, .82), .05, .07, 8, 'M_Leather'); _bucket(m, (.05, -.33, 0), r); m.lathe([(.12, .22), (.01, .22)], 10, 'M_Milk', (.05, -.33, 0), caps=False)
@item('rack_hide', 'Workshop', 2)
def _(m, r, v):
    for x in (-.9, .9): m.cyl((x, .15, 0), (x*.97, 0, 1.75), .04, .035, 7, 'M_Log')
    [m.cyl((-1.02, .15*(1-z/1.75), z), (1.02, .15*(1-z/1.75), z), .032, .03, 7, 'M_Log') for z in (.25, 1.65)]
    P = [(-.55, 1.45), (-.2, 1.38), (0, 1.5), (.2, 1.38), (.55, 1.45), (.45, 1.1), (.5, .75), (.62, .42), (.25, .5), (0, .38), (-.25, .5), (-.62, .42), (-.5, .75), (-.45, 1.1)]; m.poly([(x, .10-z*.06, z) for x, z in P], 'M_Hide' if v else 'M_Fur'); m.poly([(x, .106-z*.06, z) for x, z in P[::-1]], 'M_Hide'); [m.tube([(x, .10-z*.06, z), (np.sign(x)*.9 if abs(x) > .4 else x, .08, z+.05 if abs(x) > .4 else (1.65 if z > 1 else .25))], .006, 'M_Rope', 3) for x, z in P]
@item('rack_dry', 'Yard', 2)
def _(m, r, v):     # 晾衣/晾肉
    for x in (-1.3, 1.3): m.cyl((x, 0, -.2), (x*.99, 0, 1.95), .045, .035, 7, 'M_Log')
    m.tube([(-1.3, 0, 1.88), (0, 0, 1.78), (1.3, 0, 1.88)], .009, 'M_Rope', 4); x = -1.1
    while x < 1.0:
        w = R(r, .35, .65); L = R(r, .6, 1.1); p = R(r, 0, 6)
        if v: m.sheet(lambda u, t: (x+w*u, (.03 if t < .5 else -.03)+.03*math.sin(u*7+p)*abs(t-.5)*2, 1.80-abs(t-.45)*L*1.7+.01*math.sin(u*4)), 7, 9, 'M_Cloth' if r.random() < .6 else r.choice(['M_Canvas', 'M_Kilim_1', 'M_Kilim_5']), (w, L), thick=.006)
        else: [m.blob((x+.08*i, R(r, -.02, .02), 1.58), (.025, .035, .2), 'M_Meat', 6, 6, .15) for i in range(int(w/.08))]
        x += w+R(r, .06, .2)
@item('rack_carpet', 'Goods', 2)
def _(m, r, v): 
    for x in (-1.2, 1.2): m.cyl((x, 0, -.04), (x, 0, 1.75), .05, .04, 7, 'M_Log'); m.beam((x, -.35, .03), (x, .35, .03), .08, .06, 'M_Wood_Beam')
    m.cyl((-1.3, 0, 1.7), (1.3, 0, 1.7), .035, .035, 7, 'M_Log'); c = r.sample(range(6), 2)
    for i, k in enumerate(c): x0 = -1.08+i*1.12; m.sheet(lambda u, t: (x0+1.02*u, (-.05 if t > .15 else .05)-.02*math.sin(u*6)*t, 1.74-abs(t-.15)*1.75), 7, 12, f'M_Kilim_{k}', (1, 1), thick=.012)
    [m.cyl((-.8+.35*i, -.22, .10), (-.55+.35*i, .3, .10), .10, .10, 10, f'M_Kilim_{r.randrange(6)}') for i in range(3)]
@item('wheel', 'Yard', 1)
def _(m, r, v): wheel(m, (0, 0, .80), .80, r, tilt=-12)
@item('stall_a', 'Market', 3)
def _(m, r, v):     # 四柱布棚
    w, d = 2.7, 2.2; H = [2.45, 2.45, 2.15, 2.15]
    for (x, y), h in zip(((-w/2, d/2), (w/2, d/2), (w/2, -d/2), (-w/2, -d/2)), H): m.cyl((x, y, 0), (x+R(r, -.03, .03), y, h+.05), .042, .035, 7, 'M_Log', seg=3, wob=.015)
    f = lambda u, t: (-w/2-.12+(w+.24)*u, d/2+.1-(d+.35)*t, 2.47-.34*t-.17*math.sin(math.pi*u)*math.sin(math.pi*t)+.012*math.sin(u*15+t*6)); m.sheet(f, 14, 10, 'M_Cloth', (w, d), thick=.01); g = lambda u, t: (-w/2-.12+(w+.24)*u, -d/2-.26-.02*math.sin(u*19), 2.13-t*.2*(.55+.45*abs(math.sin(u*math.pi*7)))); m.sheet(g, 42, 1, 'M_Cloth', (w, .2))
    [m.cyl((-w/2-.12, y, z), (w/2+.12, y, z), .026, .026, 6, 'M_Log') for y, z in ((d/2, 2.43), (-d/2, 2.12))]; _counter(m, r)
    if v: m.sheet(lambda u, t: (-w/2+w*u, d/2-.02-.03*math.sin(u*11)*t, 2.4-1.7*t), 10, 6, 'M_Canvas', (w, 1.7))
def _counter(m, r, w=2.35, y=-.72, h=.86):
    m.box((0, y, h-.03), (w, .82, .055), 'M_Wood_Plank'); [m.beam((x, y+k*.32, 0), (x, y+k*.32, h-.05), .07, .07, 'M_Wood_Beam', up=(0, 1, 0)) for x in (-w/2+.1, w/2-.1) for k in (-1, 1)]; m.sheet(lambda u, t: (-w/2+.02+(w-.04)*u, y-.425-.02*math.sin(u*17)*t, h-.01-.58*t-.02*math.sin(u*9)), 20, 3, r.choice(['M_Kilim_1', 'M_Kilim_5', 'M_Canvas', 'M_Kilim_2']), (1, .5))
@item('stall_b', 'Market', 3)
def _(m, r, v):     # 木架板棚摊
    w, d = 2.8, 2.2
    for x in (-w/2, w/2): m.beam((x, d/2, 0), (x, d/2, 2.55), .1, .1, 'M_Wood_Beam', up=(0, 1, 0)); m.beam((x, -d/2, 0), (x, -d/2, 2.12), .1, .1, 'M_Wood_Beam', up=(0, 1, 0)); m.beam((x, d/2+.2, 2.62), (x, -d/2-.45, 2.1), .09, .11, 'M_Wood_Beam'); m.beam((x, -d/2, 1.6), (x, -d/2+.45, 2.2), .06, .07, 'M_Wood_Beam')
    if v == 0: [m.beam((-w/2-.2, d/2+.1-(d+.5)*(i+.5)/9, 2.67-.5*(i+.5)/9), (w/2+.2, d/2+.1-(d+.5)*(i+.5)/9, 2.67-.5*(i+.5)/9), (d+.5)/9+.015, .028, 'M_Wood_Grey') for i in range(9)]
    else: m.box((0, -.12, 2.42), (.1, .1, .1), 'M_Wood_Beam'); m.sheet(lambda u, t: (-w/2-.2+(w+.4)*u, d/2+.2-(d+.7)*t, 2.72-.56*t+.02*math.sin(u*30)*.6), 26, 6, 'M_Reed' if v == 1 else 'M_Cloth', (w, d), thick=.04 if v == 1 else .01)
    planks(m, -w/2, w/2, .05, 1.9, d/2, .03, 'M_Wood_Grey', r, w=.22); _counter(m, r, 2.5); m.beam((-w/2, -d/2+.02, 1.98), (w/2, -d/2+.02, 1.98), .04, .05, 'M_Wood_Beam')
@item('stall_ground', 'Market', 3)
def _(m, r, v): m.merge(_carp(r.randrange(6)), m.at((0, 0, 0), 90, 1.0)); (m.cyl((.0, .85, 0), (.02, .85, 2.4), .035, .03, 7, 'M_Log'), m.lathe([(1.35, 2.0), (.7, 2.25), (.05, 2.42)], 8, 'M_Cloth', (.02, .6, 0), smooth=False, caps=False)) if v else None; m.blob((.7, .8, .2), (.28, .22, .2), 'M_Sack', flat=.8)
# 货物组：台面 (counter) 与地摊 (_g)
def goods(nm):
    def d(f):
        ITEMS['goods_'+nm] = (lambda m, r, v: f(m, r, .86, -.72, 1.05, .32, v), 'Market', 2); ITEMS['goods_'+nm+'_g'] = (lambda m, r, v: f(m, r, .04, 0, 1.0, .55, v), 'Market', 2); return f
    return d
def grid(r, w, d, sx, sy, j=.03):
    for i in range(int(2*w/sx)):
        for k in range(max(1, int(2*d/sy))): yield -w+sx*(i+.5)+R(r, -j, j), (-d+sy*(k+.5) if 2*d > sy else 0)+R(r, -j, j)
@goods('spice')
def _(m, r, z, y0, w, d, v):
    cs = ['M_Spice_Red', 'M_Spice_Yellow', 'M_Spice_Brown', 'M_Spice_Green', 'M_Salt', 'M_Grain']
    for i, (x, y) in enumerate(grid(r, w, d, .30, .32)): 
        if (i+v) % 2: m.lathe([(.11, 0), (.145, .10), (.125, .20), (.15, .22), (.12, .22), (.10, .15)], 11, 'M_Sack', (x, y0+y, z), rj=.05); m.lathe([(.12, .17), (.07, .24), (.005, .30)], 11, cs[(i*7+v) % 6], (x, y0+y, z), caps=False)
        else: m.lathe([(.07, 0), (.13, .05), (.135, .065), (.115, .055)], 12, 'M_Copper', (x, y0+y, z)); m.lathe([(.12, .05), (.06, .12), (.005, .17)], 11, cs[(i*5+1) % 6], (x, y0+y, z), caps=False)
@goods('silk')
def _(m, r, z, y0, w, d, v):
    for j in range(3):
        for i in range(8-j): x = -w+.14+.27*i+.13*j; m.cyl((x, y0-d*.9, z+.085+.15*j), (x+R(r, -.01, .01), y0+d*.9, z+.085+.15*j), .082, .082, 10, r.choice(['M_Silk', 'M_Spice_Red', 'M_Kilim_5', 'M_Glaze_Blue', 'M_Fruit_Gold', 'M_Silk', 'M_White']))
    x = R(r, -.6, .3); m.sheet(lambda u, t: (x+.5*u, y0-d-.02-.03*math.sin(u*8+t), z+.3-min(.75, z+.28)*t) if t > .15 else (x+.5*u, y0-d+.2*(1-t/.15), z+.3), 8, 8, 'M_Silk', (.5, 1))
@goods('fur')
def _(m, r, z, y0, w, d, v): [m.blob((x, y0+y, z+.07+.10*k), (.30, .26, .065), r.choice(['M_Fur', 'M_Fur', 'M_Hide']), 11, 5, .16) for x, y in grid(r, w, d, .55, .6) for k in range(r.choice([2, 3, 4]))]
@goods('leather')
def _(m, r, z, y0, w, d, v): 
    for i, (x, y) in enumerate(grid(r, w, d, .42, .5)):
        k = (i+v) % 3
        if k == 0: m.blob((x, y0+y, z+.13), (.15, .11, .13), 'M_Leather', 10, 6, .05, sq=3, flat=.8)
        elif k == 1: [m.tube([(x+.12*math.cos(a), y0+y+.12*math.sin(a), z+.02+.025*q) for a in lin(0, tau, 12)], .013, 'M_Leather_Dark', 4) for q in range(3)]
        else: [m.lathe([(.05, 0), (.055, .22), (.07, .32), (.06, .32)], 9, 'M_Leather', (x+s*.07, y0+y, z)) for s in (-1, 1)]; [m.blob((x+s*.07, y0+y-.08, z+.04), (.045, .11, .045), 'M_Leather', 8, 5, flat=.8) for s in (-1, 1)]
@goods('grain')
def _(m, r, z, y0, w, d, v): [(m.lathe([(.17, 0), (.21, .12), (.19, .27), (.22, .30), (.18, .30), (.16, .24)], 11, 'M_Sack', (x, y0+y, z), rj=.04), m.lathe([(.18, .26), (.10, .33), (.005, .37)], 11, r.choice(['M_Grain', 'M_Salt', 'M_Grain', 'M_Spice_Brown']), (x, y0+y, z), caps=False)) for x, y in grid(r, w, d, .45, .5)]
@goods('fruit')
def _(m, r, z, y0, w, d, v):
    for i, (x, y) in enumerate(grid(r, w, d, .48, .6)):
        m.lathe([(.15, 0), (.21, .10), (.22, .13), (.19, .12), (.14, .03)], 12, 'M_Reed', (x, y0+y, z)); mt = ['M_Fruit_Red', 'M_Fruit_Gold', 'M_Fruit_Green', 'M_Spice_Red'][(i+v) % 4]; s = R(r, .035, .055)
        for k in range(18): a = R(r, 0, tau); q = R(r, 0, .15)*(1-k/22); m.ico((x+q*math.cos(a), y0+y+q*math.sin(a), z+.10+.10*k/18), s, mt, .05)
@goods('bread')
def _(m, r, z, y0, w, d, v): [m.lathe([(.12, .036*k), (.145, .012+.036*k), (.13, .034+.036*k), (.06, .022+.036*k), (.01, .022+.036*k)], 12, 'M_Dough', (x+R(r, -.02, .02), y0+y+R(r, -.02, .02), z)) for x, y in grid(r, w, d, .33, .34) for k in range(r.choice([2, 4, 6]))]
@goods('dairy')
def _(m, r, z, y0, w, d, v): [((m.lathe([(.10, 0), (.13, .16), (.12, .16), (.09, .02)], 11, 'M_Wood_Plank', (x, y0+y, z)), m.lathe([(.115, .13), (.01, .135)], 10, 'M_Milk', (x, y0+y, z), caps=False)) if (i+v) % 3 else [m.blob((x+R(r, -.08, .08), y0+y+R(r, -.08, .08), z+.05+.07*k), (.08, .07, .045), 'M_Milk', 8, 5, .08) for k in range(4)]) for i, (x, y) in enumerate(grid(r, w, d, .32, .36))]
@goods('pots')
def _(m, r, z, y0, w, d, v): [_pot(m, (x, y0+y, z), R(r, .16, .36), r.choice(['M_Terracotta', 'M_Terracotta', 'M_Glaze_Blue', 'M_Glaze_Cream', 'M_Pot_Dark']), r) for x, y in grid(r, w, d, .28, .32)]
@goods('metal')
def _(m, r, z, y0, w, d, v): [_pot(m, (x, y0+y, z), R(r, .14, .34), r.choice(['M_Copper', 'M_Bronze', 'M_Copper', 'M_Iron']), r) for x, y in grid(r, w, d, .30, .33)]; [m.lathe([(.05, 0), (.17, .03), (.18, .04), (.05, .015)], 14, 'M_Copper', (-w+.3+.35*i, y0-d*.75, z+.17)) for i in range(0)]
@goods('carpet')
def _(m, r, z, y0, w, d, v): [m.cyl((-w+.05, y0-d*.7+d*.7*(i % 3), z+.11+.2*(i//3)), (w-.05, y0-d*.7+d*.7*(i % 3)+R(r, -.02, .02), z+.11+.2*(i//3)), .105, .105, 11, f'M_Kilim_{(i*2+v) % 6}') for i in range(6)]
@goods('arms')
def _(m, r, z, y0, w, d, v): [saber(m, (-w+.25, y0-d*.8+.14*i, z+.03), r, R(r, -4, 4), 90, sheath=i % 2) for i in range(4)]; [saber(m, (.15, y0-d*.8+.14*i, z+.03), r, R(r, -4, 4), 90, sheath=(i+1) % 2) for i in range(4)]; shield(m, (.0, y0+d*.95+.25, z+.42), r, .34, rx=-8); shield(m, (.75, y0+d*.95+.25, z+.42), r, .34, rx=-8); helmet(m, (-.7, y0+d*.6, z), r)
@goods('armor')
def _(m, r, z, y0, w, d, v): [helmet(m, (x, y0+R(r, -.1, .1), z), r) for x in lin(-w+.25, w-.25, 5)]; armor(m, (-.75, y0+1.15, 0), r); armor(m, (.5, y0+1.2, 0), r)
@goods('bow')
def _(m, r, z, y0, w, d, v): [bow(m, (x, y0+.1, z+.03), r, .75, 90) if False else m.merge(_bowflat(r), m.at((x, y0+R(r, -.08, .08), z+.03), R(r, 70, 110))) for x in lin(-w+.25, .3, 5)]; [arrows(m, (x, y0+.2, z), r, 14) for x in (.5, .72, .94)]
def _bowflat(r): q = Mesher(3); bow(q, (0, 0, 0), r, .62); q.v = [(z, x, abs(y)) for x, y, z in q.v]; return q
@goods('saddle')
def _(m, r, z, y0, w, d, v): [saddle(m, (x, y0, z+.12), 90, .85, col=c) for x, c in ((-.72, 'M_Leather'), (0, 'M_Leather_Dark'), (.72, 'M_Leather'))]
# ------------------------------------------------------------------ 作坊
@item('anvil', 'Workshop', 1)
def _(m, r, v): m.cyl((0, 0, 0), (0, 0, .55), .24, .22, 12, 'M_Log'); m.loft([[(sx*a+o, sy*b, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z, o in ((.16, .1, .55, 0), (.09, .06, .62, 0), (.09, .06, .68, 0), (.24, .075, .74, 0), (.24, .075, .82, 0))], 'M_Iron', smooth=False); m.cyl((.23, 0, .785), (.48, 0, .80), .05, .008, 8, 'M_Iron'); m.beam((-.1, -.02, .85), (.22, .02, .85), .03, .03, 'M_Log'); m.box((-.12, -.02, .87), (.07, .14, .07), 'M_Iron')
@item('grind', 'Workshop', 1)
def _(m, r, v): m.cyl((0, -.06, .62), (0, .06, .62), .34, .34, 22, 'M_Stone_Dressed'); [m.beam((k*.42, y, 0), (k*.08, y, .64), .06, .06, 'M_Wood_Beam') for k in (-1, 1) for y in (-.17, .17)]; m.cyl((0, -.3, .62), (0, .32, .62), .025, .025, 7, 'M_Iron'); m.tube([(0, .32, .62), (0, .33, .44), (0, .46, .44)], .016, 'M_Iron', 5)
@item('table', 'Yard', 1)
def _(m, r, v): m.box((0, 0, .72), (1.25, .8, .06), 'M_Wood_Plank'); [m.beam((x, y, 0), (x*.96, y*.96, .7), .08, .08, 'M_Wood_Beam') for x in (-.52, .52) for y in (-.3, .3)]; m.box((.2, .05, .78), (.3, .22, .06), 'M_Leather'); _pot(m, (-.35, .1, .75), .2, 'M_Copper', r)
@item('forge', 'Workshop', 1)
def _(m, r, v):
    m.box((0, 0, .4), (1.7, 1.3, .9), 'M_Stone_Rubble', cham=.12); m.blob((0, -.1, .88), (.45, .38, .1), 'M_Ember', 12, 5, .2); m.loft([[(sx*a, sy*b+.25, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z in ((.85, .75, 1.85), (.5, .42, 2.6), (.34, .3, 3.0), (.3, .28, 5.2))], 'M_Adobe', smooth=False); [m.beam((x, -.45, .84), (x, -.45, 1.9), .1, .1, 'M_Wood_Beam', up=(0, 1, 0)) for x in (-.75, .75)]
    q = Mesher(1); [q.loft([[(-.05-.3*(j == 0), y, z) for y, z in ((-.05, -.05), (.05, -.05), (.05, .05), (-.05, .05))], [(.9, y, z) for y, z in ((-.3, -.18), (.3, -.18), (.3, .18), (-.3, .18))]], 'M_Leather', smooth=False) for j in (1,)]; q.box((.5, 0, .22), (1.1, .62, .04), 'M_Wood_Plank'); q.box((.5, 0, -.22), (1.1, .62, .04), 'M_Wood_Plank'); m.merge(q, m.at((.9, .1, 1.0)))
@item('vat', 'Workshop', 1)
def _(m, r, v): m.lathe([(.85, -.1), (.92, .5), (.84, .52), (.8, .1)], 18, 'M_Stone_Rubble', smooth=False); m.lathe([(.83, .42), (.01, .42)], 18, 'M_Spice_Brown', caps=False); m.blob((.4, .2, .5), (.35, .25, .05), 'M_Hide', 10, 4, .2); m.cyl((-.3, -.2, .3), (-.7, -.7, 1.5), .025, .02, 6, 'M_Log')
# ------------------------------------------------------------------ 信仰/界标
@item('ovoo', 'Landmark', 1)
def _(m, r, v):     # 敖包
    for i in range(520):
        t = r.random()**1.4; a = R(r, 0, tau); z = 2.5*t; q = 2.9*(1-t)**.8*math.sqrt(R(r, .5, 1)); s = R(r, .14, .36)*(1-.35*t); m.blob((q*math.cos(a), q*math.sin(a), z), (s, s*R(r, .7, 1.1), s*R(r, .5, .8)), r.choice(['M_Rock', 'M_Rock', 'M_Stone_Rubble']), 6, 4, .18, sq=2.6)
    m.lathe([(2.7, -.2), (1.9, 1.0), (.9, 2.0), (.1, 2.5)], 14, 'M_Rock', rj=.08); m.cyl((0, 0, 2), (.05, 0, 6.3), .08, .05, 8, 'M_Log')
    for i in range(16): a = R(r, 0, tau); q = R(r, .1, .7); m.cyl((q*math.cos(a), q*math.sin(a), 2.0), (q*2.1*math.cos(a), q*2.1*math.sin(a), R(r, 3.6, 5.2)), .028, .008, 5, 'M_Log')
    for i in range(7):                                                            # 牵绳与哈达
        a = tau*i/7+.2; P = [(4.6*math.cos(a)*t, 4.6*math.sin(a)*t, 5.9*(1-t)-1.1*math.sin(math.pi*t)*.55+.2) for t in lin(0, 1, 13)]; m.tube(P, .010, 'M_Rope', 3)
        for k, p in enumerate(P[1:-1]):
            c = ['M_Glaze_Blue_Cloth', 'M_White', 'M_Glaze_Blue_Cloth', 'M_Fruit_Gold'][(k+i) % 4]; h = R(r, .35, .6); b = R(r, -.12, .12); m.sheet(lambda u, t: (p[0]+.13*(u-.5)*-math.sin(a)*2+b*t, p[1]+.13*(u-.5)*math.cos(a)*2+.1*t, p[2]-h*t), 2, 3, c, (.2, .4))
@item('balbal', 'Landmark', 4)
def _(m, r, v):     # 突厥石人
    h = R(r, 1.4, 1.75); T = [(.27, 0, -.3), (.29, 0, .4), (.27, 0, h*.55), (.29, 0, h*.68), (.17, 0, h*.75), (.155, 0, h*.80), (.19, 0, h*.88), (.17, 0, h*.97), (.07, 0, h)]
    m.loft([[(a*math.cos(t)*(1+.05*math.sin(3*t+v)), a*.62*math.sin(t)*(1+.05*math.sin(2*t)), z) for t in lin(0, tau, 14, endpoint=False)] for a, _, z in T], 'M_Rock'); m.box((0, -.115, h*.89), (.045, .05, .11), 'M_Rock'); m.box((0, -.10, h*.925), (.24, .05, .035), 'M_Rock'); [m.tube([(k*.27, -.05, h*.64), (k*.22, -.16, h*.48), (k*.05, -.20, h*.46)], .045, 'M_Rock', 6) for k in (-1, 1)]; m.lathe([(.03, h*.46), (.055, h*.52), (.05, h*.53)], 8, 'M_Rock', (0, -.21, 0))
@item('kiln', 'Workshop', 1)
def _(m, r, v):     # 馒头窑
    P = [(2.0, -.3), (2.05, .6), (1.9, 1.5), (1.45, 2.3), (.8, 2.85), (.45, 3.0), (.42, 3.6), (.30, 3.6), (.28, 3.0)]; m.lathe(P, 26, 'M_Brick_Loose', rj=.012); a0 = -math.pi/2
    m.loft([[(x, y, z) for x, z in [(-.62, 0), (.62, 0), (.62, .9), (.44, 1.3), (0, 1.48), (-.44, 1.3), (-.62, .9)]] for y in (-2.45, -1.7)], 'M_Brick_Loose', smooth=False); m.loft([[(x, y, z) for x, z in [(-.36, 0), (.36, 0), (.36, .7), (.22, .98), (0, 1.08), (-.22, .98), (-.36, .7)]] for y in (-2.47, -2.46)], 'M_Ember', smooth=False); m.lathe([(2.35, -.3), (2.35, .25), (2.0, .3)], 26, 'M_Stone_Rubble', smooth=False, caps=False)
@item('poplar', 'Flora', 3)
def _(m, r, v):     # 钻天杨
    H = [13.5, 11.5, 15][v]; m.cyl((0, 0, -.3), (R(r, -.2, .2), R(r, -.2, .2), H*.97), .20, .03, 8, 'M_Bark', seg=8, wob=.05); L = []
    for i in range(int(H*8)):
        t = r.random()**.85; z = H*(.10+.86*t); a = R(r, 0, tau); l = (1.75*math.sin(math.pi*min(1, (.12+t*.92)))**.7+.35)*R(r, .7, 1.15); q0 = V(0, 0, z); q1 = V(l*.62*math.cos(a), l*.62*math.sin(a), z+l*1.0); m.cyl(q0, q1, .022, .006, 4, 'M_Bark', caps=False)
        for k in range(44):
            s = R(r, .15, 1.1); p = q0+(q1-q0)*s+V(r.gauss(0, .17), r.gauss(0, .17), r.gauss(0, .19)); d = V(r.gauss(0, 1), r.gauss(0, 1), r.gauss(-.4, .8)); d = unit(d)*R(r, .055, .092); e = unit(np.cross(d, V(r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))))*np.linalg.norm(d)*.85; b = m.add([p, p+d+e*.9, p+d*2.2, p+d-e*.9]); m.face((b, b+1, b+2, b+3), [(0, 0), (1, 0), (1, 1), (0, 1)], 'M_Leaf', True)
@item('reeds', 'Flora', 2)
def _(m, r, v):
    for i in range(70): x, y = r.gauss(0, .4), r.gauss(0, .4); h = R(r, 1.1, 2.1); a = R(r, 0, tau); b = R(r, .05, .4); P = [(x+b*t*t*math.cos(a), y+b*t*t*math.sin(a), h*t) for t in (0, .5, 1)]; w = .012; k = m.add([(p[0]-w*(1-i2*.45)*math.sin(a), p[1]+w*(1-i2*.45)*math.cos(a), p[2]) for i2, p in enumerate(P)]+[(p[0]+w*(1-i2*.45)*math.sin(a), p[1]-w*(1-i2*.45)*math.cos(a), p[2]) for i2, p in enumerate(P)]); [m.face((k+j, k+j+3, k+j+4, k+j+1), [(0, 0)]*4, 'M_Reed' if i % 4 else 'M_Leaf', True) for j in (0, 1)]

# ------------------------------------------------------------------ 地面散落物
@item('litter', 'Goods', 4)
def _(m, r, v):     # 草屑与碎土
    for i in range(110):
        a = R(r, 0, tau); q = .62*math.sqrt(r.random()); x, y = q*math.cos(a), q*math.sin(a); b = R(r, 0, tau); l = R(r, .05, .19); w = .0032; dx, dy = math.cos(b), math.sin(b); z = R(r, .006, .02); k = m.add([(x-dy*w, y+dx*w, z), (x+dy*w, y-dx*w, z), (x+dx*l+dy*w, y+dy*l-dx*w, z+R(r, -.004, .012)), (x+dx*l-dy*w, y+dy*l+dx*w, z)]); u = r.random()*3; m.face((k, k+1, k+2, k+3), [(u, u), (u, u+.02), (u+l, u+.02), (u+l, u)], 'M_Straw', True)
    for i in range(9): m.ico((R(r, -.6, .6), R(r, -.6, .6), .002), R(r, .006, .014), 'M_Clay_Raw', .2)
@item('dung', 'Goods', 2)
def _(m, r, v): [m.ico((r.gauss(0, .085), r.gauss(0, .085), R(r, .015, .05)), R(r, .026, .038), 'M_Soil', .12, (1, 1, .85)) for _ in range(11)]

@item('throne', 'Landmark', 1)
def _(m, r, v):     # 可汗宝座: 弧顶雕花靠背 + 鎏金立柱 + 毡垫皮褥
    m.box((0, 0, .20), (2.3, 1.05, .30), 'M_Wood_Dark', cham=.06); m.box((0, -.53, .20), (2.2, .03, .24), 'M_WoodCarved', cham=.1); [m.beam((x, -.545, z), (x2, -.545, z), .03, .035, 'M_Gilt') for x, x2, z in ((-1.14, 1.14, .345), (-1.14, 1.14, .055))]
    [m.lathe([(.07, 0), (.085, .03), (.05, .06), (.075, .10)], 10, 'M_Gilt', (x, y, -.05)) for x in (-1.05, 1.05) for y in (-.43, .43)]
    P = [(-1.08, .30), (1.08, .30), (1.08, 1.30)]+[(1.08*math.cos(a), 1.30+.62*math.sin(a)*(1+.25*math.sin(a)**6)) for a in lin(.12, math.pi-.12, 17)]+[(-1.08, 1.30)]
    m.loft([[(x, y, z) for x, z in P] for y in (.55, .43)], 'M_WoodCarved', smooth=False); m.tube([(x, .42, z) for x, z in P[1:]], .035, 'M_Gilt', 7); m.lathe([(.05, 2.04), (.11, 2.10), (.12, 2.18), (.05, 2.27), (.02, 2.42), (.003, 2.52)], 12, 'M_Gilt', (0, .47, 0))
    for k in (-1, 1):
        m.lathe([(.05, .30), (.065, .36), (.042, .50), (.055, .74), (.075, .80), (.04, .86), (.055, .93), (.003, 1.0)], 12, 'M_Gilt', (k*1.06, -.44, 0)); m.beam((k*1.06, -.44, .74), (k*1.06, .46, .80), .09, .08, 'M_Wood_Dark'); m.box((k*1.06, 0, .54), (.05, .84, .34), 'M_WoodCarved', axis=1)
        m.cyl((k*.66, -.36, .55), (k*.66, .36, .55), .13, .13, 14, 'M_Kilim_2'); m.lathe([(.05, 1.32), (.09, 1.38), (.05, 1.46), (.02, 1.56), (.002, 1.66)], 10, 'M_Gilt', (k*1.08, .48, 0))
    m.blob((0, 0, .42), (.98, .47, .10), 'M_Shyrdak', 18, 8, .02, sq=3.4); m.blob((0, .30, .78), (.50, .13, .30), 'M_Kilim_0', 14, 8, .03, sq=3); f0 = len(m.f)
    m.sheet(lambda u, t: (-.42+.84*u+.05*math.sin(t*9), .42-.95*min(1, t/.62)-(.05 if t > .62 else 0)-.02*math.sin(u*7), .53 if t < .62 else .53-(t-.62)/.38*.50), 10, 14, 'M_Fur', (.8, 1.4), thick=.03); m.fuzz(f0, 2200, .05, 'M_Fur', .0026, .2)
@item('drape', 'Textiles', 1)
def _(m, r, v):     # 帐幔: 单位宽 5, 高 4.2
    for k in (-1, 1): m.sheet(lambda u, t: (k*(2.5-1.15*u*(1-.55*math.sin(math.pi*min(1, t*1.15))**2)), -.05-.07*math.sin(u*31)-.05*math.sin(u*13+t*3), 4.2-4.2*t), 40, 12, 'M_Cloth', (2.2, 4.2), thick=.012); m.tube([(k*(2.5-1.0*u), -.16-.02*math.sin(u*9), 1.9-.12*math.sin(u*3.1)) for u in lin(0, .55, 8)], .025, 'M_Fruit_Gold', 6)
    m.sheet(lambda u, t: (-2.55+5.1*u, -.25-.03*math.sin(u*40), 4.25-t*(.42+.30*abs(math.sin(u*math.pi*5)))), 80, 3, 'M_Band_Royal', (5, .6), thick=.01); m.cyl((-2.7, -.14, 4.28), (2.7, -.14, 4.28), .06, .045, 10, 'M_Gilt')
