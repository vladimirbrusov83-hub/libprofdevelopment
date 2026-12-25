# Photo -> how near each stroke is (0 far .. 5 near), added to the stroke file as "z". See README.md.
# usage: depth.py <file> <photo.jpg> <model.onnx>
import os; HERE=os.path.dirname(os.path.abspath(__file__))
import cv2,numpy as np,json,sys,onnxruntime as ort
cfg=json.load(open(HERE+'/settings.json')); L=6
o=ort.SessionOptions(); o.intra_op_num_threads=6
net=ort.InferenceSession(sys.argv[3],o); inp=net.get_inputs()[0].name
for k in sys.argv[1:2]:
    im=cv2.imread(sys.argv[2]); H,W=im.shape[:2]; x0,y0,x1,y1=cfg.get(k,{}).get('crop',[0,0,1,1]); im=im[int(y0*H):int(y1*H),int(x0*W):int(x1*W)]
    d=json.load(open(HERE+f'/../../sketch/{k}.json')); w,h=d['w'],d['h']
    s=700/max(w,h); a=lambda v:max(14,round(v*s/14)*14)
    r=cv2.cvtColor(cv2.resize(im,(a(w),a(h)),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB).astype(np.float32)/255
    r=((r-[.485,.456,.406])/[.229,.224,.225]).astype(np.float32).transpose(2,0,1)[None]
    z=net.run(None,{inp:r})[0].squeeze(); z=cv2.resize(z,(w,h),interpolation=cv2.INTER_LINEAR)
    z=cv2.dilate(z,np.ones((9,9)))            # outlines belong to the thing in front, not the sky behind
    V=[]
    for q in d['s']:
        p=np.array(q[3:],float).reshape(-1,2).cumsum(0).astype(int); V.append(np.median(z[p[:,1].clip(0,h-1),p[:,0].clip(0,w-1)]))
    V=np.array(V); lo,hi=np.percentile(V,[4,96]); q=np.clip((V-lo)/(hi-lo+1e-6),0,1); q=np.floor(q*(L-.001)).astype(int)
    d['z']=''.join(map(str,q)); json.dump(d,open(HERE+f'/../../sketch/{k}.json','w'),separators=(',',':'))
    print(k,np.bincount(q,minlength=L).tolist(),flush=True)
