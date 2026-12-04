import numpy as np, json
G=np.load('sfx/grid.npy')            # (N,6,12): change from frame i to i+1
S=json.load(open('sfx/scenes.json'))
N=G.shape[0]
TR=np.zeros(N+1,bool)                # transition windows
for sc in S[1:]:
    if sc['type']=='Face' or (sc['k']>0 and S[sc['k']-1]['type']=='Face'):
        TR[max(0,sc['start']-1):sc['start']+3]=True
    else:
        TR[max(0,sc['start']-1):sc['start']+12]=True
FACE=np.zeros(N+1,bool)
for sc in S:
    if sc['type']=='Face': FACE[sc['start']:sc['end']]=True
HI,LO,QUIET=2.6,1.3,3
onsets=[]  # (frame, row, col, peak)
for r in range(6):
    for c in range(12):
        g=G[:,r,c]
        for i in range(QUIET,N-6):
            if g[i]>=HI and g[i-QUIET:i].max()<LO:
                # true start: back up while rising above 0.6
                j=i
                while j>0 and g[j-1]>0.7 and i-j<3: j-=1
                pk=g[i:i+8].max()
                onsets.append((j+1,r,c,float(pk)))   # j+1 = first frame that shows the change
onsets.sort()
# cluster in time (within 2 frames) and space (adjacent cells)
ev=[]
for f,r,c,pk in onsets:
    if TR[f] or FACE[f]: continue
    for e in ev[-6:]:
        if abs(f-e['f'])<=2 and any(abs(r-rr)<=1 and abs(c-cc)<=2 for rr,cc in e['cells']):
            e['cells'].append((r,c)); e['pk']=max(e['pk'],pk); e['mass']+=pk; e['f']=min(e['f'],f); break
    else:
        ev.append({'f':f,'cells':[(r,c)],'pk':pk,'mass':pk})
for e in ev:
    cs=np.array(e['cells']); e['x']=float((cs[:,1].mean()+0.5)/12); e['y']=float((cs[:,0].mean()+0.5)/6); e['n']=len(cs)
    e['scene']=max(k for k,sc in enumerate(S) if sc['start']<=e['f'])
    del e['cells']
json.dump(ev,open('sfx/events.json','w'))
print(len(ev),'events', len(ev)/642.2,'per s')
from collections import Counter
c=Counter(e['scene'] for e in ev)
for k,sc in enumerate(S[:12]): print(k,sc['type'],sc['start'],sc['end'],c[k],[ (e['f']-sc['start'],round(e['x'],2),round(e['pk'],1),e['n']) for e in ev if e['scene']==k][:14])
