"""Clothing cut from the body, then dropped with Blender's cloth solver. Original geometry only."""
import sys,os,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,mh,raw,bpy,masks
from mathutils.bvhtree import BVHTree
from mathutils import Vector
nz=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-9);ss=masks.ss
B=mh.ORDER.index
class Body:
    def __init__(s,sex):
        z=np.load(f'{raw.OUT}/morph_{sex}.npz');s.sex=sex;s.names=list(z['names']);s.all=z['v'].astype(float);s.V=s.all[0];s.J=z['j'][0].astype(float);s.N=mh.normals(s.V,mh.BODY_T)
        s.D={n:s.all[s.names.index(n)]-s.V for n in mh.BODY_MORPHS};s.h=s.V[mh.GROUP_V['body'],1].max()
        W=mh.W;s.arm=sum(W[:,B(b)] for b in mh.ORDER if any(b.startswith(k) for k in('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')));s.hand=sum(W[:,B(b)] for b in mh.ORDER if any(b.startswith(k) for k in('hand','index','middle','ring','pinky','thumb')))
        s.leg=sum(W[:,B(b)] for b in mh.ORDER if any(b.startswith(k) for k in('thigh','calf','foot','ball')));s.neck=W[:,B('head')]+W[:,B('neck_01')]
        s.y_belt=s.J[B('spine_01'),1]+.03;s.y_neck=s.J[B('neck_01'),1]
        s.bvh=BVHTree.FromPolygons([tuple(p) for p in s.V],[tuple(int(i) for i in t) for t in mh.BODY_T])
        s.mannequin()
    def mannequin(s):
        """tailor's dummy: cloth spans the hollows of the chest and back instead of clinging to them"""
        V=s.V;sh=s.J[B('upperarm_l')];ub=np.unique(np.concatenate([[c[0] for c in f] for f in mh.BODY_F]));t=np.zeros(len(V),bool);t[ub]=True;t&=(s.arm<.3)&(s.neck<.3);z0=s.J[B('spine_02'),2];ys=np.arange(s.y_belt-.22,sh[1]+.02,.01);A=np.linspace(-np.pi,np.pi,120,endpoint=False);dirs=np.stack([np.sin(A),np.cos(A)],1);C=np.cos(A[:,None]-A[None]);R=[]
        for y in ys:
            Q=V[t&(np.abs(V[:,1]-y)<.013)][:,[0,2]]-[0,z0];h=(Q@dirs.T).max(0);r=np.where(C>.05,h[None]/np.maximum(C,.05),9).min(1);R.append(r)
        R=np.array(R)
        for i in range(len(ys)-2,-1,-1):
            if ys[i]>s.y_belt+.03:R[i]=np.maximum(R[i],R[i+1]-(.0020 if s.sex=='f' else .0028))
        for _ in range(12 if s.sex=='f' else 5):R=(np.roll(R,1,1)+2*R+np.roll(R,-1,1))/4;R[1:-1]=(R[:-2]+2*R[1:-1]+R[2:])/4
        R+=.004 if s.sex=='f' else .002
        s.ring=(ys,A,R,z0);M=V.copy();k=np.where(t&(V[:,1]>ys[0])&(V[:,1]<ys[-1]))[0];q=V[k];a=np.arctan2(q[:,0],q[:,2]-z0);rho=np.hypot(q[:,0],q[:,2]-z0);r=s.radius(q[:,1],a);f=ss(sh[1]-.0,sh[1]-.07,q[:,1])*ss(s.y_belt-.22,s.y_belt-.12,q[:,1]);n=rho+(r-rho)*f;M[k,0]=np.sin(a)*n;M[k,2]=z0+np.cos(a)*n
        F=[[c[0] for c in f] for f in mh.BODY_F];w=np.clip(1-s.neck*3,0,1)*np.clip(1-s.hand*2,0,1)*ss(.14,.22,V[:,1]);X=smooth_attr(M,F,9);X2=smooth_attr(X,F,22);tw=(ss(sh[1]-.02,sh[1]-.09,V[:,1])*ss(s.y_belt,s.y_belt+.06,V[:,1])*np.clip(1-s.arm*3,0,1))[:,None];X=M+(X-M)*w[:,None];X=X+(X2-X)*tw;N=mh.normals(X,mh.BODY_T);X+=N*(np.maximum(((M-X)*N).sum(1),0)*.6*(1-tw[:,0])+.006*tw[:,0])[:,None];s.M=X;s.MN=mh.normals(X,mh.BODY_T)
        s.mbvh=BVHTree.FromPolygons([tuple(p) for p in s.M],[tuple(int(i) for i in t) for t in mh.BODY_T])
    def radius(s,y,a):
        ys,A,R,_=s.ring;i=np.clip((np.asarray(y)-ys[0])/.01,0,len(ys)-1.001);i0=i.astype(int);fi=i-i0;j=((np.asarray(a)+np.pi)/(2*np.pi)*len(A))%len(A);j0=j.astype(int)%len(A);fj=j-j.astype(int);j1=(j0+1)%len(A);g=lambda i_:R[i_,j0]*(1-fj)+R[i_,j1]*fj;return g(i0)*(1-fi)+g(i0+1)*fi
    def armax(s,side):
        a,b,c=(s.J[B(f'{n}_{side}')] for n in('upperarm','lowerarm','hand'));return a,b,c
    def armframe(s,P,side):
        """distance along the arm (m), radial vector"""
        a,b,c=s.armax(side);L1=np.linalg.norm(b-a);L2=np.linalg.norm(c-b);o=[]
        for p0,p1,l,st in((a,b,L1,0),(b,c,L2,L1)):
            d=(p1-p0)/l;t=(P-p0)@d;q=p0+np.clip(t,-.3 if st==0 else 0,l if st==0 else l+.1)[:,None]*d;o.append((st+t,P-q,np.linalg.norm(P-q,axis=1),q,np.repeat(d[None],len(P),0)))
        m=o[0][2]<=o[1][2];f=lambda i:np.where(m if o[0][i].ndim==1 else m[:,None],o[0][i],o[1][i]);return f(0),f(1),f(3),f(4),L1+L2
