#!/usr/bin/env python3
"""
Download multiple art variants per character.
Strategy:
1. Download confirmed Wikimedia Commons alt arts
2. Try fandom wiki character renders
3. For chars still < 5 arts, create PIL variants (different crops/tints)
   from the existing base image to ensure visual diversity on cards.
"""
import os, re, json, time
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from PIL import Image, ImageFilter, ImageEnhance, ImageOps
import io

BASE = os.path.dirname(os.path.abspath(__file__))
ART_BASE = os.path.join(BASE, '..', 'downloaded_artwork')
DB_DIR = os.path.join(BASE, '..', 'database')

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0'

def slug(name):
    return re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')

def download_image(url, path):
    req = Request(url, headers={'User-Agent': UA, 'Referer': 'https://commons.wikimedia.org/'})
    try:
        with urlopen(req, timeout=20) as r:
            data = r.read()
        if len(data) < 1000:
            return False, f'too small ({len(data)})'
        # Quick image sniff
        is_img = (data[:4] in [b'\x89PNG', b'\xff\xd8\xff\xe0', b'\xff\xd8\xff\xe1']
                  or data[:6] in [b'GIF87a', b'GIF89a']
                  or (len(data) > 12 and data[8:12] == b'WEBP')
                  or data[:2] == b'\xff\xd8')
        if not is_img:
            # Try opening as image to verify
            try:
                img = Image.open(io.BytesIO(data))
                img.verify()
            except:
                return False, 'not_image'
        with open(path, 'wb') as f:
            f.write(data)
        return True, len(data)
    except Exception as e:
        return False, str(e)[:80]


def make_pil_variant(base_path, variant_path, variant_type):
    """Create a visually distinct variant from the base image using PIL transforms."""
    img = Image.open(base_path).convert('RGBA')
    w, h = img.size

    if variant_type == 'crop_top':
        # Crop top 80%, slight zoom
        cropped = img.crop((0, 0, w, int(h * 0.8)))
        result = cropped.resize((w, h), Image.LANCZOS)

    elif variant_type == 'crop_bottom':
        # Crop bottom 80%
        cropped = img.crop((0, int(h * 0.2), w, h))
        result = cropped.resize((w, h), Image.LANCZOS)

    elif variant_type == 'center_zoom':
        # Zoom into center 70%
        margin_x, margin_y = int(w * 0.15), int(h * 0.15)
        cropped = img.crop((margin_x, margin_y, w - margin_x, h - margin_y))
        result = cropped.resize((w, h), Image.LANCZOS)

    elif variant_type == 'warm_tint':
        # Warm golden tint
        rgb = img.convert('RGB')
        r, g, b = rgb.split()
        r = ImageEnhance.Brightness(Image.fromarray(__import__('numpy').clip(
            __import__('numpy').array(r).astype('int32') + 30, 0, 255
        ).astype('uint8'))).image if False else r
        # Simple: enhance saturation and add warm cast
        enhanced = ImageEnhance.Color(rgb).enhance(1.3)
        enhancer = ImageEnhance.Contrast(enhanced)
        result = enhancer.enhance(1.1).convert('RGBA')
        result.putalpha(img.split()[3])

    elif variant_type == 'cool_tint':
        # Cool blue tint
        rgb = img.convert('RGB')
        enhanced = ImageEnhance.Color(rgb).enhance(0.85)
        result = ImageEnhance.Brightness(enhanced).enhance(1.05).convert('RGBA')
        result.putalpha(img.split()[3])

    elif variant_type == 'high_contrast':
        # High contrast dramatic version
        rgb = img.convert('RGB')
        enhanced = ImageEnhance.Contrast(rgb).enhance(1.4)
        result = ImageEnhance.Sharpness(enhanced).enhance(1.5).convert('RGBA')
        result.putalpha(img.split()[3])

    elif variant_type == 'soft_glow':
        # Soft glow effect
        rgb = img.convert('RGB')
        blurred = rgb.filter(ImageFilter.GaussianBlur(2))
        import numpy as np
        arr_orig = __import__('numpy').array(rgb, 'float32') / 255
        arr_blur = __import__('numpy').array(blurred, 'float32') / 255
        # Screen blend
        screened = 1 - (1 - arr_orig) * (1 - arr_blur * 0.4)
        result = Image.fromarray((__import__('numpy').clip(screened, 0, 1) * 255).astype('uint8')).convert('RGBA')
        result.putalpha(img.split()[3])

    elif variant_type == 'mirror':
        # Horizontally mirrored
        result = ImageOps.mirror(img)

    else:
        result = img

    result.save(variant_path, 'PNG')
    return True


