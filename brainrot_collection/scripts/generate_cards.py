#!/usr/bin/env python3
"""
Brainrot Card Generator — creates 1000+ cards from downloaded artwork.
Each character gets multiple variant cards across rarities and foil styles.
"""
import sys, os, re, math, json, csv, random, hashlib, shutil
from multiprocessing import Pool, cpu_count
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

BASE = os.path.dirname(os.path.abspath(__file__))
ARTWORK_DIR = os.path.join(BASE, '..', 'downloaded_artwork')
CARDS_DIR = os.path.join(BASE, '..', 'cards')
DB_DIR = os.path.join(BASE, '..', 'database')
REPORT_DIR = os.path.join(BASE, '..', 'reports')

W, H = 1000, 1400
FD = '/System/Library/Fonts/Supplemental/'

def font(name, size):
    try:
        return ImageFont.truetype(FD + name, size)
    except:
        return ImageFont.truetype('/System/Library/Fonts/Arial.ttf', size)

# Rarity definitions: (name, weight, frame_col, full_art, foils, dir)
RARITIES = [
    ('Common',                  0, (150,150,150), False, [],                           'common'),
    ('Uncommon',                0, (60,170,110),  False, [],                           'uncommon'),
    ('Rare',                    0, (200,205,215), False, ['silver'],                   'rare'),
    ('Double Rare',             0, (120,140,255), False, ['rainbow'],                  'double_rare'),
    ('Ultra Rare',              0, (150,90,255),  True,  ['prismatic','starburst'],    'ultra_rare'),
    ('Illustration Rare',       0, (255,190,90),  True,  [],                           'illustration_rare'),
    ('Special Illustration Rare',0,(255,120,170), True,  ['shatter'],                 'special_illustration'),
    ('Secret Rare',             0, (235,190,70),  True,  ['gold','rainbow'],           'secret_rare'),
    ('Hyper Rare',              0, (230,175,50),  True,  ['gold','shatter'],           'hyper_rare'),
    ('Mythical Rare',           0, (120,230,220), True,  ['galaxy'],                   'mythical'),
    ('Godly Rare',              0, (255,255,255), True,  ['rainbow','starburst'],      'godly'),
    ('Secret Godly',            0, (255,245,200), True,  ['galaxy','rainbow','gold'],  'secret_godly'),
    ('Limited Edition',         0, (60,60,70),    False, ['silver','shatter'],         'limited_edition'),
]
RARITY_NAMES = [r[0] for r in RARITIES]

SETS = [
    ('BRN', 'Brainrot Origins'),
    ('CLS', 'Classic Brainrot'),
    ('LGN', 'Legendary Brainrot'),
    ('CSM', 'Cosmic Brainrot'),
    ('MTH', 'Mythical Brainrot'),
    ('EVL', 'Evolution'),
    ('FUS', 'Fusion'),
    ('SCR', 'Secret Brainrot'),
    ('GOD', 'Godly'),
    ('SIL', 'Special Illustrations'),
]

TYPES = [
    ('Chaos',  (230,80,80)),
    ('Aqua',   (70,150,240)),
    ('Sleep',  (150,110,220)),
    ('Snack',  (240,170,60)),
    ('Turbo',  (80,200,120)),
    ('Void',   (90,90,120)),
    ('Brainrot',(200,80,160)),
    ('Sahur',  (255,165,0)),
    ('Cosmic', (100,200,255)),
    ('Meme',   (180,100,255)),
]

A1 = ['Sahur','Turbo','Glitch','Sigma','Cursed','Mega','Skibidi','Ohio','Rizz','Aura',
      'Bonk','Zoom','Ultra','Omega','Delta','Alpha','Brainrot','Italian','Chaos','Mystic']
A2 = ['Slam','Rush','Blast','Stare','Spin','Wobble','Scream','Dance','Barrage','Drift',
      'Strike','Surge','Burst','Flash','Pulse','Charge','Storm','Wave','Ray','Crush']