def cc(V,F):
    """one Catmull-Clark step on plain quads"""
    E={};vf={};ve={}
    for fi,f in enumerate(F):
        for k in range(len(f)):
            e=(min(f[k],f[k-1]),max(f[k],f[k-1]));E.setdefault(e,[]).append(fi);vf.setdefault(f[k],[]).append(fi)
    for e in E:
        for x in e:ve.setdefault(x,[]).append(e)
    fc=np.array([V[f].mean(0) for f in F]);O=[];vi={};ei={}
    for v in vf:
        b=[e for e in ve[v] if len(E[e])==1];vi[v]=len(O);n=len(vf[v])
        if b:O.append(V[v]*.75+sum((V[e[0]]+V[e[1]]-V[v]) for e in b)/len(b)*.25)
        else:O.append(V[v]*(n-3)/n+fc[vf[v]].mean(0)/n+2/n*np.mean([(V[e[0]]+V[e[1]])/2 for e in ve[v]],0))
    f0=len(O);O+=list(fc)
    for e,fs in E.items():ei[e]=len(O);m=(V[e[0]]+V[e[1]])/2;O.append(m if len(fs)==1 else m*.5+fc[fs].mean(0)*.5)
    N=[]
    for fi,f in enumerate(F):
        for k in range(len(f)):
            a,b,z=f[k],f[(k+1)%len(f)],f[k-1];N.append([vi[a],ei[(min(a,b),max(a,b))],f0+fi,ei[(min(a,z),max(a,z))]])
    return np.array(O),N
def loops(F):
    c={}
    for f in F:
        for k in range(len(f)):e=(f[k],f[(k+1)%len(f)]);c[e]=1
    nx={a:b for a,b in c if (b,a) not in c};o=[]
    while nx:
        s=next(iter(nx));l=[s];x=nx.pop(s)
        while x!=s and x in nx:l.append(x);x=nx.pop(x)
        o.append(l)
    return o
def tris(F):return np.array([[f[0],f[k],f[k+1]] for f in F for k in range(1,len(f)-1)],np.int32)
def simulate(V,F,pin,col,frames=42,mass=.3,bend=.6,stiff=18,dist=.004,air=1.,shrink=0.):
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.gravity=(0,-9.81,0)
    def obj(n,v,f):
        m=bpy.data.meshes.new(n);m.from_pydata([tuple(p) for p in v],[],[tuple(int(i) for i in t) for t in f]);o=bpy.data.objects.new(n,m);sc.collection.objects.link(o);return o
    b=obj('body',*col);b.modifiers.new('c','COLLISION');b.collision.thickness_outer=.003;b.collision.thickness_inner=.05;b.collision.cloth_friction=12;b.collision.damping=.6
    c=obj('cloth',V,F);g=c.vertex_groups.new(name='pin')
    for i,w in enumerate(pin):
        if w>.001:g.add([i],float(min(w,1)),'REPLACE')
    m=c.modifiers.new('cloth','CLOTH');s=m.settings;s.quality=7;s.mass=mass;s.tension_stiffness=s.compression_stiffness=stiff;s.shear_stiffness=stiff*.35;s.bending_stiffness=bend;s.tension_damping=s.compression_damping=6;s.air_damping=air;s.vertex_group_mass='pin';s.pin_stiffness=1.;s.shrink_min=shrink
    k=m.collision_settings;k.collision_quality=3;k.distance_min=dist;k.use_self_collision=False;m.point_cache.frame_start=1;m.point_cache.frame_end=frames;sc.frame_end=frames
    for f in range(1,frames+1):sc.frame_set(f)
    e=c.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();o=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',o);return o.reshape(-1,3)
