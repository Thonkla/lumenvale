"""Convert generated assets into web-ready files in assets/web/.
Green-screen images are keyed to transparent WebP. Run from the project root:
    python tools/process_assets.py
"""
import os
from PIL import Image

SRC = 'assets/images'
OUT = 'assets/web'
os.makedirs(OUT, exist_ok=True)


def key(im, soft=60, start=20):
    """Remove chroma green; soft edge + despill."""
    im = im.convert('RGBA')
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            m = max(r, b)
            gr = g - m
            if gr > start:
                alpha = max(0, 255 - int((gr - start) * 255 / soft))
                px[x, y] = (r, m, b, min(a, alpha))
            elif gr > 0:
                px[x, y] = (r, m, b, a)
    return im


def save(im, name, max_side=None, quality=88):
    if max_side and max(im.size) > max_side:
        im.thumbnail((max_side, max_side), Image.LANCZOS)
    im.save(f'{OUT}/{name}.webp', 'WEBP', quality=quality, method=6)
    print(name, im.size)


def crop_alpha(im, pad=8):
    bb = im.getbbox()
    if not bb:
        return im
    l, t, r, b = bb
    return im.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad)))


def src(name):
    return Image.open(f'{SRC}/{name}.jpg')


CHARS = ['selene', 'kael', 'mira', 'orren', 'nox']

# Characters
for c in CHARS:
    save(crop_alpha(key(src(f'char_{c}_cutout'))), f'char_{c}_cutout', 1400)
    save(src(f'char_{c}_full').convert('RGB'), f'char_{c}_full', 1600)
    save(src(f'char_{c}_card').convert('RGB'), f'char_{c}_card', 900)
    save(src(f'char_{c}_icon').convert('RGB'), f'char_{c}_icon', 256)
save(crop_alpha(key(src('char_pip_cutout'))), 'char_pip_cutout', 600)
save(src('char_pip_icon').convert('RGB'), 'char_pip_icon', 256)

# Parallax
save(src('scene_hero_L1_sky').convert('RGB'), 'hero_L1', 2048)
for n, s in [('L2_farcity', 'hero_L2'), ('L3_clouds', 'hero_L3'), ('L4_midisland', 'hero_L4'), ('L5_foreground', 'hero_L5')]:
    save(key(src(f'scene_hero_{n}')), s, 2048)

# Scenes
for n in ['world_library', 'world_harbor', 'world_lake', 'world_market', 'loader_bg', 'footer_bg']:
    save(src(f'scene_{n}').convert('RGB'), n, 1920)

# Panorama: stretch 16:9 to 2:1 and blend the seam so the sphere wraps cleanly
p = src('scene_pano_observatory').convert('RGB').resize((2048, 1024), Image.LANCZOS)
blend = 160
left_flip = p.crop((0, 0, blend, 1024)).transpose(Image.FLIP_LEFT_RIGHT)
right = p.crop((2048 - blend, 0, 2048, 1024))
for i in range(blend):
    a = i / (blend - 1)  # last column becomes the first column of the image
    mixed = Image.blend(right.crop((i, 0, i + 1, 1024)), left_flip.crop((i, 0, i + 1, 1024)), a)
    p.paste(mixed, (2048 - blend + i, 0))
save(p, 'pano_observatory', 2048, 82)

# Sprites: 4x2 grid -> horizontal strip of 8 equal cells
for n in ['sprite_pip_fly', 'sprite_selene_idle']:
    im = key(src(n))
    cw, ch = im.width // 4, im.height // 2
    strip = Image.new('RGBA', (cw * 8, ch), (0, 0, 0, 0))
    for i in range(8):
        cell = im.crop(((i % 4) * cw, (i // 4) * ch, (i % 4 + 1) * cw, (i // 4 + 1) * ch))
        strip.paste(cell, (i * cw, 0))
    save(strip, n.replace('sprite_', 'sprite_'), None, 90)

# Brand + UI
save(crop_alpha(key(src('brand_emblem'))), 'brand_emblem', 800)
for n in ['ui_button_frame', 'ui_panel_frame', 'ui_divider', 'ui_scroll_hint']:
    save(crop_alpha(key(src(n)), 2), n, 1024)
# Coins: both faces must be exactly the same size or the coin "pops" as it spins
for n in ['ui_coin_front', 'ui_coin_back']:
    save(crop_alpha(key(src(n)), 0).resize((900, 900), Image.LANCZOS), n)
save(src('ui_card_back').convert('RGB'), 'ui_card_back', 900)

# Favicon
fav = Image.open(f'{SRC}/brand_favicon.png')
fav.resize((64, 64), Image.LANCZOS).save(f'{OUT}/favicon.png')
print('done')
