#!/usr/bin/env python3
# sheet.py out.jpg cols width files...
import sys
from PIL import Image, ImageDraw
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); fs = sys.argv[4:]
ims = []
for f in fs:
    im = Image.open(f).convert('RGB'); h = round(im.height * w / im.width); im = im.resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(im); n = f.split('/')[-1].rsplit('.', 1)[0]; d.rectangle((0, h - 14, 7 * len(n) + 6, h), fill=(0, 0, 0)); d.text((3, h - 13), n, fill=(255, 255, 0)); ims.append(im)
H = max(i.height for i in ims); rows = (len(ims) + cols - 1) // cols
S = Image.new('RGB', (cols * w, rows * H))
for i, im in enumerate(ims): S.paste(im, ((i % cols) * w, i // cols * H))
S.save(out, quality=88); print(out, S.size)
