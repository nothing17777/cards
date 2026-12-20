"""Procedural illustrator for original Packwright brainrot creatures.

Every creature is a species head + an object fused as body/hat + accessories, drawn with shaded cartoon
primitives on a 2x supersampled canvas. All variation is seeded, so the same spec always gives the same art.
"""
import math, random, colorsys, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from art import shade, mix, ell_pts, rrect_pts, star_pts, bezier

INK = (28, 18, 30)
SPECIES = ['cat', 'croc', 'elephant', 'frog', 'shark', 'giraffe', 'owl', 'snail', 'bear', 'duck', 'bunny', 'pig',
           'octopus', 'whale', 'turtle', 'dog', 'monkey', 'bat', 'hippo', 'moose', 'crab', 'fox', 'cow', 'sloth']
OBJECTS = ['cup', 'pizza', 'banana', 'lamp', 'drum', 'cactus', 'donut', 'cheese', 'croissant', 'gelato', 'moka',
           'tomato', 'lemon', 'mushroom', 'bread', 'rocket', 'bottle', 'teapot', 'boot', 'pasta', 'eggplant',
           'melon', 'clock', 'cannoli']


def hsv(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1, max(0, min(1, s)), max(0, min(1, v)))
    return (int(r * 255), int(g * 255), int(b * 255))


class Cv:
    def __init__(s, w, h, ss=2):
        s.w, s.h, s.ss = w, h, ss
        s.im = Image.new('RGB', (w * ss, h * ss))
        s.d = ImageDraw.Draw(s.im)
        s.ox = s.oy = 0.0
        s.k = 1.0

    def tp(s, p): return ((s.ox + p[0] * s.k) * s.ss, (s.oy + p[1] * s.k) * s.ss)
    def lw(s, v): return max(1, int(v * s.k * s.ss))

    def poly(s, pts, col, lw=7, shd=True, ink=INK):
        P = [s.tp(p) for p in pts]
        xs, ys = [p[0] for p in P], [p[1] for p in P]
        pad = s.lw(lw) + 10
        x0, y0 = max(0, int(min(xs)) - pad), max(0, int(min(ys)) - pad)
        x1, y1 = min(s.im.width, int(max(xs)) + pad), min(s.im.height, int(max(ys)) + pad)
        if x1 <= x0 or y1 <= y0:
            return
        m = Image.new('L', (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in P], fill=255)
        s.im.paste(col, (x0, y0), m)
        if shd:
            o = max(3, min(pad - 3, int(min(x1 - x0, y1 - y0) * 0.07)))
            low = ImageChops.multiply(ImageChops.subtract(m, ImageChops.offset(m, -o, -o)).filter(ImageFilter.GaussianBlur(o * .6)), m)
            hi = ImageChops.multiply(ImageChops.subtract(m, ImageChops.offset(m, o, o)).filter(ImageFilter.GaussianBlur(o * .5)), m)
            s.im.paste(shade(col, .6), (x0, y0), low.point(lambda v: int(v * .85)))
            s.im.paste(shade(col, 1.4), (x0, y0), hi.point(lambda v: int(v * .7)))
        if lw:
            s.d.line(P + [P[0]], fill=ink, width=s.lw(lw), joint='curve')

    def ell(s, cx, cy, rx, ry, col, rot=0.0, **kw): s.poly(ell_pts(cx, cy, rx, ry, rot, 40), col, **kw)
    def rr(s, cx, cy, w, h, r, col, rot=0.0, **kw): s.poly(rrect_pts(cx, cy, w, h, r, rot), col, **kw)

    def stroke(s, pts, w, col, ink=INK, ol=5):
        P = [s.tp(p) for p in pts]
        for ww, c in ((w + 2 * ol, ink), (w, col)):
            W = s.lw(ww)
            s.d.line(P, fill=c, width=W, joint='curve')
            for x, y in (P[0], P[-1]):
                s.d.ellipse([x - W / 2, y - W / 2, x + W / 2, y + W / 2], fill=c)

    def line(s, pts, w, col=INK):
        s.d.line([s.tp(p) for p in pts], fill=col, width=s.lw(w), joint='curve')

    def eye(s, cx, cy, r, look=(.25, .2)):
        s.ell(cx, cy, r, r * 1.05, (250, 250, 250), lw=5, shd=False)
        pr = r * .5
        px, py = cx + look[0] * r * .5, cy + look[1] * r * .5
        s.ell(px, py, pr, pr, (20, 15, 25), lw=0, shd=False)
        s.ell(px - pr * .3, py - pr * .3, pr * .3, pr * .3, (255, 255, 255), lw=0, shd=False)


def spec_pal(rng, hue=None, cosmic=False, gold=False):
    h = rng.random() if hue is None else hue
    if gold:
        return dict(body=(235, 190, 70), belly=(255, 236, 160), accent=(190, 70, 50), dark=(120, 80, 20), h=0.12)
    if cosmic:
        return dict(body=hsv(h, .55, .9), belly=hsv(h + .08, .25, 1), accent=hsv(h + .5, .8, 1), dark=hsv(h, .6, .3), h=h)
    return dict(body=hsv(h, rng.uniform(.45, .8), rng.uniform(.75, .98)), belly=hsv(h + rng.uniform(-.05, .08), .22, 1),
                accent=hsv(h + rng.choice([.33, .5, .66]), rng.uniform(.6, .9), .95), dark=hsv(h, .6, .35), h=h)


# ---------------------------------------------------------------- heads
def eyes(c, cx, cy, sp, er, n, rng):
    if n == 1:
        c.eye(cx, cy, er * 1.5, (rng.uniform(-.4, .4), .2))
    elif n == 3:
        c.eye(cx - sp, cy, er * .9); c.eye(cx + sp, cy, er * .9); c.eye(cx, cy - er * 1.6, er * .8)
    else:
        c.eye(cx - sp, cy, er, (.3, .15)); c.eye(cx + sp, cy, er, (-.1, .25) if rng.random() < .5 else (.3, .15))


