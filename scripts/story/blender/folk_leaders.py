"""The five gym leaders, the healer and Benny in his shop (build_folk.py): each one a model of their own, in the clothes of
what they do, out of the townsfolk's faces, hair and wardrobe. Benny follows his picture in the
game (assets/pack/benny.webp).
"""

import math

import numpy as np

import folk_clothes as wear
import folk_grownups as elders
import folk_hair as hairs
import folk_styles as styles
import folk_wardrobe as robe
from folk_body import skin_weights, stick
from folk_grown import Grown
from folk_head import Face
from folk_people import BLUE, BROWN, DARK, GREEN, GREY, HAZEL, MAN, WOMAN, Person, arms
from folk_sdf import vec


def in_region(pieces: list, names: tuple, region: str) -> list:
    """The pieces so named in another part's colour."""
    for piece in pieces:
        if piece.name.split(".")[0] in names:
            piece.region = region
    return pieces


def pinned(pieces: list, x: float, z: float, r: float, kind: str, region: str = "trim", on: str = "top") -> list:
    """Their sign on the chest."""
    top = next(p for p in pieces if p.name == on)
    return pieces + [wear.emblem(top, x, z, r, 0.0040, kind, region)]


def beads(region: str = "trim") -> list:
    """A string of shells round the neck."""
    n = 44
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    path = np.stack([np.sin(a) * 0.060, np.cos(a) * 0.056 - 0.004, 1.246 - 0.024 * np.clip(np.cos(a), 0, 1) ** 1.5 + 0.006 * np.clip(-np.cos(a), 0, 1)], -1)
    string = stick("beads", path, [0.0056 if k % 2 else 0.0034 for k in range(n)], 6, region, "plain", closed=True)
    string.bones = skin_weights(string.points, np.zeros(len(string.points)))
    return [string]


def windblown(face: Face) -> hairs.Hair:
    """Benny's thick hair: swept over from one side, its ends flicking out over the ears and into the neck."""
    hair, s = hairs.tousled(face, 9), hairs.Scalp(face)
    for t0, u0, t1, u1, off1, t2, u2, off2, wide in (
            (52, 46, 70, 22, 0.024, 84, -4, 0.034, 0.0185), (66, 40, 92, 14, 0.026, 104, -12, 0.037, 0.0185), (90, 44, 116, 10, 0.024, 128, -18, 0.034, 0.0190),
            (120, 42, 142, 6, 0.022, 152, -24, 0.030, 0.0190), (50, 56, 74, 36, 0.034, 92, 16, 0.043, 0.0175)):
        for side in (1.0, -1.0):  # the ends beside the brow, over the ears and behind them
            hair.locks.append(hairs.Lock(s.path([(side * t0, u0, 0.010), (side * t1, u1, off1), (side * t2, u2, off2)]), wide, 0.0085, root=0.65, full=0.45, tip=0.08))
    for t0, u0, t1, u1, off1, t2, u2, off2 in ((36, 58, 20, 52, 0.036, -14, 26, 0.026), (30, 64, 0, 58, 0.044, -36, 28, 0.030), (20, 72, -20, 62, 0.047, -60, 30, 0.032)):  # the big sweep over the brow
        hair.locks.append(hairs.Lock([s.at(t0, u0, 0.010), s.at(t1, u1, off1), s.at((t1 + t2) / 2, (u1 + u2) / 2 + 4, (off1 + off2) / 2 + 0.004), s.at(t2, u2, off2)], 0.0215, 0.0105, root=0.6, full=0.48, tip=0.10))
    return hair


def ranger() -> list:
    """Hazel: a green jacket over a shirt with leaves on it, shorts, long socks."""
    return in_region(robe.jacket(2100), ("cuff", "hem", "collar"), "trim") + wear.tee() + robe.shorts() + robe.bare_legs() + robe.long_socks(0.300) + arms()


