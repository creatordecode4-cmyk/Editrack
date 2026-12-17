"""Composite beauty + ACCENT-tinted mask (+ glow) over the dark background, the same way
Remotion will. Used only for review stills.

python3 blender/preview.py out.png --accent 00E5FF --bg 0B0D12 --size 960 \
    public/3d/bubble/still            # one or more pass folders (each has beauty/ and accent/)
"""
import glob
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont


def hexrgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def composite(folder, accent, bg, size):
    beauty = sorted(glob.glob(os.path.join(folder, 'beauty', '*.png')))[0]
    b = Image.open(beauty).convert('RGBA')
    w, h = b.size
    canvas = Image.new('RGBA', (w, h), bg + (255,))
    canvas.alpha_composite(b)
    acc = sorted(glob.glob(os.path.join(folder, 'accent', '*.png')))
    if acc:
        m = Image.open(acc[0]).getchannel('A')
        tint = Image.new('RGB', (w, h), accent)
        for blur, k in ((0, 1.0), (max(2, w // 80), 0.8), (max(6, w // 25), 0.5)):
            mm = m.filter(ImageFilter.GaussianBlur(blur)) if blur else m
            mm = mm.point(lambda v, k=k: int(v * k))
            layer = Image.composite(tint, Image.new('RGB', (w, h), (0, 0, 0)), mm)
            canvas = Image.merge('RGBA', (*ImageChops.screen(canvas.convert('RGB'), layer).split(), canvas.getchannel('A')))
    r = size / max(w, h)
    return canvas.convert('RGB').resize((int(w * r), int(h * r)), Image.LANCZOS)


if __name__ == '__main__':
    out = sys.argv[1]
    args = sys.argv[2:]
    accent, bg, size, labels = (0, 229, 255), (11, 13, 18), 960, []
    folders = []
    i = 0
    while i < len(args):
        if args[i] == '--accent':
            accent = hexrgb(args[i + 1]); i += 2
        elif args[i] == '--bg':
            bg = hexrgb(args[i + 1]); i += 2
        elif args[i] == '--size':
            size = int(args[i + 1]); i += 2
        else:
            folders.append(args[i]); i += 1
    tiles = [composite(f, accent, bg, size) for f in folders]
    W = max(t.width for t in tiles)
    H = sum(t.height + 40 for t in tiles)
    sheet = Image.new('RGB', (W, H), (5, 5, 7))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', 22)
    except Exception:
        font = None
    y = 0
    for f, t in zip(folders, tiles):
        d.text((12, y + 8), f.replace('public/3d/', ''), fill=(220, 220, 220), font=font)
        sheet.paste(t, (0, y + 40))
        y += t.height + 40
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    sheet.save(out)
    print('saved', out, sheet.size)
