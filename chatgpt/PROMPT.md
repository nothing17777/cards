# Prompt for ChatGPT

Attach these before you send the prompt: the 10 pictures in `chatgpt/style_examples/`, `chatgpt/card_list.json`, and the artwork of the character you are doing (`brainrot_collection/downloaded_artwork/<character>/`). Do **one character per chat**. Copy everything below the line and fill in `CHARACTER`.

---

You are the art director and illustrator of a Roblox card-opening game called Packwright. You will make the **27 cards of one character**, in the same design as the attached example cards.

**CHARACTER: `<folder name, for example dj_panda>`**

## What makes this design work

1. **Every card has its own pose.** Never reuse a pose or just change the background. Poses are cartoonish: fighting, showing off, or looking cool. Every character also has its own order and its own signature moves, so card 4 of one character is not the same picture as card 4 of another.
2. **Every rarity looks like a different artist made it.** The medium changes (flat print, watercolour, manga, oil, woodblock, neon, gold engraving, stained glass, 3D render), not just the border.
3. **The rarer the card, the bigger the moment.** A Common is a simple wave on a flat colour. A Secret Godly bursts out of a rainbow of shards.

The examples are Tralalero Tralala, a finished character. Copy their art style, layout and finish only. Do not copy the shark, and **never copy the shark's pose or camera angle**. The pose comes from `card_list.json`.

## Step 1: character sheet

Study the character's artwork, then draw one clean reference: full body, neutral pose, plain light grey background. Write down what must never change: head shape, colours, clothes, number of arms and legs, what it holds.

- Remove real brand logos and lettering (shoe logos, restaurant logos, doll and car names). Use plain surfaces.
- Follow Roblox's rules on illegal and regulated content. Never show, hint at or name in the picture: alcohol, drugs, tobacco, cigars, vapes or smoke from the mouth; guns, bombs, grenades, missiles or ammunition; gambling. No blood or gore.
- Swap any such item in the source artwork for something harmless (a rifle becomes a baguette, a bottle becomes a milkshake), even if the original character is known for it.
- Energy attacks are magic: coloured light, water, stars or food. No realistic explosions.
- Characters without arms stay without arms. Characters with four legs keep four legs. Pairs always appear together.

Show me the reference and wait for my OK.

## Step 2: the 27 pictures

`card_list.json` holds every card of the character, in order. For each card use its `pose`, `art_style` and `rarity`. Follow the `pose` text exactly; do not fall back on a standard standing or punching pose. Cards 8, 9, 14, 15, 19, 25, 26 and 27 are signature moves written for this one character, so give them the most care. Vary the camera too: low, high, close, far, side and behind. If a pose does not suit the body (for example a punch for a snake), swap in an action with the same energy that does.

| Rarity | Picture | Art style |
|---|---|---|
| Common | Framed window | Flat print: 2 or 3 tints of one colour, pale circle behind the character, simple ground. Sometimes wax crayon |
| Uncommon | Framed window | Loose watercolour or coloured pencil, white paper edges showing |
| Rare | Framed window | Black-and-white manga ink with dot shading on coloured speed lines, or an oil sketch |
| Double Rare | Full card | Polished 3D render or bold comic, light rays from behind, sky blur |
| Ultra Rare | Full card | Bold comic or 3D close-up with foreshortening, fine engraved lines and light facets behind |
| Illustration Rare | Full card | A real painted place with natural light. The character is in it, with a matching shadow |
| Special Illustration Rare | Full card | Japanese woodblock print: paper texture, flat inks, white keyline, big red sun, patterned waves or hills |
| Secret Rare | Full card | Glowing neon outline drawing, dark or see-through body, fine geometric mandala, rainbow or black background |
| Hyper Rare | Full card | One-metal engraving: character cut in raised horizontal lines, sunburst and mandala. Gold, or silver-blue for set CSM |
| Mythical Rare | Full card | Stained glass character with dark leading, floating in a purple or red nebula with stars and a thin light ring |
| Godly Rare | Full card | Bright, holy oil or 3D render, pale gold and lilac, large petal-shaped halo, soft rays, sparkles |
| Secret Godly | Full card | The most detailed 3D render, rainbow rim light, explosion of coloured glass shards, dark star field, sparkles |

Quality rules for every picture:

- One light direction. The character and background must share it, so nothing looks pasted on.
- Clean silhouette, readable at 150 pixels wide. Face clearly visible, unless the pose is seen from behind.
- Correct anatomy: count the arms, legs and fingers before you accept a picture. Redraw it if anything is extra, missing or melted.
- Keep the belly and face shading smooth. No blown-out white or yellow patches.
- No text, letters, borders or watermarks inside the picture itself.
- On full-art cards keep the face and the main action between 12% and 65% of the height. The rest sits under the text.

## Step 3: put each picture in its card frame

Do **not** draw the text with the image generator; it will misspell it. Build the frame in Python with Pillow, using the exact words and numbers from `card_list.json`. Match the attached examples.

Canvas 1000 x 1400, corners rounded 44 px and transparent outside. Text margins 66 px left and right. Condensed bold sans-serif such as Bahnschrift Condensed.

