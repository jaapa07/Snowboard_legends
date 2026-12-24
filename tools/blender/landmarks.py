"""The landmarks of the courses. Local axes: +x = right of the course, -y = towards the riders who come down, +z = up.
Every builder gets a Ctx: at() places a part, g(x, y) is the height of the snow there, spin()/bob() make a separate
node that scripts/race/track_life.gd keeps turning or floating. Colours only: contact shading and snow come from sculpt.bake."""
import math
import random
from mathutils import Vector, noise, Matrix
from lib import *
from sculpt import tube
import nature as N
from nature import C, roof_slab

P = math.pi
WOOD, WOOD2, DARKW = "#a9774a", "#8a5c38", "#5a3d2a"
STONE, STONE2, TRIM, SNOWC = "#8f939f", "#757a87", "#f0e2c8", "#eef4ff"


class Ctx:
    def __init__(s, co, kind, origin, yaw, half, side):
        s.co, s.kind, s.o, s.yaw, s.half, s.side = co, kind, Vector(origin), yaw, half, side
        s.parts, s.nodes, s.moves = [], [], []; s.rng = random.Random(kind)

    def at(s, ob, x=0.0, y=0.0, z=0.0, rot=None):
        if rot is not None: ob.rotation_euler = rot
        ob.location = Vector(ob.location) + Vector((x, y, z)); s.parts.append(ob); return ob

    def world(s, x, y):
        c, k = math.cos(s.yaw), math.sin(s.yaw); return s.o.x + x * c - y * k, s.o.y + x * k + y * c

    def g(s, x, y):
        X, Y = s.world(x, y); return s.co.ground(X, -Y) - s.o.z

    def _node(s, parts, hub, name, angle):
        for p in parts: apply_transform(p)
        ob = join(parts, name); smooth(ob, angle); X, Y = s.world(hub[0], hub[1])
        ob.location = (X, Y, s.o.z + hub[2]); ob.rotation_euler = (0, 0, s.yaw); s.nodes.append(ob)

    def spin(s, parts, hub, speed):
        """parts are modelled around their hub; the axle is the local y axis."""
        n = f"spin_{s.kind}_{len(s.moves)}"; s._node(parts, hub, n, 35); s.moves.append(dict(node=n, spin=speed))

    def bob(s, parts, at, amp, speed):
        n = f"bob_{s.kind}_{len(s.moves)}"; s._node(parts, at, n, 45); s.moves.append(dict(node=n, bob=amp, speed=speed))


def _rough(ob, amp, scale, seed=0.0):
    """Organic relief along the normals."""
    me = ob.data; me.update(); off = Vector((seed * 3.7, seed, 0))
    d = [v.normal * (amp * (noise.noise(v.co * scale + off) + 0.45 * noise.noise(v.co * scale * 2.7 + off))) for v in me.vertices]
    for v, q in zip(me.vertices, d): v.co += q
    me.update(); return ob


def _skirt(c, w, d, col=STONE2, deep=7.0, up=0.35):
    c.at(box("skirt", (w, d, deep + up), material=C(col, 0.9), bevel=0.08), 0, 0, (up - deep) / 2)


def _arch(c, name, h, thick, mat_, verts=9, n=18, amp=0.5, sc=0.35, out=1.6):
    """Free-form arch over the course; returns its centre line."""
    H = c.half + out; pts = []; rad = []
    for k in range(n + 1):
        a = P - P * k / n; x = math.cos(a) * H; z = math.sin(a) ** 0.8 * h if 0 < k < n else 0.0
        t = min(1.0, math.sin(a) * 1.7); z = z if t > 0.02 else c.g(x, 0) - 3.0
        pts.append(Vector((x, 0, z))); rad.append(thick * (1.55 - 0.62 * t))
    c.at(_rough(tube(name, pts, rad, mat_, verts), amp, sc, len(name))); return pts, rad


def _icicles(c, pts, rad, n, col="#d6f4ff", lo=0.18, hi=0.82, big=2.4):
    for k in range(n):
        t = lo + (hi - lo) * (k + c.rng.random() * 0.7) / n; f = t * (len(pts) - 1); i = min(int(f), len(pts) - 2); q = pts[i].lerp(pts[i + 1], f - i); L = big * (0.35 + 0.65 * c.rng.random())
        c.at(cyl(f"ic{k}", 0.05, L, material=C(col, 0.12), verts=5, r2=0.10 + 0.09 * L), q.x, (c.rng.random() - 0.5) * rad[i] * 0.9, q.z - rad[i] * 0.72 - L / 2)


def _star(name, r, depth, mat_, k=0.45, n=5):
    V = [(0, -depth, 0), (0, depth, 0)]; F_ = []
    for i in range(2 * n):
        a = P / 2 + P * i / n; q = r if i % 2 == 0 else r * k; V.append((math.cos(a) * q, 0, math.sin(a) * q))
    for i in range(2 * n): F_ += [(0, 2 + (i + 1) % (2 * n), 2 + i), (1, 2 + i, 2 + (i + 1) % (2 * n))]
    return mesh_from(name, V, F_, material=mat_)


def _arched_window(c, x, y, z, w, h, mat_, boarded=False):
    f = C(TRIM, 0.8)
    c.at(box("aw", (w, 0.12, h), material=mat_), x, y, z); c.at(cyl("aw_t", w / 2, 0.12, material=mat_, verts=14), x, y, z + h / 2, (P / 2, 0, 0))
    for s in (-1, 1): c.at(box("aw_s", (0.16, 0.22, h + 0.1), material=f), x + s * (w / 2 + 0.06), y - 0.06, z)
    c.at(tube("aw_a", [Vector((math.cos(a) * (w / 2 + 0.06), 0, math.sin(a) * (w / 2 + 0.06))) for a in [P * k / 8 for k in range(9)]], [0.11] * 9, f, 4), x, y - 0.08, z + h / 2)
    c.at(box("aw_b", (w + 0.5, 0.34, 0.18), material=f), x, y - 0.1, z - h / 2 - 0.05)
    if boarded:
        for r in (0.42, -0.35): c.at(box("aw_p", (w * 1.35, 0.08, 0.3), material=C(WOOD2, 0.9)), x, y - 0.16, z + r, (0, r, 0))
    else:
        c.at(box("aw_m", (0.09, 0.16, h + w / 2), material=f), x, y - 0.04, z + w / 4); c.at(box("aw_n", (w, 0.16, 0.09), material=f), x, y - 0.04, z + h * 0.2)


def _clock(c, x, y, z, r, rot=0.0):
    M = Matrix.Rotation(rot, 4, "Z"); put = lambda ob, px, py, pz, ry=0.0: c.at(ob, *(Vector((x, 0, 0)) + M @ Vector((px, y + py, 0))).xy, z + pz, (ob.rotation_euler[0], ry, rot))
    face = cyl("ck", r, 0.2, material=C("#fff6dc", 0.4, 0, "#ffeab0", 0.7), verts=24); face.rotation_euler = (P / 2, 0, 0); put(face, 0, 0, 0)
    for k in range(20):
        a = 2 * P * k / 20; put(box("ck_r", (r * 0.34, 0.3, 0.2), material=C("#6b4a30", 0.7)), math.cos(a) * r, -0.05, math.sin(a) * r, -a + P / 2)
    for k in range(12): a = 2 * P * k / 12; put(box("ck_t", (0.10, 0.06, r * 0.2), material=C("#33262a", 0.7)), math.sin(a) * r * 0.78, -0.14, math.cos(a) * r * 0.78, a)
    for L, a in ((0.5, 0.9), (0.72, -1.15)): put(box("ck_h", (0.14, 0.06, r * L), material=C("#33262a", 0.7)), math.sin(a) * r * L * 0.45, -0.18, math.cos(a) * r * L * 0.45, a)


