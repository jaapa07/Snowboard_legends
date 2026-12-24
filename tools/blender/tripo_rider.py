"""Riders whose shape was generated with TripoSG (tools/tripo). The generated character stands in an A-pose and faces -Y;
here it is bound to a skeleton in that pose, moved into the riding rest pose of the game and handed to build_riders
exactly like rider_mesh.build_mesh does: (body with vertex groups, joints). The clips stay the shared ones."""
import json, math, os
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from lib import mat

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
YAW = math.radians(35)
F = Vector((math.sin(YAW), -math.cos(YAW), 0))
U = Vector((0, 0, 1))
R = F.cross(U).normalized()
STANCE = 0.24            # half distance between the feet on the board
SOLE = 0.030             # height of the board's deck under the boots
SIDES = ((1, "R"), (-1, "L"))
BONES = ["hips", "spine", "head", *[f"{b}.{s}" for s in "RL" for b in ("upperarm", "forearm", "hand", "thigh", "shin", "ik")]]
PARTS = {1: "head", 2: "hand.L", 3: "hand.R", 4: "ik.L", 5: "ik.R"}   # rigid parts found by tools/tripo/lowpoly.py


def source(rid):
    return os.path.join(ROOT, "source_art", "tripo", rid + ".npz")


def available(rid):
    return os.path.exists(source(rid))


def _rz(a):
    return Quaternion((0, 0, 1), a)


def _a_pose(M):
    """Bone segments in the pose the character was generated in."""
    V = lambda k: Vector(M[k])
    hip, neck = V("hip"), V("neck")
    seg = {"hips": (hip, hip.lerp(neck, 0.26)), "spine": (hip.lerp(neck, 0.26), neck), "head": (neck, Vector((0, neck.y, M["head_top"])))}
    for _s, n in SIDES:
        sole = M["sole." + n]; an = V("ankle." + n)
        seg.update({"upperarm." + n: (V("shoulder." + n), V("elbow." + n)), "forearm." + n: (V("elbow." + n), V("wrist." + n)),
                    "hand." + n: (V("wrist." + n), V("tip." + n)), "thigh." + n: (V("hipj." + n), V("knee." + n)),
                    "shin." + n: (V("knee." + n), an), "ik." + n: (an, Vector(((sole[0] + sole[3]) / 2, sole[1] + 0.03, an.z * 0.6)))})
    return seg


def _heat_weights(v, f, seg):
    """Blender's bone-heat weights on the A-pose skeleton -> (vertices x BONES)."""
    me = bpy.data.meshes.new("bind"); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
    ob = bpy.data.objects.new("bind", me); bpy.context.scene.collection.objects.link(ob)
    ad = bpy.data.armatures.new("a"); rig = bpy.data.objects.new("a", ad); bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n in BONES:
        b = ad.edit_bones.new(n); b.head, b.tail = seg[n]
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    W = np.zeros((len(v), len(BONES)))
    names = [g.name for g in ob.vertex_groups]
    for vt in me.vertices:
        for g in vt.groups:
            W[vt.index, BONES.index(names[g.group])] = g.weight
    bpy.data.objects.remove(ob); bpy.data.objects.remove(rig)
    return W


def _neighbours(f, n):
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    return np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])


def _smooth(W, a, b, n, it, k=0.5, lock=None):
    deg = np.bincount(a, minlength=n)[:, None].clip(1)
    for _ in range(it):
        S = np.zeros_like(W); np.add.at(S, a, W[b]); S /= deg
        X = W * (1 - k) + S * k
        W = X if lock is None else np.where(lock[:, None], W, X)
    return W


