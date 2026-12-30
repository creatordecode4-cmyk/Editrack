"""Final render, one command that starts or resumes everything:  python scripts/final.py [WIDTH=1920] [SPP=48] [NOISE=.03]
Chunks of 24 frames, one folder per set-up (out/movie/WIDTH/S*/####.png). A frame counts as done only if it exists, has the right size and opens
completely; a broken one is moved away and made again. Four workers, one thread each. After every chunk: out/movie/WIDTH/progress.json and a line in final.log.
Only frames the join really uses are rendered (path.weights)."""
import sys,os,json,time,subprocess,threading,queue
from PIL import Image
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import path
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W=int((sys.argv+['','1920'])[1] or 1920) if len(sys.argv)>1 else 1920; SPP=sys.argv[2] if len(sys.argv)>2 else '48'; NOISE=sys.argv[3] if len(sys.argv)>3 else '.03'
SPP=str(min(96,int(SPP))); D=f'{R}/out/movie/{W}'; H=W*9//16; os.makedirs(D,exist_ok=True); PY=sys.executable; N=int(os.environ.get('WORKERS',4))
def need():
    u={'S1':set(range(1,49))}
    for f in range(49,721):
        for n,w in path.weights(f):
            if w>0: u.setdefault(n,set()).add(f)
    return {n:sorted(u[n]) for n in sorted(u)}
def ok(sh,f):
    p=f'{D}/{sh}/{f:04d}.png'
    if not os.path.exists(p): return False
    try:
        with Image.open(p) as i: assert i.size==(W,H); i.load()
        return True
    except Exception: os.replace(p,p+'.broken'); return False
def chunks(todo):
    c={}
    for n,fr in todo.items():
        for f in fr: c.setdefault((n,(f-1)//24),[]).append(f)
    return c
def cmd(n,fr):
    e=dict(os.environ,RESUME='1',THREADS='1',NOISE=NOISE)
    if n=='S6': e.update(OUT=f'{R}/out/movie/s6',PNG=f'{D}/S6'); os.makedirs(f'{D}/S6',exist_ok=True); return [PY,'scripts/spray.py','1',str(W),SPP]+[str(f) for f in fr],e
    return [PY,'scripts/movie.py',n,str(W),SPP,','.join(map(str,fr))],e
if __name__=='__main__':
    nd=need(); total=sum(map(len,nd.values())); lock=threading.Lock(); log=open(f'{D}/final.log','a',buffering=1)
    if 'list' in sys.argv: print({n:len(v) for n,v in nd.items()},total); sys.exit()
    for go in range(3):                                              # up to three passes, so a worker that dies does not leave a hole
        todo={n:[f for f in v if not ok(n,f)] for n,v in nd.items()}; left=sum(map(len,todo.values())); t0=time.time(); print(f'pass {go+1}: {left} of {total} frames to do',file=log)
        if not left: break
        q=queue.Queue(); [q.put(x) for x in chunks(todo).items()]; done=[total-left]
        def work():
            while True:
                try: (n,c),fr=q.get_nowait()
                except queue.Empty: return
                a,e=cmd(n,fr); t=time.time(); r=subprocess.run(a,cwd=R,env=e,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True); good=sum(ok(n,f) for f in fr)
                with lock:
                    done[0]+=good; el=time.time()-t0; new=done[0]-(total-left); eta=el/max(1,new)*(total-done[0])/3600
                    print(time.strftime('%F %T'),n,f'{fr[0]}-{fr[-1]}',f'{good}/{len(fr)} frames',f'{(time.time()-t)/len(fr):.0f} s each',f'done {done[0]}/{total}',f'about {eta:.1f} h left','' if good==len(fr) else 'PROBLEM: '+r.stdout[-300:].replace('\n',' | '),file=log)
                    json.dump(dict(done=done[0],total=total,hours_left=round(eta,1),time=time.strftime('%F %T'),width=W,spp=SPP,noise=NOISE),open(f'{D}/progress.tmp','w')); os.replace(f'{D}/progress.tmp',f'{D}/progress.json')
        T=[threading.Thread(target=work) for _ in range(N)]; [x.start() for x in T]; [x.join() for x in T]
    left=sum(not ok(n,f) for n,v in nd.items() for f in v); print('ALL_DONE' if not left else f'STOPPED with {left} frames missing',file=log); sys.exit(bool(left))
