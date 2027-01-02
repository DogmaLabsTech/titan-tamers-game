"""Who the townsfolk are (build_folk.py): each one's face, hair, clothes, colours and ways. One entry is one model;
PeoplePaint dresses each in other skins, hair and clothes colours at no cost, so a few models make a full town. All of
them are made up.
"""

import numpy as np

import folk_body as body
import folk_clothes as wear
import folk_finish as finish
import folk_hats as hats
import folk_grownups as elders
import folk_hair as hairs
import folk_manes as manes
import folk_outfits as fits
import folk_styles as styles
import folk_tresses as tresses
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
    hands: dict = {}  # who paints which kind of piece, instead of folk_paint.HANDS (folk_finish.HANDS: the richer paint)
    block = None  # a top in two tones: (its edge's kind, its height, the lower one's ink, (a line's ink, [(how far over the edge, how wide), ...]))
    pattern: dict = {}  # what is woven or printed all over a piece: {its name: folk_prints.printed()'s own}, where `hands` is the richer paint
    shoe_big, hand_big, gloves = 1.0, 1.0, ""  # heavier boots, stronger hands; the part whose colour their gloves have
    throat, sole = 0.0, ""  # how much wider (a share) the neck gets towards the shoulders; the part whose colour the soles have, where not "trim"
    one_neck = False  # head and neck in one light and one tone, with no line where the two pieces meet (whoever has `hands` is made so anyway)
    hair_b = None  # another head of hair to choose from (piece.choice "hair_b"), made as `hair` is
    neck = None  # neck(loop): a neck of their own, from the head's last loop down (else folk_body.neck_from)
    hand = None  # hand(): a right hand of their own
    shoe_cut: dict = {}  # folk_body.shoes' own: in how many triangles they are cut
    raised = 0.0  # how much higher (m) the head stands, over a longer chin
    grown = Grown()  # the body's own build (folk_grown.py): a kid's, as the clothes are cut

    def __init__(self, name: str, **own) -> None:
        self.name = name
        for k, v in own.items():
            assert k in ("face", "clothes", "hair", "colours", "manner") or hasattr(Person, k), k
            setattr(self, k, v)
        # A longer face grows upwards: the chin stays over the neck.
        self.head_at = HEAD + vec(0.0, 0.0, -0.0040 + 0.136 * self.head_scale * (self.long - 1.0) + self.raised)
        if hasattr(self.face, "stands"):  # a face that goes over into a neck of its own (folk_keeper_face.py)
            self.face.stands = self.placed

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
    Person("girl", hands=finish.HANDS, throat=0.22, grown=Grown(size=0.961, legs=1.030, fall=0.012), jaw_wide=0.97, face=Face(cheeks=1.14, jaw=0.80, chin=0.6, short=0.0085, blush=1.45, nose=0.88, eye_up=0.0208, eye_wide=0.0266, mouth_wide=0.0250, smile=0.0078, lash=1.12, wing=1.0, brow_thick=0.92, brow_arch=1.15, iris=GREEN),
           clothes=fits.girl, hair=tresses.swinging, hair_b=lambda f: tresses.topknot(f, 271, (0.0, -0.040, 0.212), 0.082), head_wear=lambda f, h: tresses.ties(h, "extra", 0.0260, 0.0115, (0.0320, 0.0100), "bun_tie"), pattern={"top": ("stars", 1.5, "d08224", "")}, hair_triangles=5400,
           colours={"skin": "e8b08a", "hair": "a5643c", "top": "f0b63c", "bottom": "34477e", "trim": "fbf1dc", "shoes": "e2604e", "extra": "3fa39a", "under": "fbf3e4", "socks": "3a3f5c", "brow": "8a4f2c"},
           manner={"hello": "open", "tell": "open", "arms": ("hip", "carry"), "habit": "hair", "arms_out": 10.0, "wide": 0.026, "lift": 1.0, "tip": 2.5}),
    Person("bob_girl", hands=finish.HANDS, throat=0.22, grown=Grown(size=0.935, legs=0.940, fall=0.012), wide=1.05, long=0.95, shoes="slip", shoe_high=0.090, face=Face(cheeks=1.24, jaw=0.88, chin=0.6, short=0.0085, blush=1.25, nose=0.78, nose_up=0.0010, eye=(0.0440, -0.0140), eye_up=0.0190, eye_wide=0.0262, eye_tilt=0.0034, mouth_wide=0.0210, smile=0.0062, lash=1.05, wing=1.2, brow_thick=0.95, brow_arch=0.80, brow_tilt=-0.0015, iris=DARK),
           clothes=fits.bob_girl, hair=tresses.bell, hair_b=tresses.pigtails, head_wear=lambda f, h: tresses.ties(h, "extra", other=(0.0270, 0.0100)), pattern={"top": ("stripes", 1.15, "6f8fbf", "")}, hair_triangles=5000,
           colours={"skin": "f0c199", "hair": "2c2328", "top": "f7ecd8", "bottom": "4a6fa5", "trim": "f7ecd8", "shoes": "e9b23f", "extra": "d9574a", "under": "fbf3e4", "socks": "b9cde6", "brow": "2c2328"},
           manner={"hello": "high", "tell": "heart", "arms": ("brace", "carry"), "spots": {"carry": (0.266, 0.046, 0.812)}, "habit": "hair", "arms_out": 9.0, "lift": 0.0, "tip": -2.0}),
    Person("puffs_girl", hands=finish.HANDS, throat=0.20, grown=Grown(size=0.930, legs=0.940, fall=0.012), wide=1.01, jaw_wide=0.92, shoes="strap", face=Face(cheeks=1.12, jaw=0.84, chin=0.7, short=0.0075, blush=0.9, nose=1.16, lips=1.70, eye=(0.0438, -0.0120), eye_up=0.0212, eye_wide=0.0268, eye_tilt=0.0026, mouth_wide=0.0272, smile=0.0098, lash=1.25, wing=1.1, brow_thick=1.0, brow_arch=1.20, brow_tilt=0.0020, iris=DARK),
           clothes=fits.puffs_girl, hair=tresses.big_puffs, hair_b=tresses.crown_puff, head_wear=lambda f, h: tresses.ties(h, "extra", 0.0360, 0.0110, (0.0480, 0.0110), "bun_tie"), pattern={"skirt": ("dots", 1.25, "a83f30", ""), "bib": ("dots", 1.25, "a83f30", "")}, sock_ink=None, sock_top=0.300, hair_triangles=5040,
           colours={"skin": "74452e", "hair": "2a1d1a", "top": "fbf1dc", "bottom": "d9604c", "trim": "fbf1dc", "shoes": "3f6f8f", "extra": "f0b63c", "under": "fbf3e4", "socks": "f0b63c", "brow": "2a1d1a"},
           manner={"hello": "high", "tell": "roll", "arms": ("hip", "hip"), "habit": "chin", "arms_out": 9.0, "wide": 0.034, "lift": 1.5, "tip": 2.0}),
    Person("waves_girl", hands=finish.HANDS, throat=0.22, grown=Grown(size=0.958, legs=1.045, fall=0.012), wide=0.95, long=1.05, shoes="slip", shoe_high=0.086, face=Face(cheeks=0.94, jaw=0.78, chin=1.1, short=0.0015, blush=1.2, nose=1.02, lips=1.15, eye=(0.0430, -0.0110), eye_up=0.0200, eye_wide=0.0272, eye_tilt=0.0030, mouth_wide=0.0258, smile=0.0060, lash=1.2, wing=1.25, brow_thick=1.02, brow_arch=1.05, iris=HAZEL),
           clothes=fits.waves_girl, hair=tresses.long_waves, hair_b=tresses.side_braid, head_wear=lambda f, h: hats.ribbon((-0.052, -0.052, 0.166), 0.098, "extra", 14.0) + tresses.ties(h, "extra", other=(0.0230, 0.0090)),
           pattern={"top": ("flowers", 1.35, "", "", "2f7f78"), "skirt": ("flowers", 1.35, "", "", "2f7f78")}, hair_triangles=6300,
           colours={"skin": "c98f66", "hair": "4b2f25", "top": "4aa39a", "bottom": "4aa39a", "trim": "fbf1dc", "shoes": "8a4f3a", "extra": "e8836b", "under": "fbf3e4", "socks": "fbf3e4", "brow": "3e281f"},
           manner={"hello": "small", "tell": "heart", "arms": ("skirt", "skirt"), "habit": "hair", "arms_out": 9.0, "wide": 0.010, "lift": 1.0, "tip": -2.5, "hair_calm": ((0.22, 0.40, 0.62), (0, 2, 4))}),
    Person("braids_girl", head_scale=1.19, hands=finish.HANDS, throat=0.24, shoe_big=1.18, sole="bottom", grown=Grown(size=0.985, legs=0.985, fall=0.012), wide=1.03, long=0.96, jaw_wide=0.99, shoes="boot", face=Face(cheeks=1.10, jaw=0.90, chin=0.8, short=0.0060, blush=1.5, nose=0.82, nose_up=0.0012, eye=(0.0452, -0.0135), eye_up=0.0220, eye_wide=0.0270, eye_tilt=0.0016, mouth_wide=0.0285, smile=0.0100, lash=1.0, wing=0.8, brow_thick=0.88, brow_arch=0.95, freckles=0.95, iris=BLUE),
           outer="jacket", clothes=fits.braids_girl, hair=tresses.braids_out, hair_b=tresses.two_buns, head_wear=lambda f, h: tresses.ties(h, "extra", 0.0225, 0.0085, (0.0300, 0.0100)), sock_ink=(0.30, 0.42, 0.62), sock_top=0.385, shoe_high=0.140, hair_triangles=5700,
           print_codes=("c9574a", "e9a23f"), print_kind="paw", print_on="trim", print_at=1.030, print_size=1.5, pattern={"top": ("patches", 1.5, "3f6494", "2f4c74")},
           colours={"skin": "f3c6a2", "hair": "dcae5f", "top": "5f86b8", "bottom": "b98d58", "trim": "f6eedd", "shoes": "d9574a", "extra": "d9574a", "under": "fbf3e4", "socks": "f6eedd", "brow": "b98744"},
           manner={"hello": "open", "tell": "open", "arms": ("behind", "behind"), "flip": True, "habit": "look", "arms_out": 10.0, "wide": 0.026, "lift": 1.0, "tip": 1.5}),
    Person("boy", hands=finish.HANDS, throat=0.24, grown=Grown(size=0.975, legs=1.000, fall=0.012), face=Face(cheeks=1.02, jaw=1.12, chin=1.3, short=0.0030, blush=1.3, nose=1.22, eye=(0.0440, -0.0135), eye_tilt=0.0004, mouth_wide=0.0300, smile=0.0082, lash=0.78, wing=0.35, brow_thick=1.36, brow_arch=0.62, brow_at=-0.0015, eye_up=0.0180, freckles=0.85, iris=BROWN),
           clothes=fits.boy, hair=manes.quiff, hair_b=lambda f: manes.shag(f, 97, 1.0, -0.125), pattern={"top": ("checks", 1.35, "2f6f58", "20503f")}, hair_triangles=5400, shoe_high=0.118,
           colours={"skin": "b57f5c", "hair": "4a3022", "top": "4f9a78", "bottom": "3f5f96", "trim": "f6eedd", "shoes": "e0873a", "extra": "a9492e", "under": "f6eedd", "socks": "a9c0e2", "brow": "3e281c"},
           print_codes=("2f6f78", "f0b45a"), print_at=1.020, print_size=1.45, manner={"hello": "high", "tell": "beat", "arms": ("loose", "hip"), "habit": "scratch", "arms_out": 9.0, "wide": 0.030, "lift": 0.5}),
    Person("curls_boy", tall=0.98, face=Face(cheeks=1.08, jaw=1.02, chin=1.0, short=0.0050, blush=1.2, nose=1.12, lips=1.15, eye=(0.0438, -0.0130), eye_tilt=0.0014, eye_up=0.0200, mouth_wide=0.0305, smile=0.0108, lash=0.95, wing=0.45, brow_thick=1.25, brow_arch=0.85, brow_tilt=0.0030, iris=DARK),
           clothes=fits.curls_boy, hair=manes.cloud, hair_b=manes.crest, hands=finish.HANDS, throat=0.22, grown=Grown(size=0.930, legs=0.930, fall=0.012), shoe_high=0.112, hair_triangles=5700, block=("waves", 0.965, (0.50, 0.40, 0.62), ((0.26, 0.20, 0.36), [(0.010, 0.0075)])),
           colours={"skin": "a86f4a", "hair": "33221c", "top": "d9574a", "bottom": "4a5570", "trim": "fbf1dc", "shoes": "4f8fb0", "extra": "f0b63c", "under": "fbf3e4", "socks": "f6eedd", "brow": "2b1c17"},
           manner={"hello": "small", "tell": "roll", "arms": ("pouch", "pouch"), "spots": {"pouch": (0.108, 0.865)}, "habit": "scratch", "arms_out": 9.0, "wide": 0.020, "lift": 1.0, "tip": -1.5}),
    Person("crop_boy", wide=0.98, long=1.04, jaw_wide=1.03, stout=0.15, shoes="boot", shoe_big=1.20, sole="extra", hands=finish.HANDS, throat=0.30, grown=Grown(size=0.945, legs=0.950, fall=0.012), face=Face(cheeks=0.94, jaw=1.24, chin=1.6, short=-0.0025, blush=0.8, nose=1.42, lips=1.60, eye=(0.0430, -0.0125), eye_tilt=0.0012, eye_up=0.0172, eye_wide=0.0246, mouth_wide=0.0325, smile=0.0080, lash=0.85, wing=0.35, brow_thick=1.30, brow_arch=0.70, iris=DARK),
           clothes=fits.crop_boy, hair=manes.flat_top, hair_b=lambda f: manes.ropes(f, 75, 27, 1.55), pattern={"under": ("stripes", 1.45, "2b4675", "")}, cloths={"under": "jersey"}, shoe_high=0.114, hair_triangles=4300,
           colours={"skin": "5f3828", "hair": "231817", "top": "e8953a", "bottom": "5b6b4e", "trim": "fbf1dc", "shoes": "9a6238", "extra": "f3ead6", "under": "4a6fa5", "socks": "fbf3e4", "brow": "231817"},
           manner={"hello": "high", "tell": "open", "arms": ("wide", "carry"), "spots": {"carry": (0.266, 0.046, 0.812)}, "habit": "chin", "arms_out": 12.0, "wide": 0.020, "lift": 1.5}),
    Person("curtains_boy", wide=0.94, long=1.05, jaw_wide=0.94, stout=-0.08, shoes="strap", face=Face(cheeks=0.92, jaw=0.86, chin=1.4, short=-0.0005, blush=1.1, nose=1.12, eye=(0.0442, -0.0140), eye_tilt=0.0030, eye_up=0.0162, eye_wide=0.0250, mouth_wide=0.0235, smile=0.0046, lash=0.80, wing=0.55, brow_thick=1.15, brow_arch=0.60, brow_tilt=-0.0040, iris=DARK),
           clothes=fits.curtains_boy, hair=manes.curtains, hair_b=lambda f: manes.spikes(f, 85, 0.056), hands=finish.HANDS, throat=0.22, grown=Grown(size=0.950, legs=1.060, fall=0.012), hair_triangles=5600, head_wear=lambda f, h: styles.glasses(f) + hats.straw_hat(f, h, "bottom", "extra", 0.268, 0.092, paint="scarf"), print_codes=("2f5f86", "e0683f"), print_kind="cogs", print_on="top", print_at=0.965, print_size=2.3,
           colours={"skin": "e6b48c", "hair": "272126", "top": "f3dfa6", "bottom": "3f6b5c", "trim": "f3dfa6", "shoes": "d9574a", "extra": "3a3a44", "under": "fbf3e4", "socks": "fbf3e4", "brow": "272126"},
           manner={"hello": "easy", "tell": "roll", "arms": ("strap", "loose"), "spots": {"strap": (0.033, 1.105)}, "habit": "look", "arms_out": 7.0, "wide": 0.026, "lift": -0.5, "tip": 1.0}),
    Person("cap_boy", wide=1.05, long=0.97, jaw_wide=1.06, stout=0.18, capped=True, hands=finish.HANDS, throat=0.30, grown=Grown(size=0.980, legs=0.960, belly=0.036, fall=0.012), face=Face(cheeks=1.20, jaw=1.22, chin=1.1, short=0.0040, blush=1.45, nose=1.24, nose_up=0.0010, eye=(0.0448, -0.0130), eye_tilt=0.0006, eye_up=0.0178, eye_wide=0.0252, mouth_wide=0.0320, smile=0.0100, lash=0.75, wing=0.3, brow_thick=1.15, brow_arch=0.75, freckles=0.8, iris=GREY),
           clothes=fits.cap_boy, hair=manes.capped, hair_b=lambda f: manes.cloud(f, 141, (0.152, 0.142, 0.122), (0.0, -0.022, 0.060), 92, 0.0290, -0.034, 0.058, 1.10),
           head_wear=lambda f, h: hats.worn(hats.cap_turned(f, -62.0), "hair_a"), shoe_high=0.118, pattern={"top": ("pinstripes", 1.3, "8fa9c9", "")}, print_codes=("d9574a", "2f5f86"), print_kind="paw", print_on="trim", hair_triangles=3600,
           colours={"skin": "eebd98", "hair": "b98146", "top": "f6eedd", "bottom": "55698c", "trim": "f6eedd", "shoes": "4f7f5f", "extra": "3f6f9f", "under": "f6eedd", "socks": "c6d3e6", "brow": "946030"},
           manner={"hello": "open", "tell": "beat", "arms": ("wide", "carry"), "spots": {"carry": (0.266, 0.046, 0.812)}, "habit": "look", "arms_out": 10.0, "wide": 0.060, "fore": 0.030, "lift": 1.0, "tip": 1.5}),
    # Grown-ups.
    Person("bun_lady", hands=finish.HANDS, throat=0.22, head_scale=1.045, wide=0.99, long=1.04, shoes="slip", shoe_high=0.086, grown=Grown(**{**WOMAN, "size": 1.050, "legs": 1.052, "fall": 0.015}), stout=0.05,
           face=Face(cheeks=1.02, jaw=0.90, chin=0.9, short=0.0010, blush=1.25, nose=1.10, lips=1.35, eye=(0.0432, -0.0110), eye_up=0.0182, eye_wide=0.0262, eye_tilt=0.0026, mouth_wide=0.0285, smile=0.0088, lash=1.15, wing=1.05, brow_thick=1.0, brow_arch=1.10, lines=0.30, rouge=0.30, iris=BROWN),
           clothes=fits.bun_lady, hair=lambda f: tresses.topknot(f, 261, (0.0, -0.032, 0.200), 0.074), hair_b=lambda f: manes.cloud(f, 163, (0.176, 0.150, 0.168), (0.0, -0.034, 0.016), 128, 0.0245, -0.128, 0.060, 1.30), head_wear=lambda f, h: tresses.ties(h, "trim", 0.0380, 0.0110, (0.0250, 0.0100), "bun_tie"), pattern={"top": ("dots", 1.1, "943529", "")}, hair_triangles=5400,
           colours={"skin": "c98f66", "hair": "3a2620", "top": "c9574a", "bottom": "6a4a3e", "trim": "fbf1dc", "shoes": "5a3d2e", "extra": "f3e6cc", "under": "fbf3e4", "socks": "fbf3e4", "brow": "2f1f1a"},
           manner={"hello": "warm", "tell": "heart", "arms": ("hip", "hip"), "habit": "hair", "arms_out": 9.0, "wide": (0.075, 0.041), "fore": 0.020, "lift": 0.5, "tip": 1.0}),
    Person("short_lady", hands=finish.HANDS, throat=0.22, shoe_big=1.10, head_scale=1.035, wide=0.97, long=1.06, shoes="boot", shoe_high=0.114, grown=Grown(**{**WOMAN, "size": 1.055, "fall": 0.015}),
           face=Face(cheeks=0.96, jaw=0.94, chin=1.2, short=-0.0020, blush=1.0, nose=1.04, lips=1.30, eye=(0.0430, -0.0108), eye_up=0.0176, eye_wide=0.0266, eye_tilt=0.0036, mouth_wide=0.0272, smile=0.0072, lash=1.20, wing=1.25, rouge=0.45, brow_thick=1.05, brow_arch=1.25, brow_tilt=0.0012, iris=GREEN),
           outer="jacket", clothes=fits.short_lady, hair=tresses.flicks, hair_b=lambda f: tresses.topknot(f, 273, (0.0, -0.050, 0.214), 0.092, "waves"), head_wear=lambda f, h: tresses.ties(h, "extra", other=(0.0320, 0.0100), name="bun_tie") + hats.straw_hat(f, h, "trim", "extra", 0.280, 0.086), pattern={"jeans": ("pinstripes", 1.8, "2a2f45", "")}, hair_triangles=5200,
           colours={"skin": "f0c4a0", "hair": "8a4a2c", "top": "3f7f86", "bottom": "3f4560", "trim": "fbf1dc", "shoes": "7a4a34", "extra": "f0b63c", "under": "fbf1dc", "socks": "fbf3e4", "brow": "6a3820"},
           print_codes=("3f7f86", "f0b63c"), manner={"hello": "easy", "tell": "open", "arms": ("deep", "deep"), "habit": "chin", "arms_out": 9.0, "wide": 0.024, "lift": 1.5, "tip": -1.5}),
    Person("wave_lady", hands=finish.HANDS, throat=0.22, head_scale=1.040, wide=0.98, long=1.03, shoes="boot", shoe_high=0.140, grown=Grown(**{**WOMAN, "size": 1.075, "legs": 1.095, "fall": 0.015}),
           face=Face(cheeks=1.00, jaw=0.88, chin=0.9, short=0.0010, blush=0.9, nose=1.18, lips=1.65, eye=(0.0434, -0.0112), eye_up=0.0190, eye_wide=0.0268, eye_tilt=0.0030, mouth_wide=0.0280, smile=0.0082, lash=1.25, wing=1.2, brow_thick=1.0, brow_arch=1.15, rouge=0.35, iris=DARK),
           clothes=fits.wave_lady, hair=lambda f: tresses.over_shoulder(f, side=-1.0), hair_b=lambda f: tresses.topknot(f, 275, (0.0, -0.074, 0.202), 0.094, "waves"), head_wear=lambda f, h: tresses.ties(h, "extra", other=(0.0340, 0.0110), name="bun_tie"),
           pattern={"scarf": ("stripes", 2.0, "7a68b4", ""), "scarf_end": ("stripes", 2.0, "7a68b4", "")}, hair_triangles=5800,
           colours={"skin": "8a5a3c", "hair": "231817", "top": "6a5aa8", "bottom": "3a3f6a", "trim": "6a5aa8", "shoes": "4a3a44", "extra": "f4e8c0", "under": "fbf3e4", "socks": "3a3f5c", "brow": "1d1413"},
           manner={"hello": "warm", "tell": "roll", "arms": ("fold", "fold"), "habit": "hair", "arms_out": 9.0, "wide": 0.030, "fore": 0.030, "lift": 1.0, "tip": 2.0}),
    Person("beard_man", hands=finish.HANDS, throat=0.40, shoe_big=1.18, sole="shoes", hand_big=1.10, head_scale=1.060, wide=1.04, long=1.05, jaw_wide=1.04, shoes="boot", shoe_high=0.120, grown=Grown(**{**MAN, "belly": 0.030, "shoulders": 0.028, "fall": 0.022}), stout=0.18,
           face=Face(cheeks=1.00, jaw=1.26, chin=1.5, short=-0.0020, blush=1.1, nose=1.48, lips=1.05, eye=(0.0436, -0.0112), eye_up=0.0158, eye_wide=0.0250, eye_low=0.0142, eye_tilt=0.0010, mouth_wide=0.0325, smile=0.0110, lash=0.70, wing=0.25, brow_thick=1.65, brow_arch=0.70, brow_at=-0.0020, lines=0.35, iris=HAZEL),
           clothes=fits.beard_man, hair=lambda f: manes.to_the_collar(manes.great_beard(manes.combed(f, 117, -24.0, 0.036, 0.030, -26.0, 1.15, 0.010), 0.070, 1.16, 1.30, 151, 0.014, (0.060, 0.024, 1.15), 1.0), 155), hair_b=lambda f: manes.great_beard(manes.shag(f, 119, 0.94, -0.140), 0.112, 1.05, 1.15, 153, 0.004, (0.056, 0.020, 1.0)),
           head_wear=lambda f, h: hats.straw_hat(f, h, "trim", "extra"), pattern={"top": ("checks", 1.7, "2f5230", "20391f")}, hair_triangles=5800,
           colours={"skin": "c08a62", "hair": "3a2620", "top": "4f7a4a", "bottom": "5a4a3c", "trim": "f6eedd", "shoes": "7a4f32", "extra": "a9492e", "under": "f0e2c4", "socks": "8a7a66", "brow": "2f1f1a"},
           print_codes=("4f7a4a", "e0a23f"), manner={"hello": "open", "tell": "beat", "arms": ("belt", "belt"), "habit": "beard", "arms_out": 12.0, "wide": 0.040, "fore": 0.020, "lift": 0.5}),
    Person("neat_man", hands=finish.HANDS, throat=0.24, head_scale=1.045, wide=0.97, long=1.08, jaw_wide=0.98, shoes="slip", shoe_high=0.088, grown=Grown(**{**MAN, "size": 1.100, "legs": 1.105, "fall": 0.018}),
           face=Face(cheeks=0.92, jaw=1.08, chin=1.7, short=-0.0040, blush=0.9, nose=1.36, lips=1.15, eye=(0.0430, -0.0108), eye_up=0.0160, eye_wide=0.0252, eye_low=0.0144, eye_tilt=0.0016, mouth_wide=0.0315, smile=0.0094, lash=0.75, wing=0.30, brow_thick=1.35, brow_arch=0.85, lines=0.45, stubble=0.42, iris=BLUE),
           pattern={"top": ("diamonds", 1.1, "2b456b", "")}, clothes=fits.neat_man, hair=lambda f: manes.combed(f, 111, 32.0, 0.053, 0.016, -24.0, 0.90, 0.004, 0.8, 26.0), hair_b=lambda f: manes.cloud(f, 113, (0.170, 0.154, 0.142), (0.0, -0.032, 0.070), 128, 0.0235, -0.044, 0.060, 1.25), head_wear=lambda f, h: styles.glasses(f, "extra", 0.6), hair_triangles=5300,
           colours={"skin": "e0a67c", "hair": "4a2f22", "top": "3f5f8f", "bottom": "5a5148", "trim": "f6eedd", "shoes": "4a3226", "extra": "3a3230", "under": "f6f0e2", "socks": "f6eedd", "brow": "3a241a"},
           manner={"hello": "warm", "tell": "roll", "arms": ("deep", "carry"), "habit": "glasses", "arms_out": 7.0, "wide": 0.012, "lift": 1.0, "tip": 1.0}),
    # Older people.
    Person("snow_grandpa", head_scale=1.070, wide=1.03, long=1.05, jaw_wide=1.03, shoes="slip", shoe_high=0.088, shoe_big=1.10, throat=0.30, grown=Grown(size=1.035, legs=0.985, shoulders=0.002, belly=0.030, neck=0.12, stoop=10.0, fall=0.020), stout=0.10, hands=finish.HANDS,
           face=Face(cheeks=1.10, jaw=1.10, chin=1.2, blush=1.6, nose=1.62, lips=1.0, eye=(0.0432, -0.0118), eye_up=0.0158, eye_wide=0.0248, eye_low=0.0138, eye_tilt=-0.0012, mouth_wide=0.0310, smile=0.0110, lash=0.60, wing=0.15, brow_thick=2.10, brow_arch=0.95, brow_tilt=-0.0030, lines=0.85, iris=BLUE),
           outer="jumper", clothes=fits.snow_grandpa, hair=lambda f: manes.great_beard(manes.wreath(f), 0.115, 0.92, 1.1, 153, 0.012, (0.062, 0.022, 1.12, 0.004)), hair_b=manes.silver, head_wear=lambda f, h: styles.glasses(f, "extra", 0.75) + hats.flat_cap(f, "bottom"), hair_triangles=6000,
           cloths={"jumper": "cable"}, pattern={"top": ("cables", 1.25, "7a5138", "")},
           colours={"skin": "ecb48c", "hair": "f0ebe2", "top": "9a6a48", "bottom": "5a5f6a", "trim": "7a4f34", "shoes": "5a3d2e", "extra": "3a3a44", "under": "f6eedd", "socks": "f6eedd", "brow": "e4ddd2"},
           manner={"hello": "easy", "tell": "beat", "arms": ("behind", "behind"), "habit": "beard", "arms_out": 8.0, "wide": 0.040, "fore": 0.050, "lift": 6.0}),
    Person("knit_grandpa", hands=finish.HANDS, throat=0.34, shoe_big=1.18, sole="shoes", stout=0.08, head_scale=1.060, wide=0.98, long=1.08, shoes="boot", shoe_high=0.118, grown=Grown(size=1.055, legs=1.03, shoulders=0.012, belly=0.008, neck=0.12, stoop=5.0, fall=0.016), capped=True,
           face=Face(cheeks=0.92, jaw=1.12, chin=1.6, short=-0.0030, blush=1.2, nose=1.55, lips=1.1, eye=(0.0430, -0.0112), eye_up=0.0146, eye_wide=0.0242, eye_low=0.0134, eye_tilt=-0.0008, mouth_wide=0.0320, smile=0.0115, lash=0.60, wing=0.15, brow_thick=1.60, brow_arch=0.75, brow_tilt=-0.0020, lines=1.0, stubble=0.22, iris=DARK),
           clothes=fits.knit_grandpa, hair=manes.fisher, head_wear=lambda f, h: hats.stocking_cap(f, h, choice="hat"), pattern={"top": ("cables", 1.25, "b49d74", "")}, outer="jumper", cloths={"jumper": "cable"}, hair_triangles=5200,
           colours={"skin": "9a6443", "hair": "d8d4d2", "top": "d9c7a3", "bottom": "4a5f78", "trim": "d9c7a3", "shoes": "6a4a34", "extra": "3f6f7a", "under": "fbf3e4", "socks": "b9c4d0", "brow": "c4bfbc"},
           manner={"hello": "warm", "tell": "open", "arms": ("brace", "carry"), "spots": {"carry": (0.266, 0.046, 0.812), "brace": (0.070, 1.110)}, "habit": "scratch", "arms_out": 11.0, "wide": 0.036, "lift": 1.5}),
    Person("bun_granny", hands=finish.HANDS, throat=0.24, head_scale=1.080, wide=1.03, long=0.98, shoes="slip", shoe_high=0.086, grown=Grown(size=0.995, legs=0.985, waist=0.01, hips=0.07, bust=0.012, belly=0.008, stoop=7.0, fall=0.015), stout=0.09,
           face=Face(cheeks=1.16, jaw=0.96, chin=0.8, short=0.0045, blush=1.6, nose=1.16, lips=1.0, eye=(0.0434, -0.0125), eye_up=0.0160, eye_wide=0.0246, eye_low=0.0142, eye_tilt=-0.0004, mouth_wide=0.0265, smile=0.0092, lash=0.95, wing=0.5, brow_thick=0.95, brow_arch=1.15, brow_tilt=-0.0020, lines=0.85, iris=GREY),
           clothes=fits.bun_granny, hair=lambda f: tresses.topknot(f, 105, (0.0, -0.040, 0.197), 0.070, "waves"), hair_b=lambda f: tresses.nape_bun(f, 107), head_wear=lambda f, h: styles.glasses(f, "extra") + tresses.ties(h, "trim", 0.0340, 0.0100, (0.0300, 0.0095), "bun_tie") + hats.straw_hat(f, h.other, "under", "trim"), pattern={"shawl": ("diamonds", 1.5, "6a5590", "")}, hair_triangles=5400,
           colours={"skin": "f2c6a4", "hair": "d6d3d6", "top": "8f7ab0", "bottom": "5a5674", "trim": "6f5c92", "shoes": "6a4a5a", "extra": "a9713f", "under": "fbf1dc", "socks": "d9ccc4", "brow": "bdb8bc"},
           manner={"hello": "small", "tell": "heart", "arms": ("clasp", "clasp"), "habit": "look", "arms_out": 8.0, "fore": 0.030, "lift": 2.0, "tip": 1.5}),
    Person("curl_granny", hands=finish.HANDS, throat=0.26, head_scale=1.075, wide=1.05, long=0.98, shoes="slip", shoe_high=0.086, grown=Grown(size=1.020, legs=1.0, waist=0.03, hips=0.09, bust=0.015, belly=0.014, stoop=4.0, fall=0.015), stout=0.17,
           face=Face(cheeks=1.20, jaw=1.00, chin=0.9, short=0.0040, blush=1.3, nose=1.34, lips=1.45, eye=(0.0438, -0.0125), eye_up=0.0158, eye_wide=0.0248, eye_low=0.0140, eye_tilt=0.0004, mouth_wide=0.0300, smile=0.0105, lash=1.0, wing=0.6, brow_thick=1.0, brow_arch=1.20, lines=0.75, iris=DARK),
           clothes=fits.curl_granny, hair=lambda f: manes.cloud(f, 131, (0.158, 0.142, 0.136), (0.0, -0.030, 0.058), 150, 0.0205, -0.030, 0.060, 1.35), hair_b=lambda f: tresses.nape_bun(f, 109, 0.060), head_wear=lambda f, h: tresses.ties(h, "bottom", other=(0.0330, 0.0100), name="bun_tie") + hats.straw_hat(f, h.other, "extra", "bottom"), pattern={"top": ("flowers", 1.3, "b87722", "")}, hair_triangles=5600,
           colours={"skin": "7c4e33", "hair": "c9c5c8", "top": "e0a03f", "bottom": "3f6f7a", "trim": "fbf1dc", "shoes": "7a4a3a", "extra": "f6eedd", "under": "fbf3e4", "socks": "fbf3e4", "brow": "a8a3a6"},
           manner={"hello": "warm", "tell": "heart", "arms": ("apron", "apron"), "spots": {"apron": (0.135, 0.795)}, "habit": "chin", "arms_out": 11.0, "wide": 0.044, "fore": 0.050, "lift": 1.5, "tip": -1.5}),
)}
