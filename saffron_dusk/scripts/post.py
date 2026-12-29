"""Animatic post: text layer, end-card hold and dim, burned-in frame numbers, encode, checks. usage: post.py [still f,f,...]"""
import sys,os,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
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
def frame(f,numbers=True):
    im=np.asarray(Image.open(f'{SRC}/{min(f,656):04d}.png').convert('RGB')).astype(float)
    if f>640: im=im*(1-.40*K.dim(f)*(1-HERO))*(1+.35*K.dim(f)*HERO)
    for a,b,m in MASKS:
        if a<=f<=b:
            k=np.asarray(m.resize((640,360),Image.LANCZOS)).astype(float)[...,None]/255*alpha(f,a,b); im=im*(1-k)+np.array([255,244,226])*k
    o=Image.fromarray(im.clip(0,255).astype('uint8'))
    if numbers:
        d=ImageDraw.Draw(o); t=f'{K.shot(f)}  f{f:03d}  {(f-1)/24:05.2f}s'; d.rectangle((4,342,4+d.textlength(t,font=F("sans",12))+8,357),fill=(0,0,0)); d.text((8,349),t,font=F('sans',12),fill=(255,220,120),anchor='lm')
    return o
if __name__=='__main__':
    for a,b,m in MASKS: print('text box px',m.getbbox(),'width',m.getbbox()[2]-m.getbbox()[0])
    if len(sys.argv)>1:
        fs=[int(x) for x in sys.argv[2].split(',')]; W=Image.new('RGB',(1280,360*((len(fs)+1)//2)))
        for i,f in enumerate(fs): W.paste(frame(f),(i%2*640,i//2*360))
        W.save(ROOT+'/out/z_post.png'); sys.exit()
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','640x360','-r','24','-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',ROOT+'/out/phase2_animatic.mp4'],stdin=subprocess.PIPE)
    prev=None; luma=[]; diff=[0]
    for f in range(1,721):
        c=np.asarray(frame(f,False)).astype(float)@[.2126,.7152,.0722]; luma.append(c.mean())
        if prev is not None: diff.append(np.abs(c-prev).mean())
        prev=c; p.stdin.write(np.asarray(frame(f)).tobytes())
    p.stdin.close(); p.wait(); luma,diff=np.array(luma),np.array(diff); np.savez(ROOT+'/out/anim_stats.npz',luma=luma,diff=diff)
    print('frames below luma 8:',[i+1 for i in np.where(luma<8)[0]],'min %.1f at f%d'%(luma.min(),luma.argmin()+1))
    cuts={a for _,a,_ in K.SHOTS}; med=np.array([np.median(diff[max(0,i-4):i+5]) for i in range(720)])
    print('spikes outside cuts:',[(i+1,round(diff[i],1),round(med[i],1)) for i in range(720) if diff[i]>3*med[i]+1.5 and i+1 not in cuts])
    # contact sheet: one frame per second
    W=Image.new('RGB',(320*6,180*5))
    for i in range(30): W.paste(frame(i*24+13).resize((320,180)),(i%6*320,i//6*180))
    W.save(ROOT+'/out/phase2_sheet.png')
    # 9:16 crop, one frame per shot
    C=Image.new('RGB',(203*10,360))
    for i,(n,a,b) in enumerate(K.SHOTS): C.paste(frame({'S3':240,'S4':310,'S5':380,'S6':440,'S7':505,'S10':700}.get(n,(a+b)//2)).crop((219,0,421,360)),(i*203,0))
    C.save(ROOT+'/out/phase2_9x16.png')
