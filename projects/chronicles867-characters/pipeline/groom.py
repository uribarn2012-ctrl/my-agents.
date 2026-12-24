"""Hair, beard and brow generator: cards grown on the scalp by simple flow fields. All original geometry and textures."""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,mh,raw,masks
from mathutils.bvhtree import BVHTree
from mathutils import Vector
nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9)
class Head:
    def __init__(s,sex):
        V=np.load(f'{raw.OUT}/morph_{sex}.npz')['v'][0].astype(float);s.sex=sex;s.V=V
        R=np.array(__import__('json').load(open(f'{raw.OUT}/rig_{sex}.json'))['arrays']['region'][3]);
        m=np.fromfile(f'{raw.OUT}/rig_{sex}.bin','<i4',count=R[0],offset=__import__('json').load(open(f'{raw.OUT}/rig_{sex}.json'))['arrays']['region'][0])
        s.region=m;inv=-np.ones(mh.NV,int);inv[m]=np.arange(len(m));T=mh.BODY_T;s.T=T[(inv[T]>=0).all(1)];s.Ti=inv[s.T]
        s.N=mh.normals(V,mh.BODY_T);s.bvh=BVHTree.FromPolygons([tuple(p) for p in V],[tuple(int(i) for i in t) for t in s.T])
        _,_,s.c,s.k=masks.coords(V[:1],V);s.eye,s.nose,_=masks.landmarks(V)
        a,b,c=(V[s.T[:,i]] for i in range(3));s.area=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
    def near(s,P):
        L=np.zeros_like(P);N=np.zeros_like(P);F=np.zeros(len(P),int)
        for i,p in enumerate(P):
            l,n,f,_=s.bvh.find_nearest(Vector(p));L[i]=l;N[i]=n;F[i]=f
        t=s.T[F];w=bary(L,*(s.V[t[:,i]] for i in range(3)));sn=nz(np.einsum('ij,ijk->ik',w,s.N[t]));d=np.einsum('ij,ij->i',P-L,sn);return L,sn,d,F,w
    def ang(s,P):az,el,_,_=masks.coords(P,s.V);return az,el
    def roots(s,n,dens,seed=0):
        r=np.random.default_rng(seed);ctr=s.V[s.T].mean(1);w=s.area*np.maximum(dens(ctr),dens(s.V[s.T[:,0]]))
        m=n*4;f=r.choice(len(s.T),m,p=w/w.sum());u=r.random((m,2));fl=u.sum(1)>1;u[fl]=1-u[fl];b=np.stack([1-u.sum(1),u[:,0],u[:,1]],1)
        t=s.T[f];P=np.einsum('ij,ijk->ik',b,s.V[t]);keep=r.random(m)<dens(P)/np.maximum(w[f]/s.area[f],1e-9);P=P[keep];b=b[keep];t=t[keep]
        # drop the most crowded points for an even spread
        sel=[];g={};h=(s.area[w>0].sum()/n)**.5*.55
        for i,p in enumerate(P):
            q=tuple((p//h).astype(int))
            if g.get(q,0)<1 or r.random()<.12:g[q]=1;sel.append(i)
            if len(sel)>=n:break
        P=P[sel];return P,nz(np.einsum('ij,ijk->ik',b[sel],s.N[t[sel]]))
def bary(p,a,b,c):
    u,v,w=b-a,c-a,p-a;d=lambda x,y:np.einsum('ij,ij->i',x,y);uu,uv,vv,wu,wv=d(u,u),d(u,v),d(v,v),d(w,u),d(w,v);D=np.maximum(uu*vv-uv*uv,1e-14);y=(vv*wu-uv*wv)/D;z=(uu*wv-uv*wu)/D;o=np.clip(np.stack([1-y-z,y,z],1),0,1);return o/o.sum(1,keepdims=True)
tan=lambda d,n:nz(d-n*np.einsum('ij,ij->i',d,n)[:,None])
def grow(H,P,N,flow,length,segs=8,lift=.35,grav=.5,stiff=.6,thick=.012,curl=0,freq=3,clump=0,nclump=0,seed=0,frizz=.0,shoulder=.022,collide=True):
    r=np.random.default_rng(seed+9);n=len(P);lay=r.random(n)**.8;pts=[P-N*.002];D=None;near_=np.ones(n);L=length*(1+r.normal(0,.09,n));step=(L/segs)[:,None];p=P.copy();nn=N
    for i in range(segs):
        t=(i+.5)/segs;f=flow(p,nn,t);f=nz(tan(f,nn)*near_[:,None]+(nz(f)*.35+np.array([0,-1.,0]))*(1-near_)[:,None]) if t<.75 else nz(f)
        d=nz(f+nn*lift*max(0,1-2.2*t)) if D is None else nz(D*stiff+f*(1-stiff)+np.array([0,-1,0])*grav*t)
        q=p+d*step
        if collide:
            l,nn2,dist,_,_=H.near(q);off=.0015+thick*lay*min(1,(i+1)/2.5);low=q[:,1]<H.c[1]-.19*H.k;off=np.where(low,shoulder+thick*lay,off)
            push=dist<off;q=np.where(push[:,None],l+nn2*off[:,None],q);nn=np.where((dist<.05)[:,None],nn2,nn);near_=np.clip(1.6-dist/.03,0,1)*(np.clip((q[:,1]-H.c[1]+.05*H.k)/.05,0,1)*.8+.2) if grav else np.ones(n)
        D=nz(q-p);p=q;pts.append(p)
    X=np.stack(pts,1)                                   # n,segs+1,3
    if clump and nclump:
        c=r.choice(n,min(nclump,n),replace=False);a=np.argmin(((P[:,None]-P[c][None])**2).sum(-1),1);tt=np.linspace(0,1,segs+1)[None,:,None];X=X+(X[c][a]-X)*clump*tt**1.2;ph=r.random(len(c))[a]*6.28;fr=1+.25*r.normal(size=len(c))[a]
    else:ph=r.random(n)*6.28;fr=1+.2*r.normal(size=n)
    if curl:
        t=np.linspace(0,1,segs+1);T=nz(np.gradient(X,axis=1));out=nz(X-H.c);s1=nz(np.cross(T,out));w=np.minimum(1,t*3)[None,:]*curl
        arg=t[None]*freq*6.28*fr[:,None]*(L/np.mean(L))[:,None]+ph[:,None];X=X+s1*(np.sin(arg)*w)[...,None]+np.cross(T,s1)*(np.cos(arg)*w*.8)[...,None]
    if frizz:X[:,1:]+=np.cumsum(r.normal(0,frizz,(n,segs,3)),1)
    return X,lay
def cards(H,X,lay,width,roll=.35,seed=0,taper=.35,up=None):
    r=np.random.default_rng(seed+3);n,m,_=X.shape;T=nz(np.gradient(X,axis=1));out=nz(X-H.c) if up is None else up
    out=nz(out-T*(out*T).sum(-1,keepdims=True));a=(r.normal(0,roll,n))[:,None,None];side=nz(np.cross(T,out));cn=out*np.cos(a)+side*np.sin(a);sd=nz(np.cross(T,cn))
    t=np.linspace(0,1,m);w=(np.asarray(width)*np.ones(n))[:,None]*(1-taper*t**2)[None]*(.75+.5*r.random(n))[:,None]*.5
    v=np.stack([X-sd*w[...,None],X+sd*w[...,None]],2).reshape(-1,3);nr=nz(cn*.45+out*.75);nr=np.stack([nr-sd*.35,nr+sd*.35],2).reshape(-1,3)
    col=r.integers(0,8,n);u0=col/8+.004;uv=np.zeros((n,m,2,2));uv[...,0,0]=u0[:,None];uv[...,1,0]=(u0+.117)[:,None];uv[...,1]=t[None,:,None]
    c=np.zeros((n,m,2,4));c[...,0]=t[None,:,None];c[...,1]=r.random(n)[:,None,None];c[...,2]=lay[:,None,None];c[...,3]=1
    q=(np.arange(n)[:,None]*m*2+np.arange(m-1)[None]*2)[...,None];idx=np.concatenate([q+[0,1,2],q+[1,3,2]],-1).reshape(-1,3)
    return dict(v=v,n=nz(nr),t=np.repeat(T.reshape(-1,3),2,0),uv=uv.reshape(-1,2),col=c.reshape(-1,4),idx=idx)
def merge(L):
    o={k:np.concatenate([d[k] for d in L]) for k in L[0] if k!='idx'};s=0;I=[]
    for d in L:I.append(d['idx']+s);s+=len(d['v'])
    o['idx']=np.concatenate(I);return o
def save(H,name,m,meta=None,rigid=None):
    """rigid: bind every vertex to one point (hats, jewels)"""
    P=m['v'];_,_,_,F,w=H.near(P if rigid is None else np.asarray(rigid));t=H.Ti[F]
    if rigid is not None and len(t)==1:t=np.repeat(t,len(P),0);w=np.repeat(w,len(P),0)
    tg=np.concatenate([m['t'],np.ones((len(P),1))],1)
    raw.write(name,meta,v=P,n=m['n'],tan=tg,uv=m['uv'],col=m['col'],idx=m['idx'],c0=np.concatenate([t,w[:,:1]],1).astype('f4'),c1=np.concatenate([w[:,1:],np.zeros((len(P),2))],1))
def braid(H,path,rad=.011,seed=0,n=16,end=.75,turns=None):
    """three woven strands along a polyline, covered with cards"""
    path=np.asarray(path,float);s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))];L=s[-1];m=max(24,int(L/.0045));u=np.linspace(0,L,m);C=np.stack([np.interp(u,s,path[:,i]) for i in range(3)],1)
    for _ in range(4):C[1:-1]=(C[:-2]+2*C[1:-1]+C[2:])/4
    T=nz(np.gradient(C,axis=0));o=nz(C-[0,C[:,1].mean(),H.c[2]]);o=nz(o-T*(o*T).sum(1,keepdims=True));b=np.cross(T,o);k=turns or L/.036;tt=u/L;R=rad*(1-(1-end)*tt**2);out=[]
    for j in range(3):
        a=2*np.pi*(k*tt+j/3);Q=C+b*(np.sin(a)*R*.85)[:,None]+o*(np.sin(2*a)*R*.42)[:,None];Tq=nz(np.gradient(Q,axis=0));oq=nz(o-Tq*(o*Tq).sum(1,keepdims=True));bq=np.cross(Tq,oq);th=2*np.pi*np.arange(n)/n;rr=R*.62
        X=Q[None]+(np.cos(th)[:,None,None]*oq[None]+np.sin(th)[:,None,None]*bq[None])*rr[None,:,None];up=np.cos(th)[:,None,None]*oq[None]+np.sin(th)[:,None,None]*bq[None]
        out.append(cards(H,X,np.full(n,.75),rad*.62,roll=.15,seed=seed+j,taper=.2,up=np.broadcast_to(up,X.shape)))
    tuft=C[-1]+np.random.default_rng(seed).normal(0,.0025,(26,3));d=nz(T[-1]+np.random.default_rng(seed+1).normal(0,.16,(26,3)));X=tuft[:,None]+d[:,None]*np.linspace(0,.045,5)[None,:,None];out.append(cards(H,X,np.full(26,.7),.006,seed=seed))
    return merge(out)
