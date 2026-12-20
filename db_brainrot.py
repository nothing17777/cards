#!/usr/bin/env python3
"""Import brainrot_collection into PackwrightDatabase as game "brainrot".

Cards -> cards/brainrot/<SET>.json, sets -> sets/brainrot_sets.json, game entry,
packs -> products/booster_packs/brainrot.json (+ by_game, all_products),
pack art copied to artwork/products/brainrot/. Safe to re-run.
"""
import json, pathlib, shutil, collections
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
DB = ROOT / "PackwrightDatabase"
BR = ROOT / "brainrot_collection"
NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
RIGHTS = "own: generated card frames; character art downloaded from brainrotcharacters.net, rights unverified"

def rj(p): return json.loads(pathlib.Path(p).read_text())
def wj(p, d):
    p = DB / p; p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2))

cards = rj(BR / "database/cards.json")
sets = rj(BR / "database/sets.json")
rarity_order = {r["name"]: i for i, r in enumerate(rj(BR / "database/rarities.json"))}
sources = {c["id"]: c["source_url"] for c in rj(BR / "database/characters.json")}

# cards
out = collections.defaultdict(list)
for c in cards:
    path = BR / "cards" / c["rarity_dir"] / c["file"]
    if not path.exists():
        raise SystemExit(f"missing image {path}")
    num = f'{c["card_number"]:04d}'
    out[c["set_code"]].append({
        "id": f'brainrot_{c["set_code"]}_{num}',
        "game": "brainrot",
        "set_id": f'brainrot_{c["set_code"]}',
        "set_name": c["set"],
        "number": num,
        "name": c["character_name"],
        "variant": c["variant"],
        "art_label": c["art_label"],
        "rarity": c["rarity"],
        "card_type": c["type"],
        "hp": c["hp"], "atk": c["atk"], "dfn": c["dfn"],
        "image_path": str(path.relative_to(ROOT)),
        "image_url": str(path),  # local file; the viewer shows it directly
        "art_rights": RIGHTS,
        "source": "brainrot_collection",
        "imported": NOW,
    })
d = DB / "cards/brainrot"
if d.exists(): shutil.rmtree(d)
for code, rows in out.items():
    rows.sort(key=lambda r: r["number"])
    wj(f"cards/brainrot/{code}.json", rows)

# sets
wj("sets/brainrot_sets.json", [{
    "id": f'brainrot_{s["code"]}', "game": "brainrot", "set_id": s["code"],
    "name": s["name"], "code": s["code"], "description": s["description"],
    "card_count": len(out[s["code"]]), "source": "brainrot_collection", "imported": NOW,
} for s in sets])

# game
g = DB / "games/games.json"
games = [x for x in rj(g) if x["game_key"] != "brainrot"]
games.append({"name": "Brainrot Cards", "publisher": "Original (Packwright)", "founded": "2025",
              "origin": "Internet", "source": "brainrot_collection", "importer": "db_brainrot",
              "game_key": "brainrot", "imported": NOW})
g.write_text(json.dumps(games, ensure_ascii=False, indent=2))

# packs
art = DB / "artwork/products/brainrot"; art.mkdir(parents=True, exist_ok=True)
packs = []
for s in sets:
    src = BR / "pack_art" / f'{s["code"]}_pack.png'
    shutil.copy2(src, art / src.name)
    packs.append({
        "id": f'brainrot_pack_{s["code"]}', "game": "brainrot", "set_id": f'brainrot_{s["code"]}',
        "set_name": s["name"], "name": f'{s["name"]} Booster Pack', "product_type": "booster_pack",
        "release_date": "", "msrp": "",
        "images": [{"url": "", "local_path": f"artwork/products/brainrot/{src.name}", "view": "front",
                    "source": "brainrot_collection", "art_rights": "own"}],
        "source": "brainrot_collection", "imported": NOW,
    })
wj("products/booster_packs/brainrot.json", packs)
wj("products/by_game/brainrot.json", packs)
ap = DB / "products/all_products.json"
allp = [p for p in rj(ap) if p["game"] != "brainrot"] + packs
ap.write_text(json.dumps(allp, ensure_ascii=False, indent=2))

wj("import_logs/brainrot.json", {"game": "brainrot", "sets": len(sets),
   "cards": sum(map(len, out.values())), "packs": len(packs), "errors": [], "imported": NOW})
print({k: len(v) for k, v in out.items()}, "cards:", sum(map(len, out.values())), "packs:", len(packs))
