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
    o = sphere(name, 1.0, (0, 0, 0), scale=sc, material=C(col, 0.9), seg=16, rings=11); apply_transform(o)
    rng = random.Random(seed)
    planes = []
    for _ in range(11):   # carve flat facets
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 1))).normalized(); planes.append((d, rng.uniform(0.70, 0.9)))
    for v in o.data.vertices:
        q = Vector((v.co.x / sc[0], v.co.y / sc[1], v.co.z / sc[2]))
        for d, k in planes:
            e = q.dot(d) - k
            if e > 0: q -= d * e
        q *= 1 + 0.10 * noise.noise(q * 2.7 + Vector((seed, 0, 0)))
        v.co = Vector((q.x * sc[0], q.y * sc[1], q.z * sc[2] + sc[2] * 0.42))
    o.data.update(); smooth(o, 28)
    return bake(o, ao=0.0, recolor=snowy(snow, 0.18, 0.9), gradient=lambda co, n, c: 0.78 + 0.25 * max(0, min(1, co.z / (sc[2] * 1.3))))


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


def mountain_ring(name, centers, seed):
    """All backdrop peaks in one mesh: ridged cones, rock on steep faces, snow above."""
    V, FS, CO = [], [], []
    NS, NR = 40, 12
    for k, (x, y, zb, rb, hgt) in enumerate(centers):
        o = len(V); sd = Vector((k * 11.3 + seed, k * 3.7, 0))
        for i in range(NR + 1):
            t = i / NR
            for j in range(NS):
                a = 2 * P * j / NS; d = Vector((math.cos(a), math.sin(a), 0))
                rid = 1 - min(1, abs(noise.noise(d * 1.9 + sd + Vector((0, 0, t * 0.35)))) * 3.2) * 2
                rid2 = 1 - min(1, abs(noise.noise(d * 4.4 + sd * 1.7 + Vector((0, 0, t * 1.5)))) * 3.2) * 2
                r = rb * (1 - t) ** 1.02 * (0.80 + 0.30 * rid + 0.15 * rid2) + rb * 0.012 * (1 - t)
                lean = Vector((noise.noise(sd + Vector((5, 0, 0))), noise.noise(sd + Vector((0, 5, 0))), 0)) * rb * 0.9 * t
                z = hgt * t + hgt * 0.10 * (rid + 0.6 * rid2) * (1 - t) * min(1, t * 4)
                V.append((x + d.x * r + lean.x, y + d.y * r + lean.y, zb + z)); CO.append((t, rid, rid2))
        for i in range(NR):
            for j in range(NS):
                a, b = o + i * NS + j, o + i * NS + (j + 1) % NS; FS.append((a, b, b + NS, a + NS))
    ob = mesh_from(name, V, FS, material=C("#ffffff")); smooth(ob, 180)
    rockc, rock2, sh = hexc("#64759a"), hexc("#3f4d6c"), hexc("#c3d3ee")
    look = {tuple(ob.data.vertices[i].co): CO[i] for i in range(len(V))}   # exact float32 keys

    def rec(co, n, c):
        t, rid, rid2 = look.get(tuple(co), (0.5, 0, 0))
        snow = (t * 0.40 - 0.10 + (n.z - 0.70) * 3.4 - rid * 0.16 + rid2 * 0.06) * 3.2
        return mix(mix(rock2, rockc, 0.5 + rid * 0.35 + rid2 * 0.3), mix(sh, SNOW, n.z * 1.6), snow)
    return bake(ob, ao=0.0, recolor=rec, prefix="vcm")