# ---------------- pine valley / trick park
def covered_bridge(c):
    L, hw, ht = 16.0, 2.5, 3.4; reds = ["#b0443a", "#a23a32", "#bb4f43"]
    for s in (-1, 1):
        c.at(box("sill", (0.45, L, 0.7), material=C(DARKW, 0.9)), s * hw, 0, 0.1); c.at(box("plate", (0.36, L + 0.5, 0.32), material=C(DARKW, 0.9)), s * hw, 0, ht)
        n = 26
        for k in range(n): c.at(box("bd", (0.12, L / n * 0.9, 1.25 + 0.05 * (k * 7 % 3)), material=C(reds[k * 5 % 3], 0.85)), s * (hw + 0.04), (k + 0.5) * L / n - L / 2, 1.0)
        for k in range(9):
            y = -L / 2 + k * L / 8; c.at(box("post", (0.3, 0.3, ht), material=C(WOOD2, 0.9)), s * hw, y, ht / 2)
            if k < 8:
                for e in (-1, 1): c.at(tube("x", [(s * hw, y, 1.7 if e < 0 else ht - 0.1), (s * hw, y + L / 8, ht - 0.1 if e < 0 else 1.7)], [0.085, 0.085], C(WOOD, 0.9), 4))
        c.at(box("rail", (0.2, L, 0.16), material=C(TRIM, 0.8)), s * hw, 0, 1.72)
    for k in range(9):
        y = -L / 2 + k * L / 8; c.at(box("tie", (2 * hw, 0.24, 0.26), material=C(WOOD2, 0.9)), 0, y, ht + 0.1)
        for s in (-1, 1): c.at(tube("raf", [(s * (hw + 0.5), y, ht - 0.05), (0, y, ht + 1.75)], [0.1, 0.1], C(WOOD, 0.9), 4))
    for y in (-6, -2, 2, 6): c.at(sphere("lamp", 0.2, material=C("#ffd98a", 0.3, 0, "#ffb44a", 2.0), seg=8, rings=6), 0, y, ht - 0.32); c.at(cyl("lc", 0.17, 0.1, material=C("#3a3230", 0.6), verts=8, r2=0.05), 0, y, ht - 0.1)
    c.at(roof_slab("rf", 2 * hw + 0.2, L, ht + 0.12, 1.85, 0.55, 0.14, C(DARKW, 0.85))); c.at(roof_slab("rs", 2 * hw + 0.2, L, ht + 0.28, 1.85, 0.5, 0.5, C(SNOWC, 0.85), 0.4, 3))
    for s in (-1, 1):
        y = s * (L / 2 + 0.3); tri = [(-hw - 0.1, y, ht), (hw + 0.1, y, ht), (0, y, ht + 1.85)]; c.at(mesh_from("gb", tri, [(0, 1, 2) if s < 0 else (2, 1, 0)], material=C(reds[0], 0.85)))
        for e in (-1, 1): c.at(tube("bg", [(0, y + s * 0.1, ht + 2.05), (e * (hw + 0.75), y + s * 0.1, ht - 0.4)], [0.13, 0.13], C(TRIM, 0.8), 4))
        c.at(_star("fl", 0.55, 0.1, C(TRIM, 0.8), 0.35, 6), 0, y + s * 0.1, ht + 0.75)


def watermill(c):
    _skirt(c, 8.2, 8.2); h = N.house("wm", 7.0, 7.0, 4.4, "#b98a58", "#4b5f86", do_bake=False); h.rotation_euler = (0, 0, c.side * -P / 2); apply_transform(h); c.at(h, 0, 0, 0.4)
    hub = (0.0, -5.0, 3.2); R = 3.1; W_ = []
    for y in (-0.55, 0.55): W_.append(torus("wh", R, 0.15, (0, y, 0), (P / 2, 0, 0), C(WOOD2, 0.9), 20, 4))
    for k in range(8):
        a = P * k / 8 * 2
        for y in (-0.55, 0.55): W_.append(tube("sp", [(0, y, 0), (math.cos(a) * R, y, math.sin(a) * R)], [0.13, 0.10], C(WOOD, 0.9), 4))
    for k in range(14): a = 2 * P * k / 14; W_.append(box("pd", (0.75, 1.3, 0.1), (math.cos(a) * (R + 0.05), 0, math.sin(a) * (R + 0.05)), (0, -a, 0), C(WOOD if k % 2 else WOOD2, 0.9)))
    W_.append(cyl("hb", 0.42, 1.7, rot=(P / 2, 0, 0), material=C(DARKW, 0.9), verts=10)); c.spin(W_, hub, 0.55)
    for x in (-1.0, 1.0): c.at(tube("tr", [(x * 2.6, -5.9, c.g(x * 2.6, -5.9) - 0.6), (0, -5.9, 3.2)], [0.18, 0.16], C(DARKW, 0.9), 5))
    c.at(cyl("ax", 0.16, 3.4, material=C(DARKW, 0.9), verts=8), 0, -4.4, 3.2, (P / 2, 0, 0)); T = 6.75; e = c.side
    for z, w, d, col in ((T, 1.5, 0.14, WOOD), (T + 0.18, 1.15, 0.2, "#a9e2f7")): c.at(box("ch", (9.0, w, d), material=C(col, 0.2 if col[1] == "a" and col != WOOD else 0.9)), e * 4.2, -5.0, z)
    for y in (-5.7, -4.3): c.at(box("cs", (9.0, 0.13, 0.55), material=C(WOOD2, 0.9)), e * 4.2, y, T + 0.2)
    for x in (4.2, 8.2): c.at(box("cp", (0.3, 0.3, T + 4), material=C(DARKW, 0.9)), e * x, -5.0, T / 2 - 2)
    V = [(e * -0.4, -5.55, T + 0.2), (e * -0.4, -4.45, T + 0.2), (e * -0.95, -5.5, T - 0.7), (e * -0.95, -4.5, T - 0.7)]; c.at(mesh_from("wf", V + [(x - e * 0.12, y, z) for x, y, z in V], [(0, 1, 3, 2), (6, 7, 5, 4), (0, 2, 6, 4), (1, 5, 7, 3)], material=C("#d6f4ff", 0.2)))
    for k in range(7): L = 0.5 + 0.9 * c.rng.random(); c.at(cyl("ci", 0.03, L, material=C("#d6f4ff", 0.12), verts=5, r2=0.13), e * (0.6 + k * 1.2), -5.75, T - 0.1 - L / 2)


def clocktower(c):
    _skirt(c, 6.4, 6.4, STONE2, 7, 1.0); c.at(box("sh", (4.8, 4.8, 11.4), material=C("#cdbb9d", 0.9)), 0, 0, 6.2)
    for x in (-1, 1):
        for y in (-1, 1):
            for k in range(8): c.at(box("qn", (1.0 if k % 2 else 0.72, 0.72 if k % 2 else 1.0, 1.32), material=C("#b09b80", 0.9), bevel=0.05, segs=1), x * 2.3, y * 2.3, 1.7 + k * 1.4)
    for z, w, h in ((11.9, 5.9, 0.4), (16.2, 6.3, 0.45)): c.at(box("co", (w, w, h), material=C(TRIM, 0.8)), 0, 0, z)
    c.at(box("bf", (5.3, 5.3, 4.2), material=C("#8a5c38", 0.9)), 0, 0, 14.1)
    for x in (-1, 1):
        for y in (-1, 1): c.at(box("bp", (0.5, 0.5, 4.2), material=C(DARKW, 0.9)), x * 2.55, y * 2.55, 14.1)
    for r in (0, P / 2, -P / 2): _clock(c, 0, -2.72, 14.1, 1.6, r)
    gl = C("#ffd98a", 0.3, 0, "#ffb44a", 1.6); _arched_window(c, 0, -2.45, 8.3, 1.1, 1.7, gl); c.at(box("dr", (1.5, 0.2, 2.6), material=C(DARKW, 0.8)), 0, -2.45, 2.2); c.at(box("dt", (2.0, 0.3, 0.25), material=C(TRIM, 0.8)), 0, -2.5, 3.6)
    rs = [(4.75, 16.4), (4.2, 16.75), (2.5, 19.2), (1.15, 21.6), (0.12, 23.8)]; V = [(math.cos(P / 4 + P / 2 * k) * r, math.sin(P / 4 + P / 2 * k) * r, z) for r, z in rs for k in range(4)]
    c.at(mesh_from("rf", V, [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for i in range(4) for k in range(4)] + [(3, 2, 1, 0)], material=C("#4a6fa8", 0.75)))
    for k in range(4):
        a = P / 2 * k; q = lambda r, z, t: (math.cos(a) * r * 0.707 - math.sin(a) * t, math.sin(a) * r * 0.707 + math.cos(a) * t, z); c.at(mesh_from("sn", [q(4.8, 16.62, -3.1), q(4.8, 16.62, 3.1), q(3.4, 18.35, 1.5), q(3.15, 18.6, -0.2), q(3.5, 18.1, -1.7)], [(0, 1, 2, 3, 4)], material=C(SNOWC, 0.85)))
    c.at(cyl("sp", 0.1, 2.2, material=C("#ffc93a", 0.3, 0.6), verts=6, r2=0.04), 0, 0, 24.6); c.at(sphere("sb", 0.34, material=C("#ffc93a", 0.3, 0.6), seg=8, rings=6), 0, 0, 24.1)


