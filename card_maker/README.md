# Card maker

Turns one character picture into 27 cards. The shark's cards (Tralalero Tralala) are the template: every slot has a fixed rarity and art style. Poses are mixed, so no two characters look the same.

    make dj_panda                   all 27 cards of one character
    make dj_panda --redo 5 12       redraw slots 5 and 12
    make --all                      everyone who is not finished

- `template/slots.json`: the 27 slots, with 27 shared poses for each body type (`arms`, `legs`, `animal`, `flyer`)
- `template/signature_moves.txt`: eight moves of its own for each character, used on the rarest cards. A new character works without them, but looks better with them
- `scripts/check_poses.py`: checks that no character repeats a pose
- `characters.json`: body type and one-line description of every character
- `characters/clean/`: source pictures with brand logos, weapons and tobacco removed
- `scripts/`: the code. `make_character.py` runs everything

## What it needs

Windows, and a graphics card with about 16 GB of memory.

1. ComfyUI, with FLUX.2 klein 4B in its models folder: `unet/flux-2-klein-4b.safetensors`, `text_encoders/qwen_3_4b.safetensors` and `vae/flux2-vae.safetensors`
2. `Documents/brainrot-card-tools/` with a Python environment in `venv` (`pip install pillow numpy scipy opencv-python-headless onnxruntime`) and an ISNet background-removal model saved as `cutout.onnx`
3. In this folder, not included here:
   - `database/cards.json`: copy it from `brainrot_collection/database/`
   - `characters/<id>.webp`: a cutout of the character with a transparent background
   - `characters/<id>_scene.webp`: the character's original picture. The shark's is always needed; without its own, a character borrows the shark's beach

If your folders are elsewhere, set `CARD_TOOLS`, `COMFY_PYTHON`, `COMFY_CODE` and `COMFY_MODELS`. Run one copy at a time.

## Roblox rules

No alcohol, drugs, tobacco, guns, bombs, gambling or blood, and no brand logos. Check every new card before uploading it.
