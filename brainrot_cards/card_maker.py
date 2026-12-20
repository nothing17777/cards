#!/usr/bin/env python3
"""Packwright Brainrot card maker.

Takes every image in an input folder and wraps it in a finished 1000x1400 trading card
(frame, name, HP/ATK/DEF, ability, rarity symbol, collector number, foil finish).
Usage: python3 card_maker.py [input_dir] [output_dir] [--limit N]
Art is never altered beyond crop/scale; you supply the art.
"""
import sys, os, re, math, json, csv, random, hashlib
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

W, H = 1000, 1400
FD = '/System/Library/Fonts/Supplemental/'
def font(name, size): return ImageFont.truetype(FD + name, size)

# (name, weight, frame colour, full_art, foils)
RARITIES = [
    ('Common',                  300, (150, 150, 150), False, []),
    ('Uncommon',                200, (60, 170, 110),  False, []),
    ('Rare',                    140, (200, 205, 215), False, ['silver']),
    ('Double Rare',              90, (120, 140, 255), False, ['rainbow']),
    ('Ultra Rare',               60, (150, 90, 255),  True,  ['prismatic', 'starburst']),
    ('Illustration Rare',        50, (255, 190, 90),  True,  []),
    ('Special Illustration Rare', 30, (255, 120, 170), True, ['shatter']),
    ('Secret Rare',              30, (235, 190, 70),  True,  ['gold', 'rainbow']),
    ('Hyper Rare',               20, (230, 175, 50),  True,  ['gold', 'shatter']),
    ('Mythical Rare',            20, (120, 230, 220), True,  ['galaxy']),
    ('Godly Rare',               20, (255, 255, 255), True,  ['rainbow', 'starburst']),
    ('Secret Godly',             10, (255, 245, 200), True,  ['galaxy', 'rainbow', 'gold']),
    ('Limited Edition',          30, (60, 60, 70),    False, ['silver', 'shatter']),
]
SETS = [('BRN', 'Brainrot Origins')]
TYPES = [('Chaos', (230, 80, 80)), ('Aqua', (70, 150, 240)), ('Sleep', (150, 110, 220)),
         ('Snack', (240, 170, 60)), ('Turbo', (80, 200, 120)), ('Void', (90, 90, 120))]
A1 = ['Sahur', 'Turbo', 'Glitch', 'Sigma', 'Cursed', 'Mega', 'Skibidi', 'Ohio', 'Rizz', 'Aura', 'Bonk', 'Zoom']
A2 = ['Slam', 'Rush', 'Blast', 'Stare', 'Spin', 'Wobble', 'Scream', 'Dance', 'Barrage', 'Drift']
EFFECT = ['Opponent skips their next turn.', 'Heal 30 HP.', 'Flip a coin: heads, deal double damage.',
          'Draw a card.', 'Opponent discards a card.', 'Gain +20 DEF until your next turn.',
          'Deal 20 damage to each benched character.', 'Swap with a benched character.']


def seed_of(s): return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)


def pick_rarity(rng):
    tot = sum(r[1] for r in RARITIES)
    x = rng.uniform(0, tot)
    for r in RARITIES:
        x -= r[1]
        if x <= 0:
            return r
    return RARITIES[0]


def nice_name(fn):
    base = os.path.splitext(fn)[0]
    base = re.sub(r'^\d+[_\- ]*', '', base)
    base = re.sub(r'[_\-]+', ' ', re.sub(r'([a-z])([A-Z])', r'\1 \2', base)).strip()
    return base.title() or 'Unknown'


def cover(im, w, h, fx=0.5, fy=0.5):
    s = max(w / im.width, h / im.height)
    r = im.resize((max(w, round(im.width * s)), max(h, round(im.height * s))), Image.LANCZOS)
    x, y = int((r.width - w) * fx), int((r.height - h) * fy)
    return r.crop((x, y, x + w, y + h))


def rr_mask(box, r, size=(W, H)):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
    return m


