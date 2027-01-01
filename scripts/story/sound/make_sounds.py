"""Makes Story Mode's sounds (assets/story/audio/*.ogg) from scratch: noise and tones shaped with numpy,
no recordings, so every file is self-made (assets/story/audio/SOURCES.md).

Run (from the repo root): python3 scripts/story/sound/make_sounds.py [--out assets/story/audio]
Needs numpy and ffmpeg (with libvorbis). The same seed makes the same sounds every run; ffmpeg's
encoder may still change a few bytes between versions.

Loops are made circular (noise filtered in the frequency domain, every wobble a whole number of
turns per loop, events wrapped round the end), so they repeat without a click. Every file peaks at
PEAK, so StorySound's gains add up to a known loudness (tests/story/test_story_sound.gd checks the
busiest mix stays under full scale).
"""

from __future__ import annotations

import argparse
import pathlib
import subprocess
import tempfile
import wave

import numpy as np

RATE = 32000
## Every sound peaks here (about -6 dB): StorySound.PEAK must say the same.
PEAK = 0.5
SEED = 1128

rng = np.random.default_rng(SEED)
Signal = np.ndarray


def seconds(n: float) -> int:
    return int(round(n * RATE))


def times(length: int) -> Signal:
    return np.arange(length) / RATE


def noise(length: int) -> Signal:
    return rng.standard_normal(length)


def band(signal: Signal, low: float, high: float, soft: float = 0.15) -> Signal:
    """Keeps low..high Hz (soft shoulders, as a share of each edge). Circular: a loop stays a loop."""
    spectrum = np.fft.rfft(signal)
    freq = np.fft.rfftfreq(signal.size, 1.0 / RATE)
    lo_edge = np.clip((freq - low * (1 - soft)) / max(low * soft * 2, 1.0), 0.0, 1.0) if low > 0 else 1.0
    hi_edge = np.clip((high * (1 + soft) - freq) / (high * soft * 2), 0.0, 1.0)
    return np.fft.irfft(spectrum * lo_edge * hi_edge, signal.size)


def tilt(signal: Signal, per_octave_db: float) -> Signal:
    """Tilts the spectrum (negative: darker, like brown noise)."""
    spectrum = np.fft.rfft(signal)
    freq = np.maximum(np.fft.rfftfreq(signal.size, 1.0 / RATE), 20.0)
    gain = 10 ** (per_octave_db * np.log2(freq / 1000.0) / 20.0)
    return np.fft.irfft(spectrum * gain, signal.size)


def envelope(length: int, attack: float, decay: float) -> Signal:
    """A quick rise, then an exponential fall (seconds)."""
    t = times(length)
    rise = np.clip(t / max(attack, 1e-4), 0.0, 1.0)
    return rise * np.exp(-np.maximum(t - attack, 0.0) / decay)


def ring(length: int, freq: float, decay: float, phase: float = 0.0) -> Signal:
    t = times(length)
    return np.sin(2 * np.pi * freq * t + phase) * np.exp(-t / decay)


def normal(signal: Signal) -> Signal:
    return signal / np.max(np.abs(signal)) * PEAK


def fade_ends(signal: Signal, start: float = 0.003, end: float = 0.03) -> Signal:
    out = signal.copy()
    a, b = seconds(start), seconds(end)
    out[:a] *= np.linspace(0, 1, a)
    out[-b:] *= np.linspace(1, 0, b)
    return out


def place(into: Signal, sound: Signal, at: int) -> None:
    """Adds `sound` into the loop `into` at sample `at`, wrapping round the end."""
    idx = (at + np.arange(sound.size)) % into.size
    np.add.at(into, idx, sound)


# Footsteps: four of each, so a walk never repeats one sound twice running (StorySound picks).


def step_grass() -> Signal:
    n = seconds(0.22)
    swish = band(noise(n), 900, 4500) * envelope(n, 0.025, 0.06)
    crackle = band(noise(n) * (rng.random(n) > 0.985), 2000, 7000) * envelope(n, 0.01, 0.05)
    thump = band(noise(n), 60, 250) * envelope(n, 0.008, 0.03)
    return swish + 0.5 * crackle + 0.6 * thump


