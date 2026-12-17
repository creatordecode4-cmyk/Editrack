"""Build the gate-4/5 review contact sheets into review/.
python3 scripts/review_sheets.py <gallery_dir>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'blender'))
from preview import composite
from PIL import Image, ImageDraw, ImageFont

ACC, BG = (0, 229, 255), (11, 13, 18)
try:
    F = ImageFont.truetype('public/fonts/inter-600.woff2', 22)
except Exception:
    F = ImageFont.load_default()

def fit(im, w, h):
    im = im.convert('RGB'); r = min(w / im.width, h / im.height)
    im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
    c = Image.new('RGB', (w, h), (5, 5, 7)); c.paste(im, ((w - im.width) // 2, (h - im.height) // 2)); return c

def sheet(tiles, cols, tw, th, out):
    rows = (len(tiles) + cols - 1) // cols
    S = Image.new('RGB', (cols * (tw + 16) + 16, rows * (th + 52) + 16), (5, 5, 7))
    d = ImageDraw.Draw(S)
    for i, (label, im) in enumerate(tiles):
        x, y = 16 + (i % cols) * (tw + 16), 16 + (i // cols) * (th + 52)
        d.text((x, y), label, fill=(225, 225, 225), font=F)
        S.paste(fit(im, tw, th), (x, y + 36))
    S.save(out, quality=88); print('saved', out, S.size)

p = 'public/3d/'
three = [
  ('D1 bubble (beauty + ACCENT mask)', composite(p + 'bubble/still', ACC, BG, 960)),
  ('D2 shards, frame 22', composite(p + 'shards/still', ACC, BG, 960)),
  ('D4 bot avatar', composite(p + 'bot', ACC, BG, 960)),
  ('D3 phone on bed: day', Image.open(p + 'phone_bed/day.png')),
  ('D3 phone on bed: night', Image.open(p + 'phone_bed/night.png')),
  ('D3 phone on bed: morning', Image.open(p + 'phone_bed/morning.png')),
  ('D5-A backdrop plate', Image.open(p + 'plates/A_backdrop.png')),
  ('D5-B grid plate, frame 0', Image.open(p + 'plates/B_grid/0000.png')),
  ('D5-C bokeh plate', Image.open(p + 'plates/C_bokeh.png')),
]
sheet(three, 3, 640, 360, 'review/gate5_3d_stills.jpg')

g = sys.argv[1]
names = [('cards', 'S3 four glass cards'), ('panels', 'S4 split panels'), ('desktop', 'S5 desktop + browser'),
         ('phone', 'S6 phone on bed, night'), ('morning', 'S7 morning result'), ('bots', 'S8 4x3 bot grid'),
         ('hook', 'S1 typewriter hook'), ('montage', 'S9 montage shot'), ('draft2', 'S10 draft + finger'),
         ('bubble', 'S2 bubble'), ('shards', 'S2 shard burst'), ('end', 'S12 end card (logo slot)')]
tiles = [(lbl, Image.open(os.path.join(g, n + '.png'))) for n, lbl in names if os.path.exists(os.path.join(g, n + '.png'))]
sheet(tiles, 3, 640, 360, 'review/gate4_components.jpg')
