#!/usr/bin/env python3
"""Drawn icons of the 12 powers: flat colours and a thick navy outline, readable at 48 px on the phone buttons.

    python3 tools/gen_power_icons.py            # writes assets/sprites/items/<power>.png (256 px)
"""
import math, os
from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "sprites", "items")
S = 4                       # drawn 4x larger, then reduced
N = 256 * S
NAVY = (14, 24, 66)
WHITE = (255, 255, 255)
LINE = 12                   # outline thickness


# ---- geometry (all in a 256 px square) ----
def bez(p0, p1, p2, p3, n=40):
    r = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        r.append(tuple(u**3 * p0[k] + 3 * u*u*t * p1[k] + 3 * u*t*t * p2[k] + t**3 * p3[k] for k in (0, 1)))
    return r


def path(start, *segs):
    pts = [start]
    for a, b, c in segs:
        pts += bez(pts[-1], a, b, c)[1:]
    return pts


def arc(cx, cy, rx, ry, a0, a1, n=48):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def rrect(x0, y0, x1, y1, r):
    return arc(x1 - r, y0 + r, r, r, -90, 0, 10) + arc(x1 - r, y1 - r, r, r, 0, 90, 10) + arc(x0 + r, y1 - r, r, r, 90, 180, 10) + arc(x0 + r, y0 + r, r, r, 180, 270, 10)


def spin(pts, deg, cx=128, cy=128):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def C(x, y, r): return ("c", x, y, r)
def P(pts): return ("p", pts)
def L(pts, w): return ("l", pts, w)


class Icon:
    def __init__(self):
        self.im = Image.new("RGBA", (N, N))

    def _mask(self, shapes, grow=0.0):
        m = Image.new("L", (N, N)); d = ImageDraw.Draw(m)
        def dot(x, y, r): d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=255)
        def line(pts, w):
            for x, y in pts: dot(x, y, w / 2)
            d.line([(x * S, y * S) for x, y in pts], fill=255, width=max(1, int(w * S)))
        for s in shapes:
            if s[0] == "c": dot(s[1], s[2], s[3] + grow)
            elif s[0] == "l": line(s[1], s[2] + 2 * grow)
            else:
                d.polygon([(x * S, y * S) for x, y in s[1]], fill=255)
                if grow > 0: line(list(s[1]) + [s[1][0]], 2 * grow)
        return m

    def outline(self, *shapes, w=LINE):
        self.im.paste(NAVY + (255,), (0, 0), self._mask(shapes, w)); return self

    def fill(self, top, *shapes, bottom=None, y=(40, 216), alpha=255):
        m = self._mask(shapes)
        if alpha < 255: m = m.point(lambda v: v * alpha // 255)
        if bottom is None:
            self.im.paste(top + (255,), (0, 0), m)
        else:
            col = Image.new("RGBA", (1, N)); px = col.load()
            for j in range(N):
                t = min(1, max(0, (j / S - y[0]) / (y[1] - y[0])))
                px[0, j] = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3)) + (255,)
            self.im.paste(col.resize((N, N)), (0, 0), m)
        return self

    def body(self, top, *shapes, **k):
        return self.outline(*shapes).fill(top, *shapes, **k)


# ---- the powers ----
def snowball():
    i = Icon(); lines = [L([(22, 92), (62, 92)], 13), L([(12, 132), (52, 132)], 13), L([(26, 172), (66, 172)], 13)]
    i.body((150, 214, 255), *lines).body(WHITE, C(152, 128, 82), bottom=(150, 200, 250), y=(80, 214))
    flake = [L(spin([(152, 88), (152, 168)], 60 * k, 152, 128), 9) for k in range(3)]
    flake += [L(spin([(140, 92), (152, 104), (164, 92)], 60 * k, 152, 128), 7) for k in range(6)]
    i.fill((96, 170, 242), *flake)
    return i.fill(WHITE, L(arc(152, 128, 66, 66, 205, 250), 10))