EFFECTS = [
    'Opponent skips their next turn.',
    'Heal 30 HP.',
    'Flip a coin: heads, deal double damage.',
    'Draw a card.',
    'Opponent discards a card.',
    'Gain +20 DEF until your next turn.',
    'Deal 20 damage to each benched character.',
    'Swap with a benched character.',
    'All opponents lose 15 HP.',
    'Your next attack deals +40 damage.',
    'Remove all debuffs from your team.',
    'Steal 1 energy from opponent.',
    'Double your DEF stat this round.',
    'Each player draws 2 cards.',
    'Opponent\'s next attack misses.',
    'Gain immunity to effects for 1 turn.',
    'Summon a random Brainrot ally.',
    'Your HP cannot drop below 10 this turn.',
]

FLAVOR_TEXTS = [
    '"When in doubt, brainrot out." - Ancient Italian wisdom',
    '"No one can stop the Sahur." - Anonymous',
    '"The chaos is the point." - Italian Brainrot Lore',
    '"Born in the internet, raised in the memes." - Unknown',
    '"Resistance is futile. The brainrot spreads." - Tung Tung Sahur',
    '"In Italy, the animals evolved differently." - Documentary, 2024',
    '"Some call it madness. We call it culture." - Brainrot Weekly',
    '"The meme that refuses to die." - Internet Historian',
    '"Transcending logic since 2024." - Official Brainrot Archives',
    '"Reality is just a suggestion." - Tralalero Tralala',
    '"Power level: Incomprehensible." - Pokémon Brainrot Edition',
    '"From the depths of AI, legends emerge." - Brainrot Origins',
    '"Too powerful to be contained." - Classified Government Report',
    '"It just works." - Todd Howard, probably',
]

# Variant definitions: (variant_name, rarity_override, set_ix, foil_override, seed_offset)
# rarity_override = None means use default distribution
VARIANTS = [
    # Standard set (Brainrot Origins)
    ('Standard',              'Common',                  0, None,       0),
    ('Standard',              'Uncommon',                0, None,       1),
    ('Standard',              'Rare',                    0, None,       2),
    ('Holographic',           'Double Rare',             0, 'rainbow',  3),
    ('Full Art',              'Ultra Rare',              0, None,       4),
    ('Prismatic',             'Ultra Rare',              0, 'prismatic',5),
    ('Gold Foil',             'Secret Rare',             0, 'gold',     6),
    ('Illustration',          'Illustration Rare',       0, None,       7),
    ('Special Illustration',  'Special Illustration Rare', 0, 'shatter',8),
    ('Hyper',                 'Hyper Rare',              0, 'gold',     9),
    # Classic set
    ('Classic Standard',      'Common',                  1, None,       10),
    ('Classic Rare',          'Rare',                    1, 'silver',   11),
    ('Classic Ultra',         'Ultra Rare',              1, 'starburst',12),
    # Legendary set
    ('Legendary',             'Mythical Rare',           2, 'galaxy',   13),
    ('Godly',                 'Godly Rare',              2, 'rainbow',  14),
    # Cosmic set
    ('Cosmic',                'Secret Rare',             3, 'galaxy',   15),
    ('Cosmic Hyper',          'Hyper Rare',              3, 'rainbow',  16),
    # Mythical set
    ('Mythical',              'Mythical Rare',           4, 'galaxy',   17),
    ('Secret Godly',          'Secret Godly',            4, 'galaxy',   18),
    # Evolution
    ('Evolution',             'Double Rare',             5, 'prismatic',19),
    ('Evolution Rare',        'Rare',                    5, 'silver',   20),
    # Fusion
    ('Fusion',                'Ultra Rare',              6, 'starburst',21),
    ('Fusion Secret',         'Secret Rare',             6, 'gold',     22),
    # Secret
    ('Secret',                'Secret Rare',             7, 'shatter',  23),
    ('Secret Godly',          'Secret Godly',            7, 'rainbow',  24),
    # Godly set
    ('Godly Standard',        'Godly Rare',              8, 'starburst',25),
    ('Godly Secret',          'Secret Godly',            8, 'galaxy',   26),
]


def seed_of(s): return int(hashlib.md5(s.encode()).hexdigest()[:8], 16)

def cover(im, w, h, fx=0.5, fy=0.4):
    s = max(w / im.width, h / im.height)
    r = im.resize((max(w, round(im.width*s)), max(h, round(im.height*s))), Image.LANCZOS)
    x, y = int((r.width - w) * fx), int((r.height - h) * fy)
    return r.crop((x, y, x+w, y+h))