def bun(H,c,r,seed=0,n=230,axis=(0,1,0),sq=1.):
    g=np.random.default_rng(seed);ax=nz(np.array(axis,float));a=nz(np.cross(ax,[.3,.2,.9]));b=np.cross(ax,a);X=[];U=[]
    for i in range(n):
        th0=g.random()*6.28;ph=np.arccos(1-1.85*g.random());th=th0+np.linspace(0,1.5,9);p2=ph+np.linspace(-.28,.28,9)*g.choice([-1,1]);d=np.sin(p2)[:,None]*(np.cos(th)[:,None]*a+np.sin(th)[:,None]*b)+np.cos(p2)[:,None]*ax*sq;X.append(c+d*r*(.93+.1*g.random()));U.append(d)
    return cards(H,np.array(X),g.random(n),r*.42,roll=.12,seed=seed,taper=.1,up=nz(np.array(U)))
# --------------------------------------------------------------- styles
def scalp(H,off=0,hi=None,rec=0):
    def f(P):
        az,el=H.ang(P);h=masks.hairline(az,off)+rec*np.exp(-((az-34)/16)**2)*16+rec*np.exp(-(az/14)**2)*3;d=masks.ss(-3.5,7.5,el-h)*.9+.1*(el>h+7)
        if hi is not None:d=d*hi(az,el)
        return d+1e-9
    return f
