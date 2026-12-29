"""Smoothness of the finished animatic: frame difference and median picture motion per frame."""
import numpy as np,subprocess,os
from scipy.ndimage import gaussian_filter
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W,H=192,108
raw=subprocess.run(['ffmpeg','-v','error','-i',R+'/out/phase2_animatic.mp4','-vf','crop=640:335:0:0,scale=192:108','-pix_fmt','gray','-f','rawvideo','-'],capture_output=True).stdout
v=np.frombuffer(raw,np.uint8).reshape(-1,H,W).astype(float); d=np.r_[0,np.abs(np.diff(v,axis=0)).mean((1,2))]
# single-frame glitches: a frame unlike both neighbours while the neighbours agree
g=[i+1 for i in range(1,len(v)-1) if min(d[i],d[i+1])>2.5*np.abs(v[i+1]-v[i-1]).mean()+1]
med=np.array([np.median(d[max(0,i-6):i+7]) for i in range(len(d))]); hard=[(i+1,round(d[i],1)) for i in range(len(d)) if d[i]>8*med[i]+1]
print('frames',len(v),'| glitches',g or 'none','| hard cuts visible',hard or 'none')
print('difference around joins',{j:[round(x,1) for x in d[j-4:j+4]] for j in(73,169,253,325,409,469,517,565)})