def step_cobble() -> Signal:
    n = seconds(0.16)
    heel = band(noise(n), 1500, 6000) * envelope(n, 0.001, 0.008)
    knock = ring(n, rng.uniform(170, 230), 0.025) + 0.5 * ring(n, rng.uniform(600, 800), 0.012)
    scrape = band(noise(n), 2500, 7000) * envelope(n, 0.03, 0.03) * 0.25
    return heel + 0.8 * knock + scrape


def step_dirt() -> Signal:
    n = seconds(0.2)
    thud = band(noise(n), 70, 400) * envelope(n, 0.005, 0.035)
    grit = band(noise(n) * (rng.random(n) > 0.95), 1200, 5000) * envelope(n, 0.01, 0.07)
    return 1.2 * thud + 0.7 * grit


def step_wood() -> Signal:
    n = seconds(0.22)
    base = rng.uniform(180, 220)
    hollow = ring(n, base, 0.06) + 0.6 * ring(n, base * 2.3, 0.04) + 0.3 * ring(n, base * 4.1, 0.025)
    click = band(noise(n), 2000, 6000) * envelope(n, 0.001, 0.006)
    return hollow + 0.6 * click


# Bike: a tyre loop per surface (StorySound speeds it up with the bike), the freewheel's ticks and
# the bell.


def tyre_loop(kind: str) -> Signal:
    n = seconds(2.0)
    hum = band(noise(n), 80, 600) * 0.5
    if kind == "grass":
        out = band(noise(n), 600, 3500) * (0.7 + 0.3 * np.sin(2 * np.pi * 3 * times(n))) + 0.4 * hum
    elif kind == "dirt":
        grains = band(noise(n) * (rng.random(n) > 0.9), 900, 5000)
        out = 0.8 * grains + hum
    else:
        # Cobbles and planks: the wheel drums over joints (cobbles often and unevenly, planks evenly).
        out = 0.6 * hum + 0.15 * band(noise(n), 1500, 5000)
        if kind == "cobble":
            at = 0.0
            while at < 2.0:
                hit = ring(seconds(0.08), rng.uniform(120, 200), 0.02)
                place(out, hit * rng.uniform(0.4, 1.0), seconds(at))
                at += 0.06 * rng.uniform(0.6, 1.4)
        else:
            # Ten planks a loop, counted (adding 0.2 up in floats lands an eleventh on the first).
            for i in range(10):
                place(out, ring(seconds(0.08), 160.0, 0.02) * 0.9, seconds(i * 0.2))
    return out


def freewheel() -> Signal:
    # 12 ticks a second at the bike's top speed; StorySound slows the loop down with the wheel.
    n = seconds(1.0)
    out = np.zeros(n)
    for i in range(12):
        tick = band(noise(seconds(0.012)), 2500, 8000) * envelope(seconds(0.012), 0.0005, 0.002)
        place(out, tick + 0.3 * ring(seconds(0.012), 3200, 0.003), seconds(i / 12))
    return out


def bell() -> Signal:
    n = seconds(1.3)
    out = np.zeros(n)
    for strike in (0.0, 0.16):
        partials = sum(a * ring(n - seconds(strike), 2350 * k, 0.5 / k ** 0.5) for a, k in ((1.0, 1.0), (0.5, 2.76), (0.25, 5.4)))
        out[seconds(strike):] += partials
    return out


# Ambient beds (loops).


def birds() -> Signal:
    n = seconds(12.0)
    out = 0.02 * band(noise(n), 2000, 7000)
    t = 0.3
    while t < 12.0:
        kind = rng.integers(3)
        start = rng.uniform(2800, 4200)
        if kind == 0:
            # A rising two-note call.
            for k in range(2):
                m = seconds(0.11)
                f = np.linspace(start, start * 1.3, m) * (1 + 0.15 * k)
                phase = 2 * np.pi * np.cumsum(f) / RATE
                place(out, np.sin(phase) * np.sin(np.pi * np.arange(m) / m) ** 2, seconds(t + k * 0.16))
        elif kind == 1:
            # A quick trill.
            m = seconds(0.5)
            f = start + 500 * np.sin(2 * np.pi * 22 * times(m))
            phase = 2 * np.pi * np.cumsum(f) / RATE
            place(out, 0.6 * np.sin(phase) * np.sin(np.pi * np.arange(m) / m), seconds(t))
        else:
            # A falling whistle.
            m = seconds(0.3)
            f = np.linspace(start * 1.2, start * 0.8, m)
            phase = 2 * np.pi * np.cumsum(f) / RATE
            place(out, 0.8 * np.sin(phase) * np.sin(np.pi * np.arange(m) / m), seconds(t))
        t += rng.uniform(0.6, 2.2)
    return out