def penguin():
    i = Icon(); feet = [C(96, 226, 17), C(160, 226, 17)]; wings = [P(path((60, 112), ((26, 132), (18, 166), (30, 184)), ((52, 178), (66, 158), (70, 130)))), P(path((196, 112), ((230, 132), (238, 166), (226, 184)), ((204, 178), (190, 158), (186, 130))))]
    torso = P(path((128, 22), ((194, 22), (206, 92), (206, 140)), ((206, 200), (170, 226), (128, 226)), ((86, 226), (50, 200), (50, 140)), ((50, 92), (62, 22), (128, 22))))
    i.body((255, 168, 40), *feet).body((52, 66, 122), *wings).body((52, 66, 122), torso)
    i.fill(WHITE, P(path((128, 72), ((160, 48), (186, 84), (172, 116)), ((196, 160), (170, 214), (128, 214)), ((86, 214), (60, 160), (84, 116)), ((70, 84), (96, 48), (128, 72)))))
    i.fill((255, 74, 74), P(rrect(56, 128, 200, 152, 11)), P(rrect(150, 134, 178, 190, 9)))
    i.fill(NAVY, C(106, 88, 10), C(150, 88, 10)).fill(WHITE, C(109, 85, 3.5), C(153, 85, 3.5))
    return i.fill((255, 168, 40), P([(110, 102), (146, 102), (128, 124)]))


def icemine():
    i = Icon(); spikes = [P(spin([(108, 64), (128, 8), (148, 64)], 45 * k)) for k in range(8)]
    i.outline(*spikes, C(128, 128, 74)).fill((226, 248, 255), *spikes).fill((120, 214, 255), C(128, 128, 74), bottom=(34, 128, 232), y=(60, 200))
    i.fill(WHITE, L(arc(128, 128, 54, 54, 198, 258), 13), alpha=230)
    return i.body((255, 66, 60), C(128, 132, 24)).fill((255, 190, 180), C(121, 125, 7))


def fog():
    i = Icon(); b = [C(76, 148, 48), C(128, 100, 58), C(184, 142, 50), P(rrect(40, 140, 224, 196, 28)), C(128, 150, 44)]
    i.body((236, 222, 255), *b, bottom=(132, 98, 226), y=(60, 200))
    return i.fill(WHITE, L(arc(128, 100, 40, 40, 200, 275), 13), L(arc(76, 148, 31, 31, 190, 250), 10), alpha=220)


def wave():
    crest = path((16, 212), ((58, 200), (58, 146), (80, 106)), ((102, 62), (150, 36), (194, 52)), ((230, 66), (240, 108), (214, 130)))
    face = path(crest[-1], ((216, 106), (196, 92), (174, 100)), ((142, 112), (140, 156), (170, 180)), ((192, 198), (218, 204), (242, 212)))
    foam = path(crest[-1], ((216, 106), (196, 92), (174, 100)), ((150, 108), (138, 124), (134, 146)), ((120, 130), (112, 118), (100, 130)), ((88, 142), (76, 150), (66, 176)))
    spray = [C(232, 152, 9), C(210, 160, 6), C(243, 128, 6)]
    k = min(range(len(crest)), key=lambda j: abs(crest[j][0] - 66) + abs(crest[j][1] - 176))
    i = Icon().outline(P(crest + face), *spray).fill((128, 222, 255), P(crest + face), bottom=(30, 130, 240), y=(60, 212))
    return i.fill(WHITE, P(crest[k:] + foam), *spray)


def comet():
    i = Icon(); tail = path((104, 86), ((150, 40), (196, 22), (238, 18)), ((206, 52), (206, 62), (228, 78)), ((196, 82), (190, 96), (206, 122)), ((184, 118), (178, 140), (166, 158)))
    inner = path((118, 104), ((150, 70), (176, 56), (204, 48)), ((180, 76), (178, 86), (184, 102)), ((170, 106), (164, 124), (154, 142)))
    i.outline(P(tail), C(100, 156, 62)).fill((255, 140, 44), P(tail), bottom=(255, 74, 44), y=(20, 150)).fill((255, 214, 80), P(inner))
    i.fill((255, 240, 130), C(100, 156, 62), bottom=(255, 176, 34), y=(100, 214))
    star = [(100 + (40 if k % 2 == 0 else 17) * math.sin(k * math.pi / 5), 158 - (40 if k % 2 == 0 else 17) * math.cos(k * math.pi / 5)) for k in range(10)]
    return i.fill(WHITE, P(star))


