"""Sculpted rider bodies: fused clothing with folds, smooth-skinned joints, sculpted hair, layered headwear and faces.
Rest pose, joint positions and proportions of the skeleton stay those expected by build_riders.build_armature."""
import math
from mathutils.bvhtree import BVHTree
import bpy, bmesh
from mathutils import Vector, noise
from lib import *
from sculpt import tube, bezier, fuse, folds, skin, bake

P = math.pi
YAW = math.radians(35)
F = Vector((math.sin(YAW), -math.cos(YAW), 0))
U = Vector((0, 0, 1))
R = F.cross(U).normalized()

# clothing cut per rider: puffer (quilted), shell (smooth technical jacket), hoodie (soft, kangaroo pocket)
CUT = {"niko": "hoodie", "mika": "puffer", "taro": "shell", "luna": "puffer", "boro": "puffer", "yuki": "shell",
       "zed": "shell", "kaito": "shell", "pippa": "puffer"}


def C(h, r=0.7, m=0.0, e=None, es=1.0):
    return mat("R_" + h.strip("#") + f"_{int(r*100)}_{int(m*10)}" + (f"_e{e}{es}" if e else ""), hexc(h), r, m, hexc(e) if e else None, es)


def shade(h, k):
    """Hex colour scaled in value (k<1 darker, k>1 towards white)."""
    v = [int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    v = [x * k if k <= 1 else x + (255 - x) * (k - 1) for x in v]
    return "#%02x%02x%02x" % tuple(int(max(0, min(255, x))) for x in v)


def fr(o, extra=0.0):
    """Turn an object built facing -Y towards the character's front."""
    o.rotation_euler = (o.rotation_euler[0], o.rotation_euler[1], YAW + extra)
    return o


def facing(o, d):
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(d).normalized())
    return o


def _strap(chest, bw, k, side):
    pts = [(-0.2, 0.1, 0.12), (-0.06, 0.115, 0.22), (0.06, 0.115, 0.21), (0.15, 0.115, 0.13), (0.2, 0.12, 0.03), (0.17, 0.15, -0.07), (0.06, 0.2, -0.12), (-0.1, 0.2, -0.12)]
    return [chest + F * f * k + R * side * r * k + U * u * k for f, r, u in pts]


