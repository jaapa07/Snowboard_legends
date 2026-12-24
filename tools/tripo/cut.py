"""Cut a drawn character out of its white background: watershed on the outlines, so white boots stay and the soft floor
shadow goes. cut.py <in.png> <out_square.png> [debug.png]"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ni
from skimage.segmentation import watershed
def matte(im, collar=None):
    a = np.asarray(im.convert("RGB")).astype(np.float32); h, w, _ = a.shape; g = np.sqrt(sum(ni.gaussian_gradient_magnitude(a[..., k], 1.2) ** 2 for k in range(3)))
    lo, hi = a.min(-1), a.max(-1); sure = ((hi - lo > 40) | (hi < 170)); sure = ni.binary_opening(sure, iterations=2); lab, n = ni.label(sure); s = ni.sum(sure, lab, range(1, n + 1)); sure = np.isin(lab, 1 + np.nonzero(s > 0.004 * s.sum())[0])
    # boots can be white: follow each leg's middle down to just above the lowest dark outline
    dark = ni.gaussian_filter(255 - lo, 1.0) > 26; ys = np.nonzero(dark.any(1))[0]; bottom = ys.max(); mk = np.zeros((h, w), np.int32); mk[sure] = 2
    legs = int(h * 0.76); 
    for x0, x1 in ((0, w // 2), (w // 2, w)):
        row = np.nonzero(sure[legs, x0:x1])[0]
        if len(row):
            cx = x0 + int(row.mean()); mk[legs:bottom - 22, cx - 4:cx + 5] = 2; o = -1 if x0 == 0 else 1; a0, a1 = sorted((cx, cx + o * int(w * 0.055))); mk[bottom - int(h * 0.055):bottom - 26, a0:a1] = 2   # toe caps
    ys2 = np.nonzero(sure.any(1))[0]; xs2 = np.nonzero(sure[int(h * 0.45):int(h * 0.55)].any(0))[0]; body = sure[int(h * 0.5), int(w * 0.3):int(w * 0.7)]; mid = int(w * 0.3) + int(np.nonzero(body)[0].mean()) if body.any() else w // 2
    if collar: mk[int(h * collar[0]):int(h * collar[1]), mid - int(w * 0.055):mid + int(w * 0.055)] = 2   # light collars
    bg = (lo > 246) & (g < 6); lab, n = ni.label(bg); keep = np.unique(np.concatenate([lab[0], lab[:, 0], lab[:, -1], lab[-1]])); bg = np.isin(lab, keep[keep > 0]); mk[ni.binary_erosion(bg, iterations=3) & (mk == 0)] = 1
    mk[:3] = 1; mk[-3:] = 1; mk[:, :3] = 1; mk[:, -3:] = 1
    # the hole between the legs is background too
    c = slice(int(w * 0.485), int(w * 0.515)); col = ~sure[:, c].any(1); mk[int(h * 0.74):, c][col[int(h * 0.74):]] = 1
    fg = watershed(g, mk) == 2; fg = ni.binary_opening(fg, iterations=2); lab, n = ni.label(fg)
    # above the floor shadow everything that is not pure white belongs to the character
    cutrow = int(h * 0.80); t = ni.gaussian_filter(lo, 0.7) < 250; t[cutrow + 12:] = False; t = ni.binary_opening(ni.binary_fill_holes(ni.binary_closing(t, iterations=2)), iterations=2); gap = np.zeros((h, w), bool); fg[:cutrow] = t[:cutrow]
    lab, n = ni.label(fg)
    if n > 1: s = ni.sum(fg, lab, range(1, n + 1)); fg = np.isin(lab, 1 + np.nonzero(s > 0.01 * s.max())[0])
    r = int(h * 0.78); d = np.hypot(*np.mgrid[-14:15, -14:15]) <= 14                      # bites out of pale boots
    for x0, x1 in ((0, w // 2), (w // 2, w)): fg[r:, x0:x1] |= ni.binary_closing(np.pad(fg[r:, x0:x1], 16), d)[16:-16, 16:-16]
    return fg
def square(im, fg, pad=0.1, size=1024):
    a = np.asarray(im.convert("RGB")).astype(np.float32); m = ni.gaussian_filter(ni.binary_erosion(fg).astype(np.float32), 0.8)[..., None]; a = a * m + 255 * (1 - m)
    ys, xs = np.nonzero(fg); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; s = int(round(max(y1 - y0, x1 - x0) * (1 + 2 * pad)))
    out = np.full((s, s, 3), 255, np.float32); oy = (s - (y1 - y0)) // 2; ox = (s - (x1 - x0)) // 2; out[oy:oy + y1 - y0, ox:ox + x1 - x0] = a[y0:y1, x0:x1]
    return Image.fromarray(out.astype(np.uint8)).resize((size, size), Image.LANCZOS)
if __name__ == "__main__":
    im = Image.open(sys.argv[1]); col = [float(x) for x in sys.argv[4].split(",")] if len(sys.argv) > 4 else None; fg = matte(im, col); Image.fromarray((fg * 255).astype(np.uint8)).save(sys.argv[2].replace("_sq", "_mask")); square(im, fg).save(sys.argv[2])
    if len(sys.argv) > 3: v = np.asarray(im.convert("RGB")).copy(); v[~fg] = (v[~fg] * 0.25 + np.array([190, 0, 190])).astype(np.uint8); Image.fromarray(v).save(sys.argv[3])