def whirl():
    i = Icon(); rows = [(128, 48, 92), (138, 88, 72), (120, 126, 54), (136, 162, 37), (124, 194, 22), (130, 222, 9)]
    bars = [L([(x - w + 8, y), (x + w - 8, y)], 25) for x, y, w in rows]
    i.outline(*bars)
    for k, b in enumerate(bars):
        i.fill((214, 180, 255) if k % 2 == 0 else (150, 92, 250), b)
    return i.fill(WHITE, L([(52, 44), (112, 44)], 8), L([(84, 122), (108, 122)], 7), alpha=230)


def gust():
    def curl(x0, y, x1, r, up, sweep):
        cy = y - r if up else y + r
        return [(x0, y), (x1, y)] + [(x1 + r * math.sin(a), cy + (r if up else -r) * math.cos(a)) for a in [math.radians(sweep) * k / 40 for k in range(41)]]
    lines = [L(curl(40, 104, 132, 29, True, 235), 23), L(curl(16, 146, 186, 37, True, 240), 23), L(curl(62, 188, 128, 23, False, 230), 23)]
    i = Icon().outline(*lines[:1]).fill((214, 255, 246), *lines[:1], bottom=(60, 236, 206), y=(40, 220))
    for l in lines[1:]:
        i.outline(l).fill((214, 255, 246), l, bottom=(60, 236, 206), y=(40, 220))
    return i


def shield():
    s = path((128, 20), ((152, 42), (190, 50), (220, 50)), ((224, 130), (196, 202), (128, 236)), ((60, 202), (32, 130), (36, 50)), ((66, 50), (104, 42), (128, 20)))
    half = path((128, 20), ((152, 42), (190, 50), (220, 50)), ((224, 130), (196, 202), (128, 236))) + [(128, 236), (128, 20)]
    i = Icon().body((96, 226, 255), P(s), bottom=(30, 206, 170), y=(30, 230)).fill(WHITE, P(half), alpha=70)
    return i.fill(WHITE, L([(88, 130), (118, 160), (172, 96)], 21))


def spring():
    i = Icon(); coil = [L([(76, y), (180, y + 18)], 13) for y in (102, 134, 166)]
    i.outline(*coil, w=9).fill((226, 234, 246), *coil)
    i.body((255, 82, 120), P(rrect(48, 58, 208, 92, 15))).body((92, 104, 150), P(rrect(40, 202, 216, 232, 13)))
    i.fill((255, 176, 196), P(rrect(62, 66, 194, 74, 4)))
    return i.body((255, 222, 70), P([(128, 6), (166, 42), (142, 42), (142, 52), (114, 52), (114, 42), (90, 42)]), y=(0, 1))


def magnet():
    u = [(60, 210), (60, 118)] + arc(128, 118, 68, 68, 180, 360) + [(196, 118), (196, 210)]
    u = spin(u, 0)
    i = Icon().outline(L(u, 46)).fill((255, 92, 86), L(u, 46), bottom=(214, 34, 54), y=(40, 200))
    tips = [P([(37, 176), (83, 176), (83, 210), (37, 210)]), P([(173, 176), (219, 176), (219, 210), (173, 210)]), P(arc(60, 210, 23, 23, 0, 180, 16)), P(arc(196, 210, 23, 23, 0, 180, 16))]
    i.fill((236, 242, 252), *tips).fill(NAVY, P([(37, 172), (83, 172), (83, 180), (37, 180)]), P([(173, 172), (219, 172), (219, 180), (173, 180)]))
    i.fill((255, 190, 184), L(arc(128, 118, 68, 68, 200, 255), 9))
    return i.body((255, 222, 70), P([(136, 116), (106, 168), (126, 168), (116, 214), (154, 154), (132, 154), (148, 116)]))


def repair():
    i = Icon(); i.outline(L([(96, 74), (96, 44), (160, 44), (160, 74)], 16)).fill((120, 132, 170), L([(96, 74), (96, 44), (160, 44), (160, 74)], 16))
    i.body(WHITE, P(rrect(26, 70, 230, 220, 26)), bottom=(206, 222, 244), y=(80, 220))
    return i.fill((38, 196, 110), P(rrect(108, 92, 148, 200, 9)), P(rrect(74, 126, 182, 166, 9)))


if __name__ == "__main__":
    for fn in (snowball, penguin, icemine, fog, wave, comet, whirl, gust, shield, spring, magnet, repair):
        fn().im.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, fn.__name__ + ".png"), optimize=True)
        print("wrote", fn.__name__)
