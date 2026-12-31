"""Draws and sounds the secret quests' own small things, from nothing but numbers: assets/story/quests/prints.png (the four
marks QuestPrints lays), hush-mark.png (the closed eye of the Hush), pipe-toot.ogg and egg-crack.ogg.

    python3 scripts/story/quests/paint_quest_art.py            (needs pillow, numpy and ffmpeg)
"""
import math
import os
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "story", "quests")
CELL = (256, 436)
FINE = 3
RATE = 44100


def closed_eye(draw, cx, cy, wide, thick, fill):
    """The Hush's mark: a shut lid, a bow hanging down, with three lashes under it."""
    box = [cx - wide, cy - wide * 1.05, cx + wide, cy + wide * 0.75]
    draw.arc(box, 22, 158, fill=fill, width=thick)
    for a in (48, 90, 132):
        r = math.radians(a)
        mx, my = cx, cy - wide * 0.15
        x, y = mx + math.cos(r) * wide, my + math.sin(r) * wide * 0.9
        draw.line([x, y, x + math.cos(r) * wide * 0.42, y + math.sin(r) * wide * 0.46], fill=fill, width=thick)


def star(cx, cy, r, inner=0.45):
    return [(cx + math.sin(math.pi * i / 5) * (r if i % 2 == 0 else r * inner), cy - math.cos(math.pi * i / 5) * (r if i % 2 == 0 else r * inner)) for i in range(10)]


def print_cell(mark):
    w, h = CELL[0] * FINE, CELL[1] * FINE
    shape, lines, drops = (Image.new("L", (w, h), 0) for _ in range(3))
    s, l, d = ImageDraw.Draw(shape), ImageDraw.Draw(lines), ImageDraw.Draw(drops)
    cx = w / 2
    if mark in ("eye", "star"):
        # A boot: a broad sole, a gap, a big round heel with the mark in it.
        s.ellipse([w * 0.16, h * 0.03, w * 0.84, h * 0.44], fill=255)
        s.polygon([(w * 0.17, h * 0.22), (w * 0.83, h * 0.22), (w * 0.72, h * 0.55), (w * 0.28, h * 0.55)], fill=255)
        s.ellipse([w * 0.14, h * 0.585, w * 0.86, h * 0.965], fill=255)
        for k in range(4):
            y = h * (0.13 + 0.1 * k)
            s.line([w * 0.12, y, cx, y + h * 0.035, w * 0.88, y], fill=0, width=int(h * 0.018))
        if mark == "eye":
            closed_eye(l, cx, h * 0.765, w * 0.25, int(w * 0.058), 255)
            for x, y, r in ((0.09, 0.5, 0.05), (0.9, 0.3, 0.038), (0.93, 0.56, 0.06), (0.06, 0.2, 0.03)):
                d.ellipse([w * (x - r), h * y - w * r, w * (x + r), h * y + w * r], fill=255)
        else:
            l.polygon(star(cx, h * 0.78, w * 0.26), fill=255)
    elif mark == "paw":
        s.ellipse([w * 0.18, h * 0.42, w * 0.82, h * 0.86], fill=255)
        for x, y, r in ((0.17, 0.36, 0.12), (0.39, 0.22, 0.135), (0.63, 0.22, 0.135), (0.85, 0.36, 0.12)):
            s.ellipse([w * (x - r), h * y - w * r * 1.35, w * (x + r), h * y + w * r * 1.35], fill=255)
    else:  # A duck's foot.
        s.polygon([(cx, h * 0.84), (w * 0.05, h * 0.28), (w * 0.3, h * 0.35), (cx, h * 0.14), (w * 0.7, h * 0.35), (w * 0.95, h * 0.28)], fill=255)
        for x in (0.09, 0.5, 0.91):
            y = 0.17 if x == 0.5 else 0.29
            l.line([cx, h * 0.76, w * x, h * y], fill=150, width=int(w * 0.03))
    small = [i.resize(CELL, Image.LANCZOS) for i in (shape, lines, drops)]
    soft = small[0].filter(ImageFilter.GaussianBlur(1.6))
    earth = np.asarray(soft, float) / 255
    mark_on = np.asarray(small[1], float) / 255
    drop = np.asarray(small[2], float) / 255
    alpha = np.maximum(earth * 0.86, np.maximum(mark_on, drop) * 0.97)
    out = np.stack([earth, mark_on, drop, alpha], axis=2)
    return Image.fromarray((out * 255).clip(0, 255).astype(np.uint8), "RGBA")


def sound(name, samples):
    samples = samples / np.abs(samples).max() * 0.72
    with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
        with wave.open(tmp.name, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes((samples * 32767).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp.name, "-c:a", "libvorbis", "-q:a", "4", "-map_metadata", "-1",
                        "-fflags", "+bitexact", "-flags:a", "+bitexact", os.path.join(OUT, name)], check=True)


def toot():
    """A soft note blown in a horn pipe: a round tone, a little breath, a waver as it settles."""
    rng = np.random.default_rng(3)
    t = np.arange(int(RATE * 0.75)) / RATE
    pitch = 523.25 * (1.0 - 0.05 * np.exp(-t * 38)) * (1.0 + 0.004 * np.sin(2 * np.pi * 5.6 * t) * np.minimum(1, t * 5))
    phase = 2 * np.pi * np.cumsum(pitch) / RATE
    tone = np.sin(phase) + 0.32 * np.sin(2 * phase) + 0.2 * np.sin(3 * phase) * np.exp(-t * 3) + 0.06 * np.sin(5 * phase) * np.exp(-t * 6)
    breath = np.convolve(rng.normal(size=t.size), np.ones(9) / 9, "same") * (0.5 * np.exp(-t * 26) + 0.05)
    shape = np.minimum(1.0, t / 0.03) * np.exp(-t * 3.1) * np.minimum(1.0, (t[-1] - t) / 0.08)
    return (tone + breath) * shape


def crack():
    """A shell cracking: a few dry snaps, close together."""
    rng = np.random.default_rng(8)
    out = np.zeros(int(RATE * 0.32))
    for at, loud, low in ((0.0, 1.0, 1900), (0.035, 0.55, 2900), (0.075, 0.8, 1500), (0.13, 0.35, 3600)):
        t = np.arange(int(RATE * 0.12)) / RATE
        snap = (rng.normal(size=t.size) * np.exp(-t * 170) + 0.8 * np.sin(2 * np.pi * low * t) * np.exp(-t * 95)) * loud
        i = int(at * RATE)
        out[i:i + t.size] += snap[:out.size - i]
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    sheet = Image.new("RGBA", (CELL[0] * 4, CELL[1]))
    for i, mark in enumerate(("eye", "star", "paw", "duck")):
        sheet.paste(print_cell(mark), (i * CELL[0], 0))
    sheet.save(os.path.join(OUT, "prints.png"), optimize=True)
    size = 256
    eye = Image.new("RGBA", (size * FINE, size * FINE), (255, 255, 255, 0))
    closed_eye(ImageDraw.Draw(eye), size * FINE / 2, size * FINE * 0.42, size * FINE * 0.34, int(size * FINE * 0.075), (255, 255, 255, 255))
    eye.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, "hush-mark.png"), optimize=True)
    sound("pipe-toot.ogg", toot())
    sound("egg-crack.ogg", crack())


if __name__ == "__main__":
    main()
