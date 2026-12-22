"""Download the CC0 Poly Haven assets into ./assets (kept out of git)."""
import json, os, urllib.request as u
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets"); API = "https://api.polyhaven.com/files/"
def get(x): return u.urlopen(u.Request(x, headers={"User-Agent": "asset-fetch/1.0"}), timeout=120).read()
def save(url, p):
    p = os.path.join(ROOT, p)
    if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(get(url))
def model(k):
    f = json.loads(get(API+k))["blend"]; g = f["1k"]["blend"]; save(g["url"], f"{k}/{k}.blend")
    for n, v in g["include"].items(): save(v["url"], f"{k}/{n}")
def hdri(k): save(json.loads(get(API+k))["hdri"]["4k"]["hdr"]["url"], f"hdri/{k}_4k.hdr")
def tex(k):
    d = json.loads(get(API+k))
    for m in ("Diffuse", "Displacement", "nor_gl", "Rough"): save(d[m]["2k"]["jpg"]["url"], f"tex/{k}_{m}.jpg")
if __name__ == "__main__":
    jobs = [(hdri, "rainforest_trail"), (tex, "pine_bark")]+[(model, k) for k in ("moss_01", "fern_02", "celandine_01", "dandelion_01", "flower_ursinia", "flower_empodium", "periwinkle_plant", "grass_medium_01")]
    with ThreadPoolExecutor(8) as ex: list(ex.map(lambda j: j[0](j[1]), jobs)); print("assets ready:", ROOT)