def smooth_attr(A,F,n):
    T=tris(F);e=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0);d=np.zeros(len(A));np.add.at(d,e[:,0],1);np.add.at(d,e[:,1],1);A=A.copy();sh=(-1,)+(1,)*(A.ndim-1)
    for _ in range(n):S=np.zeros_like(A);np.add.at(S,e[:,0],A[e[:,1]]);np.add.at(S,e[:,1],A[e[:,0]]);A=A*.4+.6*S/np.maximum(d,1).reshape(sh)
    return A
def bind(b,V,F,rounds=14):
    f=[b.bvh.find_nearest(Vector(p)) for p in V];t=mh.BODY_T[[x[2] for x in f]];L=np.array([x[0] for x in f]);from_=lambda A:np.einsum('ij,ijk->ik',w,A[t])
    import groom;w=groom.bary(L,*(b.V[t[:,i]] for i in range(3)));D={k:smooth_attr(from_(d),F,rounds) for k,d in b.D.items()};W=smooth_attr(from_(mh.W),F,rounds//2);return D,W/W.sum(1,keepdims=True)
def pushout(b,V,off):
    """never closer to the skin than off"""
    for i,p in enumerate(V):
        l,n,f,d=b.mbvh.find_nearest(Vector(p))
        if d>.09:continue
        n3=b.MN[mh.BODY_T[f]].mean(0);s=(p-np.array(l))@n3;o=off if np.isscalar(off) else off[i]
        if s<o:V[i]=np.array(l)+n3*o
    return V
def finish(b,name,V,F,uvm,part,attr,meta=None,rounds=14,flip=False):
    """uvm: per face-corner metric uv; part: per vertex 0 body 1 left arm 2 right arm; attr n x 4: hem, neck, cuff distance, along-arm"""
    D,W=bind(b,V,F,rounds);T=tris(F);N=mh.normals(V,T);uvm=np.asarray(uvm,float);cor={};vi=[];uv=[];idx=[]
    for fi,f in enumerate(F):
        c=[]
        for k,v in enumerate(f):
            q=(v,round(uvm[fi,k,0],4),round(uvm[fi,k,1],4))
            if q not in cor:cor[q]=len(vi);vi.append(v);uv.append(uvm[fi,k])
            c.append(cor[q])
        idx+=[[c[0],c[k],c[k+1]] for k in range(1,len(c)-1)]
    vi=np.array(vi);uv=np.array(uv);pt=part[vi];at=np.zeros_like(uv)
    for p,(x0,x1,y0,y1) in{0:(.004,.64,.004,.996),1:(.65,.82,.004,.996),2:(.83,.996,.004,.996),3:(.004,.64,.004,.996)}.items():
        m=pt==p
        if m.any():lo,hi=uv[m].min(0),uv[m].max(0);at[m]=[x0,y0]+(uv[m]-lo)/np.maximum(hi-lo,1e-6)*[x1-x0,y1-y0]
    P=[V];Q=[N]
    for k in mh.BODY_MORPHS:P.append(V+D[k]);Q.append(mh.normals(V+D[k],T))
    o=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,o,1);w/=w.sum(1,keepdims=True)
    c0=np.concatenate([V,attr[:,:1]],1);c1=np.concatenate([attr[:,1:4],part[:,None]],1)
    raw.write(f'{name}_{b.sex}',{'morphs':mh.BODY_MORPHS,**(meta or {})},v=[x[vi] for x in P],n=[x[vi] for x in Q],uv=uv,uv2=at,idx=np.array(idx),bi=o[vi].astype(np.int32),bw=w[vi],c0=c0[vi],c1=c1[vi])
    print(name,b.sex,len(vi),len(idx),flush=True)
