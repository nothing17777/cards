"""One pose per card. A character has 27 cards; card i uses pose i, and the rarer the card, the bigger the moment.

  python scripts/poses.py --only tralalero_tralala     draw poses with FLUX.2 klein through a local ComfyUI server
"""
import argparse, io, json, os, time, urllib.request, uuid

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

# order = the 27 cards of a character: Common, Uncommon, Rare, Double, Ultra, Ultra, Secret, Illustration, Special, Hyper,
# Common, Rare, Ultra, Mythical, Godly, Secret, Hyper, Mythical, Secret Godly, Double, Rare, Ultra, Secret, Secret,
# Secret Godly, Godly, Secret Godly
STAND = [
    "standing relaxed and waving hello with a big friendly grin",
    "leaning back with a cocky smirk, weight on one leg",
    "in a boxing guard, fists up, ready to fight",
    "throwing a powerful straight punch toward the viewer, seen from a low angle",
    "leaping through the air with a flying kick, body stretched out sideways",
    "landing a superhero landing, one knee and one fist on the ground, looking up fiercely",
    "kicking one leg up high to the side, fists held at the chest",
    "sprinting toward the viewer in three-quarter view, one knee up, determined grin",
    "in a wide martial arts stance seen from the side, one arm forward and one drawn back",
    "flexing both arms like a champion bodybuilder, chest out, roaring proudly",
    "sitting on the ground laughing, legs stretched out in front",
    "winding up a huge uppercut, crouched low and twisting",
    "charging straight at the viewer, mouth wide open in a battle cry, foreshortened",
    "floating cross-legged in calm meditation, eyes closed",
    "arms spread wide, rising upward heroically, head tilted back",
    "dodging backward in a deep matrix-style lean, almost horizontal",
    "arms crossed, standing tall and looking down with total confidence",
    "diving downward headfirst with one fist forward like a superhero",
    "powering up, legs planted wide, fists clenched at the sides, screaming with energy",
    "jumping up in victory, one fist punched high into the sky",
    "sneaking on tiptoe with a mischievous sideways grin",
    "slamming both fists down onto the ground from above",
    "breakdancing, balanced upside down on one arm, legs in the air",
    "seen from behind, looking back over the shoulder with a menacing glare",
    "both open palms cupped around a round glowing blue magic orb, knees bent, intense stare",
    "standing in a royal hero pose, one hand on the hip and the other raised to the sky",
    "mid-air spinning attack, whole body twisted, limbs flung outward, furious face",
]
WALK = [
    "standing relaxed with its head tilted and a big friendly grin",
    "strutting proudly, chest out, one leg lifted high",
    "crouched low and growling, ready to pounce",
    "leaping straight toward the viewer, front end huge, mouth open, seen from a low angle",
    "rearing up on its back legs and striking out",
    "skidding sideways to a stop, leaning hard, legs braced",
    "kicking out backward with its back legs, looking back",
    "galloping at full speed, body stretched out, seen from the side",
    "pouncing downward from above, body arched",
    "standing tall and heroic in profile, head raised, roaring at the sky",
    "sitting down on its backside laughing, belly showing",
    "ramming forward headfirst, head lowered, charging",
    "charging straight at the viewer with a furious battle face, foreshortened",
    "floating peacefully in the air, curled up, eyes closed",
    "rising upward heroically, head thrown back, legs hanging down",
    "rolling sideways to dodge, body tilted and off the ground",
    "standing tall seen from below, looking down with total confidence",
    "diving downward headfirst, legs trailing behind",
    "powering up, legs planted wide, screaming with energy",
    "jumping up high with joy, all legs off the ground",
    "sneaking low to the ground with a mischievous sideways look",
    "stomping down hard with its front legs",
    "tumbling upside down on its back, legs in the air, laughing",
    "seen from behind, looking back over its shoulder with a menacing glare",
    "bracing low on all fours, a round glowing blue magic orb floating in front of its face",
    "posing like a champion with one front leg raised, chin up",
    "mid-air spinning attack, whole body twisted, furious face",
]
FLY = [
    "gliding calmly, seen from the side, with a friendly grin",
    "banking gently to the left, relaxed and smiling",
    "nose raised, mouth open, ready to attack",
    "flying straight at the viewer, front end huge, mouth wide open, seen from below",
    "in a steep attack dive, pointing down to the lower left",
    "pulling up sharply, pointing up, belly showing",
    "rolling on its side in a tight turn, seen from above",
    "speeding low and level, seen from the side, leaning into the wind",
    "swooping from the upper right to the lower left, jaws snapping",
    "rearing up vertically, seen from the front, spread wide and roaring",
    "resting on the ground, looking sleepy and content",
    "lunging forward with a snapping bite, body twisted",
    "charging head-on with a furious battle face, foreshortened",
    "hovering peacefully with eyes closed, seen from the front",
    "climbing straight up into the sky, head thrown back",
    "dodging hard to the right, tilted almost upside down",
    "seen from far below, looming overhead with total confidence",
    "corkscrewing downward, body twisted",
    "braced in the air screaming with energy, spread as wide as possible",
    "doing a joyful loop, upside down and laughing",
    "peeking around sideways with a mischievous grin",
    "slamming down belly first from above",
    "tumbling upside down, surprised but grinning",
    "seen from behind flying away, looking back with a menacing glare",
    "facing the viewer, a round glowing blue magic orb floating in front of it",
    "in a majestic heroic three-quarter view, head held high",
    "spinning attack in mid-air, whole body twisted, furious face",
]
TWO = [                                             # two legs, no arms
    "strolling along with a big friendly grin",
    "leaning back with a cocky smirk, weight on one leg",
    "in a low battle crouch, knees bent, glaring forward",
    "leaping straight at the viewer, one foot kicking forward and looking huge, seen from a low angle",
    "stretched out in a flying side kick, whole body almost horizontal",
    "crashing down in a heroic landing, one knee on the ground, looking up fiercely",
    "swinging one leg up high in a kick, balanced on the other leg",
    "sprinting toward the viewer in three-quarter view, one knee up, determined grin",
    "in a wide surfing stance seen from the side, knees deeply bent",
    "standing like a champion, chest out, one foot up on an invisible step, roaring proudly",
    "sitting on the ground laughing, both legs stretched out in front",
    "skidding sideways to a stop, legs braced, body leaning far back",
    "charging head-on at the viewer, mouth wide open in a battle cry, foreshortened",
    "sitting cross-legged in calm meditation, eyes closed",
    "rising upward heroically, head thrown back, both legs hanging down",
    "dodging backward in a deep lean, almost horizontal",
    "standing tall seen from far below, looking down with total confidence",
    "diving downward headfirst, both legs trailing behind",
    "powering up, legs planted wide, screaming with energy",
    "jumping up in victory, both knees tucked high, joyful",
    "sneaking on tiptoe with a mischievous sideways grin",
    "stomping one foot down hard on the ground, furious",
    "tumbling upside down in the air, legs up, laughing",
    "seen from behind, looking back over its shoulder with a menacing glare",
    "bracing with legs wide, a round glowing blue magic orb floating in front of it, intense stare",
    "in a majestic heroic pose, chin raised, one knee lifted",
    "mid-air spinning attack, whole body twisted, one leg flung outward, furious face",
]
TWO_LEGS = {"frigo_camelo", "la_vaca_saturno_saturnita", "brr_brr_patapim", "dolpalero_dalfala", "los_tralaleritos",
            "lirili_larila", "boneca_ambalabu", "burguro_and_fryuro"}
