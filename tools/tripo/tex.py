"""Bakes the painted views of a character into one texture for the light mesh.
usage: tex.py <rid> [size]   needs work/<rid>/{lo.npz, hi.npz, marks.json, paint_front.png, paint_turn.png}
1. every texel knows its 3D position; each picture is projected on what it sees, away from outlines and from anything that hides it
2. the pictures are brought to the same colours: a colour table per picture, learnt where it overlaps one that is already right
3. sharp blend by viewing angle; what no picture sees takes the colour of the nearest seen surface at about the same height"""
import sys, os, json, warnings, numpy as np
warnings.filterwarnings("ignore", category=RuntimeWarning)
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

P, N, TRI = texels(); ok = TRI >= 0; p, n, tri = P[ok], N[ok], TRI[ok]; views = []; SEG = lo["seg"][f[tri][:, 0]]
BALL = np.linalg.norm(p - np.array(M["ball"][:3]), axis=1) < M["ball"][3] if "ball" in M else np.zeros(len(p), bool)   # a part added by fix_shape.py: the drawing does not show it, the paintings do
q_ = uv[fi] * S; A_ = np.stack([q_[:, 1] - q_[:, 0], q_[:, 2] - q_[:, 0]], 1); B_ = np.stack([v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]], 1); det = A_[:, 0, 0] * A_[:, 1, 1] - A_[:, 0, 1] * A_[:, 1, 0]; A_[np.abs(det) < 1e-6] = np.eye(2)
J = np.linalg.solve(A_, B_); J *= np.minimum(1.0, 0.02 * H / (np.linalg.norm(J, axis=2, keepdims=True) + 1e-12))   # how far the surface moves per texel in u and v: every texel is sampled at four points

def figure(im, sil, q):
    """Painted figure without the white paper around it (only white that is connected to the border and near the outline counts as paper: white clothes stay)."""
    paper = (im.min(-1) > 236) & (im.max(-1) - im.min(-1) < 12) & (ni.distance_transform_edt(sil) < 9 * q); l, _ = ni.label(paper); e = np.unique(np.concatenate([l[0], l[-1], l[:, 0], l[:, -1]])); return ~(np.isin(l, e[e > 0]))

def agree(im, d2, good, q):
    """Does the painting follow the sculpture? Around every edge where one part covers another the painting must change colour at the same place. -> local trust 0..1"""
    lab = rgb2lab(im / 255.0); g = np.sqrt(sum(ni.gaussian_gradient_magnitude(lab[..., k], 0.9 * q) ** 2 for k in range(3))); e = d2 - ni.minimum_filter(d2, 3) > 0.02 * H; e = e & good
    near = ni.distance_transform_edt(~(g > 3.0 / q)) < 3.0 * q; G = lambda x: ni.gaussian_filter(x.astype(float), 9 * q); n = G(e); return np.where(n > 0.004, G(e & near) / (n + 1e-9), 1.0), (e & near).sum() / max(1, e.sum())
