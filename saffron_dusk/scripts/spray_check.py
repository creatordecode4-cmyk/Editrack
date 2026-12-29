"""S6 checks. geometry: does anything touch the bottle, does the mist stay clear of the label, does the cap seat exactly. pictures: brightness targets, jumps."""
import sys,os,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import mist
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D=R+'/out/spray'
import spray
print('cap lift at 317, 334, 398, 414, 420:',[round(float(spray.cap(f)),6) for f in(317,334,398,414,420)],' actuator at 339, 343, 356, 362:',[round(float(spray.press(f)),4) for f in(339,343,356,362)])
top=lambda f:mist.ZN+(5.0-.4*spray.seg(f,313,420)+.17*-1)*36/100*9/16/2; print('cap fully out of frame:',[f for f in range(313,421) if .663+spray.cap(f)>top(f)][::len([1])][:1],'to',[f for f in range(313,421) if .663+spray.cap(f)>top(f)][-1])
near=0
for f in range(344,401):
    p=mist.position(f); on=(f>mist.BORN)&(f<mist.DIE); q=p[on]; near=max(near,int(((np.abs(q[:,0])<.214)&(q[:,1]<-.165)&(q[:,2]<.586)).sum()),)
print('visible droplets in front of the glass (most in any frame):',near)
h={'thread':.105,'petal':.085,'shaving':.09}
for n in spray.NOTE:
    a,b=spray.NOTE[n][:2]; c=[]
    for f in range(a,b+1):
        p,_=spray.note(n,f); dx=abs(p[0])-.214; dy=max(p[1]-.165,-.165-p[1]); dz=p[2]-.586; c.append((max(dx,dy) if dz<0 else np.hypot(max(dx,0),dz) if dy<0 else max(dx,dy,dz),f))
    print(n,'closest centre-to-glass distance',tuple(np.round(min(c),3)),'half length',h[n])
for v in(1,2):
    d=f'{D}/v{v}_640'; fr=[f for f in range(313,421) if os.path.exists(f'{d}/{f:04d}.png')]
    if not fr: continue
    I=[np.asarray(Image.open(f'{d}/{f:04d}.png').convert('RGB')).astype(np.float32)@np.float32([.2126,.7152,.0722]) for f in fr]; bg=np.ones(I[0].shape,bool); bg[70:300,300:]=False; bg[:240,200:380]=False
    T=[(f,i) for f,i in zip(fr,I) if 346<=f<=370]
    if T: print('version',v,'background mean luma 346-370:',round(max(i[bg].mean() for _,i in T),1),'brightest droplet, lowest over those frames:',round(min(i[70:260,300:].max() for _,i in T)))
    dd=[float(np.abs(a-b).mean()) for a,b in zip(I,I[1:])]; j=[fr[k+1] for k in range(1,len(dd)-1) if dd[k]>2.5*max(dd[k-1],dd[k+1])+.6]; print('  single-frame jumps:',j,' mean luma',round(I[0].mean(),1),'to',round(I[-1].mean(),1),' frames',len(fr))
