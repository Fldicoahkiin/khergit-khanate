"""统一材质库。土坯/夯土/石/木/毡/织物/金属/陶/水/地表。
约定: UV 以米为单位; 顶点色 wx = (贴地度, 贴顶度, 棱角磨损, 1); 物体颜色 Object Color 为整栋建筑的泥色/布色。"""
import bpy, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MEAN = dict(bark_brown_02=(.124,.101,.06),brown_leather=(.082,.027,.005),clay_block_wall=(.227,.133,.063),clay_floor_001=(.195,.116,.047),clay_plaster=(.169,.102,.045),dirt_floor=(.471,.262,.128),dirty_carpet=(.037,.03,.019),dry_ground_01=(.234,.196,.145),dry_ground_rocks=(.306,.178,.08),farm_soil=(.098,.051,.021),grass_path_2=(.279,.228,.133),medieval_wood=(.182,.146,.115),old_planks_02=(.123,.091,.064),old_stone_wall_02=(.24,.18,.122),patterned_clay_plaster=(.376,.283,.215),poly_wool_herringbone=(.192,.179,.165),rock_face_03=(.231,.144,.083),rocky_trail=(.295,.22,.148),rough_plaster_brick_02=(.231,.161,.094),rough_plaster_broken=(.325,.214,.103),rough_wood=(.15,.126,.099),rustic_stone_wall=(.187,.136,.075),rustic_stone_wall_02=(.251,.18,.111),stacked_stone_wall=(.118,.061,.031),stone_pathway=(.22,.15,.097),thatch_roof_angled=(.092,.083,.07),weathered_brown_planks=(.12,.073,.044),withered_grass=(.419,.298,.196),cobblestone_floor_08=(.299,.273,.229),rusty_metal_02=(.412,.288,.136))

def img(path, data=False):
    p = os.path.join(ROOT, 'textures', path); n = os.path.basename(path)
    im = bpy.data.images.get((n, None)) or bpy.data.images.load(p); im.name = n
    im.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return im