FLYERS = {"bananita_dolfinita", "bombardiro_crocodilo", "bombombini_gusini", "nuclearo_dinossauro", "capitano_moby", "snake_serpentini_bananini"}
WALKERS = {"burbaloni_luliloli", "cocofanto_elefanto", "elefantini_strawberryni", "glorbo_fruttodrillo", "lasagnito_pup",
           "trippi_troppi", "tigroligre_frutonni", "tracotucotulu_delapeladustuz", "zibra_zubra_zibralini",
           "girafa_celeste", "rhino_toasterino", "blueberrinni_octopussini", "barbie_bambola_cabriolettina",
           "sphinxelino_rockelino"}
# what must survive a new pose
KEEP = {
    "cappuccino_assassino": "a ninja paper coffee cup with a black lid, black headband with a blank metal plate, angry eyes, two thin black arms, a katana, two short legs in sandals",
    "bombardiro_crocodilo": "a crocodile whose body is a friendly grey propeller plane, crocodile head at the front, two smooth clean wings with nothing hanging under them, propellers, tail fin, no legs",
    "chimpanzini_bananini": "a green-furred chimpanzee whose body is a half-peeled banana, two arms, two legs",
    "tung_tung_tung_sahur": "a wooden log creature with a carved face, two thin wooden arms, two thin wooden legs, one wooden baseball bat",
    "bananita_dolfinita": "a grey dolphin emerging from a peeled banana that is its whole lower body, no legs, no arms",
    "frigo_camelo": "a camel head and neck on a white refrigerator body, two legs in brown leather boots, no arms",
    "bobrito_bandito": "a beaver gangster in a brown hat and long brown coat with a black tie, empty hands, no weapon, no cigar",
    "la_vaca_saturno_saturnita": "a brown and white cow head on a purple ringed planet body, two bare human feet with silver ankle rings, no arms",
    "brr_brr_patapim": "a long-nosed monkey face on a mossy tree-root body with a leafy bush for hair, two big root legs with bare feet, no arms",
    "ta_ta_ta_sahur": "a brown metal coffee pot creature with big blue eyes, a spout, one handle arm with a pink hand, two pink legs with bare feet",
    "elefantini_strawberryni": "an elephant made of strawberry, red skin with seeds, green strawberry leaves on its head, four legs, one trunk",
    "orcalero_orcala": "a muscular orca bodybuilder, black and white, two arms, two legs, plain white sneakers",
    "trippi_troppi": "an orange tabby cat front with a pink shrimp body, two claws, small shrimp legs, fan tail",
    "los_tralaleritos": "five little blue baby sharks, each with two blue and white canvas shoes and no arms",
    "dolpalero_dalfala": "a grey dolphin with two flippers, two legs and plain red sneakers",
    "bombombini_gusini": "a white goose with small jet engines on its wings, a plain brown leather pilot vest with nothing attached, orange beak and webbed feet",
    "nuclearo_dinossauro": "a tyrannosaurus whose body is a dark grey jet plane, dinosaur head at the front, two smooth wings with round jet engines, clean hull, no legs",
    "ballerina_cappuccina": "a ballerina with a decorated cappuccino cup for a head, pink tutu, two slim arms, two legs in pointe shoes",
    "taco_bell_campaniro": "a smiling taco head with a sombrero on a golden bell body, two arms, two legs in brown shoes",
    "lasagnito_pup": "a dog made of layered lasagna with melted cheese, tomato sauce and basil, orange eyes, four legs",
    "coca_colino_frizzelino": "an angry plain red soda can with a white wave stripe, silver muscular arms with brown boxing gloves, two silver legs, no lettering",
    "sphinxelino_rockelino": "a stone sphinx with a striped pharaoh headdress, mossy rock lion body with four legs, two outstretched mechanical stone arms",
    "cucumber_hammerino": "a furious muscular cucumber in ragged brown shorts, one hammer, two arms, two legs in sandals",
    "cheese_rattatino": "a scruffy grey rat in a knit cap and blue tartan vest, two arms, two legs in brown boots, one long tail",
    "carrotino_rabbiti": "a white spotted rabbit with arms and legs made of twisted carrots, one bent ear, two arms, two legs",
    "teatrino_sbaglino": "a cracked white floral teapot with a worried face, round glasses, striped scarf, two thin arms holding a spoon and a teacup, two legs in brown boots",
    "cukababra": "a rugged boxer in a green, white and red patchwork robe, brown boxing gloves, mechanical knee guards, two arms, two legs",
    "homeworkini_skoolini": "a curly-haired schoolboy hero in a blue school blazer, brown patched trousers, green glowing cape, two arms, two legs",
    "pizza_pepperonini": "a boxer with a round pepperoni pizza for a head, muscular bread-dough body, checkered red shorts, red boxing gloves, two legs in brown boots",
}
GROUPS = {"los_tralaleritos": "all five sharks together, each", "ball_bros": "both characters together, each",
          "bird_bros": "both birds together, each", "burguro_and_fryuro": "both characters together, each"}


