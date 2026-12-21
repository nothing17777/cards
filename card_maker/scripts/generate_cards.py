#!/usr/bin/env python3
"""Brainrot cards, rebuilt so rarity decides the ART and not just the border.

  python scripts/generate_cards.py --preview                    one card per rarity
  python scripts/generate_cards.py                              all 1,620 cards
  python scripts/generate_cards.py --only tralalero_tralala     one character
"""
import argparse, colorsys, functools, hashlib, json, math, os, random, re, time
from multiprocessing import Pool
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from artkit import *
import styles

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CUTS, OUT, DB = (os.path.join(ROOT, d) for d in ("characters", "cards", "database"))

TYPES = [("Chaos", (230, 80, 80)), ("Aqua", (70, 150, 240)), ("Sleep", (150, 110, 220)), ("Snack", (240, 170, 60)),
         ("Turbo", (80, 200, 120)), ("Void", (90, 90, 120)), ("Brainrot", (200, 80, 160)), ("Sahur", (255, 165, 0)),
         ("Cosmic", (100, 200, 255)), ("Meme", (180, 100, 255))]
TCOL = dict(TYPES)
A1 = ("Sahur Turbo Glitch Sigma Cursed Mega Skibidi Ohio Rizz Aura Bonk Zoom Ultra Omega Delta Alpha Brainrot "
      "Italian Chaos Mystic").split()
A2 = ("Slam Rush Blast Stare Spin Wobble Scream Dance Barrage Drift Strike Surge Burst Flash Pulse Charge Storm "
      "Wave Ray Crush").split()
EFFECTS = ["Opponent skips their next turn.", "Heal 30 HP.", "Flip a coin: heads, deal double damage.", "Draw a card.",
           "Opponent discards a card.", "Gain +20 DEF until your next turn.",
           "Deal 20 damage to each benched character.", "Swap with a benched character.", "All opponents lose 15 HP.",
           "Your next attack deals +40 damage.", "Remove all debuffs from your team.", "Steal 1 energy from opponent.",
           "Double your DEF stat this round.", "Each player draws 2 cards.", "Opponent's next attack misses.",
           "Gain immunity to effects for 1 turn.", "Summon a random Brainrot ally.",
           "Your HP cannot drop below 10 this turn."]
FLAVOR = ["When in doubt, brainrot out.", "No one can stop the Sahur.", "The chaos is the point.",
          "Born in the internet, raised in the memes.", "Resistance is futile. The brainrot spreads.",
          "In Italy, the animals evolved differently.", "Some call it madness. We call it culture.",
          "The meme that refuses to die.", "Transcending logic since 2024.", "Reality is just a suggestion.",
          "Power level: incomprehensible.", "From the depths of AI, legends emerge.", "Too powerful to be contained.",
          "It just works."]
SETCOL = dict(BRN=(255, 205, 50), CLS=(255, 150, 60), LGN=(175, 125, 255), CSM=(85, 190, 255), MTH=(255, 105, 185),
              EVL=(70, 225, 130), FUS=(255, 130, 40), SCR=(205, 210, 225), GOD=(255, 235, 110))
# art with readable lettering, which mirroring would reverse
NO_FLIP = {"coca_colino_frizzelino", "barbie_bambola_cabriolettina", "taco_bell_campaniro", "mcdonalds_hamburguerini",
           "cappuccino_assassino", "ecco_cavallo_virtuoso"}
ORDER = ["Common", "Uncommon", "Rare", "Double Rare", "Ultra Rare", "Illustration Rare", "Special Illustration Rare",
         "Secret Rare", "Hyper Rare", "Mythical Rare", "Godly Rare", "Secret Godly", "Limited Edition"]
WHITE = (255, 255, 255)


def seed_of(s): return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)
def slug(n): return re.sub(r"[^a-z0-9]+", "_", n.lower()).strip("_")


# ------------------------------------------------------------ characters
@functools.lru_cache(3)
def character(cid):
    im = Image.open(os.path.join(CUTS, cid + ".webp")).convert("RGBA")
    sc = os.path.join(CUTS, cid + "_scene.webp")
    if not os.path.exists(sc):                      # no scene of its own: borrow the shark's empty beach
        ch = character("tralalero_tralala")
        return dict(ch, id=cid, cut=im.crop(im.getchannel("A").point(lambda v: 255 * (v > 90)).getbbox()), scene=ch["plate"])
    sc = Image.open(sc).convert("RGB")
    box = im.getchannel("A").point(lambda v: 255 * (v > 90)).getbbox()
    # the scene with the character painted out, used to extend and relight backgrounds
    s = 256
    small = cv2.resize(np.asarray(sc), (s, s), interpolation=cv2.INTER_AREA)
    m = (cv2.resize(np.asarray(im.getchannel("A")), (s, s)) > 20).astype(np.uint8)
    m = cv2.dilate(m, np.ones((9, 9), np.uint8))
    plate = cv2.inpaint(small, m, 5, cv2.INPAINT_TELEA)
    plate = cv2.resize(cv2.GaussianBlur(plate, (0, 0), 1.6), sc.size, interpolation=cv2.INTER_CUBIC)
    mm = cv2.GaussianBlur(cv2.resize(m.astype(np.float32), sc.size), (0, 0), 6)
    scene = np.asarray(sc, np.float32) / 255
    plate = lerp(scene, plate.astype(np.float32) / 255, np.clip(mm * 1.4, 0, 1))
    return dict(id=cid, cut=im.crop(box), box=box, scene=scene, plate=plate, n=sc.width)


def resized(a, w, h): return np.clip(cv2.resize(a, (w, h), interpolation=cv2.INTER_CUBIC), 0, 1)


def cover(a, w, h, fx=.5, fy=.5):
    s = max(w / a.shape[1], h / a.shape[0])
    r = resized(a, math.ceil(a.shape[1] * s), math.ceil(a.shape[0] * s))
    x, y = int((r.shape[1] - w) * fx), int((r.shape[0] - h) * fy)
    return r[y:y + h, x:x + w]


