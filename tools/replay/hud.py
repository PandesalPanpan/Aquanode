"""Draws the on-screen panel (clock, readings, events, alerts) on the rendered frames and makes the MP4.

Run: python tools/replay/hud.py        (needs ffmpeg on PATH; frames from scene.py; timeline.json)
Output: tools/replay/aquanode_replay.mp4
"""
import glob
import json
import os
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, "timeline.json"), encoding="utf-8"))
FPS, SAFE = TL["fps"], TL["safe"]
SRC = os.path.join(HERE, "frames")
OUT = os.path.join(HERE, "frames_hud")
RED, GREEN, WHITE, INK = (220, 40, 40), (40, 170, 80), (255, 255, 255), (20, 24, 28)


def font(sz, bold=False):
    for f in (("segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


F, FB, FS, FBIG, FCLK = font(20), font(20, True), font(15), font(44, True), font(34, True)


def beat_at(t):
    cur = TL["beats"][0]
    for b in TL["beats"]:
        if t >= b["t"]:
            cur = b
    return cur


def panel(d, b):
    r = b["reading"]
    x, y = 18, 16
    d.rounded_rectangle([x, y, x + 300, y + 210], 12, fill=(255, 255, 255, 225), outline=(90, 90, 90), width=2)
    d.text((x + 14, y + 8), "AquaNode", font=FB, fill=INK)
    d.text((x + 286, y + 2), b["clock"], font=FCLK, fill=INK, anchor="ra")
    rows = [
        ("pH", f"{r['ph']:.2f}", SAFE["ph"], r["ph"]),
        ("Temp", f"{r['temp']:.1f} °C", SAFE["tempC"], r["temp"]),
        ("Turbidity", f"{r['ntu']} NTU", SAFE["turbidityNTU"], r["ntu"]),
    ]
    yy = y + 58
    for name, val, (lo, hi), v in rows:
        bad = (lo is not None and v < lo) or (hi is not None and v > hi)
        d.text((x + 14, yy), name, font=F, fill=INK)
        d.text((x + 286, yy), val + ("  !" if bad else ""), font=FB, fill=RED if bad else GREEN, anchor="ra")
        yy += 32
    d.text((x + 14, yy + 4), "Pump", font=F, fill=INK)
    on = r["pump"]
    d.rounded_rectangle([x + 196, yy + 4, x + 286, yy + 32], 8, fill=GREEN if on else (150, 150, 150))
    d.text((x + 241, yy + 7), "ON" if on else "OFF", font=FB, fill=WHITE, anchor="ma")


def banner(d, W, H, text, t, b):
    w = d.textlength(text, font=FB) + 40
    x0, y0 = (W - w) / 2, H - 112
    d.rounded_rectangle([x0, y0, x0 + w, y0 + 44], 12, fill=(20, 24, 28, 230))
    d.text((W / 2, y0 + 10), text, font=FB, fill=WHITE, anchor="ma")
    if b["kind"] == "feed":                      # spin progress, real duration from the firmware log
        t0, spin = b["t"] + 0.6, b["spin_s"]
        p = max(0.0, min(1.0, (t - t0) / spin))
        bx = W / 2 - 160
        d.rectangle([bx, y0 - 22, bx + 320, y0 - 10], fill=(230, 230, 230), outline=(60, 60, 60))
        d.rectangle([bx, y0 - 22, bx + 320 * p, y0 - 10], fill=(255, 190, 0))
        d.text((bx + 330, y0 - 27), f"servo {min(t - t0, spin) if t > t0 else 0:.1f} / {spin:.1f} s", font=FS, fill=INK)


def alert(d, W, text):
    w = d.textlength(text, font=FB) + 36
    d.rounded_rectangle([W - w - 18, 16, W - 18, 62], 10, fill=(255, 235, 235, 240), outline=RED, width=3)
    d.text((W - 18 - w / 2, 27), text, font=FB, fill=RED, anchor="ma")


def main():
    frames = sorted(glob.glob(os.path.join(SRC, "[0-9]*.png")))
    assert frames, "render the frames first (scene.py)"
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    foot = ("Real firmware run in Wokwi (firmware/wokwi/day_*.log).  Simplified: tank, fish, pump, feeder screw "
            "+ food box; food amount illustrative.  Striped = NOT FINAL size.")
    for i, path in enumerate(frames):
        t = i / FPS
        im = Image.open(path).convert("RGBA")
        W, H = im.size
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        b = beat_at(t)
        panel(d, b)
        banner(d, W, H, b["banner"], t, b)
        if b["alert"]:
            alert(d, W, b["alert"])
        d.rectangle([0, H - 30, W, H], fill=(255, 255, 255, 210))
        d.text((W / 2, H - 25), foot, font=FS, fill=INK, anchor="ma")
        if t < 2.8:                                  # title card
            a = int(235 * min(1.0, (2.8 - t) / 0.6))
            d.rounded_rectangle([W / 2 - 330, H / 2 - 70, W / 2 + 330, H / 2 + 60], 18, fill=(20, 24, 28, a))
            d.text((W / 2, H / 2 - 52), "AquaNode: a day, replayed", font=FBIG, fill=(255, 255, 255, a), anchor="ma")
            d.text((W / 2, H / 2 + 12), "real firmware run in Wokwi, shown on the real CAD", font=F,
                   fill=(255, 255, 255, a), anchor="ma")
        Image.alpha_composite(im, ov).convert("RGB").save(os.path.join(OUT, f"{i + 1:04d}.png"))
    mp4 = os.path.join(HERE, "aquanode_replay.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(OUT, "%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", mp4], check=True)
    print("wrote", mp4)


if __name__ == "__main__":
    main()
