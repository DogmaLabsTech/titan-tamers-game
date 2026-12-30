"""Who the townsfolk are (build_folk.py): each one's face, hair, clothes, colours and ways. One entry is one model;
PeoplePaint dresses each in other skins, hair and clothes colours at no cost, so a few models make a full town. All of
them are made up.
"""

import numpy as np

import folk_body as body
import folk_clothes as wear
import folk_grownups as elders
import folk_hair as hairs
import folk_styles as styles
import folk_wardrobe as robe
from folk_grown import Grown
from folk_head import HEAD, Face
from folk_sdf import ease, vec


class Person:
    """Who is built: the face, what they wear, their hair, colours and ways."""
    head_scale = 1.18
    wide, tall, long, jaw_wide = 1.0, 1.0, 1.0, 1.0  # the head's own shape: its width, over and under the eyes, the jaw's width
    stout = 0.0  # how much fuller (a share) the body is, clothes and all, than the slim one the clothes are cut on
    shoes = "trainer"
    capped = False
    check = False
    print_codes = None  # the two inks of the picture on their shirt
    print_kind, print_on, print_at, print_size = "hills", "under", 1.035, 1.0
    print_paint = None
    stripes = None
    diamonds = None  # the ink of the diamonds knitted into a waistcoat
    sock_ink, sock_top = None, 0.330
    cloths: dict = {}  # {a piece's paint or name: its cloth (folk_fabric.CLOTHS)}, beside folk_paint.CLOTH's
    motif, motif_ground = "", ""  # what is printed all over their top (folk_paint.motif) and the cloth's colour round it; "top" is the ink then
    outer = "shirt"  # the paint of what the pockets are sewn on
    badge_ink = (0.10, 0.22, 0.30)
    sole_line = None
    hairline: dict = {}
    hair_triangles = 6600
    shoe_high = 0.100
    head_wear = None
    grown = Grown()  # the body's own build (folk_grown.py): a kid's, as the clothes are cut

    def __init__(self, name: str, **own) -> None:
        self.name = name
        for k, v in own.items():
            assert k in ("face", "clothes", "hair", "colours", "manner") or hasattr(Person, k), k
            setattr(self, k, v)
        # A longer face grows upwards: the chin stays over the neck.
        self.head_at = HEAD + vec(0.0, 0.0, -0.0040 + 0.136 * self.head_scale * (self.long - 1.0))

    def _across(self, z: np.ndarray) -> np.ndarray:
        """How much wider the head is at height z (as the face is sculpted)."""
        return self.wide * (1.0 + (self.jaw_wide - 1.0) * ease((-0.010 - z) / 0.080) * (1.0 - ease((-0.115 - z) / 0.030)))

    def placed(self, q: np.ndarray) -> np.ndarray:
        """From the head's own measures (folk_head.py) to where it stands, in this head's shape."""
        out = np.array(q, dtype=float)
        z = out[..., 2].copy()
        out[..., 0] *= self._across(z)
        out[..., 2] = np.where(z < 0.0, z * self.long, z * self.tall)
        return out * self.head_scale + self.head_at

    def in_head(self, p: np.ndarray) -> np.ndarray:
        """placed(), backwards."""
        out = (np.asarray(p, dtype=float) - self.head_at) / self.head_scale
        z = np.where(out[..., 2] < 0.0, out[..., 2] / self.long, out[..., 2] / self.tall)
        out[..., 2] = z
        out[..., 0] /= self._across(z)
        return out

    def on_sleeve(self, p: np.ndarray) -> np.ndarray:
        w = body.skin_weights(p)
        return sum(v for k, v in w.items() if k.split(".")[0] in ("upper_arm", "forearm", "hand"))

    def worn_on_head(self, face: Face, hair) -> list:
        return self.head_wear(face, hair) if self.head_wear else []


def arms(top: float = 1.0) -> list:
    """The bare arms from `top` (0 the shoulder, 1 the elbow) down: what a cuff or a short sleeve shows of them."""
    arm = body.bare_arm(top)
    return [arm, arm.mirrored("arm.L")]


def raglan() -> list:
    top = robe.jumper()
    return robe.two_toned(top[0], "extra") + top[1:]


