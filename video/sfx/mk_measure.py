import sys,json,glob,os,numpy as np,soundfile as sf
D=sys.argv[1]; items=json.load(open(D+'/items2.json'))
out={}
for p in sorted(glob.glob(D+'/wav/*.wav'),key=lambda x:int(os.path.basename(x)[:-4])):
    i=os.path.basename(p)[:-4]
    try: y,sr=sf.read(p)
    except Exception as e: continue
    if y.ndim>1: y=y.mean(1)
    if len(y)<200: continue
    e=np.abs(y); pk=e.max()
    # envelope 5 ms, count separate events (gaps > 60 ms below 6% of peak)
    w=int(0.005*sr); env=np.convolve(e,np.ones(w)/w,'same'); act=env>0.06*env.max()
    idx=np.where(act)[0]; ev=[]
    if len(idx):
        s=idx[0]; prev=idx[0]
        for j in idx[1:]:
            if j-prev>int(0.06*sr): ev.append((s,prev)); s=j
            prev=j
        ev.append((s,prev))
    s0,e0=max(ev,key=lambda x:env[x[0]:x[1]+1].max())
    seg=y[s0:e0+1]; 
    if len(seg)<64: seg=y[s0:s0+2048]
    S=np.abs(np.fft.rfft(seg*np.hanning(len(seg))));f=np.fft.rfftfreq(len(seg),1/sr)
    cen=(S*f).sum()/S.sum(); lowshare=(S[f<200]**2).sum()/(S**2).sum()
    pkpos=s0+np.argmax(e[s0:e0+1])
    out[i]=dict(t=items.get(i,['?'])[0],dur=round(len(y)/sr,2),n=len(ev),ev_ms=round((e0-s0)/sr*1000),att_ms=round((pkpos-s0)/sr*1000),cen=round(cen),low=round(float(lowshare),2),pk=round(float(20*np.log10(pk+1e-9)),1),sr=sr)
json.dump(out,open(D+'/measure.json','w'))
for i,o in out.items(): print(f"{i:5s} n={o['n']:2d} dur={o['dur']:5.2f} ev={o['ev_ms']:5d}ms att={o['att_ms']:4d}ms cen={o['cen']:5d} low={o['low']:.2f} pk={o['pk']:5.1f}  {o['t']}")