def weights(v, f, part, seg):
    n = len(v)
    W = _heat_weights(v, f, seg)
    lost = W.sum(1) < 1e-4                                       # islands the heat solver could not reach: nearest bone
    if lost.any():
        D = np.stack([_dist(v[lost], *seg[b]) for b in BONES], 1); W[lost, :] = 0; W[np.nonzero(lost)[0], D.argmin(1)] = 1
    body = part == 0
    ban = [BONES.index(b) for b in PARTS.values()]               # the body only bends towards a rigid part at its ring
    W[np.ix_(np.nonzero(body)[0], ban)] *= 0.0
    for p, b in PARTS.items():
        W[part == p] = 0; W[part == p, BONES.index(b)] = 1
    z = W.sum(1) < 1e-4
    if z.any():
        D = np.stack([_dist(v[z], *seg[b]) for b in BONES], 1); D[:, ban] += 9; W[z, D.argmin(1)] = 1
    W /= W.sum(1, keepdims=True)
    a, b = _neighbours(f, n)
    ring = np.zeros(n, bool); cut = part[a] != part[b]; ring[a[cut]] = True
    deep = part > 0
    for _ in range(1):                                           # rigid parts stay rigid except the row next to the ring
        deep = deep & ~ring
    W = _smooth(W, a, b, n, 3, 0.5, deep)
    W[W < 0.02] = 0
    top = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, top, 0, 1)  # four influences, as on the GPU
    return W / W.sum(1, keepdims=True)


def _dist(p, a, b):
    a, b = np.array(a), np.array(b); d = b - a
    t = np.clip(((p - a) @ d) / max(1e-9, d @ d), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * d), axis=1)


def _knee(hip, ank, lt, ls, bend):
    d = ank - hip; L = min(d.length, (lt + ls) * 0.9995); u = d.normalized()
    x = (lt * lt - ls * ls + L * L) / (2 * L); h = math.sqrt(max(0.0, lt * lt - x * x))
    side = (bend - u * bend.dot(u)).normalized()
    return hip + u * x + side * h


def rest_pose(M, seg, opt):
    """Joints of the riding stance for this body + the rigid move of every bone from the A-pose to it."""
    T = {}
    hip_a = seg["hips"][0]
    lt = sum((seg["thigh." + n][1] - seg["thigh." + n][0]).length for n in "RL") / 2
    ls = sum((seg["shin." + n][1] - seg["shin." + n][0]).length for n in "RL") / 2
    ank_h = sum(M["ankle." + n][2] for n in "RL") / 2
    hx = sum(abs(M["hipj." + n][0]) for n in "RL") / 2
    foot = {"R": Vector((0, -STANCE, SOLE + ank_h - 0.06)), "L": Vector((0, STANCE, SOLE + ank_h - 0.06))}
    ank = {n: foot[n] + U * 0.06 for n in "RL"}
    # hip height: legs almost straight between the hip joint and the ankle
    flat = max((Vector(((R * s * hx) - Vector((ank[n].x, ank[n].y, 0)))).xy).length for s, n in SIDES)
    H = Vector((0, 0, ank_h + SOLE + math.sqrt(max(0.01, ((lt + ls) * 0.975) ** 2 - flat ** 2)) - (seg["thigh.R"][0].z - hip_a.z)))
    qb = _rz(YAW)

    def rigid(q, a0, g0):
        return q, a0, g0
    T["hips"] = T["spine"] = T["head"] = rigid(qb, hip_a, H)
    mv = lambda p, b: T[b][0] @ (p - T[b][1]) + T[b][2]
    neck = mv(seg["head"][0], "spine"); top = mv(seg["head"][1], "head")
    j = dict(H=H, neck=neck, head_c=neck.lerp(top, 0.5), hr=(top - neck).length * 0.5, chest=H.lerp(neck, 0.6), foot=foot, hipj={}, knees={}, arm={}, k=opt["k"], bw=opt["bw"])
    ab = opt.get("arm_out", 0.42)
    for s, n in SIDES:
        # arms hang at the sides, clear of the jacket, slightly bent forward
        sh = mv(seg["upperarm." + n][0], "spine")
        lu = (seg["upperarm." + n][1] - seg["upperarm." + n][0]).length; lf = (seg["forearm." + n][1] - seg["forearm." + n][0]).length
        du = (R * s * ab - U + F * 0.12).normalized(); df = (R * s * ab * 0.55 - U + F * 0.32).normalized()
        el = sh + du * lu; wr = el + df * lf
        prev = qb
        for b, g0, d in (("upperarm.", sh, du), ("forearm.", el, df), ("hand.", wr, df)):
            a0, a1 = seg[b + n]; q = ((qb @ (a1 - a0)).normalized()).rotation_difference(d) @ qb
            T[b + n] = rigid(q, a0, g0); prev = q
        j["arm"][n] = (sh, el, wr)
        hj = mv(seg["thigh." + n][0], "hips"); kn = _knee(hj, ank[n], lt, ls, F)
        j["hipj"][n] = hj; j["knees"][n] = kn
        for b, g0, g1, yaw in (("thigh.", hj, kn, 50), ("shin.", kn, ank[n], 72)):
            a0, a1 = seg[b + n]; qy = _rz(math.radians(yaw)); q = ((qy @ (a1 - a0)).normalized()).rotation_difference((g1 - g0).normalized()) @ qy
            T[b + n] = rigid(q, a0, g0)
        sole = M["sole." + n]; mid_y = (sole[1] + sole[4]) / 2            # boot centred across the board, toes to +X
        T["ik." + n] = rigid(_rz(math.radians(90)), Vector((M["ankle." + n][0], mid_y, 0)), Vector((0.012, ank[n].y, SOLE)))
    return j, T


