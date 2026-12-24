"""Winter vegetation, rocks, snowbanks and timber buildings. Snow cover, bark and shading live in vertex colours
(one matte material per object = one draw call per MultiMesh)."""
import math
import random
from mathutils import Vector, noise
from lib import *
from sculpt import tube, bake, fuse

P = math.pi
SNOW = tuple(x for x in hexc("#eef4ff"))


def C(h, r=0.8, m=0.0, e=None, es=1.0):
    return mat("N_" + h.strip("#") + f"_{int(r*100)}{int(m*10)}" + ("e" if e else ""), hexc(h), r, m, hexc(e) if e else None, es)


def mix(a, b, t):
    t = max(0.0, min(1.0, t)); return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def snowy(amount=0.45, soft=0.25, scale=1.2):
    """Recolour: snow settles on upward faces, broken up by noise."""
    def f(co, n, c):
        t = (n.z - (1.0 - amount) + noise.noise(co * scale) * 0.35) / soft
        return mix(c, SNOW, t)
    return f


def bough_layer(name, z, r, h, n, droop, rng, dark, light, snow, twist):
    """One whorl of drooping boughs: pointed outline, lit snow on top, dark needles beneath."""
    verts = [(0, 0, z + h)]; cols = [mix(light, SNOW, snow * 0.35)]
    m = n * 2
    for k in range(m):                                        # shoulder ring
        a = 2 * P * k / m + twist; rr = r * (0.50 if k % 2 == 0 else 0.40)
        verts.append((math.cos(a) * rr, math.sin(a) * rr, z + h * 0.46 - (0.0 if k % 2 == 0 else 0.07 * h)))
        cols.append(mix(light, SNOW, snow * (0.92 if k % 2 == 0 else 0.0)))
    for k in range(m):                                        # tips
        a = 2 * P * k / m + twist; j = 0.9 + rng.random() * 0.2; rr = r * (j if k % 2 == 0 else 0.68 * j)
        verts.append((math.cos(a) * rr, math.sin(a) * rr, z - droop * (1.0 if k % 2 == 0 else 0.35) * r + h * 0.08))
        cols.append(mix(light, SNOW, snow * (0.30 if k % 2 == 0 else 0.0)))
    verts.append((0, 0, z + h * 0.12)); cols.append(mix(dark, (0, 0, 0), 0.45))
    fs = []
    for k in range(m):
        k1 = (k + 1) % m
        fs.append((0, 1 + k, 1 + k1)); fs.append((1 + k, 1 + m + k, 1 + m + k1, 1 + k1)); fs.append((1 + m + k1, 1 + m + k, len(verts) - 1))
    return verts, fs, cols, m


def pine(name, h, r, layers, dark, light, seed, snow=0.9, trunk="#54392a"):
    rng = random.Random(seed)
    dark, light = hexc(dark), hexc(light)
    V, FS, CO = [], [], []
    th = h * 0.13
    for i in range(layers):
        t = i / (layers - 1)
        rr = r * (1 - t) ** 0.85 * 0.95 + r * 0.13
        z = th + (h - th) * (0.02 + 0.83 * t)
        hh = (h - th) / layers * (1.75 - 0.35 * t)
        v, f, c, m = bough_layer(name, z, rr, hh, max(5, 9 - i), 0.24, rng, dark, light, snow, rng.random() * P)
        o = len(V); V += v; CO += c
        FS += [tuple(x + o for x in q) for q in f]
    o = mesh_from(name, V, FS, material=C("#ffffff"))
    tr = tube(name + "_t", [(0, 0, -0.6), (0, 0, th * 0.6), (0, 0, th * 1.6)], [r * 0.15, r * 0.105, r * 0.09], C(trunk, 0.9), 7)
    lut = {i: c for i, c in enumerate(CO)}
    n0 = len(V)
    ob = join([o, tr], name)
    cols = [lut.get(i) for i in range(len(ob.data.vertices))]
    index = {tuple(round(x, 4) for x in ob.data.vertices[i].co): cols[i] for i in range(n0)}
    H_ = h

    def rec(co, n, c):
        q = index.get(tuple(round(x, 4) for x in co))
        return q if q else mix(c, SNOW, (n.z - 0.4) * 2)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.set_sharp_from_angle(angle=math.radians(75))
    return bake(ob, ao=0.35, ao_dist=0.8, rays=10, recolor=rec, gradient=lambda co, n, c: 0.80 + 0.22 * min(1, co.z / H_))


