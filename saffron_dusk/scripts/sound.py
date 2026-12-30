"""Preview sound, frame-locked to the fix brief's cue table. Two real CC0 recordings (perfume spray, wood crack; see LICENSES.md); the rest is built here from filtered noise, resonances and soft pads.
Own recordings (Mixkit): put them in tex/mixkit/ named after the cue and they replace the built sound, onset on the cue frame:
tick chime click spray cap crack pieces splash whoosh1-5 (a whoosh peaks where the camera is fastest) water (looped bed). wav or mp3. NOMIX=1 ignores them.
usage: [LUFS=-14] [CEIL=-2.5] [CRACK=-6] sound.py -> out/movie/sound.wav + stems + cue_sheet.txt"""
import numpy as np,os,sys,glob,subprocess
from scipy.signal import butter,sosfilt,sosfiltfilt,fftconvolve,resample_poly
from scipy.io import wavfile
SR=48000; FPS=24; N=int(30*SR); R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); O=os.environ.get('SNDOUT',R+'/out/movie'); MD=os.environ.get('MIXDIR',R+'/tex/mixkit'); g=np.random.default_rng(613); T=lambda f:int(round((f-1)/FPS*SR)); db=lambda x:10**(x/20)
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,min(hi,SR*.49)],'bandpass',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'lowpass',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'highpass',fs=SR,output='sos'),x)
def noise(s): return g.normal(0,1,int(s*SR))
def env(n,a,d): t=np.arange(n)/SR; return (1-np.exp(-t/a))*np.exp(-t/d)
def modes(s,fr,am,dc): t=np.arange(int(s*SR))/SR; return sum(a*np.exp(-t/d)*np.sin(2*np.pi*f*t+g.uniform(0,6.28)) for f,a,d in zip(fr,am,dc))
def norm(x): return x/np.abs(x).max()
def curve(pts):                                                      # piecewise level over the film, in frames
    f,v=zip(*pts); y=np.interp(np.arange(N)/SR*FPS+1,f,v); k=int(.12*SR); return np.convolve(np.pad(y,k,'edge'),np.ones(k)/k,'same')[k:-k]
