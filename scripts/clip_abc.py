"""renders/abc/ + renders/abc.wav -> renders/abc_0-375.mp4. Usage: clip_abc.py"""
import os, subprocess
miss = [n for n in range(375) if not os.path.exists(f"renders/abc/{n:04d}.png")]; assert not miss, miss
subprocess.run("ffmpeg -v error -y -framerate 30 -i renders/abc/%04d.png -i renders/abc.wav -frames:v 375 -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -crf 16 -preset medium -threads 4 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a aac -b:a 192k -movflags +faststart renders/abc_0-375.mp4".split(), check=True)
