"""Speaks what Glim, the Titan-dex's guide, says (lines.json) and writes it for the game (scripts/dex/dex_talk.gd reads it):
assets/dex/guide/voice/<titan>/<tab>-<n>.ogg, one sentence each (one that fits several titans only once), and assets/dex/guide/talks.json, with every sentence's words, when each
word starts and how open the mouth is.

The voice is Kokoro v1.0 (Apache 2.0), run on this computer: nothing is sent anywhere. Where it comes from and its licence:
assets/dex/guide/SOURCES.md. It needs `pip install kokoro-onnx soundfile numpy scipy`, ffmpeg, and the two model files:

    python3 scripts/dex/voice/make_voice.py --model kokoro-v1.0.onnx --voices voices-v1.0.bin [--only cinderpup] [--new] [--voice af_heart]
    python3 scripts/dex/voice/make_voice.py --check     (needs none of them: is every sentence spoken, and as it is written?)
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
LINES = os.path.join(HERE, "lines.json")
OUT = os.path.join(ROOT, "assets", "dex", "guide")
TABS = ["about", "power", "home", "grows"]
# Spoken slowly, then played a little higher and faster: a small, bright voice.
VOICE = "af_heart"
SPEED = 0.84
HIGHER = 1.10
MOUTHS_A_SECOND = 20
LOUD = 0.115
ROUND = set("oʊuɔOWʷw")
VOWELS = set("aæɑɐəɚɛɜeiɪIAoʊuʌɔOUW")


def told(lines):
    """Every sentence where it is told: titan ("" for the hello), tab, its key ("cinderpup/about-1") and its entry. What is said
    of more than one titan is spoken once: the later ones have the key of the first."""
    first = {}
    for n, one in enumerate(lines["hello"], 1):
        yield "", "hello", first.setdefault((one["say"], spoken(one)), "glim/hello-%d" % n), one
    for titan, book in lines["titans"].items():
        for tab in TABS:
            for n, one in enumerate(book.get(tab, []), 1):
                yield titan, tab, first.setdefault((one["say"], spoken(one)), "%s/%s-%d" % (titan, tab, n)), one


def sentences(lines, only=""):
    """Every sentence to speak, once: its key and its entry."""
    found = {}
    for titan, _tab, key, one in told(lines):
        if only in ("", titan or "hello"):
            found.setdefault(key, one)
    return found.items()


def spoken(one):
    text = one["say"]
    for word, sound in one.get("sound", {}).items():
        text = text.replace(word, sound)
    return text


def is_spoken(got, one):
    """True when what was spoken (an entry of talks.json) is what is written now."""
    return got is not None and got["say"] == one["say"] and got.get("as", got["say"]) == spoken(one)


def silences(env, rate):
    """The quiet stretches inside a sentence: (start, end) in seconds."""
    found, start = [], None
    for i, e in enumerate(env):
        if e < 0.035:
            start = i if start is None else start
        elif start is not None:
            if start > 0 and i - start >= 0.05 * rate:
                found.append((start / rate, i / rate))
            start = None
    return found


def time_words(text, phones, env, rate):
    """When each word starts and ends. A sentence's pauses are heard; between them each word gets time by its sounds."""
    words = text.split()
    sounds = phones.split()
    if len(sounds) != len(words):
        sounds = words
    long = [max(1.5, len(re.sub(r"[^\w]", "", s))) for s in sounds]
    clauses, now = [], []
    for i, w in enumerate(words):
        now.append(i)
        if w[-1] in ",.!?" or i == len(words) - 1:
            clauses.append(now)
            now = []
    quiet = sorted(sorted(silences(env, rate), key=lambda s: s[0] - s[1])[:len(clauses) - 1])
    if len(quiet) != len(clauses) - 1:
        clauses, quiet = [list(range(len(words)))], []
    edges = [0.0] + [t for q in quiet for t in q] + [len(env) / rate]
    times = [None] * len(words)
    for k, clause in enumerate(clauses):
        a, b = edges[2 * k], edges[2 * k + 1]
        whole = sum(long[i] for i in clause)
        for i in clause:
            step = (b - a) * long[i] / whole
            times[i] = [round(a, 3), round(a + step, 3)]
            a += step
    return times


