"""Prepare one generated shape: clean, stand on z=0, scale by the height of the neck (hats and ears vary), landmarks, clay views to be painted.
usage: views.py <rid> <shape.npz> <concept.png> <size, 1 = Niko>  ->  work/<rid>/{hi.npz,marks.json,clay_*.png,concept.png}"""
import sys, os, json; from marks import *; import fix_shape; from PIL import Image
rid, src, con, tall = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]); D = "work/%s/" % rid; os.makedirs(D, exist_ok=True)
v, f = load(src); v = np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1); v, f, parts = biggest(v, f)
v[:, 2] -= v[:, 2].min(); M0, _, _ = marks(v, f); hd = [M0["sole.L"], M0["sole.R"]]
v[:, 0] -= (M0["armpit"]["L"][0] + M0["armpit"]["R"][0]) / 2; v[:, 1] -= M0["hip"][1]; v *= tall * 1.1215 / M0["neck_z"]
v, f = fix_shape.fix(rid, v, f); M, _, _ = marks(v, f); np.savez_compressed(D + "hi.npz", v=v.astype(np.float32), f=f.astype(np.int32)); h = v[:, 2].max()
W, H = 640, 864; ppm = min(H / (1.05 * h), W / (1.04 * 2 * np.abs(v[:, 0]).max())); cam = dict(w=W, h=H, ppm=ppm, c=[0, 0, h / 2])
vn = vnormals(v, f)
im, _ = clay(v, f, Shot("front", W, H, ppm, cam["c"]), vn); Image.fromarray(im).save(D + "clay_front.png")
# turnaround to be painted: left profile, back, right profile in one picture
TW, TH, gap = 896, 640, 26; bw = 2 * np.abs(v[:, 0]).max(); y0, y1 = v[:, 1].min(), v[:, 1].max(); dw = y1 - y0
tp = min(TH / (1.05 * h), (TW - 4 * gap) / (bw + 2 * dw)); sp = (TW - tp * (bw + 2 * dw)) / 4; xs = [int(sp + dw * tp / 2), TW // 2, int(TW - sp - dw * tp / 2)]; im = np.full((TH, TW, 3), 255, np.uint8); turn = []
for w, x in zip(("left", "back", "right"), xs):
    hw = int((dw if w != "back" else bw) * tp / 2 + sp / 2) & ~1; q = dict(name=w, x0=x - hw, w=2 * hw, h=TH, ppm=tp, c=[0, (y0 + y1) / 2 if w != "back" else 0, h / 2]); a, _ = clay(v, f, Shot(w, q["w"], TH, tp, q["c"]), vn)
    lo_, hi_ = max(0, q["x0"]), min(TW, q["x0"] + q["w"]); im[:, lo_:hi_] = np.minimum(im[:, lo_:hi_], a[:, lo_ - q["x0"]:hi_ - q["x0"]]); turn.append(q)
Image.fromarray(im).save(D + "clay_turn.png"); cam["turn"] = turn
M["cam"] = cam; json.dump(M, open(D + "marks.json", "w"), default=float, indent=1); overlay(v, f, M, D + "ov_f.png"); overlay(v, f, M, D + "ov_l.png", "left")
c = Image.open(con).convert("RGB"); c.resize((432, 576), Image.LANCZOS).save(D + "concept.png"); print(rid, "parts", parts, "verts", len(v), "h %.3f" % h, "ppm %.0f" % ppm, "width %.2f" % (np.ptp(v[:, 0])))
