"""Posed previews: textured (or part-coloured) renders of the skinned vertices, from the race-camera side and from the front."""
import sys, json, os; from geo import *; from PIL import Image, ImageDraw; from scipy import ndimage as ni
rid = sys.argv[1]; out = sys.argv[2]; D = "work/%s/" % rid; lo = np.load(D + "lo.npz"); Z = np.load(D + "poses.npz"); f = lo["f"]; rows = []
tex = np.asarray(Image.open(D + "tex.png")).astype(np.float32) if os.path.exists(D + "tex.png") else None
C = np.array([[.75, .75, .78], [.95, .55, .35], [.35, .8, .45], [.3, .6, .95], [.9, .8, .3], [.75, .4, .85]])[lo["seg"]]
a = [float(x) for x in (sys.argv[3] if len(sys.argv) > 3 else "35,200").split(",")]
for ang in a:
    ims = []
    for k in Z.files:
        v = Z[k]; r = np.radians(ang); R = np.array([[np.cos(r), -np.sin(r), 0], [np.sin(r), np.cos(r), 0], [0, 0, 1]]); q = v @ R.T; n0 = vnormals(q, f); s = Shot("front", 420, 520, 300, (0, 0, 0.78)); ray, tri, loc = hit(q, f, s)
        b = trimesh.triangles.points_to_barycentric(q[f[tri]], loc); n = (n0[f[tri]] * b[..., None]).sum(1); n /= np.linalg.norm(n, axis=1)[:, None]; l = 0.55 + 0.5 * np.clip(n @ np.array([-0.35, -0.65, 0.67]), 0, 1)
        if tex is not None:
            t = (lo["uv"][lo["fi"]][tri] * b[..., None]).sum(1) * tex.shape[0] - 0.5; c = np.stack([ni.map_coordinates(tex[..., i], [t[:, 1], t[:, 0]], order=1, mode="nearest") for i in range(3)], -1); l = l * 0.55 + 0.45
        else: c = (C[f[tri]] * b[..., None]).sum(1) * 255
        im = np.full((s.w * s.h, 3), 225.0); im[ray] = (c * l[:, None]).clip(0, 255); im = Image.fromarray(im.reshape(s.h, s.w, 3).astype(np.uint8)); ImageDraw.Draw(im).text((8, 8), k, fill=(0, 0, 0)); y = 520 / 2 + 0.78 * 300; ImageDraw.Draw(im).line([(60, y - 0.03 * 300), (360, y - 0.03 * 300)], fill=(200, 60, 60)); ims.append(np.asarray(im))
    rows.append(np.concatenate(ims, 1))
Image.fromarray(np.concatenate(rows, 0)).save(out)