def mouths(env, rate, times, phones):
    """How the mouth is, MOUTHS_A_SECOND: 0 shut, 1 a little open, 2 wide, 3 round."""
    sounds = phones.split()
    out = ""
    for k in range(int(len(env) / rate * MOUTHS_A_SECOND) + 1):
        t = k / MOUTHS_A_SECOND
        at = int(t * rate)
        e = max(env[at:at + max(1, int(rate / MOUTHS_A_SECOND))], default=0.0)
        shape = 0 if e < 0.10 else (1 if e < 0.34 else 2)
        if shape and len(sounds) == len(times):
            for (a, b), s in zip(times, sounds):
                if a <= t < b:
                    s = re.sub(r"[ˈˌ.,!?]", "", s)
                    here = s[min(len(s) - 1, int((t - a) / (b - a) * len(s)))] if s else ""
                    if here in ROUND:
                        shape = 3
                    elif here and here not in VOWELS and shape == 2:
                        shape = 1
                    break
        out += str(shape)
    return out


def make(args):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    from scipy.signal import resample_poly

    lines = json.load(open(LINES, encoding="utf-8"))
    path = os.path.join(OUT, "talks.json")
    talks = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    speaker = Kokoro(args.model, args.voices)
    done = talks.get("lines", {})
    for key, one in sentences(lines, args.only):
        out = os.path.join(OUT, "voice", key + ".ogg")
        if args.new and is_spoken(done.get(key), one) and os.path.exists(out):
            continue
        phones = speaker.tokenizer.phonemize(spoken(one), "en-us")
        audio, rate = speaker.create(spoken(one), args.voice, speed=SPEED)
        audio = resample_poly(audio, 100, round(100 * HIGHER)).astype(np.float64)
        # Trim what is silent at the ends, soften both, and make every sentence equally loud.
        loud = np.nonzero(np.abs(audio) > 0.012)[0]
        audio = audio[max(0, loud[0] - int(0.02 * rate)):loud[-1] + int(0.09 * rate)]
        soft = int(0.012 * rate)
        audio[:soft] *= np.linspace(0, 1, soft)
        audio[-soft * 4:] *= np.linspace(1, 0, soft * 4)
        talk = audio[np.abs(audio) > 0.02]
        audio = np.tanh(audio * LOUD / np.sqrt(np.mean(talk ** 2)) * 1.05) / 1.05
        step = rate // 200
        env = np.array([np.sqrt(np.mean(audio[i:i + step] ** 2)) for i in range(0, len(audio) - step, step)])
        env = np.convolve(env, np.ones(5) / 5, "same") / max(env.max(), 1e-6)
        times = time_words(one["say"], phones, env, 200.0)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
            sf.write(wav.name, audio, rate)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav.name, "-ac", "1", "-ar", "32000", "-c:a", "libvorbis", "-q:a", "2",
                            "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", out], check=True)
        done[key] = {"say": one["say"], "seconds": round(len(audio) / rate, 3), "words": [t[0] for t in times], "mouth": mouths(env, 200.0, times, phones)}
        if spoken(one) != one["say"]:
            done[key]["as"] = spoken(one)
        print("%-22s %5.2f s  %s" % (key, len(audio) / rate, phones))
    wanted = [key for key, _ in sentences(lines)]
    write(path, lines, {key: done[key] for key in wanted if key in done})


def write(path, lines, done):
    """talks.json: the sentences of every talk in order, each with when it is said, and what was spoken."""
    book = {"mouths_a_second": MOUTHS_A_SECOND, "hello": [], "titans": {}, "lines": done}
    for titan, tab, key, one in told(lines):
        entry = {"line": key}
        if "when" in one:
            entry["when"] = one["when"]
        if not titan:
            book["hello"].append(entry)
        else:
            page = book["titans"].setdefault(titan, {k: v for k, v in lines["titans"][titan].items() if isinstance(v, str)})
            page.setdefault(tab, []).append(entry)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(book, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("saved", path)


def check():
    lines = json.load(open(LINES, encoding="utf-8"))
    talks = json.load(open(os.path.join(OUT, "talks.json"), encoding="utf-8"))
    bad = 0
    for key, one in sentences(lines):
        got = talks["lines"].get(key)
        if not is_spoken(got, one) or not os.path.exists(os.path.join(OUT, "voice", key + ".ogg")):
            print("not spoken as it is written now:", key)
            bad += 1
    print("%d sentences, %d to speak again" % (len(list(sentences(lines))), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model")
    p.add_argument("--voices")
    p.add_argument("--voice", default=VOICE)
    p.add_argument("--only", default="")
    p.add_argument("--new", action="store_true", help="only what is not spoken yet, or is written differently now")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    if a.check:
        sys.exit(check())
    if not a.model or not a.voices:
        p.error("give --model and --voices (or --check)")
    make(a)
