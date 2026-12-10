"""Download the Mixkit sounds and music this sound design uses (free Mixkit licence).
The files are not committed: Mixkit does not allow redistributing them on their own."""
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = (ROOT / "scripts" / "sound" / "build_sound.py").read_text()
SFX = sorted(set(re.findall(r'"(\d{2,4})"', SRC.split("NAMES = {")[1].split("}")[0])))
MUSIC = ["16"]

for kind, ids, url in [
    ("sfx", SFX, "https://assets.mixkit.co/active_storage/sfx/{i}/{i}-preview.mp3"),
    ("music", MUSIC, "https://assets.mixkit.co/music/{i}/{i}.mp3"),
]:
    d = ROOT / "sound" / "assets" / kind
    d.mkdir(parents=True, exist_ok=True)
    for i in ids:
        f = d / f"{i}.mp3"
        if not f.exists():
            urllib.request.urlretrieve(url.format(i=i), f)
    print(kind, len(ids))