V3=lambda *a:np.array(a,float)
def q_(H,P):return (P-H.c)/H.k
def crown(H,P):return nz(q_(H,P)-V3(0,.075,-.055))
def f_radial(H,down=.35):return lambda p,n,t:crown(H,p)+V3(0,-down*t,0)
def f_part(H,x0=0,back=.25,down=1.):
    def f(p,n,t):
        q=q_(H,p);s=np.where(q[:,0]>x0,1.,-1.);side=np.clip(1-np.abs(q[:,0]-x0)/.075,0,1);o=np.zeros_like(p);o[:,0]=s*side*1.1;o[:,1]=-down*(1.1-side);o[:,2]=-back*(q[:,2]<.09)*(1-t*.6);lo=np.clip((.035-q[:,1])/.06,0,1)*np.clip((np.abs(q[:,0])-.062)/.03,0,1);o[:,0]-=np.sign(q[:,0])*lo*.62;return o
    return f
def f_back(H,down=.45,side=.0):
    def f(p,n,t):
        q=q_(H,p);o=np.zeros_like(p);o[:,2]=-1;o[:,1]=-down-(q[:,2]<-.05)*1.2;o[:,0]=np.sign(q[:,0])*side;return o
    return f
def f_fwd(H):
    def f(p,n,t):
        q=q_(H,p);o=crown(H,p);fr=np.clip((q[:,2]+.02)/.08,0,1)[:,None];return o*(1-fr)+V3(0,-.7,.6)*fr+V3(0,-.35*t,0)
    return f
