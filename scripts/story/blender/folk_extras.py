"""Things that only some people of a model wear and that change their outline at 64 px (folk_mesh.CHOICES), so that people who share a
model are told apart too: a cape that is longer at one side ("shawl"), a scarf whose end blows out to one side ("scarf"), a round bag in the
hand or on a strap ("bag"), and on the back a kite, a landing net, a basket with tall goods, a lute or a pair of cloth wings ("back"; a pack
with a rolled blanket is folk_layers.backpack). One pixel is 3.3 cm there: only what reaches outside the body's own
outline counts, by a hand's width at least. Whatever is carried is seen to be carried: handles run through the fingers (folk_stances.HOLDS,
"carry"), straps end in rings on the bag.
"""

import math

import numpy as np

import folk_clothes as wear
import folk_sdf as sdf
from folk_body import HAND, F, stick
from folk_clothes import NECK_MIDDLE
from folk_layers import Top, behind_arms, carried, carved, chosen, column, ridges, scarf, set_down, sheet, slab, strap_over, through, tongue, turned
from folk_mesh import Piece
from folk_sdf import cut, ease, ellipsoid, join, unit, vec

BEHIND = ((1.262, 0.040), (1.205, -0.006), (1.150, -0.045), (1.100, -0.066), (0.90, -0.070), (0.42, -0.078))
"""How far to the front a cape comes at each height (m): over the shoulders' tops, then behind the arms."""


def beside(pieces: list):
    """How far (m, up to 6 cm) a place is from the nearest of these pieces: what lies over them keeps clear of it."""
    from scipy.spatial import cKDTree
    i, j = np.meshgrid(np.arange(5), np.arange(5))
    parts = np.stack([i, j, 4 - i - j], -1)[i + j <= 4] / 4.0
    places = np.concatenate([np.einsum("kc,ncx->nkx", parts, piece.points[piece.faces]).reshape(-1, 3) for piece in pieces])
    tree = cKDTree(places + np.random.default_rng(5).normal(0.0, 0.0004, places.shape))  # a little uneven: on an even row it never ends
    return lambda p: np.minimum(tree.query(p, distance_upper_bound=0.06)[0], 0.06)


class Over:
    """A top with something else over it (a shawl, dungarees), for a strap that lies on both."""

    def __init__(self, top: Top, pieces: list) -> None:
        from scipy.spatial import cKDTree
        self.top = top
        i, j = np.meshgrid(np.arange(4), np.arange(4))
        parts = np.stack([i, j, 3 - i - j], -1)[i + j <= 3] / 3.0
        mix = lambda v, f: np.einsum("kc,ncx->nkx", parts, v[f]).reshape(-1, 3)
        places, ways = [], []
        for piece in pieces:
            inside = piece.extra.get("back", piece.extra.get("inside", np.zeros(len(piece.points))))
            f = piece.faces[inside[piece.faces].mean(1) < 0.5]
            places.append(mix(piece.points, f))
            ways.append(mix(piece.normals, f))
        self.places, self.ways = np.concatenate(places), unit(np.concatenate(ways))
        self.tree = cKDTree(self.places + np.random.default_rng(5).normal(0.0, 0.0004, self.places.shape))

    def outer(self, p: np.ndarray, folds: float = 1.0) -> np.ndarray:
        """How far outside both a place is, below 0 also where it lies between them: a strap must not slip in there."""
        d, i = self.tree.query(p, distance_upper_bound=0.06)
        found = np.isfinite(d)
        i = np.where(found, i, 0)
        over = ((p - self.places[i]) * self.ways[i]).sum(1)
        beyond = found & (d * d - over * over > 0.012 ** 2)  # past its edge
        d = np.where(found, np.where(beyond, d, over), 0.06)
        return join(self.top.outer(p, folds), d, 0.012)


def flipped(piece: Piece, name: str) -> Piece:
    """Piece.mirrored(), its fine surface too."""
    out, flip = piece.mirrored(name), vec(-1.0, 1.0, 1.0)
    if hasattr(piece, "high"):
        points, faces, n, m = piece.high
        out.high = (points * flip, faces[:, ::-1].copy(), n * flip, m * flip)
    return out


def gentle(much: np.ndarray, places: np.ndarray, steep: float = 0.45) -> np.ndarray:
    """What the corners of a grid (rows, columns, 3) move, raised where a neighbour moves more, so that it never changes faster than `steep`: two
    corners a centimetre apart that move differently fold the narrow cell between them over."""
    for axis in (1, 0):
        far = np.moveaxis(steep * sdf.length(np.diff(places, axis=axis)), axis, 0)
        much = np.moveaxis(much.copy(), axis, 0)
        for i in range(1, len(much)):
            much[i] = np.maximum(much[i], much[i - 1] - far[i - 1])
        for i in range(len(much) - 2, -1, -1):
            much[i] = np.maximum(much[i], much[i + 1] - far[i])
        much = np.moveaxis(much, 0, axis)
    return much


