import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,mh,raw
HEAD=mh.ORDER.index('head');NECK=mh.ORDER.index('neck_01')
hw=mh.W[:,HEAD]+mh.W[:,NECK]
# region used by hair, beard, hats: head, neck, shoulders and chest
R=np.array([i for i in mh.GROUP_V['body'] if hw[i]>.01 or sum(mh.W[i,mh.ORDER.index(b)] for b in('clavicle_l','clavicle_r','spine_03'))>.3])
def cc(faces,nv):
    """Catmull-Clark as a sparse row list. faces: list of quads of (v,vt)"""
    rows=[];uv=[];E={};vf={};ve={}
    for fi,f in enumerate(faces):
        n=len(f)
        for k in range(n):
            a,b=f[k][0],f[(k+1)%n][0];E.setdefault((min(a,b),max(a,b)),[]).append(fi);vf.setdefault(f[k][0],[]).append(fi)
    for e in E:
        for x in e:ve.setdefault(x,[]).append(e)
    F=[{c[0]:1/len(f) for c in f} for f in faces]
    def add(*parts):
        o={}
        for d,w in parts:
            for k,x in d.items():o[k]=o.get(k,0)+x*w
        rows.append(o);return len(rows)-1
    vid={};fid=[];eid={}
    for v in vf:
        be=[e for e in ve[v] if len(E[e])==1]
        if be:
            vid[v]=add(({v:1},1))
        else:
            n=len(vf[v]);parts=[({v:1},(n-3)/n)]+[(F[f],1/n/n) for f in vf[v]]
            for e in ve[v]:parts.append(({e[0]:.5,e[1]:.5},2/n/n))
            vid[v]=add(*parts)
    for f in F:fid.append(add((f,1)))
    for e,fs in E.items():
        eid[e]=add(({e[0]:.5,e[1]:.5},1)) if len(fs)==1 else add(({e[0]:1,e[1]:1},.25),(F[fs[0]],.25),(F[fs[1]],.25))
    vt=mh.BASE_VT;UV=[];UI={};nf=[]
    def u(p):
        k=(round(p[0],6),round(p[1],6))
        if k not in UI:UI[k]=len(UV);UV.append(p)
        return UI[k]
    for fi,f in enumerate(faces):
        n=len(f);c=np.mean([vt[x[1]] for x in f],0)
        for k in range(n):
            a,b,z=f[k],f[(k+1)%n],f[k-1]
            nf.append([(vid[a[0]],u(vt[a[1]])),(eid[(min(a[0],b[0]),max(a[0],b[0]))],u((vt[a[1]]+vt[b[1]])/2)),(fid[fi],u(c)),(eid[(min(a[0],z[0]),max(a[0],z[0]))],u((vt[a[1]]+vt[z[1]])/2))])
    k=max(len(r) for r in rows);I=np.zeros((len(rows),k),int);X=np.zeros((len(rows),k))
    for i,r in enumerate(rows):I[i,:len(r)]=list(r);X[i,:len(r)]=list(r.values())
    return I,X,np.array(UV),nf
hf=[f for f in mh.BODY_F if all(hw[c[0]]>.03 for c in f)];bf=[f for f in mh.BODY_F if not all(hw[c[0]]>.03 for c in f)]
I,X,HUV,HF=cc(hf,mh.NV)
sub=lambda v:np.einsum('ij,ijk->ik',X,v[I])
sub4=sub
hvi,hti,hidx=mh.split(HF);bvi,bti,bidx=mh.split(bf);lvi,lti,lidx=mh.split(hf)
fulln=lambda v:mh.normals(v,mh.BODY_T)
HT=np.array([[c[0] for c in t] for t in mh.tri(HF)])
# seam vertices of the head take the normals of the full body
seam=[(i,int(I[i,0])) for i in range(len(I)) if X[i,0]==1]
EY=mh.load_clo(mh.SYS+'/eyes/high-poly/high-poly.mhclo');LA=mh.load_clo(mh.SYS+'/eyelashes/eyelashes02/eyelashes02.mhclo')
def clo(c,part=None):
    F=c['f']
    if part is not None:F=[f for f in F if (np.mean([c['vt'][x[1]] for x in f],0)@[1,-1]>.72)==part]
    c=dict(c,f=F);vi,ti,idx=mh.split(c['f']);t=np.array([[k[0] for k in t] for t in mh.tri(c['f'])]);return vi,c['vt'][ti],idx,t
