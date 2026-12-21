#!/usr/bin/env python3
"""Checks every card in cards.json has a full-size, readable, unique image, and every set has a pack."""
import collections, hashlib, json, os
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
load = lambda n: json.load(open(os.path.join(ROOT, "database", n), encoding="utf8"))
cards = load("cards.json")
want = {os.path.normpath(os.path.join(ROOT, "cards", c["rarity_dir"], os.path.splitext(c["file"])[0] + ".webp")) for c in cards}


def check(p):
    if not os.path.exists(p):
        return p, "missing", None
    im = Image.open(p)
    im.load()
    if im.size != (1000, 1400) or im.mode != "RGBA":
        return p, f"wrong format {im.size} {im.mode}", None
    if max(b - a for a, b in im.convert("RGB").resize((50, 70)).getextrema()) < 60:
        return p, "looks blank", None
    return p, None, hashlib.md5(im.tobytes()).hexdigest()


with ThreadPoolExecutor(8) as ex:
    res = list(ex.map(check, sorted(want)))
bad = [(p, e) for p, e, _ in res if e]
dupes = [h for h, n in collections.Counter(h for *_, h in res if h).items() if n > 1]
have = {os.path.normpath(os.path.join(d, f)) for d, _, fs in os.walk(os.path.join(ROOT, "cards")) for f in fs}
packs = [s["code"] for s in load("sets.json") if not os.path.exists(os.path.join(ROOT, "pack_art", s["code"] + "_pack.png"))]
print(f"cards {len(res) - len(bad)}/{len(cards)} ok, {len(dupes)} duplicate images, {len(have - want)} unexpected files, packs missing: {packs or 'none'}")
for b in bad[:20]:
    print(*b)
raise SystemExit(bool(bad or dupes or packs or have - want))