def clear_of(top: Top, p: np.ndarray, out: np.ndarray, step: int, least: float = 0.0035, low: float = 1.100) -> np.ndarray:
    """A grid of places (rows, columns, 3) that lies on both shoulders, every `step`-th of them the corner of a triangle (as sheet() lays them):
    the corners move out until the flat triangles between them lie over the highest folds of the cloth, which come through a long one on the
    ball of the shoulder. out: where its outside looks; low: what hangs lower than this hangs free of the cloth."""
    from scipy.ndimage import generic_filter
    at = np.indices(p.shape[:2])
    row, column_ = np.minimum(at[0] // step, (p.shape[0] - 1) // step - 1), np.minimum(at[1] // step, (p.shape[1] - 1) // step - 1)
    u, v = (at[0] / step - row)[..., None], (at[1] / step - column_)[..., None]

    def flat(g: np.ndarray, other: np.ndarray) -> np.ndarray:
        a, b, c, d = g[row, column_], g[row + 1, column_], g[row + 1, column_ + 1], g[row, column_ + 1]
        one = np.where(v <= u, a + (b - a) * u + (c - b) * v, a + (d - a) * v + (c - d) * u)
        return np.where(other[row, column_][..., None], np.where(u + v <= 1.0, a + (b - a) * u + (d - a) * v, c + (d - c) * (1.0 - u) + (b - c) * (1.0 - v)), one)
    share = 1.0 - np.abs(np.arange(1 - step, step)) / step  # how far a corner carries the places round it
    share = np.outer(share, share).ravel()
    for _ in range(12):
        corners = p[::step, ::step]
        other = ridges(corners, out[::step, ::step])
        on = flat(corners, other)
        deep = np.maximum(least - top.outer(on.reshape(-1, 3)).reshape(on.shape[:2]), 0.0) * ease((on[..., 2] - low) / 0.040)
        move = generic_filter(deep, lambda some: (some * share).max(), 2 * step - 1, mode="constant")[::step, ::step]
        move = gentle(move, corners)
        away = sdf.gradient(lambda q: top.outer(q, 0.0), corners.reshape(-1, 3), 0.0060).reshape(corners.shape)
        p = p + flat(away * move[..., None], other)
    return p


def cape(top: Top, low: float = 0.430, wide: float = 0.370, region: str = "extra", choice: str = "shawl", collar: float = 0.018, clasp: bool = True, over: list | None = None, side: float = 1.0, lean: float = 1.0, held: float = 0.0) -> list:
    """A cape that falls from both shoulders behind the arms and spreads to `wide` (half, m) at its hem; it hangs to one side: there it is a
    hand longer and stands out farther. collar: how far from the top's own neck hole it starts, so that a collar lies free inside it. over:
    straps, a bow or a collar that it covers; side: 1 longer on the right; lean: how much; clasp: held by two straps and a pin on the chest (not
    under a hood, which hides its edge); held: at this height hands clasped behind the back hold it in, or it would pass between them."""
    near = beside(over) if over else None
    waist = lambda z: ease((z - held + 0.30) / 0.20) * ease((held + 0.21 - z) / 0.13) if held else 0.0 * z
    t = np.linspace(0.0, 1.0, 5)
    rows = [(1.10 + (low - 1.10) * k, 0.172 + (wide - 0.172) * k ** 0.80, 0.132 + 0.120 * k ** 0.80, -0.012 - 0.026 * k) for k in t]
    if held:  # it lies on the trunk down to them and opens from there, its sides first
        opens = lambda z, start: max(start - z, 0.0) / (start - low)
        rows = [(z, 0.172 + (wide - 0.172) * opens(z, held + 0.02) ** 0.85, 0.100 + 0.152 * opens(z, held - 0.10) ** 0.90, -0.012 - 0.026 * k) for k in np.linspace(0.0, 1.0, 15) for z in [1.10 + (low - 1.10) * k]]
    long, off = 0.070 * lean, 0.050 * lean * side
    fore = 0.0 if clasp else 0.042  # under a hood it stays behind the shoulder: nothing of it peeps out in front
    falls = lambda z: np.clip((1.16 - z) / (1.16 - low), 0.0, 1.15)
    puffed = through(top.sleeve, np.array([0.045]))[0] - top.sleeve[0][1] > 0.012  # it ends before the puffs: over them its corners would stand up like horns

    def calm(p: np.ndarray) -> np.ndarray:
        q = p - np.stack([off * falls(p[:, 2]) ** 1.3, 0.0 * p[:, 2], 0.0 * p[:, 2]], -1)
        s, _r, _w, wing = top.arm(p)  # it lies on the ball of the shoulder too, and the sleeve comes out from under it
        on = top.trunk(p) if puffed else np.minimum(top.trunk(p), np.maximum(wing, s - min(top.reach + 0.004, 0.022)))
        d = join(np.maximum(column(q, rows), p[:, 2] - 1.115), on - 0.0205 + 0.0090 * waist(p[:, 2]), 0.055)  # over a bag's strap too
        return d if near is None else join(d, near(p) - 0.0130, 0.030)
    middle = vec(0.0, -0.010, 1.120)

    def met(turn: np.ndarray, up: np.ndarray, z: np.ndarray) -> np.ndarray:
        """Where rays from outside meet it: `turn` round from behind and `up` over the level (radians), to the middle at height z."""
        way = np.stack([np.sin(turn) * np.cos(up), -np.cos(turn) * np.cos(up), np.sin(up)], -1).reshape(-1, 3)
        start = np.stack([0.0 * z, 0.0 * z + middle[1], z], -1).reshape(-1, 3)
        return sdf.march(calm, start + way * 0.70, -way, 0.69).reshape(*np.shape(turn), 3)
    # The rim round the neck: how steep a ray meets it, for each turn.
    turns, ups = np.linspace(-2.5, 2.5, 41), np.radians(np.linspace(12.0, 86.0, 38))
    grid = met(*np.meshgrid(turns, ups, indexing="ij"), np.full((41, 38), middle[2]))
    hole = sdf.length((grid - NECK_MIDDLE) * vec(1.0, 1.0, 0.9)) - top.neck - collar
    steep = np.array([np.interp(0.0, -row, ups) for row in np.maximum.accumulate(hole[:, ::-1], 1)[:, ::-1]])
    dome = 0.36  # the share of its rows that lie on the shoulders

    def place(turn: np.ndarray, v: np.ndarray) -> np.ndarray:
        up = np.interp(turn, turns, steep) * np.clip(1.0 - v / dome, 0.0, 1.0)
        hem = low - long * np.sin(turn) * side + 0.014 * np.cos(2.0 * turn)
        return met(turn, up, middle[2] + (hem - middle[2]) * np.clip((v - dome) / (1.0 - dome), 0.0, 1.0))
    step, folds, rows_ = 4, 5, np.array([0.0, 1.0, 1.8, 2.4, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0]) / 11.0  # closer where its edges round the shoulders
    v = np.interp(np.arange((len(rows_) - 1) * step + 1) / step, np.arange(len(rows_)), rows_)
    # Its front edges run from the neck over the shoulders and down behind the arms.
    tries = np.linspace(0.75, 2.40, 34)
    edge = {}
    for s in (1.0, -1.0):
        spots = place(*np.broadcast_arrays(s * tries[None, :], v[:, None]))
        before = spots[..., 1] - through(BEHIND, spots[..., 2].ravel()).reshape(spots.shape[:2]) + fore
        if puffed:
            under = np.where(spots[..., 2] > 1.06, 0.004 - top.outer(spots.reshape(-1, 3), 0.0).reshape(before.shape), -1.0)
            before = np.maximum(before, under)
        found = np.array([np.interp(0.0, np.maximum.accumulate(row), tries) for row in before])
        for _ in range(3):
            found[1:-1] = 0.25 * found[:-2] + 0.5 * found[1:-1] + 0.25 * found[2:]
        edge[s] = found
    k = np.linspace(0.0, 4.0 * folds, 4 * folds * step + 1)  # a ridge, a slope, a valley, a slope: four columns a fold
    u = -1.0 + k / (2.0 * folds) + 0.045 * np.sin(math.pi * k / (2.0 * folds) + 0.4) * np.sin(math.pi * k / (4.0 * folds))
    turn = np.where(u[None, :] > 0.0, u[None, :] * edge[1.0][:, None], u[None, :] * edge[-1.0][:, None])
    p = place(turn, np.broadcast_to(v[:, None], turn.shape))
    out = sdf.gradient(calm, p.reshape(-1, 3), 0.0040).reshape(p.shape)
    deep = 0.0200 * falls(p[..., 2]) ** 0.9 * (1.0 + 0.22 * np.sin(1.3 * k + 0.8)) * (1.0 - 0.6 * waist(p[..., 2]))
    p = p + out * (deep * np.cos(0.5 * math.pi * k + 0.35 * np.sin(3.0 * v)[:, None]))[..., None]
    # On the shoulders its front edges lie down on the cloth; further back a bag's strap has room under it.
    down = np.maximum(0.0110 * ease((np.abs(u) - 0.70) / 0.24), 0.0060 * ease((np.abs(p[..., 0]) - 0.105) / 0.030)) * ease((p[..., 2] - 1.075) / 0.050)
    p = p - out * down[..., None]
    # Between the ball of the shoulder and the back its edges would jump inwards and fold their narrow cells over: there it is drawn out like a skin.
    skin = (ease((np.abs(u) - 0.62) / 0.20)[None, :] * ease((p[..., 2] - 1.02) / 0.06))[..., None]
    for _ in range(25):
        q = p.copy()
        q[1:-1, 1:-1] = 0.25 * (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:])
        q[1:-1, 0], q[1:-1, -1] = 0.5 * (p[:-2, 0] + p[2:, 0]), 0.5 * (p[:-2, -1] + p[2:, -1])
        p = p + 0.8 * (q - p) * skin
    p = clear_of(top, p, out, step, low=held - 0.15 if held else 1.100)
    piece = sheet("cape", p, out, 0, 0.0068, region, "skirt", step)  # one looks in behind the neck, and under it when an arm goes up
    piece.bones = behind_arms(piece.points)
    piece.hangs = piece.sleeveless = True
    out = [piece]
    if clasp:
        on_all = Over(top, over) if over else top
        for s in (1.0, -1.0):
            path = [vec(s * 0.092, 0.012, 1.246), vec(s * 0.078, 0.064, 1.214), vec(s * 0.046, 0.104, 1.176), vec(s * 0.006, 0.122, 1.156)]
            out.append(strap_over(on_all, path, 0.0125, 0.0070, region, "strap", 7, 0.0080))
        at = sdf.march(lambda q: on_all.outer(q, 0.0), np.array([vec(0.0, 0.40, 1.156)]), -vec(0, 1.0, 0)[None], 0.40)[0]
        pin = wear.button(at + vec(0, 0.0195, 0), vec(0.0, 1.0, 0.18), 0.0185, "fixed", "brass")
        pin.bones = {"chest": np.ones(len(pin.points))}
        out.append(pin)
    return chosen(out, choice)


