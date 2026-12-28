"""室内构件：毡帐骨架与陈设、主堡火塘、灯具、家具。局部坐标与其他模块一致: 正面 -Y, 原点在地面/贴墙/吊点。"""
import math, random
import numpy as np
from .mesher import Mesher, V, unit
from .items_arch import ITEMS, item, R, planks, _pot, _bucket, _column, _sub, ring, studs
from .items_props import saddle, bow, arrows, shield, wheel, _pot
tau = math.tau; lin = np.linspace
def sub(n, v=0): return _sub(n, 11+v, v)
def put(m, n, loc, rz=0, sc=1., v=0): m.merge(sub(n, v), m.at(loc, rz, sc))
def flame(m, c, s=1.): m.lathe([(.004*s, 0), (.013*s, .012*s), (.011*s, .032*s), (.002*s, .062*s)], 7, 'M_Flame', c)
def rug(m, x, y, z, w, l, mat, rz=0): q = Mesher(3); q.sheet(lambda u, t: (-w/2+w*u, -l/2+l*t, .012+.004*math.sin(u*7+t*5)), 6, 9, mat, (1, 1) if 'Kilim' in mat else (w, l), thick=.012); m.merge(q, m.at((x, y, z), rz))
def fire(m, r, w, d, h, n):
    """一片火: 歪斜渐细的火舌"""
    for _ in range(n):
        x, y = R(r, -w, w), R(r, -d, d); k = 1-.55*abs(x/w)-.25*abs(y/d); H_ = h*k*R(r, .6, 1.15); q = H_*R(r, .11, .17); lx, ly, p = R(r, -.25, .25)*H_, R(r, -.2, .2)*H_, R(r, 0, 6)
        m.loft([[(x+lx*t*t+.10*H_*math.sin(t*5+p)*t+q*g*math.cos(a), y+ly*t*t+.10*H_*math.cos(t*4+p)*t+q*g*math.sin(a), .18+H_*t) for a in lin(0, tau, 7, endpoint=False)] for t, g in ((0, .55), (.16, .95), (.34, 1.), (.55, .72), (.78, .36), (1., .03))], 'M_Flame', caps=False)
# ------------------------------------------------------------------ 透光窗与开启的门扇
@item('win_small_open', 'Openings', 1)
def _(m, r, v):
    w, h = .55, 1.0
    for x in (-.15, 0, .15): m.beam((x, 0, .02), (x, 0, h), .035, .035, 'M_Iron', up=(0, 1, 0))
    m.beam((-w/2-.05, 0, h*.5), (w/2+.05, 0, h*.5), .035, .035, 'M_Iron')
@item('win_lat_open', 'Openings', 1)
def _(m, r, v):
    w, h = 1.0, 1.2; [m.beam((x, 0, .03), (x, 0, h-.03), .026, .03, 'M_Wood_Plank', up=(0, 1, 0)) for x in np.arange(-.42, .43, .14)]; [m.beam((-w/2, -.014, z), (w/2, -.014, z), .03, .026, 'M_Wood_Plank') for z in np.arange(.12, h, .14)]
@item('gate_leaf', 'Openings', 1)
def _(m, r, v):     # 主堡大门单扇, 铰链在 x=0
    planks(m, .01, 1.13, .02, 3.25, 0, .10, 'M_Wood_Door', r, w=.22)
    for z in (.4, 1.3, 2.2, 2.95): [m.beam((0, s*.075, z), (1.10, s*.075, z), .04, .12, 'M_Iron') for s in (-1, 1)]; studs(m, lin(.14, 1.02, 5), [z], -.10, .035, 'M_Bronze')
    ring(m, 1.0, -.10, 1.55, .08); m.cyl((0, 0, -.02), (0, 0, 3.3), .045, .045, 8, 'M_Iron')
@item('leaf_a', 'Openings', 1)
def _(m, r, v): planks(m, .01, .95, .03, 1.95, 0, .045, 'M_Wood_Plank', r, w=.19); [m.beam((.02, s*.035, z), (.93, s*.035, z), .03, .12, 'M_Wood_Beam') for z in (.4, 1.5) for s in (-1, 1)]; ring(m, .82, -.06, 1.0)
# ------------------------------------------------------------------ 火与灯
@item('tulga', 'Interior', 1)
def _(m, r, v):     # 图拉嘎: 四足三箍铁火撑 + 木框火塘 + 奶茶大锅
    [m.beam((-.52*c+.0, s*.52, .06), (.52*c, s*.52, .06), .09, .12, 'M_Wood_Dark') for c, s in ((1, 1), (1, -1))]; [m.beam((s*.52, -.52, .06), (s*.52, .52, .06), .09, .12, 'M_Wood_Dark') for s in (-1, 1)]
    m.poly([(-.48, -.48, .05), (.48, -.48, .05), (.48, .48, .05), (-.48, .48, .05)], 'M_Ash'); m.blob((0, 0, .08), (.24, .24, .07), 'M_Ember', 12, 5, .2); [m.cyl((.25*math.cos(a), .25*math.sin(a), .10), (.04*math.cos(a), .04*math.sin(a), .15), .03, .022, 6, 'M_Charcoal') for a in lin(.3, tau+.3, 5, endpoint=False)]; fire(m, r, .15, .15, .20, 11)
    for a in lin(math.pi/4, tau+math.pi/4, 4, endpoint=False): m.tube([(.33*math.cos(a), .33*math.sin(a), .05), (.27*math.cos(a), .27*math.sin(a), .25), (.30*math.cos(a), .30*math.sin(a), .47), (.33*math.cos(a), .33*math.sin(a), .52)], .013, 'M_Iron', 5)
    for z, q in ((.16, .295), (.30, .275), (.44, .295)): m.tube([(q*math.cos(a), q*math.sin(a), z) for a in lin(0, tau, 21)], .011, 'M_Iron', 5)
    m.lathe([(.05, .28), (.20, .34), (.30, .50), (.335, .60), (.36, .61), (.325, .60), (.27, .50), (.10, .37)], 18, 'M_Iron'); m.lathe([(.30, .555), (.01, .555)], 16, 'M_Milk', caps=False); m.cyl((.12, .05, .50), (.42, .26, .82), .010, .012, 6, 'M_Wood_New'); m.lathe([(.02, .48), (.05, .50), (.055, .53)], 9, 'M_Wood_New', (.10, .04, 0), caps=False)
@item('hearth_hall', 'Interior', 1)
def _(m, r, v):     # 长条石火塘
    for s in (-1, 1): m.box((0, s*.62, .17), (2.7, .20, .36), 'M_Stone_Dressed', cham=.12); m.box((s*1.25, 0, .17), (.20, 1.06, .36), 'M_Stone_Dressed', axis=1, cham=.12)
    m.poly([(-1.16, -.54, .12), (1.16, -.54, .12), (1.16, .54, .12), (-1.16, .54, .12)], 'M_Ash'); m.blob((0, 0, .15), (.95, .40, .11), 'M_Ember', 18, 6, .16)
    for i in range(11): x = R(r, -.85, .85); a = R(r, -.6, .6); m.cyl((x-.3*math.cos(a), -.24*math.sin(a)-.06, .20), (x+.3*math.cos(a), .24*math.sin(a)+.06, .26+R(r, 0, .1)), .05, .04, 7, 'M_Charcoal' if i % 3 else 'M_Log')
    fire(m, r, .80, .24, .50, 30)
    for x in (-1.0, 1.0): [m.tube([(x, s*.40, .10), (x, s*.34, .55), (x, 0, 1.02)], .018, 'M_Iron', 5) for s in (-1, 1)]
    m.cyl((-1.12, 0, 1.03), (1.12, 0, 1.03), .018, .018, 7, 'M_Iron'); [m.blob((x, 0, 1.0), (.20, .085, .085), 'M_Meat', 10, 6, .10) for x in (-.55, .52)]; m.tube([(0, 0, 1.03), (0, 0, .88)], .01, 'M_Iron', 4); m.lathe([(.04, .42), (.20, .48), (.27, .66), (.25, .80), (.285, .83), (.25, .83), (.21, .68)], 16, 'M_Copper'); m.lathe([(.235, .75), (.01, .75)], 14, 'M_Spice_Brown', caps=False)
