"""Makes Cinder Hollow's own ambient sounds from scratch: noise and sine
waves shaped with numpy, encoded to Ogg Vorbis (mono, 32 kHz) by ffmpeg, as
scripts/story/sound/make_sounds.py does (its helpers are borrowed). No recordings, no
downloads: every file is self-made (SOURCES.md beside this file).

Run (from the repo root):  python3 assets/story/places/cinder-hollow/sound/make_sounds.py
Writes mill-hum.ogg, music-box.ogg, fire-crackle.ogg and train-far.ogg (a 4.2 s steam whistle
and chuffs once every 75 s, a loop) next to this file. Loops are
built round a circle (place() wraps), so the end runs into the start with no click. Fixed seed.
"""

from __future__ import annotations

import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[4]
sys.path.insert(0, str(REPO / "scripts" / "story" / "sound"))
import make_sounds as base  # noqa: E402  (the story sounds' helpers: band, tilt, envelope, place, write_ogg)

RATE = base.RATE
SEED = 1217
rng = np.random.default_rng(SEED)

## The first four bars of the game's town tune (scripts/game/sound/make_music.py, TOWN_A), an octave
## up, for the carousel's music box: (note, beats).
MUSIC_BOX_TUNE = [("B5", 1), ("D6", 1), ("G6", 1.5), ("F#6", 0.5), ("E6", 1), ("G6", 1), ("B5", 2),
                  ("C6", 1), ("E6", 1), ("G6", 1), ("E6", 1), ("D6", 3), ("-", 1)]
MUSIC_BOX_BPM = 80.0  # 16 beats = 12 s, a touch slower than the town tune


def freq(note: str) -> float:
    names = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}
    name, octave = note[:-1], int(note[-1])
    return 440.0 * 2 ** ((names[name] + 12 * (octave - 4)) / 12.0)


def mill_hum() -> np.ndarray:
    """Loop, 8 s: a low steady machine hum (55 Hz and its overtones, slowly beating), a soft rumble,
    and a slow heavy thump every 2 s (the works' hammer)."""
    n = base.seconds(8.0)
    t = base.times(n)
    hum = sum(a * np.sin(2 * np.pi * 55.0 * k * t + k) for k, a in ((1, 1.0), (2, 0.5), (3, 0.25), (4, 0.12)))
    hum *= 0.8 + 0.2 * np.sin(2 * np.pi * t / 4.0)
    rumble = base.tilt(base.band(rng.standard_normal(n), 30, 400), -3.0)
    out = 0.35 * hum / np.max(np.abs(hum)) + 0.25 * rumble / np.max(np.abs(rumble))
    for k in range(4):
        m = base.seconds(0.5)
        thump = np.sin(2 * np.pi * 48.0 * base.times(m)) * base.envelope(m, 0.006, 0.09)
        thump += 0.4 * base.band(rng.standard_normal(m), 60, 300) * base.envelope(m, 0.003, 0.05)
        base.place(out, 0.6 * thump, base.seconds(2.0 * k + 0.2))
    return out


def music_box() -> np.ndarray:
    """Loop, 12 s: the town tune's first phrase as a tinkly music box (bright plucked tines with a
    little metal ring), over the soft whirr of the carousel's organ."""
    beat = 60.0 / MUSIC_BOX_BPM
    n = base.seconds(16 * beat)
    out = np.zeros(n)
    at = 0.0
    for note, beats in MUSIC_BOX_TUNE:
        if note != "-":
            f = freq(note)
            m = base.seconds(1.6)
            t = base.times(m)
            tine = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t / 0.12)
                    + 0.15 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t / 0.05))
            tine *= base.envelope(m, 0.002, 0.55)
            base.place(out, 0.5 * tine, base.seconds(at))
            # a soft lower note on the beat (the box's second comb), two octaves down
            if abs(at / beat - round(at / beat)) < 1e-6 and int(round(at / beat)) % 2 == 0:
                low = np.sin(2 * np.pi * f / 4 * t) * base.envelope(m, 0.004, 0.4)
                base.place(out, 0.2 * low, base.seconds(at))
        at += beats * beat
    t = base.times(n)
    whirr = base.band(rng.standard_normal(n), 200, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 6 * t / (16 * beat)) ** 2)
    return out + 0.04 * whirr / np.max(np.abs(whirr))


def fire_crackle() -> np.ndarray:
    """Loop, 6 s: a soft roaring flame (warm low noise, slowly breathing) with many small crackles
    and a few bigger pops."""
    n = base.seconds(6.0)
    t = base.times(n)
    roar = base.tilt(base.band(rng.standard_normal(n), 80, 1200), -3.0)
    roar *= 0.7 + 0.2 * np.sin(2 * np.pi * 2 * t / 6.0) + 0.1 * np.sin(2 * np.pi * 7 * t / 6.0 + 0.5)
    out = 0.35 * roar / np.max(np.abs(roar))
    for _ in range(140):
        m = base.seconds(rng.uniform(0.004, 0.015))
        crack = base.band(rng.standard_normal(m), 1500, 9000) * base.envelope(m, 0.0005, 0.003)
        base.place(out, rng.uniform(0.1, 0.5) * crack / max(np.max(np.abs(crack)), 1e-6), int(rng.integers(n)))
    for _ in range(6):
        m = base.seconds(0.06)
        pop = base.band(rng.standard_normal(m), 500, 5000) * base.envelope(m, 0.001, 0.015)
        base.place(out, 0.7 * pop / np.max(np.abs(pop)), int(rng.integers(n)))
    return out


def train() -> np.ndarray:
    """One-shot, about 4 s: a two-note steam whistle (a soft chord of three pipes) and then three
    chuffs of steam fading away (the game plays it every 60-90 s at the south edge)."""
    n = base.seconds(4.2)
    out = np.zeros(n)
    for start, length, root in ((0.0, 0.9, 523.25), (1.0, 1.2, 440.0)):
        m = base.seconds(length)
        t = base.times(m)
        swell = np.clip(t / 0.08, 0, 1) * np.clip((length - t) / 0.2, 0, 1)
        chord = sum(np.sin(2 * np.pi * root * r * t + 0.003 * np.sin(2 * np.pi * 5 * t)) for r in (1.0, 1.26, 1.5))
        breath = base.band(rng.standard_normal(m), root * 0.8, root * 3.0)
        base.place(out, (0.5 * chord / 3 + 0.12 * breath / np.max(np.abs(breath))) * swell, base.seconds(start))
    for k in range(3):
        m = base.seconds(0.45)
        chuff = base.band(rng.standard_normal(m), 300, 4000) * base.envelope(m, 0.01, 0.12)
        base.place(out, (0.5 - 0.12 * k) * chuff / np.max(np.abs(chuff)), base.seconds(2.4 + 0.5 * k))
    return out


LOOPS = {"mill-hum": mill_hum, "music-box": music_box, "fire-crackle": fire_crackle}
ONE_SHOTS = {"train": train}


## The train's loop for the place's ambient (which loops every sound): the whistle once, then quiet,
## so it is heard about every TRAIN_EVERY seconds at the south edge.
TRAIN_EVERY = 75.0


def main() -> None:
    for name, make in LOOPS.items():
        base.write_ogg(base.normal(make()), HERE / f"{name}.ogg")
    for name, make in ONE_SHOTS.items():
        clip = base.normal(base.fade_ends(make()))
        if name == "train":
            far = np.zeros(base.seconds(TRAIN_EVERY))
            far[:clip.size] = clip
            base.write_ogg(far, HERE / "train-far.ogg")


if __name__ == "__main__":
    main()
