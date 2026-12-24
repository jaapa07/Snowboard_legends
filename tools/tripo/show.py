"""Textured turntable preview of the light mesh."""
import sys, json; from geo import *; from PIL import Image; from scipy import ndimage as ni
rid = sys.argv[1]; out = sys.argv[2]; D = "work/%s/" % rid; lo = np.load(D + "lo.npz"); M = json.load(open(D + "marks.json")); T = np.asarray(Image.open(D + "tex.png")).astype(np.float32); S = T.shape[0]
v, f, nrm, uvf = lo["v"].astype(float), lo["f"], lo["n"].astype(float), lo["uv"][lo["fi"]]; h = M["h"]; ims = []
for ang in [float(a) for a in (sys.argv[3] if len(sys.argv) > 3 else "0,45,100,180,220").split(",")]:
    a = np.radians(ang); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); q = v @ R.T; m = nrm @ R.T; s = Shot("front", 560, 860, 820 / h, (0, 0, h / 2)); ray, tri, loc = hit(q, f, s)
    b = trimesh.triangles.points_to_barycentric(q[f[tri]], loc); t = (uvf[tri] * b[..., None]).sum(1) * S - 0.5; c = np.stack([ni.map_coordinates(T[..., k], [t[:, 1], t[:, 0]], order=1, mode="nearest") for k in range(3)], -1)
    n = (m[f[tri]] * b[..., None]).sum(1); n /= np.linalg.norm(n, axis=1)[:, None]; l = 0.72 + 0.36 * np.clip(n @ np.array([-0.35, -0.65, 0.67]), 0, 1); im = np.full((s.w * s.h, 3), 235.0); im[ray] = (c * l[:, None]).clip(0, 255); ims.append(im.reshape(s.h, s.w, 3).astype(np.uint8))
Image.fromarray(np.concatenate(ims, 1)).save(out)
