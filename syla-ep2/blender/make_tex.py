# Generates face decals and SYLA clothing graphics as transparent PNGs.
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, math, random
D = os.path.join(os.path.dirname(__file__), 'tex')
F = os.path.join(os.path.dirname(__file__), '..', 'assets', 'fonts')
os.makedirs(D, exist_ok=True)
RED = (205, 18, 22, 255)
def font(name, size): return ImageFont.truetype(os.path.join(F, name), size)
MM = 'metal-mania-latin-400-normal.ttf'; SIG = 'mrs-saint-delafield-latin-400-normal.ttf'

def text_img(txt, fnt, size, fill=RED, pad=20, rough=False):
    f = font(fnt, size)
    l, t, r, b = f.getbbox(txt)
    im = Image.new('RGBA', (r - l + pad * 2, b - t + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((pad - l, pad - t), txt, font=f, fill=fill)
    if rough:  # embroidered stitch feel: slight erosion speckle
        px = im.load(); random.seed(3)
        for _ in range(im.width * im.height // 60):
            x, y = random.randrange(im.width), random.randrange(im.height)
            if px[x, y][3] > 0: px[x, y] = (150, 10, 14, 255)
    return im

# SYLA vertical (reads bottom-to-top, like the reference)
s = text_img('SYLA', MM, 360, rough=True)
s.rotate(90, expand=True).save(f'{D}/syla_vert.png')
text_img('24', MM, 300, rough=True).save(f'{D}/num24.png')
sig = text_img('Syla', SIG, 420, pad=60)
# signature underline swash
d = ImageDraw.Draw(sig); w, h = sig.size
d.arc((40, h * 0.45, w * 1.1, h * 1.3), 195, 300, fill=RED, width=9)
sig.save(f'{D}/sig.png')
# small woven label (black with red SYLA)
lab = Image.new('RGBA', (360, 140), (12, 12, 12, 255)); t = text_img('SYLA', MM, 100, pad=0)
lab.paste(t, ((360 - t.width) // 2, (140 - t.height) // 2), t); lab.save(f'{D}/label.png')

# ---------- faces (512x512, drawn for the front face of the head) ----------
S = 512
def new(): return Image.new('RGBA', (S, S), (0, 0, 0, 0))
INK = (28, 20, 16, 255)
def eye(d, cx, cy, w, h, look=0):
    d.ellipse((cx - w, cy - h, cx + w, cy + h), fill=INK)
    d.ellipse((cx - w * 0.45 + look, cy - h * 0.6, cx - w * 0.05 + look, cy - h * 0.15), fill=(255, 255, 255, 255))

def eyes(kind):
    im = new(); d = ImageDraw.Draw(im); L, R, Y = 175, 337, 215
    if kind in ('normal', 'side', 'wide', 'worried', 'narrow', 'angry', 'cold'):
        w, h = (30, 40) if kind != 'wide' else (34, 50)
        look = 10 if kind == 'side' else 0
        if kind == 'narrow': h = 22
        for cx in (L, R): eye(d, cx, Y, w, h, look)
        if kind == 'narrow':  # heavy lids
            for cx in (L, R): d.rectangle((cx - 40, Y - 40, cx + 40, Y - 8), fill=(0, 0, 0, 0))
        if kind == 'cold':  # double: red pinpoint glints
            for cx in (L, R): d.ellipse((cx - 8, Y - 8, cx + 8, Y + 8), fill=(255, 30, 30, 255))
    if kind == 'happy':
        for cx in (L, R): d.arc((cx - 34, Y - 25, cx + 34, Y + 35), 200, 340, fill=INK, width=14)
    if kind == 'blink':
        for cx in (L, R): d.line((cx - 32, Y + 5, cx + 32, Y + 5), fill=INK, width=12)
    # brows
    bw = 13
    if kind in ('normal', 'side', 'happy', 'blink', 'narrow'):
        for cx in (L, R): d.line((cx - 38, Y - 70, cx + 38, Y - 72), fill=INK, width=bw)
    if kind == 'wide':
        for cx in (L, R): d.arc((cx - 44, Y - 100, cx + 44, Y - 50), 200, 340, fill=INK, width=bw)
    if kind == 'worried':
        d.line((L - 38, Y - 62, L + 36, Y - 84), fill=INK, width=bw); d.line((R - 36, Y - 84, R + 38, Y - 62), fill=INK, width=bw)
    if kind in ('angry', 'cold'):
        d.line((L - 38, Y - 84, L + 36, Y - 58), fill=INK, width=bw); d.line((R - 36, Y - 58, R + 38, Y - 84), fill=INK, width=bw)
    return im

def mouth(kind):
    im = new(); d = ImageDraw.Draw(im); cx, cy = 256, 360
    if kind == 'smirk':   # the protagonist's signature smile
        d.arc((cx - 95, cy - 90, cx + 95, cy + 40), 25, 150, fill=INK, width=14)
    elif kind == 'smile':
        d.arc((cx - 80, cy - 70, cx + 80, cy + 40), 20, 160, fill=INK, width=14)
    elif kind == 'grin':
        d.chord((cx - 85, cy - 40, cx + 85, cy + 70), 0, 180, fill=INK)
        d.chord((cx - 70, cy - 30, cx + 70, cy + 20), 0, 180, fill=(255, 255, 255, 255))
    elif kind == 'neutral':
        d.line((cx - 45, cy + 5, cx + 45, cy + 5), fill=INK, width=13)
    elif kind == 'tense':
        d.arc((cx - 55, cy + 0, cx + 55, cy + 60), 200, 340, fill=INK, width=13)
    elif kind == 'talk':
        d.ellipse((cx - 38, cy - 18, cx + 38, cy + 30), fill=INK)
    elif kind == 'talkwide':
        d.ellipse((cx - 48, cy - 30, cx + 48, cy + 48), fill=INK)
        d.ellipse((cx - 26, cy + 14, cx + 26, cy + 42), fill=(150, 45, 45, 255))
    elif kind == 'o':
        d.ellipse((cx - 26, cy - 22, cx + 26, cy + 34), fill=INK)
    elif kind == 'frown':
        d.arc((cx - 70, cy + 10, cx + 70, cy + 90), 210, 330, fill=INK, width=13)
    return im

for k in ('normal', 'side', 'wide', 'worried', 'narrow', 'angry', 'happy', 'blink', 'cold'):
    eyes(k).save(f'{D}/eyes_{k}.png')
for k in ('smirk', 'smile', 'grin', 'neutral', 'tense', 'talk', 'talkwide', 'o', 'frown'):
    mouth(k).save(f'{D}/mouth_{k}.png')
# moustache for the shop owner / unused extras
m = new(); ImageDraw.Draw(m).chord((150, 270, 362, 360), 180, 360, fill=(40, 28, 22, 255)); m.save(f'{D}/moustache.png')
print('ok', len(os.listdir(D)))
