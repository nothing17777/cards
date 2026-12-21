"""What each card's picture shows. One look for the whole set; rarity decides how big the moment is.
Order = the 27 cards of a character (see README)."""
LOOK = ("Redraw in this style. Open-world monster adventure video game look: matte toon-shaded 3D creature without outlines, "
        "gentle two-step shadows, simple smooth shapes, soft pastel watercolour landscape. ")
WINDOW, FULL = (880, 688), (768, 1072)
WINDOW_CARDS = {0, 1, 2, 10, 11, 20}
WHO = {"tralalero_tralala": "The creature from the reference: a shark with a pointed snout, dark blue back, cream belly, two short side fins, "
                            "no hands, no arms, exactly two legs, two blue sneakers with plain sides and no logo. "}
SCENES = {"tralalero_tralala": [
    "It strolls happily along a quiet beach path, seen from the side, small smile. Airy morning light.",
    "It sits on the sand looking at a tiny crab on the tip of its sneaker, curious face. Airy daylight.",
    "It sprints across shallow water, body leaning far forward, determined face, splashes behind each step. Bright daylight.",
    "It leaps toward the viewer with jaws open and one sneaker kicking forward, strong foreshortening, ring of splashing water. Sea cliffs behind.",
    "Seen from a very low angle, it stomps one huge sneaker down onto wet rock, roaring, water bursting up on both sides. Dramatic sky.",
    "It cannonballs off a waterfall toward the viewer, both sneakers pushed forward side by side, body leaning back, wild open-mouthed grin, spray and mist.",
    "It does a high kick while standing on its left leg, right leg raised straight up in front, exactly two legs and two shoes in total, body leaning back, a ribbon of glowing turquoise water following the kick. Dusk sky with first stars.",
    "It naps on its back in a small wooden rowing boat on a calm lagoon, sneakers resting on the edge, seabirds on the bow. Warm late afternoon, rich storytelling scene.",
    "It surfs a gigantic curling wave at golden sunset, crouched low with knees deeply bent and side fins out for balance, joyful open mouth, single back fin, tiny sailing boats and an Italian harbour town far below. Epic composition.",
    "It stands proudly on a sea rock in a heroic three-quarter view, one sneaker up on a higher stone, chest out, confident smile, both eyes level, golden sunrise directly behind it, golden light on everything, golden sea.",
    "Close view: only its head and one side fin lean out from behind a big rock on the left, mischievous sideways grin. Soft overcast light.",
    "It skids sideways to a stop on wet sand, legs braced wide, body leaning back, spray of sand and water. Bright daylight.",
    "It swings a high side kick at an exploding wall of water, body almost horizontal, seen from the side. Strong sunlight and spray.",
    "It sits cross-legged and meditates under the sea, eyes closed, peaceful smile, both sneakers visible in front, glowing jellyfish around it, deep blue water, moonbeams from above.",
    "It rises upward out of the ocean with its head thrown back, fins spread like wings, two walls of water parting beside it, holy light beams from the clouds.",
    "It rides a blazing comet like a surfboard across a night sky, body leaning steeply forward, knees bent, mouth open in a thrilled shout, long trail of blue light and stars behind.",
    "Seen from far below, it towers over the viewer looking down with total confidence, silver moon behind its head, silver clouds, silver-blue palette.",
    "It swims steeply upward, body in a strong diagonal from lower left to upper right, both legs trailing behind it, a glowing sunken temple below, bioluminescent plants, violet and teal light.",
    "It roars with its whole body tensed, legs planted wide, enormous whirlpool and lightning erupting around it, violet storm sky, overwhelming power.",
    "It jumps for joy high above the beach, both legs tucked up, eyes shut with laughter, fins thrown up, water drops everywhere.",
    "It tiptoes on both feet past a sleeping seagull on a sandy beach, back hunched, one knee raised, nervous wide grin. Soft morning light, painted background filling the whole picture edge to edge.",
    "It rams forward headfirst through a stone arch, rocks breaking apart, seen from the front three-quarter side, furious eyes.",
    "It sits inside a giant glowing floating bubble, leaning back and laughing, both sneakers pressed against the bubble wall. Iridescent light.",
    "Seen from behind on a cliff edge, it looks back over its shoulder with a menacing glare, dark sea and red moon ahead.",
    "Seen from the side, it leans forward with legs braced wide and fires a thick blinding blue-white energy beam out of its wide open mouth toward the left edge, sea splitting beneath the beam, dark dramatic sky.",
    "It descends from the clouds like a guardian, large in the frame, its only two side fins raised, both legs hanging down together with both blue sneakers clearly visible, calm noble face looking down, huge golden sun halo behind it, rays of light, gold and cream palette.",
    "It charges out of the centre of a colossal golden and blue vortex straight at the viewer, enormous open jaws in the foreground, body shrinking into the distance behind, one sneaker thrust forward, stars and water exploding outward, cosmic scale."]}


def job(cid, i, retry=0, ref=None):
    w, h = WINDOW if i in WINDOW_CARDS else FULL
    place = ("The whole creature is visible with a little space around it." if i in WINDOW_CARDS else
             "The whole creature sits in the upper two thirds of the tall picture, large, with open space above its head; the bottom third is simple water, ground or mist.")
    return dict(cid=cid, ref=ref, name=f"{cid}_{i:02d}", w=w, h=h, seed=300 + i * 77 + retry,
                prompt=f"{LOOK}{WHO[cid]}{SCENES[cid][i]} {place} No text, no border, no logo.")
