"""Makes the game's music, jingles and fight sounds (assets/audio/game/*.ogg) from scratch: every tune
is written here as notes, every instrument and drum is shaped from sine waves and noise with numpy,
no recordings, so every file is self-made (assets/audio/game/SOURCES.md).

Run (from the repo root):   python3 scripts/game/sound/make_music.py [--out assets/audio/game] [--only town]
Check the files (numbers):  python3 scripts/game/sound/make_music.py --check [--out assets/audio/game]
Needs numpy and ffmpeg (with libvorbis). The same seed makes the same sound every run; ffmpeg's
encoder may still change a few bytes between versions.

Loops are rendered round a circle: a note that rings past the end carries on at the start, and the
reverb is a circular convolution, so the last sample leads into the first with no click. The check
decodes each loop and proves it: the jump at the join is no bigger than an ordinary step inside it.
Loudness: every loop and jingle is set to the same RMS (MUSIC_RMS), the fight sounds to one peak
(SFX_PEAK); nothing reaches full scale (CEILING).
"""

from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys
import tempfile
import wave
import zlib
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

RATE = 32000
SEED = 1214
## Loudness of every music file (RMS, linear: about -20 dBFS) and the peak of every fight sound.
MUSIC_RMS = 0.1
SFX_PEAK = 0.5
## Nothing may go past this (about -1 dBFS): a soft limiter rounds off what would.
CEILING = 0.89
## Vorbis quality (0..10): 3 keeps every file small and soft music clean.
QUALITY = "3"
## All the game's audio together stays under this.
BUDGET_BYTES = 12 * 1024 * 1024

Signal = np.ndarray
rng = np.random.default_rng(SEED)


def reseed(name: str) -> None:
    """Each file draws its own noise, so making one file alone (--only) sounds the same as in a full run."""
    global rng
    rng = np.random.default_rng([SEED, zlib.crc32(name.encode())])


def seconds(n: float) -> int:
    return int(round(n * RATE))


def times(length: int) -> Signal:
    return np.arange(length) / RATE


def noise(length: int) -> Signal:
    return rng.standard_normal(length)


def band(signal: Signal, low: float, high: float) -> Signal:
    """Keeps low..high Hz with soft edges. Works round a circle, so a loop stays a loop."""
    spectrum = np.fft.rfft(signal)
    freq = np.fft.rfftfreq(signal.size, 1.0 / RATE)
    lo = np.clip((freq - low * 0.8) / max(low * 0.4, 1.0), 0.0, 1.0) if low > 0 else 1.0
    hi = np.clip((high * 1.2 - freq) / (high * 0.4), 0.0, 1.0)
    return np.fft.irfft(spectrum * lo * hi, signal.size)


# Notes ------------------------------------------------------------------------------------------

NOTE_STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name: str) -> int:
    """'C4' is 60; '#' and 'b' after the letter raise and lower."""
    step = NOTE_STEPS[name[0]]
    rest = name[1:]
    while rest and rest[0] in "#b":
        step += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + step


def hz(note: int) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


CHORD_SHAPES = {"": [0, 4, 7], "m": [0, 3, 7], "7": [0, 4, 7, 10], "m7": [0, 3, 7, 10], "maj7": [0, 4, 7, 11],
                "sus": [0, 5, 7], "dim": [0, 3, 6]}


def chord(name: str) -> list[int]:
    """'Am' -> its notes as MIDI numbers, root in octave 3 ('F#m', 'Bb7', 'Cmaj7')."""
    root_len = 2 if len(name) > 1 and name[1] in "#b" else 1
    root = midi(name[:root_len] + "3")
    return [root + step for step in CHORD_SHAPES[name[root_len:]]]


@dataclass
class Note:
    at: float  # beats from the start
    length: float  # beats
    pitch: int  # MIDI; -1 is a rest


def melody(text: str, start: float = 0.0) -> list[Note]:
    """'E5/1 G5/0.5 -/0.5 | ...': note/beats, '-' a rest, '|' only marks bars for the reader."""
    out: list[Note] = []
    at = start
    for token in text.split():
        if token == "|":
            continue
        name, length = token.split("/")
        beats = float(length)
        if name != "-":
            out.append(Note(at, beats, midi(name)))
        at += beats
    return out


def beats_of(text: str) -> float:
    return sum(float(t.split("/")[1]) for t in text.split() if t != "|")


# Instruments: each makes one note (mono) of `length` seconds; it may ring a little past it. ------


def adsr(n: int, length: float, attack: float, release: float, sustain: float = 1.0, decay: float = 0.1) -> Signal:
    t = times(n)
    rise = np.clip(t / max(attack, 1e-4), 0.0, 1.0)
    fall = sustain + (1 - sustain) * np.exp(-np.maximum(t - attack, 0.0) / decay)
    off = np.clip(1.0 - (t - length) / max(release, 1e-4), 0.0, 1.0)
    return rise * fall * off


def additive(freq: float, t: Signal, partials: list[tuple[float, float]], vibrato: Signal | float = 0.0) -> Signal:
    """Sum of sines at freq x ratio with the given amplitudes; harmonics past Nyquist are skipped."""
    phase = 2 * np.pi * freq * (t + np.cumsum(np.broadcast_to(vibrato, t.shape)) / RATE)
    out = np.zeros_like(t)
    for ratio, amp in partials:
        if freq * ratio < RATE * 0.45:
            out += amp * np.sin(phase * ratio)
    return out


def vibrato_curve(t: Signal, depth: float = 0.004, speed: float = 5.2, delay: float = 0.18) -> Signal:
    return depth * np.sin(2 * np.pi * speed * t) * np.clip((t - delay) / 0.25, 0.0, 1.0)


def flute(freq: float, length: float) -> Signal:
    n = seconds(length + 0.15)
    t = times(n)
    tone = additive(freq, t, [(1, 1.0), (2, 0.22), (3, 0.08), (4, 0.03)], vibrato_curve(t))
    breath = band(noise(n), freq * 1.5, min(freq * 6, 9000)) * 0.03
    return (tone + breath) * adsr(n, length, 0.04, 0.12, 0.85, 0.2)


def chip(freq: float, length: float) -> Signal:
    """A soft square lead (odd harmonics, gently rolled off): bright and toy-like."""
    n = seconds(length + 0.08)
    t = times(n)
    partials = [(k, 1.0 / k ** 1.4) for k in range(1, 14, 2)]
    return additive(freq, t, partials, vibrato_curve(t, 0.003)) * adsr(n, length * 0.92, 0.008, 0.06, 0.7, 0.15) * 0.55


def bell(freq: float, length: float) -> Signal:
    """Celesta-like: a clear tone with a faint high shimmer that dies first."""
    n = seconds(max(length, 0.3) + 1.2)
    t = times(n)
    body = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.9)
    shine = 0.35 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.35)
    ping = 0.15 * np.sin(2 * np.pi * freq * 4.07 * t) * np.exp(-t / 0.12)
    return (body + shine + ping) * np.clip(t / 0.003, 0, 1)


def marimba(freq: float, length: float) -> Signal:
    n = seconds(0.9)
    t = times(n)
    tone = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.35)
    tone += 0.25 * np.sin(2 * np.pi * freq * 3.93 * t) * np.exp(-t / 0.06)
    tone += 0.08 * np.sin(2 * np.pi * freq * 9.2 * t) * np.exp(-t / 0.02)
    return tone * np.clip(t / 0.002, 0, 1)


def pluck(freq: float, length: float) -> Signal:
    """A guitar-ish pluck: bright at first, higher harmonics die sooner."""
    n = seconds(min(length, 1.2) + 0.5)
    t = times(n)
    out = np.zeros(n)
    for k in range(1, 12):
        if freq * k < RATE * 0.45:
            out += (1.0 / k) * np.sin(2 * np.pi * freq * k * t) * np.exp(-t * (2.5 + k * 1.8))
    off = np.clip(1.0 - (t - min(length, 1.2)) / 0.1, 0.0, 1.0)
    return out * off * np.clip(t / 0.002, 0, 1)


def brass(freq: float, length: float) -> Signal:
    """A soft horn: the higher harmonics swell in a moment after the note starts."""
    n = seconds(length + 0.15)
    t = times(n)
    out = np.zeros(n)
    vib = vibrato_curve(t, 0.003, 5.0, 0.25)
    phase = 2 * np.pi * freq * (t + np.cumsum(vib) / RATE)
    for k in range(1, 10):
        if freq * k < RATE * 0.45:
            swell = np.clip(t / (0.03 + 0.012 * k), 0, 1)
            out += (1.0 / k ** 1.2) * np.sin(phase * k) * swell
    return out * adsr(n, length * 0.95, 0.03, 0.1, 0.8, 0.2) * 0.6