def branching(name, h, r0, bark, seed, tilt=0.55, n_main=9, leaves=None, snow=0.5, leaf_r=0.5):
    """Bare or sparsely-leaved deciduous tree with real limbs."""
    rng = random.Random(seed); parts = []
    tr = [(0, 0, -0.5)] + [(math.sin(i * 1.3 + seed) * 0.05 * h * i / 6, math.cos(i * 1.7 + seed) * 0.04 * h * i / 6, h * i / 6) for i in range(1, 7)]
    parts.append(tube(name + "_t", tr, [r0 * 1.25] + [r0 * (1 - 0.85 * i / 6) for i in range(1, 7)], C(bark, 0.85), 7))
    tips = []
    for k in range(n_main):
        t = 0.32 + 0.62 * k / n_main; i = t * 6; b = Vector(tr[int(i)]).lerp(Vector(tr[min(6, int(i) + 1)]), i - int(i))
        a = k * 2.4 + rng.random() * 0.5; L = h * (0.46 - 0.30 * t) * (0.85 + rng.random() * 0.3)
        d = Vector((math.cos(a), math.sin(a), tilt + rng.random() * 0.35)).normalized()
        p1 = b + d * L * 0.55 + Vector((0, 0, L * 0.05)); p2 = b + d * L + Vector((0, 0, L * 0.18))
        w = r0 * (0.5 - 0.3 * t)
        parts.append(tube(f"{name}_b{k}", [b, p1, p2], [w, w * 0.6, w * 0.15], C(bark, 0.85), 5)); tips.append((p2, L))
        for j in (-1, 1):
            d2 = (d + Vector((-d.y, d.x, 0.25)) * 0.8 * j).normalized(); q = p1 + d2 * L * 0.45
            parts.append(tube(f"{name}_c{k}{j}", [p1, q], [w * 0.5, w * 0.12], C(bark, 0.85), 4)); tips.append((q, L * 0.7))
    if leaves:
        for i, (p, L) in enumerate(tips):
            s = sphere(f"{name}_l{i}", leaf_r * (0.7 + 0.5 * rng.random()), p, scale=(1.15, 1.15, 0.72), material=C(leaves[i % len(leaves)], 0.85), seg=6, rings=4)
            for v in s.data.vertices:
                v.co *= 1 + 0.45 * noise.noise(v.co * 3.1 + Vector((i, 0, 0)))
            parts.append(s)
    ob = join(parts, name); smooth(ob, 60)
    return bake(ob, ao=0.3, ao_dist=0.7, rays=10, recolor=snowy(snow, 0.3, 2.0))


def giant_tree(name):
    rng = random.Random(5); parts = []
    tr = tube(name + "_t", [(0, 0, -1.5), (0, 0, 1.5), (0.1, 0, 6), (0, 0.1, 14), (0, 0, 24), (0, 0, 36)], [4.2, 3.0, 2.3, 1.9, 1.4, 0.5], C("#6a4230", 0.95), 20)
    for v in tr.data.vertices:   # fluted bark
        a = math.atan2(v.co.y, v.co.x); k = 1 + 0.13 * math.sin(a * 7 + v.co.z * 0.1); v.co.x *= k; v.co.y *= k
    parts.append(tr)
    for k in range(7):
        a = k * 2 * P / 7 + rng.random() * 0.3; d = Vector((math.cos(a), math.sin(a), 0))
        parts.append(tube(f"{name}_r{k}", [d * 2.0 + Vector((0, 0, 2.6)), d * 3.8 + Vector((0, 0, 0.9)), d * 6.0 + Vector((0, 0, -0.5))], [0.9, 0.75, 0.3], C("#5a3828", 0.95), 7))
    trunk = join(parts, name); smooth(trunk, 60)
    bake(trunk, ao=0.5, ao_dist=2.5, rays=10, recolor=snowy(0.4, 0.3, 0.6))
    crown = pine(name + "_crown", 27, 9.5, 7, "#1d5238", "#3a8a58", 11, 0.85)
    crown.location = (0, 0, 15); apply_transform(crown)
    return join([trunk, crown], name)


def bush(name, col, s, seed):
    rng = random.Random(seed); parts = []
    for k, (dx, dy, rr) in enumerate([(0, 0, 1.0), (0.75, 0.3, 0.75), (-0.65, 0.25, 0.8), (0.1, -0.65, 0.7), (-0.2, 0.7, 0.65)]):
        parts.append(sphere(f"{name}{k}", 0.85 * s * rr, (dx * s, dy * s, 0.42 * s * rr), scale=(1, 1, 0.85), seg=12, rings=8))
    ob = fuse(parts, name, C(col, 0.9), 0.13 * s, 1, 300, lambda co, n: 0.13 * s * noise.noise(co * 3.4 / s + Vector((seed, 0, 0))))
    return bake(ob, ao=0.45, ao_dist=0.6, rays=10, recolor=snowy(0.62, 0.3, 1.6))


