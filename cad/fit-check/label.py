"""Adds labels to fit_top.png / fit_front.png (run after render.py). Uses Pillow: python cad/fit-check/label.py"""
import json
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHORT = {
    "PCB": "PCB (upside down, on 8 mm standoffs)",
    "ESP32 DevKitC": "ESP32 DevKitC in its sockets",
    "USB plug (uploads)": "USB plug room (uploads)",
    "Buck LM2596 + display": "Buck 12 V -> 5 V (with display)",
    "Fan 40 mm (EST)": "Fan 40 mm, at the vents (size EST)",
    "pH board (EST 42x32x20)": "pH board (front wall)",
    "Turbidity board (EST 38x28x10)": "Turbidity board (front wall)",
    "Relay module (EST 50x26x19)": "Relay module (front wall)",
    "DS18B20 board (EST 30x14x8)": "DS18B20 board (front wall)",
}
FRONT_HIDDEN = ("pH", "Turbidity", "Relay", "DS18B20")
TITLES = {
    "top": "Component Box, lid off, seen from above   (glass side at the bottom)",
    "front": "Component Box, front wall cut away   (front-wall modules hidden)",
}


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
    names = [n for n in pos if not (view == "front" and n.startswith(FRONT_HIDDEN))]
    left = sorted([n for n in names if pos[n][0] < W / 2], key=lambda n: pos[n][1])
    right = sorted([n for n in names if pos[n][0] >= W / 2], key=lambda n: pos[n][1])
    for col, x_text, anchor in ((left, 30, "la"), (right, W - 30, "ra")):
        n_ = len(col)
        for i, n in enumerate(col):
            px, py = pos[n][0], pos[n][1]
            ty = 150 + i * (H - 260) / max(n_ - 1, 1) if n_ > 1 else py
            t = SHORT.get(n, n)
            bb = d.textbbox((x_text, ty), t, font=f, anchor=anchor)
            ex = bb[2] + 8 if anchor == "la" else bb[0] - 8
            d.line([(ex, ty + 16), (px, py)], fill=(20, 20, 20), width=3)
            d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(230, 60, 30), outline=(20, 20, 20), width=2)
            d.rounded_rectangle([bb[0] - 8, bb[1] - 6, bb[2] + 8, bb[3] + 6], 8, fill=(255, 255, 255),
                                outline=(60, 60, 60), width=2)
            d.text((x_text, ty), t, font=f, fill=(15, 15, 15), anchor=anchor)
    d.text((W / 2, 40), TITLES[view], font=ft, fill=(15, 15, 15), anchor="ma")
    d.text((W / 2, H - 50), "Fits, no clashes (fit_report.txt).  EST = typical module size, not measured yet.",
           font=f, fill=(60, 60, 60), anchor="ma")
    im.save(os.path.join(HERE, f"fit_{view}.png"))
print("labelled")
