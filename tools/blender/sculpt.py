"""Organic modelling helpers: fused (voxel-remeshed) volumes, tapered tubes, capsule skinning, and baking of
material colour + ambient occlusion into vertex colours so a whole model draws with 2-4 materials.
Everything is deterministic (no global RNG)."""
import math
import bpy
import numpy as np
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from lib import mesh_from, apply_transform, apply_all, join, mat


def tube(name, pts, radii, material=None, verts=8, flat=1.0, side=None):
    """Tapered tube through pts. flat<1 squashes the section along `side` (hair locks, straps, branches)."""
    pts = [Vector(p) for p in pts]
    vs, fs = [], []
    prev = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector(side) if side is not None else (prev if prev is not None else (Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))))
        a = (ref - t * ref.dot(t)).normalized()
        b = t.cross(a)
        prev = a
        for k in range(verts):
            an = 2 * math.pi * k / verts
            vs.append(p + (a * math.cos(an) * flat + b * math.sin(an)) * radii[i])
    n = len(pts)
    for i in range(n - 1):
        for k in range(verts):
            fs.append((i * verts + k, i * verts + (k + 1) % verts, (i + 1) * verts + (k + 1) % verts, (i + 1) * verts + k))
    fs.append(tuple(reversed(range(verts))))
    fs.append(tuple((n - 1) * verts + k for k in range(verts)))
    return mesh_from(name, vs, fs, material=material)


def bezier(p0, p1, p2, n=6):
    p0, p1, p2 = Vector(p0), Vector(p1), Vector(p2)
    return [(p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t) for t in (i / (n - 1) for i in range(n))]


