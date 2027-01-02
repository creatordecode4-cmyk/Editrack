"""Output frames 0-332 (parts A, B, C) + renders/part1.wav -> renders/part1_0-333.mp4. Part B is the approved phone shot, unchanged."""
import os, shutil, subprocess
for n in range(120, 225): shutil.copyfile(f"renders/table/{n-120:04d}.png", f"renders/part1/{n:04d}.png")
miss = [n for n in range(333) if not os.path.exists(f"renders/part1/{n:04d}.png")]; assert not miss, miss
subprocess.run("ffmpeg -v error -y -framerate 30 -i renders/part1/%04d.png -i renders/part1.wav -frames:v 333 -vf scale=out_color_matrix=bt709:out_range=tv,format=yuv420p -c:v libx264 -crf 15 -preset medium -threads 4 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a aac -b:a 192k -movflags +faststart renders/part1_0-333.mp4".split(), check=True)
