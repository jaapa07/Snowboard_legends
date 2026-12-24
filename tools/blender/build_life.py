"""Builds life.glb: spectators, inflatable arches, banners, flags, bunting, animals and balloons.
Everything moves in the vertex shaders (assets/shaders/crowd|cloth|critter.gdshader), so nothing here has a skeleton.
Per-vertex data for the shaders:
  UV.x  = how much the vertex follows the arm / leg / wing / wind      UV.y  = part*0.1 (1 jacket, 2 accent, 3 skin)
  UV2.x = variant*0.1 (1-3 headgear, 4-6 hand props: only one of each is shown per instance)   UV2.y = 1 on camera flashes
Run: tools/blenv/bin/python tools/blender/build_life.py"""
import os, sys, math, random
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector
from lib import *
from sculpt import bake, tube
from build_props import bake_origins
P = math.pi
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
W = "#ffffff"


def C(h, r=0.85, m=0.0):
    return mat("L_" + h.strip("#"), hexc(h), r, m)


def tag(ob, w=0.0, part=0, var=0, flash=0.0):
    """Shader data of one part (glTF flips V, hence the 1 - x)."""
    me = ob.data
    apply_transform(ob)
    a = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); b = me.uv_layers.get("UV2") or me.uv_layers.new(name="UV2")
    for li, lp in enumerate(me.loops):
        co = me.vertices[lp.vertex_index].co
        a.data[li].uv = ((w(co) if callable(w) else w), 1.0 - part * 0.1)
        b.data[li].uv = (var * 0.1, 1.0 - flash)
    return ob


