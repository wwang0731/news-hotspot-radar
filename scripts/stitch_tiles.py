"""Stitch screenshot tiles into one sharp PNG.

The Claude-in-Chrome capture tool returns at most ~1568 px per image, so a wide Retina region gets
downscaled and text blurs. Capturing tiles <= 784 CSS px wide keeps native 2x pixels; this script
joins them. Tiles are given row by row; rows separated by "--".

Usage: .venv/bin/python scripts/stitch_tiles.py out.png row1_a.png row1_b.png -- row2_a.png row2_b.png
"""
import sys

from PIL import Image

out, rest = sys.argv[1], sys.argv[2:]
rows, cur = [], []
for a in rest:
    if a == "--":
        rows.append(cur); cur = []
    else:
        cur.append(Image.open(a).convert("RGB"))
rows.append(cur)
row_imgs = []
for r in rows:
    w, h = sum(i.width for i in r), min(i.height for i in r)
    canvas = Image.new("RGB", (w, h), "white")
    x = 0
    for i in r:
        canvas.paste(i.crop((0, 0, i.width, h)), (x, 0)); x += i.width
    row_imgs.append(canvas)
W, H = min(i.width for i in row_imgs), sum(i.height for i in row_imgs)
final = Image.new("RGB", (W, H), "white")
y = 0
for i in row_imgs:
    final.paste(i.crop((0, 0, W, i.height)), (0, y)); y += i.height
final.save(out, optimize=True)
print(out, final.size)
