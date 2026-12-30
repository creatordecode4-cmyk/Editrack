"""Quality check on a finished MP4:  python scripts/qc.py FILE.mp4 OUTDIR
format, black frames (mean luma < 8/255), flicker plot and spikes, loudness, label crops + OCR, contact sheet (one frame per second), one 9:16 crop per shot.
BVH overlap and 'the bottle never moves' are checked on the scenes themselves by check_film.py."""
import sys,os,json,re,subprocess,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
from PIL import Image,ImageDraw,ImageFont
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); V,O=sys.argv[1:3]; os.makedirs(O,exist_ok=True); run=lambda *a,**k:subprocess.run(a,stdout=subprocess.PIPE,stderr=subprocess.PIPE,**k)
SHOT=[('S1',1,48),('S2',49,141),('S3',142,197),('S4',198,264),('S5',265,310),('S6',311,419),('S7+S8',420,517),('S9',518,624),('S10',625,720)]
i=json.loads(run('ffprobe','-v','error','-count_packets','-show_streams','-of','json',V).stdout); v=[s for s in i['streams'] if s['codec_type']=='video'][0]; a=[s for s in i['streams'] if s['codec_type']=='audio']; W,H=v['width'],v['height']
rep=[f"file: {os.path.basename(V)}",f"video: {v['codec_name']} {v['pix_fmt']} {W}x{H} {v['r_frame_rate']} fps, {v['nb_read_packets']} frames, {float(v['duration']):.2f} s; audio: {a[0]['codec_name']+' '+a[0]['sample_rate']+' Hz' if a else 'NONE'}"]
raw=run('ffmpeg','-v','error','-i',V,'-vf','scale=320:180','-f','rawvideo','-pix_fmt','rgb24','-').stdout; F=np.frombuffer(raw,np.uint8).reshape(-1,180,320,3).astype(np.float32); Y=F@np.array([.2126,.7152,.0722],np.float32); lum=Y.mean((1,2)); dif=np.r_[0,np.abs(np.diff(Y,axis=0)).mean((1,2))]
n=len(lum); dk=[k+1 for k in range(n) if lum[k]<8]; rep.append(f'frames with mean luma below 8/255: {len(dk)} -> {dk}')
med=np.array([np.median(dif[max(1,k-6):k+7]) for k in range(n)]); sp=[(k+1,round(float(dif[k]),2),round(float(med[k]),2)) for k in range(1,n) if dif[k]>2.2*med[k]+.5]; rep.append(f'frame-to-frame spikes (frame, change, usual change around it): {sp}')
wob=np.abs(lum[1:-1]-(lum[:-2]+lum[2:])/2); rep.append(f'brightness wobble of single frames: median {np.median(wob):.3f}, largest {wob.max():.2f} at frame {wob.argmax()+2} (of 255)')
rep+= [f'{s}: mean luma {lum[p-1:q].mean():.1f}, darkest frame {lum[p-1:q].min():.1f}' for s,p,q in SHOT]
fig,ax=plt.subplots(2,1,figsize=(14,6),sharex=True); x=np.arange(1,n+1); ax[0].plot(x,lum,lw=1); ax[0].axhline(8,color='r',lw=.8); ax[0].set_ylabel('mean luma /255'); ax[1].plot(x,dif,lw=1); ax[1].set_ylabel('change to previous frame'); ax[1].set_xlabel('frame')
for z in ax: [z.axvline(p,color='k',lw=.4,ls=':') for _,p,_ in SHOT]; z.set_xlim(1,n)
[ax[0].text(p+2,lum.max()*.96,s,fontsize=8) for s,p,_ in SHOT]; plt.tight_layout(); plt.savefig(f'{O}/flicker_plot.png',dpi=110)
if a:
    t=run('ffmpeg','-hide_banner','-i',V,'-af','loudnorm=print_format=json','-vn','-f','null','-').stderr.decode(); q=json.loads(t[t.rindex('{'):t.rindex('}')+1]); rep.append(f"sound on the MP4: {q['input_i']} LUFS, true peak {q['input_tp']} dBTP")
def grab(f): p=f'{O}/f{f:04d}.png'; run('ffmpeg','-v','error','-y','-ss',f'{(f-1)/24+.004:.4f}','-i',V,'-frames:v','1',p); return p
secs=[1+24*k for k in range(30)]; mids={s:(p+q)//2 for s,p,q in SHOT}; mids.update({'S1':32,'S6':352,'S7+S8':470,'S10':700}); lab=[32,95,245,290,466,600,700]
with TP(4) as P: got=dict(zip(sorted({*secs,*mids.values(),*lab}),P.map(grab,sorted({*secs,*mids.values(),*lab}))))
ft=lambda z:ImageFont.truetype(f'{R}/tex/fonts/sans.ttf',z); C=Image.new('RGB',(6*480,5*(270+30)),(18,16,20)); d=ImageDraw.Draw(C)
for k,f in enumerate(secs): x,y=k%6*480,k//6*300; C.paste(Image.open(got[f]).convert('RGB').resize((480,270),Image.LANCZOS),(x,y)); d.text((x+8,y+273),f'{(f-1)/24:.0f} s   frame {f}   '+next(s for s,p,q in SHOT if p<=f<=q),font=ft(18),fill=(235,225,205))
C.save(f'{O}/contact_sheet.jpg',quality=92)
w=H*9//16; T=Image.new('RGB',(9*300,533+30),(18,16,20)); d=ImageDraw.Draw(T); os.makedirs(f'{O}/crop_9x16',exist_ok=True)
for k,(s,f) in enumerate(mids.items()): c=Image.open(got[f]).convert('RGB').crop(((W-w)//2,0,(W+w)//2,H)); c.save(f'{O}/crop_9x16/{s}.jpg',quality=92); T.paste(c.resize((298,530),Image.LANCZOS),(k*300,0)); d.text((k*300+8,535),f'{s}  frame {f}',font=ft(18),fill=(235,225,205))
T.save(f'{O}/crops_9x16.jpg',quality=92)
from PIL import ImageOps
def ocr(f):
    im=Image.open(got[f]).convert('L').crop((int(W*.25),int(H*.1),int(W*.75),H)); best=''
    for z in(1,2,3):
        for inv in(0,1):
            g=ImageOps.autocontrast(im.resize((im.width*z,im.height*z),Image.LANCZOS)); g=ImageOps.invert(g) if inv else g; b=f'{O}/_o{f}_{z}{inv}.png'; g.save(b); r=run('tesseract',b,'-','--psm','11',env=dict(os.environ,OMP_THREAD_LIMIT='1')).stdout.decode(); os.remove(b); best+=' '+re.sub(r'\s+',' ',r)
    return f,{k:bool(re.search(p,best,re.I)) for k,p in(('SECRET','SECRET'),('ALCHEMIST','ALCHEMIST'),('CLEAN PERFUMERY',r'CLEAN\s*PERFUMERY'),('Saffron','Saffron'),('Dusk','Dusk'),('Parfum','Parfum'),('50ml',r'50\s*ml'))}
with TP(4) as P: rep+= [f'label OCR frame {f}: '+', '.join(k+(' ok' if q else ' -') for k,q in r.items()) for f,r in P.map(ocr,lab)]
for f in got: 
    if f not in lab: os.remove(got[f])
open(f'{O}/qc_numbers.txt','w').write('\n'.join(rep)); print('\n'.join(rep))