def f_tie(H,T):return lambda p,n,t:nz(np.asarray(T)-p)
def hair(H,style,seed=1):
    S=H.sex;k=H.k;c=H.c;R=lambda n,**kw:H.roots(n,scalp(H,**kw),seed);out=[]
    tie=lambda x,y,z:c+k*V3(x,y,z)
    def add(P,N,fl,L,w=.010,**kw):
        X,l=grow(H,P,N,fl,np.asarray(L)*k*np.ones(len(P)),seed=seed+len(out),**kw);e=H.eye
        # no lock may cross the face
        bad=((X[...,1]<e[1]+.030*k)&(X[...,1]>e[1]-.105*k)&(np.abs(X[...,0])<.060*k)&(X[...,2]>e[2]-.060*k)).any(1)|((X[...,1]<e[1]-.09*k)&(np.abs(X[...,0])<.036*k)&(X[...,2]>e[2]-.075*k)).any(1);X=X[~bad];l=l[~bad]
        out.append(cards(H,X,l,w,seed=seed+len(out),taper=.35 if np.mean(L)<.12 else .72))
    def tied(T,n=2000,w=.010,**kw):
        P,N=R(n,**kw);d=np.linalg.norm(P-T,axis=1)/k;add(P,N,f_tie(H,T),d*1.02,w,lift=.12,grav=0,stiff=.15,thick=.006,segs=8)
    ang=lambda P:H.ang(P)
    if style=='crop':P,N=R(4400);az,el=ang(P);add(P,N,f_fwd(H),.022+.016*(el>35),.0062,segs=4,lift=.55,thick=.008,frizz=.0012)
    elif style=='bowl':P,N=R(2800);az,el=ang(P);add(P,N,f_fwd(H),np.interp(el,[-40,0,30,60,90],[.022,.045,.075,.105,.12]),.010,segs=7,lift=.3,thick=.013,clump=.35,nclump=260,frizz=.0009)
    elif style=='swept':P,N=R(2800);az,el=ang(P);add(P,N,f_back(H,.35,.12),np.interp(el,[-40,0,40,90],[.04,.075,.12,.13]),.010,segs=8,lift=.75,thick=.018,clump=.4,nclump=240,curl=.002,freq=1.2,frizz=.001)
    elif style=='tousled':P,N=R(3000);az,el=ang(P);add(P,N,f_radial(H,.6),np.interp(el,[-40,0,40,90],[.045,.07,.09,.09]),.010,segs=8,lift=.8,thick=.024,clump=.6,nclump=330,curl=.006,freq=1.3,frizz=.0014)
    elif style=='curls':P,N=R(3300);az,el=ang(P);add(P,N,f_radial(H,.4),np.interp(el,[-40,0,40],[.045,.07,.085]),.008,segs=10,lift=1.1,thick=.028,clump=.8,nclump=420,curl=.0075,freq=2.6)
    elif style=='coils':P,N=R(4200);add(P,N,f_radial(H,.1),.032,.007,segs=8,lift=2.2,stiff=.85,thick=.02,clump=.75,nclump=900,curl=.004,freq=3.2)
    elif style=='halo':P,N=R(5600);az,el=ang(P);add(P,N,lambda p,n,t:nz(p-H.c-V3(0,-.01,0)*H.k)+V3(0,-.10*t,0),np.interp(el,[-40,0,30,50,90],[.030,.040,.040,.052,.058]),.0085,segs=8,lift=3.5,stiff=.95,grav=.06,thick=.045,clump=.6,nclump=900,curl=.005,freq=4,frizz=.002)
    elif style=='shoulder':P,N=R(3000);az,el=ang(P);add(P,N,f_part(H,.004,.35),np.interp(el,[-40,0,40,90],[.13,.19,.25,.28]),.012,segs=11,lift=.25,thick=.013,clump=.45,nclump=230,curl=.004,freq=1.1,frizz=.0011)
    elif style=='wavylong':P,N=R(3200);az,el=ang(P);add(P,N,f_part(H,-.006,.45),np.interp(el,[-40,0,40,90],[.25,.33,.40,.43]),.013,segs=15,lift=.28,thick=.016,clump=.55,nclump=210,curl=.008,freq=2.1,frizz=.0013)
    elif style=='straightlong':P,N=R(3200);az,el=ang(P);add(P,N,f_part(H,0,.55),np.interp(el,[-40,0,40,90],[.42,.50,.56,.60]),.013,segs=16,lift=.2,thick=.012,clump=.2,nclump=300,frizz=.0004)
    elif style=='backlong':P,N=R(3200);az,el=ang(P);add(P,N,f_back(H,.35,.1),np.interp(el,[-40,0,40,90],[.17,.24,.31,.34]),.012,segs=13,lift=.55,thick=.02,clump=.5,nclump=230,curl=.005,freq=1.4,frizz=.0012)
    elif style in('sidebraids','steppebraids','frontbraids'):
        x0=0;P,N=R(2600)
        if style=='sidebraids':
            az,el=ang(P);add(P,N,f_back(H,.4,.05),np.interp(el,[-40,0,40,90],[.18,.25,.31,.33]),.012,segs=13,lift=.35,thick=.016,clump=.5,nclump=230,curl=.005,freq=1.4,frizz=.001)
            for s in(-1,1):b=tie(s*.079,.018,.028);out.append(braid(H,[b,b+k*V3(s*.012,-.06,.0),b+k*V3(s*.012,-.12,.010),b+k*V3(s*.018,-.19,.035),b+k*V3(s*.022,-.27,.055)],.0085,seed+int(s)))
        else:
            z=-.03 if style=='steppebraids' else .0
            for s in(-1,1):
                T=tie(s*.082,-.055,z);m=np.sign(P[:,0]-.0005)==s;d=np.linalg.norm(P[m]-T,axis=1)/k;add(P[m],N[m],f_tie(H,T),d*1.02,.011,lift=.1,grav=0,stiff=.15,thick=.006,segs=8)
                l=.27 if style=='steppebraids' else .36;out.append(braid(H,[T,T+k*V3(s*.014,-.06,.005),T+k*V3(s*.020,-.12,.04+z*.2),T+k*V3(s*.018,-.2,.085),T+k*V3(s*.010,-l,.10)],.012,seed+int(s)))
    elif style=='tail':T=tie(0,.0,-.098);tied(T);r=np.random.default_rng(seed);P=T+r.normal(0,.006,(420,3));N=np.tile(V3(0,.1,-1),(420,1));add(P,nz(N),lambda p,n,t:np.tile(V3(0,-1,-.25*(1-t)),(len(p),1)),.24,.011,segs=11,lift=1.,thick=.02,clump=.4,nclump=30,curl=.004,freq=1.5)
    elif style in('topknot','highbun'):
        h=.108;T=tie(0,h,-.028);tied(T,2300)
        if style=='topknot':out.append(bun(H,T+k*V3(0,.010,0),.024*k,seed,170))
        else:out.append(bun(H,T+k*V3(0,.014,0),.044*k,seed,300,(0,1,.1)));out.append(bun(H,T+k*V3(0,.056,-.004),.032*k,seed+1,220,(1,0,.2)))
    elif style in('lowbun','sidebun'):
        T=tie(0,-.035,-.105) if style=='lowbun' else tie(-.072,.0,-.075);P,N=R(2500);q=q_(H,P)
        def fl(p,n,t):
            s=np.sign(q[:,0]+1e-6);a=np.stack([s*.9,-.3+0*s,-.4+0*s],1);w=min(1,t*1.7);return a*(1-w)+nz(T-p)*w
        d=np.linalg.norm(P-T,axis=1)/k;add(P,N,fl,d*1.15,.011,lift=.2,grav=0,stiff=.2,thick=.008,segs=9);out.append(bun(H,T+k*(V3(0,-.004,-.022) if style=='lowbun' else V3(-.024,0,-.012)),.040*k,seed,280,(0,.2,1)))
    elif style=='crownbraid':
        T=tie(0,.02,-.1);tied(T,2300);a=np.linspace(-2.5,2.5,24);E=np.radians(np.interp(np.abs(a),[0,1.2,2.5],[52,34,10]));d=np.stack([np.sin(a)*np.cos(E),np.sin(E),np.cos(a)*np.cos(E)],1);l,n,_,_,_=H.near(c+d*.11*k);out.append(braid(H,l+n*.013,.011,seed,end=.95))
    elif style=='tonsure':P,N=R(2600,hi=lambda az,el:(el<47).astype(float));az,el=ang(P);add(P,N,f_radial(H,.5),.034,.009,segs=5,lift=.4,thick=.012,frizz=.001)
    elif style=='lock':P,N=R(420,hi=lambda az,el:((el>66)|((el>50)&(az<60)))*1.);add(P,N,lambda p,n,t:nz(np.where((t<.3),V3(.6,0,.2),V3(.35,-1,.05))*np.ones_like(p)),.24,.011,segs=12,lift=.4,thick=.012,clump=.5,nclump=22)
    elif style=='balding':P,N=R(2000,hi=lambda az,el:(1-masks.ss(18,34,el-np.where(az>120,14,0))));az,el=ang(P);add(P,N,f_radial(H,.8),.055,.010,segs=6,lift=.5,thick=.015,clump=.4,nclump=200,curl=.003,freq=1.2,frizz=.0013)
    elif style=='rows':
        P,N=R(3600);q=q_(H,P);lane=np.round(q[:,0]/.0125);P[:,0]+=(lane*.0125*k-q[:,0]*k)*.75;add(P,N,f_back(H,.35),.03,.006,segs=5,lift=.4,thick=.012,curl=.002,freq=2)
        r=np.random.default_rng(seed)
        for i in range(17):
            a=np.radians(np.linspace(62,298,17)[i]);b=tie(.083*np.sin(a),-.02-.03*(abs(np.cos(a))>.6),.088*np.cos(a)-.005);o=V3(np.sin(a),0,np.cos(a));out.append(braid(H,[b,b+k*(o*.012+V3(0,-.05,0)),b+k*(o*.02+V3(0,-.11,.0)),b+k*(o*.028+V3(0,-.17-.02*r.random(),.012))],.0048,seed+i,n=9))
    else:raise KeyError(style)
    return merge(out)