def strings(freq: float, length: float) -> Signal:
    """A soft string pad: three slightly detuned voices, slow in and out."""
    n = seconds(length + 0.5)
    t = times(n)
    out = np.zeros(n)
    for cents in (-7.0, 0.0, 7.0):
        f = freq * 2 ** (cents / 1200)
        out += additive(f, t, [(k, 1.0 / k ** 1.6) for k in range(1, 9)], vibrato_curve(t, 0.002, 4.5, 0.3))
    return out * adsr(n, length, 0.25, 0.45, 1.0, 1.0) / 3


def organ_pad(freq: float, length: float) -> Signal:
    n = seconds(length + 0.4)
    t = times(n)
    tone = additive(freq, t, [(1, 1.0), (2, 0.5), (3, 0.2), (4, 0.1)], vibrato_curve(t, 0.0015, 4.0, 0.2))
    return tone * adsr(n, length, 0.15, 0.35, 1.0, 1.0)


def bass(freq: float, length: float) -> Signal:
    """A round plucked bass: a triangle-like tone with a quick fall to a steady hum."""
    n = seconds(length + 0.06)
    t = times(n)
    tone = additive(freq, t, [(1, 1.0), (2, 0.3), (3, 0.11), (5, 0.04)])
    return tone * adsr(n, length * 0.9, 0.006, 0.05, 0.55, 0.18)


def anvil(freq: float, length: float) -> Signal:
    """A small anvil-like bell: a ringing strike with metal's uneven overtones, the high ones gone first."""
    n = seconds(1.0)
    t = times(n)
    out = np.zeros(n)
    for ratio, amp, fall in [(1.0, 1.0, 0.5), (2.76, 0.55, 0.22), (5.4, 0.3, 0.09), (8.93, 0.15, 0.04)]:
        if freq * ratio < RATE * 0.45:
            out += amp * np.sin(2 * np.pi * freq * ratio * t) * np.exp(-t / fall)
    strike = band(noise(n), 2500, 8000) * np.exp(-t / 0.006) * 0.2
    return (out + strike) * np.clip(t / 0.001, 0, 1) * 0.7


def twang(freq: float, length: float) -> Signal:
    """A bright twangy pluck (banjo-ish): it starts a touch flat and slides up, bright, quick to fade."""
    n = seconds(min(length, 0.9) + 0.3)
    t = times(n)
    slide = 2 ** (-0.6 / 12 * np.exp(-t / 0.035))
    phase = 2 * np.pi * freq * np.cumsum(slide) / RATE
    out = np.zeros(n)
    for k in range(1, 14):
        if freq * k < RATE * 0.45:
            out += (1.0 / k ** 0.8) * np.sin(phase * k) * np.exp(-t * (4.0 + k * 2.6))
    off = np.clip(1.0 - (t - min(length, 0.9)) / 0.08, 0.0, 1.0)
    return out * off * np.clip(t / 0.001, 0, 1) * 0.6


def kalimba(freq: float, length: float) -> Signal:
    """A soft wooden thumb-piano note: round, with a short woody knock above it."""
    n = seconds(1.1)
    t = times(n)
    tone = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.55)
    tone += 0.2 * np.sin(2 * np.pi * freq * 5.95 * t) * np.exp(-t / 0.03)
    tone += 0.12 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.2)
    return tone * np.clip(t / 0.002, 0, 1)


INSTRUMENTS: dict[str, Callable[[float, float], Signal]] = {
    "flute": flute, "chip": chip, "bell": bell, "marimba": marimba, "pluck": pluck, "brass": brass,
    "strings": strings, "organ": organ_pad, "bass": bass, "anvil": anvil, "twang": twang, "kalimba": kalimba,
}


# Drums -----------------------------------------------------------------------------------------


def kick() -> Signal:
    n = seconds(0.35)
    t = times(n)
    sweep = 45 + 75 * np.exp(-t / 0.03)
    body = np.sin(2 * np.pi * np.cumsum(sweep) / RATE) * np.exp(-t / 0.12)
    click = band(noise(n), 1500, 5000) * np.exp(-t / 0.004) * 0.15
    return body + click


def snare() -> Signal:
    n = seconds(0.25)
    t = times(n)
    rattle = band(noise(n), 1200, 7000) * np.exp(-t / 0.07)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t / 0.04)
    return 0.55 * rattle + 0.5 * tone


def hat() -> Signal:
    n = seconds(0.08)
    t = times(n)
    return band(noise(n), 7000, 12000) * np.exp(-t / 0.018) * 0.6


def shaker() -> Signal:
    n = seconds(0.1)
    t = times(n)
    return band(noise(n), 3500, 10000) * np.clip(t / 0.015, 0, 1) * np.exp(-t / 0.035) * 0.45


def tom(freq: float) -> Signal:
    n = seconds(0.35)
    t = times(n)
    sweep = freq * (1 + 0.5 * np.exp(-t / 0.04))
    return np.sin(2 * np.pi * np.cumsum(sweep) / RATE) * np.exp(-t / 0.15)


def drip() -> Signal:
    """A drop into water: a quick rising bloop."""
    n = seconds(0.12)
    t = times(n)
    return sweep_tone(n, 700, 1900) * np.clip(t / 0.002, 0, 1) * np.exp(-t / 0.03) * 0.5


def clang() -> Signal:
    """A hammer on the anvil, as a drum."""
    return anvil(hz(midi("F6")), 0.2) * 0.8


DRUM_SOUNDS: dict[str, Callable[[], Signal]] = {"k": kick, "s": snare, "h": hat, "x": shaker,
                                                "t": lambda: tom(140), "T": lambda: tom(95), "w": drip, "a": clang}

## One bar of drums per style, in 16ths: each line is a drum and its hits ('.' is silence, a digit
## the loudness 1..9). None plays nothing.
DRUM_STYLES: dict[str, dict[str, str] | None] = {
    "none": None,
    "soft": {"k": "6.......5.......", "x": "..3...3...3...3.", "s": "....4.......4..."},
    "skip": {"k": "7.....5.7.......", "s": "....5.......5...", "h": "4.2.4.2.4.2.4.2."},
    "march": {"k": "7.......7.......", "s": "....6.3.....6.33", "h": "3.3.3.3.3.3.3.3."},
    "drive": {"k": "8.....6.8.4.....", "s": "....7.......7..3", "h": "5353535353535353"},
    "big": {"k": "9.....7.9...7...", "s": "....8.......8.44", "h": "5.3.5.3.5.3.5.3.", "T": "..............5."},
    "sneak": {"k": "6.....4.........", "x": "3.3.3.3.3.3.3.3.", "t": "..........4....."},
    "slow": {"k": "5...............", "x": "....2.......2..."},
    # The other towns' own: a hammer on the anvil, water dripping, a train's pulse.
    "forge": {"k": "7.......6.......", "s": "....5.......5...", "a": "..4.......4....3"},
    "flow": {"k": "5.......4.......", "x": "3.2.3.2.3.2.3.2.", "w": "......3.....4.2."},
    "train": {"k": "8.......8.......", "s": "3.4.3.6.3.4.3.6.", "h": "..3...3...3...3."},
}


# Arrangement -----------------------------------------------------------------------------------


@dataclass
class Part:
    """One instrument's notes and where it sits in the mix."""
    instrument: str
    notes: list[Note]
    gain: float = 1.0
    pan: float = 0.0  # -1 left .. 1 right
    reverb: float = 0.25


@dataclass
class Section:
    """A run of bars with their chords and tune, and how the band plays them."""
    chords: list[str]  # one per bar (a bar with two chords: "Am D")
    tune: str
    lead: str = "flute"
    bass: str = "roots"  # roots, halves, eighths, bounce, walk, none
    pad: str = "strings"  # an instrument or "none"
    arp: str = "none"  # an instrument or "none"
    drums: str = "soft"
    counter: str = "none"  # an instrument doubling the tune an octave down, or "none"
    lead_gain: float = 1.0


@dataclass
class Song:
    name: str
    tempo: float  # quarter notes a minute
    sections: list[Section]
    loop: bool = True
    beats_per_bar: int = 4
    fade_tail: float = 0.0  # jingles: seconds of ringing kept after the last bar
    reverb_time: float = 1.4
    swing: float = 0.0
    parts_extra: list[Part] = field(default_factory=list)


def chords_by_beat(section: Section, beats_per_bar: int) -> list[tuple[float, float, list[int]]]:
    """(start beat, beats, notes) for each chord of a section, from 0."""
    out = []
    for bar, text in enumerate(section.chords):
        names = text.split()
        each = beats_per_bar / len(names)
        for i, name in enumerate(names):
            out.append((bar * beats_per_bar + i * each, each, chord(name)))
    return out