# ---------------------------------------------------------------- a scarf in the wind

def on_chest(p: np.ndarray) -> dict:
    return {"chest": np.ones(len(p))}


def tail(side: float, long: float, wide: float, thick: float = 0.0078, region: str = "extra", start: tuple = (0.040, -0.074, 1.250), rise: float = 0.0, wave: float = 0.034, late: float = 0.0, twist: float = 180.0, end: float = 0.72, back: float = -0.060, paint: str = "scarf", n: int = 27) -> Piece:
    """A scarf's end that the wind carries out to one side: two waves, one slow twist on the way, narrower and thinner at its end. long: how far
    it flies (m); wide: half its width; rise: how much higher its end is; late: where its waves begin (a share); end: what is left of its width
    there; back: how far behind (below 0) or before the shoulder it flies."""
    t = np.linspace(0.0, 1.0, 15)
    away, free = ease(t / 0.22), ease(t / 0.35)
    path = np.stack([side * (start[0] + 0.075 * away + long * t), start[1] + back * away + 0.026 * free * np.sin(2 * math.pi * (1.10 * t + late + 0.15)),
                     start[2] + 0.012 * away * (1.0 - free) + rise * t + wave * free * np.sin(2 * math.pi * (1.45 * t + late + 0.45))], -1)
    along = unit(np.gradient(path, axis=0))
    flat = unit(vec(0.0, -1.0, 0.22) - along * (along @ vec(0.0, -1.0, 0.22))[:, None])
    turn = np.radians(16.0 * np.sin(2 * math.pi * (1.3 * t + late)) * free + twist * ease((t - 0.34) / 0.42))
    face = flat * np.cos(turn)[:, None] + np.cross(along, flat) * np.sin(turn)[:, None]
    half = wide * (0.50 + 0.50 * ease(t / 0.30)) * (1.0 - (1.0 - end) * ease((t - 0.50) / 0.50))
    return tongue("scarf_end", path, face, half, thick * (1.0 - 0.45 * t), region, paint, 8, n, on_chest, 1.0, 0.16)


def blown(top: Top, side: float = -1.0, long: float = 0.54, wide: float = 0.080, region: str = "extra", fat: float = 1.15, high: float = 0.0, over: Piece | None = None, second: float = 0.80, rise: float = -0.02, late: float = 0.0, choice: str = "scarf", fore: bool = False, end: float = 0.72) -> list:
    """A thick scarf wound round the neck, both its ends blown out to one side behind the shoulder, the shorter one lower. second: how long that
    is beside the other (a share); fore: they fly before the shoulder, for whoever has long hair behind it."""
    out = scarf(top, (), fat, region, 0.036, "", high, 640, over=over)
    start, back = ((0.050, 0.082, 1.205), 0.050) if fore else ((0.040, -0.074, 1.250), -0.060)
    out.append(tail(side, long, wide, region=region, start=(*start[:2], start[2] + high), rise=rise, late=late, back=back, end=end))
    if second:
        out.append(tail(side, long * second, wide * 0.86, region=region, start=(start[0] - 0.006, start[1] * 1.15, start[2] - 0.022 + high), rise=rise - 0.27, late=late + 0.30, twist=0.0, end=0.80, back=back, n=17))
    return chosen(out, choice)


