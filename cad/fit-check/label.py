"""Adds labels to fit_top.png / fit_front.png (run after render.py). Uses Pillow: python cad/fit-check/label.py"""
import json
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHORT = {
    "PCB": "PCB (upside down, on 8 mm posts)",
    "ESP32 DevKitC": "ESP32 DevKitC in its sockets",
    "USB plug (uploads)": "USB plug room (uploads)",
}
# Anything named "NOT FINAL - ..." gets a red label: its size is assumed, not measured.
FRONT_HIDDEN = ("NOT FINAL - pH", "NOT FINAL - Turbidity", "NOT FINAL - Relay", "NOT FINAL - DS18B20")
TITLES = {
    "top": "Component Box, lid off, seen from above   (glass side at the bottom)",
    "front": "Component Box, front wall cut away   (front-wall modules hidden)",
}


def bold(sz):
    for fn in ("segoeuib.ttf", "arialbd.ttf"):
        try:
            return ImageFont.truetype(fn, sz)
        except OSError:
            pass
    return font(sz)


def font(sz):
    for f in ("segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


for view in ("top", "front"):
    im = Image.open(os.path.join(HERE, f"fit_{view}.png")).convert("RGB")
    W, H = im.size
    pos = json.load(open(os.path.join(HERE, ".cache", f"labels_{view}.json")))
    d = ImageDraw.Draw(im)
    f, ft = font(26), font(34)
    fb = bold(26)
    names = [n for n in pos if not (view == "front" and n.startswith(FRONT_HIDDEN))]
    left = sorted([n for n in names if pos[n][0] < W / 2], key=lambda n: pos[n][1])
    right = sorted([n for n in names if pos[n][0] >= W / 2], key=lambda n: pos[n][1])
    for col, x_text, anchor in ((left, 30, "la"), (right, W - 30, "ra")):
        n_ = len(col)
        for i, n in enumerate(col):
            px, py = pos[n][0], pos[n][1]
            ty = 150 + i * (H - 260) / max(n_ - 1, 1) if n_ > 1 else py
            nf = n.startswith("NOT FINAL - ")
            t = ("NOT FINAL: " + n[len("NOT FINAL - "):]) if nf else SHORT.get(n, n)
            bb = d.textbbox((x_text, ty), t, font=fb if nf else f, anchor=anchor)
            ex = bb[2] + 8 if anchor == "la" else bb[0] - 8
            col = (200, 0, 0) if nf else (20, 20, 20)
            d.line([(ex, ty + 16), (px, py)], fill=col, width=3)
            d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(230, 60, 30), outline=(20, 20, 20), width=2)
            d.rounded_rectangle([bb[0] - 8, bb[1] - 6, bb[2] + 8, bb[3] + 6], 8,
                                fill=(255, 235, 235) if nf else (255, 255, 255),
                                outline=col, width=4 if nf else 2)
            d.text((x_text, ty), t, font=fb if nf else f, fill=col if nf else (15, 15, 15), anchor=anchor)
    d.text((W / 2, 40), TITLES[view], font=ft, fill=(15, 15, 15), anchor="ma")
    d.rectangle([0, H - 70, W, H], fill=(255, 200, 0))
    d.text((W / 2, H - 52), "Yellow/black stripes + red labels = NOT FINAL size (assumed, not measured).   "
           "Fit result: no clashes (fit_report.txt)", font=fb, fill=(0, 0, 0), anchor="ma")
    im.save(os.path.join(HERE, f"fit_{view}.png"))
print("labelled")