def wind() -> Signal:
    n = seconds(8.0)
    t = times(n)
    body = tilt(band(noise(n), 60, 1800), -4.0)
    # A slow whoosh: two wobbles, a whole number of turns per loop.
    return body * (0.75 + 0.15 * np.sin(2 * np.pi * t / 8.0) + 0.1 * np.sin(2 * np.pi * 3 * t / 8.0))


def water() -> Signal:
    n = seconds(6.0)
    t = times(n)
    lap = band(noise(n), 150, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t / 6.0) ** 2)
    out = 0.5 * lap
    for _ in range(26):
        m = seconds(rng.uniform(0.03, 0.07))
        f0 = rng.uniform(350, 900)
        f = np.linspace(f0, f0 * 1.8, m)
        blip = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.sin(np.pi * np.arange(m) / m) ** 2
        place(out, rng.uniform(0.3, 0.8) * blip, int(rng.integers(n)))
    return out


def river() -> Signal:
    """Running water: a steady rushing bed with a slow swell, many small
    gurgles and a few brighter splashes. Its own random numbers, so it changes no other file."""
    own = np.random.default_rng(SEED + 7)
    n = seconds(6.0)
    t = times(n)
    rush = tilt(band(own.standard_normal(n), 120, 4500), -2.5)
    swell = 0.75 + 0.15 * np.sin(2 * np.pi * 2 * t / 6.0) + 0.1 * np.sin(2 * np.pi * 5 * t / 6.0 + 1.1)
    out = 0.55 * rush * swell / np.max(np.abs(rush))
    for _ in range(70):
        m = seconds(own.uniform(0.02, 0.06))
        f0 = own.uniform(300, 1200)
        f = np.linspace(f0, f0 * own.uniform(1.3, 2.2), m)
        gurgle = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.sin(np.pi * np.arange(m) / m) ** 2
        place(out, own.uniform(0.15, 0.45) * gurgle, int(own.integers(n)))
    for _ in range(8):
        m = seconds(own.uniform(0.08, 0.16))
        splash = band(own.standard_normal(m), 1500, 6000) * envelope(m, 0.004, 0.04)
        place(out, own.uniform(0.2, 0.4) * splash / np.max(np.abs(splash)), int(own.integers(n)))
    return out


def leaves() -> Signal:
    n = seconds(6.0)
    t = times(n)
    rustle = band(noise(n), 1500, 7500)
    # Bursts of rustling (a few, wrapped round), over a faint steady bed.
    shape = np.zeros(n) + 0.25
    for _ in range(9):
        centre = rng.uniform(0, 6.0)
        width = rng.uniform(0.15, 0.5)
        d = np.minimum(np.abs(t - centre), 6.0 - np.abs(t - centre))
        shape += np.exp(-((d / width) ** 2))
    return rustle * shape


# One-shots.


def creak(length: float, low: float, high: float, rough: float) -> Signal:
    """A hinge creak: a stick-slip buzz whose pitch wanders, through a couple of wooden resonances."""
    n = seconds(length)
    t = times(n)
    f = low + (high - low) * (0.5 - 0.5 * np.cos(np.pi * t / length)) + 25 * np.sin(2 * np.pi * 6 * t)
    f *= 1 + rough * band(noise(n), 1, 30)
    phase = np.cumsum(f) / RATE
    buzz = (phase % 1.0) - 0.5
    body = band(buzz, 300, 2500) + 0.5 * band(buzz, 2500, 4000)
    shape = np.sin(np.pi * np.clip(t / length, 0, 1)) ** 0.6
    return body * shape