# ---------------- ice
def ice_castle(c):
    a, b, d = C("#a8dcf6", 0.18), C("#dff5ff", 0.2), C("#7fc0ea", 0.18); gl = C("#fff0b8", 0.3, 0, "#ffe28a", 1.4)
    for k, (x, y, r, h) in enumerate([(0, 3, 3.6, 20), (-8.5, 2, 2.4, 13), (8.5, 2, 2.4, 14), (-5, -5, 1.9, 9.5), (5, -5, 1.9, 9.5)]):
        c.at(cyl(f"t{k}", r * 1.12, h + 7, material=a if k % 2 else d, verts=10, r2=r), x, y, h / 2 - 3.5); c.at(cyl(f"tc{k}", r * 1.02, 0.9, material=b, verts=10, r2=r * 1.32), x, y, h + 0.2)
        for j in range(10):
            q = 2 * P * j / 10
            if j % 2 == 0: c.at(box("cr", (r * 0.42, 0.5, 0.8), material=b), x + math.cos(q) * r * 1.2, y + math.sin(q) * r * 1.2, h + 1.0, (0, 0, q + P / 2))
        c.at(cyl(f"tr{k}", r * 1.02, r * 2.5, material=C("#5d8fe0", 0.3), verts=10, r2=0.06), x, y, h + 0.6 + r * 1.25); c.at(tube("fp", [(x, y, h + r * 2.9), (x, y, h + r * 2.9 + 2.0)], [0.07, 0.05], b, 4))
        c.at(mesh_from("fg", [(x, y, h + r * 2.9 + 2.0), (x, y, h + r * 2.9 + 1.0), (x + 1.8, y + 0.3, h + r * 2.9 + 1.5)], [(0, 1, 2), (2, 1, 0)], material=C("#ff6a8a" if k % 2 else "#ffc93a", 0.8)))
        for z in ((h * 0.45, h * 0.75) if h > 10 else (h * 0.6,)): c.at(box("w", (r * 0.3, 0.3, 1.3), material=gl), x, y - r * 1.04, z); c.at(cyl("wt", r * 0.15, 0.3, material=gl, verts=8), x, y - r * 1.04, z + 0.65, (P / 2, 0, 0))
    c.at(box("wl", (17, 1.6, 13), material=a), 0, 2, -0.5); c.at(box("wf", (10, 1.6, 12), material=a), 0, -5, -1.0)
    for x in range(-4, 5, 2): c.at(box("mr", (1.0, 1.7, 0.8), material=b), x, -5, 5.4)
    c.at(box("gt", (2.6, 0.3, 3.0), material=C("#3f6fae", 0.4)), 0, -5.85, 1.8); c.at(cyl("ga", 1.3, 0.3, material=C("#3f6fae", 0.4), verts=14), 0, -5.85, 3.3, (P / 2, 0, 0))
    for k in range(10): q = c.rng.random() * 2 * P; r = 11 + c.rng.random() * 3; h = 2 + 4 * c.rng.random(); c.at(cyl("cs", 0.7 + h * 0.1, h + 3, material=a, verts=6, r2=0.05), math.cos(q) * r, math.sin(q) * r * 0.7, c.g(math.cos(q) * r, math.sin(q) * r * 0.7) + h / 2 - 1.5, (0.25 * math.sin(q), -0.25 * math.cos(q), 0))


def ice_bridge(c):
    pts, rad = _arch(c, "ib", 11.5, 1.75, C("#a4dcf8", 0.15), 10, 20, 0.75, 0.3); _icicles(c, pts, rad, 26)
    for s in (-1, 1):
        for k in range(6):
            x = s * (c.half + 1.2 + c.rng.random() * 4.5); y = (c.rng.random() - 0.5) * 7; h = 2.0 + 4.5 * c.rng.random(); c.at(cyl("cr", 0.55 + h * 0.1, h + 3, material=C(["#8fd0f4", "#c3ecff", "#a4dcf8"][k % 3], 0.12), verts=6, r2=0.06), x, y, c.g(x, y) + h / 2 - 1.5, (0.3 * (c.rng.random() - 0.5), s * 0.35 * c.rng.random(), c.rng.random()))


def ice_spires(c):
    for k in range(13):
        a = k * 2.4; r = 1.5 + k * 1.05; x, y = math.cos(a) * r, math.sin(a) * r * 0.8; h = max(4.0, 21 - r * 1.15 + 4 * c.rng.random()); t = (0.16 * math.sin(a) * -1, 0.16 * math.cos(a), a)
        ob = _rough(cyl(f"is{k}", 1.0 + h * 0.075, h + 5, material=C(["#8fd0f4", "#bfe9ff", "#a4dcf8"][k % 3], 0.12), verts=7, r2=0.06), 0.18, 0.6, k); c.at(ob, x, y, c.g(x, y) + h / 2 - 2.5, t)


# ---------------- volcano
def obsidian_arch(c):
    pts, rad = _arch(c, "oa", 12.5, 2.0, C("#43343f", 0.45), 7, 15, 1.5, 0.26, 2.4); gl = C("#ff7a1e", 0.4, 0, "#ff5a10", 1.0); me = c.parts[-1].data; me.update()
    ring = [[me.vertices[i * 7 + j].co.copy() for j in range(7)] for i in range(len(pts))]
    for j in range(7):          # lava in the cracks of the faces that look up the course
        m = sum((r[j] for r in ring), Vector()) / len(ring)
        if m.y > -0.35: continue
        for i0, i1 in ((0, 5), (6, 9), (10, 15)):
            q = [ring[i][j if (i + j) % 3 else (j + 1) % 7] * 1.0 + Vector((0, -0.10, 0)) for i in range(i0, i1 + 1)]; c.at(tube("lc", q, [0.05] + [0.15] * (len(q) - 2) + [0.05], gl, 4))
    for s in (-1, 1):
        for k in range(5):
            x = s * (c.half + 2.0 + c.rng.random() * 4.0); y = (c.rng.random() - 0.5) * 8; h = 2.5 + 4.0 * c.rng.random(); c.at(_rough(cyl("ob", 0.9 + h * 0.12, h + 3, material=C("#3a2c38", 0.4), verts=6, r2=0.25), 0.3, 0.5, k), x, y, c.g(x, y) + h / 2 - 1.5, (0.3 * (c.rng.random() - 0.5), s * 0.3 * c.rng.random(), k))
        x = s * (c.half + 1.0); z = c.g(x, -5); c.at(cyl("bw", 0.55, 2.4, material=C("#43343f", 0.6), verts=8, r2=0.4), x, -5, z + 0.7); c.at(cyl("bt", 0.45, 0.6, material=C("#5a4650", 0.6), verts=10, r2=1.0), x, -5, z + 2.1)
        for k, (r, h, e) in enumerate(((0.8, 1.3, "#ff5a10"), (0.5, 2.0, "#ffa02a"))): c.at(cyl("fl", r, h, material=C(e, 0.4, 0, e, 1.1), verts=7, r2=0.05), x, -5, z + 2.3 + h / 2)


