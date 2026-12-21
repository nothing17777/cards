"""Shared drawing toolkit: colour, foil textures, cutouts, lettering."""
import colorsys, functools, math, os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

cv2.setNumThreads(1)
W, H = 1000, 1400

# ---------- fonts ----------
FONT_DIRS = ["C:/Windows/Fonts/", "/System/Library/Fonts/Supplemental/", "/System/Library/Fonts/",
             "/usr/share/fonts/truetype/msttcorefonts/"]
FACES = {"text": ["bahnschrift.ttf", "DIN Condensed Bold.ttf", "Arial Bold.ttf", "arialbd.ttf"],
         "impact": ["impact.ttf", "Impact.ttf"],
         "italic": ["trebucbi.ttf", "Trebuchet MS Bold Italic.ttf", "arialbi.ttf"]}


@functools.lru_cache(None)
def font(face, size, wght=700, wdth=88):
    for name in FACES[face]:
        for d in FONT_DIRS:
            if os.path.exists(d + name):
                f = ImageFont.truetype(d + name, size)
                if name == "bahnschrift.ttf":
                    f.set_variation_by_axes([wght, wdth])
                return f
    raise SystemExit(f"No font found for '{face}'; add one to FACES in artkit.py")


def fit(text, face, size, maxw, low=16, **k):
    while size > low and font(face, size, **k).getlength(text) > maxw:
        size -= 2
    return font(face, size, **k)


def wrap(text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getlength(t) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


# ---------- colour ----------
def mix(a, b, t): return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))
def c8(c, a=255): return tuple(int(max(0, min(255, v))) for v in c[:3]) + (a,)
def col(c): return np.array(c, np.float32) / 255
def I(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def screen(a, b): return 1 - (1 - a) * (1 - np.clip(b, 0, 1))
def soft(a, b): return (1 - 2 * b) * a * a + 2 * b * a
def lum(a): return a @ np.array([.299, .587, .114], np.float32)


def lerp(a, b, m):
    if isinstance(m, np.ndarray) and m.ndim == 2:
        m = m[..., None]
    return a + (b - a) * m


def hsv(h, s, v):
    h = np.asarray(h, np.float32) % 1
    s = np.broadcast_to(np.float32(s), h.shape)
    v = np.broadcast_to(np.float32(v), h.shape)
    return cv2.cvtColor(np.dstack([h * 360, s, v]).astype(np.float32), cv2.COLOR_HSV2RGB)


def ramp(t, stops):
    """Gradient map. stops = [(pos, rgb 0-255), ...]"""
    p = [s[0] for s in stops]
    return np.dstack([np.interp(t, p, [s[1][i] / 255 for s in stops]) for i in range(3)]).astype(np.float32)


def vibrance(a, s=1.2, c=1.08):
    l = lum(a)[..., None]
    return np.clip((l + (a - l) * s - .5) * c + .5, 0, 1)


# ---------- fields ----------
@functools.lru_cache(8)
def grid(w=W, h=H):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return x, y


@functools.lru_cache(40)
def noise(seed, scale, octaves=4, w=W, h=H):
    rng = np.random.RandomState(seed)
    acc, amp = np.zeros((h, w), np.float32), 1.
    for o in range(octaves):
        n = scale * 2 ** o
        g = rng.rand(int(n * h / w) + 3, n + 3).astype(np.float32)
        acc += cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) * amp
        amp *= .5
    acc -= acc.min()
    return acc / acc.max()


def polar(cx, cy, w=W, h=H):
    x, y = grid(w, h)
    return np.arctan2(y - cy, x - cx), np.hypot(x - cx, y - cy)


def glow(cx, cy, r, w=W, h=H): return np.exp(-(polar(cx, cy, w, h)[1] / r) ** 2)


@functools.lru_cache(24)
def rays(cx, cy, n, seed=0, sharp=2., w=W, h=H):
    a, _ = polar(cx, cy, w, h)
    rng = np.random.RandomState(seed)
    v = 0
    for k in (n, int(n * 1.7) + 1, int(n * .6) + 1):
        v = v + np.sin(a * k + rng.rand() * 6.28)
    return (np.clip(v / 3 + .5, 0, 1) ** sharp).astype(np.float32)


def star_pts(x, y, r, n=5, inner=.45, rot=-math.pi / 2):
    return [(x + (r if j % 2 == 0 else r * inner) * math.cos(rot + math.pi * j / n),
             y + (r if j % 2 == 0 else r * inner) * math.sin(rot + math.pi * j / n)) for j in range(2 * n)]


def spark(d, x, y, r, fill): d.polygon(star_pts(x, y, r, 4, .13), fill=fill)


@functools.lru_cache(24)
def stars(seed, n, big=10, w=W, h=H):
    rng = np.random.RandomState(seed)
    im = Image.new("L", (w, h))
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, r = rng.rand() * w, rng.rand() * h, rng.rand() ** 3 * 2.4 + .5
        d.ellipse([x - r, y - r, x + r, y + r], fill=int(120 + rng.rand() * 135))
    for _ in range(big):
        spark(d, rng.rand() * w, rng.rand() * h, 10 + rng.rand() * 24, 255)
    a = np.asarray(im, np.float32) / 255
    return np.clip(a + cv2.GaussianBlur(a, (0, 0), 6) * 1.6, 0, 1)


