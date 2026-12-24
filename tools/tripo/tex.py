"""Bakes the painted views of a character into one texture for the light mesh.
usage: tex.py <rid> [size]   needs work/<rid>/{lo.npz,hi.npz,marks.json,paint_front.png,paint_back.png[,paint_sides.png,paint_face.png]}"""
import sys, os, json, numpy as np
from PIL import Image
from scipy import ndimage as ni
from scipy.spatial import cKDTree
from geo import *
rid = sys.argv[1]; S = int(sys.argv[2]) if len(sys.argv) > 2 else 1024; D = "work/%s/" % rid
lo = np.load(D + "lo.npz"); hi = np.load(D + "hi.npz"); M = json.load(open(D + "marks.json")); cam = M["cam"]; hv, hf = hi["v"].astype(float), hi["f"].astype(np.int64)
v, f, nrm, fi, uv, vm = lo["v"].astype(float), lo["f"], lo["n"].astype(float), lo["fi"], lo["uv"], lo["vm"]
def texels():
    """Rasterise every triangle in UV space: texel -> 3D position, normal, part."""
    P = np.zeros((S, S, 3)); N = np.zeros((S, S, 3)); ok = np.zeros((S, S), bool); G = np.zeros((S, S), np.int8); q = uv * S
    for t in range(len(fi)):
        a, b, c = q[fi[t]]; x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1; x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 1
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S - 1), min(y1, S - 1)
        den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        u = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / den; w = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / den; z = 1 - u - w
        e = 0.6 / np.sqrt(abs(den)) if abs(den) > 1 else 0.6; k = (u > -e) & (w > -e) & (z > -e) & (~ok[y0:y1 + 1, x0:x1 + 1] | ((u >= 0) & (w >= 0) & (z >= 0)))
        if not k.any(): continue
        U = np.stack([u, w, z], -1).clip(0, 1); U /= U.sum(-1, keepdims=True); i = vm[fi[t]]
        P[y0:y1 + 1, x0:x1 + 1][k] = (U @ v[i])[k]; N[y0:y1 + 1, x0:x1 + 1][k] = (U @ nrm[i])[k]; ok[y0:y1 + 1, x0:x1 + 1] |= k; G[y0:y1 + 1, x0:x1 + 1][k] = lo["seg"][i[0]]
    return P, N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9), ok, G
def view(path, shot):
    """Painted picture with colours pulled in from the edges, its depth map and how far each pixel is from an outline."""
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.float32); im = im if im.shape[:2] == (shot.h, shot.w) else np.asarray(Image.open(path).convert("RGB").resize((shot.w, shot.h), Image.LANCZOS)).astype(np.float32)
    _, dep = clay(hv, hf, shot); fin = np.isfinite(dep); d2 = np.where(fin, dep, 9.0)
    q = shot.w / 640; jump = (ni.maximum_filter(d2, 3) - ni.minimum_filter(d2, 3)) > 0.035 * M["h"]; dist = ni.distance_transform_edt(~jump & fin) / q
    core = fin & (dist > 2.5); idx = ni.distance_transform_edt(~core, return_distances=False, return_indices=True)
    same = np.abs(d2 - d2[idx[0], idx[1]]) < 0.05 * M["h"]; src = im.copy(); src[~core] = im[idx[0], idx[1]][~core]; return src, d2, np.clip(dist / 6.0, 0.05, 1), same | core
P, N, ok, G = texels(); p, n = P[ok], N[ok]; W = np.zeros(len(p)); C = np.zeros((len(p), 3)); info = []
def add(path, shot, gain=1.0, power=3.0, mask=None):
    global W, C
    src, dep, edge, same = view(path, shot); x, y, z = shot.project(p); xi, yi = np.clip(x.astype(int), 0, shot.w - 1), np.clip(y.astype(int), 0, shot.h - 1); ins = (x > 1) & (x < shot.w - 2) & (y > 1) & (y < shot.h - 2)
    vis = ins & (z < dep[yi, xi] + 0.02 * M["h"]); w = np.clip(-(n @ shot.d) - 0.08, 0, 1) ** power * vis * edge[yi, xi] * same[yi, xi] * gain
    if mask is not None: w = w * mask(x, y)
    c = np.stack([ni.map_coordinates(src[..., k], [y - 0.5, x - 0.5], order=1, mode="nearest") for k in range(3)], -1); C += c * w[:, None]; W += w; info.append((os.path.basename(path), round(float((w > 0.01).mean()), 2)))
w, h, ppm, c = cam["w"], cam["h"], cam["ppm"], cam["c"]
F2 = Image.open(D + "paint_front.png").size[0] / w; add(D + "paint_front.png", Shot("front", int(w * F2), int(h * F2), ppm * F2, c))
if os.path.exists(D + "paint_turn.png"):
    a = Image.open(D + "paint_turn.png").convert("RGB")
    for q in cam["turn"]:
        t = Image.new("RGB", (q["w"], q["h"]), (255, 255, 255)); t.paste(a.crop((max(0, q["x0"]), 0, min(a.width, q["x0"] + q["w"]), q["h"])), (max(0, -q["x0"]), 0)); t.save(D + "_t_%s.png" % q["name"])
        add(D + "_t_%s.png" % q["name"], Shot(q["name"], q["w"], q["h"], q["ppm"], q["c"]), 1.0 if q["name"] == "back" else 0.45)
if os.path.exists(D + "paint_face.png"):
    q = cam["face"]; soft = lambda x, y: np.clip(np.minimum(np.minimum(x, q["w"] - x), np.minimum(y, q["h"] - y)) / 60.0, 0, 1); add(D + "paint_face.png", Shot("front", q["w"], q["h"], q["ppm"], q["c"]), 12.0, 3.0, soft)
good = W > 0.02; col = np.zeros_like(C); col[good] = C[good] / W[good][:, None]
# what no picture sees takes the colour of the nearest seen surface facing about the same way
key = np.concatenate([p / M["h"], n * 0.06], 1); _, ix = cKDTree(key[good]).query(key[~good], k=4); col[~good] = col[good][ix].mean(1)
T = np.zeros((S, S, 3)); T[ok] = col; idx = ni.distance_transform_edt(~ok, return_distances=False, return_indices=True); T = T[idx[0], idx[1]]
Image.fromarray(T.clip(0, 255).astype(np.uint8)).save(D + "tex.png"); print(rid, info, "seen %.2f" % good.mean())
vc = np.zeros((len(v), 3)); cnt = np.zeros(len(v)); np.add.at(vc, vm, T[np.clip((uv[:, 1] * S).astype(int), 0, S - 1), np.clip((uv[:, 0] * S).astype(int), 0, S - 1)]); np.add.at(cnt, vm, 1); np.save(D + "vcol.npy", vc / cnt[:, None])