def fuse(parts, name, material, voxel=0.016, smooth_it=6, tris=2000, disp=None):
    """Union of overlapping volumes as one soft surface."""
    for o in parts:
        if o.modifiers:
            apply_all(o)
        o.rotation_mode = o.rotation_mode
        apply_transform(o)
    ob = join(parts, name)
    m = ob.modifiers.new("R", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; m.use_smooth_shade = True
    apply_all(ob)
    if smooth_it:
        m = ob.modifiers.new("S", "SMOOTH"); m.factor = 0.5; m.iterations = smooth_it
        apply_all(ob)
    if disp is not None:
        ob.data.update()
        ns = [v.normal.copy() for v in ob.data.vertices]
        for v, n in zip(ob.data.vertices, ns):
            v.co = v.co + n * disp(v.co.copy(), n)
    cur = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if cur > tris:
        m = ob.modifiers.new("D", "DECIMATE"); m.ratio = tris / cur
        apply_all(ob)
    ob.data.materials.clear()
    ob.data.materials.append(material)
    for p in ob.data.polygons:
        p.use_smooth = True; p.material_index = 0
    return ob


def folds(amp, scale, stretch=(1, 1, 1), seed=0.0):
    """Soft cloth wrinkles: ridged noise displacement."""
    def f(co, n):
        q = Vector((co.x * stretch[0], co.y * stretch[1], co.z * stretch[2])) * scale + Vector((seed, seed * 1.7, seed * 0.3))
        return amp * (1.0 - 2.0 * abs(noise.noise(q)) - 0.55)
    return f


def _seg_dist(P, a, b):
    ab = b - a
    t = np.clip(((P - a) @ ab) / max(1e-9, ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


def skin(ob, capsules, soft=0.035):
    """Smooth weights: capsules = {bone: (a, b, radius)}; weight falls off with distance to each capsule surface."""
    apply_transform(ob)
    P = np.array([v.co[:] for v in ob.data.vertices])
    names = list(capsules)
    D = np.stack([_seg_dist(P, np.array(capsules[n][0]), np.array(capsules[n][1])) - capsules[n][2] for n in names])
    W = np.exp(-(D - D.min(0)) / soft)
    W[W < 0.06] = 0
    W /= W.sum(0)
    for i, n in enumerate(names):
        idx = np.nonzero(W[i] > 0)[0]
        if len(idx) == 0:
            continue
        g = ob.vertex_groups.new(name=n)
        for k in idx:
            g.add([int(k)], float(W[i, k]), "REPLACE")
    return ob


def _dirs(n):
    out = []
    for i in range(n):
        z = 1 - (i + 0.5) / n
        r = math.sqrt(max(0, 1 - z * z)); a = i * 2.399963
        out.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    return out


def bake(ob, ao=0.55, ao_dist=0.45, rays=20, tint=(0.80, 0.86, 1.0), gradient=None, prefix="vc", ao_skip=("glow",), ao_scale=None, recolor=None):
    """Material base colour x AO (x optional gradient(co, normal)->mult) -> vertex colour 'Col'; materials collapse to
    <prefix>_matte / _gloss / _metal / _glow_<hex>."""
    me = ob.data
    me.update()
    nv = len(me.vertices)
    occ = np.ones(nv)
    if ao > 0:
        bvh = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons])
        ds = _dirs(rays)
        for i, v in enumerate(me.vertices):
            n = v.normal
            q = Vector((0, 0, 1)).rotation_difference(n)
            o = v.co + n * (0.012 * max(1.0, ao_dist))
            hit = 0.0; tot = 0.0
            for d in ds:
                w = d.z
                tot += w
                loc, _n, _i, dist = bvh.ray_cast(o, q @ d, ao_dist)
                if loc is not None:
                    hit += w * (1.0 - 0.6 * dist / ao_dist)
            occ[i] = 1.0 - hit / tot
    slots = []
    for m in me.materials:
        b = m.node_tree.nodes.get("Principled BSDF")
        c = tuple(b.inputs["Base Color"].default_value)[:3]
        rough = b.inputs["Roughness"].default_value; metal = b.inputs["Metallic"].default_value
        em = tuple(b.inputs["Emission Color"].default_value)[:3]; es = b.inputs["Emission Strength"].default_value
        if es > 0.05 and max(em) > 0.02:
            kind = "glow"
        elif metal > 0.35:
            kind = "metal"
        elif rough <= 0.42:
            kind = "gloss"
        else:
            kind = "matte"
        slots.append((kind, c, em, es))
    params = {"matte": (0.85, 0.0), "gloss": (0.22, 0.0), "metal": (0.38, 0.75)}
    new = {}
    remap = []
    for kind, c, em, es in slots:
        if kind == "glow":
            key = "glow_%02x%02x%02x" % tuple(int(max(0, min(1, x)) ** (1 / 2.2) * 255) for x in em)
        else:
            key = kind
        if key not in new:
            if kind == "glow":
                new[key] = (len(new), mat(f"{prefix}_{key}", tuple(0.55 * x for x in em), 0.3, 0.0, em, min(es, 3.0)))
            else:
                new[key] = (len(new), mat(f"{prefix}_{key}", (1, 1, 1), *params[kind]))
        remap.append(new[key][0])
    old = [p.material_index for p in me.polygons]
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for p in me.polygons:
        kind, c, _e, _s = slots[old[p.index]] if slots else ("matte", (1, 1, 1), 0, 0)
        base = c
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index
            o = 1.0 if kind in ao_skip else (1.0 - ao * (ao_scale(c) if ao_scale else 1.0) * (1.0 - occ[vi]))
            if recolor and kind != "glow":
                c = recolor(me.vertices[vi].co, me.vertices[vi].normal, base)
            g = gradient(me.vertices[vi].co, me.vertices[vi].normal, c) if gradient and kind != "glow" else 1.0
            g = (g, g, g) if isinstance(g, float) else g
            dark = 1.0 - o
            # stored sRGB-encoded (materials use vertex_color_is_srgb): the Compatibility renderer takes them as is
            col.data[li].color = tuple(min(1.0, max(0.0, c[k] * g[k] * (o + dark * (tint[k] - 0.8) * 0.8))) ** (1 / 2.2) for k in range(3)) + (1.0,)
    me.color_attributes.active_color = col
    me.materials.clear()
    for _k, (i, m) in sorted(new.items(), key=lambda kv: kv[1][0]):
        me.materials.append(m)
    for p in me.polygons:
        p.material_index = remap[old[p.index]] if remap else 0
    return ob