def rock(name, col, sc, seed, snow=0.5):
    """Angular boulder: a sphere cut by planes, chipped edges, snow on the flat tops."""
    rng = random.Random(seed); planes = [(Vector((0.1, 0.1, 1.0)).normalized(), 0.62)]
    for k in range(17):
        a = k * 2.399 + rng.uniform(-0.4, 0.4); z = rng.uniform(-0.45, 0.85); r = math.sqrt(1 - z * z); planes.append((Vector((math.cos(a) * r, math.sin(a) * r, z)), rng.uniform(0.60, 0.86)))
    o = sphere(name, 1.0, (0, 0, 0), material=C(col, 0.9), seg=22, rings=14); apply_transform(o)
    for v in o.data.vertices:
        d = v.co.normalized(); t = min([k / d.dot(n) for n, k in planes if d.dot(n) > 0.05] + [1.0]); q = d * t      # where the ray leaves the cut stone
        if d.z < 0:      # broad base: the flanks go straight down into the snow
            g = Vector((d.x, d.y, 0)); g = g.normalized() if g.length > 1e-4 else g; w = min([k / g.dot(n) for n, k in planes if g.dot(n) > 0.05] + [1.0]) * min(1.0, 2.2 * math.hypot(d.x, d.y)); q = Vector((g.x * w, g.y * w, max(q.z, -0.62)))
        q *= 1 + 0.035 * noise.noise(q * 5.0 + Vector((seed, 0, 0))); v.co = Vector((q.x * sc[0], q.y * sc[1], q.z * sc[2] + sc[2] * 0.42))
    dec = o.modifiers.new("d", "DECIMATE"); dec.decimate_type = "DISSOLVE"; dec.angle_limit = math.radians(9); apply_all(o); o.data.update(); smooth(o, 16)
    lo, hi = hexc(col), tuple(min(1.0, q * 1.35 + 0.03) for q in hexc(col)); sn = snowy(snow, 0.12, 0.9)
    return bake(o, ao=0.0, recolor=lambda co, n, c: sn(co, n, mix(tuple(q * 0.72 for q in lo), hi, 0.45 + 0.5 * n.z + 0.35 * noise.noise(Vector((round(n.x * 3), round(n.y * 3), seed)) * 0.7))), gradient=lambda co, n, c: 0.74 + 0.28 * max(0, min(1, co.z / (sc[2] * 1.1))))


def snowbank(name, i):
    o = sphere(name, 1.0, (0, 0, 0), scale=(3 + i, 1.6 + i * 0.3, 1.0 + i * 0.25), material=C("#eef4ff", 0.85), seg=20, rings=10); apply_transform(o)
    for v in o.data.vertices:
        v.co *= 1 + 0.22 * noise.noise(v.co * 0.6 + Vector((i * 7, 0, 0))) + 0.05 * noise.noise(v.co * 2.0)
    smooth(o, 80)
    return bake(o, ao=0.0, gradient=lambda co, n, c: (0.82 + 0.18 * max(0, n.z), 0.87 + 0.13 * max(0, n.z), 1.0))


def roof_slab(name, w, d, h, rise, over, thick, material, wavy=0.0, seed=0):
    """Gable roof with thickness; wavy edge for the snow blanket."""
    nx, ny = 7, 7; V = []; F_ = []
    for side in (0, 1):
        for layer in (0, 1):
            for j in range(ny):
                for i in range(nx):
                    t = i / (nx - 1); x = t * (w / 2 + over); y = (j / (ny - 1) - 0.5) * (d + 2 * over)
                    if wavy and i == nx - 1: x += wavy * noise.noise(Vector((y * 1.3 + seed, side * 9, 0)))
                    z = h + rise * (1 - x / (w / 2)) if w else h
                    if layer: z += thick * (1.0 if 0 < j < ny - 1 and i < nx - 1 else 0.45) * (1 + (0.35 * noise.noise(Vector((x, y * 0.8 + seed, side * 5))) if wavy else 0))
                    V.append((x if side else -x, y, z))
    idx = lambda s, l, j, i: s * 2 * nx * ny + l * nx * ny + j * nx + i
    for s in (0, 1):
        for j in range(ny - 1):
            for i in range(nx - 1):
                q = (idx(s, 1, j, i), idx(s, 1, j, i + 1), idx(s, 1, j + 1, i + 1), idx(s, 1, j + 1, i)); F_.append(q if s else q[::-1])
                q = (idx(s, 0, j, i), idx(s, 0, j, i + 1), idx(s, 0, j + 1, i + 1), idx(s, 0, j + 1, i)); F_.append(q[::-1] if s else q)
            q = (idx(s, 0, j, nx - 1), idx(s, 0, j + 1, nx - 1), idx(s, 1, j + 1, nx - 1), idx(s, 1, j, nx - 1)); F_.append(q if s else q[::-1])
        for i in range(nx - 1):
            q = (idx(s, 0, 0, i), idx(s, 0, 0, i + 1), idx(s, 1, 0, i + 1), idx(s, 1, 0, i)); F_.append(q if s else q[::-1])
            q = (idx(s, 0, ny - 1, i), idx(s, 0, ny - 1, i + 1), idx(s, 1, ny - 1, i + 1), idx(s, 1, ny - 1, i)); F_.append(q[::-1] if s else q)
    return mesh_from(name, V, F_, material=material)