def door_open() -> Signal:
    out = creak(0.75, 340, 520, 0.08)
    latch = ring(seconds(0.08), 1800, 0.01) + band(noise(seconds(0.08)), 2000, 6000) * envelope(seconds(0.08), 0.001, 0.005)
    out[: latch.size] += 0.6 * latch
    return out


def door_shut() -> Signal:
    n = seconds(0.35)
    thud = band(noise(n), 60, 350) * envelope(n, 0.003, 0.05) + 0.7 * ring(n, 110, 0.06)
    click = ring(n, 2100, 0.008)
    out = np.zeros(n)
    out += thud
    out[seconds(0.03):] += 0.4 * click[: n - seconds(0.03)]
    return out


def gate_open() -> Signal:
    out = creak(1.0, 220, 330, 0.12)
    n = seconds(0.25)
    clank = ring(n, 900, 0.04) + 0.6 * ring(n, 1460, 0.03) + band(noise(n), 1500, 5000) * envelope(n, 0.001, 0.01)
    full = np.zeros(out.size + seconds(0.1))
    full[: n] += 0.8 * clank
    full[seconds(0.1):] += out
    return full


ONE_SHOTS = {"bell": bell, "door-open": door_open, "door-shut": door_shut, "gate-open": gate_open}
LOOPS = {
    "birds": birds,
    "wind": wind,
    "water": water,
    "leaves": leaves,
    "freewheel": freewheel,
    "tyre-grass": lambda: tyre_loop("grass"),
    "tyre-cobble": lambda: tyre_loop("cobble"),
    "tyre-dirt": lambda: tyre_loop("dirt"),
    "tyre-wood": lambda: tyre_loop("wood"),
}
STEPS = {"grass": step_grass, "cobble": step_cobble, "dirt": step_dirt, "wood": step_wood}
## Loops with their own random numbers (made last, so the shared ones above never change).
OWN_LOOPS = {"river": river}


# Hearthfield's own sounds. Each draws from its own
# random numbers (seeded by its name, own_rng()), so they change no other file, and one remade
# alone with --only comes out the same as in a full run.
jrng = np.random.default_rng(1217)


def own_rng(name: str) -> None:
    """Starts the Hearthfield sounds' random numbers afresh for the sound `name`: their own and the shared
    one (the porch's creak() draws from that; the Hearthfield sounds are made last, so no other file moves)."""
    global jrng, rng
    jrng = np.random.default_rng([1217, sum(ord(c) for c in name)])
    rng = np.random.default_rng([1217, 7, sum(ord(c) for c in name)])


def jnoise(length: int) -> Signal:
    return jrng.standard_normal(length)


def train_horn() -> Signal:
    """A far train horn: a two-note chord of detuned saw waves, swelling in, held, a second short
    blast, all softened by distance (high end rolled off, a little echo)."""
    n = seconds(4.2)
    t = times(n)
    out = np.zeros(n)
    for start, length in ((0.0, 2.2), (2.6, 1.2)):
        m = seconds(length)
        tt = times(m)
        swell = np.clip(tt / 0.35, 0.0, 1.0) * np.clip((length - tt) / 0.4, 0.0, 1.0)
        chord = np.zeros(m)
        for f in (277.0, 349.0, 415.0):
            for detune in (-0.6, 0.6):
                chord += ((tt * (f + detune)) % 1.0) - 0.5
        place(out, chord * swell, seconds(start))
    out = band(out, 120, 1800)
    echo = np.roll(out, seconds(0.32)) * 0.25
    return out + echo


def crossing_bell() -> Signal:
    """The crossing's bell: a steady ding-ding, a struck small bell (partials as bell()'s, lower)."""
    n = seconds(3.0)
    out = np.zeros(n)
    strike = 0.0
    while strike < 2.8:
        m = n - seconds(strike)
        partials = sum(a * ring(m, 1180 * k, 0.28 / k ** 0.5) for a, k in ((1.0, 1.0), (0.45, 2.76), (0.2, 5.4)))
        out[seconds(strike):] += partials
        strike += 0.42
    return out