def rr_mask(box, r, size=(W,H)):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, r, fill=255)
    return m

def fit(draw, text, fnt_name, size, maxw, minsize=18):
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
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines or ['']

def text_shadow(d, xy, t, f, fill=(255,255,255), anchor='la', sh=3):
    d.text((xy[0]+sh, xy[1]+sh), t, font=f, fill=(0,0,0,160), anchor=anchor)
    d.text(xy, t, font=f, fill=fill, anchor=anchor, stroke_width=2, stroke_fill=(0,0,0))

# Foil effects
def grid():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    return x, y

def hsv(h, s, v):
    i = np.floor(h*6).astype(int) % 6
    f = h*6 - np.floor(h*6)
    p, q, t = v*(1-s), v*(1-f*s), v*(1-(1-f)*s)
    cs = [(v,t,p),(q,v,p),(p,v,t),(p,q,v),(t,p,v),(v,p,q)]
    out = np.zeros(h.shape+(3,))
    for k in range(6):
        for c in range(3):
            out[...,c] = np.where(i==k, cs[k][c], out[...,c])
    return out

def noise(rng, scale, oct=4):
    acc = np.zeros((H,W), np.float32)
    amp = 1.0
    for o in range(oct):
        n = max(2, int(scale * 2**o))
        a = rng.rand(int(n*H/W)+2, n).astype(np.float32)
        im = Image.fromarray((a*255).astype(np.uint8)).resize((W,H), Image.BICUBIC)
        acc += np.asarray(im, np.float32)/255 * amp
        amp *= 0.5
    return acc / (acc.max() or 1)

def fx_rainbow(rng):
    x, y = grid()
    a = rng.uniform(0.3, 1.2)
    h = ((x*math.cos(a)+y*math.sin(a))/rng.uniform(380,620)+rng.rand()) % 1
    return hsv(h, np.full_like(h,0.8), np.full_like(h,1.0))

def fx_prismatic(rng):
    x, y = grid()
    h = (np.floor(((x+y*0.6)/70))*0.137 + noise(rng,6,2)*0.5) % 1
    return hsv(h, np.full_like(h,0.75), np.full_like(h,1.0))

def fx_gold(rng):
    n = noise(rng, 10, 5)
    x, y = grid()
    band = 0.5+0.5*np.sin((x+y)/90+n*6)
    lo, hi = np.array([0.45,0.28,0.05]), np.array([1.0,0.86,0.45])
    return lo + (hi-lo)*band[...,None]

def fx_silver(rng):
    x, y = grid()
    band = 0.5+0.5*np.sin((x-y)/110+noise(rng,8,3)*4)
    return (0.55+0.45*band)[...,None]*np.array([0.92,0.95,1.0])

def fx_galaxy(rng):
    n1, n2 = noise(rng,3,5), noise(rng,5,4)
    pal = np.array([[0.05,0.02,0.2],[0.35,0.1,0.7],[0.9,0.3,0.8],[0.3,0.8,1.0]])
    t = np.clip(n1*1.4-0.2, 0, 0.999)*3
    i = t.astype(int)
    fr = (t-i)[...,None]
    img = pal[i]*(1-fr)+pal[np.minimum(i+1,3)]*fr
    stars = (rng.rand(H,W)>0.9985).astype(np.float32)
    stars = np.asarray(Image.fromarray((stars*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.4)), np.float32)/255
    return np.clip(img*(0.6+n2[...,None]*0.6)+stars[...,None]*9, 0, 1)

def fx_starburst(rng):
    x, y = grid()
    cx, cy = W*rng.uniform(0.35,0.65), H*rng.uniform(0.3,0.5)
    a = np.arctan2(y-cy, x-cx)
    r = np.hypot(x-cx, y-cy)
    rays = np.clip(np.sin(a*14)*1.5, 0, 1)*np.exp(-r/700)
    core = np.exp(-r/160)
    v = np.clip(rays*0.7+core, 0, 1)
    tint = hsv(((a/(2*math.pi))+r/1500)%1, np.full_like(r,0.5), np.full_like(r,1.0))
    return tint*v[...,None]