def fan():
    """One spectator with every hat and hand prop; the shader keeps one of each. Faces -Y (the piste). Feet at 0."""
    o = []
    for x in (-0.13, 0.13):
        o.append(tag(cyl(f"leg{x}", 0.115, 0.52, (x, 0, 0.36), material=C("#2c3350"), verts=5, r2=0.13, cap=False)))
        o.append(tag(box(f"boot{x}", (0.20, 0.32, 0.16), (x, -0.04, 0.08), material=C("#23242c"))))
    o.append(tag(sphere("body", 0.36, (0, 0, 0.88), scale=(0.94, 0.80, 1.12), material=C(W), seg=8, rings=5), part=1))
    o.append(tag(cyl("hem", 0.31, 0.10, (0, 0, 0.60), material=C("#d8dce8"), verts=8, cap=False), part=1))
    o.append(tag(cyl("zip", 0.022, 0.52, (0, -0.292, 0.90), rot=(0.02, 0, 0), material=C("#f6f8ff"), verts=3, cap=False)))
    o.append(tag(torus("scarf", 0.20, 0.080, (0, -0.01, 1.21), material=C(W), seg=7, cseg=3), part=2))
    o.append(tag(sphere("head", 0.30, (0, -0.01, 1.50), scale=(1.0, 0.95, 0.98), material=C(W), seg=9, rings=6), part=3))
    for x in (-0.11, 0.11):
        o.append(tag(sphere(f"eye{x}", 0.040, (x, -0.283, 1.50), scale=(0.8, 0.5, 1.25), material=C("#1b1a24"), seg=5, rings=3)))
    o.append(tag(sphere("mouth", 0.075, (0, -0.272, 1.375), scale=(1.0, 0.35, 0.62), material=C("#7a2230"), seg=6, rings=3)))
    # headgear
    dome = lambda n, r, z, m, var, part, s=(1.02, 1.0, 0.86): tag(cut_low(sphere(n, r, (0, 0.01, z), scale=s, material=m, seg=9, rings=6), z - 0.02), part=part, var=var)
    o.append(dome("beanie", 0.325, 1.56, C(W), 1, 2)); o.append(tag(cyl("brim", 0.338, 0.10, (0, 0.01, 1.57), material=C("#f4f6ff"), verts=9, cap=False), var=1))
    o.append(tag(sphere("pom", 0.105, (0, 0.01, 1.89), material=C("#f8faff"), seg=5, rings=4), var=1))
    o.append(dome("ushanka", 0.34, 1.55, C("#7a5436"), 2, 0)); o.append(tag(box("visor", (0.44, 0.10, 0.19), (0, -0.27, 1.69), rot=(-0.25, 0, 0), material=C("#a97b50")), var=2))
    for x in (-0.31, 0.31):
        o.append(tag(box(f"flap{x}", (0.09, 0.20, 0.30), (x, 0.0, 1.43), material=C("#a97b50")), var=2))
    o.append(dome("hair", 0.335, 1.54, C("#4a2f22"), 3, 0, (1.02, 1.02, 0.92))); o.append(tag(cyl("band", 0.322, 0.11, (0, 0.005, 1.61), material=C(W), verts=9, cap=False), part=2, var=3))
    o.append(tag(sphere("bun", 0.15, (0, 0.18, 1.83), material=C("#4a2f22"), seg=5, rings=4), var=3))
    # arms: weight grows from the shoulder to the hand
    for sx in (-1, 1):
        sh = Vector((0.27 * sx, 0, 1.08)); el = Vector((0.47 * sx, -0.10, 1.22)); ha = Vector((0.50 * sx, -0.16, 1.58))
        wt = lambda co, sh=sh: min(1.0, max(0.0, (co - sh).length / 0.55))
        o.append(tag(tube(f"arm{sx}", [sh, el, ha], [0.12, 0.11, 0.095], C(W), 5), wt, part=1))
        o.append(tag(sphere(f"hand{sx}", 0.105, tuple(ha + Vector((0, 0, 0.07))), material=C("#2b2f45"), seg=5, rings=4), 1.0))
    # hand props: flag, foam hand, phone with flash
    o.append(tag(cyl("pole", 0.018, 1.15, (0.50, -0.16, 2.10), material=C("#cfd4e0"), verts=3, cap=False), 1.0, var=4))
    for f in (0, 1):
        v = [(0.51, -0.16, 2.66), (0.51, -0.16, 2.18), (0.92, -0.16, 2.24), (0.92, -0.16, 2.60)]
        o.append(tag(mesh_from(f"cloth{f}", v, [(0, 1, 2, 3) if f else (3, 2, 1, 0)], material=C(W)), lambda co: 1.0 + (co.x - 0.51) * 1.2, part=2, var=4))
    o.append(tag(box("foam", (0.26, 0.12, 0.30), (-0.50, -0.16, 1.80), material=C(W)), 1.0, part=2, var=5))
    o.append(tag(box("foamf", (0.11, 0.11, 0.30), (-0.50, -0.16, 2.06), material=C(W)), 1.0, part=2, var=5))
    o.append(tag(box("phone", (0.13, 0.03, 0.22), (0.50, -0.20, 1.80), material=C("#20222c")), 1.0, var=6))
    o.append(tag(mesh_from("flash", [(0.38, -0.24, 1.76), (0.62, -0.24, 1.76), (0.62, -0.24, 2.0), (0.38, -0.24, 2.0)], [(0, 1, 2, 3)], material=C(W)), 1.0, var=6, flash=1.0))
    return finish(o, "fan", 0.30)


def cut_low(ob, z):
    import bmesh
    apply_transform(ob)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True)
    bm.to_mesh(ob.data); bm.free()
    return ob


def finish(parts, name, ao_dist=0.4, ao=0.5, sm=60):
    for q in parts:
        smooth(q, sm)
    ob = join(parts, name); bake(ob, ao=ao, ao_dist=ao_dist, rays=12)
    return ob


