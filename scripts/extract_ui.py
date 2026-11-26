#!/usr/bin/env python3
"""Extract original UI pixels with an explicit crop and optional alpha mask.

No generation, resizing, RGB correction, trimming, or overwriting.
Inspired by rembg-ops' original-pixel masking approach; independent implementation.
"""
import argparse
from collections import deque
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def border_mask(rgb, background, tolerance):
    near = np.max(np.abs(rgb.astype(np.int16) - np.array(background)), axis=2) <= tolerance
    h, w = near.shape
    seen = np.zeros((h, w), dtype=bool)
    queue = deque()

    def add(x, y):
        if 0 <= x < w and 0 <= y < h and near[y, x] and not seen[y, x]:
            seen[y, x] = True
            queue.append((x, y))

    for x in range(w):
        add(x, 0)
        add(x, h - 1)
    for y in range(h):
        add(0, y)
        add(w - 1, y)
    while queue:
        x, y = queue.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            add(x + dx, y + dy)
    return np.where(seen, 0, 255).astype(np.uint8)


def extract(args):
    source = Path(args.source).resolve()
    out = Path(args.out).resolve()
    if out.exists():
        raise ValueError('output directory already exists; choose a new directory')
    with Image.open(source) as raw:
        if getattr(raw, 'n_frames', 1) != 1:
            raise ValueError('select a single still frame first')
        if raw.getexif().get(274, 1) != 1:
            raise ValueError('EXIF orientation: normalize a separate copy before selecting coordinates')
        if raw.mode not in ('RGB', 'RGBA', 'P', 'L', 'LA'):
            raise ValueError('use an explicitly prepared 8-bit RGB/RGBA source copy')
        icc = raw.info.get('icc_profile')
        image = raw.convert('RGBA')
    x, y, w, h = args.box
    if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > image.width or y + h > image.height:
        raise ValueError('box must be positive and inside source bounds')
    crop = image.crop((x, y, x + w, y + h))
    pixels = np.array(crop)
    mask = np.full((h, w), 255, dtype=np.uint8)
    notes = []
    mask_path = None
    if args.method == 'colorkey':
        if args.background is None or any(v < 0 or v > 255 for v in args.background):
            raise ValueError('colorkey requires an explicit RGB background in 0..255')
        if not 0 <= args.tolerance <= 255:
            raise ValueError('tolerance must be 0..255')
        mask = border_mask(pixels[:, :, :3], args.background, args.tolerance)
        notes.append('Hard mask: inspect antialiased edges, holes, shadows and glow manually.')
    elif args.method == 'mask':
        if not args.mask:
            raise ValueError('mask method requires --mask')
        mask_path = Path(args.mask).resolve()
        with Image.open(mask_path) as supplied:
            if supplied.size != (w, h):
                raise ValueError(f'mask size must be exactly {w}x{h}; no automatic resizing')
            if supplied.mode not in ('1', 'L'):
                raise ValueError('mask must be grayscale L or 1; white keeps, black removes')
            mask = np.array(supplied.convert('L'))
    else:
        notes.append('Crop only: no background removal claimed.')
    result = pixels.copy()
    result[:, :, 3] = ((pixels[:, :, 3].astype(np.uint16) * mask + 127) // 255).astype(np.uint8)
    if not np.any(result[:, :, 3]):
        raise ValueError('empty foreground; revise mask instead of generating replacement art')
    asset = Image.fromarray(result)
    # Color profile retained; RGB arrays remain byte-identical even in transparent pixels.
    png_options = {'icc_profile': icc} if icc else {}
    out.mkdir(parents=True, exist_ok=False)
    crop.save(out / 'source-crop.png', **png_options)
    asset.save(out / 'asset.png', **png_options)
    Image.fromarray(mask).save(out / 'mask.png')
    layer = Image.new('RGBA', image.size)
    layer.paste(asset, (x, y))  # no mask parameter: avoid multiplying alpha twice
    layer.save(out / 'position-overlay.png', **png_options)
    # Overlay on source is positional evidence only; it cannot prove background separation.
    Image.alpha_composite(image, layer).save(out / 'placement-check.png', **png_options)
    yy, xx = np.indices((h, w))
    check = np.where(((xx // 8 + yy // 8) % 2)[:, :, None], 210, 245)
    checker = np.concatenate([np.repeat(check, 3, axis=2), np.full((h, w, 1), 255)], axis=2).astype(np.uint8)
    previews = [crop, Image.alpha_composite(Image.fromarray(checker), asset),
                Image.alpha_composite(Image.new('RGBA', (w, h), 'black'), asset),
                Image.alpha_composite(Image.new('RGBA', (w, h), 'white'), asset)]
    sheet = Image.new('RGBA', (w * 4, h + 24), (120, 120, 120, 255))
    draw = ImageDraw.Draw(sheet)
    for i, (label, preview) in enumerate(zip(('SOURCE', 'CHECKER', 'BLACK', 'WHITE'), previews)):
        draw.text((i * w + 2, 4), label, fill='white')
        sheet.paste(preview, (i * w, 24))
    sheet.save(out / 'review.png', **png_options)
    saved = np.array(Image.open(out / 'asset.png'))
    changed = int(np.count_nonzero(np.any(saved[:, :, :3] != pixels[:, :, :3], axis=2)))
    if changed or asset.size != (w, h):
        raise RuntimeError('original-pixel invariant failed')
    manifest = {
        'source': str(source), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'source_size': list(image.size), 'box_xywh': args.box, 'asset_size': [w, h],
        'scale': 1, 'trimmed': False, 'method': args.method, 'background_rgb': args.background,
        'tolerance': args.tolerance if args.method == 'colorkey' else None,
        'mask_source': str(mask_path) if mask_path else None,
        'mask_source_sha256': hashlib.sha256(mask_path.read_bytes()).hexdigest() if mask_path else None,
        'rgb_changed_pixels': changed, 'alpha_extrema': list(asset.getchannel('A').getextrema()),
        'visible_pixels': int(np.count_nonzero(saved[:, :, 3])),
        'visual_review': 'pending', 'notes': notes + [
            'Pixel identity does not prove correct segmentation or recovered translucency.',
            'placement-check.png overlays the flattened source; do not treat it as a clean-background reconstruction.'],
    }
    (out / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source')
    parser.add_argument('--box', nargs=4, type=int, required=True, metavar=('X', 'Y', 'W', 'H'))
    parser.add_argument('--out', required=True, help='new output directory; never overwritten')
    parser.add_argument('--method', choices=('crop', 'colorkey', 'mask'), required=True)
    parser.add_argument('--background', nargs=3, type=int)
    parser.add_argument('--tolerance', type=int, default=0)
    parser.add_argument('--mask', help='crop-sized grayscale PNG; white keeps, black removes')
    args = parser.parse_args()
    try:
        print(json.dumps(extract(args), ensure_ascii=False))
    except (ValueError, OSError) as error:
        parser.exit(2, f'error: {error}\n')


if __name__ == '__main__':
    main()