HAIR=dict(m='crop bowl swept tousled curls coils halo shoulder wavylong straightlong backlong sidebraids steppebraids tail topknot tonsure lock balding rows'.split(),
          f='curls coils halo shoulder wavylong straightlong backlong frontbraids steppebraids tail highbun lowbun sidebun crownbraid rows'.split())
def bmask(H,kind):
    k=H.k;nb=H.nose[1]-.010*k;zc=H.c[2]
    def f(P):
        x=np.abs(P[:,0])/k;dn=(P[:,1]-nb)/k;az,el=H.ang(P);z=(P[:,2]-zc)/k
        lip=np.exp(-((x/.026)**4+((dn+.0235)/.0085)**4))
        mo=masks.ss(-.0015,-.005,dn)*masks.ss(-.019,-.0155,dn+np.maximum(0,x-.018)*.55)*masks.ss(.036,.031,x)*(z>.06)
        top=np.interp(x,[0,.02,.032,.045,.058,.075,.09],[-.033,-.026,-.020,-.022,-.012,.02,.05]);ch=masks.ss(.003,-.004,dn-top)*masks.ss(-.084,-.066,dn)*masks.ss(92,82,az)*(z>.0)
        ch=np.where((dn<-.062)&(z<.05),ch*.5,ch);goat=ch*masks.ss(.030,.022,x)*(dn>-.085);soul=masks.ss(.006,.004,x)*masks.ss(-.027,-.030,dn)*(dn>-.045)*(z>.06)
        m={'full':np.maximum(mo,ch),'chin':np.maximum(goat,soul),'mous':mo,'jaw':ch}[kind];return m*(1-lip)+1e-9
    return f