def penguin():
    o = [tag(sphere("pb", 0.36, (0, 0, 0.50), scale=(0.92, 0.88, 1.30), material=C("#232b45"), seg=9, rings=6)),
         tag(sphere("pw", 0.32, (0, -0.075, 0.46), scale=(0.84, 0.84, 1.20), material=C("#f6f9ff"), seg=8, rings=5)),
         tag(sphere("ph", 0.255, (0, -0.02, 1.02), material=C("#232b45"), seg=8, rings=6)),
         tag(sphere("pf", 0.20, (0, -0.085, 1.00), scale=(1.0, 0.92, 0.88), material=C("#f6f9ff"), seg=7, rings=5)),
         tag(cyl("pk", 0.062, 0.17, (0, -0.33, 0.99), rot=(P / 2, 0, 0), material=C("#ff9d2a"), verts=5, r2=0.0)),
         tag(torus("ps", 0.20, 0.065, (0, 0, 0.83), material=C(W), seg=7, cseg=3), part=2)]
    for x in (-1, 1):
        o.append(tag(sphere(f"pe{x}", 0.034, (0.085 * x, -0.262, 1.07), material=C("#14141c"), seg=4, rings=3)))
        o.append(tag(sphere(f"pt{x}", 0.12, (0.15 * x, -0.12, 0.05), scale=(1, 1.4, 0.45), material=C("#ff9d2a"), seg=5, rings=3)))
        o.append(tag(sphere(f"pa{x}", 0.21, (0.40 * x, 0, 0.62), scale=(0.28, 0.62, 1.25), rot=(0, -0.45 * x, 0), material=C("#1c2338"), seg=5, rings=4), lambda co: min(1.0, max(0.0, (abs(co.x) - 0.30) / 0.25))))
    return finish(o, "penguin", 0.3)


def yeti():
    o = []; fur, fur2 = C("#e9f3ff"), C("#c6dcf6")
    for x in (-0.42, 0.42):
        o.append(tag(sphere(f"yl{x}", 0.42, (x, 0, 0.42), scale=(0.95, 1.05, 1.1), material=fur2, seg=9, rings=7)))
        o.append(tag(sphere(f"yt{x}", 0.32, (x, -0.24, 0.12), scale=(1.1, 1.3, 0.45), material=C("#7f9fd0"), seg=8, rings=5)))
    o.append(tag(sphere("yb", 1.05, (0, 0, 1.55), scale=(0.98, 0.84, 1.05), material=fur, seg=13, rings=10)))
    o.append(tag(sphere("ybl", 0.70, (0, -0.36, 1.40), scale=(0.95, 0.80, 1.05), material=C("#f8fcff"), seg=11, rings=8)))
    o.append(tag(sphere("yh", 0.72, (0, -0.08, 2.78), scale=(1.05, 0.95, 0.95), material=fur, seg=12, rings=9)))
    o.append(tag(sphere("yf", 0.50, (0, -0.40, 2.70), scale=(1.05, 0.72, 0.82), material=C("#8fb4e6"), seg=11, rings=8)))
    for x in (-1, 1):
        o.append(tag(sphere(f"ye{x}", 0.115, (0.20 * x, -0.72, 2.84), scale=(0.85, 0.5, 1.2), material=C("#fafdff"), seg=8, rings=6)))
        o.append(tag(sphere(f"yp{x}", 0.062, (0.19 * x, -0.775, 2.83), scale=(0.85, 0.5, 1.2), material=C("#1c2036"), seg=6, rings=5)))
        o.append(tag(cyl(f"yhn{x}", 0.13, 0.42, (0.46 * x, 0.0, 3.42), rot=(0, 0.45 * x, 0), material=C("#6a7690"), verts=7, r2=0.0)))
        o.append(tag(sphere(f"ybw{x}", 0.17, (0.21 * x, -0.70, 3.03), scale=(1.2, 0.4, 0.38), rot=(0, -0.2 * x, 0), material=fur, seg=7, rings=4)))
        sh = Vector((0.86 * x, -0.05, 2.05)); el = Vector((1.36 * x, -0.2, 2.25)); ha = Vector((1.48 * x, -0.3, 3.0))
        wt = lambda co, sh=sh: min(1.0, max(0.0, (co - sh).length / 1.1))
        o.append(tag(tube(f"ya{x}", [sh, el, ha], [0.34, 0.30, 0.28], fur2, 8), wt))
        o.append(tag(sphere(f"yhd{x}", 0.32, tuple(ha + Vector((0, 0, 0.2))), material=C("#7f9fd0"), seg=8, rings=6), 1.0))
    o.append(tag(sphere("ym", 0.20, (0, -0.755, 2.52), scale=(1.25, 0.35, 0.72), material=C("#5a1f38"), seg=8, rings=5)))
    for x in (-0.12, 0.12):
        o.append(tag(cyl(f"yth{x}", 0.045, 0.12, (x, -0.80, 2.60), rot=(P, 0, 0), material=C("#ffffff"), verts=4, r2=0.0)))
    o.append(tag(torus("ysc", 0.56, 0.17, (0, -0.08, 2.22), material=C("#e8483a"), seg=14, cseg=6)))
    o.append(tag(box("ysc2", (0.28, 0.10, 0.75), (0.30, -0.80, 1.90), rot=(-0.15, 0.1, 0), material=C("#c93428"), bevel=0.04, segs=1)))
    return finish(o, "yeti", 0.7, 0.55)


