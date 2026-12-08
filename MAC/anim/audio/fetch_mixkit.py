"""Download the Mixkit assets listed in mixkit_manifest.json into anim/audio/mixkit/ (WAV for SFX, MP3 for music)."""
import json, os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "mixkit"); os.makedirs(D, exist_ok=True)
man = json.load(open(os.path.join(HERE, "mixkit_manifest.json")))
for i in man["sfx"]:
    if any(os.path.exists(os.path.join(D, f"sfx_{i}.{e}")) for e in ("wav", "mp3")):
        continue
    for url, ext in ((f"https://assets.mixkit.co/active_storage/sfx/{i}/{i}.wav", "wav"),
                     (f"https://assets.mixkit.co/active_storage/sfx/{i}/{i}-preview.mp3", "mp3")):
        p = os.path.join(D, f"sfx_{i}.{ext}")
        if subprocess.run(["curl", "-sf", "-m", "60", "-o", p, url]).returncode == 0:
            break
    else:
        print("FAILED", i)
for i in man["music"]:
    p = os.path.join(D, f"music_{i}.mp3")
    if not os.path.exists(p):
        subprocess.run(["curl", "-sf", "-m", "120", "-o", p, f"https://assets.mixkit.co/music/{i}/{i}.mp3"], check=True)
print("ok", len(os.listdir(D)), "files in", D)
