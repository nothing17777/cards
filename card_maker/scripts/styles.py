"""Illustrators. Each function redraws a character in a different medium, and `camera` changes the angle it is seen from.

Everything works on float RGB in 0..1 plus an alpha mask, so a style can be used on a cutout or on a whole scene.
"""
import cv2
import numpy as np


def _l(a): return a @ np.array([.299, .587, .114], np.float32)
def _blur(a, s): return cv2.GaussianBlur(a, (0, 0), s)
def _u8(a): return (np.clip(a, 0, 1) * 255).astype(np.uint8)


def _noise(h, w, cell, seed=0):
    r = np.random.RandomState(seed).rand(max(2, h // cell + 2), max(2, w // cell + 2)).astype(np.float32)
    return cv2.resize(r, (w, h), interpolation=cv2.INTER_CUBIC)


def smooth(a, passes=2, d=9, c=.16):
    a = a.astype(np.float32)
    for _ in range(passes):
        a = cv2.bilateralFilter(a, d, c, 9)
    return a


def lines(a, al=None, s=1.3, gain=26., cut=.012):
    """Ink lines (1 = ink): an extended difference of gaussians, plus the silhouette."""
    l = _l(a)
    e = np.clip((_blur(l, s * 1.6) - _blur(l, s) - cut) * gain, 0, 1)
    if al is not None:
        k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        m = (al > .5).astype(np.uint8)
        e = np.maximum(e * (al > .4), _blur((m - cv2.erode(m, k3)).astype(np.float32), .8))
    return np.clip(e, 0, 1)


def levels(a, n, softness=.15):
    """Flat bands of light, keeping the hue."""
    l = np.clip(_l(a), 1e-3, 1)
    q = l * n
    f = q - np.floor(q)
    band = (np.floor(q) + np.clip((f - .5) / softness + .5, 0, 1)) / n
    return np.clip(a * (band / l)[..., None], 0, 1)


def saturate(a, s):
    g = _l(a)[..., None]
    return np.clip(g + (a - g) * s, 0, 1)


def kuwahara(a, r=5):
    """Oil-paint patches: every pixel takes the calmest of its four neighbourhoods."""
    a = a.astype(np.float32)
    k = (r + 1, r + 1)
    m, s = cv2.blur(a, k), cv2.blur(_l(a) ** 2, k) - cv2.blur(_l(a), k) ** 2
    o, best, h = None, None, r // 2 + 1
    for dy in (-h, h):
        for dx in (-h, h):
            mm, ss = np.roll(m, (dy, dx), (0, 1)), np.roll(s, (dy, dx), (0, 1))
            if o is None:
                o, best = mm, ss
            else:
                t = ss < best
                o, best = np.where(t[..., None], mm, o), np.where(t, ss, best)
    return o


# ---------------------------------------------------------------- media
def flat(a, al, seed):          # Common: plain flat print, few colours, clean outline
    b = levels(saturate(smooth(a, 4, 11, .22), 1.15), 4)
    b = .12 + .88 * b
    return b * (1 - .85 * lines(smooth(a, 2), al, 1.6)[..., None]), al


def crayon(a, al, seed):        # Common: wax crayon on rough paper
    h, w = al.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    b = levels(saturate(smooth(a, 4, 11, .25), 1.35), 5, .4)
    grain = _noise(h, w, 2, seed % 7) * .6 + .4 * (np.sin((x + y * .7) * .9 + _noise(h, w, 24, 3) * 9) * .5 + .5)
    paper = np.clip((grain - .60) * 3.2, 0, 1)[..., None] * .55
    b = b * (1 - paper) + np.float32([.98, .95, .88]) * paper
    e = lines(smooth(a, 2), al, 2.2) * np.clip(grain * 1.7, 0, 1)
    return b * (1 - e[..., None]) + np.float32([.22, .15, .16]) * e[..., None], al


def watercolour(a, al, seed):   # Uncommon: pigment pools at the edges, paper shows through
    h, w = al.shape
    dx, dy = (_noise(h, w, 26, seed % 9) - .5) * 9, (_noise(h, w, 26, seed % 9 + 1) - .5) * 9
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    b = cv2.remap(smooth(a, 5, 13, .2), x + dx, y + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    b = saturate(b, 1.6)
    g = _l(b)
    pool = np.clip(np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)) * .9, 0, .5)
    wash = .55 + .5 * _noise(h, w, 60, seed % 5) + .12 * (_noise(h, w, 3, 2) - .5)
    dens = np.clip((1 - b) * wash[..., None] * .92 + pool[..., None] * .5, 0, 1)
    b = np.float32([1., .985, .95]) * (1 - dens)
    e = lines(smooth(a, 2), al, 1.1, gain=16.) * .5
    edge = np.clip((_blur(al, 5) - .45) * 2.6, 0, 1)
    b = b * (1 - e[..., None]) + np.float32([.25, .18, .25]) * e[..., None]
    return b * (.86 + .14 * edge)[..., None], al


def pencil(a, al, seed):        # Uncommon: coloured pencil, hatched by tone
    h, w = al.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    l = _l(smooth(a, 2))
    wob = _noise(h, w, 30, 4) * 6
    h1 = np.sin((x + y) * .78 + wob) * .5 + .5
    h2 = np.sin((x - y * .8) * .74 + wob) * .5 + .5
    ink = np.clip((.80 - l) * 1.5, 0, 1) * h1 * .55 + np.clip((.42 - l) * 2.4, 0, 1) * h2 * .6
    b = .30 + .74 * saturate(smooth(a, 3), 1.2)
    b = np.clip(b, 0, 1) * (1 - ink[..., None] * .8) * (.92 + .12 * _noise(h, w, 2, 5)[..., None])
    return b * (1 - .8 * lines(smooth(a, 1), al, 1.2, gain=30.)[..., None]), al


def manga(a, al, seed):         # Rare: black ink and screentone with one spot colour
    h, w = al.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    s = smooth(a, 3)
    l = np.clip((_l(s) - .5) * 1.25 + .56, 0, 1)
    dot = (np.cos((x + y) * .785) + np.cos((x - y) * .785)) * .25 + .5
    tone = np.where(l > .70, 1., np.where(l < .24, 0., (dot > (.78 - l) * 1.5).astype(np.float32)))
    tone = _blur(tone.astype(np.float32), .6)[..., None]
    hue = saturate(s, 1.9)
    paper = .42 + .58 * hue
    return np.clip(paper * (.10 + .90 * tone), 0, 1) * (1 - lines(s, al, 1.7, gain=34.)[..., None]), al


def comic(a, al, seed):         # Ultra: bold comic inks over cel shading that keeps the real colours
    s = smooth(a, 4, 11, .2)
    l = np.clip(_l(s), .02, 1)[..., None]
    step = levels(np.repeat(l, 3, 2), 4, .22)       # shade in steps by brightness only, so no colour burns out
    b = saturate(np.clip(s * (.35 + .65 * np.clip(step / l, .55, 1.35)), 0, 1), 1.22)
    b = np.clip(b * 1.04 + .02, 0, .97)
    return b * (1 - lines(s, al, 2.2, gain=34., cut=.010)[..., None]), al


def oil(a, al, seed):           # Double / Illustration: thick brushwork
    b = kuwahara(kuwahara(saturate(a, 1.3), 6), 4)
    b = b * .72 + smooth(a, 3) * .28
    l = _l(b)
    n = _noise(*al.shape, 3, seed % 4)
    relief = cv2.Sobel(_blur(l + n * .06, 1.1), cv2.CV_32F, 1, 1) * 3.2
    return np.clip(b + relief[..., None] * .6, 0, 1), al


def woodblock(a, al, seed):     # Special: Japanese print, ink-blue lines and printed grain
    h, w = al.shape
    s = kuwahara(smooth(a, 4, 13, .24), 7)
    b = levels(saturate(s, .95), 4, .08)
    b = b * np.float32([1.0, .95, .84]) * .9 + np.float32([.10, .085, .05])
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    grain = np.sin(y * .55 + _noise(h, w, 90, 1) * 34 + np.sin(x / 70) * 2) * .5 + .5
    b = np.clip(b * (.93 + .09 * grain)[..., None], 0, 1)
    e = lines(s, al, 2.0, gain=34., cut=.009)[..., None]
    return b * (1 - e) + np.float32([.07, .10, .24]) * e, al


def glass(a, al, seed):         # Mythical: stained glass, one colour per pane, lead between
    h, w = al.shape
    rng = np.random.RandomState(seed % 97)
    step = 34
    gy, gx = np.mgrid[step // 2:h:step, step // 2:w:step]
    p = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32) + rng.uniform(-13, 13, (gx.size, 2))
    p = np.clip(p, 1, [w - 2, h - 2]).astype(np.float32)
    seedmap = np.ones((h, w), np.uint8)
    seedmap[p[:, 1].astype(int), p[:, 0].astype(int)] = 0
    _, lab = cv2.distanceTransformWithLabels(seedmap, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    n = lab.max() + 1
    # split panes along strong colour edges so faces stay readable
    tone = np.floor(_l(kuwahara(smooth(a, 3), 9)) * 4).astype(np.int64)
    lab = lab.astype(np.int64) * 5 + tone
    cnt = np.maximum(np.bincount(lab.ravel(), al.ravel(), n * 5), 1e-3)
    c = np.stack([np.bincount(lab.ravel(), (a[..., i] * al).ravel(), n * 5) / cnt for i in range(3)], 1)
    b = saturate(c[lab].astype(np.float32), 1.6)
    b = np.clip(b * 1.15 + .06, 0, 1) * (.75 + .5 * _noise(h, w, 40, 2))[..., None]
    f = lab.astype(np.float32)
    lead = ((np.abs(f - np.roll(f, 1, 0)) + np.abs(f - np.roll(f, 1, 1))) > 0).astype(np.uint8)
    lead = _blur(cv2.dilate(lead, np.ones((2, 2), np.uint8)).astype(np.float32), .7)
    b = b * .82 + a * .30
    lead = np.maximum(np.clip(lead, 0, 1) * .8, lines(smooth(a, 3), al, 2.2, gain=30.))
    return np.clip(b, 0, 1) * (1 - lead[..., None] * .92), al


def neon(a, al, seed):          # Secret: glowing contour drawing over a dark body
    s = smooth(a, 2)
    e = np.clip(lines(s, None, 1.5, gain=42., cut=.006) + lines(1 - s, None, 1.5, gain=30., cut=.01) * .6, 0, 1) * al
    m = (al > .5).astype(np.uint8)
    e = np.maximum(e, _blur((cv2.dilate(m, np.ones((3, 3), np.uint8)) - cv2.erode(m, np.ones((5, 5), np.uint8))).astype(np.float32), .8))
    c = saturate(s, 2.2)
    c = c / np.maximum(c.max(2, keepdims=True), .15)
    return np.clip(s * .30 + c * (e + _blur(e, 5) * 1.3)[..., None] + (e ** 2)[..., None] * .45, 0, 1), al


def engraving(a, al, seed):     # Hyper: banknote lines that swell with the shadow
    h, w = al.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    l = _l(smooth(a, 2))
    l = np.clip((l - .5) * 1.25 + .5, 0, 1)
    wave = np.sin(y * .95 + _blur(l, 9) * 26 + np.sin(x / 90) * 3) * .5 + .5
    cut = np.clip((wave - l * 1.05 + .12) * 3.2, 0, 1)
    v = np.clip(l * .55 + .45 - cut * .42, 0, 1) * (1 - .8 * lines(smooth(a, 2), al, 1.8, gain=34.))
    return np.repeat(v[..., None], 3, 2), al


def render(a, al, seed): return a, al


def bleed(a, al):
    """Push the character's own colours outward, so soft edges never pick up the old background."""
    m = (al > .92).astype(np.float32)
    f, w = _blur(a * m[..., None], 7), _blur(m, 7)
    f = f / np.maximum(w, 1e-3)[..., None]
    k = np.clip((al - .55) / .4, 0, 1)[..., None]
    return np.where(w[..., None] > 2e-3, a * k + f * (1 - k), a).astype(np.float32)


def draw(a, al, medium, cam="front", side=1, seed=0):
    """Redraw a cutout in a medium, then photograph it from a camera."""
    rgb, al = globals()[medium](bleed(a, al), al, seed)
    return camera(np.clip(rgb, 0, 1).astype(np.float32), al, cam, side)


def scenery(a, medium, seed=0):
    """The same medium for a whole background."""
    return np.clip(globals()[medium](a.astype(np.float32), np.ones(a.shape[:2], np.float32), seed)[0], 0, 1).astype(np.float32)


# ---------------------------------------------------------------- camera
def camera(rgb, al, kind, side=1):
    """Re-photographs a cutout. low = hero shot from the floor, high = from above, lunge = head pushed at the viewer,
    lean = the body bends into a run, twist = spun, wide = fisheye. side -1 mirrors the move."""
    if kind == "front":
        return rgb, al
    h, w = al.shape
    p = int(max(h, w) * .30)
    prem = cv2.copyMakeBorder(np.dstack([rgb * al[..., None], al]).astype(np.float32), p, p, p, p, cv2.BORDER_CONSTANT)
    H, W = prem.shape[:2]
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = (x - W / 2) / (w / 2), (y - H / 2) / (h / 2)
    if kind == "low":                        # feet close and large, head far
        z = 1 + .26 * v
        sx, sy = u / z, v + .15 * (v * v - 1)
    elif kind == "high":                     # head close and large, feet small
        z = 1 - .30 * v
        sx, sy = u / z, v - .20 * (1 - v * v)
    elif kind == "lunge":                    # bulge around the head, body falls away behind
        cx, cy = .16 * side, -.42
        r2 = (u - cx) ** 2 + (v - cy) ** 2
        k = 1 - .40 * np.exp(-r2 / .55)
        sx, sy = cx + (u - cx) * k - .10 * side * (v + .4), cy + (v - cy) * k
    elif kind == "lean":
        sx, sy = u + side * (.20 * v * v - .32 * v - .06), v + .06 * side * u
    elif kind == "twist":
        r = np.sqrt(u * u + v * v)
        t = side * .42 * np.clip(1.25 - r, 0, 1)
        sx, sy = u * np.cos(t) - v * np.sin(t), u * np.sin(t) + v * np.cos(t)
    else:                                    # wide
        r = np.sqrt(u * u + v * v)
        k = .72 + .26 * np.clip(r, 0, 1.6) ** 1.6
        sx, sy = u * k, v * k
    out = cv2.remap(prem, sx.astype(np.float32) * w / 2 + W / 2, sy.astype(np.float32) * h / 2 + H / 2,
                    cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    al2 = np.clip(out[..., 3], 0, 1)
    return np.clip(out[..., :3] / np.maximum(al2, 1e-3)[..., None], 0, 1), al2