def deer():
    """Weights: + front legs, - hind legs (they swing against each other); body and head stay with the bounce."""
    o = []; coat, dark, light = C("#a8683a"), C("#5b3a26"), C("#f2dcc0")
    o.append(tag(sphere("db", 0.40, (0, 0, 1.08), scale=(0.78, 1.75, 0.86), material=coat, seg=10, rings=8)))
    o.append(tag(sphere("dbl", 0.33, (0, 0.02, 0.96), scale=(0.72, 1.70, 0.78), material=light, seg=9, rings=6)))
    o.append(tag(tube("dn", [(0, -0.52, 1.20), (0, -0.78, 1.52), (0, -0.90, 1.80)], [0.22, 0.155, 0.13], coat, 7)))
    o.append(tag(sphere("dh", 0.19, (0, -1.02, 1.86), scale=(0.86, 1.30, 0.86), rot=(0.25, 0, 0), material=coat, seg=9, rings=6)))
    o.append(tag(sphere("dz", 0.105, (0, -1.24, 1.79), scale=(1, 1.1, 0.85), material=light, seg=7, rings=5)))
    o.append(tag(sphere("dns", 0.045, (0, -1.345, 1.82), material=C("#241a18"), seg=5, rings=4)))
    o.append(tag(sphere("dt", 0.12, (0, 0.72, 1.22), scale=(0.8, 0.8, 1.2), material=light, seg=6, rings=5)))
    for x in (-1, 1):
        o.append(tag(sphere(f"de{x}", 0.032, (0.145 * x, -1.09, 1.92), material=C("#17131a"), seg=5, rings=4)))
        o.append(tag(sphere(f"dear{x}", 0.10, (0.24 * x, -0.90, 1.98), scale=(1.5, 0.5, 0.7), rot=(0, -0.4 * x, 0), material=coat, seg=6, rings=4)))
        a = Vector((0.09 * x, -0.92, 2.02)); b = a + Vector((0.20 * x, 0.12, 0.30)); c = b + Vector((0.10 * x, 0.02, 0.34))
        o.append(tag(tube(f"dan{x}", [a, b, c], [0.035, 0.028, 0.012], dark, 4)))
        for t, d in ((0.45, Vector((-0.02 * x, -0.20, 0.16))), (0.9, Vector((0.16 * x, -0.08, 0.14)))):
            q = a.lerp(b, t) if t < 0.6 else b; o.append(tag(tube(f"dat{x}{t}", [q, q + d], [0.024, 0.008], dark, 4)))
        for y, sg in ((-0.44, 1.0), (0.48, -1.0)):
            top = Vector((0.17 * x, y, 0.95)); wt = lambda co, sg=sg: sg * min(1.0, max(0.0, (0.98 - co.z) / 0.95))
            o.append(tag(tube(f"dl{x}{y}", [top, top + Vector((0, 0.03 * sg, -0.45)), (0.17 * x, y - 0.02, 0.08)], [0.115, 0.062, 0.05], coat, 6), wt))
            o.append(tag(cyl(f"dho{x}{y}", 0.062, 0.12, (0.17 * x, y - 0.03, 0.06), material=dark, verts=6, r2=0.045), sg))
    return finish(o, "deer", 0.4)