def bass_notes(section: Section, start: float, bpb: int) -> list[Note]:
    out: list[Note] = []
    for at, beats, notes in chords_by_beat(section, bpb):
        root = notes[0] - 12 if notes[0] >= midi("E3") else notes[0]
        fifth = root + 7
        at += start
        style = section.bass
        if style == "roots":
            out.append(Note(at, beats * 0.9, root))
        elif style == "halves":
            half = beats / 2
            out += [Note(at, half * 0.9, root), Note(at + half, half * 0.9, fifth if half >= 1 else root)]
        elif style == "eighths":
            steps = int(beats * 2)
            out += [Note(at + i * 0.5, 0.4, root + (12 if i % 4 == 3 else 0)) for i in range(steps)]
        elif style == "bounce":
            pattern = [root, fifth, root + 12, fifth]
            steps = int(beats)
            out += [Note(at + i, 0.6, pattern[i % 4]) for i in range(steps)]
        elif style == "walk":
            third = root + (notes[1] - notes[0])
            pattern = [root, third, fifth, third]
            steps = int(beats)
            out += [Note(at + i, 0.45, pattern[i % 4]) for i in range(steps)]
    return out


def pad_notes(section: Section, start: float, bpb: int) -> list[Note]:
    out: list[Note] = []
    for at, beats, notes in chords_by_beat(section, bpb):
        for p in notes[:3]:
            out.append(Note(start + at, beats, p + 12))
    return out


def arp_notes(section: Section, start: float, bpb: int) -> list[Note]:
    out: list[Note] = []
    for at, beats, notes in chords_by_beat(section, bpb):
        up = [notes[0] + 12, notes[1] + 12, notes[2] + 12, notes[0] + 24]
        steps = int(beats * 2)
        out += [Note(start + at + i * 0.5, 0.45, up[[0, 1, 2, 3, 2, 1][i % 6]]) for i in range(steps)]
    return out


def place(into: Signal, sound: Signal, at: int, loop: bool) -> None:
    """Adds `sound` into `into` at sample `at`; a loop wraps round the end, a jingle is cut."""
    if loop:
        idx = (at + np.arange(sound.size)) % into.size
        np.add.at(into, idx, sound)
    else:
        end = min(into.size, at + sound.size)
        if end > at:
            into[at:end] += sound[:end - at]


def render_part(part: Part, length: int, spb: float, loop: bool, swing: float) -> Signal:
    out = np.zeros(length)
    make = INSTRUMENTS[part.instrument]
    cache: dict[tuple[int, float], Signal] = {}
    for note in part.notes:
        key = (note.pitch, round(note.length, 3))
        if key not in cache:
            cache[key] = make(hz(note.pitch), note.length * spb / RATE)
        beat = note.at
        if swing and (beat * 2) % 2 == 1:
            beat += swing * 0.5
        place(out, cache[key] * part.gain, int(round(beat * spb)), loop)
    return out


def render_drums(song: Song, length: int, spb: float) -> Signal:
    out = np.zeros(length)
    sounds = {k: make() for k, make in DRUM_SOUNDS.items()}
    bar_start = 0.0
    for section in song.sections:
        style = DRUM_STYLES[section.drums]
        bars = len(section.chords)
        if style is not None:
            for bar in range(bars):
                for drum, hits in style.items():
                    for i, ch in enumerate(hits):
                        if ch == ".":
                            continue
                        beat = bar_start + bar * song.beats_per_bar + i * song.beats_per_bar / 16
                        out_at = int(round(beat * spb))
                        jitter = 1.0 + rng.uniform(-0.08, 0.08)
                        place(out, sounds[drum] * (int(ch) / 9) * jitter, out_at, song.loop)
        bar_start += bars * song.beats_per_bar
    return out


def reverb_tail(seconds_long: float) -> tuple[Signal, Signal]:
    """A soft room: decaying noise, a little darker as it fades; one per ear."""
    n = seconds(seconds_long)
    t = times(n)
    tails = []
    for _ in range(2):
        tail = band(noise(n), 200, 6000) * np.exp(-t / (seconds_long / 6.0))
        tail[: seconds(0.012)] = 0.0
        tails.append(tail / np.sqrt(np.sum(tail ** 2)))
    return tails[0], tails[1]


def convolve(signal: Signal, tail: Signal, loop: bool) -> Signal:
    if loop:
        padded = np.zeros(signal.size)
        padded[: min(tail.size, signal.size)] = tail[: signal.size]
        return np.fft.irfft(np.fft.rfft(signal) * np.fft.rfft(padded), signal.size)
    size = signal.size + tail.size
    return np.fft.irfft(np.fft.rfft(signal, size) * np.fft.rfft(tail, size), size)[: signal.size]


def song_parts(song: Song) -> list[Part]:
    parts: dict[str, list[Note]] = {}
    gains: dict[str, float] = {}
    start = 0.0
    bpb = song.beats_per_bar

    def add(key: str, notes: list[Note], gain: float) -> None:
        parts.setdefault(key, []).extend(notes)
        gains[key] = gain

    for s in song.sections:
        tune = melody(s.tune, start)
        bars = len(s.chords)
        if abs(beats_of(s.tune) - bars * bpb) > 1e-6:
            raise ValueError(f"{song.name}: a tune has {beats_of(s.tune)} beats for {bars} bars")
        add("lead:" + s.lead, [Note(n.at, n.length, n.pitch) for n in tune], 0.9 * s.lead_gain)
        if s.counter != "none":
            add("counter:" + s.counter, [Note(n.at, n.length, n.pitch - 12) for n in tune], 0.35)
        if s.bass != "none":
            add("bass", bass_notes(s, start, bpb), 0.75)
        if s.pad != "none":
            add("pad:" + s.pad, pad_notes(s, start, bpb), 0.22)
        if s.arp != "none":
            add("arp:" + s.arp, arp_notes(s, start, bpb), 0.28)
        start += bars * bpb
    out = []
    for key, notes in parts.items():
        role, _, instrument = key.partition(":")
        instrument = instrument or "bass"
        pan = {"lead": 0.05, "counter": -0.35, "bass": 0.0, "pad": 0.0, "arp": 0.4}[role]
        wet = {"lead": 0.3, "counter": 0.3, "bass": 0.08, "pad": 0.45, "arp": 0.35}[role]
        out.append(Part(instrument, notes, gains[key], pan, wet))
    return out + song.parts_extra


def soft_limit(signal: Signal) -> Signal:
    """Leaves everything under 0.7 alone and rounds what is above towards CEILING."""
    knee = 0.7
    over = np.abs(signal) > knee
    out = signal.copy()
    room = CEILING - knee
    out[over] = np.sign(signal[over]) * (knee + room * np.tanh((np.abs(signal[over]) - knee) / room))
    return out


def render_song(song: Song) -> Signal:
    spb = RATE * 60.0 / song.tempo  # samples a beat
    beats = sum(len(s.chords) for s in song.sections) * song.beats_per_bar
    length = int(round(beats * spb)) + (0 if song.loop else seconds(song.fade_tail))
    left = np.zeros(length)
    right = np.zeros(length)
    wet = np.zeros(length)
    for part in song_parts(song):
        mono = render_part(part, length, spb, song.loop, song.swing)
        left += mono * np.sqrt((1 - part.pan) / 2)
        right += mono * np.sqrt((1 + part.pan) / 2)
        wet += mono * part.reverb
    drums = render_drums(song, length, spb)
    left += drums * 0.5
    right += drums * 0.5
    wet += drums * 0.1
    tail_l, tail_r = reverb_tail(song.reverb_time)
    left += convolve(wet, tail_l, song.loop) * 0.9
    right += convolve(wet, tail_r, song.loop) * 0.9
    stereo = np.stack([left, right], axis=1)
    if not song.loop:
        fade = seconds(min(0.6, song.fade_tail))
        stereo[-fade:] *= np.linspace(1, 0, fade)[:, None]
        stereo[: seconds(0.004)] *= np.linspace(0, 1, seconds(0.004))[:, None]
    stereo *= MUSIC_RMS / np.sqrt(np.mean(stereo ** 2))
    return soft_limit(stereo)


# The tunes. All written for this game; chords are one per bar unless a bar names two. -------------

TOWN_A = ("B4/1 D5/1 G5/1.5 F#5/0.5 | E5/1 G5/1 B4/2 | C5/1 E5/1 G5/1 E5/1 | D5/3 -/1 | "
          "B4/1 D5/1 G5/1.5 A5/0.5 | B5/1 A5/1 G5/1 E5/1 | C5/1 E5/1 D5/1 F#5/1 | G5/3 -/1")