def falling(side: float, long: float, wide: float, fall: float, over: tuple, start: tuple, back: float = -0.055, thick: float = 0.0078, region: str = "extra", late: float = 0.0, end: float = 0.88, n: int = 17, elbow: float = 0.0) -> Piece:
    """A scarf's end that lies over the shoulder and falls behind the arm, `fall` degrees down, less at the shoulder, more lower down, with one
    soft wave. start, over: where it comes out of the scarf and where it leaves the shoulder; long: from there on (m); wide: half its width;
    back: how much farther behind (below 0) its end hangs; end: what is left of its width there; elbow: how much farther behind it goes on the way
    there, to lie over an arm whose hand is behind the back."""
    t = np.linspace(0.0, 1.0, 11)
    a = np.radians(fall - 13.0 + 26.0 * 0.5 * (t[1:] + t[:-1]))
    out, down = (np.concatenate([[0.0], np.cumsum(k)]) * long / 10.0 for k in (np.cos(a), np.sin(a)))
    path = np.stack([side * (over[0] + out), over[1] + back * t - elbow * np.exp(-(((t - 0.20) / 0.28) ** 2)) + 0.012 * ease(t / 0.45) * np.sin(2 * math.pi * (0.95 * t + late)), over[2] - down], -1)
    path, t = np.concatenate([[vec(side * start[0], start[1], start[2])], path]), np.concatenate([[0.0], t])
    along = unit(np.gradient(path, axis=0))
    flat = unit(vec(0.0, -1.0, 0.25) - along * (along @ vec(0.0, -1.0, 0.25))[:, None])
    turn = np.radians(14.0) * np.sin(2 * math.pi * (0.9 * t + late + 0.2)) * ease(t / 0.45)
    face = flat * np.cos(turn)[:, None] + np.cross(along, flat) * np.sin(turn)[:, None]
    half = wide * (0.62 + 0.38 * ease(t / 0.30)) * (1.0 - (1.0 - end) * ease((t - 0.5) / 0.5))
    piece = tongue("scarf_end", path, face, half, thick * (1.0 - 0.30 * t), region, "scarf", 8, n, on_chest, 1.0, 0.16)
    piece.hangs = piece.sleeveless = True  # beside an arm, but no sleeve
    return piece


def thrown(top: Top, side: float = -1.0, long: float = 0.385, wide: float = 0.078, region: str = "extra", fat: float = 1.15, high: float = 0.0, over: Piece | None = None, late: float = 0.0, choice: str = "scarf", fore: bool = False, back: float = -0.055, off: float = 0.0, elbow: float = 0.0, fall: float = 52.0) -> list:
    """A thick scarf wound round the neck, both its ends over one shoulder: they fall behind it beside the arm, one more outwards, one more
    down. fore: before the shoulder, for whoever has long hair behind it; back, elbow: see falling(); off: how much farther behind a thick sleeve.
    fall: how steeply (degrees) the outer end falls; a stout person needs more, for growing spreads it."""
    y = -1.0 if fore else 1.0
    out = scarf(top, (), fat, region, 0.036, "", high, 640, over=over)
    out.append(falling(side, long, wide, fall, (0.112, (-0.104 - off) * y, 1.196 + high), (0.050, -0.078 * y, 1.246 + high), back * y, region=region, late=late, elbow=elbow))
    out.append(falling(side, long * 0.86, wide * 0.88, fall + 8.0, (0.098, (-0.119 - off) * y, 1.174 + high), (0.044, -0.090 * y, 1.226 + high), back * y, region=region, late=late + 0.35, n=13, elbow=elbow))
    return chosen(out, choice)


# ---------------------------------------------------------------- on the back

BACK = (0.0, -0.140, 1.100)
"""Where a thing on the back rests."""


def loops(top: Top, region: str, x: float = 0.092, under: bool = False) -> list:
    """The two straps that hold a thing on the back: over both shoulders and under the arms. under: they run on up behind a flat thing, or one
    sees their ends below it."""
    out = []
    for s in (1.0, -1.0):
        path = [vec(s * (x - 0.010), -0.140, 1.180), vec(s * x, -0.050, 1.250), vec(s * (x + 0.002), 0.050, 1.210), vec(s * (x + 0.006), 0.130, 1.090), vec(s * (x + 0.028), 0.110, 0.985), vec(s * (x + 0.058), 0.020, 0.925)]
        path += [vec(s * (x + 0.034), -0.105, 0.960), vec(s * 0.066, -0.150, 1.040), vec(s * 0.022, -0.150, 1.110)] if under else [vec(s * (x + 0.028), -0.140, 0.915)]
        out.append(strap_over(top, path, 0.0145, 0.0070, region, "strap", 16 if under else 13))
    return out


def across(top: Top, side: float, region: str, high: tuple = (0.105, -0.165, 1.030), low: tuple = (0.065, -0.168, 0.815)) -> Piece:
    """One strap round the body, over the shoulder at `side`, across the chest and under the other arm: from `high` on what it carries to `low` on
    it (at the other side)."""
    path = [vec(side * high[0], high[1], high[2]), vec(side * 0.100, -0.140, 1.150), vec(side * 0.092, -0.040, 1.246), vec(side * 0.086, 0.060, 1.215), vec(side * 0.020, 0.150, 1.100), vec(-side * 0.060, 0.160, 0.990),
            vec(-side * 0.150, 0.080, 0.900), vec(-side * 0.150, -0.060, 0.860), vec(-side * low[0], low[1], low[2])]
    return strap_over(top, path, 0.0130, 0.0066, region, "satchel_strap", 24)


