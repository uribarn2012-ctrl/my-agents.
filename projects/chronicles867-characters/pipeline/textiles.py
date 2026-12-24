"""Tileable period motifs and armour heights, drawn from scratch. R motif, G second tone, B height, A unused."""
import numpy as np,os
from PIL import Image,ImageDraw,ImageFilter
S=512;K=3;O=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'godot/addons/figures867/tex/cloth/')
Y,X=np.mgrid[:S,:S]/S
def canvas(f,h=S,w=S):
    """draw on a 3x3 repeat so shapes wrap, supersampled"""
    out=[]
    for ch in range(2):
        im=Image.new('L',(w*K,h*K));d=ImageDraw.Draw(im)
        for ox in(-1,0,1):
            for oy in(-1,0,1):f(d,ch,ox*w*K,oy*h*K,w*K,h*K)
        out.append(np.asarray(im.resize((w,h),Image.LANCZOS),float)/255)
    return out
def save(n,r,g=None,b=None):
    g=np.zeros_like(r) if g is None else g;b=np.clip(r*.6+g*.4,0,1) if b is None else b;Image.fromarray((np.clip(np.stack([r,g,b],-1),0,1)*255).astype('u1')).save(O+n+'.png')
def circ(d,x,y,r,f=255,o=None,w=1):d.ellipse((x-r,y-r,x+r,y+r),fill=f,outline=o,width=int(w))
def poly(d,pts,f=255):d.polygon([tuple(p) for p in pts],fill=f)
tri=lambda t:np.abs(((t)%1)*2-1)
# ---- motifs
save('m_plain',np.zeros((S,S)))
l=np.maximum(tri(X*4)+tri(Y*4)-1,0)+np.maximum(1-tri(X*4)-tri(Y*4),0);save('m_lozenge',(np.sin(l*26)>.1).astype(float),(l<.12)*1.)
save('m_stripes',((X*4%1<.18)|((X*4%1>.5)&(X*4%1<.56)))*1.,((X*4%1>.27)&(X*4%1<.33))*1.)
a=(X*2%1);b=(Y*2%1);bd=lambda t:((t<.22)*.5+((t>.45)&(t<.49))*.5+((t>.75)&(t<.79))*.5);save('m_check',bd(a)+bd(b),(((a>.60)&(a<.63))|((b>.60)&(b<.63)))*.8)
def roundel(d,ch,ox,oy,w,h):
    for cx,cy in((.25,.25),(.75,.75)):
        x,y=ox+cx*w,oy+cy*h;R=.225*w
        if ch==0:
            circ(d,x,y,R,0,255,.010*w);circ(d,x,y,R*.76,0,255,.008*w)
            for i in range(18):t=i*np.pi/9;circ(d,x+np.cos(t)*R*.88,y+np.sin(t)*R*.88,.0155*w)
            for i in range(8):t=i*np.pi/4;poly(d,[(x+np.cos(t+q)*R*r,y+np.sin(t+q)*R*r) for q,r in((-.24,.22),(0,.66 if i%2==0 else .5),(.24,.22),(0,.1))])
        else:
            circ(d,x,y,R*.13)
            for i in range(8):t=(i+.5)*np.pi/4;circ(d,x+np.cos(t)*R*.56,y+np.sin(t)*R*.56,.010*w)
    for cx,cy in((.75,.25),(.25,.75)):
        x,y=ox+cx*w,oy+cy*h
        for i in range(4):
            t=i*np.pi/2
            if ch==0:poly(d,[(x,y),(x+np.cos(t-.35)*.07*w,y+np.sin(t-.35)*.07*w),(x+np.cos(t)*.125*w,y+np.sin(t)*.125*w),(x+np.cos(t+.35)*.07*w,y+np.sin(t+.35)*.07*w)])
        if ch==1:circ(d,x,y,.022*w)