def tower_chime() -> Signal:
    """The clock tower's hour: four soft bell notes, falling then rising (a tune made for the game), each ringing on."""
    n = seconds(6.0)
    out = np.zeros(n)
    for i, f in enumerate((659.0, 523.0, 587.0, 392.0)):
        at = seconds(i * 1.0)
        m = n - at
        note = sum(a * ring(m, f * k, 2.2 / k) for a, k in ((1.0, 1.0), (0.35, 2.0), (0.22, 2.76), (0.1, 4.1)))
        out[at:] += note * envelope(m, 0.004, 3.0)
    return out


def market() -> Signal:
    """A market murmur: shaped pink noise with soft voice-like formant blips (no words) and the odd
    laugh-like run, a loop."""
    n = seconds(10.0)
    t = times(n)
    bed = tilt(band(jnoise(n), 150, 3000), -3.0) * (0.8 + 0.2 * np.sin(2 * np.pi * 2 * t / 10.0))
    out = 0.5 * bed
    for _ in range(70):
        m = seconds(jrng.uniform(0.12, 0.35))
        f0 = jrng.uniform(140, 260)
        tt = times(m)
        pitch = f0 * (1 + 0.15 * np.sin(2 * np.pi * jrng.uniform(2, 5) * tt))
        voice = ((np.cumsum(pitch) / RATE) % 1.0) - 0.5
        vowel = band(voice, jrng.uniform(400, 700), jrng.uniform(900, 1600))
        place(out, jrng.uniform(0.2, 0.5) * vowel * np.sin(np.pi * tt / (m / RATE)) ** 2, int(jrng.integers(n)))
    return out


def porch() -> Signal:
    """The porch: a slow swing creak back and forth, and now and then a few wind chimes on a
    pentatonic scale, a loop."""
    n = seconds(12.0)
    out = np.zeros(n)
    for k in range(4):
        c = creak(0.9, 180 + 20 * (k % 2), 260 + 20 * (k % 2), 0.1)
        place(out, 0.35 * c, seconds(k * 3.0))
    scale = (784.0, 880.0, 988.0, 1175.0, 1319.0)
    for _ in range(9):
        f = scale[int(jrng.integers(len(scale)))]
        m = seconds(2.0)
        chime = sum(a * ring(m, f * k, 1.2 / k) for a, k in ((1.0, 1.0), (0.3, 2.76)))
        place(out, jrng.uniform(0.25, 0.5) * chime, int(jrng.integers(n)))
    return out


def peepers() -> Signal:
    """Spring peepers at the lake in the evening: high rising chirps in clusters, a loop."""
    n = seconds(8.0)
    out = 0.01 * band(jnoise(n), 1500, 5000)
    t = 0.1
    while t < 8.0:
        cluster = int(jrng.integers(3, 8))
        f0 = jrng.uniform(2600, 3200)
        for k in range(cluster):
            m = seconds(0.07)
            f = np.linspace(f0 * 0.92, f0 * 1.05, m)
            chirp = np.sin(2 * np.pi * np.cumsum(f) / RATE) * np.sin(np.pi * np.arange(m) / m) ** 2
            place(out, jrng.uniform(0.4, 1.0) * chirp, seconds(t + k * 0.28))
        t += jrng.uniform(0.6, 1.6)
    return out


def rain() -> Signal:
    """A steady shower: a soft wash that breathes, near drops pattering on stone and leaves, and now and then a fat one
    that plops in a puddle, a loop."""
    n = seconds(12.0)
    t = times(n)
    swell = 1.0 + 0.12 * np.sin(2 * np.pi * 2 * t / 12.0) + 0.08 * np.sin(2 * np.pi * 5 * t / 12.0 + 1.0)
    out = 0.3 * tilt(band(jnoise(n), 350, 9000), -2.2) * swell
    for _ in range(2600):
        m = seconds(0.05)
        freq = jrng.uniform(1100, 5200)
        tap = band(jnoise(m), freq * 0.6, freq * 1.5) * envelope(m, 0.0006, jrng.uniform(0.003, 0.01))
        place(out, jrng.uniform(0.1, 0.75) ** 1.5 * tap, int(jrng.integers(n)))
    for _ in range(60):
        m = seconds(0.09)
        tt = times(m)
        f0 = jrng.uniform(520, 1100)
        plop = np.sin(2 * np.pi * (f0 * tt + f0 * 4.0 * tt**2)) * envelope(m, 0.002, 0.018)
        place(out, jrng.uniform(0.15, 0.5) * plop, int(jrng.integers(n)))
    return out


