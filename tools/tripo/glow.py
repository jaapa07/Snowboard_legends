"""Light map of a rider with lamps in the drawing (Zed's visor eyes and suit lines): the cyan parts of the finished texture, black elsewhere.
usage: glow.py <rid>  (work/<rid>/tex.png -> work/<rid>/glow.png, half size)"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ni
from skimage.color import rgb2hsv
rid = sys.argv[1]; im = np.asarray(Image.open("work/%s/tex.png" % rid).convert("RGB")).astype(float) / 255; h, s, v = np.moveaxis(rgb2hsv(im), -1, 0)
m = np.clip(1 - (np.abs(h * 360 - 182) - 14) / 12, 0, 1) * np.clip((s - 0.30) / 0.25, 0, 1) * np.clip((v - 0.45) / 0.25, 0, 1); m = ni.gaussian_filter(m, 0.7)
g = im * m[..., None]; g = Image.fromarray((g * 255).clip(0, 255).astype(np.uint8)).resize((im.shape[1] // 2, im.shape[0] // 2), Image.LANCZOS); g.save("work/%s/glow.png" % rid); print(rid, "glow covers %.2f%% of the texture" % (100 * (m > 0.5).mean()))
