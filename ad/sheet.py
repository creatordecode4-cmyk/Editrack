"""contact sheet: python3 sheet.py out.png cols file1 file2 ...  (labels = file names)"""
import sys, os
from PIL import Image, ImageDraw, ImageFont


def sheet(out, files, cols=4, w=480, labels=None):
    ims = [Image.open(f).convert('RGB') for f in files]
    h = int(w * ims[0].height / ims[0].width); rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cols * w, rows * h), (7, 9, 15)); d = ImageDraw.Draw(S)
    try: font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', max(12, w // 30))
    except Exception: font = None
    for i, im in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * h
        S.paste(im.resize((w, h), Image.LANCZOS), (x, y))
        lab = labels[i] if labels else os.path.splitext(os.path.basename(files[i]))[0]
        d.text((x + 8, y + 6), lab, fill=(255, 255, 255), font=font, stroke_width=2, stroke_fill=(0, 0, 0))
    S.save(out); return out


if __name__ == '__main__':
    sheet(sys.argv[1], sys.argv[3:], int(sys.argv[2]))
