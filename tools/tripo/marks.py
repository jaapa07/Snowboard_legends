"""Joint landmarks of a generated character standing in an A-pose (Blender axes, feet on z=0, faces -y), read from its shape.
Everything is measured on a front silhouette plus slices of the mesh; tools/tripo/marks_fix.json can override single values."""
import numpy as np
from geo import *
def sil(v, f, n=900):
    h = v[:, 2].max(); ppm = n / h; w = int((np.abs(v[:, 0]).max() * 2 + 0.05) * ppm); s = Shot("front", w, n + 20, ppm, (0, 0, h / 2)); ray, tri, loc = hit(v, f, s)
    m = np.zeros(w * (n + 20), bool); m[ray] = True; return m.reshape(n + 20, w), s
def runs(row):
    d = np.diff(np.concatenate([[0], row.astype(int), [0]])); return list(zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]))
def marks(v, f):
    m, s = sil(v, f); H, W = m.shape; X = lambda c: (c - W / 2) / s.ppm; Z = lambda r: s.c[2] + (H / 2 - r) / s.ppm; h = v[:, 2].max(); M = {"h": h}
    R = [runs(m[r]) for r in range(H)]; row = lambda z: int(np.clip(H / 2 - (z - s.c[2]) * s.ppm, 0, H - 1))
    big = lambda rr, k=0.015: [q for q in rr if (q[1] - q[0]) / s.ppm > k * h]
    # crotch: highest row where the middle is empty between two legs
    cr = [r for r in range(row(0.6 * h), row(0.12 * h)) if any(X(a[1]) < 0.02 * h and X(b[0]) > -0.02 * h and X(b[0]) - X(a[1]) > 0.004 * h for a, b in zip(big(R[r]), big(R[r])[1:]))]
    M["crotch"] = Z(cr[0])
    # armpits: highest row with a gap between the trunk and each arm
    trunk = lambda r: next((q for q in big(R[r]) if X(q[0]) <= 0 <= X(q[1])), None)
    arm = {}
    for sd in (-1, 1):
        best = None
        for r in range(row(0.8 * h), row(0.3 * h)):
            t = trunk(r)
            if t is None: continue
            o = [q for q in big(R[r], 0.02) if (X(q[0]) > X(t[1]) if sd > 0 else X(q[1]) < X(t[0]))]
            if o: best = r; break
        t = trunk(best); arm[sd] = (X(t[1]) if sd > 0 else X(t[0]), Z(best))
    M["armpit"] = arm
    # neck: narrowest row between the armpits and the widest part of the head
    top = max(arm[1][1], arm[-1][1]); rows = range(row(h * 0.92), row(top + 0.02 * h)); wd = np.array([(max(q[1] for q in R[r]) - min(q[0] for q in R[r])) / s.ppm if R[r] else 0 for r in rows])
    zs = np.array([Z(r) for r in rows]); lo = int(np.argmax(wd * (zs > top + 0.10 * h))); cut = wd[lo:]; M["neck_z"] = float(zs[lo + int(np.argmin(cut))])
    mid = lambda p: (p.max(0) + p.min(0)) / 2
    def slab(z, x0=-9, x1=9, t=0.012):
        q = v[(np.abs(v[:, 2] - z) < t * h) & (v[:, 0] > x0) & (v[:, 0] < x1)]; return q
    nx = 0.09 * h; q = slab(M["neck_z"], -nx, nx); M["neck"] = [0.0, float(mid(q)[1]), M["neck_z"] - 0.018 * h]; M["head_top"] = float(v[np.abs(v[:, 0]) < 0.12 * h][:, 2].max())
    q = slab(M["crotch"] + 0.06 * h, -0.2 * h, 0.2 * h); M["hip"] = [0.0, float(mid(q)[1]), float(M["crotch"] + 0.045 * h)]
    q = slab((M["neck_z"] + arm[1][1]) / 2, -abs(arm[-1][0]), arm[1][0]); M["chest_y"] = float(mid(q)[1])
    for sd, n in ((1, "L"), (-1, "R")):
        ax, az = arm[sd]; col = int(ax * s.ppm + W / 2); up = [r for r in range(row(M["neck_z"] + 0.03 * h), row(az)) if m[r, col]]; zt = Z(up[0])
        sh = np.array([ax * 0.93, 0, az + (zt - az) * 0.44]); side = v[(v[:, 0] * sd > abs(ax) + 0.01 * h) & (v[:, 2] > 0.25 * h) & (v[:, 2] < zt + 0.03 * h)]
        near = side[(np.abs(side[:, 0] - ax) < 0.05 * h)]; sh[1] = mid(near)[1]
        tip = side[np.argsort(-(side[:, 0] * sd * 0.8 - side[:, 2] * 0.6))[:40]].mean(0); d = tip - sh; L = np.linalg.norm(d); d /= L
        t = (side - sh) @ d; r = np.linalg.norm(side - sh - t[:, None] * d, axis=1); bins = np.linspace(0.15, 0.97, 42); cen = []; rad = []
        for b in bins:
            k = np.abs(t / L - b) < 0.02; cen.append(mid(side[k]) if k.sum() > 5 else sh + d * b * L); rad.append(np.linalg.norm(side[k] - cen[-1], axis=1).mean() if k.sum() > 5 else 0)
        cen = np.array(cen); rad = np.array(rad); k = (bins > 0.58) & (bins < 0.82); wi = np.nonzero(k)[0][int(np.argmin(rad[k]))]
        wr = cen[wi]; ei = int(np.argmin(np.abs(bins - bins[wi] * 0.52))); M["shoulder." + n] = sh.tolist(); M["elbow." + n] = cen[ei].tolist(); M["wrist." + n] = wr.tolist(); M["tip." + n] = tip.tolist()
        leg = lambda z: mid(slab(z, 0 if sd > 0 else -0.35 * h, 0.35 * h if sd > 0 else 0))
        top_ = leg(M["crotch"] - 0.03 * h); hj = np.array([top_[0] * 0.9, M["hip"][1], M["hip"][2]])
        shaft = leg(0.115 * h); ank = np.array([shaft[0], shaft[1], 0.075 * h]); kz = (hj[2] + ank[2]) / 2 + 0.005 * h; kn = leg(kz); kn[2] = kz
        M["hipj." + n] = hj.tolist(); M["knee." + n] = kn.tolist(); M["ankle." + n] = ank.tolist()
        b = v[(v[:, 0] * sd > 0) & (v[:, 2] < 0.05 * h)]; M["sole." + n] = [*b.min(0).tolist(), *b.max(0).tolist()]
    M["armpit"] = {"L": arm[1], "R": arm[-1]}
    return M, m, s
def overlay(v, f, M, path, view="front"):
    from PIL import Image, ImageDraw
    h = M["h"]; s = Shot(view, 760, 940, 880 / h, (0, 0, h / 2)); im, _ = clay(v, f, s); im = Image.fromarray(im); d = ImageDraw.Draw(im)
    P = lambda p: tuple(s.project(np.array([p], float))[i][0] for i in (0, 1)); hd = [0, M["neck"][1], (M["head_top"] + M["neck_z"]) / 2]
    for chain in (["hip", "neck"], *[[a + n for a in ("shoulder.", "elbow.", "wrist.", "tip.")] for n in "LR"], *[[a + n for a in ("hipj.", "knee.", "ankle.")] for n in "LR"]):
        pts = [P(M[k]) for k in chain]; d.line(pts, fill=(255, 60, 60), width=4)
        for q in pts: d.ellipse([q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7], fill=(40, 90, 255))
    q = P(hd); d.ellipse([q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7], fill=(0, 170, 60)); im.save(path)
