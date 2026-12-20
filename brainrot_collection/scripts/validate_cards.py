#!/usr/bin/env python3
"""Validate all generated cards and create contact sheets."""
import os, json, sys
from PIL import Image

BASE = os.path.dirname(os.path.abspath(__file__))
CARDS_DIR = os.path.join(BASE, '..', 'cards')
PREVIEWS_DIR = os.path.join(BASE, '..', 'previews', 'contact_sheets')
REPORT_DIR = os.path.join(BASE, '..', 'reports')
os.makedirs(PREVIEWS_DIR, exist_ok=True)

W, H = 1000, 1400

def validate_all():
    all_pngs = []
    for root, dirs, files in os.walk(CARDS_DIR):
        for f in sorted(files):
            if f.endswith('.png'):
                all_pngs.append(os.path.join(root, f))

    good, bad = [], []
    for path in all_pngs:
        try:
            img = Image.open(path)
            if img.size == (W, H) and img.mode in ('RGBA', 'RGB'):
                good.append(path)
            else:
                bad.append({'path': path, 'reason': f'wrong size/mode: {img.size} {img.mode}'})
        except Exception as e:
            bad.append({'path': path, 'reason': str(e)})

    print(f'Valid: {len(good)}')
    print(f'Invalid: {len(bad)}')
    for b in bad[:10]:
        print(f'  BAD: {b}')

    report = {
        'total_pngs_found': len(all_pngs),
        'valid': len(good),
        'invalid': len(bad),
        'invalid_list': bad[:50]
    }
    with open(os.path.join(REPORT_DIR, 'quality_control_report.json'), 'w') as f:
        json.dump(report, f, indent=2)

    return good, bad

def make_contact_sheet(paths, out_path, cols=10, thumb_w=200, label=''):
    """Create a contact sheet from card paths."""
    if not paths:
        return
    rows = (len(paths) + cols - 1) // cols
    thumb_h = int(thumb_w * 1.4)
    sheet_w = cols * thumb_w
    sheet_h = rows * thumb_h
    sheet = Image.new('RGB', (sheet_w, sheet_h), (20, 20, 30))

    for i, path in enumerate(paths):
        try:
            img = Image.open(path).convert('RGB')
            img = img.resize((thumb_w, thumb_h), Image.LANCZOS)
            x = (i % cols) * thumb_w
            y = (i // cols) * thumb_h
            sheet.paste(img, (x, y))
        except:
            pass

    sheet.save(out_path, 'JPEG', quality=85)
    print(f'  Saved: {out_path} ({len(paths)} cards)')

def main():
    print('Validating cards...')
    good, bad = validate_all()

    print(f'\nCreating contact sheets...')

    # Overall sample (first 200 cards)
    sample = good[:200]
    make_contact_sheet(sample, os.path.join(PREVIEWS_DIR, 'overview_200.jpg'),
                       cols=10, label='Overview - First 200 Cards')

    # By rarity directory
    rarity_dirs = {}
    for path in good:
        parts = path.split(os.sep)
        # Find rarity dir name
        for i, p in enumerate(parts):
            if p == 'cards' and i+1 < len(parts):
                rdir = parts[i+1]
                rarity_dirs.setdefault(rdir, []).append(path)
                break

    for rdir, paths in sorted(rarity_dirs.items()):
        sample = paths[:100]
        out = os.path.join(PREVIEWS_DIR, f'rarity_{rdir}.jpg')
        make_contact_sheet(sample, out, cols=10, label=rdir)

    print(f'\n=== VALIDATION COMPLETE ===')
    print(f'Valid cards: {len(good)}')
    print(f'Invalid: {len(bad)}')
    print(f'Contact sheets saved to: {PREVIEWS_DIR}')

    # Print rarity breakdown
    print('\nBy rarity folder:')
    for rdir, paths in sorted(rarity_dirs.items()):
        print(f'  {rdir}: {len(paths)} cards')

if __name__ == '__main__':
    main()