def full_scene(ch, flip):
    """Extend the square scene to a full card without cropping the character."""
    n, (bx0, by0, bx1, by1) = ch["n"], ch["box"]
    s = max(min(960 / (bx1 - bx0), 850 / (by1 - by0), 1400 / n), 1000 / n)
    sz = max(W, round(n * s))
    x0 = min(0, max(W - sz, round(W / 2 - (bx0 + bx1) / 2 * s)))
    y0 = min(320, max(round(1000 - by1 * s), 900 - sz))
    lo, hi = max(0, y0), min(H, y0 + sz)
    top, bot = lo, H - hi
    crop = lambda a: a[lo - y0:hi - y0, -x0:-x0 + W]
    plate, inner = crop(resized(ch["plate"], sz, sz)), crop(resized(ch["scene"], sz, sz))
    bg = cv2.copyMakeBorder(plate, top, bot, 0, 0, cv2.BORDER_REFLECT)
    y = np.arange(H, dtype=np.float32)
    out = np.zeros(H, np.float32)
    keep = np.ones(hi - lo, np.float32)
    if top:
        out = np.maximum(out, (lo - y + 40) / 90)
        keep[:60] = np.linspace(0, 1, 60)
    if bot:
        out = np.maximum(out, (y - hi + 40) / 90)
        keep[-60:] = np.linspace(1, 0, 60)
    bg = lerp(bg, cv2.GaussianBlur(bg, (0, 0), 9), np.repeat(np.clip(out, 0, 1)[:, None], W, 1))
    c = ch["cut"].resize((round((bx1 - bx0) * s), round((by1 - by0) * s)), 1)
    al = full(c, round(bx0 * s) + x0, round(by0 * s) + y0)[1]
    art = bg.copy()
    art[lo:hi] = lerp(bg[lo:hi], inner, np.maximum(np.repeat(keep[:, None], W, 1), al[lo:hi]))
    if flip:
        art, al = np.ascontiguousarray(art[:, ::-1]), np.ascontiguousarray(al[:, ::-1])
    return art, al


def paint(a):
    """Gentle painterly pass for the illustration tiers."""
    p = cv2.edgePreservingFilter((np.clip(a, 0, 1) * 255).astype(np.uint8), flags=1, sigma_s=22, sigma_r=.22)
    d = lum(a) - cv2.GaussianBlur(lum(a), (0, 0), 3)
    return np.clip(p.astype(np.float32) / 255 + d[..., None] * .55 + (noise(5, 180, 2)[..., None] - .5) * .05, 0, 1)


# ------------------------------------------------------------ art per rarity
# Who draws each rarity: (medium, camera) pairs, taken in turn when a character has several cards of one rarity.
ILLUSTRATORS = {
    0: [("flat", "front"), ("crayon", "high"), ("flat", "lean")],
    1: [("watercolour", "lean"), ("pencil", "front"), ("watercolour", "high")],
    2: [("manga", "low"), ("oil", "lunge"), ("manga", "twist")],
    3: [("render", "low"), ("comic", "lean"), ("render", "twist")],
    4: [("comic", "lunge"), ("render", "lunge"), ("comic", "low")],
    5: [("oil", "front"), ("watercolour", "lean"), ("oil", "high")],
    6: [("woodblock", "lean"), ("oil", "low"), ("woodblock", "twist")],
    7: [("neon", "lean"), ("neon", "low"), ("neon", "lunge")],
    8: [("engraving", "low"), ("engraving", "front"), ("engraving", "lunge")],
    9: [("glass", "wide"), ("glass", "lean"), ("glass", "low")],
    10: [("oil", "low"), ("render", "low"), ("oil", "wide")],
    11: [("render", "lunge"), ("render", "wide"), ("render", "low")],
    12: [("comic", "twist"), ("comic", "high")],
}


def scene_file(cid, i): return os.path.join(CUTS, "art", f"{cid}_{i:02d}.webp")


def painted(path, w, h):
    """A finished picture, filling the art area with no effects on top."""
    im = ImageOps.fit(Image.open(path).convert("RGB"), (w, h), 1, centering=(.5, .4))
    return np.asarray(im.filter(ImageFilter.UnsharpMask(1.6, 45, 2)), np.float32) / 255


def pose_file(cid, i): return os.path.join(CUTS, "poses", f"{cid}_{i:02d}.webp")


@functools.lru_cache(4)
def drawn(cid, medium, cam, side, seed, pose=None):
    """The character (in this card's own pose, if one was drawn) redrawn by one illustrator, cropped tight."""
    cut = Image.open(pose_file(cid, pose)).convert("RGBA") if pose is not None else character(cid)["cut"]
    a = np.asarray(cut, np.float32) / 255
    p = 12                                          # room for ink outside the silhouette
    a = cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_CONSTANT)
    rgb, al = styles.draw(a[..., :3], a[..., 3], medium, cam, side, seed)
    im = Image.fromarray((np.dstack([rgb, al]) * 255).astype(np.uint8), "RGBA")
    return im.crop(im.getchannel("A").point(lambda v: 255 * (v > 60)).getbbox())


def art_window(ch, tier, tc, seed, flip, medium):
    """Common / Uncommon / Rare: the art lives inside a window, on scenery in the same medium."""
    w, h = 872, 690
    x, y = grid(w, h)
    rng = np.random.RandomState(seed)
    im, px, py = fit_char(ch["cut"], (30, 26 if tier else 44, w - 30, h - 24), flip)
    rgb, al = full(im, px, py, w, h)
    if tier == 0:                                   # a plain colour, one big shape and a floor
        bg = np.broadcast_to(col(mix(tc, WHITE, .62)), (h, w, 3)).copy()
        cx, cy = w * rng.uniform(.3, .7), h * rng.uniform(.34, .5)
        disc = np.clip(rng.uniform(210, 270) - np.hypot(x - cx, y - cy), 0, 1)
        bg = lerp(bg, col(mix(tc, WHITE, .84)), disc)
        hill = np.clip(y - (h * .70 + np.sin(x / rng.uniform(90, 170) + rng.rand() * 6) * 26), 0, 1)
        bg = lerp(bg, col(mix(tc, (40, 40, 60), .22)), hill)
        if medium == "crayon":
            bg = styles.scenery(bg, "crayon", seed)
    elif medium == "manga":                         # speed lines and screentone
        a, r = polar(w / 2, h * .48, w, h)
        ln = rays(w / 2, h * .48, 40, seed % 5, 7., w, h) * np.clip((r - 190) / 230, 0, 1)
        dot = ((np.cos((x + y) * .5) + np.cos((x - y) * .5)) * .25 + .5 > .35 + .5 * y / h).astype(np.float32)
        bg = np.broadcast_to(col(mix(tc, WHITE, .5)), (h, w, 3)) * (1 - .26 * cv2.GaussianBlur(dot, (0, 0), .7)[..., None])
        bg = bg * (1 - np.clip(ln * 1.5, 0, 1)[..., None] * .92)
        bg = lerp(bg, col(WHITE), np.clip(cv2.dilate(al, np.ones((13, 13), np.uint8)), 0, 1))
    else:                                           # on location
        bg = cover(ch["plate"], w, h, fy=.55)
        if flip:
            bg = np.ascontiguousarray(bg[:, ::-1])
        bg = styles.scenery(cv2.GaussianBlur(bg, (0, 0), 5 if tier == 1 else 2.2), medium, seed)
        if tier == 1:                               # the paint stops before the edge of the paper
            d = np.minimum(np.minimum(x, w - x), np.minimum(y, h - y)) + (noise(seed % 6, 9, 3, w, h) - .5) * 90
            bg = lerp(np.broadcast_to(col((255, 251, 242)), bg.shape), bg * .8 + .2, np.clip((d - 26) / 22, 0, 1))
    if tier == 2:                                   # cosmos holo behind the character
        m = .10 + stars(seed % 6, 240, 12, w, h) * .8 + rays(w / 2, h / 2, 9, seed % 4, 3., w, h) * .25
        bg = screen(vibrance(bg, 1.15), hsv(holo(seed % 5, 330, w, h), .6, 1.) * m[..., None] * .75)
    if medium != "manga":
        sh = cv2.warpAffine(al, np.float32([[1, 0, 0], [0, .16, (h - 24) * .84 - 6]]), (w, h))
        bg = bg * (1 - .4 * cv2.GaussianBlur(sh, (0, 0), 3 if tier == 0 else 9)[..., None])
    return lerp(bg, rgb, al)


