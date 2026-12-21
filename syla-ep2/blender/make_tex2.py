# Episode 2 textures: the mark (symbol), the 8:24 bedside clock, the SUBJECT 24 file, warning signs.
import os, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(HERE, 'tex')
FD = os.path.join(os.path.dirname(HERE), 'assets', 'fonts')
def font(n, s): return ImageFont.truetype(os.path.join(FD, n), s)
ANTON = 'anton-latin-400-normal.ttf'; MONT = 'montserrat-latin-900-normal.ttf'; MONT8 = 'montserrat-latin-800-normal.ttf'

def symbol(size=1024, col=(255, 255, 255, 255), w=46, rough=0.0, seed=1):
    """Upward triangle crossed by an inverted triangle, with a spine through the middle."""
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    S = size; c = S / 2
    up = [(c, S * 0.08), (S * 0.9, S * 0.82), (S * 0.1, S * 0.82)]
    dn = [(S * 0.27, S * 0.42), (S * 0.73, S * 0.42), (c, S * 0.78)]
    random.seed(seed)
    def j(p): return (p[0] + random.uniform(-rough, rough) * S, p[1] + random.uniform(-rough, rough) * S)
    for poly in (up, dn):
        pts = [j(p) for p in poly] + [None]; pts[-1] = pts[0]
        d.line(pts, fill=col, width=w, joint='curve')
    d.line([j((c, S * 0.02)), j((c, S * 0.96))], fill=col, width=int(w * 0.8))
    d.line([j((c - S * 0.09, S * 0.6)), j((c + S * 0.09, S * 0.6))], fill=col, width=int(w * 0.7))
    if rough:  # spray-paint drips
        for k in range(9):
            x = random.uniform(S * 0.15, S * 0.85); y0 = random.uniform(S * 0.4, S * 0.82)
            d.line([(x, y0), (x, y0 + random.uniform(40, 150))], fill=col, width=random.randint(6, 12))
        im = im.filter(ImageFilter.GaussianBlur(2))
    return im

symbol(col=(12, 12, 14, 255), w=40).save(f'{T}/sym_ink.png')               # the mark on his wrist
symbol(col=(170, 12, 10, 255), w=56, rough=0.012, seed=3).save(f'{T}/sym_spray.png')  # painted on the warehouse door
g = symbol(col=(255, 40, 30, 255), w=40); glow = g.filter(ImageFilter.GaussianBlur(22))
Image.alpha_composite(glow, g).save(f'{T}/sym_glow.png')                    # facility walls and pods

# ---- bedside clock face 8:24 (seven segments) ----
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abdeg', '3': 'abcdg', '4': 'bcfg', '5': 'acdfg', '6': 'acdefg', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}
def clock(txt, path):
    W, H = 1024, 512; im = Image.new('RGB', (W, H), (6, 2, 2)); d = ImageDraw.Draw(im)
    x = 90
    for ch in txt:
        if ch == ':':
            for yy in (190, 320): d.rectangle([x, yy, x + 34, yy + 34], fill=(255, 30, 20))
            x += 90; continue
        w, h, t, y0 = 180, 330, 34, 90
        segs = {'a': [x + t, y0, x + w - t, y0 + t], 'g': [x + t, y0 + h / 2 - t / 2, x + w - t, y0 + h / 2 + t / 2],
                'd': [x + t, y0 + h - t, x + w - t, y0 + h], 'f': [x, y0 + t, x + t, y0 + h / 2 - t / 2],
                'b': [x + w - t, y0 + t, x + w, y0 + h / 2 - t / 2], 'e': [x, y0 + h / 2 + t / 2, x + t, y0 + h - t],
                'c': [x + w - t, y0 + h / 2 + t / 2, x + w, y0 + h - t]}
        for k, r in segs.items(): d.rectangle(r, fill=(255, 30, 20) if k in SEG[ch] else (30, 6, 5))
        x += 250
    d.text((W - 150, H - 110), 'PM', font=font(ANTON, 60), fill=(255, 30, 20))
    glow = im.filter(ImageFilter.GaussianBlur(10))
    Image.blend(im, glow, 0.35).save(path)
clock('8:24', f'{T}/clock824.png')

# ---- SUBJECT 24 file (the big screen) ----
def file24(path):
    W, H = 1600, 900; im = Image.new('RGB', (W, H), (8, 12, 22)); d = ImageDraw.Draw(im)
    for yy in range(0, H, 6): d.line([(0, yy), (W, yy)], fill=(11, 16, 28))
    d.rectangle([30, 30, W - 30, H - 30], outline=(200, 30, 30), width=6)
    d.text((70, 58), 'TOWN RECORD  //  CLASSIFIED', font=font(MONT8, 34), fill=(120, 140, 170))
    ph = Image.open(f'{T}/p_mc.png').convert('L').resize((520, 520)).convert('RGB')
    im.paste(ph, (80, 150)); d.rectangle([80, 150, 600, 670], outline=(220, 220, 230), width=5)
    s = symbol(256, (255, 40, 30, 255), 14); im.paste(s, (W - 300, 60), s)
    X = 680
    d.text((X, 140), 'SUBJECT 24', font=font(ANTON, 150), fill=(235, 240, 250))
    rows = [('STATUS:', 'ACTIVE', (60, 230, 120)), ('MEMORY:', 'SUPPRESSED', (255, 190, 40)), ('ROLE:', 'REPLACEMENT', (255, 45, 40))]
    for i, (a, b, c) in enumerate(rows):
        y = 360 + i * 120
        d.text((X, y), a, font=font(ANTON, 76), fill=(150, 165, 190))
        d.text((X + 330, y), b, font=font(ANTON, 76), fill=c)
    d.text((80, 720), 'ORIGINAL:  SUBJECT 24-A   //   LOCATION: UNKNOWN', font=font(MONT8, 38), fill=(200, 60, 60))
    d.text((80, 790), 'RESET CYCLE 8:24 PM   //   NEXT RESET: 23:59:12', font=font(MONT8, 32), fill=(120, 140, 170))
    im.save(path)
file24(f'{T}/file24.png')

def sign(path, txt, sub):
    im = Image.new('RGB', (800, 400), (190, 150, 20)); d = ImageDraw.Draw(im)
    for k in range(-400, 800, 80): d.polygon([(k, 0), (k + 40, 0), (k + 440, 400), (k + 400, 400)], fill=(20, 18, 16))
    d.rectangle([40, 60, 760, 340], fill=(230, 225, 210))
    d.text((400, 160), txt, font=font(ANTON, 120), fill=(20, 18, 16), anchor='mm')
    d.text((400, 280), sub, font=font(MONT8, 38), fill=(120, 20, 15), anchor='mm')
    im = Image.blend(im, Image.new('RGB', im.size, (60, 40, 20)), 0.25); im.save(path)
sign(f'{T}/sign_keep_out.png', 'KEEP OUT', 'PROPERTY OF THE TOWN')

def label(path, txt, col=(255, 60, 50)):
    im = Image.new('RGB', (512, 128), (10, 10, 14)); d = ImageDraw.Draw(im)
    d.text((256, 64), txt, font=font(ANTON, 72), fill=col, anchor='mm'); im.save(path)
for t in ['24-A', '24-B', '24-C', 'EMPTY', '19', '07', '31']: label(f'{T}/pod_{t}.png', t)
label(f'{T}/lvl.png', 'B-3', (255, 70, 50))
print('ok')
