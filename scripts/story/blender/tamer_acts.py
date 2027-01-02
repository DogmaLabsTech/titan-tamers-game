"""The tamer's hand-made acts, as plain numbers: build_tamer.py (act_pose()) turns each into a move, on top of the
captured idle. An act that plays once begins and ends on idle's first pose unless its keys say otherwise.

Channels, each a list of (seconds, value) keys joined by a smooth curve (build_tamer.track), or a function of the
seconds (for loops). x is the tamer's right, y forward, z up; metres and degrees.
- hips: the hips' shift. hip, chest: (lean forward, lean to the right, turn to the left), the chest's on top of the hips'.
- head: (chin up, tilt to the right, turn to the left), whatever the body does (it takes CARRY of the body's turn).
- wrist_R, wrist_L: where the wrist goes, against the chest at rest (`world`: against the ground); None is idle's own.
- elbow_R, elbow_L: which way the elbow points. hand_R, hand_L: (roll towards palm forwards, bend back at the wrist, bend sideways towards the thumb).
  flat_R, flat_L: how far the hand lies flat on a wall ahead instead, fingers up.
- curl_R, curl_L: the fingers' curl; None is idle's own. index_R, index_L: the index finger's, where it is not the others'.
- shrug_R, shrug_L: degrees the shoulder lifts by itself (under 0 it drops), besides what the arm asks of it.
- foot_R, foot_L: the ankle's shift. heel_R, heel_L: the heel's lift over the toe; toe_R, toe_L: the toes' over the heel.
The left side's vectors are the right's mirrored: write them as if for the right."""

import math
from collections.abc import Callable
from dataclasses import dataclass, field

from mathutils import Vector

from tamer_body import ease


@dataclass
class Act:
    seconds: float
    keys: dict = field(default_factory=dict)
    loop: bool = False
    ## The wrists' keys are against the ground, not the chest.
    world: bool = False


## The share of the body's lean and turn the head goes along with.
CARRY = 0.25


def v(x: float, y: float, z: float) -> Vector:
    return Vector((x, y, z))


def both(**channels: "list | Callable") -> dict:
    """The same keys for the right and the left side."""
    return {"%s_%s" % (name, tag): keys for name, keys in channels.items() for tag in "RL"}


def wave(middle: Vector, swing: Vector, seconds: float, late: float = 0.0) -> Callable:
    """Round and round between middle - swing and middle + swing, once in `seconds`, `late` of a turn behind."""
    return lambda s: middle + swing * math.sin(2.0 * math.pi * (s / seconds - late))


PUSH = 1.6
## Seconds of the loop of reading a message, and of looking over a map.
READ = 3.2
MAP = 4.0
FALL = 0.7
## Seconds of the fight's loops: ready, aiming the ball, watching it rock, cheering.
READY = 1.6
AIM = 1.4
WATCH = 1.48
CHEER = 1.1

## The fight's ready stance: left foot ahead, knees soft, the body a little side on, loose fists up. Every fight act
## starts from it and comes back to it.
STANCE: dict = {
    "hips": v(0.0, -0.015, -0.050),
    "hip": v(5, 0, -16),
    "chest": v(5, 0, -4),
    "head": v(2, 0, 6),
    "wrist_R": v(0.235, 0.170, 0.985),
    "wrist_L": v(0.215, 0.250, 1.050),
    "elbow_R": v(0.8, -0.7, -0.5),
    "elbow_L": v(0.8, -0.6, -0.6),
    "hand_R": v(10, 0, 0),
    "hand_L": v(10, 0, 0),
    "curl_R": 62.0,
    "curl_L": 62.0,
    "foot_R": v(0.045, -0.150, 0.0),
    "foot_L": v(0.030, 0.105, 0.0),
    "heel_R": 9.0,
    "heel_L": 0.0,
}


def fight(seconds: float, stays: bool = False, **channels: list) -> Act:
    """An act in a fight: every channel starts in STANCE and is back there at the end (`stays`: it holds its last key
    instead). A channel left out stays in STANCE."""
    keys: dict = {}
    for name, rest in STANCE.items():
        own = channels.pop(name, [])
        end = [(seconds, own[-1][1] if stays and own else rest)]
        keys[name] = [(0.0, rest)] + own + end
    keys.update(channels)
    return Act(seconds, keys)


def fight_loop(seconds: float, **channels: Callable) -> Act:
    """A loop in a fight: a channel left out stays in STANCE."""
    keys = {name: (lambda s, rest=rest: rest) for name, rest in STANCE.items()}
    keys.update(channels)
    return Act(seconds, keys, loop=True)


def hop(seconds: float, height: float, low: float) -> Callable:
    """The height over the ground of one jump each `seconds` (`low`: the knees' give between two), and of the feet."""
    def body(s: float) -> float:
        u = (s / seconds) % 1.0
        return height * 4.0 * (u - 0.25) * (0.85 - u) / 0.36 if 0.25 < u < 0.85 else -low * math.sin(math.pi * ((u + 0.15) % 1.0) / 0.40) ** 2
    return body


def nudge(s: float, at: float, length: float) -> float:
    """A soft rise to 1 and back, `length` seconds long, around `at`."""
    return math.sin(math.pi * (s - at + length / 2.0) / length) ** 2 if abs(s - at) < length / 2.0 else 0.0


def press(s: float) -> float:
    """The finger on the phone: two taps, a rest, one more, once in READ seconds."""
    return nudge(s, 0.45, 0.40) + nudge(s, 0.95, 0.40) + nudge(s, 2.75, 0.44)


def reading(s: float) -> float:
    """How far the tapping hand is drawn back from the phone, to read what came up: between the taps."""
    return ease((s - 1.18) / 0.35) * (1.0 - ease((s - 2.25) / 0.32))


def heave(s: float) -> float:
    """The shove, twice in PUSH seconds: -0.35 loading, a quick drive to 1, a trembling hold, a slip back."""
    u = (s / PUSH * 2.0) % 1.0
    drive = ease((u - 0.18) / 0.20) * (1.0 - ease((u - 0.66) / 0.24))
    load = math.sin(math.pi * min(u / 0.24, 1.0)) ** 2 if u < 0.24 else 0.0
    return drive * (1.0 - 0.06 * math.sin(6.0 * math.pi * u)) - 0.35 * load