# ---------------- night festival
def _pagoda_roof(name, r0, r1, h, lift, m):
    N_, V, F_ = 6, [], []; T_ = (0.0, 0.4, 0.75, 1.0)
    for low in (0, 1):
        for t in T_:
            for side in range(4):
                for k in range(N_):
                    u = -1 + 2 * k / N_; r = r0 + (r1 - r0) * t; z = h * (1 - t) ** 1.7 + lift * abs(u) ** 3 * t * t - 0.22 * low * (0.4 + 0.6 * t); a = P / 2 * side; V.append((math.cos(a) * r - math.sin(a) * u * r, math.sin(a) * r + math.cos(a) * u * r, z))
    M = 4 * N_; idx = lambda l, i, k: (l * len(T_) + i) * M + k % M
    for i in range(3):
        for k in range(M): F_ += [(idx(0, i, k), idx(0, i + 1, k), idx(0, i + 1, k + 1), idx(0, i, k + 1)), (idx(1, i, k), idx(1, i, k + 1), idx(1, i + 1, k + 1), idx(1, i + 1, k))]
    F_ += [(idx(0, 3, k), idx(1, 3, k), idx(1, 3, k + 1), idx(0, 3, k + 1)) for k in range(M)]; F_.append(tuple(idx(0, 0, k) for k in range(M))); return mesh_from(name, V, F_, material=m)


def pagoda(c):
    _skirt(c, 12.5, 12.5, "#6d7188", 7, 0.9); c.at(box("st", (4.0, 2.2, 1.6), material=C("#8d92a8", 0.9)), 0, -7.0, -0.2); z = 0.9; gl = C("#ffd08a", 0.3, 0, "#ffa63a", 2.2)
    for k in range(4):
        w = 8.6 - k * 1.75; h = 3.3 - k * 0.3; c.at(box(f"bd{k}", (w, w, h), material=C("#c43a34", 0.75)), 0, 0, z + h / 2)
        for s in (-1, 1):
            for t in (-1, 1): c.at(cyl("cl", 0.24, h, material=C("#8e2424", 0.7), verts=8), s * (w / 2 + 0.05), t * (w / 2 + 0.05), z + h / 2)
        for a in (0, P / 2, -P / 2):
            for x in (-0.27, 0.27): q = Matrix.Rotation(a, 4, "Z") @ Vector((x * w, -w / 2 - 0.05, 0)); c.at(box("wn", (w * 0.3, 0.12, h * 0.5), material=gl), q.x, q.y, z + h * 0.52, (0, 0, a))
        z += h; r = w / 2 + 1.55 - k * 0.12; c.at(_pagoda_roof(f"rf{k}", w * 0.36, r, 1.25, 0.75, C("#2f4a86", 0.7)), 0, 0, z - 0.1)
        for s in (-1, 1):
            for t in (-1, 1): c.at(tube("lh", [(s * r * 0.97, t * r * 0.97, z + 0.55), (s * r * 0.97, t * r * 0.97, z - 0.2)], [0.03, 0.03], C("#3a3230", 0.7), 4)); c.at(sphere("ln", 0.36, material=C("#ff7a4a", 0.4, 0, "#ff5a2a", 2.4), seg=8, rings=6), s * r * 0.97, t * r * 0.97, z - 0.5)
        z += 0.55
    c.at(cyl("sp", 0.22, 4.4, material=C("#ffc93a", 0.3, 0.6), verts=8, r2=0.04), 0, 0, z + 2.4)
    for k in range(4): c.at(torus("sr", 0.55 - k * 0.09, 0.09, (0, 0, z + 1.3 + k * 0.6), material=C("#ffc93a", 0.3, 0.6), seg=12, cseg=4))


def ferris_wheel(c):
    R = 10.5; H = 13.2; cols = ["#ffd23a", "#3ad2ff", "#8aff6a", "#ff7ad2", "#ff8a3a"]; st = C("#dfe6f4", 0.5); w = []
    for y in (-0.9, 0.9): w.append(torus("rm", R, 0.16, (0, y, 0), (P / 2, 0, 0), C("#ff4a8a", 0.4, 0, "#ff3a7e", 1.8), 36, 5)); w.append(torus("ri", R * 0.62, 0.09, (0, y, 0), (P / 2, 0, 0), C("#49c8ff", 0.4, 0, "#3ab8ff", 1.8), 24, 4))
    for k in range(10):
        a = 2 * P * k / 10; ca, sa = math.cos(a), math.sin(a)
        for y in (-0.9, 0.9): w.append(tube("sp", [(0, y * 0.6, 0), (ca * R, y, sa * R)], [0.13, 0.08], st, 4))
        w.append(cyl("gx", 0.1, 2.0, (ca * R, 0, sa * R), (P / 2, 0, 0), st, 5)); q = (ca * (R + 0.2), 0, sa * (R + 0.2)); w.append(cyl("gd", 1.05, 1.5, q, (P / 2, 0, 0), C(cols[k % 5], 0.6), 12)); w.append(torus("gl", 0.72, 0.13, (q[0], -0.78, q[2]), (P / 2, 0, 0), C("#fff2c0", 0.4, 0, "#ffe07a", 2.4), 10, 4))
        a += P / 10; w.append(sphere("bl", 0.24, (math.cos(a) * R, -1.05, math.sin(a) * R), material=C(cols[(k + 2) % 5], 0.4, 0, cols[(k + 2) % 5], 2.6), seg=6, rings=4))
    w.append(cyl("hb", 0.9, 2.6, rot=(P / 2, 0, 0), material=C("#ffc93a", 0.5), verts=12)); w.append(_star("hs", 0.8, 0.2, C("#fff2c0", 0.4, 0, "#ffe07a", 2.4))); w[-1].location = (0, -1.35, 0); c.spin(w, (0, 0, H), 0.16)
    for y in (-1.9, 1.9):
        for s in (-1, 1): x = s * 5.6; c.at(tube("lg", [(x, y * 1.5, c.g(x, y * 1.5) - 2.0), (0, y, H)], [0.32, 0.22], C("#5a6ab0", 0.6), 6))
        c.at(tube("br", [(-3.0, y * 1.25, H * 0.46), (3.0, y * 1.25, H * 0.46)], [0.16, 0.16], C("#5a6ab0", 0.6), 5))
    c.at(cyl("ax", 0.3, 4.6, material=st, verts=8), 0, 0, H, (P / 2, 0, 0)); z = c.g(0, -4.6); c.at(box("bt", (3.4, 2.4, 5.2), material=C("#c43a6a", 0.8)), 0, -4.6, z + 0.0); c.at(box("bw", (2.2, 0.1, 1.0), material=C("#ffd98a", 0.3, 0, "#ffb44a", 2.0)), 0, -5.83, z + 1.6)
    c.at(cyl("br", 2.7, 1.5, material=C("#ffd23a", 0.7), verts=8, r2=0.2), 0, -4.6, z + 3.3)