def crow():
    o = [tag(sphere("cb", 0.16, (0, 0, 0.20), scale=(0.8, 1.5, 0.85), material=C("#23232e"), seg=7, rings=5)),
         tag(sphere("ch", 0.105, (0, -0.23, 0.32), material=C("#2b2b38"), seg=6, rings=5)),
         tag(cyl("ck", 0.035, 0.13, (0, -0.37, 0.31), rot=(P / 2, 0, 0), material=C("#e0a53a"), verts=4, r2=0.0)),
         tag(mesh_from("ct", [(-0.05, 0.2, 0.22), (0.05, 0.2, 0.22), (0.10, 0.46, 0.18), (-0.10, 0.46, 0.18)], [(0, 1, 2, 3), (3, 2, 1, 0)], material=C("#1b1b24")))]
    for x in (-1, 1):
        v = [(0.08 * x, -0.13, 0.27), (0.08 * x, 0.15, 0.25), (0.40 * x, -0.12, 0.29), (0.40 * x, 0.16, 0.26), (0.72 * x, 0.02, 0.27), (0.62 * x, 0.18, 0.25)]
        o.append(tag(mesh_from(f"cw{x}", v, [(0, 2, 3, 1), (1, 3, 2, 0), (2, 4, 5, 3), (3, 5, 4, 2)], material=C("#30303f")), lambda co: abs(co.x) / 0.72 * (1 if co.x > 0 else 1)))
    return finish(o, "crow", 0.2, 0.25, 20)


def balloon(name, cols):
    o = []; seg = 16; prof = [(0.10, 0.0), (0.42, 0.55), (0.98, 1.55), (1.72, 2.7), (2.42, 4.0), (2.80, 5.3), (2.72, 6.5), (2.18, 7.5), (1.25, 8.15), (0.0, 8.35)]
    for k in range(seg):
        a0, a1 = 2 * P * k / seg, 2 * P * (k + 1) / seg; v, f = [], []
        for r, z in prof:
            v += [(math.cos(a0) * r, math.sin(a0) * r, z), (math.cos((a0 + a1) / 2) * r * 1.035, math.sin((a0 + a1) / 2) * r * 1.035, z), (math.cos(a1) * r, math.sin(a1) * r, z)]
        for i in range(len(prof) - 1):
            b = i * 3; f += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4)]
        o.append(tag(mesh_from(f"{name}{k}", v, f, material=C(cols[k % len(cols)]))))
    o.append(tag(cyl(name + "bk", 0.62, 0.85, (0, 0, -1.9), material=C("#8a5a34"), verts=8, r2=0.70)))
    o.append(tag(torus(name + "rm", 0.70, 0.07, (0, 0, -1.47), material=C("#5c3a22"), seg=8, cseg=4)))
    for k in range(4):
        a = P / 4 + k * P / 2; o.append(tag(tube(f"{name}r{k}", [(math.cos(a) * 0.62, math.sin(a) * 0.62, -1.5), (math.cos(a) * 0.30, math.sin(a) * 0.30, 0.25)], [0.025, 0.025], C("#3a3a44"), 3)))
    return finish(o, name, 1.5, 0.35, 70)