@functools.lru_cache(12)
def shards(seed, n, w=W, h=H):
    """Cracked-glass facets: returns (facet value 0-1, edge mask)."""
    rng = np.random.RandomState(seed)
    p = rng.rand(n, 2) * [w / 2, h / 2]
    y, x = np.mgrid[0:h // 2, 0:w // 2].astype(np.float32)
    best, idx = np.full(x.shape, 1e9, np.float32), np.zeros(x.shape, np.int32)
    for i, (a, b) in enumerate(p):
        q = (x - a) ** 2 + (y - b) ** 2
        m = q < best
        best[m] = q[m]
        idx[m] = i
    v = rng.rand(n).astype(np.float32)[idx]
    e = (cv2.Laplacian(idx.astype(np.float32), cv2.CV_32F) != 0).astype(np.float32)
    up = lambda a: cv2.resize(a, (w, h), interpolation=cv2.INTER_LINEAR)
    return up(v), cv2.GaussianBlur(up(e), (0, 0), .8)


@functools.lru_cache(8)
def etch(kind, w=W, h=H):
    """Fine embossed line texture, like textured full-art cards."""
    x, y = grid(w, h)
    n = noise(77, 3, 3, w, h)
    if kind == "wave":
        v = np.sin((y + n * 260) * 6.28 / 11)
    elif kind == "diag":
        v = np.sin((x + y * .8) * 6.28 / 13)
    else:
        v = np.sin((polar(w / 2, h * .4, w, h)[1] + n * 120) * 6.28 / 12)
    return (v * .5 + .5).astype(np.float32)


@functools.lru_cache(12)
def holo(seed, scale=520, w=W, h=H):
    x, y = grid(w, h)
    return (x * .8 + y * .6) / scale + noise(seed, 3, 3, w, h) * .55


@functools.lru_cache(8)
def mandala(R=470, spokes=24):
    s, size = 2, int(R * 2.4)
    im = Image.new("L", (size * s, size * s))
    d = ImageDraw.Draw(im)
    c = size * s / 2

    def ring(r, w):
        d.ellipse([c - r * s, c - r * s, c + r * s, c + r * s], outline=255, width=int(w * s))

    def P(r, a):
        return c + r * s * math.cos(a), c + r * s * math.sin(a)

    for r, w in ((R, 5), (R * .955, 2), (R * .78, 3), (R * .75, 1.5), (R * .5, 3)):
        ring(r, w)
    for i in range(spokes):
        a, b = 2 * math.pi * i / spokes, math.pi / spokes
        d.line([P(R * .78, a), P(R * .865, a + b), P(R * .955, a), P(R * .865, a - b), P(R * .78, a)], fill=255, width=3 * s)
        d.line([P(R * .5, a), P(R * .75, a + b)], fill=200, width=2 * s)
        d.line([P(R * .5, a), P(R * .75, a - b)], fill=200, width=2 * s)
        x, y = P(R * .865, a)
        q = 5 * s
        d.ellipse([x - q, y - q, x + q, y + q], fill=255)
        far = R * (1.17 if i % 2 == 0 else 1.08)
        d.polygon([P(R * 1.01, a - b * .45), P(far, a), P(R * 1.01, a + b * .45)], fill=255)
    return np.asarray(im.resize((size, size), 1), np.float32) / 255


def place(field, cx, cy, w=W, h=H):
    out = np.zeros((h, w), np.float32)
    fh, fw = field.shape
    x, y = int(cx - fw / 2), int(cy - fh / 2)
    x0, y0, x1, y1 = max(0, x), max(0, y), min(w, x + fw), min(h, y + fh)
    out[y0:y1, x0:x1] = field[y0 - y:y1 - y, x0 - x:x1 - x]
    return out


@functools.lru_cache(4)
def wings(cx=500, cy=560, scale=1., w=W, h=H):
    """Pair of light wings built from layered feathers. Returns (body, edge)."""
    body, edge = Image.new("L", (w, h)), Image.new("L", (w, h))
    db, de = ImageDraw.Draw(body), ImageDraw.Draw(edge)
    ts = np.linspace(0, 1, 18)
    for n, L, a0, a1, tone_ in ((9, 690, -78, 22, 105), (8, 500, -72, 32, 165), (6, 310, -62, 42, 235)):
        for i in range(n):
            t = i / (n - 1)
            ang = math.radians(a0 + (a1 - a0) * t)
            ln = L * scale * (1 - .42 * t)
            prof = np.sin(np.pi * ts ** 1.25) * (ln * .115 + 14)
            bend = -(ts ** 2) * ln * .20
            up = [(u * ln, bend[j] - prof[j]) for j, u in enumerate(ts)]
            dn = [(u * ln, bend[j] + prof[j] * .55) for j, u in enumerate(ts)][::-1]
            for sx in (1, -1):
                pts = [(cx + sx * (55 * scale + px * math.cos(ang) - py * math.sin(ang)),
                        cy + px * math.sin(ang) + py * math.cos(ang)) for px, py in up + dn]
                db.polygon(pts, fill=int(tone_ * (1 - .25 * t)))
                de.line(pts + pts[:1], fill=255, width=2)
    f = lambda im, s: cv2.GaussianBlur(np.asarray(im, np.float32) / 255, (0, 0), s)
    return f(body, 1.2), f(edge, .8)


# ---------- cutouts ----------
def clean_alpha(im):
    """Firm up soft mattes and drop stray specks."""
    a = np.asarray(im.getchannel("A"), np.float32) / 255
    a = np.clip((a - .22) / .5, 0, 1)
    n, lab, st, _ = cv2.connectedComponentsWithStats((a > .3).astype(np.uint8))
    if n > 2:
        keep = np.zeros(n, bool)
        keep[1:] = st[1:, 4] > st[1:, 4].max() * .05
        a = a * cv2.dilate(keep[lab].astype(np.uint8), np.ones((5, 5), np.uint8))
    im = im.copy()
    im.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    return im


def fit_char(cut, box, flip=False, anchor="bottom", tilt=0):
    """Scale a cropped cutout into box; returns (image, x, y)."""
    x0, y0, x1, y1 = box
    if tilt:
        cut = cut.rotate(tilt, Image.BICUBIC, expand=True)
        cut = cut.crop(cut.getchannel("A").getbbox())
    s = min((x1 - x0) / cut.width, (y1 - y0) / cut.height)
    im = cut.resize((max(1, int(cut.width * s)), max(1, int(cut.height * s))), Image.LANCZOS)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = im.getchannel("A")
    im = im.convert("RGB").filter(ImageFilter.UnsharpMask(2.2, 70, 2))
    im.putalpha(a)
    y = y1 - im.height if anchor == "bottom" else (y0 + y1 - im.height) // 2
    return im, int((x0 + x1 - im.width) / 2), int(y)


def full(im, x, y, w=W, h=H):
    """Cutout -> full-canvas (rgb float, alpha float)."""
    c = Image.new("RGBA", (w, h))
    c.paste(im, (x, y))
    a = np.asarray(c, np.float32) / 255
    return a[..., :3], a[..., 3]


def halo(a, r): return np.clip(cv2.GaussianBlur(a, (0, 0), r) * 1.7, 0, 1) * (1 - a)


def rim(a, w=5):
    """Inner edge light, strongest on the upper-left."""
    sh = cv2.warpAffine(a, np.float32([[1, 0, w], [0, 1, w]]), (a.shape[1], a.shape[0]))
    return cv2.GaussianBlur(np.clip(a - sh, 0, 1), (0, 0), 1.6) * a


def tone(rgb, stops, keep=.25, detail=.8):
    """Recolour a character through a gradient, keeping its form and a little original colour."""
    l = lum(rgb)
    d = l - cv2.GaussianBlur(l, (0, 0), 9)
    t = np.clip((l - .06) / .82, 0, 1) ** .82 + d * detail
    return lerp(ramp(np.clip(t, 0, 1), stops), rgb, keep)


# ---------- lettering ----------
def lettering(text, f, top, bottom, stroke=0, stroke_fill=(20, 16, 30), shadow=0):
    """Metallic gradient text. Returns (RGBA image, origin) where origin is the baseline-left point."""
    l, t, r, b = f.getbbox(text, stroke_width=stroke, anchor="ls")
    pad = 6 + shadow * 2
    w, h, o = int(r - l + 2 * pad), int(b - t + 2 * pad), (pad - l, pad - t)
    m, s = Image.new("L", (w, h)), Image.new("L", (w, h))
    ImageDraw.Draw(m).text(o, text, font=f, fill=255, anchor="ls")
    ImageDraw.Draw(s).text(o, text, font=f, fill=255, anchor="ls", stroke_width=stroke)
    g = np.clip((np.arange(h) - pad) / max(1, h - 2 * pad), 0, 1)[:, None].repeat(w, 1)
    out = Image.new("RGBA", (w, h))
    if shadow:
        out.paste((0, 0, 0, 190), (shadow // 2, shadow), s)
        out = out.filter(ImageFilter.GaussianBlur(shadow / 2.5))
    out.paste(Image.new("RGB", (w, h), c8(stroke_fill)[:3]), (0, 0), s)
    out.paste(I(ramp(g, [(0, top), (.47, mix(top, bottom, .25)), (.53, mix(top, bottom, .8)), (1, bottom)])), (0, 0), m)
    return out, (int(o[0]), int(o[1]))


def rr(box, r, size=(W, H)):
    """Antialiased rounded-rectangle mask."""
    m = Image.new("L", (size[0] * 2, size[1] * 2))
    ImageDraw.Draw(m).rounded_rectangle([v * 2 for v in box], r * 2, fill=255)
    return np.asarray(m.resize(size, 1), np.float32) / 255