# ---------------- giant forest
def hollow_trunk(c):
    """A fallen giant lies across the course, resting on two rock stacks."""
    H, r0, r1 = 11.0, 2.35, 1.75; xa, xb = -c.half - 11.0, c.half + 14.0; n, M = 26, 16; V, F_ = [], []
    ctr = lambda t: Vector((xa + (xb - xa) * t, 2.2 * math.sin(t * 5.0) - 0.6, H + 1.6 - 3.0 * t + 0.6 * math.sin(t * 7.0)))
    for i in range(n + 1):
        t = i / n; r = r0 + (r1 - r0) * t + (0.9 * max(0.0, 1 - t * 9) ** 2)
        for k in range(M):
            a = 2 * P * k / M; rr = r * (1 + 0.10 * math.cos(k * P) * (0.5 + noise.noise(Vector((k * 1.7, t * 4, 0)))) + 0.10 * noise.noise(Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, t * 9)))); q = ctr(t); V.append((q.x, q.y + math.cos(a) * rr, q.z + math.sin(a) * rr))
    F_ = [(i * M + k, i * M + (k + 1) % M, (i + 1) * M + (k + 1) % M, (i + 1) * M + k) for i in range(n) for k in range(M)]; c.at(mesh_from("tk", V, [f[::-1] for f in F_], material=C("#7a5236", 0.95)))
    for t, s, r in ((0.0, -1, r0 + 0.7), (1.0, 1, r1)):
        q = ctr(t); c.at(cyl("cu", r * 0.97, 0.3, material=C("#c99a68", 0.9), verts=16), q.x + s * 0.05, q.y, q.z, (0, P / 2, 0)); c.at(cyl("ho", r * 0.6, 0.36, material=C("#2c1c14", 0.95), verts=14), q.x + s * 0.08, q.y, q.z, (0, P / 2, 0))
    for k in range(8): a = 2 * P * k / 8; q = ctr(0.0); L = 2.4 + 1.4 * c.rng.random(); d = Vector((-0.55, math.cos(a), math.sin(a))).normalized(); c.at(tube("rt", [q + d * 1.8, q + d * (1.8 + L * 0.5) + Vector((0, 0, 0.2)), q + d * (1.8 + L) + Vector((0, 0, -0.4))], [0.6, 0.34, 0.08], C("#6b4830", 0.95), 6))
    for t, a, L in ((0.30, 1.2, 3.6), (0.52, 2.0, 2.6), (0.66, 0.9, 3.4), (0.86, 1.7, 3.0)):
        q = ctr(t); d = Vector((0.45, -math.cos(a) * 0.9, math.sin(a))).normalized(); c.at(tube("bh", [q + d * 1.5, q + d * (1.9 + L * 0.5), q + d * (1.9 + L) + Vector((0.5, 0, 0.3))], [0.5, 0.34, 0.16], C("#7a5236", 0.95), 7))
    for k in range(9): t = 0.06 + 0.1 * k; q = ctr(t); c.at(_rough(sphere("ms", 1.0, scale=(1.7, 1.15, 0.45), material=C("#6da04a", 0.95), seg=10, rings=6), 0.2, 0.9, k), q.x, q.y - 0.75 - 0.4 * (k % 2), q.z + 1.5)
    for k in range(7): t = 0.2 + 0.1 * k; q = ctr(t); s = 0.5 + 0.35 * c.rng.random(); c.at(sphere("fg", s, scale=(1.15, 1.0, 0.42), material=C(["#ff9a3a", "#f2b84a", "#e8683a"][k % 3], 0.85), seg=10, rings=5), q.x + c.rng.random(), q.y - 2.05, q.z + 0.5 - 0.8 * (k % 2))
    for k, t in enumerate((0.34, 0.45, 0.56, 0.67)): q = ctr(t); L = 1.3 + 0.8 * (k % 2); c.at(tube("lh", [q + Vector((0, -0.4, -1.7)), q + Vector((0, -0.4, -1.7 - L))], [0.04, 0.04], C(DARKW, 0.9), 4)); c.at(sphere("ln", 0.42, material=C("#ffe08a", 0.3, 0, "#ffc04a", 2.2), seg=8, rings=6), q.x, q.y - 0.4, q.z - 2.0 - L); c.at(cyl("lc", 0.4, 0.25, material=C("#4a3a30", 0.7), verts=8, r2=0.1), q.x, q.y - 0.4, q.z - 1.55 - L)
    for s in (-1, 1):
        x = s * (c.half + 7.2); q = ctr((x - xa) / (xb - xa)); g = c.g(x, q.y); top = q.z - 1.3
        for k, (dx, dy, w, h) in enumerate(((0, 0, 4.3, top), (s * -2.6, -2.6, 2.4, g + (top - g) * 0.55), (s * 2.8, 2.0, 3.0, g + (top - g) * 0.7), (s * 1.0, -3.6, 2.2, g + (top - g) * 0.35))): z0 = g - 3.5; c.at(_rough(sphere(f"rk{k}", 1.0, scale=(w, w * 0.95, (h - z0) / 2), material=C(STONE if k % 2 else STONE2, 0.95), seg=12, rings=9), 0.9, 0.42, k + s), x + dx, q.y + dy, (h + z0) / 2)


def treehouse(c):
    c.at(_rough(tube("tk", [(0, 0, -6), (0, 0, 0), (0.3, 0, 7), (0, 0.2, 15), (0, 0, 27)], [4.6, 3.1, 2.4, 2.1, 1.0], C("#6b4830", 0.95), 12), 0.28, 0.7, 1))
    for k in range(6): a = 2 * P * k / 6; d = Vector((math.cos(a), math.sin(a), 0)); c.at(tube("rt", [d * 1.8 + Vector((0, 0, 2.4)), d * 3.6 + Vector((0, 0, 0.6)), d * 6.0 + Vector((0, 0, -2.5))], [1.0, 0.7, 0.3], C("#6b4830", 0.95), 6))
    Z = 9.5; c.at(cyl("dk", 5.4, 0.4, material=C(WOOD, 0.9), verts=14), 0, 0, Z); c.at(cyl("du", 5.0, 0.4, material=C(DARKW, 0.9), verts=14), 0, 0, Z - 0.35)
    for k in range(8): a = 2 * P * k / 8; d = Vector((math.cos(a), math.sin(a), 0)); c.at(tube("st", [d * 2.0 + Vector((0, 0, Z - 3.6)), d * 4.6 + Vector((0, 0, Z - 0.3))], [0.18, 0.18], C(WOOD2, 0.9), 4))
    for k in range(14):
        a = 2 * P * (k + 0.5) / 14; b = a + 2 * P / 14; p = Vector((math.cos(a) * 5.15, math.sin(a) * 5.15, 0)); q = Vector((math.cos(b) * 5.15, math.sin(b) * 5.15, 0)); c.at(tube("rp", [p + Vector((0, 0, Z)), p + Vector((0, 0, Z + 1.35))], [0.1, 0.1], C(WOOD2, 0.9), 4)); c.at(tube("rl", [p + Vector((0, 0, Z + 1.3)), q + Vector((0, 0, Z + 1.3))], [0.09, 0.09], C(TRIM, 0.8), 4))
    h = N.house("th", 4.6, 4.4, 3.0, "#c08850", "#4d8a58", chimney=True, do_bake=False); apply_transform(h); c.at(h, 0, -2.3, Z + 0.3)
    for k in range(13): z = 0.4 + k * (Z / 13); c.at(box("rg", (1.3, 0.14, 0.13), material=C(WOOD, 0.9)), 0, -5.2 + 0.02 * k, z)
    for s in (-0.6, 0.6): c.at(tube("ld", [(s, -5.35, -1.5), (s, -5.1, Z)], [0.09, 0.09], C(WOOD2, 0.9), 4))
    for k, (r, z, hh) in enumerate(((7.6, 17.5, 4.6), (6.2, 20.5, 4.4), (4.6, 23.4, 4.2), (2.9, 26.2, 4.0))): c.at(_rough(cyl(f"cn{k}", r, hh, material=C(["#3f7d52", "#4a8c5c"][k % 2], 0.95), verts=13, r2=r * 0.24), 0.45, 0.5, k), 0, 0, z)
    for k in range(5): a = -P / 2 + (k - 2) * 0.5; c.at(sphere("ln", 0.24, material=C("#ffe08a", 0.3, 0, "#ffc04a", 2.2), seg=8, rings=5), math.cos(a) * 5.15, math.sin(a) * 5.15, Z + 1.6)


def mushroom_ring(c):
    for k in range(8):
        a = 2 * P * k / 8 + 0.2; r = 7.5 + 1.8 * (k % 2); x, y = math.cos(a) * r, math.sin(a) * r; g = c.g(x, y); h = 2.6 + (k * 5 % 4) * 1.25; w = 1.7 + h * 0.28; col = ["#d8433a", "#e0703a", "#c93a5a"][k % 3]
        c.at(tube("st", [(x, y, g - 1.0), (x + 0.15, y, g + h * 0.5), (x, y, g + h)], [w * 0.36, w * 0.26, w * 0.3], C("#f4e8d4", 0.9), 9)); prof = [(0.0, 0.62), (0.45, 0.54), (0.8, 0.28), (1.0, -0.06), (0.9, -0.16), (0.3, -0.04)]; n = 14; V = [(x + math.cos(2 * P * j / n) * w * q, y + math.sin(2 * P * j / n) * w * q, g + h + w * z) for q, z in prof[1:] for j in range(n)] + [(x, y, g + h + w * 0.62)]
        c.at(mesh_from(f"cp{k}", V, [(len(V) - 1, j, (j + 1) % n) for j in range(n)] + [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(4) for j in range(n)], material=C(col, 0.55)))
        for j in range(7): b = 2.4 * j; q = 0.28 + 0.085 * j; c.at(sphere("dt", w * (0.10 + 0.04 * (j % 3)), scale=(1, 1, 0.45), material=C("#fff6ea", 0.8), seg=7, rings=4), x + math.cos(b) * w * q, y + math.sin(b) * w * q, g + h + w * (0.62 - 0.52 * q * q))
    g = c.g(0, 0); c.at(_rough(sphere("sn", 1.0, scale=(1.6, 1.5, 3.4), material=C(STONE, 0.95), seg=10, rings=7), 0.4, 0.5, 2), 0, 0, g + 0.6); c.at(_star("rn", 0.7, 0.12, C("#bff7d0", 0.4, 0, "#7affb0", 1.8), 0.4, 4), 0, -1.45, g + 2.2)