def mouth(c, cx, cy, w, kind, pal):
    if kind == 0:
        c.stroke(bezier((cx - w, cy), (cx - w * .5, cy + w * .6), (cx + w * .5, cy + w * .6), (cx + w, cy), 10), 6, INK, ol=0)
    elif kind == 1:
        c.poly(ell_pts(cx, cy + w * .2, w * .7, w * .55, 0, 24), (70, 20, 40), lw=5, shd=False)
        c.ell(cx, cy + w * .5, w * .4, w * .25, (240, 110, 130), lw=0, shd=False)
    elif kind == 2:
        c.stroke(bezier((cx - w, cy), (cx - w * .5, cy + w * .4), (cx + w * .5, cy + w * .4), (cx + w, cy), 10), 6, INK, ol=0)
        c.ell(cx, cy + w * .45, w * .35, w * .4, (240, 100, 130), lw=4, shd=False)
    else:
        c.poly([(cx - w, cy - 6), (cx + w, cy - 6), (cx, cy + w * .8)], (255, 255, 255), lw=5, shd=False)


def head(c, sp, cx, cy, r, pal, rng, ne, mk):
    b, bl, ac, dk = pal['body'], pal['belly'], pal['accent'], pal['dark']
    ey = cy - r * .12
    if sp in ('cat', 'fox'):
        for sgn in (-1, 1):
            c.poly([(cx + sgn * r * .95, cy - r * .1), (cx + sgn * r * .75, cy - r * 1.35), (cx + sgn * r * .1, cy - r * .85)], b)
            c.poly([(cx + sgn * r * .8, cy - r * .3), (cx + sgn * r * .72, cy - r * 1.05), (cx + sgn * r * .35, cy - r * .75)], ac, lw=0, shd=False)
        c.ell(cx, cy, r * 1.1, r, b)
        if sp == 'fox':
            c.poly([(cx - r * 1.05, cy + r * .1), (cx, cy + r * 1.0), (cx + r * 1.05, cy + r * .1), (cx, cy + r * .35)], bl, lw=0, shd=False)
        c.ell(cx, cy + r * .35, r * .5, r * .33, bl, lw=0, shd=False)
        c.poly([(cx - 16, cy + r * .2), (cx + 16, cy + r * .2), (cx, cy + r * .38)], ac, lw=4, shd=False)
        for sgn in (-1, 1):
            for k in (-1, 0, 1):
                c.line([(cx + sgn * r * .5, cy + r * .4 + k * 8), (cx + sgn * r * 1.25, cy + r * .35 + k * 22)], 3)
        eyes(c, cx, ey, r * .45, r * .26, ne, rng); mouth(c, cx, cy + r * .55, r * .22, mk % 3, pal)
    elif sp == 'croc':
        c.ell(cx, cy, r * 1.15, r * .85, b)
        for sgn in (-1, 1):
            c.ell(cx + sgn * r * .55, cy - r * .7, r * .34, r * .34, b)
        c.rr(cx, cy + r * .4, r * 1.7, r * .75, 40, b)
        teeth = []
        x = cx - r * .8
        for i in range(8):
            teeth += [(x + i * r * .2, cy + r * .72), (x + i * r * .2 + r * .1, cy + r * .95)]
        c.poly([(cx - r * .8, cy + r * .72)] + teeth + [(cx + r * .8, cy + r * .72)], (255, 255, 255), lw=4, shd=False)
        for sgn in (-1, 1):
            c.ell(cx + sgn * r * .3, cy + r * .2, 8, 6, dk, lw=0, shd=False)
        eyes(c, cx, cy - r * .7, r * .55, r * .22, ne if ne != 3 else 2, rng)
    elif sp == 'elephant':
        for sgn in (-1, 1):
            c.ell(cx + sgn * r * 1.15, cy, r * .65, r * .85, b)
            c.ell(cx + sgn * r * 1.12, cy, r * .42, r * .6, ac, lw=0, shd=False)
        c.ell(cx, cy, r * 1.0, r, b)
        c.stroke(bezier((cx, cy + r * .1), (cx, cy + r * 1.1), (cx + r * .9, cy + r * 1.2), (cx + r * .7, cy + r * .7), 14), r * .42, b)
        for sgn in (-1, 1):
            c.poly([(cx + sgn * r * .3, cy + r * .45), (cx + sgn * r * .45, cy + r * .95), (cx + sgn * r * .15, cy + r * .6)], (255, 250, 235), lw=4, shd=False)
        eyes(c, cx, ey, r * .42, r * .22, ne, rng)
    elif sp == 'frog':
        c.ell(cx, cy + r * .1, r * 1.2, r * .85, b)
        for sgn in (-1, 1):
            c.ell(cx + sgn * r * .6, cy - r * .75, r * .38, r * .38, b)
        c.ell(cx, cy + r * .35, r * 1.0, r * .5, bl, lw=0, shd=False)
        eyes(c, cx, cy - r * .75, r * .6, r * .27, ne if ne != 3 else 2, rng)
        c.stroke(bezier((cx - r * .8, cy + r * .3), (cx - r * .4, cy + r * .75), (cx + r * .4, cy + r * .75), (cx + r * .8, cy + r * .3), 12), 7, INK, ol=0)
        c.ell(cx - r * .25, cy + r * .1, 7, 5, dk, lw=0, shd=False); c.ell(cx + r * .25, cy + r * .1, 7, 5, dk, lw=0, shd=False)
    elif sp == 'shark':
        c.poly([(cx - r * .25, cy - r * .85), (cx + r * .1, cy - r * 1.75), (cx + r * .55, cy - r * .8)], dk)
        c.ell(cx, cy, r * 1.2, r, b)
        c.ell(cx, cy + r * .4, r * .95, r * .5, bl, lw=0, shd=False)
        z = [(cx - r * .8 + i * r * .2, cy + (r * .3 if i % 2 == 0 else r * .6)) for i in range(9)]
        c.poly(z + [(cx + r * .8, cy + r * .2), (cx - r * .8, cy + r * .2)], (255, 255, 255), lw=4, shd=False)
        for k in range(3):
            c.line([(cx - r * 1.05, cy + r * .0 + k * 18), (cx - r * .88, cy + r * .02 + k * 18)], 4)
        eyes(c, cx, ey - r * .1, r * .5, r * .22, ne, rng)
    elif sp == 'giraffe':
        for sgn in (-1, 1):
            c.line([(cx + sgn * r * .35, cy - r * .8), (cx + sgn * r * .45, cy - r * 1.3)], 8)
            c.ell(cx + sgn * r * .45, cy - r * 1.33, 12, 12, ac, lw=4, shd=False)
            c.ell(cx + sgn * r * 1.0, cy - r * .2, r * .38, r * .22, b, rot=sgn * .5)
        c.ell(cx, cy, r * .95, r * .95, b)
        c.ell(cx, cy + r * .4, r * .6, r * .4, bl, lw=0, shd=False)
        for (dx, dy) in ((-.6, -.4), (.55, -.55), (.7, .1), (-.7, .2)):
            c.ell(cx + dx * r, cy + dy * r, r * .13, r * .11, dk, lw=0, shd=False)
        for sgn in (-1, 1):
            c.ell(cx + sgn * r * .2, cy + r * .45, 6, 8, dk, lw=0, shd=False)
        eyes(c, cx, ey, r * .42, r * .24, ne, rng); mouth(c, cx, cy + r * .65, r * .2, mk % 3, pal)
    elif sp == 'owl':
        for sgn in (-1, 1):
            c.poly([(cx + sgn * r * .95, cy - r * .5), (cx + sgn * r * .8, cy - r * 1.3), (cx + sgn * r * .3, cy - r * .85)], b)
        c.ell(cx, cy, r * 1.1, r * 1.05, b)
        for sgn in (-1, 1):
            c.ell(cx + sgn * r * .45, ey, r * .45, r * .45, bl, lw=5, shd=False)
        eyes(c, cx, ey, r * .45, r * .3, ne if ne != 3 else 2, rng)
        c.poly([(cx - 22, cy + r * .2), (cx + 22, cy + r * .2), (cx, cy + r * .6)], (250, 170, 40), lw=5, shd=False)
    elif sp == 'snail':
        c.ell(cx + r * .2, cy + r * .1, r * 1.0, r * 1.05, b)
        for sgn in (-1, 1):
            c.stroke([(cx + sgn * r * .35, cy - r * .5), (cx + sgn * r * .5, cy - r * 1.2)], 10, b)
        c.ell(cx - r * .55, cy + r * .2, r * .65, r * .65, ac)
        c.ell(cx - r * .55, cy + r * .2, r * .4, r * .4, shade(ac, 1.25), lw=3, shd=False)
        c.ell(cx - r * .55, cy + r * .2, r * .18, r * .18, shade(ac, .8), lw=3, shd=False)
        c.eye(cx + r * .25, cy - r * 1.25, r * .28); c.eye(cx + r * .5 + r * .0, cy - r * 1.25, r * .28)
        mouth(c, cx + r * .5, cy + r * .45, r * .22, 0, pal)
    elif sp in ('bear', 'monkey', 'sloth'):
        er = r * .3
        for sgn in (-1, 1):
            c.ell(cx + sgn * r * .85, cy - r * .7, er * (1.5 if sp == 'monkey' else 1.1), er * (1.5 if sp == 'monkey' else 1.1), b)
            c.ell(cx + sgn * r * .85, cy - r * .7, er * .6, er * .6, ac if sp == 'monkey' else bl, lw=0, shd=False)
        c.ell(cx, cy, r * 1.08, r * 1.0, b)
        if sp == 'monkey':
            c.ell(cx, cy + r * .15, r * .8, r * .7, bl, lw=0, shd=False)
        if sp == 'sloth':
            for sgn in (-1, 1):
                c.ell(cx + sgn * r * .45, ey, r * .3, r * .24, dk, rot=sgn * .5, lw=0, shd=False)
        c.ell(cx, cy + r * .38, r * .5, r * .36, bl, lw=0, shd=False)
        c.ell(cx, cy + r * .28, 15, 11, INK, lw=0, shd=False)
        eyes(c, cx, ey, r * .43, r * .24, ne, rng); mouth(c, cx, cy + r * .62, r * .2, mk % 3, pal)
    elif sp == 'duck':
        c.ell(cx, cy, r * 1.05, r * 1.0, b)
        c.ell(cx, cy + r * .4, r * .8, r * .38, (250, 170, 40), shd=True)
        c.line([(cx - r * .6, cy + r * .4), (cx + r * .6, cy + r * .4)], 4)
        c.ell(cx - r * .25, cy + r * .28, 6, 5, dk, lw=0, shd=False); c.ell(cx + r * .25, cy + r * .28, 6, 5, dk, lw=0, shd=False)
        c.stroke(bezier((cx, cy - r), (cx - 10, cy - r * 1.3), (cx + 20, cy - r * 1.3), (cx + 10, cy - r * 1.45), 8), 10, b)
        eyes(c, cx, ey - r * .1, r * .42, r * .24, ne, rng)
    elif sp in ('bunny', 'dog', 'cow', 'pig', 'moose', 'hippo'):
        for sgn in (-1, 1):
            if sp == 'bunny':
                c.ell(cx + sgn * r * .45, cy - r * 1.25, r * .24, r * .85, b, rot=sgn * .12)
                c.ell(cx + sgn * r * .45, cy - r * 1.2, r * .12, r * .6, ac, rot=sgn * .12, lw=0, shd=False)
            elif sp == 'dog':
                c.ell(cx + sgn * r * 1.0, cy + r * .1, r * .35, r * .7, dk, rot=sgn * .25)
            elif sp == 'cow':
                c.ell(cx + sgn * r * 1.1, cy - r * .2, r * .45, r * .22, b, rot=sgn * -.3)
                c.poly([(cx + sgn * r * .4, cy - r * .85), (cx + sgn * r * .5, cy - r * 1.3), (cx + sgn * r * .7, cy - r * .8)], (250, 240, 210))
            elif sp == 'pig':
                c.poly([(cx + sgn * r * .95, cy - r * .3), (cx + sgn * r * .8, cy - r * 1.05), (cx + sgn * r * .25, cy - r * .85)], b)
            elif sp == 'moose':
                pts = [(cx + sgn * r * .55, cy - r * .8), (cx + sgn * r * 1.2, cy - r * 1.3), (cx + sgn * r * 1.9, cy - r * 1.2),
                       (cx + sgn * r * 1.5, cy - r * 1.0), (cx + sgn * r * 1.95, cy - r * .7), (cx + sgn * r * 1.2, cy - r * .95), (cx + sgn * r * .7, cy - r * .65)]
                c.poly(pts, (205, 160, 100))
            elif sp == 'hippo':
                c.ell(cx + sgn * r * .75, cy - r * .85, r * .22, r * .22, b)
        c.ell(cx, cy, r * 1.08, r * 1.0, b)
        if sp == 'cow':
            c.ell(cx - r * .55, cy - r * .35, r * .3, r * .25, dk, lw=0, shd=False)
        mz = {'bunny': .3, 'dog': .45, 'cow': .6, 'pig': .5, 'moose': .55, 'hippo': .7}[sp]
        c.ell(cx, cy + r * .38, r * mz, r * .38, ac if sp in ('pig', 'cow') else bl, lw=5, shd=False)
        c.ell(cx - r * mz * .4, cy + r * .38, 8, 11, INK, lw=0, shd=False); c.ell(cx + r * mz * .4, cy + r * .38, 8, 11, INK, lw=0, shd=False)
        eyes(c, cx, ey, r * .45, r * .25, ne, rng)
    elif sp == 'octopus':
        c.ell(cx, cy - r * .1, r * 1.15, r * 1.15, b)
        for (dx, dy) in ((-.5, -.7), (.4, -.8), (.7, -.2), (-.7, -.2)):
            c.ell(cx + dx * r, cy + dy * r, r * .13, r * .13, bl, lw=0, shd=False)
        eyes(c, cx, ey, r * .45, r * .26, ne, rng); mouth(c, cx, cy + r * .55, r * .2, mk % 3, pal)
    elif sp == 'whale':
        c.stroke(bezier((cx, cy - r), (cx - 30, cy - r * 1.4), (cx + 30, cy - r * 1.4), (cx - 10, cy - r * 1.7), 8), 8, (150, 220, 255))
        c.ell(cx, cy, r * 1.25, r * 1.0, b)
        c.ell(cx, cy + r * .45, r * 1.1, r * .45, bl, lw=0, shd=False)
        eyes(c, cx, ey, r * .55, r * .24, ne if ne != 3 else 2, rng)
        mouth(c, cx, cy + r * .55, r * .3, 0, pal)
    elif sp == 'turtle':
        c.ell(cx, cy - r * .7, r * 1.05, r * .75, (90, 150, 80))
        for dx in (-.55, 0, .55):
            c.ell(cx + dx * r, cy - r * .75, r * .17, r * .12, (60, 110, 60), lw=0, shd=False)
        c.ell(cx, cy, r * 1.0, r * .9, b)
        c.ell(cx, cy + r * .35, r * .55, r * .35, bl, lw=0, shd=False)
        eyes(c, cx, ey, r * .42, r * .24, ne, rng); mouth(c, cx, cy + r * .5, r * .22, mk % 3, pal)
    elif sp == 'bat':
        for sgn in (-1, 1):
            c.poly([(cx + sgn * r * .3, cy), (cx + sgn * r * 2.0, cy - r * .7), (cx + sgn * r * 1.7, cy - r * .1), (cx + sgn * r * 1.9, cy + r * .5),
                    (cx + sgn * r * 1.2, cy + r * .2), (cx + sgn * r * .9, cy + r * .75)], ac)
            c.poly([(cx + sgn * r * .95, cy - r * .5), (cx + sgn * r * .8, cy - r * 1.4), (cx + sgn * r * .2, cy - r * .85)], b)
        c.ell(cx, cy, r * 1.0, r * .95, b)
        for sgn in (-1, 1):
            c.poly([(cx + sgn * 12, cy + r * .45), (cx + sgn * 22, cy + r * .85), (cx + sgn * 32, cy + r * .45)], (255, 255, 255), lw=3, shd=False)
        eyes(c, cx, ey, r * .42, r * .25, ne, rng)
    elif sp == 'crab':
        for sgn in (-1, 1):
            c.stroke([(cx + sgn * r * .8, cy), (cx + sgn * r * 1.5, cy - r * .5)], 14, ac)
            c.poly([(cx + sgn * r * 1.5, cy - r * .5), (cx + sgn * r * 2.0, cy - r * 1.0), (cx + sgn * r * 1.9, cy - r * .35), (cx + sgn * r * 1.6, cy - r * .2)], ac)
            c.stroke([(cx + sgn * r * .3, cy - r * .7), (cx + sgn * r * .4, cy - r * 1.25)], 10, b)
        c.ell(cx, cy, r * 1.2, r * .9, ac)
        c.eye(cx - r * .4, cy - r * 1.3, r * .26); c.eye(cx + r * .4, cy - r * 1.3, r * .26)
        mouth(c, cx, cy + r * .2, r * .3, mk % 3, pal)
    else:
        c.ell(cx, cy, r, r, b); eyes(c, cx, ey, r * .45, r * .25, ne, rng)


