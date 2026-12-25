# Photo -> ordered chalk/charcoal strokes for the hero drawing. See README.md.
import os; HERE=os.path.dirname(os.path.abspath(__file__))
import cv2,numpy as np,json,sys
from scipy import ndimage as nd
k=sys.argv[1]; cfg=json.load(open(HERE+'/settings.json'))[k]
im=cv2.imread(sys.argv[2]); H,W=im.shape[:2]
x0,y0,x1,y1=cfg.get('crop',[0,0,1,1]); im=im[int(y0*H):int(y1*H),int(x0*W):int(x1*W)]
OUT=1000; s=OUT/max(im.shape[:2]); im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA); h,w=im.shape[:2]
g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)
# subject mask
if cfg.get('sky',1):
    m=np.full((h,w),cv2.GC_PR_FGD,np.uint8)
    sob=cv2.GaussianBlur(np.hypot(cv2.Sobel(g,5,1,0),cv2.Sobel(g,5,0,1)),(0,0),2)
    bl=cv2.GaussianBlur(g,(0,0),2)
    calm=(sob<cfg.get('calm',45))&(bl>cfg.get('skymin',110)); lab,n=nd.label(calm); top=set(np.unique(lab[:3]))-{0}
    sky=np.isin(lab,list(top)); m[sky]=cv2.GC_BGD if cfg.get('hard',1) else cv2.GC_PR_BGD
    if cfg.get('gc',1): cv2.grabCut(im,m,None,np.zeros((1,65)),np.zeros((1,65)),3,cv2.GC_INIT_WITH_MASK)
    fg=((m==1)|(m==3))
    # sky seen through cables and arches: same colour as the open sky, and calm
    lb=cv2.cvtColor(cv2.GaussianBlur(im,(0,0),1),cv2.COLOR_BGR2LAB).astype(np.float32); sk=lb[~fg]; mu=np.median(sk,0)
    hole=(np.abs(lb-mu)<np.array(cfg.get('tol',[26,9,12]))).all(2); hole&=sob<cfg.get('holecalm',70); lh,nh=nd.label(nd.binary_opening(hole&fg,iterations=2)); zs=nd.sum(hole,lh,range(1,nh+1))
    hole[int(h*cfg.get('holey',1)):]=False; lh[int(h*cfg.get('holey',1)):]=0
    fg&=~nd.binary_dilation(np.isin(lh,1+np.where(zs>cfg.get('holemin',120))[0]),iterations=2)
    fg=nd.binary_opening(fg,iterations=1); lab,n=nd.label(fg); sz=nd.sum(fg,lab,range(1,n+1)); fg=np.isin(lab,1+np.where(sz>1500)[0])
else: fg=np.ones((h,w),bool)
if cfg.get('blue'):  # everything blue above this height is sky, even between leaves
    B,G_,R_=[c.astype(int) for c in cv2.split(cv2.GaussianBlur(im,(0,0),.8))]; bs=(B>R_+cfg.get('bd',12))&(B>=G_-2); bs[int(cfg['blue']*h):]=False; fg=~bs; lab,n=nd.label(fg); sz=nd.sum(fg,lab,range(1,n+1)); fg=np.isin(lab,1+np.where(sz>60)[0])
for P_ in cfg.get('keep',[]):  # outline that is always part of the subject (parts the same colour as the sky)
    q_=np.zeros((h,w),np.uint8); cv2.fillPoly(q_,[(np.array(P_)*[w,h]).astype(np.int32)],1); fg|=q_>0
for a_,b_,c_,d_ in cfg.get('cut',[]): fg[int(b_*h):int(d_*h),int(a_*w):int(c_*w)]=False
# irregular vignette
rng=np.random.default_rng(3)
noise=cv2.GaussianBlur(rng.standard_normal((h,w)).astype(np.float32),(0,0),45); noise/=noise.std()
yy,xx=np.mgrid[0:h,0:w]
l,t,r,b=cfg.get('fade',[.1,.0,.1,.14])
def side(d,f): return np.clip(d/(f+1e-6),0,1) if f else np.ones_like(d)
v=np.minimum.reduce([side(xx/w+noise*.018,l),side(yy/h+noise*.015,t),side(1-xx/w+noise*.018,r),side(1-yy/h+noise*.02,b)])
v=v*v*(3-2*v)
A=fg*v
# tone inside the subject
gf=g.astype(np.float32); cl=cv2.createCLAHE(cfg.get('clahe',2.2),(6,6)).apply(g).astype(np.float32)
lo,hi=np.percentile(cl[fg],[3,97]); L=np.clip((cl-lo)/(hi-lo),0,1)
L=cv2.bilateralFilter(L.astype(np.float32),7,.12,5)
chalk=np.clip((L-cfg.get('c0',.42))/(1-cfg.get('c0',.42)),0,1)*A
dark=np.clip((cfg.get('d0',.36)-L)/cfg.get('d0',.36),0,1)*A
S=[] # kind,width*10,alpha*100,pts
def simp(p,e): return cv2.approxPolyDP(np.array(p,np.float32).reshape(-1,1,2),e,False).reshape(-1,2)
# contours
sm=cv2.GaussianBlur(cv2.normalize(cl,None,0,255,cv2.NORM_MINMAX).astype(np.uint8),(0,0),cfg.get('blur',1.3))
E=(cv2.Canny(sm,cfg.get('e1',50),cfg.get('e2',130))>0)&(A>.12)
sil=cv2.morphologyEx((fg*255).astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((2,2),np.uint8))>0
E|=sil&(v>.2)
def trace(E,minlen):
    E=E.copy();out=[];ys,xs=np.where(E)
    N=[(0,1),(1,0),(0,-1),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)]
    def walk(y,x):
        p=[]
        while True:
            for dy,dx in N:
                a,b=y+dy,x+dx
                if 0<=a<h and 0<=b<w and E[a,b]: E[a,b]=0;p.append((b,a));y,x=a,b;break
            else: return p
    for y,x in zip(ys,xs):
        if not E[y,x]: continue
        E[y,x]=0;p=walk(y,x);q=walk(y,x);p=q[::-1]+[(x,y)]+p
        if len(p)>=minlen: out.append(p)
    return out
