"""Bakes the painted views of a character into one texture for the light mesh.
usage: tex.py <rid> [size]   needs work/<rid>/{lo.npz, hi.npz, marks.json, paint_front.png, paint_turn.png}
1. every texel knows its 3D position; each picture is projected on what it sees, away from outlines and from anything that hides it
2. the pictures are brought to the same colours: a colour table per picture, learnt where it overlaps one that is already right
3. sharp blend by viewing angle; what no picture sees takes the colour of the nearest seen surface at about the same height"""
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage as ni
from scipy.spatial import cKDTree
from skimage.color import rgb2lab, lab2rgb
from geo import *
rid = sys.argv[1]; S = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; D = "work/%s/" % rid
lo = np.load(D + "lo.npz"); hi = np.load(D + "hi.npz"); M = json.load(open(D + "marks.json")); cam = M["cam"]; hv, hf = hi["v"].astype(float), hi["f"].astype(np.int64); H = M["h"]
v, f, nrm, fi, uv, vm = lo["v"].astype(float), lo["f"], lo["n"].astype(float), lo["fi"], lo["uv"], lo["vm"]

def texels():
    """Rasterise every triangle in UV space: texel -> 3D position, normal, triangle."""
    P = np.zeros((S, S, 3)); N = np.zeros((S, S, 3)); T = np.full((S, S), -1, np.int32); q = uv * S
    for t in range(len(fi)):
        a, b, c = q[fi[t]]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1; x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S - 1), min(y1, S - 1)
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        u = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den; w = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den; z = 1 - u - w
        e = 0.6 / np.sqrt(abs(den)) if abs(den) > 1 else 0.6; k = (u > -e) & (w > -e) & (z > -e) & ((T[y0:y1 + 1, x0:x1 + 1] < 0) | ((u >= 0) & (w >= 0) & (z >= 0)))
        if not k.any(): continue
        U = np.stack([u, w, z], -1).clip(0, 1); U /= U.sum(-1, keepdims=True); i = vm[fi[t]]
        P[y0:y1 + 1, x0:x1 + 1][k] = (U @ v[i])[k]; N[y0:y1 + 1, x0:x1 + 1][k] = (U @ nrm[i])[k]; T[y0:y1 + 1, x0:x1 + 1][k] = t
    return P, N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9), T

P, N, TRI = texels(); ok = TRI >= 0; p, n, tri = P[ok], N[ok], TRI[ok]; views = []

def figure(im):
    """Painted figure without the white paper around it (only white that is connected to the border counts as paper)."""
    paper = (im.min(-1) > 236) & (im.max(-1) - im.min(-1) < 12); l, _ = ni.label(paper); e = np.unique(np.concatenate([l[0], l[-1], l[:, 0], l[:, -1]])); return ~(np.isin(l, e[e > 0]))

def add(path, shot, rim, hide, name):
    """rim: pixels (at 640 high) to stay away from the outline, hide: from the edge of something nearer that covers the surface."""
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.float32); _, dep = clay(hv, hf, shot); fin = np.isfinite(dep); q = shot.h / 640; d2 = np.where(fin, dep, 9.0)
    good = fin & figure(im) if name != "front" else fin; inside = ni.distance_transform_edt(good) / q
    near = ni.minimum_filter(d2, 3); step = d2 - near > 0.03 * H; behind = ni.distance_transform_edt(~step) / q; lowest = d2 - ni.minimum_filter(d2, int(2 * hide * q) | 1) > 0.03 * H   # this pixel lies behind an edge close by
    keep = np.clip((inside - rim) / 3.0, 0, 1) * np.where(lowest, np.clip((behind - hide * 0.6) / (hide * 0.4), 0, 1), np.clip((behind - rim * 0.6) / 2.0, 0, 1))
    # rim light painted along the outline: paler than the surface a little further in -> not the material's own colour
    R = 13.0; g = np.stack(np.gradient(ni.gaussian_filter(inside * q, 2.0))); g /= np.linalg.norm(g, axis=0) + 1e-6; yy, xx = np.mgrid[0:shot.h, 0:shot.w]; st = np.clip(R - inside, 0, None) * q
    L = ni.gaussian_filter(rgb2lab(im / 255.0)[..., 0], 0.8 * q); deep = ni.map_coordinates(L, [yy + g[0] * st, xx + g[1] * st], order=1, mode="nearest"); keep = keep * np.where((inside < R) & good, np.clip(1.6 - (L - deep) / 14.0, 0, 1), 1.0)
    x, y, z = shot.project(p); xi, yi = np.clip(x.astype(int), 0, shot.w - 1), np.clip(y.astype(int), 0, shot.h - 1); ins = (x > 1) & (x < shot.w - 2) & (y > 1) & (y < shot.h - 2)
    cos = -(n @ shot.d); w = ins * (z < dep[yi, xi] + 0.015 * H) * keep[yi, xi] * np.clip((cos - 0.12) / 0.88, 0, 1)
    c = np.stack([ni.map_coordinates(im[..., k], [y - 0.5, x - 0.5], order=1, mode="nearest") for k in range(3)], -1); views.append(dict(name=name, w=w, lab=rgb2lab(c / 255.0)))