def f_beard(H,fwd=.35,inw=.0):
    def f(p,n,t):
        o=np.zeros_like(p);o[:,1]=-1;o[:,2]=fwd*(1-t);o[:,0]=-p[:,0]*inw*8*t;return o
    return f
def f_mous(H,drop=.5):
    def f(p,n,t):
        x=p[:,0]/H.k;s=np.where(x>=0,1.,-1.);o=np.zeros_like(p);o[:,0]=s*(1.1-t*.8);o[:,1]=-drop-t*.9;o[:,2]=.25*(1-t);return o
    return f
def beard(H,style,seed=2):
    k=H.k;out=[]
    def add(kind,n,fl,L,w=.007,**kw):
        P,N=H.roots(n,bmask(H,kind),seed+len(out));dn=(P[:,1]-H.nose[1])/k;x=np.abs(P[:,0])/k;LL=L(x,dn) if callable(L) else L;kw={**dict(segs=6,lift=.5,thick=.008,grav=.5,shoulder=.03),**kw};X,l=grow(H,P,N,fl,np.asarray(LL)*k*np.ones(len(P)),seed=seed+len(out),**kw);out.append(cards(H,X,l,w,seed=seed+len(out)))
    mous=lambda n=520,L=.018,**kw:add('mous',n,f_mous(H,.55),L,.0045,**{**dict(thick=.006,frizz=.0005),**kw})
    chin=lambda a,b:lambda x,dn:np.interp(dn,[-.09,-.06,-.03,.03],[b,b,a,a*.55])*np.interp(x,[0,.03,.07],[1,.85,.55])
    if style=='short':mous(L=.016);add('jaw',2400,f_beard(H),.014,.0055,segs=4,lift=.7,thick=.006,frizz=.0008)
    elif style=='full':mous();add('jaw',2700,f_beard(H,.25,.1),chin(.026,.048),.0070,clump=.45,nclump=300,curl=.002,freq=1.3,thick=.009,lift=.4,frizz=.0007)
    elif style=='curly':mous(L=.020,curl=.002,freq=2);add('jaw',3200,f_beard(H,.5),chin(.026,.042),.0062,segs=9,clump=.75,nclump=480,curl=.0036,freq=2.2,thick=.012,lift=.7)
    elif style=='long':mous(L=.026);add('jaw',2900,f_beard(H,.2,.25),chin(.055,.17),.009,segs=11,clump=.5,nclump=170,curl=.004,freq=1.5,thick=.016,frizz=.001)
    elif style=='pointed':mous(L=.020);add('jaw',2700,f_beard(H,.35,.8),chin(.026,.085),.0075,segs=8,clump=.4,nclump=200,thick=.010,frizz=.0006)
    elif style=='goatee':mous(330,.022);add('chin',620,f_beard(H,.3,.7),.060,.0065,segs=8,clump=.4,nclump=50,thick=.007)
    elif style=='wisp':mous(170,.040,segs=8,grav=1.);add('chin',260,f_beard(H,.25,.5),.15,.0065,segs=11,clump=.35,nclump=26,thick=.006,curl=.0015,freq=1)
    elif style=='moustache':mous(480,.0145)
    elif style=='droop':mous(360,.027,segs=8,grav=.8,clump=.45,nclump=44)
    elif style=='braided':
        mous(L=.026);add('jaw',2400,f_beard(H,.2,.6),chin(.032,.075),.0085,segs=8,clump=.45,nclump=170,curl=.002,freq=1.3,thick=.012)
        b=V3(0,H.nose[1]-.105*k,H.nose[2]-.012*k)
        out.append(braid(H,[b+V3(0,.012,0),b+V3(0,-.03,.004),b+V3(0,-.075,.0),b+V3(0,-.115,-.006)],.012,seed))
    else:raise KeyError(style)
    return merge(out)
