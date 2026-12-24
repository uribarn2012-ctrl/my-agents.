"""tiny container: <name>.json (layout) + <name>.bin (little endian)"""
import json,os,numpy as np
OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'raw')
def write(name,meta=None,**arr):
    j={'meta':meta or {},'arrays':{}};o=0
    with open(f'{OUT}/{name}.bin','wb') as f:
        for k,a in arr.items():
            a=np.asarray(a);a=a.astype('<i4' if a.dtype.kind in 'iu' else '<f4');b=a.tobytes()
            j['arrays'][k]=[o,len(b),'i' if a.dtype.kind=='i' else 'f',list(a.shape)];f.write(b);o+=len(b)
    json.dump(j,open(f'{OUT}/{name}.json','w'))