save('m_roundel',*canvas(roundel))
def scroll(d,ch,ox,oy,w,h):
    for row in range(2):
        y0=oy+(row+.5)*h/2;s=1 if row else -1;pts=[(ox+t*w,y0+s*np.sin(t*4*np.pi)*.075*h) for t in np.linspace(0,1,80)]
        if ch==0:d.line(pts,fill=255,width=int(.011*w),joint='curve')
        for i in range(4):
            x=ox+(i+.5)/4*w;up=s*(1 if i%2==0 else -1);y=y0-up*.035*h
            if ch==0:
                for q in(-.9,-.45,0,.45,.9):poly(d,[(x,y),(x+np.sin(q-.18)*.055*w,y-up*np.cos(q-.18)*.055*w),(x+np.sin(q)*.092*w,y-up*np.cos(q)*.092*w),(x+np.sin(q+.18)*.055*w,y-up*np.cos(q+.18)*.055*w)])
            else:circ(d,x,y,.016*w)
save('m_scroll',*canvas(scroll))
def lattice(d,ch,ox,oy,w,h):
    n=2
    for i in range(n):
        for j in range(n):
            x,y=ox+(i+.5)/n*w,oy+(j+.5)/n*h;R=.25*w
            if ch==0:
                p=[(x+np.cos(k*np.pi/8)*R*(1. if k%2==0 else .72),y+np.sin(k*np.pi/8)*R*(1. if k%2==0 else .72)) for k in range(16)];d.line(p+[p[0]],fill=255,width=int(.013*w));q=[(x+np.cos(k*np.pi/4+.39)*R*(.5 if k%2 else .3),y+np.sin(k*np.pi/4+.39)*R*(.5 if k%2 else .3)) for k in range(8)];d.line(q+[q[0]],fill=255,width=int(.011*w))
            else:poly(d,[(x+np.cos(k*np.pi/4)*R*(.24 if k%2 else .12),y+np.sin(k*np.pi/4)*R*(.24 if k%2 else .12)) for k in range(8)])
save('m_star',*canvas(lattice))
def dots(d,ch,ox,oy,w,h):
    for i in range(4):
        for j in range(4):
            x,y=ox+(i+.25+.5*(j%2))/4*w,oy+(j+.5)/4*h
            if ch==0:[circ(d,x+np.cos(k*np.pi/2)*.024*w,y+np.sin(k*np.pi/2)*.024*w,.013*w) for k in range(4)]
            else:circ(d,x,y,.009*w)
save('m_dots',*canvas(dots))
def flower(d,ch,ox,oy,w,h):
    for cx,cy,R in((.25,.25,.21),(.75,.75,.21),(.75,.25,.10),(.25,.75,.10)):
        x,y=ox+cx*w,oy+cy*h
        for i in range(8):
            t=i*np.pi/4
            if ch==0:circ(d,x+np.cos(t)*R*.70*w,y+np.sin(t)*R*.70*w,R*.24*w,0,255,.008*w);circ(d,x+np.cos(t+.39)*R*.40*w,y+np.sin(t+.39)*R*.40*w,R*.13*w)
            else:circ(d,x+np.cos(t)*R*.70*w,y+np.sin(t)*R*.70*w,R*.12*w)
        if ch==0:circ(d,x,y,R*.2*w)
save('m_flower',*canvas(flower))
save('m_chevron',(((X*6+np.abs(((Y*6)%2)-1))%1)<.42)*1.)
def cross(d,ch,ox,oy,w,h):
    for cx,cy in((.25,.25),(.75,.75)):
        x,y=ox+cx*w,oy+cy*h
        if ch==0:
            for i in range(4):t=i*np.pi/2;poly(d,[(x,y),(x+np.cos(t-.28)*.11*w,y+np.sin(t-.28)*.11*w),(x+np.cos(t+.28)*.11*w,y+np.sin(t+.28)*.11*w)])
            circ(d,x,y,.155*w,None,255,.007*w)
        else:[circ(d,x+np.cos(i*np.pi/2+.785)*.085*w,y+np.sin(i*np.pi/2+.785)*.085*w,.014*w) for i in range(4)]