def chan(m, r, D):  # 车轮吊灯: 原点=吊钩, 轮盘下垂 D
    q = Mesher(2); wheel(q, (0, 0, 0), .82, r, 10); m.merge(q, m.at((0, 0, -D), 0, 1, 90))
    for a in lin(0, tau, 4, endpoint=False): m.tube([(.76*math.cos(a), .76*math.sin(a), -D+.05), (.05*math.cos(a), .05*math.sin(a), -D*.24)], .010, 'M_Iron', 4)
    m.tube([(0, 0, 0), (0, 0, -D*.25)], .014, 'M_Iron', 5)
    for a in lin(.2, tau+.2, 8, endpoint=False): c = (.80*math.cos(a), .80*math.sin(a), -D+.05); m.lathe([(.018, 0), (.05, .02), (.06, .045), (.05, .045), (.02, .025)], 9, 'M_Bronze', c); m.lathe([(.045, .036), (.003, .038)], 8, 'M_Fruit_Gold', c, caps=False); flame(m, (c[0]+.03, c[1], c[2]+.04), 1.3)
@item('chandelier', 'Interior', 1)
def _(m, r, v): chan(m, r, 1.45)
@item('chandelier_low', 'Interior', 1)      # 短链款, 用在层高 3.4 m 的二层
def _(m, r, v): chan(m, r, .66)
@item('lampstand', 'Interior', 1)
def _(m, r, v):
    [m.tube([(.24*math.cos(a), .24*math.sin(a), 0), (.09*math.cos(a), .09*math.sin(a), .10), (0, 0, .20)], .016, 'M_Bronze', 5) for a in lin(.5, tau+.5, 3, endpoint=False)]; m.lathe([(.022, .16), (.035, .24), (.016, .32), (.016, .72), (.04, .76), (.016, .80), (.014, 1.26), (.05, 1.30)], 10, 'M_Bronze')
    for a in [None]+list(lin(0, tau, 3, endpoint=False)):
        c = (0, 0, 1.30) if a is None else (.20*math.cos(a), .20*math.sin(a), 1.12)
        if a is not None: m.tube([(0, 0, 1.0), (.12*math.cos(a), .12*math.sin(a), .99), c], .009, 'M_Bronze', 5)
        m.lathe([(.015, 0), (.055, .015), (.07, .045), (.058, .045), (.02, .02)], 10, 'M_Bronze', c); flame(m, (c[0]+.04, c[1], c[2]+.04), 1.4)
# ------------------------------------------------------------------ 家具
@item('bed', 'Interior', 2)
def _(m, r, v):     # 彩绘木榻 1.95×0.78, 背靠 +Y
    L, d = 1.95, .78; m.box((0, 0, .27), (L, d, .06), 'M_Wood_Plank'); m.box((0, -d/2+.02, .19), (L-.08, .035, .20), 'M_WoodPaint'); [m.box((x, -d/2-.004, .19), (.36, .02, .13), 'M_WoodCarved') for x in (-.68, -.23, .23, .68)]
    [m.beam((x, y, 0), (x, y, .52 if abs(x) > .5 else .3), .07, .07, 'M_WoodPaint', up=(0, 1, 0)) for x in (-L/2+.04, L/2-.04) for y in (-d/2+.04, d/2-.04)]; [m.box((k*(L/2-.02), 0, .42), (.03, d-.06, .20), 'M_WoodPaint', axis=1) for k in (-1, 1)]
    m.blob((0, 0, .36), (L/2-.05, d/2-.03, .07), 'M_Felt', 18, 6, .02, sq=4.5); m.sheet(lambda u, t: (-.62+1.25*u, .36-.80*min(1, t/.8), .445 if t < .8 else .445-(t-.8)*.95), 8, 12, f'M_Kilim_{(v*3+2) % 6}', (1, 1), thick=.02); m.cyl((-L/2+.16, -.28, .50), (-L/2+.16, .28, .50), .10, .10, 12, 'M_Kilim_0' if v else 'M_Kilim_4')
    if v: [m.blob((.62, .02, .47+.088*i), (.25, .29, .05), ['M_Kilim_1', 'M_FeltGrey', 'M_Kilim_5', 'M_Kilim_2'][i], 14, 6, .025, sq=3.6) for i in range(4)]
@item('avdar', 'Interior', 2)
def _(m, r, v):     # 彩绘衣箱
    m.box((0, 0, .32), (.86, .46, .50), 'M_WoodPaint', cham=.04); m.box((0, 0, .59), (.90, .50, .05), 'M_WoodPaint'); m.box((0, -.235, .32), (.62, .02, .32), 'M_WoodCarved'); [m.beam((-.36, -.245, z), (.36, -.245, z), .014, .02, 'M_Gilt') for z in (.14, .50)]; [m.beam((x, -.245, .14), (x, -.245, .50), .014, .02, 'M_Gilt', up=(0, 1, 0)) for x in (-.36, .36)]
    [m.beam((x, y, 0), (x, y, .08), .07, .07, 'M_Wood_Dark', up=(0, 1, 0)) for x in (-.36, .36) for y in (-.17, .17)]; m.box((0, -.25, .45), (.07, .02, .09), 'M_Bronze')
    if v: [m.blob((0, 0, .655+.08*i), (.36, .21, .045), ['M_Kilim_0', 'M_FeltGrey', 'M_Kilim_3', 'M_Kilim_5'][i], 16, 6, .02, sq=3.8) for i in range(4)]
    else: _pot(m, (-.24, 0, .615), .24, 'M_Copper', r); m.lathe([(.05, 0), (.075, .05), (.07, .055), (.03, .012)], 10, 'M_Bronze', (.22, .02, .615)); flame(m, (.24, .02, .66), 1.2)
def _tableware(m, r, z, w, d):
    m.lathe([(.16, 0), (.21, .025), (.20, .03), (.05, .012)], 14, 'M_Copper', (-w*.28, 0, z)); [m.lathe([(.075, .02+.028*i), (.088, .032+.028*i), (.07, .044+.028*i), (.01, .044+.028*i)], 10, 'M_Dough', (-w*.28, 0, z)) for i in range(4)]
    m.lathe([(.12, 0), (.17, .03), (.16, .035), (.04, .015)], 12, 'M_Wood_Plank', (w*.05, d*.12, z)); [m.blob((w*.05+R(r, -.06, .06), d*.12+R(r, -.05, .05), z+.05), (.055, .04, .035), 'M_Meat', 7, 5, .1) for _ in range(4)]; _pot(m, (w*.32, d*.1, z), .27, 'M_Copper', r)
    for i in range(5): x, y = R(r, -w*.42, w*.42), (-1 if i % 2 else 1)*d*.36; m.lathe([(.022, 0), (.045, .03), (.042, .045), (.034, .04)], 9, 'M_Wood_New' if i % 2 else 'M_Glaze_Cream', (x, y, z)); m.lathe([(.036, .036), (.002, .036)], 8, 'M_Milk', (x, y, z), caps=False)
