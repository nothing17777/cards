#!/usr/bin/env python3
"""Booster pack fronts, one per set. Writes pack_art/<SET>_pack.png (transparent outside the wrapper)."""
import os
from multiprocessing import Pool
import generate_cards as G
from artkit import *

OUT = os.path.join(G.ROOT, "pack_art")
# code: (set name, accent, body colour, background, hero, hero label, left, right)
PACKS = {
    "BRN": ("BRAINROT ORIGINS", (255, 208, 40), (18, 92, 214), "burst", "tralalero_tralala", "Tralalero Tralala", "tung_tung_tung_sahur", "bombombini_gusini"),
    "CLS": ("CLASSIC BRAINROT", (255, 176, 70), (206, 62, 40), "burst", "bananita_dolfinita", "Bananita Dolfinita", "cappuccino_assassino", "chimpanzini_bananini"),
    "CSM": ("COSMIC BRAINROT", (110, 215, 255), (12, 40, 110), "space1", "dolpalero_dalfala", "Dolpalero Dalfala", "la_vaca_saturno_saturnita", "girafa_celeste"),
    "EVL": ("EVOLUTION", (110, 255, 150), (16, 132, 70), "burst", "carrotino_rabbiti", "Carrotino Rabbiti", "brr_brr_patapim", "orangutini_ananasini"),
    "FUS": ("FUSION", (255, 200, 90), (226, 92, 14), "burst", "chipotle_burritino", "Chipotle Burritino", "frigo_camelo", "rhino_toasterino"),
    "GOD": ("GODLY", (255, 236, 120), (214, 138, 20), "heaven", "merluzzini_marraquetini", "Merluzzini Marraquetini", "ballerina_cappuccina", "orcalero_orcala"),
    "LGN": ("LEGENDARY BRAINROT", (208, 176, 255), (74, 30, 160), "space0", "ta_ta_ta_sahur", "Ta Ta Ta Sahur", "teatrino_sbaglino", "boneca_ambalabu"),
    "MTH": ("MYTHICAL BRAINROT", (255, 160, 208), (150, 14, 90), "space2", "lasagnito_pup", "Lasagnito Pup", "tigroligre_frutonni", "sphinxelino_rockelino"),
    "SCR": ("SECRET BRAINROT", (226, 230, 242), (16, 16, 22), "secret", "sneaknoggin", "Sneaknoggin", "bobrito_bandito", "dj_panda"),
}
CX, CY = 500, 650


def background(kind, body, acc, seed):
    if kind == "burst":
        bg = G.bg_burst(body, seed, CX, CY)
        return lerp(bg, screen(bg, col(acc)), glow(CX, CY, 380) * .5)
    if kind.startswith("space"):
        return screen(G.bg_galaxy(seed, G.GAL[int(kind[-1])], CX, CY), col(acc) * (glow(CX, CY, 330) * .35)[..., None])
    if kind == "secret":
        hue = holo(3, 420)
        v, e = shards(6, 46)
        bg = hsv(hue + v * .3, .5, 1.) * (.05 + .30 * rays(CX, CY, 25, 1, 2.2) * np.clip(polar(CX, CY)[1] / 500, 0, 1) + .1 * v)[..., None]
        return screen(bg, hsv(hue, .45, 1.) * (e * .5 + glow(CX, CY, 330) * .35)[..., None])
    r = polar(CX, CY)[1]                            # heaven
    bg = ramp(np.clip(r / 950, 0, 1), [(0, (255, 255, 255)), (.35, (255, 238, 170)), (.7, (236, 164, 40)), (1, (120, 62, 6))])
    bg = screen(bg, (rays(CX, CY, 21, 1, 2.2) * .5)[..., None])
    wb, we = wings(500, 700)
    bg = bg * (1 - .3 * cv2.GaussianBlur(wb, (0, 0), 16)[..., None])
    bg = lerp(bg, ramp(wb, [(0, (240, 176, 70)), (.45, (255, 232, 170)), (1, (255, 255, 255))]), np.clip(wb * 4, 0, 1) * .95)
    return lerp(bg, col((170, 96, 10)), we * .5)


def arch(im, bend):
    """Bow lettering upward in the middle."""
    a = np.asarray(im)
    pad = np.zeros((bend, a.shape[1], 4), np.uint8)
    a = np.vstack([pad, a])
    h, w = a.shape[:2]
    x, y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    y = y + bend * (1 - ((x - w / 2) / (w / 2)) ** 2)
    pre = a.astype(np.float32)
    pre[..., :3] *= pre[..., 3:] / 255
    o = cv2.remap(pre, x, y, cv2.INTER_LINEAR, borderValue=0)
    o[..., :3] /= np.maximum(o[..., 3:] / 255, 1e-3)
    return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8), "RGBA")


