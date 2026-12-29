"""Shared by the isles in the air (thunder-shelf, star-garden): an isle's rim as scripts/story/place_isles.gd draws it,
from the place's own table ("isles" in its place.gd), so its cliffs fit its ground.
"""

import math
import re


def isles(place_file: str) -> list:
    """[(x, z, half_x, half_z, seed), ...] from the place's "isles" key."""
    text = open(place_file).read()
    number = r"(-?[\d.]+)"
    found = re.findall(r'"at": Vector2\(%s, %s\), "half": Vector2\(%s, %s\), "seed": %s' % ((number,) * 5), text)
    return [tuple(float(n) for n in row) for row in found]


def rim(isle: tuple, a: float, less: float = 0.0) -> tuple:
    """The rim's point at angle `a` from the isle's own middle (x, z), `less` m inside it (PlaceIsles.rim)."""
    _, _, hx, hz, own = isle
    far = 1.0 + 0.055 * math.sin(3.0 * a + own) + 0.035 * math.sin(5.0 * a + 2.3 * own)
    return (math.cos(a) * far * (hx - less), math.sin(a) * far * (hz - less))


def around(isle: tuple, step: float, less: float = 0.0) -> list:
    """Angles spread evenly along the rim, `step` m apart or a little less."""
    fine = 720
    points = [rim(isle, 2 * math.pi * k / fine, less) for k in range(fine + 1)]
    run = [0.0]
    for k in range(fine):
        run.append(run[-1] + math.dist(points[k], points[k + 1]))
    count = math.ceil(run[-1] / step)
    out, k = [], 0
    for i in range(count):
        want = run[-1] * i / count
        while run[k + 1] < want:
            k += 1
        out.append(2 * math.pi * (k + (want - run[k]) / max(run[k + 1] - run[k], 1e-9)) / fine)
    return out
