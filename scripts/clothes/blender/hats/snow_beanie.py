"""The snow beanie: a chunky knitted hat with a turned-up ribbed cuff, a row of zigzag, and a big soft bobble."""
from hat_kit import *

BLUE, NIGHT, CREAM, RED = map(srgb, ("3f7fc4", "264d86", "f6eedd", "e5604d"))
COLOURS = {  # its other colours (build_hats.py): this one becomes that one
    "cranberry": "3f7fc4>c4404c 264d86>842338",
    "pine": "3f7fc4>4a9a6c 264d86>1f5a44",
    "honey": "3f7fc4>eab040 264d86>b0601f",
}
TILT = 10.0
LOWER = 0.012  # over the top of the fringe
BODY = [(0.0, 0.165), (0.58, 0.150), (0.90, 0.095), (1.00, 0.040), (1.03, 0.025), (1.06, 0.045), (1.075, 0.085), (1.04, 0.140), (0.90, 0.190), (0.62, 0.228), (0.30, 0.246), (0.0, 0.250)]
CUFF = [(0.99, 0.060), (1.00, 0.025), (1.03, 0.008), (1.08, 0.006), (1.115, 0.020), (1.125, 0.042), (1.108, 0.062), (1.08, 0.067), (1.04, 0.062)]
BODY = [(r, z - LOWER) for r, z in BODY]
CUFF = [(r, z - LOWER) for r, z in CUFF]
COLS, ROWS = 64, 0.0130
CUT = on_profile(BODY, [(1.03, 0.025 - LOWER)])[0]
RIBS = 40


def slouch(turn, r, z, v):
    # Soft gathers towards the crown, and a little sag to the back.
    high = ease(z, 0.15, 0.225) * ease(v, CUT, CUT + 0.2)
    r = r * (1 + 0.022 * high * np.sin(7 * turn + 0.6) * bump(r, 0.6, 0.55))
    sag = ease(-np.cos(turn), -1, 1) * ease(v, CUT + 0.05, CUT + 0.3)
    return r * (1 + 0.05 * sag), z - 0.022 * sag * high * ease(r, 0, 0.5)


body = revolve(BODY, slouch, TILT)


def ribbed(turn, r, z, v):
    out = ease(v, 0.22, 0.42) * ease(v, 1.0, 0.86)
    rib = np.abs(np.cos(turn * RIBS / 2)) ** 0.8
    return r + out * (0.034 * rib - 0.015) + 0.012 * np.sin(2 * turn + 1.0) * out, z + 0.0015 * np.sin(3 * turn)


cuff = revolve(CUFF, ribbed, TILT)


def stitches(c, cols, row, L):
    """Rows of knitted v's: (height 0..1, which column, which row)."""
    x = c.u * cols
    y = c.v * L / row
    fx = np.mod(x, 1.0) - 0.5
    lean = np.abs(fx) * 1.5
    fy = np.mod(y - lean, 1.0) - 0.5
    across = (np.abs(fx) - 0.25) / 0.25
    h = np.clip(1 - across ** 2, 0, 1) ** 0.6 * np.clip(1 - (fy / 0.56) ** 2, 0, 1) ** 0.6
    return h, np.floor(x), np.floor(y - lean)


def paint_body(c):
    L = c.sv.mean()
    h, col, row = stitches(c, COLS, ROWS, L)
    first = math.floor((CUT * L + 0.060) / ROWS)
    k = row - first
    zig = np.abs(np.mod(col, 8) - 4)  # 0..4
    base = c.brushed(BLUE, 0.07)
    cream = ((k == 0) | (k == 7)) | ((k >= 1) & (k <= 6) & ((k - 1 == zig) | (k - 2 == zig)))
    dark = (k >= 1) & (k <= 6) & ~cream
    base = np.where(cream[..., None], c.brushed(CREAM, 0.04), np.where(dark[..., None], c.brushed(NIGHT, 0.06), base))
    base = base * (0.66 + 0.42 * h)[..., None]
    base = base * (1 + 0.08 * ease(c.v, CUT, 1))[..., None]
    inside = ease(c.v, CUT + 0.05, CUT + 0.02)
    base = mix(base, c.brushed(CREAM * 0.42, 0.05), inside)
    fade = ease(c.v, 0.99, 0.90) * (1 - inside)
    return base, 0.0011 * h * fade


def paint_cuff(c):
    rib = np.abs(np.cos(c.turn * RIBS / 2)) ** 0.8
    L = c.sv.mean()
    y = np.mod(c.v * L / 0.0085 + 0.18 * np.cos(c.turn * RIBS), 1.0)
    loop = np.clip(1 - (2 * y - 1) ** 2, 0, 1) ** 0.5
    base = c.brushed(CREAM, 0.05) * (0.60 + 0.30 * rib + 0.14 * loop * rib)[..., None]
    base = mix(base, base * np.array([1.0, 0.90, 0.78]), (1 - rib) * 0.8)
    return base, 0.0003 * loop * rib


# The bobble: short yarn ends all over a soft ball, its outline a little broken.
TOP = body(np.array([0.5]), np.array([1.0]))[0]
BALL = 0.053
BALL_ROWS, BALL_ROUND = np.linspace(0, 1, 21), 34


def ball_way(u, v):
    a, b = (np.asarray(u) - 0.5) * TAU, (np.asarray(v) - 0.5) * math.pi
    return np.stack([-np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), np.sin(b)], axis=-1)


bobble = ruffled(lambda u, v: TOP + np.array([0, -0.004, BALL * 0.74]) + ball_way(u, v) * BALL * np.array([1.04, 1.04, 0.95]),
                 BALL_ROUND, BALL_ROWS, 0.0050, 5, lambda u, v: np.sin(v * math.pi) ** 0.5, 0.5)


def paint_bobble(c):
    q = c.p * np.array([1, 1, 1])
    yarn = 0.5 + 0.5 * noise(q, 0.0052, 3) + 0.30 * noise(q, 0.0026, 5)
    clump = 0.5 + 0.5 * noise(q, 0.016, 8)
    high = ball_way(c.u, c.v)[..., 2]
    base = c.brushed(CREAM, 0.03) * (0.84 + 0.14 * yarn + 0.08 * clump + 0.05 * high)[..., None]
    base = mix(base, base * np.array([1.0, 0.88, 0.77]), 0.7 * ease(yarn, 0.45, 0.0))
    return base, 0.0003 * yarn


def make():
    marks = on_profile(BODY, [(0.58, 0.150 - LOWER), (1.00, 0.04 - LOWER), (1.03, 0.025 - LOWER)])
    build("snow-beanie", [
        Part("body", body, 56, 0, (0, 0.44, 1, 1), paint_body, grid_v=[0, marks[0], marks[1], marks[2], *np.linspace(marks[2], 1, 18)[1:]], even=0.5),
        Part("cuff", cuff, RIBS * 4, 9, (0, 0.24, 1, 0.44), paint_cuff, grid_v=[0, .1, .22, .34, .46, .58, .70, .82, .92, 1], even=0.9),
        Part("bobble", bobble, BALL_ROUND, 0, (0, 0, 0.48, 0.24), paint_bobble, ao=0.35, grid_v=BALL_ROWS, still=True),
    ], fit=Fit(TILT, -0.004, 0.215, to=0.165, side=0.885, front=0.90, back=0.91))