# ---------------- old railway
def water_tower(c):
    H = 9.5
    for x in (-1, 1):
        for y in (-1, 1): c.at(tube("lg", [(x * 3.1, y * 3.1, min(-1.0, c.g(x * 3.1, y * 3.1)) - 2), (x * 2.2, y * 2.2, H)], [0.27, 0.22], C("#7a5036", 0.9), 5))
    for z0, z1, w in ((0.6, 4.6, 3.0), (4.6, 8.8, 2.6)):
        for a in range(4):
            q = lambda s, z, k=(3.1 - 0.9 * 0.5): Matrix.Rotation(P / 2 * a, 4, "Z") @ Vector((s * (3.1 - 0.9 * z / H), -(3.1 - 0.9 * z / H), z)); c.at(tube("xb", [q(-1, z0), q(1, z1)], [0.1, 0.1], C("#5f3f2c", 0.9), 4)); c.at(tube("xc", [q(1, z0), q(-1, z1)], [0.1, 0.1], C("#5f3f2c", 0.9), 4)); c.at(tube("xh", [q(-1, z1), q(1, z1)], [0.13, 0.13], C("#5f3f2c", 0.9), 4))
    c.at(cyl("dk", 4.5, 0.35, material=C(WOOD2, 0.9), verts=16), 0, 0, H)
    for k in range(22): a = 2 * P * k / 22; c.at(box("sv", (1.05, 0.22, 5.0), material=C(["#94633f", "#85573a", "#a06d47"][k * 7 % 3], 0.9)), math.cos(a) * 3.6, math.sin(a) * 3.6, H + 2.7, (0, 0, a + P / 2))
    for z in (1.0, 2.7, 4.4): c.at(torus("bn", 3.74, 0.09, (0, 0, H + z), material=C("#4a4f58", 0.6), seg=22, cseg=4))
    c.at(cyl("rf", 4.4, 2.2, material=C("#6a7180", 0.7), verts=16, r2=0.25), 0, 0, H + 6.2); c.at(cyl("rs", 4.1, 1.9, material=C(SNOWC, 0.85), verts=16, r2=0.4), 0, 0, H + 6.55)
    c.at(tube("sp", [(0, -3.6, H + 0.8), (0, -5.0, H + 0.5), (0, -5.6, H - 1.2)], [0.3, 0.3, 0.36], C("#4a4f58", 0.6), 8)); _icicles(c, [Vector((-3.4, -3.6, H + 0.2)), Vector((3.4, -3.6, H + 0.2))], [0.2, 0.2], 9, big=1.6)


def station_hall(c):
    brick, sl = C("#a8654c", 0.9), C("#4c5668", 0.8); gl = C("#ffd98a", 0.3, 0, "#ffb44a", 1.6); dk = C("#39435a", 0.4); W_, D, H = 22.0, 8.6, 5.6
    _skirt(c, W_ + 0.8, D + 0.8, STONE2, 7, 0.6); c.at(box("bd", (W_, D, H), material=brick), 0, 0, 0.6 + H / 2)
    for k in range(6): c.at(box("pl", (0.6, D + 0.4, H), material=C(TRIM, 0.85)), -W_ / 2 + k * W_ / 5, 0, 0.6 + H / 2)
    c.at(box("cn", (W_ + 0.8, D + 0.7, 0.35), material=C(TRIM, 0.85)), 0, 0, 0.6 + H)
    for k, (m, b) in enumerate(((gl, False), (dk, True), (dk, True), (gl, False))): _arched_window(c, (-8.8, -4.6, 4.6, 8.8)[k], -D / 2 - 0.05, 3.1, 1.9, 2.1, m, b)
    for m, t, w, s in ((sl, 0.16, 0.0, 0), (C(SNOWC, 0.85), 0.5, 0.35, 0.18)):
        r = roof_slab("rf", D + 0.4, W_ + 0.4, 0, 2.7, 0.5, t, m, w, 4); r.rotation_euler = (0, 0, P / 2); apply_transform(r); c.at(r, 0, 0, 0.75 + H + s); c.at(roof_slab("gf", 6.6, D + 2.0, 0, 2.5, 0.45, t, m, w, 6), 0, 0, 0.75 + H + 2.3 + s)
    c.at(box("cb", (6.2, D + 1.4, H + 2.3), material=brick), 0, 0, 0.6 + (H + 2.3) / 2); y = -(D + 1.4) / 2
    for s in (-1, 1):
        c.at(mesh_from("gt", [(-3.1, s * -y, 2.9 + H), (3.1, s * -y, 2.9 + H), (0, s * -y, 2.9 + H + 2.4)], [(2, 1, 0) if s > 0 else (0, 1, 2)], material=brick)); c.at(box("cq", (0.6, D + 1.7, H + 2.3), material=C(TRIM, 0.85)), s * 3.0, 0, 0.6 + (H + 2.3) / 2)
    _clock(c, 0, y - 0.1, 7.6, 1.35); c.at(box("dr", (2.6, 0.2, 3.0), material=C(DARKW, 0.8)), 0, y - 0.05, 2.1); c.at(box("dg", (2.0, 0.2, 0.7), material=gl), 0, y - 0.08, 3.9)
    c.at(box("pf", (W_ + 5, 4.6, 6.4), material=C(STONE, 0.9)), 0, y - 2.4, -2.9); c.at(box("pe", (W_ + 5, 0.4, 0.12), material=C("#ffd23a", 0.8)), 0, y - 4.4, 0.36)
    for k in range(7): x = -11.4 + k * 3.8; c.at(cyl("ps", 0.14, 3.9, material=C("#3f5a50", 0.7), verts=8), x, y - 3.9, 2.2); c.at(tube("pb", [(x, y - 3.9, 3.1), (x, y - 2.6, 4.1)], [0.09, 0.09], C("#3f5a50", 0.7), 4))
    c.at(box("ca", (W_ + 3, 4.6, 0.22), material=sl), 0, y - 2.3, 4.25, (0.07, 0, 0)); c.at(_rough(box("cs", (W_ + 3, 4.5, 0.4), material=C(SNOWC, 0.85), bevel=0.15), 0.05, 0.8), 0, y - 2.3, 4.55, (0.07, 0, 0)); _icicles(c, [Vector((-12, y - 4.6, 4.2)), Vector((12, y - 4.6, 4.2))], [0.1, 0.1], 18, big=1.1, lo=0.0, hi=1.0)
    for x in (-6.6, 6.6): c.at(cyl("cy", 0.55, 1.6, material=C("#8a5548", 0.9), verts=6), x, 1.2, 0.6 + H + 3.0); c.at(box("ct", (1.5, 1.0, 0.25), material=C(TRIM, 0.85)), x, 1.2, 0.6 + H + 3.85)


