"""Download the Mixkit sound effects and music listed in mixkit_manifest.json into work/ (git-ignored).

The Mixkit Sound Effects Free License allows use in commercial videos and ads without attribution, but does not
allow redistributing the items on their own, so the raw files are fetched on demand and never committed.

Usage: python3 scripts/fetch_mixkit.py
"""
import os, json, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
man = json.load(open(os.path.join(ROOT, 'mixkit_manifest.json')))
out = os.path.join(ROOT, 'work', 'mixkit')
os.makedirs(out, exist_ok=True)
bad = 0
for s in man['sounds']:
    p = os.path.join(out, '%d.wav' % s['id'])
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        continue
    url = man['url_pattern'].format(id=s['id'])
    r = subprocess.run(['curl', '-sS', '-f', '-m', '120', '-A', 'Mozilla/5.0', '-o', p, url])
    ok = r.returncode == 0 and os.path.exists(p) and os.path.getsize(p) > 1000
    print('%-5s %s  %s' % ('ok' if ok else 'FAIL', s['id'], s['title']))
    if not ok:
        bad += 1
        if os.path.exists(p):
            os.remove(p)
mout = os.path.join(ROOT, 'work', 'mixkit_music')
os.makedirs(mout, exist_ok=True)
for s in man.get('music', []):
    p = os.path.join(mout, '%d.mp3' % s['id'])
    if os.path.exists(p) and os.path.getsize(p) > 1000:
        continue
    url = man['music_url_pattern'].format(id=s['id'])
    r = subprocess.run(['curl', '-sS', '-f', '-m', '180', '-A', 'Mozilla/5.0', '-o', p, url])
    ok = r.returncode == 0 and os.path.exists(p) and os.path.getsize(p) > 1000
    print('%-5s music %s  %s' % ('ok' if ok else 'FAIL', s['id'], s['title']))
    if not ok:
        bad += 1
        if os.path.exists(p):
            os.remove(p)
print('%d sounds in %s, %d music in %s, %d failed' % (len(man['sounds']), out, len(man.get('music', [])), mout, bad))
sys.exit(1 if bad else 0)
