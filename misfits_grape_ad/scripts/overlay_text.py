"""Text overlay pass (separate from the 3D render).

Reads copy.json and writes one transparent 1920x1080 PNG per film frame to render/overlay/oXXXX.png.
scripts/assemble.py lays them over the picture with ffmpeg.

Two animation styles
  slide   (shots 3, 5, 6)  words slide in from the right one by one (50 px, 9 frames, ease-out, sub-frame
                           motion blur). The newest word is accent yellow with a soft glow and cools to white.
                           Hold, then a 5-frame fade.
  blur_up (shot 8 end line) each word fades up from a soft blur, scale 0.95 -> 1.0 over 9 frames, glowing
                           teal, then cools to white.

Usage:  python3 scripts/overlay_text.py            # all frames
        python3 scripts/overlay_text.py --check     # also write output/stills/text_check_*.png previews
"""
import os, sys, json, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
W, H, TOTAL = 1920, 1080, 912

BANNED = ["zero sugar", "no sugar", "high fibre", "high fiber", "healthy", "gut friendly", "gut-friendly", "natural ",
          "naturally sweetened", "vitamin", "immunity", "digestion", "real grape juice", "made with real fruit", "heals"]


def hexrgb(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def load_font(paths, size):
    for p in paths:
        q = p if os.path.isabs(p) else P(p)
        if os.path.exists(q):
            return ImageFont.truetype(q, size)
    raise SystemExit('no font found in %s' % paths)


def ease_out(t, p=3):
    t = min(1.0, max(0.0, t))
    return 1 - (1 - t) ** p


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


class Word:
    """One word: a tight alpha mask plus its resting position (top-left of the padded mask)."""
    PAD = 70

    def __init__(self, text, font, x, y):
        self.text = text
        l, t, r, b = font.getbbox(text)
        w, h = r - l, b - t
        im = Image.new('L', (w + 2 * self.PAD, h + 2 * self.PAD), 0)
        ImageDraw.Draw(im).text((self.PAD - l, self.PAD - t), text, font=font, fill=255)
        self.mask = im
        self.x, self.y = x + l - self.PAD, y + t - self.PAD
        self.glow = im.filter(ImageFilter.GaussianBlur(14))
        self.shadow = im.filter(ImageFilter.GaussianBlur(9))


def layout_lines(words, font, x0, x1, y_center, align, line_gap=0.94):
    """Greedy wrap into the box [x0, x1]; returns None if a word does not fit."""
    space = font.getlength(' ')
    lines, cur, cw = [], [], 0.0
    for w in words:
        ww = font.getlength(w)
        if ww > x1 - x0:
            return None
        if cur and cw + space + ww > x1 - x0:
            lines.append((cur, cw)); cur, cw = [w], ww
        else:
            cw = cw + (space if cur else 0) + ww; cur.append(w)
    lines.append((cur, cw))
    asc, desc = font.getmetrics()
    cap = font.getbbox('H')[3] - font.getbbox('H')[1]
    lh = cap / 0.78 * line_gap
    top = y_center * H - (lh * (len(lines) - 1) + cap) / 2
    out = []
    for i, (ws, lw) in enumerate(lines):
        x = x0 if align == 'left' else (x1 - lw if align == 'right' else (x0 + x1 - lw) / 2)
        y = top + i * lh - font.getbbox('H')[1]
        for w in ws:
            out.append((w, x, y)); x += font.getlength(w) + space
    return out, len(lines), top, top + lh * (len(lines) - 1) + cap


def fit(words, font_paths, max_size, x0, x1, y_center, align, max_lines=3, min_size=40):
    for size in range(max_size, min_size - 1, -4):
        f = load_font(font_paths, size)
        r = layout_lines(words, f, x0, x1, y_center, align)
        if r and r[1] <= max_lines:
            return f, r
    raise SystemExit('text does not fit: %s' % words)


def draw_word(canvas, wd, alpha, dx=0.0, dx_prev=None, color=(255, 255, 255), glow_col=None, glow=0.0,
              scale=1.0, blur=0.0):
    """Composite one word into the float canvas (H, W, 4 premultiplied). dx_prev gives sub-frame motion blur."""
    if alpha <= 0.003:
        return
    mask, glw, shd = wd.mask, wd.glow, wd.shadow
    if scale != 1.0 or blur > 0.2:
        mw, mh = mask.size
        if scale != 1.0:
            nw, nh = max(2, int(mw * scale)), max(2, int(mh * scale))
            small = mask.resize((nw, nh), Image.LANCZOS)
            mask = Image.new('L', (mw, mh), 0); mask.paste(small, ((mw - nw) // 2, (mh - nh) // 2))
        if blur > 0.2:
            mask = mask.filter(ImageFilter.GaussianBlur(blur))
        glw = mask.filter(ImageFilter.GaussianBlur(14)); shd = mask.filter(ImageFilter.GaussianBlur(9))
    m = np.asarray(mask, np.float32) / 255.0
    g = np.asarray(glw, np.float32) / 255.0
    s = np.asarray(shd, np.float32) / 255.0
    # sub-frame motion blur: average the mask over the shutter (half a frame)
    if dx_prev is not None and abs(dx - dx_prev) > 0.6:
        n = 6; acc_m = np.zeros_like(m); acc_g = np.zeros_like(g); acc_s = np.zeros_like(s)
        d0 = dx + (dx_prev - dx) * 0.5
        for k in range(n):
            sh = int(round(d0 + (dx - d0) * k / (n - 1) - dx))
            acc_m += np.roll(m, sh, 1); acc_g += np.roll(g, sh, 1); acc_s += np.roll(s, sh, 1)
        m, g, s = acc_m / n, acc_g / n, acc_s / n
    hh, ww = m.shape
    X = int(round(wd.x + dx)); Y = int(round(wd.y))
    x0, y0 = max(0, X), max(0, Y); x1, y1 = min(W, X + ww), min(H, Y + hh)
    if x1 <= x0 or y1 <= y0:
        return
    sl = (slice(y0 - Y, y1 - Y), slice(x0 - X, x1 - X))
    reg = canvas[y0:y1, x0:x1]

    def over(a, col):
        a = np.clip(a, 0, 1)[..., None]
        reg[..., :3] = reg[..., :3] * (1 - a) + np.asarray(col, np.float32) / 255.0 * a
        reg[..., 3:] = reg[..., 3:] * (1 - a) + a
    # soft dark halo keeps the type readable over busy picture
    sy = min(hh, sl[0].stop + 0)
    over(np.roll(s, 4, 0)[sl] * 0.55 * alpha, (8, 4, 16))
    if glow > 0.01 and glow_col is not None:
        over(g[sl] * 0.75 * glow * alpha, glow_col)
    over(m[sl] * alpha, color)


def check_claims(cfg, texts):
    for t in texts:
        low = (t + ' ').lower()
        for b in BANNED:
            if b in low and t != cfg.get('SUGAR_FOOTNOTE'):
                raise SystemExit('copy check failed: "%s" contains banned wording "%s"' % (t, b.strip()))
        if len(t.split()) > 4 and t not in (cfg.get('SUGAR_FOOTNOTE'), cfg['end_card']['line']):
            raise SystemExit('super longer than 4 words: "%s"' % t)


def build(cfg):
    """Returns a list of elements; each has words (Word objects) and a per-frame state function."""
    col = {k: hexrgb(v) for k, v in cfg['colors'].items()}
    mx, my = int(W * cfg['safe_margin']), int(H * cfg['safe_margin'])
    f_super, f_small = cfg['fonts']['super'], cfg['fonts']['small']
    elems, texts = [], []

    def slide_block(text, fin, fout, side, max_size, y_center, word_frames=None, fonts=f_super, max_lines=3, stagger=4,
                    box=None):
        words = text.split()
        x0, x1 = box or ((mx + 14, W // 3 + 60) if side == 'left' else (W * 2 // 3 - 90, W - mx - 14))
        align = 'left'
        font, (lay, nl, top, bot) = fit(words, fonts, max_size, x0, x1, y_center, align, max_lines)
        wds = [Word(w, font, x, y) for w, x, y in lay]
        starts = word_frames or [fin + i * stagger for i in range(len(wds))]
        DUR, FADE = 9, 5
        assert fout - fin >= 36, 'super "%s" is on screen for less than 1.5 s' % text

        def state(f):
            if f < fin or f > fout:
                return None
            fade = 1.0 - smooth((f - (fout - FADE)) / FADE) if f > fout - FADE else 1.0
            st = []
            for i, wd in enumerate(wds):
                s0 = starts[i]
                if f < s0:
                    continue
                def dxa(ff):
                    return 50.0 * (1 - ease_out((ff - s0) / DUR))
                a = ease_out((f - s0 + 1) / (DUR * 0.6), 2) * fade
                # newest word stays yellow until the next word lands (or 14 frames), then cools to white
                nxt = starts[i + 1] if i + 1 < len(starts) else s0 + 10
                cool = smooth((f - nxt) / 12.0)
                c = col['accent_yellow'] * (1 - cool) + col['white'] * cool
                st.append(dict(wd=wd, alpha=a, dx=dxa(f), dx_prev=dxa(f - 1) if f > s0 else None, color=c,
                               glow_col=col['accent_yellow'], glow=1.0 - cool))
            return st
        elems.append(state); texts.append(text)
        return bot, font

    for s in cfg['supers']:
        text = s['text'].replace('{FIBRE_LINE}', cfg['FIBRE_LINE'])
        bot, font = slide_block(text, s['in'], s['out'], s['side'], s['max_size'], s['y_center'], s.get('word_frames'))
        sb = s.get('sugar_block')
        if sb and cfg.get('SUGAR_LINE', '').strip():
            # optional sugar line + mandatory footnote, same frames for both
            yc = (bot + 0.085 * H) / H
            x0 = W * 2 // 3 - 90 if s['side'] == 'right' else mx + 14
            b2, _ = slide_block(cfg['SUGAR_LINE'], sb['in'], sb['out'], s['side'], int(font.size * 0.62), yc, max_lines=1,
                                box=(x0, x0 + 640))
            slide_block(cfg['SUGAR_FOOTNOTE'], sb['in'], sb['out'], s['side'], 30, (b2 + 0.035 * H) / H, fonts=f_small,
                        max_lines=1, stagger=0, box=(x0, x0 + 640))

    # end card ------------------------------------------------------------------
    e = cfg['end_card']
    font = load_font(f_super, e['line_size'])
    lay, nl, top, bot = layout_lines(e['line'].split(), font, mx, W - mx, e['line_y'], 'center')
    wl = [Word(w, font, x, y) for w, x, y in lay]
    fs = load_font(f_small, e['small_size'])
    # small flavour word, letter-spaced
    sm = '  '.join(e['small'])
    lay2, _, _, _ = layout_lines([sm], fs, mx, W - mx, e['small_y'], 'center')
    ws = [Word(w, fs, x, y) for w, x, y in lay2]
    fin = e['in']; stag = 5; DUR = 10
    starts = [fin + i * stag for i in range(len(wl))] + [fin + len(wl) * stag + 4]

    def end_state(f):
        if f < fin or f > e['out']:
            return None
        st = []
        for i, wd in enumerate(wl + ws):
            s0 = starts[i]
            if f < s0:
                continue
            t = ease_out((f - s0) / DUR, 2)
            cool = smooth((f - s0 - DUR) / 16.0)
            small = i >= len(wl)
            c = col['accent_teal'] * (1 - cool) + col['white'] * cool
            if small:
                c = col['accent_teal'] * 0.35 + col['white'] * 0.65 if cool > 0.99 else c
            st.append(dict(wd=wd, alpha=t, scale=0.95 + 0.05 * t, blur=9.0 * (1 - t), color=c,
                           glow_col=col['accent_teal'], glow=1.0 - 0.85 * cool))
        return st
    elems.append(end_state); texts += [e['line'], e['small']]
    check_claims(cfg, texts + ([cfg['SUGAR_LINE'], cfg['SUGAR_FOOTNOTE']] if cfg.get('SUGAR_LINE', '').strip() else []))
    return elems


def render_frame(elems, f):
    states = [s for s in (e(f) for e in elems) if s]
    if not states:
        return None
    canvas = np.zeros((H, W, 4), np.float32)
    for st in states:
        for w in st:
            draw_word(canvas, **w)
    a = canvas[..., 3:]
    rgb = np.where(a > 1e-4, canvas[..., :3] / np.maximum(a, 1e-4), 0)       # un-premultiply for PNG
    out = np.concatenate([rgb, a], 2)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--check', action='store_true')
    ap.add_argument('--copy', default=P('copy.json')); ap.add_argument('--out', default=P('render', 'overlay'))
    a = ap.parse_args()
    cfg = json.load(open(a.copy))
    elems = build(cfg)
    os.makedirs(a.out, exist_ok=True)
    blank = os.path.join(a.out, '_blank.png')
    Image.new('RGBA', (W, H), (0, 0, 0, 0)).save(blank)
    n_text = 0
    for f in range(1, TOTAL + 1):
        dst = os.path.join(a.out, 'o%04d.png' % f)
        if os.path.lexists(dst):
            os.remove(dst)
        im = render_frame(elems, f)
        if im is None:
            os.link(blank, dst)
        else:
            im.save(dst, compress_level=3); n_text += 1
    print('overlay: %d frames with text, %d blank -> %s' % (n_text, TOTAL - n_text, a.out))
    if a.check:
        os.makedirs(P('output', 'stills'), exist_ok=True)
        for f in (190, 224, 245, 262, 405, 470, 600, 630, 822, 838, 880):
            im = render_frame(elems, f)
            bg = Image.new('RGBA', (W, H), (24, 14, 40, 255))
            if im:
                bg.alpha_composite(im)
            bg.convert('RGB').resize((960, 540)).save(P('work', 'text_check_%04d.jpg' % f), quality=88)


if __name__ == '__main__':
    main()
