"""The five gym leaders, the healer and Benny in his shop (build_folk.py): each one a model of their own, in the clothes of
what they do, out of the townsfolk's faces, hair and wardrobe. Benny's face, body and hair
have builders of their own (folk_keeper.py).
"""

import math

import numpy as np

import folk_clothes as wear
import folk_finish as finish
import folk_grownups as elders
import folk_hair as hairs
import folk_manes as manes
import folk_outfits as fits
import folk_tresses as tresses
import folk_hats as hats
import folk_keeper as keeper
import folk_keeper_body as keeper_body
import folk_keeper_face as keeper_face
import folk_styles as styles
import folk_wardrobe as robe
from folk_body import filled_out, skin_weights, stick
from folk_grown import Grown
from folk_head import Face
from folk_people import BLUE, BROWN, GREEN, GREY, HAZEL, MAN, WOMAN, Person, arms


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
    """Benny: a dark polo, jeans turned up, on a body of his own."""
    legs = wear.jeans(triangles=2150)
    filled_out(legs, 0.07)
    legs = [keeper_body.under_shirt(p) if p.name == "jeans" else p for p in legs]
    arm = keeper_body.arm()
    return keeper_body.polo() + legs + [arm, arm.mirrored("arm.L")]


LEADERS = {p.name: p for p in (
    Person("hazel", head_scale=1.075, wide=1.0, long=1.01, shoes="boot", shoe_high=0.165, shoe_big=1.22, throat=0.26, sole="shoes", grown=Grown(**{**WOMAN, "fall": 0.015}), hands=finish.HANDS,
           face=Face(cheeks=1.10, jaw=0.86, chin=0.8, short=0.0050, blush=1.45, nose=0.90, eye=(0.0440, -0.0120), eye_up=0.0206, eye_wide=0.0272, eye_tilt=0.0028, mouth_wide=0.0290, smile=0.0098, lash=1.15, wing=1.1, brow_thick=1.0, brow_arch=1.10, freckles=0.95, iris=GREEN),
           clothes=fits.hazel, hair=manes.fountain, head_wear=lambda f, h: manes.tie_ring(*h.tie, "trim"), hair_triangles=5450, outer="jacket", cloths={"jacket": "nylon", "belt": "leather"},
           pattern={"top": ("leaves", 1.45, "1c5f38", "9ad873")},
           colours={"skin": "f0bd97", "hair": "b9572b", "top": "3f9a48", "bottom": "7a4a2c", "trim": "f3c552", "shoes": "8a5230", "extra": "f3c552", "under": "fbf3e0", "socks": "f3ead6", "brow": "a04c24"},
           manner={"hello": "open", "tell": "roll", "arms": ("hip", "carry"), "habit": "hair", "arms_out": 8.0, "wide": 0.030, "lift": 1.5, "tip": 1.5}),
    Person("marlo", hands=finish.HANDS, throat=0.32, head_scale=1.060, wide=0.98, long=1.05, jaw_wide=1.02, shoes="slip", shoe_high=0.086, grown=Grown(**{**MAN, "size": 1.105, "legs": 1.090, "fall": 0.018}), stout=0.03,
           face=Face(cheeks=0.98, jaw=1.14, chin=1.4, short=0.0, blush=0.9, nose=1.30, lips=1.20, eye=(0.0436, -0.0114), eye_up=0.0176, eye_wide=0.0258, eye_tilt=0.0016, mouth_wide=0.0340, smile=0.0125, lash=0.80, wing=0.35, brow_thick=1.45, brow_arch=0.75, stubble=0.18, iris=BLUE),
           clothes=fits.marlo, hair=manes.swept_back, hair_triangles=6000, pattern={"top": ("waves", 1.6, "", "", "3f92da"), "towel": ("stripes", 1.5, "c9922f", "")}, cloths={"shirt": "cotton"},
           print_codes=("2f78b8", "f2c14e"), print_kind="hills", print_at=1.040, print_size=1.05,
           colours={"skin": "c98a5c", "hair": "2a2024", "top": "f6f1e2", "bottom": "2f4a7a", "trim": "f8efdc", "shoes": "f0c257", "extra": "f0c257", "under": "fbf6ea", "socks": "fbf6ea", "brow": "2a1f20"},
           manner={"hello": "high", "tell": "open", "arms": ("towel", "towel"), "habit": "scratch", "arms_out": 11.0, "wide": 0.040, "lift": 2.0, "tip": -1.5}),
    Person("bram", head_scale=1.075, wide=1.06, long=1.03, jaw_wide=1.06, shoes="boot", shoe_high=0.150, shoe_big=1.30, throat=0.62, sole="shoes", hand_big=1.24, gloves="socks", hands=finish.HANDS,
           grown=Grown(**{**MAN, "belly": 0.030, "shoulders": 0.044, "size": 1.120, "fall": 0.026}), stout=0.26,
           face=Face(cheeks=1.10, jaw=1.24, chin=1.4, short=0.0, blush=1.55, nose=1.55, lips=1.05, eye=(0.0440, -0.0114), eye_up=0.0172, eye_wide=0.0256, eye_low=0.0142, eye_tilt=0.0008, mouth_wide=0.0340, smile=0.0125, lash=0.70, wing=0.25, brow_thick=1.90, brow_arch=0.80, brow_at=-0.0010, lines=0.25, iris=BROWN),
           clothes=fits.bram, hair=lambda f: manes.to_the_collar(manes.great_beard(manes.combed(f, 127, 20.0, 0.034, 0.028, -34.0, 1.25, 0.016), 0.125, 1.10, 1.25, 171, 0.020, (0.066, 0.030, 1.20)), 173, 0.088), hair_triangles=6300,
           cloths={"plain_top": "cotton", "bib": "leather", "strap": "leather", "belt": "leather", "rolled": "cotton"}, outer="plain_top",
           colours={"skin": "eab089", "hair": "8e4220", "top": "a8382c", "bottom": "3f3a40", "trim": "f6b93e", "shoes": "4a3228", "extra": "a06c3e", "under": "f6eedd", "socks": "c08e58", "brow": "74351a"},
           manner={"hello": "open", "tell": "beat", "arms": ("wide", "brace"), "spots": {"brace": (0.088, 1.110)}, "habit": "beard", "arms_out": 15.0, "wide": 0.062, "lift": 1.5}),
    Person("wren", hands=finish.HANDS, throat=0.22, shoe_big=1.10, sole="extra", head_scale=1.065, wide=0.96, long=1.02, shoes="boot", shoe_high=0.128, grown=Grown(**{**WOMAN, "size": 1.050, "legs": 1.070, "fall": 0.015}), stout=-0.03,
           face=Face(cheeks=1.00, jaw=0.86, chin=1.0, short=0.0030, blush=1.25, nose=0.94, eye=(0.0436, -0.0116), eye_up=0.0200, eye_wide=0.0268, eye_tilt=0.0044, mouth_wide=0.0275, smile=0.0088, lash=1.10, wing=1.25, brow_thick=1.05, brow_arch=1.0, brow_tilt=0.0026, iris=GREY),
           clothes=fits.wren, hair=manes.windswept, head_wear=lambda f, h: hats.goggles(f), hair_triangles=6200, outer="jacket", cloths={"jacket": "nylon"}, pattern={"scarf": ("stripes", 1.7, "d0a52c", ""), "scarf_end": ("stripes", 1.7, "d0a52c", "")},
           colours={"skin": "f3c8a6", "hair": "e6bd68", "top": "9a86ea", "bottom": "3d4270", "trim": "f6d24e", "shoes": "5a4f96", "extra": "4a3f5c", "under": "f6eedd", "socks": "f6d24e", "brow": "b98c46"},
           manner={"hello": "high", "tell": "roll", "arms": ("hip", "pocket"), "habit": "look", "arms_out": 9.0, "wide": 0.036, "lift": 2.0, "tip": -2.0}),
    Person("sol", hands=finish.HANDS, throat=0.24, head_scale=1.055, wide=0.98, long=1.07, jaw_wide=1.0, shoes="boot", shoe_high=0.130, grown=Grown(**{**MAN, "size": 1.095, "legs": 1.075, "fall": 0.018}),
           face=Face(cheeks=0.96, jaw=1.06, chin=1.4, short=-0.0010, blush=0.7, nose=1.32, lips=1.60, eye=(0.0434, -0.0112), eye_up=0.0176, eye_wide=0.0262, eye_tilt=0.0026, mouth_wide=0.0310, smile=0.0086, lash=0.95, wing=0.55, brow_thick=1.30, brow_arch=1.05, iris=("8a5a1c", "f0c04a", "33200c")),
           clothes=fits.sol, hair=lambda f: manes.cloud(f, 135, (0.146, 0.138, 0.136), (0.0, -0.028, 0.098), 176, 0.0185, -0.014, 0.062, 1.25), hair_triangles=6400, outer="jumper", cloths={"jumper": "velvet"}, pattern={"top": ("stars", 1.7, "", "", "2f3a8c", "pits")},
           colours={"skin": "7a4a30", "hair": "241a1c", "top": "f6dc92", "bottom": "2a2c52", "trim": "f0c14c", "shoes": "3a2f4a", "extra": "f0c14c", "under": "e9e4f4", "socks": "f0c14c", "brow": "1d1415"},
           manner={"hello": "easy", "tell": "open", "arms": ("behind", "behind"), "habit": "chin", "arms_out": 10.0, "wide": 0.030, "lift": 2.5, "tip": 1.0}),
    Person("healer", hands=finish.HANDS, throat=0.22, head_scale=1.060, wide=0.99, long=1.03, shoes="slip", shoe_high=0.086, grown=Grown(**{**WOMAN, "size": 1.070, "legs": 1.080, "fall": 0.015}),
           face=Face(cheeks=1.08, jaw=0.88, chin=0.8, short=0.0040, blush=1.4, nose=0.98, lips=1.25, eye=(0.0438, -0.0118), eye_up=0.0200, eye_wide=0.0270, eye_tilt=0.0018, mouth_wide=0.0285, smile=0.0100, lash=1.15, wing=0.95, brow_thick=0.95, brow_arch=1.15, rouge=0.25, iris=HAZEL),
           clothes=fits.healer, hair=lambda f: tresses.low_side(f, 253, -1.0), head_wear=lambda f, h: styles.hair_band(f, "trim", off=0.0290) + tresses.ties(h, "trim", 0.0270, 0.0105, name="bun_tie"), hair_triangles=6200, outer="jacket", cloths={"jacket": "cotton"}, pattern={"under": ("hearts", 1.1, "dc7f7f", "")},
           colours={"skin": "f0bf9a", "hair": "6e3c24", "top": "fbf6ee", "bottom": "e88f8a", "trim": "e5606a", "shoes": "e5606a", "extra": "e5606a", "under": "fbe3dc", "socks": "fbf6ee", "brow": "5c3220"},
           manner={"hello": "warm", "tell": "heart", "arms": ("loose", "bag"), "spots": {"bag": (0.205, 0.785)}, "habit": "hair", "arms_out": 9.0, "wide": 0.034, "lift": 1.0, "tip": 1.5}),
    Person("benny", head_scale=1.045, wide=1.0, long=1.08, tall=1.02, jaw_wide=0.96, shoes="trainer", shoe_high=0.112, raised=0.0130, neck=keeper_body.neck, hand=keeper_body.hand, shoe_cut=dict(triangles=620, edge=26, cords=4), grown=Grown(size=1.127, legs=1.062, shoulders=0.034, belly=0.004, slope=0.034, beside=0.070),
           face=keeper_face.KeeperFace(blush=0.80, eye=(0.0430, -0.0070), eye_up=0.0092, eye_low=0.0075, eye_wide=0.0208, eye_tilt=0.0004, iris_big=0.0104, glints=1, mouth_at=-0.0820, mouth_wide=0.0360, smile=0.0072, lash=0.50, wing=0.15, whiskers=1.0,
                                       hollow=(1.10, 0.0095), neck_at=-0.1500, under=(1.05, 1.11, 1.18, 1.27, 1.39), close=0.86, egg=0.45, iris=("1a120d", "402c1f", "0c0806")),
           clothes=shopkeeper, hair=keeper.Strands, head_wear=lambda f, h: keeper.worn(f), hair_triangles=9500,
           cloths={"plain_top": "cotton", "collar_round": "cotton", "strap": "cotton"},
           colours={"skin": "cc8b62", "hair": "5e5e63", "top": "3b393e", "bottom": "4a5f86", "trim": "d8cdc4", "shoes": "3a3234", "extra": "1e1d22", "under": "8a848c", "socks": "98a4ba", "brow": "1b1516"},
           manner={"hello": "open", "tell": "open", "habit": "scratch", "arms_out": 2.0, "lift": 1.0, "tip": 1.0}),
)}
