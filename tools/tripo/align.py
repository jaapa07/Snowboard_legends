"""Bring the drawing onto the model's own front view: scale/shift from the silhouettes, then a smooth warp that makes the outlines coincide.
align.py <rid> <drawing.png> <mask.png> -> work/<rid>/paint_front.png (same camera as clay_front.png)"""
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage as ni
from scipy.optimize import minimize
from geo import *
rid, dr, ms = sys.argv[1:4]; D = "work/%s/" % rid; M = json.load(open(D + "marks.json")); c = M["cam"]; W, H = c["w"], c["h"]
hi = np.load(D + "hi.npz"); hv, hf = hi["v"].astype(float), hi["f"].astype(np.int64); clayim, dep = clay(hv, hf, Shot("front", W, H, c["ppm"], c["c"]), vnormals(hv, hf)); sil = np.isfinite(dep)
A = np.asarray(Image.open(dr).convert("RGB")).astype(np.float32); m = np.asarray(Image.open(ms)) > 127
def box(k): y, x = np.nonzero(k); return x.min(), x.max(), y.min(), y.max()
b0, b1 = box(m), box(sil); sd = lambda k: ni.distance_transform_edt(k) - ni.distance_transform_edt(~k); S1 = np.clip(sd(sil), -40, 40); S0 = np.clip(sd(m) * (b1[3] - b1[2]) / (b0[3] - b0[2]), -60, 60)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def grid(p): return (yy - p[2]) / p[1], (xx - p[3]) / p[0]
def cost(p): gy, gx = grid(p); q = ni.map_coordinates(S0, [gy[::4, ::4], gx[::4, ::4]], order=1, mode="constant", cval=-60); return np.abs(np.clip(q, -40, 40) - S1[::4, ::4]).mean()
sx = (b1[1] - b1[0]) / (b0[1] - b0[0]); sy = (b1[3] - b1[2]) / (b0[3] - b0[2]); p0 = np.array([sx, sy, b1[2] - b0[2] * sy, b1[0] - b0[0] * sx]); r = minimize(cost, p0, method="Nelder-Mead", options=dict(maxiter=260, initial_simplex=p0 + np.vstack([np.zeros(4), np.diag([0.02, 0.02, 6, 6])]))); p = r.x
gy, gx = grid(p); print(rid, "scale %.4f %.4f shift %.1f %.1f cost %.2f->%.2f" % (*p[:2], *p[2:], cost(p0), r.fun))
# smooth residual: push the drawing's outline onto the model's outline (demons on the distance maps, coarse to fine)
u = np.zeros((2, H, W), np.float32)
for sig, it in ((18, 60), (10, 60), (6, 50)):
    for _ in range(it):
        q = np.clip(ni.map_coordinates(S0, [gy + u[0] / p[1], gx + u[1] / p[0]], order=1, mode="constant", cval=-60), -40, 40); g0, g1 = np.gradient(q); d = q - S1; band = np.abs(S1) < 14; den = g0 * g0 + g1 * g1 + 0.15; st = np.stack([-(d * g0 / den) * band, -(d * g1 / den) * band]); u += np.stack([ni.gaussian_filter(k, sig) for k in st.clip(-3, 3)]) * 2.2
q = ni.map_coordinates(S0, [gy + u[0] / p[1], gx + u[1] / p[0]], order=1, mode="constant", cval=-60) > 0; print("overlap IoU %.4f, warp max %.1f px mean %.2f" % ((q & sil).sum() / (q | sil).sum(), np.abs(u).max(), np.abs(u[:, sil]).mean()))
S = 2   # twice the camera size and smooth sampling: thin painted lines (mouth, lashes) keep clean edges
Y, X = np.mgrid[0:H * S, 0:W * S].astype(np.float32) / S; uy, ux = (ni.map_coordinates(k, [Y, X], order=1, mode="nearest") for k in u); sy_, sx_ = (Y + uy - p[2]) / p[1], (X + ux - p[3]) / p[0]
a = np.where(m[..., None], A, 255.0); idx = ni.distance_transform_edt(~ni.binary_erosion(m, iterations=2), return_distances=False, return_indices=True); a = A[idx[0], idx[1]]   # colours continue past the outline, no white fringe
out = np.stack([ni.map_coordinates(a[..., k], [sy_, sx_], order=3, mode="nearest") for k in range(3)], -1); Image.fromarray(out.clip(0, 255).astype(np.uint8)).save(D + "paint_front.png")
np.savez_compressed(D + "warp.npz", u=u, p=p); lo = np.asarray(Image.fromarray(out.clip(0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(np.float32)
mix = np.where(sil[..., None], lo * 0.5 + clayim * 0.5, 255); Image.fromarray(np.concatenate([np.where(sil[..., None], lo, 255), mix, clayim], 1).astype(np.uint8)).save(D + "align.png")
