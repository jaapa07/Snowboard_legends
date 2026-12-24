"""Draws the UI icons with Pillow (supersampled): padlocks (128 px) and the shapes/glyph atlas.
Usage: python3 tools/gen_ui_icons.py"""
import os
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "assets", "sprites", "ui")
S = 4
N = 128 * S

def lock(open_: bool) -> Image.Image:
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o = (16, 26, 60, 255)            # outline
    body = (255, 196, 48, 255) if not open_ else (120, 230, 140, 255)
    shine = (255, 236, 150, 255) if not open_ else (190, 255, 200, 255)
    w = 14 * S
    # shackle
    sx0, sx1, sy0, sy1 = 34 * S, 94 * S, 10 * S, 74 * S
    if open_:
        sx0, sx1, sy0, sy1 = 58 * S, 118 * S, 4 * S, 68 * S
    d.arc((sx0, sy0, sx1, sy1), 180, 360, fill=o, width=w + 8 * S)
    d.arc((sx0 + 4 * S, sy0 + 4 * S, sx1 - 4 * S, sy1 - 4 * S), 180, 360, fill=(200, 210, 230, 255), width=w - 2 * S)
    my = (sy0 + sy1) // 2
    for x in ((sx0, sx0 + w + 8 * S) if not open_ else (sx1 - w - 8 * S, sx1),):
        pass
    d.rectangle((sx0, my, sx0 + w + 4 * S, 64 * S), fill=o)
    d.rectangle((sx1 - w - 4 * S, my, sx1, 64 * S if not open_ else my + 10 * S), fill=o)
    d.rectangle((sx0 + 4 * S, my, sx0 + w, 64 * S), fill=(200, 210, 230, 255))
    d.rectangle((sx1 - w, my, sx1 - 4 * S, (64 * S) if not open_ else my + 6 * S), fill=(200, 210, 230, 255))
    # body
    d.rounded_rectangle((18 * S, 56 * S, 110 * S, 122 * S), radius=16 * S, fill=o)
    d.rounded_rectangle((24 * S, 62 * S, 104 * S, 116 * S), radius=12 * S, fill=body)
    d.rounded_rectangle((30 * S, 66 * S, 98 * S, 76 * S), radius=5 * S, fill=shine)
    # keyhole
    d.ellipse((56 * S, 78 * S, 72 * S, 94 * S), fill=o)
    d.polygon([(59 * S, 90 * S), (69 * S, 90 * S), (72 * S, 108 * S), (56 * S, 108 * S)], fill=o)
    return im.resize((128, 128), Image.LANCZOS)

# ---------------------------------------------------------------- glyphs (white, tinted at draw time)
import math
from PIL import ImageFilter, ImageChops

G = 128          # final cell size
Q = 8            # supersampling

