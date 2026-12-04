import subprocess, numpy as np, sys
W,H=192,108
p=subprocess.Popen(['ffmpeg','-v','error','-i','out/GTA6_mobile_game_edit_v4.mp4','-vf',f'scale={W}:{H}:flags=area,format=gray','-f','rawvideo','-'],stdout=subprocess.PIPE)
frames=[]
while True:
    b=p.stdout.read(W*H)
    if len(b)<W*H: break
    frames.append(np.frombuffer(b,np.uint8))
F=np.stack(frames).reshape(-1,H,W).astype(np.int16)
print(F.shape)
D=np.abs(np.diff(F,axis=0)).astype(np.float32)   # D[i] = change from frame i to i+1
# 12x6 grid of 16x18 cells
G=D.reshape(-1,6,18,12,16).mean(axis=(2,4))
np.save('sfx/grid.npy',G); np.save('sfx/total.npy',D.mean(axis=(1,2)))