# where the character stands in a full-scene illustration: standing, close-up, small in a wide landscape
STAGE = [(70, 170, 930, 1010), (-190, 120, 1190, 1380), (250, 400, 960, 1000)]


def staged(ch, flip, medium, seed, nth):
    """A new scene: the empty location painted in one medium, the character placed in it."""
    empty = dict(ch, scene=ch["plate"])
    bg, _ = full_scene(empty, flip)
    bg = styles.scenery(bg, medium, seed)
    box = STAGE[nth % 3]
    wide = ch["cut"].width > ch["cut"].height * 1.25
    if wide and nth % 3 == 1:
        box = (-150, 200, 1150, 1000)
    rgb, al = full(*fit_char(ch["cut"], box, flip, "middle" if wide else "bottom"))
    if not wide:
        sh = cv2.warpAffine(al, np.float32([[1, .25, -.25 * box[3]], [0, .14, box[3] * .86 - 8]]), (W, H))
        bg = bg * (1 - .45 * cv2.GaussianBlur(sh, (0, 0), 12)[..., None])
    return lerp(bg, rgb, al), al


def bg_burst(tc, seed, cx, cy):
    """Ultra Rare: type-coloured energy with an etched texture."""
    r = polar(cx, cy)[1]
    n = noise(seed % 7, 4, 5)
    base = ramp(np.clip(r / 950 + (n - .5) * .35, 0, 1),
                [(0, mix(tc, WHITE, .85)), (.28, mix(tc, WHITE, .25)), (.6, tc), (1, mix(tc, (12, 6, 40), .72))])
    base = screen(base, (rays(cx, cy, 17, seed % 5, 3.) * np.clip(r / 500, 0, 1))[..., None] * .5)
    base = screen(base, hsv(holo(seed % 4), .55, 1.) * .22)
    v, e = shards(seed % 3, 34)
    base = screen(np.clip(base * (.86 + .28 * v[..., None]), 0, 1), e[..., None] * .45)
    return np.clip(base * (.93 + .14 * etch("ring")[..., None]), 0, 1)


def bg_galaxy(seed, pal, cx=500, cy=520):
    n1, n2 = noise(seed % 5 + 20, 3, 6), noise(seed % 5 + 40, 5, 5)
    a, r = polar(cx, cy)
    swirl = np.sin(a * 2 + r / 130 + n1 * 5) * .5 + .5
    t = np.clip(n1 * .75 + swirl * .35 * np.exp(-r / 700) + glow(cx, cy, 420) * .35 - .22, 0, 1)
    return screen(np.clip(ramp(t, pal) * (.55 + n2[..., None] * .75), 0, 1), stars(seed % 6, 900, 16)[..., None])


GAL = [[(0, (6, 4, 24)), (.3, (44, 16, 110)), (.55, (170, 50, 190)), (.78, (90, 190, 255)), (1, (245, 250, 255))],
       [(0, (4, 6, 26)), (.3, (12, 50, 110)), (.55, (30, 160, 170)), (.78, (150, 240, 190)), (1, (250, 255, 240))],
       [(0, (18, 2, 20)), (.3, (100, 10, 70)), (.55, (235, 60, 120)), (.78, (255, 170, 110)), (1, (255, 250, 235))]]
GOLD = [(0, (58, 26, 4)), (.28, (150, 88, 14)), (.55, (232, 170, 46)), (.8, (255, 226, 130)), (1, (255, 252, 226))]
PLAT = [(0, (18, 26, 52)), (.28, (64, 94, 150)), (.55, (140, 182, 226)), (.8, (214, 236, 252)), (1, WHITE)]
CHAR_BOX = (40, 130, 960, 985)
CX, CY = 500, 540
# camera per rarity: (box, tilt). Ultra is a close-up whose legs run behind the text, Mythical floats
POSE = {3: ((20, 120, 980, 1000), 5), 4: ((-110, 125, 1110, 1230), 0), 9: ((70, 150, 930, 940), -9),
        11: ((0, 120, 1000, 1010), -3)}


def art_illustration(ch, tc, seed, flip, medium, nth):
    """Illustration Rare: the scene IS the card."""
    art, _ = staged(ch, flip, medium, seed, nth)
    art = vibrance(art, 1.12, 1.04)
    warm = ramp(grid()[1] / H, [(0, (255, 236, 200)), (1, (120, 110, 190))])
    return np.clip(lerp(art, soft(art, warm), .55), 0, 1)


