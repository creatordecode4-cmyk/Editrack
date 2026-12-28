"""Lift the label artwork from the brand photos as alpha masks. Nothing is retyped."""
import os, json, numpy as np
from PIL import Image
from scipy import ndimage as nd
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def crop(f,b): return Image.open(f'{R}/ref/{f}').convert('RGB').crop(b)
def finish(score,lo,name,up=6,sig=2.4,minarea=60,soft=.10):
    """score: float map, high = ink. Upscale, smooth and threshold for a clean edge."""
    im=Image.fromarray(score.astype('f4')); big=np.asarray(im.resize((im.width*up,im.height*up),Image.LANCZOS))
    big=nd.gaussian_filter(big,sig); m=np.clip((big-lo)/(soft*lo)+.5,0,1)
    lab,n=nd.label(m>.5); sz=nd.sum(m>.5,lab,range(n+1)); keep=sz>=minarea*up; keep[0]=False
    m=m*nd.binary_dilation(keep[lab],iterations=3)
    ys,xs=np.where(m>.5); box=(xs.min(),ys.min(),xs.max()+1,ys.max()+1)
    Image.fromarray((m*255).astype('u1')).crop(box).save(f'{R}/tex/{name}.png')
    json.dump([float(v/up) for v in box],open(f'{R}/tex/{name}.json','w'))
    print(name,'px in photo',[round(v/up,1) for v in box],'mask',(box[2]-box[0],box[3]-box[1]))
f=lambda im:np.asarray(im).astype('f4')/255
Y=lambda a:a@np.array([.299,.587,.114],'f4')                    # luma: JPEG keeps it at full resolution
a=Y(f(crop('08.jpg',(2940,2976,3510,3126))))
s=a-nd.median_filter(a,61); finish(s/np.percentile(s,99.5),.45,'plate_text',up=8,sig=5,minarea=10,soft=.18)
a=Y(f(crop('11.jpg',(2051,3185,2545,3560))))
s=nd.median_filter(a,61)-a; finish(s/np.percentile(s,99),.33,'name_text',sig=6,minarea=25,soft=.2)
# flower: below the leaf junction from 08 (clean ink), above it from 05 (low camera, shows the bloom that
# the plate hides in 08). 05 is mapped onto 08 through the junction and two leaf tips.
a=f(crop('05.jpg',(1259,2672,2115,3448)))
t=1-(a.max(2)-a.min(2))/(a.max(2)+1e-3); t=.6*t+.9*Y(a); t=t-nd.gaussian_filter(t,32); t=np.clip(t/np.percentile(t[:330,:630],99),0,1); t[:,640:]=0
src=np.array([(330,670),(20,855),(655,612)],float)/2+(110,0); dst=np.array([(470,690),(347,775),(607,660)],float)
X0,Y0,WW,HH=290,374,500,566
kx=np.polyfit(dst[:,0],src[:,0],1); ky=np.polyfit(dst[:,1],src[:,1],1)
yy,xx=np.mgrid[0:HH,0:WW]
top=nd.map_coordinates(t,[np.polyval(ky,yy+Y0),np.polyval(kx,xx+X0)],order=1,cval=0)
b=Y(f(crop('08.jpg',(2685+X0,2631+Y0,2685+X0+WW,2631+Y0+HH)))); b=nd.median_filter(b,41)-b; b=np.clip(b/np.percentile(b[330:],99.3),0,1)
J=np.where(xx+X0>492,660,688)-Y0; k=np.clip((yy-(J-3))/6,0,1); s=top*(1-k)+b*k; s[:,:14]=0; s[:,400:]*=(yy[:,400:]<250)
finish(s,.30,'flower',sig=4,minarea=70,soft=.3)
