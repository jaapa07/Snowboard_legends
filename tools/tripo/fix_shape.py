"""Repairs of single generated shapes, applied by views.py after the shape is clean and has its size."""
import numpy as np, trimesh
from scipy import ndimage as nd
from trimesh.ray.ray_pyembree import RayMeshIntersector
def visor(v, f, yc, th, z0, z1, corner, notch, rim=0.004):
    """A see-through visor comes out of TripoSG as a stack of ripples. Replace it by one smooth curved sheet with a raised rim.
    Seen from the vertical axis (0, yc): half angle th (degrees), heights z0..z1, corner radius, notch over the nose (height, half width in degrees)."""
    A = np.radians(np.arange(-th - 14, th + 14.01, 1.25)); dz = 0.0045; Z = np.arange(z0 - 0.03, z1 + 0.0301, dz); a, z = np.meshgrid(A, Z); d = np.stack([np.sin(a), -np.cos(a), np.zeros_like(a)], -1)
    ax = np.stack([np.zeros_like(a), np.full_like(a, yc), z], -1); I = RayMeshIntersector(trimesh.Trimesh(v, f, process=False)); loc, ray, _ = I.intersects_location((ax + d * 1.2).reshape(-1, 3), (-d).reshape(-1, 3), multiple_hits=False)
    r = np.full(a.size, np.nan); r[ray] = np.hypot(loc[:, 0], loc[:, 1] - yc); r = r.reshape(a.shape); R0 = np.nanmedian(r); st = 0.0218 * R0 * 1.0
    lo = z0 + notch[0] * np.exp(-(np.degrees(a) / notch[1]) ** 2); c = (lo + z1) / 2; hh = (z1 - lo) / 2; q = lambda x, y, X, Y, k: np.hypot(np.maximum(np.abs(x) - (X - k), 0), np.maximum(np.abs(y) - (Y - k), 0)) + np.minimum(np.maximum(np.abs(x) - (X - k), np.abs(y) - (Y - k)), 0) - k
    sd = q(a * R0, z - c, np.radians(th) * R0, hh, np.minimum(corner, hh * 0.98))   # signed distance to the outline, metres, negative inside
    m = np.isfinite(r) & (sd < 0.004); rm = np.where(m, r, 0); g = lambda x: nd.gaussian_filter(x, (0.020 / dz, np.radians(8) / np.radians(1.25))); mx = nd.maximum_filter(rm, (7, 7)) * m; E = g(mx) / np.maximum(g(m.astype(float)), 1e-3)
    t = np.clip(-sd / 0.012, 0, 1); t = t * t * (3 - 2 * t); bump = np.exp(-((-sd - 0.014) / 0.008) ** 2) * rim; rad = E + 0.002 + bump - 0.030 * (1 - t); P = ax + d * rad[..., None]
    use = sd < 0.006; idx = np.full(a.shape, -1); idx[use] = np.arange(use.sum()); k = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]; ok = np.min(k, 0) >= 0; k = [x[ok] for x in k]
    nf = np.concatenate([np.stack([k[0], k[1], k[2]], 1), np.stack([k[0], k[2], k[3]], 1)]); nv = P[use]; nn = np.cross(nv[nf[:, 1]] - nv[nf[:, 0]], nv[nf[:, 2]] - nv[nf[:, 0]]); out = (nn * (nv[nf[:, 0]] - np.array([0, yc, 0])) * [1, 1, 0]).sum(1) > 0; nf = np.where(out[:, None], nf, nf[:, ::-1])
    # take the ripples away: everything of the old skin close behind or in front of the sheet
    va = np.arctan2(v[:, 0], -(v[:, 1] - yc)); vr = np.hypot(v[:, 0], v[:, 1] - yc); ci = [(v[:, 2] - Z[0]) / dz, (va - A[0]) / np.radians(1.25)]; S = nd.map_coordinates(sd, ci, order=1, cval=9.0); B = nd.map_coordinates(rad, ci, order=1, cval=-9.0)
    C = nd.map_coordinates(E, ci, order=1, cval=9.0); low = v[:, 2] < (z0 + z1) / 2                     # and its jagged leftover along the lower edge
    gone = ((S < -0.007) & (vr > B - 0.07) & (vr < B + 0.03)) | (low & (np.abs(va) < 0.85) & (S < 0.016) & (vr > C - 0.022)); keep = ~gone[f].any(1); f2 = f[keep]; v2 = np.concatenate([v, nv]); f2 = np.concatenate([f2, nf + len(v)]); u = np.unique(f2); mp = np.full(len(v2), -1); mp[u] = np.arange(len(u))
    return v2[u], mp[f2], int(gone.sum()), len(nv)