def fx_shatter(rng):
    sw, sh = 250, 350
    pts = rng.rand(70,2)*[sw,sh]
    yy, xx = np.mgrid[0:sh, 0:sw]
    d = (xx[...,None]-pts[:,0])**2+(yy[...,None]-pts[:,1])**2
    idx = d.argmin(-1)
    br = rng.uniform(0.35,1.0,70)[idx]
    hue = rng.rand(70)[idx]
    img = hsv(hue, np.full_like(br,0.35), br)
    edge = (np.abs(np.diff(idx,axis=0,prepend=idx[:1]))+np.abs(np.diff(idx,axis=1,prepend=idx[:,:1])))>0
    img[edge] = 1.0
    return np.asarray(Image.fromarray((img*255).astype(np.uint8)).resize((W,H),Image.BILINEAR),np.float32)/255

FOILS = {'rainbow':fx_rainbow,'prismatic':fx_prismatic,'gold':fx_gold,'silver':fx_silver,
         'galaxy':fx_galaxy,'starburst':fx_starburst,'shatter':fx_shatter}

def apply_foil(base, name, mask, k, rng):
    fx = FOILS[name](rng)
    m = (np.asarray(mask,np.float32)/255*k)[...,None]
    scr = 1-(1-base)*(1-fx*0.85)
    mul = base*(0.55+fx*0.9)
    mixed = scr*0.5+mul*0.5 if name not in ('starburst',) else scr
    return np.clip(base*(1-m)+mixed*m, 0, 1)

def rarity_symbol(d, cx, cy, idx, col):
    r = 15
    n = [1,1,1,2,2,1,2,2,3,3,3,4,1][idx]
    shape = ['circle','diamond','star','star','star','spark','spark','star','star','spark','star','spark','diamond'][idx]
    w = n*(r*2+6)
    x0 = cx-w/2+r
    for i in range(n):
        x = x0+i*(r*2+6)
        if shape=='circle':
            d.ellipse([x-r,cy-r,x+r,cy+r], fill=col, outline=(0,0,0), width=3)
        elif shape=='diamond':
            d.polygon([(x,cy-r),(x+r,cy),(x,cy+r),(x-r,cy)], fill=col, outline=(0,0,0))
        elif shape=='star':
            pts=[(x+(r if j%2==0 else r*.45)*math.cos(-math.pi/2+math.pi*j/5),
                  cy+(r if j%2==0 else r*.45)*math.sin(-math.pi/2+math.pi*j/5)) for j in range(10)]
            d.polygon(pts, fill=col, outline=(0,0,0))
        else:
            pts=[(x+(r*1.1 if j%2==0 else r*.25)*math.cos(-math.pi/2+math.pi*j/4),
                  cy+(r*1.1 if j%2==0 else r*.25)*math.sin(-math.pi/2+math.pi*j/4)) for j in range(8)]
            d.polygon(pts, fill=col, outline=(0,0,0))