def pose(cid, i): return (FLY if cid in FLYERS else TWO if cid in TWO_LEGS else WALK if cid in WALKERS else STAND)[i]


def prompt(cid, i):
    who = GROUPS.get(cid)
    return (f"Redraw this exact same character in a completely new pose: {who + ' ' if who else ''}{pose(cid, i)}. "
            "Dynamic, expressive, cartoonish. Keep the same face, body shape, number of legs and arms, colours, clothes and "
            f"materials as the reference{': ' + KEEP[cid] if cid in KEEP else ''}. Only one head, no extra limbs. Whole body visible with space around it, nothing cropped. "
            "Plain flat light grey studio background, no floor objects, no logo, no text, no letters, no guns, bombs, cigars, bottles or smoke.")


def graph(image, text, seed, size=1024):
    n = dict
    g = {"unet": ("UNETLoader", n(unet_name="flux-2-klein-4b.safetensors", weight_dtype="default")),
         "clip": ("CLIPLoader", n(clip_name="qwen_3_4b.safetensors", type="flux2", device="default")),
         "vae": ("VAELoader", n(vae_name="flux2-vae.safetensors")),
         "img": ("LoadImage", n(image=image)),
         "ref": ("VAEEncode", n(pixels=["img", 0], vae=["vae", 0])),
         "pos0": ("CLIPTextEncode", n(clip=["clip", 0], text=text)),
         "neg0": ("ConditioningZeroOut", n(conditioning=["pos0", 0])),
         "pos": ("ReferenceLatent", n(conditioning=["pos0", 0], latent=["ref", 0])),
         "neg": ("ReferenceLatent", n(conditioning=["neg0", 0], latent=["ref", 0])),
         "guide": ("CFGGuider", n(model=["unet", 0], positive=["pos", 0], negative=["neg", 0], cfg=1.0)),
         "samp": ("KSamplerSelect", n(sampler_name="euler")),
         "sig": ("Flux2Scheduler", n(steps=4, width=size, height=size)),
         "noise": ("RandomNoise", n(noise_seed=seed)),
         "lat": ("EmptyFlux2LatentImage", n(width=size, height=size, batch_size=1)),
         "run": ("SamplerCustomAdvanced", n(noise=["noise", 0], guider=["guide", 0], sampler=["samp", 0], sigmas=["sig", 0], latent_image=["lat", 0])),
         "dec": ("VAEDecode", n(samples=["run", 0], vae=["vae", 0])),
         "save": ("PreviewImage", n(images=["dec", 0]))}
    return {k: {"class_type": a, "inputs": b} for k, (a, b) in g.items()}