def kite(top: Top, side: float = -1.0, cross: tuple = (0.045, -0.236, 1.310), turn: float = 35.0, wide: float = 0.385, up: float = 0.330, down: float = 0.540, region: str = "extra", trim: str = "trim", choice: str = "back",
         back: float = 0.075) -> list:
    """A paper kite slung on the back, turned: two of its corners stand out beside the head, one beyond a shoulder, and its tail of bows
    hangs down behind. cross: where its two sticks meet; side: which way its tip leans, 1 to the right; back: how far (m a m) it lies farther
    back the higher up, below 0 for somebody with their hands behind their back: there the elbows need the room."""
    a = math.radians(turn)
    lean = lambda q: unit(vec(q[0], q[1] - back * q[2], q[2])[None])[0]
    broad, along = lean(vec(math.cos(a), 0.0, -side * math.sin(a))), lean(vec(side * math.sin(a), 0.0, math.cos(a)))
    face = unit(np.cross(broad, along)[None])[0]
    face = face * (1.0 if face[1] < 0.0 else -1.0)
    at = lambda u, v, off=0.0: vec(side * cross[0], cross[1], cross[2]) + broad * u + along * v + face * off
    sail = tongue("kite", np.array([at(0, -down), at(0, 0), at(0, up)]), face, [0.010, wide, 0.010], 0.0075, region, "kite", 10, 9, on_chest)
    q = sail.points - at(0, 0)
    sail.extra["sail"] = np.stack([q @ broad / wide, np.where(q @ along > 0.0, q @ along / up, q @ along / down)], -1)
    out = [sail]
    for ends in ((at(0, -down - 0.012, 0.011), at(0, up + 0.012, 0.011)), (at(-wide - 0.012, 0, 0.011), at(wide + 0.012, 0, 0.011))):
        rod = stick("kite_rod", np.array(ends), [0.0060, 0.0060], 5, "fixed", "button")
        rod.bones = on_chest(rod.points)
        out.append(rod)
    foot = at(0, -down)
    line = [foot, foot + vec(-side * 0.012, -0.010, -0.080), foot + vec(-side * 0.050, -0.020, -0.160), foot + vec(-side * 0.030, -0.016, -0.250), foot + vec(-side * 0.066, -0.020, -0.330)]
    cord = stick("kite_cord", np.array(line), [0.0042] * 5, 4, trim, "strap")
    cord.bones = on_chest(cord.points)
    out.append(cord)
    for k, (q, tilt) in enumerate(zip(line[1:], (0.35, -0.30, 0.25, -0.35))):
        way = unit(vec(1.0, 0.0, tilt)[None])[0]
        out.append(tongue("kite_bow", np.array([q - way * 0.050, q, q + way * 0.050]), vec(0, -1.0, 0.1), [0.029, 0.007, 0.029], 0.0080, (trim, region)[k % 2], "scrunchie", 6, 5, on_chest))
    return chosen(carried(out, BACK) + loops(top, trim, under=True), choice)


def net(top: Top, side: float = -1.0, hoop: tuple = (0.405, -0.200, 1.440), radius: float = 0.168, region: str = "trim", choice: str = "back", strap: str = "") -> list:
    """A landing net slung on the back: its wide hoop stands out beside the head, its pole goes down behind to the other hip. side: 1 on the right;
    strap: the region of its strap where the net's own is the colour of the cloth under it."""
    middle = vec(side * hoop[0], hoop[1], hoop[2])
    foot = vec(-side * 0.100, -0.172, 0.760)
    way = unit((middle - foot)[None])[0]
    pole = stick("net_pole", np.array([foot, 0.5 * (foot + middle), middle - way * (radius - 0.006)]), [0.0130, 0.0122, 0.0115], 7, "fixed", "button")
    turn = np.linspace(0, 2 * math.pi, 19, endpoint=False) + 0.05
    broad = unit(np.cross(way, vec(0, 1.0, 0))[None])[0]
    ring = stick("net_ring", middle + (np.cos(turn)[:, None] * way + np.sin(turn)[:, None] * broad) * radius, [0.0110] * 19, 6, "fixed", "button", closed=True)

    def field(p: np.ndarray) -> np.ndarray:
        d = ellipsoid(p, tuple(middle), (radius, 0.120, radius)) - 0.004 * np.cos((p[:, 2] - middle[2]) * 60.0) * np.cos((p[:, 0] - middle[0]) * 60.0)
        d = np.abs(d + 0.0055) - 0.0055
        return cut(d, middle[1] + 0.003 - p[:, 1], 0.004)
    room = radius + 0.02
    bag = carved("net_bag", field, middle - vec(room, 0.15, room), middle + vec(room, 0.02, room), 0.0062, 400, region, "netting", on_chest)
    q = bag.points - middle
    bag.extra["mesh"] = np.stack([q @ broad, q @ way, q[:, 1]], -1)
    for piece in (pole, ring):
        piece.bones = on_chest(piece.points)
    return chosen(carried([pole, ring, bag], BACK) + [across(top, side, strap or region)], choice)


def flower(at: np.ndarray, face: np.ndarray, r: float, region: str, count: int = 9) -> list:
    """A big flower: a ring of pointed petals, a round heart."""
    face = unit(np.asarray(face, dtype=float)[None])[0]
    u = unit(np.cross(face, vec(0.0, 0.0, 1.0))[None])[0]
    v = np.cross(u, face)
    n = 2 * count
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    far = np.where(np.arange(n) % 2 == 0, r, 0.70 * r)
    ring = at + (np.cos(a) * far)[:, None] * u + (np.sin(a) * far)[:, None] * v - face * 0.012
    points = np.concatenate([ring, [at + face * 0.010], ring, [at - face * 0.022]])
    front = np.array([(k, (k + 1) % n, n) for k in range(n)])
    if np.cross(points[front[0, 1]] - points[front[0, 0]], points[n] - points[front[0, 0]]) @ face < 0.0:
        front = front[:, ::-1]
    back = front[:, ::-1] + n + 1
    side = np.where(np.arange(len(points))[:, None] <= n, face, -face)
    petals = Piece("flower", points, np.concatenate([front, back]), side * np.ones((len(points), 1)), region, None, 1.0, "petals")
    petals.extra["petal"] = np.concatenate([far / r, [0.0], far / r, [0.0]])
    b = np.linspace(0, 2 * math.pi, 9, endpoint=False) + 0.03
    way = np.cos(b)[:, None] * u + np.sin(b)[:, None] * v
    rows = [at + face * h + way * k * r for h, k in ((0.000, 0.36), (0.016, 0.30), (0.025, 0.12))]
    dome = np.concatenate(rows + [(at + face * 0.027)[None]])
    f = [(j * 9 + k, j * 9 + (k + 1) % 9, (j + 1) * 9 + k) for j in range(2) for k in range(9)]
    f += [(j * 9 + (k + 1) % 9, (j + 1) * 9 + (k + 1) % 9, (j + 1) * 9 + k) for j in range(2) for k in range(9)] + [(18 + k, 18 + (k + 1) % 9, 27) for k in range(9)]
    f = np.array(f)
    if np.cross(dome[f[0, 1]] - dome[f[0, 0]], dome[f[0, 2]] - dome[f[0, 0]]) @ (way[0] + face) < 0.0:
        f = f[:, ::-1]
    lift = np.concatenate([unit(way + face * k) for k in (0.3, 1.0, 3.0)] + [face[None]])
    return [petals, Piece("flower_heart", dome, f.copy(), lift, "fixed", None, 1.0, "button")]