**Framed cards (Common, Uncommon, Rare)**
- Outer border 34 px: grey for Common, green for Uncommon, brushed silver for Rare. Inside: a pale tint of the type colour.
- Name at the left, baseline y 112, dark, 60 px. HP number in red and the round type icon at the right.
- Picture window from (64, 140) to (936, 830) with a thin metal edge.
- Slim strip at y 842 to 874: `No. 0001    Brainrot type    Brainrot Origins`.
- Then: red "Ability" label with the ability name and effect, a thin rule, the attack with energy icons and damage at the right, the quoted flavour line, and DEF.

**Full-art cards (all other rarities)**
- Picture fills the card behind a border: silver for Double and Ultra; rainbow foil for Illustration, Secret and Mythical; gold for Special, Hyper and Godly; gold-rainbow for Secret Godly. Border 20 to 30 px. Add a fine gilt inner line on Special, Hyper, Godly and Secret Godly.
- Fade the bottom to a dark tint of the type colour from y 900 down to y 1070, about 80% strong. Lightly darken the top 165 px.
- Name in slanted letters with a dark outline: white, or gold on the gilt rarities.
- Small dark tag at y 1000 with the rarity and variant, then ability, attack, damage and DEF in white with a thin dark outline.

**Bottom line of every card:** set code in a small coloured tag, `0001/1620`, PACKWRIGHT, and the rarity mark: circle for Common, diamond for Uncommon, star for Rare, then two to four coloured stars for rarer cards.

Number of energy icons = 1 + attack divided by 80, rounded down, at most 4.

Type colours (RGB) are in `card_list.json` under `type_colors`, and set colours under `set_colors`.

## Step 4: check, then hand over

0. Look at every card once only for banned items: alcohol, drugs, tobacco, guns, bombs, gambling, blood, real brand logos. Redo any card that has one.
1. Put the 27 cards on one sheet, 9 across. Compare the silhouettes: if any two share a pose, or a pose matches the shark example, or two look like the same artist by accident, redo one.
2. Compare every word and number with `card_list.json`.
3. Save each card as lossy WebP, quality about 90, at the exact `path` in `card_list.json`. The game matches cards by file name, so do not rename anything.
4. Give me a ZIP with the same folder structure as the repo.

Work in this order: reference, then cards 1, 9, 19 and 27 as a test. Show me those four and wait for my OK before you make the other 23.

---

## The 30 characters to do

| Folder | Must keep |
|---|---|
| `chipotle_burritino` | Muscular burrito, two green guacamole eyes, big red mouth, small bowl hat with a chili flame |
| `mcdonalds_hamburguerini` | Burger with muscular crossed arms, ketchup smile, big red clown shoes, ice cream cone. Remove the yellow arches |
| `pugilino_pizzarello` | Middle-aged boxer with a moustache, red and green knitted vest, pizza-print shorts, small wings on his boots |
| `barbie_bambola_cabriolettina` | Pink convertible with a blonde doll head and four legs in pink heels. Remove all lettering |
| `snake_serpentini_bananini` | Long snake made of bananas, green eyes, green tail tip. No arms or legs |
| `sneaknoggin` | Creature built from old sneakers and laces, two shoe heads, tongue out. Plain shoes, no logos |
| `spaghettino_malfunziono` | Spaghetti body, cracked plate face, pasta moustache |
| `mozzarello_confusione` | Giant mozzarella ball with a crooked grin, checkered chef cap, thin arms and legs, fork |
| `chick_fil_a_pollonero` | Rooster in a tuxedo and a plain chef hat, holding a chicken burger |
| `bird_bros` | Two birds: a turkey in a buckled hat and orange tie on a unicycle, and a turquoise peacock |
| `puffin_muffin` | Puffin with a blueberry muffin body, holding a tray of cupcakes |
| `ball_bros` | A tennis ball and a football with faces; the football has a skateboard |
| `signore_carapace` | Turtle gentleman, round glasses, navy blazer, red tie, wristwatch |
| `burguro_and_fryuro` | Two grumpy friends: a burger and a red box of fries, both with bare legs and no arms |
| `dul_dul_dul` | Grinning monkey schoolboy, white shirt, red tie, dark red trousers, backpack |
| `dj_panda` | Panda with purple headphones and a turntable on its chest |
| `capitano_moby` | Blue whale carrying a pirate ship with black sails |
| `lirili_larila` | Elephant head on a cactus body, two legs in brown sandals, no arms |
| `boneca_ambalabu` | Frog head on a car tyre with two human legs, no arms |
| `burbaloni_luliloli` | Capybara inside a coconut shell, four legs |
| `orangutini_ananasini` | Orangutan with a pineapple body and a leafy crown |
| `girafa_celeste` | Giraffe with a watermelon body, four legs in brown boots |
| `glorbo_fruttodrillo` | Crocodile with a round watermelon body, four legs |
| `cocofanto_elefanto` | Baby elephant in a coconut shell, blue eyes, four legs |
| `frulli_frulla` | Black and white bird, orange beak, big yellow sunglasses, a cup of coffee nearby |
| `zibra_zubra_zibralini` | Zebra with a watermelon body, four legs |
| `tigroligre_frutonni` | Tiger with a grapefruit body, four legs |
| `blueberrinni_octopussini` | Blueberry octopus, leaf on its head, big shiny eyes |
| `rhino_toasterino` | Rhino with a chrome toaster body and toast popping out, two short arms, two legs |
| `tracotucotulu_delapeladustuz` | Camel whose body is a pale blue old car, four camel legs. Plain car, no badges |