def fit(draw, text, fnt_name, size, maxw, minsize=20):
    while size > minsize:
        f = font(fnt_name, size)
        if draw.textlength(text, font=f) <= maxw:
            return f
        size -= 2
    return font(fnt_name, minsize)


def wrap(draw, text, f, maxw):
    lines, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if draw.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def text_shadow(d, xy, t, f, fill=(255, 255, 255), anchor='la', sh=4):
    d.text((xy[0] + sh, xy[1] + sh), t, font=f, fill=(0, 0, 0, 170), anchor=anchor)
    d.text(xy, t, font=f, fill=fill, anchor=anchor, stroke_width=2, stroke_fill=(0, 0, 0))


# ---------------- foils (float arrays 0..1, shape H,W,3) -----------------
def hsv(h, s, v):
    i = np.floor(h * 6).astype(int) % 6
    f = h * 6 - np.floor(h * 6)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    cs = [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)]
    out = np.zeros(h.shape + (3,))
    for k in range(6):
        for c in range(3):
            out[..., c] = np.where(i == k, cs[k][c], out[..., c])
    return out


def grid():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    return x, y


def noise(rng, scale, oct=4):
    acc = np.zeros((H, W), np.float32)
    amp = 1.0
    for o in range(oct):
        n = max(2, int(scale * 2 ** o))
        a = rng.rand(int(n * H / W) + 2, n).astype(np.float32)
        im = Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
        acc += np.asarray(im, np.float32) / 255 * amp
        amp *= 0.5
    return acc / acc.max()


def fx_rainbow(rng):
    x, y = grid()
    a = rng.uniform(0.3, 1.2)
    h = ((x * math.cos(a) + y * math.sin(a)) / rng.uniform(380, 620) + rng.rand()) % 1
    return hsv(h, np.full_like(h, 0.8), np.full_like(h, 1.0))


def fx_prismatic(rng):
    x, y = grid()
    h = (np.floor(((x + y * 0.6) / 70)) * 0.137 + noise(rng, 6, 2) * 0.5) % 1
    return hsv(h, np.full_like(h, 0.75), np.full_like(h, 1.0))


def fx_gold(rng):
    n = noise(rng, 10, 5)
    x, y = grid()
    band = 0.5 + 0.5 * np.sin((x + y) / 90 + n * 6)
    lo, hi = np.array([0.45, 0.28, 0.05]), np.array([1.0, 0.86, 0.45])
    return lo + (hi - lo) * band[..., None]


def fx_silver(rng):
    x, y = grid()
    band = 0.5 + 0.5 * np.sin((x - y) / 110 + noise(rng, 8, 3) * 4)
    return (0.55 + 0.45 * band)[..., None] * np.array([0.92, 0.95, 1.0])


def fx_galaxy(rng):
    n1, n2 = noise(rng, 3, 5), noise(rng, 5, 4)
    pal = np.array([[0.05, 0.02, 0.2], [0.35, 0.1, 0.7], [0.9, 0.3, 0.8], [0.3, 0.8, 1.0]])
    t = np.clip(n1 * 1.4 - 0.2, 0, 0.999) * 3
    i = t.astype(int)
    f = (t - i)[..., None]
    img = pal[i] * (1 - f) + pal[np.minimum(i + 1, 3)] * f
    stars = (rng.rand(H, W) > 0.9985).astype(np.float32)
    stars = np.asarray(Image.fromarray((stars * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.4)), np.float32) / 255
    return np.clip(img * (0.6 + n2[..., None] * 0.6) + stars[..., None] * 9, 0, 1)


def fx_starburst(rng):
    x, y = grid()
    cx, cy = W * rng.uniform(0.35, 0.65), H * rng.uniform(0.3, 0.5)
    a = np.arctan2(y - cy, x - cx)
    r = np.hypot(x - cx, y - cy)
    rays = np.clip(np.sin(a * 14) * 1.5, 0, 1) * np.exp(-r / 700)
    core = np.exp(-r / 160)
    v = np.clip(rays * 0.7 + core, 0, 1)
    tint = hsv(((a / (2 * math.pi)) + r / 1500) % 1, np.full_like(r, 0.5), np.full_like(r, 1.0))
    return tint * v[..., None]