def art_print(ch, tc, seed, flip, nth):
    """Special Illustration, woodblock: a rising sun, banded clouds and a rolling sea."""
    x, y = grid()
    rng = np.random.RandomState(seed)
    sky = ramp(y / H, [(0, mix(tc, (26, 44, 92), .6)), (.34, mix(tc, (246, 226, 190), .72)), (1, (244, 226, 188))])
    sx, sy = rng.uniform(300, 700), rng.uniform(330, 430)
    d = np.hypot(x - sx, y - sy)
    ry = np.clip(np.sin(np.arctan2(y - sy, x - sx) * 14) * 8, 0, 1)
    sky = lerp(sky, col(mix(tc, (226, 92, 62), .55)), ry * .34 * np.clip(d / 500, 0, 1))
    sky = lerp(sky, col((214, 58, 44)), np.clip(265 - d, 0, 1))
    for k in range(5):                              # flat clouds with an inked edge
        cy, ln = rng.uniform(150, 640), rng.uniform(150, 330)
        cx = rng.choice([rng.uniform(-60, 230), rng.uniform(770, 1060)])
        dd = np.hypot(np.maximum(np.abs(x - cx) - ln, 0), y - cy - np.sin(x / 60 + k) * 5)
        sky = lerp(sky, col((38, 52, 92)), np.clip(33 - dd, 0, 1))
        sky = lerp(sky, col((250, 240, 216)), np.clip(29 - dd, 0, 1))

    def sea(img, base, amp, c, phase):              # one row of scalloped waves
        u = (x + phase) / 125
        f = u - np.floor(u)
        top = base - amp * (1 - np.abs(f * 2 - 1) ** 1.7) - 10 * np.sin(x / 210 + phase)
        img = lerp(img, col((24, 38, 84)), np.clip(y - top + 5, 0, 1))
        img = lerp(img, col((250, 243, 224)), np.clip(y - top, 0, 1))
        img = lerp(img, col(c), np.clip(y - top - 15, 0, 1))
        rings = np.clip(1.6 - np.abs(((y - top) % 34) - 26), 0, 1) * np.clip(y - top - 24, 0, 1)
        return lerp(img, col(mix(c, WHITE, .5)), rings * .8)

    deep = mix((30, 74, 134), tc, .22)
    art = sea(sky, 850, 58, mix(deep, WHITE, .3), rng.uniform(0, 125))
    wide = ch["cut"].width > ch["cut"].height * 1.25
    box = [(80, 150, 920, 1090), (-110, 130, 1110, 1290), (110, 190, 890, 1070)][nth % 3]
    rgb, al = full(*fit_char(ch["cut"], box if not wide else (10, 230, 990, 960), flip, "middle" if wide else "bottom"))
    art = lerp(art, col((250, 240, 216)), np.clip(cv2.GaussianBlur(cv2.dilate(al, np.ones((9, 9), np.uint8)), (0, 0), 1.2), 0, 1))
    art = lerp(art, rgb, al)
    art = sea(art, 1010, 74, deep, rng.uniform(0, 125))
    art = sea(art, 1140, 66, mix(deep, (12, 20, 60), .4), rng.uniform(0, 125))
    fib = noise(seed % 4, 160, 2) * .07 + np.sin(y * .8 + noise(3, 5, 2) * 30) * .018
    foil = hsv(holo(seed % 5, 420), .5, 1.) * (np.clip(265 - d, 0, 1) * .22 * (1 - al))[..., None]
    return np.clip(screen(art * (.96 + fib[..., None]), foil), 0, 1)


def art_special(ch, tc, seed, flip, medium, nth):
    """Special Illustration: painted scene, sunbeams and flowing foil ribbons."""
    if medium == "woodblock":
        return art_print(ch, tc, seed, flip, nth)
    art, al = staged(ch, flip, medium, seed, nth)
    art = vibrance(art, 1.25, 1.1)
    x, y = grid()
    n = noise(seed % 6, 3, 4)
    grade = ramp(np.clip(y / H + (n - .5) * .3, 0, 1),
                 [(0, mix(tc, (255, 120, 190), .5)), (.5, (255, 215, 170)), (1, (60, 40, 150))])
    art = lerp(art, soft(art, grade), .85 * (1 - al * .6))
    rib = 0
    for k in range(4):
        mid = 430 + k * 165 + 150 * np.sin(x / 210 + k * 1.3 + seed % 7) + (n - .5) * 260
        rib = rib + np.exp(-((y - mid) / (15 + 9 * k)) ** 2)
    art = screen(art, hsv(holo(seed % 5, 420), .5, 1.) * (np.clip(rib, 0, 1) * (1 - al) * .75)[..., None])
    beam = rays(150, -80, 11, seed % 4, 3.) * np.exp(-polar(150, -80)[1] / 900) * (1 - al * .65) * .7
    art = screen(art, col((255, 240, 200)) * beam[..., None])
    art = screen(art, col((255, 236, 190)) * (halo(al, 16) * .5 + rim(al, 6) * .8)[..., None])
    rng = np.random.RandomState(seed)
    bok = Image.new("L", (W, H))
    d = ImageDraw.Draw(bok)
    for _ in range(46):
        r, a, b = rng.rand() ** 2 * 26 + 3, rng.rand() * W, rng.rand() * H
        d.ellipse([a - r, b - r, a + r, b + r], fill=int(60 + rng.rand() * 120))
    b = cv2.GaussianBlur(np.asarray(bok, np.float32) / 255, (0, 0), 2.5)
    return screen(art, col(mix(tc, (255, 245, 210), .7)) * b[..., None] * .8)


def art_double(ch, rgb, al, tc, seed):
    """Double Rare: the character bursts out over foil speed-lines."""
    bg = cv2.GaussianBlur(cover(ch["plate"], W, H), (0, 0), 7)
    bg = np.clip(lerp(bg, soft(bg, np.broadcast_to(col(tc), bg.shape)), .8), 0, 1)
    ry = rays(CX, CY, 23, seed % 5, 4.) * np.clip(polar(CX, CY)[1] / 420, 0, 1)
    bg = screen(vibrance(bg, 1.35, 1.1), hsv(holo(seed % 5, 380), .55, 1.) * (ry * .75 + .1)[..., None])
    bg = screen(bg, col(mix(tc, WHITE, .6)) * (halo(al, 24) * .8)[..., None])
    return lerp(bg, vibrance(rgb, 1.12, 1.06), al)


def art_ultra(ch, rgb, al, code, tc, seed, nth):
    """Ultra Rare: full art on textured energy; repeats switch to the complementary colour."""
    k = mix({"CLS": (255, 120, 50), "FUS": (255, 70, 120)}.get(code, tc), tc, .35)
    if nth % 2:
        hue = colorsys.rgb_to_hsv(*[v / 255 for v in k])[0]
        k = tuple(255 * v for v in colorsys.hsv_to_rgb((hue + .5) % 1, .7, .95))
    bg = screen(bg_burst(k, seed, CX, CY), halo(al, 30)[..., None] * .85)
    return lerp(bg, screen(vibrance(rgb, 1.2, 1.1), col(mix(k, WHITE, .6)) * rim(al, 7)[..., None]), al)


