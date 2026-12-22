#!/usr/bin/env python3
"""Tileable groomed-piste snow (corduroy ridges + soft lumps + grain): assets/textures/snow_piste_{albedo,normal}.png.
Deterministic. Run: python3 tools/gen_snow.py"""
import os
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "textures")
N = 512
rng = np.random.default_rng(7)


def noise(beta, lo, hi):
    """Periodic band-limited noise via FFT."""
    f = np.fft.fftfreq(N) * N
    r = np.hypot(*np.meshgrid(f, f)); amp = np.where((r >= lo) & (r <= hi), 1 / np.maximum(r, 1) ** beta, 0)
    x = np.fft.ifft2(np.fft.fft2(rng.standard_normal((N, N))) * amp).real
    return x / x.std()


u = np.arange(N) / N
X, Y = np.meshgrid(u, u)
warp = noise(1.6, 1, 6) * 0.05
ridge = 0.5 + 0.5 * np.sin(2 * np.pi * (X * 22 + warp * 2.2))
ridge = ridge ** 0.8
wear = np.clip(0.62 + 0.30 * noise(1.5, 1, 9), 0.05, 1)          # skied-out patches
h = ridge * wear * 0.9 + noise(1.4, 2, 20) * 0.42 + noise(0.5, 40, 220) * 0.10
gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0))
s = 1.15
n = np.stack([-gx * s, gy * s, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
Image.fromarray(((n * 0.5 + 0.5) * 255).round().astype(np.uint8)).save(os.path.join(OUT, "snow_piste_normal.png"), optimize=True)
v = 0.945 + 0.018 * (ridge - 0.5) * wear + 0.014 * noise(1.5, 1, 10) + 0.012 * noise(0.4, 60, 230)
spark = rng.random((N, N)) > 0.9985
v = np.where(spark, 1.0, np.clip(v, 0.8, 0.99))
a = np.stack([v * 0.985, v * 0.995, np.minimum(1, v * 1.02)], -1)
Image.fromarray((a * 255).round().astype(np.uint8)).save(os.path.join(OUT, "snow_piste_albedo.png"), optimize=True)
print("snow_piste ok")