def add(path, shot, rim, hide, name, mirror=False):
    """rim: pixels (at 640 high) to stay away from the outline, hide: from the edge of something nearer that covers the surface. mirror: use the picture for the other side of the body."""
    sg = np.array([-1.0, 1, 1]) if mirror else np.ones(3); p, n = P[ok] * sg, N[ok] * sg
    im = np.asarray(Image.open(path).convert("RGB")).astype(np.float32); _, dep = clay(hv, hf, shot); fin = np.isfinite(dep); q = shot.h / 640; d2 = np.where(fin, dep, 9.0)
    good = fin & figure(im, fin, q) if name != "front" else fin; inside = ni.distance_transform_edt(good) / q
    thr = (0.07 if name == "front" else 0.03) * H; near = ni.minimum_filter(d2, 3); step = d2 - near > thr; behind = ni.distance_transform_edt(~step) / q; lowest = d2 - ni.minimum_filter(d2, int(2 * hide * q) | 1) > thr   # this pixel lies behind an edge close by
    keep = np.clip((inside - rim) / 3.0, 0, 1) * np.where(lowest, np.clip((behind - hide * 0.6) / (hide * 0.4), 0, 1), np.clip((behind - rim * 0.6) / 2.0, 0, 1))
    # rim light painted along the outline: paler than the surface a little further in -> not the material's own colour
    R = 13.0; g = np.stack(np.gradient(ni.gaussian_filter(inside * q, 2.0))); g /= np.linalg.norm(g, axis=0) + 1e-6; yy, xx = np.mgrid[0:shot.h, 0:shot.w]; st = np.clip(R - inside, 0, None) * q
    L = ni.gaussian_filter(rgb2lab(im / 255.0)[..., 0], 0.8 * q); deep = ni.map_coordinates(L, [yy + g[0] * st, xx + g[1] * st], order=1, mode="nearest"); keep = keep * np.where((inside < R) & good, np.clip(1.6 - (L - deep) / 14.0, 0, 1), 1.0)
    if name != "front":
        tr, sc = agree(im, d2, good, q); keep = keep * np.clip((tr - 0.35) / 0.4, 0, 1); score[name] = sc
    x, y, z = shot.project(p); xi, yi = np.clip(x.astype(int), 0, shot.w - 1), np.clip(y.astype(int), 0, shot.h - 1); ins = (x > 1) & (x < shot.w - 2) & (y > 1) & (y < shot.h - 2)
    cos = -(n @ shot.d); ang = np.clip((cos - 0.12) / 0.88, 0, 1); kp = keep[yi, xi]; _, own = clay(v, f, shot); behind_by = z - np.where(np.isfinite(own), own, 0)[yi, xi]; own = behind_by < 0.006 * H   # visible on the light mesh itself: where simplifying opened a fold (mouth), its back wall is what the picture shows
    if name == "front":   # inside the figure the drawing is always right, also in folds, next to lips and under the fringe
        slit = (inside[yi, xi] >= np.where(SEG == 1, 34, 9)) & (cos > -0.5) & (behind_by > 0.002 * H) & (behind_by < np.where(SEG == 1, 0.022, 0.013) * H); own = own | slit   # walls of a shallow slit (pocket, zip, eyelid) keep the colour painted over them
        inner = ((inside[yi, xi] >= 34) & own) | slit; ang = np.where(inner, np.maximum(ang, np.where(SEG == 1, 0.38, 0.135)), ang); kp = np.where(inner & (SEG == 1), np.maximum(kp, 0.7), kp)
    w = ins * ((z < dep[yi, xi] + (0.03 if mirror else 0.015) * H) | own) * kp * ang
    c = 0
    for du, dv in ((-0.27, -0.27), (0.27, -0.27), (-0.27, 0.27), (0.27, 0.27)):
        xs, ys, _ = shot.project((P[ok] + J[tri, 0] * du + J[tri, 1] * dv) * sg); c = c + 0.25 * np.stack([ni.map_coordinates(im[..., k], [ys - 0.5, xs - 0.5], order=1, mode="nearest") for k in range(3)], -1)
    a = ins * ang; views.append(dict(name=name, w=w, w0=w.copy(), a=a, edge=inside[yi, xi], lab=rgb2lab(c / 255.0), k=0.12 if mirror else 1.0))

score = {}; w, h, ppm, c = cam["w"], cam["h"], cam["ppm"], cam["c"]; F2 = Image.open(D + "paint_front.png").size[0] / w; add(D + "paint_front.png", Shot("front", int(w * F2), int(h * F2), ppm * F2, c), 4.0, 5.0, "front")
a = Image.open(D + "paint_turn.png").convert("RGB"); one = [t.split("=")[1] for t in sys.argv if t.startswith("--profile=")]   # --profile=left: that profile for both sides
SH = {}
for q in cam["turn"]:
    t = Image.new("RGB", (q["w"], q["h"]), (255, 255, 255)); t.paste(a.crop((max(0, q["x0"]), 0, min(a.width, q["x0"] + q["w"]), q["h"])), (max(0, -q["x0"]), 0)); t.save(D + "_t_%s.png" % q["name"]); SH[q["name"]] = Shot(q["name"], q["w"], q["h"], q["ppm"], q["c"])
    if q["name"] == "back" or not one or q["name"] == one[0]: add(D + "_t_%s.png" % q["name"], SH[q["name"]], 3.0, 14.0 if q["name"] != "back" else 8.0, q["name"])
