#!/usr/bin/env python3
"""Makes the plain stand-in sounds in assets/audio/ (the menu's clicks, the card pack's rips and fanfares, and the short
nature sounds a place may ask for by name) from tones and noise: no recordings, no downloads.

Run from the repo root: python3 scripts/game/sound/make_menu_sounds.py   (needs numpy and ffmpeg)
Every run gives the same sounds. Anyone may make better ones: keep the names and about the same lengths.
"""

import os
import subprocess

import numpy as np

RATE = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "audio")


def time(seconds: float) -> np.ndarray:
    return np.arange(int(RATE * seconds)) / RATE


def tone(hz, seconds: float, fall: float = 6.0) -> np.ndarray:
    t = time(seconds)
    line = np.full_like(t, hz) if np.isscalar(hz) else np.linspace(hz[0], hz[1], len(t))
    phase = 2 * np.pi * np.cumsum(line) / RATE
    return (np.sin(phase) + 0.25 * np.sin(2 * phase)) * np.exp(-fall * t) * np.minimum(1.0, t / 0.006)


def hiss(seconds: float, soft: int, seed: int, fall: float = 6.0) -> np.ndarray:
    raw = np.random.default_rng(seed).uniform(-1, 1, int(RATE * seconds) + soft)
    out = np.convolve(raw, np.ones(soft) / soft, "valid")[: int(RATE * seconds)]
    t = time(seconds)[: len(out)]
    return out / np.abs(out).max() * np.exp(-fall * t) * np.minimum(1.0, t / 0.01)


def row(notes: list, step: float, seconds: float, fall: float = 5.0) -> np.ndarray:
    out = np.zeros(int(RATE * seconds))
    for i, hz in enumerate(notes):
        at = int(RATE * step * i)
        part = tone(hz, seconds - step * i, fall)[: len(out) - at]
        out[at : at + len(part)] += part
    return out


SOUNDS = {
    "flip": lambda: hiss(0.18, 6, 1, 28) + 0.4 * tone((700, 1100), 0.18, 24),
    "charge": lambda: tone((260, 780), 0.68, 2.0),
    "rip": lambda: hiss(0.47, 3, 2, 5),
    "sting": lambda: row([523, 659, 784], 0.08, 0.94),
    "super": lambda: row([392, 587, 784], 0.06, 0.63),
    "nature": lambda: hiss(0.44, 40, 3, 7),
    "water": lambda: hiss(0.55, 90, 4, 4) + 0.3 * tone((500, 300), 0.55, 8),
    "fire": lambda: hiss(0.55, 20, 5, 4),
    "storm": lambda: hiss(0.55, 200, 6, 3),
    "music/drumroll": lambda: hiss(0.78, 60, 7, 0.5) * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 22 * time(0.78)))),
    "music/fanfare": lambda: row([392, 523, 659, 784, 1047], 0.17, 2.04, 2.5),
}


def main() -> None:
    for name, make in SOUNDS.items():
        wave = make()
        wave[-200:] *= np.linspace(1, 0, 200)
        data = (wave / np.abs(wave).max() * 0.6 * 32767).astype("<i2").tobytes()
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-map_metadata", "-1",
                        "-q:a", "5", os.path.join(OUT, name + ".mp3")], input=data, check=True)
        print("made", name)


if __name__ == "__main__":
    main()
