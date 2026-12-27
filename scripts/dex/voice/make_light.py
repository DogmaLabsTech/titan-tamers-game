"""The sound of Glim's lamp drawing a hologram: a soft glassy shimmer that climbs with the light. Made of sine waves and a little
air, nothing recorded: assets/dex/guide/light.ogg. (python3 scripts/dex/voice/make_light.py; needs numpy, scipy, soundfile and ffmpeg)"""
import os
import subprocess
import tempfile

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

RATE = 32000
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "dex", "guide", "light.ogg")


def main():
    n = int(1.55 * RATE)
    t = np.arange(n) / RATE
    out = np.zeros(n)
    # Glassy notes one after another, up a D major chord.
    for k, note in enumerate([587.33, 739.99, 880.0, 1174.66, 1479.98]):
        at = t - 0.13 * k
        ring = np.where(at > 0, np.minimum(at / 0.025, 1.0) * np.exp(-np.maximum(at, 0) * 5.2), 0.0)
        for part, much in ((1.0, 1.0), (2.004, 0.28), (3.01, 0.09)):
            out += 0.15 * much * ring * np.sin(2 * np.pi * note * part * np.maximum(at, 0) + 0.4 * np.sin(2 * np.pi * 5.5 * t))
    # Air that opens and closes under them.
    air = sosfilt(butter(2, [1800, 6500], "band", fs=RATE, output="sos"), np.random.default_rng(5).normal(size=n))
    out += 0.05 * air * np.sin(np.pi * np.clip(t / 1.1, 0, 1)) ** 2
    hum = np.sin(2 * np.pi * (146.8 + 36.7 * np.clip(t, 0, 1)) * t) * np.sin(np.pi * np.clip(t / 1.2, 0, 1)) ** 2
    out += 0.10 * hum
    out *= np.minimum(1.0, (t[-1] - t) / 0.2)
    out *= 0.34 / np.abs(out).max()
    with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
        sf.write(wav.name, out, RATE)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav.name, "-ac", "1", "-c:a", "libvorbis", "-q:a", "2", "-map_metadata", "-1",
                        "-fflags", "+bitexact", "-flags:a", "+bitexact", os.path.abspath(OUT)], check=True)
    print("saved", os.path.abspath(OUT))


main()