def house(n, w, d, h, wall, roof, chimney=True, metal=False, balcony=False, do_bake=True):
    parts = []; trim = "#f0e2c8"; dark = "#3d281c"
    parts.append(box(n + "_base", (w + 0.25, d + 0.25, 1.4), (0, 0, -0.35), material=C("#7d7f86", 0.9), bevel=0.06))
    parts.append(box(n + "_w", (w, d, h), (0, 0, h / 2), material=C(wall, 0.85)))
    rise = w * 0.42
    for y in (-d / 2, d / 2):   # gables
        s = 1 if y > 0 else -1
        g = [(-w / 2, y, h), (w / 2, y, h), (0, y, h + rise)]
        parts.append(mesh_from(n + f"_g{s}", g, [(0, 1, 2) if s < 0 else (2, 1, 0)], material=C(wall, 0.85)))
    rows = max(5, int(h / 0.42))
    for i in range(rows):   # log / siding courses
        z = (i + 0.5) * h / rows; rr = h / rows * 0.5
        if metal:
            continue
        for s in (-1, 1):
            parts.append(cyl(f"{n}_lx{i}{s}", rr, w + 0.5, (0, s * d / 2, z), rot=(0, P / 2, 0), material=C(wall, 0.85), verts=7))
            parts.append(cyl(f"{n}_ly{i}{s}", rr, d + 0.5, (s * w / 2, 0, z), rot=(P / 2, 0, 0), material=C(wall, 0.85), verts=7))
    if metal:
        for i in range(int(w / 0.6) + 1):
            for s in (-1, 1): parts.append(box(f"{n}_rib{i}{s}", (0.12, 0.08, h), (-w / 2 + i * w / int(w / 0.6), s * d / 2, h / 2), material=C(wall, 0.6)))
    yo = -d / 2 - (0.24 if not metal else 0.06)
    parts.append(roof_slab(n + "_r", w, d, h, rise, 0.65, 0.16, C(roof, 0.75)))
    parts.append(roof_slab(n + "_sn", w, d, h + 0.17, rise, 0.55, 0.46, C("#eef4ff", 0.85), 0.35, len(n)))
    for s in (-1, 1):   # barge boards on the front gable
        a = Vector((0, -d / 2 - 0.68, h + rise + 0.08)); b = Vector((s * (w / 2 + 0.65), -d / 2 - 0.68, h - 0.65 * rise / (w / 2) + 0.08))
        parts.append(tube(f"{n}_bb{s}", [a, b], [0.13, 0.13], C(trim, 0.8), 4))
    glow = C("#ffd98a", 0.3, 0, "#ffb44a", 1.6)
    wins = [(-w * 0.29, h * 0.56), (w * 0.29, h * 0.56)]
    for k, (x, z) in enumerate(wins + ([(0, h + rise * 0.38)] if w > 5 else [])):
        ww, hh = (w * 0.19, h * 0.3) if k < 2 else (w * 0.14, rise * 0.32)
        parts.append(box(f"{n}_win{k}", (ww, 0.06, hh), (x, yo if k < 2 else -d / 2 - 0.05, z), material=glow))
        y2 = (yo if k < 2 else -d / 2 - 0.05) - 0.05
        for dx, dz, sx, sz in ((-ww / 2, 0, 0.1, hh + 0.2), (ww / 2, 0, 0.1, hh + 0.2), (0, hh / 2, ww + 0.2, 0.1), (0, -hh / 2, ww + 0.3, 0.13), (0, 0, 0.055, hh), (0, 0, ww, 0.055)):
            parts.append(box(f"{n}_fr{k}{dx}{dz}{sx}", (sx, 0.09, sz), (x + dx, y2, z + dz), material=C(trim, 0.8)))
        if k < 2:
            parts.append(sphere(f"{n}_sill{k}", 1, (x, y2 - 0.05, z - hh / 2 + 0.09), scale=(ww * 0.6, 0.16, 0.09), material=C("#eef4ff", 0.85), seg=10, rings=6))
            for s in (-1, 1): parts.append(box(f"{n}_sh{k}{s}", (ww * 0.38, 0.06, hh + 0.1), (x + s * ww * 0.74, y2 + 0.02, z), material=C(roof, 0.8)))
    parts.append(box(n + "_door", (w * 0.17, 0.12, h * 0.52), (0, yo, h * 0.26), material=C(dark, 0.7), bevel=0.02))
    for dx, sx, z, sz in ((-w * 0.1, 0.11, h * 0.27, h * 0.56), (w * 0.1, 0.11, h * 0.27, h * 0.56), (0, w * 0.22, h * 0.555, 0.13)):
        parts.append(box(f"{n}_df{dx}", (sx, 0.18, sz), (dx, yo - 0.02, z), material=C(trim, 0.8)))
    parts.append(sphere(n + "_lamp", 0.13, (w * 0.15, yo - 0.12, h * 0.55), material=glow, seg=8, rings=6))
    parts.append(box(n + "_step", (w * 0.3, 0.7, 0.24), (0, yo - 0.4, 0.02), material=C("#8a6a4a", 0.85)))
    if balcony:
        parts.append(box(n + "_bal", (w * 0.8, 1.0, 0.14), (0, -d / 2 - 0.5, h * 0.98), material=C("#6b4a30", 0.85)))
        for i in range(9): parts.append(box(f"{n}_bp{i}", (0.08, 0.08, 0.75), (-w * 0.38 + i * w * 0.095, -d / 2 - 0.95, h + 0.38), material=C("#6b4a30", 0.85)))
        parts.append(box(n + "_brl", (w * 0.84, 0.13, 0.11), (0, -d / 2 - 0.95, h + 0.78), material=C(trim, 0.8)))
    if chimney:
        cz = h + rise * 0.55
        parts.append(box(n + "_ch", (0.75, 0.75, 2.2), (w * 0.24, d * 0.15, cz + 0.6), material=C("#84757a", 0.9), bevel=0.05))
        parts.append(box(n + "_cht", (0.95, 0.95, 0.2), (w * 0.24, d * 0.15, cz + 1.75), material=C("#5e5358", 0.9), bevel=0.03))
        parts.append(sphere(n + "_chs", 0.45, (w * 0.24, d * 0.15, cz + 1.86), scale=(1.05, 1.05, 0.45), material=C("#eef4ff", 0.85), seg=10, rings=6))
    ob = join(parts, n); smooth(ob, 40)
    return bake(ob, ao=0.6, ao_dist=1.3, rays=12) if do_bake else ob


