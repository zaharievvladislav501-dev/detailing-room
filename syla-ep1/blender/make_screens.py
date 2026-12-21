from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance
import json, os, random
T = 'tex'; F = '../assets/fonts'
mono = '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf'
import glob
m = glob.glob('/usr/share/fonts/**/JetBrainsMono-Bold.ttf', recursive=True); mono = m[0]
anton = f'{F}/anton-latin-400-normal.ttf'
COL = {'ACTIVE': (60, 220, 120), 'MISSING': (255, 170, 40), 'FORGOTTEN': (255, 40, 40)}
def screen(photo, sid, status, extra=None, main=False, glitch=False):
    W, H = 1000, 575
    im = Image.new('RGB', (W, H), (6, 12, 22)); d = ImageDraw.Draw(im)
    for y in range(0, H, 4): d.line((0, y, W, y), fill=(10, 18, 32))  # scanlines
    d.rectangle((0, 0, W, 56), fill=(14, 30, 52))
    d.text((24, 12), f'SUBJECT #{sid:03d}', font=ImageFont.truetype(mono, 30), fill=(150, 200, 255))
    d.text((W - 260, 12), 'TOWN RECORD', font=ImageFont.truetype(mono, 30), fill=(90, 130, 180))
    ph = Image.open(f'{T}/{photo}.png').convert('RGB').resize((420, 420))
    if status != 'ACTIVE': ph = ImageOps.grayscale(ph).convert('RGB')
    if glitch:
        random.seed(sid)
        for _ in range(10):
            y = random.randrange(0, 400); h = random.randrange(6, 24); dx = random.randrange(-40, 40)
            band = ph.crop((0, y, 420, y + h)); ph.paste(band, (dx, y))
    im.paste(ph, (30, 90)); d.rectangle((30, 90, 450, 510), outline=COL[status], width=4)
    c = COL[status]
    d.text((490, 110), 'STATUS:', font=ImageFont.truetype(mono, 40), fill=(170, 190, 215))
    d.text((490, 160), status, font=ImageFont.truetype(anton, 120 if len(status) < 9 else 104), fill=c)
    if extra:
        d.text((490, 330), extra, font=ImageFont.truetype(anton if main else mono, 86 if main else 34), fill=(255, 60, 60) if main else (170, 190, 215))
    d.text((490, 470), f'LAST UPDATE 20:{(sid*7)%60:02d}', font=ImageFont.truetype(mono, 26), fill=(80, 110, 150))
    if main:
        d.rectangle((6, 6, W - 6, H - 6), outline=(255, 30, 30), width=10)
    return im
specs = [('p_x1', 3, 'ACTIVE', None), ('p_sarah', 11, 'ACTIVE', None), ('p_x2', 17, 'MISSING', 'LAST SEEN 20:24'),
         ('p_x3', 19, 'FORGOTTEN', None), ('p_mc', 24, 'FORGOTTEN', 'NEXT: 8:24 PM'), ('p_kid', 31, 'MISSING', 'LAST SEEN 20:24'),
         ('p_bf', 7, 'ACTIVE', 'ASSIGNED TO: #024'), ('p_rich', 12, 'ACTIVE', None), ('p_x4', 28, 'MISSING', None)]
for i, (p, sid, st, ex) in enumerate(specs):
    screen(p, sid, st, ex, main=(i == 4), glitch=(st == 'FORGOTTEN')).save(f'{T}/screen{i}.png')
# the group photo with his face erased
g = Image.open(f'{T}/group_raw.png').convert('RGB'); W, H = g.size
fj = json.load(open(f'{T}/group_face.json')); cx, cy = fj['x'] * W, fj['y'] * H; r = 0.06 * W
mask = Image.new('L', g.size, 0); ImageDraw.Draw(mask).ellipse((cx - r, cy - r * 1.25, cx + r, cy + r * 1.05), fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(10))
bl = g.filter(ImageFilter.GaussianBlur(22))
# smear: horizontal motion streaks across the face
sm = bl.copy()
for k in range(1, 9): sm = Image.blend(sm, bl.transform(g.size, Image.AFFINE, (1, 0, k * 4, 0, 1, 0)), 0.3)
g.paste(sm, (0, 0), mask)
g = ImageEnhance.Color(g).enhance(0.85)
v = Image.new('L', g.size, 0); ImageDraw.Draw(v).ellipse((-W * 0.2, -H * 0.2, W * 1.2, H * 1.2), fill=255)
g = Image.composite(g, ImageEnhance.Brightness(g).enhance(0.6), v.filter(ImageFilter.GaussianBlur(80)))
g.save(f'{T}/group_photo.png')
print('ok')