save('m_cross',*canvas(cross))
# ---- trims: u repeats, v is across the band
H=128
def trim(n,f):
    r,g=canvas(f,H,S)
    e=np.zeros((H,S));e[:10]=1;e[-10:]=1;save(n,np.maximum(r,e),g)
trim('t_plain',lambda d,ch,ox,oy,w,h:None)
trim('t_zigzag',lambda d,ch,ox,oy,w,h:[(d.line([(ox+(i+q)/8*w,oy+(.78 if q%1==0 else .22)*h) for q in(0,.5,1)],fill=255,width=int(.10*h)) if ch==0 else circ(d,ox+(i+.5)/8*w,oy+.68*h,.07*h)) for i in range(8)])
trim('t_lozenge',lambda d,ch,ox,oy,w,h:[poly(d,[(ox+(i+.5)/8*w-s*.055*w,oy+.5*h),(ox+(i+.5)/8*w,oy+.5*h-s*.33*h),(ox+(i+.5)/8*w+s*.055*w,oy+.5*h),(ox+(i+.5)/8*w,oy+.5*h+s*.33*h)],f) for i in range(8) for s,f in(((1,255),(.62,0)) if ch==0 else((.36,255),))])
trim('t_key',lambda d,ch,ox,oy,w,h:[d.line([(ox+(i+x)/8*w,oy+y*h) for x,y in((0,.8),(0,.2),(.8,.2),(.8,.62),(.38,.62),(.38,.42))]+[(ox+(i+.38)/8*w,oy+.42*h)],fill=255,width=int(.085*h)) or d.line([(ox+i/8*w,oy+.8*h),(ox+(i+1)/8*w,oy+.8*h)],fill=255,width=int(.085*h)) for i in range(8)] if ch==0 else None)
def tscroll(d,ch,ox,oy,w,h):
    if ch==0:d.line([(ox+t*w,oy+(.5+.24*np.sin(t*8*np.pi))*h) for t in np.linspace(0,1,120)],fill=255,width=int(.06*h))
    for i in range(8):
        x=ox+(i+.5)/8*w;s=1 if i%2 else -1
        if ch==0:[poly(d,[(x,oy+(.5+s*.14)*h),(x+np.sin(q-.3)*.2*h,oy+(.5+s*.14)*h-s*np.cos(q-.3)*.2*h),(x+np.sin(q)*.36*h,oy+(.5+s*.14)*h-s*np.cos(q)*.36*h),(x+np.sin(q+.3)*.2*h,oy+(.5+s*.14)*h-s*np.cos(q+.3)*.2*h)]) for q in(-.8,0,.8)]
trim('t_scroll',tscroll)
def gems(d,ch,ox,oy,w,h):
    for i in range(16):
        x=ox+(i+.5)/16*w
        if ch==0:[circ(d,x+dx*w/16,oy+y*h,.065*h) for dx in(-.25,.25) for y in(.2,.8)]
        if ch==1 and i%2==0:circ(d,x,oy+.5*h,.18*h) if i%4==0 else d.rectangle((x-.16*h,oy+.34*h,x+.16*h,oy+.66*h),fill=255)
        if ch==0 and i%2==0:circ(d,x,oy+.5*h,.25*h,0,255,.05*h)
trim('t_gems',gems)
def star(d,ch,ox,oy,w,h):
    for i in range(6):
        x=ox+(i+.5)/6*w;y=oy+.5*h
        for s,f in(((1,255),(.72,0),(.4,255)) if ch==0 else((.2,255),)):poly(d,[(x+np.cos(k*np.pi/8)*.38*h*s*(1 if k%2==0 else .68),y+np.sin(k*np.pi/8)*.38*h*s*(1 if k%2==0 else .68)) for k in range(16)],f)
        if ch==0:[d.line([(x+.42*h,y),(x+w/6-.42*h,y)],fill=255,width=int(.06*h))]
