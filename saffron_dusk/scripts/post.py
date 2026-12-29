"""Animatic post: text layer, end-card hold and dim, burned-in frame numbers, encode, checks. usage: post.py [still f,f,...]"""
import os; os.environ.setdefault('OMP_NUM_THREADS','1')
import sys,subprocess,numpy as np
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter,uniform_filter1d
import shots as K
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SRC=os.environ.get('SRC',ROOT+'/out/anim'); S=3   # 640x360 -> 1920x1080 units
F=lambda n,px:ImageFont.truetype(f'{ROOT}/tex/fonts/{n}.ttf',px)
CARDS=[(97,150,[('One bottle.','serif',60,92),('One sunset.','serif',60,154)]),
       (588,640,[('Saffron · Neroli · Cedar','sans',38,960)]),
       (660,720,[('Saffron Dusk','serif',72,868),('Secret Alchemist','sans',34,934),('Unofficial concept ad','sans',26,988)])]
def layer(lines):
    """white text mask at 1920x1080 and its bounding box"""
    im=Image.new('L',(1920,1080)); d=ImageDraw.Draw(im)
    for t,n,px,y in lines: d.text((960,y),t,font=F(n,px),fill=255,anchor='mm')
    return im
MASKS=[(a,b,layer(l)) for a,b,l in CARDS]
# exact bottle mask from hero_mask.py: only the background dims on the end card
HERO=np.asarray(Image.open(ROOT+'/tex/hero_mask.png').getchannel('A').resize((640,360),Image.LANCZOS)).astype(float)[...,None]/255
def alpha(f,a,b): return min(K.seg(f,a-1,a+11), 1 if b==720 else 1-K.seg(f,b-12,b))
def rgb(h): return np.array([int(h[i:i+2],16) for i in(1,3,5)],float)
# preview tint only (shadow, middle, light); the real colour comes from the lights in Phase 3
PAL=[(1,'#050302','#7a4a22','#ffc27a'),(66,'#050302','#7a4a22','#ffc27a'),(98,'#1a1016','#a5683c','#ffe6b8'),(168,'#160c12','#96552e','#ffd9a0'),(252,'#170b10','#96502c','#ffd096'),
     (408,'#1b0d14','#a3553a','#ffc89a'),(516,'#1c0e18','#9c5444','#ffc4a0'),(564,'#130c22','#66477f','#ffb99a'),(720,'#0d0919','#523b70','#ffc0a4')]
def tint(im,f):
    P=np.array([[rgb(c) for c in p[1:]] for p in PAL]); F=[p[0] for p in PAL]; q=[[np.interp(f,F,P[:,i,c]) for c in range(3)] for i in range(3)]
    l=(im@[.2126,.7152,.0722]).clip(0,255); t=np.stack([np.interp(l,[10,98,190],[q[i][c] for i in range(3)]) for c in range(3)],-1)
    warm=((im[...,0]-im[...,2])/70).clip(0,1)[...,None]; return t*(1-warm)+(im*np.array([1.15,.82,.50])).clip(0,255)*warm,warm