def build_mesh(rid, s):
    k = s["scale"]; bw = s["bw"]; hr = s["hr"] * k * 1.03
    H = Vector((0, 0, 0.60 * k))
    chest = H + U * 0.26 * k
    neck = H + U * 0.44 * k
    hc = neck + U * hr * 0.93
    cut = CUT[rid]
    skin_m = C(s["skin"], 0.6); jacket = C(s["jacket"], 0.8); accent = C(s["accent"], 0.75); pants = C(s["pants"], 0.85)
    trim = C(shade(s["jacket"], 0.62), 0.8)
    parts = []

    def rigid(o, bone):
        if o.modifiers:
            apply_all(o)
        apply_transform(o)
        g = o.vertex_groups.new(name=bone); g.add([v.index for v in o.data.vertices], 1.0, "REPLACE")
        parts.append(o); return o

    def at(f=0.0, r=0.0, u=0.0, c=hc, q=hr):
        return c + (F * f + R * r + U * u) * q

    # ------------------------------------------------------------ torso
    torso_caps = {"hips": (H - U * 0.02 * k, H + U * 0.07 * k, 0.2 * bw * k), "spine": (H + U * 0.2 * k, neck - U * 0.06 * k, 0.21 * bw * k)}
    vol = [sphere("t0", 1, chest + U * 0.02 * k, scale=(0.245 * bw * k, 0.205 * bw * k, 0.23 * k), seg=24, rings=16),
           sphere("t1", 1, H + U * 0.12 * k, scale=(0.225 * bw * k, 0.205 * bw * k, 0.19 * k), seg=24, rings=16),
           sphere("t2", 1, neck - U * 0.05 * k, scale=(0.17 * bw * k, 0.13 * bw * k, 0.09 * k), seg=20, rings=12)]
    for side in (-1, 1):
        vol.append(sphere(f"ts{side}", 0.098 * k * bw, chest + R * side * 0.2 * bw * k + U * 0.1 * k, seg=16, rings=10))
    for o in vol:
        o.rotation_euler = (0, 0, YAW)
    if cut == "puffer":
        def disp(co, n):
            z = (co.z - H.z) / k
            band = abs(math.sin((z + 0.02) * P / 0.118))
            return (0.027 * band ** 0.5 - 0.015) * k * (1 - abs(n.z) * 0.7) + folds(0.004, 16)(co, n)
    elif cut == "hoodie":
        disp = folds(0.012, 7, (1, 1, 1.9), 3)
    else:
        disp = folds(0.008, 8, (1, 1, 1.5), 9)
    parts.append(skin(fuse(vol, "torso", jacket, 0.013, 3, 2300 if cut == "puffer" else 1000, disp), torso_caps))
    # hem, collar, zip, pockets, back panel
    hem = torus("hem", 0.2 * bw * k, 0.034 * k, H + U * 0.005 * k, material=accent, seg=26, cseg=8)
    hem.scale = (1.06, 0.96, 1.15); hem.rotation_euler = (0, 0, YAW); rigid(hem, "hips")
    if not s.get("scarf"):
        cl = tube("collar", [neck - U * 0.05 * k, neck + U * 0.0 * k, neck + U * 0.045 * k], [0.15 * k, 0.135 * k, 0.145 * k], accent, 20)
        rigid(cl, "spine")
    zp = tube("zip", [chest + F * (0.2 * bw * k + dx) + U * dz * k for dx, dz in ((-0.028, -0.2), (0.006, -0.1), (0.014, 0.0), (0.002, 0.09), (-0.04, 0.16))],
              [0.017 * k] * 5, C("#d9dee6", 0.35, 0.8), 6)
    if cut != "hoodie":
        rigid(zp, "spine")
        for side in (-1, 1):
            pz = tube(f"pocket{side}", [chest + F * 0.2 * bw * k + R * side * 0.10 * bw * k - U * 0.05 * k, chest + F * 0.178 * bw * k + R * side * 0.15 * bw * k - U * 0.14 * k],
                      [0.014 * k, 0.014 * k], trim, 6)
            rigid(pz, "spine")
    else:
        for o in [zp]:
            bpy.data.objects.remove(o)
        kp = sphere("kpocket", 1, chest + F * 0.165 * bw * k - U * 0.12 * k, scale=(0.14 * k, 0.055 * k, 0.075 * k), material=trim, seg=16, rings=10)
        rigid(fr(kp), "spine")
        hood = sphere("hoodback", 1, neck - F * 0.13 * k - U * 0.01 * k, scale=(0.17 * k, 0.095 * k, 0.1 * k), material=jacket, seg=18, rings=12)
        rigid(fr(hood), "spine")
        for side in (-1, 1):
            rigid(tube(f"cord{side}", bezier(neck + F * 0.12 * k + R * side * 0.05 * k, neck + F * 0.2 * k + R * side * 0.055 * k - U * 0.05 * k, neck + F * 0.2 * bw * k + R * side * 0.05 * k - U * 0.15 * k, 5), [0.0085 * k] * 5, C("#ffffff", 0.8), 6), "spine")
    # number / emblem: a disc on the back and a chest badge
    rigid(facing(cyl("badge", 0.034 * k, 0.012, chest + F * 0.205 * bw * k + R * 0.095 * k + U * 0.065 * k, material=accent, verts=18), F + R * 0.35), "spine")
    rigid(facing(cyl("backdisc", 0.095 * k, 0.014, chest - F * 0.212 * bw * k + U * 0.01 * k, material=accent, verts=28), -F), "spine") if not s.get("backpack") else None
    rigid(facing(cyl("backdisc2", 0.062 * k, 0.018, chest - F * 0.213 * bw * k + U * 0.01 * k, material=C("#ffffff", 0.7), verts=5), -F), "spine") if not s.get("backpack") else None
    if s.get("pads"):
        neon = C("#00e0ff", 0.3, 0, "#00e0ff", 2.0)
        for side in (-1, 1):
            pd = sphere(f"pad{side}", 1, chest + R * side * 0.245 * bw * k + U * 0.135 * k, scale=(0.105 * k, 0.12 * k, 0.055 * k), material=C(s["accent"], 0.3), seg=18, rings=10)
            pd.rotation_euler = (0, side * 0.35, YAW); rigid(pd, "spine")
            rigid(tube(f"padl{side}", [chest + R * side * 0.24 * bw * k + U * 0.19 * k + F * 0.09 * k, chest + R * side * 0.255 * bw * k + U * 0.198 * k, chest + R * side * 0.24 * bw * k + U * 0.19 * k - F * 0.09 * k], [0.011 * k] * 3, neon, 6), "spine")
        rigid(tube("chestl", [chest + F * 0.208 * bw * k + R * 0.02 * k + U * 0.02 * k, chest + F * 0.2 * bw * k + R * 0.12 * k - U * 0.01 * k], [0.011 * k] * 2, neon, 6), "spine")
    if s.get("backpack"):
        bc = C("#c98a32", 0.8); bd = C("#8f5a20", 0.8); green = C("#5a8a3a", 0.85)
        bp = fuse([fr(box("bp0", (0.27 * k, 0.16 * k, 0.31 * k), chest - F * 0.275 * bw * k, bevel=0.05, segs=3)), fr(sphere("bp1", 1, chest - F * 0.31 * bw * k - U * 0.05 * k, scale=(0.13 * k, 0.09 * k, 0.12 * k)))], "bp", bc, 0.016, 5, 380, folds(0.007, 9))
        rigid(bp, "spine")
        rigid(fr(sphere("bpf", 1, chest - F * 0.28 * bw * k + U * 0.135 * k, scale=(0.15 * k, 0.1 * k, 0.045 * k), material=bd, seg=16, rings=8)), "spine")
        rigid(cyl("bproll", 0.055 * k, 0.34 * k, chest - F * 0.27 * bw * k + U * 0.215 * k, rot=(0, P / 2, YAW), material=green, verts=14), "spine")
        tb = [o for o in parts if o.name == "torso"][0]
        tbv = BVHTree.FromPolygons([v.co[:] for v in tb.data.vertices], [p.vertices[:] for p in tb.data.polygons])

        def out(p):
            c0 = Vector((chest.x, chest.y, min(p.z, chest.z + 0.1 * k))); d = (p - c0).normalized()
            loc, _n, _i, _d = tbv.ray_cast(c0 + d * 1.5, -d)
            return loc + d * 0.012 * k if loc is not None else p
        for side in (-1, 1):
            rigid(tube(f"strap{side}", [out(q) for q in _strap(chest, bw, k, side)] if True else [chest - F * 0.2 * bw * k + R * side * 0.1 * k + U * 0.15 * k, chest + R * side * 0.115 * k + U * 0.2 * k, chest + F * 0.17 * bw * k + R * side * 0.115 * k + U * 0.1 * k, chest + F * 0.185 * bw * k + R * side * 0.13 * k - U * 0.04 * k, chest + R * side * 0.215 * bw * k - U * 0.1 * k],
                       [0.026 * k] * 8, bd, 8, 0.55, None), "spine")
    if s.get("fur"):
        fp = [sphere(f"fu{i}", 0.058 * k * (0.85 + 0.3 * abs(noise.noise(Vector((i * 1.7, 0, 0))))), neck - U * 0.035 * k + (F * math.cos(a) + R * math.sin(a) * 1.15) * 0.145 * k * bw, seg=10, rings=7) for i, a in enumerate([j * 2 * P / 15 for j in range(15)])]
        rigid(fuse(fp, "furc", C("#f2eee6", 0.95), 0.014, 1, 900, lambda co, n: 0.014 * noise.noise(co * 42)), "spine")
    if s.get("scarf"):
        sc = C(s["scarf"], 0.85)
        t1 = torus("sc1", 0.128 * k, 0.044 * k, neck + U * 0.02 * k, material=sc, seg=22, cseg=8); t2 = torus("sc2", 0.12 * k, 0.04 * k, neck + U * 0.058 * k - F * 0.004, rot=(0.12, 0.08, 0), seg=22, cseg=8)
        rigid(fuse([t1, t2], "scarf", sc, 0.013, 3, 900, folds(0.008, 12)), "spine")
        kn = neck + U * 0.02 * k - F * 0.12 * k - R * 0.09 * k
        for j, (dr, dz) in enumerate(((-0.10, 0.10), (-0.24, 0.0))):
            pts = [kn + (-F * (0.13 * i) + R * dr * i * 0.42 + U * (dz * i * 0.3 + 0.03 * math.sin(i * 1.5 + j))) * k for i in range(6)]
            rigid(tube(f"stail{j}", pts, [0.03 * k, 0.045 * k, 0.05 * k, 0.052 * k, 0.05 * k, 0.035 * k], sc, 8, 0.28, R), "spine")

    # ------------------------------------------------------------ arms
    for side, sn in ((1, "R"), (-1, "L")):
        sh = chest + R * side * 0.24 * bw * k + U * 0.1 * k
        el = sh + R * side * 0.08 * k - U * 0.2 * k + F * 0.03 * k
        wr = el + R * side * 0.03 * k - U * 0.18 * k + F * 0.06 * k
        d = (wr - el).normalized()
        inn = sh - R * side * 0.07 * bw * k - U * 0.01 * k
        path = [inn, sh, sh.lerp(el, 0.5), el, el.lerp(wr, 0.5), wr - d * 0.012]
        rad = [x * k for x in (0.092, 0.103, 0.093, 0.088, 0.086, 0.078)]
        if cut == "puffer":
            L = (el - sh).length + (wr - el).length
            def ad(co, n, sh=sh, el=el, wr=wr, L=L):
                t = (co - sh).dot((wr - sh).normalized())
                return (0.017 * abs(math.sin(t / L * P * 4.0)) ** 0.5 - 0.010) * k
        else:
            ad = folds(0.011, 9, (1, 1, 1.6), 5 + side)
        sl = fuse([tube(f"arm{sn}", path, rad, None, 16)] + [sphere(f"aj{sn}{i}", rr, pp, seg=14, rings=10) for i, (pp, rr) in enumerate(((sh, 0.104 * k), (el, 0.089 * k)))],
                  f"sleeve{sn}", jacket, 0.013, 3, 900 if cut == "puffer" else 420, ad)
        parts.append(skin(sl, {"spine": (inn - R * side * 0.04 * k, inn, 0.075 * k), f"upperarm.{sn}": (sh, el, 0.09 * k), f"forearm.{sn}": (el + d * 0.01, wr, 0.085 * k)}, 0.03))
        # contrast sleeve band, cuff
        if cut != "puffer":
            rigid(tube(f"band{sn}", [sh.lerp(el, 0.42), sh.lerp(el, 0.62)], [0.1 * k, 0.098 * k], accent, 18), f"upperarm.{sn}")
        rigid(tube(f"cuff{sn}", [wr - d * 0.055, wr - d * 0.03, wr + d * 0.012], [0.082 * k, 0.09 * k, 0.076 * k], accent, 18), f"forearm.{sn}")
        if s.get("wraps"):
            for wi in range(4):
                c0 = wr - d * (0.075 + wi * 0.026) * k
                w = torus(f"wrap{sn}{wi}", 0.086 * k, 0.012 * k, c0, material=C(s["wraps"], 0.9), seg=18, cseg=6)
                facing(w, d + R * 0.15 * (-1) ** wi); rigid(w, f"forearm.{sn}")
        # mitten: palm + finger curl + thumb
        g = 1.42 if s.get("big_gloves") else 1.12
        gc = wr + d * 0.055 * k * g
        gl = [sphere(f"g0{sn}", 1, gc, scale=(0.066 * k * g, 0.058 * k * g, 0.07 * k * g), seg=16, rings=10), sphere(f"g1{sn}", 1, gc + d * 0.048 * k * g + F * 0.018 * k, scale=(0.06 * k * g, 0.056 * k * g, 0.05 * k * g), seg=16, rings=10),
              tube(f"g2{sn}", [gc + F * 0.02 * k - R * side * 0.03 * k, gc + F * 0.075 * k * g - R * side * 0.035 * k + d * 0.02 * k, gc + F * 0.088 * k * g - R * side * 0.03 * k + d * 0.052 * k], [0.03 * k * g, 0.029 * k * g, 0.021 * k * g], None, 10)]
        rigid(fuse(gl, f"glove{sn}", C(s["glove"], 0.8), 0.011, 4, 300), f"hand.{sn}")
        gb = torus(f"gband{sn}", 0.06 * k * g, 0.015 * k * g, wr + d * 0.018 * k, material=C(shade(s["glove"], 0.6), 0.7), seg=18, cseg=6)
        rigid(facing(gb, d), f"hand.{sn}")

    # ------------------------------------------------------------ legs + boots
    foot = {"R": Vector((0, -0.24, 0.11)), "L": Vector((0, 0.24, 0.11))}
    hipj = {"R": H + R * 0.1 * bw * k, "L": H - R * 0.1 * bw * k}
    knees = {}
    pel = sphere("pelvis", 1, H - U * 0.015 * k, scale=(0.2 * bw * k, 0.178 * bw * k, 0.125 * k), material=pants, seg=20, rings=12)
    rigid(fr(pel), "hips")
    for sn in ("R", "L"):
        a, b = hipj[sn], foot[sn]
        mid = (a + b) / 2 + F * 0.12 * k
        knees[sn] = mid
        ank = b + U * 0.09
        path = [a + U * 0.03 * k, a.lerp(mid, 0.5), mid, mid.lerp(ank, 0.5), ank + U * 0.03, ank - U * 0.012]
        rad = [x * k for x in (0.125 * min(bw, 1.15), 0.12, 0.112, 0.112, 0.124, 0.118)]
        lg = fuse([tube(f"leg{sn}", path, rad, None, 18), sphere(f"kn{sn}", 0.115 * k, mid, seg=16, rings=10)], f"pant{sn}", pants, 0.014, 4, 560,
                  lambda co, n, z0=ank.z: folds(0.014 if co.z < z0 + 0.16 * k else 0.009, 10, (1, 1, 2.2), 2)(co, n))
        parts.append(skin(lg, {"hips": (H, H + U * 0.05 * k, 0.12 * k), f"thigh.{sn}": (a, mid, 0.115 * k), f"shin.{sn}": (mid, ank, 0.115 * k)}, 0.032))
        out = (a - H).normalized()   # side stripe
        rigid(tube(f"kpatch{sn}", [mid + F * 0.092 * k + U * 0.055 * k, mid + F * 0.108 * k, mid + F * 0.092 * k - U * 0.06 * k], [0.035 * k, 0.052 * k, 0.035 * k], C(shade(s["pants"], 0.68) if not s.get("pouch") else "#22242c", 0.8), 10, 0.35, F), f"shin.{sn}")
        if s.get("pouch") and sn == "R":
            pp = (a + mid) / 2 + R * 0.125 * k
            rigid(fr(box("legpouch", (0.06 * k, 0.12 * k, 0.12 * k), pp, material=C("#5a4632", 0.85), bevel=0.018, segs=3)), f"thigh.{sn}")
            rigid(facing(torus("legstrap", 0.128 * k, 0.012 * k, (a + mid) / 2, material=C("#2a2a30", 0.6), seg=20, cseg=6), mid - a), f"thigh.{sn}")
        X = Vector((1, 0, 0)); bc = C(s["boots"], 0.5)
        bt = fuse([sphere(f"b0{sn}", 1, b + X * 0.085 * k - U * 0.012, scale=(0.105 * k, 0.082 * k, 0.062 * k), seg=16, rings=10), sphere(f"b1{sn}", 1, b - X * 0.04 * k, scale=(0.095 * k, 0.084 * k, 0.068 * k), seg=16, rings=10),
                   cyl(f"b2{sn}", 0.088 * k, 0.14 * k, b - X * 0.02 * k + U * 0.05, verts=18)], f"boot{sn}", bc, 0.012, 4, 340)
        rigid(bt, f"ik.{sn}")
        rigid(box(f"sole{sn}", (0.31 * k, 0.17 * k, 0.034), b - U * 0.066 + X * 0.022, material=C("#f4f4f0" if s["boots"] != "#ffffff" else "#30323a", 0.7), bevel=0.014, segs=2), f"ik.{sn}")
        for j, (x, z) in enumerate(((0.1, 0.045), (0.02, 0.085))):   # binding straps over the toe and ankle
            rigid(tube(f"strap{sn}{j}", [b + X * x * k + Vector((0, y * k, zz)) for y, zz in ((-0.095, -0.045), (-0.088, z * 0.6), (-0.04, z + 0.022), (0.04, z + 0.022), (0.088, z * 0.6), (0.095, -0.045))], [0.021 * k] * 6, C("#23252e", 0.4), 6, 0.4, U), f"ik.{sn}")
        rigid(tube(f"high{sn}", [b - X * 0.125 * k - U * 0.05, b - X * 0.14 * k + U * 0.05, b - X * 0.135 * k + U * 0.15 * k], [0.05 * k, 0.066 * k, 0.05 * k], C("#23252e", 0.4), 12, 0.3, X), f"ik.{sn}")

    # ------------------------------------------------------------ head
    rigid(cyl("neck", 0.075 * k, 0.12 * k, neck, material=skin_m, verts=14), "head")
    hv = [sphere("h0", 1, hc + U * hr * 0.06, scale=(hr * 0.98, hr * 0.94, hr * 0.92), seg=28, rings=18), sphere("h1", 1, at(0.14, 0, -0.38), scale=(hr * 0.74, hr * 0.68, hr * 0.52), seg=22, rings=14)]
    for side in (-1, 1):
        hv.append(sphere(f"hck{side}", hr * 0.3, at(0.5, side * 0.44, -0.33), seg=14, rings=10))
        ea = sphere(f"he{side}", 1, at(-0.06, side * 0.97, -0.08), scale=(hr * 0.1, hr * 0.16, hr * 0.21), seg=12, rings=8); hv.append(ea)
    for o in hv:
        o.rotation_euler = (0, 0, YAW)
    hv.append(sphere("hn", hr * 0.105, at(0.95, 0, -0.17), seg=12, rings=8))
    head = fuse(hv, "headskin", skin_m if s["head"] != "visor_helmet" else C("#23252e", 0.8), 0.0125, 5, 1100)
    rigid(head, "head")
    bvh = BVHTree.FromPolygons([v.co[:] for v in head.data.vertices], [p.vertices[:] for p in head.data.polygons])

    def surf(r, u, lift=0.0):
        """Point on the face at lateral r / height u (head radii), plus its normal."""
        o = at(3.0, r, u)
        loc, n, _i, _d = bvh.ray_cast(o, -F)
        if loc is None:
            return at(0.8, r, u), F.copy()
        return loc + n * lift * hr, n

    def decal(name, r, u, w, h, material, lift=0.012, thick=0.05, roll=0.0, bone="head"):
        """Lens-shaped patch that hugs the face."""
        big = max(w, h) > 0.14
        o = sphere(name, 1, (0, 0, 0), scale=(w * hr, thick * hr, h * hr), material=material, seg=16 if big else 10, rings=8 if big else 6)
        apply_transform(o)
        bm = bmesh.new(); bm.from_mesh(o.data)   # only the visible front half
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > 0.012 * hr], context="VERTS"); bm.to_mesh(o.data); bm.free()
        p, n = surf(r, u, lift)
        a = math.atan2(n.dot(R), n.dot(F))
        o.rotation_euler = (0, roll, YAW + a * 0.85)
        o.location = p
        return rigid(o, bone)

    masked = s["head"] == "visor_helmet"
    if not masked:
        white = C("#fdfdff", 0.25); dark = C("#17131c", 0.3); hl = C("#ffffff", 0.2, 0, "#ffffff", 0.7)
        iris2 = {"niko": "#a8642c", "mika": "#8a4a2a", "taro": "#a87018", "luna": "#9a4af0", "boro": "#4a9a3a", "yuki": "#2a7af0", "kaito": "#f0961a", "pippa": "#e0489a"}.get(rid, "#8a5a30")
        for side in (-1, 1):
            ex, ey = side * 0.36, 0.02
            decal(f"lash{side}", ex + side * 0.018, ey + 0.045, 0.215, 0.268, dark, 0.0, 0.10)
            decal(f"eye{side}", ex, ey, 0.205, 0.268, white, 0.02, 0.105)
            decal(f"iris{side}", ex - side * 0.018, ey - 0.018, 0.15, 0.206, C(shade(iris2, 0.55), 0.25), 0.075, 0.07)
            decal(f"iris2{side}", ex - side * 0.018, ey - 0.032, 0.128, 0.178, C(iris2, 0.25), 0.088, 0.065)
            decal(f"iris3{side}", ex - side * 0.018, ey - 0.1, 0.092, 0.085, C(shade(iris2, 1.45), 0.25), 0.1, 0.06)
            decal(f"pupil{side}", ex - side * 0.018, ey + 0.0, 0.066, 0.1, C("#0c0a12", 0.2), 0.108, 0.058)
            decal(f"hl{side}", ex - side * 0.018 + 0.06, ey + 0.085, 0.052, 0.06, hl, 0.135, 0.045)
            decal(f"hlb{side}", ex - side * 0.018 - 0.05, ey - 0.095, 0.026, 0.028, hl, 0.135, 0.04)
            # brow: tapered arc
            bpts = [surf(side * (0.17 + 0.105 * i), 0.375 + 0.055 * math.sin(i / 4 * P) - 0.012 * i * (1.6 if rid in ("taro", "kaito", "zed", "niko") else 0.4) * (-0.4), 0.035)[0] for i in range(5)]
            rigid(tube(f"brow{side}", bpts, [hr * x for x in (0.028, 0.05, 0.05, 0.04, 0.016)], C(shade(s["hair"], 0.85) if s["hair"] != "#e8e0ff" else "#b9a8e8", 0.8), 8), "head")
            decal(f"cheek{side}", side * 0.56, -0.27, 0.115, 0.075, C(shade(s["skin"], 0.93) if False else {"#c8946a": "#d0805c", "#d8a27a": "#dc8a68"}.get(s["skin"], "#f6a896"), 0.7), 0.012, 0.03)
        # smile: dark open mouth with a teeth band and tongue for the outgoing ones, a clean grin line for the others
        openm = rid in ("niko", "pippa", "boro", "luna")
        if openm:
            decal("mouth", 0, -0.44, 0.155, 0.105, C("#7a2430", 0.5), 0.0, 0.05)
            decal("teeth", 0, -0.392, 0.118, 0.034, C("#ffffff", 0.3), 0.02, 0.05)
            decal("tongue", 0, -0.495, 0.085, 0.036, C("#e8707a", 0.5), 0.02, 0.05)
        else:
            n_ = 7
            mp = [surf((i / (n_ - 1) - 0.5) * 0.36 + (0.03 if rid in ("kaito", "taro") else 0), -0.40 - 0.06 * math.cos((i / (n_ - 1) - 0.5) * P) + (0.02 * (i / 6) if rid in ("kaito", "taro") else 0), 0.004)[0] for i in range(n_)]
            rigid(tube("mouth", mp, [hr * x for x in (0.012, 0.02, 0.024, 0.026, 0.024, 0.02, 0.012)], C("#7a2430", 0.5), 6), "head")

    # ------------------------------------------------------------ hair and headwear
    hair = C(s["hair"], 0.55)
    style = s["head"]

    def cap(name, rad, up=0.1, back=0.06, cut_u=-0.1, front_u=0.34, sc=(1, 1, 0.94)):
        """Skull cap with a hairline: high over the forehead, low at the nape."""
        o = sphere(name, 1, at(-back, 0, up), scale=(hr * rad * sc[0], hr * rad * sc[1], hr * rad * sc[2]), seg=30, rings=20)
        o.rotation_euler = (0, 0, YAW); apply_transform(o)
        for v in o.data.vertices:
            d = v.co - hc; f = d.dot(F) / hr
            line = (cut_u + (front_u - cut_u) * max(0.0, min(1.0, (f + 0.25) / 0.8))) * hr
            if d.dot(U) < line:
                v.co += U * (line - d.dot(U)); 
                q = v.co - hc; h = Vector((q.x, q.y, 0))
                v.co -= h * 0.10
        return o

    def lock(name, f, r, u, df, dr, du, L, w, bend=(0, 0, -0.3), fl=0.55, n=6):
        """Hair lock from a head-relative root along a direction, bending; tapers to a point."""
        p0 = at(f, r, u); d = (F * df + R * dr + U * du).normalized() * hr * L
        p1 = p0 + d * 0.55; p2 = p0 + d + (F * bend[0] + R * bend[1] + U * bend[2]) * hr * L * 0.6
        rad = [hr * w * x for x in ((0.85, 1.0, 0.92, 0.7, 0.4, 0.06) if n == 6 else (1, 1, .9, .7, .3))]
        o = (p0 - hc)
        return tube(name, bezier(p0, p1, p2, n), rad, None, 10, fl, o)

    N_S = 26

    def gear_radius(u0, dip, limit=1.06):
        """Outermost headgear radius (head radii) around the head at height u0 (dipping at the back), smoothed."""
        gear = [o for o in parts if o.name.split(".")[0] in ("hair", "beanie", "brim", "helmet", "hat", "wool", "bhat", "fur", "headskin")]
        trees = [BVHTree.FromPolygons([v.co[:] for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons]) for o in gear]
        rs = []
        for i in range(N_S):
            a = 2 * P * i / N_S; d = F * math.cos(a) + R * math.sin(a)
            o = hc + U * (u0 - dip * (1 - math.cos(a)) / 2) * hr + d * hr * 3
            hit = [3 - t.ray_cast(o, -d)[3] / hr for t in trees if t.ray_cast(o, -d)[0] is not None]
            rs.append(max(hit) if hit else 0.8)
        med = sorted(rs)[N_S // 2]
        rs = [min(r, med * limit) for r in rs]
        return [(rs[i - 1] + 2 * rs[i] + rs[(i + 1) % N_S]) / 4 for i in range(N_S)]

    def gear_band(name, rs, u0, dip, half, thick, material):
        vs, fs = [], []
        for i in range(N_S):
            a = 2 * P * i / N_S; d = F * math.cos(a) + R * math.sin(a); u = u0 - dip * (1 - math.cos(a)) / 2
            for dr, du in ((-0.03, -half), (thick, -half * 0.8), (thick, half * 0.8), (-0.03, half)):
                vs.append(hc + (d * (rs[i] + dr) + U * (u + du)) * hr)
        for i in range(N_S):
            a, b = i * 4, ((i + 1) % N_S) * 4
            fs += [(a + q, b + q, b + q + 1, a + q + 1) for q in range(3)]
        return mesh_from(name, vs, fs, material=material)

    if style in ("spiky", "ninja"):
        vol = [cap("hc", 1.045, 0.1, 0.05, -0.32, 0.42)]
        if style == "spiky":
            rows = [(0.55, 0, 0.72, 0.55, 0.1, 1.0, 0.72, 0.24), (0.5, 0.36, 0.68, 0.45, 0.55, 0.95, 0.66, 0.22), (0.5, -0.36, 0.68, 0.45, -0.5, 0.95, 0.7, 0.22), (0.05, 0.62, 0.66, 0.0, 1.0, 0.8, 0.62, 0.22), (0.05, -0.62, 0.66, 0.0, -1.0, 0.8, 0.62, 0.22),
                    (0.05, 0.2, 0.95, 0.1, 0.25, 1.0, 0.72, 0.25), (0.05, -0.22, 0.95, 0.1, -0.3, 1.0, 0.66, 0.25), (-0.5, 0.45, 0.6, -0.9, 0.5, 0.55, 0.62, 0.24), (-0.5, -0.45, 0.6, -0.9, -0.5, 0.55, 0.62, 0.24), (-0.62, 0, 0.62, -1.0, 0, 0.6, 0.7, 0.26), (-0.85, 0.25, 0.1, -1, 0.3, 0.0, 0.5, 0.24), (-0.85, -0.25, 0.1, -1, -0.3, 0.0, 0.5, 0.24)]
        else:
            rows = [(0.45, 0.05, 0.8, -0.2, 0.1, 1.0, 0.8, 0.24), (0.4, 0.42, 0.66, -0.35, 0.5, 0.9, 0.8, 0.22), (0.4, -0.42, 0.66, -0.35, -0.5, 0.9, 0.8, 0.22), (0, 0.65, 0.6, -0.7, 0.7, 0.6, 0.8, 0.22), (0, -0.65, 0.6, -0.7, -0.7, 0.6, 0.8, 0.22),
                    (-0.1, 0.2, 0.95, -0.7, 0.2, 0.9, 1.0, 0.26), (-0.1, -0.2, 0.95, -0.7, -0.2, 0.9, 1.0, 0.26), (-0.55, 0.45, 0.6, -1, 0.35, 0.4, 0.95, 0.25), (-0.55, -0.45, 0.6, -1, -0.35, 0.4, 0.95, 0.25), (-0.65, 0, 0.6, -1, 0, 0.5, 1.1, 0.28), (-0.85, 0.3, 0.1, -1, 0.35, -0.05, 0.75, 0.25), (-0.85, -0.3, 0.1, -1, -0.35, -0.05, 0.75, 0.25), (-0.8, 0, -0.1, -1, 0, -0.3, 0.7, 0.25)]
        for i, (f, r, u, df, dr, du, L, w) in enumerate(rows):
            vol.append(lock(f"lk{i}", f, r, u, df, dr, du, L, w, (-0.25, 0, -0.15) if style == "spiky" else (-0.45, 0, 0.05), 0.7))
        for i, (r, L) in enumerate(((0.5, 0.42), (0.24, 0.46), (-0.05, 0.5), (-0.32, 0.46), (-0.56, 0.42))):   # fringe
            vol.append(lock(f"fr{i}", 0.62 - abs(r) * 0.25, r, 0.66 - abs(r) * 0.12, 0.55, 0.35 * r - 0.1, -0.55, L, 0.17, (-0.1, 0.1, -0.5), 0.45))
        for side in (-1, 1):
            vol.append(lock(f"sb{side}", 0.3, side * 0.93, 0.32, 0.15, side * 0.05, -1, 0.55, 0.13, (0.15, 0, -0.2), 0.45))
        hm = fuse(vol, "hair", hair, 0.0125, 2, 1700)
        if s.get("hair_tip"):
            hm.data.materials.append(C(s["hair_tip"], 0.5))
            for p in hm.data.polygons:
                d = p.center - hc
                if d.length > hr * 1.42 or (d.dot(F) > hr * 1.03):
                    p.material_index = 1
        rigid(hm, "head")
        if style == "ninja":   # forehead band with a metal plate and tails
            rs = gear_radius(0.42, 0.06, 1.03)
            rigid(gear_band("hband", rs, 0.42, 0.06, 0.12, 0.05, C(s["jacket"], 0.8)), "head")
            pl = sphere("hplate", 1, at(rs[0] + 0.02, 0, 0.42), scale=(hr * 0.3, hr * 0.075, hr * 0.1), material=C("#c8d0dc", 0.3, 0.8), seg=18, rings=10); rigid(fr(pl), "head")
            for j in (-1, 1):
                rigid(tube(f"htail{j}", bezier(at(-1.05, 0.05 * j, 0.4), at(-1.5, 0.1 * j, 0.42), at(-1.9, 0.3 * j, 0.12 + 0.1 * j), 6), [hr * x for x in (0.06, 0.09, 0.1, 0.1, 0.09, 0.05)], C(s["jacket"], 0.8), 8, 0.25, R), "head")
    elif style == "beanie_braids":
        vol = [cap("hc", 1.03, 0.08, 0.05, -0.3, 0.3)]
        for i, (r, L) in enumerate(((0.55, 0.5), (0.3, 0.44), (0.05, 0.4), (-0.22, 0.44), (-0.52, 0.52))):
            vol.append(lock(f"fr{i}", 0.72 - abs(r) * 0.3, r, 0.5, 0.5, 0.5 * r - 0.15, -0.6, L, 0.17, (-0.1, 0.2 * r, -0.5), 0.45))
        rigid(fuse(vol, "hair", hair, 0.0125, 2, 900), "head")
        for side in (-1, 1):
            for j in range(5):
                c0 = at(0.16 - 0.03 * j, side * (0.88 + 0.045 * j), -0.18 - 0.215 * j)
                b = sphere(f"br{side}{j}", 1, c0, scale=(hr * (0.155 - 0.014 * j), hr * (0.15 - 0.014 * j), hr * 0.15), material=hair, seg=12, rings=8); b.rotation_euler = (0.45 * (-1) ** j, 0, YAW); rigid(b, "head")
            rigid(torus(f"tie{side}", hr * 0.085, hr * 0.04, at(0.02, side * 1.08, -1.22), material=accent, seg=14, cseg=6), "head")
            rigid(sphere(f"tuft{side}", 1, at(0.0, side * 1.09, -1.36), scale=(hr * 0.09, hr * 0.09, hr * 0.15), material=hair, seg=10, rings=8), "head")
        knit = C(s["accent"], 0.95)
        bn = cap("bn", 1.12, 0.16, 0.05, 0.3, 0.42, (1, 1, 1.0))
        def rib(co, n):
            a = math.atan2((co - hc).dot(R), (co - hc).dot(F)); return 0.007 * hr / 0.3 * math.sin(a * 26)
        rigid(fuse([bn], "beanie", knit, 0.011, 3, 1300, rib), "head")
        br = torus("brim", hr * 1.075, hr * 0.125, at(-0.05, 0, 0.38), material=C("#ffffff", 0.95), seg=52, cseg=8); br.scale = (1, 1, 1.25)
        for i, v in enumerate(br.data.vertices):
            a = math.atan2(v.co.y, v.co.x); v.co *= 1 + 0.012 * math.sin(a * 26)
        rigid(br, "head")
        pom = sphere("pom", hr * 0.27, at(-0.05, 0, 1.36), seg=14, rings=10)
        rigid(fuse([pom], "pompom", C("#ffffff", 0.95), 0.014, 0, 420, lambda co, n: 0.028 * noise.noise(co * 48)), "head")
    elif style in ("helmet", "visor_helmet"):
        full = style == "visor_helmet"
        shell = C(s["jacket"], 0.18)
        h = cap("hm", 1.17 if not full else 1.2, 0.1, 0.06, -0.3 if not full else -0.62, 0.42 if not full else 0.5, (1, 1.03, 0.98))
        rigid(fuse([h], "helmet", shell, 0.012, 4, 900), "head")
        dk = C("#22242c", 0.35)
        for r0 in ((-0.3, 0.3) if not full else (0.0,)):   # racing stripes hugging the shell
            pts = []
            for i in range(9):
                a = math.radians(38 + i * 15); pts.append(at(-0.06 + math.cos(a) * 1.2, r0, 0.1 + math.sin(a) * 1.155 * math.sqrt(max(0.05, 1 - (r0 / 1.17) ** 2))))
            rigid(tube(f"stripe{r0}", pts, [hr * (0.085 if not full else 0.13)] * 9, C("#ffffff" if not full else s["accent"], 0.25), 8, 0.35, None), "head")
        for i in range(3):
            v = sphere(f"vent{i}", 1, at(0.35 - i * 0.42, 0, 1.225 - abs(i - 1) * 0.06), scale=(hr * 0.07, hr * 0.14, hr * 0.04), material=dk, seg=12, rings=6); rigid(fr(v), "head")
        for side in (-1, 1):
            e = sphere(f"earpad{side}", 1, at(-0.02, side * 1.06, -0.18), scale=(hr * 0.16, hr * 0.3, hr * 0.36), material=dk, seg=16, rings=10); rigid(fr(e), "head")
            if not full:
                rigid(tube(f"chin{side}", bezier(at(0.1, side * 1.02, -0.4), at(0.3, side * 0.75, -0.85), at(0.42, 0, -0.93), 6), [hr * 0.045] * 6, dk, 8, 0.4, F), "head")
        if full:
            vs = sphere("visor", 1, at(0.3, 0, 0.02), scale=(hr * 0.98, hr * 0.92, hr * 0.5), material=C("#12344e", 0.06), seg=30, rings=16); rigid(fr(vs), "head")
            gl_ = C("#00d8ff", 0.2, 0, "#00d8ff", 2.2)
            for side in (-1, 1):   # HUD eyes on the visor
                rigid(tube(f"veye{side}", [at(1.215 - 0.05, side * 0.2, 0.0), at(1.215 - 0.095, side * 0.36, 0.055), at(1.215 - 0.2, side * 0.52, 0.03)], [hr * 0.055, hr * 0.065, hr * 0.03], gl_, 8), "head")
            jaw = sphere("jaw", 1, at(0.33, 0, -0.52), scale=(hr * 0.78, hr * 0.74, hr * 0.4), material=C(s["accent"], 0.35), seg=22, rings=12); rigid(fr(jaw), "head")
            rigid(tube("jl", [at(0.96, -0.2, -0.58), at(1.04, 0, -0.58), at(0.96, 0.2, -0.58)], [hr * 0.03] * 3, gl_, 6), "head")
            rigid(tube("ant", [at(-0.4, 0.62, 0.85), at(-0.62, 0.78, 1.55)], [hr * 0.045, hr * 0.02], dk, 8), "head")
            rigid(sphere("antt", hr * 0.085, at(-0.63, 0.785, 1.6), material=gl_, seg=10, rings=8), "head")
        elif True:
            rigid(fuse([lock("sb1", -0.55, 0.45, -0.35, -0.6, 0.2, -1, 0.4, 0.2), lock("sb2", -0.62, 0, -0.35, -0.6, 0, -1, 0.42, 0.22), lock("sb3", -0.55, -0.45, -0.35, -0.6, -0.2, -1, 0.4, 0.2)], "nape", hair, 0.013, 2, 350), "head")
            bd = fuse([sphere("bd0", 1, at(0.62, 0, -0.72), scale=(hr * 0.42, hr * 0.26, hr * 0.17), seg=16, rings=10)] , "beard", hair, 0.013, 2, 350, folds(0.01, 18)); rigid(bd, "head") if rid == "taro" else bpy.data.objects.remove(bd)
    elif style == "ponytail_stars":
        vol = [cap("hc", 1.05, 0.1, 0.05, -0.35, 0.4)]
        for i, (r, L, dr) in enumerate(((0.45, 0.62, 0.6), (0.2, 0.5, 0.45), (-0.02, 0.5, -0.5), (-0.28, 0.6, -0.7), (-0.5, 0.62, -0.6))):
            vol.append(lock(f"fr{i}", 0.62 - abs(r) * 0.25, r, 0.68 - abs(r) * 0.12, 0.6, dr, -0.55, L, 0.18, (-0.2, 0, -0.5), 0.45))
        for side in (-1, 1):
            vol.append(lock(f"sb{side}", 0.32, side * 0.92, 0.3, 0.1, side * 0.08, -1, 1.05, 0.13, (0.1, -side * 0.15, -0.1), 0.45))
        for j, (dr, L) in enumerate(((0.0, 1.9), (0.35, 1.6), (-0.35, 1.6), (0.12, 1.3))):
            vol.append(lock(f"pt{j}", -0.72, dr * 0.3, 0.66, -0.95, dr, 0.35, L, 0.26, (0.15, 0, -1.25), 0.75))
        rigid(fuse(vol, "hair", hair, 0.013, 2, 1700), "head")
        rigid(facing(torus("ptie", hr * 0.2, hr * 0.075, at(-0.9, 0, 0.76), material=accent, seg=18, cseg=8), -F + U * 0.45), "head")
        star = C("#ffd23a", 0.3, 0.0, "#ffb820", 0.5)
        def starm(nm, c0, d, r0):
            vs = [Vector((0, 0, 0.3 * r0)), Vector((0, 0, -0.3 * r0))] + [Vector((math.sin(i * P / 5), math.cos(i * P / 5), 0)) * (r0 if i % 2 == 0 else r0 * 0.45) for i in range(10)]
            o = mesh_from(nm, vs, [(0, 2 + (i + 1) % 10, 2 + i) for i in range(10)] + [(1, 2 + i, 2 + (i + 1) % 10) for i in range(10)], material=star)
            o.location = c0; return facing(o, d)
        rigid(starm("st1", at(0.62, 0.66, 0.6), F + R * 0.9 + U * 0.6, hr * 0.2), "head"); rigid(starm("st2", at(0.5, 0.86, 0.32), F * 0.6 + R + U * 0.3, hr * 0.13), "head")
        rigid(starm("st3", chest - F * 0.24 * bw * k + U * 0.01 * k, -F, 0.085 * k), "spine")
    elif style == "earflap":
        rigid(fuse([cap("hc", 1.03, 0.08, 0.05, -0.4, 0.3), lock("f1", 0.75, 0.2, 0.5, 0.5, 0.3, -0.5, 0.36, 0.2, fl=0.45), lock("f2", 0.75, -0.15, 0.5, 0.5, -0.3, -0.5, 0.36, 0.2, fl=0.45)], "hair", hair, 0.014, 2, 700), "head")
        lea = C("#9a5a26", 0.85); wool = C("#f2e6c0", 0.95)
        rigid(fuse([cap("hat", 1.12, 0.14, 0.05, 0.25, 0.4)], "hat", lea, 0.013, 4, 1000, folds(0.006, 9)), "head")
        wv = [sphere(f"w{i}", hr * 0.17, at(-0.04 + 1.06 * math.cos(a), 1.06 * math.sin(a), 0.4), seg=10, rings=8) for i, a in enumerate([j * 2 * P / 22 for j in range(22)])]
        front = sphere("wf", 1, at(1.0, 0, 0.62), scale=(hr * 0.5, hr * 0.12, hr * 0.26), seg=16, rings=10); wv.append(fr(front))
        for side in (-1, 1):
            fl = sphere(f"fl{side}", 1, at(0.0, side * 1.06, -0.2), scale=(hr * 0.13, hr * 0.3, hr * 0.52), seg=16, rings=10); wv.append(fr(fl))
        rigid(fuse(wv, "wool", wool, 0.0145, 1, 1200, lambda co, n: 0.013 * noise.noise(co * 44)), "head")
        rigid(fuse([sphere("bd0", 1, at(0.5, 0, -0.68), scale=(hr * 0.6, hr * 0.42, hr * 0.3), seg=18, rings=12), sphere("bdl", hr * 0.2, at(0.45, 0.55, -0.45), seg=10, rings=8), sphere("bdr", hr * 0.2, at(0.45, -0.55, -0.45), seg=10, rings=8)], "beard", hair, 0.0125, 2, 800, folds(0.012, 16)), "head")
    elif style == "hood":
        vol = []
        for i, (r, L, dr) in enumerate(((0.5, 0.62, 0.35), (0.25, 0.5, 0.15), (0.0, 0.46, -0.05), (-0.25, 0.5, -0.2), (-0.5, 0.62, -0.35))):
            vol.append(lock(f"fr{i}", 0.68 - abs(r) * 0.25, r, 0.66 - abs(r) * 0.12, 0.5, dr, -0.7, L, 0.19, (-0.15, 0, -0.5), 0.45))
        for side in (-1, 1):
            vol.append(lock(f"sb{side}", 0.42, side * 0.82, 0.35, 0.12, side * 0.05, -1, 1.25, 0.15, (0.1, -side * 0.1, -0.1), 0.45))
        vol.append(cap("hc", 1.02, 0.08, 0.05, 0.0, 0.42))
        rigid(fuse(vol, "hair", hair, 0.0125, 2, 1100), "head")
        o = sphere("hood", 1, at(-0.12, 0, 0.06), scale=(hr * 1.2, hr * 1.2, hr * 1.17), seg=32, rings=22); o.rotation_euler = (0, 0, YAW); apply_transform(o)
        for v in o.data.vertices:
            f = (v.co - hc).dot(F)
            if f > hr * 0.42: v.co -= F * (f - hr * 0.42); v.co = hc + (v.co - hc) * 1.0
        # push the flat front cap inside so the face stays open
        for v in o.data.vertices:
            d = v.co - at(0.42, 0, 0.06); h = d - F * d.dot(F)
            if abs(d.dot(F)) < hr * 0.01 and h.length < hr * 0.9: v.co -= F * hr * 0.75 * (1 - h.length / (hr * 1.0))
        smooth(o, 80); o.data.materials.append(jacket); rigid(o, "head")
        fv = [sphere(f"fu{i}", hr * 0.165, at(0.46, 1.0 * math.sin(a), 0.05 + 1.0 * math.cos(a)), seg=10, rings=8) for i, a in enumerate([j * 2 * P / 24 for j in range(24)])]
        rigid(fuse(fv, "fur", C("#dfe9f8", 0.95), 0.0145, 1, 1100, lambda co, n: 0.016 * noise.noise(co * 44)), "head")
    elif style == "bunny":
        vol = [cap("hc", 1.03, 0.08, 0.05, -0.3, 0.36)]
        for i, (r, L, dr) in enumerate(((0.5, 0.5, 0.4), (0.24, 0.46, 0.25), (-0.02, 0.44, 0.1), (-0.3, 0.5, -0.35), (-0.52, 0.5, -0.4))):
            vol.append(lock(f"fr{i}", 0.68 - abs(r) * 0.25, r, 0.58, 0.55, dr, -0.55, L, 0.19, (-0.15, 0, -0.45), 0.45))
        for side in (-1, 1):
            for j in range(2):
                vol.append(lock(f"cu{side}{j}", 0.18 - 0.35 * j, side * 0.88, 0.0, 0.05, side * 0.35, -1, 1.0 - 0.15 * j, 0.2, (0.1, side * 0.65, 0.15), 0.7))
        rigid(fuse(vol, "hair", hair, 0.013, 2, 1300), "head")
        plush = C(s["jacket"], 0.95)
        hv2 = [cap("bh", 1.13, 0.16, 0.05, 0.3, 0.46)]
        for side in (-1, 1):
            lean = 0.22 if side > 0 else 0.42
            hv2.append(tube(f"ear{side}", [at(-0.02, side * 0.4, 0.95), at(-0.04, side * (0.4 + lean * 0.5), 1.45), at(-0.1, side * (0.42 + lean), 1.95), at(-0.12 + (0.25 if side < 0 else 0), side * (0.5 + lean * 1.5), 2.3 if side > 0 else 2.12)], [hr * x for x in (0.17, 0.235, 0.215, 0.1)], None, 14, 0.5, F))
        rigid(fuse(hv2, "bhat", plush, 0.0135, 3, 1200, lambda co, n: 0.004 * noise.noise(co * 40)), "head")
        for side in (-1, 1):
            lean = 0.22 if side > 0 else 0.42
            rigid(tube(f"earin{side}", [at(0.085, side * 0.42, 1.12), at(0.09, side * (0.4 + lean * 0.5), 1.45), at(0.03, side * (0.42 + lean), 1.9)], [hr * x for x in (0.08, 0.13, 0.09)], C("#fff0f6", 0.95), 10, 0.35, F), "head")
        rm = torus("brim", hr * 1.09, hr * 0.12, at(-0.05, 0, 0.4), material=C("#ffffff", 0.95), seg=26, cseg=7); rigid(rm, "head")
        rigid(facing(cyl("bnose", hr * 0.07, hr * 0.05, at(1.12, 0, 0.42), material=accent, verts=12), F), "head")

    # ------------------------------------------------------------ goggles on the forehead / hat
    g = s["goggles"]
    if g != "none":
        u0 = {"spiky": 0.60, "beanie_braids": 0.80, "helmet": 0.56, "ponytail_stars": 0.60, "earflap": 0.98, "hood": 0.68, "bunny": 0.84}[style]
        rr = {"spiky": 1.05, "beanie_braids": 1.04, "helmet": 1.17, "ponytail_stars": 1.04, "earflap": 0.90, "hood": 0.95, "bunny": 1.02}[style]
        ff = {"earflap": 0.97, "helmet": 1.02, "hood": 0.83}.get(style, 0.94)
        lens_c, lens_e = {"big": ("#ff8a2a", "#ff5a10"), "small": ("#38b8ff", "#1060ff"), "visor_strap": ("#ffc030", "#ff7a10"), "star": ("#ff6ad0", "#a030ff")}[g]
        strap_c = {"star": "#5a2ab0"}.get(g, s["accent"] if style != "beanie_braids" else "#3a2a6a")
        rs = gear_radius(u0, 0.10)
        if style != "hood":
            rigid(gear_band("gstrap", rs, u0, 0.10, 0.075, 0.045, C(strap_c, 0.8)), "head")
        w = 0.60 if g in ("big", "visor_strap") else 0.54
        ch = at(min(rs[0], 1.16) - 0.06, 0, u0)
        tilt = math.radians({"earflap": -12}.get(style, -20))
        def wrap(nm, ww, hh, out_, m, q=2.6):
            """Curved goggle volume wrapping the forehead (superellipse outline)."""
            o = sphere(nm, 1, (0, 0, 0), material=m, seg=22, rings=10)
            for v in o.data.vertices:
                x, y, z = v.co
                rad = math.hypot(x, z)
                if rad > 1e-5:
                    a = math.atan2(z, x); se = (abs(math.cos(a)) ** q + abs(math.sin(a)) ** q) ** (-1 / q)
                    x, z = x * se, z * se
                X, Z = x * ww * hr, z * hh * hr
                Y = y * out_ * hr + (X * X) / (hr * 1.75)
                if g == "star" and False: pass
                v.co = (X, Y, Z)
            o.rotation_euler = (tilt, 0, YAW); o.location = ch
            return rigid(o, "head")
        wrap("gframe", w, 0.285, 0.17, C("#f4f6fa" if g in ("big", "star") else "#22242c", 0.35))
        wrap("glens", w * 0.86, 0.215, 0.235, C(lens_c, 0.08))
        wrap("glens2", w * 0.60, 0.085, 0.262, C(shade(lens_c, 1.45), 0.08)).location
    body = join(parts, rid + "_body")
    for p in body.data.polygons:
        p.use_smooth = True
    try:
        body.data.set_sharp_from_angle(angle=math.radians(62))
    except Exception:
        pass
    skin_rgb = [hexc(s["skin"])[i] for i in range(3)]

    def grad(co, n, c):
        """Painterly value shift: cooler/darker below, warmer/lighter on top; skin keeps its warmth."""
        g_ = 0.90 + 0.13 * n.z + 0.05 * min(1.0, co.z / (1.6 * k))
        if abs(c[0] - skin_rgb[0]) + abs(c[1] - skin_rgb[1]) < 0.01:
            return (g_ * 1.0, g_ * 0.92, g_ * 0.86)
        return (g_, g_, g_ * 1.015)
    bake(body, ao=0.75, ao_dist=0.3, rays=24, gradient=grad, prefix="vcr",
         ao_scale=lambda c: 0.45 if abs(c[0] - skin_rgb[0]) + abs(c[1] - skin_rgb[1]) < 0.01 else 1.0)
    return body, dict(H=H, chest=chest, neck=neck, head_c=hc, hr=hr, hipj=hipj, knees=knees, foot=foot, k=k, bw=bw)
