"""Packwright Brainrot drawing kit: shaded cartoon primitives on a supersampled canvas."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def shade(c, f):
    """f>1 lightens toward white, f<1 darkens toward black."""
    if f >= 1:
        t = min(1, f - 1)
        return tuple(int(v + (255 - v) * t) for v in c[:3])
    return tuple(int(v * f) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ell_pts(cx, cy, rx, ry, rot=0.0, n=44):
    cr, sr = math.cos(rot), math.sin(rot)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return out


def rrect_pts(cx, cy, w, h, r, rot=0.0):
    r = min(r, w / 2, h / 2)
    pts = []
    for (qx, qy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ccx, ccy = qx * (w / 2 - r), qy * (h / 2 - r)
        for i in range(9):
            a = math.radians(a0 + 90 * i / 8)
            pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    cr, sr = math.cos(rot), math.sin(rot)
    return [(cx + x * cr - y * sr, cy + x * sr + y * cr) for x, y in pts]


def star_pts(cx, cy, ro, ri, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = ro if i % 2 == 0 else ri
        a = rot + math.pi * i / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def bezier(p0, p1, p2, p3, n=20):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


class Art:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        self.ox, self.oy, self.k = w / 2, h / 2, 1.0

    def view(self, ox, oy, k):
        self.ox, self.oy, self.k = ox, oy, k

    def pt(self, x, y):
        return (self.ox + x * self.k, self.oy + y * self.k)

    def pts(self, l):
        return [self.pt(x, y) for x, y in l]

    # ---- core painter -------------------------------------------------
    def _paint(self, ops, col, outline=True, oc=None, lw=5, grad=True, gloss=True,
               alpha=255, blur=0, glow=None):
        lwp = max(1, lw * self.k) if outline else 0
        xs, ys = [], []
        pad = lwp + 6 + blur * 3
        for op in ops:
            extra = op[2] / 2 if op[0] == 'l' else 0
            for x, y in op[1]:
                xs.append(x - extra - pad), xs.append(x + extra + pad)
                ys.append(y - extra - pad), ys.append(y + extra + pad)
        if not xs:
            return
        bx0, by0 = max(0, int(min(xs))), max(0, int(min(ys)))
        bx1, by1 = min(self.w, int(max(xs)) + 1), min(self.h, int(max(ys)) + 1)
        bw, bh = bx1 - bx0, by1 - by0
        if bw < 2 or bh < 2:
            return
        m = Image.new('L', (bw, bh), 0)
        d = ImageDraw.Draw(m)
        for op in ops:
            p = [(x - bx0, y - by0) for x, y in op[1]]
            if op[0] == 'p':
                d.polygon(p, fill=255)
            else:
                w = int(max(1, op[2]))
                d.line(p, fill=255, width=w, joint='curve')
                r = w / 2
                for (x, y) in p:
                    d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        if blur:
            m = m.filter(ImageFilter.GaussianBlur(blur))
        if glow is not None:
            g = m.filter(ImageFilter.GaussianBlur(max(2, min(bw, bh) * 0.12))).point(lambda v: min(255, v * 2))
            gl = Image.new('RGBA', (bw, bh), tuple(glow) + (255,))
            gl.putalpha(g.point(lambda v: int(v * 0.6)))
            self.im.alpha_composite(gl, (bx0, by0))
        out = Image.new('RGBA', (bw, bh), (0, 0, 0, 0))
        if outline:
            oc = oc or shade(col, 0.32)
            dil = m.filter(ImageFilter.GaussianBlur(lwp * 0.8)).point(lambda v: 255 if v > 6 else 0)
            out.paste(tuple(oc) + (255,), (0, 0), dil)
        if grad:
            top, bot = np.array(shade(col, 1.28), float), np.array(shade(col, 0.72), float)
            t = np.linspace(0, 1, bh)[:, None, None]
            arr = np.broadcast_to(top * (1 - t) + bot * t, (bh, bw, 3)).astype(np.uint8)
            fill = Image.fromarray(np.ascontiguousarray(arr), 'RGB')
        else:
            fill = Image.new('RGB', (bw, bh), tuple(col[:3]))
        mm = m if alpha >= 255 else m.point(lambda v: int(v * alpha / 255))
        out.paste(fill, (0, 0), mm)
        if gloss:
            dd = max(3, int(min(bw, bh) * 0.07))
            hl = ImageChops.subtract(m, ImageChops.offset(m, dd, dd)).filter(ImageFilter.GaussianBlur(dd * 0.8))
            hl = ImageChops.multiply(hl, m).point(lambda v: int(v * 0.6))
            out.paste((255, 255, 255), (0, 0), hl)
            sh = ImageChops.subtract(m, ImageChops.offset(m, -dd, -dd)).filter(ImageFilter.GaussianBlur(dd * 0.8))
            sh = ImageChops.multiply(sh, m).point(lambda v: int(v * 0.4))
            out.paste((0, 0, 20), (0, 0), sh)
        self.im.alpha_composite(out, (bx0, by0))

    # ---- logical-coordinate shapes -------------------------------------
    def poly(self, pts, col, **kw):
        self._paint([('p', self.pts(pts))], col, **kw)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0, **kw):
        self.poly(ell_pts(cx, cy, rx, ry, rot), col, **kw)

    def rrect(self, cx, cy, w, h, r, col, rot=0.0, **kw):
        self.poly(rrect_pts(cx, cy, w, h, r, rot), col, **kw)

    def line(self, pts, width, col, **kw):
        self._paint([('l', self.pts(pts), width * self.k)], col, **kw)

    def curve(self, p0, p1, p2, p3, width, col, **kw):
        self.line(bezier(p0, p1, p2, p3), width, col, **kw)

    def star(self, cx, cy, ro, ri, col, n=5, **kw):
        self.poly(star_pts(cx, cy, ro, ri, n), col, **kw)

    def flat(self, pts, col, alpha=255):
        self.poly(pts, col, outline=False, grad=False, gloss=False, alpha=alpha)

    def flat_ell(self, cx, cy, rx, ry, col, alpha=255, rot=0.0):
        self.flat(ell_pts(cx, cy, rx, ry, rot), col, alpha)

    def sparkle(self, x, y, r, col=(255, 255, 255), alpha=255):
        pts = []
        for i in range(8):
            rr = r if i % 2 == 0 else r * 0.18
            a = math.pi * i / 4 - math.pi / 2
            pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
        self._paint([('p', self.pts(pts))], col, outline=False, grad=False, gloss=False,
                    alpha=alpha, glow=col)

    def shadow(self, cx, cy, rx, ry, alpha=110):
        self._paint([('p', self.pts(ell_pts(cx, cy, rx, ry)))], (0, 0, 0), outline=False, grad=False,
                    gloss=False, alpha=alpha, blur=max(2, ry * self.k * 0.25))

    # ---- faces ---------------------------------------------------------
    def eye(self, x, y, r, style='goofy', iris=(40, 30, 20), look=(0, 0), rot=0.0):
        if style == 'dot':
            self.ellipse(x, y, r * 0.45, r * 0.55, (20, 20, 25), lw=2, gloss=True)
            self.flat_ell(x - r * 0.12, y - r * 0.18, r * 0.14, r * 0.14, (255, 255, 255))
            return
        if style == 'glow':
            self.ellipse(x, y, r, r * 0.8, (255, 70, 60), glow=(255, 60, 50), lw=3)
            self.flat_ell(x, y, r * 0.35, r * 0.6, (255, 240, 200))
            return
        self.ellipse(x, y, r, r * 1.08, (250, 250, 250), lw=4)
        lx, ly = look[0] * r * 0.35, look[1] * r * 0.35
        pr = r * (0.55 if style != 'tiny' else 0.22)
        if style == 'spiral':
            for i, rr in enumerate((0.8, 0.55, 0.3)):
                self.flat_ell(x, y, r * rr, r * rr, (30, 30, 40) if i % 2 == 0 else (250, 250, 250))
        else:
            self.flat_ell(x + lx, y + ly, pr, pr, iris)
            self.flat_ell(x + lx, y + ly, pr * 0.55, pr * 0.55, (15, 12, 15))
            self.flat_ell(x + lx - pr * 0.25, y + ly - pr * 0.3, pr * 0.22, pr * 0.22, (255, 255, 255))
        if style == 'angry':
            self.poly([(x - r * 1.3, y - r * 0.9 + (r * 0.5 if rot >= 0 else 0)),
                       (x + r * 1.3, y - r * 0.9 + (0 if rot >= 0 else r * 0.5)),
                       (x + r * 1.3, y - r * 2), (x - r * 1.3, y - r * 2)],
                      (60, 40, 40), lw=3, grad=False, gloss=False)
        elif style == 'sleepy':
            self.poly(ell_pts(x, y - r * 0.45, r * 1.15, r * 0.7), (130, 110, 110), lw=3, gloss=False)
        elif style == 'tiny':
            pass

    def mouth(self, x, y, w, style='grin'):
        if style == 'grin':
            self.poly([(x - w, y - w * 0.1), (x + w, y - w * 0.1), (x + w * 0.8, y + w * 0.55),
                       (x, y + w * 0.8), (x - w * 0.8, y + w * 0.55)], (60, 15, 25), lw=4, gloss=False)
            n = 6
            for i in range(n):
                tx = x - w * 0.8 + (w * 1.6) * (i + 0.5) / n
                self.flat([(tx - w * 0.13, y - w * 0.08), (tx + w * 0.13, y - w * 0.08), (tx, y + w * 0.22)],
                          (250, 250, 245))
            self.flat_ell(x, y + w * 0.55, w * 0.35, w * 0.14, (230, 90, 110))
        elif style == 'open':
            self.ellipse(x, y + w * 0.2, w * 0.6, w * 0.75, (70, 15, 30), lw=4, gloss=False)
            self.flat_ell(x, y + w * 0.62, w * 0.38, w * 0.22, (235, 95, 115))
        elif style == 'smile':
            self.line(bezier((x - w, y), (x - w * 0.5, y + w * 0.7), (x + w * 0.5, y + w * 0.7), (x + w, y)),
                      w * 0.16, (50, 25, 25), outline=False, grad=False, gloss=False)
        elif style == 'buck':
            self.line(bezier((x - w, y), (x - w * 0.5, y + w * 0.4), (x + w * 0.5, y + w * 0.4), (x + w, y)),
                      w * 0.14, (50, 25, 25), outline=False, grad=False, gloss=False)
            self.rrect(x - w * 0.2, y + w * 0.35, w * 0.32, w * 0.5, 4, (255, 255, 245), lw=3, gloss=False)
            self.rrect(x + w * 0.2, y + w * 0.35, w * 0.32, w * 0.5, 4, (255, 255, 245), lw=3, gloss=False)
        elif style == 'smirk':
            self.line(bezier((x - w, y + w * 0.2), (x - w * 0.3, y + w * 0.3), (x + w * 0.4, y), (x + w, y - w * 0.4)),
                      w * 0.16, (50, 25, 25), outline=False, grad=False, gloss=False)
        elif style == 'flat':
            self.line([(x - w * 0.8, y), (x + w * 0.8, y)], w * 0.14, (50, 25, 25),
                      outline=False, grad=False, gloss=False)
        elif style == 'tongue':
            self.line(bezier((x - w, y), (x - w * 0.5, y + w * 0.6), (x + w * 0.5, y + w * 0.6), (x + w, y)),
                      w * 0.14, (50, 25, 25), outline=False, grad=False, gloss=False)
            self.ellipse(x + w * 0.1, y + w * 0.5, w * 0.28, w * 0.4, (235, 90, 120), lw=3, gloss=False)

    def face(self, x, y, s, eyes='goofy', mouth='grin', iris=(40, 30, 20), cheeks=True, gap=1.0):
        ex = s * 0.55 * gap
        if cheeks:
            self.flat_ell(x - ex * 1.35, y + s * 0.45, s * 0.22, s * 0.14, (255, 120, 140), 120)
            self.flat_ell(x + ex * 1.35, y + s * 0.45, s * 0.22, s * 0.14, (255, 120, 140), 120)
        if eyes == 'goofy':
            self.eye(x - ex, y, s * 0.42, 'goofy', iris, look=(0.6, -0.4))
            self.eye(x + ex, y - s * 0.06, s * 0.32, 'goofy', iris, look=(-0.4, 0.5))
        else:
            self.eye(x - ex, y, s * 0.38, eyes, iris, look=(0.3, 0), rot=1)
            self.eye(x + ex, y, s * 0.38, eyes, iris, look=(0.3, 0), rot=-1)
        self.mouth(x, y + s * 0.78, s * 0.55, mouth)
