"""Headgear and jewellery, modelled from code. Original shapes after finds and pictures of the 9th century.
gear.py -- m|f name ...      head pieces follow the face, body pieces follow bones and body shapes"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,mh,raw,masks,groom,garments as G
from mathutils.bvhtree import BVHTree
from mathutils import Vector
nz=groom.nz;ss=masks.ss;tau=2*np.pi
class Kit:
    def __init__(s):s.V=[];s.F=[];s.U=[];s.S=[];s.E=[];s.n=0
    def add(s,V,F,U,slot,edge=None):
        V=np.asarray(V,float);U=np.asarray(U,float);s.V.append(V);s.U.append(U);s.F+=[[i+s.n for i in f] for f in F];s.S.append(np.full(len(V),slot));s.E.append(np.ones(len(V)) if edge is None else np.clip(edge,0,1));s.n+=len(V)
    def grid(s,P,slot,close=False,uv=None,edge=None,flip=False):
        """P rows x cols x 3; the seam column is repeated so uv stays clean"""
        P=np.asarray(P,float)
        if close:P=np.concatenate([P,P[:,:1]],1);uv=None if uv is None else np.concatenate([uv,uv[:,:1]],1);edge=None if edge is None else np.concatenate([edge,edge[:,:1]],1)
        r,c=P.shape[:2]
        if uv is None:
            du=np.linalg.norm(np.diff(P,axis=1,prepend=P[:,:1]),axis=2);k=int(np.argmax(du.sum(1)));u=np.cumsum(du[k]);dv=np.linalg.norm(np.diff(P,axis=0,prepend=P[:1]),axis=2).mean(1);uv=np.stack(np.broadcast_arrays(u[None]-u[-1]/2,np.cumsum(dv)[:,None]),2)
        F=[[i*c+j,i*c+j+1,(i+1)*c+j+1,(i+1)*c+j] for i in range(r-1) for j in range(c-1)]
        if flip:F=[f[::-1] for f in F]
        s.add(P.reshape(-1,3),F,uv.reshape(-1,2),slot,None if edge is None else edge.reshape(-1))
    def tube(s,X,r,slot,k=8,close=False,flat=1.,up=None,twist=0):
        X=np.asarray(X,float);n=len(X);T=nz(np.roll(X,-1,0)-np.roll(X,1,0)) if close else nz(np.gradient(X,axis=0));up=np.array([0,1.,0]) if up is None else np.asarray(up,float)
        a=nz(np.cross(T,np.broadcast_to(up,T.shape)));b=np.cross(a,T);t=np.arange(k+1)/k*tau;R=np.broadcast_to(np.asarray(r,float),(n,))[:,None];th=t[None]+twist*np.arange(n)[:,None]
        P=X[:,None]+a[:,None]*(np.cos(th)*R)[...,None]+b[:,None]*(np.sin(th)*R*flat)[...,None]
        if close:P=np.concatenate([P,P[:1]],0)
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,0],axis=0),axis=1))];uv=np.stack(np.broadcast_arrays(l[:,None],t[None]*R.mean()),2);s.grid(P,slot,uv=uv,flip=True)
    def ball(s,c,r,slot,k=8,sq=(1,1,1),frame=None):
        t=np.linspace(-np.pi/2,np.pi/2,max(4,k*3//4));a=np.arange(k+1)/k*tau;P=np.stack([np.cos(t)[:,None]*np.sin(a)[None]*sq[0],np.broadcast_to(np.sin(t)[:,None]*sq[1],(len(t),k+1)),np.cos(t)[:,None]*np.cos(a)[None]*sq[2]],2)*r
        if frame is not None:P=P@frame
        s.grid(P+np.asarray(c),slot)
    def lathe(s,c,frame,prof,slot,k=28,shape=lambda a:1.):
        """prof (radius,height) around frame z; frame rows x,y,z"""
        a=np.arange(k+1)/k*tau;m=shape(a);P=np.array([[c+frame[0]*np.cos(t)*r*q+frame[1]*np.sin(t)*r*q+frame[2]*h for t,q in zip(a,m*np.ones(k+1))] for r,h in prof]);U=np.array([[[np.cos(t)*r+.5,np.sin(t)*r+.5] for t in a] for r,h in prof]);s.grid(P,slot,uv=U)
    def out(s):
        V=np.concatenate(s.V);T=[]
        for f in s.F:T+=[[f[0],f[i],f[i+1]] for i in range(1,len(f)-1)]
        T=np.array(T);V0=np.round(V,5);_,inv=np.unique(V0,axis=0,return_inverse=True);inv=inv.ravel();n=np.zeros((inv.max()+1,3));fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);[np.add.at(n,inv[T[:,i]],fn) for i in range(3)];return V,nz(n[inv]),T,np.concatenate(s.U),np.concatenate(s.S),np.concatenate(s.E)
class Skull:
    def __init__(s,sex):
        s.plane=None;s.H=H=groom.Head(sex);s.sex=sex;V=H.V;s.eye=H.eye;s.k=H.k;ub=np.unique(H.T);P=V[ub];s.top=P[:,1].max();s.zc=(P[P[:,1]>s.eye[1]+.03][:,2].max()+P[P[:,1]>s.eye[1]+.03][:,2].min())/2
        import bmesh
        Q=P[(P[:,1]>s.eye[1]+.028)|((np.abs(P[:,0])<.058)&(P[:,1]>s.eye[1]-.07)&(P[:,2]<s.zc))];bm=bmesh.new();[bm.verts.new(tuple(p)) for p in Q];bmesh.ops.convex_hull(bm,input=bm.verts[:]);s.hull=BVHTree.FromBMesh(bm)
    def dirs(s,az,el,tilt=0):
        d=np.stack([np.sin(az)*np.cos(el),np.sin(el),np.cos(az)*np.cos(el)],-1);c,q=np.cos(tilt),np.sin(tilt);return np.stack([d[...,0],d[...,1]*c+d[...,2]*q,d[...,2]*c-d[...,1]*q],-1)
    def cap(s,az,el,off,rise=.048,tilt=.22):
        """points on the head at azimuth/elevation measured from the hat line"""
        if s.plane is None:s.plane=[0,s.eye[1]+rise,s.zc,tilt]
        az,el=np.broadcast_arrays(az,el);off=np.broadcast_to(off,az.shape);c=np.array([0,s.eye[1]+rise,s.zc]);D=s.dirs(az,el,tilt);sh=az.shape;D=D.reshape(-1,3);r=[]
        for d in D:
            h=s.hull.ray_cast(Vector(c)+Vector(d)*.5,-Vector(d));r.append(.5-h[3] if h[0] else .08)
        r=np.array(r).reshape(sh)
        for _ in range(2):r=np.maximum(r,.25*(np.roll(r,1,-1)+2*r+np.roll(r,-1,-1)))
        return c+D.reshape(sh+(3,))*(r+off)[...,None]
    def ring(s,off,rise=.048,tilt=.22,n=72,el=0.):
        az=np.arange(n)/n*tau-np.pi;return s.cap(az[None],np.full((1,n),el),off,rise,tilt)[0],az
    def write(s,name,K,meta=None):
        V,N,T,U,S,E=K.out();_,_,_,f,w=s.H.near(V);ids=s.H.Ti[f];c0=np.concatenate([ids,w[:,:1]],1);c1=np.concatenate([w[:,1:],np.zeros((len(V),2))],1);raw.write(f'{name}_{s.sex}',dict(morphs=[],head=True,plane=s.plane or [0,9,0,0],**(meta or {})),v=V[None],n=N[None],uv=U,idx=T,c0=c0,c1=c1,col=np.stack([S/8.,E,np.zeros(len(V)),np.ones(len(V))],1));print(name,s.sex,len(V),flush=True)
AZ=np.arange(72)/72*tau-np.pi
def dome(S,K,slot,off,el0=0,el1=np.pi/2-.01,rows=16,**k):
    el=np.linspace(el0,el1,rows);az,ee=np.meshgrid(AZ,el);o=off(az,ee) if callable(off) else off;P=S.cap(az,ee,o,**k);K.grid(P,slot,True,edge=np.clip((ee-el0)/.25,0,1));return P
def band(S,K,slot,h,off,rise=.048,tilt=.22,thick=.0022,flare=0.,n=96):
    az=np.arange(n)/n*tau-np.pi;R=S.cap(az[None],np.zeros((1,n)),off,rise,tilt)[0];up=S.dirs(np.zeros(1),np.full(1,np.pi/2),tilt)[0];o=nz(R-R.mean(0));P=np.array([R+up*h*v+o*(t*thick+flare*v) for v,t in((-.5,0),(-.5,1),(-.42,1.35),(.42,1.35),(.5,1),(.5,0))]);K.grid(P,slot,True);return R,up,o,az
def cone(S,K,slot,prof,off=.010,rise=.045,tilt=.16,n=72,lean=0.):
    """prof: (scale of the rim ring, height)"""
    az=np.arange(n)/n*tau-np.pi;R=S.cap(az[None],np.zeros((1,n)),off,rise,tilt)[0];c=R.mean(0);up=S.dirs(np.zeros(1),np.full(1,np.pi/2),tilt)[0];P=np.array([c+(R-c)*q+up*h+np.array([0,0,lean*h]) for q,h in prof]);K.grid(P,slot,True);return R,c,up,P
def disc(K,c,n,r,slot,slot2=None,gems=0,h=.004,up=(0,1,0)):
    n=nz(np.asarray(n,float));x=nz(np.cross(up,n));y=np.cross(n,x);f=np.array([x,y,n]);K.lathe(np.asarray(c),f,[(r,0),(r,h*.5),(r*.93,h*.8),(r*.86,h*.55),(r*.5,h*.7),(r*.42,h*1.1),(r*.02,h*1.3)],slot)
    if slot2 is not None:
        K.ball(np.asarray(c)+n*h*1.1,r*.26,slot2,8,(1,1,.6),f)
        for i in range(gems):a=i/gems*tau;K.ball(np.asarray(c)+(x*np.cos(a)+y*np.sin(a))*r*.68+n*h*.8,r*.13,slot2,6,(1,1,.7),f)
# ---------------------------------------------------------------- head pieces
def circlet(S,K):R,up,o,az=band(S,K,0,.017,.010,.055,.20)
def fillet(S,K):band(S,K,0,.026,.0085,.056,.20,.0016)
def diadem(S,K):
    R,up,o,az=band(S,K,0,.026,.011,.055,.18)
    for i in range(0,96,6):K.ball(R[i]+o[i]*.0026,.0044 if i%12 else .0062,1 if i%12 else 2,8,(1,1.1,1))
def crown(S,K):
    R,up,o,az=band(S,K,0,.030,.012,.058,.15)
    for i in range(0,96,6):K.ball(R[i]+o[i]*.0030,.0046 if i%12 else .0068,1 if i%12 else 2,8)
    for a in(48,0,24,72,60,36):
        big=a in(48,0,24,72);c=R[a]+up*.014+o[a]*.0015;x=nz(np.cross(up,o[a]));h=.030 if big else .018
        for dx,dy,r in((0,h*.80,.0085),(-.010,h*.45,.0065),(.010,h*.45,.0065)):K.ball(c+x*dx*(1 if big else .7)+up*dy,r*(1 if big else .75),0,10,(1,1.15,.35),np.array([x,up,o[a]]))
        K.tube([c-up*.002,c+up*h*.4,c+up*h*.8],[.005,.0035,.003],0,8,flat=.5,up=o[a])
        if big:K.ball(c+up*h*.80+o[a]*.002,.0034,2,8)
def stemma(S,K):
    R,up,o,az=band(S,K,0,.036,.012,.062,.12,flare=.004)
    for v in(-.42,.42):
        for i in range(0,96,2):K.ball(R[i]+o[i]*(.0026+.004*(v+.5))+up*.036*v,.0024,1,6)
    for i in range(0,96,8):K.ball(R[i]+o[i]*.0045,.0075 if i%16==0 else .0052,2 if i%16==0 else 3,8,(1,1.2 if i%16==0 else 1,1))
    t=np.linspace(0,np.pi,25);c=R.mean(0);
    for q in(48,24):P=np.array([c+(R[q]-c)*np.cos(a)+up*(.018+.082*np.sin(a)) for a in t]);K.tube(P,.0055,0,8,flat=.45,up=nz(np.cross(P[0]-P[-1],up)));[K.ball(p+up*.003,.0026,1,6) for p in P[2:-2:2]]
    tp=c+up*.104
    for d,l in((up,.022),(np.array([1.,0,0]),.013)):K.tube([tp+up*.012-d*l*.6,tp+up*.012,tp+up*.012+d*l*.6],[.0042,.0022,.0042],0,8,flat=.6,up=(0,0,1.))
    for q in(24,72):
        for j,dz in enumerate((-.012,0,.012)):
            p=R[q]+o[q]*.006-up*.018+np.array([0,0,dz]);L=9 if j==1 else 7
            for m in range(L):K.ball(p+np.array([o[q][0]*.0006*m,-.0068*m,0]),.0030 if m<L-1 else .0056,1 if m<L-1 else 2,6)
def cap_round(S,K):dome(S,K,0,lambda a,e:.010+.002*np.sin(6*a)*np.cos(e)**4);band(S,K,1,.022,.0125,.050,.22,.002)
def skullcap(S,K):dome(S,K,0,lambda a,e:.008,el0=.42,rise=.040,tilt=-.22)
def cap_tall(S,K):cone(S,K,0,[(1.,0),(1.01,.02),(1.,.06),(.97,.095),(.88,.120),(.66,.134),(.32,.140),(.01,.141)],.011,.050,.10);band(S,K,1,.022,.013,.052,.10,.002)
def pointed(S,K):
    w=lambda t:(1-t**1.55);t=np.linspace(0,1,18);cone(S,K,0,[(max(w(x),.012)*(1+.02*np.sin(x*16)),.235*x) for x in t],.012,.050,.16,lean=-.12);band(S,K,1,.030,.0145,.052,.16,.003)
def furhat(S,K):
    t=np.linspace(0,1,14);cone(S,K,0,[(max((1-x**2.2),.01),.150*x) for x in t],.012,.060,.14)
    n=72;R,az=S.ring(.016,.056,.14,n);up=S.dirs(np.zeros(1),np.full(1,np.pi/2),.14)[0];o=nz(R-R.mean(0));P=[]
    for a in np.linspace(-.5*np.pi,1.5*np.pi,15):P.append(R+o*(.010+.013*np.cos(a))[...,None]+up*(.023*np.sin(a)+.004) if False else R+o*(.010+.013*np.cos(a))+up*(.023*np.sin(a)+.004))
    K.grid(np.array(P),1,True)
def turban(S,K,bulk=1.,wr=11,seed=3):
    r=np.random.default_rng(seed);W=[]
    for i in range(wr):
        q=i/(wr-1);W.append((.02+.86*q**1.1+r.normal(0,.02),(.30 if i%2 else -.30)*(1-.55*q)+r.normal(0,.03),r.normal(0,.25),.25-.04*q,.034*np.sin(np.pi*(.08+.78*q))*bulk+r.normal(0,.0012),r.random()*.004))
    def off(a,e):
        o=np.full(a.shape,.010)
        for j,(e0,s,ph,w,b,l) in enumerate(W):
            c=e0+s*np.sin(a+ph)*.75+.10*np.cos(a);x=(e-c)/w;fold=.0032*np.sin(x*8+a*2+j)+.0018*np.sin(x*17-a*3+j*2);h=b+l+.011*np.sqrt(np.clip(1-x*x,0,1))+fold;o=np.maximum(o,np.where(np.abs(x)<1,h,0))
        return o
    global AZ;A0=AZ;AZ=np.arange(132)/132*tau-np.pi;dome(S,K,0,off,el0=-.12,rows=46,rise=.050,tilt=.20);AZ=A0;dome(S,K,1,.013,el0=.95,rise=.050,tilt=.2)
def turban_big(S,K):turban(S,K,1.7,13,8)
def headwrap(S,K):turban(S,K,.45,8,5)
def helm(S,K,h=.165,nasal=True,power=1.7,bands=4,off=.013):
    t=np.linspace(0,1,20);w=lambda x:max((1-x**power)**.72,.012);R,c,up,P=cone(S,K,0,[(w(x),h*x) for x in t],off,.050,.15);Rb,up,o,az=band(S,K,1,.024,off+.0005,.050,.15,.003,n=72)
    for q in range(bands):
        a=int(round(q*72/bands))%72;L=[]
        for j in range(20):
            p=P[j];cc=c+up*h*t[j];i0,i1=(a-3)%72,(a+3)%72;wd=min(1.,.25+w(t[j]));m=p[a];x=nz(p[i1]-p[i0]) if j<18 else L[-1][3];L.append((m,nz(m-cc) if j<19 else up,wd,x))
        G_=np.array([[m+x*s*.011*wd+n*z for s,z in((-1,0),(-1,.0026),(-.8,.0034),(.8,.0034),(1,.0026),(1,0))] for m,n,wd,x in L]);K.grid(G_,1)
        for j in range(1,17,3):m,n,wd,x=L[j];[K.ball(m+x*s*.007*wd+n*.0034,.0021,1,6) for s in(-1,1)]
    K.ball(c+up*(h+.002),.009,1,12,(1,.6,1));f=R[36]
    if nasal:
        L=.058;v=np.linspace(0,1,7);wd=.0085+.005*v**2;P2=[]
        for q,ww in zip(v,wd):
            m=f+o[36]*(.004+.013*q)+np.array([0,-.006-L*q,0]);P2.append([m+np.array([sx*ww,0,z]) for sx,z in((-1,-.002),(-.9,.001),(0,.0025),(.9,.001),(1,-.002))])
        K.grid(np.array(P2)[::-1],1)
    return R,c,up,o
def spangen(S,K):helm(S,K)
def helm_mail(S,K):helm(S,K,.16,True);aventail(S,K)
def helm_steppe(S,K):
    R,c,up,o=helm(S,K,.200,False,1.35,8);K.tube([c+up*.198,c+up*.235],[.006,.0035],1,10,up=(0,0,1.));aventail(S,K)
    r=np.random.default_rng(2)
    for i in range(46):
        a=r.random()*tau;d=np.array([np.cos(a),0,np.sin(a)]);t=np.linspace(0,1,7)[:,None];K.tube(c+up*.23+up*(.045*np.sin(t*2.2))+d*(.030*t+.006*r.random())+np.array([0,-1,-.4])*(.075*t**2.2),np.linspace(.0022,.0008,7),3,4,up=(1.,0,0))
def helm_spectacle(S,K):
    R,c,up,o=helm(S,K,.125,False,2.4,4);e=S.eye
    for sx in(-1,1):
        t=np.linspace(0,tau,25)[:-1];z=lambda x:.022-.9*np.abs(x)**1.6*1.3;X=np.array([[sx*(.034+.030*np.cos(a)),e[1]-.002+.024*np.sin(a),0] for a in t]);
        for p in X:h=S.H.bvh.ray_cast(Vector((p[0],p[1],.4)),Vector((0,0,-1)));p[2]=max(h[0][2] if h[0] else 0,e[2]+.002-abs(p[0])*.25)+.012
        X[:,2]=(np.roll(X[:,2],1)+np.roll(X[:,2],-1)+X[:,2])/3;K.tube(X,.0052,1,8,True,.6,up=(0,0,1.))
    f=R[36];K.tube([f+[0,-.008,.006],[0,e[1]+.012,f[2]+.012],[0,e[1]-.010,f[2]+.016],[0,e[1]-.034,f[2]+.022]],[.008,.009,.007,.0085],1,8,flat=.5,up=(0,0,1.))
def drape(S,K,slot,gap,length,off=.014,rise=.05,tilt=.2,start=-.02,flare=.18,frames=34,npl=9,pleat=.012,pinw=.03,bend=.4,col=.016,n=110,inner=.0,chin=0.):
    """cloth that hangs from a line on the head, dropped with the solver"""
    b=S.body;az=np.linspace(np.radians(gap),tau-np.radians(gap),n);step=.014;rows=int(length/step)+1;R=S.cap(az[None],np.full((1,n),start),off,rise,tilt)[0];o=nz((R-R.mean(0))*[1,0,1]);P=[]
    for r in range(rows):d=r*step;P.append(R+o*(flare*max(0,d-.05)+pleat*min(1,d/.08)*np.sin(npl*az))[:,None]+[0,-d,0]-np.stack([np.sign(R[:,0])*chin*min(d/.12,1)*np.clip(np.cos(az),0,1)*np.abs(R[:,0])*0,0*az,0*az],1))
    X=np.concatenate(P);F=[[r*n+k,(r+1)*n+k,(r+1)*n+k+1,r*n+k+1] for r in range(rows-1) for k in range(n-1)];d=np.repeat(np.arange(rows)*step,n);pin=ss(pinw,pinw*.3,d);X=settle(S,X,F,pin,frames,bend,col);g=X.reshape(rows,n,3);u=np.tile(np.arange(n)/(n-1),(rows,1));l=(az[-1]-az[0])*.13;K.grid(g,slot,uv=np.stack([(u-.5)*l,np.repeat((np.arange(rows)*step)[:,None],n,1)],2),edge=np.clip(np.minimum(np.minimum(u,1-u)*l,(rows-1)*step-d.reshape(rows,n))/.03,0,1),flip=True);return g
def settle(S,X,F,pin,frames,bend,col,mass=.25):
    b=S.body;Y=G.simulate(X,F,pin,(b.V*0+np.where((b.neck>.35)[:,None],b.V+b.N*(col*.45),b.M+b.MN*(col+.016)),[t for t in mh.BODY_T]),frames,mass,bend,16);X=np.where(np.isfinite(Y).all(1)[:,None],Y,X)
    return G.smooth_attr(X,F,1)
def aventail(S,K):drape(S,K,2,48,.22,.013,.050,.15,.02,.16,30,7,.003,.02,.2,.010)
def crownpatch(S,K,slot,off,rise,tilt,el0=-.03):dome(S,K,slot,off,el0=el0,rise=rise,tilt=tilt)
def hood(S,K,gap=38,length=.34,flare=.30,slot=0,off=.020,close=.075,tilt=.42,pleat=.006,npl=6,bend=.6,arch=.62):
    """ring sections swept from the face opening over the crown and down to the shoulders, then dropped with the solver"""
    n=104;az=np.linspace(np.radians(gap),tau-np.radians(gap),n);el=np.linspace(np.pi/2-.01,0,20);A,E=np.meshgrid(az,el);gp=np.radians(gap)*np.sqrt(np.clip(1-(el/arch)**2,0,1));A=np.array([np.linspace(q,tau-q,n) for q in gp]);sh=S.cap(A,E,off,.045,tilt);R=sh[-1];o=nz((R-R.mean(0))*[1,0,1]);step=.014;rows=int(length/step);d=np.arange(1,rows+1)*step
    low=np.array([R+o*(flare*max(0,x-.12)+pleat*np.sin(npl*az)*min(1,x/.1))[:,None]+[0,-x,0]+np.stack([-np.sign(np.sin(az))*ss(.05,.13,x)*np.clip(np.cos(az),0,1)*close,0*az,ss(.0,.10,x)*np.clip(np.cos(az),0,1)*.012],1) for x in d]);g=np.concatenate([sh,low]);nr=len(g);X=g.reshape(-1,3);F=[[r*n+k,(r+1)*n+k,(r+1)*n+k+1,r*n+k+1] for r in range(nr-1) for k in range(n-1)];rr=np.repeat(np.arange(nr),n);pin=ss(20,13,rr)
    X=settle(S,X,F,pin,34,bend,.016);g=X.reshape(nr,n,3);u=np.tile(np.arange(n)/(n-1),(nr,1));l=.52;hd=(nr-1-rr.reshape(nr,n))*step;K.grid(g,slot,uv=np.stack([(u-.5)*l,rr.reshape(nr,n)*step],2),edge=np.clip(np.minimum(np.minimum(u,1-u)*l,hd)/.03,0,1),flip=True)
def veil(S,K):hood(S,K,60,.40,.04,off=.016,close=.02,tilt=.36,pleat=.010,npl=11,bend=.25,arch=.72)
def veil_band(S,K):veil(S,K);band(S,K,1,.018,.0185,.062,.30)
def headscarf(S,K):hood(S,K);dome(S,K,1,.0115,el0=-.05,rows=10,el1=.7,rise=.052,tilt=.30)
def futou(S,K):
    """Tang gauze cap: low front, two rounded lobes behind, two hanging tails"""
    def off(a,e):f=np.cos(a);bk=np.clip(-f,0,1)**.8;return .009+.066*bk*np.exp(-((e-.78)/.34)**2)*(1-.42*np.exp(-(np.sin(a)/.16)**2))+.016*np.exp(-((e-1.25)/.3)**2)
    dome(S,K,0,off,rows=30,rise=.050,tilt=.12);R,up,o,az=band(S,K,1,.012,.0105,.052,.12,.0014)
    for sx in(-1,1):
        p=R[0]+[sx*.012,.0,-.006];t=np.linspace(0,1,14);X=np.array([p+[sx*(.022*np.sin(q*2.4)+.014*q),-.17*q+.012*np.sin(q*3),-.020*np.sin(q*np.pi)-.012] for q in t]);w=.011+.006*t;P=np.stack([X+np.stack([-w,0*w,0*w],1),X+[0,0,-.0018],X+np.stack([w,0*w,0*w],1)],1);K.grid(P,0)
    K.ball(R[0]+[0,.0,-.006],.010,0,10,(1.4,.8,.7))
def kanmuri(S,K):
    """Heian court cap: small cap, upright box for the topknot behind, long stiff tail"""
    dome(S,K,0,lambda a,e:.007+.0*a,el0=.30,rows=16,rise=.055,tilt=-.05);R,up,o,az=band(S,K,1,.014,.0085,.082,-.05,.0016);c=np.array([0,S.top-.010,S.zc-.050]);a=AZ[::3];pr=[]
    for y,q in((0,1.12),(.03,1.),(.075,.95),(.082,.85),(.083,.02)):pr.append(np.stack([np.sin(a)*.019*q,np.full(len(a),y),np.cos(a)*.026*q],1)+c)
    K.grid(np.array(pr),0,True);K.tube([c+[-.050,.018,0],c+[.050,.018,0]],.0024,2,8,up=(0,1.,0));t=np.linspace(0,1,18);X=np.array([c+[0,.030+.050*np.sin(q*2.6)-.33*q**1.6,-.020-.075*np.sin(np.clip(q*1.6,0,1)*np.pi/2)] for q in t]);w=.020+.008*t;K.grid(np.stack([X-np.stack([w,0*w,0*w],1),X+[0,0,-.003],X+np.stack([w,0*w,0*w],1)],1),0)
def mukuta(S,K,h=.17,tiers=5,wide=1.):
    R,up,o,az=band(S,K,0,.036,.011,.062,.10,flare=.006);c=R.mean(0)
    for i in range(0,96,4):K.ball(R[i]+o[i]*.0052,.0042 if i%8 else .0066,2 if i%8 else 1,8)
    pr=[]
    for t in range(tiers):q=.74*(1-t/tiers)**.85*wide;y=.016+h*t/tiers;st=h/tiers;pr+=[(q*1.06,y),(q*1.10,y+st*.18),(q*1.02,y+st*.34),(q*.90,y+st*.62),(q*.84,y+st*.95)]
    pr+=[(.10,h+.020),(.13,h+.028),(.07,h+.040),(.01,h+.050)];cone(S,K,0,pr,.010,.062,.10,60)
    for a in(48,0,24,72):
        x=nz(np.cross(up,o[a]));c2=R[a]+o[a]*.006+up*.018
        for k_ in range(5):q=(k_-2)*.45;K.ball(c2+x*np.sin(q)*.017+up*(.010+.022*np.cos(q)),.0075,0,8,(.7,1.35,.35),np.array([x,up,o[a]]))
        K.ball(c2+up*.012+o[a]*.002,.0062,1,8)
def khmer(S,K):mukuta(S,K,.13,4,.78)
def pins(S,K):
    """gold comb and long pins in high dressed hair"""
    t=S.top;
    for sx in(-1,1):
        for q in(.0,.45):a=np.array([sx*.045,t+.012+.02*q,S.zc-.012-.02*q]);d=nz(np.array([sx*1.,.32+q*.5,.1]));K.tube([a,a+d*.055],.0016,0,6,up=(0,0,1.));f=np.array([nz(np.cross(d,[0,0,1.])),d,[0,0,1.]]);[K.ball(a+d*.060+f[0]*np.cos(g)*.008+f[1]*np.sin(g)*.008,.0052,0,8,(1,1,.35),f) for g in np.arange(5)/5*tau];K.ball(a+d*.060+[0,0,.003],.0040,1,8);[K.ball(a+d*.058+[0,-.010-.008*m,0],.0027,2,6) for m in range(4)]
# earrings: anchor at the lobe
def lobe(S,sx):
    V=S.H.V;m=np.unique(S.H.T);P=V[m];e=S.eye;q=P[(P[:,0]*sx>.066*S.k)&(P[:,1]<e[1]+.012)&(P[:,1]>e[1]-.065)&(np.abs(P[:,2]-S.zc)<.05)];lo=q[np.argsort(q[:,1])[:max(3,len(q)//14)]];return lo.mean(0)+[sx*.002,.003,0]
def ear(S,K,kind):
    for sx in(-1,1):
        p=lobe(S,sx);r=.0085 if kind!='hoop' else .013;t=np.arange(20)/20*tau;K.tube([p+[0,-r+np.cos(a)*r+.002,np.sin(a)*r] for a in t],.0010 if kind!='hoop' else .0016,0,6,True,up=(1.,0,0))
        b=p+[0,-2*r+.001,0]
        if kind=='drop':[K.ball(b+[0,-.004-.0085*i,0],(.0036,.0046,.0056)[i],(0,1,2)[i],8) for i in range(3)]
        if kind=='moon':
            a=np.linspace(np.pi*.98,np.pi*2.02,17);K.tube([b+[0,.004+np.sin(q)*.013,np.cos(q)*.013] for q in a],.0008+.0052*np.sin((a-np.pi*.98)/(np.pi*1.04)*np.pi).clip(0),0,8,flat=.5,up=(1.,0,0));[K.ball(b+[0,.003+np.sin(q)*.021,np.cos(q)*.021],.0022,1,6) for q in a[2:-2:2]]
def ear_hoop(S,K):ear(S,K,'hoop')
def ear_drop(S,K):ear(S,K,'drop')
def ear_moon(S,K):ear(S,K,'moon')
def temple(S,K):
    """Slavic temple rings hanging from a band"""
    R,up,o,az=band(S,K,1,.022,.0085,.056,.20,.0016)
    for q in(22,26,70,74):
        for i in range(2):c=R[q]+o[q]*.006+[0,-.028-.026*i,0];t=np.linspace(.25,tau-.25,22);K.tube([c+[0,np.cos(a)*.0135,np.sin(a)*.0135] for a in t],.0016,0,6,up=(1.,0,0));K.ball(c+[0,-.0135,0],.0034,0,8)
def nosering(S,K):
    n=S.H.nose;t=np.linspace(.4,tau-.4,18);p=n+[.0135,-.004,-.010];K.tube([p+[np.sin(a)*.0045,np.cos(a)*.005,0] for a in t],.0008,0,6,up=(0,0,1.));K.ball(p+[.0015,-.005,.001],.0020,0,6)
HEAD=dict(circlet=circlet,fillet=fillet,diadem=diadem,crown=crown,stemma=stemma,cap=cap_round,skullcap=skullcap,captall=cap_tall,pointed=pointed,furhat=furhat,turban=turban,turbanbig=turban_big,headwrap=headwrap,helm=spangen,helmmail=helm_mail,helmsteppe=helm_steppe,helmspec=helm_spectacle,veil=veil,veilband=veil_band,hood=hood,headscarf=headscarf,futou=futou,kanmuri=kanmuri,mukuta=mukuta,khmer=khmer,pins=pins,earhoop=ear_hoop,eardrop=ear_drop,earmoon=ear_moon,temple=temple,nosering=nosering)
# ---------------------------------------------------------------- body pieces
class Torso:
    def __init__(s,sex):s.b=b=G.Body(sex);s.sex=sex;s.notch=np.array([0,b.y_neck-.075,0]);s.zn=b.J[G.B('neck_01'),2]
    def surf(s,p,off=.0):
        l,n,f,_=s.b.mbvh.find_nearest(Vector(p));n=nz(s.b.MN[mh.BODY_T[f]].mean(0));return np.array(l)+n*off,n
    def loop(s,r,drop,off,n=96,back=.0,wide=1.):
        """necklace line: circle around the neck base sagging in front, laid on the chest"""
        a=np.arange(n)/n*tau-np.pi;y0=s.b.y_neck-.030;P=[]
        for t in a:
            f=max(np.cos(t),0);p=np.array([np.sin(t)*r*wide*(1-.35*f*f*min(drop/.12,1)),y0-drop*f**1.6+back*max(-np.cos(t),0),s.zn+np.cos(t)*r*.95+(.05*f)]);P.append(s.surf(p,off)[0])
        P=np.array(P)
        for _ in range(3):P=(np.roll(P,1,0)+2*P+np.roll(P,-1,0))/4
        return P
    def even(s,P,n):
        Q=np.concatenate([P,P[:1]]);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))];u=(np.arange(n)+.5)/n*l[-1];return np.stack([np.interp(u,l,Q[:,i]) for i in range(3)],1),l[-1]
    def write(s,name,K):
        V,N,T,U,S,E=K.out();b=s.b;f=[b.bvh.find_nearest(Vector(p)) for p in V];t=mh.BODY_T[[x[2] for x in f]];w=groom.bary(np.array([x[0] for x in f]),*(b.V[t[:,i]] for i in range(3)));g=lambda A:np.einsum('ij,ijk->ik',w,A[t]);W=g(mh.W);o=np.argsort(-W,1)[:,:4];ww=np.take_along_axis(W,o,1);ww/=ww.sum(1,keepdims=True);D=[V]+[V+g(b.D[k]) for k in mh.BODY_MORPHS]
        raw.write(f'{name}_{s.sex}',dict(morphs=mh.BODY_MORPHS),v=D,n=[N]*len(D),uv=U,idx=T,bi=o.astype(np.int32),bw=ww,col=np.stack([S/8.,E,np.zeros(len(V)),np.ones(len(V))],1));print(name,s.sex,len(V),flush=True)
def beads(T,K,r=.085,drop=.05,size=.0052,off=.020,mix=(0,1,2),two=False):
    P=T.loop(r,drop,off);L=T.even(P,8)[1];n=int(L/(size*2.05));Q,_=T.even(P,n);rg=np.random.default_rng(3)
    for i,p in enumerate(Q):K.ball(p,size*(.85+.35*rg.random()),mix[rg.integers(len(mix))],7,(1,.85+.3*rg.random(),1))
    return P
def n_beads(T,K):beads(T,K)
def n_beads2(T,K):beads(T,K,.085,.045);beads(T,K,.092,.085,.0044);beads(T,K,.10,.125,.0056)
def n_pearls(T,K):beads(T,K,.080,.030,.0038,mix=(1,));P=beads(T,K,.086,.060,.0044,mix=(1,));m=np.argmin(P[:,1]);K.ball(P[m]+[0,-.012,.003],.0085,2,10,(1,1.3,.6))
def n_torc(T,K):
    P=T.loop(.078,.018,.022);k=np.argmin(P[:,1]);P=np.roll(P,-k,0)[3:-3];K.tube(P,.0056,0,10,twist=.9,flat=.85);[K.ball(P[i],.0092,0,10) for i in(0,-1)]
def chain(T,K,drop,off=.021):P=T.loop(.088,drop,off);K.tube(P,.0016,0,6,True);m=np.argmin(P[:,1]);return T.surf(P[m]+[0,-.004,0],off)
def n_cross(T,K):
    p,n=chain(T,K,.105);c=p+[0,-.022,.002]
    for d,l in(((0,1.,0),.019),((1.,0,0),.0145)):d=np.array(d);K.tube([c-d*l,c-d*l*.3,c+d*l*.3,c+d*l],[.0062,.0036,.0036,.0062],0,8,flat=.38,up=(0,0,1.))
    K.ball(c+[0,0,.002],.0042,1,8)
def n_hammer(T,K):p,n=chain(T,K,.10);c=p+[0,-.016,.002];K.tube([c+[0,.012,0],c+[0,-.004,0]],[.0032,.0042],0,8,flat=.6,up=(0,0,1.));K.tube([c+[-.016,-.008,0],c+[-.010,-.007,0],c+[0,-.012,0],c+[.010,-.007,0],c+[.016,-.008,0]],[.0042,.0062,.0082,.0062,.0042],0,8,flat=.5,up=(0,0,1.))
def n_amulet(T,K):p,n=chain(T,K,.10);c=p+[0,-.010,.002];K.tube([c+[0,.006,0],c+[0,.002,0],c+[0,-.016,0],c+[0,-.0175,0]],[.0025,.0040,.0165,.0150],0,14,flat=.24,up=(0,0,1.));K.ball(c+[0,-.009,.004],.0036,1,10);[K.ball(c+[s*.011,-.0225,0],.0026,1,6) for s in(-1,0,1)] # triangular case with three beads
def n_collar(T,K):
    """broad jewelled collar of the imperial court"""
    rows=[T.loop(r,d,o) for r,d,o in((.076,.012,.018),(.090,.030,.022),(.104,.050,.024),(.120,.070,.024),(.134,.088,.022))];K.grid(np.array(rows)[::-1],0,True)
    for q,rr,slot,n in((0,.0032,1,70),(4,.0036,1,110),(2,.0068,2,34)):
        Q,_=T.even(rows[q],n)
        for i,p in enumerate(Q):K.ball(p+[0,0,.0015],rr,slot if slot==1 else(2 if i%2 else 3),7)
def n_plates(T,K):
    """layered gold necklace of South and South-East Asia"""
    for r,d,n,s in((.082,.022,44,.0056),(.092,.052,46,.0068),(.105,.092,44,.0082)):
        P=T.loop(r,d,.012);K.tube(P,.0022,0,6,True);Q,_=T.even(P,n);[K.ball(p+[0,-s*.8,.001],s,0 if i%3 else 1,8,(.62,1.1,.45)) for i,p in enumerate(Q)]
def cloakpin(T,K,kind):
    j=__import__('json').load(open(f'{raw.OUT}/cloak_{T.sex}.json'))['arrays'];rd=lambda k:np.fromfile(f'{raw.OUT}/cloak_{T.sex}.bin','<f4',count=j[k][1]//4,offset=j[k][0]).reshape(j[k][3]);V=rd('v')[0];N=rd('n')[0];c1=rd('c1');c0=rd('c0');m=(c1[:,0]>.045)&(c1[:,0]<.09)&(c0[:,3]<.012);p=V[m][np.argsort(-V[m][:,2])[:12]].mean(0);nn=nz(np.array([p[0]*2.2,.75,.75]))
    if kind=='disc':disc(K,p+nn*.010,nn,.028,0,1,6,.007)
    else:
        x=nz(np.cross([0,1,0],nn));y=np.cross(nn,x);t=np.linspace(-np.pi*1.36,np.pi*.36,30);c=p+nn*.013;K.tube([c+(x*np.cos(a)+y*np.sin(a))*.026 for a in t],.0034,0,8,up=nn);[K.ball(c+(x*np.cos(a)+y*np.sin(a))*.026,.0062,1,8) for a in(t[0],t[-1])];K.tube([c-y*.045+nn*.004,c+y*.040+nn*.004],[.0011,.0022],0,6,up=nn)
def b_disc(T,K):cloakpin(T,K,'disc')
def b_ring(T,K):cloakpin(T,K,'ring')
def b_oval(T,K):
    """pair of oval brooches with strings of beads between them"""
    pp=[]
    for sx in(-1,1):
        p,n=T.surf(np.array([sx*.090,T.notch[1]-.055,.16]),.016);pp.append(p);x=nz(np.cross([0,1,0],n));f=np.array([x,np.cross(n,x),n]);K.lathe(p,f,[(.030,0),(.030,.004),(.027,.011),(.018,.017),(.008,.020),(.001,.021)],0,28,lambda a:1/np.sqrt((np.cos(a)/.72)**2+(np.sin(a))**2));[K.ball(p+f[0]*u*.72+f[1]*v+n*w,.0036,0,8) for u,v,w in((0,0,.020),(.017,0,.012),(-.017,0,.012),(0,.017,.012),(0,-.017,.012))]
    r=np.random.default_rng(1)
    for q in range(3):
        a,b=pp[0]+[.014,-.012,0],pp[1]+[-.014,-.012,0];n=17+q*3
        for i in range(n):t=(i+.5)/n;w=a*(1-t)+b*t+np.array([0,-(.022+.026*q)*4*t*(1-t),0]);p,_=T.surf(w,.020);K.ball(p,.0046*(.8+.4*r.random()),1+r.integers(3),7)
def armring(T,K):
    for side,sx in(('l',1),('r',-1)):
        b=T.b;a,e,w=b.armax(side);d=nz(w-e);c=e+(w-e)*.80
        for q in range(3):
            x=nz(np.cross(d,[0,0,1.]));y=np.cross(d,x);R=[]
            for t in np.arange(28)/28*tau:u=x*np.cos(t)+y*np.sin(t);h=b.bvh.ray_cast(Vector(c+u*.1),-Vector(u));R.append(.1-h[3] if h[0] else .03)
            R=np.array(R);R=(R+np.roll(R,1)+np.roll(R,-1))/3+.004;K.tube([c+(x*np.cos(t)+y*np.sin(t))*r for t,r in zip(np.arange(28)/28*tau,R)],.0034,0,8,True,up=d);c=c-d*.010
def armlet(T,K):
    for side,sx in(('l',1),('r',-1)):
        b=T.b;a,e,w=b.armax(side);d=nz(e-a);c=a+(e-a)*.62;x=nz(np.cross(d,[0,0,1.]));y=np.cross(d,x);R=[]
        for t in np.arange(32)/32*tau:u=x*np.cos(t)+y*np.sin(t);h=b.bvh.ray_cast(Vector(c+u*.13),-Vector(u));R.append(.13-h[3] if h[0] else .05)
        R=np.array(R);R=(R+np.roll(R,1)+np.roll(R,-1))/3+.004;X=np.array([c+(x*np.cos(t)+y*np.sin(t))*r for t,r in zip(np.arange(32)/32*tau,R)]);K.tube(X,.0062,0,8,True,.55,up=nz(X-c)[0]);[K.ball(X[i]+nz(X[i]-c)*.004,.006,1,8) for i in range(0,32,8)]
BODY=dict(beads=n_beads,beads3=n_beads2,pearls=n_pearls,torc=n_torc,cross=n_cross,hammer=n_hammer,amulet=n_amulet,maniakis=n_collar,plates=n_plates,broochdisc=b_disc,broochring=b_ring,broochoval=b_oval,armring=armring,armlet=armlet)
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:];S=None;T=None;import traceback
    for k in a[1:]:
        try:
            K=Kit()
            if S:S.plane=None
            if k in HEAD:
                if S is None:S=Skull(a[0]);S.body=T.b if T else G.Body(a[0])
                HEAD[k](S,K);S.write('hat_'+k,K)
            else:
                if T is None:T=Torso(a[0])
                BODY[k](T,K);T.write('jewel_'+k,K)
        except Exception:print('Error in',k);traceback.print_exc()