def leafy(name, h, bark, cols, seed, spread=1.0, snow=0.42, tris=620):
    """Small winter deciduous tree: forked trunk and one rounded, lumpy crown (light on top, deep colour below)."""
    rng = random.Random(seed); parts = []; tips = []
    r0 = h * 0.03; fork = h * 0.36
    parts.append(tube(name + "_t", [(0, 0, -0.5), (0.05, 0.02, fork * 0.5), (0, 0.06, fork)], [r0 * 1.35, r0, r0 * 0.85], C(bark, 0.85), 7))
    for k in range(4):
        a = k * P / 2 + rng.random() * 0.8; d = Vector((math.cos(a) * 0.62, math.sin(a) * 0.62, 1.0)).normalized(); L = h * (0.30 + 0.12 * rng.random())
        b = Vector((0, 0.06, fork * (0.86 + 0.08 * k))); e = b + d * L
        parts.append(tube(f"{name}_b{k}", [b, b + d * L * 0.5 + Vector((0, 0, 0.1)), e], [r0 * 0.6, r0 * 0.42, r0 * 0.16], C(bark, 0.85), 5)); tips.append(e)
    trunk = join(parts, name + "_w"); smooth(trunk, 60); bake(trunk, ao=0.35, ao_dist=0.8, rays=8, recolor=snowy(0.4, 0.3, 2.0))
    R = h * 0.205 * spread; blobs = [((0, 0, h * 0.80), R * 1.12)]
    for e in tips:
        blobs.append(((e.x * 1.25, e.y * 1.25, e.z + R * 0.10), R * rng.uniform(0.82, 1.02)))
    for k in range(3):
        a = rng.random() * 6.28; blobs.append(((math.cos(a) * R * 1.1, math.sin(a) * R * 1.1, h * (0.60 + 0.08 * k)), R * rng.uniform(0.58, 0.74)))
    crown = fuse([sphere(f"{name}_c{i}", r, c, scale=(1.08, 1.08, 0.82), seg=14, rings=9) for i, (c, r) in enumerate(blobs)], name + "_c", C(cols[0], 0.9), h * 0.022, 1, tris,
                 lambda co, n: h * 0.030 * noise.noise(co * (9.0 / h) + Vector((seed, 0, 0))) + h * 0.014 * noise.noise(co * (24.0 / h)))
    zs = [v.co.z for v in crown.data.vertices]; z0, z1 = min(zs), max(zs); ca, cb, cc = (hexc(c) for c in cols)

    def rec(co, n, c):
        t = (co.z - z0) / (z1 - z0) + 0.22 * noise.noise(co * 1.3)
        base = mix(ca, cb, t * 2) if t < 0.5 else mix(cb, cc, t * 2 - 1)
        return mix(base, SNOW, (n.z - 0.62 + 0.45 * noise.noise(co * 1.9 + Vector((3, seed, 0)))) * 2.6 * (snow / 0.42))
    smooth(crown, 70); bake(crown, ao=0.5, ao_dist=h * 0.12, rays=12, recolor=rec)
    return join([trunk, crown], name)


STYLES = {   # rock lit / rock shade / snow lit / snow shade / forest (None = bare) / how much snow
    "day": ("#8c8a92", "#46557c", "#fffaf0", "#94b0e4", "#33604f", 0.0), "ice": ("#8fa2bc", "#44608e", "#f8fcff", "#8fb4ea", "#3c6670", 0.05),
    "volcano": ("#8a6258", "#3c2c38", "#f6dfd2", "#9a7f94", None, -0.22), "night": ("#4a5a90", "#141c42", "#8fa6e6", "#2f4186", "#121f3e", 0.0),
    "forest": ("#83897f", "#3f5a64", "#fbfaee", "#93b4cc", "#2c5a44", -0.06), "station": ("#838a94", "#465470", "#f2f4f6", "#96a8c4", "#46605c", 0.0),
    "storm": ("#8b9bb2", "#50658a", "#f2f7fb", "#a0b6d2", None, 0.12), "sky": ("#a58cba", "#5a4a90", "#fff0f0", "#b0a0e8", None, 0.05)}