def signal_bridge(c):
    H = c.half + 1.7; st, ru = C("#66707f", 0.6), C("#93604a", 0.85); T0, T1 = 8.6, 10.2
    for s in (-1, 1):
        g = min(c.g(s * H, -0.8), c.g(s * H, 0.8)) - 2.5
        for y in (-0.8, 0.8):
            for dx in (0.0, 1.3): c.at(box("lg", (0.3, 0.3, T1 - g), material=st), s * (H + dx), y, (T1 + g) / 2)
        for k in range(6):
            z = 0.4 + k * 1.6
            for y in (-0.8, 0.8): c.at(tube("lx", [(s * H, y, z), (s * (H + 1.3), y, z + 1.6)], [0.08, 0.08], ru, 4))
        c.at(box("bs", (2.3, 2.6, 4.0), material=C(STONE, 0.9), bevel=0.1), s * (H + 0.65), 0, c.g(s * (H + 0.65), 0) - 1.4)
    n = int(2 * H / 1.9)
    for y in (-0.8, 0.8):
        for z in (T0, T1): c.at(box("ch", (2 * H + 3.0, 0.24, 0.24), material=st), 0, y, z)
        for k in range(n): x0 = -H + 2 * H * k / n; x1 = -H + 2 * H * (k + 1) / n; c.at(tube("dg", [(x0, y, T0 if k % 2 else T1), (x1, y, T1 if k % 2 else T0)], [0.085, 0.085], ru, 4)); c.at(box("vt", (0.14, 0.14, T1 - T0), material=st), x0, y, (T0 + T1) / 2)
    c.at(box("wk", (2 * H + 2.4, 1.7, 0.1), material=C(WOOD2, 0.9)), 0, 0, T1 + 0.15)
    for k in range(n + 1): x = -H + 2 * H * k / n; c.at(box("hp", (0.08, 0.08, 1.1), material=st), x, -0.8, T1 + 0.7)
    c.at(box("hr", (2 * H, 0.08, 0.08), material=C("#ffd23a", 0.7)), 0, -0.8, T1 + 1.2)
    for x, lit in ((-5.2, 0), (0.0, 1), (5.2, 2)):
        c.at(box("bk", (1.35, 0.25, 3.5), material=C("#2a2e38", 0.7), bevel=0.08), x, -1.15, T0 - 0.7)
        for k, col in enumerate(("#ff3a2a", "#ffc93a", "#3aff7a")):
            z = T0 + 0.4 - k * 1.1; on = k == lit; c.at(cyl("lp", 0.4, 0.2, material=C(col, 0.3, 0, col, 2.8) if on else C({"#ff3a2a": "#5a2420", "#ffc93a": "#5f4a1e", "#3aff7a": "#1f5534"}[col], 0.4), verts=14), x, -1.36, z, (P / 2, 0, 0)); c.at(tube("hd", [Vector((math.cos(a) * 0.5, 0, math.sin(a) * 0.5)) for a in [P * j / 6 for j in range(7)]], [0.08] * 7, C("#2a2e38", 0.7), 4), x, -1.55, z)
    _icicles(c, [Vector((-H, -0.8, T0)), Vector((H, -0.8, T0))], [0.15, 0.15], 16, big=1.3, lo=0.03, hi=0.97)


# ---------------- polar storm
def weather_station(c):
    _skirt(c, 11.5, 11.5, STONE2, 7, 0.5); wh, rd = C("#e6ebf4", 0.6), C("#e0533f", 0.7); c.at(cyl("dm", 5.0, 3.0, material=wh, verts=20), 0, 0, 2.0); c.at(torus("db", 5.05, 0.22, (0, 0, 3.5), material=rd, seg=20, cseg=5)); c.at(sphere("dt", 4.9, scale=(1, 1, 0.82), material=C("#f6f9ff", 0.5), seg=20, rings=10), 0, 0, 3.5)
    c.at(box("sl", (1.3, 3.0, 5.0), material=C("#2f3a52", 0.4)), 0, -3.2, 5.6, (-0.62, 0, 0)); c.at(tube("tl", [(0, -2.0, 5.4), (0, -5.0, 8.2)], [0.55, 0.42], C("#46506a", 0.5), 10)); gl = C("#ffd98a", 0.3, 0, "#ffb44a", 1.6)
    for a in (-0.9, 0.9): c.at(box("wn", (1.3, 0.2, 0.9), material=gl), math.sin(a) * 5.0, -math.cos(a) * 5.0, 2.1, (0, 0, a))
    x = c.side * -7.4; g = c.g(x, 0)
    for k in range(3): a = 2 * P * k / 3 + 0.5; c.at(tube("ms", [(x + math.cos(a) * 1.3, math.sin(a) * 1.3, g - 1.5), (x, 0, 14.0)], [0.12, 0.08], rd if k else wh, 4))
    for k in range(1, 6): z = k * 2.2; r = 1.3 * (1 - z / 14.0); c.at(torus("mr", r, 0.06, (x, 0, z), material=wh, seg=9, cseg=3))
    cup = [cyl("cc", 0.16, 0.5, rot=(P / 2, 0, 0), material=wh, verts=6)]
    for k in range(3): a = 2 * P * k / 3; cup += [tube("ca", [(0, 0, 0), (math.cos(a) * 1.5, 0, math.sin(a) * 1.5)], [0.06, 0.06], wh, 4), sphere("cb", 0.4, (math.cos(a) * 1.5, 0, math.sin(a) * 1.5), material=rd, seg=8, rings=5)]
    c.spin(cup, (x, -0.35, 13.4), 3.2); c.at(sphere("bc", 0.36, material=C("#ff5a4a", 0.3, 0, "#ff2a2a", 3.0), seg=8, rings=6), x, 0, 14.4)
    c.at(sphere("ds", 1.9, scale=(1, 1, 0.35), material=wh, seg=14, rings=6), c.side * 4.6, -3.6, 7.4, (0.9, 0, 0.4)); c.at(tube("dp", [(c.side * 4.0, -2.6, 3.6), (c.side * 4.6, -3.4, 7.0)], [0.18, 0.14], C("#46506a", 0.5), 6))


def wind_turbines(c):
    wh = C("#f2f5fb", 0.55)
    for k in range(3):
        x = -15 + k * 15.0; y = (k % 2) * 7.0; g = c.g(x, y); H = g + 19.0 + 3.0 * (k % 2); c.at(cyl("tw", 0.95, H - g + 3, material=wh, verts=12, r2=0.5), x, y, (H + g - 3) / 2); c.at(cyl("tb", 1.7, 3.0, material=C(STONE, 0.9), verts=12, r2=1.4), x, y, g - 0.7)
        c.at(box("nc", (1.3, 3.4, 1.4), material=wh, bevel=0.3), x, y - 0.2, H + 0.3); c.at(sphere("bc", 0.24, material=C("#ff5a4a", 0.3, 0, "#ff2a2a", 3.0), seg=8, rings=5), x, y + 0.9, H + 1.2); w = [sphere("hb", 0.72, scale=(1, 1.3, 1), material=wh, seg=12, rings=8)]
        for b in range(3):
            a = 2 * P * b / 3 + k; M = Matrix.Rotation(a, 4, "Y"); q = lambda z, ch, th, m, n: mesh_from(n, [tuple(M @ Vector(v)) for v in [(-ch[0] * 0.35, 0.0, z[0]), (0, -th[0], z[0]), (ch[0] * 0.65, 0.12, z[0]), (0, th[0], z[0]), (-ch[1] * 0.35, 0.0, z[1]), (0, -th[1], z[1]), (ch[1] * 0.65, 0.05, z[1]), (0, th[1], z[1])]], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], material=m)
            w += [q((0.4, 2.2), (0.6, 1.35), (0.22, 0.16), wh, "b0"), q((2.2, 7.4), (1.35, 0.75), (0.16, 0.08), wh, "b1"), q((7.4, 8.4), (0.75, 0.62), (0.08, 0.06), C("#e0533f", 0.7), "b2"), q((8.4, 9.2), (0.62, 0.3), (0.06, 0.03), wh, "b3")]
        c.spin(w, (x, y - 2.3, H + 0.3), 1.1 + 0.15 * k)