def art_secret(rgb, al, code, seed):
    """Secret Rare: one rainbow runs through both character and background."""
    off, sp, dark = {"BRN": (.86, .95, 0), "CSM": (.46, .50, 0), "FUS": (.80, .45, 0), "SCR": (0, 1.1, 1)}.get(code, (.9, .4, 0))
    x, y = grid()
    hue = off + sp * (x / W * .45 + y / H * .75) + noise(seed % 5, 3, 3) * .12
    ry, e = rays(CX, CY, 31, 1, 1.4), etch("wave")
    if dark:
        bg = hsv(hue, .75, 1.) * (.07 + .42 * ry * np.clip(polar(CX, CY)[1] / 600, 0, 1) + .07 * e)[..., None]
    else:
        bg = hsv(hue, .34 + .16 * ry, 1.) * (.88 + .12 * e)[..., None]
    md = place(mandala(430, 20), CX, CY)[..., None] * .55
    bg = screen(bg, hsv(hue + .15, .5, 1.) * md if dark else np.repeat(md, 3, 2))
    l = lum(rgb)
    t = np.clip(l * 1.12, 0, 1) ** .8
    hc = hsv(hue + .10 + l * .30, np.clip(.95 - t * .75, 0, 1), .28 + .74 * t)
    # a contour drawing in light: rainbow lines over a deep body
    glow_ = np.clip(l * 1.5 - .10, 0, 1)[..., None]
    body = hsv(hue + .08, .85, .22 if dark else .40)
    body = lerp(body, rgb * (.62 if dark else .8), .42)     # keep enough of the character to recognise it
    rgb = np.clip(screen(body, hsv(hue + .35 + l * .2, .55, 1.) * glow_), 0, 1)
    bg = screen(bg, halo(al, 26)[..., None] * (.6 if dark else .9))
    return lerp(bg, screen(rgb, rim(al, 6)[..., None] * .8), al)


def art_hyper(rgb, al, code, seed):
    """Hyper Rare: struck from solid gold (platinum in the Cosmic set)."""
    pal = PLAT if code == "CSM" else GOLD
    r = polar(CX, CY)[1]
    t = (.42 + .20 * rays(CX, CY, 27, 2, 1.2) + .14 * (etch("ring") - .5) + .22 * glow(CX, CY, 480)
         + .25 * (noise(3, 2, 2) - .5) - .2 * np.clip(r / 1100, 0, 1))
    md = place(mandala(410, 24), CX, CY)
    t = t + md * .42 - np.roll(md, (4, 4), (0, 1)) * .34
    bg = ramp(np.clip(t, 0, 1), pal) * (1 - .55 * halo(al, 12)[..., None])
    g = screen(np.clip(tone(rgb, pal, .04, .5), 0, 1), col(pal[-1][1]) * rim(al, 7)[..., None])
    return screen(lerp(bg, g, al), (stars(seed % 6, 60, 14) * (1 - .7 * al))[..., None] * .9)


def art_mythical(rgb, al, code, seed):
    """Mythical: deep space, a constellation and an orbiting ring that passes in front."""
    pal = GAL[0 if code == "LGN" else 2]
    space = bg_galaxy(seed, pal)
    ac = col(pal[3][1])
    rng = np.random.RandomState(seed)
    pt = [(rng.uniform(60, 940), rng.uniform(70, 900)) for _ in range(9)]
    c = Image.new("L", (W, H))
    d = ImageDraw.Draw(c)
    d.line(sorted(pt), fill=110, width=2)
    for p in pt:
        spark(d, *p, 20, 255)
    bg = screen(space, np.asarray(c, np.float32)[..., None] / 255)
    x, y = grid()
    ring = np.exp(-((np.hypot((x - CX) * .92, (y - 800) * 3.6) - 430) / 12) ** 2)
    back = y < 800
    bg = screen(bg, ac * (ring * back + halo(al, 34))[..., None])
    bg = screen(bg, halo(al, 7)[..., None] * .7)
    g = np.clip(lerp(rgb, soft(rgb, space), .45), 0, 1)
    g = screen(vibrance(g, 1.25, 1.1), ac * (rim(al, 9) * 1.1)[..., None])
    return screen(lerp(bg, g, al), ac * (ring * ~back)[..., None])


def art_godly(rgb, al, code, seed):
    """Godly: winged and haloed above the clouds."""
    hi, lo = ((255, 250, 255), (120, 84, 215)) if code == "LGN" else ((255, 253, 236), (240, 158, 40))
    r = polar(CX, 430)[1]
    n = noise(seed % 5 + 60, 3, 6)
    bg = ramp(np.clip(r / 1050 + (n - .5) * .25, 0, 1),
              [(0, WHITE), (.3, mix(hi, lo, .22)), (.65, mix(hi, lo, .75)), (1, mix(lo, (50, 10, 60), .45))])
    bg = screen(bg, (rays(CX, 430, 21, seed % 3, 2.2) * .5)[..., None])
    bg = lerp(bg, col(mix(lo, (110, 50, 0), .25)), place(mandala(300, 24), CX, 400) * .7)
    wb, we = wings(500, 560)
    bg = bg * (1 - .22 * cv2.GaussianBlur(wb, (0, 0), 16)[..., None])
    bg = lerp(bg, ramp(wb, [(0, mix(hi, lo, .5)), (.5, mix(hi, lo, .28)), (1, WHITE)]), np.clip(wb * 4, 0, 1) * .94)
    bg = lerp(bg, col(mix(lo, (140, 70, 0), .2)), we * .4)
    cloud = np.clip((noise(seed % 5 + 70, 3, 6) - .45) * 3, 0, 1) * np.clip((grid()[1] - 780) / 260, 0, 1)
    bg = lerp(bg, col(WHITE), np.maximum(cloud * .8, halo(al, 20) * .85))
    bg = screen(bg, hsv(holo(seed % 4), .4, 1.) * .12)
    g = screen(vibrance(rgb, 1.15, 1.06), col(hi) * rim(al, 9)[..., None])
    return screen(lerp(bg, g, al), (stars(seed % 6, 70, 18) * (1 - .7 * al))[..., None])