# ---------------------------------------------------------------- objects (body shapes)
def obj(c, kind, cx, cy, s, pal, rng):
    def P(pts): return [(cx + x * s, cy + y * s) for x, y in pts]
    lwx = max(3, 7 * s)
    if kind == 'cup':
        c.poly(P([(-125, -110), (125, -110), (90, 150), (-90, 150)]), (245, 240, 230), lw=lwx)
        c.poly(P([(-120, -40), (120, -40), (108, 10), (-108, 10)]), pal['accent'], lw=0, shd=False)
        c.ell(cx, cy - 110 * s, 125 * s, 28 * s, (110, 60, 35), lw=lwx)
        c.ell(cx, cy - 112 * s, 80 * s, 14 * s, (200, 150, 100), lw=0, shd=False)
        c.stroke([(cx + 118 * s, cy - 70 * s), (cx + 190 * s, cy - 40 * s), (cx + 100 * s, cy + 40 * s)], 18 * s, (245, 240, 230), ol=5 * s)
    elif kind == 'pizza':
        c.poly(P([(-155, -120), (155, -120), (0, 175)]), (250, 200, 70), lw=lwx)
        c.rr(cx, cy - 120 * s, 320 * s, 38 * s, 18 * s, (220, 150, 70), lw=lwx)
        for (x, y) in ((-60, -60), (55, -50), (0, 20), (-25, 80), (30, 60)):
            c.ell(cx + x * s, cy + y * s, 22 * s, 22 * s, (200, 50, 50), lw=max(2, 4 * s))
    elif kind == 'banana':
        pts = bezier((-60, -150), (-170, -20), (-120, 160), (60, 190), 18)
        c.stroke([(cx + x * s, cy + y * s) for x, y in pts], 120 * s, (250, 215, 60), ol=6 * s)
        c.ell(cx - 60 * s, cy - 150 * s, 18 * s, 14 * s, (90, 60, 30), lw=0, shd=False)
    elif kind == 'lamp':
        c.poly(P([(-80, -130), (80, -130), (150, 10), (-150, 10)]), pal['accent'], lw=lwx)
        c.rr(cx, cy + 80 * s, 26 * s, 130 * s, 8 * s, (200, 200, 205), lw=lwx)
        c.ell(cx, cy + 150 * s, 90 * s, 20 * s, (120, 120, 130), lw=lwx)
    elif kind == 'drum':
        c.rr(cx, cy + 20 * s, 270 * s, 260 * s, 26 * s, pal['accent'], lw=lwx)
        for x in range(-100, 101, 50):
            c.poly(P([(x, -100), (x + 25, 140), (x - 25, 140)]), (240, 230, 210), lw=0, shd=False)
        c.ell(cx, cy - 110 * s, 135 * s, 30 * s, (245, 240, 230), lw=lwx)
        c.ell(cx, cy + 150 * s, 135 * s, 24 * s, (200, 190, 180), lw=lwx)
    elif kind == 'cactus':
        c.rr(cx, cy + 20 * s, 190 * s, 330 * s, 90 * s, (70, 170, 90), lw=lwx)
        c.stroke(P([(-90, 20), (-150, 20), (-150, -70)]), 52 * s, (70, 170, 90), ol=6 * s)
        c.stroke(P([(90, 60), (150, 60), (150, -20)]), 52 * s, (70, 170, 90), ol=6 * s)
        for (x, y) in ((-40, -90), (40, -30), (-30, 60), (45, 110), (-45, 150)):
            c.line([(cx + x * s, cy + y * s), (cx + (x + 10) * s, cy + (y - 14) * s)], 4 * s, (250, 250, 220))
    elif kind == 'donut':
        c.ell(cx, cy + 20 * s, 165 * s, 160 * s, (225, 170, 95), lw=lwx)
        c.ell(cx, cy + 5 * s, 150 * s, 135 * s, pal['accent'], lw=lwx)
        c.ell(cx, cy + 5 * s, 55 * s, 48 * s, (35, 25, 50), lw=lwx, shd=False)
        for i in range(10):
            a = i * .63
            c.rr(cx + math.cos(a) * 105 * s, cy + 5 * s + math.sin(a) * 90 * s, 22 * s, 7 * s, 3 * s, hsv(i * .13, .6, 1), rot=a, lw=0, shd=False)
    elif kind == 'cheese':
        c.poly(P([(-160, 120), (160, 120), (160, -40), (-140, -130)]), (250, 205, 70), lw=lwx)
        c.poly(P([(-160, 120), (160, 120), (160, 160), (-160, 160)]), (230, 170, 50), lw=lwx)
        for (x, y, r_) in ((-70, 10, 28), (60, 40, 22), (90, -30, 16), (-20, 80, 16)):
            c.ell(cx + x * s, cy + y * s, r_ * s, r_ * s, (210, 150, 40), lw=max(2, 4 * s), shd=False)
    elif kind == 'croissant':
        for i, a in enumerate((-.9, -.45, 0, .45, .9)):
            x, y = math.sin(a) * 120, -math.cos(a) * 40 + 40
            c.ell(cx + x * s, cy + y * s, (62 - abs(a) * 14) * s, (95 - abs(a) * 12) * s, (225, 160, 70) if i % 2 else (235, 180, 90), rot=a * 1.0, lw=lwx)
    elif kind == 'gelato':
        c.poly(P([(-90, -10), (90, -10), (0, 190)]), (225, 175, 100), lw=lwx)
        for k in range(3):
            c.line(P([(-70 + k * 50, 0), (0, 170 - k * 20)]), 3 * s, (170, 120, 60))
        c.ell(cx, cy - 20 * s, 105 * s, 85 * s, pal['accent'], lw=lwx)
        c.ell(cx, cy - 95 * s, 80 * s, 68 * s, shade(pal['accent'], 1.3), lw=lwx)
        c.ell(cx + 22 * s, cy - 150 * s, 14 * s, 14 * s, (210, 30, 50), lw=max(2, 4 * s))
    elif kind == 'moka':
        c.poly(P([(-90, -40), (90, -40), (140, 160), (-140, 160)]), (190, 195, 205), lw=lwx)
        c.poly(P([(-90, -40), (90, -40), (60, -120), (-60, -120)]), (150, 155, 170), lw=lwx)
        c.rr(cx, cy - 135 * s, 70 * s, 26 * s, 8 * s, (40, 35, 45), lw=lwx)
        c.stroke(P([(110, -80), (190, -60), (130, 90)]), 22 * s, (40, 35, 45), ol=4 * s)
        c.poly(P([(-60, 150), (60, 150), (80, 40), (-80, 40)]), pal['accent'], lw=0, shd=False)
    elif kind == 'tomato':
        c.ell(cx, cy + 20 * s, 170 * s, 150 * s, (225, 55, 50), lw=lwx)
        c.poly(star_pts(cx, cy - 125 * s, 70 * s, 22 * s, 6), (60, 160, 70), lw=lwx)
    elif kind == 'lemon':
        c.poly(ell_pts(cx, cy + 10 * s, 120 * s, 165 * s, 0, 40) + [], (250, 225, 70), lw=lwx)
        c.poly(P([(-16, -150), (0, -195), (16, -150)]), (250, 225, 70), lw=lwx)
        c.poly(P([(-16, 170), (0, 205), (16, 170)]), (250, 225, 70), lw=lwx)
        c.ell(cx + 40 * s, cy - 20 * s, 14 * s, 8 * s, (255, 250, 200), lw=0, shd=False)
    elif kind == 'mushroom':
        c.rr(cx, cy + 80 * s, 120 * s, 190 * s, 40 * s, (245, 235, 215), lw=lwx)
        c.poly(ell_pts(cx, cy - 30 * s, 190 * s, 120 * s, 0, 40)[:21] + [(cx - 190 * s, cy - 30 * s)], pal['accent'], lw=lwx)
        for (x, y, r_) in ((-80, -80, 24), (30, -100, 30), (100, -50, 20)):
            c.ell(cx + x * s, cy + y * s, r_ * s, r_ * s * .85, (255, 250, 240), lw=0, shd=False)
    elif kind == 'bread':
        c.rr(cx, cy + 20 * s, 300 * s, 250 * s, 100 * s, (220, 160, 80), lw=lwx)
        for x in (-70, 0, 70):
            c.line(P([(x - 20, -40), (x + 15, 10)]), 8 * s, (160, 100, 40))
    elif kind == 'rocket':
        c.poly(P([(-110, 40), (-190, 170), (-60, 130)]), pal['accent'], lw=lwx)
        c.poly(P([(110, 40), (190, 170), (60, 130)]), pal['accent'], lw=lwx)
        c.ell(cx, cy + 10 * s, 105 * s, 180 * s, (240, 240, 245), lw=lwx)
        c.poly(P([(-90, -100), (0, -215), (90, -100)]), pal['accent'], lw=lwx)
        c.ell(cx, cy + 15 * s, 44 * s, 44 * s, (110, 200, 250), lw=lwx)
        c.poly(P([(-50, 175), (0, 250), (50, 175)]), (255, 170, 40), lw=lwx)
    elif kind == 'bottle':
        c.rr(cx, cy + 60 * s, 190 * s, 250 * s, 50 * s, (60, 170, 110), lw=lwx)
        c.rr(cx, cy - 100 * s, 70 * s, 120 * s, 16 * s, (60, 170, 110), lw=lwx)
        c.rr(cx, cy - 170 * s, 84 * s, 28 * s, 8 * s, (220, 190, 80), lw=lwx)
        c.rr(cx, cy + 70 * s, 150 * s, 100 * s, 12 * s, (250, 240, 215), lw=0, shd=False)
    elif kind == 'teapot':
        c.ell(cx, cy + 30 * s, 160 * s, 130 * s, (235, 235, 240), lw=lwx)
        c.ell(cx, cy + 30 * s, 160 * s, 40 * s, pal['accent'], lw=0, shd=False)
        c.stroke(P([(140, 20), (220, -30), (200, -90)]), 26 * s, (235, 235, 240), ol=5 * s)
        c.stroke(P([(-140, -10), (-215, 10), (-150, 90)]), 18 * s, (235, 235, 240), ol=5 * s)
        c.ell(cx, cy - 110 * s, 70 * s, 22 * s, (235, 235, 240), lw=lwx)
        c.ell(cx, cy - 138 * s, 18 * s, 18 * s, pal['accent'], lw=lwx)
    elif kind == 'boot':
        c.poly(P([(-70, -150), (70, -150), (75, 30), (190, 80), (190, 150), (-85, 150)]), (150, 95, 60), lw=lwx)
        c.rr(cx + 50 * s, cy + 140 * s, 270 * s, 26 * s, 8 * s, (50, 40, 45), lw=lwx)
        for y in (-80, -30, 20):
            c.line(P([(-30, y), (30, y)]), 6 * s, (240, 230, 200))
    elif kind == 'pasta':
        c.poly(P([(-140, 20), (140, 20), (100, 160), (-100, 160)]), (240, 240, 245), lw=lwx)
        for i in range(14):
            pts = [(cx + (-120 + i * 18 + 20 * math.sin(j * .9 + i)) * s, cy + (20 - j * 20) * s) for j in range(8)]
            c.stroke(pts, 14 * s, (250, 215, 110), ol=2 * s)
        c.ell(cx - 50 * s, cy - 60 * s, 24 * s, 24 * s, (210, 50, 50), lw=max(2, 4 * s))
    elif kind == 'eggplant':
        c.poly(ell_pts(cx, cy + 40 * s, 120 * s, 170 * s, .15, 40), (120, 60, 160), lw=lwx)
        c.poly(star_pts(cx - 10 * s, cy - 120 * s, 70 * s, 28 * s, 6), (70, 160, 80), lw=lwx)
    elif kind == 'melon':
        c.poly(ell_pts(cx, cy - 10 * s, 170 * s, 170 * s, 0, 40)[20:] + [], (70, 150, 80), lw=lwx)
        c.poly(ell_pts(cx, cy - 10 * s, 150 * s, 150 * s, 0, 40)[20:], (245, 90, 100), lw=0)
        for (x, y) in ((-80, 50), (0, 90), (70, 40), (-20, 20)):
            c.ell(cx + x * s, cy + y * s, 8 * s, 12 * s, (30, 20, 30), lw=0, shd=False)
    elif kind == 'clock':
        c.ell(cx, cy + 10 * s, 160 * s, 160 * s, (240, 235, 220), lw=lwx)
        c.ell(cx, cy + 10 * s, 128 * s, 128 * s, (250, 248, 240), lw=3, shd=False)
        c.line([(cx, cy + 10 * s), (cx, cy - 90 * s)], 8 * s); c.line([(cx, cy + 10 * s), (cx + 60 * s, cy + 40 * s)], 8 * s)
        c.ell(cx - 100 * s, cy - 130 * s, 40 * s, 40 * s, pal['accent'], lw=lwx); c.ell(cx + 100 * s, cy - 130 * s, 40 * s, 40 * s, pal['accent'], lw=lwx)
    else:  # cannoli
        c.rr(cx, cy + 10 * s, 330 * s, 130 * s, 60 * s, (225, 165, 85), rot=-.35, lw=lwx)
        for dx in (-150, 150):
            c.ell(cx + dx * s * .9, cy + 10 * s - dx * s * .35, 50 * s, 58 * s, (255, 245, 230), rot=-.35, lw=lwx)