TOWN_B = ("E5/1.5 D5/0.5 C5/1 E5/1 | F#5/1.5 E5/0.5 D5/2 | D5/1 F#5/1 B5/1.5 A5/0.5 | G5/1 E5/1 B4/2 | "
          "E5/1 G5/1 C6/1.5 B5/0.5 | A5/1 F#5/1 D5/2 | G5/1 B5/1 E5/1 G5/1 | F#5/2 A5/1 F#5/1")
TOWN_CH_A = ["G", "Em", "C", "D", "G", "Em", "Am D", "G"]
TOWN_CH_B = ["C", "D", "Bm", "Em", "C", "D", "Em", "D7"]

TITLE_A = ("A4/1 C5/1 F5/2 | E5/1 D5/1 C5/2 | D5/1 F5/1 A5/1.5 G5/0.5 | F5/2 D5/2 | "
           "C5/1 A4/1 F5/1.5 G5/0.5 | A5/1 G5/1 E5/2 | D5/1 F5/1 Bb5/1 A5/1 | G5/4")
TITLE_B = ("D5/1 F5/1 Bb5/2 | C6/1.5 Bb5/0.5 G5/2 | A5/1 G5/1 E5/1 C5/1 | D5/2 F5/2 | "
           "G5/1 Bb5/1 D6/1.5 C6/0.5 | Bb5/1 A5/1 G5/2 | A5/1 C6/1 F5/1 A5/1 | G5/2 E5/1 C5/1")
TITLE_CH_A = ["F", "C", "Dm", "Bb", "F", "C", "Bb", "C"]
TITLE_CH_B = ["Bb", "C", "Am", "Dm", "Gm", "C", "F", "C7"]

WILD_A = ("F#5/0.5 A5/0.5 D6/1 A5/1 F#5/1 | E5/0.5 F#5/0.5 E5/1 C#5/2 | D5/0.5 F#5/0.5 B5/1 A5/1 F#5/1 | "
          "G5/1.5 F#5/0.5 E5/2 | F#5/0.5 A5/0.5 D6/1 E6/1 F#6/1 | E6/1 C#6/1 A5/2 | B5/1 G5/1 E5/1 G5/1 | A5/3 -/1")
WILD_B = ("B5/1.5 A5/0.5 G5/1 B5/1 | A5/1.5 G5/0.5 F#5/1 E5/1 | C#5/1 F#5/1 A5/1 C#6/1 | B5/3 -/1 | "
          "B5/1 D6/1 G5/1 B5/1 | A5/1 C#6/1 E5/1 A5/1 | F#5/1 A5/1 B5/1 C#6/1 | D6/1 C#6/1 B5/1 A5/1")
WILD_CH_A = ["D", "A", "Bm", "G", "D", "A", "G", "A"]
WILD_CH_B = ["G", "A", "F#m", "Bm", "G", "A", "Bm", "A"]

FIGHT_A = ("E5/0.5 G5/0.5 B5/1 A5/0.5 G5/0.5 F#5/1 | G5/0.5 E5/0.5 C5/1 E5/2 | "
           "F#5/0.5 A5/0.5 D6/1 C6/0.5 B5/0.5 A5/1 | B5/3 -/1 | E5/0.5 G5/0.5 B5/1 E6/1 D6/1 | "
           "C6/1 B5/0.5 A5/0.5 G5/2 | A5/1 F#5/1 D5/1 F#5/1 | D#5/2 F#5/1 B5/1")
FIGHT_B = ("E6/1 D6/1 C6/1 G5/1 | F#5/1 A5/1 D6/2 | D6/1 B5/1 G5/1 B5/1 | E5/1 G5/1 B5/2 | "
           "G5/1 C6/1 E6/1.5 D6/0.5 | D6/1 A5/1 F#5/2 | D#5/1 F#5/1 A5/1 B5/1 | B5/1 A5/1 F#5/1 D#5/1")
FIGHT_CH_A = ["Em", "C", "D", "Em", "Em", "C", "D", "B7"]
FIGHT_CH_B = ["C", "D", "G", "Em", "C", "D", "B7", "B7"]

GYM_A = ("C5/1 Eb5/0.5 G5/1.5 C6/1 | Bb5/0.5 Ab5/0.5 G5/1 Eb5/2 | F5/1 Bb5/0.5 D6/1.5 C6/1 | C6/3 -/1 | "
         "G5/1 C6/0.5 Eb6/1.5 D6/1 | C6/0.5 Bb5/0.5 Ab5/1 C6/2 | Bb5/1 F5/1 D5/1 F5/1 | G5/2 B4/1 D5/1")
GYM_B = ("C6/1.5 Bb5/0.5 Ab5/1 Eb5/1 | D5/1 F5/1 Bb5/2 | G5/1 Bb5/1 Eb6/1.5 D6/0.5 | C6/2 G5/2 | "
         "Ab5/1 C6/1 Eb6/1 C6/1 | D6/1.5 C6/0.5 Bb5/2 | B5/1 D6/1 G5/1 B5/1 | D6/1 C6/1 B5/1 G5/1")
GYM_CH_A = ["Cm", "Ab", "Bb", "Cm", "Cm", "Ab", "Bb", "G"]
GYM_CH_B = ["Ab", "Bb", "Eb", "Cm", "Ab", "Bb", "G", "G"]

VILLAIN_A = ("D5/0.5 -/0.5 F5/0.5 -/0.5 A5/0.5 G#5/0.5 A5/1 | D5/0.5 -/0.5 F5/0.5 -/0.5 A5/1 -/1 | "
             "Bb5/0.5 A5/0.5 G5/0.5 F5/0.5 D5/1 F5/1 | E5/0.5 F5/0.5 E5/0.5 C#5/0.5 A4/2 | "
             "D5/0.5 -/0.5 F5/0.5 -/0.5 A5/0.5 C6/0.5 D6/1 | Bb5/1 G5/1 D5/2 | "
             "C#5/0.5 E5/0.5 G5/0.5 Bb5/0.5 A5/1 G5/1 | A5/2 -/2")
VILLAIN_B = ("G5/1 Bb5/1 D6/1 Bb5/1 | A5/1 F5/1 D5/2 | Bb5/0.5 A5/0.5 G5/0.5 F5/0.5 E5/1 D5/1 | C#5/2 E5/2 | "
             "D5/1 F5/1 Bb5/1.5 A5/0.5 | G5/1 Bb5/1 D5/2 | G#5/1 B5/1 E5/1 D5/1 | C#5/1 E5/1 G5/1 A5/1")
VILLAIN_CH_A = ["Dm", "Dm", "Bb", "A", "Dm", "Gm", "A", "A"]
VILLAIN_CH_B = ["Gm", "Dm", "Gm", "A", "Bb", "Gm", "E", "A7"]

ENDING_A = ("E5/1 G5/1 C6/2 | B5/1 A5/1 G5/2 | A5/1 C6/1 E6/1.5 D6/0.5 | C6/2 A5/2 | "
            "G5/1 E5/1 C5/1.5 D5/0.5 | E5/1 F5/1 A5/2 | G5/1 B5/1 D6/1 C6/1 | B5/2 D6/2")
ENDING_B = ("A5/1 C6/1 F6/2 | D6/1.5 C6/0.5 B5/2 | G5/1 B5/1 E6/1.5 D6/0.5 | C6/2 E5/2 | "
            "F5/1 A5/1 C6/1 F6/1 | E6/1 D6/1 B5/2 | C6/1 G5/1 E5/1 G5/1 | D5/2 G5/1 B5/1")
ENDING_CH_A = ["C", "G", "Am", "F", "C", "F", "G", "G"]
ENDING_CH_B = ["F", "G", "Em", "Am", "F", "G", "C", "G"]


# Cinder Hollow's forge: B flat, warm and steady, a little proud (and its wild march in G minor).
FORGE_A = ("F5/1 Bb5/1 D6/1.5 C6/0.5 | Bb5/1 F5/1 G5/2 | Eb5/1 G5/1 Bb5/1 C6/1 | D6/3 -/1 | "
           "G5/1 Bb5/1 C6/1.5 Bb5/0.5 | A5/1 F5/1 D5/2 | Eb5/1 G5/1 F5/1 A5/1 | Bb5/3 -/1")
FORGE_B = ("D6/1.5 C6/0.5 Bb5/1 G5/1 | C6/1.5 Bb5/0.5 A5/2 | Bb5/1 G5/1 Eb5/1 G5/1 | F5/3 -/1 | "
           "G5/1 A5/1 Bb5/1 D6/1 | C6/1 A5/1 F5/2 | Eb5/1 D5/1 C5/1 A4/1 | Bb4/3 -/1")
