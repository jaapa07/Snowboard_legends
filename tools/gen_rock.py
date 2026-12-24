#!/usr/bin/env python3
"""Tileable stylised rock for cliffs and dividers: assets/textures/rock_face.png
R = tone (multiplies the rock colour of the course), G = how much snow a ledge holds. Deterministic."""
import os
import numpy as np
from PIL import Image

N = 512
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "textures", "rock_face.png")


def noise(cells, seed):
    """Periodic smooth value noise in [0, 1]."""
    r = np.random.default_rng(seed).random((cells[1], cells[0]))
    x = np.arange(N) / N * cells[0]; y = np.arange(N) / N * cells[1]
    xi, yi = x.astype(int), y.astype(int); f = lambda t: t * t * (3 - 2 * t); tx, ty = f(x - xi)[None, :], f(y - yi)[:, None]
    g = lambda a, b: r[(yi + b) % cells[1]][:, (xi + a) % cells[0]]
    return (g(0, 0) * (1 - tx) + g(1, 0) * tx) * (1 - ty) + (g(0, 1) * (1 - tx) + g(1, 1) * tx) * ty


def blocks(nx, ny, seed, warp):
    """Worley blocks: id, distance to the crack, position inside the block (-1..1)."""
    rng = np.random.default_rng(seed); X, Y = np.meshgrid(np.arange(N) / N, np.arange(N) / N)
    X = X + warp * (noise((5, 5), seed + 1) - 0.5); Y = Y + warp * (noise((5, 5), seed + 2) - 0.5)
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny)); px = (gx + 0.5 * (gy % 2) + 0.15 + 0.7 * rng.random((ny, nx))) / nx; py = (gy + 0.18 + 0.64 * rng.random((ny, nx))) / ny
    d1 = np.full((N, N), 9.0); d2 = d1.copy(); idx = np.zeros((N, N), int); rx = d1 * 0; ry = d1 * 0
    for k, (a, b) in enumerate(zip(px.ravel(), py.ravel())):
        dx = (X - a + 0.5) % 1 - 0.5; dy = (Y - b + 0.5) % 1 - 0.5; d = np.sqrt((dx * nx) ** 2 + (dy * ny) ** 2); n = d < d1
        d2 = np.where(n, d1, np.minimum(d2, d)); idx = np.where(n, k, idx); rx = np.where(n, dx * nx, rx); ry = np.where(n, dy * ny, ry); d1 = np.where(n, d, d1)
    return idx, d2 - d1, rx, ry


def main():
    tone = np.full((N, N), 0.62); ledge = np.zeros((N, N))
    for nx, ny, seed, amp, crack in ((3, 6, 11, 0.24, 0.26), (8, 13, 23, 0.13, 0.0)):
        i, e, rx, ry = blocks(nx, ny, seed, 0.10); r = np.random.default_rng(seed + 5); t = r.random(nx * ny)[i] - 0.5; tilt = (r.random(nx * ny)[i] - 0.5) * 1.2
        tone += amp * (t * 1.1 - ry * 0.75 - rx * tilt * 0.5); c = np.clip(e / 0.16, 0, 1); tone -= crack * (1 - c) ** 1.5; tone += (0.10 * np.exp(-((e - 0.22) / 0.09) ** 2) * np.clip(-ry * 4, 0, 1)) if nx == 3 else 0
        ledge += (1.0 if nx == 3 else 0.5) * np.clip(-ry * 1.7 - 0.15, 0, 1) * c
    tone += 0.10 * (noise((3, 9), 3) - 0.5) + 0.07 * (noise((40, 64), 4) - 0.5) + 0.05 * (noise((90, 120), 5) - 0.5)
    ledge = ledge / 1.2 * 0.8 + 0.35 * noise((7, 9), 8)
    img = np.stack([np.clip(tone, 0.12, 1), np.clip(ledge, 0, 1), np.zeros((N, N))], -1); Image.fromarray((img * 255).astype(np.uint8)).save(OUT, optimize=True); print("rock", os.path.getsize(OUT) // 1024, "KB", tone.mean().round(2), ledge.mean().round(2))


if __name__ == "__main__":
    main()