class NT:
    """节点速记"""
    def __init__(s, name, reset=True):
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name); s.m = m; m.use_nodes = True; s.t = m.node_tree; s.t.nodes.clear(); s.x = -200
        s.out = s.n('ShaderNodeOutputMaterial'); s._uv = None; s._pos = None
    def n(s, typ, **kw):
        nd = s.t.nodes.new(typ); s.x -= 35; nd.location = (s.x, -(len(s.t.nodes) % 9)*160)
        for k, v in kw.items(): setattr(nd, k, v)
        return nd
    def l(s, a, b): s.t.links.new(a, b)
    def set(s, sock, v):
        if v is None: return
        if hasattr(v, 'links') or isinstance(v, bpy.types.NodeSocket): s.l(v, sock)
        else:
            try: sock.default_value = v
            except Exception: sock.default_value = (*v, 1) if len(v) == 3 else v
    @property
    def uv(s): 
        if not s._uv: s._uv = s.n('ShaderNodeUVMap', uv_map='UVMap').outputs[0]
        return s._uv
    @property
    def pos(s):
        if not s._pos: s._pos = s.n('ShaderNodeNewGeometry').outputs['Position']
        return s._pos
    def map(s, v, sc=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
        nd = s.n('ShaderNodeMapping'); s.l(v, nd.inputs[0]); nd.inputs[1].default_value = loc; nd.inputs[2].default_value = rot; nd.inputs[3].default_value = sc if not isinstance(sc, (int, float)) else (sc,)*3; return nd.outputs[0]
    def tex(s, path, vec, data=False, ext='REPEAT'):
        nd = s.n('ShaderNodeTexImage'); nd.image = img(path, data); nd.extension = ext; s.l(vec, nd.inputs[0]); return nd.outputs[0]
    def noise(s, vec, scale=1., detail=4., rough=.55, dist=0.): 
        nd = s.n('ShaderNodeTexNoise'); s.l(vec, nd.inputs['Vector']); nd.inputs['Scale'].default_value = scale; nd.inputs['Detail'].default_value = detail; nd.inputs['Roughness'].default_value = rough; nd.inputs['Distortion'].default_value = dist; return nd.outputs[0]
    def math(s, op, a, b=0., c=0., clamp=False):
        nd = s.n('ShaderNodeMath', operation=op, use_clamp=clamp); s.set(nd.inputs[0], a); s.set(nd.inputs[1], b); 
        if op in ('MULTIPLY_ADD', 'SMOOTH_MIN'): s.set(nd.inputs[2], c)
        return nd.outputs[0]
    def ramp(s, v, a, b, lo=0., hi=1., smooth=True):
        nd = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'); s.set(nd.inputs[0], v); nd.inputs[1].default_value = a; nd.inputs[2].default_value = b; nd.inputs[3].default_value = lo; nd.inputs[4].default_value = hi; return nd.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        nd = s.n('ShaderNodeMix', data_type='RGBA', blend_type=mode); s.set(nd.inputs[0], f); s.set(nd.inputs[6], a); s.set(nd.inputs[7], b); return nd.outputs[2]
    def fmix(s, f, a, b):
        nd = s.n('ShaderNodeMix', data_type='FLOAT'); s.set(nd.inputs[0], f); s.set(nd.inputs[2], a); s.set(nd.inputs[3], b); return nd.outputs[0]
    def mul(s, a, b): return s.mix(1., a, b, 'MULTIPLY')
    def sep(s, c): nd = s.n('ShaderNodeSeparateColor'); s.l(c, nd.inputs[0]); return nd.outputs
    def wx(s): nd = s.n('ShaderNodeVertexColor', layer_name='wx'); return s.sep(nd.outputs[0])
    def obj(s): nd = s.n('ShaderNodeObjectInfo'); return nd.outputs
    def norm_tex(s, name, vec): return s.mul(s.tex(f'{name}/{name}_diff.jpg', vec), tuple(min(42, .20/x) for x in (MEAN[name][0], MEAN[name][1], MEAN[name][2])))   # 归一到 .20 灰, 由 tint 定色
    def nmap(s, col, st=1.): nd = s.n('ShaderNodeNormalMap', uv_map='UVMap'); s.set(nd.inputs[0], st); s.l(col, nd.inputs[1]); return nd.outputs[0]
    def bump(s, h, st=.3, dist=.02, nrm=None): nd = s.n('ShaderNodeBump'); s.set(nd.inputs['Strength'], st); nd.inputs['Distance'].default_value = dist; s.l(h, nd.inputs['Height']); s.set(nd.inputs['Normal'], nrm); return nd.outputs[0]
    def bsdf(s, col, rough=.9, nrm=None, metal=0., spec=.25, **kw):
        nd = s.n('ShaderNodeBsdfPrincipled'); s.set(nd.inputs['Base Color'], col); s.set(nd.inputs['Roughness'], rough); s.set(nd.inputs['Metallic'], metal); s.set(nd.inputs['Normal'], nrm); s.set(nd.inputs['Specular IOR Level'], spec)
        for k, v in kw.items(): s.set(nd.inputs[k], v)
        return nd.outputs[0]
    def done(s, sh, haze=False):
        if haze: sh = s.haze(sh)
        s.l(sh, s.out.inputs[0]); s.m.diffuse_color = (.6, .5, .4, 1); return s.m
    def haze(s, sh, near=420., far=7800., col=(.60, .69, .82), top=.84):
        """空气透视: 只对相机光线按距离混入天光色"""
        cd = s.n('ShaderNodeCameraData').outputs['View Distance']; f = s.math('SUBTRACT', 1., s.math('EXPONENT', s.math('MULTIPLY', s.math('MAXIMUM', s.math('SUBTRACT', cd, near), 0.), -1.8/far))); f = s.math('MULTIPLY', f, top)
        f = s.math('MULTIPLY', f, s.n('ShaderNodeLightPath').outputs['Is Camera Ray']); e = s.n('ShaderNodeEmission'); g = s.n('ShaderNodeValue'); g.name = g.label = 'HazeStrength'; g.outputs[0].default_value = .55; e.inputs[0].default_value = (*col, 1); s.l(g.outputs[0], e.inputs[1]); mx = s.n('ShaderNodeMixShader'); s.l(f, mx.inputs[0]); s.l(sh, mx.inputs[1]); s.l(e.outputs[0], mx.inputs[2]); return mx.outputs[0]

REG = {}
def reg(name):
    def d(f): REG[name] = f; return f
    return d
def get(name):
    m = bpy.data.materials.get(name)
    if m: return m
    if name in REG: return REG[name](name)
    base, _, arg = name.partition(':')
    if base in REG: return REG[base](name, arg)
    raise KeyError(name)

DUST = (.30, .215, .135)
def adobe(name, plaster='rough_plaster_broken', second='patterned_clay_plaster', brick='clay_block_wall', expo=.0, fixed=None, rammed=False, stone=False):
    s = NT(name); wx = s.wx(); uv = s.uv; pos = s.pos; ob = s.obj()
    tint = fixed or ob['Color']; big = s.noise(pos, .22, 3); mid = s.noise(pos, .9, 5, .62); fine = s.noise(pos, 7., 3)
    a = s.norm_tex(plaster, s.map(uv, 1/2.7)); b = s.norm_tex(second, s.map(uv, 1/3.6, rot=(0, 0, .35))); k = s.ramp(big, .42, .6); pl = s.mix(k, a, b)
    pl = s.mul(s.mul(pl, (4.6, 4.6, 4.6)), tint)                                                       # .20*4.6≈.92 → tint
    pl = s.mul(pl, s.mix(s.ramp(mid, .3, .72), (.80, .77, .73), (1.12, 1.10, 1.07)))                   # 大块色差
    br = s.mul(s.mul(s.norm_tex(brick, s.map(uv, 1/1.9)), (4.2, 3.7, 3.25)), tint)                          # 裸露砖/夯层, 偏红偏深
    e = s.math('ADD', s.math('ADD', s.math('MULTIPLY', wx[0], .30), s.math('MULTIPLY', wx[2], .16)), s.math('MULTIPLY', wx[1], .09)); rnd = s.math('MULTIPLY', ob['Random'], .10)
    m0 = s.math('ADD', s.math('ADD', s.math('MULTIPLY', s.noise(pos, .55, 6, .66, .6), 1.), e), s.math('ADD', rnd, expo-.80)); mk = s.ramp(m0, .0, .035); rim = s.math('SUBTRACT', s.ramp(m0, -.045, .0), mk)
    col = s.mix(mk, s.mul(pl, s.mix(rim, (1, 1, 1), (.72, .68, .63))), br)
    # 雨水冲刷: 竖向拉伸噪声, 自檐口向下
    st = s.noise(s.map(uv, (2.6, .10, 1)), 1., 4, .6); stk = s.math('MULTIPLY', s.ramp(st, .46, .80), s.ramp(wx[1], .0, .95)); col = s.mix(s.math('MULTIPLY', stk, .50), col, s.mul(col, (.60, .54, .48)))
    # 墙根返潮与积尘
    bs = s.math('MULTIPLY', s.ramp(s.math('ADD', wx[0], s.math('MULTIPLY', mid, .55)), .62, 1.25), .80); col = s.mix(bs, col, s.mix(s.ramp(fine, .35, .65), (.165, .115, .072), DUST))
    col = s.mix(s.math('MULTIPLY', s.ramp(wx[2], .35, 1.), .22), col, s.mul(tint, (1.12, 1.10, 1.06)))
    n1 = s.mix(k, s.tex(f'{plaster}/{plaster}_nor.jpg', s.map(uv, 1/2.7), True), s.mix(.55, s.tex(f'{second}/{second}_nor.jpg', s.map(uv, 1/3.6, rot=(0, 0, .35)), True), (.5, .5, 1, 1))); n2 = s.tex(f'{brick}/{brick}_nor.jpg', s.map(uv, 1/1.9), True)
    nm = s.nmap(s.mix(mk, n1, n2), 1.0); h = s.math('SUBTRACT', s.math('MULTIPLY', s.noise(pos, 3.2, 5, .6), .5), mk); nm = s.bump(h, .55, .035, nm)
    return s.done(s.bsdf(col, .93, nm, spec=.12), haze=True)
@reg('M_Adobe')
def _(n): return adobe(n)
@reg('M_Adobe_Fine')      # 贵族/汗宫: 细泥抹面, 剥落少
def _(n): return adobe(n, 'clay_plaster', 'patterned_clay_plaster', 'clay_block_wall', -.14)
@reg('M_Rammed')          # 夯土城墙: 水平夯层
def _(n): return adobe(n, 'old_stone_wall_02', 'rough_plaster_brick_02', 'clay_block_wall', -.02, (.345, .236, .143, 1))
@reg('M_Inner')           # 室内抹灰
def _(n):
    s = NT(n); c = s.mul(s.norm_tex('patterned_clay_plaster', s.map(s.uv, 1/3.)), (2.9, 2.35, 1.75)); return s.done(s.bsdf(s.mix(s.ramp(s.noise(s.pos, .8), .4, .7), c, s.mul(c, (.62, .56, .5))), .95, s.nmap(s.tex('patterned_clay_plaster/patterned_clay_plaster_nor.jpg', s.map(s.uv, 1/3.), True), .42), spec=.1))
@reg('M_RoofMud')         # 泥顶: 干裂 + 麦秸
def _(n):
    s = NT(n); u = s.uv; ob = s.obj(); a = s.mul(s.norm_tex('dry_ground_01', s.map(u, 1/2.8)), (4.3, 4.2, 4.0)); b = s.mul(s.norm_tex('dirt_floor', s.map(u, 1/3.4)), (4.6, 4.5, 4.4)); k = s.ramp(s.noise(s.pos, .5, 4), .4, .62)
    t = s.mix(.45, ob['Color'], (.33, .245, .16)); c = s.mul(s.mix(k, a, b), t); c = s.mix(s.math('MULTIPLY', s.ramp(s.noise(s.pos, .16, 3), .5, .7), .5), c, s.mul(c, (.62, .55, .48)))
    return s.done(s.bsdf(c, .96, s.nmap(s.mix(k, s.tex('dry_ground_01/dry_ground_01_nor.jpg', s.map(u, 1/2.8), True), s.tex('dirt_floor/dirt_floor_nor.jpg', s.map(u, 1/3.4), True)), .9), spec=.1), True)
def simple(name, t, size, tint, rough=.88, nst=1., metal=0., spec=.25, objc=0., var=.35, haze=False, rot=0, **kw):
    s = NT(name); u = s.map(s.uv, 1/size, rot=(0, 0, rot)); c = s.mul(s.norm_tex(t, u), tuple(x*5 for x in tint)); 
    if objc: c = s.mix(objc, c, s.mul(c, s.obj()['Color']))
    if var: c = s.mul(c, s.mix(s.ramp(s.noise(s.pos, 1.1, 3), .32, .7), (1-var,)*3, (1+var*.4,)*3))
    return s.done(s.bsdf(c, rough, s.nmap(s.tex(f'{t}/{t}_nor.jpg', u, True), nst), metal, spec, **kw), haze)
def S(name, *a, **k): REG[name] = lambda n: simple(n, *a, **k)
S('M_Stone_Base', 'rustic_stone_wall', 2.4, (.27, .21, .15), haze=True); S('M_Stone_Rubble', 'stacked_stone_wall', 2.0, (.25, .20, .145)); S('M_Stone_Dressed', 'rustic_stone_wall_02', 2.2, (.31, .25, .18)); S('M_Flagstone', 'stone_pathway', 2.0, (.27, .215, .155)); S('M_Rock', 'rock_face_03', 3., (.34, .29, .235), haze=True)
S('M_Wood_Plank', 'weathered_brown_planks', 1.4, (.235, .165, .115), objc=0.); S('M_Wood_Grey', 'old_planks_02', 1.4, (.215, .17, .125)); S('M_Wood_Beam', 'rough_wood', 1.1, (.225, .165, .118)); S('M_Wood_Dark', 'rough_wood', 1.1, (.115, .078, .055)); S('M_Wood_New', 'old_planks_02', 1.3, (.36, .245, .14)); S('M_Wood_Door', 'medieval_wood', 1.5, (.20, .135, .09)); S('M_Log', 'rough_wood', .8, (.235, .172, .115)); S('M_Bark', 'bark_brown_02', 1.2, (.23, .185, .14))
S('M_Leather', 'brown_leather', .8, (.20, .095, .050), .62, spec=.4); S('M_Leather_Dark', 'brown_leather', .8, (.095, .052, .034), .55, spec=.45); S('M_Hide', 'brown_leather', 1.4, (.46, .34, .23), .85); S('M_Fur', 'dirty_carpet', .5, (.27, .185, .12), .98, 1.6, spec=.05, objc=.8); S('M_Straw', 'thatch_roof_angled', .5, (.47, .335, .145), .95); S('M_Reed', 'thatch_roof_angled', 1.0, (.31, .24, .135), .95); S('M_Sack', 'poly_wool_herringbone', .25, (.34, .25, .15), .96, 1.4, spec=.08); S('M_Rope', 'poly_wool_herringbone', .12, (.40, .31, .20), .96); S('M_Charcoal', 'dirt_floor', .5, (.028, .026, .025), .95); S('M_Clay_Raw', 'clay_floor_001', .9, (.32, .22, .14), .9); S('M_Brick_Loose', 'clay_block_wall', 1.2, (.34, .225, .14), .95); S('M_Soil', 'farm_soil', 1.6, (.20, .14, .095), .97)
@reg('M_WoodPaint')       # 漆木: 随物体色, 磨损露底
def _(n):
    s = NT(n); u = s.map(s.uv, 1/1.4); w = s.mul(s.norm_tex('old_planks_02', u), (1.25, .95, .70)); p = s.mul(s.mul(s.norm_tex('old_planks_02', u), (4.6, 4.6, 4.6)), s.obj()['Color']); k = s.ramp(s.math('ADD', s.noise(s.map(s.uv, (3, 14, 1)), 1., 5, .65), s.math('MULTIPLY', s.noise(s.pos, 1.3), .3)), .60, .72)
    return s.done(s.bsdf(s.mix(k, p, w), .78, s.nmap(s.tex('old_planks_02/old_planks_02_nor.jpg', u, True), 1.1)))
@reg('M_WoodCarved')      # 雕花木
def _(n):
    s = NT(n); u = s.map(s.uv, 1/.55); h = s.tex('patterns/carve_h.png', u, True); c = s.mul(s.norm_tex('rough_wood', s.map(s.uv, 1/.9)), (1.25, .82, .52)); c = s.mix(s.ramp(h, .2, .75), s.mul(c, (.38, .33, .30)), s.mul(c, (1.25, 1.2, 1.1)))
    return s.done(s.bsdf(c, .66, s.bump(h, .9, .012, s.nmap(s.tex('rough_wood/rough_wood_nor.jpg', s.map(s.uv, 1/.9), True), .5)), spec=.35))
def cloth(name, size, base=None, objc=True, transl=.25, bumpy=1.2, rough=.95, dirt=.4):
    s = NT(name); u = s.map(s.uv, 1/size); c = s.norm_tex('poly_wool_herringbone', u); col = s.obj()['Color'] if objc else (*base, 1); c = s.mul(s.mul(c, (4.7, 4.7, 4.7)), col); c = s.mix(s.math('MULTIPLY', s.ramp(s.noise(s.pos, 1.4, 5, .62), .42, .72), dirt), c, s.mul(c, (.62, .53, .42)))
    c = s.mul(c, s.mix(s.ramp(s.noise(s.map(s.uv, (5, .4, 1)), 1., 3), .35, .65), (.90, .89, .87), (1.06, 1.06, 1.05)))
    b = s.bsdf(c, rough, s.nmap(s.tex('poly_wool_herringbone/poly_wool_herringbone_nor.jpg', u, True), bumpy), spec=.06)
    if transl: t = s.n('ShaderNodeBsdfTranslucent'); s.l(c, t.inputs[0]); mx = s.n('ShaderNodeMixShader'); mx.inputs[0].default_value = transl; s.l(b, mx.inputs[1]); s.l(t.outputs[0], mx.inputs[2]); b = mx.outputs[0]
    return s.done(b)
REG['M_Cloth'] = lambda n: cloth(n, .35); REG['M_Canvas'] = lambda n: cloth(n, .35, (.56, .48, .365), False, .28); REG['M_Felt'] = lambda n: cloth(n, .22, (.47, .425, .35), False, 0, 1.8, .99, .85); REG['M_FeltGrey'] = lambda n: cloth(n, .22, (.36, .305, .245), False, 0, 1.8, .99, .8); REG['M_FeltObj'] = lambda n: cloth(n, .22, None, True, 0, 1.8, .99, .5)
def pattern(name, f, size=None, rep=False, transl=.15):
    """size=None: UV 0-1 直贴; 否则按米平铺"""
    s = NT(name); u = s.uv if size is None else s.map(s.uv, tuple(1/x for x in size)+(1,)); c = s.tex(f'patterns/{f}.png', u); c = s.mul(c, s.mix(s.ramp(s.noise(s.pos, 1.2, 4), .35, .7), (.74, .70, .66), (1.04, 1.03, 1.02))); w = s.map(s.uv, 9 if size is None else 5)
    b = s.bsdf(c, .97, s.nmap(s.tex('poly_wool_herringbone/poly_wool_herringbone_nor.jpg', w, True), 1.), spec=.05)
    if transl: t = s.n('ShaderNodeBsdfTranslucent'); s.l(c, t.inputs[0]); mx = s.n('ShaderNodeMixShader'); mx.inputs[0].default_value = transl; s.l(b, mx.inputs[1]); s.l(t.outputs[0], mx.inputs[2]); b = mx.outputs[0]
    return s.done(b)
for i in range(6): REG[f'M_Kilim_{i}'] = lambda n, i=i: pattern(n, f'kilim_{i}', transl=.05)
for i in range(3): REG[f'M_Banner_{i}'] = lambda n, i=i: pattern(n, f'banner_{i}', transl=.3)
REG['M_Band_Felt'] = lambda n: pattern(n, 'band_felt', (2.4, .6), transl=0); REG['M_Band_Royal'] = lambda n: pattern(n, 'band_royal', (2.4, .6), transl=0); REG['M_Band_Red'] = lambda n: pattern(n, 'band_red', (2.0, .5), transl=0); REG['M_Shyrdak'] = lambda n: pattern(n, 'shyrdak', (2, 2), transl=0)
def metal(name, col, rough, rust=.0, m=1.):
    s = NT(name); k = s.ramp(s.noise(s.pos, 9., 5, .7), .62-rust*.5, .78-rust*.4); c = s.mix(k, (*col, 1), s.mul(s.norm_tex('rusty_metal_02', s.map(s.uv, 1/.6)), (1.35, .62, .30))); return s.done(s.bsdf(c, s.fmix(k, rough, .92), s.bump(s.noise(s.pos, 40., 3), .15, .003), s.fmix(k, m, .1), .5))
REG['M_Iron'] = lambda n: metal(n, (.21, .205, .20), .48, .35); REG['M_Steel'] = lambda n: metal(n, (.52, .52, .51), .32, .05); REG['M_Bronze'] = lambda n: metal(n, (.55, .33, .13), .36, .0); REG['M_Copper'] = lambda n: metal(n, (.62, .27, .14), .34, .0); REG['M_Gilt'] = lambda n: metal(n, (.86, .58, .20), .26, .0)
def ceram(name, col, rough, objc=False, spot=.3):
    s = NT(name); c = s.obj()['Color'] if objc else (*col, 1); k = s.ramp(s.noise(s.pos, 6., 5, .65), .35, .7); return s.done(s.bsdf(s.mix(s.math('MULTIPLY', k, spot), c, s.mul(c, (.48, .42, .38))), rough, s.bump(s.noise(s.pos, 22., 3), .2, .004), spec=.4))
REG['M_Terracotta'] = lambda n: ceram(n, (.44, .225, .125), .82); REG['M_Pot_Dark'] = lambda n: ceram(n, (.17, .11, .08), .75); REG['M_Glaze_Blue'] = lambda n: ceram(n, (.045, .22, .27), .16); REG['M_Glaze_Cream'] = lambda n: ceram(n, (.62, .53, .38), .2)
def flat(name, col, rough=.95, b=0.): 
    s = NT(name); c = s.mul((*col, 1), s.mix(s.ramp(s.noise(s.pos, 14., 4), .3, .7), (.72, .70, .68), (1.12, 1.1, 1.08))); return s.done(s.bsdf(c, rough, s.bump(s.noise(s.pos, 38., 4), .6, .01), spec=.15))
for nm, c in dict(M_Spice_Red=(.44, .07, .03), M_Spice_Yellow=(.62, .36, .04), M_Spice_Brown=(.24, .115, .05), M_Spice_Green=(.20, .22, .07), M_Grain=(.60, .43, .21), M_Salt=(.80, .77, .72), M_Dough=(.55, .34, .16), M_Ash=(.33, .31, .29), M_Milk=(.83, .80, .72), M_Fruit_Red=(.42, .05, .04), M_Fruit_Gold=(.66, .36, .06), M_Fruit_Green=(.24, .30, .07), M_White=(.75, .72, .66), M_Hair_Black=(.018, .014, .012), M_Dark=(.012, .010, .009), M_Hoof=(.10, .075, .055), M_Skin_Sheep=(.10, .08, .07), M_Meat=(.27, .07, .045), M_Feather=(.66, .62, .55), M_Glaze_Blue_Cloth=(.05, .16, .34)).items(): REG[nm] = lambda n, c=c: flat(n, c)
@reg('M_Silk')
def _(n): s = NT(n); c = s.obj()['Color']; return s.done(s.bsdf(c, .34, s.bump(s.noise(s.map(s.uv, (3, 40, 1)), 1., 3), .2, .01), spec=.6, **{'Sheen Weight': .5}))
@reg('M_Wool_Sheep')
def _(n): s = NT(n); c = s.mix(s.ramp(s.noise(s.pos, 5., 4), .3, .7), (.40, .34, .26, 1), (.74, .68, .56, 1)); v = s.n('ShaderNodeTexVoronoi'); s.l(s.pos, v.inputs['Vector']); v.inputs['Scale'].default_value = 26; return s.done(s.bsdf(s.mul(c, s.obj()['Color']), .99, s.bump(v.outputs[0], 1., .03), spec=.02))
@reg('M_Horse')           # 马毛: wx.r=深色点(四肢/口鼻/鬃尾) wx.g=腹部浅; 物体色=体色, 随机斑驳
def _(n):
    s = NT(n); v = s.n('ShaderNodeVertexColor', layer_name='wx'); c = s.sep(v.outputs[0]); ob = s.obj(); o = ob['Color']; tc = s.n('ShaderNodeTexCoord').outputs['Object']; off = s.n('ShaderNodeVectorMath', operation='ADD'); s.l(tc, off.inputs[0]); cb = s.n('ShaderNodeCombineXYZ'); s.l(s.math('MULTIPLY', ob['Random'], 40.), cb.inputs[0]); s.l(cb.outputs[0], off.inputs[1]); p = off.outputs[0]
    body = s.mul(o, s.mix(s.ramp(s.noise(p, 2.4, 4), .3, .7), (.66, .62, .58), (1.15, 1.12, 1.08))); vo = s.n('ShaderNodeTexVoronoi'); s.l(p, vo.inputs['Vector']); vo.inputs['Scale'].default_value = 13.; body = s.mul(body, s.mix(s.math('MULTIPLY', s.ramp(vo.outputs[0], .25, .55), s.ramp(ob['Random'], .45, .5)), (1, 1, 1), (.78, .76, .74)))     # 半数带圆斑
    pie = s.math('MULTIPLY', s.ramp(s.noise(p, 1.5, 2, .4), .56, .58), s.ramp(ob['Random'], .86, .87)); body = s.mix(pie, body, (.46, .42, .36, 1)); body = s.mix(s.math('MULTIPLY', c[1], .45), body, s.mix(.5, o, (.46, .37, .27, 1)))
    st = s.noise(s.map(tc, (16, 60, 60)), 1., 3, .6); body = s.mul(body, s.mix(st, (.80, .79, .78), (1.14, 1.13, 1.12))); k = s.ramp(s.math('ADD', c[0], s.math('MULTIPLY', s.math('SUBTRACT', s.noise(p, 9., 3), .5), .35)), .15, .7); col = s.mix(k, body, s.mul(o, (.13, .105, .095)))
    return s.done(s.bsdf(col, s.fmix(k, .62, .72), s.bump(st, .35, .005, s.bump(s.noise(tc, 9., 4), .25, .02)), spec=.28, **{'Sheen Weight': .18, 'Sheen Roughness': .45}))
@reg('M_Person')          # 人物: wx=(肤, 皮毛/靴, 腰带), 物体色=袍色
def _(n):
    s = NT(n); v = s.n('ShaderNodeVertexColor', layer_name='wx'); c = s.sep(v.outputs[0]); ob = s.obj(); o = s.mul(ob['Color'], s.mix(s.ramp(s.noise(s.pos, 5., 4), .3, .7), (.72, .70, .68), (1.08, 1.07, 1.05))); w = s.map(s.uv, 1/.3); o = s.mul(o, s.mul(s.norm_tex('poly_wool_herringbone', w), (4.6, 4.6, 4.6)))
    h = s.n('ShaderNodeHueSaturation'); s.l(ob['Color'], h.inputs['Color']); s.l(s.math('MULTIPLY_ADD', ob['Random'], .16, .42), h.inputs['Hue']); h.inputs['Value'].default_value = .62; h.inputs['Saturation'].default_value = .8; col = s.mix(c[2], o, h.outputs[0]); col = s.mix(c[1], col, s.mix(s.noise(s.pos, 60., 2), (.030, .020, .014, 1), (.13, .085, .055, 1))); col = s.mix(c[0], col, (.30, .165, .095, 1))
    return s.done(s.bsdf(col, .88, s.bump(s.noise(s.pos, 90., 3), .35, .006), spec=.15))
@reg('M_Camel')
def _(n): s = NT(n); v = s.n('ShaderNodeVertexColor', layer_name='wx'); c = s.sep(v.outputs[0]); o = (.36, .225, .12, 1); return s.done(s.bsdf(s.mix(c[0], s.mix(s.ramp(s.noise(s.pos, 3., 4), .3, .7), (.155, .095, .05, 1), (.255, .165, .09, 1)), (.075, .042, .022, 1)), .96, s.bump(s.noise(s.map(s.n('ShaderNodeTexCoord').outputs['Object'], (30, 30, 11)), 1., 5, .7), 1., .03), spec=.05))
@reg('M_Water')
def _(n):
    s = NT(n); h = s.noise(s.map(s.pos, (1.1, 1.1, 1)), 1., 4, .55); return s.done(s.bsdf((.055, .068, .052, 1), .06, s.bump(h, .12, .03), spec=.5, IOR=1.33), True)
@reg('M_Leaf')
def _(n):
    s = NT(n); r = s.obj()['Random']; g = s.n('ShaderNodeNewGeometry').outputs['Random Per Island']; c = s.mix(g, (.055, .085, .018, 1), (.16, .175, .04, 1)); c = s.mix(s.ramp(g, .9, .97), c, (.30, .23, .05, 1)); b = s.bsdf(c, .55, spec=.3); t = s.n('ShaderNodeBsdfTranslucent'); s.l(s.mul(c, (1.7, 1.9, .9)), t.inputs[0]); mx = s.n('ShaderNodeMixShader'); mx.inputs[0].default_value = .42; s.l(b, mx.inputs[1]); s.l(t.outputs[0], mx.inputs[2]); return s.done(mx.outputs[0], True)
@reg('M_Ember')
def _(n): s = NT(n); k = s.ramp(s.noise(s.pos, 16., 4), .5, .62); b = s.bsdf(s.mix(k, (.03, .028, .026, 1), (.5, .08, .01, 1)), .9); nd = b.node; nd.inputs['Emission Color'].default_value = (1, .22, .03, 1); s.l(s.math('MULTIPLY', k, 5.), nd.inputs['Emission Strength']); return s.done(b)
@reg('M_Flame')           # 火舌: 正对处亮黄, 边缘橙红渐透明
def _(n):
    s = NT(n); lw = s.n('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; f = lw.outputs['Facing']; e = s.n('ShaderNodeEmission'); s.l(s.mix(s.ramp(f, .15, .75), (1., .62, .20, 1), (1., .20, .03, 1)), e.inputs[0]); e.inputs[1].default_value = 14.; t = s.n('ShaderNodeBsdfTransparent'); mx = s.n('ShaderNodeMixShader'); s.l(s.ramp(f, .25, .92), mx.inputs[0]); s.l(e.outputs[0], mx.inputs[1]); s.l(t.outputs[0], mx.inputs[2]); return s.done(mx.outputs[0])
S('M_WolfFur', 'dirty_carpet', .5, (.155, .143, .128), .98, 1.6, spec=.05)
REG['M_Map'] = lambda n: pattern(n, 'map_steppe', transl=0)
@reg('M_Smoke_Black')
def _(n): return flat(n, (.03, .026, .023))

def terrain(name, city, fields_dir=.6, arid=0., salt=False):
    """地表: 草原/裸土/踩踏/铺石/耕地/岩坡/河滩 —— 由规划器遮罩、坡度、高度混合"""
    s = NT(name); p = s.pos; u = p; big = s.noise(p, .012, 5, .6); mid = s.noise(p, .11, 5, .6); fn = s.noise(p, .8, 5, .65)
    near = s.sep(s.tex(f'masks/{city}_near.png', s.map(p, 1/520., loc=(.5, .5, 0)), True, 'CLIP')); far = s.sep(s.tex(f'masks/{city}_far.png', s.map(p, 1/1800., loc=(.5, .5, 0)), True, 'EXTEND'))
    N = s.n('ShaderNodeSeparateXYZ'); s.l(s.n('ShaderNodeNewGeometry').outputs['True Normal'], N.inputs[0]); slope = s.math('SUBTRACT', 1., N.outputs[2]); Z = s.n('ShaderNodeSeparateXYZ'); s.l(p, Z.inputs[0]); zz = Z.outputs[2]
    vd = s.ramp(s.n('ShaderNodeCameraData').outputs['View Distance'], 45., 300., 0., .82)          # 远处淡出贴图, 消除重复纹
    def T(t, sz, tint): return s.mix(vd, s.mul(s.norm_tex(t, s.map(p, 1/sz)), tuple(5*x for x in tint)), (*tint, 1)), s.tex(f'{t}/{t}_nor.jpg', s.map(p, 1/sz), True)
    grA, nA = T('withered_grass', 3.4, (.255, .195, .092)); grB, nB = T('grass_path_2', 4.6, (.150, .128, .054)); dirt, nD = T('dirt_floor', 3.0, (.265, .185, .115)); trod, nT = T('dry_ground_rocks', 3.3, (.255, .178, .112)); pave, nP = T('stone_pathway', 2.1, (.215, .172, .124)); soil, nS = T('farm_soil', 3.2, (.15, .10, .062)); rock, nR = T('rock_face_03', 7., (.26, .205, .15)); peb, nG = T('rocky_trail', 3.2, (.28, .23, .165))
    g = s.ramp(s.math('ADD', s.math('MULTIPLY', big, .8), s.math('MULTIPLY', mid, .45)), .48, .74); col = s.mix(g, grA, grB); nr = s.mix(g, nA, nB); col = s.mul(col, s.mix(s.ramp(mid, .3, .7), (.80, .78, .74), (1.14, 1.10, 1.02)))
    if arid: col = s.mix(s.math('MULTIPLY', s.ramp(s.math('ADD', mid, s.math('MULTIPLY', fn, .3)), .42, .70, 1., .25), arid), col, s.mul(dirt, (1.02, .98, .92, 1)))
    def lay(m, c, n): nonlocal col, nr; col = s.mix(m, col, c); nr = s.mix(m, nr, n)
    lay(s.ramp(s.math('ADD', s.math('MULTIPLY', mid, 1.), s.math('MULTIPLY', fn, .35)), .74, .90), dirt, nD)
    sh = s.ramp(s.math('ADD', zz, s.math('MULTIPLY', fn, 1.6)), -2.6, -4.2); lay(sh, peb, nG)
    lay(s.ramp(s.math('ADD', slope, s.math('ADD', s.math('MULTIPLY', fn, .07), s.math('MULTIPLY', mid, .10))), .14, .23), s.mul(rock, s.mix(s.ramp(s.noise(p, .05, 7, .65), .3, .7), (.66, .64, .62), (1.12, 1.1, 1.06))), nR)
    if salt:                                              # 盐壳: 低洼处泛白龟裂
        cr, nC = T('dry_ground_01', 2.6, (.60, .575, .53)); sm = s.math('MULTIPLY', s.ramp(s.math('ADD', zz, s.math('MULTIPLY', s.math('SUBTRACT', mid, .5), 2.4)), -.5, -1.5), s.ramp(fn, .30, .50, .35, 1.)); lay(sm, cr, nC)
    # 耕地垄沟
    w = s.n('ShaderNodeTexWave', wave_type='BANDS'); s.l(s.map(p, 1., rot=(0, 0, fields_dir)), w.inputs[0]); w.inputs['Scale'].default_value = .42; w.inputs['Distortion'].default_value = 1.2; crop = s.mix(s.ramp(w.outputs[1], .35, .7), soil, s.mix(s.ramp(mid, .4, .65), (.38, .30, .11, 1), (.17, .20, .06, 1))); lay(s.math('MULTIPLY', far[2], .95), crop, nS)
    lay(s.ramp(s.math('ADD', far[1], s.math('MULTIPLY', fn, .5)), .55, .95), dirt, nD); rd = s.math('MAXIMUM', far[0], 0.); lay(s.ramp(s.math('ADD', rd, s.math('MULTIPLY', fn, .55)), .55, .85), trod, nT)
    lay(s.ramp(s.math('ADD', near[1], s.math('MULTIPLY', fn, .5)), .52, .85), s.mix(s.ramp(mid, .42, .6), trod, dirt), s.mix(s.ramp(mid, .42, .6), nT, nD))
    lay(s.math('MULTIPLY', near[2], s.ramp(s.math('SUBTRACT', fn, s.math('MULTIPLY', near[1], .3)), .35, .55, .85, .35)), dirt, nD)
    pm = s.ramp(s.math('SUBTRACT', near[0], s.math('MULTIPLY', s.ramp(fn, .44, .74), .95)), .28, .52); lay(pm, s.mul(pave, s.mix(s.ramp(mid, .35, .7), (.78, .75, .72), (1.1, 1.08, 1.05))), nP)
    col = s.mix(s.math('MULTIPLY', s.math('MULTIPLY', pm, s.ramp(s.noise(p, .35, 5, .6), .40, .66)), .80), col, s.mul(dirt, (.92, .92, .92)))
    nm = s.nmap(nr, 1.); nm = s.bump(fn, .35, .08, nm); nm = s.bump(s.noise(p, .09, 8, .68), s.math('MULTIPLY', s.ramp(slope, .10, .22), .9), 2.2, nm)
    wet = s.ramp(zz, -4.3, -5.3); col = s.mix(wet, col, s.mul(col, (.42, .38, .34)))
    return s.done(s.bsdf(col, s.fmix(wet, .95, .45), nm, spec=.12), haze=True)
@reg('M_Mountain')
def _(n):
    s = NT(n); p = s.pos; Z = s.n('ShaderNodeSeparateXYZ'); s.l(p, Z.inputs[0]); N = s.n('ShaderNodeSeparateXYZ'); s.l(s.n('ShaderNodeNewGeometry').outputs['Normal'], N.inputs[0]); a = s.noise(p, .006, 7, .62); c = s.mix(s.ramp(N.outputs[2], .62, .88), (.15, .115, .088, 1), (.185, .155, .080, 1)); c = s.mix(s.ramp(a, .4, .62), s.mul(c, (.72, .70, .70)), c)
    sn = s.ramp(s.math('ADD', Z.outputs[2], s.math('MULTIPLY', a, 420.)), 1180., 1420.); c = s.mix(s.math('MULTIPLY', sn, s.ramp(N.outputs[2], .45, .72)), c, (.62, .64, .68, 1)); return s.done(s.bsdf(c, .95, s.bump(s.noise(p, .012, 9, .72), 1., 60.), spec=.05), haze=True)