def make_card(art_path, char_name, variant_name, rarity_name, set_ix,
              foil_override, seed_offset, card_number, total_cards):
    seed_str = f'{char_name}_{variant_name}_{rarity_name}_{seed_offset}'
    rng = random.Random(seed_of(seed_str))
    nrng = np.random.RandomState(seed_of(seed_str) % (2**31))

    ridx = RARITY_NAMES.index(rarity_name)
    rname, _, fcol, full, foils_default, rdir = RARITIES[ridx]

    # Apply foil override
    foils = foils_default.copy()
    if foil_override and foil_override not in foils:
        foils = [foil_override] + foils

    typ, tcol = rng.choice(TYPES)
    hp = rng.randrange(40, 400, 10) + ridx * 10
    atk = rng.randrange(20, 250, 10) + ridx * 5
    dfn = rng.randrange(10, 150, 10) + ridx * 3
    atk_name = f'{rng.choice(A1)} {rng.choice(A2)}'
    abil_name = f'{rng.choice(A1)} {rng.choice(A2)}'
    abil_txt = rng.choice(EFFECTS)
    flavor = rng.choice(FLAVOR_TEXTS)

    art = Image.open(art_path).convert('RGB')
    card = Image.new('RGB', (W,H), fcol)
    d = ImageDraw.Draw(card, 'RGBA')
    frame_mask = Image.new('L', (W,H), 255)

    if full:
        inset = 26
        win = (inset, inset, W-inset, H-inset)
        card.paste(cover(art, W-2*inset, H-2*inset), (inset, inset),
                   rr_mask((0,0,W-2*inset,H-2*inset), 24, (W-2*inset,H-2*inset)))
        # Dark overlays for text readability
        ov = Image.new('RGBA', (W,H), (0,0,0,0))
        od = ImageDraw.Draw(ov)
        for i in range(180):
            od.line([(inset,inset+i),(W-inset,inset+i)], fill=(0,0,0,int(180*(1-i/180)**1.5)))
        for i in range(360):
            od.line([(inset,H-inset-i),(W-inset,H-inset-i)], fill=(0,0,0,int(220*(1-i/360)**1.3)))
        card.paste(ov, (0,0), ov)
        d = ImageDraw.Draw(card, 'RGBA')
        art_mask = rr_mask(win, 24)
        frame_mask = ImageChops.subtract(Image.new('L',(W,H),255), art_mask)
    else:
        d.rounded_rectangle((26,26,W-26,H-26), 30, fill=tuple(int(c*.22)+28 for c in tcol))
        win = (60, 148, W-60, 800)
        card.paste(cover(art, win[2]-win[0], win[3]-win[1]), (win[0], win[1]))
        d.rectangle(win, outline=(250,235,170), width=6)
        frame_mask = Image.new('L', (W,H), 255)
        ImageDraw.Draw(frame_mask).rounded_rectangle((26,26,W-26,H-26), 30, fill=0)
        art_mask = Image.new('L', (W,H), 0)
        ImageDraw.Draw(art_mask).rectangle(win, fill=255)

    # Apply foils
    arr = np.asarray(card, np.float32)/255
    for f in foils:
        arr = apply_foil(arr, f, frame_mask, 0.8 if not full else 0.7, nrng)
        if full or rname == 'Double Rare':
            arr = apply_foil(arr, f, art_mask, 0.10 if f not in ('shatter','starburst') else 0.08, nrng)
    if rname == 'Double Rare':
        arr = apply_foil(arr, 'rainbow', art_mask, 0.28, nrng)
    card = Image.fromarray((np.clip(arr,0,1)*255).astype(np.uint8))
    d = ImageDraw.Draw(card, 'RGBA')

    # Name bar
    display_name = f'{char_name}' if variant_name == 'Standard' else f'{char_name}'
    fn_name = fit(d, display_name.upper(), 'Arial Black.ttf', 54, 630)
    if full:
        text_shadow(d, (58, 50), display_name.upper(), fn_name)
    else:
        d.rounded_rectangle((50,44,W-50,132), 22, fill=(250,244,225,235), outline=(30,25,20), width=4)
        d.text((74, 88), display_name.upper(), font=fn_name, fill=(25,20,20), anchor='lm')

    # HP
    hpf = font('Arial Black.ttf', 44)
    hp_col = (255,255,255) if full else (190,30,30)
    hx = W-70
    d.text((hx, 88 if not full else 76), f'{hp}', font=hpf,
           fill=(0,0,0) if not full else (255,255,255), anchor='rm',
           stroke_width=0 if not full else 3, stroke_fill=(0,0,0))
    d.text((hx-d.textlength(str(hp),font=hpf)-8, 93 if not full else 81),
           'HP', font=font('Arial Rounded Bold.ttf', 26), fill=hp_col, anchor='rm')

    # Variant badge
    if variant_name != 'Standard' and not full:
        vf = font('Arial Bold.ttf', 18)
        vw = d.textlength(variant_name.upper(), font=vf) + 20
        d.rounded_rectangle((W-50-vw, 48, W-54, 80), 10, fill=(*tcol, 200))
        d.text((W-54-vw/2, 64), variant_name.upper(), font=vf, fill=(255,255,255), anchor='mm')

    # Body
    bf = font('Arial Rounded Bold.ttf', 32)
    ink = (255,255,255) if full else (245,240,225)
    if full:
        y0 = H-350
    else:
        y0 = 820
        d.rounded_rectangle((60,y0,60+340,y0+44), 20, fill=tcol+(255,), outline=(20,20,20), width=3)
        d.text((230, y0+22), f'{typ.upper()} • {rname.upper()}',
               font=font('Arial Bold.ttf', 20), fill=(255,255,255), anchor='mm')
        y0 += 62

    # Ability
    d.text((70, y0), f'ABILITY  {abil_name}', font=font('Arial Black.ttf', 30),
           fill=(255,215,90), anchor='la')
    lines = wrap(d, abil_txt, bf, W-140)
    for i, ln in enumerate(lines[:3]):
        d.text((70, y0+44+i*38), ln, font=bf, fill=ink, anchor='la')
    y1 = y0+44+38*max(1,len(lines[:3]))+12

    # Attack
    d.text((70, y1), atk_name, font=font('Arial Black.ttf', 32), fill=ink, anchor='la')
    d.text((W-70, y1), str(atk), font=font('Arial Black.ttf', 42), fill=ink, anchor='ra')

    # Flavor text (if room)
    if not full:
        yf = y1 + 46
        ff = font('Arial.ttf', 20)
        flav_lines = wrap(d, flavor, ff, W-140)
        for i, fl in enumerate(flav_lines[:2]):
            d.text((70, yf+i*24), fl, font=ff, fill=(200,195,175), anchor='la')

    # Stat plates
    py = H-148
    for i, (lab, val) in enumerate((('ATK',atk),('DEF',dfn),('TYPE',typ))):
        x0 = 70+i*215
        d.rounded_rectangle((x0,py,x0+195,py+56), 14, fill=(15,12,20,215), outline=(255,255,255,200), width=2)
        d.text((x0+16, py+28), lab, font=font('Arial Bold.ttf', 22), fill=(255,215,90), anchor='lm')
        d.text((x0+180, py+28), str(val), font=font('Arial Black.ttf', 28), fill=(255,255,255), anchor='rm')

    # Footer
    foot = font('Arial Bold.ttf', 24)
    sc, sn = SETS[set_ix]
    code = f'{sc}  {card_number:03d}/{total_cards:03d}'
    text_shadow(d, (70, H-60), code, foot, anchor='lm', sh=2)
    rarity_symbol(d, W//2+40, H-60, ridx, tuple(int(c) for c in (fcol if ridx>1 else (235,235,235))))
    text_shadow(d, (W-70, H-60), 'PACKWRIGHT', font('Arial Black.ttf', 24), anchor='rm', sh=2)

    if rname == 'Limited Edition':
        num = rng.randrange(1,50)
        text_shadow(d, (W//2, H-205 if full else 148),
                    f'LIMITED {num:03d}/050', font('Arial Black.ttf', 28),
                    fill=(255,235,150), anchor='mm', sh=2)

    # Rounded corners
    out = card.convert('RGBA')
    out.putalpha(rr_mask((0,0,W,H), 44))

    meta = {
        'card_number': card_number,
        'character_name': char_name,
        'variant': variant_name,
        'rarity': rname,
        'type': typ,
        'hp': hp,
        'atk': atk,
        'dfn': dfn,
        'set': sn,
        'set_code': sc,
        'art_source': art_path,
    }
    return out, meta, rdir


def _job(args):
    (art_path, art_label, char_name, variant_name, rarity_name, set_ix,
     foil_override, seed_offset, card_number, total_cards, out_base) = args
    try:
        img, meta, rdir = make_card(art_path, char_name, variant_name, rarity_name,
                                     set_ix, foil_override, seed_offset, card_number, total_cards)
        safe_char = re.sub(r'[^A-Za-z0-9]', '_', char_name)[:30]
        safe_var = re.sub(r'[^A-Za-z0-9]', '_', variant_name)[:20]
        fname = f'{card_number:04d}_{safe_char}_{safe_var}_{art_label}.png'
        out_dir = os.path.join(out_base, rdir)
        os.makedirs(out_dir, exist_ok=True)
        fpath = os.path.join(out_dir, fname)
        img.save(fpath, 'PNG')
        meta['file'] = fname
        meta['path'] = fpath
        meta['rarity_dir'] = rdir
        meta['art_label'] = art_label
        return meta
    except Exception as e:
        return {'error': str(e), 'card_number': card_number, 'character_name': char_name}


def main():
    # Load character database
    db_path = os.path.join(DB_DIR, 'characters.json')
    if not os.path.exists(db_path):
        print('Run download_artwork.py first')
        sys.exit(1)

    with open(db_path) as f:
        characters = json.load(f)

    characters = [c for c in characters if c.get('status') == 'ok']
    print(f'Characters available: {len(characters)}')

    # Load multi-art database
    multi_art = {}
    multi_art_path = os.path.join(DB_DIR, 'multi_art.json')
    if os.path.exists(multi_art_path):
        with open(multi_art_path) as f:
            multi_art = json.load(f)
        print(f'Multi-art loaded: {len(multi_art)} characters')

    def get_arts(char):
        """Return list of (art_path, art_label) for a character."""
        import re as _re
        cid = _re.sub(r'[^a-z0-9]+', '_', char['name'].lower()).strip('_')
        if cid in multi_art and multi_art[cid]['arts']:
            return [(a['path'], a['label']) for a in multi_art[cid]['arts']
                    if os.path.exists(a['path']) and os.path.getsize(a['path']) > 1000]
        base = os.path.join(char['dir'], char['file'])
        return [(base, 'v1')] if os.path.exists(base) else []

    # Build job list: each character × each variant, rotating art files
    jobs = []
    card_number = 1
    total_cards = len(characters) * len(VARIANTS)

    for char in characters:
        arts = get_arts(char)
        if not arts:
            print(f'  Missing art: {char["name"]}')
            continue

        for vi, (var_name, rarity, set_ix, foil_ov, seed_off) in enumerate(VARIANTS):
            art_path, art_label = arts[vi % len(arts)]
            jobs.append((
                art_path, art_label, char['name'], var_name, rarity, set_ix,
                foil_ov, seed_off, card_number, total_cards, CARDS_DIR
            ))
            card_number += 1

    total_cards = len(jobs)
    print(f'Generating {total_cards} cards using {cpu_count()} cores...')

    # Update total in jobs
    jobs = [(j[0],j[1],j[2],j[3],j[4],j[5],j[6],j[7],j[8],total_cards,j[10]) for j in jobs]

    # Process in batches
    BATCH = 200
    all_meta = []
    errors = []

    for b in range(0, len(jobs), BATCH):
        batch = jobs[b:b+BATCH]
        with Pool(processes=min(cpu_count(), 8)) as pool:
            results = pool.map(_job, batch)

        for r in results:
            if 'error' in r:
                errors.append(r)
            else:
                all_meta.append(r)

        done = min(b+BATCH, len(jobs))
        print(f'  Progress: {done}/{len(jobs)} ({done*100//len(jobs)}%) — {len(errors)} errors')

        # Save progress
        with open(os.path.join(DB_DIR, 'cards.json'), 'w') as f:
            json.dump(all_meta, f, indent=2)

    # Save final databases
    with open(os.path.join(DB_DIR, 'cards.json'), 'w') as f:
        json.dump(all_meta, f, indent=2)

    # Rarity counts
    rarity_counts = {}
    for m in all_meta:
        r = m.get('rarity','?')
        rarity_counts[r] = rarity_counts.get(r,0) + 1

    # Set counts
    set_counts = {}
    for m in all_meta:
        s = m.get('set','?')
        set_counts[s] = set_counts.get(s,0) + 1

    report = {
        'total_characters': len(characters),
        'total_cards': len(all_meta),
        'total_variants': len(VARIANTS),
        'errors': len(errors),
        'by_rarity': rarity_counts,
        'by_set': set_counts,
        'error_list': errors[:20],
    }
    with open(os.path.join(REPORT_DIR, 'card_generation_report.json'), 'w') as f:
        json.dump(report, f, indent=2)

    print(f'\n=== GENERATION COMPLETE ===')
    print(f'Characters: {len(characters)}')
    print(f'Cards generated: {len(all_meta)}')
    print(f'Errors: {len(errors)}')
    print(f'\nBy rarity:')
    for r, c in sorted(rarity_counts.items()):
        print(f'  {r}: {c}')
    print(f'\nOutput: {CARDS_DIR}')


if __name__ == '__main__':
    main()