def build_mesh(rid, s):
    d = np.load(source(rid), allow_pickle=False)
    M = json.loads(str(d["marks"])); v = d["v"].astype(np.float64); f = d["f"].astype(np.int64); nrm = d["n"].astype(np.float64)
    seg = _a_pose(M)
    W = weights(v, f, d["seg"], seg)
    opt = dict(k=s["scale"], bw=s["bw"], arm_out=s.get("arm_out", 0.42))
    j, T = rest_pose(M, seg, opt)
    q_ = np.zeros_like(v); n_ = np.zeros_like(nrm)
    for i, b in enumerate(BONES):
        q, a0, g0 = T[b]; m = np.array(q.to_matrix())
        q_ += W[:, i:i + 1] * ((v - np.array(a0)) @ m.T + np.array(g0)); n_ += W[:, i:i + 1] * (nrm @ m.T)
    n_ /= np.linalg.norm(n_, axis=1, keepdims=True) + 1e-9
    me = bpy.data.meshes.new(rid + "_body"); me.from_pydata(q_.tolist(), [], f.tolist())
    ob = bpy.data.objects.new(rid + "_body", me); bpy.context.scene.collection.objects.link(ob)
    uv = me.uv_layers.new(name="UVMap")
    luv = d["uv"][d["fi"].reshape(-1)].astype(np.float32).copy(); luv[:, 1] = 1.0 - luv[:, 1]
    uv.data.foreach_set("uv", luv.reshape(-1))
    me.materials.append(mat("trip_" + rid, (1, 1, 1), 0.8))
    me.polygons.foreach_set("use_smooth", [True] * len(f))
    me.update()
    me.normals_split_custom_set_from_vertices(n_.tolist())
    for i, b in enumerate(BONES):
        k = np.nonzero(W[:, i] > 0)[0]
        g = ob.vertex_groups.new(name=b)
        for x in k:
            g.add([int(x)], float(W[x, i]), "REPLACE")
    print("TRIPO %s hips %.3f (old %.3f) arm %.2f head %.2f-%.2f" % (rid, j["H"].z, 0.6 * s["scale"], (j["arm"]["R"][2] - j["arm"]["R"][0]).length, j["neck"].z, j["neck"].z + 2 * j["hr"]))
    return ob, j
