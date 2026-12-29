"""Every titan's battle cry (assets/audio/game/cries/<id>.ogg), made from numbers like the rest of the game's
sound (make_music.py makes and checks these too; this file only says how a cry sounds). No recordings.

How a cry is made: a voice (a buzz of harmonics, like a throat) sweeps along a pitch curve, and two
"mouth" resonances (a vowel: ah, eh, ee, oh, oo) shape it, so it sounds like a shout, not a beep.
- The FAMILY (the first titan of an evolution line, or FAMILIES below) picks the vowel, the curve's shape,
  the number of syllables and the base pitch: a family sounds related.
- The SIZE (its stage, or SIZES below) makes it deeper (PITCH_OF_SIZE), longer (LENGTH_OF_SIZE) and bigger:
  a low sub voice and a roar of breath under a big one.
- The TYPE adds its colour: fire crackles and rasps, water wobbles and bubbles, nature breathes, storm buzzes
  with a zap, cosmic shimmers like a bell. The villains (VILLAINS) stutter like a broken radio.
- The titan's own id nudges the pitch and wobble a little: the same titan always sounds the same (the
  random numbers are seeded by the id, never by the clock).
"""

from __future__ import annotations

import json
import pathlib
import zlib

import numpy as np

## The music maker (make_music.py) whose helpers make the cries: it sets itself here before it calls
## make() or check(), so running it as a script does not import (and build) it a second time.
mm = None

ROOT = pathlib.Path(__file__).resolve().parents[3]
TITANS_FILE = ROOT / "data" / "titans.json"
## More titans, in titans.json's shape.
NEW_FILE = ROOT / "data" / "new_titans.json"
## The Fusion Lab's titans: each has the voices of the two it is made of ("from"), one after the other.
FUSIONS_FILE = ROOT / "data" / "fusions.json"
## The folder under the audio folder that holds the cries.
FOLDER = "cries"

## Titans that are not one evolution line but belong together (they share a family voice).
FAMILIES: dict[str, str] = {"hackerlord": "hackeen", "rockceen": "rockcor", "diamondknite": "diamondhead",
                            "cristallord": "diamondhead"}
## Titans whose cry should be bigger than their stage says (1 small .. 3 huge).
SIZES: dict[str, int] = {"hackerlord": 3, "darklord": 3, "hackeen": 2, "cristallord": 2}
## The story's villains: their cries stutter and buzz.
VILLAINS: set[str] = {"hackeen", "hackerlord", "darklord"}
## How a bigger titan sounds: its family's pitch times this, and this many seconds long.
PITCH_OF_SIZE: dict[int, float] = {1: 1.0, 2: 0.66, 3: 0.44}
LENGTH_OF_SIZE: dict[int, float] = {1: 0.55, 2: 0.8, 3: 1.1}
## A family's base pitch (Hz, for its smallest titan) is picked between these.
FAMILY_PITCH: tuple[float, float] = (420.0, 760.0)
## The mouth shapes (two resonances in Hz).
VOWELS: list[tuple[float, float]] = [(800, 1200), (550, 1800), (320, 2400), (500, 900), (350, 750)]
## Pitch curves over one syllable, u from 0 to 1 (a share of the base pitch).
SHAPES: list[str] = ["shout", "yip", "ask", "growl"]


def titans() -> list[dict]:
    return json.loads(TITANS_FILE.read_text())["titans"] + json.loads(NEW_FILE.read_text())["titans"] + json.loads(FUSIONS_FILE.read_text())["titans"]


def family_of(titan_id: str, all_titans: list[dict]) -> str:
    """The first titan of `titan_id`'s line (walks evolves_to back), or its FAMILIES entry."""
    if titan_id in FAMILIES:
        return FAMILIES[titan_id]
    parent = {t["evolves_to"]: t["id"] for t in all_titans if t.get("evolves_to")}
    at = titan_id
    while at in parent:
        at = parent[at]
    return at


def size_of(titan: dict) -> int:
    return int(np.clip(SIZES.get(titan["id"], titan.get("stage", 1)), 1, 3))


def seeded(*parts: str) -> np.random.Generator:
    return np.random.default_rng([zlib.crc32("/".join(parts).encode())])


def family_voice(family: str) -> dict:
    """What every titan of `family` shares."""
    r = seeded("family", family)
    return {
        "pitch": float(r.uniform(*FAMILY_PITCH)),
        "vowel": VOWELS[int(r.integers(len(VOWELS)))],
        "shape": SHAPES[int(r.integers(len(SHAPES)))],
        "syllables": int(r.integers(1, 3)),
        "brightness": float(r.uniform(0.6, 1.4)),
    }


