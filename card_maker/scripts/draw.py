"""Runs inside ComfyUI's Python. Draws a list of pictures with FLUX.2 klein, one reference picture each.
make_character.py calls this; you do not need to run it yourself."""
import json, os, sys, time
JOBS, TOOLS, COMFY, MODELS = sys.argv[1:5]
sys.argv = sys.argv[:1]
sys.path.insert(0, COMFY)
import torch, numpy as np
from PIL import Image
import comfy.sd, comfy.utils, comfy.sample, comfy.samplers, comfy.model_management as mm, node_helpers
from comfy_extras.nodes_flux import Flux2Scheduler

jobs = [j for j in json.load(open(JOBS, encoding="utf8")) if j.get("again") or not os.path.exists(j["out"])]
SIZE, CACHE, t0 = 768, os.path.join(TOOLS, "prompts.pt"), time.time()
if not jobs:
    sys.exit()
enc = torch.load(CACHE) if os.path.exists(CACHE) else {}
need = [p for p in dict.fromkeys(j["prompt"] for j in jobs) if p not in enc]


def save(obj):
    torch.save(obj, CACHE + ".tmp")
    os.replace(CACHE + ".tmp", CACHE)


with torch.inference_mode():
    if need:
        clip = comfy.sd.load_clip([MODELS + "/text_encoders/qwen_3_4b.safetensors"], clip_type=comfy.sd.CLIPType.FLUX2)
        for p in need:
            c = clip.encode_from_tokens_scheduled(clip.tokenize(p))
            enc[p] = [(a.cpu(), {k: (v.cpu() if torch.is_tensor(v) else v) for k, v in d.items()}) for a, d in c]
        save(enc)
        del clip
        mm.unload_all_models()
        mm.soft_empty_cache()
        print(f"  read {len(need)} descriptions, {time.time() - t0:.0f}s", flush=True)
    sd, md = comfy.utils.load_torch_file(MODELS + "/vae/flux2-vae.safetensors", return_metadata=True)
    vae = comfy.sd.VAE(sd=sd, metadata=md)
    model = comfy.sd.load_diffusion_model(MODELS + "/unet/flux-2-klein-4b.safetensors")
    samp, sig = comfy.samplers.sampler_object("euler"), Flux2Scheduler.execute(4, SIZE, SIZE).args[0]
    last, t = None, time.time()
    for n, j in enumerate(jobs, 1):
        if j["ref"] != last:
            cut = Image.open(j["ref"]).convert("RGBA")
            cut = cut.crop(cut.getchannel("A").point(lambda v: 255 * (v > 90)).getbbox())
            k = .88 * SIZE / max(cut.size)
            cut = cut.resize((round(cut.width * k), round(cut.height * k)), 1)
            im = Image.new("RGB", (SIZE, SIZE), (205, 205, 208))
            im.paste(cut, ((SIZE - cut.width) // 2, (SIZE - cut.height) // 2), cut)
            ref, last = vae.encode(torch.from_numpy(np.asarray(im, np.float32) / 255)[None]), j["ref"]
        pos = node_helpers.conditioning_set_values([[a, dict(d)] for a, d in enc[j["prompt"]]], {"reference_latents": [ref]}, append=True)
        g = comfy.samplers.CFGGuider(model)
        g.set_conds(pos, pos)
        g.set_cfg(1.0)
        lat = torch.zeros([1, 128, SIZE // 16, SIZE // 16])
        x = g.sample(comfy.sample.prepare_noise(lat, j["seed"]), lat, samp, sig, seed=j["seed"], disable_pbar=True)
        px = vae.decode(x.to(mm.intermediate_device()))
        im = Image.fromarray((px.reshape(-1, *px.shape[-3:])[0].clamp(0, 1).cpu().numpy() * 255).astype(np.uint8))
        os.makedirs(os.path.dirname(j["out"]), exist_ok=True)
        im.save(j["out"], quality=95)
        if n == 1 or n % 9 == 0 or n == len(jobs):
            print(f"  drew {n}/{len(jobs)}, {(time.time() - t) / n:.0f}s each", flush=True)
