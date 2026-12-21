# Brainrot cards

Card and pack art for a Roblox card-opening game: 1,620 cards, 9 sets, 13 rarities. **The current card and pack art needs improving.**

- `brainrot_collection/cards/<rarity>/`: finished cards (WebP copies; the generator writes full-size PNGs, which git ignores)
- `brainrot_collection/pack_art/<SET>_pack.png`: the 9 pack fronts (no generator script is included)
- `brainrot_collection/downloaded_artwork/<character>/`: character art the cards are built from
- `brainrot_collection/database/`: cards, sets, characters, rarities
- `brainrot_collection/scripts/`: `download_artwork.py`, `download_multi_art.py`, `generate_cards.py` (frames and layout), `validate_cards.py`
- `brainrot_cards/`: earlier generator that draws creatures in code
- `db_brainrot.py`: the game's database importer, for reference (it needs the game project to run)

## Improving the art

Needs Python 3 with Pillow (`pip install pillow`). Edit `generate_cards.py` and run it, or replace the images by hand.
**Keep the file names the same** so the game can match each image to its card. Save new cards as `.webp` to commit them.

Character art came from brainrotcharacters.net and its rights are unverified. Original replacements are best.

## Continuing the card art

`chatgpt/QUICK_PROMPT.md` is a short version that uses the 27 shark cards in `chatgpt/template/` as the pattern for any character.

`chatgpt/PROMPT.md` is a ready-to-paste prompt for the 30 characters that still need new poses. It goes with `chatgpt/card_list.json` (text, pose and art style of each card) and `chatgpt/style_examples/` (10 finished cards to match).