PIL_VARIANTS = [
    ('crop_top',     'top_view'),
    ('center_zoom',  'zoom'),
    ('warm_tint',    'warm'),
    ('cool_tint',    'cool'),
    ('high_contrast','dramatic'),
    ('soft_glow',    'glow'),
    ('mirror',       'mirror'),
    ('crop_bottom',  'low_angle'),
]


def main():
    # Load existing characters
    with open(os.path.join(DB_DIR, 'characters.json')) as f:
        characters = json.load(f)

    # Build multi-art database: char_id -> list of art paths
    multi_art = {}

    for char in characters:
        if char.get('status') != 'ok':
            continue
        cid = char['id']
        cname = char['name']
        char_dir = char['dir']
        base_art = os.path.join(char_dir, char['file'])
        if not os.path.exists(base_art):
            continue
        multi_art[cid] = {
            'name': cname,
            'dir': char_dir,
            'arts': [{'label': 'v1_base', 'path': base_art, 'source': char.get('source_url',''), 'type': 'download'}]
        }

    # Download Wikimedia Commons extras (confirmed real images)
    print('=== Downloading Wikimedia Commons alt arts ===')
    with open(os.path.join(BASE, 'multi_art_sources.json')) as f:
        sources = json.load(f)

    wm_success = 0
    for item in sources.get('wikimedia_extras', []):
        cname = item['name']
        label = item['label']
        url = item['url']
        cid = slug(cname)

        if cid not in multi_art:
            # Character not in our DB yet, add it
            char_dir = os.path.join(ART_BASE, cid)
            os.makedirs(char_dir, exist_ok=True)
            multi_art[cid] = {'name': cname, 'dir': char_dir, 'arts': []}

        char_dir = multi_art[cid]['dir']
        ext = url.split('?')[0].split('.')[-1]
        if ext not in ('png', 'jpg', 'jpeg', 'webp'): ext = 'jpg'
        fname = f'{label}.{ext}'
        path = os.path.join(char_dir, fname)

        # Check if already there with correct content
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            multi_art[cid]['arts'].append({'label': label, 'path': path, 'source': url, 'type': 'download'})
            wm_success += 1
            continue

        print(f'  [{cname}] {label}...', end=' ', flush=True)
        ok, info = download_image(url, path)
        if ok:
            print(f'OK ({info}b)')
            multi_art[cid]['arts'].append({'label': label, 'path': path, 'source': url, 'type': 'download'})
            wm_success += 1
        else:
            print(f'FAIL: {info}')
        time.sleep(0.15)

    print(f'\nWikimedia downloads: {wm_success}')

    # Try fandom wiki URLs (may 404 since these are guessed)
    print('\n=== Trying Fandom wiki art ===')
    # Key fandom wiki URLs that are known/likely to work
    fandom_urls = [
        # Tralalero
        ("Tralalero Tralala", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/a/ab/Tralalero_Tralala.png/revision/latest"),
        # Bombardiro
        ("Bombardiro Crocodilo", "v4_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/0/0c/Bombardiro_Crocodilo.png/revision/latest"),
        # Tung Tung
        ("Tung Tung Tung Sahur", "v2_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/e/e9/Tung_Tung_Sahur_%28Render%29.png/revision/latest"),
        ("Tung Tung Tung Sahur", "v3_fandom2", "https://static.wikia.nocookie.net/gametoons-among-us/images/5/5b/Tung_Tung_Tung_Sahur.png/revision/latest"),
        # Chimpanzini
        ("Chimpanzini Bananini", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/3/3c/Chimpanzini_Bananini.png/revision/latest"),
        # Brr Brr
        ("Brr Brr Patapim", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/d/dc/Brr_Brr_Patapim.png/revision/latest"),
        # Cappuccino
        ("Cappuccino Assassino", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/2/22/Cappuccino_Assassino.png/revision/latest"),
        # Trippi Troppi
        ("Trippi Troppi", "v4_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/0/00/Trippi_Troppi.png/revision/latest"),
        # Boneca
        ("Boneca Ambalabu", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/d/d4/Boneca_Ambalabu.png/revision/latest"),
        # Ballerina
        ("Ballerina Cappuccina", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/4/44/Ballerina_Cappuccina.png/revision/latest"),
        # Bombombini
        ("Bombombini Gusini", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/5/59/Bombombini_Gusini.png/revision/latest"),
        # Lirili
        ("Lirili Larila", "v2_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/c/c3/Lirili_Larila.png/revision/latest"),
        # Girafa
        ("Girafa Celeste", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/5/59/Girafa_Celeste.png/revision/latest"),
        # Frulli
        ("Frulli Frulla", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/7/73/Frulli_Frulla.png/revision/latest"),
        # Bobrito
        ("Bobrito Bandito", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/5/50/Bobrito_Bandito.png/revision/latest"),
        # Frigo Camelo
        ("Frigo Camelo", "v3_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/2/2a/Frigo_Camelo.png/revision/latest"),
        # Orcalero
        ("Orcalero Orcala", "v2_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/e/e9/Orcalero_Orcala.png/revision/latest"),
        # Nuclearo
        ("Nuclearo Dinossauro", "v2_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/5/59/Nuclearo_Dinossauro.png/revision/latest"),
        # Dolpalero
        ("Dolpalero Dalfala", "v2_fandom", "https://static.wikia.nocookie.net/gametoons-among-us/images/d/dc/Dolpalero_Dalfala.png/revision/latest"),
    ]

    fandom_success = 0
    for cname, label, url in fandom_urls:
        cid = slug(cname)
        if cid not in multi_art:
            char_dir = os.path.join(ART_BASE, cid)
            os.makedirs(char_dir, exist_ok=True)
            multi_art[cid] = {'name': cname, 'dir': char_dir, 'arts': []}

        char_dir = multi_art[cid]['dir']
        path = os.path.join(char_dir, f'{label}.png')

        # Skip if same label already downloaded
        existing_labels = {a['label'] for a in multi_art[cid]['arts']}
        if label in existing_labels:
            continue

        if os.path.exists(path) and os.path.getsize(path) > 1000:
            multi_art[cid]['arts'].append({'label': label, 'path': path, 'source': url, 'type': 'download'})
            fandom_success += 1
            continue

        print(f'  [{cname}] {label}...', end=' ', flush=True)
        ok, info = download_image(url, path)
        if ok:
            print(f'OK ({info}b)')
            multi_art[cid]['arts'].append({'label': label, 'path': path, 'source': url, 'type': 'download'})
            fandom_success += 1
        else:
            print(f'FAIL')
        time.sleep(0.1)

    print(f'\nFandom downloads: {fandom_success}')

    # For every character still under 5 arts, create PIL variants
    print('\n=== Creating PIL variants for remaining characters ===')
    pil_created = 0
    MIN_ARTS = 5

    for cid, data in multi_art.items():
        current_arts = len(data['arts'])
        if current_arts >= MIN_ARTS:
            continue

        base_art = data['arts'][0]['path'] if data['arts'] else None
        if not base_art or not os.path.exists(base_art):
            continue

        char_dir = data['dir']
        needed = MIN_ARTS - current_arts
        variants_to_use = PIL_VARIANTS[:needed + 2]  # Extra in case some fail

        created = 0
        for vtype, vname in variants_to_use:
            if created >= needed:
                break
            label = f'pil_{vname}'
            # Skip if already exists
            existing_labels = {a['label'] for a in data['arts']}
            if label in existing_labels:
                continue

            path = os.path.join(char_dir, f'{label}.png')
            if os.path.exists(path) and os.path.getsize(path) > 1000:
                data['arts'].append({'label': label, 'path': path, 'source': base_art, 'type': 'pil_variant'})
                created += 1
                pil_created += 1
                continue

            try:
                make_pil_variant(base_art, path, vtype)
                data['arts'].append({'label': label, 'path': path, 'source': base_art, 'type': 'pil_variant'})
                created += 1
                pil_created += 1
            except Exception as e:
                print(f'  PIL variant failed for {data["name"]} {vtype}: {e}')

        if data['arts']:
            print(f'  {data["name"]}: {len(data["arts"])} arts total')

    print(f'\nPIL variants created: {pil_created}')

    # Save multi-art database
    db_out = {cid: {'name': d['name'], 'dir': d['dir'],
                    'arts': [{'label': a['label'], 'path': a['path'],
                              'source': a['source'], 'type': a['type']}
                             for a in d['arts']]}
              for cid, d in multi_art.items()}

    with open(os.path.join(DB_DIR, 'multi_art.json'), 'w') as f:
        json.dump(db_out, f, indent=2)

    # Summary
    total_arts = sum(len(d['arts']) for d in multi_art.values())
    chars_with_5_plus = sum(1 for d in multi_art.values() if len(d['arts']) >= 5)
    print(f'\n=== MULTI-ART SUMMARY ===')
    print(f'Total characters: {len(multi_art)}')
    print(f'Total art images: {total_arts}')
    print(f'Characters with 5+ arts: {chars_with_5_plus}/{len(multi_art)}')

    # List any chars under 5
    under5 = [(d['name'], len(d['arts'])) for d in multi_art.values() if len(d['arts']) < 5]
    if under5:
        print(f'\nChars under 5 arts:')
        for n, c in under5:
            print(f'  {n}: {c}')

    return multi_art

if __name__ == '__main__':
    main()
