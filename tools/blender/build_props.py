"""Builds props.glb (vegetation, structures, lift parts) and items.glb (12 power-ups, coin, stations, skill target).
Items only: python tools/blender/build_props.py items
Run: python tools/blender/build_props.py  (inside the bpy venv)"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from lib import *
from sculpt import bake
import nature as N

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
P = math.pi


def C(h, r=0.6, m=0.0, e=None, es=1.0):
    return mat("M_" + h.strip("#"), hexc(h), r, m, hexc(e) if e else None, es)


def build_props():
    objs = []
    # --- vegetation (6 trees, 4 bushes, 3 rocks, 4 snowbanks)
    done = []   # already baked
    done.append(N.pine("tree_pine_a", 9, 2.5, 6, "#1c5238", "#3f8f5e", 1))
    done.append(N.pine("tree_pine_b", 14, 3.1, 8, "#17452f", "#33805a", 2))
    done.append(N.pine("tree_pine_night", 10, 2.7, 6, "#12344a", "#2f7088", 3))
    done.append(N.branching("tree_dead", 7.5, 0.34, "#5b473c", 4, 0.5, 9, None, 0.6))
    done.append(N.leafy("tree_birch", 8.5, "#e6e0d6", ["#a8481c", "#e08a2c", "#ffc65a"], 6))
    done.append(N.leafy("tree_frost", 7.5, "#6a5a64", ["#7f9ad8", "#bcd2f8", "#f4f8ff"], 9, 1.08, 0.5))
    done.append(N.giant_tree("tree_giant"))
    for i, (col, sz) in enumerate([("#2f7048", 1.0), ("#3f8244", 1.3), ("#24604a", 0.8), ("#6a8a9a", 1.1)]):
        done.append(N.bush(f"bush_{i}", col, sz, i + 1))
    done.append(N.rock("rock_grey", "#7f8698", (2.0, 1.6, 1.5), 3))
    done.append(N.rock("rock_dark", "#4a3e3d", (2.6, 2.0, 1.9), 8, 0.35))
    done.append(N.rock("rock_ice", "#8fd6f2", (1.5, 1.3, 2.3), 5, 0.3))
    for i in range(4):
        done.append(N.snowbank(f"snowbank_{i}", i))
    # --- fences (5)
    for i, (col, h) in enumerate([("#b06a3a", 1.1), ("#d23b3b", 0.9), ("#3a7ad2", 0.9), ("#8a8f99", 1.2), ("#e8b030", 1.0)]):
        parts = []
        for k in range(3):
            parts.append(cyl(f"f{i}p{k}", 0.08, h, (k * 2.0 - 2, 0, h / 2), material=C("#5a3b26"), verts=6))
        if i in (1, 2, 4):  # safety net / banner fences
            parts.append(box(f"f{i}net", (4.2, 0.04, h * 0.6), (0, 0, h * 0.6), material=C(col, 0.8)))
            for k in range(4):
                parts.append(box(f"f{i}st{k}", (0.45, 0.05, h * 0.6), (k * 1.0 - 1.5, 0.0, h * 0.6), material=C("#ffffff", 0.7)))
        else:
            for z in (0.35, 0.8):
                parts.append(box(f"f{i}r{z}", (4.2, 0.08, 0.12), (0, 0, z * h), material=C(col, 0.7, 0.4 if i == 3 else 0)))
        objs.append(join(parts, f"fence_{i}"))
    # --- signs (6): arrows L/R, jump, caution, items, lift
    sign_cols = [("sign_left", "#ff4d3a"), ("sign_right", "#ff4d3a"), ("sign_jump", "#ffb400"), ("sign_caution", "#ffd000"), ("sign_items", "#3ad27a"), ("sign_lift", "#3a8aff")]
    for n, col in sign_cols:
        parts = [cyl(n + "_p1", 0.08, 2.4, (-0.9, 0, 1.2), material=C("#cfd4dc", 0.4, 0.8), verts=6),
                 cyl(n + "_p2", 0.08, 2.4, (0.9, 0, 1.2), material=C("#cfd4dc", 0.4, 0.8), verts=6),
                 box(n + "_b", (2.4, 0.12, 1.2), (0, 0, 2.2), material=C(col, 0.5), bevel=0.04)]
        if n in ("sign_left", "sign_right"):
            s = -1 if n == "sign_left" else 1
            for k in range(3):
                parts.append(cyl(n + f"_ar{k}", 0.38, 0.06, (s * (k * 0.6 - 0.6), -0.08, 2.2), rot=(P / 2, 0, 0), material=C("#ffffff", 0.5), verts=3))
                parts[-1].rotation_euler = (P / 2, s * P / 2, 0)
        elif n == "sign_jump":
            parts.append(cyl(n + "_tri", 0.45, 0.06, (0, -0.08, 2.2), rot=(P / 2, 0, 0), material=C("#ffffff", 0.5), verts=3))
        elif n == "sign_caution":
            parts.append(box(n + "_ex", (0.16, 0.05, 0.6), (0, -0.08, 2.3), material=C("#1a1a1a")))
            parts.append(box(n + "_dot", (0.16, 0.05, 0.16), (0, -0.08, 1.85), material=C("#1a1a1a")))
        elif n == "sign_items":
            parts.append(sphere(n + "_orb", 0.35, (0, -0.15, 2.2), material=C("#ffffff", 0.3), seg=10, rings=6))
        else:
            parts.append(box(n + "_cab", (0.6, 0.05, 0.5), (0, -0.08, 2.15), material=C("#ffffff")))
        objs.append(join(parts, n))
    # --- flags / gates
    for i, col in enumerate(["#ff3a6e", "#2ab0ff", "#ffd23a"]):
        parts = [cyl(f"flag{i}p", 0.05, 2.0, (0, 0, 1.0), material=C("#eeeeee", 0.4, 0.5), verts=6),
                 box(f"flag{i}c", (0.9, 0.03, 0.6), (0.45, 0, 1.65), material=C(col, 0.7))]
        objs.append(join(parts, f"flag_{i}"))
    # --- lanterns (4)
    for i, (col, glow) in enumerate([("#ff5a3a", "#ffb070"), ("#ffd23a", "#fff0a0"), ("#3ad2ff", "#b0f0ff"), ("#d23aff", "#f0b0ff")]):
        parts = [cyl(f"ln{i}p", 0.07, 3.2, (0, 0, 1.6), material=C("#2a2a30", 0.5, 0.6), verts=6),
                 box(f"ln{i}arm", (0.9, 0.06, 0.06), (0.4, 0, 3.1), material=C("#2a2a30", 0.5, 0.6)),
                 sphere(f"ln{i}g", 0.3, (0.8, 0, 2.75), scale=(1, 1, 1.25), material=C(col, 0.4, 0, glow, 4.0), seg=10, rings=7)]
        objs.append(join(parts, f"lantern_{i}"))
    # --- rails (3)
    for i, (L, col) in enumerate([(10, "#c8ccd4"), (16, "#ff7a3a"), (8, "#5ad2ff")]):
        parts = [cyl(f"r{i}bar", 0.09, L, (0, 0, 0.9), rot=(P / 2, 0, 0), material=C(col, 0.3, 0.9), verts=10)]
        for k in range(int(L // 4) + 1):
            parts.append(cyl(f"r{i}l{k}", 0.06, 0.9, (0, -L / 2 + k * L / int(L // 4), 0.45), material=C("#555a66", 0.5, 0.8), verts=6))
        objs.append(join(parts, f"rail_{i}"))
    # --- ramps (4) kicker shapes
    for i, (w, l, h, col) in enumerate([(6, 5, 1.2, "#f2f6ff"), (8, 7, 1.8, "#e6eefc"), (4, 4, 1.0, "#c08850"), (10, 9, 2.4, "#f2f6ff")]):
        v = [(-w / 2, -l / 2, 0), (w / 2, -l / 2, 0), (w / 2, l / 2, 0), (-w / 2, l / 2, 0), (w / 2, l / 2, h), (-w / 2, l / 2, h)]
        f = [(0, 1, 2, 3), (0, 3, 5), (1, 4, 2), (0, 5, 4, 1), (3, 2, 4, 5)]
        o = mesh_from(f"ramp_{i}", v, [list(reversed(x)) for x in f], material=C(col, 0.6))
        objs.append(o)
    # --- bridges (3), tunnels (4), buildings (6)
    for i, (L, col) in enumerate([(16, "#8a5a32"), (24, "#6a6f7a"), (12, "#b03a3a")]):
        parts = [box(f"br{i}d", (6, L, 0.4), (0, 0, 0), material=C(col, 0.7)),
                 box(f"br{i}rl", (0.2, L, 1.0), (-3, 0, 0.7), material=C(col, 0.7)),
                 box(f"br{i}rr", (0.2, L, 1.0), (3, 0, 0.7), material=C(col, 0.7))]
        for k in range(int(L // 4)):
            parts.append(cyl(f"br{i}post{k}", 0.25, 8, (-3, -L / 2 + k * 4 + 2, -4), material=C("#4a3a30"), verts=6))
            parts.append(cyl(f"br{i}postr{k}", 0.25, 8, (3, -L / 2 + k * 4 + 2, -4), material=C("#4a3a30"), verts=6))
        objs.append(join(parts, f"bridge_{i}"))
    for i, (col, R) in enumerate([("#6a6f7a", 9), ("#4a3a30", 8), ("#8fd0ee", 10), ("#3a302e", 9)]):
        t = torus(f"tunnel_{i}", R, 1.2, (0, 0, 0), rot=(P / 2, 0, 0), material=C(col, 0.85), seg=20, cseg=6)
        t.scale = (1, 1, 1)
        objs.append(t)
    for args, kw in ((("building_chalet", 6, 5, 3.5, "#b87a45", "#a83a30"), dict(balcony=True)), (("building_cabin", 4.5, 4, 3, "#8f5f38", "#3f628f"), {}),
                     (("building_shop", 7, 5, 4, "#d9b98a", "#2f8a60"), dict(balcony=True)), (("building_station", 9, 6, 4.5, "#8f9bb0", "#c8403a"), dict(chimney=False, metal=True)),
                     (("building_lodge", 10, 7, 5, "#7a5236", "#33466e"), dict(balcony=True)), (("building_hut_metal", 5, 4, 3, "#7f8894", "#6a4634"), dict(chimney=False, metal=True))):
        done.append(N.house(*args, **kw))
    # --- lift parts (tower, cabin variants x4, stations)
    tw = [cyl("tw_pole", 0.35, 18, (0, 0, 9), material=C("#9aa3b0", 0.4, 0.8), verts=10, r2=0.25),
          box("tw_arm", (6, 0.4, 0.4), (0, 0, 18), material=C("#9aa3b0", 0.4, 0.8)),
          cyl("tw_wheel1", 0.5, 0.2, (-2.6, 0, 17.6), rot=(P / 2, 0, 0), material=C("#333840", 0.5, 0.8), verts=12),
          cyl("tw_wheel2", 0.5, 0.2, (2.6, 0, 17.6), rot=(P / 2, 0, 0), material=C("#333840", 0.5, 0.8), verts=12)]
    objs.append(join(tw, "lift_tower"))
    for i, (col, accent) in enumerate([("#d23a3a", "#ffffff"), ("#3a8aff", "#ffd23a"), ("#ffd23a", "#2a2a30"), ("#3ad27a", "#ffffff")]):
        parts = [box(f"cab{i}b", (1.6, 1.6, 1.8), (0, 0, -2.4), material=C(col, 0.5), bevel=0.25, segs=2),
                 box(f"cab{i}w", (1.66, 1.2, 0.7), (0, 0, -2.1), material=C("#bfe6ff", 0.1, 0.2)),
                 box(f"cab{i}st", (1.7, 1.7, 0.18), (0, 0, -3.2), material=C(accent, 0.5)),
                 cyl(f"cab{i}hang", 0.06, 1.6, (0, 0, -0.7), material=C("#333840", 0.4, 0.8), verts=6),
                 box(f"cab{i}grip", (0.5, 0.3, 0.3), (0, 0, 0), material=C("#333840", 0.4, 0.8))]
        objs.append(join(parts, f"lift_cabin_{i}"))
    st = [box("ls_base", (10, 8, 0.6), (0, 0, 0.3), material=C("#9aa3b0", 0.6)),
          box("ls_roof", (11, 9, 0.5), (0, 0, 7), material=C("#d23a3a", 0.6), bevel=0.1),
          cyl("ls_wheel", 3.0, 0.5, (0, 0, 6.2), material=C("#333840", 0.4, 0.8), verts=24)]
    for x in (-4.5, 4.5):
        for y in (-3.5, 3.5):
            st.append(cyl(f"ls_col{x}{y}", 0.3, 6.6, (x, y, 3.6), material=C("#9aa3b0", 0.4, 0.8), verts=8))
    objs.append(join(st, "lift_station"))
    # gate arch (start/finish)
    arch = [cyl("ga_l", 0.4, 6, (-9, 0, 3), material=C("#2a2a30", 0.5, 0.5), verts=10),
            cyl("ga_r", 0.4, 6, (9, 0, 3), material=C("#2a2a30", 0.5, 0.5), verts=10),
            box("ga_b", (19, 0.5, 1.6), (0, 0, 6.2), material=C("#ff3a6e", 0.5), bevel=0.1),
            box("ga_c1", (2, 0.55, 1.6), (-6, 0, 6.2), material=C("#ffffff", 0.5)),
            box("ga_c2", (2, 0.55, 1.6), (6, 0, 6.2), material=C("#ffffff", 0.5))]
    objs.append(join(arch, "gate_arch"))
    # hazards: log and wagon
    lg = [cyl("log_body", 0.45, 6.0, (0, 0, 0.45), rot=(0, P / 2, 0), material=C("#6b4a2e", 0.9), verts=12),
          cyl("log_end1", 0.42, 0.05, (3.0, 0, 0.45), rot=(0, P / 2, 0), material=C("#c8a070", 0.9), verts=12),
          cyl("log_end2", 0.42, 0.05, (-3.0, 0, 0.45), rot=(0, P / 2, 0), material=C("#c8a070", 0.9), verts=12),
          sphere("log_snow", 0.5, (0, 0, 0.85), scale=(5.6, 0.8, 0.3), material=C("#f4f8ff", 0.5), seg=12, rings=5)]
    objs.append(join(lg, "log"))
    wg = [box("wg_body", (2.6, 7.0, 2.4), (0, 0, 1.9), material=C("#8a3a2a", 0.8, 0.3), bevel=0.1),
          box("wg_roof", (2.8, 7.2, 0.3), (0, 0, 3.2), material=C("#5a5f68", 0.6, 0.7), bevel=0.05),
          box("wg_snow", (2.7, 7.1, 0.25), (0, 0, 3.45), material=C("#f4f8ff", 0.5), bevel=0.1),
          box("wg_win", (2.65, 4.5, 0.8), (0, 0, 2.3), material=C("#2a3040", 0.2, 0.3)),
          box("wg_chassis", (2.2, 6.6, 0.4), (0, 0, 0.6), material=C("#2a2a30", 0.6, 0.6))]
    for y in (-2.4, 2.4):
        for x in (-1.0, 1.0):
            wg.append(cyl(f"wg_w{x}{y}", 0.45, 0.2, (x, y, 0.45), rot=(0, P / 2, 0), material=C("#2a2a30", 0.5, 0.8), verts=12))
    objs.append(join(wg, "wagon"))
    for o in objs:   # man-made props: material colours + contact shading into vertex colours (1-3 draw calls each)
        smooth(o, 35)
        bake(o, ao=0.45, ao_dist=0.6, rays=8)
    return done + objs


def build_items():
    objs = []
    coin = [cyl("coin_body", 0.45, 0.12, (0, 0, 0), rot=(P / 2, 0, 0), material=C("#ffc21a", 0.25, 0.15, "#ff9a00", 0.4), verts=20),
            cyl("coin_star", 0.25, 0.14, (0, 0, 0), rot=(P / 2, 0, 0), material=C("#fff0a0", 0.2, 0.15), verts=5)]
    objs.append(join(coin, "coin"))
    # item station types: offensive (red), utility (blue)
    for n, col in (("station_offense", "#ff3a3a"), ("station_utility", "#3a9aff")):
        parts = [cyl(n + "_base", 1.6, 0.5, (0, 0, 0.25), material=C("#2a2a30", 0.5, 0.5), verts=16),
                 cyl(n + "_post", 0.25, 3.0, (0, 0, 1.75), material=C("#cfd4dc", 0.4, 0.8), verts=8),
                 box(n + "_box", (2.2, 2.2, 2.2), (0, 0, 4.2), material=C(col, 0.3, 0.1, col, 0.6), bevel=0.3, segs=3),
                 sphere(n + "_q", 0.5, (0, -1.15, 4.2), scale=(1, 0.3, 1), material=C("#ffffff", 0.3, 0, "#ffffff", 1.0), seg=12, rings=6)]
        objs.append(join(parts, n))
    # items
    objs.append(sphere("item_snowball", 0.45, material=C("#f6faff", 0.45), seg=14, rings=9))
    mine = [cyl("mine_b", 0.6, 0.25, material=C("#8fd0ee", 0.2, 0.1, "#4ab0ff", 0.6), verts=8),
            cyl("mine_sp", 0.15, 0.6, (0, 0, 0.3), material=C("#dff6ff", 0.1), verts=6, r2=0.0)]
    for k in range(6):
        a = k * P / 3
        mine.append(cyl(f"mine_s{k}", 0.1, 0.5, (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.05), rot=(math.sin(a) * P / 2.2, -math.cos(a) * P / 2.2, 0), material=C("#dff6ff", 0.1), verts=5, r2=0))
    objs.append(join(mine, "item_icemine"))
    gust = [torus("gust_r1", 0.5, 0.08, material=C("#a0ffea", 0.3, 0, "#60ffd0", 2.0), seg=20, cseg=6),
            torus("gust_r2", 0.32, 0.06, (0, 0, 0.3), material=C("#a0ffea", 0.3, 0, "#60ffd0", 2.0), seg=16, cseg=6),
            cyl("gust_c", 0.12, 0.9, (0, 0, -0.2), material=C("#ffffff", 0.3, 0, "#ffffff", 1.0), verts=8, r2=0.0)]
    objs.append(join(gust, "item_gust"))
    objs.append(sphere("item_shield", 1.25, material=C("#7af0ff", 0.05, 0.0, "#5ad0ff", 0.8), seg=20, rings=12))
    peng = [sphere("pg_b", 0.45, (0, 0, 0.45), scale=(1, 0.9, 1.25), material=C("#1a1e2a", 0.6), seg=14, rings=9),
            sphere("pg_belly", 0.36, (0, -0.15, 0.42), scale=(0.9, 0.7, 1.1), material=C("#ffffff", 0.6), seg=12, rings=8),
            cyl("pg_beak", 0.1, 0.25, (0, -0.48, 0.65), rot=(P / 2, 0, 0), material=C("#ffa020", 0.5), verts=6, r2=0.0),
            sphere("pg_el", 0.07, (-0.14, -0.38, 0.8), material=C("#ffffff", 0.2), seg=8, rings=5),
            sphere("pg_er", 0.07, (0.14, -0.38, 0.8), material=C("#ffffff", 0.2), seg=8, rings=5),
            box("pg_scarf", (0.75, 0.7, 0.14), (0, 0, 0.62), material=C("#ff3a3a", 0.7), bevel=0.05),
            box("pg_fl", (0.25, 0.35, 0.06), (-0.15, -0.1, 0.02), material=C("#ffa020", 0.5)),
            box("pg_fr", (0.25, 0.35, 0.06), (0.15, -0.1, 0.02), material=C("#ffa020", 0.5))]
    objs.append(join(peng, "item_penguin"))
    fog = [sphere(f"fog{k}", 0.4 + k * 0.08, (math.cos(k * 2.1) * 0.4, math.sin(k * 2.1) * 0.4, k * 0.12), material=C("#c8b8e8", 0.9), seg=10, rings=6) for k in range(5)]
    objs.append(join(fog, "item_fog"))
    spring = [cyl("sp_base", 0.6, 0.15, (0, 0, 0.075), material=C("#3a3a44", 0.4, 0.8), verts=16),
              cyl("sp_top", 0.6, 0.15, (0, 0, 0.9), material=C("#ff3a6e", 0.4, 0.2), verts=16)]
    for k in range(5):
        spring.append(torus(f"sp_c{k}", 0.4, 0.06, (0, 0, 0.2 + k * 0.15), material=C("#cfd4dc", 0.3, 0.9), seg=14, cseg=5))
    objs.append(join(spring, "item_spring"))
    magnet = [torus("mg_u", 0.4, 0.14, rot=(P / 2, 0, 0), material=C("#e02a2a", 0.4, 0.3), seg=20, cseg=8),
              box("mg_tl", (0.3, 0.3, 0.25), (-0.4, 0, -0.1), material=C("#dfe3ea", 0.3, 0.9)),
              box("mg_tr", (0.3, 0.3, 0.25), (0.4, 0, -0.1), material=C("#dfe3ea", 0.3, 0.9))]
    for v in magnet[0].data.vertices:
        if v.co.z < -0.05:
            v.co.z = -0.05
    objs.append(join(magnet, "item_magnet"))
    wave = [mesh_from("wave", [(math.cos(a) * r, math.sin(a) * r, (0.6 if r > 1.0 else 0.0) + 0.3 * math.sin(a * 3)) for r in (0.5, 1.4) for a in [k * 2 * P / 24 for k in range(24)]],
                      [(k, (k + 1) % 24, 24 + (k + 1) % 24, 24 + k) for k in range(24)], material=C("#dff0ff", 0.4, 0, "#9ad0ff", 0.5))]
    objs.append(join(wave, "item_wave"))
    rep = [box("rp_box", (0.8, 0.6, 0.6), (0, 0, 0.3), material=C("#ffffff", 0.4), bevel=0.08),
           box("rp_cx", (0.5, 0.62, 0.14), (0, 0, 0.35), material=C("#3ad27a", 0.4)),
           box("rp_cz", (0.14, 0.62, 0.42), (0, 0, 0.35), material=C("#3ad27a", 0.4)),
           cyl("rp_h", 0.18, 0.08, (0, 0, 0.68), rot=(P / 2, 0, 0), material=C("#555a66", 0.4, 0.8), verts=10)]
    objs.append(join(rep, "item_repair"))
    # leader-seeking comet: glowing star core with a tapered flame tail (points -Y = travel direction)
    comet = [sphere("cm_core", 0.42, material=C("#ffe46a", 0.3, 0, "#ffb020", 2.2), seg=16, rings=10),
             cyl("cm_tail", 0.38, 1.6, (0, 0.95, 0), rot=(P / 2, 0, 0), material=C("#ff7a2a", 0.5, 0, "#ff5a10", 1.6), verts=12, r2=0.02),
             cyl("cm_tail2", 0.22, 1.1, (0, 0.75, 0.18), rot=(P / 2, 0, 0), material=C("#fff0a0", 0.4, 0, "#ffe080", 1.4), verts=10, r2=0.02)]
    for k in range(5):
        a_ = k * 2 * P / 5
        comet.append(cyl(f"cm_sp{k}", 0.1, 0.45, (math.cos(a_) * 0.45, 0, math.sin(a_) * 0.45), rot=(0, -a_ + P / 2, 0), material=C("#fff6c0", 0.3, 0, "#ffd040", 1.8), verts=5, r2=0.0))
    objs.append(join(comet, "item_comet"))
    # whirlwind: stacked spinning rings widening upward around a dark core funnel
    whirl = [cyl("wh_core", 0.08, 1.6, (0, 0, 0.8), material=C("#8090b0", 0.6), verts=8, r2=0.35)]
    for k in range(6):
        whirl.append(torus(f"wh_r{k}", 0.18 + k * 0.11, 0.045, (0.04 * math.sin(k * 1.7), 0.04 * math.cos(k * 1.7), 0.12 + k * 0.27),
                           material=C("#d8e4ff" if k % 2 else "#9fb6ff", 0.5, 0, "#b0c8ff", 0.5), seg=18, cseg=5))
    objs.append(join(whirl, "item_whirl"))
    # skill-game target: wooden post with a red/white ringed board facing -Y (towards the riders)
    tgt = [cyl("tg_post", 0.09, 2.2, (0, 0.12, 1.1), material=C("#8a5a32", 0.8), verts=8),
           cyl("tg_r0", 0.75, 0.08, (0, 0, 2.2), rot=(P / 2, 0, 0), material=C("#f4f4f4", 0.6), verts=24),
           cyl("tg_r1", 0.56, 0.1, (0, 0, 2.2), rot=(P / 2, 0, 0), material=C("#e02a2a", 0.5), verts=24),
           cyl("tg_r2", 0.37, 0.12, (0, 0, 2.2), rot=(P / 2, 0, 0), material=C("#f4f4f4", 0.6), verts=20),
           cyl("tg_r3", 0.18, 0.14, (0, 0, 2.2), rot=(P / 2, 0, 0), material=C("#e02a2a", 0.4, 0, "#ff4040", 0.6), verts=16)]
    objs.append(join(tgt, "target_board"))
    # ---- special pickups (collected on the course) ----
    # golden snowflake: six faceted arms with side branches, gold emissive, on a soft halo ring
    gf = [cyl("gf_core", 0.16, 0.12, rot=(P / 2, 0, 0), material=C("#ffd84a", 0.2, 0.9, "#ffb000", 1.6), verts=6)]
    for k in range(6):
        a_ = k * P / 3
        gf.append(box(f"gf_arm{k}", (0.09, 0.07, 0.62), (math.cos(a_) * 0.33, 0, math.sin(a_) * 0.33), rot=(0, -a_ + P / 2, 0), material=C("#ffe680", 0.2, 0.9, "#ffc020", 1.4)))
        for sgn in (-1, 1):
            b_ = a_ + sgn * 0.6
            gf.append(box(f"gf_br{k}{sgn}", (0.06, 0.06, 0.2), (math.cos(a_) * 0.42 + math.cos(b_) * 0.08, 0, math.sin(a_) * 0.42 + math.sin(b_) * 0.08), rot=(0, -b_ + P / 2, 0), material=C("#fff2b0", 0.2, 0.9, "#ffd040", 1.2)))
    gf.append(torus("gf_halo", 0.62, 0.025, rot=(P / 2, 0, 0), material=C("#fff6d0", 0.3, 0, "#fff0a0", 2.0), seg=28, cseg=4))
    objs.append(join(gf, "special_flake"))
    # turbo crystal: elongated octahedron with an inner glow core
    cr = [mesh_from("cr_shell", [(0, 0, 0.75), (0.38, 0, 0), (0, 0.38, 0), (-0.38, 0, 0), (0, -0.38, 0), (0, 0, -0.75)],
                    [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (5, 2, 1), (5, 3, 2), (5, 4, 3), (5, 1, 4)], material=C("#7ff6ff", 0.05, 0.1, "#30d8ff", 1.8)),
          sphere("cr_core", 0.16, material=C("#ffffff", 0.2, 0, "#c0faff", 3.0), seg=10, rings=6),
          torus("cr_ring", 0.55, 0.03, rot=(0.4, 0, 0), material=C("#a0f0ff", 0.3, 0, "#60e0ff", 1.5), seg=24, cseg=4)]
    objs.append(join(cr, "special_crystal"))
    # mystery box: purple bevelled crate, gold ribbon and an embossed question-mark plate on each face
    mb = [box("mb_box", (1.0, 1.0, 1.0), (0, 0, 0.5), material=C("#8a3ae0", 0.4, 0.1, "#6a20c0", 0.35), bevel=0.08, segs=3),
          box("mb_rib1", (1.04, 0.18, 1.04), (0, 0, 0.5), material=C("#ffcc30", 0.3, 0.8)),
          box("mb_rib2", (0.18, 1.04, 1.04), (0, 0, 0.5), material=C("#ffcc30", 0.3, 0.8)),
          torus("mb_bow1", 0.16, 0.05, (-0.12, 0, 1.08), rot=(0, P / 2, 0.5), material=C("#ffcc30", 0.3, 0.8), seg=14, cseg=5),
          torus("mb_bow2", 0.16, 0.05, (0.12, 0, 1.08), rot=(0, P / 2, -0.5), material=C("#ffcc30", 0.3, 0.8), seg=14, cseg=5)]
    for k, (x, y, rz) in enumerate([(0, -0.53, 0), (0.53, 0, P / 2), (0, 0.53, P), (-0.53, 0, -P / 2)]):
        mb.append(torus(f"mb_q{k}", 0.13, 0.04, (x * 1.0, y * 1.0, 0.62), rot=(P / 2, 0, rz), material=C("#ffffff", 0.3, 0, "#ffffff", 1.2), seg=12, cseg=4))
        mb.append(sphere(f"mb_qd{k}", 0.045, (x * 1.0, y * 1.0, 0.33), material=C("#ffffff", 0.3, 0, "#ffffff", 1.2), seg=8, rings=5))
    objs.append(join(mb, "special_box"))
    # giant coin: large rimmed coin with a raised snowflake-star emblem
    gc = [cyl("gc_body", 0.75, 0.16, rot=(P / 2, 0, 0), material=C("#ffbf1a", 0.25, 0.15, "#ff9a00", 0.5), verts=28),
          torus("gc_rim", 0.72, 0.06, rot=(P / 2, 0, 0), material=C("#ffe070", 0.2, 0.15), seg=28, cseg=6),
          cyl("gc_star", 0.42, 0.2, rot=(P / 2, 0, 0), material=C("#fff0a0", 0.2, 0.15, "#ffe060", 0.6), verts=5)]
    objs.append(join(gc, "special_bigcoin"))
    # snowman target for the power minigame: three stacked snowballs, coal eyes/buttons, carrot nose, scarf, hat, twig arms
    sm = [sphere("sm_b0", 0.62, (0, 0, 0.55), scale=(1, 1, 0.92), material=C("#f4f8ff", 0.7), seg=16, rings=10),
          sphere("sm_b1", 0.46, (0, 0, 1.38), material=C("#f4f8ff", 0.7), seg=16, rings=10),
          sphere("sm_b2", 0.33, (0, 0, 2.0), material=C("#f4f8ff", 0.7), seg=14, rings=9),
          cyl("sm_nose", 0.07, 0.36, (0, -0.42, 2.0), rot=(P / 2, 0, 0), material=C("#ff7a1a", 0.5), verts=8, r2=0.0),
          sphere("sm_e1", 0.045, (-0.12, -0.29, 2.1), material=C("#1a1a22", 0.4), seg=8, rings=5),
          sphere("sm_e2", 0.045, (0.12, -0.29, 2.1), material=C("#1a1a22", 0.4), seg=8, rings=5),
          torus("sm_scarf", 0.33, 0.07, (0, 0, 1.72), material=C("#e0303a", 0.8), seg=18, cseg=6),
          box("sm_tail", (0.12, 0.05, 0.4), (0.2, -0.3, 1.55), rot=(0.2, 0, 0.3), material=C("#e0303a", 0.8)),
          cyl("sm_brim", 0.3, 0.05, (0, 0, 2.28), material=C("#22222a", 0.5), verts=16),
          cyl("sm_hat", 0.2, 0.32, (0, 0, 2.45), material=C("#22222a", 0.5), verts=16),
          cyl("sm_band", 0.205, 0.07, (0, 0, 2.34), material=C("#3a7aff", 0.5), verts=16)]
    for k in range(3):
        sm.append(sphere(f"sm_btn{k}", 0.05, (0, -0.45 + k * 0.0, 1.55 - k * 0.18), material=C("#1a1a22", 0.4), seg=8, rings=5))
    for sgn in (-1, 1):
        sm.append(cyl(f"sm_arm{sgn}", 0.03, 0.8, (sgn * 0.75, 0, 1.55), rot=(0, sgn * 1.1, 0), material=C("#6b4a2e", 0.9), verts=5))
        sm.append(cyl(f"sm_fing{sgn}", 0.02, 0.25, (sgn * 1.08, 0, 1.82), rot=(0, sgn * 0.4, 0), material=C("#6b4a2e", 0.9), verts=5))
    objs.append(join(sm, "snowman"))
    for o in objs:
        smooth(o, 35)
    return objs


def bake_origins():
    """The game places every model by its authored origin and drops node transforms: joined parts kept the first
    part's own offset/rotation, which buried signs and flags, shifted the gate 9 m and laid the coins flat."""
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent is None:
            apply_transform(o)


if __name__ == "__main__":
    only_items = len(sys.argv) > 1 and sys.argv[-1] == "items"
    if not only_items:
        reset()
        po = build_props()
        bake_origins()
        print("props tris", tri_count(po))
        save_blend(os.path.join(ROOT, "source_art", "blend", "props.blend"))
        export_glb(os.path.join(ROOT, "assets", "models", "props", "props.glb"))
    reset()
    io = build_items()
    bake_origins()
    print("items tris", tri_count(io))
    save_blend(os.path.join(ROOT, "source_art", "blend", "items.blend"))
    export_glb(os.path.join(ROOT, "assets", "models", "items", "items.glb"))
    print("OK")