def mountain_range(name, ctr, rad, base_y, seed, sun, haze, theme):
    """Continuous backdrop range around the whole course, painted like a stage set: rock, snow, tree line, sunlight and
    distance haze are all in the vertex colours. The game draws it unlit and without fog, so every renderer shows it alike.
    ctr/base_y in game axes; the foot reaches far below the course so no gap shows beyond the terrain."""
    NS, NR, depth = 260, 17, 640.0
    rl, rs, sl, ss, wood, more = STYLES[theme]
    rl, rs, sl, ss = hexc(rl), hexc(rs), hexc(sl), hexc(ss); wood = hexc(wood) if wood else None
    pit, yaw = math.radians(max(-34.0, sun[0])), math.radians(sun[1])
    L = Vector((math.cos(pit) * math.sin(yaw), math.cos(pit) * math.cos(yaw) * -1.0, -math.sin(pit))).normalized()   # towards the sun, Blender axes
    off = Vector((seed * 7.3, seed * 3.1, 0))

    def hgt(x, y, t):
        q = Vector((x, y, 0)) / 520.0 + off
        warp = Vector((noise.noise(q * 1.3 + Vector((5, 1, 0))), noise.noise(q * 1.3 + Vector((1, 7, 0))), 0)) * 0.35
        r = noise.ridged_multi_fractal(q + warp, 0.95, 2.1, 5, 0.95, 1.9)      # sharp crests, eroded flanks
        big = 0.72 + 0.55 * noise.noise(q * 0.55 + Vector((9, 9, 0)))            # tall massifs and lower passes
        e = min(1.0, max(0.0, t / 0.62)); e = e * e * (3 - 2 * e)
        return e * (60.0 + 185.0 * max(0.0, r) * big)
    V, H = [], []
    for i in range(NR + 1):
        t = i / NR; r = rad + depth * t
        for j in range(NS):
            a = 2 * P * j / NS; x = ctr[0] + math.cos(a) * r; y = -(ctr[1] + math.sin(a) * r)
            h = hgt(x, y, t); H.append(h); V.append((x, y, base_y + h - (420.0 if i == 0 else 0.0)))
    F_ = [(i * NS + j, i * NS + (j + 1) % NS, (i + 1) * NS + (j + 1) % NS, (i + 1) * NS + j) for i in range(NR) for j in range(NS)]
    hz = hexc(haze); top = sorted(H)[int(len(H) * 0.985)]
    cols = []
    for k, (x, y, z) in enumerate(V):
        t = (k // NS) / NR; h = H[k]; e = 9.0
        n = Vector((hgt(x - e, y, t) - hgt(x + e, y, t), hgt(x, y - e, t) - hgt(x, y + e, t), 2 * e)).normalized()
        lit = max(0.0, min(1.0, n.dot(L) * 1.35 + 0.08)); rough = noise.noise(Vector((x, y, 0)) * 0.011 + off) * 0.5 + noise.noise(Vector((x, y, 0)) * 0.03) * 0.3
        hr = h / top
        snow = max(0.0, min(1.0, (n.z - 0.70 + 0.42 * hr + more + rough * 0.34) * 4.0))
        c = mix(mix(rs, rl, lit), mix(ss, sl, lit), snow)
        if wood:
            w = max(0.0, min(1.0, (0.40 - hr + rough * 0.42) * 5.0)); c = mix(c, mix(tuple(q * 0.62 for q in wood), wood, lit), w * 0.88)
        fog = 0.20 + 0.34 * t + 0.62 * max(0.0, 1.0 - hr * 2.4) ** 1.3
        cols.append(mix(c, hz, 1.0 if k < NS else min(1.0, fog)))
    ob = mesh_from(name, V, F_, material=mat("backdrop", (1, 1, 1, 1), 1.0)); smooth(ob, 180)
    ca = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(cols):
        ca.data[i].color = (*(max(0.0, q) ** (1 / 2.2) for q in c[:3]), 1.0)   # sRGB-encoded like every other model
    return ob


def _paint(name, V, F_, cols, sm=50):
    """Mesh whose light is already in its colours (material 'painted': unlit in the game)."""
    ob = mesh_from(name, V, F_, material=mat("painted", (1, 1, 1, 1), 1.0)); smooth(ob, sm)
    ca = ob.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    for i, c in enumerate(cols):
        ca.data[i].color = (*(max(0.0, min(1.0, q)) ** (1 / 2.2) for q in c[:3]), 1.0)
    return ob


def _sun(sun):
    p, y = math.radians(max(-34.0, sun[0])), math.radians(sun[1])
    return Vector((math.cos(p) * math.sin(y), -math.cos(p) * math.cos(y), -math.sin(p))).normalized()


def _lava(V, F_, cols, path, normals, w0, w1, tail=0.0):
    """Stream of lava along `path`: white-hot core, orange rims, slightly raised. `tail` = share of the end that narrows and cools."""
    a0, b0, c0, cold = hexc("#ffe98a"), hexc("#ff8a1e"), hexc("#d8300c"), hexc("#6a2420")
    for k, (p, n) in enumerate(zip(path, normals)):
        e = 0.0 if tail <= 0 else max(0.0, (k / (len(path) - 1) - 1.0 + tail) / tail); a, b, c = mix(a0, b0, e), mix(b0, c0, e), mix(c0, cold, e)
        d = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized(); s = d.cross(n).normalized(); w = w0 + (w1 - w0) * k / (len(path) - 1); w *= (1 + 0.22 * noise.noise(p * 0.21)) * (1.0 - 0.92 * e * e)
        for x, col, up in ((-1, c, 0.15), (-0.5, b, 0.5), (0, a, 0.65), (0.5, b, 0.5), (1, c, 0.15)):
            V.append(tuple(p + s * (x * w) + n * (up * (1.0 - 0.8 * e)))); cols.append(mix(col, b, 0.25 + 0.25 * noise.noise(p * 0.5)))
        if k:
            i = len(V) - 10
            for j in range(4): F_.append((i + j, i + j + 1, i + j + 6, i + j + 5))


def volcano(name, center, base_z, sun, ground, seed=3, H=112.0, R=96.0, r0=15.0, face=0.0):
    """Cone with gullies, warm rock, ash-stained snow on the lower slopes, a glowing crater and lava streams.
    center in Blender axes; `face` = angle that looks at the course (the streams come down there);
    `ground(x, y)` = height of the terrain, which the foot of the cone melts into."""
    L = _sun(sun); NA, NR_ = 104, 22; V, F_, cols = [], [], []; off = Vector((seed * 5.1, seed * 2.3, 0))
    rock_l, rock_s, snow_l, snow_s, hot = hexc("#a87468"), hexc("#3b2731"), hexc("#d9bcb4"), hexc("#8d7488"), hexc("#ff6a1c")

    def hgt(a, r):
        t = max(0.0, (R - r) / (R - r0)); q = Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, r * 0.012)) + off
        gully = noise.ridged_multi_fractal(q, 1.0, 2.0, 3, 1.0, 1.8)
        z = H * (0.30 * t + 0.70 * t ** 1.9) - 7.5 * gully * math.sin(min(1.0, t * 1.15) * P) + 2.2 * noise.noise(Vector((math.cos(a) * r, math.sin(a) * r, 0)) * 0.11)
        return z + (4.0 * noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, 9.0))) if t > 0.9 else 0.0)

    def pt(a, r):
        x, y = center[0] + math.cos(a) * r, center[1] + math.sin(a) * r; t = max(0.0, min(1.0, (R + 6.0 - r) / 34.0)); t = t * t * (3 - 2 * t)
        g = ground(x, y) - 1.5 - 3.0 * (1 - t); return Vector((x, y, g + (max(base_z + hgt(a, r), g) - g) * t))
    nm = lambda a, r: ((pt(a + 0.03, r) - pt(a - 0.03, r)).cross(pt(a, r - 1.5) - pt(a, r + 1.5))).normalized() * 1.0
    up = lambda n: n if n.z > 0 else -n
    streams = [(face + d, w) for d, w in ((-0.62, 2.3), (-0.05, 3.4), (0.42, 2.0), (1.15, 2.4), (-1.5, 2.2))]
    for i in range(NR_ + 1):
        r = R + 14 - (R + 14 - r0) * (i / NR_) ** 0.92
        for j in range(NA):
            a = 2 * P * j / NA; p = pt(a, r); n = up(nm(a, max(r, r0 + 0.5))); V.append((p.x, p.y, p.z - (16.0 if i == 0 else 0.0)))
            t = (p.z - base_z) / H; lit = max(0.0, min(1.0, n.dot(L) * 1.25 + 0.12)); rough = noise.noise(p * 0.09) * 0.5 + noise.noise(p * 0.31) * 0.3
            sn = max(0.0, min(1.0, (n.z - 0.70 + (0.42 - t) * 0.9 + rough * 0.6) * 3.2)); c = mix(mix(rock_s, rock_l, lit), mix(snow_s, snow_l, lit), sn)
            g = 0.0
            for sa, w in streams:
                da = (a - sa + P) % (2 * P) - P; wob = 0.10 * math.sin(r * 0.085 + sa * 5); g = max(g, math.exp(-(((da - wob) * r) / (w * 3.4)) ** 2) * min(1.0, 0.35 + t))
            g = max(g, max(0.0, (t - 0.86) / 0.14) * 0.85); cols.append(mix(c, hot, g * 0.62))
    for i in range(NR_):
        for j in range(NA):
            b = i * NA; F_.append((b + j, b + (j + 1) % NA, b + NA + (j + 1) % NA, b + NA + j))
    last = NR_ * NA; b = len(V)                                     # crater: glowing funnel
    for j in range(NA):
        a = 2 * P * j / NA; V.append((center[0] + math.cos(a) * r0 * 0.55, center[1] + math.sin(a) * r0 * 0.55, base_z + H * 0.93)); cols.append(hexc("#ffb23a"))
    V.append((center[0], center[1], base_z + H * 0.915)); cols.append(hexc("#fff0a0"))
    for j in range(NA):
        F_.append((last + j, last + (j + 1) % NA, b + (j + 1) % NA, b + j)); F_.append((b + j, b + (j + 1) % NA, b + NA))
    for sa, w in streams:
        rs = [r0 - 1.0 + (R * (0.80 if w > 2.2 else 0.55) - r0) * k / 26 for k in range(27)]; an = [sa + 0.10 * math.sin(r * 0.085 + sa * 5) for r in rs]
        _lava(V, F_, cols, [pt(a, max(r, r0 + 0.2)) for a, r in zip(an, rs)], [up(nm(a, max(r, r0 + 1.0))) for a, r in zip(an, rs)], w * 0.55, w, tail=0.30)
    return _paint(name, V, F_, cols, 62)


