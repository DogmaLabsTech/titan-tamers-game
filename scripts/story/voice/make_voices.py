"""Speaks what the people of the story say: assets/story/voice/<who>/<number>.ogg, a line each, and assets/story/voice/talks.json,
which says who says what in which file, how long it is and how open the mouth is (scripts/story/story_voice.gd reads it).

What there is to say comes from the game itself (story_lines.gd lists it); how each person sounds is written in cast.json.
The voices are Kokoro v1.0 (Apache 2.0), run locally: nothing is sent anywhere (assets/story/voice/SOURCES.md). It needs
`pip install kokoro-onnx soundfile numpy scipy`, ffmpeg, and the two model files. From the repo root:

    godot --headless --path . --script scripts/story/voice/list_lines.gd -- --out /tmp/lines.json
    python3 scripts/story/voice/make_voices.py --lines /tmp/lines.json --model kokoro-v1.0.onnx --voices voices-v1.0.bin \
            [--only hazel,marlo] [--all] [--jobs 4] [--out <another folder>]

Only lines that are new, or written or cast differently now, are spoken (--all: every one). Files nobody says any more are removed.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "story", "voice")
MOUTHS_A_SECOND = 20
RATE = 24000
LOUD = 0.115
_speaker = None


def slug(who):
    return re.sub(r"[^a-z0-9]+", "-", who.lower()).strip("-")


def key_of(who, say):
    """The line's file: told apart by its words, so a new line moves no other."""
    return "%s/%s" % (slug(who), hashlib.md5(say.encode()).hexdigest()[:8])


def spoken(say, cast):
    """How a line is said: the hero's name is left out (nobody can record it), odd names as they sound, shouted words as words."""
    if say in cast["said_as"]:
        say = cast["said_as"][say]
    for word, sound in cast["sounds"].items():
        say = re.sub(r"(?<!\w)%s(?!\w)" % re.escape(word), sound, say)
    say = re.sub(r"\b[A-Z]{2,}\b", lambda m: m.group(0).capitalize() if m.group(0) != "OK" else "Okay", say)
    return say.replace("\n", " ").replace("...", "… ").replace("  ", " ").strip()


def recipe(who, say, cast):
    """All that makes a line sound as it does: it is spoken again when this changes."""
    return {"as": spoken(say, cast), "cast": hashlib.md5(json.dumps(cast["people"][who], sort_keys=True).encode()).hexdigest()[:8]}


def start(model, voices):
    global _speaker
    import onnxruntime as rt
    from kokoro_onnx import Kokoro
    options = rt.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    _speaker = Kokoro.from_session(rt.InferenceSession(model, options, providers=["CPUExecutionProvider"]), voices)


def style(mix):
    """A voice of its own, mixed from the model's: {"af_bella": 0.7, "af_kore": 0.3}."""
    whole = sum(mix.values())
    return sum(_speaker.get_voice_style(name) * (share / whole) for name, share in mix.items())


def dress(audio, effect):
    import numpy as np
    from scipy.signal import butter, sosfilt
    if effect == "phone":  # A message, read off the phone.
        audio = sosfilt(butter(3, [380, 3300], "bandpass", fs=RATE, output="sos"), audio)
        return np.tanh(audio * 2.2) / 1.6
    if effect == "static":  # Hackeen: a crackle rides on the voice.
        t = np.arange(len(audio)) / RATE
        return audio * (0.72 + 0.28 * np.sign(np.sin(2 * np.pi * 62 * t)))
    if effect in ("double", "deep"):  # The other two villains: a second voice a hair behind, and a big room for Darklord.
        out = audio.copy()
        for late, share in ([(0.021, 0.55)] if effect == "double" else [(0.024, 0.45), (0.083, 0.18), (0.147, 0.1)]):
            n = int(late * RATE)
            out = np.pad(out, (0, max(0, len(audio) + n - len(out))))
            out[n:n + len(audio)] += audio * share
        return out
    return audio