trim('t_star',star)
def plait(d,ch,ox,oy,w,h):
    for ph in range(2):
        p=[(ox+t*w,oy+(.5+.27*np.sin(t*10*np.pi+ph*np.pi))*h) for t in np.linspace(0,1,160)]
        if ch==0:d.line(p,fill=255,width=int(.17*h));d.line(p,fill=60,width=int(.045*h))
trim('t_plait',plait)
# ---- armour heights
def hmap(n,h,tone=None):save(n,h if tone is None else tone,np.zeros_like(h),h)
def ring(x,y,r,w,z=1.):d=np.hypot(x,y);return np.sqrt(np.clip(1-((d-r)/w)**2,0,1))*z
h=np.zeros((S,S));n=8
for i in range(-1,n+1):
    for j in range(-1,n*2+2):
        cx=(i+.5*(j%2)+.25)/n;cy=(j+.5)/(n*1.55);x=(X-cx);
        for o in(-1,0,1):
            y=Y*2*n/(n*1.55)*.775*1.0-cy if False else Y-(j+.5)/(2*n);y=y-o*0
        lean=.55+.45*np.clip((y*(1 if j%2 else -1))*n*1.2+.5,0,1);h=np.maximum(h,ring(x*n,y*n*1.05,.43,.115)*lean)
hmap('a_mail',h)
def plates(nx,ny,f,off):
    h=np.zeros((S,S))
    for j in range(ny+1,-2,-1):
        for i in range(-1,nx+1):
            x=(X*nx-i-.5*(j%2)*off-.5);y=(Y*ny-j);v=f(x,y);h=np.where(v>0,v,h)
    return h
def lam(x,y):
    m=(np.abs(x)<.5)&(y>-.0)&(y<1.25);e=np.minimum(np.minimum(.5-np.abs(x),y+.02),1.25-y);v=.45+.35*np.clip(e/.07,0,1)+.2*(1-(x/.5)**2)-.25*(y/1.25);
    for hx,hy in((-.2,.2),(.2,.2),(-.2,1.0),(.2,1.0)):v=v-.45*np.exp(-(((x-hx)/.07)**2+((y-hy)/.045)**2))
    return np.where(m,v,0)
hmap('a_lamellar',plates(10,5,lam,1.))
def scl(x,y):
    r=np.hypot(x/.56,np.maximum(y-.62,0)/.62);m=(np.abs(x)<.56)&(y>-.1)&(r<1);v=.4+.4*np.clip((1-r)/.12,0,1)+.2*(1-(x/.56)**2)-.3*np.exp(-((x/.09)**2+((y-.12)/.08)**2));return np.where(m,v,0)
hmap('a_scale',plates(9,8,scl,1.))
q=np.minimum(tri(X*5+Y*5),tri(X*5-Y*5));hmap('a_quilt',np.sqrt(np.clip(q,0,1)))
rng=np.random.default_rng(2);f=np.fft.fft2(rng.normal(size=(S,S)));fy,fx=np.meshgrid(np.fft.fftfreq(S)*S,np.fft.fftfreq(S)*S,indexing='ij');b=lambda lo,hi:(lambda q:(q-q.mean())/q.std())(np.fft.ifft2(f*np.exp(-((np.log(np.maximum(np.hypot(fx,fy),1)/((lo*hi)**.5)))/np.log(hi/lo)*2)**2)).real)
hmap('a_leather',np.clip(.6+.12*b(20,60)+.08*b(60,160)+.1*b(3,8),0,1));hmap('a_fur',np.clip(.5+.22*(lambda q:(q-q.mean())/q.std())(np.fft.ifft2(f*np.exp(-((np.abs(fy)-6)/10)**2)*np.exp(-((np.abs(fx)-60)/45)**2)).real),0,1))
fs=sorted(x for x in os.listdir(O) if x.endswith('.png') and x[1]=='_');W=Image.new('RGB',(8*200,-(-len(fs)//8)*200))
for i,n in enumerate(fs):W.paste(Image.open(O+n).resize((196,196)),(i%8*200,i//8*200))
W.save('shots/tex.png');print(fs)
