"""scars (R) and face paint (G) drawn on the face plane and stored in skin UV space"""
import numpy as np,os
from PIL import Image
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));T=D+'/godot/addons/figures867/tex/marks/';os.makedirs(T,exist_ok=True)
import json
E={'m':None,'f':None}
def seg(x,y,pts,w,taper=True,jit=0.):
    d=np.full(x.shape,9.);L=len(pts)-1
    for i in range(L):
        a,b=np.array(pts[i]),np.array(pts[i+1]);v=b-a;t=np.clip(((x-a[0])*v[0]+(y-a[1])*v[1])/(v@v),0,1);u=(i+t)/L;ww=w*(np.sin(np.pi*np.clip(u,.03,.97))**.6 if taper else 1);d=np.minimum(d,np.hypot(x-a[0]-t*v[0],y-a[1]-t*v[1])/ww)
    return np.clip(1.6-d*1.6,0,1)
for s in 'mf':
    z=np.load(f'{D}/raw/uvpos_{s}.npz');P=z['P'].astype(float);hit=z['hit']>0;lm=json.load(open(f'{D}/raw/lm_{s}.json'));eye,nose=np.array(lm['eye']),np.array(lm['nose']);x=P[...,0];y=P[...,1]-eye[1];f=hit&(P[...,2]>eye[2]-.075);ex=abs(eye[0]);ny=nose[1]-eye[1];n=lambda *p:p
    S={'cheek':seg(x,y,[(.030,-.012),(.043,-.034),(.050,-.060)],.0019),'brow':seg(x,y,[(-.040,.046),(-.033,.024),(-.030,.010)],.0017)+seg(x,y,[(-.030,-.012),(-.032,-.030)],.0015),'lip':seg(x,y,[(.013,ny-.006),(.015,ny-.024),(.012,ny-.046)],.0017),'nose':seg(x,y,[(-.026,ny+.016),(0,ny+.026),(.022,ny+.018)],.0017),'claw':sum(seg(x,y,[(-.028-q*.011,.050-q*.004),(-.032-q*.010,-.020),(-.026-q*.010,-.056+q*.006)],.0015) for q in range(3))*(~((np.abs(y)<.011)&(np.abs(np.abs(x)-ex)<.020)))}
    ax=np.abs(x);pet=np.zeros_like(x)
    for a in np.arange(5)/5*2*np.pi+np.pi/2:pet=np.maximum(pet,np.clip(2.2-2.2*np.hypot((x-np.cos(a)*.0062)/.0040,(y-.050-np.sin(a)*.0062)/.0040),0,1))
    le=seg(ax,y,[(ex-.0165,-.0025),(ex-.006,.0068),(ex+.006,.0068),(ex+.017,.0005),(ex+.0215,.0022)],.0014)*.75+.35*seg(ax,y,[(ex-.0145,-.004),(ex,-.0068),(ex+.0155,-.0010)],.0009)
    G={'kohl':le,'bindi':np.clip(2.5-2.5*np.hypot(x,(y-.032))/.0048*1.,0,1),'tilak':np.maximum(seg(x,y,[(0,.022),(0,.066)],.0026,False),np.maximum(seg(ax,y,[(.0115,.066),(.0105,.036),(.0,.022)],.0020,False),0)),'huadian':pet,'chin':np.maximum.reduce([seg(x,y,[(q*.006,ny-.036),(q*.006,ny-.058)],.0011,False) for q in(-1,0,1)]+[seg(x,y,[(-.010,ny-.047),(.010,ny-.047)],.0009,False)]),'war':np.maximum(np.clip((.017-np.abs(y+.004))/.004,0,1)*(ax<.075),seg(ax,y,[(.030,-.030),(.040,-.058)],.0050,False))}
    for k,v in S.items():Image.fromarray(np.flipud((np.clip(v,0,1)*f*255).astype('u1'))).save(T+f'scar_{k}_{s}.png')
    for k,v in G.items():Image.fromarray(np.flipud((np.clip(v,0,1)*f*255).astype('u1'))).save(T+f'paint_{k}_{s}.png')
