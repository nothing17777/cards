#!/usr/bin/env python3
"""Download Italian Brainrot character artwork from known sources."""
import json, os, re, sys, time, hashlib
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError
from urllib.parse import urlparse

BASE = os.path.dirname(os.path.abspath(__file__))
OUT_BASE = os.path.join(BASE, '..', 'downloaded_artwork')
DB_DIR = os.path.join(BASE, '..', 'database')
REPORT_DIR = os.path.join(BASE, '..', 'reports')

os.makedirs(DB_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'

def slug(name):
    return re.sub(r'[^a-z0-9]+', '_', name.lower()).strip('_')

def download(url, path):
    req = Request(url, headers={'User-Agent': UA})
    try:
        with urlopen(req, timeout=20) as r:
            data = r.read()
        if len(data) < 500:
            return False, 'too_small'
        # Verify it's actually an image
        if not (data[:4] in [b'\x89PNG', b'\xff\xd8\xff\xe0', b'\xff\xd8\xff\xe1',
                              b'RIFF', b'GIF8'] or data[:4] == b'RIFF' or
                data[:6] in [b'GIF87a', b'GIF89a'] or
                b'RIFF' in data[:12] or
                data[:4] == b'\x89PNG' or
                data[:2] == b'\xff\xd8' or
                # webp
                (len(data) > 12 and data[8:12] == b'WEBP')):
            return False, 'not_image'
        with open(path, 'wb') as f:
            f.write(data)
        return True, len(data)
    except (URLError, HTTPError) as e:
        return False, str(e)

def main():
    src_path = os.path.join(BASE, 'character_sources.json')
    with open(src_path) as f:
        data = json.load(f)

    characters = []
    failed = []

    for item in data['sources']:
        name = item['name']
        url = item['url']
        s = slug(name)
        char_dir = os.path.join(OUT_BASE, s)
        os.makedirs(char_dir, exist_ok=True)

        ext = url.split('?')[0].split('.')[-1]
        if ext not in ('png', 'jpg', 'jpeg', 'webp', 'gif'):
            ext = 'webp'
        fname = f'{s}.{ext}'
        path = os.path.join(char_dir, fname)

        if os.path.exists(path) and os.path.getsize(path) > 500:
            print(f'  [cached] {name}')
            characters.append({'id': s, 'name': name, 'file': fname,
                               'dir': char_dir, 'source_url': url,
                               'status': 'ok'})
            continue

        print(f'  Downloading: {name} ...', end=' ', flush=True)
        ok, info = download(url, path)
        if ok:
            print(f'OK ({info} bytes)')
            characters.append({'id': s, 'name': name, 'file': fname,
                               'dir': char_dir, 'source_url': url,
                               'status': 'ok'})
        else:
            print(f'FAIL: {info}')
            # Try without query string
            clean_url = url.split('?')[0]
            if clean_url != url:
                ok2, info2 = download(clean_url, path)
                if ok2:
                    print(f'    -> Retry OK ({info2} bytes)')
                    characters.append({'id': s, 'name': name, 'file': fname,
                                      'dir': char_dir, 'source_url': clean_url,
                                      'status': 'ok'})
                    continue
            failed.append({'name': name, 'url': url, 'error': str(info)})
        time.sleep(0.1)

    # Save character database
    with open(os.path.join(DB_DIR, 'characters.json'), 'w') as f:
        json.dump(characters, f, indent=2)

    report = {
        'total_attempted': len(data['sources']),
        'successful': len(characters),
        'failed': len(failed),
        'failed_list': failed
    }
    with open(os.path.join(REPORT_DIR, 'download_report.json'), 'w') as f:
        json.dump(report, f, indent=2)

    print(f'\nDownloaded: {len(characters)}/{len(data["sources"])} characters')
    print(f'Failed: {len(failed)}')
    return characters

if __name__ == '__main__':
    main()
