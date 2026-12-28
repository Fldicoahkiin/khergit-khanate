"""程序化绘制草原纹样：羊角纹(qoshqar müyiz)、菱格、回纹、狼首旗。原创绘制，无第三方素材。"""
import numpy as np, math, os, random
from PIL import Image, ImageDraw, ImageFilter
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'textures/patterns')
def spiral(d, cx, cy, r, turns, a0, dirn, w, fill):
    P = []
    for i in range(60):
        t = i/59; a = a0+dirn*t*turns*math.tau; q = r*(1-t*.86); P.append((cx+math.cos(a)*q, cy+math.sin(a)*q))
    d.line(P, fill=fill, width=int(w), joint='curve'); x, y = P[-1]; d.ellipse((x-w*.8, y-w*.8, x+w*.8, y+w*.8), fill=fill)
def horn(d, x, y, s, fill, up=1, w=None):
    """一对羊角：由茎向两侧外卷"""
    w = w or s*.13; d.line([(x, y+up*s*.55), (x, y-up*s*.12)], fill=fill, width=int(w*1.2))
    for k in (-1, 1): spiral(d, x+k*s*.34, y-up*s*.08, s*.34, 1.15, math.pi if k > 0 else 0, k*up, w, fill)
def lozenge(d, x, y, a, b, fill): d.polygon([(x-a, y), (x, y-b), (x+a, y), (x, y+b)], fill=fill)
def wear(im, amt=.16, seed=0, stripes=True):
    rs = np.random.RandomState(seed); a = np.asarray(im, float)/255; h, w = a.shape[:2]
    n = np.asarray(Image.fromarray((rs.rand(h//40+2, w//40+2)*255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float)/255
    f = rs.rand(h, w); g = np.repeat(rs.rand(h, 1), w, 1) if stripes else f
    a = a*(1-amt*.6*(g[..., None]-.3))*(1-amt*(f[..., None]-.5)); m = np.clip((n-.45)*1.4, 0, .5)[..., None]; dust = np.array([.62, .52, .40]); a = a*(1-m*amt*2)+dust*m*amt*2
    return Image.fromarray((np.clip(a, 0, 1)*255).astype(np.uint8))
PAL = dict(red=(138, 32, 28), dred=(92, 20, 22), nav=(28, 36, 66), cream=(214, 192, 152), och=(186, 124, 44), brn=(70, 42, 28), teal=(38, 88, 88), lil=(126, 96, 156), wht=(226, 216, 196), blk=(30, 24, 22), grn=(66, 82, 48))
def kilim(name, bg, c1, c2, c3, seed, mode):
    W, H = 512, 896; im = Image.new('RGB', (W, H), PAL[bg]); d = ImageDraw.Draw(im); b = 46
    d.rectangle((0, 0, W, H), fill=PAL[c1]); d.rectangle((10, 10, W-10, H-10), fill=PAL[c2]); 
    for i in range(0, H, 32):
        for x in (b*.62, W-b*.62): lozenge(d, x, i+16, 13, 15, PAL[c1]); lozenge(d, x, i+16, 6, 7, PAL[c3])
    for i in range(0, W, 32):
        for y in (b*.62, H-b*.62): lozenge(d, i+16, y, 15, 13, PAL[c1]); lozenge(d, i+16, y, 7, 6, PAL[c3])
    d.rectangle((b, b, W-b, H-b), fill=PAL[bg]); d.rectangle((b, b, W-b, H-b), outline=PAL[c3], width=5)
    if mode == 0:
        for k in range(4):
            y = b+(H-2*b)*(k+.5)/4; lozenge(d, W/2, y, 165, 98, PAL[c2]); lozenge(d, W/2, y, 146, 86, PAL[bg]); lozenge(d, W/2, y, 118, 68, PAL[c1])
            horn(d, W/2, y-20, 62, PAL[c3], 1); horn(d, W/2, y+20, 62, PAL[c3], -1)
            for s in (-1, 1): lozenge(d, W/2+s*182, y+100 if k < 3 else y-100, 24, 30, PAL[c3])
    elif mode == 1:
        n = 13
        for k in range(n):
            y0 = b+(H-2*b)*k/n; y1 = b+(H-2*b)*(k+1)/n; col = [c1, bg, c2, bg][k % 4]; d.rectangle((b+5, y0, W-b-5, y1), fill=PAL[col])
            for i in range(9):
                x = b+(W-2*b)*(i+.5)/9; yc = (y0+y1)/2
                if k % 2 == 0: lozenge(d, x, yc, 20, 24, PAL[c3]); lozenge(d, x, yc, 9, 11, PAL[bg])
                else: d.polygon([(x-22, y1), (x, y0+8), (x+22, y1)], fill=PAL[[c1, c2, c3][k//2 % 3]])
    else:
        for r in range(5):
            for c in range(3):
                x = b+(W-2*b)*(c+.5)/3; y = b+(H-2*b)*(r+.5)/5; q = PAL[c2 if (r+c) % 2 else c1]; d.rectangle((x-66, y-74, x+66, y+74), fill=q); f = PAL[c3 if (r+c) % 2 else 'cream']
                for a in range(4):
                    dx, dy = [(0, -34), (34, 0), (0, 34), (-34, 0)][a]
                    if dx == 0: horn(d, x, y+dy*.8, 48, f, 1 if dy < 0 else -1)
                lozenge(d, x, y, 14, 14, f)
    wear(im, .22, seed).save(f'{OUT}/{name}.png')
kilim('kilim_0', 'red', 'nav', 'dred', 'cream', 1, 0); kilim('kilim_1', 'dred', 'och', 'nav', 'cream', 2, 1); kilim('kilim_2', 'nav', 'red', 'dred', 'och', 3, 2)
kilim('kilim_3', 'cream', 'red', 'brn', 'nav', 4, 0); kilim('kilim_4', 'brn', 'och', 'red', 'cream', 5, 2); kilim('kilim_5', 'lil', 'nav', 'dred', 'cream', 6, 1)
# —— 毡帐饰带 (横向可重复) ——
def band(name, bg, fg, ac, seed, H=256):
    W = 1024; im = Image.new('RGB', (W, H), PAL[bg]); d = ImageDraw.Draw(im); n = 8
    d.rectangle((0, 0, W, 20), fill=PAL[ac]); d.rectangle((0, H-20, W, H), fill=PAL[ac]); d.rectangle((0, 27, W, 34), fill=PAL[fg]); d.rectangle((0, H-34, W, H-27), fill=PAL[fg])
    for i in range(n):
        x = W*(i+.5)/n; horn(d, x, H*.5, 92, PAL[fg], 1 if i % 2 else -1, 13); lozenge(d, W*i/n, H/2, 13, 26, PAL[ac]); lozenge(d, W*(i+1)/n, H/2, 13, 26, PAL[ac])
    wear(im, .2, seed).save(f'{OUT}/{name}.png')
band('band_felt', 'wht', 'dred', 'nav', 11); band('band_royal', 'lil', 'cream', 'och', 12); band('band_red', 'dred', 'cream', 'nav', 13)
# —— 毡毯 shyrdak ——
im = Image.new('RGB', (512, 512), PAL['brn']); d = ImageDraw.Draw(im)
for i in range(2):
    for j in range(2):
        x, y = 128+256*i, 128+256*j; d.rectangle((x-120, y-120, x+120, y+120), fill=PAL['red' if (i+j) % 2 else 'cream']); f = PAL['cream' if (i+j) % 2 else 'red']
        horn(d, x, y-46, 104, f, 1); horn(d, x, y+46, 104, f, -1)
wear(im, .2, 21, False).save(f'{OUT}/shyrdak.png')
# —— 旗：狼首 / 马上弓骑 tamga / 三日月箭 ——
def wolf(d, cx, cy, s, c, e):
    P = [(-.10, -.98), (-.42, -.62), (-.70, -1.05), (-.80, -.38), (-.98, .02), (-.70, .10), (-.78, .34), (-.46, .36), (-.34, .66), (-.16, .96), (0, 1.04)]
    pts = [(cx+x*s, cy+y*s) for x, y in P]+[(cx-x*s, cy+y*s) for x, y in P[::-1]]; d.polygon(pts, fill=c)
    for k in (-1, 1):
        d.polygon([(cx+k*.16*s, cy-.02*s), (cx+k*.46*s, cy-.24*s), (cx+k*.40*s, cy-.02*s)], fill=e); d.polygon([(cx+k*.62*s, cy-.80*s), (cx+k*.70*s, cy-.46*s), (cx+k*.50*s, cy-.54*s)], fill=e); d.line([(cx+k*.12*s, cy+.10*s), (cx+k*.26*s, cy+.56*s)], fill=e, width=int(s*.045))
    d.polygon([(cx-.15*s, cy+.62*s), (cx+.15*s, cy+.62*s), (cx, cy+.82*s)], fill=e)
def banner(name, bg, fg, ac, seed, kind):
    W, H = 512, 1024; im = Image.new('RGB', (W, H), PAL[bg]); d = ImageDraw.Draw(im); d.rectangle((0, 0, W, 60), fill=PAL[ac]); d.rectangle((0, 0, 34, H), fill=PAL[ac]); d.rectangle((W-34, 0, W, H), fill=PAL[ac]); d.rectangle((40, 66, 48, H), fill=PAL[fg]); d.rectangle((W-48, 66, W-40, H), fill=PAL[fg])
    if kind == 0: wolf(d, W/2, 320, 168, PAL[fg], PAL[bg])
    elif kind == 1:
        d.arc((110, 180, 402, 472), 60, 300, fill=PAL[fg], width=30); d.line([(130, 326), (430, 326)], fill=PAL[fg], width=20); d.polygon([(430, 326), (380, 296), (380, 356)], fill=PAL[fg])
        for i in range(3): d.line([(140+i*22, 326), (112+i*22, 296)], fill=PAL[fg], width=9); d.line([(140+i*22, 326), (112+i*22, 356)], fill=PAL[fg], width=9)
    else: horn(d, W/2, 260, 210, PAL[fg], 1, 30); horn(d, W/2, 430, 210, PAL[fg], -1, 30)
    for k in range(3): horn(d, W/2, 640+k*110, 86, PAL[fg], 1 if k % 2 else -1, 13); [lozenge(d, W/2+s*120, 640+k*110, 17, 30, PAL[ac]) for s in (-1, 1)]
    wear(im, .26, seed).save(f'{OUT}/{name}.png')
banner('banner_0', 'lil', 'wht', 'nav', 31, 0); banner('banner_1', 'wht', 'dred', 'lil', 32, 1); banner('banner_2', 'dred', 'cream', 'nav', 33, 2)
# —— 马毛色掩码以外的木雕纹(高度图) ——
W = 512; im = Image.new('L', (W, W), 90); d = ImageDraw.Draw(im)
for i in range(2):
    for j in range(2):
        x, y = 128+256*i, 128+256*j; d.rectangle((x-122, y-122, x+122, y+122), fill=60); d.rectangle((x-122, y-122, x+122, y+122), outline=210, width=10)
        horn(d, x, y-48, 100, 220, 1, 13); horn(d, x, y+48, 100, 220, -1, 13); lozenge(d, x, y, 20, 20, 230)
im.filter(ImageFilter.GaussianBlur(2.2)).save(f'{OUT}/carve_h.png')
# —— 羊皮舆图: 河流、山脉、道路与四城 tamga ——
W, H = 1280, 760; rs = np.random.RandomState(77); im = Image.new('RGB', (W, H), (196, 168, 122)); d = ImageDraw.Draw(im); ink = (62, 38, 24); f_ = lambda x0, y0, x1, y1, w, amp, n=60, sd=0: [(x0+(x1-x0)*t+amp*math.sin(t*9+sd)*math.sin(t*3.1), y0+(y1-y0)*t+amp*math.cos(t*7+sd)) for t in np.linspace(0, 1, n)]
for a in ((40, 90, 1240, 330, 6, 34, 60, 1), (300, 700, 760, 230, 4, 26, 60, 3), (980, 720, 900, 270, 4, 22, 60, 5)): d.line(f_(*a), fill=(66, 92, 104), width=a[4], joint='curve')
for k in range(46): x, y = (rs.randint(60, 1200), rs.randint(30, 110)) if k < 26 else (rs.randint(1040, 1230), rs.randint(120, 640)); q = rs.randint(16, 30); d.line([(x-q, y+q), (x, y-q*.7), (x+q, y+q)], fill=ink, width=3); d.line([(x+3, y-q*.4), (x+q*.5, y+q*.8)], fill=ink, width=2)
T_ = [(560, 360), (820, 240), (330, 470), (860, 560)]
for i in range(4):
    for j in range(i+1, 4): P_ = f_(*T_[i], *T_[j], 2, 12, 30, i+j); [d.line(P_[k:k+2], fill=(130, 48, 34), width=3) for k in range(0, 29, 2)]
for i, (x, y) in enumerate(T_): d.rectangle((x-30, y-24, x+30, y+24), fill=(214, 188, 142), outline=ink, width=4); [d.rectangle((x-30+k*20, y-34, x-20+k*20, y-24), fill=ink) for k in range(4)]; horn(d, x, y, 24, (130, 32, 26), 1, 5); (lozenge(d, x, y-52, 10, 14, (150, 96, 30)) if i == 0 else None)
for k in range(60): x, y = rs.randint(60, 1200), rs.randint(160, 720); d.line([(x, y), (x+5, y-11)], fill=(104, 88, 48), width=2); d.line([(x+6, y), (x+12, y-9)], fill=(104, 88, 48), width=2)
d.rectangle((14, 14, W-15, H-15), outline=ink, width=5); d.rectangle((26, 26, W-27, H-27), outline=ink, width=2); spiral(d, 1160, 690, 34, 1.4, 0, 1, 4, ink); wear(im, .34, 78, False).save(f'{OUT}/map_steppe.png')
# 预览
fs = sorted(f for f in os.listdir(OUT) if f.endswith('.png') and f != '_sheet.png'); sh = Image.new('RGB', (1500, 640)); x = 0; y = 0
for f in fs:
    a = Image.open(f'{OUT}/{f}').convert('RGB'); a.thumbnail((210, 310))
    if x+a.width > 1500: x = 0; y += 320
    sh.paste(a, (x, y)); x += a.width+6
sh.save(f'{OUT}/_sheet.png')
