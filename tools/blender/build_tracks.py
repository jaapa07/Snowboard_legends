"""Builds every course: visual ribbon + berms, simplified collider, surrounding terrain, backdrop mountains,
ramps, dividers, platforms, rails, tunnels, zone visuals and 3 unique landmarks per course.
Outputs: assets/models/tracks/<id>.glb, assets/data/tracks/<id>.json, source_art/blend/track_<id>.blend
Usage: python build_tracks.py [track_id ...]"""
import sys, os, math, json, random, zlib
HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, ".."))
import bpy
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from lib import *
from track_defs import TRACKS, ORDER
from track_geom import *
from sculpt import bake
from nature import mix
import nature as N
import landmarks as LK

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
P = math.pi


def _h(t):
    """Stable string hash (Python's own is randomised per run, which made the build non-deterministic)."""
    return zlib.crc32(str(t).encode())


def g2b(p):
    return (float(p[0]), float(-p[2]), float(p[1]))


def C(h, r=0.6, m=0.0, e=None, es=1.0):
    return mat("T_" + h.strip("#") + f"_{int(r*10)}{int(m*10)}", hexc(h), r, m, hexc(e) if e else None, es)


def named(name, col, r=0.7, m=0.0, e=None, es=1.0):
    return mat(name, hexc(col), r, m, hexc(e) if e else None, es)


class Course:
    def __init__(self, tid):
        self.tid = tid
        self.tr = TRACKS[tid]
        self.cl = centreline(self.tr)
        self.n = len(self.cl["s"])
        self.objs = []
        self.data = {"id": tid, "features": [], "vegetation": [], "props": []}
        self.rng = random.Random(_h(tid) & 0xffffffff)

    # ---------- helpers
    def idx(self, s):
        return int(max(0, min(self.n - 1, round(s / DS))))

    def sp(self, s, lat, h=0.0):
        return surface_point(self.cl, self.idx(s), lat, h)

    def frame(self, s):
        i = self.idx(s)
        return self.cl["fwd"][i], self.cl["right"][i], surface_normal(self.cl, i)

    def place(self, ob, s, lat, h=0.0, yaw_extra=0.0):
        """Place a Blender object at course coords, rotated to the course heading."""
        p = self.sp(s, lat, h)
        i = self.idx(s)
        ob.location = g2b(p)
        ob.rotation_euler = (0, 0, -math.radians(self.cl["head"][i]) + yaw_extra)
        self.objs.append(ob)
        return ob

    def zone_at(self, s, lat):
        for f in self.tr["features"]:
            if f["type"] == "zone" and f["s0"] <= s <= f["s1"] and f["lat0"] <= lat <= f["lat1"] and f["kind"] in ("ice", "slush", "boost"):
                return f["kind"]
        return None

    # ---------- course surface
    def ribbon(self, step=1, collider=False):
        cl = self.cl
        verts, faces, fmat, uvs = [], [], [], []
        mats = [named("track_groomed", "#f4f8ff", 0.55), named("track_berm", "#e6eefc", 0.7), named("track_ice", "#9ad8f4", 0.1),
                named("track_slush", "#b8c8d8", 0.8), named("track_boost", "#ffd23a", 0.4, 0, "#ffb400", 0.6)]
        rows = []
        idxs = list(range(0, self.n, step))
        if idxs[-1] != self.n - 1:
            idxs.append(self.n - 1)
        for i in idxs:
            hw = cl["width"][i] / 2
            xs, hs = cross_profile(hw)
            if not collider:
                xs = [-hw - BERM_W - 4] + xs + [hw + BERM_W + 4]
                hs = [BERM_H + 0.8] + hs + [BERM_H + 0.8]
            else:
                xs = [xs[0]] + xs + [xs[-1]]
                hs = [BERM_H + WALL_H] + hs + [BERM_H + WALL_H]
            row = []
            for x, h in zip(xs, hs):
                p = surface_point(cl, i, x, h)
                row.append(len(verts)); verts.append(g2b(p)); uvs.append((x / 6.0, cl["s"][i] / 6.0))
            rows.append((i, row, xs))
        for k in range(len(rows) - 1):
            i, a, xs = rows[k]; _, b, _ = rows[k + 1]
            for j in range(len(a) - 1):
                faces.append((a[j], a[j + 1], b[j + 1], b[j]))
                xm = (xs[j] + xs[j + 1]) / 2
                hw = cl["width"][i] / 2
                if abs(xm) > hw:
                    fmat.append(1)
                else:
                    z = self.zone_at(cl["s"][i], xm)
                    fmat.append({"ice": 2, "slush": 3, "boost": 4}.get(z, 0))
        name = "course-colonly" if collider else "course_surface"
        ob = mesh_from(name, verts, faces, mats=mats, face_mats=fmat, uvs=uvs)
        if not collider:
            smooth(ob, 60)
        self.objs.append(ob)
        return ob