class Pen:
    """Draws in a 0..100 space on a supersampled alpha mask."""
    def __init__(self):
        self.n = G * Q
        self.a = Image.new("L", (self.n, self.n), 0)
        self.d = ImageDraw.Draw(self.a)
    def k(self, v): return v * self.n / 100.0
    def p(self, pts): return [(self.k(x), self.k(y)) for x, y in pts]
    def poly(self, pts, f=255): self.d.polygon(self.p(pts), fill=f)
    def disc(self, x, y, r, f=255): self.d.ellipse((self.k(x - r), self.k(y - r), self.k(x + r), self.k(y + r)), fill=f)
    def ell(self, x, y, rx, ry, f=255): self.d.ellipse((self.k(x - rx), self.k(y - ry), self.k(x + rx), self.k(y + ry)), fill=f)
    def rr(self, x0, y0, x1, y1, r, f=255): self.d.rounded_rectangle((self.k(x0), self.k(y0), self.k(x1), self.k(y1)), radius=self.k(r), fill=f)
    def line(self, pts, w, f=255):
        self.d.line(self.p(pts), fill=f, width=int(self.k(w)), joint="curve")
        for x, y in (pts[0], pts[-1]):
            self.disc(x, y, w / 2.0, f)
    def arc(self, x, y, r, a0, a1, w, f=255):
        n = max(8, int(abs(a1 - a0) / 4))
        self.line([(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], w, f)
    def rot(self, deg, cx=50, cy=50):
        self.a = self.a.rotate(deg, center=(self.k(cx), self.k(cy)), resample=Image.BICUBIC)
        self.d = ImageDraw.Draw(self.a)
    def add(self, other): self.a = ImageChops.lighter(self.a, other.a); self.d = ImageDraw.Draw(self.a)

def star_pts(cx, cy, r, r2, n=5, rot=-90):
    return [(cx + (r if i % 2 == 0 else r2) * math.cos(math.radians(rot + i * 180.0 / n)),
             cy + (r if i % 2 == 0 else r2) * math.sin(math.radians(rot + i * 180.0 / n))) for i in range(2 * n)]

def board_mask(cx, cy, length, w, deg):
    q = Pen()
    q.rr(cx - length / 2, cy - w / 2, cx + length / 2, cy + w / 2, w / 2)
    q.rot(deg, cx, cy)
    return q

def g_jump():
    p = Pen()
    p.poly([(50, 8), (78, 38), (61, 38), (61, 62), (39, 62), (39, 38), (22, 38)])
    p.add(board_mask(50, 80, 72, 12, 0)); return p
def g_spin():
    p = Pen()
    p.arc(50, 52, 30, -60, 215, 12)
    a = math.radians(-60); x, y = 50 + 30 * math.cos(a), 52 + 30 * math.sin(a)
    p.poly([(x - 20, y - 6), (x + 12, y - 18), (x + 8, y + 17)]); return p
def g_grab():
    p = Pen()                                   # mitten reaching down to a board
    p.rr(38, 6, 66, 30, 6)
    p.rr(34, 26, 70, 66, 16); p.ell(29, 47, 9, 14)
    p.rr(33, 24, 71, 30, 3, 0)
    p.add(board_mask(50, 78, 84, 14, 14)); return p
def g_star():
    p = Pen(); p.poly(star_pts(50, 53, 46, 20)); return p
def g_burst():
    p = Pen(); p.poly(star_pts(50, 50, 47, 27, 9)); p.poly(star_pts(50, 50, 24, 13, 9, -70), 0); p.disc(50, 50, 9); return p
def g_shield():
    p = Pen()
    p.poly([(50, 6), (86, 18), (84, 52), (72, 76), (50, 94), (28, 76), (16, 52), (14, 18)])
    p.poly([(44, 30), (56, 30), (56, 44), (70, 44), (70, 56), (56, 56), (56, 70), (44, 70), (44, 56), (30, 56), (30, 44), (44, 44)], 0); return p
def g_pause():
    p = Pen(); p.rr(24, 18, 43, 82, 6); p.rr(57, 18, 76, 82, 6); return p
def g_steer():
    p = Pen(); p.poly([(6, 50), (36, 24), (36, 76)]); p.poly([(94, 50), (64, 24), (64, 76)]); p.disc(50, 50, 7); return p
def g_coin():
    p = Pen(); p.disc(50, 50, 44); p.disc(50, 50, 34, 0); p.disc(50, 50, 29); p.poly(star_pts(50, 51, 20, 9), 0); return p
def g_flag():
    p = Pen(); p.rr(18, 6, 26, 96, 4)
    for i in range(4):
        for j in range(3):
            if (i + j) % 2 == 0:
                p.poly([(28 + i * 15, 12 + j * 15), (43 + i * 15, 12 + j * 15), (43 + i * 15, 27 + j * 15), (28 + i * 15, 27 + j * 15)])
    p.line([(28, 12), (88, 12)], 3); p.line([(28, 57), (88, 57)], 3); p.line([(88, 12), (88, 57)], 3); return p
def g_clock():
    p = Pen(); p.disc(50, 56, 38); p.disc(50, 56, 28, 0); p.line([(50, 56), (50, 38)], 7); p.line([(50, 56), (63, 62)], 7); p.rr(42, 4, 58, 16, 3); p.line([(80, 20), (87, 27)], 8); return p
def g_trophy():
    p = Pen(); p.poly([(26, 10), (74, 10), (71, 42), (60, 56), (40, 56), (29, 42)]); p.arc(24, 26, 13, 60, 280, 7); p.arc(76, 26, 13, 120, -100, 7)
    p.rr(45, 54, 55, 74, 2); p.rr(30, 74, 70, 90, 4); return p
def g_bolt():
    p = Pen(); p.poly([(60, 4), (18, 56), (46, 56), (36, 96), (82, 40), (53, 40)]); return p
def g_gear():
    p = Pen()
    for i in range(8):
        a = math.radians(i * 45); c, s_ = math.cos(a), math.sin(a)
        p.poly([(50 + c * 30 - s_ * 11, 50 + s_ * 30 + c * 11), (50 + c * 46 - s_ * 8, 50 + s_ * 46 + c * 8), (50 + c * 46 + s_ * 8, 50 + s_ * 46 - c * 8), (50 + c * 30 + s_ * 11, 50 + s_ * 30 - c * 11)])
    p.disc(50, 50, 34); p.disc(50, 50, 14, 0); return p
def g_board():
    p = board_mask(50, 50, 96, 26, 45)
    for t in (-17, 17):
        x, y = 50 + t * math.cos(math.radians(-45)), 50 + t * math.sin(math.radians(-45))
        p.disc(x, y, 6.5, 0)
    return p
def g_person():
    p = Pen(); p.disc(50, 30, 22); p.ell(50, 92, 40, 36); p.poly([(0, 94), (100, 94), (100, 100), (0, 100)], 0); return p
def g_target():
    p = Pen(); p.disc(50, 50, 45); p.disc(50, 50, 35, 0); p.disc(50, 50, 26); p.disc(50, 50, 16, 0); p.disc(50, 50, 8); return p
def g_people():
    p = Pen(); p.disc(30, 34, 15); p.ell(30, 82, 26, 30); p.disc(70, 34, 15); p.ell(70, 82, 26, 30); p.poly([(0, 86), (100, 86), (100, 100), (0, 100)], 0)
    p.line([(50, 50), (50, 88)], 4, 0); return p
def g_check():
    p = Pen(); p.line([(16, 54), (40, 78), (86, 24)], 15); return p
def g_wind():
    p = Pen()
    p.line([(8, 38), (62, 38)], 9); p.arc(62, 25, 13, 90, -160, 9)
    p.line([(8, 56), (78, 56)], 9); p.arc(78, 69, 13, -90, 160, 9)
    p.line([(8, 74), (44, 74)], 9); return p
def g_back():
    p = Pen(); p.line([(64, 16), (28, 50), (64, 84)], 15); return p
def g_play():
    p = Pen(); p.poly([(24, 10), (88, 50), (24, 90)]); return p
def g_flip():
    p = Pen(); p.arc(50, 50, 32, 100, 350, 11)
    a = math.radians(352); x, y = 50 + 32 * math.cos(a), 50 + 32 * math.sin(a)
    p.poly([(x - 19, y - 2), (x + 17, y - 4), (x + 1, y + 21)]); p.add(board_mask(50, 52, 34, 9, 30)); return p
def g_camera():
    p = Pen(); p.rr(8, 26, 92, 84, 10); p.poly([(32, 28), (38, 14), (62, 14), (68, 28)]); p.disc(50, 55, 19, 0); p.disc(50, 55, 11); return p
def g_music():
    p = Pen(); p.ell(28, 78, 16, 12); p.ell(74, 70, 16, 12); p.rr(37, 16, 44, 78, 2); p.rr(83, 8, 90, 70, 2); p.poly([(37, 16), (90, 6), (90, 24), (37, 34)]); return p

GLYPHS = [g_jump, g_spin, g_grab, g_star, g_burst, g_shield, g_pause, g_steer,
          g_coin, g_flag, g_clock, g_trophy, g_bolt, g_gear, g_board, g_person,
          g_target, g_people, g_check, g_wind, g_back, g_play, g_flip, g_camera]

def glyph(fn) -> Image.Image:
    """White glyph on a soft dark rim, so it reads on snow and on coloured buttons alike."""
    m = fn().a.resize((G, G), Image.LANCZOS)
    pad = Image.new("L", (G, G), 0)
    inner = m.resize((G - 16, G - 16), Image.LANCZOS)
    pad.paste(inner, (8, 8))
    rim = pad.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.6))
    im = Image.new("RGBA", (G, G), (12, 20, 48, 0))
    im.putalpha(rim.point(lambda v: int(v * 0.8)))
    white = Image.new("RGBA", (G, G), (255, 255, 255, 0)); white.putalpha(pad)
    out = Image.alpha_composite(im, white)
    # transparent texels keep a neighbouring colour: no dark fringe when the texture is filtered
    return out

