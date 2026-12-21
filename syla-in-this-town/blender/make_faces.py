"""Draw Roblox-style face part textures (eyes and mouths) as transparent PNGs."""
from PIL import Image, ImageDraw
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex", "face")
os.makedirs(OUT, exist_ok=True)
S = 512  # canvas; the face plane maps 1:1 onto it
INK = (22, 18, 18, 255)
W = (255, 255, 255, 255)


def canvas():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def save(im, name):
    im.save(os.path.join(OUT, name + ".png"))


# ---------- eyes (drawn in upper half) ----------
EY = 190          # eye centre y
EX = (165, 347)   # eye centres x


def eyes(name, kind, lashes=False):
    im = canvas(); d = ImageDraw.Draw(im)
    for i, ex in enumerate(EX):
        if kind == "normal" or kind == "side" or kind == "wide":
            rx, ry = (34, 50) if kind != "wide" else (44, 62)
            d.ellipse([ex - rx, EY - ry, ex + rx, EY + ry], fill=INK)
            off = 10 if kind == "side" else 0
            d.ellipse([ex - 14 + off, EY - ry + 12, ex + 6 + off, EY - ry + 36], fill=W)
        elif kind == "blink":
            d.line([ex - 36, EY, ex + 36, EY], fill=INK, width=14)
        elif kind == "happy":
            d.arc([ex - 38, EY - 30, ex + 38, EY + 40], 200, 340, fill=INK, width=14)
        elif kind == "angry":
            d.ellipse([ex - 30, EY - 30, ex + 30, EY + 42], fill=INK)
            d.ellipse([ex - 10, EY - 18, ex + 8, EY + 2], fill=W)
            # brow slanting down to the middle
            if i == 0:
                d.line([ex - 46, EY - 66, ex + 40, EY - 36], fill=INK, width=18)
            else:
                d.line([ex - 40, EY - 36, ex + 46, EY - 66], fill=INK, width=18)
        if lashes and kind not in ("blink", "happy"):
            sx = -1 if i == 0 else 1
            d.line([ex + sx * 30, EY - 40, ex + sx * 58, EY - 62], fill=INK, width=10)
            d.line([ex + sx * 16, EY - 50, ex + sx * 34, EY - 78], fill=INK, width=10)
    save(im, name)


for lash in (False, True):
    suf = "_f" if lash else ""
    for k in ("normal", "blink", "wide", "angry", "happy", "side"):
        eyes(f"eyes_{k}{suf}", k, lash)

# ---------- mouths (lower half) ----------
MY = 345


def mouth(name, kind):
    im = canvas(); d = ImageDraw.Draw(im)
    if kind == "smile":
        d.arc([160, MY - 80, 352, MY + 40], 25, 155, fill=INK, width=16)
    elif kind == "smirk":
        d.arc([190, MY - 70, 370, MY + 30], 15, 120, fill=INK, width=16)
        d.line([200, MY + 18, 290, MY + 26], fill=INK, width=14)
    elif kind == "grin":
        d.chord([168, MY - 60, 344, MY + 60], 0, 180, fill=INK)
        d.chord([196, MY - 4, 316, MY + 30], 0, 180, fill=(235, 90, 100, 255))
    elif kind == "talk":
        d.ellipse([206, MY - 22, 306, MY + 50], fill=INK)
        d.chord([222, MY + 14, 290, MY + 48], 0, 180, fill=(235, 90, 100, 255))
    elif kind == "o":
        d.ellipse([230, MY - 20, 282, MY + 40], fill=INK)
    elif kind == "flat":
        d.line([200, MY + 10, 312, MY + 10], fill=INK, width=16)
    elif kind == "frown":
        d.arc([180, MY + 0, 332, MY + 110], 205, 335, fill=INK, width=16)
    elif kind == "yell":
        d.chord([176, MY - 40, 336, MY + 80], 180, 360, fill=INK)
        d.ellipse([176, MY - 50, 336, MY + 80], fill=INK)
        d.chord([210, MY + 30, 302, MY + 74], 0, 180, fill=(235, 90, 100, 255))
    save(im, "mouth_" + kind)


for k in ("smile", "smirk", "grin", "talk", "o", "flat", "frown", "yell"):
    mouth(k, k)

# mustache for the shop owner
im = canvas(); d = ImageDraw.Draw(im)
d.ellipse([150, 270, 262, 330], fill=(60, 35, 20, 255))
d.ellipse([250, 270, 362, 330], fill=(60, 35, 20, 255))
save(im, "mustache")
print("faces ->", OUT)