ACTS: dict = {
    # Bored: a big stretch, up on the toes, leaning back into it, then the arms drop out to the sides.
    "stretch": Act(3.5, {
        "hips": [(0.0, v(0, 0, 0)), (0.40, v(0, -0.004, -0.022)), (1.25, v(0, 0.006, 0.048)), (2.00, v(0, 0.004, 0.045)), (2.60, v(0, -0.004, -0.018)), (3.05, v(0, 0, -0.004)), (3.5, v(0, 0, 0))],
        "hip": [(0.0, v(0, 0, 0)), (1.25, v(4, 0, 0)), (2.0, v(4, 0, 0)), (2.7, v(0, 0, 0)), (3.5, v(0, 0, 0))],
        "chest": [(0.0, v(0, 0, 0)), (0.42, v(9, 0, 0)), (1.30, v(-15, 0, 0)), (1.65, v(-16, 5, 0)), (2.05, v(-14, -5, 0)), (2.62, v(9, 0, 0)), (3.05, v(-1.5, 0, 0)), (3.5, v(0, 0, 0))],
        "head": [(0.0, v(0, 0, 0)), (0.45, v(-13, 0, 0)), (1.35, v(20, 0, 0)), (1.70, v(18, 7, 0)), (2.10, v(16, -7, 0)), (2.70, v(-10, 0, 0)), (3.15, v(2, 0, 0)), (3.5, v(0, 0, 0))],
        **both(wrist=[(0.0, None), (0.42, v(0.20, 0.20, 0.90)), (0.85, v(0.27, 0.27, 1.27)), (1.30, v(0.245, 0.04, 1.655)), (2.05, v(0.262, -0.01, 1.652)), (2.38, v(0.53, 0.0, 1.42)), (2.72, v(0.42, 0.02, 0.96)), (3.05, v(0.280, 0.05, 0.80)), (3.5, None)],
               elbow=[(0.0, v(1, -0.6, -0.4)), (3.5, v(1, -0.6, -0.4))],
               hand=[(0.0, v(0, 0, 0)), (1.25, v(60, 34, 0)), (2.0, v(60, 38, 0)), (2.5, v(20, -20, 0)), (3.5, v(0, 0, 0))],
               curl=[(0.0, None), (0.45, 62.0), (1.05, 70.0), (1.40, 8.0), (2.0, 6.0), (2.6, 20.0), (3.5, None)],
               heel=[(0.0, 0.0), (0.55, 0.0), (1.30, 29.0), (2.0, 27.0), (2.5, 0.0), (3.5, 0.0)]),
    }),
    # Hands on hips, a look down at the shoe, four quick taps of the toes, and up again.
    "tap": Act(3.3, {
        "hips": [(0.0, v(0, 0, 0)), (0.40, v(-0.022, 0, -0.017)), (0.60, v(-0.034, 0, -0.020)), (2.50, v(-0.034, 0, -0.020)), (2.75, v(-0.020, 0, -0.015)), (3.3, v(0, 0, 0))],
        "hip": [(0.0, v(0, 0, 0)), (0.55, v(0, -3.5, 5)), (2.55, v(0, -3.5, 5)), (3.3, v(0, 0, 0))],
        "chest": [(0.0, v(0, 0, 0)), (0.60, v(5, 4, 6)), (2.40, v(4, 4, 6)), (3.3, v(0, 0, 0))],
        "head": [(0.0, v(0, 0, 0)), (0.30, v(4, 0, 0)), (0.76, v(-18, 4, -12)), (0.92, v(-13, 4, -12)), (1.04, v(-23, 4, -12)), (1.24, v(-13, 5, -12)), (1.36, v(-23, 5, -12)), (1.56, v(-13, 5, -12)), (1.68, v(-23, 5, -12)), (1.88, v(-13, 5, -12)), (2.01, v(-23, 5, -12)), (2.18, v(-19, 5, -12)), (2.55, v(5, -3, 6)), (3.3, v(0, 0, 0))],
        **both(wrist=[(0.0, None), (0.28, v(0.31, 0.06, 0.86)), (0.62, v(0.232, 0.004, 0.930)), (2.55, v(0.232, 0.004, 0.930)), (2.88, v(0.33, 0.04, 0.84)), (3.3, None)],
               elbow=[(0.0, v(1, -0.45, 0)), (3.3, v(1, -0.45, 0))],
               hand=[(0.0, v(0, 0, 0)), (0.62, v(30, 30, 0)), (2.55, v(30, 30, 0)), (3.3, v(0, 0, 0))],
               curl=[(0.0, None), (0.6, 66.0), (2.55, 66.0), (3.3, None)]),
        "foot_R": [(0.0, v(0, 0, 0)), (0.45, v(0.012, 0.055, 0.030)), (0.70, v(0.018, 0.085, 0)), (2.45, v(0.018, 0.085, 0)), (2.70, v(0.010, 0.045, 0.026)), (3.0, v(0, 0, 0)), (3.3, v(0, 0, 0))],
        "toe_R": [(0.0, 0.0), (0.74, 0.0), (0.88, 50.0), (0.95, 51.0), (1.03, 0.0), (1.08, 0.0), (1.20, 50.0), (1.27, 51.0), (1.35, 0.0), (1.40, 0.0), (1.52, 50.0), (1.59, 51.0), (1.67, 0.0), (1.72, 0.0), (1.84, 52.0), (1.91, 53.0), (2.00, 0.0), (3.3, 0.0)],
    }),
    # Hands flat on what stands in the way, the body one long slant behind them: loads up, heaves with all it has, the back
    # foot scraping, and slips back.
    "push": Act(PUSH, {
        "hips": lambda s: v(0, -0.322 + 0.044 * heave(s), -0.165 + 0.020 * heave(s)),
        "hip": lambda s: v(21 + 3 * heave(s), 0, -6),
        "chest": lambda s: v(15 + 5 * heave(s), 0, 3),
        "head": lambda s: v(14 - 15 * heave(s + 0.05), 3 * heave(s), 0),
        **both(wrist=lambda s: v(0.170, 0.288, 1.090),
               elbow=lambda s: v(1, -0.1, -0.75),
               flat=lambda s: 1.0,
               curl=lambda s: 4.0),
        "foot_R": lambda s: v(0.020, -0.740 - 0.030 * heave(s), 0.0),
        "heel_R": lambda s: 34.0 + 9.0 * heave(s),
        "foot_L": lambda s: v(0, -0.285, 0),
        "heel_L": lambda s: 8.0 * heave(s),
    }, loop=True, world=True),
    # Dropping: arms out and circling for balance, legs hanging, one ahead.
    "fall": Act(FALL, {
        "hips": lambda s: v(0, 0, 0.0),
        "hip": lambda s: v(4, 0, 0),
        "chest": wave(v(8, 0, 0), v(0, 4, 3), FALL),
        "head": lambda s: v(-14, 0, 0),
        "wrist_R": lambda s: v(0.50 + 0.03 * math.cos(2 * math.pi * s / FALL), 0.00 + 0.09 * math.sin(2 * math.pi * s / FALL), 1.53 + 0.07 * math.cos(2 * math.pi * s / FALL)),
        "wrist_L": lambda s: v(0.50 - 0.03 * math.cos(2 * math.pi * s / FALL), 0.00 - 0.09 * math.sin(2 * math.pi * s / FALL), 1.53 - 0.07 * math.cos(2 * math.pi * s / FALL)),
        **both(elbow=lambda s: v(0.3, -0.8, -0.6), hand=lambda s: v(20, 12, 0), curl=lambda s: 4.0),
        "foot_R": wave(v(0.07, 0.15, 0.17), v(0, 0.03, 0.01), FALL),
        "foot_L": wave(v(0.07, -0.12, 0.10), v(0, -0.03, 0.01), FALL),
        "heel_R": lambda s: 12.0,
        "heel_L": lambda s: 34.0,
    }, loop=True),
    # Landing: down into the knees, arms swinging through, up past standing and settle.
    "touchdown": Act(1.0, {
        "hips": [(0.0, v(0, 0, -0.03)), (0.13, v(0, -0.060, -0.225)), (0.27, v(0, -0.058, -0.220)), (0.50, v(0, -0.010, -0.030)), (0.66, v(0, 0.004, 0.018)), (0.82, v(0, 0, -0.010)), (1.0, v(0, 0, 0))],
        "hip": [(0.0, v(4, 0, 0)), (0.15, v(20, 0, 0)), (0.27, v(20, 0, 0)), (0.66, v(-2, 0, 0)), (1.0, v(0, 0, 0))],
        "chest": [(0.0, v(6, 0, 0)), (0.18, v(22, 0, 0)), (0.30, v(21, 0, 0)), (0.68, v(-6, 0, 0)), (0.86, v(1.5, 0, 0)), (1.0, v(0, 0, 0))],
        "head": [(0.0, v(-12, 0, 0)), (0.20, v(-6, 0, 0)), (0.55, v(8, 0, 0)), (0.80, v(-3, 0, 0)), (1.0, v(0, 0, 0))],
        **both(wrist=[(0.0, v(0.50, 0.03, 1.42)), (0.15, v(0.40, 0.18, 0.95)), (0.30, v(0.38, 0.14, 0.93)), (0.62, v(0.33, -0.02, 0.84)), (1.0, None)],
               elbow=[(0.0, v(0.5, -0.8, -0.4)), (1.0, v(0.5, -0.8, -0.4))],
               heel=[(0.0, 0.0), (0.44, 0.0), (0.66, 11.0), (0.84, 0.0), (1.0, 0.0)],
               curl=[(0.0, 4.0), (0.2, 24.0), (1.0, None)]),
    }),
    # "No room": the forearms crossed in front and both flat hands swept out wide, a smaller cross and out again, the head
    # shaking quickly all the while; a shrug to end on.
    "no": Act(1.7, {
        "hips": [(0.0, v(0, 0, 0)), (0.20, v(0, 0.010, -0.034)), (0.46, v(0, -0.014, -0.008)), (0.64, v(0, 0.004, -0.022)), (0.84, v(0, -0.012, -0.008)), (1.24, v(0, -0.010, -0.010)), (1.7, v(0, 0, 0))],
        "chest": [(0.0, v(0, 0, 0)), (0.20, v(10, 0, 0)), (0.44, v(-6, 0, 0)), (0.64, v(5, 0, 0)), (0.84, v(-5, 0, 0)), (1.24, v(-4, 0, 0)), (1.7, v(0, 0, 0))],
        "head": [(0.0, v(0, 0, 0)), (0.17, v(-8, 0, 33)), (0.35, v(-6, 0, -35)), (0.53, v(-4, 0, 34)), (0.71, v(-5, 0, -33)), (0.88, v(-3, 0, 22)), (1.03, v(-1, 0, -10)), (1.24, v(5, 10, 0)), (1.7, v(0, 0, 0))],
        "wrist_R": [(0.0, None), (0.08, v(0.265, 0.190, 0.930)), (0.20, v(-0.058, 0.272, 1.102)), (0.44, v(0.335, 0.285, 1.090)), (0.64, v(0.060, 0.290, 1.080)), (0.84, v(0.330, 0.275, 1.050)), (1.20, v(0.330, 0.200, 1.100)), (1.7, None)],
        "wrist_L": [(0.0, None), (0.08, v(0.265, 0.200, 0.940)), (0.20, v(-0.030, 0.345, 1.140)), (0.44, v(0.335, 0.285, 1.090)), (0.64, v(0.060, 0.330, 1.100)), (0.84, v(0.330, 0.275, 1.050)), (1.20, v(0.330, 0.200, 1.100)), (1.7, None)],
        **both(elbow=[(0.0, v(0.8, -0.5, -0.8)), (1.7, v(0.8, -0.5, -0.8))],
               hand=[(0.0, v(0, 0, 0)), (0.20, v(40, 0, 0)), (0.46, v(55, 34, 0)), (0.86, v(50, 30, 0)), (1.20, v(-80, 20, 0)), (1.7, v(0, 0, 0))],
               curl=[(0.0, None), (0.20, 8.0), (1.24, 6.0), (1.7, None)]),
        **both(shrug=[(0.0, 0.0), (0.88, 0.0), (1.20, 15.0), (1.34, 14.0), (1.7, 0.0)]),
    }),
    # ------------------------------------------------------------ in a fight
    # On guard: a light bounce in the knees, the fists breathing with it.
    "ready": fight_loop(READY, **{
        # Never still: it bounces on its knees, twice a round, and goes from one foot to the other, once.
        "hips": lambda s: v(0.016 * math.sin(2.0 * math.pi * s / READY), -0.015, -0.058 + 0.016 * math.sin(4.0 * math.pi * s / READY)),
        "chest": lambda s: v(5 + 1.8 * math.sin(4.0 * math.pi * (s / READY - 0.05)), -1.8 * math.sin(2.0 * math.pi * s / READY), -4 + 2.0 * math.sin(2.0 * math.pi * s / READY)),
        "head": lambda s: v(2 - 1.2 * math.sin(4.0 * math.pi * (s / READY - 0.09)), 1.6 * math.sin(2.0 * math.pi * s / READY), 6),
        "wrist_R": wave(v(0.235, 0.170, 0.985), v(0.004, 0.010, 0.022), READY / 2.0, 0.20),
        "wrist_L": wave(v(0.215, 0.250, 1.050), v(0.004, 0.010, 0.022), READY / 2.0, 0.28),
        "heel_R": wave(v(10, 0, 0), v(5, 0, 0), READY / 2.0),
    }),
    # Calls an attack: draws the arm in, then flings it out at the foe, up on the front foot.
    "point": fight(1.0,
        hips=[(0.12, v(0, -0.050, -0.070)), (0.27, v(0, 0.085, -0.055)), (0.68, v(0, 0.078, -0.050))],
        hip=[(0.12, v(2, 0, -26)), (0.27, v(10, 0, 6)), (0.68, v(10, 0, 5))],
        chest=[(0.12, v(1, 0, -14)), (0.28, v(11, 0, 12)), (0.68, v(10, 0, 11))],
        head=[(0.12, v(-2, 0, 10)), (0.28, v(3, 0, -2)), (0.68, v(2, 0, -2))],
        wrist_R=[(0.12, v(0.300, 0.030, 1.140)), (0.27, v(0.130, 0.470, 1.340)), (0.35, v(0.140, 0.460, 1.350)), (0.68, v(0.140, 0.460, 1.345))],
        elbow_R=[(0.12, v(0.8, -0.8, 0.0)), (0.27, v(0.6, 0, -0.8)), (0.68, v(0.6, 0, -0.8))],
        hand_R=[(0.12, v(30, 0, 0)), (0.27, v(80, -4, 0)), (0.68, v(80, -4, 0))],
        curl_R=[(0.12, 66.0), (0.24, 78.0), (0.68, 78.0)],
        index_R=[(0.0, 62.0), (0.12, 62.0), (0.25, 0.0), (0.70, 0.0), (1.0, 62.0)],
        wrist_L=[(0.13, v(0.200, 0.280, 1.060)), (0.29, v(0.250, 0.090, 0.955)), (0.68, v(0.250, 0.098, 0.955))],
        heel_R=[(0.12, 0.0), (0.29, 34.0), (0.68, 32.0)]),
    # Something out of the bag: the hand goes back to it, comes round with the thing and holds it up.
    "item": fight(1.25,
        hips=[(0.28, v(0, -0.030, -0.060)), (0.62, v(0, 0.020, -0.025)), (0.95, v(0, 0.018, -0.028))],
        hip=[(0.28, v(4, 0, -26)), (0.62, v(3, 0, -4)), (0.95, v(3, 0, -4))],
        chest=[(0.28, v(6, 7, -18)), (0.62, v(-5, -3, 6)), (0.95, v(-4, -3, 5))],
        head=[(0.28, v(-6, 6, -22)), (0.62, v(13, 0, -2)), (0.95, v(11, 0, -2))],
        wrist_R=[(0.16, v(0.350, -0.050, 0.980)), (0.30, v(0.285, -0.140, 1.010)), (0.45, v(0.360, 0.120, 1.120)), (0.64, v(0.200, 0.270, 1.560)), (0.95, v(0.200, 0.265, 1.545))],
        elbow_R=[(0.30, v(1, -0.5, 0.0)), (0.64, v(0.9, 0.2, -0.6)), (0.95, v(0.9, 0.2, -0.6))],
        hand_R=[(0.30, v(-20, 0, 0)), (0.64, v(20, 10, 0)), (0.95, v(20, 10, 0))],
        curl_R=[(0.26, 14.0), (0.34, 46.0), (0.95, 46.0)]),
    # Calls the titan back: the ball held out at it, a hard pull home as the light comes in.
    "recall": fight(0.85,
        hips=[(0.14, v(0, 0.045, -0.060)), (0.34, v(0, 0.045, -0.058)), (0.52, v(0, -0.060, -0.075))],
        hip=[(0.14, v(7, 0, 2)), (0.34, v(7, 0, 2)), (0.52, v(0, 0, -24))],
        chest=[(0.14, v(6, 0, 10)), (0.34, v(6, 0, 10)), (0.52, v(-2, 0, -12))],
        head=[(0.34, v(-2, 0, -2)), (0.52, v(0, 0, 10))],
        wrist_R=[(0.14, v(0.150, 0.455, 1.200)), (0.34, v(0.150, 0.460, 1.205)), (0.50, v(0.260, 0.060, 1.130)), (0.60, v(0.250, 0.080, 1.110))],
        elbow_R=[(0.14, v(0.8, 0, -0.6)), (0.34, v(0.8, 0, -0.6)), (0.50, v(0.9, -0.6, -0.1))],
        curl_R=[(0.14, 46.0), (0.60, 46.0)],
        heel_R=[(0.14, 28.0), (0.34, 28.0), (0.52, 0.0)]),
    # Waits with the ball drawn back behind the shoulder, weighing it.
    "aim": fight_loop(AIM, **{
        "hips": wave(v(0, -0.055, -0.080), v(0.006, 0.036, 0.018), AIM),
        "hip": lambda s: v(-1, 0, -30),
        "chest": wave(v(-4, 3, -24), v(3.5, 1.0, 5.0), AIM, 0.08),
        "head": wave(v(2, 0, 16), v(1.0, 1.0, 0), AIM, 0.15),
        "wrist_R": wave(v(0.400, -0.100, 1.440), v(0.010, 0.040, 0.042), AIM, 0.12),
        "elbow_R": lambda s: v(1.0, -0.2, -0.45),
        "hand_R": lambda s: v(35, 24, 0),
        "curl_R": lambda s: 46.0,
        "wrist_L": wave(v(0.120, 0.410, 1.230), v(0, 0.010, 0.024), AIM, 0.2),
        "elbow_L": lambda s: v(0.9, 0, -0.6),
        "hand_L": lambda s: v(50, 6, 0),
        "curl_L": lambda s: 12.0,
        "heel_R": lambda s: 0.0,
        "heel_L": wave(v(12, 0, 0), v(8, 0, 0), AIM),
    }),
    # Lets it fly from "aim": gone at PITCH_GOES, a long follow-through over the front foot, then eyes on the ball.
    "pitch": Act(0.95, {
        "hips": [(0.0, v(0, -0.060, -0.075)), (0.08, v(0, -0.050, -0.085)), (0.24, v(0, 0.110, -0.075)), (0.46, v(0, 0.120, -0.085)), (0.95, v(0, 0, -0.080))],
        "hip": [(0.0, v(-1, 0, -30)), (0.18, v(6, 0, 8)), (0.40, v(14, 0, 22)), (0.95, v(10, 0, -10))],
        "chest": [(0.0, v(-4, 3, -24)), (0.08, v(-8, 4, -26)), (0.20, v(6, -3, 14)), (0.42, v(17, -4, 26)), (0.95, v(10, 0, -3))],
        "head": [(0.0, v(2, 0, 16)), (0.20, v(2, 0, -4)), (0.42, v(8, 0, -14)), (0.95, v(4, 0, 5))],
        "wrist_R": [(0.0, v(0.400, -0.100, 1.440)), (0.08, v(0.400, -0.120, 1.440)), (0.18, v(0.250, 0.300, 1.600)), (0.28, v(0.080, 0.450, 1.300)), (0.44, v(-0.020, 0.330, 0.990)), (0.95, v(0.110, 0.240, 1.090))],
        "elbow_R": [(0.0, v(1.0, -0.2, -0.45)), (0.18, v(1.0, 0.1, 0.0)), (0.44, v(0.9, 0.1, 0.3)), (0.95, v(0.8, -0.5, -0.7))],
        "hand_R": [(0.0, v(35, 24, 0)), (0.18, v(45, -10, 0)), (0.30, v(50, -26, 0)), (0.95, v(20, 0, 0))],
        "curl_R": [(0.0, 46.0), (0.14, 40.0), (0.20, 6.0), (0.44, 10.0), (0.95, 68.0)],
        "wrist_L": [(0.0, v(0.120, 0.410, 1.230)), (0.20, v(0.280, 0.140, 1.050)), (0.44, v(0.320, -0.100, 1.000)), (0.95, v(0.110, 0.240, 1.090))],
        "elbow_L": [(0.0, v(0.9, 0, -0.6)), (0.30, v(0.8, -0.8, 0.0)), (0.95, v(0.8, -0.5, -0.7))],
        "hand_L": [(0.0, v(50, 6, 0)), (0.95, v(20, 0, 0))],
        "curl_L": [(0.0, 12.0), (0.24, 60.0), (0.95, 68.0)],
        "foot_R": [(0.0, STANCE["foot_R"]), (0.95, STANCE["foot_R"])],
        "foot_L": [(0.0, STANCE["foot_L"]), (0.95, STANCE["foot_L"])],
        "heel_R": [(0.0, 0.0), (0.22, 40.0), (0.46, 46.0), (0.95, 14.0)],
        "heel_L": [(0.0, 10.0), (0.10, 12.0), (0.20, 0.0), (0.95, 0.0)],
    }),
    # Watches the ball rock: down in the knees, both fists under the chin, rocking along with it.
    "watch": fight_loop(WATCH, **{
        "hips": wave(v(0, 0.005, -0.090), v(0.030, 0.012, 0.007), WATCH),
        "hip": lambda s: v(10, 0, -8),
        "chest": wave(v(11, 0, -2), v(0, 4.5, 0), WATCH, 0.06),
        "head": wave(v(3, 0, 5), v(0, 3.0, 0), WATCH, 0.12),
        **both(wrist=wave(v(0.095, 0.245, 1.155), v(0, 0.004, 0.010), WATCH / 2.0),
               elbow=lambda s: v(0.7, -0.3, -0.9),
               hand=lambda s: v(30, 0, 0),
               curl=lambda s: 72.0),
        "heel_R": lambda s: 16.0,
    }),
    # Got it: down, up in the air with one fist high, lands, and pumps it twice.
    "caught": fight(1.5,
        hips=[(0.16, v(0, -0.010, -0.150)), (0.30, v(0, 0.010, 0.060)), (0.42, v(0, 0.010, 0.215)), (0.54, v(0, 0.010, 0.060)), (0.66, v(0, 0, -0.120)), (0.84, v(0, 0, -0.030)), (1.00, v(0, 0, -0.070)), (1.18, v(0, 0, -0.028))],
        hip=[(0.16, v(12, 0, -8)), (0.42, v(-5, 0, 0)), (0.66, v(8, 0, 0)), (1.18, v(0, 0, 0))],
        chest=[(0.16, v(18, 0, 0)), (0.42, v(-3, 0, 4)), (0.66, v(8, 0, 4)), (0.84, v(-7, -4, 10)), (1.00, v(3, 0, 2)), (1.18, v(-7, -4, 10))],
        head=[(0.16, v(-10, 0, 0)), (0.42, v(9, 0, 0)), (0.66, v(0, 0, 0)), (0.84, v(11, 0, 0)), (1.18, v(11, 0, 0))],
        wrist_R=[(0.16, v(0.270, 0.040, 0.900)), (0.40, v(0.230, 0.090, 1.700)), (0.66, v(0.380, 0.130, 1.300)), (0.84, v(0.300, 0.070, 1.680)), (1.00, v(0.390, 0.130, 1.380)), (1.18, v(0.300, 0.070, 1.680))],
        elbow_R=[(0.16, v(0.9, -0.7, 0)), (0.40, v(1, 0.1, -0.3)), (1.18, v(1, 0.1, -0.3))],
        curl_R=[(0.16, 78.0), (1.30, 78.0)],
        wrist_L=[(0.16, v(0.270, 0.040, 0.900)), (0.40, v(0.240, 0.090, 1.680)), (0.66, v(0.380, 0.150, 1.260)), (0.90, v(0.250, 0.180, 1.060)), (1.18, v(0.250, 0.170, 1.040))],
        elbow_L=[(0.16, v(0.9, -0.7, 0)), (0.40, v(1, 0.1, -0.3)), (0.66, v(1, 0.0, -0.4)), (0.90, v(0.8, -0.6, -0.5)), (1.18, v(0.8, -0.6, -0.5))],
        curl_L=[(0.16, 78.0), (1.30, 74.0)],
        foot_R=[(0.18, v(0.040, -0.080, 0)), (0.28, v(0.035, -0.070, 0.050)), (0.42, v(0.030, -0.080, 0.270)), (0.54, v(0.040, -0.070, 0.110)), (0.63, v(0.045, -0.060, 0)), (1.25, v(0.045, -0.060, 0))],
        foot_L=[(0.20, v(0.030, 0.050, 0)), (0.28, v(0.030, 0.040, 0.050)), (0.42, v(0.030, -0.030, 0.230)), (0.54, v(0.030, 0.030, 0.100)), (0.63, v(0.030, 0.050, 0)), (1.25, v(0.030, 0.050, 0))],
        heel_R=[(0.16, 0.0), (0.28, 36.0), (0.42, 40.0), (0.60, 14.0), (0.68, 0.0), (1.25, 0.0)],
        heel_L=[(0.16, 0.0), (0.28, 36.0), (0.42, 30.0), (0.60, 14.0), (0.68, 0.0), (1.25, 0.0)]),
    # It got out: a start backwards, then the arms drop and the head with them.
    "broke": fight(1.5,
        hips=[(0.13, v(0, -0.090, -0.035)), (0.36, v(0, -0.080, -0.050)), (0.74, v(0, -0.010, -0.060)), (1.15, v(0, -0.010, -0.058))],
        hip=[(0.13, v(-5, 0, -10)), (0.74, v(8, 0, -8)), (1.15, v(8, 0, -8))],
        chest=[(0.13, v(-10, 0, -4)), (0.36, v(-8, 0, -4)), (0.76, v(19, 0, 0)), (1.15, v(17, 0, 0))],
        head=[(0.13, v(4, 0, 4)), (0.36, v(4, 0, 4)), (0.80, v(-19, 0, 2)), (0.96, v(-18, 0, 9)), (1.12, v(-17, 0, -5))],
        **both(wrist=[(0.14, v(0.330, 0.210, 1.290)), (0.36, v(0.330, 0.200, 1.270)), (0.76, v(0.225, 0.130, 0.795)), (0.90, v(0.215, 0.080, 0.785)), (1.12, v(0.215, 0.090, 0.790))],
               elbow=[(0.14, v(0.9, -0.3, -0.7)), (1.12, v(0.9, -0.6, -0.2))],
               hand=[(0.14, v(60, 30, 0)), (0.36, v(60, 30, 0)), (0.76, v(0, 0, 0)), (1.12, v(0, 0, 0))],
               curl=[(0.14, 4.0), (0.36, 6.0), (0.76, 30.0), (1.12, 34.0)]),
        **both(shrug=[(0.0, 0.0), (0.13, 13.0), (0.36, 11.0), (0.78, -7.0), (1.15, -7.0), (1.5, 0.0)])),
    # Our titan is hit: turns away behind a raised arm, one eye on it, and squares up again.
    "flinch": fight(0.95,
        hips=[(0.11, v(-0.010, -0.085, -0.090)), (0.52, v(-0.010, -0.080, -0.085))],
        hip=[(0.11, v(2, 0, -26)), (0.52, v(2, 0, -26))],
        chest=[(0.11, v(7, 2, -16)), (0.20, v(4, 2, -18)), (0.52, v(8, 2, -15))],
        head=[(0.11, v(-10, 3, -4)), (0.52, v(-7, 2, 0))],
        wrist_L=[(0.10, v(0.085, 0.280, 1.415)), (0.52, v(0.088, 0.280, 1.398))],
        elbow_L=[(0.10, v(0.9, 0.2, -0.2)), (0.52, v(0.9, 0.2, -0.2))],
        hand_L=[(0.10, v(60, 10, 0)), (0.52, v(60, 10, 0))],
        wrist_R=[(0.11, v(0.250, 0.130, 1.000)), (0.52, v(0.250, 0.130, 1.000))],
        curl_L=[(0.10, 40.0), (0.52, 40.0)],
        heel_L=[(0.11, 12.0), (0.52, 12.0)],
        **both(shrug=[(0.0, 0.0), (0.11, 14.0), (0.52, 11.0), (0.95, 0.0)])),
    # Our titan goes down: both hands to the head, then one reaches out for it.
    "oh_no": fight(1.7,
        hips=[(0.22, v(0, -0.050, -0.035)), (0.80, v(0, -0.045, -0.045)), (1.10, v(0, 0.050, -0.075)), (1.40, v(0, 0.045, -0.070))],
        hip=[(0.22, v(-2, 0, -4)), (0.80, v(0, 0, -4)), (1.10, v(10, 0, 2)), (1.40, v(9, 0, 2))],
        chest=[(0.22, v(-8, 0, 0)), (0.80, v(-4, 0, 0)), (1.10, v(12, 0, 10)), (1.40, v(11, 0, 9))],
        head=[(0.22, v(6, 0, 2)), (0.80, v(-2, 0, 2)), (1.10, v(-6, 0, -2)), (1.40, v(-6, 0, -2))],
        wrist_L=[(0.24, v(0.215, 0.165, 1.600)), (0.80, v(0.215, 0.165, 1.595)), (1.10, v(0.230, 0.170, 1.060)), (1.40, v(0.230, 0.170, 1.050))],
        wrist_R=[(0.24, v(0.215, 0.165, 1.600)), (0.80, v(0.215, 0.165, 1.595)), (1.10, v(0.140, 0.450, 1.120)), (1.40, v(0.140, 0.445, 1.110))],
        elbow_R=[(0.24, v(1, 0.2, 0)), (0.80, v(1, 0.2, 0)), (1.10, v(0.8, 0, -0.6)), (1.40, v(0.8, 0, -0.6))],
        elbow_L=[(0.24, v(1, 0.2, 0)), (0.80, v(1, 0.2, 0)), (1.10, v(0.8, -0.6, -0.5)), (1.40, v(0.8, -0.6, -0.5))],
        hand_R=[(0.24, v(60, -14, 0)), (0.80, v(60, -14, 0)), (1.10, v(-20, 0, 0)), (1.40, v(-20, 0, 0))],
        hand_L=[(0.24, v(60, -14, 0)), (0.80, v(60, -14, 0)), (1.10, v(10, 0, 0))],
        curl_R=[(0.24, 26.0), (0.80, 26.0), (1.10, 8.0), (1.40, 8.0)],
        curl_L=[(0.24, 26.0), (0.80, 26.0), (1.10, 60.0)],
        **both(shrug=[(0.0, 0.0), (0.22, 7.0), (0.80, 6.0), (1.12, 0.0), (1.7, 0.0)])),
    # Won: jumps on the spot, both fists up, over and over.
    "cheer": fight_loop(CHEER, **{
        "hips": lambda s: v(0, 0, hop(CHEER, 0.17, 0.095)(s)),
        "hip": lambda s: v(1, 0, 0),
        "chest": lambda s: v(-7 - 30 * hop(CHEER, 0.17, 0.095)(s), 4 * math.sin(2 * math.pi * s / CHEER), 0),
        "head": lambda s: v(4, -4 * math.sin(2 * math.pi * s / CHEER), 0),
        **both(wrist=lambda s: v(0.265, 0.060 + 0.05 * math.cos(2 * math.pi * (s / CHEER - 0.05)), 1.600 - 0.085 * math.cos(2 * math.pi * (s / CHEER - 0.50))),
               elbow=lambda s: v(1, 0, -0.35),
               hand=lambda s: v(20, 0, 0),
               curl=lambda s: 78.0),
        "foot_R": lambda s: v(0.030, -0.030 - 0.35 * max(0.0, hop(CHEER, 0.17, 0.0)(s)), 1.10 * max(0.0, hop(CHEER, 0.17, 0.0)(s))),
        "foot_L": lambda s: v(0.030, 0.010 - 0.15 * max(0.0, hop(CHEER, 0.17, 0.0)(s)), 0.95 * max(0.0, hop(CHEER, 0.17, 0.0)(s))),
        "heel_R": lambda s: 190.0 * max(0.0, hop(CHEER, 0.17, 0.0)(s)),
        "heel_L": lambda s: 150.0 * max(0.0, hop(CHEER, 0.17, 0.0)(s)),
    }),
    # Lost: a long breath out, the shoulders and head go down and stay there.
    "slump": fight(1.8, stays=True,
        hips=[(0.35, v(0, -0.020, -0.020)), (1.05, v(0, 0.004, -0.040))],
        hip=[(0.35, v(-2, 0, -8)), (1.05, v(5, 0, 0))],
        chest=[(0.35, v(-7, 0, -4)), (1.10, v(21, 0, 0)), (1.40, v(19, 0, 0))],
        head=[(0.35, v(9, 0, 4)), (1.15, v(-25, 0, 0)), (1.40, v(-23, 3, 0))],
        **both(wrist=[(0.35, v(0.270, 0.110, 0.900)), (1.10, v(0.200, 0.150, 0.790)), (1.40, v(0.200, 0.135, 0.790))],
               elbow=[(0.35, v(0.9, -0.6, -0.3)), (1.10, v(0.9, -0.5, -0.1))],
               hand=[(1.10, v(-10, 0, 0))],
               curl=[(0.35, 40.0), (1.10, 24.0)]),
        foot_R=[(0.40, v(0.045, -0.090, 0.030)), (0.70, v(0.020, -0.010, 0))],
        foot_L=[(1.0, v(0.020, 0.010, 0))],
        heel_R=[(0.40, 14.0), (0.70, 0.0)],
        **both(shrug=[(0.0, 0.0), (0.35, 10.0), (1.08, -9.0), (1.8, -8.0)])),
    # ------------------------------------------------------------ with people and things
    # Listens: two nods and a small tilt of the head.
    "nod": Act(1.3, {
        "chest": [(0.0, v(0, 0, 0)), (0.10, v(-4, 0, 0)), (0.32, v(14, 0, 0)), (0.48, v(3, 0, 0)), (0.67, v(9, 0, 0)), (0.90, v(1, 0, 0)), (1.3, v(0, 0, 0))],
        "head": [(0.0, v(0, 0, 0)), (0.11, v(12, 0, 0)), (0.31, v(-37, 0, 0)), (0.48, v(6, 2, 0)), (0.67, v(-26, 3, 0)), (0.90, v(6, 4, 0)), (1.3, v(0, 0, 0))],
        "hips": [(0.0, v(0, 0, 0)), (0.32, v(0.012, 0, -0.016)), (0.48, v(0.012, 0, -0.004)), (0.67, v(0.012, 0, -0.014)), (0.95, v(0.008, 0, -0.002)), (1.3, v(0, 0, 0))],
    }),
    # Says something: one open hand comes up and turns over, the head goes along.
    "tell": Act(1.6, {
        "hips": [(0.0, v(0, 0, 0)), (0.40, v(-0.018, 0.010, -0.010)), (1.1, v(-0.018, 0.008, -0.010)), (1.6, v(0, 0, 0))],
        "chest": [(0.0, v(0, 0, 0)), (0.18, v(4, 0, 6)), (0.45, v(5, 4, -8)), (1.05, v(4, 4, -7)), (1.6, v(0, 0, 0))],
        "head": [(0.0, v(0, 0, 0)), (0.40, v(8, 8, 0)), (0.70, v(-7, 6, 0)), (0.98, v(5, 4, 0)), (1.6, v(0, 0, 0))],
        "wrist_R": [(0.0, None), (0.20, v(0.225, 0.180, 0.960)), (0.45, v(0.270, 0.330, 1.170)), (0.66, v(0.290, 0.345, 1.090)), (0.88, v(0.275, 0.335, 1.185)), (1.08, v(0.290, 0.320, 1.095)), (1.6, None)],
        "elbow_R": [(0.0, v(0.7, -0.6, -0.8)), (0.45, v(0.6, -0.5, -0.9)), (1.6, v(0.7, -0.6, -0.8))],
        "hand_R": [(0.0, v(0, 0, 0)), (0.45, v(-62, -10, 0)), (0.66, v(-74, -4, 0)), (0.88, v(-62, -10, 0)), (1.08, v(-74, -4, 0)), (1.6, v(0, 0, 0))],
        "curl_R": [(0.0, None), (0.36, 3.0), (1.08, 5.0), (1.6, None)],
        # The left one says a little of it too, a moment later.
        "wrist_L": [(0.0, None), (0.30, v(0.235, 0.130, 0.900)), (0.72, v(0.250, 0.210, 0.990)), (1.10, v(0.250, 0.195, 0.960)), (1.6, None)],
        "elbow_L": [(0.0, v(0.7, -0.6, -0.8)), (1.6, v(0.7, -0.6, -0.8))],
        "hand_L": [(0.0, v(0, 0, 0)), (0.72, v(-46, 0, 0)), (1.10, v(-46, 0, 0)), (1.6, v(0, 0, 0))],
        "curl_L": [(0.0, None), (0.66, 12.0), (1.10, 14.0), (1.6, None)],
    }),
    # Hello and goodbye: the upper arm lifts out of the shoulder and stays there, the forearm swings three times from the elbow, its palm
    # ahead by itself (no roll: the hinge brings it there), and the hand trails a little behind it (hand_R's third number).
    "wave": Act(2.0, {
        "hips": [(0.0, v(0, 0, 0)), (0.40, v(-0.016, 0, -0.004)), (1.45, v(-0.016, 0, -0.004)), (2.0, v(0, 0, 0))],
        "chest": [(0.0, v(0, 0, 0)), (0.18, v(2, 2, 0)), (0.48, v(-3, -6, 4)), (0.72, v(-3, -4, 4)), (0.94, v(-3, -6, 4)), (1.16, v(-3, -4, 4)), (1.38, v(-3, -5, 4)), (2.0, v(0, 0, 0))],
        "head": [(0.0, v(0, 0, 0)), (0.46, v(5, 5, 0)), (1.36, v(4, 5, 0)), (2.0, v(0, 0, 0))],
        "wrist_R": [(0.0, None), (0.20, v(0.330, 0.130, 1.030)), (0.46, v(0.472, 0.069, 1.426)), (0.68, v(0.319, 0.069, 1.450)), (0.90, v(0.472, 0.069, 1.426)), (1.12, v(0.319, 0.069, 1.450)), (1.34, v(0.452, 0.069, 1.436)), (1.62, v(0.345, 0.115, 1.060)), (2.0, None)],
        "elbow_R": [(0.0, v(0.9, -0.5, -0.6)), (0.46, v(0.564, 0.198, -0.802)), (1.34, v(0.564, 0.198, -0.802)), (2.0, v(0.9, -0.5, -0.6))],
        "hand_R": [(0.0, v(0, 0, 0)), (0.30, v(4, 0, -10)), (0.54, v(6, 6, -14)), (0.76, v(6, 2, 16)), (0.98, v(6, 6, -14)), (1.20, v(6, 2, 16)), (1.42, v(4, 4, -10)), (1.66, v(0, 0, 8)), (2.0, v(0, 0, 0))],
        "shrug_R": [(0.0, 0.0), (0.46, 5.0), (1.34, 5.0), (2.0, 0.0)],
        "curl_R": [(0.0, None), (0.40, 1.0), (0.68, 6.0), (0.90, 1.0), (1.12, 6.0), (1.40, 3.0), (2.0, None)],
    }),
    # Given something: both hands take it, then the right one lifts it high beside the head, the left fist on the hip.
    "hold_up": Act(2.4, {
        "hips": [(0.0, v(0, 0, 0)), (0.30, v(0, 0.010, -0.040)), (0.75, v(-0.016, 0.004, -0.004)), (1.70, v(-0.016, 0.004, -0.006)), (1.98, v(0, 0.002, -0.014)), (2.4, v(0, 0, 0))],
        "chest": [(0.0, v(0, 0, 0)), (0.30, v(9, 0, 0)), (0.75, v(-7, -7, 5)), (1.20, v(-6, -6, 4)), (1.70, v(-7, -7, 5)), (2.4, v(0, 0, 0))],
        "head": [(0.0, v(0, 0, 0)), (0.30, v(-16, 0, 0)), (0.75, v(14, 6, -26)), (1.08, v(14, 6, -26)), (1.36, v(7, 6, 0)), (1.70, v(7, 6, 0)), (2.05, v(-4, 0, 0)), (2.4, v(0, 0, 0))],
        "wrist_R": [(0.0, None), (0.28, v(0.085, 0.330, 1.030)), (0.40, v(0.080, 0.310, 1.040)), (0.58, v(0.380, 0.250, 1.300)), (0.78, v(0.480, 0.130, 1.600)), (0.92, v(0.475, 0.130, 1.565)), (1.70, v(0.475, 0.130, 1.575)), (1.86, v(0.440, 0.240, 1.300)), (2.02, v(0.340, 0.230, 1.060)), (2.4, None)],
        "wrist_L": [(0.0, None), (0.28, v(0.085, 0.330, 1.030)), (0.40, v(0.080, 0.310, 1.040)), (0.62, v(0.280, 0.130, 0.980)), (0.82, v(0.216, 0.008, 0.930)), (1.75, v(0.216, 0.008, 0.930)), (2.05, v(0.310, 0.050, 0.860)), (2.4, None)],
        "elbow_R": [(0.0, v(1, -0.4, -0.6)), (0.75, v(1, 0.1, -0.5)), (1.70, v(1, 0.1, -0.5)), (2.4, v(1, -0.4, -0.6))],
        "elbow_L": [(0.0, v(1, -0.4, -0.6)), (0.75, v(1, -0.45, 0)), (1.80, v(1, -0.45, 0)), (2.4, v(1, -0.4, -0.6))],
        "hand_R": [(0.0, v(0, 0, 0)), (0.28, v(-60, 0, 0)), (0.42, v(-60, 0, 0)), (0.78, v(80, 66, 0)), (1.70, v(80, 66, 0)), (2.05, v(-60, 0, 0)), (2.4, v(0, 0, 0))],
        "hand_L": [(0.0, v(0, 0, 0)), (0.28, v(-60, 0, 0)), (0.42, v(-60, 0, 0)), (0.82, v(30, 30, 0)), (1.75, v(30, 30, 0)), (2.4, v(0, 0, 0))],
        "curl_R": [(0.0, None), (0.28, 16.0), (0.44, 22.0), (1.70, 18.0), (2.4, None)],
        "curl_L": [(0.0, None), (0.28, 16.0), (0.44, 22.0), (0.80, 66.0), (1.75, 66.0), (2.4, None)],
        "heel_R": [(0.0, 0.0), (0.50, 0.0), (0.78, 16.0), (1.00, 4.0), (1.60, 4.0), (1.95, 0.0), (2.4, 0.0)],
    }),
    # Spotted: a jump on the spot, hands flying up, then on guard.
    "startle": Act(1.1, {
        "hips": [(0.0, v(0, 0, 0)), (0.07, v(0, 0, -0.050)), (0.17, v(0, -0.050, 0.060)), (0.24, v(0, -0.070, 0.070)), (0.34, v(0, -0.085, -0.085)), (0.55, v(0, -0.060, -0.045)), (0.80, v(0, -0.050, -0.045)), (1.1, v(0, 0, 0))],
        "chest": [(0.0, v(0, 0, 0)), (0.18, v(-19, 0, 0)), (0.36, v(-4, 0, 0)), (0.80, v(-1, 0, 0)), (1.1, v(0, 0, 0))],
        "head": [(0.0, v(0, 0, 0)), (0.18, v(10, 0, 0)), (0.40, v(-3, 0, 0)), (0.80, v(0, 0, 0)), (1.1, v(0, 0, 0))],
        **both(wrist=[(0.0, None), (0.18, v(0.400, 0.170, 1.330)), (0.32, v(0.380, 0.190, 1.290)), (0.55, v(0.250, 0.250, 1.180)), (0.80, v(0.240, 0.235, 1.100)), (1.1, None)],
               elbow=[(0.0, v(0.9, -0.4, -0.7)), (1.1, v(0.9, -0.4, -0.7))],
               hand=[(0.0, v(0, 0, 0)), (0.18, v(78, 46, 0)), (0.34, v(80, 56, 0)), (0.80, v(76, 48, 0)), (1.1, v(0, 0, 0))],
               curl=[(0.0, None), (0.18, 0.0), (0.34, 4.0), (0.80, 12.0), (1.1, None)]),
        "foot_R": [(0.0, v(0, 0, 0)), (0.12, v(0.010, -0.010, 0.020)), (0.22, v(0.030, -0.090, 0.100)), (0.32, v(0.040, -0.110, 0)), (0.80, v(0.040, -0.110, 0)), (0.95, v(0.020, -0.050, 0.030)), (1.1, v(0, 0, 0))],
        "foot_L": [(0.0, v(0, 0, 0)), (0.12, v(0.010, 0, 0.020)), (0.22, v(0.030, -0.020, 0.100)), (0.32, v(0.030, -0.030, 0)), (0.70, v(0.030, -0.030, 0)), (0.82, v(0.015, -0.015, 0.025)), (0.94, v(0, 0, 0)), (1.1, v(0, 0, 0))],
        "heel_R": [(0.0, 0.0), (0.14, 30.0), (0.32, 6.0), (0.40, 0.0), (1.1, 0.0)],
        "heel_L": [(0.0, 0.0), (0.14, 30.0), (0.32, 6.0), (0.40, 0.0), (1.1, 0.0)],
        **both(shrug=[(0.0, 0.0), (0.17, 13.0), (0.42, 9.0), (0.80, 5.0), (1.1, 0.0)]),
    }),
    # Hands the balls over (the healer's counter): both hands out and down, a small bow, and back.
    "give": Act(1.5, {
        "hips": [(0.0, v(0, 0, 0)), (0.42, v(0, -0.020, -0.025)), (0.85, v(0, -0.020, -0.025)), (1.5, v(0, 0, 0))],
        "hip": [(0.0, v(0, 0, 0)), (0.42, v(7, 0, 0)), (0.85, v(7, 0, 0)), (1.5, v(0, 0, 0))],
        "chest": [(0.0, v(0, 0, 0)), (0.42, v(10, 0, 0)), (0.85, v(9, 0, 0)), (1.5, v(0, 0, 0))],
        "head": [(0.0, v(0, 0, 0)), (0.42, v(-10, 0, 0)), (0.78, v(4, 0, 0)), (1.5, v(0, 0, 0))],
        **both(wrist=[(0.0, None), (0.20, v(0.190, 0.190, 0.960)), (0.44, v(0.100, 0.400, 1.080)), (0.85, v(0.100, 0.400, 1.080)), (1.10, v(0.200, 0.190, 0.930)), (1.5, None)],
               elbow=[(0.0, v(0.9, -0.5, -0.6)), (1.5, v(0.9, -0.5, -0.6))],
               hand=[(0.0, v(0, 0, 0)), (0.44, v(-70, 8, 0)), (0.85, v(-70, 8, 0)), (1.5, v(0, 0, 0))],
               curl=[(0.0, None), (0.40, 26.0), (0.70, 24.0), (0.85, 6.0), (1.5, None)]),
    }),
    # Reads a message: the phone in the left hand, the right one taps it on.
    "read": Act(READ, {
        "hips": wave(v(0.014, 0, -0.006), v(0.008, 0, 0), READ),
        "hip": lambda s: v(0, 2, 0),
        "chest": wave(v(7, 0, 0), v(1.5, 0, 2), READ),
        # Down at the screen, along the lines, and a pleased little tilt at what it says.
        "head": lambda s: v(-22 + 7 * nudge(s, 2.05, 0.9), 11 * nudge(s, 2.05, 0.9), 5 * math.sin(4 * math.pi * s / READ)),
        "wrist_L": wave(v(0.020, 0.255, 1.080), v(0, 0, 0.006), READ),
        "elbow_L": lambda s: v(0.8, -0.5, -0.8),
        "hand_L": lambda s: v(-78 + 4 * press(s), 4, 0),
        "curl_L": lambda s: 20.0,
        "wrist_R": lambda s: v(0.118 + 0.050 * reading(s), 0.236 + 0.008 * press(s) - 0.030 * reading(s), 1.205 - 0.036 * press(s) - 0.020 * reading(s)),
        "elbow_R": lambda s: v(0.9, -0.5, -0.7),
        "hand_R": lambda s: v(55, 4 - 12 * press(s), 0),
        "curl_R": lambda s: 74.0,
        "index_R": lambda s: 18.0 - 4.0 * press(s) + 14.0 * reading(s),
    }, loop=True),
    # Looks over a map held open by its edges: the head goes across it and back, one side, then the other nearer.
    "look_map": Act(MAP, {
        "hips": wave(v(0, 0, -0.008), v(0.016, 0, 0), MAP),
        "chest": wave(v(5, 0, 0), v(0, 1.5, 5), MAP, 0.06),
        "head": wave(v(-20, 0, 0), v(0, 4, 26), MAP),
        "wrist_R": wave(v(0.205, 0.280, 1.070), v(0, 0.010, 0.016), MAP, 0.06),
        "wrist_L": wave(v(0.205, 0.280, 1.070), v(0, -0.010, -0.016), MAP, 0.06),
        **both(elbow=lambda s: v(1, -0.6, -0.6), hand=lambda s: v(-14, 0, 0), curl=lambda s: 58.0),
    }, loop=True),
    # Opens a door: the hand goes to it, a push with the shoulder behind it.
    "reach": Act(1.1, {
        "hips": [(0.0, v(0, 0, 0)), (0.28, v(0, 0.025, -0.018)), (0.48, v(0, 0.030, -0.030)), (0.64, v(0, 0.125, -0.034)), (0.76, v(0, 0.127, -0.034)), (1.1, v(0, 0, 0))],
        "chest": [(0.0, v(0, 0, 0)), (0.12, v(0, 0, -7)), (0.30, v(8, 0, 13)), (0.48, v(8, 0, 10)), (0.64, v(17, 0, 17)), (0.76, v(17, 0, 17)), (1.1, v(0, 0, 0))],
        "head": [(0.0, v(0, 0, 0)), (0.30, v(-5, 0, -3)), (0.64, v(3, 0, -5)), (0.76, v(3, 0, -5)), (1.1, v(0, 0, 0))],
        "wrist_R": [(0.0, None), (0.12, v(0.280, 0.110, 0.950)), (0.28, v(0.170, 0.390, 1.140)), (0.38, v(0.165, 0.390, 1.110)), (0.50, v(0.165, 0.385, 1.120)), (0.64, v(0.150, 0.475, 1.170)), (0.76, v(0.150, 0.475, 1.170)), (0.84, v(0.160, 0.440, 1.150)), (1.1, None)],
        "elbow_R": [(0.0, v(0.8, -0.5, -0.7)), (1.1, v(0.8, -0.5, -0.7))],
        "hand_R": [(0.0, v(0, 0, 0)), (0.26, v(36, 26, 0)), (0.40, v(44, 12, 0)), (0.54, v(112, 4, 0)), (0.76, v(112, 4, 0)), (0.86, v(50, 20, 0)), (1.1, v(0, 0, 0))],
        "curl_R": [(0.0, None), (0.22, 0.0), (0.32, 4.0), (0.42, 56.0), (0.74, 58.0), (0.83, 2.0), (0.92, 4.0), (1.1, None)],
        "heel_R": [(0.0, 0.0), (0.30, 8.0), (0.48, 12.0), (0.64, 30.0), (0.76, 30.0), (1.0, 0.0), (1.1, 0.0)],
    }),
}