BEARD='short full curly long pointed goatee wisp moustache droop braided'.split()
def brow(H,style,seed=5):
    k=H.k;ey=H.eye;r=np.random.default_rng(seed);w,ar,n,dens={'thin':(.0026,.0014,78,1),'soft':(.0036,.0011,110,1),'thick':(.0048,.0008,165,1),'heavy':(.0062,.0005,235,1)}[style];X=[]
    for s in(-1,1):
        u=np.sort(r.random(n));x=.0135+u*.040;y=.0140+ar*np.sin(np.clip(u*1.25,0,1)*np.pi*.85)*1.8-u**3*.0042;y=y+r.normal(0,w*.27,n)*(1-.55*u)
        P=np.stack([s*x*k,ey[1]+y*k,np.full(n,ey[2]+.05)],1);L=[];N=[]
        for p in P:
            l,nn,_,_=H.bvh.ray_cast(Vector(p),Vector((0,0,-1)));L.append(l if l else Vector(p));N.append(nn if nn else Vector((0,0,1)))
        P=np.array(L);N=np.array(N);d=np.stack([s*(.45+u*.9),1.0-1.5*u-.5*(r.random(n)-.3),0*u],1);d=tan(d,N);l=(.0062+.0024*r.random(n))*(1-.35*u)*k;t=np.linspace(0,1,4)
        X.append(P[:,None]+N[:,None]*(.0002+.0012*np.sin(t*2.6))[None,:,None]+d[:,None]*(t[None]*l[:,None])[...,None]+np.array([s*.0,-.0012,0])[None,None]*(t**2)[None,:,None])
    X=np.concatenate(X);return cards(H,X,np.full(len(X),.8),.00125,roll=.1,seed=seed,up=np.broadcast_to(V3(0,.15,1),X.shape))
