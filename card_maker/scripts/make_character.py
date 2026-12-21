"""Turns one character picture into 27 finished cards, using the shark's cards as the template.

  make dj_panda                      all 27 cards for a character listed in characters.json
  make dj_panda frulli_frulla        several, one after the other
  make --all                         everyone who is not finished yet
  make dj_panda --redo 5 12          redraw only slots 5 and 12 with a different result
  make --new "Pasta Falcone" --picture falcone.png --body flyer --look "a falcon made of penne pasta"

Stop it any time; run it again and it carries on. Shared poses live in template/slots.json, each character's own in template/signature_moves.txt."""
import argparse, glob, json, os, random, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
HOME = os.path.expanduser("~").replace("\\", "/")
TOOLS = os.environ.get("CARD_TOOLS", HOME + "/Documents/brainrot-card-tools")
COMFY_PY = os.environ.get("COMFY_PYTHON", HOME + "/Documents/ComfyUI/.venv/Scripts/python.exe")
COMFY = os.environ.get("COMFY_CODE", HOME + "/AppData/Local/Programs/ComfyUI/resources/ComfyUI")
MODELS = os.environ.get("COMFY_MODELS", HOME + "/Documents/ComfyUI/models")
BODIES = ("arms", "legs", "animal", "flyer")
RULES = "no logo, no text, no letters, no guns, bombs, cigars, bottles or smoke."
sys.path.insert(0, HERE)


def path(*p): return os.path.join(ROOT, *p)
def read(*p): return json.load(open(path(*p), encoding="utf8"))