ey=clo(EY,False);co=clo(EY,True);la=clo(LA)
def topw(W):
    o=np.argsort(-W,1)[:,:4];w=np.take_along_axis(W,o,1);return o.astype(np.int32),w/w.sum(1,keepdims=True)
SW=np.einsum('ij,ijk->ik',X,mh.W[I])
def zones(s):
    import garments;b=garments.Body(s);V=b.V;sa=np.zeros(len(V))
    for p,side in((1,'l'),(2,'r')):
        m=(V[:,0]>0)==(p==1);sa[m]=b.armframe(V[m],side)[0]
    return np.concatenate([V,b.neck[:,None]],1),np.stack([sa,b.arm,b.leg,b.hand],1)
def main(s):
    M=mh.morphset(s);b=M['base'][0];H=lambda v:v[mh.GROUP_V['body'],1].max()
    for r in('african','asian'):
        k=H(b)/H(M[r][0]);M[r]=(M[r][0]*k,M[r][1]*k)
    names=['base']+mh.BODY_MORPHS+mh.FACE_NAMES;bn=['base']+mh.BODY_MORPHS+['neck-scale-horiz-decr','neck-scale-horiz-incr','neck-double-decr','neck-double-incr']
    np.savez(f'{raw.OUT}/morph_{s}.npz',names=names,v=np.stack([M[n][0] for n in names]).astype('f4'),j=np.stack([M[n][1] for n in names]).astype('f4'))
    C0,C1=zones(s);N={n:fulln(M[n][0]) for n in names}
    def headn(n):
        q=sub(M[n][0]);x=mh.normals(q,HT)
        for i,v in seam:x[i]=N[n][v]
        return q,x
    P=[];Q=[]
    for n in names:
        q,x=headn(n);P.append(q[hvi]);Q.append(x[hvi])
    bi,bw=topw(SW[hvi]);raw.write(f'head_{s}',{'morphs':names[1:]},v=P,n=Q,uv=HUV[hti]*[1,-1]+[0,1],idx=hidx,bi=bi,bw=bw,c0=sub4(C0)[hvi],c1=sub4(C1)[hvi])
    bi,bw=topw(mh.W[lvi]);raw.write(f'headlite_{s}',{'morphs':names[1:]},v=[M[n][0][lvi] for n in names],n=[N[n][lvi] for n in names],uv=mh.BASE_VT[lti]*[1,-1]+[0,1],idx=lidx,bi=bi,bw=bw)
    bi,bw=topw(mh.W[bvi]);raw.write(f'body_{s}',{'morphs':bn[1:]},v=[M[n][0][bvi] for n in bn],n=[N[n][bvi] for n in bn],uv=mh.BASE_VT[bti]*[1,-1]+[0,1],idx=bidx,bi=bi,bw=bw,c0=C0[bvi],c1=C1[bvi])
    for nm,c,(vi,uv,idx,t) in(('eyes',EY,ey),('cornea',EY,co),('lashes',LA,la)):
        A=[mh.fit_clo(c,M[n][0]) for n in names];raw.write(f'{nm}_{s}',{'morphs':names[1:]},v=[a[vi] for a in A],n=[mh.normals(a,t)[vi] for a in A],uv=uv*[1,-1]+[0,1],idx=idx,bi=np.tile([HEAD,0,0,0],(len(vi),1)),bw=np.tile([1.,0,0,0],(len(vi),1)))
    raw.write(f'rig_{s}',{'bones':mh.ORDER,'parents':mh.PARENT,'morphs':names[1:]},j=[M[n][1]-(M['base'][1] if n!='base' else 0) for n in names],
      region=R,delta=[M[n][0][R]-b[R] for n in names[1:]],rbase=b[R])
    print(s,len(hvi),len(bvi),len(ey[0]),len(R),len(names))
for s in sys.argv[sys.argv.index('--')+1:]:main(s)