BROW='thin soft thick heavy'.split()
def strands():
    """8 columns of fine hairs: R alpha, G tone, B height"""
    W,Hh=1024,1024;r=np.random.default_rng(3);A=np.zeros((Hh,W));Tn=np.full((Hh,W),.5);B=np.zeros((Hh,W));y=np.arange(Hh);t=y/Hh
    for c in range(8):
        x0=c*128
        for i in range(34 if c<6 else 20):
            a=.06+.88*r.random();b=a+r.normal(0,.05);e=.5+(b-.5)*(.95 if c%2 else .7);end=.62+.42*r.random() if i%3 else 1.05;st=0 if i%4 else r.random()*.15
            x=a*(1-t)+e*t+.012*np.sin(t*r.uniform(4,11)+r.random()*6)*t+.004*np.sin(t*40+r.random()*6);x=x0+4+np.clip(x,.02,.98)*120;hw=r.uniform(.8,1.75)*np.clip((end-t)*5,0,1)*np.clip((t-st)*30+.4,0,1);tn=r.random();h=r.random()*.5+.5
            for dx in range(-3,4):
                xi=np.floor(x).astype(int)+dx;cov=np.clip(hw+.5-np.abs(xi+.5-x),0,1);o=(xi>=x0+1)&(xi<x0+127)&(cov>0);yy,xx=y[o],xi[o];top=h*cov[o]>=B[yy,xx];A[yy,xx]=np.maximum(A[yy,xx],cov[o]);Tn[yy[top],xx[top]]=tn;B[yy[top],xx[top]]=(h*cov[o])[top]
    masks.save(np.stack([A,Tn,B,np.ones_like(A)],-1),'strands.png')
def build(S,only=None):
    H=Head(S)
    for st in HAIR[S]:
        if not only or st in only:m=hair(H,st);save(H,f'hair_{st}_{S}',m);print(S,st,len(m['v']),flush=True)
    if S=='m':
        for st in BEARD:
            if not only or st in only:m=beard(H,st);save(H,f'beard_{st}_{S}',m);print('beard',st,len(m['v']),flush=True)
    for st in BROW:
        if not only or st in only:save(H,f'brow_{st}_{S}',brow(H,st))
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:]
    if a[0]=='tex':strands()
    else:build(a[0],a[1:])