def curve(shape: str, u: np.ndarray) -> np.ndarray:
    """The pitch over one syllable (u 0..1), as a share of the base pitch."""
    if shape == "shout":
        return 1.0 + 0.5 * np.sin(np.minimum(u * 2.5, 1.0) * np.pi / 2) - 0.6 * np.maximum(u - 0.55, 0)
    if shape == "yip":
        return 1.0 + 0.7 * np.exp(-u * 6.0) - 0.2 * u
    if shape == "ask":
        return 0.85 + 0.55 * u ** 1.5
    return 1.15 - 0.45 * u ** 0.8


def resonance(freq: np.ndarray, centre: float, width: float) -> np.ndarray:
    return 1.0 / (1.0 + ((freq - centre) / width) ** 2)


def voice(f0: np.ndarray, vowel: tuple[float, float], brightness: float) -> np.ndarray:
    """Harmonics of the pitch curve f0 (Hz per sample), each as loud as the mouth lets through."""
    phase = 2 * np.pi * np.cumsum(f0) / mm.RATE
    out = np.zeros_like(f0)
    top = float(np.max(f0))
    for k in range(1, int(mm.RATE * 0.45 / top) + 1):
        fk = f0 * k
        gain = (resonance(fk, vowel[0], 160 * brightness) + 0.7 * resonance(fk, vowel[1], 260 * brightness)
                + 0.08 / k)
        out += gain * np.sin(phase * k) / k ** (1.1 / brightness)
    return out


def make_cry(titan: dict, all_titans: list[dict]) -> np.ndarray:
    if titan.get("from"):
        return make_fused_cry(titan, all_titans)
    return mm.finish_sfx(make_voice(titan, all_titans))


def make_fused_cry(titan: dict, all_titans: list[dict]) -> np.ndarray:
    """Both parents at once: the first calls, the second falls in before it is done, as big as the fused titan is."""
    first, second = ({**next(t for t in all_titans if t["id"] == part), "stage": titan["stage"]} for part in titan["from"])
    one, two = make_voice(first, all_titans), make_voice(second, all_titans)
    late = mm.seconds(LENGTH_OF_SIZE[size_of(titan)] * 0.34)
    out = np.zeros(max(one.size, two.size + late))
    out[: one.size] += one / max(float(np.max(np.abs(one))), 1e-9)
    out[late: late + two.size] += two / max(float(np.max(np.abs(two))), 1e-9)
    return mm.finish_sfx(out)


def make_voice(titan: dict, all_titans: list[dict]) -> np.ndarray:
    tid = titan["id"]
    kind = titan.get("type", "")
    family = family_of(tid, all_titans)
    fam = family_voice(family)
    size = size_of(titan)
    own = seeded("titan", tid)
    mm.rng = seeded("noise", tid)
    length = LENGTH_OF_SIZE[size] * float(own.uniform(0.95, 1.05))
    n = mm.seconds(length)
    t = mm.times(n)
    base = fam["pitch"] * PITCH_OF_SIZE[size] * float(own.uniform(0.88, 1.12))
    # Syllables: the family's count, one more for a big titan's roar.
    syllables = fam["syllables"] + (1 if size == 3 and fam["syllables"] == 1 else 0)
    u_all = t / length
    u = (u_all * syllables) % 1.0
    which = np.floor(u_all * syllables)
    f0 = base * curve(fam["shape"], u) * (1.0 - 0.08 * which)
    wobble_depth, wobble_rate = 0.02, float(own.uniform(5.0, 7.0))
    if kind == "water":
        wobble_depth, wobble_rate = 0.07, float(own.uniform(8.0, 11.0))
    f0 = f0 * (1.0 + wobble_depth * np.sin(2 * np.pi * wobble_rate * t))
    if kind == "storm":
        f0 = f0 * (1.0 + 0.015 * np.sign(np.sin(2 * np.pi * 31 * t)))
    tone = voice(f0, fam["vowel"], fam["brightness"] * (1.3 if kind == "storm" else 1.0))
    if size >= 2:
        sub_phase = 2 * np.pi * np.cumsum(f0 * 0.5) / mm.RATE
        tone += (0.25 if size == 2 else 0.5) * np.sin(sub_phase)
    # Each syllable rises fast and falls away; the whole cry fades at the end.
    syl_env = np.clip(u / 0.06, 0, 1) * (1.0 - u) ** 0.5
    env = syl_env * np.clip((1.0 - u_all) / 0.15, 0, 1)
    out = tone / max(float(np.max(np.abs(tone))), 1e-9)
    breath = mm.band(mm.noise(n), fam["vowel"][0] * 0.7, fam["vowel"][1] * 1.6)
    breath /= max(float(np.max(np.abs(breath))), 1e-9)
    breath_amount = {"nature": 0.35, "fire": 0.3}.get(kind, 0.12) + 0.1 * (size - 1)
    out = out * (1.0 - 0.3 * breath_amount) + breath * breath_amount
    if kind == "fire":
        crackle = (mm.rng.random(n) < 0.004) * mm.rng.uniform(-1, 1, n)
        out = out * (1.0 + 0.5 * mm.band(mm.noise(n), 30, 120) / 3.0) + 0.6 * crackle
    if kind == "water":
        bubbles = sum(np.sin(2 * np.pi * (900 + 600 * k) * t * (1 + 2 * ((t * (3 + k)) % 0.25)))
                      * np.clip(np.sin(2 * np.pi * (3 + k) * t), 0, 1) ** 8 for k in range(3))
        out = out + 0.12 * bubbles
    if kind == "storm":
        zap_n = mm.seconds(0.12)
        zap = mm.band(mm.noise(zap_n), 2500, 9000) * np.exp(-mm.times(zap_n) / 0.03)
        out[:zap_n] += 0.7 * zap / max(float(np.max(np.abs(zap))), 1e-9)
    if kind == "cosmic":
        shimmer = np.sin(2 * np.pi * base * 3.01 * t) * np.sin(2 * np.pi * 5.5 * t) ** 2
        out = out * (0.85 + 0.15 * np.sin(2 * np.pi * base * 1.5 * t)) + 0.2 * shimmer
    out = out * env
    if tid in VILLAINS:
        out = stutter(out)
    return reverb(out, 0.08 + 0.07 * size)