def aproned(top: list, tuck_shoes: float = 0.330) -> list:
    """A long skirt and its apron under a tucked-in top, the shins and socks that show."""
    skirt = elders.long_skirt()
    return top + skirt + elders.apron(top[0], skirt[0]) + robe.bare_legs(0.400) + wear.sock_roll()


WOMAN = dict(size=1.065, legs=1.075, shoulders=-0.002, waist=-0.075, hips=0.075, bust=0.013)
MAN = dict(size=1.095, legs=1.070, shoulders=0.017, waist=0.015, neck=0.17)


DARK = ("4a2a1a", "8a5430", "1c0f09")
BROWN = ("6a3d1c", "b9752f", "2a140a")
HAZEL = ("7a5a24", "c9a04a", "33220c")
GREEN = ("3f7f58", "a9d47a", "173526")
BLUE = ("3a6fa8", "9ad0ee", "15304f")
GREY = ("56708a", "b5cfdc", "22313f")

# A name never starts with another one and a "_": room_paint.take_out_textures() clears old pictures away by such names.
FOLK = {p.name: p for p in (
    Person("girl", jaw_wide=0.97, face=Face(cheeks=1.14, jaw=0.80, chin=0.6, short=0.0085, blush=1.45, nose=0.88, eye_up=0.0208, eye_wide=0.0266, mouth_wide=0.0250, smile=0.0078, lash=1.12, wing=1.0, brow_thick=0.92, brow_arch=1.15, iris=GREEN),
           clothes=lambda: wear.hoodie() + wear.skirt() + wear.leggings() + wear.sock_roll() + arms(), hair=hairs.ponytail, head_wear=lambda f, h: [hairs.scrunchie()], hair_triangles=7000,
           colours={"skin": "e8b08a", "hair": "a5643c", "top": "f0b63c", "bottom": "34477e", "trim": "fbf1dc", "shoes": "e2604e", "extra": "3fa39a", "under": "fbf3e4", "socks": "3a3f5c", "brow": "8a4f2c"},
           manner={"arms": "front", "flip": True, "habit": "hair", "arms_out": 5.0, "lift": 1.0, "tip": 2.5}),
    Person("bob_girl", wide=1.05, long=0.95, shoes="slip", shoe_high=0.090, face=Face(cheeks=1.24, jaw=0.88, chin=0.6, short=0.0085, blush=1.25, nose=0.78, nose_up=0.0010, eye=(0.0440, -0.0140), eye_up=0.0190, eye_wide=0.0262, eye_tilt=0.0034, mouth_wide=0.0210, smile=0.0062, lash=1.05, wing=1.2, brow_thick=0.95, brow_arch=0.80, brow_tilt=-0.0015, iris=DARK),
           clothes=lambda: robe.dungarees() + arms(), hair=styles.bob, stripes=(0.034, 0.012, (0.20, 0.34, 0.52)), hair_triangles=4700,
           colours={"skin": "f0c199", "hair": "2c2328", "top": "f7ecd8", "bottom": "4a6fa5", "trim": "f7ecd8", "shoes": "e9b23f", "extra": "d9574a", "under": "fbf3e4", "socks": "b9cde6", "brow": "2c2328"},
           manner={"arms": "behind", "habit": "look", "arms_out": 5.0, "lift": 0.0, "tip": -2.0}),
    Person("puffs_girl", wide=1.01, jaw_wide=0.92, shoes="strap", face=Face(cheeks=1.12, jaw=0.84, chin=0.7, short=0.0075, blush=0.9, nose=1.16, lips=1.70, eye=(0.0438, -0.0120), eye_up=0.0212, eye_wide=0.0268, eye_tilt=0.0026, mouth_wide=0.0272, smile=0.0098, lash=1.25, wing=1.1, brow_thick=1.0, brow_arch=1.20, brow_tilt=0.0020, iris=DARK),
           clothes=lambda: robe.pinafore() + arms(0.50) + robe.bare_legs(0.620) + robe.long_socks(0.300), hair=styles.puffs, head_wear=lambda f, h: styles.puff_ties(), sock_ink=None, sock_top=0.300, hair_triangles=7400,
           colours={"skin": "74452e", "hair": "2a1d1a", "top": "fbf1dc", "bottom": "d9604c", "trim": "fbf1dc", "shoes": "3f6f8f", "extra": "f0b63c", "under": "fbf3e4", "socks": "f0b63c", "brow": "2a1d1a"},
           manner={"arms": "hip", "habit": "look", "arms_out": 5.0, "lift": 1.5, "tip": 2.0}),
    Person("waves_girl", wide=0.95, long=1.05, shoes="slip", shoe_high=0.086, face=Face(cheeks=0.94, jaw=0.78, chin=1.1, short=0.0015, blush=1.2, nose=1.02, lips=1.15, eye=(0.0430, -0.0110), eye_up=0.0200, eye_wide=0.0272, eye_tilt=0.0030, mouth_wide=0.0258, smile=0.0060, lash=1.2, wing=1.25, brow_thick=1.02, brow_arch=1.05, iris=HAZEL),
           clothes=lambda: robe.dress() + arms(0.42) + robe.bare_legs(0.620) + wear.sock_roll(), hair=styles.waves, head_wear=lambda f, h: styles.hair_band(f), hair_triangles=7000,
           colours={"skin": "c98f66", "hair": "4b2f25", "top": "4aa39a", "bottom": "4aa39a", "trim": "fbf1dc", "shoes": "8a4f3a", "extra": "e8836b", "under": "fbf3e4", "socks": "fbf3e4", "brow": "3e281f"},
           manner={"arms": "front", "habit": "hair", "arms_out": 6.0, "lift": 1.0, "tip": -2.5}),
    Person("braids_girl", head_scale=1.22, wide=1.03, long=0.96, jaw_wide=0.99, shoes="boot", face=Face(cheeks=1.10, jaw=0.90, chin=0.8, short=0.0060, blush=1.5, nose=0.82, nose_up=0.0012, eye=(0.0452, -0.0135), eye_up=0.0220, eye_wide=0.0270, eye_tilt=0.0016, mouth_wide=0.0285, smile=0.0100, lash=1.0, wing=0.8, brow_thick=0.88, brow_arch=0.95, freckles=0.95, iris=BLUE),
           outer="jacket", clothes=lambda: robe.jacket() + wear.tee() + robe.shorts() + robe.bare_legs() + robe.long_socks() + arms(), hair=styles.braids, head_wear=lambda f, h: styles.braid_ties(h), sock_ink=(0.30, 0.42, 0.62), shoe_high=0.140, hair_triangles=6600,
           print_codes=("c9574a", "e9a23f"), print_kind="paw", print_at=1.040, print_size=1.15,
           colours={"skin": "f3c6a2", "hair": "dcae5f", "top": "5f86b8", "bottom": "b98d58", "trim": "f6eedd", "shoes": "d9574a", "extra": "d9574a", "under": "fbf3e4", "socks": "f6eedd", "brow": "b98744"},
           manner={"arms": "ease", "flip": True, "habit": "look", "arms_out": 6.0, "lift": 1.0, "tip": 1.5}),
    Person("boy", face=Face(cheeks=1.02, jaw=1.12, chin=1.3, short=0.0030, blush=1.3, nose=1.22, eye=(0.0440, -0.0135), eye_tilt=0.0004, mouth_wide=0.0300, smile=0.0082, lash=0.78, wing=0.35, brow_thick=1.36, brow_arch=0.62, brow_at=-0.0015, eye_up=0.0180, freckles=0.85, iris=BROWN),
           clothes=lambda: wear.jeans() + wear.tee() + wear.overshirt() + arms(), hair=hairs.tousled, check=True, shoe_high=0.118,
           colours={"skin": "b57f5c", "hair": "4a3022", "top": "4f9a78", "bottom": "3f5f96", "trim": "f6eedd", "shoes": "e0873a", "extra": "a9492e", "under": "f6eedd", "socks": "a9c0e2", "brow": "3e281c"},
           print_codes=("2f6f78", "f0b45a"), manner={"arms": "pocket", "habit": "scratch", "arms_out": 4.0, "lift": 0.5}),
    Person("curls_boy", tall=0.98, face=Face(cheeks=1.08, jaw=1.02, chin=1.0, short=0.0050, blush=1.2, nose=1.12, lips=1.15, eye=(0.0438, -0.0130), eye_tilt=0.0014, eye_up=0.0200, mouth_wide=0.0305, smile=0.0108, lash=0.95, wing=0.45, brow_thick=1.25, brow_arch=0.85, brow_tilt=0.0030, iris=DARK),
           clothes=lambda: robe.plain_hoodie() + robe.shorts() + robe.bare_legs() + robe.long_socks(0.225) + arms(), hair=styles.curls, sock_ink=(0.22, 0.45, 0.62), sock_top=0.225, shoe_high=0.112, hair_triangles=8200,
           colours={"skin": "a86f4a", "hair": "33221c", "top": "d9574a", "bottom": "4a5570", "trim": "fbf1dc", "shoes": "4f8fb0", "extra": "f0b63c", "under": "fbf3e4", "socks": "f6eedd", "brow": "2b1c17"},
           manner={"arms": "behind", "habit": "scratch", "arms_out": 5.0, "lift": 1.0, "tip": -1.5}),
    Person("crop_boy", wide=0.98, long=1.04, jaw_wide=1.03, stout=0.07, shoes="boot", face=Face(cheeks=0.94, jaw=1.24, chin=1.6, short=-0.0025, blush=0.8, nose=1.42, lips=1.60, eye=(0.0430, -0.0125), eye_tilt=0.0012, eye_up=0.0172, eye_wide=0.0246, mouth_wide=0.0325, smile=0.0080, lash=0.85, wing=0.35, brow_thick=1.30, brow_arch=0.70, iris=DARK),
           clothes=lambda: robe.vest() + robe.chinos() + arms(), hair=styles.crop, shoe_high=0.114, hair_triangles=3200,
           colours={"skin": "5f3828", "hair": "231817", "top": "e8953a", "bottom": "5b6b4e", "trim": "fbf1dc", "shoes": "9a6238", "extra": "f3ead6", "under": "4a6fa5", "socks": "fbf3e4", "brow": "231817"},
           manner={"arms": "ease", "flip": True, "habit": "look", "arms_out": 7.0, "lift": 1.5}),
    Person("curtains_boy", wide=0.94, long=1.05, jaw_wide=0.94, stout=-0.08, shoes="strap", face=Face(cheeks=0.92, jaw=0.86, chin=1.4, short=-0.0005, blush=1.1, nose=1.12, eye=(0.0442, -0.0140), eye_tilt=0.0030, eye_up=0.0162, eye_wide=0.0250, mouth_wide=0.0235, smile=0.0046, lash=0.80, wing=0.55, brow_thick=1.15, brow_arch=0.60, brow_tilt=-0.0040, iris=DARK),
           clothes=lambda: robe.tee() + robe.shorts() + arms(0.45) + robe.bare_legs() + wear.sock_roll(), hair=styles.curtains, head_wear=lambda f, h: styles.glasses(f), print_codes=("2f5f86", "e0683f"), print_kind="bolt", print_on="top", print_at=1.030, print_size=1.5,
           colours={"skin": "e6b48c", "hair": "272126", "top": "f3dfa6", "bottom": "3f6b5c", "trim": "f3dfa6", "shoes": "d9574a", "extra": "3a3a44", "under": "fbf3e4", "socks": "fbf3e4", "brow": "272126"},
           manner={"arms": "front", "habit": "look", "arms_out": 5.0, "lift": -0.5, "tip": 1.0}),
    Person("cap_boy", wide=1.05, long=0.97, jaw_wide=1.06, stout=0.13, capped=True, face=Face(cheeks=1.20, jaw=1.22, chin=1.1, short=0.0040, blush=1.45, nose=1.24, nose_up=0.0010, eye=(0.0448, -0.0130), eye_tilt=0.0006, eye_up=0.0178, eye_wide=0.0252, mouth_wide=0.0320, smile=0.0100, lash=0.75, wing=0.3, brow_thick=1.15, brow_arch=0.75, freckles=0.8, iris=GREY),
           clothes=lambda: raglan() + wear.jeans() + arms(), hair=styles.under_cap, head_wear=lambda f, h: styles.cap(f), shoe_high=0.118, print_codes=("d9574a", "2f5f86"), print_kind="leaf", print_on="top", print_at=1.030, print_size=2.0, hair_triangles=4200,
           colours={"skin": "eebd98", "hair": "b98146", "top": "f6eedd", "bottom": "55698c", "trim": "f6eedd", "shoes": "4f7f5f", "extra": "3f6f9f", "under": "f6eedd", "socks": "c6d3e6", "brow": "946030"},
           manner={"arms": "hip", "habit": "scratch", "arms_out": 5.0, "lift": 1.0, "tip": 1.5}),
    # Grown-ups.
    Person("bun_lady", head_scale=1.045, wide=0.99, long=1.04, shoes="slip", shoe_high=0.086, grown=Grown(**WOMAN), stout=0.05,
           face=Face(cheeks=1.02, jaw=0.90, chin=0.9, short=0.0010, blush=1.25, nose=1.10, lips=1.35, eye=(0.0432, -0.0110), eye_up=0.0182, eye_wide=0.0262, eye_tilt=0.0026, mouth_wide=0.0285, smile=0.0088, lash=1.15, wing=1.05, brow_thick=1.0, brow_arch=1.10, lines=0.30, rouge=0.30, iris=BROWN),
           clothes=lambda: aproned(elders.shirt("top", 0, tuck=0.905, reach=1.30, buttons=False)) + arms(), hair=lambda f: elders.bun(f, 101, (180.0, 0.0), 0.046, 10.0), hair_triangles=7400,
           colours={"skin": "c98f66", "hair": "3a2620", "top": "c9574a", "bottom": "6a4a3e", "trim": "fbf1dc", "shoes": "5a3d2e", "extra": "f3e6cc", "under": "fbf3e4", "socks": "fbf3e4", "brow": "2f1f1a"},
           manner={"arms": "front", "habit": "hair", "arms_out": 6.0, "lift": 0.5, "tip": 1.0}),
    Person("short_lady", head_scale=1.035, wide=0.97, long=1.06, shoes="boot", shoe_high=0.114, grown=Grown(**WOMAN),
           face=Face(cheeks=0.96, jaw=0.94, chin=1.2, short=-0.0020, blush=1.0, nose=1.04, lips=1.30, eye=(0.0430, -0.0108), eye_up=0.0176, eye_wide=0.0266, eye_tilt=0.0036, mouth_wide=0.0272, smile=0.0072, lash=1.20, wing=1.25, rouge=0.45, brow_thick=1.05, brow_arch=1.25, brow_tilt=0.0012, iris=GREEN),
           outer="jacket", clothes=lambda: robe.jacket() + wear.tee() + robe.chinos() + arms(), hair=lambda f: styles.bob(f, 23, False), hair_triangles=6800,
           colours={"skin": "f0c4a0", "hair": "8a4a2c", "top": "3f7f86", "bottom": "3f4560", "trim": "fbf1dc", "shoes": "7a4a34", "extra": "f0b63c", "under": "fbf1dc", "socks": "fbf3e4", "brow": "6a3820"},
           print_codes=("3f7f86", "f0b63c"), manner={"arms": "hip", "habit": "look", "arms_out": 6.0, "lift": 1.5, "tip": -1.5}),
    Person("wave_lady", head_scale=1.040, wide=0.98, long=1.03, shoes="boot", shoe_high=0.140, grown=Grown(**WOMAN),
           face=Face(cheeks=1.00, jaw=0.88, chin=0.9, short=0.0010, blush=0.9, nose=1.18, lips=1.65, eye=(0.0434, -0.0112), eye_up=0.0190, eye_wide=0.0268, eye_tilt=0.0030, mouth_wide=0.0280, smile=0.0082, lash=1.25, wing=1.2, brow_thick=1.0, brow_arch=1.15, rouge=0.35, iris=DARK),
           clothes=lambda: (lambda top: top + elders.long_skirt() + [robe.waistband(top[0].high[0], top[0].high[1], 0.882)] + robe.bare_legs(0.400))(elders.roll_neck(0.905)) + arms(),
           hair=styles.waves, hair_triangles=7400,
           colours={"skin": "8a5a3c", "hair": "231817", "top": "6a5aa8", "bottom": "3a3f6a", "trim": "6a5aa8", "shoes": "4a3a44", "extra": "f4e8c0", "under": "fbf3e4", "socks": "3a3f5c", "brow": "1d1413"},
           manner={"arms": "front", "flip": True, "habit": "hair", "arms_out": 6.0, "lift": 1.0, "tip": 2.0}),
    Person("beard_man", head_scale=1.060, wide=1.04, long=1.05, jaw_wide=1.04, shoes="boot", shoe_high=0.120, grown=Grown(**{**MAN, "belly": 0.012}), stout=0.14, check=True,
           face=Face(cheeks=1.00, jaw=1.26, chin=1.5, short=-0.0020, blush=1.1, nose=1.48, lips=1.05, eye=(0.0436, -0.0112), eye_up=0.0158, eye_wide=0.0250, eye_low=0.0142, eye_tilt=0.0010, mouth_wide=0.0325, smile=0.0110, lash=0.70, wing=0.25, brow_thick=1.65, brow_arch=0.70, brow_at=-0.0020, lines=0.35, iris=HAZEL),
           clothes=lambda: wear.jeans() + wear.tee() + wear.overshirt() + arms(), hair=lambda f: elders.bearded(elders.parted(f, 117, -28.0, 0.85, 0.0), 0.020, 151, 1.05), hair_triangles=6500,
           colours={"skin": "c08a62", "hair": "3a2620", "top": "4f7a4a", "bottom": "5a4a3c", "trim": "f6eedd", "shoes": "7a4f32", "extra": "a9492e", "under": "f0e2c4", "socks": "8a7a66", "brow": "2f1f1a"},
           print_codes=("4f7a4a", "e0a23f"), manner={"arms": "ease", "habit": "scratch", "arms_out": 8.0, "lift": 0.5}),
    Person("neat_man", head_scale=1.045, wide=0.97, long=1.08, jaw_wide=0.98, shoes="slip", shoe_high=0.088, grown=Grown(**MAN),
           face=Face(cheeks=0.92, jaw=1.08, chin=1.7, short=-0.0040, blush=0.9, nose=1.36, lips=1.15, eye=(0.0430, -0.0108), eye_up=0.0160, eye_wide=0.0252, eye_low=0.0144, eye_tilt=0.0016, mouth_wide=0.0315, smile=0.0094, lash=0.75, wing=0.30, brow_thick=1.35, brow_arch=0.85, lines=0.45, stubble=0.42, iris=BLUE),
           diamonds=(0.55, 0.60, 0.72), clothes=lambda: elders.waistcoat() + robe.chinos() + arms(), hair=lambda f: elders.parted(f, 111, 32.0, 1.0, 0.0), head_wear=lambda f, h: styles.glasses(f, "extra", 0.6), hair_triangles=5800,
           colours={"skin": "e0a67c", "hair": "4a2f22", "top": "3f5f8f", "bottom": "5a5148", "trim": "f6eedd", "shoes": "4a3226", "extra": "3a3230", "under": "f6f0e2", "socks": "f6eedd", "brow": "3a241a"},
           manner={"arms": "behind", "flip": True, "habit": "look", "arms_out": 6.0, "lift": 1.0, "tip": 1.0}),
    # Older people.
    Person("snow_grandpa", head_scale=1.070, wide=1.03, long=1.05, jaw_wide=1.03, shoes="slip", shoe_high=0.088, grown=Grown(size=1.045, legs=1.02, shoulders=0.010, belly=0.022, neck=0.12, stoop=6.0), stout=0.10,
           face=Face(cheeks=1.10, jaw=1.10, chin=1.2, blush=1.6, nose=1.62, lips=1.0, eye=(0.0432, -0.0118), eye_up=0.0150, eye_wide=0.0244, eye_low=0.0138, eye_tilt=-0.0012, mouth_wide=0.0310, smile=0.0110, lash=0.60, wing=0.15, brow_thick=1.75, brow_arch=0.95, brow_tilt=-0.0030, lines=0.85, iris=BLUE),
           outer="jumper", clothes=lambda: elders.seen_in_front(elders.shirt("under", 1, hem=0.760)) + elders.cardigan() + robe.chinos() + arms(), hair=lambda f: elders.bearded(elders.bald(f), 0.052, 153, 1.15), head_wear=lambda f, h: styles.glasses(f, "extra", 0.75), hair_triangles=8600,
           colours={"skin": "ecb48c", "hair": "f0ebe2", "top": "9a6a48", "bottom": "5a5f6a", "trim": "7a4f34", "shoes": "5a3d2e", "extra": "3a3a44", "under": "f6eedd", "socks": "f6eedd", "brow": "e4ddd2"},
           manner={"arms": "behind", "habit": "look", "arms_out": 6.0, "lift": 2.0}),
    Person("knit_grandpa", head_scale=1.060, wide=0.98, long=1.08, shoes="boot", shoe_high=0.118, grown=Grown(size=1.055, legs=1.03, shoulders=0.012, belly=0.008, neck=0.12, stoop=5.0), capped=True,
           face=Face(cheeks=0.92, jaw=1.12, chin=1.6, short=-0.0030, blush=1.2, nose=1.55, lips=1.1, eye=(0.0430, -0.0112), eye_up=0.0146, eye_wide=0.0242, eye_low=0.0134, eye_tilt=-0.0008, mouth_wide=0.0320, smile=0.0115, lash=0.60, wing=0.15, brow_thick=1.60, brow_arch=0.75, brow_tilt=-0.0020, lines=1.0, stubble=0.22, iris=DARK),
           clothes=lambda: robe.dungarees() + arms(), hair=lambda f: elders.with_moustache(elders.under_beanie(f), 1.10, 0.027, -0.002), head_wear=lambda f, h: elders.beanie(f), hair_triangles=5600,
           colours={"skin": "9a6443", "hair": "d8d4d2", "top": "d9c7a3", "bottom": "4a5f78", "trim": "d9c7a3", "shoes": "6a4a34", "extra": "3f6f7a", "under": "fbf3e4", "socks": "b9c4d0", "brow": "c4bfbc"},
           manner={"arms": "pocket", "habit": "scratch", "arms_out": 6.0, "lift": 1.5}),
    Person("bun_granny", head_scale=1.080, wide=1.03, long=0.98, shoes="slip", shoe_high=0.086, grown=Grown(size=1.010, legs=1.0, waist=0.01, hips=0.07, bust=0.012, belly=0.008, stoop=7.0), stout=0.09,
           face=Face(cheeks=1.16, jaw=0.96, chin=0.8, short=0.0045, blush=1.6, nose=1.16, lips=1.0, eye=(0.0434, -0.0125), eye_up=0.0160, eye_wide=0.0246, eye_low=0.0142, eye_tilt=-0.0004, mouth_wide=0.0265, smile=0.0092, lash=0.95, wing=0.5, brow_thick=0.95, brow_arch=1.15, brow_tilt=-0.0020, lines=0.85, iris=GREY),
           outer="jumper", clothes=lambda: elders.seen_in_front(elders.shirt("under", 0, tuck=0.905, reach=0.70)) + elders.long_skirt() + elders.cardigan(0.720, 2) + wear.leggings("socks") + arms(), hair=lambda f: elders.bun(f, 105, (180.0, 62.0), 0.042, 0.0, False, 1.10), head_wear=lambda f, h: styles.glasses(f, "extra"), hair_triangles=7400,
           colours={"skin": "f2c6a4", "hair": "d6d3d6", "top": "8f7ab0", "bottom": "5a5674", "trim": "6f5c92", "shoes": "6a4a5a", "extra": "a9713f", "under": "fbf1dc", "socks": "d9ccc4", "brow": "bdb8bc"},
           manner={"arms": "front", "habit": "look", "arms_out": 5.0, "lift": 2.0, "tip": 1.5}),
    Person("curl_granny", head_scale=1.075, wide=1.05, long=0.98, shoes="slip", shoe_high=0.086, grown=Grown(size=1.020, legs=1.0, waist=0.03, hips=0.09, bust=0.015, belly=0.014, stoop=4.0), stout=0.17,
           face=Face(cheeks=1.20, jaw=1.00, chin=0.9, short=0.0040, blush=1.3, nose=1.34, lips=1.45, eye=(0.0438, -0.0125), eye_up=0.0158, eye_wide=0.0248, eye_low=0.0140, eye_tilt=0.0004, mouth_wide=0.0300, smile=0.0105, lash=1.0, wing=0.6, brow_thick=1.0, brow_arch=1.20, lines=0.75, iris=DARK),
           clothes=lambda: aproned(robe.tee(0, 0.72, 0.780, tuck=0.908, triangles=2300)) + arms(0.50), hair=elders.short_curls, hair_triangles=8200,
           colours={"skin": "7c4e33", "hair": "c9c5c8", "top": "e0a03f", "bottom": "3f6f7a", "trim": "fbf1dc", "shoes": "7a4a3a", "extra": "f6eedd", "under": "fbf3e4", "socks": "fbf3e4", "brow": "a8a3a6"},
           manner={"arms": "hip", "habit": "hair", "arms_out": 7.0, "lift": 1.5, "tip": -1.5}),
)}