FORGE_W = ("G5/1 Bb5/0.5 A5/0.5 G5/1 D5/1 | Eb5/1 G5/1 C6/2 | Bb5/1 A5/0.5 G5/0.5 F5/1 D5/1 | F5/3 -/1 | "
           "G5/1 Bb5/0.5 C6/0.5 D6/1 Bb5/1 | C6/1 A5/1 F5/2 | Eb5/1 D5/1 C5/1 F#5/1 | G5/3 -/1")
FORGE_CH_A = ["Bb", "Gm", "Eb", "F", "Gm", "Dm", "Eb F", "Bb"]
FORGE_CH_B = ["Gm", "F", "Eb", "Bb", "Eb", "F", "Cm F", "Bb"]
FORGE_CH_W = ["Gm", "Cm", "Gm", "F", "Gm", "F", "Cm D", "Gm"]

# Shellport's river: D, light folk with a lilt, plucked and wooden, water dripping.
RIVER_A = ("A4/0.5 D5/0.5 F#5/1 A5/1 F#5/1 | G5/1 F#5/0.5 E5/0.5 D5/2 | B4/0.5 D5/0.5 G5/1 B5/1 A5/1 | A5/3 -/1 | "
           "A4/0.5 D5/0.5 F#5/1 A5/1 D6/1 | C#6/1 B5/0.5 A5/0.5 G5/2 | E5/1 G5/1 F#5/1 E5/1 | D5/3 -/1")
RIVER_B = ("F#5/1 G5/0.5 A5/0.5 B5/1 A5/1 | G5/1 E5/1 C#5/2 | D5/1 E5/0.5 F#5/0.5 G5/1 F#5/1 | E5/3 -/1 | "
           "F#5/1 G5/0.5 A5/0.5 B5/1 D6/1 | C#6/1 A5/1 E5/2 | G5/1 F#5/1 E5/1 C#5/1 | D5/2 A4/2")
RIVER_CH_A = ["D", "G D", "G", "A", "D", "A", "Em A", "D"]
RIVER_CH_B = ["D", "A", "G", "A", "D", "A", "Em A", "D"]

# Galecrest's thunder: A, bright and driving, a country twang over a train's pulse.
THUNDER_A = ("E5/0.5 E5/0.5 A5/1 C#6/1 A5/1 | B5/0.5 A5/0.5 F#5/1 E5/2 | D5/0.5 F#5/0.5 A5/1 B5/1 A5/1 | E5/3 -/1 | "
             "E5/0.5 E5/0.5 A5/1 C#6/1 E6/1 | D6/0.5 C#6/0.5 B5/1 A5/2 | F#5/1 A5/1 E5/1 G#5/1 | A5/3 -/1")
THUNDER_B = ("A5/1 A5/0.5 B5/0.5 C#6/1 A5/1 | D6/1 C#6/0.5 B5/0.5 A5/2 | F#5/1 F#5/0.5 G#5/0.5 A5/1 F#5/1 | E5/3 -/1 | "
             "A5/1 A5/0.5 B5/0.5 C#6/1 E6/1 | D6/1 B5/1 G#5/2 | A5/1 F#5/1 E5/1 B4/1 | A4/2 E5/2")
THUNDER_CH_A = ["A", "D", "D", "E", "A", "D", "D E", "A"]
THUNDER_CH_B = ["A", "D", "D", "E", "A", "E", "D E", "A"]


def place_songs() -> list[Song]:
    """The other towns' own loops: each town's tune, its wild area's (the same key, faster, another
    band) and its rooms' (slower and softer, no drums), so a town keeps one sound."""
    S = Section
    return [
        Song("forge", 100, [
            S(FORGE_CH_A, FORGE_A, lead="brass", bass="halves", pad="organ", arp="none", drums="forge"),
            S(FORGE_CH_B, FORGE_B, lead="bell", bass="roots", pad="strings", arp="anvil", drums="forge", counter="brass"),
            S(FORGE_CH_A, FORGE_A, lead="brass", bass="halves", pad="organ", arp="anvil", drums="forge"),
        ], reverb_time=1.6),
        Song("forge_wild", 112, [
            S(FORGE_CH_W, FORGE_W, lead="brass", bass="eighths", pad="strings", drums="march"),
            S(FORGE_CH_A, FORGE_A, lead="chip", bass="eighths", pad="organ", arp="anvil", drums="forge", counter="brass"),
            S(FORGE_CH_W, FORGE_W, lead="brass", bass="eighths", pad="strings", arp="pluck", drums="march"),
        ], reverb_time=1.4),
        Song("forge_room", 80, [
            S(FORGE_CH_A, FORGE_A, lead="bell", bass="roots", pad="organ", drums="none"),
            S(FORGE_CH_B, FORGE_B, lead="flute", bass="halves", pad="strings", arp="anvil", drums="slow"),
        ], reverb_time=1.8),
        Song("river", 104, [
            S(RIVER_CH_A, RIVER_A, lead="flute", bass="halves", pad="none", arp="pluck", drums="flow"),
            S(RIVER_CH_B, RIVER_B, lead="kalimba", bass="halves", pad="strings", arp="pluck", drums="flow", counter="flute"),
            S(RIVER_CH_A, RIVER_A, lead="pluck", bass="halves", pad="strings", arp="kalimba", drums="flow", lead_gain=1.2),
        ], swing=0.33, reverb_time=1.8),
        Song("river_wild", 120, [
            S(RIVER_CH_A, RIVER_A, lead="pluck", bass="eighths", pad="strings", arp="kalimba", drums="skip", lead_gain=1.2),
            S(RIVER_CH_B, RIVER_B, lead="flute", bass="bounce", pad="strings", arp="pluck", drums="flow"),
            S(RIVER_CH_A, RIVER_A, lead="flute", bass="eighths", pad="none", arp="kalimba", drums="skip", counter="pluck"),
        ], swing=0.25, reverb_time=1.5),
        Song("river_room", 80, [
            S(RIVER_CH_A, RIVER_A, lead="kalimba", bass="roots", pad="strings", drums="none"),
            S(RIVER_CH_B, RIVER_B, lead="flute", bass="halves", pad="strings", arp="pluck", drums="none"),
        ], swing=0.33, reverb_time=2.0),
        Song("thunder", 132, [
            S(THUNDER_CH_A, THUNDER_A, lead="twang", bass="bounce", pad="organ", drums="train", lead_gain=1.2),
            S(THUNDER_CH_A, THUNDER_A, lead="brass", bass="bounce", pad="organ", arp="twang", drums="train", counter="twang"),
            S(THUNDER_CH_B, THUNDER_B, lead="twang", bass="walk", pad="strings", arp="none", drums="drive", lead_gain=1.2),
            S(THUNDER_CH_A, THUNDER_A, lead="twang", bass="bounce", pad="organ", arp="twang", drums="train", lead_gain=1.2),
        ], reverb_time=1.0),
        Song("thunder_wild", 144, [
            S(THUNDER_CH_B, THUNDER_B, lead="chip", bass="eighths", pad="organ", drums="drive"),
            S(THUNDER_CH_A, THUNDER_A, lead="twang", bass="eighths", pad="strings", arp="twang", drums="train", lead_gain=1.2),
            S(THUNDER_CH_B, THUNDER_B, lead="brass", bass="eighths", pad="organ", arp="twang", drums="drive", counter="chip"),
            S(THUNDER_CH_A, THUNDER_A, lead="twang", bass="eighths", pad="strings", drums="train", lead_gain=1.2),
        ], reverb_time=1.0),
        Song("thunder_room", 84, [
            S(THUNDER_CH_A, THUNDER_A, lead="twang", bass="roots", pad="strings", drums="none", lead_gain=1.2),
            S(THUNDER_CH_B, THUNDER_B, lead="flute", bass="walk", pad="organ", arp="twang", drums="slow"),
        ], reverb_time=1.4),
    ]