@item('low_table', 'Interior', 2)
def _(m, r, v): w, d = (1.25, .72) if v else (.9, .6); m.box((0, 0, .29), (w, d, .045), 'M_Wood_Dark'); m.box((0, 0, .22), (w-.12, d-.12, .10), 'M_WoodCarved'); [m.tube([(x, y, .24), (x*1.06, y*1.08, .12), (x*1.0, y, 0)], .028, 'M_Wood_Dark', 6) for x in (-w/2+.1, w/2-.1) for y in (-d/2+.1, d/2-.1)]; _tableware(m, r, .315, w, d)
@item('long_table', 'Interior', 1)
def _(m, r, v):     # 大厅条案(坐褥高度)
    w, d = 2.9, .78; m.box((0, 0, .36), (w, d, .055), 'M_Wood_Plank'); [m.beam((x, s*.26, 0), (x, s*.26, .33), .09, .09, 'M_Wood_Dark', up=(0, 1, 0)) for x in (-1.25, 0, 1.25) for s in (-1, 1)]; [m.beam((-1.3, s*.26, .14), (1.3, s*.26, .14), .05, .06, 'M_Wood_Dark') for s in (-1, 1)]; m.sheet(lambda u, t: (-w/2+.35+(w-.7)*u, -.20+.40*t, .392), 14, 3, 'M_Kilim_1', (1, 1), thick=.008)
    for x in (-.85, .72): q = Mesher(4+int(x*9)); _tableware(q, r, .40, 1.15, .7); m.merge(q, m.at((x, 0, 0)))
@item('cushion', 'Interior', 3)
def _(m, r, v): m.blob((0, 0, .055), (.36, .36, .055), ['M_Shyrdak', 'M_Kilim_0', 'M_Kilim_4'][v], 14, 6, .02, sq=4)
@item('hall_seat', 'Interior', 1)
def _(m, r, v):     # 堡主座: 高背木椅 + 狼皮
    m.box((0, 0, .30), (1.35, .80, .12), 'M_Wood_Dark'); m.box((0, -.39, .20), (1.25, .03, .20), 'M_WoodCarved'); [m.beam((x, y, 0), (x, y, 1.0 if y < 0 else 1.75), .11, .11, 'M_Wood_Dark', up=(0, 1, 0)) for x in (-.66, .66) for y in (-.36, .36)]; m.box((0, .37, 1.02), (1.22, .06, 1.15), 'M_WoodCarved'); m.beam((-.80, .37, 1.70), (.80, .37, 1.70), .13, .16, 'M_Wood_Dark'); [m.beam((k*.66, -.42, .72), (k*.66, .36, .74), .11, .08, 'M_Wood_Dark') for k in (-1, 1)]
    [m.lathe([(.05, 0), (.075, .05), (.045, .10), (.02, .17), (.002, .24)], 9, 'M_Bronze', (x, .36, 1.76)) for x in (-.66, .66)]; m.blob((0, -.02, .40), (.58, .34, .06), 'M_Kilim_2', 14, 6, .02, sq=4); f0 = len(m.f); m.sheet(lambda u, t: (-.42+.84*u*(1-.15*math.sin(t*3.1)), .33-.72*max(0, min(1, (t-.40)/.38)), 1.62-1.13*min(1, t/.40) if t < .40 else .49 if t < .78 else .49-(t-.78)/.22*.40), 9, 18, 'M_WolfFur', (.8, 1.9), thick=.02); m.fuzz(f0, 3000, .045, 'M_WolfFur', .0026, .25)
@item('wolf_pelt', 'Interior', 1)
def _(m, r, v):     # 铺地狼皮
    P = [(-.16, -.62), (-.52, -.88), (-.62, -.74), (-.34, -.40), (-.36, .20), (-.64, .58), (-.52, .72), (-.20, .52), (-.05, .62), (-.04, 1.12), (.04, 1.12), (.05, .62), (.20, .52), (.52, .72), (.64, .58), (.36, .20), (.34, -.40), (.62, -.74), (.52, -.88), (.16, -.62)]; c = V(0, -.05, .035); f0 = len(m.f)
    for i in range(len(P)): a, b = P[i], P[(i+1) % len(P)]; m.poly([c, (*a, .018), (*b, .018)], 'M_WolfFur')
    m.blob((0, -.78, .07), (.13, .19, .085), 'M_WolfFur', 12, 7, .03); m.blob((0, -.96, .055), (.055, .10, .045), 'M_WolfFur', 9, 6, .02); [m.loft([[(k*.07+a*.04, -.70, .13), (k*.07-a*.04, -.70, .13), (k*.075, -.66, .13)] for a in (1, .2)][:1]+[[(k*.085, -.68, .24)]*3], 'M_WolfFur') for k in (-1, 1)]; m.fuzz(f0, 5200, .055, 'M_WolfFur', .0026, .3)