def value_noise(nz, nx, cell, seed):
    rs = np.random.default_rng(seed)
    g = rs.random((nz // cell + 3, nx // cell + 3))
    zi = np.arange(nz) / cell; xi = np.arange(nx) / cell
    z0 = zi.astype(int); x0 = xi.astype(int)
    tz = (zi - z0)[:, None]; tx = (xi - x0)[None, :]
    tz = tz * tz * (3 - 2 * tz); tx = tx * tx * (3 - 2 * tx)
    a = g[z0][:, x0]; b = g[z0][:, x0 + 1]; c = g[z0 + 1][:, x0]; d = g[z0 + 1][:, x0 + 1]
    return (a * (1 - tx) + b * tx) * (1 - tz) + (c * (1 - tx) + d * tx) * tz


def build_terrain(co):
    cl = co.cl
    P2 = cl["pos"][:, [0, 2]]
    lo = P2.min(0) - 280; hi = P2.max(0) + 280
    res = 6.0
    nx = int((hi[0] - lo[0]) / res) + 1; nz = int((hi[1] - lo[1]) / res) + 1
    gx = lo[0] + np.arange(nx) * res; gz = lo[1] + np.arange(nz) * res
    X, Z = np.meshgrid(gx, gz)
    pts = np.stack([X.ravel(), Z.ravel()], 1)
    best_d = np.full(len(pts), 1e9); best_i = np.zeros(len(pts), int)
    for c0 in range(0, co.n, 48):
        seg = P2[c0:c0 + 48]
        d = np.linalg.norm(pts[:, None, :] - seg[None, :, :], axis=2)
        j = d.argmin(1); dm = d[np.arange(len(pts)), j]
        upd = dm < best_d
        best_d[upd] = dm[upd]; best_i[upd] = c0 + j[upd]
    cy = cl["pos"][best_i, 1]
    hw = cl["width"][best_i] / 2
    rgt = cl["right"][best_i][:, [0, 2]]
    lat = ((pts - P2[best_i]) * rgt).sum(1)
    bank = np.radians(cl["bank"][best_i])
    edge = hw + BERM_W
    edge_h = cy + BERM_H - np.sign(lat) * edge * np.sin(bank)
    seed = sum(ord(c) for c in co.tid)
    n1 = value_noise(nz, nx, 10, seed).ravel(); n2 = value_noise(nz, nx, 30, seed + 1).ravel()
    out = np.maximum(0.0, best_d - edge - 3.0)
    ramp = np.minimum(1.0, out / 40.0)
    h = edge_h + 0.4 - 0.0 * out + ramp * (n1 * 10 + n2 * 22) + out * 0.10 + np.maximum(0, out - 150) * 0.38
    under = best_d < edge + 3.0
    h = np.where(under, cy - 2.5, h)
    # keep the lift corridor clear (cable from bottom station to top station)
    a = np.array(co.lift_bottom[[0, 2]]); b = np.array(co.lift_top[[0, 2]])
    ab = b - a; t = np.clip(((pts - a) @ ab) / (ab @ ab), 0, 1)
    dl = np.linalg.norm(pts - (a + t[:, None] * ab), axis=1)
    cable_y = co.lift_bottom[1] + (co.lift_top[1] - co.lift_bottom[1]) * t
    clear = cable_y - 14.0
    h = np.where((dl < 40) & (h > clear), clear + (h - clear) * np.clip((dl - 20) / 20, 0, 1), h)
    H = h.reshape(nz, nx)
    co.terrain_grid = dict(lo=lo.tolist(), res=res, nx=nx, nz=nz)
    co.terrain_H = H
    verts = [g2b((X.ravel()[k], H.ravel()[k], Z.ravel()[k])) for k in range(nx * nz)]
    faces = []
    for zi in range(nz - 1):
        for xi in range(nx - 1):
            a0 = zi * nx + xi
            faces.append((a0, a0 + nx, a0 + nx + 1, a0 + 1))
    ob = mesh_from("terrain", verts, faces, material=named("terrain_snow", "#eef4ff", 0.75),
                   uvs=[(X.ravel()[k] / 12.0, Z.ravel()[k] / 12.0) for k in range(nx * nz)])
    # vertex colour: rocks on steep slopes
    gyz, gyx = np.gradient(H, res)
    steep = np.sqrt(gyx ** 2 + gyz ** 2).ravel()
    col = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    rock = hexc(co.tr.get("rock_col", "#7a7f8c"))
    rock = tuple(q ** (1 / 2.2) for q in rock)
    for k in range(nx * nz):   # sRGB rock colour; alpha = snow cover (assets/shaders/snow.gdshader)
        col.data[k].color = (*rock, 1.0 - min(1.0, max(0.0, (steep[k] - 0.74) * 1.9)))
    smooth(ob, 80)
    co.objs += split_terrain(ob)
    ctr = (P2.min(0) + P2.max(0)) / 2
    rad = np.linalg.norm(P2.max(0) - P2.min(0)) / 2 + 330
    co.objs.append(N.mountain_range("mtn_ring", ctr, rad, cl["pos"][:, 1].min() - 30, seed % 97, co.tr["sun"], co.tr["fog"], co.tr["theme"]))


def split_terrain(ob, cells=4, ratio=0.42):
    """Quadric simplification (the smooth hills need far fewer triangles) + tiles so off-screen terrain is culled."""
    m = ob.modifiers.new("D", "DECIMATE"); m.ratio = ratio
    apply_all(ob)
    me = ob.data; col = me.color_attributes["Col"]; uvl = me.uv_layers[0]
    vs = np.array([v.co[:] for v in me.vertices]); lo = vs.min(0); hi = vs.max(0)
    nrm = [v.normal.copy() for v in me.vertices]
    groups = {}
    for p in me.polygons:
        c = p.center; key = tuple(min(cells - 1, int((c[a] - lo[a]) / (hi[a] - lo[a]) * cells)) for a in (0, 1))
        groups.setdefault(key, []).append(p.index)
    out = []
    for key, polys in sorted(groups.items()):
        idx = {}; order = []; faces = []
        uv = {}
        for pi in polys:
            f = []
            for li in me.polygons[pi].loop_indices:
                vi = me.loops[li].vertex_index
                if vi not in idx:
                    idx[vi] = len(order); order.append(vi); uv[vi] = tuple(uvl.data[li].uv)
                f.append(idx[vi])
            faces.append(tuple(f))
        t = mesh_from(f"terrain_{key[0]}{key[1]}", [vs[v] for v in order], faces, material=me.materials[0], uvs=[uv[v] for v in order])
        c2 = t.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        for k, v in enumerate(order):
            c2.data[k].color = col.data[v].color
        smooth(t, 180)
        t.data.normals_split_custom_set_from_vertices([nrm[v] for v in order])   # seamless shading across tiles
        out.append(t)
    bpy.data.objects.remove(ob)
    return out


def terrain_h(co, x, z):
    g = co.terrain_grid
    xi = (x - g["lo"][0]) / g["res"]; zi = (z - g["lo"][1]) / g["res"]
    xi = min(max(xi, 0), g["nx"] - 2); zi = min(max(zi, 0), g["nz"] - 2)
    x0, z0 = int(xi), int(zi); tx, tz = xi - x0, zi - z0
    H = co.terrain_H
    return float((H[z0, x0] * (1 - tx) + H[z0, x0 + 1] * tx) * (1 - tz) + (H[z0 + 1, x0] * (1 - tx) + H[z0 + 1, x0 + 1] * tx) * tz)


# ---------------- features
def wedge(co, name, s, lat, w, l, h, material, lip=None):
    """Kicker ramp following the banked surface: rises from s-l/2 to s+l/2."""
    v = []
    for (ds, dl, dh) in [(-l / 2, -w / 2, 0), (-l / 2, w / 2, 0), (l / 2, w / 2, 0), (l / 2, -w / 2, 0), (l / 2, w / 2, h), (l / 2, -w / 2, h)]:
        v.append(g2b(co.sp(s + ds, lat + dl, dh - (0.05 if dh == 0 else 0))))
    f = [(0, 3, 2, 1), (0, 1, 4, 5), (1, 2, 4), (0, 5, 3), (3, 5, 4, 2)]
    ob = mesh_from(name, v, f, material=material)
    co.objs.append(ob)
    if lip:
        a = co.sp(s + l / 2 - 0.05, lat - w / 2, h + 0.02); b = co.sp(s + l / 2 - 0.05, lat + w / 2, h + 0.02)
        a2 = co.sp(s + l / 2 - 0.6, lat - w / 2, h * (1 - 0.6 / l) + 0.02); b2 = co.sp(s + l / 2 - 0.6, lat + w / 2, h * (1 - 0.6 / l) + 0.02)
        co.objs.append(mesh_from(name + "_lip", [g2b(a), g2b(b), g2b(b2), g2b(a2)], [(0, 1, 2, 3), (3, 2, 1, 0)], material=lip))
    return ob


def strip_mesh(co, name, s0, s1, lat, w, h, material, top=True, step=2.0, taper=4.0):
    """A raised strip (divider mound / platform deck) following the course."""
    verts, faces = [], []
    s_vals = list(np.arange(s0, s1 + 0.01, step))
    for s in s_vals:
        t = min(1.0, (s - s0) / taper, (s1 - s) / taper) if taper > 0 else 1.0
        hh = h * max(0.0, t)
        for dl, dh in [(-w / 2, 0), (-w / 2 * 0.8, hh), (w / 2 * 0.8, hh), (w / 2, 0)]:
            verts.append(g2b(co.sp(s, lat + dl, dh - 0.05)))
    for k in range(len(s_vals) - 1):
        a = k * 4; b = a + 4
        for j in range(3):
            faces.append((a + j, b + j, b + j + 1, a + j + 1))
    ob = mesh_from(name, verts, faces, material=material)
    smooth(ob, 50)
    co.objs.append(ob)
    return ob


RIDGE = {"rocks": ("#6f7686", 0.62), "trees": ("#c3d3ea", 0.25), "ice_pillars": ("#6fbdf0", 0.60), "lava_rocks": ("#4a3436", 0.80), "houses": ("#c3d3ea", 0.25),
         "giant_roots": ("#6a4a30", 0.70), "train": ("#7a7f8a", 0.80), "ice_wall": ("#7cc6f4", 0.72), "crystals": ("#a98fe6", 0.62)}   # side colour, height where the snow starts


def ridge_mesh(co, name, s0, s1, w, h, kind, step=2.0, taper=4.0):
    """Divider between two routes: rounded bank with relief, bare rock/ice/roots on the flanks and snow on top.
    Same footprint and height as its collider; shares the terrain material."""
    prof = [(-1.0, -0.06), (-0.93, 0.34), (-0.80, 0.74), (-0.48, 0.98), (0.0, 1.05), (0.48, 0.98), (0.80, 0.74), (0.93, 0.34), (1.0, -0.06)]
    side, line = RIDGE[kind]; side = hexc(side); V, F, Cc = [], [], []
    vals = list(np.arange(s0, s1 + 0.01, step))
    for j, s in enumerate(vals):
        t = max(0.0, min(1.0, (s - s0) / taper, (s1 - s) / taper)); t = math.sqrt(t)
        for x, y in prof:
            q = Vector((x * w * 0.35, s * 0.30, y * 2.0)); n1 = noise.noise(q); n2 = noise.noise(q * 2.7 + Vector((5, 0, 0)))
            V.append(g2b(co.sp(s, x * w / 2 * (1.0 + 0.07 * n1 * min(1.0, y * 2 + 0.2)) * (0.35 + 0.65 * t), h * max(0.0, t) * y * (1.0 + 0.10 * n1 + 0.05 * n2) - 0.05)))
            snow = max(0.0, min(1.0, (y - line + 0.34 * n2 + 0.2 * n1) * 5.0)); d = 0.78 + 0.4 * (0.5 + n2)
            drift = max(0.0, min(1.0, (0.26 - y + 0.2 * n1) * 5.0))      # snow blown against the foot
            Cc.append((*(min(1.0, c * d) for c in side), 1.0 if kind in ("trees", "houses") else max(snow, drift)))
        if j:
            a = (j - 1) * 9; b = a + 9
            F += [(a + k, a + k + 1, b + k + 1, b + k) for k in range(8)]
    ob = mesh_from(name, V, F, material=named("terrain_snow", "#f2f8ff", 0.8)); smooth(ob, 62 if kind in ("trees", "houses") else 38)
    ca = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(Cc):
        ca.data[i].color = (*(max(0.0, q) ** (1 / 2.2) for q in c[:3]), c[3])
    co.objs.append(ob)
    return ob


def tunnel(co, name, s0, s1, lat, radius, kind):
    """Tunnel with walls that have relief, thickness at the mouths and its own light painted in the vertex colours
    (daylight at both ends, lamps or glowing ice inside); snow lies over the outside."""
    ice = kind != "rail_tunnel"; n = 16; L = s1 - s0; thick = 1.5 if radius > 6 else 0.8
    s_vals = [s0 + L * j / max(2, round(L / 2.0)) for j in range(max(2, round(L / 2.0)) + 1)]
    lamps = [s0 + 8 + 14 * j for j in range(int((L - 10) / 14) + 1)]
    deep, mid, pale = (hexc(c) for c in (("#1d5a9c", "#4fa6de", "#d8f6ff") if ice else ("#33363f", "#666b76", "#aeb4bf")))
    warm = hexc("#ffcf7a"); V, F, Cc = [], [], []

    def ring(s, r, inner, dim=1.0):
        i = co.idx(s); c = co.sp(s, lat, 0.0); rt = co.cl["right"][i]; base = len(V)
        day = math.exp(-min(s - s0, s1 - s) / 7.0)
        for k in range(n + 1):
            a = P * k / n; rr = r; q = Vector((math.cos(a) * r, math.sin(a) * r, s))
            if inner and ice:
                rr = r * (1.0 - 0.11 * abs(noise.noise(q * 0.32)) - 0.05 * noise.noise(q * 0.9)) if 0 < k < n else r
            V.append(g2b(c + rt * (-math.cos(a) * rr) + np.array([0, 1.0, 0]) * (math.sin(a) * rr * 0.75 - (0.3 if k in (0, n) else 0.0))))
            h = math.sin(a)
            if ice:
                vein = max(0.0, 1.0 - abs(noise.noise(q * 0.55)) * 6.0)
                col = mix(mix(deep, mid, 0.15 + 0.75 * h), pale, 0.45 * vein + 0.75 * day + 0.16 * max(0.0, noise.noise(q * 0.25)))
            else:
                lamp = max([math.exp(-((s - l) / 3.4) ** 2) for l in lamps] + [0.0]) * (0.25 + 0.75 * h)
                col = mix(mix(deep, mid, 0.25 + 0.45 * h + 0.25 * noise.noise(q * 0.8)), pale, 0.7 * day)
                col = mix(col, warm, 0.62 * lamp)
                if k in (3, n - 3):
                    col = mix(col, hexc("#c9a13a"), 0.45)      # painted safety line
            Cc.append(tuple(min(1.0, x * dim) for x in col))
        return base

    def skin(a, b):
        for k in range(n):
            F.append((a + k, a + k + 1, b + k + 1, b + k))
    prev = None
    for j, s in enumerate(s_vals):
        cur = ring(s, radius, True)
        if prev is not None:
            skin(prev, cur)
        prev = cur
        if not ice and j % 4 == 2:                             # ribs
            r0, r1, r2, r3 = ring(s - 0.35, radius, True), ring(s - 0.35, radius - 0.4, True, 1.18), ring(s + 0.35, radius - 0.4, True, 1.18), ring(s + 0.35, radius, True)
            skin(r0, r1); skin(r1, r2); skin(r2, r3)
    snow, shadow = hexc("#f4f9ff"), hexc("#b9d2f2")
    for s, out in ((s0, -1), (s1, 1)):                          # mouths: a thick lip, snow on top, icicles or stone blocks
        a = ring(s, radius, True, 1.05); b0 = len(V)
        i = co.idx(s); c = co.sp(s, lat, 0.0); rt = co.cl["right"][i]; fw = co.cl["fwd"][i]
        for rr, push in ((radius * 1.02, 0.9), (radius + thick, 0.7), (radius + thick + 0.5, -0.4)):
            for k in range(n + 1):
                t = P * k / n; wob = 1.0 + 0.05 * noise.noise(Vector((k * 0.9, rr, s)))
                V.append(g2b(c + fw * (out * push) + rt * (-math.cos(t) * rr * wob) + np.array([0, 1.0, 0]) * (math.sin(t) * rr * 0.75 * wob - (0.4 if k in (0, n) else 0.0))))
                stone = mix(hexc("#7d828e"), hexc("#a9aeb8"), (k % 2) * 0.8) if not ice else mix(mid, pale, 0.55 + 0.3 * (k % 2))
                Cc.append(mix(stone, mix(shadow, snow, math.sin(t)), 1.0 if rr > radius + thick else min(1.0, max(0.0, (math.sin(t) - 0.45) * 2.2)) if rr > radius * 1.1 else 0.0))
        skin(a, b0); skin(b0, b0 + n + 1); skin(b0 + n + 1, b0 + 2 * (n + 1))
        if ice:
            for k in range(3, n - 2):
                for m_ in range(2):
                    t = P * (k + 0.5 * m_) / n; ln = 0.35 + 0.95 * abs(noise.noise(Vector((k * 1.7 + m_, s, 3)))) * (radius / 6)
                    p = c + fw * (out * 0.8) + rt * (-math.cos(t) * radius) + np.array([0, 1.0, 0]) * (math.sin(t) * radius * 0.75 + 0.1); w = 0.13 * max(0.7, radius / 8)
                    b = len(V); V.extend([g2b(p - rt * w), g2b(p + rt * w), g2b(p - np.array([0, ln, 0]))]); Cc.extend([pale, mix(mid, pale, 0.5), snow]); F.append((b, b + 1, b + 2))
    if not ice:                                                  # lamps along the crown
        for l in lamps:
            c = co.sp(l, lat, 0.0); i = co.idx(l); rt = co.cl["right"][i]; fw = co.cl["fwd"][i]; up = np.array([0, 1.0, 0]) * (radius * 0.75 - 0.5); b = len(V)
            for x, z in ((-0.7, -0.22), (0.7, -0.22), (0.7, 0.22), (-0.7, 0.22)):
                V.append(g2b(c + up + rt * x + fw * z)); Cc.append(hexc("#fff2c8"))
            F.append((b, b + 1, b + 2, b + 3))
    inner = mesh_from(name, V, F, material=named("painted", "#ffffff", 1.0)); smooth(inner, 40)
    ca = inner.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, col in enumerate(Cc):
        ca.data[i].color = (*(max(0.0, q) ** (1 / 2.2) for q in col[:3]), 1.0)
    co.objs.append(inner)
    # snow lying over it
    V2, F2 = [], []
    for j, s in enumerate(s_vals):
        i = co.idx(s); c = co.sp(s, lat, 0.0); rt = co.cl["right"][i]
        for k in range(n + 1):
            t = P * k / n; rr = (radius + thick + 0.5) * (1.0 + 0.10 * noise.noise(Vector((k * 0.5, s * 0.12, 7))) * (0 if j in (0, len(s_vals) - 1) else 1))
            V2.append(g2b(c + rt * (-math.cos(t) * rr) + np.array([0, 1.0, 0]) * (math.sin(t) * rr * 0.75 - (0.6 if k in (0, n) else 0.0))))
        if j:
            a = (j - 1) * (n + 1); b = a + n + 1
            F2 += [(a + k + 1, a + k, b + k, b + k + 1) for k in range(n)]
    cover = mesh_from(name + "_snow", V2, F2, material=named("ramp_snow", "#f2f8ff", 0.8)); smooth(cover, 60)
    co.objs.append(cover)


def rail_mesh(co, name, s, lat, L, material):
    verts, faces = [], []
    pts = []
    s_vals = list(np.arange(s - L / 2, s + L / 2 + 0.01, 1.0))
    n = 8
    for sv in s_vals:
        c = co.sp(sv, lat, 0.9)
        pts.append(c)
        i = co.idx(sv); r = co.cl["right"][i]
        for k in range(n):
            a = 2 * P * k / n
            verts.append(g2b(c + r * math.cos(a) * 0.09 + np.array([0, 1.0, 0]) * math.sin(a) * 0.09))
    for j in range(len(s_vals) - 1):
        for k in range(n):
            a = j * n + k; b = a + n; a1 = j * n + (k + 1) % n; b1 = a1 + n
            faces.append((a, a1, b1, b))
    ob = mesh_from(name, verts, faces, material=material)
    smooth(ob, 60)
    co.objs.append(ob)
    for k in range(0, len(s_vals), 4):
        sv = s_vals[k]
        leg = cyl(f"{name}_leg{k}", 0.06, 0.9, material=named("metal_dark", "#555a66", 0.5, 0.8), verts=6)
        co.place(leg, sv, lat, 0.45)
    return [p.tolist() for p in pts]


def add_prop(co, kind, s, lat, yaw=0.0, scale=1.0, h=0.0):
    i = co.idx(s)
    p = co.sp(s, lat, h)
    co.data["props"].append(dict(kind=kind, pos=p.tolist(), yaw=-math.radians(co.cl["head"][i]) + yaw, scale=scale))


# ---------------- landmarks (3 unique per course)
def _visible_spot(co, s, lat, away):
    """Nearest place to (s, lat) whose ground is level with the course or a little above it."""
    best = (1e9, s, lat); XZ = co.cl["pos"][:, [0, 2]]; a = co.lift_bottom[[0, 2]]; ab = co.lift_top[[0, 2]] - a
    for ds in (0, -15, 15, -30, 30, -45, 45):
        for sl in (lat, -lat):
            p = co.sp(s + ds, sl, 0); q = np.array([p[0], p[2]]); dh = terrain_h(co, p[0], p[2]) - co.cl["pos"][co.idx(s + ds)][1]; t = np.clip((q - a) @ ab / (ab @ ab), 0, 1)
            cost = abs(ds) * 0.08 + (3.0 if sl != lat else 0.0) + max(0.0, 1.5 - dh) * 2.0 + max(0.0, dh - 9.0) * 1.0
            if np.linalg.norm(q - a - ab * t) < 15 or np.min(np.linalg.norm(XZ - q, axis=1)) < abs(lat) * 0.85 or any(np.linalg.norm(q - o) < 45 for o in away):
                cost += 100
            best = min(best, (cost, s + ds, sl))
    return best[1], best[2]


def LM(co, f):
    kind = f["kind"]; s = f["s"]; lat = 0.0 if f["kind"] in LK.SPAN else f["lat"]
    if lat and kind not in ("covered_bridge", "frozen_lake", "volcano"):
        s, lat = _visible_spot(co, s, lat, [np.array(g["pos"])[[0, 2]] for g in co.data["features"] if g["type"] == "landmark"])
    i = co.idx(s)
    base = co.sp(s, lat, 0)
    gy = terrain_h(co, base[0], base[2]) if abs(lat) > co.cl["width"][i] / 2 + BERM_W + 2 else base[1]
    origin = np.array([base[0], gy, base[2]])
    yaw = -math.radians(co.cl["head"][i])
    if not hasattr(co, "ground"):
        ground_probe(co)
    if kind in ("volcano", "lava_falls"):     # painted: light and glow live in the vertex colours
        o = Vector(g2b(origin)); feat = dict(type="landmark", kind=kind, s=s, lat=lat, pos=origin.tolist())
        gr = lambda x, y: co.ground(x, -y)
        if kind == "volcano":
            far = math.copysign(108, lat); c = o + Vector((far * math.cos(yaw), far * math.sin(yaw), 0)); q = Vector(g2b(co.sp(max(0, s - 70), 0, 0))); z = gr(c.x, c.y) - 26.0
            ob = N.volcano("landmark_volcano", (c.x, c.y), z, co.tr["sun"], gr, face=math.atan2(q.y - c.y, q.x - c.x)); feat["top"] = [c.x, z + 108.0, -c.y]
        else:
            ob = N.lava_cliff("landmark_lava_falls", o, yaw + (P / 2 if lat < 0 else -P / 2), co.tr["sun"], gr)
        co.objs.append(ob); co.data["features"].append(feat)
        return
    parts = []
    W = lambda col, r=0.7, m=0.0, e=None, es=1.0: N.C(col, r, m, e, es)

    def at(o, x, y, z):
        o.location = (x, y, z); parts.append(o); return o
    rng = random.Random(kind); c = None
    if kind == "village":
        for k, (x, y, w, d, hgt, wall, roof) in enumerate([(0, 0, 7, 6, 4, "#b87a45", "#a83a30"), (11, 3, 5, 5, 3.5, "#d9b98a", "#2f7a98"), (-10, 4, 6, 5, 3.8, "#8f5f38", "#2f8a60"), (4, 13, 5, 4, 3.2, "#c79a66", "#8a3a62")]):
            at(N.house(f"vh{k}", w, d, hgt, wall, roof, balcony=k % 2 == 0, do_bake=False), x, y, 0)
        at(cyl("well", 1.2, 1.0, material=W("#8a8f99"), verts=12), 2, -8, 0.5)
        at(cyl("well_roof", 2.0, 1.2, material=W("#a0302a"), verts=4, r2=0.1), 2, -8, 3.0)
    elif kind == "frozen_lake":
        at(cyl("fl_ice", 40, 0.3, material=W("#9ad8f4", 0.05, 0.1), verts=32), 0, 0, -0.5)
        for k in range(7):
            a = k * 2 * P / 7
            at(cyl(f"fl_rock{k}", 2 + rng.random() * 2, 2 + rng.random() * 3, material=W("#6a7a9a", 0.9), verts=6, r2=1), math.cos(a) * 38, math.sin(a) * 38, 1)
        at(box("fl_dock", (3, 12, 0.4), material=W("#8a5a32")), 0, 30, 0.2)
        at(cyl("fl_hut", 2.5, 3, material=W("#c03a3a"), verts=8), 6, 20, 1.5)
    elif kind == "plaza_tree":
        at(cyl("pt_base", 6, 0.8, material=W("#8a8f99"), verts=16), 0, 0, 0.4)
        for k in range(5):
            at(cyl(f"pt_c{k}", 5 - k * 0.9, 4, material=W("#1f5a3a", 0.85), verts=10, r2=0.4), 0, 0, 3 + k * 2.5)
        at(cyl("pt_star", 1.0, 0.4, material=W("#ffd23a", 0.3, 0.5, "#ffd23a", 5), verts=5), 0, 0, 15.5).rotation_euler = (P / 2, 0, 0)
        for k in range(16):
            a = k * 1.7; hh = 2.5 + k * 0.75; r = 4.6 - k * 0.25
            at(sphere(f"pt_light{k}", 0.25, material=W(["#ff3a3a", "#ffd23a", "#3ad2ff"][k % 3], 0.4, 0, ["#ff3a3a", "#ffd23a", "#3ad2ff"][k % 3], 5), seg=6, rings=4), math.cos(a) * r, math.sin(a) * r, hh)
    else:
        c = LK.Ctx(co, kind, g2b(origin), yaw, float(co.cl["width"][i] / 2 + BERM_W), 1.0 if lat >= 0 else -1.0)
        LK.BUILD[kind](c); parts = c.parts
    feat = dict(type="landmark", kind=kind, s=s, lat=lat, pos=origin.tolist())
    if c is not None and c.moves:
        co.objs += c.nodes; feat["moves"] = c.moves
    for o in parts:      # without this the joined mesh inherits the transform of its first part
        if o.modifiers:
            apply_all(o)
        apply_transform(o)
    if parts:
        grp = join(parts, f"landmark_{kind}"); smooth(grp, 38)
        grp.location = g2b(origin)
        grp.rotation_euler = (0, 0, yaw)
        co.objs.append(grp)
    co.data["features"].append(feat)


DIVIDER_PROPS = {"rocks": ["rock_grey"], "trees": ["tree_pine_a", "tree_pine_b"], "ice_pillars": ["rock_ice"], "lava_rocks": ["rock_dark"],
                 "houses": ["building_chalet", "building_shop"], "giant_roots": ["tree_giant"], "train": ["wagon"], "ice_wall": ["rock_ice"], "crystals": ["rock_ice"]}


def build_features(co):
    ramp_mat = named("ramp_snow", "#f8fbff", 0.5); lip = named("ramp_lip", "#ff3a6e", 0.5)
    metal = named("ramp_metal", "#8a8f99", 0.4, 0.7)
    for f in co.tr["features"]:
        t = f["type"]
        if t == "ramp":
            wedge(co, f"ramp_{int(f['s'])}_{f['lat']}", f["s"], f["lat"], f["w"], f["l"], f["h"], metal if f.get("kind") == "metal" else ramp_mat, lip)
            co.data["features"].append(dict(f, corners=[co.sp(f["s"] + ds, f["lat"] + dl, dh).tolist() for ds, dl, dh in
                                                     [(-f["l"] / 2, -f["w"] / 2, 0), (-f["l"] / 2, f["w"] / 2, 0), (f["l"] / 2, f["w"] / 2, 0), (f["l"] / 2, -f["w"] / 2, 0), (f["l"] / 2, f["w"] / 2, f["h"]), (f["l"] / 2, -f["w"] / 2, f["h"])]]))
        elif t == "split":
            kind = f["kind"]
            col = {"rocks": "#8a8f99", "trees": "#eef4ff", "ice_pillars": "#a8e4ff", "lava_rocks": "#3a2a28", "houses": "#eef4ff", "giant_roots": "#5a3a24",
                   "train": "#6a6f7a", "ice_wall": "#bfeaff", "crystals": "#d8c8ff"}[kind]
            hh = {"ice_wall": 4.0, "train": 1.2, "houses": 1.0}.get(kind, 1.6)
            ridge_mesh(co, f"divider_{int(f['s0'])}", f["s0"], f["s1"], f["div"], hh, kind)
            props = DIVIDER_PROPS[kind]
            step = {"houses": 16, "giant_roots": 40, "train": 9, "trees": 7}.get(kind, 6)
            s = f["s0"] + 6
            k = 0
            while s < f["s1"] - 5:
                if kind in ("ice_wall",):
                    pass
                else:
                    add_prop(co, props[k % len(props)], s, 0.0, yaw=(P / 2 if kind == "train" else co.rng.random() * 6.28) if kind not in ("houses", "train") else (P / 2 if kind == "train" else 0.0),
                             scale=(0.6 if kind == "giant_roots" else 0.8 + 0.35 * co.rng.random() if props[k % len(props)].startswith("rock") else 1.0), h=hh * (0.42 if props[k % len(props)].startswith("rock") else 0.8))
                if kind == "crystals":
                    i = co.idx(s)
                    cr = cyl(f"crystal_{int(s)}", 0.9, 4 + (k % 3) * 1.5, material=named("crystal", "#e8c8ff", 0.05, 0.1, "#c08aff", 1.5), verts=6, r2=0.05)
                    co.place(cr, s, (k % 2 - 0.5) * 1.2, 2.5 + (k % 3) * 0.7)
                s += step; k += 1
            co.data["features"].append(dict(f, height=hh))
        elif t == "platform":
            deck = {"roof": "#a0302a", "walkway": "#8a5a32", "metal": "#8a8f99", "cloud": "#ffffff"}[f["kind"]]
            m = named("platform_" + f["kind"], deck, 0.6, 0.6 if f["kind"] == "metal" else 0, "#ffe8ff" if f["kind"] == "cloud" else None, 0.3)
            L = 7.0
            wedge(co, f"plat_in_{int(f['s0'])}", f["s0"] + L / 2, f["lat"], f["w"], L, f["h"], m, lip)
            strip_mesh(co, f"plat_{int(f['s0'])}", f["s0"] + L - 0.3, f["s1"] - L + 0.3, f["lat"], f["w"], f["h"], m, taper=0)
            # exit ramp going down
            a, b = f["s1"] - L, f["s1"]
            v = [g2b(co.sp(a, f["lat"] - f["w"] / 2, f["h"])), g2b(co.sp(a, f["lat"] + f["w"] / 2, f["h"])), g2b(co.sp(b, f["lat"] + f["w"] / 2, -0.05)), g2b(co.sp(b, f["lat"] - f["w"] / 2, -0.05)),
                 g2b(co.sp(a, f["lat"] - f["w"] / 2, -0.05)), g2b(co.sp(a, f["lat"] + f["w"] / 2, -0.05))]
            co.objs.append(mesh_from(f"plat_out_{int(f['s0'])}", v, [(0, 1, 2, 3), (4, 0, 3), (5, 2, 1), (4, 5, 1, 0)], material=m))
            ss = f["s0"] + L
            while ss < f["s1"] - L:
                for dl in (-f["w"] / 2 + 0.4, f["w"] / 2 - 0.4):
                    co.place(cyl(f"pl_leg{int(ss)}{dl}", 0.18, f["h"], material=named("metal_dark", "#555a66", 0.5, 0.8), verts=6), ss, f["lat"] + dl, f["h"] / 2)
                ss += 8
            co.data["features"].append(f)
        elif t == "rail":
            pts = rail_mesh(co, f"rail_{int(f['s'])}_{f['lat']}", f["s"], f["lat"], f["len"], named("rail_metal", "#ff7a3a", 0.35, 0.1))
            co.data["features"].append(dict(f, points=pts))
        elif t == "tunnel":
            i = co.idx((f["s0"] + f["s1"]) / 2)
            if "lat" in f:
                r = 4.0; lat = f["lat"]
            else:
                r = co.cl["width"][i] / 2 + BERM_W; lat = 0.0
            tunnel(co, f"tunnel_{int(f['s0'])}", f["s0"], f["s1"], lat, r, f["kind"])
            co.data["features"].append(f)
        elif t == "zone":
            k = f["kind"]
            if k == "pit":
                s0, s1 = f["s0"], f["s1"]
                v = [g2b(co.sp(s0, f["lat0"], 0.03)), g2b(co.sp(s0, f["lat1"], 0.03)), g2b(co.sp(s1, f["lat1"], 0.03)), g2b(co.sp(s1, f["lat0"], 0.03))]
                co.objs.append(mesh_from(f"pit_{int(s0)}", v, [(0, 1, 2, 3)], material=named("pit_dark", "#0a0608", 0.9, 0, "#ff3a0a", 0.4)))
                for s in (s0 - 3, s1 + 3):
                    for lat in (f["lat0"], f["lat1"]):
                        add_prop(co, "flag_0", s, lat)
                add_prop(co, "sign_caution", s0 - 24, (f["lat0"] + f["lat1"]) / 2 + (6 if f["lat0"] < 0 else -6))
            co.data["features"].append(f)
        elif t == "sign":
            add_prop(co, f["kind"], f["s"], f["lat"])
            co.data["features"].append(f)
        elif t == "hazard":
            p = co.sp(f["s"], f["lat"]).tolist()
            co.data["features"].append(dict(f, pos=p, yaw=-math.radians(co.cl["head"][co.idx(f["s"])]) + (P / 2 if f["kind"] in ("log",) else 0.0)))
        elif t == "landmark":
            LM(co, f)
        else:
            co.data["features"].append(f)


def vegetation(co):
    tr = co.tr
    rng = random.Random(sum(ord(c) for c in co.tid) * 7)
    out = []
    cl = co.cl
    dens = tr["tree_density"]
    s = 10.0
    # stay clear of landmarks and the lift corridor
    lms = [np.array(f["pos"]) for f in co.data["features"] if f["type"] == "landmark"]
    a = co.lift_bottom; b = co.lift_top
    while s < cl["total"] - 10:
        for side in (-1, 1):
            if rng.random() < 0.85 * min(1.0, dens):
                i = co.idx(s)
                d = cl["width"][i] / 2 + BERM_W + 3 + rng.random() * (30 + 50 * dens)
                p = surface_point(cl, i, side * d, 0)
                x, z = p[0], p[2]
                ok = all(np.linalg.norm(np.array([x, z]) - l[[0, 2]]) > 22 for l in lms)
                ab = (b - a)[[0, 2]]; t = np.clip(((np.array([x, z]) - a[[0, 2]]) @ ab) / (ab @ ab), 0, 1)
                if np.linalg.norm(np.array([x, z]) - (a[[0, 2]] + t * ab)) < 18:
                    ok = False
                # also away from any other part of the course
                dmin = np.min(np.linalg.norm(cl["pos"][:, [0, 2]] - np.array([x, z]), axis=1) - cl["width"] / 2)
                if dmin < BERM_W + 2.5 or any((x - u) ** 2 + (z - v) ** 2 < R * R for u, v, R in co.reserved):
                    ok = False
                if ok:
                    kind = tr["trees"][rng.randrange(len(tr["trees"]))]
                    if kind == "tree_giant" and rng.random() < 0.6:
                        kind = tr["trees"][1]
                    out.append(dict(kind=kind, pos=[float(x), co.ground(x, z) - 0.2, float(z)], yaw=rng.random() * 6.283, scale=0.8 + rng.random() * 0.5))
        s += 9.0 / max(0.3, dens)
    # groves right by the course: they frame it, give the sense of speed and throw their shadows across the snow
    pool = [k for k in tr["trees"] if k != "tree_giant"] or tr["trees"]
    pts = [(o["pos"][0], o["pos"][2]) for o in out]
    s = 46.0 + rng.random() * 10
    while s < cl["total"] - 60:
        for side in (-1, 1):
            if rng.random() > 0.82 * min(1.0, dens + 0.25):
                continue
            species = pool[rng.randrange(len(pool))]; d0 = BERM_W + 4.5 + rng.random() * 5
            for k in range(rng.randrange(3, 7)):
                i = co.idx(s + rng.uniform(-9, 9)); d = cl["width"][i] / 2 + d0 + rng.random() * 11
                p = surface_point(cl, i, side * d, 0); x, z = float(p[0]), float(p[2]); q = np.array([x, z])
                if any(np.linalg.norm(q - l[[0, 2]]) < 24 for l in lms) or any((x - u) ** 2 + (z - v) ** 2 < 9.5 for u, v in pts) or any((x - u) ** 2 + (z - v) ** 2 < (R + 1.2) ** 2 for u, v, R in co.reserved):
                    continue
                ab = (b - a)[[0, 2]]; t = np.clip(((q - a[[0, 2]]) @ ab) / (ab @ ab), 0, 1)
                if np.linalg.norm(q - (a[[0, 2]] + t * ab)) < 15 or np.min(np.linalg.norm(cl["pos"][:, [0, 2]] - q, axis=1) - cl["width"] / 2) < BERM_W + 3.5:
                    continue
                kind = species if rng.random() < 0.75 else pool[rng.randrange(len(pool))]
                out.append(dict(kind=kind, pos=[x, co.ground(x, z) - 0.2, z], yaw=rng.random() * 6.283, scale=0.75 + rng.random() * 0.55)); pts.append((x, z))
        s += 24.0 + rng.random() * 14.0
    # bushes/rocks sprinkled near berms
    s = 20.0
    while s < cl["total"]:
        i = co.idx(s); side = rng.choice((-1, 1))
        d = cl["width"][i] / 2 + BERM_W + 1.5 + rng.random() * 6
        p = surface_point(cl, i, side * d, 0)
        dmin = np.min(np.linalg.norm(cl["pos"][:, [0, 2]] - p[[0, 2]], axis=1) - cl["width"] / 2)
        if dmin > BERM_W + 1.0:
            out.append(dict(kind=rng.choice(["bush_0", "bush_1", "bush_2", "rock_grey", "snowbank_0", "snowbank_2"]), pos=[float(p[0]), terrain_h(co, p[0], p[2]) - 0.1, float(p[2])], yaw=rng.random() * 6.283, scale=0.7 + rng.random() * 0.6))
        s += 23.0
    # nearest first: phones draw only the first part of the list (track_runtime.gd), and it is the part that counts
    edge = lambda o: float(np.min(np.linalg.norm(cl["pos"][:, [0, 2]] - np.array([o["pos"][0], o["pos"][2]]), axis=1) - cl["width"] / 2))
    out.sort(key=lambda o: (o["kind"] != "tree_giant", edge(o)))
    for o in out:   # slope under each plant: contact shadows lie on the snow
        x, _y, z = o["pos"]; e = 2.5
        nx = terrain_h(co, x - e, z) - terrain_h(co, x + e, z); nz = terrain_h(co, x, z - e) - terrain_h(co, x, z + e)
        ln = math.sqrt(nx * nx + 4 * e * e + nz * nz); o["n"] = [round(nx / ln, 3), round(2 * e / ln, 3), round(nz / ln, 3)]
    co.data["vegetation"] = out


def course_dressing(co):
    """Signs on corners, fences along the start/finish, flags, lanterns (festival), arches."""
    cl = co.cl
    # arrow signs before strong turns
    last = -100
    for i in range(0, co.n, 5):
        if abs(cl["curv"][i]) > 0.45 and cl["s"][i] - last > 70 and cl["s"][i] > 60:
            s = max(10, cl["s"][i] - 25)
            side = 1 if cl["curv"][i] < 0 else -1  # put sign on the outside
            add_prop(co, "sign_right" if cl["curv"][i] > 0 else "sign_left", s, side * (cl["width"][co.idx(s)] / 2 + BERM_W + 1.5), yaw=0)
            last = cl["s"][i]
    # flags every 50 m alternating sides (visual guidance)
    for k, s in enumerate(np.arange(30, cl["total"] - 40, 50)):
        i = co.idx(s); side = -1 if k % 2 else 1
        add_prop(co, f"flag_{k % 3}", s, side * (cl["width"][i] / 2 + 0.6))
    # fences at start and runout
    for s in np.arange(4, 40, 4.2):
        for side in (-1, 1):
            add_prop(co, "fence_1", s, side * (cl["width"][co.idx(s)] / 2 + BERM_W + 0.5))
    for s in np.arange(cl["total"] - 78, cl["total"] - 2, 4.2):
        for side in (-1, 1):
            add_prop(co, "fence_2", s, side * (cl["width"][co.idx(s)] / 2 + BERM_W + 0.5))
    if co.tr["theme"] in ("night",):
        for k, s in enumerate(np.arange(20, cl["total"], 24)):
            for side in (-1, 1):
                add_prop(co, f"lantern_{(k + (side > 0)) % 4}", s, side * (cl["width"][co.idx(s)] / 2 + BERM_W + 1.0), yaw=(0 if side > 0 else math.pi))
    elif co.tr["theme"] in ("station",):
        for k, s in enumerate(np.arange(40, cl["total"], 60)):
            add_prop(co, "lantern_1", s, (cl["width"][co.idx(s)] / 2 + BERM_W + 1.0))


def ground_probe(co):
    """Height of the snow that is really drawn (course ribbon + simplified terrain): things placed by the height grid
    ended up buried in the banks."""
    V, T = [], []
    for o in co.objs:
        if o.name.startswith(("terrain", "course_surface")) and "colonly" not in o.name:
            me = o.data; me.calc_loop_triangles(); n = len(V); m = o.matrix_world
            V += [tuple(m @ v.co) for v in me.vertices]; T += [tuple(n + i for i in t.vertices) for t in me.loop_triangles]
    tree = BVHTree.FromPolygons(V, T, all_triangles=True)

    def h(x, z):
        q = tree.ray_cast(Vector((float(x), -float(z), 2000.0)), Vector((0, 0, -1)))
        return float(q[0].z) if q[0] is not None else terrain_h(co, x, z)
    co.ground = h


def life(co):
    """Spectators, advertising boards, flags, bunting and animals: positions only, drawn by scripts/race/track_life.gd."""
    cl, th = co.cl, co.tr["theme"]; rng = random.Random(sum(ord(c) * (i + 3) for i, c in enumerate(co.tid)))
    total = cl["total"]; fin = total - 72.0; edge = lambda s: cl["width"][co.idx(s)] / 2 + BERM_W; XZ = cl["pos"][:, [0, 2]]
    lms = [(np.array(f["pos"])[[0, 2]], 17.0 if f["kind"] in LK.SPAN else 13.0) for f in co.data["features"] if f["type"] == "landmark"] + [(np.array([t["pos"][0], t["pos"][2]]), 3.0) for t in co.towers]
    tun = [(f["s0"] - 6, f["s1"] + 6) for f in co.data["features"] if f["type"] == "tunnel"]
    big = [(np.array([p["pos"][0], p["pos"][2]]), 4.0 if p["kind"].startswith(("house", "wagon")) else 1.3) for p in co.data["props"] if not p["kind"].startswith(("flag", "fence"))]
    taken = []; co.reserved = []

    def spot(s, side, out, r=0.6, look=12.0, sink=0.05, check=True):
        """Place beside the piste at `out` metres beyond the bank, facing the riders who come down."""
        if not 4 < s < total - 4 or any(a < s < b for a, b in tun):
            return None
        p = surface_point(cl, co.idx(s), side * (edge(s) + out), 0); q = np.array([float(p[0]), float(p[2])])
        if check and (any(np.linalg.norm(q - c) < R + r for c, R in lms + big + taken) or np.min(np.linalg.norm(XZ - q, axis=1) - cl["width"] / 2) < BERM_W + min(out, 0.5) - 0.2):
            return None
        d = XZ[co.idx(max(0, s - look))] - q; taken.append((q, r)); co.reserved.append((q[0], q[1], r + 1.6))
        return [round(q[0], 2), round(co.ground(q[0], q[1]) - sink, 2), round(q[1], 2), round(math.atan2(d[0], d[1]), 3)]
    L = dict(crowds=[], boards=[], flags=[], bunting=[], critters=[], balloons=[])
    dens = {"storm": 0.45, "volcano": 0.7, "station": 0.6, "night": 1.25, "sky": 0.8}.get(th, 1.0) * (1.3 if co.tid == "parque_manobras" else 1.0)

    def crowd(s0, s1, side, n, kind="fan"):
        fans = []; n = max(4, int(round(n * dens))) if kind == "fan" else n
        for k in range(n * 3):
            if len(fans) >= n:
                break
            row = rng.randrange(3); g = spot(rng.uniform(s0, s1), side, 1.5 + row * 1.15 + rng.random() * 0.5, 0.42, 9.0)
            if g:
                fans.append(g + [round((0.92 + rng.random() * 0.22) if rng.random() < 0.72 else 0.62 + rng.random() * 0.12, 2)])
        if len(fans) >= 3:
            c = np.mean([f[:3] for f in fans], axis=0); L["crowds"].append(dict(kind=kind, c=[round(float(v), 1) for v in c], s=round((s0 + s1) / 2, 1), fans=fans))
    for side in (-1, 1):
        crowd(38, 58, side, 13); crowd(fin - 32, fin + 6, side, 17)
    ramps = sorted([f for f in co.data["features"] if f["type"] == "ramp"], key=lambda f: -f["h"]); used = []
    for f in ramps:
        if len(used) < (4 if co.tid == "parque_manobras" else 2) and all(abs(f["s"] - u) > 60 for u in used) and 90 < f["s"] < fin - 60:
            used.append(f["s"]); side = 1 if f["lat"] > 0 else -1 if f["lat"] < 0 else rng.choice((-1, 1)); crowd(f["s"] + 6, f["s"] + 28, side, 11)
    # feather flags: start and finish straights, and the run-up of every jump
    fl = [(s, 0) for s in np.arange(44, 86, 10)] + [(s, 1) for s in np.arange(fin - 62, fin + 2, 11)] + [(f["s"] - f["l"] / 2 - k * 6, 2) for f in ramps for k in range(2)]
    for s, c in fl:
        for side in (-1, 1):
            g = spot(float(s), side, 0.55, 0.3)
            if g:
                L["flags"].append(g + [c])
    # boards in runs of three or four, alternating sides
    cells = list(range(5, 16)); rng.shuffle(cells); k = 0; s = 92.0; side = 1
    while s < fin - 40:
        for j in range(rng.randrange(3, 5)):
            g = spot(s + j * 5.1, side, 0.75, 1.9, 22.0, 0.0)
            if g:
                L["boards"].append(g + [4 if k % 5 == 0 else cells[k % len(cells)]]); k += 1
        side = -side; s += 62 + rng.random() * 26
    for s in [52.0, fin - 26.0] + ([140.0, 235.0, 350.0] if co.tid == "parque_manobras" else [fin * 0.55] if th == "night" else []):
        i = co.idx(s); p = cl["pos"][i]; f = cl["fwd"][i]
        if not any(a < s < b for a, b in tun):
            L["bunting"].append([round(float(p[0]), 2), round(float(p[1]), 2), round(float(p[2]), 2), round(math.atan2(-f[0], -f[2]), 3), round(float((edge(s) + 0.4) / 10), 3)])

    def beasts(kind, at, n, out, sc=1.0):
        side = rng.choice((-1, 1)); got = []
        for k in range(n * 8):
            if len(got) >= n:
                break
            g = spot(at + rng.uniform(-9, 9), side, out + rng.random() * 7, 1.1, 10.0) or spot(at + rng.uniform(-9, 9), -side, out + rng.random() * 7, 1.1, 10.0)
            if g:
                g = g + [round(sc * (0.85 + 0.3 * rng.random()), 2)]
                if kind == "deer":   # the way it runs off: along the piste, downhill
                    s1 = float(cl["s"][int(np.argmin(np.linalg.norm(XZ - np.array([g[0], g[2]]), axis=1)))]); sd = 1 if (np.array([g[0], g[2]]) - XZ[co.idx(s1)]) @ cl["right"][co.idx(s1)][[0, 2]] > 0 else -1; way = []
                    for q in range(1, 9):
                        pp = surface_point(cl, co.idx(min(total - 6, s1 + q * 9)), sd * (edge(min(total - 6, s1 + q * 9)) + 5.5 + q * 0.9 + 1.6 * math.sin(q + k)), 0)
                        way += [round(float(pp[0]), 2), round(co.ground(pp[0], pp[2]) - 0.05, 2), round(float(pp[2]), 2)]
                    g.append(way)
                got.append(g)
        if got:
            L["critters"].append(dict(kind=kind, s=round(float(at), 1), at=got))
    if th in ("day", "forest", "sky") and co.tid != "parque_manobras":
        beasts("deer", fin * 0.36, 3, 5.0); beasts("deer", fin * 0.72, 4, 5.0)
    if th in ("ice", "storm"):
        for a in ((0.30, 0.80) if th == "ice" else (0.62,)):
            for side in rng.sample((-1, 1), 2):
                n0 = len(L["crowds"]); crowd(fin * a, fin * a + 16, side, 9, "penguin")
                if len(L["crowds"]) > n0:
                    break
    if th in ("station", "volcano"):
        beasts("crow", fin * 0.30, 6, 2.0); beasts("crow", fin * 0.66, 7, 2.0)
    if th == "storm":
        beasts("yeti", fin * 0.40, 1, 5.0, 1.0)
    if th in ("day", "ice", "sky"):
        for k in range(3):
            s = fin * (0.18 + 0.33 * k); i = co.idx(s); side = -1 if k % 2 else 1; p = cl["pos"][i] + cl["right"][i] * side * (75 + 45 * rng.random())
            L["balloons"].append([round(float(p[0]), 1), round(float(p[1]) + 34 + 16 * rng.random(), 1), round(float(p[2]), 1), k % 2, round(1.5 + rng.random() * 0.8, 2)])
    co.data["life"] = L


def export_data(co):
    cl = co.cl
    total = cl["total"]
    samples = []
    for i in range(co.n):
        samples.append(dict(s=float(cl["s"][i]), p=[round(float(v), 3) for v in cl["pos"][i]], r=[round(float(v), 4) for v in cl["right"][i]],
                            f=[round(float(v), 4) for v in cl["fwd"][i]], n=[round(float(v), 4) for v in surface_normal(cl, i)],
                            w=float(cl["width"][i]), b=round(float(cl["bank"][i]), 2), c=round(float(cl["curv"][i]), 4)))
    cps = [float(s) for s in np.arange(0, total - 70, 60)]
    finish_s = total - 72.0
    spawns = []
    for k in range(4):
        lat = (-1 if k % 2 == 0 else 1) * 3.2
        s = 22.0 - (k // 2) * 6.0
        spawns.append(dict(pos=co.sp(s, lat, 0.3).tolist(), s=s, lat=lat))
    i_end = co.n - 1
    co.data.update(dict(
        name=co.tr["name"], name_en=co.tr["name_en"], theme=co.tr["theme"], snow=co.tr["snow"], rock=co.tr["rock"],
        sky=co.tr["sky"], fog=co.tr["fog"], sun=co.tr["sun"], length=total, ds=DS, samples=samples, checkpoints=cps,
        finish_s=finish_s, lift_s=total - 22.0, spawns=spawns,
        lift=dict(bottom=co.lift_bottom.tolist(), top=co.lift_top.tolist(), towers=co.towers, entry=co.sp(total - 20, 0, 0).tolist(),
                  exit=co.sp(10, 0, 0.3).tolist()),
        terrain=co.terrain_grid, berm_w=BERM_W, berm_h=BERM_H))
    os.makedirs(os.path.join(ROOT, "assets", "data", "tracks"), exist_ok=True)
    with open(os.path.join(ROOT, "assets", "data", "tracks", co.tid + ".json"), "w") as fh:
        json.dump(co.data, fh, separators=(",", ":"))


def build(tid):
    reset()
    co = Course(tid)
    cl = co.cl
    co.tr["rock_col"] = {"rock_grey": "#8d8c98", "rock_volcanic": "#6b504e", "rock_blue": "#7288ae"}[co.tr["rock"]]
    # lift: bottom station after the runout, top station behind the start
    end = cl["pos"][-1] + cl["fwd"][-1] * 14
    start = cl["pos"][0] - cl["fwd"][0] * 26
    co.lift_bottom = end + np.array([0, 7.5, 0]) + cl["right"][-1] * 0
    co.lift_top = start + np.array([0, 7.5, 0])
    co.ribbon(step=1)
    co.ribbon(step=2, collider=True)
    build_terrain(co)
    # lift towers along the cable
    L = np.linalg.norm((co.lift_top - co.lift_bottom)[[0, 2]])
    nt = max(2, int(L / 90))
    co.towers = []; XZc = cl["pos"][:, [0, 2]]
    for k in range(1, nt):
        c = None
        for off in [x * sg for x in range(0, 46, 3) for sg in (1, -1)]:      # slide along the cable until the foot is off the piste
            q = co.lift_bottom + (co.lift_top - co.lift_bottom) * (k / nt + off / L)
            if np.min(np.linalg.norm(cl["pos"][:, [0, 2]] - q[[0, 2]], axis=1) - cl["width"] / 2) > BERM_W + 1.5:
                c = q; break
        if c is None:   # the cable follows the piste here: a portal with one leg on each side
            c = co.lift_bottom + (co.lift_top - co.lift_bottom) * (k / nt); i = int(np.argmin(np.linalg.norm(XZc - c[[0, 2]], axis=1)))
            pc = cl["pos"][i]; f = cl["fwd"][i]
            co.towers.append(dict(pos=[float(v) for v in pc], cable_y=float(c[1]), yaw=math.atan2(-f[0], -f[2]), half=float(cl["width"][i] / 2 + BERM_W + 1.4)))
            continue
        gy = terrain_h(co, c[0], c[2])
        co.towers.append(dict(pos=[float(c[0]), float(gy), float(c[2])], cable_y=float(c[1])))
    for e, nm in ((end, "bottom"), (start, "top")):
        gy = e[1] - 0.6
        pad = cyl(f"lift_pad_{nm}", 9, 1.2, material=named("lift_pad", "#d8e0ec", 0.7), verts=20)
        pad.location = g2b((e[0], gy, e[2])); co.objs.append(pad)
    build_features(co)
    course_dressing(co)
    ground_probe(co)
    life(co)
    vegetation(co)
    export_data(co)
    legs = [o for o in co.objs if "_leg" in o.name]
    if len(legs) > 1:
        co.objs = [o for o in co.objs if o not in legs]
        for o in legs:
            apply_transform(o)
        co.objs.append(join(legs, "rail_legs"))
    for o in co.objs:   # landmarks: colours, contact shading and settled snow in vertex colours (few draw calls)
        if o.data.materials and all(m.name.startswith(("T_", "N_")) for m in o.data.materials):
            bake(o, ao=0.55, ao_dist=1.4, rays=8, recolor=N.snowy(0.22, 0.2, 0.8))
    save_blend(os.path.join(ROOT, "source_art", "blend", f"track_{tid}.blend"))
    export_glb(os.path.join(ROOT, "assets", "models", "tracks", f"{tid}.glb"))
    print(f"TRACK {tid} len={cl['total']} tris={tri_count()} props={len(co.data['props'])} veg={len(co.data['vegetation'])}")


if __name__ == "__main__":
    for t in (sys.argv[1:] or ORDER):
        build(t)