def songs() -> list[Song]:
    S = Section
    return [
        Song("title", 88, [
            S(TITLE_CH_A, TITLE_A, lead="bell", bass="roots", pad="strings", drums="none"),
            S(TITLE_CH_B, TITLE_B, lead="flute", bass="halves", pad="strings", arp="pluck", drums="slow"),
            S(TITLE_CH_A, TITLE_A, lead="flute", bass="halves", pad="strings", arp="bell", drums="soft", counter="bell"),
        ], reverb_time=2.0),
        Song("town", 112, [
            S(TOWN_CH_A, TOWN_A, lead="flute", bass="bounce", pad="organ", arp="none", drums="skip"),
            S(TOWN_CH_A, TOWN_A, lead="marimba", bass="bounce", pad="organ", arp="pluck", drums="skip", counter="flute"),
            S(TOWN_CH_B, TOWN_B, lead="chip", bass="walk", pad="strings", arp="none", drums="soft", lead_gain=0.9),
            S(TOWN_CH_A, TOWN_A, lead="flute", bass="bounce", pad="organ", arp="marimba", drums="skip"),
        ], swing=0.25),
        Song("wild", 120, [
            S(WILD_CH_A, WILD_A, lead="chip", bass="eighths", pad="strings", arp="none", drums="march"),
            S(WILD_CH_A, WILD_A, lead="flute", bass="eighths", pad="strings", arp="pluck", drums="march", counter="marimba"),
            S(WILD_CH_B, WILD_B, lead="brass", bass="halves", pad="strings", arp="pluck", drums="soft"),
            S(WILD_CH_A, WILD_A, lead="chip", bass="eighths", pad="strings", arp="marimba", drums="march"),
        ]),
        Song("fight", 144, [
            S(FIGHT_CH_A, FIGHT_A, lead="chip", bass="eighths", pad="organ", drums="drive"),
            S(FIGHT_CH_A, FIGHT_A, lead="brass", bass="eighths", pad="strings", arp="pluck", drums="drive", counter="chip"),
            S(FIGHT_CH_B, FIGHT_B, lead="flute", bass="bounce", pad="strings", arp="marimba", drums="skip"),
            S(FIGHT_CH_A, FIGHT_A, lead="chip", bass="eighths", pad="organ", arp="pluck", drums="drive"),
        ], reverb_time=1.0),
        Song("gym", 152, [
            S(GYM_CH_A, GYM_A, lead="brass", bass="eighths", pad="strings", drums="big"),
            S(GYM_CH_A, GYM_A, lead="chip", bass="eighths", pad="organ", arp="pluck", drums="big", counter="brass"),
            S(GYM_CH_B, GYM_B, lead="brass", bass="bounce", pad="strings", arp="marimba", drums="drive"),
            S(GYM_CH_A, GYM_A, lead="brass", bass="eighths", pad="strings", arp="pluck", drums="big"),
        ], reverb_time=1.0),
        Song("villain", 104, [
            S(VILLAIN_CH_A, VILLAIN_A, lead="pluck", bass="walk", pad="organ", drums="sneak", lead_gain=1.2),
            S(VILLAIN_CH_B, VILLAIN_B, lead="chip", bass="walk", pad="strings", arp="marimba", drums="sneak"),
            S(VILLAIN_CH_A, VILLAIN_A, lead="marimba", bass="walk", pad="organ", drums="sneak", counter="pluck", lead_gain=1.2),
        ], reverb_time=1.2),
        Song("ending", 80, [
            S(ENDING_CH_A, ENDING_A, lead="flute", bass="halves", pad="strings", arp="pluck", drums="none"),
            S(ENDING_CH_B, ENDING_B, lead="brass", bass="halves", pad="strings", arp="bell", drums="slow"),
            S(ENDING_CH_A, ENDING_A, lead="flute", bass="walk", pad="strings", arp="pluck", drums="soft", counter="bell"),
        ], reverb_time=2.2),
    ] + place_songs()


def jingles() -> list[Song]:
    S = Section

    def short(name: str, tempo: float, chords: list[str], tune: str, lead: str, drums: str = "none", tail: float = 1.5,
              arp: str = "none") -> Song:
        return Song(name, tempo, [S(chords, tune, lead=lead, bass="roots", pad="strings", arp=arp, drums=drums)],
                    loop=False, fade_tail=tail)

    return [
        short("win", 132, ["G C", "D G"], "G5/0.5 G5/0.5 G5/0.5 B5/0.5 D6/1 C6/1 | B5/0.5 C6/0.5 D6/1 G6/2", "brass",
              "march"),
        short("caught", 120, ["C G", "C"], "E5/0.5 G5/0.5 C6/1 E6/1 D6/1 | C6/3 -/1", "bell", arp="pluck"),
        short("level_up", 160, ["C"], "C5/0.5 E5/0.5 G5/0.5 C6/0.5 E6/0.5 G6/0.5 -/1", "chip", tail=1.0),
        short("evolve", 96, ["C", "F", "C"],
              "C5/0.5 D5/0.5 E5/0.5 G5/0.5 A5/0.5 C6/0.5 D6/0.5 E6/0.5 | F6/2 E6/1 C6/1 | C6/4", "bell",
              arp="pluck", tail=2.0),
        short("badge", 120, ["G", "C D", "G"],
              "D5/0.5 G5/0.5 B5/0.5 D6/2.5 | C6/0.5 B5/0.5 A5/1 B5/0.5 C6/0.5 D6/1 | G6/4", "brass", "big", tail=2.0),
    ]


# Fight and menu sounds (mono). ------------------------------------------------------------------


def env(n: int, attack: float, decay: float) -> Signal:
    t = times(n)
    return np.clip(t / max(attack, 1e-4), 0, 1) * np.exp(-np.maximum(t - attack, 0) / decay)


def sweep_tone(n: int, f0: float, f1: float, partials: list[tuple[float, float]] | None = None) -> Signal:
    f = np.geomspace(f0, f1, n)
    phase = 2 * np.pi * np.cumsum(f) / RATE
    out = np.zeros(n)
    for ratio, amp in partials or [(1, 1.0)]:
        out += amp * np.sin(phase * ratio)
    return out


def sfx_hit() -> Signal:
    n = seconds(0.28)
    thump = sweep_tone(n, 180, 60) * env(n, 0.002, 0.07)
    smack = band(noise(n), 800, 5000) * env(n, 0.001, 0.03)
    return thump + 0.6 * smack


def sfx_super_hit() -> Signal:
    n = seconds(0.6)
    t = times(n)
    out = np.zeros(n)
    out[: seconds(0.28)] += sfx_hit() * 1.2
    crack = band(noise(n), 2000, 9000) * env(n, 0.001, 0.05)
    sparkle = sum(np.sin(2 * np.pi * f * t) * env(n, 0.002, 0.18) * np.clip((t - d) * 400, 0, 1)
                  for f, d in [(1568, 0.05), (2093, 0.1), (2637, 0.15)])
    return out + 0.5 * crack + 0.25 * sparkle


def sfx_weak_hit() -> Signal:
    n = seconds(0.22)
    thud = sweep_tone(n, 130, 70) * env(n, 0.004, 0.05)
    puff = band(noise(n), 200, 1200) * env(n, 0.005, 0.04)
    return thud + 0.4 * puff


def sfx_guard() -> Signal:
    n = seconds(0.7)
    t = times(n)
    dong = sum(a * np.sin(2 * np.pi * 330 * r * t) * np.exp(-t / d) for r, a, d in
               [(1, 1.0, 0.3), (2.76, 0.5, 0.15), (5.4, 0.25, 0.06), (8.9, 0.1, 0.03)])
    tap = band(noise(n), 1500, 6000) * env(n, 0.001, 0.01)
    return dong * np.clip(t / 0.002, 0, 1) + 0.4 * tap


def sfx_heal() -> Signal:
    n = seconds(0.9)
    out = np.zeros(n)
    for i, note in enumerate(["C6", "E6", "G6", "C7"]):
        tone = bell(hz(midi(note)), 0.2)[: n]
        place(out, tone * (0.8 - i * 0.1), seconds(0.07 * i), False)
    shimmer = band(noise(n), 5000, 11000) * env(n, 0.2, 0.25) * 0.08
    return out + shimmer


def sfx_dodge() -> Signal:
    n = seconds(0.35)
    t = times(n)
    centre = 600 + 2500 * np.sin(np.pi * t / t[-1])
    whoosh = np.zeros(n)
    raw = noise(n)
    for lo, hi in [(400, 1200), (1200, 3000), (3000, 6000)]:
        mid = (lo + hi) / 2
        whoosh += band(raw, lo, hi) * np.exp(-((centre - mid) / 1200) ** 2)
    return whoosh * np.sin(np.pi * t / t[-1]) ** 2


def sfx_faint() -> Signal:
    n = seconds(0.9)
    t = times(n)
    fall = sweep_tone(n, 660, 160, [(1, 1.0), (2, 0.3), (3, 0.1)]) * np.clip(t / 0.01, 0, 1) * np.exp(-t / 0.5)
    wobble = 1 + 0.15 * np.sin(2 * np.pi * 7 * t)
    return fall * wobble


def sfx_throw() -> Signal:
    """The Tamer Ball leaves the hand: a quick whoosh that rises and thins out as it flies off, a flutter as it turns."""
    n = seconds(0.55)
    t = times(n)
    raw = noise(n)
    out = np.zeros(n)
    centre = np.geomspace(700, 3600, n)
    for lo, hi in [(400, 900), (900, 1800), (1800, 3500), (3500, 7000)]:
        mid = (lo * hi) ** 0.5
        out += band(raw, lo, hi) * np.exp(-(np.log2(centre / mid) / 0.8) ** 2)
    turn = 0.78 + 0.22 * np.sin(2 * np.pi * 9.0 * t)
    shape = np.clip(t / 0.05, 0, 1) * np.exp(-np.maximum(t - 0.07, 0) / 0.17)
    zip_up = sweep_tone(n, 380, 1150, [(1, 1.0), (2, 0.25)]) * env(n, 0.03, 0.10) * 0.22
    return out * turn * shape + zip_up