def speak(job):
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly
    key, who, say, how, made, out = job
    pitch = how.get("pitch", 1.0)
    audio, rate = _speaker.create(made["as"], style(how["voice"]), speed=how.get("speed", 1.0) / pitch, lang=how.get("lang", "en-us"))
    assert rate == RATE
    audio = np.asarray(audio, dtype=np.float64)
    if pitch != 1.0:
        audio = resample_poly(audio, 100, round(100 * pitch))
    audio = dress(audio, how.get("effect", ""))
    # Trim what is silent at the ends, soften both, and make every line equally loud.
    audio = audio / max(np.abs(audio).max(), 1e-6) * 0.6
    loud = np.nonzero(np.abs(audio) > 0.012)[0]
    audio = audio[max(0, loud[0] - int(0.02 * RATE)):loud[-1] + int(0.09 * RATE)]
    soft = int(0.012 * RATE)
    audio[:soft] *= np.linspace(0, 1, soft)
    audio[-soft * 4:] *= np.linspace(1, 0, soft * 4)
    talk = audio[np.abs(audio) > 0.02]
    audio = np.tanh(audio * LOUD * how.get("loud", 1.0) / np.sqrt(np.mean(talk ** 2)) * 1.05) / 1.05
    step = RATE // MOUTHS_A_SECOND
    env = np.array([np.sqrt(np.mean(audio[i:i + step] ** 2)) for i in range(0, len(audio), step)])
    top = np.percentile(env, 92)
    mouth = "".join(str(int(round(9 * min(1.0, max(0.0, (e / top - 0.08) / 0.92))))) for e in env)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".wav") as wav:
        sf.write(wav.name, audio, RATE)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav.name, "-ac", "1", "-c:a", "libvorbis", "-q:a", "2", "-map_metadata", "-1",
                        "-fflags", "+bitexact", "-flags:a", "+bitexact", out], check=True)
    return key, {"who": who, "say": say, **made, "seconds": round(len(audio) / RATE, 3), "mouth": mouth}


def main(args):
    cast = json.load(open(os.path.join(HERE, "cast.json"), encoding="utf-8"))
    said = json.load(open(args.lines, encoding="utf-8"))
    path = os.path.join(args.out, "talks.json")
    done = json.load(open(path, encoding="utf-8"))["lines"] if os.path.exists(path) else {}
    # A line is known by who says it and its words, whatever its file is called.
    known = {(one["who"], one["say"]): key for key, one in done.items()}
    only = [w for w in args.only.split(",") if w]
    wanted, jobs = {}, []
    for who, say in said:
        key = known.get((who, say), key_of(who, say))
        made = recipe(who, say, cast)
        wanted[key] = True
        out = os.path.join(args.out, key + ".ogg")
        got = done.get(key, {})
        fresh = os.path.exists(out) and all(got.get(k) == v for k, v in made.items())
        if (only and slug(who) not in only) or (fresh and not args.all):
            continue
        jobs.append((key, who, say, cast["people"][who], made, out))
    print("%d lines, %d to speak" % (len(wanted), len(jobs)))
    if jobs:
        with ProcessPoolExecutor(args.jobs, initializer=start, initargs=(args.model, args.voices)) as pool:
            for n, (key, one) in enumerate(pool.map(speak, jobs, chunksize=2), 1):
                done[key] = one
                if n % 25 == 0 or n == len(jobs):
                    print("%d of %d" % (n, len(jobs)), flush=True)
    for key in [k for k in done if k not in wanted]:
        del done[key]
        for end in (".ogg", ".ogg.import"):
            if os.path.exists(os.path.join(args.out, key + end)):
                os.remove(os.path.join(args.out, key + end))
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"mouths_a_second": MOUTHS_A_SECOND, "lines": {k: done[k] for k in wanted if k in done}}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("saved", path)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--lines", required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--voices", required=True)
    p.add_argument("--out", default=OUT)
    p.add_argument("--only", default="")
    p.add_argument("--all", action="store_true")
    p.add_argument("--jobs", type=int, default=4)
    main(p.parse_args())