def write(data, *p):
    with open(path(*p) + ".tmp", "w", encoding="utf8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    os.replace(path(*p) + ".tmp", path(*p))


def raw(cid, slot): return path("characters", "raw", f"{cid}_{slot - 1:02d}.webp")
def cut(cid, slot): return path("characters", "poses", f"{cid}_{slot - 1:02d}.webp")


SIGNATURE = (8, 9, 14, 15, 19, 25, 26, 27)          # slots that show a character's own moves


def signature_moves():
    with open(path("template", "signature_moves.txt"), encoding="utf8") as f:
        rows = [x.split(":", 1) for x in f if x.strip() and x[0] != "#"]
    return {k.strip(): [m.strip() for m in v.split("|")] for k, v in rows}


def plan_poses(cid, who, slots):
    """The 27 poses of one character. The shark keeps the template's order. Everyone else gets their signature moves
    on the rarest cards, and the shared poses in an order no other character of that body type has."""
    body = who[cid]["body"]
    shared = [s["pose"][body] for s in slots]
    if cid == "tralalero_tralala":
        return shared
    k = [c for c in who if who[c]["body"] == body and c != "tralalero_tralala"].index(cid)
    mix = random.Random(f"{body}{k // 27}").sample(shared, 27)
    out = [mix[(n + k) % 27] for n in range(27)]
    own = signature_moves().get(cid)
    if own:
        if len(own) != 8:
            raise SystemExit(f"{cid} needs exactly 8 signature moves in template/signature_moves.txt")
        for n, move in zip(SIGNATURE, own):
            out[n - 1] = move
    return out


def keep_drawn(cid, body, plan, slots):
    """If the pose order changed, move pictures that are already drawn to their new slots, so nothing is drawn twice."""
    note = path("characters", "raw", cid + ".json")
    have = {n for n in range(1, 28) if os.path.exists(raw(cid, n))}
    old = json.load(open(note, encoding="utf8")) if os.path.exists(note) else [s["pose"][body] for s in slots]
    if have and old != plan:
        spare = path("characters", "raw", "unused")
        os.makedirs(spare, exist_ok=True)
        for n in have:
            os.replace(raw(cid, n), os.path.join(spare, f"{cid}_was{n:02d}.webp"))
            if os.path.exists(cut(cid, n)):
                os.remove(cut(cid, n))
        for n in range(1, 28):
            if plan[n - 1] in old and old.index(plan[n - 1]) + 1 in have:
                os.replace(os.path.join(spare, f"{cid}_was{old.index(plan[n - 1]) + 1:02d}.webp"), raw(cid, n))
    os.makedirs(os.path.dirname(note), exist_ok=True)
    json.dump(plan, open(note, "w", encoding="utf8"), ensure_ascii=False, indent=1)


def source(cid, who):
    """The picture every pose is drawn from: the cleaned one if this character needed cleaning."""
    c = path("characters", "clean", cid + ".webp")
    return c if who.get("clean") else path("characters", cid + ".webp")


def draw(jobs):
    f = path("characters", "jobs.json")
    json.dump(jobs, open(f, "w", encoding="utf8"))
    env = dict(os.environ, TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL="1", PYTHONWARNINGS="ignore")
    r = subprocess.run([COMFY_PY, os.path.join(HERE, "draw.py"), f, TOOLS, COMFY, MODELS], env=env, stderr=subprocess.PIPE, text=True)
    os.remove(f)
    if r.returncode:
        raise SystemExit("Drawing failed:\n" + r.stderr[-1500:])


def cutouts(files):
    """Remove the grey background from freshly drawn poses."""
    import numpy as np, onnxruntime as ort
    from PIL import Image
    from artkit import clean_alpha
    so = ort.SessionOptions()
    so.intra_op_num_threads = 4
    net = ort.InferenceSession(TOOLS + "/cutout.onnx", so)
    for src, dst in files:
        im = Image.open(src).convert("RGB")
        a = np.asarray(im.resize((1024, 1024), 2), np.float32)
        o = net.run(None, {net.get_inputs()[0].name: ((a - 128) / 256).transpose(2, 0, 1)[None]})[0].squeeze()
        im.putalpha(Image.fromarray((np.clip(o, 0, 1) * 255).astype("uint8")).resize(im.size, 1))
        im = clean_alpha(im)
        box = im.getchannel("A").point(lambda v: 255 * (v > 90)).getbbox()
        if not box:
            raise SystemExit(f"No character found in {src}; redo that slot")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        im.crop(box).save(dst, quality=92)


# Flying characters otherwise come out at the angle of their source picture on every card.
VIEWS = ("exact side profile, facing right", "straight from the front, face to face, perfectly symmetrical", "from far below, looking up at the belly",
         "from directly above, looking down at the back", "from behind, looking back over the shoulder", "tilted steeply upward, nose to the sky, facing right",
         "tilted steeply downward, nose to the ground", "rolled over sideways, one wing up and one wing down", "extreme close-up perspective, huge head, tiny tail")


def prompt(who, pose, slot):
    view = ""
    if who["body"] == "flyer" and "seen from" not in pose:
        view = f"New camera angle, clearly different from the reference: {VIEWS[slot * 4 % len(VIEWS)]}. "
    group = who.get("group", "")
    return (f"Redraw this exact same character in a completely new pose: {group + ' ' if group else ''}{pose}. {view}"
            f"Dynamic, expressive, cartoonish. Keep the same face, body shape, number of legs and arms, colours, clothes and materials as the "
            f"reference: {who['look']}. Only one head{' each' if group else ''}, no extra limbs. Whole body visible with space around it, nothing cropped. "
            f"Plain flat light grey studio background, no floor objects, {RULES}")


def sheet(cid):
    from PIL import Image
    import generate_cards as g
    s = Image.new("RGB", (9 * 286, 3 * 398), (24, 24, 30))
    for i, j in enumerate(x for x in g.load_jobs() if g.slug(x[0]["character_name"]) == cid):
        c = Image.open(path("cards", j[0]["rarity_dir"], os.path.splitext(j[0]["file"])[0] + ".webp")).convert("RGBA").resize((280, 392), 1)
        s.paste(c, (i % 9 * 286, i // 9 * 398), c)
    os.makedirs(path("sheets"), exist_ok=True)
    s.save(path("sheets", cid + ".jpg"), quality=90)


def add_new(name, picture, body, look, clean):
    """Register a character that is not in the game's database yet: copies the shark's 27 rows with new stats."""
    import generate_cards as g
    from PIL import Image
    cid, who = g.slug(name), read("characters.json")
    if cid in who:
        raise SystemExit(f"{cid} is already listed; run: make {cid}")
    im = Image.open(picture)
    if im.mode != "RGBA" or im.getchannel("A").getextrema()[0] == 255:
        tmp = path("characters", cid + "_source.png")
        im.convert("RGB").save(tmp)
        cutouts([(tmp, path("characters", cid + ".webp"))])
        os.remove(tmp)
    else:
        im.save(path("characters", cid + ".webp"), quality=92)
    who[cid] = dict(name=name, body=body, look=look, **(dict(clean=clean) if clean else {}))
    write(who, "characters.json")
    if not any(g.slug(j[0]["character_name"]) == cid for j in g.load_jobs()):
        f = path("database", "new_cards.json")
        rows = json.load(open(f, encoding="utf8")) if os.path.exists(f) else []
        n0 = 1620 + len(rows)
        for i, s in enumerate(read("template", "slots.json")):
            t, rng = g.ORDER.index(s["rarity"]), random.Random(g.seed_of(f"{name}_{s['variant']}_{s['rarity']}_{i}"))
            typ, hp = rng.choice(g.TYPES)[0], rng.randrange(40, 400, 10) + t * 10
            atk, dfn = rng.randrange(20, 250, 10) + t * 5, rng.randrange(10, 150, 10) + t * 3
            file = f"{n0 + i + 1:04d}_{re.sub(r'[^A-Za-z0-9]+', '_', name)}_{s['variant'].replace(' ', '_')}_{s['art_label']}.png"
            rows.append(dict(card_number=n0 + i + 1, character_name=name, variant=s["variant"], rarity=s["rarity"], type=typ, hp=hp, atk=atk,
                             dfn=dfn, set=s["set"], set_code=s["set_code"], file=file, rarity_dir=s["rarity_dir"], art_label=s["art_label"]))
        write(rows, "database", "new_cards.json")
    return cid


def main():
    ap = argparse.ArgumentParser(prog="make", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--redo", nargs="+", type=int, metavar="SLOT")
    ap.add_argument("--new", metavar="NAME")
    ap.add_argument("--picture")
    ap.add_argument("--body", choices=BODIES, default="arms")
    ap.add_argument("--look", help="one line: what must never change")
    ap.add_argument("--clean", help="what to remove from the picture, for example logos")
    o = ap.parse_args()
    if o.new:
        if not (o.picture and o.look):
            ap.error("--new needs --picture and --look")
        o.ids.append(add_new(o.new, o.picture, o.body, o.look, o.clean))
    who, slots = read("characters.json"), read("template", "slots.json")
    import generate_cards as g
    has_cards = {g.slug(j[0]["character_name"]) for j in g.load_jobs()}
    ids = o.ids or ([c for c in who if c in has_cards and not all(os.path.exists(cut(c, n)) for n in range(1, 28))] if o.all else [])
    bad = [c for c in ids if c not in who or c not in has_cards]
    if bad or not ids:
        raise SystemExit(f"Unknown or without cards: {bad}" if bad else "Nothing to do. Name a character, or use --all.")
    if o.redo and (len(ids) != 1 or not all(1 <= n <= 27 for n in o.redo)):
        ap.error("--redo needs exactly one character and slots from 1 to 27")

    dirty = [c for c in ids if who[c].get("clean") and not os.path.exists(source(c, who[c]))]
    if dirty:
        print("Cleaning", ", ".join(dirty), flush=True)
        draw([dict(ref=path("characters", c + ".webp"), out=source(c, who[c]), seed=9, prompt=(
            f"Keep this character exactly the same: same pose, colours, materials and proportions. {who[c]['clean']} Remove every logo, brand name, "
            "letter and symbol and leave clean plain surfaces. Plain flat light grey background, whole body visible.")) for c in dirty])
    for k in range(0, len(ids), 4):                 # four at a time: loads the model less often, still shows results early
        group, t = ids[k:k + 4], time.time()
        print(f"{k + 1}-{k + len(group)} of {len(ids)}: {', '.join(group)}", flush=True)
        plan = {c: plan_poses(c, who, slots) for c in group}
        for c in group:
            keep_drawn(c, who[c]["body"], plan[c], slots)
        draw([dict(ref=source(c, who[c]), out=raw(c, s["slot"]), prompt=prompt(who[c], plan[c][s["slot"] - 1], s["slot"]), again=bool(o.redo),
                   seed=random.randrange(10 ** 9) if o.redo else 1000 + (s["slot"] - 1) * 77)
              for c in group for s in slots if not o.redo or s["slot"] in o.redo])
        cutouts([(raw(c, n), cut(c, n)) for c in group for n in range(1, 28)
                 if not os.path.exists(cut(c, n)) or os.path.getmtime(cut(c, n)) < os.path.getmtime(raw(c, n))])
        subprocess.run([sys.executable, os.path.join(HERE, "generate_cards.py"), "--workers", "4", "--only", *group], check=True, stdout=subprocess.DEVNULL)
        for c in group:
            sheet(c)
            print(f"  done: sheets/{c}.jpg", flush=True)
        print(f"  {(time.time() - t) / 60:.0f} minutes", flush=True)


if __name__ == "__main__":
    main()
