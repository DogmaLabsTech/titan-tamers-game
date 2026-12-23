"""Makes Galecrest's own sounds from scratch: noise and tones shaped with
numpy, no recordings, so every file is self-made. Uses the shared helpers of
scripts/story/sound/make_sounds.py with its own seed.

Run (from the repo root): python3 assets/story/places/galecrest/sound/make_gale_sounds.py
Writes assets/story/places/galecrest/sound/<name>.ogg. Needs numpy and ffmpeg (with libvorbis).

Loops (neon-hum, busker, creak-back, creak-ahead, cave-drip, turbine) repeat without a click; one-shots
(crowd-roar, engine-pass, train, thunder) start and end in silence; the far loops (crowd-far,
engine-far, train-far, thunder-far) are those one-shots in long stretches of silence. Every file peaks at PEAK, as the
shared sounds do.
"""

from __future__ import annotations

import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "scripts" / "story" / "sound"))
import make_sounds as ms  # noqa: E402

RATE = ms.RATE
OUT = pathlib.Path(__file__).resolve().parent
rng = np.random.default_rng(1216)


def noise(n: int) -> np.ndarray:
    return rng.standard_normal(n)


def crowd_roar() -> np.ndarray:
    """A far crowd swelling and falling over 6 s: filtered noise with a slow hump and a few cheers."""
    n = ms.seconds(6.0)
    t = ms.times(n)
    body = ms.tilt(ms.band(noise(n), 150, 2600), -2.0)
    hump = np.sin(np.pi * t / 6.0) ** 1.5
    flutter = 1.0 + 0.15 * ms.band(noise(n), 2, 9)
    out = body * hump * flutter
    for k in range(5):
        at = rng.uniform(1.5, 4.0)
        m = ms.seconds(0.5)
        cheer = ms.band(noise(m), 600, 2200) * np.sin(np.pi * np.arange(m) / m)
        ms.place(out, 0.5 * cheer, ms.seconds(at))
    return out


def engine_pass() -> np.ndarray:
    """A race car going by in 2 s: a buzz that rises and falls in pitch (doppler) and in loudness."""
    n = ms.seconds(2.4)
    t = ms.times(n)
    pass_at = 1.1
    f = 170 + 70 * np.tanh((pass_at - t) * 3.0)
    phase = 2 * np.pi * np.cumsum(f) / RATE
    buzz = np.sign(np.sin(phase)) * 0.6 + np.sin(2 * phase) * 0.4
    buzz = ms.band(buzz, 80, 3000)
    loud = 1.0 / (1.0 + ((t - pass_at) * 2.2) ** 2)
    roar = ms.band(noise(n), 200, 1500) * loud * 0.4
    return (buzz * loud + roar) * np.minimum(t / 0.2, 1.0) * np.minimum((t[-1] - t) / 0.3, 1.0)


def neon_hum() -> np.ndarray:
    """A quiet 120 Hz hum with a little crackle (loop, 4 s)."""
    n = ms.seconds(4.0)
    t = ms.times(n)
    hum = np.sin(2 * np.pi * 120 * t) + 0.4 * np.sin(2 * np.pi * 240 * t) + 0.15 * np.sin(2 * np.pi * 360 * t)
    hum *= 0.9 + 0.1 * np.sin(2 * np.pi * t / 4.0)
    out = hum * 0.6
    for k in range(9):
        m = ms.seconds(0.02)
        tick = ms.band(noise(m), 2000, 7000) * ms.envelope(m, 0.0005, 0.004)
        ms.place(out, 0.8 * tick, ms.seconds(rng.uniform(0, 4.0)))
    return out


def train() -> np.ndarray:
    """A two-tone crossing bell and a low, soft horn (4 s)."""
    n = ms.seconds(4.2)
    out = np.zeros(n)
    for k in range(6):
        m = ms.seconds(0.5)
        f = 880 if k % 2 == 0 else 740
        ding = ms.ring(m, f, 0.12) + 0.5 * ms.ring(m, f * 2.4, 0.06)
        ms.place(out, 0.35 * ding, ms.seconds(0.05 + k * 0.32))
    m = ms.seconds(2.0)
    tm = ms.times(m)
    horn = np.zeros(m)
    for f in (185, 233):
        horn += np.sign(np.sin(2 * np.pi * f * tm)) * 0.3 + np.sin(2 * np.pi * f * tm) * 0.5
    horn = ms.band(horn, 100, 1400) * np.minimum(tm / 0.15, 1.0) * np.minimum((tm[-1] - tm) / 0.4, 1.0)
    out[ms.seconds(2.0):ms.seconds(2.0) + m] += 0.6 * horn
    return out


