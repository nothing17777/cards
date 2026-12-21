# Quick prompt: any character, using the shark as the template

The shark's 27 cards in `chatgpt/template/` are the master set. Slot 1 is always the same kind of card, slot 2 the next, and so on. You change **who** is on the card and **what they are doing**. The shark cards show the art style only, never the pose.

## Once per character

Attach the character's picture and `template/sheet.jpg`, then paste:

> We are making 27 trading cards of the character in picture 1, copying the design of the shark cards in picture 2.
>
> CHARACTER: **[one line of `look` from characters.json]**
> BODY: **[arms / legs / animal / flyer]**
>
> First draw one clean reference of the character: full body, plain light grey background, no brand logos and no lettering.
> Rules for every card: same character every time, right number of arms and legs, no extra limbs.
> Roblox rules: no alcohol, drugs, tobacco, smoke from the mouth, guns, bombs, gambling or blood.

## Poses for a character that is not in card_list.json

> Write 27 different cartoonish poses for this character, one per slot. Slots 8, 9, 14, 15, 19, 25, 26 and 27 must be signature moves that only this character could do, using its own body, clothes and object. Mix fighting, funny, calm and cool poses, and vary the camera. No two may have the same silhouette. Follow the Roblox rules above. Show me the list first.

## Once per card

Attach that slot's shark card (`template/slot_01.webp` to `slot_27.webp`), then paste:

> Make slot **[N]**. Copy this shark card's art style, lighting and background. Replace the shark with our character. Do not copy the shark's pose or camera angle.
> Pose, follow it exactly: **[the `pose` of this card in card_list.json]**
> Give me only the artwork, tall 5:7 (or 5:4 wide for the framed slots 1, 2, 3, 11, 12 and 21). No text, no border, no logo.

## Then add the frame

> Put the finished artworks into the card frame with Python, following "Step 3" in PROMPT.md. Take all words and numbers from card_list.json. Save each card at its `path`.

## The 27 slots

| Slot | Rarity | Art style |
|---|---|---|
| 1 | Common | flat |
| 2 | Uncommon | watercolour |
| 3 | Rare | manga |
| 4 | Double Rare | render |
| 5 | Ultra Rare | comic |
| 6 | Ultra Rare | render |
| 7 | Secret Rare | neon |
| 8 | Illustration Rare | oil |
| 9 | Special Illustration Rare | woodblock |
| 10 | Hyper Rare | engraving |
| 11 | Common | crayon |
| 12 | Rare | oil |
| 13 | Ultra Rare | comic |
| 14 | Mythical Rare | glass |
| 15 | Godly Rare | oil |
| 16 | Secret Rare | neon |
| 17 | Hyper Rare | engraving |
| 18 | Mythical Rare | glass |
| 19 | Secret Godly | render |
| 20 | Double Rare | comic |
| 21 | Rare | manga |
| 22 | Ultra Rare | comic |
| 23 | Secret Rare | neon |
| 24 | Secret Rare | neon |
| 25 | Secret Godly | render |
| 26 | Godly Rare | render |
| 27 | Secret Godly | render |

Every character's line is in `template/characters.json`.
