"""Sound for output frames 0-374 -> renders/abc.wav (44.1 kHz stereo). NO ADDED SOUND EFFECTS (user's rule for the whole ad).
Parts A and C are silent for now: voice and music come later. Part B plays the sound of the original video, with a 15 ms fade at each end so the cut does not click."""
import subprocess, numpy as np; from scipy.io import wavfile
SR = 44100; T = lambda f: int(round(f/30*SR)); a, b = T(120), T(225); mix = np.zeros((T(375), 2), np.float32)
src = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "assets/ad.mp4", "-t", "3.9", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
B = src[:b-a].copy(); k = int(.015*SR); r = (.5 - .5*np.cos(np.linspace(0, np.pi, k)))[:, None]; B[:k] *= r; B[-k:] *= r[::-1]; mix[a:b] = B
wavfile.write("renders/abc.wav", SR, np.int16(np.clip(mix, -1, 1)*32767)); print("silent outside part B:", not mix[:a].any() and not mix[b:].any(), "| part B peak %.1f dBFS" % (20*np.log10(np.abs(B).max())))