def centre(im, g, y): im.alpha_composite(g, ((W - g.width) // 2, y))


def pack(code):
    name, acc, body, kind, hero, label, left, right = PACKS[code]
    seed = G.seed_of("pack" + code)
    a = background(kind, body, acc, seed)
    x, y = grid()
    deep = col(mix(body, (6, 4, 18), .72))
    a = lerp(a, deep, np.clip((330 - y) / 330, 0, 1) * .72)

    # supporting characters, then the hero in front
    for cid, box, dim in ((left, (4, 325, 372, 800), .12), (right, (628, 325, 996, 800), .12), (hero, (135, 340, 865, 1065), 0)):
        rgb, al = full(*fit_char(G.character(cid)["cut"], box))
        rgb = vibrance(rgb, 1.2, 1.1)
        if dim:
            rgb = lerp(rgb, deep, dim)
        a = a * (1 - .45 * halo(al, 22)[..., None]) if dim else screen(a, col(mix(acc, (255, 255, 255), .5)) * (halo(al, 11) * .85)[..., None])
        a = lerp(a, screen(rgb, col(acc) * (rim(al, 6) * .9)[..., None]), al)
    a = lerp(a, deep, np.clip((y - 930) / 140, 0, 1) * .94)
    im = I(a).convert("RGBA")
    d = ImageDraw.Draw(im)
    ink = (14, 10, 26)

    # logo
    g, _ = lettering("ITALIAN", font("impact", 78), (255, 255, 255), mix(acc, (255, 255, 255), .35), 8, ink, 6)
    logo, _ = lettering("BRAINROT", font("impact", 186), mix(acc, (255, 255, 255), .75), mix(acc, (190, 70, 0), .22), 13, ink, 10)
    centre(im, arch(logo, 34), 142)
    centre(im, arch(g, 12), 84)

    # set name plate
    d.rounded_rectangle([64, 1068, 936, 1186], 20, fill=c8(mix(acc, (0, 0, 0), .15)))
    d.rounded_rectangle([70, 1074, 930, 1180], 16, fill=c8(mix(body, (6, 4, 18), .62)))
    t, _ = lettering(name, fit(name, "impact", 88, 690), (255, 255, 255), acc, 5, ink, 4)
    im.alpha_composite(t, ((W - t.width) // 2, 1127 - t.height // 2))
    for sx in (116, 884):
        d.polygon(star_pts(sx, 1127, 32), fill=c8(acc), outline=ink)
    f = font("text", 34, 600)
    w = f.getlength(label) + 56
    d.rounded_rectangle([500 - w / 2, 1022, 500 + w / 2, 1072], 14, fill=c8(acc))
    d.text((500, 1047), label, font=f, fill=ink, anchor="mm")
    d.rounded_rectangle([70, 1212, 206, 1274], 12, fill=c8(acc))
    d.text((138, 1243), code, font=font("impact", 46), fill=ink, anchor="mm")
    d.text((500, 1230), "Italian Brainrot Collection", font=font("text", 32, 500), fill=(255, 255, 255), anchor="mm")
    d.text((500, 1268), "Booster pack", font=font("text", 26, 400), fill=(214, 212, 228), anchor="mm")
    d.text((930, 1243), "10 CARDS", font=font("impact", 46), fill=c8(acc), anchor="rm")

    # wrapper: crimped seals, side folds, soft creases and gloss
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    seal = ((y < 74) | (y > H - 74)).astype(np.float32)
    foil = ramp(np.sin(x * 6.28 / 13) * .5 + .5, [(0, mix(acc, (0, 0, 0), .55)), (.6, acc), (1, mix(acc, (255, 255, 255), .7))])
    a = lerp(a, foil * (.78 + .22 * np.sin(x / 170 + 1)[..., None]), seal)
    for yy in (74, H - 74):
        a = a * (1 - .55 * np.exp(-((y - yy) / 5) ** 2))[..., None]
    n = cv2.GaussianBlur(noise(seed % 5 + 90, 3, 3), (0, 0), 6)
    gy, gx = np.gradient(n)
    light = np.clip((gx * .7 + gy) * 170, -1, 1) * (1 - seal)
    calm = .35 + .65 * np.clip(np.abs(x - 500) / 420, 0, 1) ** 2      # keep the hero readable
    a = np.clip(a * (1 + .30 * light * calm)[..., None], 0, 1)
    gloss = np.exp(-((x - 62) / 16) ** 2) * .5 + np.exp(-((x - 952) / 9) ** 2) * .35 + np.exp(-((x + y * .28 - 1010) / 46) ** 2) * .10
    a = screen(a, (gloss * (1 - seal * .6))[..., None])
    edge = np.minimum(x, W - x)
    a = a * (1 - .6 * np.exp(-((edge - 12) / 16) ** 2))[..., None]
    zig = np.abs((x % 25) - 12.5) * 1.1                                # serrated top and bottom
    side = 12 - 5 * np.sin(np.pi * y / H)
    alpha = np.clip(y - zig - 2, 0, 1) * np.clip(H - 2 - zig - y, 0, 1) * np.clip(edge - side, 0, 1)
    im = I(a).convert("RGBA")
    im.putalpha(Image.fromarray((alpha * 255).astype(np.uint8)))
    im.save(os.path.join(OUT, f"{code}_pack.png"), optimize=True)
    return im


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    with Pool(3) as p:
        ims = p.map(pack, PACKS)
    sheet = Image.new("RGB", (5 * 510 + 10, 2 * 710 + 10), (24, 24, 30))
    for i, im in enumerate(ims):
        s = im.resize((500, 700), 1)
        sheet.paste(s, (10 + i % 5 * 510, 10 + i // 5 * 710), s)
    sheet.save(os.path.join(G.ROOT, "preview_packs.png"))