def glassy(n: int, f: float, decay: float, bright: float = 1.0) -> Signal:
    """One tap on the crystal: a few uneven partials, the high ones gone first."""
    t = times(n)
    return sum(a * np.sin(2 * np.pi * f * r * t + i) * env(n, 0.0008, decay / (1 + 0.7 * i)) for i, (r, a) in
               enumerate([(1.0, 1.0), (2.32, 0.55 * bright), (3.87, 0.32 * bright), (5.9, 0.16 * bright)]))


def sfx_ball_rock() -> Signal:
    """The ball lands or rocks on the ground: a round, solid knock with the crystal ringing in it."""
    n = seconds(0.34)
    knock = sweep_tone(n, 300, 135, [(1, 1.0), (2.1, 0.3)]) * env(n, 0.0015, 0.045)
    tick = band(noise(n), 1800, 6500) * env(n, 0.0008, 0.009)
    return knock + 0.20 * glassy(n, 980, 0.085) + 0.32 * tick


def sfx_ball_open() -> Signal:
    """The ball springs open and the titan streams in as light: a click, then a shimmer drawn up and in."""
    n = seconds(0.62)
    t = times(n)
    click = band(noise(n), 2500, 8000) * env(n, 0.0006, 0.008) + 0.5 * glassy(n, 1480, 0.05)
    rise = np.clip(t / 0.30, 0, 1) ** 1.4 * np.clip((0.56 - t) / 0.07, 0, 1)
    air = band(noise(n), 1500, 9000) * rise * 0.30
    hum = sweep_tone(n, 294, 1175, [(1, 0.7), (1.5, 0.35), (2, 0.35), (3, 0.12)]) * rise * (0.85 + 0.15 * np.sin(2 * np.pi * 17 * t))
    out = 0.8 * click + air + 0.55 * hum
    for i, note in enumerate(["D6", "A6", "D7", "F#7"]):
        place(out, 0.20 * glassy(seconds(0.22), hz(midi(note)), 0.07, 0.4), seconds(0.10 + 0.085 * i), False)
    return out


def sfx_ball_shut() -> Signal:
    """The ball snaps shut round the titan: two quick clicks and a short bright ring."""
    n = seconds(0.40)
    out = np.zeros(n)
    for at, f, gain in [(0.0, 1250, 0.7), (0.045, 1870, 1.0)]:
        m = n - seconds(at)
        place(out, gain * (glassy(m, f, 0.055) * 0.7 + band(noise(m), 2200, 9000) * env(m, 0.0006, 0.009)), seconds(at), False)
    return out + sweep_tone(n, 220, 110) * env(n, 0.002, 0.05) * 0.8


def sfx_break_free() -> Signal:
    """The ball bursts open and the titan springs out: a pop, a rush of air and glassy bits tinkling down."""
    n = seconds(0.95)
    pop = sweep_tone(n, 190, 760, [(1, 1.0), (2, 0.3)]) * env(n, 0.001, 0.055)
    thump = sweep_tone(n, 150, 55) * env(n, 0.002, 0.09)
    burst = band(noise(n), 900, 9000) * env(n, 0.001, 0.10)
    out = pop + 0.8 * thump + 0.55 * burst
    for i, note in enumerate(["B6", "G6", "E6", "D6", "B5"]):
        place(out, (0.24 - 0.025 * i) * glassy(seconds(0.4), hz(midi(note)), 0.11, 0.5), seconds(0.10 + 0.085 * i), False)
    return out


def sfx_button() -> Signal:
    n = seconds(0.09)
    t = times(n)
    tone = np.sin(2 * np.pi * 1320 * t) * env(n, 0.001, 0.018)
    tick = band(noise(n), 3000, 9000) * env(n, 0.0005, 0.004)
    return tone + 0.4 * tick


def sfx_text_blip() -> Signal:
    n = seconds(0.05)
    t = times(n)
    tone = additive(880, t, [(1, 1.0), (3, 0.3), (5, 0.12)])
    return tone * env(n, 0.002, 0.012)


# Fight stings (the anime fight's big moments). -----------------------------------------------------


def boom(n: int, f0: float = 90.0, f1: float = 38.0, decay: float = 0.35) -> Signal:
    return sweep_tone(n, f0, f1, [(1, 1.0), (2, 0.25)]) * env(n, 0.003, decay)


def sfx_entrance() -> Signal:
    """A titan bursts in: a rushing whoosh that rises into a boom."""
    n = seconds(1.0)
    t = times(n)
    rise = seconds(0.55)
    out = np.zeros(n)
    rush = band(noise(rise), 600, 7000) * np.linspace(0, 1, rise) ** 2.5
    out[:rise] += 0.7 * rush + 0.3 * sweep_tone(rise, 200, 900) * np.linspace(0, 1, rise) ** 3
    hit_n = n - rise
    out[rise:] += boom(hit_n) + 0.5 * band(noise(hit_n), 1500, 8000) * env(hit_n, 0.001, 0.05)
    return out * np.clip((t[-1] - t) / 0.05, 0, 1)


def sfx_versus() -> Signal:
    """The VERSUS slam: a deep boom, a ringing metal clang and a crack."""
    n = seconds(1.3)
    t = times(n)
    clang = sum(a * np.sin(2 * np.pi * 196 * r * t) * np.exp(-t / d) for r, a, d in
                [(1, 1.0, 0.5), (2.41, 0.6, 0.3), (3.93, 0.4, 0.18), (6.1, 0.2, 0.08)])
    crack = band(noise(n), 2500, 10000) * env(n, 0.001, 0.04)
    return 1.3 * boom(n, 110, 35, 0.5) + 0.5 * clang * np.clip(t / 0.002, 0, 1) + 0.6 * crack


def sfx_super_sting() -> Signal:
    """Super effective!: a bright rising horn stab over a sparkle."""
    n = seconds(0.9)
    out = np.zeros(n)
    for i, note in enumerate(["G5", "C6", "E6"]):
        stab = brass(hz(midi(note)), 0.12 if i < 2 else 0.4)
        place(out, stab[: n - seconds(0.07 * i)], seconds(0.07 * i), False)
    t = times(n)
    sparkle = band(noise(n), 6000, 12000) * env(n, 0.15, 0.25)
    return out + 0.15 * sparkle * np.clip((t - 0.1) * 10, 0, 1)


def sfx_power_move() -> Signal:
    """A power move's cutscene: power gathers (a rising hum and rush) and bursts in a flash."""
    n = seconds(1.5)
    t = times(n)
    rise = seconds(1.2)
    grow = np.linspace(0, 1, rise) ** 2
    out = np.zeros(n)
    out[:rise] += sweep_tone(rise, 110, 880, [(1, 1.0), (1.5, 0.4), (2, 0.3)]) * grow * 0.6
    out[:rise] += band(noise(rise), 1000, 9000) * grow ** 1.5 * 0.5
    flash_n = n - rise
    out[rise:] += band(noise(flash_n), 800, 11000) * env(flash_n, 0.001, 0.12) + boom(flash_n, 120, 50, 0.2)
    return out * np.clip((t[-1] - t) / 0.03, 0, 1)


def sfx_heartbeat() -> Signal:
    """One heartbeat of the catch game: lub-dub."""
    n = seconds(0.5)
    out = np.zeros(n)
    for at, f, gain in [(0.0, 70, 1.0), (0.16, 60, 0.7)]:
        beat_n = seconds(0.2)
        fade = np.clip((beat_n - np.arange(beat_n)) / seconds(0.04), 0, 1)
        place(out, gain * sweep_tone(beat_n, f * 1.6, f) * env(beat_n, 0.004, 0.05) * fade, seconds(at), False)
    return out


def sfx_beat_good() -> Signal:
    """A tap right on the beat: a bright pop and chime."""
    n = seconds(0.35)
    t = times(n)
    chime = sum(a * np.sin(2 * np.pi * f * t) for f, a in [(1760, 1.0), (2640, 0.5), (3520, 0.25)])
    pop = sweep_tone(n, 400, 1400) * env(n, 0.001, 0.02)
    return chime * env(n, 0.002, 0.12) + 0.5 * pop


def sfx_beat_miss() -> Signal:
    """A tap off the beat: a soft, low bonk (not harsh, just 'oops')."""
    n = seconds(0.3)
    return sweep_tone(n, 260, 150, [(1, 1.0), (2.1, 0.3)]) * env(n, 0.003, 0.07)