w, h, ppm, c = cam["w"], cam["h"], cam["ppm"], cam["c"]; F2 = Image.open(D + "paint_front.png").size[0] / w; add(D + "paint_front.png", Shot("front", int(w * F2), int(h * F2), ppm * F2, c), 4.0, 5.0, "front")
a = Image.open(D + "paint_turn.png").convert("RGB")
for q in cam["turn"]:
    t = Image.new("RGB", (q["w"], q["h"]), (255, 255, 255)); t.paste(a.crop((max(0, q["x0"]), 0, min(a.width, q["x0"] + q["w"]), q["h"])), (max(0, -q["x0"]), 0)); t.save(D + "_t_%s.png" % q["name"])
    add(D + "_t_%s.png" % q["name"], Shot(q["name"], q["w"], q["h"], q["ppm"], q["c"]), 3.0, 14.0 if q["name"] != "back" else 8.0, q["name"])

# ---- same colours in every picture: per view a colour table (Lab grid), learnt where it overlaps a picture that is already right
nt = len(f); area = np.bincount(tri, minlength=nt) + 1e-9
def tri_mean(q, lab): s = np.bincount(tri, q["w"], nt); return np.stack([np.bincount(tri, q["w"] * lab[:, k], nt) for k in range(3)], 1) / (s[:, None] + 1e-9), s / area
LO, STEP, NG = np.array([0.0, -80, -80]), np.array([5.0, 8, 8]), (21, 21, 23); grid = np.stack(np.meshgrid(*[np.arange(k) for k in NG], indexing="ij"), -1).reshape(-1, 3) * STEP + LO
def table(src, d, wt):
    """offset for every node of the colour grid: weighted mean of the differences seen on about that colour, outliers ignored"""
    r = wt.copy()
    for _ in range(4):
        near = np.exp(-((src[:, None] - src[None]) ** 2).sum(-1) / (2 * 9.0 ** 2)) * r[None]; fit = near @ d / (near.sum(1)[:, None] + 1e-9); r = wt / (1 + (np.linalg.norm(d - fit, axis=1) / 8.0) ** 2)
    g2 = ((grid[:, None] - src[None]) ** 2).sum(-1); out = 0; tot = 0
    for sg, k in ((8.0, 1.0), (20.0, 0.03)): kn = np.exp(-g2 / (2 * sg ** 2)) * r[None] * k; out = out + kn @ d; tot = tot + kn.sum(1)
    return out / (tot + 0.004 * r.sum())[:, None]
base = [views[0]]; info = []
for q in (views[1], views[3], views[2]):   # profiles first, then the back against the corrected profiles
    mj, sj = tri_mean(q, q["lab"]); src, d, wt = [], [], []
    for r in base:
        mi, si = tri_mean(r, r["lab"]); t = np.nonzero((si > 0.4) & (sj > 0.4))[0]; e = mi[t] - mj[t]; k = np.linalg.norm(e, axis=1) < 42; src.append(mj[t][k]); d.append(e[k]); wt.append((area[t] * np.minimum(si, sj)[t])[k])
    src, d, wt = np.concatenate(src), np.concatenate(d), np.concatenate(wt); g = table(src, d * ([0.7, 1, 1] if q["name"] == "back" else [0.4, 0.6, 0.6]), wt / wt.sum()).reshape(*NG, 3); pos = ((q["lab"] - LO) / STEP).T
    o = np.stack([ni.map_coordinates(g[..., k], pos, order=1, mode="nearest") for k in range(3)], 1); q["lab"] = q["lab"] + o; base.append(q); info.append("%s shift %.1f from %d" % (q["name"], np.linalg.norm(o[q["w"] > 0.3], axis=1).mean(), len(src)))
W = np.zeros(len(p)); C = np.zeros((len(p), 3))
for k, q in enumerate(views):
    w = q["w"] ** 4 * (1.6 if k == 0 else 1.0); C += q["lab"] * w[:, None]; W += w; info.append("%s %.2f" % (q["name"], (q["w"] > 0.05).mean()))
good = W > 2e-4; col = np.zeros_like(C); col[good] = C[good] / W[good][:, None]

# ---- unseen: nearest seen surface, moving up or down costs three times more than going round
key = np.concatenate([p * [1, 1, 3] / H, n * 0.05, lo["seg"][f[tri][:, 0]][:, None] * 0.12], 1); dist, ix = cKDTree(key[good]).query(key[~good], k=6); col[~good] = np.median(col[good][ix], 1)
rgb = lab2rgb(col[None])[0] * 255; T = np.zeros((S, S, 3)); T[ok] = rgb
hole = np.zeros((S, S), bool); hole[ok] = ~good; soft = np.stack([ni.gaussian_filter(T[..., k] * ok, 2.0) for k in range(3)], -1) / (ni.gaussian_filter(ok.astype(float), 2.0)[..., None] + 1e-6); T[hole] = soft[hole]
ix = ni.distance_transform_edt(~ok, return_distances=False, return_indices=True); T = T[ix[0], ix[1]]
Image.fromarray(T.clip(0, 255).astype(np.uint8)).save(D + "tex.png"); print(rid, info, "seen %.2f" % good.mean())
if "--parts" in sys.argv:   # which picture each texel came from
    best = np.stack([q["w"] for q in views]).argmax(0); pal = np.array([[230, 90, 60], [70, 160, 230], [90, 200, 90], [230, 200, 60]]); U = np.zeros((S, S, 3), np.uint8); U[ok] = np.where(good[:, None], pal[best % 4], 30); Image.fromarray(U).save(D + "tex_from.png")
vc = np.zeros((len(v), 3)); cnt = np.zeros(len(v)); np.add.at(vc, vm, T[np.clip((uv[:, 1] * S).astype(int), 0, S - 1), np.clip((uv[:, 0] * S).astype(int), 0, S - 1)]); np.add.at(cnt, vm, 1); np.save(D + "vcol.npy", vc / cnt[:, None])
