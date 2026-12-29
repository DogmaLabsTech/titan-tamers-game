"""Lays spoken lines over the film's sound: python3 voice.py takes/ film.wav out.wav
takes/ holds one wav a line, named by the line's number in the film's words (01.wav is the first of `film` in
data/story/opening.json); a line without a file stays silent. The music goes softer under the voice. Prints a line that is
too long for its time."""

import json
import os
import subprocess
import sys

import numpy as np

from place import GAME

RATE = 48000
LEAD = 0.12  # a line starts this long after its words come up
DUCK = 0.42  # how much of the music is left under the voice


def read(path, channels):
    raw = subprocess.run(
        ['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', str(channels), '-ar', str(RATE), '-'],
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, channels).copy()


def trim(a, floor=0.012):
    """The take from its first sound to its last."""
    on = np.flatnonzero(np.abs(a[:, 0]) > floor)
    return a[max(0, on[0] - int(0.03 * RATE)) : on[-1] + int(0.12 * RATE)] if len(on) else a[:0]


def main(takes, music, out):
    film = json.load(open(GAME + '/data/story/opening.json'))['film']
    m = read(music, 2)
    voice = np.zeros((len(m), 1), np.float32)
    for i, line in enumerate(film):
        path = os.path.join(takes, '%02d.wav' % (i + 1))
        if not os.path.exists(path):
            continue
        a = trim(read(path, 1))
        end = film[i + 1]['from'] if i + 1 < len(film) else len(m) / RATE
        room = end - line['from'] - LEAD - 0.05
        if len(a) / RATE > room:
            print('line %d is %.2f s and has %.2f s: %s' % (i + 1, len(a) / RATE, room, line['text']))
        n = int(0.02 * RATE)
        a[:n] *= np.linspace(0, 1, n)[:, None]
        a[-n:] *= np.linspace(1, 0, n)[:, None]
        at = int((line['from'] + LEAD) * RATE)
        a = a[: len(voice) - at]
        voice[at : at + len(a)] += a
    # the music makes room a moment before a word and comes back slowly after it
    step = RATE // 100
    loud = np.array([np.abs(voice[k : k + step]).max() for k in range(0, len(voice), step)])
    on = (loud > 0.02).astype(np.float32)
    want = np.array([on[max(0, k - 25) : k + 12].max() for k in range(len(on))])
    gain, g = np.empty(len(on)), 1.0
    for k, w in enumerate(want):
        goal = DUCK if w else 1.0
        g += (goal - g) * (0.10 if goal < g else 0.035)
        gain[k] = g
    m *= np.interp(np.arange(len(m)), np.arange(len(gain)) * step, gain)[:, None]
    mix = m + voice
    top = np.abs(mix).max()
    mix *= min(1.0, 0.97 / max(top, 1e-6))
    subprocess.run(
        ['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ac', '2', '-ar', str(RATE), '-i', '-', '-c:a', 'pcm_s16le', out],
        input=mix.astype(np.float32).tobytes(),
        check=True,
    )


if __name__ == '__main__':
    main(*sys.argv[1:4])