def basket(top: Top, high: float = 1.260, wide: float = 0.255, region: str = "extra", kind: str = "loaves", side: float = 1.0, choice: str = "back") -> list:
    """A tall basket on the back, wider at its top than the shoulders, and out of it, over one shoulder, tall goods: long loaves, big flowers or
    bulrushes, in their own colours, and round loaves or leaves beside them. side: 1 they lean to the right."""
    rows = [(high, wide, 0.112, -0.282), (1.08, wide - 0.036, 0.104, -0.272), (0.780, wide - 0.090, 0.082, -0.250)]

    def field(p: np.ndarray) -> np.ndarray:
        d = column(p, rows)
        d = -join(-d, -np.maximum(p[:, 2] - high, 0.780 - p[:, 2]), 0.020)
        return d - 0.0022 * np.cos(p[:, 2] * 2 * math.pi / 0.040)
    body = carved("basket", field, vec(-wide - 0.03, -0.42, 0.75), vec(wide + 0.03, -0.14, high + 0.03), 0.0070, 400, region, "straw", on_chest)
    turn = np.linspace(0, 2 * math.pi, 23, endpoint=False) + 0.05  # not quite even: on an even ring scipy's cKDTree never ends inside Blender
    rim = stick("basket_rim", np.stack([np.sin(turn) * (wide + 0.002), np.cos(turn) * 0.114 - 0.282, high - 0.004 + 0.002 * np.sin(turn * 2.0)], -1), [0.0170] * 23, 5, region, "straw", closed=True)
    out = [body, rim]
    s = side
    if kind == "loaves":
        for (x, y, z), (tx, ty, tz), r in (((0.11, -0.300, 1.20), (0.470, -0.330, 1.540), 0.054), ((0.03, -0.260, 1.20), (0.300, -0.290, 1.660), 0.052), ((-0.06, -0.310, 1.20), (0.090, -0.340, 1.640), 0.048)):
            a, b = vec(s * x, y, z), vec(s * tx, ty, tz)
            loaf = stick("loaf", np.array([a, a + (b - a) * 0.35, a + (b - a) * 0.70, b]), [r * 0.95, r * 1.08, r * 1.05, r * 0.42], 8, "fixed", "loaf")
            loaf.extra["along"] = np.clip((loaf.points - a) @ (b - a) / ((b - a) @ (b - a)), 0.0, 1.0)
            out.append(loaf)
    elif kind == "flowers":
        for (x, y, z), (tx, ty, tz), r in (((0.10, -0.300, 1.22), (0.400, -0.300, 1.500), 0.098), ((0.03, -0.270, 1.22), (0.235, -0.330, 1.665), 0.092), ((0.14, -0.260, 1.22), (0.350, -0.230, 1.300), 0.080)):
            a, b = vec(s * x, y, z), vec(s * tx, ty, tz)
            out.append(stick("stalk", np.array([a, (a + b) / 2 + vec(-s * 0.015, 0, 0.02), b]), [0.0095, 0.0090, 0.0085], 5, "fixed", "stalk"))
            out += flower(b, vec(s * 0.18, 1.0, 0.12), r, "fixed")
    else:
        for (x, y, z), (tx, ty, tz) in (((0.10, -0.300, 1.22), (0.440, -0.310, 1.480)), ((0.05, -0.270, 1.22), (0.330, -0.330, 1.600)), ((0.00, -0.300, 1.22), (0.185, -0.300, 1.690)), ((0.13, -0.260, 1.22), (0.450, -0.260, 1.340))):
            a, b = vec(s * x, y, z), vec(s * tx, ty, tz)
            way = (b - a) / np.linalg.norm(b - a)
            out.append(stick("stalk", np.array([a, (a + b) / 2 + vec(-s * 0.012, 0, 0.02), b]), [0.0090, 0.0085, 0.0080], 5, "fixed", "stalk"))
            out.append(stick("reed", np.array([b - way * 0.004, b + way * 0.030, b + way * 0.105, b + way * 0.140]), [0.012, 0.030, 0.029, 0.010], 7, "fixed", "reed"))
    balls = [((-0.170, -0.272, 0.014), 0.066), ((-0.072, -0.300, 0.028), 0.070), ((0.045, -0.262, 0.026), 0.066), ((0.165, -0.290, 0.010), 0.064)]

    def heap(p: np.ndarray) -> np.ndarray:
        d = np.full(len(p), 9.0)
        for (x, y, up), r in balls:
            d = join(d, ellipsoid(p, (s * x * wide / 0.262, y, high + up), (r * 1.12, r, r * 0.86)), 0.004)
        return d
    out.append(carved("goods", heap, vec(-wide - 0.03, -0.42, high - 0.050), vec(wide + 0.03, -0.15, high + 0.12), 0.0066, 260, "fixed", "loaf" if kind == "loaves" else "leaf", on_chest))
    for piece in out:
        piece.bones = on_chest(piece.points)
    return chosen(carried(out, BACK) + loops(top, region), choice)