C=trace(E,cfg.get('minlen',9))
C.sort(key=len,reverse=True); C=C[:cfg.get('maxc',1500)]
for p in C:
    P=np.array(p);a=float(A[P[:,1],P[:,0]].mean())
    onsil=sil[P[:,1],P[:,0]].mean()
    if len(p)>8:
        cl_=np.hypot(*(P[0]-P[-1]))<3; P2=nd.gaussian_filter1d(P.astype(np.float32),1.6,axis=0,mode='wrap' if cl_ else 'nearest'); q=simp(P2,.6)
    else: q=simp(p,.9)
    S.append([0,(11 if len(p)>60 else 8)+(5 if onsil>.4 else 0),int(100*a*(.95 if onsil>.4 else .62)),q,P[:,0].mean(),P[:,1].mean()])
# hatching: chalk on lit planes, charcoal in shadows
def hatch(F,ang,gap,th,wid,al,kind,jit=1.2):
    c,sn=np.cos(ang),np.sin(ang);R=int(np.hypot(h,w)); n=0
    for o in np.arange(-R,R,gap):
        o+=rng.normal(0,gap*.18); ts=np.arange(-R,R,2.0); bend=np.sin(ts/170+o)*1.5
        X=w/2+c*ts-sn*(o+bend);Y=h/2+sn*ts+c*(o+bend)
        ok=(X>=0)&(X<w-1)&(Y>=0)&(Y<h-1); f=np.zeros(len(ts)); f[ok]=F[Y[ok].astype(int),X[ok].astype(int)]
        on=f>max(.05,th+rng.normal(0,.03)); d=np.diff(np.r_[0,on.astype(int),0]);
        for a,b in zip(np.where(d==1)[0],np.where(d==-1)[0]):
            i=a
            while i<b:
                j=min(b,i+int(rng.integers(12,34)))
                if j-i>=3:
                    val=f[i:j].mean(); q=simp(np.c_[X[i:j],Y[i:j]]+rng.normal(0,jit*.3,2),.7)
                    S.append([kind,int(wid*10),int(100*min(1,al*(.55+.75*val))),q,X[i:j].mean(),Y[i:j].mean()])
                i=j+(0 if rng.random()<.6 else 1)
q=cfg.get('gap',4.2)
hatch(dark,-.95,q*1.25,.18,3.4,.55,2); hatch(dark,-.5,q*1.2,.55,3.4,.6,2)
hatch(chalk,-.85,q,.10,1.7,.34,1); hatch(chalk,-.62,q*.95,.36,2.0,.5,1); hatch(chalk,-1.1,q*.9,.66,2.4,.72,1)
# draw order: outlines, then shadows, then light; each in loose clusters left->right
def key(s):
    kx=int(s[4]/ (w/7)); return ({0:0,2:1,1:2}[s[0]], kx if s[0] else -min(4,len(s[3])//6), s[5]+rng.normal(0,60))
S.sort(key=key)
o=[]
for k0,wd,al,p,_,_ in S:
    if al<5: continue
    p=np.round(p).astype(int); d=np.r_[p[:1],np.diff(p,axis=0)].ravel().tolist(); o.append([k0,wd,al]+d)
js=json.dumps({'w':w,'h':h,'s':o},separators=(',',':')); open(HERE+f'/../../sketch/{k}.json','w').write(js)
import gzip; print(k,w,h,'strokes',len(o),'contours',len(C),'kb',len(js)//1024,'gz',len(gzip.compress(js.encode()))//1024,'fg',round(fg.mean(),2))