def shapes() -> Image.Image:
    """1024x512 atlas shared by the touch buttons, HUD, minimap and menus (scripts/ui/ui_shapes.gd):
    disc, ring (256 px cells) and 24 glyphs (128 px cells; 0-7 at the top right, 8-23 on the lower half)."""
    n, p = 256 * S, 4 * S
    a = Image.new("L", (2 * n, n), 0)
    d = ImageDraw.Draw(a)
    d.ellipse((p, p, n - p, n - p), fill=255)
    w = int(0.05 * (n - 2 * p))
    d.ellipse((n + p, p, 2 * n - p, n - p), fill=255)
    d.ellipse((n + p + w, p + w, 2 * n - p - w, n - p - w), fill=0)
    a = a.resize((512, 256), Image.LANCZOS)
    im = Image.new("RGBA", (1024, 512), (255, 255, 255, 0))
    sh = Image.new("RGBA", (512, 256), (255, 255, 255, 0)); sh.putalpha(a)
    im.paste(sh, (0, 0))
    for i, fn in enumerate(GLYPHS):
        x, y = (512 + (i % 4) * G, (i // 4) * G) if i < 8 else (((i - 8) % 8) * G, 256 + ((i - 8) // 8) * G)
        im.paste(glyph(fn), (x, y))
    return im

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    lock(False).save(os.path.join(OUT, "lock.png"))
    lock(True).save(os.path.join(OUT, "unlock.png"))
    shapes().save(os.path.join(OUT, "shapes.png"), optimize=True)
    print("wrote lock.png, unlock.png, shapes.png")