MK={}
def mk(name,sec=9.,hit=True):
    """a recording from tex/mixkit: stereo, cut to its first real attack, soft end; None if there is no file"""
    fs=[] if os.environ.get('NOMIX') else sorted(glob.glob(f'{MD}/{name}.*'))
    if not fs: return None
    x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',fs[0],'-f','f32le','-ac','2','-ar',str(SR),'-'],stdout=subprocess.PIPE,check=True).stdout,np.float32).reshape(-1,2).astype(float); a=np.abs(x).max(1); assert a.max()>1e-4,name+' is silent'
    if hit: i=int(np.argmax(a>.25*a.max())); x=x[max(0,i-int(.002*SR)):]
    x=x[:int(sec*SR)].copy(); k=min(len(x)//3,int(.12*SR)); x[-k:]*=np.linspace(1,0,k)[:,None]; x[:48]*=np.linspace(0,1,48)[:,None]; MK[name]=os.path.basename(fs[0]); return x
def use(name,x,sec=9.): r=mk(name,sec); return x if r is None else r
S={k:np.zeros((N,2)) for k in('music','water','air','hits')}; CUES=[]
def put(st,x,f,level,pan=0.,name='',key=None,src=None):
    src='Mixkit: '+MK[key] if key in MK else src
    if st=='hits' and 'crack' not in name: level-=4.5
    x=norm(x) if x.ndim==1 else x/np.abs(x).max(); i=T(f); n=min(len(x),N-i); s=np.stack([x*min(1,1-pan),x*min(1,1+pan)],1) if x.ndim==1 else x; S[st][i:i+n]+=s[:n]*db(level); CUES.append((f,name,st,level,src or 'built in code'))
def room(sec,dark,pre=.012):
    n=int(sec*SR); t=np.arange(n)/SR; r=np.stack([lp(g.normal(0,1,n),dark)*np.exp(-t/(sec/5)) for _ in(0,1)],1); r=np.r_[np.zeros((int(pre*SR),2)),r]; return r/np.sqrt((r**2).sum(0))
HALL,SMALL=room(3.2,3800),room(.7,6000,.004)
def wet(x,ir,k): x=x if x.ndim==2 else np.stack([x,x],1); w=np.stack([fftconvolve(x[:,c],ir[:,c]) for c in(0,1)],1); w[:len(x)]*=1; o=w*k; o[:len(x)]+=x; return o
def strings(notes,sec,bright,seed):
    """many slightly out-of-tune bowed voices with slow wander, breathy noise on top"""
    q=np.random.default_rng(seed); n=int(sec*SR); t=np.arange(n)/SR; out=np.zeros((n,2))
    for f0 in notes:
        for v in range(6):
            dr=np.interp(t,np.arange(0,sec+1,.7),q.normal(0,.0022,int(sec/.7)+3)[:len(np.arange(0,sec+1,.7))]); ph=2*np.pi*np.cumsum(f0*(1+q.normal(0,.0016)+dr+.0016*np.sin(2*np.pi*q.uniform(4.3,5.6)*t+q.uniform(0,6))))/SR; x=sum(np.sin(k*ph+q.uniform(0,6))*k**-1.35*np.exp(-k*f0/bright) for k in range(1,14)); a=.75+.25*np.sin(2*np.pi*q.uniform(.07,.16)*t+q.uniform(0,6)); p=q.uniform(.2,.8); out+=np.stack([x*a*(1-p),x*a*p],1)
    return out
M=lambda m:440*2**((m-69)/12)
def pad(notes,a,b,level,bright,fin,fout,name,seed):
    sec=(b-a)/FPS; x=strings([M(m) for m in notes],sec,bright,seed); n=len(x); t=np.arange(n)/SR; e=np.clip(t/fin,0,1)**1.4*np.clip((sec-t)/fout,0,1)**1.4; put('music',wet(x*e[:,None],HALL,.55),a,level,name=name)
# ---- beds
t=np.arange(N)/SR; hum=lp(g.normal(0,1,N),95,4); hum=norm(hum)+.35*np.sin(2*np.pi*55*t+.6*np.sin(2*np.pi*.11*t)); S['air']+=np.stack([hum,np.roll(hum,900)],1)*curve([(1,.0),(10,.16),(44,.15),(80,.05),(300,.04),(318,.12),(400,.10),(420,.05),(468,.02),(516,.008),(560,.03),(700,.0),(720,0)])[:,None]
w=np.zeros((N,2))
for c in(0,1):
    x=g.normal(0,1,N); lap=sum(np.clip(np.sin(2*np.pi*r*t+p+c*.7),0,1)**3 for r,p in((.23,.4),(.31,2.2),(.17,4.))); w[:,c]=.55*lp(x,420)+.32*bp(x,350,1500)*(.35+lap)+.07*bp(g.normal(0,1,N),1800,5200)*lap
wr=mk('water',60,False)
if wr is not None:                                                   # loop the recording with one-second crossfades
    k=SR; body=wr[:-k].copy(); assert len(body)>2*k,'water file is too short'; u=np.linspace(0,1,k)[:,None]; body[:k]=body[:k]*np.sqrt(u)+wr[-k:]*np.sqrt(1-u); w=np.tile(body,(N//len(body)+1,1))[:N]
S['water']+=w/np.abs(w).max()*curve([(1,0),(47,0),(62,.42),(130,.40),(144,.26),(204,.20),(264,.20),(300,.10),(316,.02),(410,.02),(421,.20),(468,.16),(490,.055),(516,.05),(545,.30),(640,.26),(700,.05),(716,0)])[:,None]
CUES+=[(1,'low hum','air',-16,'built in code'),(49,'water bed','water',-8,'Mixkit: '+MK['water'] if 'water' in MK else 'built in code')]
# ---- music: D minor to F to a warm open D; one family of soft strings
pad([38,50,57,62],46,150,-13,900,1.6,1.2,'soft pad enters with the horizon',1)
pad([41,53,60,65,69],138,214,-13,1500,.55,1.1,'warm string note (saffron)',2); pad([65],144,206,-19,2600,.25,1.0,'solo string line',3)
pad([43,55,62,67,71],203,280,-14,1300,.8,1.3,'neroli chord',4); pad([57,64],262,320,-21,800,.8,1.2,'pad thins to two notes',5)
pad([38,45],312,424,-19,420,1.2,.9,'low drone under the spray',6)
pad([34,46,53,58,62],517,640,-12,1500,1.7,1.6,'pad returns (hero)',7); pad([38,50,57,62,66,69],618,720,-11,1500,.9,1.9,'last chord, rings out',8)
# ---- hits
def glass(sec,base,bright=1.): r=np.array([1,2.32,4.25,6.63,9.38]); return modes(sec,base*r,np.array([1,.55,.38,.2,.1])*bright**np.arange(5),np.array([.9,.5,.28,.15,.08])*sec*.45)
def tick(sec=.02,lo=1500,hi=9000): n=noise(sec); return bp(n,lo,hi)*env(len(n),.0002,sec/6)
x=glass(1.1,1650,.8)*.55; x[:len(tk:=tick(.03))]+=norm(tk)*.5; put('hits',wet(use('tick',x,2),HALL,.35),24,-21,.05,'glass tick','tick')
def swell(sec,lo,hi,peak): n=noise(sec); u=np.linspace(0,1,len(n)); e=np.where(u<peak,(u/peak)**2.2,np.exp(-(u-peak)/(1-peak)*5)); return bp(n,lo,hi)*e
put('hits',np.stack([swell(1.5,180,1400,.55),swell(1.5,180,1400,.55)],1),36,-20,name='air swell: line opens into the horizon')
# air of the camera flights: each one peaks where the camera is fastest and leans the way it moves
for j,(a,b,lo,hi,l,p,n) in enumerate(((118,160,140,1000,-22,-.25,'dive to the saffron'),(186,232,200,1500,-25,.25,'glide past the bottle to the neroli'),(250,278,180,1300,-26,-.2,'glide back to the bottle'),(298,326,90,600,-22,0,'pull back into the dark'),(410,436,160,1100,-25,.15,'pull back into the light'))):
    d=(b-a)/FPS+.5; x=swell(d,lo,hi,.5*(b-a)/FPS/d); u=np.linspace(-1,1,len(x))*p; x=np.stack([x*(1-u),x*(1+u)],1); wh=mk(f'whoosh{j+1}',4,False)
    if wh is not None: e=np.convolve((wh**2).sum(1),np.ones(2400)/2400,'same'); a=max(1,(a+b)/2-e.argmax()/SR*FPS); x=lp(wh.T,5000).T
    put('hits',x,a,l,name='air: '+n,key=f'whoosh{j+1}')
x=bp(noise(.35),900,5200)*env(int(.35*SR),.05,.08); put('hits',x,184,-34,-.05,'thread settles (paper-dry)')
ch=mk('chime',4)
if ch is not None: put('hits',wet(ch,HALL,.4),236,-20,.12,'airy chime','chime')
else:
  for k,(f,m,l) in enumerate(((236,86,-22),(238.5,90,-25),(241,93,-27),(245,98,-30))): put('hits',wet(modes(2.6,M(m)*np.array([1,2.005,2.76,5.40]),[1,.22,.30,.12],[.75,.4,.35,.10])*np.r_[np.linspace(0,1,150),np.ones(int(2.6*SR)-150)],HALL,.7),f,l,.12,'airy chime, note %d'%(k+1))
x=lp(noise(.25),700)*env(int(.25*SR),.004,.045); put('hits',x,236,-27,.08,'petals touch the rock')
x=np.r_[bp(noise(.42),2200,8200)*np.linspace(0,1,int(.42*SR))**1.5]; x=np.r_[x,np.zeros(int(1.1*SR))]; gl=glass(1.1,980,.7); x[int(.40*SR):int(.40*SR)+len(gl)]+=gl*.55*np.abs(x).max(); put('hits',wet(x,SMALL,.3),317,-23,0,'soft glass lift (cap)')
def click(lo,hi,body,sec=.12): a=tick(.012,lo,hi); x=np.zeros(int(sec*SR)); x[:len(a)]+=norm(a); m=modes(sec,body,[.6,.35,.2],[.012,.008,.005]); return x+m
x=np.r_[click(1800,9000,[620,1450,2900],.09),click(2400,10000,[880,1900,3600],.09)*.6]; put('hits',wet(use('click',x,.3),SMALL,.12),340,-15,.0,'actuator click','click')
# atomizer: a real perfume spray at true speed, then the same recording slowed and stretched into the airy tail to 400
def rec(i,a,b): sr,x=wavfile.read(f'{R}/tex/cc0/snd/{i}.wav'); x=x[int(a*sr):int(b*sr)]/32768.; k=int(.003*sr); x[:k]*=np.linspace(0,1,k); x[-k*4:]*=np.linspace(1,0,k*4); return norm(x)
jet=rec(734602,.70,1.02); src=np.r_[rec(734602,.29,.41),rec(734602,.80,.93)]; slow=np.interp(np.arange(0,len(src)-1,.55),np.arange(len(src)),src); n=int(2.6*SR); u=np.arange(n)/SR; tail=np.zeros((n,2)); L=int(.09*SR); win=np.hanning(L)
for c in(0,1):
    for k in range(0,n-L,L//4): q=g.integers(0,len(slow)-L); z=slow[q:q+L]; tail[k:k+L,c]+=z/np.sqrt((z**2).mean())*win
    tail[:,c]=lp(tail[:,c],6500)
tail*=(np.clip((u-.06)/.30,0,1)*np.exp(-np.clip(u-.30,0,9)/.62)*np.clip((2.38-u)/.5,0,1)*(1+.2*np.sin(2*np.pi*(2.1-.4*u)*u)))[:,None]; s=tail*.052; pan=.5+.25*np.clip(np.arange(len(jet))/SR/.3,0,1); sp=mk('spray',.9)
if sp is None: s[:len(jet)]+=np.stack([jet*(1-pan),jet*pan],1)*1.6
else: sp=sp/np.abs(sp).max(); s[:len(sp)]+=sp*.8
put('hits',wet(s,SMALL,.10),343-.9,-9.5,name='real perfume spray, slowed tail to 400',key='spray',src='CC0: Freesound 734602')
x=np.r_[click(900,6000,[310,720,1650],.2)]; x=x+norm(lp(noise(.2),500)*env(int(.2*SR),.002,.03))*.5; put('hits',wet(use('cap',x,.5),SMALL,.18),414,-14,0,'cap click','cap')
put('hits',swell(.62,220,1700,.93),421,-24,.22,'cedar falls')
# wood crack: dry, no hall. thud + fibre snaps + splitting tail
def crack():
    n=int(1.3*SR); x=np.zeros(n); u=np.arange(n)/SR; th=np.sin(2*np.pi*(62*u+40*.035*(1-np.exp(-u/.035))))*np.exp(-u/.10); x+=np.tanh(1.7*th)*.75+modes(1.3,[172,318,545,910,1480],[.7,.6,.45,.3,.2],[.07,.05,.035,.022,.014])*.55
    sn=norm(bp(noise(.05),700,9500)*env(int(.05*SR),.0002,.009)); x[:len(sn)]+=sn*1.15
    for k in range(26): i=int(SR*(.012+g.exponential(.10))); d=g.uniform(.004,.016); s=bp(noise(.06),g.uniform(500,1800),g.uniform(3500,9000))*env(int(.06*SR),.0002,d); a=g.uniform(.12,.55)*np.exp(-i/SR/.22); j=min(len(s),n-i); x[i:i+j]+=norm(s)[:j]*a*(1 if j>0 else 0)
    return x
x=crack()*.62; w=rec(183453,.045,.40); q=int(np.argmax(np.abs(w)>.5)); w=w[max(0,q-60):]; x[:len(w)]+=w*np.abs(crack()).max()*.9; put('hits',wet(use('crack',x,1.4),SMALL,.10),434,float(os.environ.get('CRACK',-1.)),.16,'dry wood crack: loudest hit','crack','CC0: Freesound 183453 + built thud')
pc=mk('pieces',2.5)
if pc is not None: put('hits',pc,441.6,-12,.2,'wood pieces land','pieces')
for f,l,p in () if pc is not None else ((441.6,-19,.18),(444.1,-16,.22),(448.3,-12,.26),(453.4,-20,.24)): x=modes(.3,np.array([205,390,640,1100])*g.uniform(.9,1.1),[1,.7,.4,.25],[.035,.025,.016,.01])+norm(bp(noise(.3),600,4500)*env(int(.3*SR),.0004,.012))*.5; put('hits',x,f,l,p,'wood piece lands')
for k in range(15): f=441+g.gamma(2.,4.2); x=modes(.09,[g.uniform(1100,2600),g.uniform(2800,5200)],[1,.6],[.007,.004])+norm(tick(.09,1500,8000))*.4; put('hits',x,f,g.uniform(-33,-26),g.uniform(-.1,.45),'chip')
x=np.concatenate([norm(bp(noise(.10),500,2400)*env(int(.10*SR),.003,.02))]); put('hits',wet(use('splash',x,1.2),SMALL,.4),452,-30,.3,'chip drops in the water','splash')
put('hits',np.stack([swell(1.6,160,900,.7)]*2,1),500,-30,name='breath before the pad returns')
for k,(m,l) in enumerate(((74,-22),(81,-25),(86,-29))): put('hits',wet(modes(3.2,M(m)*np.array([1,2.004,2.76,5.4]),[1,.22,.25,.1],[1.0,.5,.4,.1])*np.r_[np.linspace(0,1,200),np.ones(int(3.2*SR)-200)],HALL,.8),636+k*2.5,l,-.05+.05*k,'ring-out note %d'%(k+1))
# ---- mix: silence valley, gentle bus, true-peak limiter
val=curve([(1,1),(464,1),(476,.10),(508,.10),(517,1),(720,1)])[:,None]; S['music']*=val; S['air']*=val
S['music']=hp(S['music'].T,45).T; mix=sum(S.values()); fade=np.interp(np.arange(N)/SR*FPS+1,[1,3,700,720.5],[0,1,1,0])[:,None]; mix*=fade; os.makedirs(O,exist_ok=True)
def lufs(x):                                                          # ITU-R BS.1770 gated loudness at 48 kHz
    from scipy.signal import lfilter
    y=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x,axis=0); y=lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y,axis=0); b=int(.4*SR); p=np.array([(y[i:i+b]**2).mean(0).sum() for i in range(0,len(y)-b,b//4)]); l=-.691+10*np.log10(p+1e-12); k=p[l>-70]; r=-.691+10*np.log10(k.mean())-10; k=p[(l>-70)&(l>r)]; return -.691+10*np.log10(k.mean())
tp=lambda x:20*np.log10(np.abs(resample_poly(x,4,1,axis=0)).max())
def limit(x,ceil):
    pk=np.abs(resample_poly(x,4,1,axis=0)).max(1).reshape(-1,4).max(1); from scipy.ndimage import minimum_filter1d as mf,uniform_filter1d as uf
    w=int(.004*SR); gr=np.minimum(1,db(ceil)/np.maximum(pk,1e-9)); gr=uf(mf(gr,2*w+1),w); return x*gr[:,None],gr
target=float(os.environ.get('LUFS',-18.5)); CE=float(os.environ.get('CEIL',-2.)); G=db(target-lufs(mix)); 
for _ in range(6): y,gr=limit(mix*G,CE); G*=db(target-lufs(y))
y,gr=limit(mix*G,CE)
wavfile.write(O+'/sound.wav',SR,(y*32767).astype('int16'))
for k,v in S.items(): wavfile.write(f'{O}/stem_{k}.wav',SR,(np.clip(v*fade*G,-1,1)*32767).astype('int16'))
open(O+'/cue_sheet.txt','w').write('frame   time     level     sound | source\n'+'\n'.join(f'f{c[0]:6.1f}  {(c[0]-1)/24:6.2f}s  {c[3]:6.1f} dB  {c[1]} | {c[4]}' for c in sorted(CUES,key=lambda c:c[0])))
r=lambda a,b:20*np.log10(np.sqrt((y[T(a):T(b)]**2).mean())+1e-9); p=lambda a,b:20*np.log10(np.abs(y[T(a):T(b)]).max()+1e-9)
print('LUFS %.1f  true peak %.1f dBTP  limiter max %.1f dB at f%.0f'%(lufs(y),tp(y),-20*np.log10(gr.min()),gr.argmin()/SR*24+1)); print('peaks: tick %.1f chime %.1f click %.1f spray %.1f cap %.1f CRACK %.1f ring %.1f'%(p(24,27),p(236,250),p(340,343),p(343,350),p(414,418),p(434,440),p(636,650)))
print('rms: opening %.1f world %.1f saffron %.1f spray tail %.1f silence(480-508) %.1f hero %.1f'%(r(5,40),r(80,120),r(160,200),r(360,395),r(480,508),r(560,620)))