def blur(a,s): return np.stack([gaussian_filter(a[...,c],s) for c in range(3)],-1)
def screen(a,b): return 255-(255-a)*(255-b.clip(0,255))/255
Y,X=np.mgrid[0:360,0:640]; VIG=(1-.30*(((X-320)/320)**2*.6+((Y-180)/180)**2*.4)**1.4)[...,None]
def glow(cx,cy,r,k,col): return np.exp(-(((X-cx/S)/(r*1.5))**2+((Y-cy/S)/r)**2))[...,None]*rgb(col)*k
def raw(f): return np.asarray(Image.open(f'{SRC}/{min(f,656):04d}.png').convert('RGB')).astype(float)
GROW=2*K.NR*K.scale(K.camera(324),K.neroli(324)[0])/(2*K.NR*K.scale(K.camera(323),K.neroli(323)[0]))
WHIP={466:3,467:7,468:13,469:13,470:8,471:4}
def frame(f,numbers=True):
    im=raw(f)
    if f in WHIP: im=uniform_filter1d(im,WHIP[f],axis=0,mode='nearest')              # drop: a little extra vertical streak
    im,warm=tint(im,f)
    if 325<=f<=328:                                                                   # flower to sun: the push carries on while the blossom turns into the sun
        z=GROW**(f-324); w,h=640/z,360/z; px,py=K.P/S; o=Image.open(f'{SRC}/0324.png').convert('RGB').resize((640,360),Image.BICUBIC,box=(px-px/z,py-py/z,px-px/z+w,py-py/z+h))
        a=1-K.bez((.4,0,.6,1),(f-324)/5); im=im*(1-a)+tint(np.asarray(o).astype(float),324)[0]*a
    b=im*warm; im=screen(im,(blur(b,7)*.45+blur(b,26)*.60))
    e=lambda a,m,c:float(K.bez((.4,0,.6,1),(f-a)/(m-a)) if f<m else 1-K.bez((.4,0,.6,1),(f-m)/(c-m))) if a<f<c else 0.
    k=e(60,80,112);  im=screen(im,np.exp(-((Y-180)/16.)**2)[...,None]*rgb('#ffb060')*.42*k+np.exp(-((Y-180)/60.)**2)[...,None]*rgb('#ff8c46')*.20*k) if k else im     # the line opens into a horizon
    k=e(312,325,346); im=screen(im,glow(*K.P,85,.50*k,'#ffa050')) if k else im          # /cam-light-leak, soft
    k=e(520,575,656); im=screen(im,glow(1240,540,130,.30*k,'#ff8c5a')) if k else im
    im=im*VIG
    if f>640: im=im*(1-.40*K.dim(f)*(1-HERO))*(1+.25*K.dim(f)*HERO)
    for a,b,m in MASKS:
        if a<=f<=b:
            k=np.asarray(m.resize((640,360),Image.LANCZOS)).astype(float)[...,None]/255*alpha(f,a,b); im=im*(1-k)+np.array([255,244,226])*k
    o=Image.fromarray(im.clip(0,255).astype('uint8'))
    return stamp(o,f) if numbers else o
def stamp(o,f):
        d=ImageDraw.Draw(o); t=f'{K.shot(f)}  f{f:03d}  {(f-1)/24:05.2f}s'; d.rectangle((4,342,4+d.textlength(t,font=F("sans",12))+8,357),fill=(0,0,0)); d.text((8,349),t,font=F('sans',12),fill=(255,220,120),anchor='lm')
        return o
def job(f):
    o=frame(f,False); return (np.asarray(o).astype(float)@[.2126,.7152,.0722]).astype('float32'),stamp(o,f)
if __name__=='__main__':
    for a,b,m in MASKS: print('text box px',m.getbbox(),'width',m.getbbox()[2]-m.getbbox()[0])
    if len(sys.argv)>1:
        fs=[int(x) for x in sys.argv[2].split(',')]; W=Image.new('RGB',(1280,360*((len(fs)+1)//2)))
        for i,f in enumerate(fs): W.paste(frame(f),(i%2*640,i//2*360))
        W.save(ROOT+'/out/z_post.png'); sys.exit()
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','640x360','-r','24','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',ROOT+'/out/phase2_animatic.mp4'],stdin=subprocess.PIPE)
    prev=None; luma=[]; diff=[0]; pool=Pool(4); done={}
    for f,(c,o) in enumerate(pool.imap(job,range(1,721),chunksize=6),1):
        luma.append(c.mean()); done[f]=o
        if prev is not None: diff.append(np.abs(c-prev).mean())
        prev=c; p.stdin.write(np.asarray(o).tobytes())
    pool.close(); pool.join(); p.stdin.close(); p.wait(); luma,diff=np.array(luma),np.array(diff); np.savez(ROOT+'/out/anim_stats.npz',luma=luma,diff=diff)
    print('frames below luma 8:',[i+1 for i in np.where(luma<8)[0]],'min %.1f at f%d'%(luma.min(),luma.argmin()+1))
    cuts={a for _,a,_ in K.SHOTS}; med=np.array([np.median(diff[max(0,i-4):i+5]) for i in range(720)])
    print('spikes outside cuts:',[(i+1,round(diff[i],1),round(med[i],1)) for i in range(720) if diff[i]>3*med[i]+1.5 and i+1 not in cuts])
    # contact sheet: one frame per second
    W=Image.new('RGB',(320*6,180*5))
    for i in range(30): W.paste(done[i*24+13].resize((320,180)),(i%6*320,i//6*180))
    W.save(ROOT+'/out/phase2_sheet.png')
    # 9:16 crop, one frame per shot
    C=Image.new('RGB',(203*10,360))
    for i,(n,a,b) in enumerate(K.SHOTS): C.paste(done[{'S3':240,'S4':310,'S5':380,'S6':440,'S7':505,'S10':700}.get(n,(a+b)//2)].crop((219,0,421,360)),(i*203,0))
    C.save(ROOT+'/out/phase2_9x16.png')
