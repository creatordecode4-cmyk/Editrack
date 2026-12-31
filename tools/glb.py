import json,struct,numpy as np
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
class G:
    def __init__(s,f):
        d=open(f,'rb').read();n=struct.unpack('<I',d[12:16])[0];s.j=json.loads(d[20:20+n]);s.b=d[20+n+8:]
    def acc(s,i):
        a=s.j['accessors'][i];t=CT[a['componentType']];c=NC[a['type']]
        if 'bufferView' in a:
            v=s.j['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0);st=v.get('byteStride')
            if st and st!=np.dtype(t).itemsize*c: r=np.stack([np.frombuffer(s.b,t,c,o+k*st) for k in range(a['count'])])
            else: r=np.frombuffer(s.b,t,a['count']*c,o).reshape(-1,c)
            r=r.copy()
        else: r=np.zeros((a['count'],c),t)
        if 'sparse' in a:
            sp=a['sparse'];bi=s.j['bufferViews'][sp['indices']['bufferView']];bv=s.j['bufferViews'][sp['values']['bufferView']]
            ix=np.frombuffer(s.b,CT[sp['indices']['componentType']],sp['count'],bi.get('byteOffset',0)+sp['indices'].get('byteOffset',0))
            r[ix]=np.frombuffer(s.b,t,sp['count']*c,bv.get('byteOffset',0)+sp['values'].get('byteOffset',0)).reshape(-1,c)
        return r
    def img(s,i):
        v=s.j['bufferViews'][s.j['images'][i]['bufferView']];o=v.get('byteOffset',0);return s.b[o:o+v['byteLength']]