def surfer() -> list:
    """Marlo: an open shirt full of waves, shorts, shells round the neck."""
    return wear.overshirt() + wear.tee() + robe.shorts() + arms() + robe.bare_legs() + beads()


def smith() -> list:
    """Bram: rolled sleeves under a smith's leather bib, a flame on it."""
    shirt = elders.shirt("top", 1, tuck=0.902, reach=1.30, buttons=False)
    legs = wear.jeans(False)
    p, f = legs[0].high[0], legs[0].high[1]
    bib = robe.bib(shirt[0], "extra", pocket=False)
    front = next(p_ for p_ in bib if p_.name == "bib")
    return shirt + legs + [robe.waistband(p, f, region="extra")] + bib + [wear.emblem(front, 0.0, 0.985, 0.036, 0.0036, "flame", "trim")] + arms()


def flyer() -> list:
    """Wren: a light windbreaker with a flash on it."""
    top = [p for p in wear.hoodie(1) if p.name != "emblem"]
    return pinned(top, 0.0, 1.040, 0.050, "bolt") + robe.chinos() + arms()


def stargazer() -> list:
    """Sol: a long midnight coat full of stars, edged in gold."""
    under = elders.seen_in_front(elders.shirt("under", 1, hem=0.760))
    coat = in_region(elders.cardigan(0.470, 2, 0.060, 3500), ("cuff",), "trim")
    return under + pinned(coat, 0.100, 1.110, 0.026, "star") + robe.chinos() + arms()


def nurse() -> list:
    """The healer: a white coat with a heart, over a blouse."""
    under = elders.seen_in_front(elders.shirt("under", 0, hem=0.760))
    coat = in_region(elders.cardigan(0.500, 2, 0.052, 3400), ("cuff",), "trim")
    return under + pinned(coat, 0.100, 1.105, 0.024, "heart") + robe.chinos() + arms()


def shopkeeper() -> list:
    """Benny: a dark polo, jeans turned up."""
    return robe.polo() + wear.jeans() + arms(0.45)