# ---------------------------------------------------------------- accessories
def sparkle(c, x, y, r, col=(255, 255, 255)):
    c.poly(star_pts(x, y, r, r * .18, 4, -math.pi / 2), col, lw=0, shd=False)


def crown(c, x, y, s, col=(250, 205, 70)):
    c.poly([(x - 70 * s, y), (x - 80 * s, y - 70 * s), (x - 40 * s, y - 35 * s), (x, y - 85 * s), (x + 40 * s, y - 35 * s), (x + 80 * s, y - 70 * s), (x + 70 * s, y)], col, lw=6)
    for dx in (-70, 0, 70):
        c.ell(x + dx * s, y - (60 if dx == 0 else 55) * s - (25 if dx == 0 else 0), 9 * s, 9 * s, (220, 50, 80), lw=3, shd=False)


def halo(c, x, y, s):
    c.ell(x, y, 90 * s, 22 * s, (255, 240, 150), lw=6, shd=False)
    c.ell(x, y, 66 * s, 11 * s, (40, 30, 50), lw=0, shd=False)


def wings(c, pal, cy, span=1.0, feather=None):
    col = feather or (250, 250, 255)
    for sgn in (-1, 1):
        pts = [(sgn * 120, cy - 40)]
        for i in range(5):
            pts.append((sgn * (200 + i * 38 * span), cy - 150 + i * 60))
            pts.append((sgn * (160 + i * 28 * span), cy - 110 + i * 62))
        pts.append((sgn * 120, cy + 60))
        c.poly(pts, col, lw=6)