def lute(top: Top, side: float = 1.0, lean: float = 43.0, at: tuple = (0.235, -0.205, 0.750), region: str = "extra", trim: str = "trim", choice: str = "back") -> list:
    """A lute in its cloth bag, slung on the back: its round body stands out beside one hip, its long neck over the other shoulder. at: the
    body's middle; side: 1 its neck is on the right."""
    a = math.radians(lean)
    along, broad = vec(side * math.sin(a), 0.0, math.cos(a)), vec(side * math.cos(a), 0.0, -math.sin(a))
    middle = vec(-side * at[0], at[1], at[2])
    oval = lambda u, v, b, ru, rv: (np.sqrt((u / ru) ** 2 + ((v - b) / rv) ** 2 + 1e-9) - 1.0) * min(ru, rv)

    def field(p: np.ndarray) -> np.ndarray:
        q = p - middle
        u, v, w = q @ broad, q @ along, q[:, 1]
        flat = join(oval(u, v, 0.0, 0.178, 0.170), oval(u, v, 0.210, 0.128, 0.118), 0.060)
        neck = np.maximum(np.abs(u) - 0.045 - 0.022 * ease((v - 0.82) / 0.05), np.maximum(v - 0.985, 0.20 - v))
        flat = join(flat, neck, 0.050)
        thick = np.abs(w) - 0.052 + 0.016 * ease((v - 0.20) / 0.20)
        return -join(-flat, -thick, 0.026)
    ends = np.array([middle + along * 0.99, middle])
    bag = carved("lute", field, ends.min(0) - vec(0.20, 0.07, 0.20), ends.max(0) + vec(0.20, 0.07, 0.10), 0.0080, 640, region, "bag", on_chest)
    q = bag.points - middle
    bag.extra["stitch"] = np.abs(q[:, 1])
    out = [bag]
    for b, half in ((0.340, 0.088), (0.115, 0.136)):  # two bands that keep it shut
        turn = np.linspace(0, 2 * math.pi, 15, endpoint=False) + 0.04
        ring = np.stack([np.sign(np.cos(turn)) * np.abs(np.cos(turn)) ** 0.7 * half, np.sign(np.sin(turn)) * np.abs(np.sin(turn)) ** 0.7 * 0.056], -1)
        band = stick("pack_tie", middle + along * b + ring[:, :1] * broad + ring[:, 1:] * vec(0, 1.0, 0), [0.0080] * 15, 5, trim, "strap", closed=True)
        band.bones = on_chest(band.points)
        out.append(band)
    high, low = middle + along * 0.52, middle + along * 0.115 + broad * 0.05
    return chosen(carried(out, BACK) + [across(top, side, trim, (abs(high[0]), -0.160, high[2]), (abs(low[0]), -0.160, low[2]))], choice)


def wings(top: Top, region: str = "extra", trim: str = "trim", choice: str = "back") -> list:
    """A child's wings of cloth, big as a butterfly's in a storybook: two broad ones up beside the head, two round ones down beside the hips."""
    y0, z0 = -0.158, 1.090

    def flat(u: np.ndarray, v: np.ndarray) -> np.ndarray:
        """In the wing's own plane: u out from the back's middle, v up."""
        def leaf(cu, cv, ru, rv, tilt):
            a = math.radians(tilt)
            du, dv = u - cu, v - cv
            x, z = du * math.cos(a) + dv * math.sin(a), -du * math.sin(a) + dv * math.cos(a)
            return (np.sqrt((x / ru) ** 2 + (z / rv) ** 2 + 1e-9) - 1.0) * min(ru, rv)
        d = join(leaf(0.300, 0.190, 0.265, 0.165, 38.0), leaf(0.385, 0.290, 0.120, 0.120, 0.0), 0.050)
        d = join(d, leaf(0.245, -0.150, 0.205, 0.140, -36.0), 0.022)
        return join(d, leaf(0.060, 0.010, 0.080, 0.060, 0.0), 0.030)

    def field(p: np.ndarray) -> np.ndarray:
        u, v = p[:, 0], p[:, 2] - z0
        out = np.maximum(u, 0.0)
        level = y0 - 0.26 * out + 0.53 * out ** 2 + 0.006 * np.sin(u * 22.0 + v * 9.0)
        d = flat(u, v)
        sheet = np.abs(p[:, 1] - level) * 0.95 - 0.0050 - 0.0062 * ease((d + 0.020) / 0.008)
        return np.maximum(cut(sheet, -d, 0.006), 0.012 - u)
    right = carved("wing", field, vec(0.0, -0.34, 0.76), vec(0.58, -0.08, 1.54), 0.0058, 360, region, "wing", on_chest)
    u, v = right.points[:, 0], right.points[:, 2] - z0
    right.extra["wing"] = np.stack([u, v, flat(u, v)], -1)
    return chosen(carried([right, flipped(right, "wing")], BACK) + loops(top, trim, 0.086, under=True), choice)


# ---------------------------------------------------------------- bags

def sack(kind: str, half: tuple, region: str, goods: str) -> list:
    """A bag round its own middle, its broad side along y, what one sees of it at +x: "tote" soft and full, "moon" round as a drum, "wicker" a
    basket with round things in it. Whoever carries it moves the pieces to their place (set_down)."""
    hx, hy, hz = half
    if kind == "moon":
        out = [slab("tote", (hx, hy, hz), min(hy, hz), 0.022, region, "bag", 28, 0.010)]
    else:
        oval = 1.0 if kind == "wicker" else 0.62  # a tote's sides are flat, its corners round
        a = (np.arange(24) + 0.5) / 24 * 2 * math.pi
        x, y = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** oval, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** oval
        if kind == "wicker":  # (height, depth, width) in shares of its half sizes: the bottom, the sides, a braided rim, and inside it
            rows = [(-1.0, 0.62, 0.64), (-0.93, 0.78, 0.80), (-0.35, 0.87, 0.885), (0.25, 0.97, 0.975), (0.80, 1.05, 1.04), (0.85, 1.15, 1.09), (0.97, 1.18, 1.11), (1.05, 1.08, 1.05), (0.92, 0.92, 0.94)]
        else:
            rows = [(-1.0, 0.46, 0.82), (-0.92, 0.82, 0.96), (-0.68, 1.02, 1.03), (0.05, 1.03, 1.02), (0.80, 0.80, 0.93), (0.86, 0.92, 0.965), (0.99, 0.90, 0.955), (0.95, 0.72, 0.89)]
        crease = 0.0040 * np.cos(y * hy * 46.0 + 0.6) * np.sign(x) * (kind == "tote")
        loops = [np.stack([x * hx * deep + crease * ease((up + 0.1) / 0.8), y * hy * wide, np.full(24, up * hz)], -1) for up, deep, wide in rows]
        bag = turned("tote", loops, region, "straw" if kind == "wicker" else "bag", None, vec(0.0, 0.0, 0.72 * hz))
        bag.extra["back"] = np.concatenate([np.repeat(np.arange(len(rows)) == len(rows) - 1, 24), [False, True]]).astype(float)
        bag.extra["rim"] = np.full(len(bag.points), 0.06)
        out = [bag]
    if kind != "wicker":
        pocket = slab("tote", (0.010, hy * 0.46, hz * 0.40), 0.016, 0.008, region, "bag", 16, 0.003, False)
        pocket.points = pocket.points + vec(hx + (0.006 if kind == "moon" else 0.002), 0.0, -0.030 if kind == "moon" else -0.24 * hz)
        out.append(pocket)
    else:
        def heap(p: np.ndarray) -> np.ndarray:
            d = np.full(len(p), 9.0)
            for y_, up, r in ((-0.52, 0.010, 0.050), (0.02, 0.022, 0.056), (0.54, 0.008, 0.049)):
                d = join(d, ellipsoid(p, (0.004, y_ * hy, hz + up), (min(r, hx * 0.9), r, r * 0.80)), 0.010)
            return d
        out.append(carved("goods", heap, vec(-hx, -hy, hz - 0.045), vec(hx, hy, hz + 0.085), 0.0066, 150, goods, "scrunchie", on_chest))
    return out


