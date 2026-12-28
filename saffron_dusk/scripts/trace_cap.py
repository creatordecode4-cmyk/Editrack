"""Trace the cap silhouette from ref/07.jpg (white cap on red). Units: H=1, x from the collar centre."""
import os,json,numpy as np
from PIL import Image
from scipy import ndimage as nd
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a=np.asarray(Image.open(R+'/ref/07.jpg').convert('RGB').crop((1500,890,2906,2000))).astype('f4')
g=[nd.gaussian_filter(a[...,i],3) for i in range(3)]; m=(g[1]/(g[0]+1)>.62)&(g[0]>70); m[945:]=0; l,n=nd.label(m); m=l==1+np.argmax(nd.sum(m,l,range(1,n+1))); m=nd.binary_fill_holes(m)
ys=np.where(m.sum(1)>40)[0]; w=[(y,*np.where(m[y])[0][[0,-1]]) for y in ys]; w=np.array(w,float)
print('rows',w[0],w[len(w)//2],w[-1]); np.save(R+'/tex/cap_raw.npy',w)
Image.fromarray((m*255).astype('u1')).resize((703,555)).save(R+'/out/z_capmask.png')

# clean: robust smoothing, then normalise so collar top = .671 and the cap top = 1.0
y=w[:,0]; L=nd.gaussian_filter1d(nd.median_filter(w[:,1],25),9); Rr=nd.gaussian_filter1d(nd.median_filter(w[:,2],25),9)
top=y[0]; bot=945.; k=(1.0-.671)/(bot-top); cx=(1385-1108)*2.487
z=1.0-(y-top)*k; np.savetxt(R+'/scripts/cap_outline.csv',np.c_[z,(L-cx)*k,(Rr-cx)*k][::6],fmt='%.5f',delimiter=',',header='z,left,right (H=1)')
print('scale',k,'width',(Rr-L).max()*k,'left',((L-cx)*k).min(),'right',((Rr-cx)*k).max(),'base',(L[-1]-cx)*k,(Rr[-1]-cx)*k)