# ---------------------------------------------------------------- backgrounds
def noise(rng, w, h, scale, octs=4):
    acc = np.zeros((h, w), np.float32)
    a = 1.0
    for o in range(octs):
        n = max(2, int(scale * 2 ** o))
        g = rng.rand(int(n * h / w) + 2, n).astype(np.float32)
        acc += np.asarray(Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255 * a
        a *= .5
    return acc / acc.max()


def background(w, h, kind, hue, seed):
    rng = np.random.RandomState(seed % (2 ** 31))
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    c1, c2 = np.array(hsv(hue, .55, .55)) / 255, np.array(hsv(hue + .12, .6, 1.0)) / 255
    t = (y / h)[..., None]
    img = c1 * (1 - t) + c2 * t
    cx, cy = w * .5, h * .45
    if kind == 'sunburst':
        a = np.arctan2(y - cy, x - cx)
        m = (np.sin(a * 12) > 0).astype(np.float32)[..., None]
        img = img * (1 - m * .28) + np.array([1, 1, 1]) * m * .12
    elif kind == 'stripes':
        m = (((x + y) / (w / 9)).astype(int) % 2)[..., None].astype(np.float32)
        img = img * (1 - m * .25) + c2 * m * .15
    elif kind == 'dots':
        m = ((((x / (w / 14)) % 1) - .5) ** 2 + (((y / (w / 14)) % 1) - .5) ** 2 < .08).astype(np.float32)[..., None]
        img = img * (1 - m * .3) + np.array([1, 1, 1]) * m * .18
    elif kind == 'checker':
        m = ((x / (w / 8)).astype(int) + (y / (w / 8)).astype(int)) % 2
        img = img * (1 - m[..., None] * .25)
    elif kind == 'grid':
        gx = np.abs(((x / (w / 12)) % 1) - .5) > .46
        gy = np.abs(((y / (w / 12)) % 1) - .5) > .46
        m = (gx | gy).astype(np.float32)[..., None]
        img = img * .7 + m * np.array(hsv(hue + .5, .5, 1)) / 255 * .55
    elif kind in ('nebula', 'cosmic'):
        n1, n2 = noise(rng, w, h, 3, 5), noise(rng, w, h, 5, 4)
        p = np.array([hsv(hue, .8, .12), hsv(hue + .08, .8, .45), hsv(hue + .4, .7, .85), hsv(hue + .15, .4, 1)]) / 255
        tt = np.clip(n1 * 1.5 - .25, 0, .999) * 3
        i = tt.astype(int); f = (tt - i)[..., None]
        img = p[i] * (1 - f) + p[np.minimum(i + 1, 3)] * f
        img *= (.65 + n2[..., None] * .55)
        st = (rng.rand(h, w) > .9985).astype(np.float32)
        st = np.asarray(Image.fromarray((st * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.3)), np.float32) / 255
        img = img + st[..., None] * 8
    elif kind == 'clouds':
        n = noise(rng, w, h, 3, 4)
        m = np.clip((n - .55) * 4, 0, 1)[..., None]
        img = img * (1 - m * .6) + m * .6
    elif kind == 'waves':
        m = (np.sin(x / (w / 10) + np.sin(y / (h / 7)) * 2) > .3).astype(np.float32)[..., None]
        img = img * (1 - m * .22) + c2 * m * .2
    elif kind == 'confetti':
        for _ in range(70):
            px, py = rng.rand() * w, rng.rand() * h
            col = np.array(hsv(rng.rand(), .7, 1)) / 255
            r = int(rng.uniform(5, 14)); x0, y0 = int(px), int(py)
            img[max(0, y0 - r):y0 + r, max(0, x0 - r // 2):x0 + r // 2] = col
    vig = 1 - .35 * (((x - w / 2) / w) ** 2 + ((y - h / 2) / h) ** 2) * 2.2
    return Image.fromarray((np.clip(img * vig[..., None], 0, 1) * 255).astype(np.uint8))


BGS = ['sunburst', 'stripes', 'dots', 'checker', 'grid', 'clouds', 'waves', 'confetti', 'nebula']


# ---------------------------------------------------------------- creature
def draw_art(spec, w, h):
    """spec: dict with seed, species, object, mode, bg, hue, eyes, mouth, extras(list), cosmic, gold, scale"""
    rng = random.Random(spec['seed'])
    pal = spec.get('pal') or spec_pal(rng, spec.get('hue'), spec.get('cosmic', False), spec.get('gold', False))
    bgk = spec.get('bg', 'sunburst')
    bg = background(w, h, bgk, spec.get('bg_hue', pal['h'] + .45), spec['seed'])
    c = Cv(w, h)
    c.im = bg.resize((w * c.ss, h * c.ss), Image.BICUBIC)
    c.d = ImageDraw.Draw(c.im)
    k = min(w / 760, h / 700) * spec.get('scale', 1.0)
    c.k = k
    c.ox, c.oy = w / 2, h * spec.get('cy', .5) - 60 * k
    ex = spec.get('extras', [])
    ne, mk = spec.get('eyes', 2), spec.get('mouth', 0)
    sp, ob, mode = spec['species'], spec['object'], spec.get('mode', 'body')
    # ground shadow
    c.ell(0, 335, 210, 26, (0, 0, 0), lw=0, shd=False)
    sh = Image.new('L', c.im.size, 0)
    # aura behind
    if 'aura' in ex:
        g = Image.new('RGB', c.im.size, hsv(pal['h'] + .5, .6, 1))
        m = Image.new('L', c.im.size, 0)
        ImageDraw.Draw(m).ellipse([c.tp((-300, -260)), c.tp((300, 360))], fill=130)
        m = m.filter(ImageFilter.GaussianBlur(60 * k * c.ss))
        c.im.paste(g, (0, 0), m)
        c.d = ImageDraw.Draw(c.im)
    if 'wings' in ex:
        wings(c, pal, 80, 1.0, spec.get('wing_col'))
    if 'cape' in ex:
        c.poly([(-150, -30), (150, -30), (230, 330), (-230, 330)], pal['accent'], lw=7)
    # legs / tentacles
    if sp == 'octopus':
        for i in range(6):
            x = -140 + i * 56
            c.stroke(bezier((x * .6, 150), (x, 260), (x * 1.3 + (20 if i % 2 else -20), 300), (x * 1.5, 330), 10), 34, pal['body'])
    else:
        for sgn in (-1, 1):
            c.rr(sgn * 70, 275, 62, 90, 28, pal['dark'] if mode == 'body' else pal['body'])
            c.ell(sgn * 74, 322, 52, 24, shade(pal['body'], .8))
    # body
    if mode == 'body':
        obj(c, ob, 0, 105, .95, pal, rng)
    else:
        c.ell(0, 135, 150, 150, pal['body'])
        c.ell(0, 160, 95, 105, pal['belly'], lw=0, shd=False)
    # arms
    for sgn in (-1, 1):
        a0, a1 = (sgn * 140, 90), (sgn * 250, 130 + sgn * rng.randint(-60, 40))
        c.stroke([a0, ((a0[0] + a1[0]) / 2, 190), a1], 38, pal['body'])
        c.ell(a1[0], a1[1] + 10, 30, 30, pal['belly'])
    # head
    hy = -120
    head(c, sp, 0, hy, 118, pal, rng, ne, mk)
    # hat object
    if mode == 'hat':
        obj(c, ob, 0, hy - 135, .42, pal, rng)
    if 'shades' in ex:
        c.rr(0, hy - 12, 230, 52, 24, (20, 20, 30), lw=6, shd=False)
        c.rr(-30, hy - 20, 40, 14, 6, (255, 255, 255), lw=0, shd=False)
    if 'crown' in ex:
        crown(c, 0, hy - 128 if mode != 'hat' else hy - 190, 1.0)
    if 'halo' in ex:
        halo(c, 0, hy - 190, 1.0)
    if 'horns' in ex:
        for sgn in (-1, 1):
            c.poly([(sgn * 55, hy - 100), (sgn * 110, hy - 220), (sgn * 20, hy - 120)], (230, 60, 60))
    # sparkles
    for i in range(spec.get('sparkles', 0)):
        sparkle(c, rng.uniform(-330, 330), rng.uniform(-260, 300), rng.uniform(14, 34), (255, 255, 235))
    im = c.im.resize((w, h), Image.LANCZOS)
    return im


if __name__ == '__main__':
    import time
    t = time.time()
    im = draw_art(dict(seed=5, species='cat', object='pizza', mode='body', bg='sunburst', extras=['crown']), 880, 650)
    im.save('/tmp/test_art.png'); print(time.time() - t)
