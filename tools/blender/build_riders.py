"""Builds the 8 original riders of Snowboard Legends 3D.
Each rider: unique sculpted body (rider_mesh.py: outfit cut, hair/headwear, accessories, face) on a shared humanoid
armature with IK-locked feet, plus the full clip set required by the spec. Output: assets/models/riders/<id>.glb
Usage: python build_riders.py [rider_id ...]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from mathutils import Vector, Quaternion, Matrix
from lib import *
import mixamo_retarget as mixr
import rider_mesh, tripo_rider

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = math.pi
YAW = math.radians(35)
F = Vector((math.sin(YAW), -math.cos(YAW), 0))   # chest facing
U = Vector((0, 0, 1))
R = F.cross(U).normalized()                        # character right
L = -R
FPS = 30

RIDERS = {
    "niko":  dict(name="Niko", skin="#f2c6a0", jacket="#19c3c0", accent="#0b6f78", pants="#2a3550", boots="#ff8a1e", glove="#ffd23a", hair="#5a3420", head="spiky", goggles="big", scale=1.0, bw=1.0, hr=0.30, eye="#3a2a1a", victory="fist"),
    "mika":  dict(name="Mika", skin="#f6d2b4", jacket="#fff2e2", accent="#ff6f5e", pants="#ff6f5e", boots="#7a4ad2", glove="#ff6f5e", hair="#2a1a14", head="beanie_braids", goggles="small", scale=0.95, bw=0.92, hr=0.30, eye="#2a1a10", victory="wave"),
    "taro":  dict(name="Taro", skin="#d8a27a", jacket="#ff7a1a", accent="#2a2a30", pants="#3a3a44", boots="#2a2a30", glove="#2a2a30", hair="#1a1410", head="helmet", goggles="visor_strap", scale=1.06, bw=1.18, hr=0.29, eye="#1a1410", victory="flex"),
    "luna":  dict(name="Luna", skin="#f8dcc8", jacket="#8a4ae0", accent="#ffd23a", pants="#4a2a8a", boots="#ffffff", glove="#ffd23a", hair="#e8e0ff", head="ponytail_stars", goggles="star", scale=0.97, bw=0.9, hr=0.30, eye="#5a2aa0", victory="spin"),
    "boro":  dict(name="Boro", skin="#c8946a", jacket="#3aa84a", accent="#f2e0a0", pants="#2a5a30", boots="#6a4a2a", glove="#f2e0a0", hair="#3a2a1a", head="earflap", goggles="small", scale=1.04, bw=1.3, hr=0.31, eye="#1a1410", victory="clap", backpack=True),
    "yuki":  dict(name="Yuki", skin="#fbe4d6", jacket="#ffffff", accent="#3a7aff", pants="#3a7aff", boots="#1a3a8a", glove="#3a7aff", hair="#1a2a5a", head="hood", goggles="small", scale=0.96, bw=0.9, hr=0.29, eye="#1a3a8a", victory="bow"),
    "zed":   dict(name="Zed", skin="#e8b890", jacket="#ffd800", accent="#1a1a22", pants="#1a1a22", boots="#ffd800", glove="#1a1a22", hair="#1a1a22", head="visor_helmet", goggles="none", scale=1.02, bw=1.05, hr=0.28, eye="#00e0ff", victory="point", pads=True),
    "kaito": dict(name="Kaito", skin="#f0c09a", jacket="#c8283c", accent="#2a2d36", pants="#3a3f4c", boots="#2a2d36", glove="#2a2d36", hair="#1c1a24", head="ninja", goggles="none", scale=1.0, bw=1.02, hr=0.30, eye="#c87a10", victory="point", backpack=True, scarf="#ffb020", fur=True, pouch=True, wraps="#e8dcc0", hair_tip="#c8283c"),
    "pippa": dict(name="Pippa", skin="#f6d0b8", jacket="#ff7ab8", accent="#ffffff", pants="#d23a8a", boots="#ffffff", glove="#ffb0d8", hair="#ffcf5a", head="bunny", goggles="small", scale=0.9, bw=0.95, hr=0.32, eye="#3a1a2a", victory="jump", big_gloves=True),
}


def build_mesh(rid, s):
    """Generated body (tools/tripo) when the project has one, else the scripted sculpt."""
    return tripo_rider.build_mesh(rid, s) if tripo_rider.available(rid) else rider_mesh.build_mesh(rid, s)


def build_armature(rid, j):
    global LEG_K
    k = j["k"]
    LEG_K = j["H"].z / (0.60 * k) if j.get("arm") else 1.0   # crouches are authored for legs of 0.60 m
    arm_d = bpy.data.armatures.new(rid + "_rig")
    ob = bpy.data.objects.new(rid + "_rig", arm_d)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_d.edit_bones

    def bone(n, h, t, par=None, deform=True):
        b = eb.new(n); b.head = h; b.tail = t; b.use_deform = deform
        if par: b.parent = eb[par]
        return b
    bone("root", (0, 0, 0), (0, 0.3, 0))
    H, chest, neck, hc, hr = j["H"], j["chest"], j["neck"], j["head_c"], j["hr"]
    waist = H + U * 0.14 * k if not j.get("arm") else H.lerp(neck, 0.26)
    bone("hips", H, waist, "root")
    bone("spine", waist, neck, "hips")
    bone("head", neck, hc + U * hr, "spine")
    for side, sn in ((1, "R"), (-1, "L")):
        sh = chest + R * side * 0.24 * j["bw"] * k + U * 0.1 * k
        el = sh + R * side * 0.08 * k - U * 0.2 * k + F * 0.03 * k
        wr = el + R * side * 0.03 * k - U * 0.18 * k + F * 0.06 * k
        if j.get("arm"):
            sh, el, wr = j["arm"][sn]
        bone(f"upperarm.{sn}", sh, el, "spine")
        bone(f"forearm.{sn}", el, wr, f"upperarm.{sn}")
        bone(f"hand.{sn}", wr, wr + (wr - el).normalized() * 0.1, f"forearm.{sn}")
        kn = j["knees"][sn]; ft = j["foot"][sn]
        bone(f"thigh.{sn}", j["hipj"][sn], kn, "hips")
        bone(f"shin.{sn}", kn, ft + U * 0.06, f"thigh.{sn}")
        bone(f"ik.{sn}", ft + U * 0.06, ft + U * 0.06 + Vector((0.15, 0, 0)), "root")
        bone(f"pole.{sn}", kn + F * 0.6, kn + F * 0.6 + U * 0.1, "root", deform=False)
    for b in eb:
        b.roll = 0
    eb["shin.R"].use_connect = False
    bpy.ops.object.mode_set(mode="POSE")
    for sn in ("R", "L"):
        c = ob.pose.bones[f"shin.{sn}"].constraints.new("IK")
        c.target = ob; c.subtarget = f"ik.{sn}"; c.pole_target = ob; c.pole_subtarget = f"pole.{sn}"
        c.pole_angle = -P / 2; c.chain_count = 2; c.use_tail = True
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


# ---------------- animation authoring -----------------
def axis_q(axis, deg):
    return Quaternion(axis, math.radians(deg))


def pose_q(rig, bname, pitch=0, yaw=0, roll=0):
    """Rotation expressed in character axes (pitch fwd about R, yaw about U, roll about F) -> bone local."""
    q = axis_q(R, -pitch) @ axis_q(U, yaw) @ axis_q(F, roll)
    bm = rig.data.bones[bname].matrix_local.to_3x3().to_quaternion()
    return bm.inverted() @ q @ bm


def loc_local(rig, bname, v):
    bm = rig.data.bones[bname].matrix_local.to_3x3()
    return bm.inverted() @ Vector(v)


BASE = {"hips_loc": (0, 0, -0.06)}
LEG_K = 1.0


def P_(**kw):
    d = {}
    d.update(kw)
    return d


def arms(p=0, ab=0, el=0, y=0, pR=None, abR=None, elR=None):
    """Arm helper: p = swing forward, ab = raise sideways, el = elbow bend."""
    pR = p if pR is None else pR; abR = ab if abR is None else abR; elR = el if elR is None else elR
    # arms hang down: a forward swing / elbow bend is a negative rotation about R; abduction mirrors per side
    return {"upperarm.L": (-p, y, ab), "upperarm.R": (-pR, -y, -abR), "forearm.L": (-el, 0, 0), "forearm.R": (-elR, 0, 0)}


def mk(hips=(0, 0, -0.06), spine=(0, 0, 0), head=(0, 0, 0), hipsrot=(0, 0, 0), **extra):
    d = {"hips_loc": hips, "hips": hipsrot, "spine": spine, "head": head}
    d.update(extra)
    return d


def pose_set(*dicts):
    out = {}
    for d in dicts:
        out.update(d)
    return out


IDLE = pose_set(mk(hips=(0, 0, -0.05), spine=(8, -10, 0), head=(-4, -25, 0)), arms(5, 18, 25))
GLIDE = pose_set(mk(hips=(0, 0, -0.09), spine=(14, -14, 0), head=(-10, -28, 0)), arms(10, 32, 30, pR=-5))
TUCK = pose_set(mk(hips=(0, 0, -0.22), spine=(42, -15, 0), head=(-30, -25, 0)), arms(-25, 15, 70))
CARVE_L = pose_set(mk(hips=(0, 0.05, -0.14), spine=(18, -5, -14), head=(-10, -18, 8), hipsrot=(0, 0, -12)), arms(5, 55, 20, abR=20))
CARVE_R = pose_set(mk(hips=(0, -0.05, -0.14), spine=(18, -22, 14), head=(-10, -38, -8), hipsrot=(0, 0, 12)), arms(5, 20, 20, abR=55))
BRAKE = pose_set(mk(hips=(0, 0, -0.16), spine=(-6, -25, 0), head=(4, -35, 0), hipsrot=(-8, 0, 0)), arms(-20, 45, 15))
JCHARGE = pose_set(mk(hips=(0, 0, -0.26), spine=(34, -12, 0), head=(-20, -25, 0)), arms(-35, 25, 45))
TAKEOFF = pose_set(mk(hips=(0, 0, 0.02), spine=(-4, -10, 0), head=(-6, -20, 0)), arms(40, 60, 10))
AIR = pose_set(mk(hips=(0, 0, -0.08), spine=(10, -10, 0), head=(-8, -22, 0)), arms(15, 70, 25))
GRAB = pose_set(mk(hips=(0, 0, -0.24), spine=(48, -20, 10), head=(-28, -30, 0)), arms(55, 20, 30, pR=10, abR=65, elR=10))
SPIN = pose_set(mk(hips=(0, 0, -0.14), spine=(20, -5, 0), head=(-14, -5, 0)), arms(20, 10, 100))
FLIP = pose_set(mk(hips=(0, 0, -0.27), spine=(55, -5, 0), head=(-35, -10, 0)), arms(60, 10, 60))
GRIND = pose_set(mk(hips=(0, 0, -0.12), spine=(10, -30, 0), head=(-10, -40, 0)), arms(0, 75, 10))
LAND = pose_set(mk(hips=(0, 0, -0.25), spine=(30, -12, 0), head=(-15, -22, 0)), arms(10, 45, 40))
HIT = pose_set(mk(hips=(0, 0, -0.1), spine=(-28, -10, 18), head=(20, -10, 15)), arms(-60, 80, 10, pR=-40, abR=90))
FALL = pose_set(mk(hips=(0, 0, -0.32), spine=(-40, 0, 30), head=(25, 15, 20)), arms(-90, 100, 10, pR=-70, abR=110))
DIZZY = pose_set(mk(hips=(0, 0, -0.18), spine=(15, 10, -10), head=(10, 20, -15)), arms(-10, 30, 30))
LIFT = pose_set(mk(hips=(0, 0, -0.04), spine=(0, -20, 0), head=(-5, -35, 0)), arms(20, 10, 80))
DEFEAT = pose_set(mk(hips=(0, 0, -0.12), spine=(30, -10, 0), head=(30, -20, 0)), arms(-5, 5, 10))
VICTORY = {
    "fist": [pose_set(mk(spine=(-5, -10, 0), head=(-15, -20, 0)), arms(10, 20, 30, pR=0, abR=160, elR=10)), pose_set(mk(spine=(-8, -10, 0), head=(-20, -20, 0)), arms(10, 20, 30, pR=10, abR=150, elR=90))],
    "wave": [pose_set(mk(spine=(0, -15, 0), head=(-10, -30, -10)), arms(5, 15, 20, abR=130, elR=40)), pose_set(mk(spine=(0, -15, 0), head=(-10, -30, 10)), arms(5, 15, 20, abR=110, elR=80))],
    "flex": [pose_set(mk(hips=(0, 0, -0.1), spine=(5, 0, 0), head=(-10, -10, 0)), arms(0, 85, 110)), pose_set(mk(hips=(0, 0, -0.12), spine=(10, 0, 0), head=(-15, -10, 0)), arms(0, 95, 130))],
    "spin": [pose_set(mk(spine=(-5, -40, 0), head=(-15, -40, 0)), arms(0, 150, 5)), pose_set(mk(spine=(-5, 30, 0), head=(-15, 30, 0)), arms(0, 150, 5))],
    "clap": [pose_set(mk(spine=(5, -15, 0), head=(-10, -25, 0)), arms(70, 10, 60)), pose_set(mk(spine=(5, -15, 0), head=(-12, -25, 0)), arms(70, 25, 40))],
    "bow": [pose_set(mk(spine=(5, -15, 0), head=(-5, -25, 0)), arms(0, 10, 5)), pose_set(mk(spine=(45, -15, 0), head=(10, -25, 0)), arms(-10, 10, 70))],
    "point": [pose_set(mk(spine=(-5, -20, 0), head=(-15, -30, 0)), arms(0, 10, 90, pR=120, abR=20, elR=0)), pose_set(mk(spine=(-10, -25, 0), head=(-20, -35, 0)), arms(0, 10, 90, pR=140, abR=10, elR=0))],
    "jump": [pose_set(mk(hips=(0, 0, -0.2), spine=(20, -10, 0), head=(-10, -20, 0)), arms(-20, 30, 30)), pose_set(mk(hips=(0, 0, 0.08), spine=(-10, -10, 0), head=(-25, -20, 0)), arms(0, 150, 10))],
}

def padd(base, delta, w=1.0):
    """base pose + w * delta (per-bone tuple addition); missing bones in base start at zero."""
    out = dict(base)
    for k, v in delta.items():
        b = out.get(k, (0, 0, 0))
        out[k] = tuple(b[i] + w * v[i] for i in range(3))
    return out


def cycle(base, layers, length, step=4):
    """Seamless loop: base + sum(delta * sin(2*pi*(f*t) + phase)) for each (delta, freq, phase) layer.
    Gives continuous secondary motion (weight shift, arm balance, breathing) instead of two static poses."""
    keys = []
    for fr in range(0, length + 1, step):
        t = fr / length
        pose = dict(base)
        for delta, freq, phase in layers:
            pose = padd(pose, delta, math.sin(2 * math.pi * (freq * t) + phase))
        keys.append((fr, pose))
    keys[-1] = (length, keys[0][1])   # exact loop closure
    return keys


H = lambda x=0, y=0, z=0: {"hips_loc": (x, y, z)}
SP = lambda p=0, y=0, r=0: {"spine": (p, y, r)}
HD = lambda p=0, y=0, r=0: {"head": (p, y, r)}
HR = lambda p=0, y=0, r=0: {"hips": (p, y, r)}
ARM_L = lambda p=0, ab=0, el=0: {"upperarm.L": (-p, 0, ab), "forearm.L": (-el, 0, 0)}
ARM_R = lambda p=0, ab=0, el=0: {"upperarm.R": (-p, 0, -ab), "forearm.R": (-el, 0, 0)}


def M(*ds):
    return pose_set(*ds)


SPIN_OPEN = pose_set(SPIN, arms(10, 70, 20))
SPIN_WRAP = pose_set(SPIN, arms(45, 5, 115))
FLIP_TIGHT = pose_set(FLIP, mk(hips=(0, 0, -0.31), spine=(64, -5, 0), head=(-40, -10, 0)), arms(70, 5, 75))

CLIPS = [
    # name, loop, [(frame, pose)]  — all loops are seamless; rates are scaled at runtime by speed
    ("idle", True, cycle(IDLE, [(M(SP(3, 0, 0), H(0, 0, -0.012)), 2, 0.0),            # breathing
                                (M(HD(0, 22, 4)), 1, 0.0),                              # look around
                                (M(H(0, 0.02, 0), HR(0, 0, 3)), 1, 1.2),                 # weight shift
                                (M(ARM_L(4, 5, 6), ARM_R(-4, 5, 6)), 1, 0.6)], 72, 6)),
    ("push", True, cycle(GLIDE, [(M(H(0, 0, -0.06), SP(10, 0, 0), HD(-4, 0, 0)), 1, 0.0),   # pumping
                                 (M(ARM_L(22, 0, 10), ARM_R(-22, 0, -10)), 1, 0.0)], 24, 3)),
    ("glide", True, cycle(GLIDE, [(M(H(0, 0.03, -0.015), SP(0, 0, 4), HR(0, 0, 3)), 1, 0.0),   # weight shift
                                  (M(ARM_L(0, 10, 8), ARM_R(0, -8, -6)), 1, 0.4),             # balancing arms
                                  (M(HD(3, 6, -3), SP(3, 0, 0)), 2, 0.9),                      # bob
                                  (M(H(0, 0, -0.02)), 3, 0.3)], 48, 4)),
    ("tuck", True, cycle(TUCK, [(M(H(0, 0, -0.015), SP(2, 0, 0)), 2, 0.0), (M(HD(-3, 4, 0)), 1, 0.5)], 24, 3)),
    ("carveLeft", True, cycle(pose_set(CARVE_L, mk(hips=(0, 0.06, -0.18), spine=(21, -5, -17), head=(-10, -14, 10), hipsrot=(0, 0, -15)), arms(0, 62, 18, abR=14)),
                              [(M(H(0, 0.015, -0.03), SP(2, 0, -3)), 1, 0.0), (M(ARM_L(8, 8, 0), ARM_R(-6, 0, 10)), 1, 0.7)], 40, 4)),
    ("carveRight", True, cycle(pose_set(CARVE_R, mk(hips=(0, -0.06, -0.18), spine=(21, -22, 17), head=(-10, -42, -10), hipsrot=(0, 0, 15)), arms(0, 14, 18, abR=62)),
                               [(M(H(0, -0.015, -0.03), SP(2, 0, 3)), 1, 0.0), (M(ARM_R(8, 8, 0), ARM_L(-6, 0, 10)), 1, 0.7)], 40, 4)),
    ("brake", True, cycle(BRAKE, [(M(H(0, 0, -0.01), SP(2, 0, 1)), 4, 0.0), (M(ARM_L(0, 6, 0), ARM_R(0, 6, 0)), 2, 1.0)], 12, 1)),
    ("jumpCharge", True, cycle(JCHARGE, [(M(H(0, 0, -0.025), SP(3, 0, 0)), 2, 0.0), (M(ARM_L(-6, 0, 6), ARM_R(-6, 0, 6)), 2, 0.0)], 16, 2)),
    ("takeoff", False, [(0, JCHARGE), (3, pose_set(TAKEOFF, mk(hips=(0, 0, 0.06), spine=(-10, -10, 0), head=(-10, -20, 0)), arms(55, 80, 5))), (7, TAKEOFF), (12, AIR)]),
    ("airIdle", True, cycle(pose_set(AIR, mk(hips=(0, 0, -0.12), spine=(14, -10, 0), head=(-10, -22, 0))),
                            [(M(ARM_L(10, 12, 10), ARM_R(-10, 12, -10)), 1, 0.0), (M(H(0, 0, -0.02), SP(2, 0, 2)), 2, 0.4)], 40, 4)),
    ("grab", True, [(0, GRAB), (5, pose_set(GRAB, mk(hips=(0, 0, -0.27), spine=(54, -24, 14), head=(-32, -34, 0)))),
                    (12, pose_set(GRAB, mk(hips=(0, 0, -0.26), spine=(52, -14, 4), head=(-30, -22, 6)), arms(55, 20, 30, pR=10, abR=80, elR=5))),
                    (18, pose_set(GRAB, mk(hips=(0, 0, -0.27), spine=(54, -26, 16), head=(-32, -36, -4)))), (24, GRAB)]),
    # other grabs: the free arm balances, the spine turns towards the hand that holds the board
    ("grabNose", True, cycle(pose_set(mk(hips=(0, 0.05, -0.27), spine=(56, 24, -8), head=(-34, 6, 0)), arms(62, 12, 15, pR=-45, abR=80, elR=15)),
                             [(M(ARM_R(8, 10, 8), SP(3, 3, 2)), 1, 0.0)], 24, 3)),
    ("grabTail", True, cycle(pose_set(mk(hips=(0, -0.05, -0.27), spine=(44, -44, 12), head=(-24, -34, 0)), arms(25, 95, 15, pR=35, abR=12, elR=10)),
                             [(M(ARM_L(8, 10, 8), SP(3, -3, 2)), 1, 0.0)], 24, 3)),
    ("grabMethod", True, cycle(pose_set(mk(hips=(0, 0, -0.25), spine=(-14, -26, -26), head=(10, -30, 14)), arms(-35, 8, 35, pR=20, abR=150, elR=10)),
                               [(M(ARM_R(8, 8, 8), SP(3, 0, 3)), 1, 0.0)], 24, 3)),
    ("spin", True, [(0, SPIN_OPEN), (4, SPIN_WRAP), (10, pose_set(SPIN_WRAP, mk(hips=(0, 0, -0.16), spine=(24, -8, 6)))), (16, SPIN_WRAP), (20, SPIN_OPEN)]),
    ("flip", True, [(0, FLIP), (5, FLIP_TIGHT), (15, FLIP_TIGHT), (20, FLIP)]),
    ("grind", True, cycle(GRIND, [(M(SP(0, 0, 7), HR(0, 0, 4), H(0, 0.02, 0)), 1, 0.0), (M(ARM_L(0, 12, 6), ARM_R(0, -10, -6)), 1, 1.2), (M(HD(0, 8, 4)), 2, 0.5)], 30, 3)),
    ("landSoft", False, [(0, AIR), (3, LAND), (6, pose_set(LAND, mk(hips=(0, 0, -0.28), spine=(34, -12, 0)))), (11, pose_set(GLIDE, mk(hips=(0, 0, -0.04), spine=(8, -14, 0)))), (16, GLIDE)]),
    ("landHard", False, [(0, AIR), (3, pose_set(LAND, mk(hips=(0, 0, -0.35), spine=(50, -12, 0), head=(-25, -22, 0)), arms(30, 70, 20))),
                         (9, pose_set(LAND, mk(hips=(0, 0, -0.3), spine=(40, -4, 8)), arms(10, 85, 10, abR=40))),
                         (15, pose_set(LAND, mk(spine=(36, -18, -8)), arms(10, 40, 30, abR=80))), (26, GLIDE)]),
    ("hit", False, [(0, GLIDE), (3, HIT), (7, pose_set(HIT, mk(spine=(-36, -10, 22), head=(28, -10, 20)))), (13, pose_set(HIT, mk(spine=(-12, -10, -8), head=(5, -10, -5)))), (24, GLIDE)]),
    ("fall", False, [(0, HIT), (6, FALL), (12, pose_set(FALL, mk(spine=(-50, 10, -25), head=(30, 25, -20)), arms(-100, 130, 5, pR=-50, abR=80))),
                     (20, pose_set(FALL, mk(spine=(-35, -10, 35)))), (30, FALL), (40, pose_set(FALL, mk(head=(25, 5, 15))))]),
    ("recover", False, [(0, FALL), (8, DIZZY), (12, pose_set(DIZZY, mk(head=(10, -15, 15)))), (16, pose_set(DIZZY, mk(head=(10, 20, -15)))), (24, GLIDE)]),
    ("liftEnter", False, [(0, GLIDE), (8, pose_set(LIFT, mk(hips=(0, 0, -0.08)))), (15, LIFT)]),
    ("liftIdle", True, cycle(LIFT, [(M(HD(0, 25, 3)), 1, 0.0), (M(SP(2, 0, 0)), 2, 0.0), (M(ARM_L(0, 0, 8), ARM_R(0, 0, -8)), 1, 1.0)], 72, 6)),
    ("liftExit", False, [(0, LIFT), (8, pose_set(GLIDE, mk(hips=(0, 0, -0.14)))), (15, GLIDE)]),
    ("defeat", True, cycle(DEFEAT, [(M(HD(4, 20, 3)), 1, 0.0), (M(SP(3, 0, 0), H(0, 0, -0.01)), 2, 0.0)], 60, 5)),
]


def apply_pose(rig, pose):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = Quaternion()
        pb.location = Vector()
    for bn, v in pose.items():
        if bn == "hips_loc":
            rig.pose.bones["hips"].location = loc_local(rig, "hips", Vector(v) * LEG_K)
            continue
        if bn.endswith("_loc"):
            ib = bn[:-4]
            if ib in rig.pose.bones:
                rig.pose.bones[ib].location = loc_local(rig, ib, Vector(v))
            continue
        if bn not in rig.pose.bones:
            continue
        if isinstance(v, Quaternion):   # armature-space relative rotation (motion transfer)
            bm = rig.data.bones[bn].matrix_local.to_3x3().to_quaternion()
            rig.pose.bones[bn].rotation_quaternion = bm.inverted() @ v @ bm
            continue
        rig.pose.bones[bn].rotation_quaternion = pose_q(rig, bn, *v)


def key_all(rig, frame):
    for pb in rig.pose.bones:
        if pb.name.startswith("pole") or pb.name == "root":
            continue
        if pb.name.startswith("ik"):
            pb.keyframe_insert("location", frame=frame)   # rest in authored clips; the push clip lifts the back foot
            continue
        pb.keyframe_insert("rotation_quaternion", frame=frame)
        if pb.name == "hips":
            pb.keyframe_insert("location", frame=frame)


# ---------------- motion-captured clips (Mixamo, optional) -----------------
# name -> (file in source_art/anim_import, reference frame, gain, lift back foot, loop blend frames)
MOCAP = {
    # Skateboarding.fbx (riding still) was tried for "glide": its body moves < 3 degrees, less than the
    # authored glide cycle, so it is not used.
    "push": ("Skateboarding_1.fbx", 0, 1.0, True, 8),      # pushing with the back foot (start, low speed)
}
MIX = {}

def load_mocap():
    for name, (fn, *_rest) in MOCAP.items():
        path = mixr.available(ROOT, fn)
        if path:
            MIX[name] = mixr.sample(path, 24)   # build scenes run at the factory 24 fps
            print(f"MOCAP {name} <- {fn} ({len(MIX[name])} frames)")


def char_q(p=0, y=0, r=0):
    return axis_q(R, -p) @ axis_q(U, y) @ axis_q(F, r)


def own_scale(keys):
    """Captured hip moves already fit this body: cancel the scaling apply_pose gives to the authored ones."""
    return [(fr, {**p, "hips_loc": tuple(x / LEG_K for x in p["hips_loc"])} if "hips_loc" in p else p) for fr, p in keys]


def mocap_clips(rig):
    base = {b: char_q(*GLIDE.get(b, (0, 0, 0))) for b in mixr.ORDER}
    leg_scale = rig.data.bones["hips"].head_local.z / 0.85
    out = []
    for name, frames in MIX.items():
        _fn, ref, gain, foot, lb = MOCAP[name]
        out.append((name, True, own_scale(mixr.transfer(frames, base, GLIDE["hips_loc"], ref=ref, gain=gain,
                                                        leg_scale=leg_scale, move_back_foot=foot, loop_blend=lb))))
    return out


# Rokoko free mocap (HumanIK FBX), absolute-pose transfer. clip -> (rider -> file, options)
# window=None: automatic (most energetic stretch that loops); fixed windows are capture frames at 24 fps.
_V = {
    "niko": "AirGuitar_HUMANIK_769.fbx", "mika": "MacarenaDance_HUMANIK_769.fbx",
    "taro": "Dancing_Marching_HUMANIK_769.fbx", "luna": "Dance02_FlappyDance_HUMANIK_769.fbx",
    "boro": "InflatableTubeManDance_HUMANIK_769.fbx", "yuki": "Dancing02_HUMANIK_769.fbx",
    "zed": "Emote_Celebrate_HUMANIK_769.fbx", "kaito": "Emote_JumpforJoy_HUMANIK_769.fbx",
    "pippa": "SillyDance_Short_HUMANIK_TF1.fbx",
}
_I = {
    "niko": "Idle_01_HUMANIK_TF1.fbx", "mika": "Idle_Conversation_HUMANIK_769.fbx",
    "taro": "Idle_HUMANIK_769.fbx", "luna": "Idle_CharacterLoading02_HUMANIK_769.fbx",
    "boro": "Idle_03_HUMANIK_TF1.fbx", "yuki": "Idle_CharacterLoading01_HUMANIK_769.fbx",
    "zed": "Idle_02_HUMANIK_TF1.fbx", "kaito": "Idle_01_HUMANIK_TF1.fbx",
    "pippa": "Idle_CharacterLoading02_HUMANIK_769.fbx",
}
ABS = {
    "victory": (_V, dict()),
    "idle": (_I, dict(length=(120, 168))),
    # Pilot_Wave (seated) was tried for liftIdle with upper_only=True: the chosen stretch read as a slumped head,
    # no visible wave, so the authored lift clip stays.
    # strapped-in fall: body goes over, board stays on the feet; then the get-up
    # two strapped-in falls (board stays on the feet), each with its matching get-up:
    #   Rokoko "Falling" (over to the side, sits up) and Mixamo "Knocked Down" + "Getting Up" (flat on the back)
    "fall": ({**{r: "Falling_HUMANIK_769.fbx" for r in ("niko", "taro", "yuki", "kaito", "pippa")},
              **{r: "Knocked_Down.fbx" for r in ("mika", "luna", "boro", "zed")}},
             dict(window=(30, 108), speed=2.0, loop=False, hips_clamp=0.35, z_range=(-0.62, 0.05),
                  per_file={"Knocked_Down.fbx": dict(window=(6, 60), speed=1.3, z_bias=0.06)})),
    "recover": ({**{r: "Falling_HUMANIK_769.fbx" for r in ("niko", "taro", "yuki", "kaito", "pippa")},
                 **{r: "Getting_Up.fbx" for r in ("mika", "luna", "boro", "zed")}},
                dict(window=(350, 400), speed=2.0, loop=False, hips_clamp=0.35, z_range=(-0.62, 0.05),
                     per_file={"Getting_Up.fbx": dict(window=(66, 146), speed=2.5, z_bias=0.12)})),
    # Mixamo "Jogging Stumble": stagger when hit by a power (feet stay on the board)
    "hit": ({"*": "Jogging_Stumble.fbx"}, dict(window=(2, 28), speed=1.0, loop=False, hips_clamp=0.12)),
}
_SAMPLES = {}
ABS_CLIPS = {}   # (clip, rider) -> (sample, window)


def load_abs(ids):
    for clip, (files, opt) in ABS.items():
        for rid in ids:
            fn = files.get(rid, files.get("*", ""))
            path = mixr.available(ROOT, fn) if fn else ""
            if not path:
                continue
            if fn not in _SAMPLES:
                _SAMPLES[fn] = mixr.sample_abs(path, 24)
            smp = _SAMPLES[fn]
            o = {**opt, **opt.get("per_file", {}).get(fn, {})}
            win = o.get("window") or mixr.pick_window(smp, length=o.get("length", (96, 144)))
            ABS_CLIPS[(clip, rid)] = (smp, win, o)
            print(f"MOCAP {clip}/{rid} <- {fn} frames {win[0]}-{win[1]}")


def abs_clip(rig, clip, rid):
    smp, win, opt = ABS_CLIPS[(clip, rid)]
    our_dir = {b: (rig.data.bones[b].tail_local - rig.data.bones[b].head_local).normalized() for b in mixr.ORDER}
    leg_scale = rig.data.bones["hips"].head_local.z / smp["rest_h"]
    base = opt.get("base")
    kw = {}
    if base is not None:
        kw = dict(base_q={b: char_q(*base.get(b, (0, 0, 0))) for b in mixr.ORDER}, base_hips_loc=base["hips_loc"])
    return own_scale(mixr.transfer_abs(smp, win, our_dir, F, leg_scale, loop_blend=10 if opt.get("loop", True) else 0,
                                       hips_clamp=opt.get("hips_clamp", 0.1), z_range=opt.get("z_range", (-0.3, 0.08)),
                                       speed=opt.get("speed", 1.0), upper_only=opt.get("upper_only", False),
                                       z_bias=opt.get("z_bias", 0.0), **kw))


def make_actions(rig, victory_kind, rid=""):
    rig.animation_data_create()
    clips = list(CLIPS)
    if MIX:
        clips = [c for c in clips if c[0] not in MIX] + mocap_clips(rig)
    v = VICTORY[victory_kind]
    mid = padd(v[1], {"hips_loc": (0, 0, 0.02)})          # small overshoot for snap
    clips.append(("victory", True, [(0, v[0]), (8, mid), (15, v[1]), (22, mid), (30, v[0])]))
    mo = {c: (c, ABS[c][1].get("loop", True), abs_clip(rig, c, rid)) for c in ABS if (c, rid) in ABS_CLIPS}
    clips = [mo.pop(c[0]) if c[0] in mo else c for c in clips]
    actions = []
    for name, loop, keys in clips:
        act = bpy.data.actions.new(name)
        rig.animation_data.action = act
        for fr, pose in keys:
            apply_pose(rig, pose)
            key_all(rig, fr)
        act.use_fake_user = True
        act.use_frame_range = True
        act.frame_range = (0, keys[-1][0])
        actions.append(act)
        # NLA track so the exporter picks every clip
        tr = rig.animation_data.nla_tracks.new(); tr.name = name
        tr.strips.new(name, 0, act)
        tr.mute = True
        rig.animation_data.action = None
    apply_pose(rig, IDLE)
    return actions


def preview(rid, outdir):
    """Look-dev: body + rig in the idle pose only, exported outside the project (seconds instead of a full build)."""
    global CLIPS
    reset()
    s = RIDERS[rid]
    body, j = build_mesh(rid, s)
    rig = build_armature(rid, j); body.parent = rig
    body.modifiers.new("Armature", "ARMATURE").object = rig
    rig.animation_data_create()
    act = bpy.data.actions.new("idle"); rig.animation_data.action = act
    apply_pose(rig, IDLE); key_all(rig, 0); key_all(rig, 2)
    export_glb(os.path.join(outdir, f"{rid}.glb"), animations=True)
    print(f"PREVIEW {rid} tris={tri_count([body])} mats={len(body.data.materials)}")


def build(rid):
    reset()
    s = RIDERS[rid]
    body, j = build_mesh(rid, s)
    rig = build_armature(rid, j)
    body.parent = rig
    m = body.modifiers.new("Armature", "ARMATURE"); m.object = rig
    make_actions(rig, s["victory"], rid)
    rig.name = rid
    tris = tri_count([body])
    save_blend(os.path.join(ROOT, "source_art", "blend", f"rider_{rid}.blend"))
    export_glb(os.path.join(ROOT, "assets", "models", "riders", f"{rid}.glb"), animations=True)
    print(f"RIDER {rid} tris={tris}")
    return tris


if __name__ == "__main__":
    ids = [a for a in sys.argv[1:] if not a.startswith("--")] or list(RIDERS.keys())
    if "--preview" in sys.argv:   # build_riders.py --preview <outdir> <ids...>
        out = sys.argv[sys.argv.index("--preview") + 1]
        for r in [i for i in ids if i in RIDERS]:
            preview(r, out)
        sys.exit(0)
    load_mocap()
    load_abs(ids)
    for r in ids:
        build(r)