def snow() -> Signal:
    """Falling snow: the hush of cold air, slow and high, with a faint glint of ice in it, a loop."""
    n = seconds(12.0)
    t = times(n)
    out = tilt(band(jnoise(n), 250, 2600), -4.0) * (0.75 + 0.25 * np.sin(2 * np.pi * t / 12.0))
    out += 0.12 * band(jnoise(n), 4500, 9000) * (0.6 + 0.4 * np.sin(2 * np.pi * 3 * t / 12.0 + 2.0))
    out /= np.max(np.abs(out))
    for _ in range(16):
        m = seconds(0.6)
        f = jrng.uniform(3200, 5200)
        place(out, jrng.uniform(0.03, 0.08) * ring(m, f, 0.12), int(jrng.integers(n)))
    return out


def step_wet() -> Signal:
    """A thin slap and the little drops that follow it, to mix with a footstep."""
    n = seconds(0.18)
    out = band(jnoise(n), 450, 5200) * envelope(n, 0.006, 0.023)
    m = seconds(0.045)
    t = times(m)
    for _ in range(12):
        freq = jrng.uniform(650, 2600)
        drop = np.sin(2 * np.pi * freq * (t + 7 * t**2)) * envelope(m, 0.001, 0.007)
        place(out, jrng.uniform(0.08, 0.28) * drop, seconds(jrng.uniform(0.01, 0.11)))
    return out


def step_snow() -> Signal:
    """A soft squeeze as the snow packs down, with a few grains breaking."""
    n = seconds(0.21)
    press = band(jnoise(n), 160, 1500) * envelope(n, 0.018, 0.041)
    grains = band(jnoise(n) * (jrng.random(n) > 0.94), 1000, 3600) * envelope(n, 0.042, 0.037)
    return press + 0.7 * grains


HEARTH_ONE_SHOTS = {"train-horn": train_horn, "crossing-bell": crossing_bell, "tower-chime": tower_chime,
                    "step-wet": step_wet, "step-snow": step_snow}
HEARTH_LOOPS = {"market": market, "porch": porch, "peepers": peepers, "rain": rain, "snow": snow}


def write_ogg(signal: Signal, path: pathlib.Path) -> None:
    pcm = (np.clip(signal, -1.0, 1.0) * 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        wav = pathlib.Path(tmp) / "sound.wav"
        with wave.open(str(wav), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(RATE)
            out.writeframes(pcm.tobytes())
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "libvorbis", "-q:a", "3", "-fflags", "+bitexact", str(path)],
            check=True,
            timeout=60,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=pathlib.Path("assets/story/audio"), type=pathlib.Path)
    parser.add_argument("--only", default="", help="write only these files (comma-separated names)")
    parsed = parser.parse_args()
    out = parsed.out
    out.mkdir(parents=True, exist_ok=True)
    if parsed.only:
        wanted = set(parsed.only.split(","))
        for name, make in HEARTH_ONE_SHOTS.items():
            if name in wanted:
                own_rng(name)
                write_ogg(normal(fade_ends(make())), out / f"{name}.ogg")
        for name, make in HEARTH_LOOPS.items():
            if name in wanted:
                own_rng(name)
                write_ogg(normal(make()), out / f"{name}.ogg")
        return
    for name, make in ONE_SHOTS.items():
        write_ogg(normal(fade_ends(make())), out / f"{name}.ogg")
    for name, make in LOOPS.items():
        write_ogg(normal(make()), out / f"{name}.ogg")
    for name, make in STEPS.items():
        for i in range(1, 5):
            write_ogg(normal(fade_ends(make(), 0.001)), out / f"step-{name}-{i}.ogg")
    for name, make in OWN_LOOPS.items():
        write_ogg(normal(make()), out / f"{name}.ogg")
    for name, make in HEARTH_ONE_SHOTS.items():
        own_rng(name)
        write_ogg(normal(fade_ends(make())), out / f"{name}.ogg")
    for name, make in HEARTH_LOOPS.items():
        own_rng(name)
        write_ogg(normal(make()), out / f"{name}.ogg")


if __name__ == "__main__":
    main()