def stutter(signal: np.ndarray) -> np.ndarray:
    """A broken-radio cry: short bits repeat and the sound turns grainy."""
    out = signal.copy()
    piece = mm.seconds(0.045)
    for start in range(mm.seconds(0.1), out.size - 2 * piece, piece * 5):
        out[start + piece:start + 2 * piece] = out[start:start + piece]
    steps = 24.0
    return np.round(out / max(float(np.max(np.abs(out))), 1e-9) * steps) / steps


def reverb(signal: np.ndarray, seconds_long: float) -> np.ndarray:
    """A short room tail, so a cry rings a little (longer for a bigger titan)."""
    n = mm.seconds(seconds_long)
    tail = mm.noise(n) * np.exp(-mm.times(n) / (seconds_long / 4))
    tail[0] = 0.0
    wet = np.convolve(signal, tail * 0.04)
    out = np.zeros(wet.size)
    out[: signal.size] = signal
    return out + wet


def cry_names() -> list[str]:
    return [t["id"] for t in titans()]


def make(out: pathlib.Path, only: list[str]) -> None:
    folder = out / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    all_titans = titans()
    for titan in all_titans:
        if only and titan["id"] not in only and "cries" not in only:
            continue
        mm.write_ogg(folder / f"{titan['id']}.ogg", make_cry(titan, all_titans))
        print(f"made {FOLDER}/{titan['id']}.ogg")


def check(out: pathlib.Path) -> list[str]:
    """Every titan has a cry that is short and not too loud, and in each evolution line the next titan's
    cry lasts longer than the one before. Returns the problems found."""
    problems: list[str] = []
    all_titans = titans()
    seconds: dict[str, float] = {}
    for titan in all_titans:
        path = out / FOLDER / f"{titan['id']}.ogg"
        if not path.exists():
            problems.append(f"cry {titan['id']}: missing")
            continue
        data = mm.decode(path)
        peak = float(np.max(np.abs(data)))
        if peak >= 1.0 or 20 * np.log10(peak) > -0.5:
            problems.append(f"cry {titan['id']}: peaks at {20 * np.log10(peak):.2f} dBFS")
        seconds[titan["id"]] = data.shape[0] / mm.RATE
        if not 0.3 <= seconds[titan["id"]] <= 2.0:
            problems.append(f"cry {titan['id']}: {seconds[titan['id']]:.2f} s long, not 0.3 to 2")
    for titan in all_titans:
        nxt = titan.get("evolves_to")
        if nxt and titan["id"] in seconds and nxt in seconds and seconds[nxt] <= seconds[titan["id"]]:
            problems.append(f"cry {nxt}: not longer than {titan['id']}'s, which it evolves from")
    return problems