def art_secret_godly(ch, rgb, al, code, seed, flip):
    """Secret Godly: prismatic wings, gold mandala, shattered galaxy and a giant spectral echo."""
    pal = GAL[{"MTH": 2, "SCR": 1, "GOD": 0}.get(code, 0)]
    v, e = shards(seed % 3 + 5, 46)
    hue = holo(seed % 5, 460)
    bg = np.clip(bg_galaxy(seed, pal) * .62 * (.7 + .6 * v[..., None]), 0, 1)
    bg = screen(bg, hsv(hue + v * .5, .7, 1.) * (v ** 3 * .34)[..., None])
    echo_flip = (not flip) and ch["id"] not in NO_FLIP
    gr, ga = full(*fit_char(ch["cut"], (-420, -160, 1420, 1240), echo_flip, "middle"))
    bg = screen(bg, hsv(hue, .55, 1.) * (lum(gr) * ga * .42)[..., None])
    gold = ramp(.45 + .5 * rays(CX, 480, 13, 3, 1.), GOLD)
    wb, we = wings(500, 560)
    bg = lerp(bg, hsv(hue + .1, np.clip(.95 - wb, .12, .9), np.clip(.35 + wb, 0, 1)), np.clip(wb * 3, 0, 1) * .9)
    bg = lerp(bg, gold, np.clip(we * 1.3, 0, 1))
    bg = lerp(bg, gold, place(mandala(300, 24), CX, 420) * (1 - np.clip(wb * 2, 0, 1) * .45))
    bg = screen(bg, hsv(hue, .4, 1.) * (e * .35 * (1 - np.clip(wb * 3, 0, 1)))[..., None])
    bg = screen(bg, hsv(hue + .3, .5, 1.) * halo(al, 38)[..., None])
    bg = screen(bg, halo(al, 8)[..., None] * .8)
    g = screen(vibrance(rgb, 1.25, 1.12), hsv(hue + .2, .75, 1.) * (rim(al, 11) * 1.2)[..., None])
    return screen(lerp(bg, g, al), (stars(seed % 6 + 1, 90, 20) * (1 - .7 * al))[..., None])


def compose(ch, tier, code, tc, seed, flip, nth):
    if ch["scene"]: return painted(ch["scene"], *((W - 128, 690) if tier < 3 else (W, H)))
    medium, cam = ILLUSTRATORS[tier][nth % len(ILLUSTRATORS[tier])]
    side = 1 if seed % 2 else -1
    ch = dict(ch, cut=drawn(ch["id"], medium, cam if ch["pose"] is None else "front", side, seed % 97, ch["pose"]))
    if tier < 3: return art_window(ch, tier, tc, seed, flip, medium)
    if tier == 5: return art_illustration(ch, tc, seed, flip, medium, nth)
    if tier == 6: return art_special(ch, tc, seed, flip, medium, nth)
    wide = ch["cut"].width > ch["cut"].height * 1.25
    box, tilt = POSE.get(tier, (CHAR_BOX, 0))
    if ch["pose"] is not None and ch["cut"].width > ch["cut"].height:
        box = (30, box[1], 970, min(box[3], 1000))      # a sprawling pose must not run off the card
    tilt = 0 if wide or ch["pose"] is not None else tilt * (-1 if flip else 1)
    rgb, al = full(*fit_char(ch["cut"], box, flip, "middle" if wide else "bottom", tilt))
    if tier == 4: return art_ultra(ch, rgb, al, code, tc, seed, nth)
    if tier == 7: return art_secret(rgb, al, code, seed)
    if tier == 8: return art_hyper(rgb, al, code, seed)
    if tier == 9: return art_mythical(rgb, al, code, seed)
    if tier == 10: return art_godly(rgb, al, code, seed)
    if tier == 11: return art_secret_godly(ch, rgb, al, code, seed, flip)
    return art_double(ch, rgb, al, tc, seed)        # Double Rare and Limited Edition


# ------------------------------------------------------------ frame and text
@functools.lru_cache(None)
def type_icon(typ, s):
    S = s * 4
    im = Image.new("RGBA", (S, S))
    d = ImageDraw.Draw(im)
    c, m, r, w = TCOL[typ], S / 2, S * .3, WHITE + (255,)
    cc = c8(mix(c, (0, 0, 0), .25))
    d.ellipse([0, 0, S - 1, S - 1], fill=(20, 18, 28, 255))
    d.ellipse([S * .06, S * .06, S * .94, S * .94], fill=c8(c))
    d.ellipse([S * .14, S * .08, S * .86, S * .6], fill=c8(mix(c, WHITE, .28)))

    def dot(x, y, q, f=w):
        d.ellipse([x - q, y - q, x + q, y + q], fill=f)

    if typ == "Chaos":
        d.polygon(star_pts(m, m, r * 1.15, 8, .5), fill=w)
    elif typ == "Aqua":
        dot(m, m + r * .3, r * .72)
        d.polygon([(m, m - r * 1.15), (m - r * .62, m), (m + r * .62, m)], fill=w)
    elif typ == "Sleep":
        dot(m, m, r)
        dot(m + r * .45, m - r * .3, r * .82, cc)
    elif typ == "Snack":
        dot(m, m, r)
        dot(m, m, r * .4, cc)
    elif typ == "Turbo":
        d.polygon([(m + r * .4, m - r * 1.1), (m - r * .75, m + r * .15), (m - r * .05, m + r * .15),
                   (m - r * .4, m + r * 1.1), (m + r * .75, m - r * .2), (m + r * .05, m - r * .2)], fill=w)
    elif typ == "Void":
        dot(m, m, r * 1.05)
        dot(m, m, r * .78, cc)
        dot(m, m, r * .36)
    elif typ == "Brainrot":
        d.line([(m + r * t / 14 * math.cos(t), m + r * t / 14 * math.sin(t)) for t in np.linspace(0, 14, 90)],
               fill=w, width=int(S * .065), joint="curve")
    elif typ == "Sahur":
        d.polygon(star_pts(m, m, r * 1.2, 10, .72), fill=w)
        dot(m, m, r * .5, cc)
    elif typ == "Cosmic":
        spark(d, m, m, r * 1.3, w)
    else:
        dot(m, m, r)
        dot(m - r * .38, m - r * .2, r * .16, cc)
        dot(m + r * .38, m - r * .2, r * .16, cc)
        d.arc([m - r * .55, m - r * .5, m + r * .55, m + r * .6], 20, 160, fill=cc, width=int(S * .05))
    return im.resize((s, s), 1)