for n_ in ("left", "right"):   # what one profile does not show properly comes from the other one, mirrored
    if not one or n_ == one[0]: add(D + "_t_%s.png" % n_, SH[n_], 4.0, 14.0, n_ + "*", mirror=True)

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
base = [views[0]]; info = ["fits " + " ".join("%s %.2f" % kv for kv in score.items() if "*" not in kv[0])]
for q in [q for q in views[1:] if q["name"] != "back"] + [q for q in views if q["name"] == "back"]:   # profiles first, then the back against the corrected profiles
    mj, sj = tri_mean(q, q["lab"]); src, d, wt = [], [], []
    for r in base:
        mi, si = tri_mean(r, r["lab"]); t = np.nonzero((si > 0.4) & (sj > 0.4))[0]; e = mi[t] - mj[t]; k = np.linalg.norm(e, axis=1) < 42; src.append(mj[t][k]); d.append(e[k]); wt.append((area[t] * np.minimum(si, sj)[t])[k])
    src, d, wt = np.concatenate(src), np.concatenate(d), np.concatenate(wt); g = table(src, d * ([0.7, 1, 1] if q["name"] == "back" else [0.4, 0.6, 0.6]), wt / wt.sum()).reshape(*NG, 3); pos = ((q["lab"] - LO) / STEP).T
    o = np.stack([ni.map_coordinates(g[..., k], pos, order=1, mode="nearest") for k in range(3)], 1); q["lab"] = q["lab"] + o; base.append(q); info.append("%s shift %.1f from %d" % (q["name"], np.linalg.norm(o[q["w"] > 0.3], axis=1).mean(), len(src)))
# ---- a painting may not invent clothes: every colour has to exist in the front drawing at about that height, and next to what the front or the back really shows
TONE = np.array([0.45, 1.0, 1.0]); fr = views[0]; rng = np.random.default_rng(3); pick = lambda m, n: rng.permutation(np.nonzero(m)[0])[:n]
i0 = pick(fr["w"] > 0.2, 24000); pal_tree = cKDTree(np.concatenate([fr["lab"][i0] * TONE, p[i0][:, 2:] / H * 95.0], 1))
for q in views[1:]:
    m = np.nonzero(q["w"] > 0)[0]; d, _ = pal_tree.query(np.concatenate([q["lab"][m] * TONE, p[m][:, 2:] / H * 95.0], 1), k=[70]); inv = np.clip((d[:, 0] - 12.0) / 6.0, 0, 1); q["w"][m] *= 1 - inv; q["odd"] = float((inv > 0.5).mean())
sq = [(q, pick((q["a"] > 0.72) & (q["w"] > 0.5), 14000)) for q in views if q["k"] == 1.0]   # what each picture sees squarely; another picture has to show about the same colour close by
def second_nearest_colour(ref, m, lab, tone, reach=0.06):
    """Colour distance from texels m to what the reference texels around them show (second best of 24), and how many there are."""
    pp = np.concatenate([p[i] for r, i in ref]) / H; cc = np.concatenate([r["lab"][i] for r, i in ref]) * tone; d, ix = cKDTree(pp).query(p[m] / H, k=24, distance_upper_bound=reach); far = ~np.isfinite(d)
    e = np.linalg.norm(cc[np.where(far, 0, ix)] - (lab[m] * tone)[:, None], axis=2); Lm = np.nanmedian(np.where(far, np.nan, cc[np.where(far, 0, ix)][..., 0] / tone[0]), axis=1) if len(m) else np.zeros(0)
    return np.sort(np.where(far, 999.0, e), 1)[:, 1], (~far).sum(1), Lm
for q in views[1:]:
    m = np.nonzero(q["w"] > 0)[0]; e, cnt, _ = second_nearest_colour([(r, i) for r, i in sq if r is not q], m, q["lab"], TONE); q["w"][m] *= np.where(cnt >= 8, 1 - np.clip((e - 17.0) / 9.0, 0, 1), 1.0)
