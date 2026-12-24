"""zoom.py <rid> <out.png> <tex file> <cx,cz,size> angles : close-up of the textured light mesh"""
import sys, os, json; from geo import *; from PIL import Image; from scipy import ndimage as ni
rid,out,tf=sys.argv[1:4]; cx,cz,sz=[float(a) for a in sys.argv[4].split(',')]; D="work/%s/"%rid; lo=np.load(D+"lo.npz"); T=np.asarray(Image.open(D+tf).convert('RGB')).astype(np.float32); S=T.shape[0]
v,f,nrm,uvf=lo["v"].astype(float),lo["f"],lo["n"].astype(float),lo["uv"][lo["fi"]]; ims=[]
for ang in [float(a) for a in sys.argv[5].split(",")]:
    a=np.radians(ang); R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]); q=v@R.T; m=nrm@R.T; s=Shot("front",700,700,700/sz,(cx,0,cz)); ray,tri,loc=hit(q,f,s)
    b=trimesh.triangles.points_to_barycentric(q[f[tri]],loc); t=(uvf[tri]*b[...,None]).sum(1)*S-0.5; c=np.stack([ni.map_coordinates(T[...,k],[t[:,1],t[:,0]],order=1,mode="nearest") for k in range(3)],-1)
    n=(m[f[tri]]*b[...,None]).sum(1); n/=np.linalg.norm(n,axis=1)[:,None]; l=0.72+0.36*np.clip(n@np.array([-0.35,-0.65,0.67]),0,1); l=l*0+1 if os.environ.get('FLAT') else l; im=np.full((s.w*s.h,3),235.0); im[ray]=(c*l[:,None]).clip(0,255); ims.append(im.reshape(s.h,s.w,3).astype(np.uint8))
Image.fromarray(np.concatenate(ims,1)).save(out)