def pompom(v, f, ring, tip, R, inset):
    """TripoSG read the pompom behind a hat as a ponytail. Cut that off at the ring (two (y, z) points on it, top and bottom) and put a woolly ball there."""
    a, b = np.array(ring[0]), np.array(ring[1]); c = (a + b) / 2; n = np.array([-(b - a)[1], (b - a)[0]]); n /= np.linalg.norm(n); n = n * np.sign(n[0]); d = (v[:, 1:] - c) @ n
    near = np.hypot(np.linalg.norm(v[:, 1:] - c, axis=1), v[:, 0]) < np.linalg.norm(b - a) * 0.95; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); cut = ((d[e[:, 0]] > 0) != (d[e[:, 1]] > 0)) & near[e].any(1); e = e[~cut]
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(v),) * 2), directed=False); gone = lab == lab[int(np.argmin(np.linalg.norm(v - np.array(tip), axis=1)))]; assert gone.mean() < 0.15, "the cut leaks into the head"
    f2 = f[~gone[f].any(1)]; ball = trimesh.creation.icosphere(subdivisions=5, radius=1.0); u = np.asarray(ball.vertices); k = np.arange(90) + 0.5; ph = np.arccos(1 - 2 * k / 90); th = np.pi * (1 + 5 ** 0.5) * k
    q = np.stack([np.cos(th) * np.sin(ph), np.sin(th) * np.sin(ph), np.cos(ph)], 1); tuft = np.sort(u @ q.T, axis=1)[:, -1]; r = R * (0.955 + 0.075 * np.clip((tuft - 0.955) / 0.045, 0, 1) ** 0.8)   # ninety soft tufts
    nv = u * r[:, None] + np.array([0, *(c + n * inset)]); v2 = np.concatenate([v, nv]); f2 = np.concatenate([f2, np.asarray(ball.faces) + len(v)]); w = np.unique(f2); mp = np.full(len(v2), -1); mp[w] = np.arange(len(w)); return v2[w], mp[f2], int(gone.sum()), len(nv)
def iron(v, f, c, r, it=60):
    """Smooths a small bump that does not belong there."""
    v = v.copy(); e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]]); g = np.clip((r - np.linalg.norm(v - np.array(c), axis=1)) / (0.4 * r), 0, 1)[:, None]
    k = (g[a] > 0)[:, 0]; a, b = a[k], b[k]; dg = np.bincount(a, minlength=len(v))[:, None].clip(1)
    for _ in range(it): s = np.zeros_like(v); np.add.at(s, a, v[b]); v = v + (s / dg - v) * g * 0.8
    return v
def mika(v, f): return pompom(iron(v, f, (0.10, 0.145, 1.17), 0.035), f, ((0.1434, 1.402), (0.195, 1.3206)), (0, 0.30, 1.40), 0.084, 0.055)
FIX = {"zed": lambda v, f: visor(v, f, 0.0, 66, 1.254, 1.462, 0.085, (0.036, 13)), "mika": mika}
def fix(rid, v, f):
    if rid not in FIX: return v, f
    v, f, a, b = FIX[rid](v, f); print(rid, "shape repaired: -%d +%d vertices" % (a, b)); return v, f
