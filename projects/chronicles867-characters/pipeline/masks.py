import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,mh,raw,bpy
S=1024;TEX=os.path.join(os.path.dirname(raw.OUT),'godot/addons/figures867/tex/')
def save(a,name):
    h,w=a.shape[:2];im=bpy.data.images.new(name,w,h,alpha=True);im.alpha_mode='CHANNEL_PACKED';im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(np.clip(a[::-1],0,1).astype('f4').ravel());im.filepath_raw=TEX+name;im.file_format='PNG';im.save()
def load(p):
    im=bpy.data.images.load(p);w,h=im.size;a=np.empty(w*h*4,'f4');im.pixels.foreach_get(a);return a.reshape(h,w,4)[::-1]
def raster(vals):
    """per vertex vector -> UV image (row 0 = top), with dilation"""
    k=vals.shape[1];o=np.zeros((S,S,k));hit=np.zeros((S,S),bool);tf=[t for f in mh.BODY_F for t in mh.tri([f])]
    for t in tf:
        p=np.array([[mh.BASE_VT[c[1]][0]*S-.5,(1-mh.BASE_VT[c[1]][1])*S-.5] for c in t]);lo=np.floor(p.min(0)).astype(int).clip(0,S-1);hi=np.ceil(p.max(0)).astype(int).clip(0,S-1)
        X,Y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));d=(p[1,1]-p[2,1])*(p[0,0]-p[2,0])+(p[2,0]-p[1,0])*(p[0,1]-p[2,1])
        if abs(d)<1e-9:continue
        a=((p[1,1]-p[2,1])*(X-p[2,0])+(p[2,0]-p[1,0])*(Y-p[2,1]))/d;b=((p[2,1]-p[0,1])*(X-p[2,0])+(p[0,0]-p[2,0])*(Y-p[2,1]))/d;c=1-a-b
        q=(a>-.02)&(b>-.02)&(c>-.02);yy,xx=Y[q],X[q];o[yy,xx]=a[q][:,None]*vals[t[0][0]]+b[q][:,None]*vals[t[1][0]]+c[q][:,None]*vals[t[2][0]];hit[yy,xx]=1
    for _ in range(12):
        for ax,sh in((0,1),(0,-1),(1,1),(1,-1)):
            r=np.roll(hit,sh,ax)&~hit;o[r]=np.roll(o,sh,ax)[r];hit|=r
    return o,hit
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def blur(a,n):
    for _ in range(n):a=(a+np.roll(a,1,0)+np.roll(a,-1,0)+np.roll(a,1,1)+np.roll(a,-1,1))/5
    return a
def noise():
    r=np.random.default_rng(5);n=512;o=np.zeros((n,n,4));fy,fx=np.meshgrid(np.fft.fftfreq(n)*n,np.fft.fftfreq(n)*n,indexing='ij');f=np.hypot(fx,fy)
    def band(lo,hi,p=0):
        w=np.exp(-((np.log2(np.maximum(f,1))-np.log2((lo*hi)**.5))/np.log2(hi/lo)*2)**2)*(f>0)*np.maximum(f,1)**p;q=np.fft.ifft2(np.fft.fft2(r.normal(size=(n,n)))*w).real;q=(q-q.mean())/q.std();return np.clip(.5+q*.2,0,1)
    # worley cells -> pores / follicles
    pts=r.random((2600,2))*n;d=np.full((n,n),1e9);Y,X=np.mgrid[:n,:n]
    for p in pts:
        x0,y0=int(p[0]),int(p[1]);xs=np.arange(x0-14,x0+15);ys=np.arange(y0-14,y0+15);dd=np.hypot(xs[None]-p[0],ys[:,None]-p[1]);a=np.ix_(ys%n,xs%n);d[a]=np.minimum(d[a],dd)
    o[...,0]=band(3,40,-.8);o[...,1]=np.clip(1-d/5.5,0,1);o[...,2]=band(20,120);o[...,3]=band(2,14,-1);o[...,0]=.55*o[...,0]+.45*np.clip(d/9,0,1);return o