def thunder() -> np.ndarray:
    """A long, low, far rumble (5 s), never sharp."""
    n = ms.seconds(5.0)
    t = ms.times(n)
    body = ms.tilt(ms.band(noise(n), 25, 300), -6.0)
    shape = np.minimum(t / 0.6, 1.0) * np.exp(-np.maximum(t - 0.6, 0) / 1.6)
    rolls = 1.0 + 0.5 * ms.band(noise(n), 0.5, 4)
    return body * shape * rolls


def busker() -> np.ndarray:
    """Plucked chords on a loop, 8 s: G, C, D, G at 120 bpm, a plucked string's ring per note."""
    n = ms.seconds(8.0)
    out = np.zeros(n)
    chords = [(196.0, 246.9, 293.7), (261.6, 329.6, 392.0), (293.7, 370.0, 440.0), (196.0, 246.9, 293.7)]
    for bar, chord in enumerate(chords):
        for beat in range(4):
            at = bar * 2.0 + beat * 0.5
            for i, f in enumerate(chord if beat % 2 == 0 else chord[1:]):
                m = ms.seconds(0.9)
                pluck = ms.ring(m, f, 0.35) + 0.4 * ms.ring(m, f * 2, 0.2) + 0.15 * ms.ring(m, f * 3, 0.12)
                ms.place(out, (0.5 if beat % 2 else 0.8) * pluck, ms.seconds(at + i * 0.015))
            if beat in (0, 2):
                m = ms.seconds(0.9)
                ms.place(out, 0.7 * ms.ring(m, chord[0] / 2, 0.4), ms.seconds(at))
    return out


def creak_loop(back: bool) -> np.ndarray:
    """Dot's windpump: a slow rhythmic creak (loop, 4 s); backwards it groans lower and rougher."""
    n = ms.seconds(4.0)
    out = np.zeros(n)
    for k in range(2):
        c = ms.creak(1.3, 140 if back else 240, 210 if back else 330, 0.25 if back else 0.06)
        ms.place(out, c, ms.seconds(0.2 + k * 2.0))
    return out


def cave_drip() -> np.ndarray:
    """Drips with an echo (loop, 6 s)."""
    n = ms.seconds(6.0)
    out = np.zeros(n)
    for k in range(7):
        at = rng.uniform(0, 6.0)
        m = ms.seconds(0.25)
        f = rng.uniform(900, 1500)
        tm = ms.times(m)
        drop = np.sin(2 * np.pi * (f + 800 * tm) * tm) * np.exp(-tm / 0.03)
        for e in range(4):
            ms.place(out, drop * (0.6 ** e), ms.seconds(at + e * 0.17))
    out += 0.05 * ms.band(noise(n), 100, 400)
    return out


def turbine() -> np.ndarray:
    """A slow whoosh (loop, 6 s): three blade passes a turn, a whole number of turns per loop."""
    n = ms.seconds(6.0)
    t = ms.times(n)
    body = ms.band(noise(n), 200, 1200)
    sweep = 0.4 + 0.6 * np.sin(np.pi * t * 1.5) ** 4
    return body * sweep


ONE_SHOTS = {"crowd-roar": crowd_roar, "engine-pass": engine_pass, "train": train, "thunder": thunder}
LOOPS = {"neon-hum": neon_hum, "busker": busker, "creak-back": lambda: creak_loop(True),
         "creak-ahead": lambda: creak_loop(False), "cave-drip": cave_drip, "turbine": turbine}


## The far one-shots as long loops with silence between (the world kit's ambient sounds only loop):
## [one-shot, loop length (s), where in it each copy starts (s)]. The lengths share no factor, so
## the four never fall into step.
FAR = {"crowd-far": ["crowd-roar", 55.0, [9.0]], "engine-far": ["engine-pass", 37.0, [4.0, 23.0]],
       "train-far": ["train", 97.0, [30.0]], "thunder-far": ["thunder", 83.0, [50.0]]}


def main() -> None:
    shots = {}
    for name, make in ONE_SHOTS.items():
        shots[name] = ms.normal(ms.fade_ends(make(), 0.02, 0.2))
        ms.write_ogg(shots[name], OUT / f"{name}.ogg")
    for name, make in LOOPS.items():
        ms.write_ogg(ms.normal(make()), OUT / f"{name}.ogg")
    for name, (shot, length, starts) in FAR.items():
        out = np.zeros(ms.seconds(length))
        for start in starts:
            ms.place(out, np.asarray(shots[shot]), ms.seconds(start))
        ms.write_ogg(out, OUT / f"{name}.ogg")
    print("made", sorted(list(ONE_SHOTS) + list(LOOPS) + list(FAR)))


if __name__ == "__main__":
    main()