def sfx_catch_lock() -> Signal:
    """The ball clicks shut on a caught titan: a firm double click, then a sparkle that runs up with the ball's hop
    (BallThrow.HOP_FROM to HOP_TO) and rings as it lands."""
    n = seconds(1.35)
    out = np.zeros(n)
    for at, f, gain in [(0.0, 1050, 0.9), (0.05, 1600, 1.0)]:
        m = seconds(0.3)
        place(out, gain * (0.6 * glassy(m, f, 0.05) + 0.8 * band(noise(m), 2500, 9000) * env(m, 0.0005, 0.010)), seconds(at), False)
    out += sweep_tone(n, 240, 120) * env(n, 0.002, 0.06) * 0.7
    for i, note in enumerate(["C6", "E6", "G6", "C7", "E7"]):
        place(out, 0.34 * bell(hz(midi(note)), 0.12)[: seconds(0.6)], seconds(0.18 + 0.075 * i), False)
    for note in ("C7", "G7"):
        place(out, 0.22 * bell(hz(midi(note)), 0.3)[: seconds(0.68)], seconds(0.65), False)
    return out


def sfx_shout() -> Signal:
    """A tamer's battle shout: a bright rising 'hup!'."""
    n = seconds(0.35)
    t = times(n)
    f0 = 330 + 900 * t
    phase = 2 * np.pi * np.cumsum(f0) / RATE
    voice = np.sin(phase) + 0.35 * np.sin(2 * phase) + 0.15 * np.sin(3 * phase)
    return voice * np.clip(t / 0.01, 0, 1) * (1 - t / t[-1])


def sfx_villain_laugh() -> Signal:
    """A villain's laugh: three falling, buzzing 'ha's (silly, not scary)."""
    n = seconds(1.3)
    t = times(n)
    beat = np.mod(t, 0.32)
    which = np.floor(t / 0.32)
    f0 = 260 - which * 30 - beat * 120
    phase = 2 * np.pi * np.cumsum(f0) / RATE
    buzz = np.sign(np.sin(phase)) * 0.4 + np.sin(phase * 0.5) * 0.4
    buzz = band(buzz, 80, 4000)
    return buzz * np.clip(beat / 0.02, 0, 1) * np.maximum(0, 1 - beat / 0.26)


SFX: dict[str, Callable[[], Signal]] = {
    "hit": sfx_hit, "super_hit": sfx_super_hit, "weak_hit": sfx_weak_hit, "guard": sfx_guard, "heal": sfx_heal,
    "dodge": sfx_dodge, "faint": sfx_faint, "throw": sfx_throw, "ball_rock": sfx_ball_rock,
    "ball_open": sfx_ball_open, "ball_shut": sfx_ball_shut,
    "break_free": sfx_break_free, "button": sfx_button, "text_blip": sfx_text_blip,
    "entrance": sfx_entrance, "versus": sfx_versus, "super_sting": sfx_super_sting, "power_move": sfx_power_move,
    "heartbeat": sfx_heartbeat, "beat_good": sfx_beat_good, "beat_miss": sfx_beat_miss,
    "catch_lock": sfx_catch_lock, "shout": sfx_shout, "villain_laugh": sfx_villain_laugh,
}


def finish_sfx(signal: Signal) -> Signal:
    out = signal - np.mean(signal)
    out[: seconds(0.001)] *= np.linspace(0, 1, seconds(0.001))
    tail = seconds(0.01)
    out[-tail:] *= np.linspace(1, 0, tail)
    return out / np.max(np.abs(out)) * SFX_PEAK


# Files -----------------------------------------------------------------------------------------


def write_ogg(path: pathlib.Path, signal: Signal) -> None:
    channels = 1 if signal.ndim == 1 else signal.shape[1]
    pcm = (np.clip(signal, -1, 1) * 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = pathlib.Path(tmp) / "sound.wav"
        with wave.open(str(wav_path), "wb") as w:
            w.setnchannels(channels)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(pcm.tobytes())
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav_path), "-c:a", "libvorbis", "-q:a",
                        QUALITY, "-map_metadata", "-1", "-fflags", "+bitexact", str(path)],
                       check=True, timeout=120)


def decode(path: pathlib.Path) -> Signal:
    """The file's samples as floats, (frames, channels)."""
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                            "stream=channels", "-of", "csv=p=0", str(path)],
                           check=True, capture_output=True, text=True, timeout=60)
    channels = int(probe.stdout.strip())
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "f32le", "-acodec", "pcm_f32le",
                          "-ar", str(RATE), "-"], check=True, capture_output=True, timeout=120).stdout
    return np.frombuffer(raw, dtype="<f4").reshape(-1, channels)


def song_length(song: Song) -> int:
    beats = sum(len(s.chords) for s in song.sections) * song.beats_per_bar
    return int(round(beats * RATE * 60.0 / song.tempo))


LOOP_NAMES = [s.name for s in songs()]
JINGLE_NAMES = [s.name for s in jingles()]
SFX_NAMES = list(SFX)


def loop_join(data: Signal) -> tuple[float, float]:
    """The jump from the last sample back to the first, and how big an ordinary step inside is (the
    99.9th percentile): a click at the join is a jump bigger than that."""
    steps = np.abs(np.diff(data, axis=0))
    return float(np.max(np.abs(data[0] - data[-1]))), float(np.percentile(steps, 99.9))


def check_files(out: pathlib.Path) -> list[str]:
    """Every file exists, loops join with no click and last as long as written, nothing peaks at
    0 dB, the music is equally loud and everything fits the budget. Returns the problems found."""
    problems: list[str] = []
    rms_db: dict[str, float] = {}
    lengths = {s.name: song_length(s) for s in songs()}
    for name in LOOP_NAMES + JINGLE_NAMES + SFX_NAMES:
        path = out / f"{name}.ogg"
        if not path.exists():
            problems.append(f"{name}: missing")
            continue
        data = decode(path)
        peak = float(np.max(np.abs(data)))
        if peak >= 1.0 or 20 * np.log10(peak) > -0.5:
            problems.append(f"{name}: peaks at {20 * np.log10(peak):.2f} dBFS")
        if name in LOOP_NAMES:
            if abs(data.shape[0] - lengths[name]) > 1:
                problems.append(f"{name}: decodes to {data.shape[0]} samples, written as {lengths[name]}")
            join, usual = loop_join(data)
            if join > usual:
                problems.append(f"{name}: a click at the loop join ({join:.4f}, usual steps up to {usual:.4f})")
            seconds_long = data.shape[0] / RATE
            if not 45.0 <= seconds_long <= 90.0:
                problems.append(f"{name}: {seconds_long:.1f} s long, not 45 to 90")
        if name in LOOP_NAMES or name in JINGLE_NAMES:
            loud = data[np.max(np.abs(data), axis=1) > 0.003]
            rms_db[name] = 20 * np.log10(float(np.sqrt(np.mean(loud ** 2))))
    if rms_db:
        middle = float(np.median(list(rms_db.values())))
        for name, level in rms_db.items():
            if abs(level - middle) > 3.0:
                problems.append(f"{name}: {level:.1f} dB RMS, more than 3 dB from the others' {middle:.1f}")
    problems += cry_maker().check(out)
    total = sum(p.stat().st_size for p in out.rglob("*.ogg"))
    if total > BUDGET_BYTES:
        problems.append(f"all files together are {total / 1e6:.1f} MB, over the budget")
    return problems


def cry_maker():  # noqa: ANN201 (the cries module)
    """The battle cries' maker (cries.py), handed this module for its helpers."""
    import cries  # noqa: PLC0415 (it uses this file's helpers; here, not at the top)

    cries.mm = sys.modules[__name__]
    return cries


def make(out: pathlib.Path, only: list[str]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for song in songs() + jingles():
        if only and song.name not in only:
            continue
        reseed(song.name)
        write_ogg(out / f"{song.name}.ogg", render_song(song))
        print(f"made {song.name}.ogg")
    for name, make_sound in SFX.items():
        if only and name not in only:
            continue
        reseed(name)
        write_ogg(out / f"{name}.ogg", finish_sfx(make_sound()))
        print(f"made {name}.ogg")
    cries = cry_maker()
    cries.make(out, only)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="assets/audio/game", type=pathlib.Path)
    parser.add_argument("--only", nargs="*", default=[], help="make only these files (by name)")
    parser.add_argument("--check", action="store_true", help="check the files instead of making them")
    args = parser.parse_args()
    if args.check:
        problems = check_files(args.out)
        for problem in problems:
            print("FAIL", problem)
        print("ok" if not problems else f"{len(problems)} problem(s)")
        return 1 if problems else 0
    make(args.out, args.only)
    return 0


if __name__ == "__main__":
    sys.exit(main())