def lava_cliff(name, origin, yaw, sun, ground, seed=5):
    """Curved rock face with three lava falls into a glowing pool (local +y goes away from the course)."""
    L = _sun(sun); V, F_, cols = [], [], []; ca, sa_ = math.cos(yaw), math.sin(yaw)
    W_ = lambda x, y, z: Vector((origin[0] + x * ca - y * sa_, origin[1] + x * sa_ + y * ca, origin[2] + z))
    NX, NZ = 30, 14; rl, rs, sl = hexc("#8a6260"), hexc("#33232c"), hexc("#f2d8cc")

    def f(u, v):
        x = (u - 0.5) * 34; prof = min(1.0, v / 0.86); top = max(0.0, (v - 0.86) / 0.14)
        q = Vector((x * 0.13, v * 3.0, seed)); d = noise.ridged_multi_fractal(q, 1.0, 2.0, 4, 1.0, 1.8) * 2.6
        return W_(x * (1.0 - 0.10 * prof), 5.0 - 0.018 * x * x + prof * 3.2 - d + top * 11.0, 27.0 * prof * (1.0 - 0.42 * (abs(x) / 17.0) ** 2.2) - 1.5 + 1.2 * noise.noise(q * 2) + top * 1.5)
    falls = (-8.2, 0.3, 7.6)
    for i in range(NZ + 1):
        for j in range(NX + 1):
            u, v = j / NX, i / NZ; p = f(u, v); n = (f(min(1, u + 0.02), v) - f(max(0, u - 0.02), v)).cross(f(u, min(1, v + 0.03)) - f(u, max(0, v - 0.03))).normalized(); V.append(tuple(p))
            lit = max(0.0, min(1.0, n.dot(L) * 1.1 + 0.18)); c = mix(rs, rl, lit); c = mix(c, sl, max(0.0, min(1.0, (n.z - 0.45) * 3.0)))
            x = (u - 0.5) * 34; g = max(math.exp(-((x - q) / 2.7) ** 2) for q in falls) * 0.75 + max(0.0, 0.45 - v) * 0.8; cols.append(mix(c, hexc("#ff6a1c"), min(0.8, g)))
    for i in range(NZ):
        for j in range(NX):
            a = i * (NX + 1) + j; F_.append((a, a + 1, a + NX + 2, a + NX + 1))
    for q in falls:
        path = []; nn = []
        for k in range(17):
            v = 0.93 - 0.90 * k / 16; u = q / 34 + 0.5; p = f(u, v); path.append(p); m = (f(u + 0.02, v) - f(u - 0.02, v)).cross(f(u, min(1, v + 0.03)) - f(u, max(0, v - 0.03))).normalized(); nn.append((m + Vector((0, 0, 0.1))).normalized())
        _lava(V, F_, cols, path, nn, 1.1, 1.9)
    # pool: a fan of lava that hugs the slope in front of the falls and breaks into tongues downhill
    def G(x, y, h):
        q = W_(x, y, 0.0); return (q.x, q.y, ground(q.x, q.y) + h)
    b = len(V); V.append(G(0, -2.0, 0.5)); cols.append(hexc("#ffe07a")); K = 44
    for k in range(K):
        a = 2 * P * k / K; dn = max(0.0, -math.sin(a)); r = 1 + 0.16 * noise.noise(Vector((math.cos(a) * 2.6, math.sin(a) * 2.6, 1))) + dn * (0.55 + 0.75 * noise.noise(Vector((math.cos(a) * 5.0, 3.0, 2))))
        for s, h, c in ((0.55, 0.5, "#ffa62e"), (0.86, 0.42, "#ee4e10"), (1.0, 0.22, "#8c2414"), (1.10, -0.4, "#4a2a2c")): V.append(G(math.cos(a) * 12.0 * s * r, -2.0 + math.sin(a) * 6.5 * s * r, h)); cols.append(hexc(c))
    for k in range(K):
        m = b + 1 + k * 4; n = b + 1 + (k + 1) % K * 4; F_ += [(b, m, n)] + [(m + i, m + i + 1, n + i + 1, n + i) for i in range(3)]
    return _paint(name, V, F_, cols, 45)
