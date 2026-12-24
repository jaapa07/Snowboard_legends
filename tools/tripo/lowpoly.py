"""Phone-sized version of a generated character: decimated mesh, smooth normals of the detailed shape, UVs, and rigid parts
(head, hands, boots) found with a minimum cut, i.e. the thinnest ring between them and the body.
usage: lowpoly.py <rid> [triangles]  (work/<rid>/hi.npz + marks.json -> work/<rid>/lo.npz)"""
import sys, json, numpy as np, trimesh, xatlas
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import maximum_flow, breadth_first_order
from geo import *
def ring_cut(v, f, src, dst):
    """Vertices on the src side of the thinnest loop of edges separating src from dst (boolean masks)."""
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0); n = len(v)
    # capacity of an edge = length of the cut crossing it (dual length ~ area / length of the edge)
    m = trimesh.Trimesh(v, f, process=False); area = np.zeros(n); np.add.at(area, f.reshape(-1), np.repeat(m.area_faces / 3, 3)); L = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1)
    cap = np.maximum(1, ((area[e[:, 0]] + area[e[:, 1]]) / np.maximum(L, 1e-4) * 2e5)).astype(np.int64); cap = np.minimum(cap, 2 ** 24)
    big = 2 ** 28; S, T = n, n + 1; a = np.nonzero(src)[0]; b = np.nonzero(dst)[0]
    r = np.concatenate([e[:, 0], e[:, 1], np.full(len(a), S), b]); c = np.concatenate([e[:, 1], e[:, 0], a, np.full(len(b), T)]); w = np.concatenate([cap, cap, np.full(len(a) + len(b), big)])
    g = coo_matrix((w.astype(np.int32), (r, c)), shape=(n + 2, n + 2)).tocsr(); fl = maximum_flow(g, S, T); res = g - fl.flow; res.data[res.data < 0] = 0; res.eliminate_zeros()
    o, _ = breadth_first_order(res, S, directed=True); k = np.zeros(n + 2, bool); k[o] = True; return k[:n]
def segment(v, f, M):
    h = M["h"]; seg = np.zeros(len(v), np.int8); x, y, z = v.T; arm = 0.9 * min(abs(M["armpit"]["L"][0]), abs(M["armpit"]["R"][0])); core = np.abs(x) < arm * 1.02
    hz = M["neck_z"]; seg[ring_cut(v, f, z > hz + 0.13 * h, (z < M["shoulder.L"][2] + 0.0 * h))] = 1
    for sd, n, a in ((1, "L", 2), (-1, "R", 3)):
        sh, el, wr, tip = (np.array(M[k + n]) for k in ("shoulder.", "elbow.", "wrist.", "tip.")); d = tip - sh; L = np.linalg.norm(d); d /= L; t = (v - sh) @ d / L; near = (x * sd > arm * 1.15) & (np.linalg.norm(v - sh - np.outer(t * L, d), axis=1) < 0.115 * h) & (seg != 1); tw = (wr - sh) @ d / L
        k = ring_cut(v, f, near & (t > tw + 0.07), ~(near & (t > tw - 0.10))); seg[k & near] = a
    boot = {}; roof = {n: M["knee." + n][2] - 0.02 * h for n in "LR"}
    for turn in (0, 1):                                             # both boots end at about the same height: the higher one is cut again below the other's top
        for sd, n in ((1, "L"), (-1, "R")):
            foot = (x * sd > 0) & (z < roof[n]); boot[n] = ring_cut(v, f, foot & (z < M["ankle." + n][2] + 0.02 * h), ~foot) & foot
        top = {n: z[boot[n]].max() for n in "LR"}; low = min(top.values())
        if max(top.values()) - low < 0.025 * h: break
        roof = {n: max(low + 0.02 * h, M["ankle." + n][2] + 0.035 * h) if top[n] > low else roof[n] for n in "LR"}
    seg[boot["L"]] = 4; seg[boot["R"]] = 5
    return seg
if __name__ == "__main__":
    rid = sys.argv[1]; tris = int(sys.argv[2]) if len(sys.argv) > 2 else 10000; D = "work/%s/" % rid
    d = np.load(D + "hi.npz"); hv, hf = d["v"].astype(float), d["f"].astype(np.int64); M = json.load(open(D + "marks.json"))
    v, f = decimate(hv, hf, tris); v, f, _ = biggest(v, f, 0.01)
    from scipy.spatial import cKDTree
    hn = vnormals(hv, hf); own0 = vnormals(v, f); _, ix = cKDTree(hv).query(v, k=6); w = np.clip((hn[ix] * own0[:, None]).sum(-1), 0.02, 1)[..., None]; nrm = (hn[ix] * w).sum(1); nrm /= np.linalg.norm(nrm, axis=1)[:, None] + 1e-9
    own = vnormals(v, f); bad = (nrm * own).sum(1) < 0.2; nrm[bad] = own[bad]
    seg = segment(v, f, M)
    # UVs: more texture for the face, which is what menus and portraits show large
    fz = M["neck_z"] + 0.42 * (M["head_top"] - M["neck_z"]); hh = M["head_top"] - M["neck_z"]; c = np.array([0.0, M["neck"][1], M["neck_z"]]); up = np.clip((v[:, 2] - M["neck_z"]) / (0.12 * M["h"]), 0, 1) * (seg == 1); g = c + (v - c) * (1 + 0.3 * up)[:, None]
    r = np.hypot(v[:, 0], v[:, 2] - fz) / (0.42 * hh); front = (seg == 1) & (v[:, 1] < M["neck"][1]); b = np.exp(-r ** 4) * front; fc = c + (np.array([0.0, c[1], fz]) - c) * 1.3; g[:, 0] += (g[:, 0] - fc[0]) * 0.4 * b; g[:, 2] += (g[:, 2] - fc[2]) * 0.4 * b; face = b > 0.5
    at = xatlas.Atlas(); at.add_mesh(g.astype(np.float32), f.astype(np.uint32), nrm.astype(np.float32)); co = xatlas.ChartOptions(); co.max_iterations = 4; co.max_cost = 4.0; co.normal_deviation_weight = 1.6; co.roundness_weight = 0.02; co.straightness_weight = 4.0
    po = xatlas.PackOptions(); po.resolution = 1024; po.padding = 4; po.bilinear = True; po.blockAlign = False; at.generate(co, po); vm, fi, uv = at[0]
    np.savez_compressed(D + "lo.npz", v=v.astype(np.float32), f=f.astype(np.int32), n=nrm.astype(np.float32), seg=seg, vm=vm.astype(np.int32), fi=fi.astype(np.int32), uv=uv.astype(np.float32), face=face)
    print(rid, "tris", len(f), "verts", len(v), "uv verts", len(vm), "charts", at.chart_count, "atlas %dx%d util %.2f" % (at.width, at.height, at.utilization), "seg", np.bincount(seg, minlength=6).tolist())
    C = np.array([[.75, .75, .78], [.95, .55, .35], [.35, .8, .45], [.3, .6, .95], [.9, .8, .3], [.75, .4, .85]])[seg]; h = M["h"]; ims = []
    for w in ("front", "left", "back"):
        s = Shot(w, 640, 880, 830 / h, (0, 0, h / 2)); a, _ = clay(v, f, s, nrm); k, _ = clay(v, f, s, nrm, C); ims.append((a.astype(float) / 255 * k * 1.25).clip(0, 255).astype(np.uint8))
    from PIL import Image; Image.fromarray(np.concatenate(ims, 1)).save(D + "lo_seg.png")
