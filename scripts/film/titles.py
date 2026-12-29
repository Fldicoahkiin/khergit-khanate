"""生成片头、城名、镜头说明、数据和片尾的字幕图(带透明通道)。 python3 titles.py 输出目录 字体目录 宽 高"""
import sys, os, json, glob
from PIL import Image, ImageDraw, ImageFont, ImageFilter
out, fd, W, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); os.makedirs(out, exist_ok=True); K = H/2160; ff = lambda n: next(iter(glob.glob(f'{fd}/**/{n}', recursive=True)))
F = lambda n, s: ImageFont.truetype(ff(n), int(s*K)); BR, SB, SR_, CI = 'MaShanZheng_400Regular.ttf', 'NotoSerifSC_700Bold.ttf', 'NotoSerifSC_400Regular.ttf', 'Cinzel_600SemiBold.ttf'
GOLD, WHITE = (236, 201, 138), (250, 246, 238)
FB = {}
def pf(c, f):
    """拉丁字体里没有的汉字改用宋体"""
    if ord(c) < 0x2E80 or 'Cinzel' not in f.path: return f
    return FB.setdefault(f.size, ImageFont.truetype(ff(SB), int(f.size*.62)))
def width(d, t, f, sp): return sum(d.textlength(c, font=pf(c, f))+sp*K for c in t)-sp*K
def text(im, x, y, t, f, col, sp=0, anchor='l', sh=.75):
    """带字距和柔和投影的文字"""
    d = ImageDraw.Draw(im); w = width(d, t, f, sp); x = x-w/2 if anchor == 'm' else x-w if anchor == 'r' else x; lay = Image.new('L', im.size, 0); q = ImageDraw.Draw(lay); u = x
    for c in t: q.text((u, y), c, font=pf(c, f), fill=255, anchor='ls'); u += d.textlength(c, font=pf(c, f))+sp*K
    s = lay.filter(ImageFilter.GaussianBlur(15*K)).point(lambda v: min(255, int(v*1.7*sh))); im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', im.size, 0)]*3, s))); im.alpha_composite(Image.merge('RGBA', (*[Image.new('L', im.size, c) for c in col], lay))); return w
new = lambda dark=0: Image.new('RGBA', (W, H), (0, 0, 0, dark)); sv = lambda im, n: im.save(f'{out}/{n}.png', compress_level=3)
def rule(im, x0, x1, y, a=190): ImageDraw.Draw(im).rectangle((x0, y, x1, y+max(2, 3*K)), fill=(*GOLD, a))
im = new(60); text(im, W/2, H*.505, '库吉特汗国', F(BR, 400), WHITE, 34, 'm'); text(im, W/2, H*.585, 'KHERGIT KHANATE', F(CI, 104), GOLD, 40, 'm'); rule(im, W/2-460*K, W/2+460*K, H*.617); text(im, W/2, H*.665, '《骑马与砍杀：战团》四座草原城市 · Blender 三维重建', F(SB, 56), WHITE, 7, 'm'); sv(im, 'title')
im = new(); text(im, W/2, H*.53, 'Claude Opus 5.6', F(CI, 190), WHITE, 12, 'm'); text(im, W/2, H*.60, '独立完成研究、规划、建模、材质、布光与渲染', F(SB, 60), GOLD, 8, 'm'); sv(im, 'by')
for k, cn, en, sub in (('tulga', '图尔加', 'TULGA', '汗国都城'), ('narra', '纳拉', 'NARRA', '山口军镇'), ('halmar', '哈尔玛', 'HALMAR', '商队之都'), ('ichamur', '伊查穆尔', 'ICHAMUR', '盐路边城')):
    im = new(); y = H*.80; w = text(im, 210*K, y, cn, F(BR, 300), WHITE, 16); text(im, 222*K, y+128*K, en, F(CI, 84), GOLD, 30); text(im, 222*K+w+70*K, y-14*K, sub, F(SB, 62), WHITE, 10); rule(im, 222*K, 222*K+w, y+34*K); sv(im, 'city_'+k)
CAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'captions.json')))
for k, (a, b) in CAP['shots'].items(): im = new(); text(im, 210*K, H*.892, a, F(SB, 82), WHITE, 9); text(im, 214*K, H*.892+76*K, b, F(SB, 50), (255, 232, 190), 4, sh=1.5); sv(im, 'cap_'+k)
for k, (a, b) in CAP['steps'].items(): im = new(); text(im, W/2, H*.875, a, F(SB, 92), WHITE, 16, 'm'); text(im, W/2, H*.875+84*K, b, F(SB, 52), (255, 232, 190), 5, 'm', sh=1.5); sv(im, 'step_'+k)
im = new(150); n = CAP['stats']; cw = W/4
for i, (a, b) in enumerate(n): x = cw*(i % 4+.5); y = H*(.40 if i < 4 else .68); text(im, x, y, a, F(CI, 190), WHITE, 2, 'm'); text(im, x, y+110*K, b, F(SB, 56), GOLD, 8, 'm')
sv(im, 'stats')
im = new(165); mk = CAP['making']; text(im, W/2, H*.27, '制作数据', F(SB, 92), GOLD, 26, 'm'); rule(im, W/2-190*K, W/2+190*K, H*.292)
for i, (a, b) in enumerate(mk['items']): x = W/4*(i+.5); text(im, x, H*.53, a, F(CI, 200), WHITE, 2, 'm'); text(im, x, H*.53+118*K, b, F(SB, 54), GOLD, 5, 'm')
text(im, W/2, H*.76, mk['note'], F(SR_, 42), (206, 200, 188), 3, 'm'); sv(im, 'making')
im = Image.new('RGBA', (W, H), (0, 0, 0, 255)); text(im, W/2, H*.40, '库吉特汗国', F(BR, 300), WHITE, 26, 'm'); text(im, W/2, H*.49, '建模 · 材质 · 布光 · 渲染 · 剪辑 · 配乐', F(SB, 54), GOLD, 8, 'm'); text(im, W/2, H*.56, 'Claude Opus 5.6', F(CI, 104), WHITE, 10, 'm')
for i, t in enumerate(CAP['credits']): text(im, W/2, H*.70+i*70*K, t, F(SR_, 42), (190, 184, 172), 4, 'm')
sv(im, 'end'); print('TITLES', len(os.listdir(out)))
