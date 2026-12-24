import sys, numpy as np, time
from PIL import Image
from geo import *
v, f = load(sys.argv[1]); v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)
v, f, cc = biggest(v, f); print("parts", cc, len(v), len(f))
h = v[:, 2].max() - v[:, 2].min(); c = (v.max(0) + v.min(0)) / 2; ims = []
for w in sys.argv[3].split(","):
    s = Shot(w, 640, 860, 800 / h, c); im, d = clay(v, f, s); ims.append(im)
Image.fromarray(np.concatenate(ims, 1)).save(sys.argv[2])