# ---------------- above the clouds
def sky_temple(c):
    mb, li, go = C("#f4eefc", 0.6), C("#b9a4ee", 0.6), C("#ffc93a", 0.3, 0.6); c.at(cyl("dr", 9.6, 9.0, material=C("#c9bce6", 0.85), verts=28, r2=10.4), 0, 0, -4.4)
    for k in range(3): c.at(cyl(f"sp{k}", 10.4 - k * 0.85, 0.55, material=mb, verts=28), 0, 0, 0.35 + k * 0.55)
    for k in range(9):
        a = 2 * P * (k + 0.5) / 9; x, y = math.cos(a) * 7.5, math.sin(a) * 7.5; c.at(cyl("cl", 0.68, 8.2, material=mb, verts=12, r2=0.56), x, y, 5.8)
        for z, r, h in ((1.85, 1.0, 0.4), (9.95, 0.95, 0.4)): c.at(cyl("cp", r, h, material=li, verts=12), x, y, z)
    c.at(cyl("en", 8.5, 1.3, material=mb, verts=28), 0, 0, 10.8); c.at(torus("gr", 8.55, 0.17, (0, 0, 10.7), material=go, seg=28, cseg=5)); c.at(cyl("cr", 8.9, 0.4, material=li, verts=28), 0, 0, 11.6)
    n, m = 24, 7; V = [(math.cos(2 * P * k / n) * 7.9 * math.cos(P / 2 * i / m), math.sin(2 * P * k / n) * 7.9 * math.cos(P / 2 * i / m), 11.8 + 5.4 * math.sin(P / 2 * i / m)) for i in range(m) for k in range(n)] + [(0, 0, 17.2)]
    c.at(mesh_from("do", V, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(m - 1) for k in range(n)] + [((m - 1) * n + k, (m - 1) * n + (k + 1) % n, m * n) for k in range(n)], material=li))
    for k in range(8): a = 2 * P * k / 8; c.at(tube("rb", [Vector((math.cos(a) * 8.0 * math.cos(P / 2 * i / 7), math.sin(a) * 8.0 * math.cos(P / 2 * i / 7), 11.85 + 5.45 * math.sin(P / 2 * i / 7))) for i in range(8)], [0.14] * 8, go, 4))
    gl = C("#ffe6ff", 0.2, 0, "#ffc0ff", 2.4); c.at(sphere("ob", 1.15, material=gl, seg=14, rings=9), 0, 0, 18.4); c.at(sphere("oi", 1.5, material=gl, seg=14, rings=9), 0, 0, 5.4); c.at(cyl("al", 1.1, 2.6, material=mb, verts=10, r2=0.7), 0, 0, 2.7)


def floating_isles(c):
    spec = [(c.side * -13, -10, 9, 4.6), (c.side * 2, -2, 15, 7.0), (c.side * -9, 16, 20, 5.4), (c.side * 12, 12, 11, 4.8), (c.side * -20, 6, 13, 3.4)]
    for q, (x, y, z, r) in enumerate(spec):
        rk, tp = C(["#8f82b8", "#9a86b0", "#8590c0"][q % 3], 0.95), C("#f2f0ff", 0.85); prof = [(0.0, 0.10), (0.55, 0.08), (0.92, 0.0), (1.0, -0.12), (0.86, -0.42), (0.56, -0.85), (0.26, -1.25), (0.0, -1.6)]; n = 14; parts = []; V = []
        for t, h in prof[1:-1]:
            for k in range(n): a = 2 * P * k / n; w = 1 + 0.22 * noise.noise(Vector((math.cos(a) * 1.4 + q * 7, math.sin(a) * 1.4, h))) + (0.16 * noise.noise(Vector((k * 1.9, h * 5, q))) if h < -0.2 else 0); V.append((math.cos(a) * r * t * w, math.sin(a) * r * t * w, r * h * (1 + (0.25 * noise.noise(Vector((k * 0.9, q, 3))) if h < -0.2 else 0))))
        m = len(prof) - 2; ring = lambda i, k: i * n + k % n; top = [(0, 1, 2)]; V1 = V[: 2 * n] + [(0, 0, r * 0.10)]
        parts.append(mesh_from("tp", V1, [(2 * n, k, (k + 1) % n) for k in range(n)] + [(k, n + k, n + (k + 1) % n, (k + 1) % n) for k in range(n)], material=tp)); V2 = V[n:] + [(0, 0, -1.6 * r)]; m2 = m - 1
        parts.append(mesh_from("rk", V2, [(i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n) for i in range(m2 - 1) for k in range(n)] + [((m2 - 1) * n + k, m2 * n, (m2 - 1) * n + (k + 1) % n) for k in range(n)], material=rk))
        for j in range(3 if r > 4 else 2):
            a = q + j * 2.2; tx, ty, h = math.cos(a) * r * 0.45, math.sin(a) * r * 0.45, 1.5 + 0.6 * (j % 2); parts.append(tube("tk", [(tx, ty, 0), (tx + 0.2, ty, h)], [0.24, 0.14], C("#7a5a5a", 0.9), 5))
            for u, v, w, s in ((0, 0, 0.5, 1.15), (0.8, 0.2, 0.1, 0.8), (-0.7, 0.4, 0.2, 0.85), (0.1, -0.7, 0.25, 0.75)): parts.append(sphere("bl", s * (r / 6.0 + 0.25), (tx + 0.2 + u, ty + v, h + w), material=C(["#f7a8cc", "#ffc2dc", "#d9a8f2"][j % 3], 0.85), seg=9, rings=6))
        if q in (0, 1):
            a = -P / 2 + 0.35; ex, ey = math.cos(a) * r * 0.98, math.sin(a) * r * 0.98; F0 = [(ex - 0.7, ey, 0.1), (ex + 0.7, ey, 0.1), (ex - 0.75, ey - 0.7, -1.2), (ex + 0.75, ey - 0.7, -1.2), (ex - 0.6, ey - 0.95, -5.0), (ex + 0.6, ey - 0.95, -5.0), (ex, ey - 1.1, -r * 2.2)]; parts.append(mesh_from("wf", F0, [(0, 2, 3, 1), (2, 4, 5, 3), (4, 6, 5), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)], material=C("#cfeeff", 0.3)))
        c.bob(parts, (x, y, z), 0.5 + 0.12 * q, 0.45 + 0.07 * q)


def star_gate(c):
    r = 0.95; R = (c.half + 2.6) / 0.93; zc = R * 0.36; go = C("#ffc93a", 0.35, 0.5); gl = C("#fff4c0", 0.3, 0, "#ffe89a", 2.4); li = C("#a58be6", 0.6)
    c.at(torus("rg", R, r, material=go, seg=44, cseg=8), 0, 0, zc, (P / 2, 0, 0)); c.at(torus("ri", R - r - 0.15, 0.2, material=gl, seg=44, cseg=5), 0, 0, zc, (P / 2, 0, 0))
    for k in range(20):
        a = -0.30 + (P + 0.60) * k / 19; x, z = math.cos(a) * R, zc + math.sin(a) * R
        if k % 3 == 1: c.at(_star("st", 1.75 if k == 10 else 1.35, 0.42, gl), x, -r - 0.15, z)
        else: c.at(box("bn", (0.55, 2 * r + 0.35, 2 * r + 0.45), material=li, bevel=0.1), x, 0, z, (0, -a + P / 2, 0))
    c.at(_star("tp", 2.6, 0.5, gl), 0, 0, zc + R + 3.0); c.at(cyl("ts", 0.5, 1.6, material=go, verts=8, r2=0.2), 0, 0, zc + R + 1.2)
    for s in (-1, 1):
        x = s * math.cos(math.asin(0.36)) * R; g = c.g(x, 0)
        for w, h, z in ((4.6, 5.0, -1.9), (3.4, 1.3, 1.0), (2.6, 1.0, 2.0)): c.at(box("pd", (w, w, h), material=C("#efe8fb", 0.8) if w != 3.4 else li, bevel=0.12), x, 0, g + z)
        for k in range(4): y = (k - 1.5) * 2.6; h = 2.2 + 1.8 * c.rng.random(); q = x + s * (2.8 + 0.8 * (k % 2)); c.at(cyl("cr", 0.55, h + 2, material=C(["#c7a6ff", "#9fd0ff"][k % 2], 0.12), verts=6, r2=0.05), q, y, c.g(q, y) + h / 2 - 1, (0.15 * (k - 1.5), s * 0.2, k))


BUILD = {f.__name__: f for f in (covered_bridge, watermill, clocktower, ice_castle, ice_bridge, ice_spires, obsidian_arch, pagoda, ferris_wheel, hollow_trunk, treehouse, mushroom_ring, water_tower, station_hall, signal_bridge, weather_station, wind_turbines, sky_temple, floating_isles, star_gate)}
SPAN = {"ice_bridge", "obsidian_arch", "hollow_trunk", "signal_bridge", "star_gate"}   # stand over the course