def rarity_mark(d, xr, cy, tier, ink):
    """Circle, diamond, star, then more and richer stars. Returns the width used."""
    n = [1, 1, 1, 2, 2, 1, 2, 2, 3, 3, 3, 4, 1][tier]
    gold = (255, 205, 70)
    fill = [ink, ink, ink, ink, (225, 230, 240), gold, gold, (255, 140, 210), gold, (120, 225, 255), (255, 240, 170),
            (255, 120, 220), ink][tier]
    for i in range(n):
        x, o = xr - 13 - i * 29, (15, 12, 22)
        if tier == 0:
            d.ellipse([x - 10, cy - 10, x + 10, cy + 10], fill=fill)
        elif tier in (1, 12):
            d.polygon([(x, cy - 13), (x + 13, cy), (x, cy + 13), (x - 13, cy)], fill=fill)
        elif tier in (9, 11):
            d.polygon(star_pts(x, cy, 17, 4, .35), fill=fill, outline=o)
        else:
            d.polygon(star_pts(x, cy, 15), fill=fill, outline=o)
    return n * 29


@functools.lru_cache(16)
def border(tier, cosmic):
    """Border material per rarity: card stock, silver, gold, rainbow foil."""
    x, y = grid()
    s = np.sin((x + y * .7) / 120 + noise(8, 2, 3) * 5) * .5 + .5
    if tier < 2:
        return np.broadcast_to(col(((196, 198, 204), (120, 178, 146))[tier]), (H, W, 3))
    if tier in (2, 3, 4, 12):
        return ramp(s, [(0, (120, 126, 142)), (.5, (205, 212, 226)), (1, WHITE)])
    if tier in (6, 8, 10):
        return ramp(s, PLAT if cosmic else GOLD)
    if tier == 11:
        return lerp(ramp(s, GOLD), hsv(holo(2, 300), .6, 1.), .45)
    return hsv(holo(3, 420), .38, 1.) * (.8 + .2 * s[..., None])


@functools.lru_cache(32)
def outline(q, width, r):
    return np.clip(rr((q, q, W - q, H - q), r) - rr((q + width, q + width, W - q - width, H - q - width), r - 2), 0, 1)


NAME_COL = {3: (WHITE, (170, 182, 210)), 5: (WHITE, (255, 240, 205)), 7: (WHITE, (255, 190, 235)),
            9: (WHITE, (150, 225, 255)), 11: ((255, 246, 190), (255, 150, 225)), 12: (WHITE, (170, 182, 210))}


def frame(card, ch, tier, tc, seed, flip, nth):
    x, y = grid()
    base = border(tier, card["set_code"] == "CSM")
    if tier < 3:
        body = ramp(y / H, [(0, mix(tc, WHITE, .5)), (.55, mix(tc, WHITE, .74)), (1, mix(tc, WHITE, .56))])
        if tier:
            body = body * (.985 + .03 * etch("diag")[..., None])
        a = lerp(base, body, rr((34, 34, W - 34, H - 34), 26))
        lo, hi = ((70, 130, 98), (200, 236, 214)) if tier == 1 else ((128, 130, 140), (246, 247, 250))
        a = lerp(a, ramp(np.sin((x + y) / 90) * .5 + .5, [(0, lo), (1, hi)]), rr((54, 130, W - 54, 840), 8))
        a[140:830, 64:W - 64] = compose(ch, tier, card["set_code"], tc, seed, flip, nth)
        return a
    art = compose(ch, tier, card["set_code"], tc, seed, flip, nth)
    q = {3: 30, 12: 30, 5: 20, 11: 22}.get(tier, 24)
    dark = np.clip((y - 900) / 170, 0, 1) * (.72 if tier == 5 else .80) + np.clip((165 - y) / 165, 0, 1) * .5
    art = lerp(art, col(mix(tc, (8, 6, 20), .9)), dark)
    a = lerp(base, art, rr((q, q, W - q, H - q), 30))
    a = a * (1 - .7 * outline(q - 3, 5, 32)[..., None])
    if tier in (6, 8, 10, 11):                      # inner gilt line on the top tiers
        pal = PLAT if tier == 8 and card["set_code"] == "CSM" else GOLD
        a = lerp(a, ramp(np.sin(y / 70) * .25 + .7, pal), outline(q + 13, 3, 20) * .9)
    return a