LM={}
def landmarks(V):
    b=np.array(mh.GROUP_V['body']);c=lambda g:V[mh.GROUP_V[g]].mean(0);eye=c('helper-l-eye');m=b[(np.abs(V[b,0])<.006)&(V[b,2]>c('joint-head')[2]+.055)&(V[b,1]<eye[1]+.03)&(V[b,1]>eye[1]-.16)]
    nose=V[m[np.argmax(V[m,2])]];return eye,nose,c('joint-head')
def coords(P,V):
    """azimuth (deg, 0 front) / elevation around the skull centre"""
    eye,_,_=landmarks(V);k=(eye[1]-V[mh.GROUP_V['joint-neck']].mean(0)[1])/.1358;c=np.array([0,eye[1]+.022*k,eye[2]-.095*k]);d=P-c
    return np.degrees(np.arctan2(np.abs(d[...,0]),d[...,2])),np.degrees(np.arctan2(d[...,1],np.hypot(d[...,0],d[...,2]))),c,k
HX=[0,15,30,42,52,62,70,78,88,100,112,125,150,180];HY=[21.5,22,21.5,18.5,11,2,-3,-13,-7,-4,-31,-46,-54,-56]
def hairline(az,off=0):return np.interp(az,HX,HY)+off
if __name__=='__main__':
    save(noise(),'noise.png')
    lips=load(mh.D+'/textures/mpfb_lips.jpg')[...,0];print('lips',lips.shape,lips.mean())
    for s in'mf':
        V=np.load(f'{raw.OUT}/morph_{s}.npz')['v'][0].astype(float);eye,nose,_=landmarks(V);print(s,eye,nose);__import__('json').dump(dict(eye=list(map(float,eye)),nose=list(map(float,nose))),open(f'{raw.OUT}/lm_{s}.json','w'))
        P,hit=raster(V);az,el,c,k=coords(P,V);head=(P[...,1]>c[1]-.22)&hit&(np.abs(P[...,0])<.13);x=np.abs(P[...,0]);y=P[...,1];z=P[...,2]
        scalp=ss(-4,5,el-hairline(az))*head
        L=lips if lips.shape[0]==S else lips[::lips.shape[0]//S,::lips.shape[0]//S]
        if L.mean()>.5:L=1-L
        nb=nose[1]-.010*k # nose base
        dn=y-nb
        ly=nb-.022*k  # mouth line
        top=np.interp(x/k,[0,.012,.024,.034,.05,.064,.08],[0,-.002,-.010,-.022,-.012,.018,.05])
        beard=ss(.004,-.005,dn-top)*ss(-.098,-.076,y-nose[1])*ss(.10,.075,az/1000*0+np.abs(P[...,0]))*ss(-.02,.02,z-(c[2]-.03))*head*(1-blur(L,2))
        beard*=ss(98,80,az)
        cheek=np.exp(-(((x-.040*k)/.020)**2+((y-(nose[1]+.008))/.018)**2))*(z>c[2]+.02)+.8*np.exp(-((x/.012)**2+((y-nose[1])/.011)**2))*(z>c[2]+.05)
        ear=(az>84)&(az<108)&(el<8)&(el>-32);cheek=np.maximum(cheek,.55*blur(ear.astype(float),6)*head)
        save(np.stack([blur(scalp,3),blur(beard,3),blur(L,1),np.clip(cheek,0,1)],-1),f'mask1_{s}.png')
        ue=np.exp(-(((x-eye[0]+.002)/.017)**2+((y-eye[1]+.014)/.006)**2))*(z>c[2]+.03)
        brow=np.exp(-(((y-eye[1]-.022-.004*np.sin(np.clip((x-.012)/.04,0,1)*np.pi))/.006)**2))*ss(.008,.016,x)*ss(.058,.048,x)*(z>c[2]+.03)
        face=ss(80,60,az)*head*(1-scalp)
        save(np.stack([ue,brow,face,hit.astype(float)],-1),f'mask2_{s}.png');np.savez_compressed(f'{raw.OUT}/uvpos_{s}.npz',P=P.astype('f4'),hit=hit)