def handbag(kind: str = "tote", half: tuple = (0.072, 0.170, 0.150), region: str = "extra", trim: str = "trim", goods: str = "trim", choice: str = "bag") -> list:
    """A bag in the left hand: its two handles run through the closed fingers and it moves with the hand. Made round the right hand at rest,
    whose long axis is straight up and down when it hangs (folk_stances.HOLDS, "carry"), then mirrored."""
    fist = F.wrist - HAND[:, 2] * 0.066 - HAND[:, 0] * 0.015
    drop = 0.086
    pieces = set_down(sack(kind, half, region, goods), fist - HAND[:, 2] * (drop + half[2]), HAND)
    wide = half[1] * (0.44 if kind != "moon" else 0.40)
    low = -drop - (0.016 if kind != "moon" else 0.030)
    for s in (1.0, -1.0):
        x = s * half[0] * 0.62
        path = [(x, -wide, low), (x * 0.92, -wide * 0.90, -0.052), (x * 0.40, -wide * 0.52, -0.014), (x * 0.14, 0.0, 0.0), (x * 0.40, wide * 0.52, -0.014), (x * 0.92, wide * 0.90, -0.052), (x, wide, low)]
        pieces.append(stick("handle", fist + np.array(path) @ HAND.T, [0.0082] * 7, 5, trim, "strap"))
    out = []
    for piece in pieces:
        piece.bones = {"hand.R": np.ones(len(piece.points))}
        left = flipped(piece, piece.name)
        left.by_arm = 1.0
        out.append(left)
    return chosen(carried(out, F.wrist * vec(-1.0, 1.0, 1.0)), choice)


def slung(top, side: float = -1.0, at: tuple = (0.262, -0.010, 0.530), kind: str = "moon", half: tuple = (0.062, 0.170, 0.160), turn: float = 68.0, region: str = "extra", trim: str = "trim", goods: str = "trim", hip: tuple = (0.165, 0.090, 0.890), skirt: tuple = (), choice: str = "bag", lean: float = 0.0) -> list:
    """A bag that lies against the hip, on a strap that runs over the other shoulder, its ends fastened to two rings on the bag. side: 1 on the
    right, -1 on the left; at: its middle, so far out that its flat side just touches the clothes; turn: how far it is turned from facing
    straight ahead to the side (degrees); lean: how far its top leans in (degrees), where trousers or a skirt spread downwards; hip: where the
    strap leaves the body; skirt: how far out and how high it lies on a wide skirt after that, (across, height)."""
    a, l = math.radians(turn), math.radians(lean)
    face, broad = vec(side * math.sin(a), math.cos(a), 0.0), vec(side * math.cos(a), -math.sin(a), 0.0)  # front corner in
    broad = broad if np.cross(face, broad)[2] > 0.0 else -broad
    face, up_ = face * math.cos(l) + vec(0, 0, math.sin(l)), vec(0, 0, math.cos(l)) - face * math.sin(l)
    axes = np.stack([face, broad, up_], -1)
    middle = vec(side * at[0], at[1], at[2])
    pieces = set_down(sack(kind, half, region, goods), middle, axes)
    reach = half[1] * (0.62 if kind == "moon" else 0.80)
    up = half[2] * (0.80 if kind == "moon" else 0.96)
    knobs = sorted((middle + broad * s * reach + up_ * up for s in (1.0, -1.0)), key=lambda q: -q[1])  # the one in front first
    round_ = np.linspace(0, 2 * math.pi, 9, endpoint=False) + 0.05
    for knob in knobs:
        ring = knob + vec(0, 0, 0.012) + (np.cos(round_) * 0.019)[:, None] * broad + (np.sin(round_) * 0.017)[:, None] * vec(0, 0, 1.0)
        pieces.append(stick("ring", ring, [0.0052] * 9, 4, "fixed", "brass", closed=True))
    for piece in pieces:
        piece.bones = {"hips": np.ones(len(piece.points))}
    hang = 0.5 * (knobs[0] + knobs[1])
    front, back = knobs[0] + vec(0, 0, 0.026), knobs[1] + vec(0, 0, 0.026)
    hx, hy, hz = hip
    fore, aft = [vec(side * hx, hy, hz)], [vec(side * hx, -0.105, hz - 0.012)]
    if skirt:
        fore, aft = [vec(side * skirt[0], 0.075, skirt[1])] + fore, aft + [vec(side * skirt[0], -0.085, skirt[1])]
    path = [front, front * 0.5 + fore[0] * 0.5] + fore + [vec(side * (hx - 0.095), 0.165, 0.990), vec(-side * 0.018, 0.150, 1.098), vec(-side * 0.084, 0.070, 1.224), vec(-side * 0.092, -0.030, 1.242), vec(-side * 0.050, -0.140, 1.120),
                                                                 vec(side * (hx - 0.110), -0.150, 0.985)] + aft + [back * 0.5 + aft[-1] * 0.5, back]
    n = 34
    far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(np.array(path), axis=0), axis=1))])
    s = np.linspace(0.0, far[-1], n)
    first, last = far[1 + len(fore)], far[-2 - len(aft)]  # up to the hip it hangs free, or lies on the skirt
    strap = strap_over(top, path, 0.0140, 0.0064, trim, "satchel_strap", n, ends=(int((s < first - 0.010).sum()), int((s > last + 0.010).sum())))
    near = np.minimum(np.linalg.norm(strap.points - front, axis=1) / np.linalg.norm(front - fore[-1]), np.linalg.norm(strap.points - back, axis=1) / np.linalg.norm(back - aft[0]))
    share = 1.0 - ease(near / 0.95)
    strap.tied = (hang, share)
    own = {k: w * (1.0 - share) for k, w in strap.bones.items()}
    own["hips"] = own.get("hips", 0.0) + share
    strap.bones = own
    strap.sleeveless = True  # its ends stay at the bag
    return chosen(carried(pieces, hang) + [strap], choice)
