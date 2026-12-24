"""Atlas of texts for the course dressing: start/finish boards (pt/en) and made-up sponsors. Deterministic.
Cell = 512 x 128, 2 columns x 8 rows. Run: python3 tools/gen_banners.py"""
import os, math
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CW, CH, SS = 512, 128, 2
F = lambda n, px: ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", f"Inter-{n}.otf"), px * SS)

# text, small text, background, text colour, accent, mark
CELLS = [("LARGADA", "", "#ff6a1f", "#ffffff", "#ffd23a", "chev"), ("START", "", "#ff6a1f", "#ffffff", "#ffd23a", "chev"),
         ("CHEGADA", "", "#1b2036", "#ffffff", "#ffffff", "check"), ("FINISH", "", "#1b2036", "#ffffff", "#ffffff", "check"),
         ("SNOWBOARD LEGENDS", "", "#12203f", "#7fe3ff", "#ff8a2a", "peak"), ("CERA ZUMM", "desliza que é uma beleza", "#ffd23a", "#3a1d00", "#ff5a2a", "drop"),
         ("FLOCO FM", "88.8", "#2a6bff", "#ffffff", "#9fe8ff", "flake"), ("BRASA", "chocolate quente", "#7a2c1c", "#ffe9cf", "#ff9a3a", "cup"),
         ("TRÊS PICOS", "refúgio de montanha", "#0f7a5c", "#f4fff8", "#c8ffe0", "peak"), ("PADARIA DO ALPE", "pão quentinho às 6h", "#fff4dc", "#8a3b12", "#e08a2c", "none"),
         ("TV NEVASCA", "canal 12", "#d5214a", "#ffffff", "#ffd1dc", "tv"), ("LUVAS MUFA", "mão quente sempre", "#5b2fd0", "#ffffff", "#d9c8ff", "none"),
         ("GELO SECO", "sorvete no inverno", "#8fe6ff", "#0d3a6b", "#ffffff", "flake"), ("OFICINA DA PRANCHA", "", "#22262f", "#ffcf3a", "#ff6a1f", "chev"),
         ("CORUJA CAFÉ", "aberto até tarde", "#efe4d2", "#3b2616", "#a5622a", "cup"), ("ESCOLA PRIMEIRA CURVA", "", "#14b8a6", "#ffffff", "#e8fffb", "peak")]


def mark(d, kind, x, y, r, col, bg):
    if kind == "peak":
        d.polygon([(x - r, y + r * .7), (x - r * .1, y - r * .9), (x + r, y + r * .7)], fill=col); d.polygon([(x - r * .42, y - r * .18), (x - r * .1, y - r * .9), (x + r * .28, y - r * .3), (x, y - r * .05), (x - r * .2, y - r * .3)], fill=bg)
    elif kind == "flake":
        for k in range(3):
            a = math.pi * k / 3; d.line([(x - math.cos(a) * r, y - math.sin(a) * r), (x + math.cos(a) * r, y + math.sin(a) * r)], fill=col, width=int(r * .2))
        for k in range(6):
            a = math.pi * k / 3
            for s in (-.5, .5):
                px, py = x + math.cos(a) * r * .55, y + math.sin(a) * r * .55; d.line([(px, py), (px + math.cos(a + s * 1.6) * r * .38, py + math.sin(a + s * 1.6) * r * .38)], fill=col, width=int(r * .16))
    elif kind == "drop":
        d.ellipse([x - r * .62, y - r * .3, x + r * .62, y + r * .94], fill=col); d.polygon([(x - r * .56, y + r * .1), (x, y - r), (x + r * .56, y + r * .1)], fill=col)
    elif kind == "cup":
        d.rounded_rectangle([x - r * .75, y - r * .3, x + r * .45, y + r * .8], r * .25, fill=col); d.arc([x + r * .2, y - r * .15, x + r * .95, y + r * .5], -90, 90, fill=col, width=int(r * .18))
        for k in (-.45, 0): d.line([(x + r * k, y - r * .45), (x + r * (k + .12), y - r * .7), (x + r * k, y - r * .98)], fill=col, width=int(r * .13))
    elif kind == "tv":
        d.line([(x - r * .5, y - r), (x, y - r * .45), (x + r * .5, y - r)], fill=col, width=int(r * .14)); d.rounded_rectangle([x - r * .95, y - r * .5, x + r * .95, y + r * .85], r * .22, fill=col)
        d.rounded_rectangle([x - r * .7, y - r * .28, x + r * .32, y + r * .62], r * .14, fill=bg); d.ellipse([x + r * .5, y - r * .2, x + r * .75, y + r * .05], fill=bg); d.ellipse([x + r * .5, y + r * .2, x + r * .75, y + r * .45], fill=bg)


def cell(t, sub, bg, fg, ac, mk):
    W, H = CW * SS, CH * SS; im = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(im)
    if mk in ("chev", "check"):
        for side in (0, 1):
            for k in range(3 if mk == "chev" else 4):
                if mk == "chev":
                    x = (18 + k * 24) * SS; q = [(x, 24 * SS), (x + 16 * SS, 24 * SS), (x + 36 * SS, 64 * SS), (x + 16 * SS, 104 * SS), (x, 104 * SS), (x + 20 * SS, 64 * SS)]
                    d.polygon([(W - a, b) for a, b in q] if side else q, fill=ac)
                else:
                    for r in range(6):
                        if (k + r) % 2 == 0:
                            x = k * 21.4 * SS; d.rectangle([W - x - 21.4 * SS if side else x, r * 21.4 * SS, W - x if side else x + 21.4 * SS, (r + 1) * 21.4 * SS], fill=ac)
        left, right = 110 * SS, W - 110 * SS
    else:
        d.rectangle([0, 0, W, 9 * SS], fill=ac); d.rectangle([0, H - 9 * SS, W, H], fill=ac)
        left, right = (30 if mk == "none" else 112) * SS, W - 28 * SS
        mark(d, mk, 64 * SS, 64 * SS, 34 * SS, ac, bg)
    px = 72 if sub else 84
    while d.textlength(t, font=F("Black", px)) > right - left: px -= 2
    f = F("Black", px); cy = H / 2 - (13 * SS if sub else 0); cx = (left + right) / 2
    d.text((cx, cy), t, font=f, fill=fg, anchor="mm")
    if sub: d.text((cx, cy + (px * .5 + 19) * SS), sub, font=F("Bold", 25), fill=fg, anchor="mm")
    return im.resize((CW, CH), Image.LANCZOS)


def main():
    out = Image.new("RGB", (CW * 2, CH * 8))
    for i, c in enumerate(CELLS): out.paste(cell(*c), ((i % 2) * CW, (i // 2) * CH))
    p = os.path.join(ROOT, "assets", "textures", "life", "banners.png"); os.makedirs(os.path.dirname(p), exist_ok=True); out.save(p, optimize=True); print("BANNERS", out.size, os.path.getsize(p))


main()