@item('shelf', 'Interior', 2)
def _(m, r, v):     # 贴墙搁架 1.6 宽
    for z in (1.05, 1.55): m.box((0, -.17, z), (1.6, .32, .04), 'M_Wood_Plank'); [m.beam((x, -.02, z-.22), (x, -.28, z-.02), .05, .05, 'M_Wood_Beam') for x in (-.65, .65)]
    for z in (1.07, 1.57):
        x = -.68
        while x < .7:
            if r.random() < (.75 if v == 0 else .25): _pot(m, (x, -.17, z), R(r, .14, .26), r.choice(['M_Terracotta', 'M_Copper', 'M_Glaze_Blue', 'M_Pot_Dark', 'M_Glaze_Cream']), r); x += .2
            else: [m.cyl((x+.05*(j % 2)+.02, -.30, z+.03+.045*(j//2)), (x+.05*(j % 2)+.02, -.04, z+.03+.045*(j//2)), .024, .024, 8, 'M_Canvas' if j % 2 else 'M_Hide') for j in range(5)]; x += .19
@item('map_table', 'Interior', 1)
def _(m, r, v):
    m.box((0, 0, .80), (2.2, 1.25, .07), 'M_Wood_Plank'); [m.beam((x, y, 0), (x, y, .78), .12, .12, 'M_Wood_Dark', up=(0, 1, 0)) for x in (-.95, .95) for y in (-.48, .48)]; [m.beam((-.95, y, .18), (.95, y, .18), .07, .08, 'M_Wood_Dark') for y in (-.48, .48)]; m.box((0, -.60, .70), (2.0, .03, .12), 'M_WoodCarved')
    m.sheet(lambda u, t: (-.88+1.76*u, -.50+1.0*t, .842+.02*(abs(2*u-1)**9)), 12, 4, 'M_Map', (1, 1), thick=.004)
    for i in range(11): x, y = R(r, -.7, .7), R(r, -.38, .38); m.lathe([(.024, 0), (.018, .01), (.010, .035), (.018, .05), (.002, .07)], 8, ['M_Spice_Red', 'M_Hair_Black', 'M_Gilt'][i % 3], (x, y, .85))
    m.lathe([(.05, 0), (.06, .02), (.025, .04), (.025, .06)], 9, 'M_Bronze', (.98, .42, .835)); m.cyl((.98, .42, .89), (.98, .42, 1.06), .018, .016, 8, 'M_Milk'); flame(m, (.98, .42, 1.06), 1.2); [m.cyl((-1.0, -.35+.07*i, .865), (-1.0, .05+.07*i, .865), .025, .025, 8, 'M_Hide') for i in range(3)]; m.lathe([(.03, 0), (.045, .03), (.03, .06), (.02, .06)], 8, 'M_Pot_Dark', (.85, -.45, .835)); m.cyl((.86, -.45, .86), (.93, -.40, 1.06), .003, .001, 4, 'M_Feather')
@item('sleep_mat', 'Interior', 2)
def _(m, r, v): m.blob((0, 0, .05), (.92, .36, .05), 'M_FeltGrey', 18, 6, .02, sq=5); m.sheet(lambda u, t: (-.30+1.18*u, -.38+.76*t, .115+.012*math.sin(u*11+t*6)), 9, 6, 'M_Kilim_3' if v else 'M_Kilim_5', (1, 1), thick=.02); m.blob((-.70, 0, .14), (.15, .28, .07), 'M_Leather' if v else 'M_Sack', 11, 6, .04, sq=3)
@item('loom', 'Interior', 1)
def _(m, r, v):     # 立式织机
    [m.beam((x, 0, 0), (x, .10, 1.75), .09, .09, 'M_Wood_Beam', up=(0, 1, 0)) for x in (-.72, .72)]; [m.beam((x, -.42, .04), (x, .42, .04), .09, .08, 'M_Wood_Beam') for x in (-.72, .72)]; [m.cyl((-.82, y, z), (.82, y, z), .045, .045, 10, 'M_Wood_Beam') for y, z in ((.02, .22), (.09, 1.66))]
    [m.tube([(x, .0, .24), (x, .055, 1.65)], .0025, 'M_White', 3) for x in lin(-.58, .58, 46)]; m.sheet(lambda u, t: (-.60+1.2*u, -.012+.03*t, .25+.66*t), 6, 6, 'M_Kilim_0', (1, .42), thick=.012); m.beam((-.62, -.02, .98), (.62, -.02, .98), .05, .03, 'M_Wood_New'); [m.blob((-.45+.22*i, -.33, .06), (.065, .065, .06), ['M_Spice_Red', 'M_Glaze_Blue_Cloth', 'M_Fruit_Gold', 'M_White', 'M_Spice_Brown'][i], 9, 6, .05) for i in range(5)]
@item('scales', 'Interior', 1)
def _(m, r, v):     # 商用天平
    m.box((0, 0, .80), (1.5, .8, .06), 'M_Wood_Plank'); [m.beam((x, y, 0), (x, y, .78), .08, .08, 'M_Wood_Beam', up=(0, 1, 0)) for x in (-.65, .65) for y in (-.3, .3)]; m.lathe([(.12, .83), (.10, .86), (.018, .90), (.016, 1.44), (.03, 1.47), (.003, 1.52)], 10, 'M_Bronze'); m.beam((-.40, 0, 1.43), (.40, 0, 1.40), .02, .03, 'M_Bronze')
    for x, z in ((-.40, 1.02), (.40, .98)): [m.tube([(x, 0, z+.41), (x+.12*math.cos(a), .12*math.sin(a), z)], .003, 'M_Bronze', 3) for a in lin(0, tau, 3, endpoint=False)]; m.lathe([(.13, 0), (.10, -.025), (.01, -.035)], 14, 'M_Bronze', (x, 0, z), caps=False)
    m.lathe([(.09, 0), (.05, .04), (.003, .06)], 10, 'M_Spice_Yellow', (-.40, 0, .99), caps=False); [m.lathe([(.03, 0), (.03, .05), (.01, .06)], 8, 'M_Bronze', (.55+.07*(i % 2), -.25+.08*i, .83)) for i in range(4)]; m.box((-.55, .1, .87), (.24, .34, .07), 'M_Leather')
@item('salt_slabs', 'Interior', 2)
def _(m, r, v):     # 码放的盐砖
    for k in range(4+v):
        for i in range(4):
            for j in range(2):
                if r.random() < .05*k: continue
                m.box((-.60+.40*i+R(r, -.02, .02), -.20+.40*j+R(r, -.02, .02), .08+.155*k), (.37, .37, .145), 'M_Salt', rz=R(r, -4, 4), cham=.14)
    [m.ico((R(r, -.8, .8), -.55+R(r, -.12, .1), .02), R(r, .025, .06), 'M_Salt', .2) for _ in range(12)]
@item('couch_khan', 'Interior', 1)
def _(m, r, v):     # 可汗卧榻: 宽榻 + 三级踏 + 矮围
    m.box((0, 0, .34), (3.5, 1.5, .34), 'M_Wood_Dark', cham=.05); m.box((0, -.76, .34), (3.3, .03, .27), 'M_WoodCarved'); [m.beam((-1.72, -.775, z), (1.72, -.775, z), .03, .035, 'M_Gilt') for z in (.20, .49)]; [m.box((0, -.98-.30*i, .165-.075*i), (1.5+.25*i, .32, .33-.15*i), 'M_WoodCarved', cham=.05) for i in range(2)]
    m.box((0, .70, .98), (3.4, .07, .95), 'M_WoodCarved'); m.tube([(-1.72, .69, .52), (-1.72, .69, 1.42), (-1.2, .69, 1.56), (0, .69, 1.68), (1.2, .69, 1.56), (1.72, .69, 1.42), (1.72, .69, .52)], .04, 'M_Gilt', 7); [m.box((k*1.71, .05, .72), (.07, 1.25, .44), 'M_WoodCarved', axis=1) for k in (-1, 1)]; [m.lathe([(.05, 0), (.08, .05), (.04, .10), (.05, .18), (.002, .30)], 10, 'M_Gilt', (k*1.71, -.62, .94)) for k in (-1, 1)]
    m.blob((0, -.05, .58), (1.60, .64, .09), 'M_Shyrdak', 22, 7, .015, sq=5); [m.blob((x, .46, .86), (.36, .13, .24), mt, 13, 7, .03, sq=3) for x, mt in ((-1.1, 'M_Kilim_0'), (-.37, 'M_Kilim_4'), (.37, 'M_Kilim_2'), (1.1, 'M_Kilim_3'))]; [m.cyl((k*1.42, -.50, .77), (k*1.42, .32, .77), .14, .14, 14, 'M_Kilim_5') for k in (-1, 1)]
    f0 = len(m.f); m.sheet(lambda u, t: (-.75+1.5*u+.06*math.sin(t*8), .30-1.12*min(1, t/.72), .685 if t < .72 else .685-(t-.72)/.28*.42), 14, 14, 'M_WolfFur', (1.5, 1.5), thick=.03); m.fuzz(f0, 4200, .055, 'M_WolfFur', .0028, .25)
@item('screen', 'Interior', 1)
def _(m, r, v):     # 三折雕花屏风
    for k, (x, a) in enumerate(((-.78, 24), (0, -10), (.78, 22))):
        q = Mesher(6+k); w, h = .84, 1.85; [q.beam((sx*w/2, 0, 0), (sx*w/2, 0, h), .05, .05, 'M_Wood_Dark', up=(0, 1, 0)) for sx in (-1, 1)]; [q.beam((-w/2, 0, z), (w/2, 0, z), .05, .05, 'M_Wood_Dark') for z in (.12, .72, h-.03)]; q.box((0, 0, .42), (w-.06, .025, .54), 'M_WoodCarved')
        [q.beam((x_, 0, .76), (x_, 0, h-.06), .018, .02, 'M_Wood_Plank', up=(0, 1, 0)) for x_ in np.arange(-.35, .36, .10)]; [q.beam((-w/2, -.006, z), (w/2, -.006, z), .02, .018, 'M_Wood_Plank') for z in np.arange(.84, h-.06, .10)]; m.merge(q, m.at((x, 0, 0), a))
@item('stable_rail', 'Interior', 1)
def _(m, r, v): [m.beam((x, 0, 0), (x, 0, 1.0), .09, .09, 'M_Wood_Dark', up=(0, 1, 0)) for x in (-1, 0, 1)]; [m.beam((-1.05, 0, z), (1.05, 0, z), .07, .08, 'M_Wood_Dark') for z in (.5, .98)]
# ------------------------------------------------------------------ 毡帐内部
def ger_inside(m, Rw, H, Rh, cr, da, kind, seed):
    """哈那(格栅墙)、乌尼(椽杆)、巴根(立柱)、火撑与陈设。门在 -Y, 上位(霍伊莫尔)在 +Y, 男左女右。"""
    r = random.Random(seed); lux = kind == 'royal'; d0 = -math.pi/2+da+.02; d1 = -math.pi/2-da+tau-.02; zf = .05; rl = Rw-.045
    P = [(rl*1.0*math.cos(a), rl*math.sin(a), zf) for a in lin(0, tau, 40, endpoint=False)]; m.poly(P, 'M_FeltGrey' if not lux else 'M_Wood_Plank'); m.sheet(lambda u, t: (rl*math.cos(d0+(d1-d0)*u), rl*math.sin(d0+(d1-d0)*u), zf-.35*t), 40, 1, 'M_FeltGrey')
    n = int(Rw*13); tw = H/Rw*1.02                                                        # 斜格栅墙
    for i in range(n):
        for s in (-1, 1):
            a = d0+(d1-d0)*(i+.5)/n; Q = []
            for t in lin(0, 1, 5):
                b = a+s*tw*(t-.5)
                if d0 <= b <= d1: Q.append(((rl-.012*s)*math.cos(b), (rl-.012*s)*math.sin(b), zf+.02+(H-zf-.05)*t))
            if len(Q) > 1: m.tube(Q, .0105 if not lux else .016, 'M_Wood_New', 4)
    n = int(Rw*19) if not lux else 84                                                      # 椽杆
    for i in range(n): a = tau*(i+.5)/n; m.beam((rl*math.cos(a), rl*math.sin(a), H-.03), ((cr+.02)*math.cos(a), (cr+.02)*math.sin(a), H+Rh-.02), .030 if not lux else .05, .030 if not lux else .055, 'M_WoodPaint', cham=.25)
    m.tube([(rl*math.cos(a), rl*math.sin(a), H-.04) for a in lin(d0, d1, 40)], .018, 'M_Rope', 5)
    C = lambda x, y, z=zf: (x, y, z+.012)
    if lux: return royal_inside(m, r, Rw, H, Rh, cr, da, zf)
    if Rw > 2.6: [(m.cyl((k*cr*.82, 0, zf), (k*cr*.82, 0, H+Rh-.02), .045, .04, 9, 'M_WoodPaint'), m.beam((k*cr*.82, -.30, H+Rh-.09), (k*cr*.82, .30, H+Rh-.09), .07, .09, 'M_WoodPaint'), m.lathe([(.07, 0), (.07, .05), (.05, .09)], 9, 'M_WoodCarved', (k*cr*.82, 0, zf))) for k in (-1, 1)]
    put(m, 'tulga', C(0, 0), 0, .92 if Rw > 2.2 else .72)
    if kind == 'white':
        rug(m, 0, 1.45, zf, 1.5, 2.3, 'M_Kilim_0' if seed % 2 else 'M_Kilim_3', 90); rug(m, -1.15, .1, zf+.006, 1.0, 1.7, 'M_Shyrdak'); rug(m, 1.15, .1, zf+.006, 1.0, 1.7, 'M_Shyrdak'); rug(m, 0, -1.55, zf, .95, 1.5, 'M_Kilim_4')
        put(m, 'bed', C(-2.02, .28), 90, .93, 0); put(m, 'bed', C(2.02, .28), -90, .93, 1); put(m, 'avdar', C(-.47, 2.30), 0, .94, 0); put(m, 'avdar', C(.47, 2.30), 0, .94, 1); put(m, 'low_table', C(0, 1.32), 0, .9); [put(m, 'cushion', C(x, y), a, 1, k) for k, (x, y, a) in enumerate(((-.72, 1.40, 8), (.74, 1.36, -6), (0, 1.86, 0)))]
        m.cyl((-1.55, -1.72, .62), (-1.02, -2.10, .62), .06, .06, 8, 'M_Log'); [m.beam((x, y, zf), (x*1.0, y, .60), .06, .06, 'M_Wood_Beam') for x, y in ((-1.50, -1.75), (-1.07, -2.06))]; saddle(m, (-1.28, -1.91, .60), 143, .82); put(m, 'milk', C(1.36, -1.72), 35, .95); put(m, 'jugs', C(1.95, -1.12), -40, .8); q = Mesher(1); bow(q, (0, 0, 0), r, .85); arrows(q, (.34, .02, -.45), r, 9); m.merge(q, m.at((-2.52, -.95, 1.12), 70))
    elif kind == 'felt':
        rug(m, 0, 1.2, zf, 1.35, 2.0, 'M_Kilim_2' if seed % 2 else 'M_Kilim_1', 90); rug(m, .95, .0, zf+.006, .9, 1.5, 'M_Shyrdak'); put(m, 'bed', C(1.66, .22), -90, .86, 0); put(m, 'avdar', C(0, 1.95), 0, .86, 1); put(m, 'low_table', C(0, 1.10), 0, .74); [put(m, 'cushion', C(x, 1.12), a, .9, k) for k, (x, a) in enumerate(((-.66, 5), (.64, -8)))]; put(m, 'sleep_mat', C(-1.55, .55), 84, .84, 1); put(m, 'sacks', C(-1.42, -1.12), 45, .72); put(m, 'milk', C(1.12, -1.42), 30, .85); saddle(m, (-1.78, -.42, .20), 100, .78)
    elif kind == 'small':
        rug(m, 0, .92, zf, 1.1, 1.6, 'M_Kilim_4' if seed % 2 else 'M_Kilim_5', 90); put(m, 'sleep_mat', C(-1.14, .16), 90, .82, 0); put(m, 'sleep_mat', C(1.14, .16), 90, .82, 1); put(m, 'avdar', C(0, 1.46), 0, .74, 0); put(m, 'jugs', C(1.05, -1.02), 0, .7); put(m, 'firewood', C(-1.02, -1.05), 42, .5)
    elif kind == 'cart':
        [rug(m, x, y, zf, 1.2, 2.0, k, a) for x, y, k, a in ((0, 1.2, 'M_Kilim_0', 90), (-1.0, 0, 'M_Kilim_2', 0), (1.0, 0, 'M_Kilim_2', 0))]; put(m, 'bed', C(-1.66, .22), 90, .88, 1); put(m, 'bed', C(1.66, .22), -90, .88, 0); [put(m, 'avdar', C(x, 1.93), 0, .8, i) for i, x in enumerate((-.38, .38))]; put(m, 'low_table', C(0, 1.12), 0, .74); put(m, 'lampstand', C(-1.0, -1.45), 0, .95); put(m, 'jugs', C(1.1, -1.42), 0, .7)
def royal_inside(m, r, Rw, H, Rh, cr, da, zf):
    """汗王大帐: 四根雕柱、丝绸帐衬、榻台、坐席、马奶酒案"""
    C = lambda x, y, z=zf: (x, y, z+.014); a0 = -math.pi/2+da*1.45; a1 = -math.pi/2-da*1.45+tau; N = 14
    for x in (-1.12, 1.12):
        for y in (-1.02, 1.12): _column(m, (x, y, zf), H+Rh-.62, .135, r); 
    [m.beam((-1.35, y, H+Rh-.18), (1.35, y, H+Rh-.18), .16, .18, 'M_WoodCarved') for y in (-1.02, 1.12)]; [m.beam((x, -1.3, H+Rh-.06), (x, 1.4, H+Rh-.06), .15, .14, 'M_WoodCarved') for x in (-1.12, 1.12)]
    for i in range(N):                                                                   # 帐衬: 丝绸与织毯相间
        b0, b1 = a0+(a1-a0)*i/N, a0+(a1-a0)*(i+1)/N; sk = i % 2 == 0; q = Rw-.16
        m.sheet(lambda u, t: ((q-.05*abs(math.sin(u*math.pi*(5 if sk else 1))))*math.cos(b0+(b1-b0)*u), (q-.05*abs(math.sin(u*math.pi*(5 if sk else 1))))*math.sin(b0+(b1-b0)*u), H-.18-(H-.42)*t), 16 if sk else 8, 6, 'M_Silk' if sk else f'M_Kilim_{(0, 2, 4, 3, 0, 2, 5)[i//2]}', (2.4, 2.4) if sk else (1, 1), thick=.01)
    m.sheet(lambda u, t: ((Rw-.24)*math.cos(a0+(a1-a0)*u), (Rw-.24)*math.sin(a0+(a1-a0)*u), H-.06-t*(.32+.10*abs(math.sin(u*math.pi*28)))), 168, 2, 'M_Band_Royal', (Rw*(a1-a0), .6), thick=.008)
    for x, y, w, l, k, a in ((0, -3.6, 1.7, 3.2, 0, 0), (0, 2.6, 1.9, 3.2, 2, 90), (-2.7, .2, 1.8, 3.2, 3, 0), (2.7, .2, 1.8, 3.2, 4, 0), (-4.35, .2, 1.5, 3.0, 0, 0), (4.35, .2, 1.5, 3.0, 2, 0), (-2.6, -2.9, 1.6, 2.7, 5, 20), (2.6, -2.9, 1.6, 2.7, 1, -20), (-3.0, 3.1, 1.5, 2.6, 4, -35), (3.0, 3.1, 1.5, 2.6, 0, 35)): rug(m, x, y, zf+.004*(k+1), w, l, f'M_Kilim_{k}', a)
    m.box((0, 4.45, zf+.13), (4.7, 2.5, .26), 'M_Wood_Dark', cham=.03); m.box((0, 3.19, zf+.13), (4.6, .03, .20), 'M_WoodCarved'); [m.beam((-2.35, 3.17, z), (2.35, 3.17, z), .03, .03, 'M_Gilt') for z in (zf+.05, zf+.22)]; rug(m, 0, 4.1, zf+.265, 1.5, 3.6, 'M_Shyrdak', 90); put(m, 'couch_khan', (0, 4.75, zf+.27), 0, .92); put(m, 'wolf_pelt', C(0, 2.35), 0, 1.05)
    put(m, 'hearth_hall', C(0, 0), 0, .74)
    for k in (-1, 1):
        for i, y in enumerate((-.95, .0, .95, 1.9)): put(m, 'cushion', C(k*3.35, y), k*8*i, 1.1, i % 3)
        put(m, 'long_table', C(k*2.62, .45), 90, .86); put(m, 'lampstand', C(k*1.95, 2.95), 40*k, 1.15); put(m, 'lampstand', C(k*2.0, -2.2), 0, 1.15); put(m, 'tug', C(k*2.75, 4.55), 0, .62)
        put(m, 'avdar', C(k*4.35, 2.95), -k*52, 1.05, 0); put(m, 'avdar', C(k*4.95, 2.05), -k*68, 1.05, 1)
    put(m, 'bed', C(5.25, .45), -90, 1.05, 1); put(m, 'bed', C(-5.25, .45), 90, 1.05, 0); put(m, 'armor', C(-4.9, -1.75), 70); put(m, 'armor', C(-4.35, -2.75), 55, 1, 1); q = Mesher(1); shield(q, (0, 0, 1.35), r, .34); bow(q, (.7, 0, 1.4), r, .95); m.merge(q, m.at((-5.35, -.95, 0), 80))
    m.box((3.9, -3.35, zf+.42), (1.9, .62, .06), 'M_Wood_Plank', rz=48); [m.beam((3.9+x*math.cos(.84), -3.35+x*math.sin(.84), zf), (3.9+x*math.cos(.84), -3.35+x*math.sin(.84), zf+.40), .10, .34, 'M_Wood_Dark', up=(1, 0, 0)) for x in (-.7, .7)]; put(m, 'jugs', (3.55, -3.75, zf+.45), 48, .85, 1); put(m, 'jugs', (4.25, -2.95, zf+.45), 48, .85, 2); put(m, 'milk', C(4.75, -2.15), 60, 1.1); put(m, 'milk', C(2.95, -4.35), 30, 1.1)
    q = Mesher(4); saddle(q, (0, 0, .62), 0, 1.); q.cyl((-.6, 0, .60), (.6, 0, .60), .07, .07, 8, 'M_Log'); [q.beam((x, 0, 0), (x, 0, .58), .09, .09, 'M_Wood_Beam', up=(0, 1, 0)) for x in (-.5, .5)]; m.merge(q, m.at(C(-3.45, -3.75), 135))
# ------------------------------------------------------------------ 民居: 开着的门(可走入)与室内陈设
def _leaf(m, x, y, ang, fn):
    """单扇门叶: fn 在铰链坐标系里画(门叶沿 +x), 绕铰链转 ang 度"""
    q = Mesher(7); fn(q); m.merge(q, m.at((x, y, 0), ang))
def _frame(m, w, h, t, d, mat):
    from .items_arch import frame
    frame(m, w, h, -.05, t, mat, d=d)
@item('door_a_open', 'Openings', 2)
def _(m, r, v):
    w, h = 1.0, 2.05; _frame(m, w, h-.1, .075, .14, 'M_Wood_Beam')
    def leaf(q): planks(q, 0, .83, .08, h-.14, 0, .04, 'M_Wood_Door' if v else 'M_Wood_Plank', r); [q.beam((.03, -.035, z), (.80, -.035, z), .03, .13, 'M_Wood_Beam') for z in (.42, 1.55)]; ring(q, .70, -.05, 1.05)
    _leaf(m, -w/2+.085, 0, 97, leaf)
@item('door_b_open', 'Openings', 2)
def _(m, r, v):
    w, h = 1.05, 2.1; _frame(m, w, h-.1, .075, .14, 'M_Wood_Dark'); a = w/2-.08
    for k in (-1, 1):
        def leaf(q):
            planks(q, 0, a-.01, .08, h-.14, 0, .035, 'M_WoodPaint', r, w=.3)
            for z0, z1 in ((.16, .72), (.82, 1.25), (1.35, h-.22)): q.box((a/2, -.030, (z0+z1)/2), (a-.13, .03, z1-z0), 'M_WoodPaint', cham=.25); (q.box((a/2, -.047, (z0+z1)/2), (a-.2, .015, z1-z0-.09), 'M_WoodCarved') if v else None)
        q = Mesher(7); leaf(q); m.merge(q, m.at((k*a, 0, 0), 94 if k < 0 else 86))
@item('door_dbl_open', 'Openings', 2)
def _(m, r, v):
    w, h = 1.7, 2.4; _frame(m, w, h-.12, .11, .2, 'M_Wood_Dark'); a = w/2-.12
    for k in (-1, 1):
        q = Mesher(7); planks(q, 0, a-.01, .09, h-.17, 0, .05, 'M_Wood_Door', r, w=.18)
        for z in (.35, 1.15, 1.95): q.beam((.02, -.04, z), (a-.03, -.04, z), .025, .07, 'M_Iron'); studs(q, np.linspace(.08, a-.09, 5), [z], -.05)
        ring(q, a-.13, -.06, 1.25, .07); m.merge(q, m.at((k*a, 0, 0), 96 if k < 0 else 84))
    if v: m.box((0, -.16, h-.02), (w+.3, .05, .2), 'M_WoodCarved')
@item('hearth_wall', 'Interior', 2)
def _(m, r, v):     # 靠墙土灶: 灶台 + 收分烟罩(高 2.7, 按层高缩放), 灶膛有火, 锅在灶口
    for s in (-1, 1): m.box((s*.44, -.34, .30), (.22, .68, .60), 'M_Adobe_Fine', cham=.12)
    m.box((0, -.08, .30), (.70, .16, .60), 'M_Smoke_Black'); m.box((0, -.34, .62), (1.12, .72, .10), 'M_Adobe_Fine', cham=.18); m.poly([(-.34, -.66, .03), (.34, -.66, .03), (.34, -.14, .03), (-.34, -.14, .03)], 'M_Ash'); m.blob((0, -.40, .05), (.24, .18, .06), 'M_Ember', 12, 5, .2)
    for i in range(4): a = R(r, -.7, .7); m.cyl((-.18*math.cos(a), -.42-.18*math.sin(a), .09+.02*i), (.18*math.cos(a), -.42+.18*math.sin(a), .11+.02*i), .032, .026, 6, 'M_Charcoal' if i % 2 else 'M_Log')
    q = Mesher(3); fire(q, r, .15, .10, .17, 9); m.merge(q, m.at((0, -.40, -.08)))
    L = [(.50, .62, 1.30), (.44, .50, 1.62), (.30, .34, 2.10), (.24, .28, 2.70)]
    m.loft([[(-w, 0, z), (w, 0, z), (w, -d, z), (-w, -d, z)] for w, d, z in L], 'M_Adobe_Fine', caps=False); m.loft([[(-w*.96, -.01, z), (-w*.96, -d*.95, z), (w*.96, -d*.95, z), (w*.96, -.01, z)] for w, d, z in L[:3]], 'M_Smoke_Black', caps=False)
    [m.box((s*.47, -.05, .98), (.10, .10, .66), 'M_Adobe_Fine') for s in (-1, 1)]; m.lathe([(.05, .66), (.17, .70), (.23, .82), (.22, .92), (.24, .94), (.21, .94), (.18, .84)], 15, 'M_Copper' if v else 'M_Iron', (-.12, -.36, 0)); m.lathe([(.20, .88), (.01, .88)], 13, 'M_Spice_Brown' if v else 'M_Milk', (-.12, -.36, 0), caps=False)
    _pot(m, (.33, -.32, .67), .22, 'M_Terracotta', r); m.cyl((.50, -.50, .69), (.18, -.52, .72), .012, .012, 6, 'M_Wood_New')
@item('juk', 'Interior', 3)
def _(m, r, v):     # 被褥垛: 衣箱上叠放的花毡与棉被
    m.box((0, 0, .22), (1.15, .50, .36), 'M_WoodPaint' if v != 1 else 'M_Wood_Plank', cham=.04); m.box((0, -.255, .22), (.90, .02, .22), 'M_WoodCarved'); [m.beam((x, y, 0), (x, y, .07), .07, .07, 'M_Wood_Dark', up=(0, 1, 0)) for x in (-.5, .5) for y in (-.18, .18)]
    M = ['M_Kilim_0', 'M_FeltGrey', 'M_Kilim_3', 'M_Shyrdak', 'M_Kilim_5', 'M_Kilim_1', 'M_Felt', 'M_Kilim_2']
    for i in range(5+v): m.blob((R(r, -.02, .02), 0, .455+.098*i), (.54-.012*i, .235, .056), M[(i+3*v) % 8], 18, 6, .02, sq=4.2)
@item('beshik', 'Interior', 1)
def _(m, r, v):     # 摇篮: 弯木摇脚 + 横梁 + 搭毯
    for y in (-.40, .40): m.tube([(x, y, .05+.35*x*x) for x in lin(-.34, .34, 9)], .024, 'M_WoodPaint', 7); [m.beam((s*.24, y, .06), (s*.20, y, .72), .04, .04, 'M_WoodPaint', up=(0, 1, 0)) for s in (-1, 1)]; m.beam((-.20, y, .72), (.20, y, .72), .04, .04, 'M_WoodPaint')
    m.beam((0, -.46, .74), (0, .46, .74), .045, .045, 'M_WoodPaint'); m.box((0, 0, .30), (.44, .80, .05), 'M_Wood_Plank'); [m.box((s*.215, 0, .38), (.02, .80, .14), 'M_WoodPaint', axis=1) for s in (-1, 1)]; m.blob((0, 0, .37), (.19, .37, .06), 'M_Felt', 12, 6, .02, sq=3.5)
    m.sheet(lambda u, t: ((-.27+.54*u)*(1+.05*math.sin(t*9)), -.10+.50*t, .765-.40*abs(2*u-1)**1.35), 12, 6, 'M_Kilim_4', (.8, .8), thick=.012)
@item('niche_ware', 'Interior', 4)
def _(m, r, v):     # 壁龛陈设: 0.5 宽 × 0.14 深
    if v == 0: [_pot(m, (x, -.02, 0), h, mt, r) for x, h, mt in ((-.13, .30, 'M_Glaze_Blue'), (.11, .22, 'M_Terracotta'))]
    if v == 1: [m.lathe([(.05, .02+.03*i), (.09, .045+.03*i), (.085, .05+.03*i), (.02, .03+.03*i)], 12, 'M_Glaze_Cream' if i % 2 else 'M_Glaze_Blue', (-.10, -.02, 0)) for i in range(4)]; _pot(m, (.12, -.02, 0), .27, 'M_Copper', r)
    if v == 2: [m.blob((0, -.01, .045+.075*i), (.19, .075, .042), ['M_Kilim_1', 'M_Silk', 'M_Kilim_4'][i], 12, 5, .02, sq=3.5) for i in range(3)]
    if v == 3: m.lathe([(.04, 0), (.06, .03), (.055, .04), (.02, .012)], 10, 'M_Bronze', (-.06, -.04, 0)); flame(m, (-.05, -.04, .04), 1.4); _pot(m, (.13, -.02, 0), .18, 'M_Pot_Dark', r)
@item('tool_board', 'Interior', 1)
def _(m, r, v):     # 工匠墙上的工具板 1.5 宽
    [m.box((0, -.02, z), (1.5, .04, .14), 'M_Wood_Plank') for z in (1.30, 1.75)]
    for i, x in enumerate(lin(-.64, .64, 7)):
        z = 1.72 if i % 2 else 1.78; L = .42+.05*(i % 3); m.cyl((x, -.06, z), (x+.02, -.07, z-L), .016, .014, 7, 'M_Wood_New')
        if i % 3 == 0: m.box((x, -.07, z-L), (.16, .05, .07), 'M_Iron')
        elif i % 3 == 1: m.box((x+.05, -.07, z-L+.03), (.13, .02, .11), 'M_Steel')
        else: m.box((x+.015, -.07, z-L-.09), (.05, .015, .22), 'M_Steel')
    m.tube([(.70+.07*math.cos(a), -.06, 1.22+.10*math.sin(a)) for a in lin(0, tau*2, 25)], .010, 'M_Rope', 4)
def _see(src):      # 去掉窗后黑板, 两面透光
    def f(m, r, v):
        box = m.box; m.box = lambda *a, **k: None if (len(a) > 2 and a[2] == 'M_Dark') else box(*a, **k)
        try: ITEMS[src][0](m, r, v)
        finally: del m.box
    return f
item('win_small_see', 'Openings', 1)(_see('win_small')); item('win_lat_see', 'Openings', 2)(_see('win_lat'))
# ------------------------------------------------------------------ 依考古与原版场景补充
@item('tandoor_sufa', 'Interior', 1)
def _(m, r, v):     # 砌在土炕里的馕坑(讹答剌民居): 坑口略高出炕面, 旁边搁一只锅
    m.lathe([(.40, 0), (.37, .07), (.31, .105), (.245, .11), (.225, .06), (.27, -.12), (.29, -.22)], 26, 'M_Adobe_Fine', caps=False); m.lathe([(.285, -.21), (.01, -.21)], 20, 'M_Ash', caps=False); m.blob((0, 0, -.19), (.20, .20, .05), 'M_Ember', 12, 5, .2)
    m.box((.02, .30, .16), (.62, .10, .32), 'M_Smoke_Black', cham=.2); [m.lathe([(.10, 0), (.135, .012), (.12, .035), (.03, .045)], 14, 'M_Dough', (-.42+.02*i, -.18, .012+.036*i)) for i in range(4)]; _pot(m, (.44, -.12, 0), .20, 'M_Iron', r)
@item('tashnau', 'Interior', 1)
def _(m, r, v):     # 馕坑前的砖铺渗水台, 中间有落水孔
    for i in range(5):
        for j in range(4):
            if (i, j) in ((2, 1), (2, 2)): continue
            m.box((-.48+.24*i, -.36+.24*j, .012), (.225, .225, .045), 'M_Brick_Loose', rz=R(r, -2, 2), cham=.12)
    m.lathe([(.12, .03), (.10, .035), (.085, .02), (.07, -.02)], 16, 'M_Terracotta', (0, 0, 0), caps=False); m.lathe([(.075, -.015), (.002, -.015)], 12, 'M_Dark', caps=False); _pot(m, (.40, .30, .035), .34, 'M_Terracotta', r)
@item('sofa_takht', 'Interior', 1)
def _(m, r, v):     # 软榻(原版图尔加、伊查穆尔大厅): 矮木榻 + 厚褥 + 一排靠枕
    m.box((0, 0, .20), (2.3, .92, .20), 'M_WoodCarved', cham=.04); [m.lathe([(.05, 0), (.06, .04), (.035, .10)], 9, 'M_Wood_Dark', (x, y, 0)) for x in (-1.05, 1.05) for y in (-.38, .38)]; m.blob((0, -.02, .37), (1.12, .44, .085), 'M_Shyrdak', 20, 7, .015, sq=5); m.box((0, .44, .55), (2.3, .06, .60), 'M_WoodCarved')
    [m.blob((x, .29, .60), (.27, .10, .20), mt, 12, 7, .03, sq=3) for x, mt in ((-.82, 'M_Kilim_0'), (-.27, 'M_Kilim_4'), (.28, 'M_Kilim_1'), (.83, 'M_Kilim_2'))]; [m.cyl((k*1.02, -.38, .53), (k*1.02, .20, .53), .10, .10, 12, 'M_Kilim_5') for k in (-1, 1)]
@item('round_table', 'Interior', 2)
def _(m, r, v):     # 圆桌: 0 矮桌(席地) 1 高桌(配凳); 果盘、壶、杯
    h = .72 if v else .34; m.lathe([(.62, h-.05), (.64, h-.02), (.62, h), (.01, h)], 28, 'M_Wood_Plank'); m.lathe([(.55, h-.11), (.55, h-.05)], 24, 'M_WoodCarved', caps=False); [m.beam((.42*math.cos(a), .42*math.sin(a), 0), (.36*math.cos(a), .36*math.sin(a), h-.06), .07, .07, 'M_Wood_Dark', up=(0, 0, 1) if False else (math.sin(a), -math.cos(a), 0)) for a in lin(.4, tau+.4, 4, endpoint=False)]
    m.lathe([(.07, 0), (.16, .035), (.22, .06), (.21, .065), (.05, .025)], 18, 'M_Copper', (0, 0, h)); [m.ico((R(r, -.12, .12), R(r, -.12, .12), h+.09+.03*(i % 3)), .038, ['M_Fruit_Red', 'M_Fruit_Green', 'M_Fruit_Gold'][i % 3], .06) for i in range(12)]
    [m.blob((.10+.018*(i % 5), -.15+.02*(i//5), h+.06+.012*(i % 3)), (.014, .014, .016), 'M_Glaze_Blue_Cloth', 6, 4) for i in range(16)]; _pot(m, (-.36, .20, h), .30, 'M_Copper', r); _pot(m, (.30, .34, h), .24, 'M_Glaze_Blue', r)
    for i in range(6): a = i*tau/6+.3; m.lathe([(.022, 0), (.045, .03), (.042, .055), (.034, .05)], 10, 'M_Wood_New' if i % 2 else 'M_Bronze', (.47*math.cos(a), .47*math.sin(a), h))
@item('chair_steppe', 'Interior', 2)
def _(m, r, v):     # 高背木椅(原版哈尔玛长桌); 1 = 圆木墩凳(原版伊查穆尔)
    if v: m.lathe([(.20, 0), (.215, .05), (.205, .40), (.21, .44), (.01, .445)], 14, 'M_Log', rj=.02); m.blob((0, 0, .46), (.20, .20, .035), 'M_Kilim_4', 12, 5, .02, sq=3); return
    [m.beam((x, y, 0), (x, y, .46 if y < 0 else 1.12), .055, .055, 'M_Wood_Dark', up=(0, 1, 0)) for x in (-.22, .22) for y in (-.21, .21)]; m.box((0, 0, .45), (.52, .50, .05), 'M_Wood_Plank'); [m.box((0, .21, z), (.42, .03, .15), 'M_WoodCarved') for z in (.72, .98)]; [m.beam((-.22, y, .20), (.22, y, .20), .035, .045, 'M_Wood_Dark') for y in (-.21, .21)]; m.blob((0, -.01, .50), (.22, .21, .04), 'M_Kilim_0', 12, 5, .02, sq=4)
@item('table_high', 'Interior', 1)
def _(m, r, v):     # 高脚长桌 3.0×0.95(原版哈尔玛九椅长桌)
    w, d = 3.0, .95; m.box((0, 0, .75), (w, d, .07), 'M_Wood_Plank'); [m.beam((x, y, 0), (x, y, .72), .11, .11, 'M_Wood_Dark', up=(0, 1, 0)) for x in (-1.3, 1.3) for y in (-.34, .34)]; [m.beam((x, -.34, .16), (x, .34, .16), .08, .08, 'M_Wood_Dark') for x in (-1.3, 1.3)]; m.beam((-1.3, 0, .16), (1.3, 0, .16), .08, .08, 'M_Wood_Dark'); m.sheet(lambda u, t: (-1.25+2.5*u, -.22+.44*t, .790), 14, 3, 'M_Kilim_5', (1, 1), thick=.008)
    for x in (-.90, 0., .88): q = Mesher(6+int(x*9)); _tableware(q, r, .795, 1.05, .82); m.merge(q, m.at((x, 0, 0)))
@item('post_house', 'Interior', 2)
def _(m, r, v):     # 民居内柱(高 2.7, 按层高缩放): 石础 + 木柱 + 托木
    m.lathe([(.17, 0), (.19, .05), (.16, .13), (.12, .16)], 14, 'M_Stone_Dressed'); m.cyl((0, 0, .14), (0, 0, 2.42), .105, .088, 12, 'M_Log' if v else 'M_Wood_Dark')
    if not v: [m.lathe([(.108, z), (.128, z+.03), (.108, z+.07)], 14, 'M_WoodCarved') for z in (.30, 2.18)]
    m.beam((-.46, 0, 2.50), (.46, 0, 2.50), .15, .14, 'M_WoodCarved' if not v else 'M_Wood_Beam'); m.beam((-.72, 0, 2.62), (.72, 0, 2.62), .15, .13, 'M_Wood_Beam')
