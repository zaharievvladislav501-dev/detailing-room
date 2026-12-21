"""The cast of SYLA: In This Town."""
import math
from lib import box, mat, text, BOLD_FONT, make_char


def star(torso, col="#ffd23f"):
    text("star", "\u2605", 0.9, (0, -0.63, 1.35), material=mat("star_" + col, col, 0.5), parent=torso,
         font=BOLD_FONT, extrude=0.02)


def apron(torso):
    box("apron", (1.9, 0.08, 2.0), (0, -0.63, 0.95), mat("apron", "#ffffff", 0.7), torso, bevel=0.05)
    box("pocketap", (0.9, 0.06, 0.5), (0, -0.68, 0.7), mat("apronp", "#ff9cc2", 0.7), torso)


def hoodie_strings(torso):
    for s in (-1, 1):
        box("string", (0.08, 0.05, 0.7), (s * 0.25, -0.63, 1.8), mat("strw", "#ffffff", 0.6), torso)
    box("hoodpocket", (1.3, 0.06, 0.6), (0, -0.63, 0.55), mat("pocko", "#e0661a", 0.75), torso)


def gold_chain_flat(torso):
    box("chainflat", (1.0, 0.05, 0.12), (0, -0.63, 1.95), mat("gold", "#f2b632", 0.3, 0.55), torso,
        rot=(0, 0, 0))
    box("medal", (0.35, 0.06, 0.35), (0, -0.65, 1.7), mat("gold", "#f2b632", 0.3, 0.55), torso, bevel=0.05)


def blazer(torso):
    for s in (-1, 1):
        box("lapel", (0.55, 0.06, 1.9), (s * 0.62, -0.63, 1.2), mat("blazer", "#f4f1ea", 0.6), torso)


def tank(torso):
    pass


HERO = dict(skin="#f6cf2e", hair="curly", hair_col="#121010", outfit="syla", mouth="smile", shoes="#16161a")
BF = dict(skin="#c68642", shirt="#ff7a1a", pants="#2f4f8f", hair="cap", shoes="#f2f2f2", mouth="grin",
          shirt_extras=[hoodie_strings])
RICH = dict(skin="#f1c27d", shirt="#7b2fd6", pants="#f4f1ea", shoes="#e6b33a", hair="slick", hair_col="#e8c25a",
            crown=True, mouth="smirk", shirt_extras=[blazer, gold_chain_flat])
GIRL = dict(skin="#ffdbac", shirt="#ff5aa5", pants="#7fc8ff", hair="pony", hair_col="#6b3e26", female=True,
            shoes="#ffffff", mouth="smile", shirt_extras=[star])
SHOP = dict(skin="#f6cf2e", shirt="#ff4f8b", pants="#3a3c42", hair="chef", mustache=True, mouth="grin",
            shirt_extras=[apron], muscle=1.15)
KID = dict(skin="#8d5524", shirt="#3fb4e8", pants="#e8b43f", hair="cap_front", sleeves="short", shorts=True,
           scale=0.72, mouth="o", shoes="#d23b3b")
KID_BLACK = dict(KID, shirt="#141416", pants="#141416", shoes="#16161a", mouth="smirk", glasses=True, shorts=False,
                 sleeves="long")
LEO = dict(skin="#e0ac69", shirt="#3fae5a", pants="#5a5f6a", hair="short", hair_col="#4a2c17", mouth="flat")
GYM1 = dict(skin="#8d5524", shirt="#d23b3b", pants="#1d1f24", hair="bald", sleeves="short", muscle=1.4, mouth="flat")
GYM2 = dict(skin="#f1c27d", shirt="#2f6fb3", pants="#3a3c42", hair="short", hair_col="#2a1a10", sleeves="short",
            muscle=1.45, mouth="flat")
TOWN = [
    dict(skin="#f6cf2e", shirt="#ffd23f", pants="#2f4f8f", hair="short", hair_col="#6b3e26"),
    dict(skin="#c68642", shirt="#7cc46f", pants="#3a3c42", hair="pony", hair_col="#1a1410", female=True),
    dict(skin="#ffdbac", shirt="#5b8fd6", pants="#e8e2d6", hair="cap"),
    dict(skin="#8d5524", shirt="#f28fb1", pants="#2f4f8f", hair="short", hair_col="#1a1410", female=True),
    dict(skin="#f1c27d", shirt="#e8874a", pants="#5a5f6a", hair="slick", hair_col="#3a2a1a"),
    dict(skin="#e0ac69", shirt="#ffffff", pants="#1d1f24", hair="short", hair_col="#d9a441"),
]


def hero(loc=(0, 0, 0), heading=0.0):
    return make_char("hero", HERO, loc, heading)