def corner_uv(b,V,F,part,R=.17,rowy=None):
    """trunk: cut like a real T shaped tunic at the shoulders (x / arc from the shoulder ridge) turning into a cylinder below; sleeves: around/along"""
    U=np.zeros((len(V),2));per=np.full(len(V),2*np.pi*R);tr=part==0;cy=np.arctan2(V[:,0],V[:,2])*R;y=rowy if rowy is not None else V[:,1];U[tr,1]=y[tr]
    sh=b.J[B('upperarm_l')];zr=sh[2];bn=b.arm<.6;xs=np.linspace(0,.24,25);yr=np.array([b.V[bn&(np.abs(np.abs(b.V[:,0])-x)<.016)&(b.V[:,1]<b.y_neck+.05),1].max(initial=sh[1]) for x in xs]);yr=np.minimum(yr,b.y_neck+.01)
    top_=ss(sh[1]-.16,sh[1]-.05,V[:,1]);ry=np.interp(np.abs(V[:,0]),xs,yr);arc=np.hypot(np.minimum(V[:,1]-ry,0),V[:,2]-zr);dy=y-V[:,1];ref=yr.max()
    U[tr,1]=(y*(1-top_)+(ref-arc+dy-(ref-ry)*.4)*top_)[tr];fr=cy*(1-top_)+V[:,0]*top_;pr_=2*np.pi*R;ba=(cy%pr_)*(1-top_)+(np.pi*R-V[:,0])*top_
    for p,side in((1,'l'),(2,'r')):
        m=part==p
        if m.any():
            s,r,_,d,_=b.armframe(V[m],side);sg=1 if p==1 else -1;out=np.array([sg,0,0.]);x=nz(out-d*(d@out)[:,None]);y_=np.cross(d,x);U[m,0]=np.arctan2((r*y_).sum(1),(r*x).sum(1))*.055;U[m,1]=-s;per[m]=2*np.pi*.055
    o=np.zeros((len(F),4,2))
    for i,f in enumerate(F):
        if part[f[0]]==0:
            q=U[f].copy();q[:,0]=fr[f] if V[f,2].mean()>zr else ba[f]
        else:q=U[f].copy()
        pr=per[f[0]]
        if len(set(part[f]))>1:
            for k in range(4):
                if part[f[k]]!=part[f[0]]:q[k]=q[0]
        q[:,0]+=np.where(q[:,0].max()-q[:,0]>pr/2,pr,0);o[i]=q
    return o
