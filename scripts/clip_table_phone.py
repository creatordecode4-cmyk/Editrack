"""renders/table/####.png (0-147) -> renders/phone_shot.mp4 (1080x1920) and renders/phone_shot_zoom.mp4 (1080x1080, follows phone + clock). 30 fps, original sound."""
import cv2, numpy as np, subprocess
d = np.load("frames/a/camera.npz"); W, F, C = d["W2C"], float(d["F"]), d["C"]; SC = 1080/718; OFF = (1280*SC - 1920)/2; Z = 1080
def out(i, X): Y = np.float64(X) @ W[i, :, :3].T + W[i, :, 3]; return SC*(F*Y[:, :2]/Y[:, 2:] + C + .5) - .5 - [0, OFF]
BOX = [[-.125, .20, .15], [-.005, .20, .0], [-.10, .005, 0], [-.01, .005, 0], [-.07, .20, .165]]
def zoom(i, im):
    p = out(i, BOX); c = (p.min(0) + p.max(0))/2; h = max(np.ptp(p[:, 0]), np.ptp(p[:, 1]))*1.12; h = min(h, 1080); c[0] = np.clip(c[0], h/2, 1080 - h/2); c[1] = np.clip(c[1], h/2, 1920 - h/2)
    k = Z/h; return cv2.warpAffine(im, np.float32([[k, 0, Z/2 - k*c[0]], [0, k, Z/2 - k*c[1]]]), (Z, Z), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
def enc(path, w, h): return subprocess.Popen(f"ffmpeg -v error -y -f rawvideo -pix_fmt bgr24 -s {w}x{h} -r 30 -i - -i assets/ad.mp4 -map 0:v -map 1:a -t {148/30:.4f} -vf scale=out_color_matrix=bt709:out_range=tv -c:v libx264 -crf 15 -preset medium -threads 2 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 192k -movflags +faststart {path}".split(), stdin=subprocess.PIPE)
if __name__ == "__main__":
    a, b = enc("renders/phone_shot.mp4", 1080, 1920), enc("renders/phone_shot_zoom.mp4", Z, Z)
    for i in range(148): im = cv2.imread(f"renders/table/{i:04d}.png"); a.stdin.write(im.tobytes()); b.stdin.write(zoom(i, im).tobytes())
    for p in (a, b): p.stdin.close(); assert p.wait() == 0