def fx_shatter(rng):
    sw, sh = 250, 350
    pts = rng.rand(70, 2) * [sw, sh]
    yy, xx = np.mgrid[0:sh, 0:sw]
    d = (xx[..., None] - pts[:, 0]) ** 2 + (yy[..., None] - pts[:, 1]) ** 2
    idx = d.argmin(-1)
    br = rng.uniform(0.35, 1.0, 70)[idx]
    hue = rng.rand(70)[idx]
    img = hsv(hue, np.full_like(br, 0.35), br)
    edge = (np.abs(np.diff(idx, axis=0, prepend=idx[:1])) + np.abs(np.diff(idx, axis=1, prepend=idx[:, :1]))) > 0
    img[edge] = 1.0
    return np.asarray(Image.fromarray((img * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255


FOILS = {'rainbow': fx_rainbow, 'prismatic': fx_prismatic, 'gold': fx_gold, 'silver': fx_silver,
         'galaxy': fx_galaxy, 'starburst': fx_starburst, 'shatter': fx_shatter}


def apply_foil(base, name, mask, k, rng):
    fx = FOILS[name](rng)
    m = (np.asarray(mask, np.float32) / 255 * k)[..., None]
    scr = 1 - (1 - base) * (1 - fx * 0.85)
    mul = base * (0.55 + fx * 0.9)
    mixed = scr * 0.5 + mul * 0.5 if name not in ('starburst',) else scr
    return np.clip(base * (1 - m) + mixed * m, 0, 1)


# ---------------- rarity symbol ----------------
def rarity_symbol(d, cx, cy, idx, col):
    r = 15
    n = [1, 1, 1, 2, 2, 1, 2, 2, 3, 3, 3, 4, 1][idx]
    shape = ['circle', 'diamond', 'star', 'star', 'star', 'spark', 'spark', 'star', 'star', 'spark', 'star', 'spark', 'diamond'][idx]
    w = n * (r * 2 + 6)
    x0 = cx - w / 2 + r
    for i in range(n):
        x = x0 + i * (r * 2 + 6)
        if shape == 'circle':
            d.ellipse([x - r, cy - r, x + r, cy + r], fill=col, outline=(0, 0, 0), width=3)
        elif shape == 'diamond':
            d.polygon([(x, cy - r), (x + r, cy), (x, cy + r), (x - r, cy)], fill=col, outline=(0, 0, 0))
        elif shape == 'star':
            pts = [(x + (r if j % 2 == 0 else r * .45) * math.cos(-math.pi / 2 + math.pi * j / 5),
                    cy + (r if j % 2 == 0 else r * .45) * math.sin(-math.pi / 2 + math.pi * j / 5)) for j in range(10)]
            d.polygon(pts, fill=col, outline=(0, 0, 0))
        else:
            pts = [(x + (r * 1.1 if j % 2 == 0 else r * .25) * math.cos(-math.pi / 2 + math.pi * j / 4),
                    cy + (r * 1.1 if j % 2 == 0 else r * .25) * math.sin(-math.pi / 2 + math.pi * j / 4)) for j in range(8)]
            d.polygon(pts, fill=col, outline=(0, 0, 0))


# ---------------- card ----------------
def make_card(art_path, number, total, set_ix=0):
    fn = os.path.basename(art_path)
    name = nice_name(fn)
    rng = random.Random(seed_of(fn))
    nrng = np.random.RandomState(seed_of(fn) % (2 ** 31))
    rarity = pick_rarity(rng)
    rname, _, fcol, full, foils = rarity
    ridx = [r[0] for r in RARITIES].index(rname)
    typ, tcol = rng.choice(TYPES)
    hp = rng.randrange(40, 340, 10) + ridx * 5
    atk = rng.randrange(20, 200, 10)
    dfn = rng.randrange(10, 120, 10)
    atk_name = f'{rng.choice(A1)} {rng.choice(A2)}'
    abil_name = f'{rng.choice(A1)} {rng.choice(A2)}'
    abil_txt = rng.choice(EFFECT)
    art = Image.open(art_path).convert('RGB')

    card = Image.new('RGB', (W, H), fcol)
    d = ImageDraw.Draw(card, 'RGBA')
    frame_mask = Image.new('L', (W, H), 255)
    if full:
        inset = 26
        win = (inset, inset, W - inset, H - inset)
        card.paste(cover(art, W - 2 * inset, H - 2 * inset), (inset, inset), rr_mask((0, 0, W - 2 * inset, H - 2 * inset), 24, (W - 2 * inset, H - 2 * inset)))
        # top and bottom shading for text
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        for i in range(170):
            od.line([(inset, inset + i), (W - inset, inset + i)], fill=(0, 0, 0, int(170 * (1 - i / 170) ** 1.5)))
        for i in range(330):
            od.line([(inset, H - inset - i), (W - inset, H - inset - i)], fill=(0, 0, 0, int(215 * (1 - i / 330) ** 1.3)))
        card.paste(ov, (0, 0), ov)
        d = ImageDraw.Draw(card, 'RGBA')
        art_mask = rr_mask(win, 24)
        frame_mask = ImageChops.subtract(Image.new('L', (W, H), 255), art_mask)
    else:
        d.rounded_rectangle((26, 26, W - 26, H - 26), 30, fill=tuple(int(c * .22) + 28 for c in tcol))
        win = (60, 150, W - 60, 800)
        card.paste(cover(art, win[2] - win[0], win[3] - win[1]), (win[0], win[1]))
        d.rectangle(win, outline=(250, 235, 170), width=6)
        frame_mask = Image.new('L', (W, H), 255)
        ImageDraw.Draw(frame_mask).rounded_rectangle((26, 26, W - 26, H - 26), 30, fill=0)
        art_mask = Image.new('L', (W, H), 0)
        ImageDraw.Draw(art_mask).rectangle(win, fill=255)
    # ---- foil ----
    arr = np.asarray(card, np.float32) / 255
    for f in foils:
        arr = apply_foil(arr, f, frame_mask, 0.8 if not full else 0.7, nrng)
        if full or rname == 'Double Rare':
            arr = apply_foil(arr, f, art_mask, 0.10 if f not in ('shatter', 'starburst') else 0.08, nrng)
    if rname == 'Double Rare':
        arr = apply_foil(arr, 'rainbow', art_mask, 0.28, nrng)
    card = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(card, 'RGBA')

    # ---- name bar ----
    fn_name = fit(d, name.upper(), 'Arial Black.ttf', 58, 640)
    if full:
        text_shadow(d, (58, 52), name.upper(), fn_name)
    else:
        d.rounded_rectangle((50, 44, W - 50, 134), 22, fill=(250, 244, 225, 235), outline=(30, 25, 20), width=4)
        d.text((74, 89), name.upper(), font=fn_name, fill=(25, 20, 20), anchor='lm')
    hpf = font('Arial Black.ttf', 44)
    hp_col = (255, 255, 255) if full else (190, 30, 30)
    hx = W - 70
    d.text((hx, 89 if not full else 78), f'{hp}', font=hpf, fill=(0, 0, 0) if not full else (255, 255, 255), anchor='rm',
           stroke_width=0 if not full else 3, stroke_fill=(0, 0, 0))
    d.text((hx - d.textlength(str(hp), font=hpf) - 8, 94 if not full else 83), 'HP', font=font('Arial Rounded Bold.ttf', 26),
           fill=hp_col, anchor='rm')
    d.ellipse((hx - 150, 70, hx - 150 + 0, 70), fill=tcol)
    # ---- body ----
    bf = font('Arial Rounded Bold.ttf', 34)
    sf = font('Arial Rounded Bold.ttf', 26)
    if full:
        y0 = H - 330
    else:
        y0 = 818
        d.rounded_rectangle((60, y0, 60 + 330, y0 + 44), 20, fill=tcol + (255,), outline=(20, 20, 20), width=3)
        d.text((225, y0 + 22), f'{typ.upper()} • {rname.upper()}', font=font('Arial Bold.ttf', 22), fill=(255, 255, 255), anchor='mm')
        y0 += 62
    ink = (255, 255, 255) if full else (245, 240, 225)
    d.text((70, y0), f'ABILITY  {abil_name}', font=font('Arial Black.ttf', 32), fill=(255, 215, 90), anchor='la')
    for i, ln in enumerate(wrap(d, abil_txt, bf, W - 140)):
        d.text((70, y0 + 46 + i * 40), ln, font=bf, fill=ink, anchor='la')
    y1 = y0 + 46 + 40 * max(1, len(wrap(d, abil_txt, bf, W - 140))) + 14
    d.text((70, y1), atk_name, font=font('Arial Black.ttf', 34), fill=ink, anchor='la')
    d.text((W - 70, y1), str(atk), font=font('Arial Black.ttf', 44), fill=ink, anchor='ra')
    # stat plates
    py = H - 150
    for i, (lab, val) in enumerate((('ATK', atk), ('DEF', dfn), ('TYPE', typ))):
        x0 = 70 + i * 215
        d.rounded_rectangle((x0, py, x0 + 195, py + 56), 14, fill=(15, 12, 20, 215), outline=(255, 255, 255, 200), width=2)
        d.text((x0 + 16, py + 28), lab, font=font('Arial Bold.ttf', 22), fill=(255, 215, 90), anchor='lm')
        d.text((x0 + 180, py + 28), str(val), font=font('Arial Black.ttf', 30), fill=(255, 255, 255), anchor='rm')
    # footer
    foot = font('Arial Bold.ttf', 26)
    sc, sn = SETS[set_ix]
    code = f'{sc}  {number:03d}/{total:03d}'
    text_shadow(d, (70, H - 62), code, foot, anchor='lm', sh=2)
    rarity_symbol(d, W // 2 + 40, H - 62, ridx, tuple(int(c) for c in (fcol if ridx > 1 else (235, 235, 235))))
    text_shadow(d, (W - 70, H - 62), 'PACKWRIGHT', font('Arial Black.ttf', 26), anchor='rm', sh=2)
    if rname == 'Limited Edition':
        text_shadow(d, (W // 2, H - 205 if full else 150), f'LIMITED {rng.randrange(1, 50):03d}/050', font('Arial Black.ttf', 30),
                    fill=(255, 235, 150), anchor='mm', sh=2)

    # rounded corners -> RGBA
    out = card.convert('RGBA')
    out.putalpha(rr_mask((0, 0, W, H), 44))
    meta = dict(number=number, name=name, rarity=rname, type=typ, hp=hp, atk=atk, dfn=dfn, source=fn)
    return out, meta


def _job(args):
    path, number, total, outdir = args
    img, meta = make_card(path, number, total)
    safe = re.sub(r'[^A-Za-z0-9]', '', meta['name'])
    fname = f'Brainrot_Card_{number:03d}_{safe}.png'
    img.save(os.path.join(outdir, fname))
    meta['file'] = fname
    return meta


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    here = os.path.dirname(os.path.abspath(__file__))
    indir = a[0] if a else os.path.join(here, '..', 'art_inbox')
    outdir = a[1] if len(a) > 1 else os.path.join(here, 'cards')
    limit = int(sys.argv[sys.argv.index('--limit') + 1]) if '--limit' in sys.argv else None
    os.makedirs(outdir, exist_ok=True)
    files = sorted(f for f in os.listdir(indir) if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')))
    if limit:
        files = files[:limit]
    if not files:
        print(f'No images found in {indir}. Put your art there and run again.')
        return
    jobs = [(os.path.join(indir, f), i + 1, len(files), outdir) for i, f in enumerate(files)]
    with Pool() as p:
        metas = p.map(_job, jobs)
    with open(os.path.join(outdir, 'catalog.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(metas[0].keys()))
        w.writeheader()
        w.writerows(metas)
    print(f'Made {len(metas)} cards in {outdir}')


if __name__ == '__main__':
    main()
