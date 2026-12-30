"""joins the shots, adds text, the line-to-horizon change and the end-card dim, then encodes with the sound.
usage: movie_post.py WIDTH [still f,f,...]"""
import sys,os,subprocess,numpy as np
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter
from shots import seg,E1,E2; import path
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=int(sys.argv[1]); H=W*9//16; K=W/1920; D=f'{R}/out/movie/{W}'; SP=f'{R}/out/spray/v1_{W}'
F=lambda n,px:ImageFont.truetype(f'{R}/tex/fonts/{n}.ttf',px)
CARDS=[(73,126,[('One bottle.','serif',60,92),('One sunset.','serif',60,154)]),(545,612,[('Saffron \u00b7 Neroli \u00b7 Cedar','sans',38,960)]),(636,720,[('Saffron Dusk','serif',72,868),('Secret Alchemist','sans',34,934),('Unofficial concept ad','sans',26,988)])]
def layer(L):
    im=Image.new('L',(1920,1080)); d=ImageDraw.Draw(im)
    for t,n,px,y in L: d.text((960,y),t,font=F(n,px),fill=255,anchor='mm')
    return im
MASKS=[(a,b,layer(l)) for a,b,l in CARDS]; TXT=[(a,b,np.asarray(m.resize((W,H),Image.LANCZOS)).astype(float)[...,None]/255) for a,b,m in MASKS]
mp=f'{R}/tex/end_mask_{W}.png'; MASK=np.asarray(Image.open(mp).convert('L')).astype(float)[...,None]/255 if os.path.exists(mp) else None
Y,X=np.mgrid[0:H,0:W]; VIG=(1-.16*((((X-W/2)/(W/2))**2*.6+((Y-H/2)/(H/2))**2*.4)**1.5))[...,None]
HAZE=(np.array([26,15,31])/255*.52*(.42+1.05*np.exp(-(((X-W/2)/(W*.36))**2+((Y-H*.52)/(H*.50))**2)))[...,None]).clip(0,1)
def rd(p): return np.asarray(Image.open(p).convert('RGB')).astype(float)
def shot(f): return sum(rd(f'{D}/{n}/{f:04d}.png')*w for n,w in path.weights(f))      # one camera path, so only the light changes in the overlap
def frame(f):
    if f<49: im=rd(f'{D}/S1/{f:04d}.png')*(1-seg(f,40,49,(.4,0,.7,1)))      # everything but the line goes dark, so two bottles are never seen at once
    else: im=shot(f)
    if 49<=f<=64: im=im*seg(f,48,66,(.35,0,.4,1))
    if 34<=f<=72:                                                   # the lit glass edge runs out of the frame and becomes the horizon
        s=seg(f,34,51); half=(131+(360-131)*s)*W/640; y=(189.2-9.2*seg(f,45,54))*W/640; on=min(1,(f-33)/9)*(1-seg(f,53,72,(.4,0,.6,1))); e=1/(1+np.exp((np.abs(X-W/2+(0 if s>.99 else -1)*K)-half)/(7*K+22*K*s))); d=np.abs(Y-y+.5)
        if f>=49: e=e*(1-seg(f,48,60)*np.exp(-((X-W/2)/(75*K*1.4))**4))
        L=(np.exp(-(d/(2.0*K+.45))**2)*1.0+np.exp(-(d/(11*K))**2)*.30+np.exp(-(d/(46*K))**2)*.13)*e*on; im=255-(255-im)*(1-(L[...,None]*np.array([1,.80,.50])).clip(0,1))
    if f<=66: im=255-(255-im)*(1-HAZE*(1-seg(f,50,66)))                 # a breath of plum dusk instead of pure black, so no frame is empty (QC limit: mean luma 8)
    im=im*VIG
    if f>624 and MASK is not None: l=(im@np.array([.2126,.7152,.0722]))[...,None]/255; im=im*(1-.35*seg(f,625,664)*(1-MASK)*(1-.85*l.clip(0,1)**5))      # the sun keeps its glow
    for a,b,m in TXT:
        if a<=f<=b: al=min(seg(f,a-1,a+12,E2),1 if b==720 else 1-seg(f,b-12,b)); im=im*(1-m*al)+np.array([255,244,226])*m*al
    im=im+np.random.default_rng(f).normal(0,1.1,(H,W,1)); return im.clip(0,255).astype('uint8')
def job(f): o=frame(f); return f,o
if __name__=='__main__':
    for a,b,m in MASKS: q=m.getbbox(); print('text',a,b,'x',q[0],q[2],'inside 660-1260:',q[0]>=660 and q[2]<=1260)
    if len(sys.argv)>2:
        fs=[int(x) for x in sys.argv[2].split(',')]; c=4; w=480; S=Image.new('RGB',(c*w,270*((len(fs)+c-1)//c)))
        for i,f in enumerate(fs): m=Image.fromarray(frame(f)).resize((w,270)); ImageDraw.Draw(m).text((5,4),str(f),fill=(255,255,255)); S.paste(m,(i%c*w,i//c*270))
        S.save(f'{R}/out/movie/post_sheet.jpg',quality=90); sys.exit()
    out=f'{R}/out/movie/'+('saffron_dusk_30s_1080p.mp4' if W==1920 else 'saffron_dusk_preview.mp4'); p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','24','-i','-','-i',f'{R}/out/movie/sound.wav','-c:v','libx264','-crf','15','-preset','slow','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-t','30','-movflags','+faststart',out],stdin=subprocess.PIPE)
    prev=None; lum=[];dif=[0.]
    with Pool(4) as P:
        for f,o in P.imap(job,range(1,721),chunksize=6):
            p.stdin.write(o.tobytes()); g=o.astype(np.float32)@np.array([.2126,.7152,.0722],np.float32); lum.append(g.mean()); 
            if prev is not None: dif.append(np.abs(g-prev).mean())
            prev=g
    p.stdin.close(); p.wait(); lum,dif=np.array(lum),np.array(dif); cuts=set(); med=np.array([np.median(dif[max(0,i-4):i+5]) for i in range(720)])
    print('jumps anywhere in the film:',[(i+1,round(float(dif[i]),1),round(float(med[i]),1)) for i in range(720) if dif[i]>3*med[i]+1.2 and i+1 not in cuts]); print('mean luma per shot:',{n:round(float(lum[a-1:b].mean()),1) for n,a,b in(('S1',1,48),('S2',49,144),('S3',145,204),('S4',205,264),('S5',265,312),('S6',313,420),('S7',421,468),('S8',469,516),('S9',517,624),('S10',625,720))}); print('frames under luma 4:',[i+1 for i in np.where(lum<4)[0]])
