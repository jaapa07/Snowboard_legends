"""Texture layout of the light mesh: the face gets its own piece with about 2.5 times the sharpness of the body, the rest is packed tightly.
uvmap.py <rid> [rid ...] : recomputes the layout inside work/<rid>/lo.npz (the shape stays the same)"""
import sys, json, time, numpy as np, xatlas

def face_patch(v, f, nrm, seg, M):
    """Triangles of the face (forehead to chin), one connected patch that looks forward."""
    c = v[f].mean(1); n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    hh = M["head_top"] - M["neck_z"]; fz = M["neck_z"] + 0.36 * hh; r = np.hypot(c[:, 0] / 0.40, (c[:, 2] - fz) / 0.44) / hh; m = (seg[f] == 1).all(1) & (r < 1) & (c[:, 1] < M["neck"][1]) & (n[:, 1] < -0.15)
    e = {}
    for t in np.nonzero(m)[0]:
        for a, b in ((0, 1), (1, 2), (2, 0)): e.setdefault(tuple(sorted((int(f[t, a]), int(f[t, b])))), []).append(int(t))
    nb = {int(t): [] for t in np.nonzero(m)[0]}
    for l in e.values():
        for a in l: nb[a] += [b for b in l if b != a]
    left = set(nb); best = []
    while left:
        st = [left.pop()]; grp = list(st)
        while st:
            for b in nb[st.pop()]:
                if b in left: left.remove(b); st.append(b); grp.append(b)
        if len(grp) > len(best): best = grp
    out = np.zeros(len(f), bool); out[best] = True; return out

def calm_face(v, f, n, face, seg):
    """Normals of the face without the noise of small folds: the light runs evenly over forehead, eyelids and cheeks."""
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); g = np.zeros_like(n); [np.add.at(g, f[:, k], fn) for k in range(3)]; g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-12
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]); deg = np.bincount(a, minlength=len(v))[:, None].clip(1)
    on = np.zeros(len(v)); on[np.unique(f[face])] = 1.0; on = on[:, None]; out = np.where((n * g).sum(1, keepdims=True) < 0.2, g, n) * on + n * (1 - on); s = out.copy()
    for _ in range(5): t = np.zeros_like(s); np.add.at(t, a, s[b]); s = s * 0.4 + t / deg * 0.6; s = np.where(on > 0, s, n); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-12
    head = v[np.unique(f[face])]; c = np.array([0.0, np.median(v[seg == 1][:, 1]), 0.5 * (head[:, 2].min() + head[:, 2].max())]); r = np.array([np.abs(head[:, 0]).max(), c[1] - head[:, 1].min(), 0.62 * np.ptp(head[:, 2])]); ball = (v - c) / r ** 2; ball /= np.linalg.norm(ball, axis=1, keepdims=True) + 1e-12
    ring = on.copy()
    for w in (0.6, 0.3): t = np.zeros_like(ring); np.add.at(t, a, (ring[b] > 0).astype(float)); ring = np.where((ring <= 0) & (t > 0) & (ball[:, 1:2] < 0) & (seg == 1)[:, None], w, ring)   # fades out over the two rows of points around the face
    s = s * 0.4 + ball * 0.6; k = ring * 0.92; out = out * (1 - k) + s * k; return out / (np.linalg.norm(out, axis=1, keepdims=True) + 1e-12)

def soft_steps(v, f, face, rounds=4):
    """Takes the small steps out of the face (eyelids, folds under the fringe). Only the depth moves, so the drawing still fits."""
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]); k = np.zeros(len(v), bool); k[np.unique(f[face])] = True; out = np.zeros(len(v), bool); out[np.unique(f[~face])] = True; move = k & ~out
    use = k[a] & k[b]; a, b = a[use], b[use]; deg = np.bincount(a, minlength=len(v)).clip(1); y = v[:, 1].copy()
    for _ in range(rounds): m = np.bincount(a, y[b], len(v)) / deg; y = np.where(move, 0.45 * y + 0.55 * m, y)
    v = v.copy(); v[:, 1] = y; return v

def layout(v, f, nrm, seg, M, face_scale=2.5, head_scale=1.2):
    face = face_patch(v, f, nrm, seg, M); at = xatlas.Atlas(); parts = []; up = np.clip((v[:, 2] - M["neck_z"]) / (0.12 * M["h"]), 0, 1) * (seg == 1); c0 = np.array([0.0, M["neck"][1], M["neck_z"]]); g = c0 + (v - c0) * (1 + (head_scale - 1) * up)[:, None]
    for m, p in ((face, v * face_scale), (~face, g)):
        ids, inv = np.unique(f[m], return_inverse=True); at.add_mesh(p[ids].astype(np.float32), inv.reshape(-1, 3).astype(np.uint32), nrm[ids].astype(np.float32)); parts.append((m, ids))
    co = xatlas.ChartOptions(); co.max_iterations = 4; co.max_cost = 4.0; co.normal_deviation_weight = 1.6; co.roundness_weight = 0.02; co.straightness_weight = 4.0
    po = xatlas.PackOptions(); po.resolution = 1024; po.padding = 3; po.bilinear = True; po.blockAlign = False; po.bruteForce = True; at.generate(co, po)
    fi = np.zeros((len(f), 3), np.int32); vm, uv = [], []; k = 0
    for i, (m, ids) in enumerate(parts): a, b, c = at[i]; fi[m] = b.astype(np.int32) + k; vm.append(ids[a]); uv.append(c); k += len(a)
    return np.concatenate(vm).astype(np.int32), fi, np.concatenate(uv).astype(np.float32), face, "charts %d atlas %dx%d util %.2f" % (at.chart_count, at.width, at.height, at.utilization)

if __name__ == "__main__":
    for rid in sys.argv[1:]:
        D = "work/%s/" % rid; t = time.time(); d = dict(np.load(D + "lo.npz")); M = json.load(open(D + "marks.json"))
        d.setdefault("n0", d["n"]); d.setdefault("v0", d["v"]); v, f = d["v0"].astype(float), d["f"].astype(np.int64); face = face_patch(v, f, d["n0"].astype(float), d["seg"], M); v = soft_steps(v, f, face); d["v"] = v.astype(np.float32); d["n"] = calm_face(v, f, d["n0"].astype(float), face, d["seg"]).astype(np.float32)
        d["vm"], d["fi"], d["uv"], face, info = layout(d["v"].astype(float), d["f"].astype(np.int64), d["n"].astype(float), d["seg"], M); np.savez_compressed(D + "lo.npz", **d); print(rid, info, "face tris", face.sum(), "%.0fs" % (time.time() - t))