def main():
    from PIL import Image
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--poses", nargs="*", type=int, default=list(range(27)))
    ap.add_argument("--server", default="http://127.0.0.1:8199")
    ap.add_argument("--out", required=True, help="folder for the raw pictures")
    ap.add_argument("--size", type=int, default=768, help="drawing size; 1024 is far slower on a 16 GB card")
    ap.add_argument("--retry", type=int, default=0, help="change to redraw with a new seed")
    o = ap.parse_args()

    def call(path, data=None, head=None):
        return urllib.request.urlopen(urllib.request.Request(o.server + path, data, head or {}), timeout=60).read()

    with open(os.path.join(ROOT, "database", "cards.json"), encoding="utf8") as f:
        import re
        ids = list(dict.fromkeys(re.sub(r"[^a-z0-9]+", "_", c["character_name"].lower()).strip("_") for c in json.load(f)))
    os.makedirs(o.out, exist_ok=True)
    for cid in o.only or ids:
        todo = [i for i in o.poses if o.retry or not os.path.exists(os.path.join(o.out, f"{cid}_{i:02d}.webp"))]
        if not todo:
            continue
        cut = Image.open(os.path.join(ROOT, "characters", cid + ".webp")).convert("RGBA")
        cut = cut.crop(cut.getchannel("A").point(lambda v: 255 * (v > 90)).getbbox())
        cut.thumbnail((900, 900), 1)
        k = 900 / max(cut.size)
        cut = cut.resize((round(cut.width * k), round(cut.height * k)), 1)
        im = Image.new("RGB", (1024, 1024), (205, 205, 208))
        im.paste(cut, ((1024 - cut.width) // 2, (1024 - cut.height) // 2), cut)
        im = im.resize((o.size, o.size), 1)
        b = io.BytesIO()
        im.save(b, "PNG")
        m = uuid.uuid4().hex
        body = (f'--{m}\r\nContent-Disposition: form-data; name="overwrite"\r\n\r\ntrue\r\n--{m}\r\nContent-Disposition: form-data; '
                f'name="image"; filename="{cid}.png"\r\nContent-Type: image/png\r\n\r\n').encode() + b.getvalue() + f"\r\n--{m}--\r\n".encode()
        call("/upload/image", body, {"Content-Type": f"multipart/form-data; boundary={m}"})
        t = time.time()
        q = {i: json.loads(call("/prompt", json.dumps({"prompt": graph(cid + ".png", prompt(cid, i), 1000 + i * 77 + o.retry, o.size)}).encode(),
                                {"Content-Type": "application/json"}))["prompt_id"] for i in todo}
        for i, pid in q.items():
            while True:
                h = json.loads(call("/history/" + pid)).get(pid)
                if h:
                    break
                time.sleep(.5)
            if h["status"]["status_str"] != "success":
                raise SystemExit(json.dumps(h["status"])[-1500:])
            r = h["outputs"]["save"]["images"][0]
            raw = call(f"/view?filename={r['filename']}&subfolder={r['subfolder']}&type={r['type']}")
            Image.open(io.BytesIO(raw)).convert("RGB").save(os.path.join(o.out, f"{cid}_{i:02d}.webp"), quality=94)
        print(f"{cid}: {len(todo)} poses, {(time.time() - t) / len(todo):.1f}s each", flush=True)


if __name__ == "__main__":
    main()
