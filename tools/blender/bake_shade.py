"""Bakes the light every patch of snow receives: long shadows of trees, houses, landmarks and hills, plus soft
contact shading, as one greyscale top-down image per course: assets/textures/shade/<id>.png (white = full sun).
The snow material multiplies it, so phones get real-looking shadows without a shadow pass; with real-time shadows
on, it takes over where those end. World area covered: course bounding box + MARGIN (same rule in track_runtime.gd).
Run after build_props.py / build_tracks.py:  <blenv>/python tools/blender/bake_shade.py [track_id ...]"""
import sys, os, json, math, struct, zlib, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, ".."))
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from lib import reset
from track_defs import ORDER

ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MARGIN = 60.0      # metres around the course bounding box (keep equal to TrackRuntime.SHADE_MARGIN)
TEXEL = 0.7        # metres per pixel (keep equal to TrackRuntime.SHADE_TEXEL)
REACH = 46.0       # metres beyond the course edge that are computed; further out stays white
PHONE_VEG = 0.6    # share of the trees that every quality level draws (track_runtime.gd): only those cast here
SUN_R = math.radians(1.1)


def png_grey(path, a):
    h, w = a.shape
    raw = b"".join(b"\x00" + a[y].tobytes() for y in range(h))
    ch = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) + ch(b"IDAT", zlib.compress(raw, 9)) + ch(b"IEND", b""))


def tris_of(ob):
    me = ob.data; me.calc_loop_triangles()
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); t = t.reshape(-1, 3)
    m = np.array(ob.matrix_world)
    return v @ m[:3, :3].T + m[:3, 3], t


def import_glb(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before and o.type == "MESH"]


