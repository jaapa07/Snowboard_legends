import sys,numpy as np; from geo import *; from PIL import Image
# look.py <rid> <out> <z> <size m> [hi|lo]: close-ups front, 45 degrees and left
rid,out,z,sz=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]); d=np.load('work/%s/%s.npz'%(rid,sys.argv[5] if len(sys.argv)>5 else 'hi')); v,f=d['v'].astype(float),d['f'].astype(np.int64)
if 'fix' in sys.argv: import fix_shape; v,f=fix_shape.fix(rid,v,f)
ims=[]
for a in (0,40,90):
    c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); w=np.stack([v[:,0]*c+v[:,1]*s*-1*-1,v[:,1]*c-v[:,0]*s,v[:,2]],1); im,_=clay(w,f,Shot('front',560,560,560/sz,(0,0,z))); ims.append(im)
Image.fromarray(np.concatenate(ims,1)).save(out)