def arch(name, bands, checker=False):
    """Inflatable arch over the piste: fat air tubes with pinched seams, and a board for the atlas text on both sides."""
    X, H, R = 9.6, 6.6, 0.82; path = []
    for k in range(7): path.append(Vector((-X, 0, H * 0.62 * k / 6)))
    for k in range(1, 7):
        a = P / 2 * k / 6; path.append(Vector((-X + 2.6 * (1 - math.cos(a)), 0, H * 0.62 + 2.6 * math.sin(a))))
    top = path[-1].z
    for k in range(1, 9): path.append(Vector((-X + 2.6 + (2 * X - 5.2) * k / 8, 0, top)))
    left = path[:13]; path += [Vector((-q.x, 0, q.z)) for q in reversed(left[:-1])]
    o = []; n = 9
    for i in range(len(path) - 1):
        a, b = path[i], path[i + 1]; d0 = ((b - path[i - 1]) if i else b - a).normalized(); d1 = ((path[i + 2] - a) if i + 2 < len(path) else b - a).normalized(); v, f = [], []
        for t, d in ((0.0, d0), (0.22, d0), (0.78, d1), (1.0, d1)):
            c = a.lerp(b, t); u = Vector((0, 1, 0)); w = d.cross(u).normalized(); r = R * (0.84 if t in (0.0, 1.0) else 1.02)
            v += [tuple(c + (u * math.cos(2 * P * k / n) + w * math.sin(2 * P * k / n)) * r) for k in range(n)]
        for ring in range(3):
            for k in range(n): f.append((ring * n + k, ring * n + (k + 1) % n, (ring + 1) * n + (k + 1) % n, (ring + 1) * n + k))
        if checker:
            me = mesh_from(f"{name}{i}", v, f, mats=[C("#f7f9ff"), C("#20222e")], face_mats=[((q % n) // 3 + i) % 2 for q in range(len(f))])
        else:
            me = mesh_from(f"{name}{i}", v, f, material=C(bands[i % len(bands)]))
        o.append(tag(me))
    ob = finish(o, name, 0.9, 0.35, 80)
    hw, z0, z1 = 5.6, top - 1.15, top + 1.65
    boards = []
    for y, flip in ((-R - 0.12, False), (R + 0.12, True)):
        v = [(-hw, y, z0), (hw, y, z0), (hw, y, z1), (-hw, y, z1)]
        uv = [(0, 1 - 0.125), (0.5, 1 - 0.125), (0.5, 1), (0, 1)]
        q = mesh_from(f"{name}_t{flip}", v, [(0, 1, 2, 3)] if not flip else [(1, 0, 3, 2)], material=mat("life_atlas", (1, 1, 1), 0.7)); me = q.data
        ul = me.uv_layers.new(name="UVMap"); me.uv_layers.new(name="UV2")
        order = (0, 1, 2, 3)   # reading direction is the same from both sides
        for li in range(4): ul.data[li].uv = uv[order[li]]
        boards.append(q)
    return join([ob] + boards, name)


def board():
    """Advertising board, 4.4 x 1.1 m, on two feet. The text cell is chosen per instance."""
    o = [tag(box("bf1", (0.10, 0.55, 0.10), (-1.7, 0.05, 0.05), material=C("#6a7080"))), tag(box("bf2", (0.10, 0.55, 0.10), (1.7, 0.05, 0.05), material=C("#6a7080"))),
         tag(box("bb", (4.44, 0.07, 1.14), (0, 0.045, 0.72), material=C("#e8ecf6")))]
    ob = finish(o, "board", 0.3, 0.3)
    q = mesh_from("bq", [(-2.2, 0, 0.17), (2.2, 0, 0.17), (2.2, 0, 1.27), (-2.2, 0, 1.27)], [(0, 1, 2, 3)], material=mat("life_atlas", (1, 1, 1), 0.7))
    ul = q.data.uv_layers.new(name="UVMap"); q.data.uv_layers.new(name="UV2")
    for li, uv in enumerate([(0, 0.875), (0.5, 0.875), (0.5, 1), (0, 1)]): ul.data[li].uv = uv
    return join([ob, q], "board")


def feather():
    """Feather flag 4.4 m tall; UV.x = freedom in the wind, part 1 = cloth (tinted per instance)."""
    o = [tag(tube("fp", [(0, 0, 0), (0, 0, 2.6), (0.10, 0, 3.8), (0.50, 0, 4.4)], [0.035, 0.03, 0.022, 0.012], C("#dfe4ee"), 5), lambda co: max(0.0, (co.z - 2.0) / 9))]
    edge = [(0.02, 0.75, 0.62), (0.02, 1.5, 0.78), (0.02, 2.3, 0.86), (0.04, 3.1, 0.86), (0.10, 3.75, 0.74), (0.30, 4.22, 0.36), (0.50, 4.4, 0.03)]
    v, f = [], []
    for x, z, w in edge: v += [(x, 0, z), (x + w * 0.5, 0, z), (x + w, 0, z - 0.02)]
    for i in range(len(edge) - 1):
        b = i * 3; f += [(b, b + 1, b + 4, b + 3), (b + 1, b + 2, b + 5, b + 4)]
    for s in (0, 1):
        o.append(tag(mesh_from(f"fc{s}", v, f if s else [tuple(reversed(q)) for q in f], material=C(W)), lambda co: 0.12 + max(0.0, co.x) * 0.9, part=1))
        stripe = [(0.02 + 0.001, 0, 1.15), (0.80, 0, 1.15), (0.83, 0, 1.45), (0.02, 0, 1.45)]
        y = -0.012 if s else 0.012; o.append(tag(mesh_from(f"fs{s}", [(a, y, c) for a, _b, c in stripe], [(0, 1, 2, 3) if s else (3, 2, 1, 0)], material=C("#ffffff")), lambda co: 0.12 + max(0.0, co.x) * 0.9))
    return finish(o, "feather", 0.2, 0.15, 30)


def bunting():
    """20 m of pennants between two poles, hanging in a curve over the piste."""
    o = []; X = 10.0; cols = ["#ff4d4d", "#ffd23a", "#2fb7ff", "#ffffff", "#46d17a", "#ff8a2a"]
    for x in (-X, X):
        o.append(tag(cyl(f"bp{x}", 0.08, 8.2, (x, 0, 4.1), material=C("#e8ecf6"), verts=6)))
        o.append(tag(sphere(f"bs{x}", 0.16, (x, 0, 8.25), material=C("#ffd23a"), seg=7, rings=5)))
    hy = lambda x: 8.0 - 1.5 * (1 - (x / X) ** 2)
    n = 26; pts = [(-X + 2 * X * k / n, 0, hy(-X + 2 * X * k / n)) for k in range(n + 1)]
    fr = lambda co: max(0.0, 1 - (co.x / X) ** 2)
    o.append(tag(tube("brope", pts, [0.02] * (n + 1), C("#3a3f50"), 3), lambda co: 0.35 * fr(co)))
    for k in range(n):
        x0, x1 = pts[k][0] + 0.06, pts[k + 1][0] - 0.06; m = (x0 + x1) / 2; v = [(x0, 0, hy(x0)), (x1, 0, hy(x1)), (m, 0, hy(m) - 0.78)]
        o.append(tag(mesh_from(f"bt{k}", v, [(2, 1, 0), (0, 1, 2)], material=C(cols[k % 6])), lambda co: 0.35 * fr(co) + max(0.0, hy(co.x) - co.z) * 0.9))
    return finish(o, "bunting", 0.2, 0.0, 30)


if __name__ == "__main__":
    reset()
    objs = [fan(), penguin(), yeti(), deer(), crow(), balloon("balloon_a", ["#ff4f4f", "#ff4f4f", "#ffffff", "#ffd03a"]), balloon("balloon_b", ["#2f8fff", "#2f8fff", "#8fe0ff", "#ffffff"]),
            arch("arch_start", ["#ff6a1f", "#ff6a1f", "#ffffff"]), arch("arch_finish", [], True), board(), feather(), bunting()]
    bake_origins()
    for o in objs: print("LIFE", o.name, tri_count([o]))
    save_blend(os.path.join(ROOT, "source_art", "blend", "life.blend"))
    export_glb(os.path.join(ROOT, "assets", "models", "props", "life.glb"))