def bake(tid):
    t0 = time.time(); reset()
    d = json.load(open(os.path.join(ROOT, "assets", "data", "tracks", tid + ".json")))
    occ_v, occ_t, gr_v, gr_t = [], [], [], []
    def add(vs, ts, v, t):
        ts.append(t + sum(len(x) for x in vs)); vs.append(v)
    for o in import_glb(os.path.join(ROOT, "assets", "models", "tracks", tid + ".glb")):
        n = o.name
        if n.startswith("mtn") or "colonly" in n:
            continue
        v, t = tris_of(o)
        if n.startswith(("terrain", "course_surface")):
            add(gr_v, gr_t, v, t)
            if n.startswith("terrain"):
                add(occ_v, occ_t, v, t)
        else:
            add(occ_v, occ_t, v, t)
    props = {o.name: tris_of(o) for o in import_glb(os.path.join(ROOT, "assets", "models", "props", "props.glb"))}
    P2 = np.array([[s["p"][0], s["p"][2]] for s in d["samples"]]); W = np.array([s["w"] for s in d["samples"]]) / 2
    seen, total = {}, {}
    for pr in d["vegetation"]:
        total[pr["kind"]] = total.get(pr["kind"], 0) + 1
    for arr in ("vegetation", "props"):
        for pr in d[arr]:
            k = pr["kind"]
            if k not in props or k.startswith(("flag", "sign")):
                continue
            if arr == "vegetation":
                seen[k] = seen.get(k, 0) + 1
                if k.startswith(("tree", "bush")) and seen[k] > math.ceil(total[k] * PHONE_VEG):
                    continue
            p = pr["pos"]
            if np.min(np.linalg.norm(P2 - [p[0], p[2]], axis=1)) > 95:
                continue
            v, t = props[k]; c, s = math.cos(pr["yaw"]), math.sin(pr["yaw"])
            R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) * pr["scale"]
            add(occ_v, occ_t, v @ R.T + np.array([p[0], -p[2], p[1]]), t)
    life = {o.name: tris_of(o) for o in import_glb(os.path.join(ROOT, "assets", "models", "props", "life.glb"))}
    L = d.get("life", {}); hw = lambda s0: float(np.interp(s0, [q["s"] for q in d["samples"]], W))
    spots = [("board", b, (1, 1, 1)) for b in L.get("boards", [])] + [("feather", b, (1, 1, 1)) for b in L.get("flags", [])] + [(c["kind"], f, (f[4],) * 3) for c in L.get("crowds", []) for f in c["fans"]]
    spots += [(c["kind"], f, (f[4],) * 3) for c in L.get("critters", []) if c["kind"] == "yeti" for f in c["at"]] + [("bunting", b, (b[4], 1, 1)) for b in L.get("bunting", [])]
    for nm, s0 in (("arch_start", 30.0), ("arch_finish", d["finish_s"])):
        q = min(d["samples"], key=lambda e: abs(e["s"] - s0)); spots.append((nm, q["p"] + [math.atan2(-q["f"][0], -q["f"][2])], ((hw(s0) + d["berm_w"] + 0.6) / 9.6, 1, 1)))
    for k, b, sc in spots:
        v, t = life[k]; c, s = math.cos(b[3]), math.sin(b[3]); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) * np.array(sc)
        add(occ_v, occ_t, v @ R.T + np.array([b[0], -b[2], b[1]]), t)
    occ = BVHTree.FromPolygons(np.concatenate(occ_v).tolist(), np.concatenate(occ_t).tolist(), all_triangles=True)
    gr = BVHTree.FromPolygons(np.concatenate(gr_v).tolist(), np.concatenate(gr_t).tolist(), all_triangles=True)
    # direction towards the sun (Godot euler YXZ -> Blender axes)
    pitch, yaw = math.radians(d["sun"][0]), math.radians(d["sun"][1])
    fx, fy, fz = -math.cos(pitch) * math.sin(yaw), math.sin(pitch), -math.cos(pitch) * math.cos(yaw)
    to_sun = Vector((-fx, fz, -fy)).normalized()
    side = to_sun.cross(Vector((0, 0, 1))).normalized(); up = side.cross(to_sun)
    jit = [(to_sun + side * (math.cos(a) * r * SUN_R) + up * (math.sin(a) * r * SUN_R)).normalized() for a, r in ((0.4, 0.8), (1.97, 0.8), (3.54, 0.8), (5.11, 0.8))]
    hemi = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) for a, e in [(k * math.pi / 3 + 0.3, 0.45) for k in range(6)] + [(k * 2 * math.pi / 3, 1.0) for k in range(3)]]
    lo = P2.min(0) - MARGIN; hi = P2.max(0) + MARGIN
    nx = int(math.ceil((hi[0] - lo[0]) / TEXEL)); nz = int(math.ceil((hi[1] - lo[1]) / TEXEL))
    img = np.full((nz, nx), 255, np.uint8)
    xs = lo[0] + (np.arange(nx) + 0.5) * TEXEL; zs = lo[1] + (np.arange(nz) + 0.5) * TEXEL
    near = np.zeros((nz, nx), bool); fade = np.zeros((nz, nx), np.float32)
    dist = np.full((nz, nx), 1e9, np.float32)
    for i in range(0, len(P2), 2):   # distance to the course edge
        r = REACH + W[i]; a0, a1 = np.searchsorted(xs, [P2[i, 0] - r, P2[i, 0] + r]); b0, b1 = np.searchsorted(zs, [P2[i, 1] - r, P2[i, 1] + r])
        q = np.hypot(xs[a0:a1][None, :] - P2[i, 0], zs[b0:b1][:, None] - P2[i, 1]) - W[i]
        dist[b0:b1, a0:a1] = np.minimum(dist[b0:b1, a0:a1], q)
    near = dist < REACH
    fade = np.clip((REACH - dist) / 10.0, 0, 1)
    down = Vector((0, 0, -1)); rays = 0
    ys, xs_i = np.nonzero(near)
    og = gr.ray_cast; oc = occ.ray_cast
    for zi, xi in zip(ys.tolist(), xs_i.tolist()):
        h = og(Vector((xs[xi], -zs[zi], 900.0)), down)
        if h[0] is None:
            continue
        p = h[0] + h[1] * 0.12
        vis = 0
        for j in jit:
            if oc(p + j * 0.25, j, 160.0)[0] is None:
                vis += 1
        ao = 0.0
        for j in hemi:
            q = oc(p, j, 3.2)
            if q[0] is not None:
                ao += 1.0 - q[3] / 3.2
        v = (vis / 4.0) * (1.0 - 0.30 * ao / 9.0) + 0.0
        v = max(v, 0.0) * 0.86 + 0.14 * (1.0 - min(1.0, ao / 4.5))   # the darkest corners go below plain shadow
        f = fade[zi, xi]
        img[zi, xi] = int(round(255 * (v * f + 1.0 - f)))
        rays += 1
    a = img.astype(np.float32); pad = np.pad(a, 1, mode="edge")   # light 3x3 blur: hides the 4 discrete shadow steps
    a = (pad[1:-1, 1:-1] * 4 + (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]) * 2 + pad[:-2, :-2] + pad[:-2, 2:] + pad[2:, :-2] + pad[2:, 2:]) / 16
    a[0, :] = a[-1, :] = 255; a[:, 0] = a[:, -1] = 255
    out = os.path.join(ROOT, "assets", "textures", "shade"); os.makedirs(out, exist_ok=True)
    png_grey(os.path.join(out, tid + ".png"), a.astype(np.uint8))
    course = a[dist < 0]
    print(f"SHADE {tid} {nx}x{nz} texels={rays} shaded_course={(course < 150).mean() * 100:.0f}% {time.time() - t0:.0f}s")


if __name__ == "__main__":
    for t in ([x for x in sys.argv[1:] if not x.startswith("-")] or ORDER):
        bake(t)