def render(card, ability, attack, effect, flavor, nth):
    tier, ch = ORDER.index(card["rarity"]), character(slug(card["character_name"]))
    i = (card["card_number"] - 1) % 27
    ch = dict(ch, pose=i if os.path.exists(pose_file(ch["id"], i)) else None,
              scene=scene_file(ch["id"], i) if os.path.exists(scene_file(ch["id"], i)) else None)
    tc, sc, seed = TCOL[card["type"]], SETCOL[card["set_code"]], seed_of(card["file"])
    flip, plain = ch["pose"] is None and bool(nth % 2) and ch["id"] not in NO_FLIP, tier < 3
    im = I(frame(card, ch, tier, tc, seed, flip, nth)).convert("RGBA")
    d = ImageDraw.Draw(im)
    ink, sub = ((28, 24, 34), (80, 74, 90)) if plain else (WHITE, (222, 220, 235))
    L, R = 66, W - 66
    rule = c8(mix(tc, (30, 24, 40), .4))

    def T(xy, t, f, fill=ink, anchor="ls"):
        k = {} if plain else dict(stroke_width=2, stroke_fill=(10, 8, 20))
        d.text(xy, t, font=f, fill=fill, anchor=anchor, **k)

    # header: name, HP, type
    by, hp, hf = 112, str(card["hp"]), font("text", 60)
    im.alpha_composite(type_icon(card["type"], 52), (R - 52, by - 48))
    hx = R - 64
    T((hx, by), hp, hf, (190, 30, 38) if plain else ink, "rs")
    hx -= hf.getlength(hp) + 6
    T((hx, by), "HP", font("text", 26), sub, "rs")
    room, name = hx - 46 - L, card["character_name"]
    if plain:
        T((L, by), name, fit(name, "text", 60, room))
    else:
        top, bot = NAME_COL.get(tier, (WHITE, mix(tc, WHITE, .5)) if tier == 4 else ((255, 250, 215), (240, 180, 55)))
        g, o = lettering(name, fit(name, "italic", 62, room), top, bot, 5, (18, 12, 32), 4)
        im.alpha_composite(g, (max(0, L - o[0]), max(0, by - o[1])))

    # info strip
    variant = "" if card["variant"] == "Standard" else card["variant"]
    if plain:
        d.polygon([(110, 842), (890, 842), (870, 874), (130, 874)], fill=(206, 236, 218) if tier == 1 else (236, 236, 240))
        bits = [f"No. {card['card_number']:04d}", card["type"] + " type", card["set"]]
        d.text((500, 858), "    ".join(bits), font=font("text", 23, 500), fill=(50, 46, 60), anchor="mm")
        y = 928
    else:
        tag = card["rarity"].upper()
        if variant and variant.upper() not in tag:
            tag += "  ·  " + variant.upper()
        f = font("text", 24, 600)
        y = 1010
        d.rounded_rectangle([L - 4, y - 26, L + f.getlength(tag) + 24, y + 10], 8, fill=(12, 10, 24))
        d.rounded_rectangle([L - 4, y - 26, L + 4, y + 10], 3, fill=c8(sc))
        d.text((L + 14, y - 8), tag, font=f, fill=c8(mix(sc, WHITE, .45)), anchor="lm")
        y = 1062

    # ability
    f = font("text", 28)
    w = f.getlength("Ability") + 28
    d.rounded_rectangle([L, y - 29, L + w, y + 9], 9, fill=(188, 36, 44))
    d.text((L + w / 2, y - 10), "Ability", font=f, fill=WHITE, anchor="mm")
    T((L + w + 16, y), ability, font("text", 40), (165, 28, 36) if plain else (255, 214, 110))
    ef = font("text", 32, 400, 94)
    for ln in wrap(effect, ef, R - L):
        y += 45
        T((L, y), ln, ef)

    # attack
    if plain:
        y += 46
        d.line([(L, y), (R, y)], fill=rule, width=2)
        y += 76
    else:
        y += 78
    cost = min(4, 1 + card["atk"] // 80)
    for i in range(cost):
        im.alpha_composite(type_icon(card["type"], 40), (L + i * 45, y - 34))
    T((L + cost * 45 + 14, y), attack, font("text", 44))
    T((R, y + 2), str(card["atk"]), font("text", 58), anchor="rs")

    # footer
    fy = H - 124 if plain else H - 98
    f1, f2, dfn = font("text", 24, 500), font("text", 32), str(card["dfn"])
    T((L, fy), "DEF", f1, sub)
    T((L + 50, fy), dfn, f2)
    if plain:
        T((L, fy - 62), "“" + flavor + "”", font("text", 26, 350, 94), sub)
        d.line([(L, fy - 38), (R, fy - 38)], fill=rule, width=2)
        T((R, fy), "PACKWRIGHT", font("text", 22, 600), sub, "rs")
    else:
        T((L + 84 + f2.getlength(dfn), fy), "“" + flavor + "”", font("text", 23, 350, 94), sub)
    y = H - 62
    d.rounded_rectangle([L, y - 25, L + 62, y + 7], 6, fill=c8(sc), outline=(20, 16, 28), width=2)
    d.text((L + 31, y - 9), card["set_code"], font=font("text", 23), fill=(20, 16, 28), anchor="mm")
    T((L + 76, y), f"{card['card_number']:04d}/1620", font("text", 25, 500))
    used = rarity_mark(d, R, y - 9, tier, ink)
    if not plain:
        T((R - used - 14, y), "PACKWRIGHT", font("text", 20, 600), sub, "rs")
    im.putalpha(Image.fromarray((rr((0, 0, W, H), 44) * 255).astype(np.uint8)))
    return im


# ------------------------------------------------------------ jobs
def load_jobs():
    with open(os.path.join(DB, "cards.json"), encoding="utf8") as f:
        cards = json.load(f)
    extra = os.path.join(DB, "new_cards.json")      # characters added with make --new
    if os.path.exists(extra):
        with open(extra, encoding="utf8") as f:
            cards += json.load(f)
    jobs, seen = [], {}
    for c in cards:     # replay the original seed so every ability and attack stays the same, even after a rename
        off, t = (c["card_number"] - 1) % 27, ORDER.index(c["rarity"])
        rng = random.Random(c.get("seed") or seed_of(f"{c['character_name']}_{c['variant']}_{c['rarity']}_{off}"))
        typ, hp = rng.choice(TYPES)[0], rng.randrange(40, 400, 10) + t * 10
        atk, dfn = rng.randrange(20, 250, 10) + t * 5, rng.randrange(10, 150, 10) + t * 3
        assert (typ, hp, atk, dfn) == (c["type"], c["hp"], c["atk"], c["dfn"]), c["file"]
        attack = f"{rng.choice(A1)} {rng.choice(A2)}"
        ability = f"{rng.choice(A1)} {rng.choice(A2)}"
        effect, flavor = rng.choice(EFFECTS), rng.choice(FLAVOR)
        k = (c["character_name"], c["rarity"])
        seen[k] = seen.get(k, -1) + 1
        jobs.append((c, ability, attack, effect, flavor, seen[k]))
    return jobs


def run(group):
    for j in group:
        dst = os.path.join(OUT, j[0]["rarity_dir"])
        os.makedirs(dst, exist_ok=True)
        render(*j).save(os.path.join(dst, os.path.splitext(j[0]["file"])[0] + ".webp"), quality=88, method=3)
    return len(group)


def render_job(j): return render(*j)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="character ids")
    ap.add_argument("--preview", nargs="*", help="one card per rarity, cycling through these character ids")
    ap.add_argument("--out", default=os.path.join(ROOT, "preview.png"))
    ap.add_argument("--workers", type=int, default=max(1, min(8, (os.cpu_count() or 4) - 3)))
    o = ap.parse_args()
    jobs, t = load_jobs(), time.time()
    if o.preview is not None:
        pick = o.preview or ["tralalero_tralala"]
        got = [next(j for j in jobs if j[0]["rarity"] == r and slug(j[0]["character_name"]) == pick[i % len(pick)])
               for i, r in enumerate(ORDER[:12])]
        with Pool(o.workers) as p:
            ims = p.map(render_job, got, chunksize=1)
        sheet = Image.new("RGB", (6 * 510 + 10, 2 * 710 + 10), (24, 24, 30))
        for i, im in enumerate(ims):
            s = im.resize((500, 700), 1)
            sheet.paste(s, (10 + i % 6 * 510, 10 + i // 6 * 710), s)
        sheet.save(o.out)
        return
    groups = {}
    for j in jobs:
        k = slug(j[0]["character_name"])
        if not o.only or k in o.only:
            groups.setdefault(k, []).append(j)
    n = 0
    with Pool(o.workers) as p:
        for i, k in enumerate(p.imap_unordered(run, groups.values()), 1):
            n += k
            print(f"{i}/{len(groups)} characters, {n} cards, {time.time() - t:.0f}s", flush=True)


if __name__ == "__main__":
    main()