def belt(b,name,y,h,off,seg=112,bulge=.003,sag=0.):
    """leather belt or sash: ring around the trunk; uv = metres around / metres across"""
    th=np.arange(seg)/seg*2*np.pi-np.pi;ax=np.array([0,0,b.J[B('spine_01'),2]]);prof=[(0,.0),(.0,1.),(.18,1.25),(.5,1.45),(.82,1.25),(1.,1.),(1.,0)]
    R=np.max([b.radius(np.full(seg,yy),th) for yy in np.linspace(y,y+h,4)],0);ax[2]=b.ring[3]
    R=np.array(R);R=np.maximum(R,(np.roll(R,1)+np.roll(R,-1))/2)
    for _ in range(3):R=np.maximum((np.roll(R,1)+2*R+np.roll(R,-1))/4,R*.995)
    V=[];
    for k,(v,g) in enumerate(prof):
        r=R+off+bulge*(g-1);V.append(np.stack([np.sin(th)*r,np.full(seg,y+h*v)-sag*np.maximum(np.cos(th),0)**2,ax[2]+np.cos(th)*r],1))
    n=len(prof);V=np.concatenate(V);F=[];U=[];p=np.r_[0,np.cumsum(np.linalg.norm(np.diff(V[3*seg:4*seg],axis=0,append=V[3*seg:3*seg+1]),axis=1))];p-=p[seg//2]
    for k in range(n-1):
        for i in range(seg):j=(i+1)%seg;F.append([k*seg+i,k*seg+j,k*seg+seg+j,k*seg+seg+i]);U.append([[p[i],prof[k][0]*h],[p[i+1],prof[k][0]*h],[p[i+1],prof[k+1][0]*h],[p[i],prof[k+1][0]*h]])
    a=np.tile([9.,9,9,-1],(len(V),1));finish(b,name,V,F,U,np.zeros(len(V),int),a,dict(h=h,y=y,round=float(p[-1])),10)
def top(b,name,length=.45,sleeve=1.,ease=.012,blouse=.012,flare=.35,pleat=.03,npl=11,wide=0.,belt=True,collar=.80,cut=None,frames=42,col_inf=.0,bend=.5,mass=.3,sl_ease=.017,stiff=18,off=.006,rounds=14,shoulder_only=False):
    """tunic / gown / robe / armour. length = skirt below the cut line (m)"""
    if b.sex=='f' and name in('tunic','gown','robe','caftan'):ease+=.010;blouse=min(blouse,.006)
    V,N=b.M,b.MN;yc=cut or b.y_belt-.025;q=[[c[0] for c in f] for f in mh.BODY_F];L=np.linalg.norm(b.armax('l')[0]-b.armax('l')[1])+np.linalg.norm(b.armax('l')[1]-b.armax('l')[2])
    s=np.zeros(len(V))
    for p,side in((1,'l'),(2,'r')):
        m=(V[:,0]>0)==(p==1);s[m]=b.armframe(V[m],side)[0]
    isarm=b.arm>.5;lim=L*sleeve-.004
    ok=np.where(isarm,s<lim,(V[:,1]>yc)&(b.neck<collar));F=[f for f in q if all(ok[i] for i in f)]
    if sleeve<=0:F=[f for f in F if not any(b.arm[i]>.62 for i in f)]
    # keep the main connected piece
    adj={}
    for i,f in enumerate(F):
        for v in f:adj.setdefault(v,[]).append(i)
    seed=max(range(len(F)),key=lambda i:-abs(V[F[i],1].mean()-(yc+.2))-np.abs(V[F[i],0]).mean());st=[seed];seen={seed}
    while st:
        for v in F[st.pop()]:
            for j in adj[v]:
                if j not in seen:seen.add(j);st.append(j)
    F=[F[i] for i in sorted(seen)];u=sorted({v for f in F for v in f});m={v:i for i,v in enumerate(u)};X=V[u].copy();F=[[m[v] for v in f] for f in F]
    A=b.arm[u];nn=b.MN[u]
    X2,F2=cc(np.concatenate([X,nn,A[:,None],mh.W[u][:,[B('spine_03')]]],1),F);X=X2[:,:3];nn=nz(X2[:,3:6]);A=X2[:,6];F=F2
    lp=loops(F);hem=min(lp,key=lambda l:X[l,1].mean() if np.abs(X[l,0].mean())<.05 else 9);part=np.where(A>.5,np.where(X[:,0]>0,1,2),0)
    sa=np.zeros(len(X))
    for p,side in((1,'l'),(2,'r')):
        k=X[:,0]*(1 if p==1 else -1)>0;t,r,ax,d,_=b.armframe(X[k],side);sa[k]=t
        g=np.clip(t/lim,0,1);w=(A[k]>.35);rr=nz(r);e=sl_ease*(1-.45*g)+wide*g**1.6
        X[k]+=np.where(w[:,None],rr*e[:,None]+np.array([0,-1,0])*(wide*g**1.6*.75)[:,None],0)
    trunk=A<=.35;by=ss(b.y_belt+.0,b.y_belt+.09,X[:,1]);X[trunk]+=nn[trunk]*(ease+(blouse*by[trunk] if belt else blouse))[:,None] if belt else nn[trunk]*(ease+blouse)
    X[hem,1]=yc;H=X[hem];n=len(hem);rng=np.random.default_rng(4)
    # trunk skirt
    rows=max(2,int(round(length/.017))) if length>0 else 0;c=H.mean(0);th=np.arctan2(H[:,0]-c[0],H[:,2]-c[2]);rad=nz((H-c)*[1,0,1]);P=[X];FF=list(F);prev=np.array(hem);rowd=[];hipw=np.abs(b.V[(b.leg>.3)&(b.arm<.1),0]).max()
    ph=rng.random(3)*6
    for r in range(1,rows+1):
        t=r/rows;d=r*length/rows;hip=.045*ss(0,.12,d);pl=pleat*min(1,d/.12)*(np.sin(npl*th+ph[0]+t)+.5*np.sin((npl*1.7+.3)//1*th+ph[1]))
        Q=H+rad*(hip+flare*d*.55+pl)[:,None]+np.array([0,-d,0]);i0=sum(len(p) for p in P);P.append(Q);cur=np.arange(i0,i0+n);
        for k in range(n):a,z=k,(k+1)%n;FF.append([prev[z],prev[a],cur[a],cur[z]])
        prev=cur;rowd+=[d]*n
    X=np.concatenate(P);nb=len(P[0]);F=FF;part=np.r_[part,np.zeros(len(X)-nb,int)];sa=np.r_[sa,np.zeros(len(X)-nb)];A=np.r_[A,np.zeros(len(X)-nb)]
    drop=np.r_[np.where(part[:nb]==0,-(X[:nb,1]-yc),0),rowd] if rows else np.where(part==0,-(X[:,1]-yc),0)
    neckl=[l for l in lp if l is not hem and X[l,1].mean()>b.y_neck-.12 and abs(X[l,0].mean())<.04];nl=np.concatenate(neckl) if neckl else np.array([0]);nd=np.array([np.linalg.norm(X[nl]-x,axis=1).min() for x in X]) if neckl else np.ones(len(X))
    pin=np.maximum(ss(.035,.012,nd),0)
    if belt:pin=np.maximum(pin,(part==0)*ss(.022,.010,np.abs(X[:,1]-(b.y_belt-.018)))*(np.arange(len(X))<nb+2*n))
    if neckl: # neck lies on the body instead of standing away from it
        skin=BVHTree.FromPolygons([tuple(p) for p in b.V],[tuple(int(i) for i in t) for t in mh.BODY_T])
        for i in np.flatnonzero(nd<.085):
            l,n,_,d=skin.find_nearest(Vector(X[i]))
            if l is None:continue
            l=np.array(l);n=np.array(n);o=(X[i]-l)@n;w=np.clip((.085-nd[i])/.055,0,1);w=w*w*(3-2*w);X[i]=X[i]*(1-w)+(l+n*max(.0042,.0042+.30*o))*w
    ah=[l for l in lp if l is not hem and not any(l is q for q in neckl)] if sleeve<=0 else [];hd=None
    if ah:
        for l in ah:
            for _ in range(10):X[l]=(X[np.roll(l,1)]+2*X[l]+X[np.roll(l,-1)])/4
        hl=np.concatenate(ah);hd=np.array([np.linalg.norm(X[hl]-x,axis=1).min() for x in X])
    if sleeve>0 and wide<.02:pin=np.maximum(pin,(part>0)*ss(.02,.006,lim-sa)*.9)
    if frames:
        bf=[t for t in mh.BODY_T if b.neck[t].max()<.9];Y=simulate(X,F,pin,(b.M+b.MN*col_inf,bf),frames,mass,bend,stiff);bad=~np.isfinite(Y).all(1)|(np.linalg.norm(Y-X,axis=1)>.5);Y[bad]=X[bad];X=Y
    X=pushout(b,X,off+col_inf);X=smooth_attr(X,F,1);X=pushout(b,X,off+col_inf)
    uvm=corner_uv(b,X,F,part,rowy=-drop);att=np.stack([np.where(part==0,length-drop,9),nd,np.where(part>0,lim-sa,9) if hd is None else hd,np.where(part>0,sa,-1)],1)
    finish(b,name,X,F,uvm,part,att,dict(belt=b.y_belt-.018,hem=yc-length,sleeve=lim if sleeve>0 else 0,cut=yc),rounds);return X,F
def cloak(b,name,length=.95,gap=(0,40),r_top=.075,frames=60,spread=.36,npl=9,pleat=.02,bend=.7,mass=.35,inf=.03,fall=0.,collar_y=.0):
    """gap=(centre azimuth, half width) of the opening"""
    n=150;g0,gh=np.radians(gap[0]),np.radians(gap[1]);th=np.linspace(g0+gh,g0+2*np.pi-gh,n);yn=b.y_neck+.005+collar_y;c=np.array([0,yn,b.J[B('neck_01'),2]+.005]);S=length+.24;rows=int(S/.016);P=[]
    sh=np.abs(b.J[B('upperarm_l'),0])+.06
    for r in range(rows+1):
        d=r/rows*S;rr=r_top+min(d,.26)*(1.02 if d<.26 else 1);k=np.clip((d-.26)/max(S-.26,.01),0,1);y=yn-min(d,.26)*.30-max(d-.26,0);R=(r_top+min(d,.26)*.98)+k*(spread-.33)+pleat*k*np.sin(npl*th);ex=np.stack([np.sin(th)*R*1.0,np.zeros(n),np.cos(th)*R*.72],1);P.append(c*[1,0,1]+ex+[0,y,0])
    X=np.concatenate(P);F=[[r*n+k,(r+1)*n+k,(r+1)*n+k+1,r*n+k+1] for r in range(rows) for k in range(n-1)];d=np.repeat(np.arange(rows+1)/rows*S,n);u=np.tile(np.arange(n)/(n-1),rows+1);pin=ss(.03,.005,d)
    bf=[t for t in mh.BODY_T if b.neck[t].max()<.97];Y=simulate(X,F,pin,(b.M+b.MN*inf,bf),frames,mass,bend,16);X=np.where(np.isfinite(Y),Y,X);X=pushout(b,X,inf*.85);X=smooth_attr(X,F,1)
    w=(th[-1]-th[0])*.30;U=np.stack([(u-.5)*w,-d],1);edge=np.minimum(u,1-u)*w;att=np.stack([np.minimum(S-d,edge),d,np.full(len(X),9.),np.full(len(X),-1.)],1);finish(b,name,X,F,U[np.array(F)],np.zeros(len(X),int),att,dict(),24)
def legs(b,name='trousers',ease=.012,lo=None):
    V=b.M;q=[[c[0] for c in f] for f in mh.BODY_F];y0=lo if lo is not None else b.J[B('foot_l'),1]+.0;ok=(V[:,1]<b.y_belt+.02)&(V[:,1]>y0)&(b.arm<.3);F=[f for f in q if all(ok[i] for i in f)];u=sorted({v for f in F for v in f});m={v:i for i,v in enumerate(u)};F=[[m[v] for v in f] for f in F]
    Z,F=cc(np.concatenate([V[u],b.MN[u]],1),F);X=Z[:,:3]+nz(Z[:,3:])*ease;r=np.random.default_rng(1);X=smooth_attr(X,F,3);X=pushout(b,X,.006);t=X[:,1];X[:,2]+=.0025*np.sin(t*95+np.sin(X[:,0]*40)*2)*ss(.62,.3,t);R=.075
    U=np.stack([np.arctan2(X[:,0]-np.sign(X[:,0])*.1,X[:,2])*R,X[:,1]],1);uvm=np.zeros((len(F),4,2))
    for i,f in enumerate(F):a=U[f].copy();a[:,0]+=np.where(a[:,0].max()-a[:,0]>np.pi*R,2*np.pi*R,0);uvm[i]=a
    finish(b,name,X,F,uvm,np.zeros(len(X),int),np.stack([X[:,1]-y0,np.full(len(X),9.),np.full(len(X),9.),np.full(len(X),-1.)],1),{},8)
def shoes(b,name,top_y=.10,ease=.007):
    V=b.V;q=[[c[0] for c in f] for f in mh.BODY_F];ok=(V[:,1]<top_y+.02)&(b.arm<.1);F=[f for f in q if all(ok[i] for i in f)];u=sorted({v for f in F for v in f});m={v:i for i,v in enumerate(u)};F=[[m[v] for v in f] for f in F];X=V[u].copy()
    import bmesh
    for sg in(-1,1):
        k=np.where((X[:,0]*sg>0)&(X[:,1]<.062))[0];bm=bmesh.new();[bm.verts.new(tuple(p)) for p in X[k]];r=bmesh.ops.convex_hull(bm,input=bm.verts[:]);hv=BVHTree.FromBMesh(bm);
        for i in k:X[i]=hv.find_nearest(Vector(X[i]))[0]
    X=smooth_attr(X,F,2);N=mh.normals(X,tris(F));Z,F=cc(np.concatenate([X,N],1),F);X=Z[:,:3]+nz(Z[:,3:])*ease;X[:,1]=np.maximum(X[:,1],-.004);R=.05
    U=np.stack([np.arctan2(X[:,0]-np.sign(X[:,0])*.11,X[:,2]-.02)*R,X[:,1]],1);uvm=np.zeros((len(F),4,2))
    for i,f in enumerate(F):a=U[f].copy();a[:,0]+=np.where(a[:,0].max()-a[:,0]>np.pi*R,2*np.pi*R,0);uvm[i]=a
    finish(b,name,X,F,uvm,np.zeros(len(X),int),np.stack([np.maximum(X[:,1],0),top_y-X[:,1],np.full(len(X),9.),np.full(len(X),-1.)],1),{},4)
def lower(b,name,length=.62,flare=.18,pleat=.02,npl=14,y=None,frames=42,ease=.010):
    """wrapped cloth from a waist or chest line down"""
    y1=y or b.y_belt-.02;V=b.V if y is None else b.M;Hs=[];n=132;th=np.linspace(-np.pi,np.pi,n,endpoint=False);bod=(b.arm<.25);step=.016;rows=int(length/step);P=[];c0=None
    for r in range(rows+1):
        yy=y1-r*step;m=bod&(np.abs(V[:,1]-max(yy,.45*b.h if y is None else .42*b.h))<.02);Q=V[m];Q=Q[np.isin(np.where(m)[0],mh.GROUP_V['body'])];c=np.array([0,0,Q[:,2].mean()]);R=np.array([max(((Q-c)@np.array([np.sin(a),0,np.cos(a)])).max(),.05) for a in th])
        if r and yy<.45*b.h:R=np.maximum(R,Hs[-1]*.985)
        Hs.append(R);d=r*step;RR=R+ease+flare*max(0,d-.12)*.5+pleat*min(1,d/.1)*np.sin(npl*th+.6*np.sin(3*th));P.append(np.stack([np.sin(th)*RR,np.full(n,yy),np.cos(th)*RR+c[2]],1))
    X=np.concatenate(P);F=[[r*n+k,(r+1)*n+k,(r+1)*n+(k+1)%n,r*n+(k+1)%n] for r in range(rows) for k in range(n)];d=np.repeat(np.arange(rows+1)*step,n);pin=ss(.05,.015,d)
    Y=simulate(X,F,pin,(b.M,[t for t in mh.BODY_T if b.arm[t].max()<.4]),frames,.3,.5,18);X=pushout(b,np.where(np.isfinite(Y),Y,X),.006);part=np.zeros(len(X),int);uvm=corner_uv(b,X,F,part,rowy=-d);finish(b,name,X,F,uvm,part,np.stack([rows*step-d,d,np.full(len(X),9.),np.full(len(X),-1.)],1),dict(span0=y1-rows*step,span1=y1),16)
SPEC={
 'tunic':lambda b:top(b,'tunic',.50,ease=.010,blouse=.016,flare=.42,pleat=.022),
 'gown':lambda b:top(b,'gown',b.y_belt-.09,ease=.010,blouse=.014,flare=.30,pleat=.026,npl=12,frames=48),
 'robe':lambda b:top(b,'robe',b.y_belt-.075,ease=.014,blouse=.016,flare=.34,pleat=.026,npl=10,wide=.115,frames=48,sleeve=.99),
 'caftan':lambda b:top(b,'caftan',.62,ease=.012,blouse=.012,flare=.36,pleat=.018,npl=8,bend=1.),
 'highgown':lambda b:top(b,'highgown',b.y_belt+.10-.05,cut=b.y_belt+.115,belt=False,ease=.012,blouse=.004,flare=.30,pleat=.03,npl=15,wide=.10,sleeve=.97,frames=48),
 'mail':lambda b:top(b,'mail',.36,sleeve=.55,ease=.020,blouse=.010,flare=.34,pleat=.010,npl=8,col_inf=.012,mass=.9,bend=.15,sl_ease=.022,collar=.6),
 'lamellar':lambda b:top(b,'lamellar',.30,sleeve=0,ease=.024,blouse=.004,flare=.30,pleat=.0,col_inf=.016,frames=14,bend=8,stiff=40,collar=.3),
 'jerkin':lambda b:top(b,'jerkin',.27,sleeve=0,ease=.018,blouse=.006,flare=.30,pleat=.006,col_inf=.012,frames=26,bend=4,collar=.3),
 'vest':lambda b:top(b,'vest',.34,sleeve=.30,ease=.018,blouse=.012,flare=.35,pleat=.012,col_inf=.011,sl_ease=.02,collar=.5),
 'wrap':lambda b:lower(b,'wrap',.56),'longwrap':lambda b:lower(b,'longwrap',b.y_belt-.10,flare=.16),
 'apron':lambda b:lower(b,'apron',b.J[B('upperarm_l'),1]-.052-.17,y=b.J[B('upperarm_l'),1]-.052,flare=.20,pleat=.012,ease=.018),
 'chestwrap':lambda b:lower(b,'chestwrap',b.J[B('upperarm_l'),1]-.052-b.y_belt+.16,y=b.J[B('upperarm_l'),1]-.052,flare=.10,pleat=.010,ease=.016),
 'trousers':lambda b:legs(b),'shoes':lambda b:shoes(b,'shoes',.118),'boots':lambda b:shoes(b,'boots',.30,.009),
 'cloak':lambda b:cloak(b,'cloak',.98,(62,26)),'mantle':lambda b:cloak(b,'mantle',1.02,(0,24)),'cape':lambda b:cloak(b,'cape',.17,(0,7),frames=40,npl=14,pleat=.004,bend=2.),'stole':lambda b:cloak(b,'stole',.62,(0,52),npl=7),
 'belt':lambda b:belt(b,'belt',b.y_belt-.036,.032,.016),'sash':lambda b:belt(b,'sash',b.y_belt-.058,.085,.017,bulge=.006),'highsash':lambda b:belt(b,'highsash',b.y_belt+.085,.05,.018,bulge=.005),'warbelt':lambda b:belt(b,'warbelt',b.y_belt-.036,.036,.034),
}
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:];b=Body(a[0])
    for k in a[1:]:SPEC[k](b)