LEADERS = {p.name: p for p in (
    Person("hazel", head_scale=1.075, wide=1.0, long=1.01, shoes="boot", shoe_high=0.150, grown=Grown(**WOMAN),
           face=Face(cheeks=1.10, jaw=0.86, chin=0.8, short=0.0050, blush=1.45, nose=0.90, eye=(0.0440, -0.0120), eye_up=0.0206, eye_wide=0.0272, eye_tilt=0.0028, mouth_wide=0.0290, smile=0.0098, lash=1.15, wing=1.1, brow_thick=1.0, brow_arch=1.10, freckles=0.95, iris=GREEN),
           clothes=ranger, hair=hairs.ponytail, head_wear=lambda f, h: [hairs.scrunchie("trim")], hair_triangles=4400, outer="jacket", cloths={"jacket": "nylon", "belt": "knit"}, sock_top=0.300,
           print_codes=("3f8a45", "a9c74e"), print_kind="leaf", print_at=1.045, print_size=1.7,
           colours={"skin": "f0bd97", "hair": "b9572b", "top": "3f9a48", "bottom": "7a4a2c", "trim": "f3c552", "shoes": "8a5230", "extra": "f3c552", "under": "fbf3e0", "socks": "f3ead6", "brow": "a04c24"},
           manner={"arms": "hip", "habit": "look", "arms_out": 6.0, "lift": 1.5, "tip": 1.5}),
    Person("marlo", head_scale=1.060, wide=0.98, long=1.05, jaw_wide=1.02, shoes="slip", shoe_high=0.086, grown=Grown(**MAN), stout=0.03,
           face=Face(cheeks=0.98, jaw=1.14, chin=1.4, short=0.0, blush=0.9, nose=1.30, lips=1.20, eye=(0.0436, -0.0114), eye_up=0.0176, eye_wide=0.0258, eye_tilt=0.0016, mouth_wide=0.0340, smile=0.0125, lash=0.80, wing=0.35, brow_thick=1.45, brow_arch=0.75, stubble=0.18, iris=BLUE),
           clothes=surfer, hair=styles.curtains, hair_triangles=5200, motif="waves", motif_ground="3f92da", cloths={"shirt": "cotton"},
           print_codes=("2f78b8", "f2c14e"), print_kind="hills", print_at=1.040, print_size=1.05,
           colours={"skin": "c98a5c", "hair": "2a2024", "top": "f6f1e2", "bottom": "2f4a7a", "trim": "f8efdc", "shoes": "f0c257", "extra": "f0c257", "under": "fbf6ea", "socks": "fbf6ea", "brow": "2a1f20"},
           manner={"arms": "pocket", "habit": "hair", "arms_out": 7.0, "lift": 2.0, "tip": -1.5}),
    Person("bram", head_scale=1.075, wide=1.06, long=1.03, jaw_wide=1.06, shoes="boot", shoe_high=0.132, grown=Grown(**{**MAN, "belly": 0.020, "shoulders": 0.024, "size": 1.110}), stout=0.20,
           face=Face(cheeks=1.10, jaw=1.24, chin=1.4, short=0.0, blush=1.55, nose=1.55, lips=1.05, eye=(0.0440, -0.0114), eye_up=0.0166, eye_wide=0.0252, eye_low=0.0142, eye_tilt=0.0008, mouth_wide=0.0340, smile=0.0125, lash=0.70, wing=0.25, brow_thick=1.75, brow_arch=0.80, brow_at=-0.0010, lines=0.25, iris=BROWN),
           clothes=smith, hair=lambda f: elders.bearded(elders.parted(f, 127, 26.0, 1.15, 0.2), 0.034, 171, 1.15), hair_triangles=8600,
           cloths={"plain_top": "cotton", "bib": "leather", "strap": "leather", "waist": "leather", "rolled": "cotton"},
           colours={"skin": "eab089", "hair": "8e4220", "top": "a8382c", "bottom": "3f3a40", "trim": "f6b93e", "shoes": "4a3228", "extra": "4a2c1e", "under": "f6eedd", "socks": "8a7a66", "brow": "74351a"},
           manner={"arms": "ease", "habit": "scratch", "arms_out": 11.0, "lift": 1.5}),
    Person("wren", head_scale=1.065, wide=0.96, long=1.02, shoes="boot", shoe_high=0.128, grown=Grown(**WOMAN), stout=-0.03,
           face=Face(cheeks=1.00, jaw=0.86, chin=1.0, short=0.0030, blush=1.25, nose=0.94, eye=(0.0436, -0.0116), eye_up=0.0200, eye_wide=0.0268, eye_tilt=0.0044, mouth_wide=0.0275, smile=0.0088, lash=1.10, wing=1.25, brow_thick=1.05, brow_arch=1.0, brow_tilt=0.0026, iris=GREY),
           clothes=flyer, hair=lambda f: elders.parted(f, 133, -22.0, 1.25, 0.9), head_wear=lambda f, h: styles.goggles(f), hair_triangles=6800, cloths={"top": "nylon", "hood": "nylon"},
           colours={"skin": "f3c8a6", "hair": "e6bd68", "top": "9a86ea", "bottom": "3d4270", "trim": "f6d24e", "shoes": "5a4f96", "extra": "4a3f5c", "under": "f6eedd", "socks": "f6d24e", "brow": "b98c46"},
           manner={"arms": "hip", "flip": True, "habit": "look", "arms_out": 6.0, "lift": 2.0, "tip": -2.0}),
    Person("sol", head_scale=1.055, wide=0.98, long=1.07, jaw_wide=1.0, shoes="boot", shoe_high=0.130, grown=Grown(**{**MAN, "size": 1.115}),
           face=Face(cheeks=0.96, jaw=1.06, chin=1.4, short=-0.0010, blush=0.7, nose=1.32, lips=1.60, eye=(0.0434, -0.0112), eye_up=0.0176, eye_wide=0.0262, eye_tilt=0.0026, mouth_wide=0.0310, smile=0.0086, lash=0.95, wing=0.55, brow_thick=1.30, brow_arch=1.05, iris=("8a5a1c", "f0c04a", "33200c")),
           clothes=stargazer, hair=elders.short_curls, hair_triangles=8200, outer="jumper", cloths={"jumper": "velvet", "strap_knit": "velvet", "plain_top": "cotton"}, motif="stars", motif_ground="2f3a8c",
           colours={"skin": "7a4a30", "hair": "241a1c", "top": "f6dc92", "bottom": "2a2c52", "trim": "f0c14c", "shoes": "3a2f4a", "extra": "f0c14c", "under": "e9e4f4", "socks": "f0c14c", "brow": "1d1415"},
           manner={"arms": "behind", "habit": "look", "arms_out": 6.0, "lift": 2.5, "tip": 1.0}),
    Person("healer", head_scale=1.060, wide=0.99, long=1.03, shoes="slip", shoe_high=0.086, grown=Grown(**WOMAN),
           face=Face(cheeks=1.08, jaw=0.88, chin=0.8, short=0.0040, blush=1.4, nose=0.98, lips=1.25, eye=(0.0438, -0.0118), eye_up=0.0200, eye_wide=0.0270, eye_tilt=0.0018, mouth_wide=0.0285, smile=0.0100, lash=1.15, wing=0.95, brow_thick=0.95, brow_arch=1.15, rouge=0.25, iris=HAZEL),
           clothes=nurse, hair=styles.waves, head_wear=lambda f, h: styles.hair_band(f, "trim", off=0.0265), hair_triangles=7200, outer="jumper", cloths={"jumper": "cotton", "strap_knit": "cotton", "plain_top": "jersey"},
           colours={"skin": "f0bf9a", "hair": "6e3c24", "top": "fbf6ee", "bottom": "e88f8a", "trim": "e5606a", "shoes": "e5606a", "extra": "e5606a", "under": "fbe3dc", "socks": "fbf6ee", "brow": "5c3220"},
           manner={"arms": "front", "habit": "hair", "arms_out": 6.0, "lift": 1.0, "tip": 1.5}),
    Person("benny", head_scale=1.170, wide=1.05, long=0.99, jaw_wide=1.03, shoes="trainer", shoe_high=0.112, grown=Grown(**{**MAN, "size": 1.045, "legs": 1.0}), stout=0.10,
           face=Face(cheeks=1.12, jaw=1.12, chin=1.1, short=0.0030, blush=1.35, nose=1.42, lips=1.05, eye=(0.0446, -0.0118), eye_up=0.0204, eye_wide=0.0272, eye_tilt=0.0004, mouth_wide=0.0325, smile=0.0100, lash=0.80, wing=0.3, brow_thick=1.70, brow_arch=0.75, brow_at=0.0030, stubble=0.55, iris=("4a4a22", "93a04e", "1f1c0c")),
           clothes=shopkeeper, hair=lambda f: elders.bearded(windblown(f), -0.006, 181, 0.40, True, 15.0), head_wear=lambda f, h: styles.glasses(f, "extra", 0.40, 2.1), hair_triangles=8000,
           cloths={"plain_top": "cotton", "collar_round": "cotton", "strap": "cotton"},
           colours={"skin": "e0a077", "hair": "35261c", "top": "3b393e", "bottom": "4a5f86", "trim": "d8cdc4", "shoes": "3a3234", "extra": "26242a", "under": "8a848c", "socks": "98a4ba", "brow": "2a1a16"},
           manner={"arms": "pocket", "habit": "scratch", "arms_out": 8.0, "lift": 1.0, "tip": 1.0}),
)}