# the front drawing itself is right except for the pale light painted along its outlines: grazing parts have to look like what is seen squarely around them
m = np.nonzero((fr["w"] > 0) & (fr["a"] < 0.66) & (fr["edge"] < 34))[0]; e, cnt, Lm = second_nearest_colour(sq, m, fr["lab"], np.array([0.75, 1.0, 1.0]), 0.075); fr["w"][m] *= np.where((cnt >= 8) & (fr["lab"][m, 0] > Lm + 3), 1 - np.clip((e - 6.5) / 4.0, 0, 1), 1.0)
for q in views: q["w"] = np.where(BALL, 0.0 if q is fr else q["w0"], q["w"])
info.append("odd colours " + " ".join("%s %.2f" % (q["name"], q["odd"]) for q in views[1:]))
W = np.zeros(len(p)); C = np.zeros((len(p), 3))
for k, q in enumerate(views):
    w = q["a"] ** 4 * np.clip((q["w"] / np.maximum(q["a"], 1e-6) - 0.04) / 0.96, 0, 1) * (1.4 if k == 0 else 1.0) * q["k"]; C += q["lab"] * w[:, None]; W += w; info.append("%s %.2f" % (q["name"], (q["w"] > 0.05).mean()))
good = W > 2e-4; col = np.zeros_like(C); col[good] = C[good] / W[good][:, None]

# ---- unseen or badly seen: the colour most of the well seen surface around has, moving up or down costs three times more than going round
ev = np.max([q["w"] * (0.8 if q["k"] < 1 else 1.0) for q in views], 0); t = np.clip((ev - 0.12) / 0.33, 0, 1); t = np.where(good, t * t * (3 - 2 * t), 0.0); t[good & (fr["w"] > 0.01) & (fr["edge"] >= 34)] = 1.0; need = np.nonzero(t < 0.999)[0]; strong = pick(ev > 0.5, 14000)
key = np.concatenate([p * [1, 1, 3] / H, n * 0.05, SEG[:, None] * 0.12, BALL[:, None] * 0.5], 1); dist, ix = cKDTree(key[strong]).query(key[need], k=48); cc = col[strong][ix]
ob = fr["lab"][need][:, 1:]; c0 = np.linalg.norm(ob, axis=1); c1 = np.linalg.norm(cc[..., 1:], axis=2); hue = np.clip(((cc[..., 1:] * ob[:, None]).sum(2) / (c0[:, None] * c1 + 1e-6) - 0.6) / 0.35, 0.01, 1); hue = np.where(((fr["w0"][need] > 0.02) & (c0 > 6))[:, None] & (c1 > 6), hue, 1.0)   # the drawing shows the hue even where light washes it out
ww = hue / (dist + 0.012); md = (cc * ww[..., None]).sum(1) / ww.sum(1)[:, None]
for _ in range(5): wm = ww * np.exp(-((cc - md[:, None]) ** 2).sum(2) / 500.0) + 1e-12; md = (cc * wm[..., None]).sum(1) / wm.sum(1)[:, None]   # climbs to the colour most of them share
ww = wm / (dist + 0.004)
fill = (cc * ww[..., None]).sum(1) / ww.sum(1)[:, None]; col[need] = fill * (1 - t[need])[:, None] + col[need] * t[need][:, None]
rgb = lab2rgb(col[None])[0] * 255; T = np.zeros((S, S, 3)); T[ok] = rgb
hole = np.zeros((S, S), bool); hole[ok] = ~good; soft = np.stack([ni.gaussian_filter(T[..., k] * ok, 2.0) for k in range(3)], -1) / (ni.gaussian_filter(ok.astype(float), 2.0)[..., None] + 1e-6); T[hole] = soft[hole]
ix = ni.distance_transform_edt(~ok, return_distances=False, return_indices=True); T = T[ix[0], ix[1]]
Image.fromarray(T.clip(0, 255).astype(np.uint8)).save(D + "tex.png"); print(rid, info, "seen %.2f" % good.mean())
if "--parts" in sys.argv:   # which picture each texel came from
    best = np.stack([q["w"] * q["k"] ** 0.25 for q in views]).argmax(0); pal = {"front": (230, 90, 60), "left": (70, 160, 230), "back": (90, 200, 90), "right": (230, 200, 60), "left*": (180, 110, 240), "right*": (240, 130, 200)}; pal = np.array([pal[q["name"]] for q in views]); U = np.zeros((S, S, 3), np.uint8); U[ok] = np.where(good[:, None], pal[best], 30); Image.fromarray(U).save(D + "tex_from.png")
vc = np.zeros((len(v), 3)); cnt = np.zeros(len(v)); np.add.at(vc, vm, T[np.clip((uv[:, 1] * S).astype(int), 0, S - 1), np.clip((uv[:, 0] * S).astype(int), 0, S - 1)]); np.add.at(cnt, vm, 1); np.save(D + "vcol.npy", vc / cnt[:, None])
