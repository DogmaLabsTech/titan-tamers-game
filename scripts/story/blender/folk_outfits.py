"""What each townsperson wears (folk_people.py, folk_leaders.py), one function a person: thick clothes in layers (folk_layers.py), every
one cut for an outline of its own. Everything stands as folk_body.Frame does; the wearer's build (folk_grown.py) comes after.
"""

import math

import numpy as np

import folk_body as body
import folk_clothes as wear
import folk_extras as extras
import folk_hats as hats
import folk_layers as layer
import folk_sdf as sdf
import folk_wardrobe as robe
from folk_layers import Legs, Top
from folk_sdf import vec


def arms(top: float = 1.0) -> list:
    """The bare arms from `top` (0 the shoulder, 1 the elbow) down."""
    arm = body.bare_arm(top)
    return [arm, arm.mirrored("arm.L")]


# ---------------------------------------------------------------- kids

def girl() -> list:
    """A hoodie two sizes too big, its sleeves bagging over the cuffs, a short pleated skirt under it, stockings slipped into fat folds."""
    top = Top([(1.10, 0.154, 0.116, 0.002), (1.00, 0.168, 0.128, 0.004), (0.90, 0.180, 0.140, 0.003), (0.80, 0.182, 0.142, 0.001), (0.735, 0.164, 0.128, -0.002)],
              [(0.0, 0.060), (0.10, 0.070), (0.20, 0.077), (0.30, 0.083), (0.36, 0.076), (0.395, 0.050)], 0.388, 0.735, chest=0.036, neck=0.072, gather=True, cuffed=True, slope=0.010)
    cloth = top.made("top", 3000, "top")
    pleated = layer.skirt([(0.84, 0.122, 0.102, 0.0), (0.76, 0.130, 0.109, 0.0), (0.70, 0.139, 0.118, 0.0), (0.64, 0.184, 0.158, 0.0), (0.570, 0.224, 0.197, 0.0)], 0.830, 0.570, (11.0, 0.0145, 0.80), 0.0100, triangles=2200)
    return ([cloth, top.rib(0.050, 0.0080, squeeze=0.95)] + top.cuff(0.042, 0.0070) + [layer.pouch(cloth, 0.765, 0.895, 0.116, 0.070)] + layer.fat_hood(1.28, 1.35, 0.008, 1.25) + [pleated] + wear.leggings("socks") + layer.slouch_socks(0.290, 3, "extra", 0.044, 0.0100, 0.004)
            + arms(1.30) + layer.backpack(top, cloth, 0.95, region="shoes") + extras.thrown(top, 1.0, region="extra", fat=1.25, high=0.030, off=0.016, back=-0.080)
            + extras.cape(top, 0.470, 0.355, collar=0.050, clasp=False) + extras.handbag("tote", (0.076, 0.184, 0.164), "shoes"))


def puffs_girl() -> list:
    """A pinafore that swings out wide, frills like wings on its shoulders, a blouse with puffed sleeves under it."""
    shirt = Top([(1.10, 0.130, 0.100, 0.002), (0.98, 0.126, 0.104, 0.004), (0.890, 0.126, 0.104, 0.002)], [(0.0, 0.054), (0.045, 0.075), (0.095, 0.086), (0.140, 0.072), (0.170, 0.048)], 0.166, 0.890, chest=0.017, neck=0.066, cuffed=True)
    rows = [(1.12, 0.125, 0.105, 0.004), (0.99, 0.134, 0.114, 0.004), (0.92, 0.134, 0.113, 0.002)]
    front = layer.bib(rows, [(1.10, 0.062), (1.00, 0.074), (0.945, 0.100), (0.91, 0.150)], 1.080, 0.915, paint="skirt")
    back = layer.bib(rows, [(1.10, 0.058), (1.00, 0.070), (0.945, 0.100), (0.91, 0.150)], 1.060, 0.915, paint="skirt", behind=True, triangles=420)
    swing = layer.skirt([(0.96, 0.120, 0.099, 0.002), (0.88, 0.152, 0.127, 0.002), (0.76, 0.204, 0.174, 0.0), (0.595, 0.258, 0.224, 0.0)], 0.945, 0.595, (10.0, 0.0190, 0.45), triangles=2500)
    loop = np.array([vec(math.sin(a) * 0.135, math.cos(a) * 0.114 + 0.002, 0.932) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    frills = []
    for s in (1.0, -1.0):
        path = [vec(s * 0.066, 0.124, 1.050), vec(s * 0.088, 0.118, 1.130), vec(s * 0.108, 0.070, 1.215), vec(s * 0.116, 0.000, 1.248), vec(s * 0.106, -0.075, 1.215), vec(s * 0.082, -0.118, 1.130), vec(s * 0.062, -0.122, 1.050)]
        frills.append(layer.frill(shirt, path, [0.020, 0.036, 0.050, 0.054, 0.050, 0.036, 0.020], s, "bottom"))
    collar = layer.collar(shirt, 0.036, 0.016, 30.0, 0.0085, 0.0140, region="trim", triangles=560)
    return ([shirt.made("top", 2100, "tee"), collar, front, back, swing] + layer.sash(loop, 0.036, 0.0075, "extra", (0.0, -1.0, 0.070)) + layer.braces(shirt, rows, (0.050, 1.062), (0.048, 1.030), 0.0180, cross=False, paint="collar") + frills + shirt.cuff(0.028, 0.0066, "trim")
            + arms(0.50) + robe.bare_legs(0.620) + layer.slouch_socks(0.300, 2, "socks", 0.046, 0.0095, 0.002) + extras.slung(shirt, -1.0, (0.366, -0.010, 0.560), "moon", region="shoes", trim="extra", skirt=(0.222, 0.790), lean=8.0) + extras.thrown(shirt, 1.0, region="shoes", over=collar, late=0.20, off=0.024, back=-0.075)
            + extras.kite(shirt, -1.0, (0.045, -0.254, 1.310)))


def bun_lady() -> list:
    """The cook: puffed sleeves drawn in at the elbow, a skirt that swings at the calf, over it a big apron tied behind in a great bow."""
    blouse = Top([(1.10, 0.138, 0.104, 0.002), (0.99, 0.126, 0.104, 0.004), (0.90, 0.116, 0.096, 0.002)], [(0.0, 0.060), (0.045, 0.086), (0.095, 0.103), (0.145, 0.090), (0.182, 0.052)], 0.178, 0.900, chest=0.021, neck=0.068, cuffed=True)
    below = [(0.95, 0.114, 0.094, 0.0), (0.86, 0.150, 0.124, 0.0), (0.72, 0.186, 0.158, 0.0), (0.52, 0.216, 0.188, 0.0), (0.345, 0.242, 0.212, 0.0)]
    swing = layer.skirt(below, 0.940, 0.345, (8.0, 0.0180, 0.10), triangles=2300)
    rows = [(1.12, 0.142, 0.117, 0.004), (0.98, 0.136, 0.116, 0.005), (0.92, 0.138, 0.116, 0.003), (0.86, 0.166, 0.140, 0.0), (0.72, 0.204, 0.176, 0.0), (0.50, 0.234, 0.206, 0.0)]
    half = [(1.10, 0.070), (1.00, 0.084), (0.95, 0.104), (0.915, 0.150), (0.86, 0.215), (0.48, 0.240)]
    white = layer.apron(rows, half, 1.085, 0.465, 0.0090, "extra", 1700, "skirt", fall=0.0, over=layer.skirt_field(below, 0.940, 0.345, (8.0, 0.0180, 0.10)), wave=0.0050)
    front = lambda x, z: vec(x, layer.column_front(rows, z, x) + 0.003, z)
    strings = [layer.strap_over(blouse, [front(s * 0.056, 1.055), front(s * 0.062, 1.085), vec(s * 0.076, 0.110, 1.170), vec(s * 0.080, 0.010, 1.262), vec(s * 0.050, -0.120, 1.180), vec(-s * 0.030, -0.17, 1.060), vec(-s * 0.070, -0.15, 0.950)], 0.0165, 0.0070, "extra", "strap", 26, ends=(3, 0), paint="collar") for s in (1.0, -1.0)]
    bag = layer.padded("pocket", white, [(-0.092, 0.700), (0.092, 0.700), (0.098, 0.812), (-0.098, 0.812)], "extra", 0.0140, 8, 5)
    layer.on_coat([bag], layer.hanging)
    loop = np.array([vec(math.sin(a) * 0.140, math.cos(a) * 0.119 + 0.002, 0.928) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    collar = layer.collar(blouse, 0.042, 0.024, 32.0, 0.0090, 0.0140, region="trim", triangles=640)
    tied = layer.sash(loop, 0.044, 0.0080, "extra", (0.0, -1.0, 0.150), on=blouse)
    return ([blouse.made("top", 2700, "tee"), collar, swing, white, bag] + strings + tied + blouse.cuff(0.032, 0.0070, "trim") + arms(0.62) + robe.bare_legs(0.480) + wear.sock_roll()
            + extras.thrown(blouse, -1.0, region="shoes", fat=1.10, over=collar, elbow=0.055) + extras.cape(blouse, 0.440, 0.375, over=strings + tied + [collar], side=-1.0) + extras.basket(blouse, region="shoes", kind="flowers"))


def short_lady() -> list:
    """Quick and smart: a short boxy jacket with broad lapels and turned cuffs, high trousers as wide as a skirt that end under the knee."""
    front = ((1.215, 0.022), (1.10, 0.036), (1.00, 0.050), (0.905, 0.066))
    jacket = Top([(1.10, 0.160, 0.122, 0.002), (1.00, 0.170, 0.132, 0.004), (0.905, 0.174, 0.136, 0.002)], [(0.0, 0.064), (0.10, 0.068), (0.19, 0.066), (0.26, 0.055), (0.312, 0.043)], 0.312, 0.905, chest=0.040, neck=0.074, front=front, thick=0.0105, slope=-0.004, edge=0.0016)
    cloth = jacket.made("top", 3100, "jacket")
    under = Top([(1.10, 0.132, 0.098, 0.002), (0.95, 0.122, 0.098, 0.004), (0.90, 0.112, 0.092, 0.002), (0.86, 0.106, 0.088, 0.0)], [(0.0, 0.040), (0.1, 0.040)], 0.03, 0.860, chest=0.013, neck=0.066, thick=0.006)
    tee = layer.front_only(under.made("under", 1300, "under", "tee", solid=True), [(z, x + 0.014) for z, x in front], 0.86)
    legs = Legs([(0.80, 0.094), (0.66, 0.108), (0.50, 0.138), (0.385, 0.164)], 0.385, 0.030, 0.012, folds=1.3, edge=0.0014, waist=((1.02, 0.126, 0.104, 0.002), (0.93, 0.120, 0.100, 0.002), (0.84, 0.130, 0.108, 0.0)))
    pockets = [layer.padded("pocket", cloth, [(s * 0.112 - 0.034, 0.925), (s * 0.112 + 0.034, 0.925), (s * 0.112 + 0.034, 0.962), (s * 0.112 - 0.034, 0.962)], "top", 0.0135, 5, 3, puff=0.25) for s in (1.0, -1.0)]
    return ([cloth, tee, under.neckband(0.018, 0.0055, "under", paint="collar"), legs.made(2700, name="jeans", top=0.965), (collar := layer.collar(jacket, 0.052, 0.046, 26.0, 0.0105, region="top"))] + pockets + layer.belt(legs.ring(0.930), 0.040, 0.0090) + jacket.cuff(0.050, 0.0100, "extra", "rolled", 0.002, 0.92, 22, 0.70) + arms(1.0)
            + extras.slung(jacket, -1.0, (0.342, -0.010, 0.560), "moon", region="shoes", lean=20.0) + extras.thrown(jacket, 1.0, over=collar, late=0.10) + extras.cape(jacket, 0.430, 0.380, over=[collar], side=-1.0) + robe.bare_legs(0.500) + wear.sock_roll())


def wave_lady() -> list:
    """A long skirt, narrow to the knees and wide at the hem, a loose jumper, a broad scarf slung round her neck."""
    jumper = Top([(1.10, 0.148, 0.112, 0.002), (0.98, 0.154, 0.121, 0.004), (0.88, 0.156, 0.124, 0.003), (0.830, 0.144, 0.114, 0.0)], [(0.0, 0.056), (0.10, 0.066), (0.20, 0.073), (0.30, 0.078), (0.36, 0.070), (0.395, 0.048)], 0.388, 0.830, chest=0.030, neck=0.070, gather=True, cuffed=True)
    cloth = jumper.made("top", 3000, "top")
    slim = layer.skirt([(0.90, 0.112, 0.094, 0.0), (0.80, 0.136, 0.115, 0.0), (0.62, 0.130, 0.114, 0.0), (0.45, 0.131, 0.119, 0.0), (0.33, 0.153, 0.138, 0.0), (0.195, 0.224, 0.200, 0.0)], 0.880, 0.195, (9.0, 0.0220, 0.15), triangles=2600, follow=(0.95, 0.90))
    return ([cloth, jumper.rib(0.050, 0.0080, "top", squeeze=0.95), slim] + jumper.cuff(0.044, 0.0072, "top") + layer.scarf(jumper, ((0.062, 0.740), (0.018, 0.860)), 1.55, "extra", 0.046, choice="", high=0.030, triangles=1700) + robe.bare_legs(0.360, 0.118) + arms(1.30)
            + extras.slung(jumper, -1.0, (0.262, -0.010, 0.530), "tote", (0.070, 0.176, 0.162), region="shoes", trim="shoes", lean=8.0) + extras.cape(jumper, 0.460, 0.375, collar=0.030, side=1.0))


def beard_man() -> list:
    """Broad and easy: a heavy checked shirt open over a T-shirt and a belly, its sleeves rolled up, jeans turned up over work boots."""
    front = ((1.215, 0.030), (1.10, 0.056), (0.95, 0.084), (0.80, 0.106), (0.690, 0.126))
    over = Top([(1.10, 0.168, 0.126, 0.002), (0.98, 0.180, 0.146, 0.008), (0.86, 0.194, 0.160, 0.010), (0.76, 0.204, 0.160, 0.004), (0.690, 0.210, 0.160, 0.002)], [(0.0, 0.064), (0.10, 0.070), (0.20, 0.070), (0.28, 0.068)], 0.262, 0.690, chest=0.044, neck=0.076, front=front, drape=(5.0, 0.0110, 0.92, 0.69), thick=0.0100, slope=0.002, tail=0.016, edge=0.0015)
    cloth = over.made("top", 3500, "shirt")
    under = Top([(1.10, 0.150, 0.113, 0.002), (0.98, 0.154, 0.130, 0.012), (0.88, 0.156, 0.138, 0.018), (0.785, 0.146, 0.126, 0.010)], [(0.0, 0.044), (0.1, 0.044)], 0.03, 0.785, chest=0.025, neck=0.066, thick=0.007)
    tee = layer.front_only(under.made("under", 1600, "under", "tee", solid=True), [(z, x + (0.012 if z > 1.0 else 0.060)) for z, x in front], 0.76)
    tee = layer.backed(tee, tee.points[tee.faces, 2].mean(1) < 0.95)  # it hangs over his belly, so that one sees its inside from the side
    legs = Legs([(0.80, 0.086), (0.60, 0.076), (0.408, 0.069), (0.170, 0.070)], 0.166, 0.004, 0.010)
    chest = [layer.padded("pocket", cloth, [(s * 0.112 - 0.034, 0.995), (s * 0.112 + 0.034, 0.995), (s * 0.112 + 0.034, 1.075), (s * 0.112 - 0.034, 1.075)], "top", 0.0120, 5, 5) for s in (1.0, -1.0)]
    return ([cloth, tee, under.neckband(0.022, 0.0068, "under", paint="collar"), (collar := layer.collar(over, 0.050, 0.036, 34.0, 0.0100, region="top")), legs.made(2200, name="jeans")] + chest + layer.belt(legs.ring(0.840), 0.042, 0.0095) + legs.turned(0.056, 0.0110)
            + over.cuff(0.058, 0.0135, "top", "rolled", 0.005, 1.0, 22, 0.60) + layer.burly(arms(1.0), 1.16) + layer.backpack(over, cloth, 1.08, 0.440, "shoes") + extras.thrown(over, -1.0, 0.400, 0.084, fat=1.20, over=collar, fall=55.0)
            + extras.cape(over, 0.420, 0.400, over=[collar]) + extras.slung(over, -1.0, (0.277, -0.010, 0.530), "tote", (0.078, 0.190, 0.165), region="shoes") + legs.inside(shoe=0.120))


def curls_boy() -> list:
    """A small boy in a fat hoodie that bags over its band, wide shorts, socks slipped down."""
    top = Top([(1.10, 0.150, 0.114, 0.002), (1.00, 0.164, 0.124, 0.004), (0.90, 0.182, 0.140, 0.003), (0.83, 0.188, 0.146, 0.001), (0.775, 0.170, 0.132, -0.002)],
              [(0.0, 0.058), (0.10, 0.064), (0.20, 0.064), (0.29, 0.066), (0.355, 0.064), (0.395, 0.048)], 0.388, 0.775, chest=0.034, neck=0.072, gather=True, cuffed=True, slope=0.008)
    cloth = top.made("top", 3200, "top")
    legs = Legs([(0.80, 0.070), (0.73, 0.074), (0.65, 0.090), (0.55, 0.104), (0.440, 0.116)], 0.440, 0.014, 0.004, edge=0.0016)
    return ([cloth, top.rib(0.052, 0.0080, squeeze=0.95)] + top.cuff(0.042, 0.0070) + [layer.pouch(cloth, 0.800, 0.925, 0.116, 0.070)] + layer.fat_hood(1.28, 1.35, 0.008, 1.25)
            + [legs.made(1700)] + robe.bare_legs(0.520) + layer.slouch_socks(0.212, 3, wide=0.002) + arms()
            + extras.kite(top, 1.0, (0.045, -0.264, 1.310)) + extras.thrown(top, -1.0, fat=1.25, high=0.030)
            + extras.cape(top, 0.470, 0.355, collar=0.050, clasp=False) + extras.slung(top, -1.0, (0.300, -0.010, 0.560), "moon", region="shoes", lean=12.0))


def curtains_boy() -> list:
    """A long thin boy in a T-shirt far too big for him: it hangs to the thighs, its sleeves to the elbows."""
    top = Top([(1.10, 0.141, 0.110, 0.0), (0.98, 0.146, 0.118, 0.002), (0.84, 0.166, 0.128, 0.004), (0.70, 0.180, 0.138, 0.004), (0.600, 0.188, 0.144, 0.004)],
              [(0.0, 0.058), (0.08, 0.070), (0.15, 0.082), (0.20, 0.090)], 0.190, 0.612, chest=0.028, neck=0.076, drape=(6.0, 0.0105, 0.92, 0.60), slope=0.014, edge=0.0014)
    cloth = top.made("top", 3400, "tee", airy=True)
    legs = Legs([(0.80, 0.078), (0.62, 0.084), (0.500, 0.090)], 0.500, 0.004, 0.004, edge=0.0014)
    return ([cloth, top.neckband(0.026, 0.0075), legs.made(1200)] + arms(0.45) + robe.bare_legs(0.560) + layer.slouch_socks(0.180, 2)
            + layer.satchel(top, cloth, -1.0, (0.165, 0.100, 0.740), 1.08, "bottom", "") + extras.thrown(top, 1.0, region="shoes", fat=1.20, late=0.15)
            + extras.cape(top, 0.450, 0.365, "shoes") + layer.backpack(top, cloth, 0.95, region="bottom"))


def boy() -> list:
    """An open overshirt that flares to the thighs, its sleeves rolled, over a T-shirt with a picture; jeans turned up over high shoes."""
    front = ((1.215, 0.020), (1.10, 0.038), (0.95, 0.058), (0.80, 0.080), (0.640, 0.108))
    over = Top([(1.10, 0.148, 0.112, 0.002), (0.98, 0.156, 0.124, 0.004), (0.86, 0.178, 0.140, 0.004), (0.74, 0.206, 0.158, 0.002), (0.640, 0.232, 0.174, 0.000)],
               [(0.0, 0.058), (0.10, 0.063), (0.20, 0.063), (0.28, 0.061)], 0.268, 0.640, chest=0.032, neck=0.072, front=front, drape=(6.0, 0.0125, 0.92, 0.64), slope=0.008, tail=0.018, edge=0.0014)
    cloth = over.made("top", 3500, "shirt")
    under = Top([(1.10, 0.134, 0.101, 0.002), (0.95, 0.130, 0.103, 0.005), (0.86, 0.130, 0.105, 0.005), (0.770, 0.128, 0.103, 0.002)], [(0.0, 0.040), (0.1, 0.040)], 0.03, 0.770, chest=0.016, neck=0.066, thick=0.006)
    tee = layer.front_only(under.made("under", 1500, "under", "tee", solid=True), [(z, x + 0.012) for z, x in front], 0.74)
    legs = Legs([(0.80, 0.082), (0.60, 0.078), (0.408, 0.072), (0.150, 0.076)], 0.146, 0.004, 0.008)
    chest = [layer.padded("pocket", cloth, [(s * 0.090 - 0.030, 1.000), (s * 0.090 + 0.030, 1.000), (s * 0.090 + 0.030, 1.070), (s * 0.090 - 0.030, 1.070)], "top", 0.0110, 4, 5) for s in (1.0, -1.0)]
    return ([cloth, tee, under.neckband(0.020, 0.0060, "under", paint="collar"), (collar := layer.collar(over, 0.044, 0.034, 36.0, region="top")), legs.made(2100, name="jeans")] + chest + legs.turned(0.052, 0.0100) + over.cuff(0.054, 0.0125, "top", "rolled", 0.005, 1.0, 22, 0.62)
            + arms(1.0) + layer.backpack(over, cloth, 0.98, region="extra") + extras.thrown(over, -1.0, fat=1.20, over=collar)
            + extras.cape(over, 0.450, 0.365, over=[collar]) + extras.slung(over, -1.0, (0.331, -0.010, 0.530), "tote", (0.072, 0.176, 0.160), region="shoes") + legs.inside(shoe=0.118))


def crop_boy() -> list:
    """Stocky, in a fat quilted vest over a striped jumper; work trousers that bag over heavy boots."""
    front = ((1.215, 0.046), (1.13, 0.030), (1.07, 0.010), (0.790, 0.008))
    vest = Top([(1.10, 0.170, 0.136, 0.004), (1.00, 0.184, 0.152, 0.006), (0.90, 0.190, 0.158, 0.006), (0.790, 0.184, 0.150, 0.004)], [(0.0, 0.074), (0.05, 0.076)], 0.036, 0.790, chest=0.050, neck=0.074, front=front, thick=0.0140, folds=0.45, slope=-0.004, quilt=(0.078, 0.0165), shoulder=0.015, hole=(0.066, 1.080, 1.228))
    body = vest.made("top", 3500, "vest", below=None)
    under = Top([(1.10, 0.136, 0.104, 0.002), (0.95, 0.136, 0.110, 0.004), (0.800, 0.134, 0.108, 0.002)], [(0.0, 0.050), (0.10, 0.056), (0.20, 0.057), (0.30, 0.060), (0.355, 0.060), (0.395, 0.048)], 0.388, 0.800, chest=0.018, neck=0.066, cuffed=True)
    legs = Legs([(0.80, 0.090), (0.60, 0.092), (0.408, 0.086), (0.22, 0.082), (0.130, 0.090)], 0.120, 0.010, 0.010, bunch=0.0070)
    trousers = legs.made(2200, name="jeans")
    return ([body, under.made("under", 2600, "under", "under", below=vest), under.neckband(0.034, 0.0085, "under"), layer.stand_up(vest, 0.050, 0.0150, open_=0.046), trousers] + under.cuff(0.044, 0.0072, "under") + layer.cargo(trousers, 0.560, 0.110, 0.096, 0.020)
            + arms(1.3) + extras.thrown(vest, -1.0, high=0.020, fall=54.0) + extras.handbag("tote", (0.074, 0.178, 0.160), "shoes") + extras.cape(vest, 0.460, 0.360) + extras.net(vest, 1.0) + legs.inside(shoe=0.114))


def cap_boy() -> list:
    """A round belly under a big jersey with wide short sleeves, long sleeves under it; jeans far too wide, cut off under the knee, socks slipped down."""
    jersey = Top([(1.10, 0.140, 0.120, 0.006), (1.00, 0.146, 0.142, 0.016), (0.90, 0.176, 0.172, 0.024), (0.80, 0.194, 0.174, 0.020), (0.715, 0.192, 0.162, 0.012)],
                 [(0.0, 0.060), (0.08, 0.067), (0.17, 0.075)], 0.168, 0.715, chest=0.026, neck=0.072, drape=(6.0, 0.0080, 0.86, 0.715), slope=0.008, edge=0.0015)
    cloth = jersey.made("top", 3400, "tee", airy=True)
    under = Top([(1.10, 0.120, 0.092, 0.002), (0.95, 0.116, 0.094, 0.004)], [(0.0, 0.044), (0.10, 0.049), (0.20, 0.050), (0.30, 0.052), (0.355, 0.053), (0.395, 0.044)], 0.390, 0.930, chest=0.008, neck=0.064, cuffed=True)
    sleeves = under.made("extra", 2000, "under", "under", below=jersey)
    star = wear.emblem(cloth, 0.0, 1.000, 0.050, 0.0046, "star", "extra")
    legs = Legs([(0.80, 0.096), (0.62, 0.104), (0.48, 0.112), (0.385, 0.116)], 0.385, 0.016, 0.014, edge=0.0016, folds=1.2)
    return ([cloth, sleeves, star, jersey.neckband(0.026, 0.0080, "extra", paint="collar"), legs.made(2500, name="jeans")] + under.cuff(0.040, 0.0070, "extra") + arms(1.3)
            + extras.net(jersey, 1.0, strap="extra") + extras.thrown(jersey, 1.0, region="shoes", fat=1.25, late=0.10) + extras.cape(jersey, 0.460, 0.360) + extras.handbag("moon", (0.068, 0.180, 0.172), "shoes") + robe.bare_legs(0.500) + layer.slouch_socks(0.196, 2))


def braids_girl() -> list:
    """A boxy jacket that ends at the waist, its wide sleeves turned back, a long T-shirt under it; shorts, thick stockings, heavy boots."""
    front = ((1.215, 0.022), (1.10, 0.034), (0.95, 0.042), (0.850, 0.048))
    jacket = Top([(1.10, 0.164, 0.126, 0.002), (1.00, 0.178, 0.138, 0.004), (0.92, 0.186, 0.144, 0.004), (0.850, 0.186, 0.144, 0.002)], [(0.0, 0.064), (0.10, 0.071), (0.19, 0.069), (0.26, 0.056), (0.316, 0.043)], 0.316, 0.850, chest=0.042, neck=0.074, front=front, thick=0.0105, slope=-0.002, edge=0.0018, folds=0.9)
    cloth = jacket.made("top", 3300, "jacket")
    under = Top([(1.10, 0.134, 0.100, 0.002), (0.92, 0.134, 0.108, 0.004), (0.80, 0.150, 0.122, 0.004), (0.715, 0.160, 0.130, 0.002)], [(0.0, 0.040), (0.1, 0.040)], 0.03, 0.715, chest=0.014, neck=0.066, thick=0.007, drape=(6.0, 0.0070, 0.84, 0.715), edge=0.0012)
    tee = under.made("trim", 1700, "under", "tee", below=jacket)
    legs = Legs([(0.80, 0.078), (0.62, 0.080), (0.545, 0.082)], 0.545, 0.004, 0.004, edge=0.0014)
    flaps = []
    for s in (1.0, -1.0):
        x = s * 0.106
        flaps += [layer.padded("pocket", cloth, [(x - 0.032, 0.985), (x + 0.032, 0.985), (x + 0.032, 1.055), (x - 0.032, 1.055)], "top", 0.0115, 5, 5), layer.padded("flap", cloth, [(x - 0.036, 1.040), (x + 0.036, 1.040), (x + 0.036, 1.072), (x - 0.036, 1.072)], "extra", 0.0155, 5, 3, puff=0.25)]
    return ([cloth, tee, under.neckband(0.020, 0.0060, "trim", paint="collar"), (collar := layer.collar(jacket, 0.050, 0.030, 34.0, 0.0105, region="extra")), legs.made(1100)] + flaps + jacket.cuff(0.050, 0.0100, "extra", "rolled", 0.002, 0.92, 22, 0.70)
            + robe.bare_legs(0.590) + robe.long_socks(0.385) + arms(1.0) + extras.slung(jacket, -1.0, (0.246, -0.010, 0.530), "moon", region="bottom") + extras.thrown(jacket, 1.0, region="shoes", fat=1.20, over=collar, back=-0.140, elbow=0.125, fall=54.0)
            + extras.kite(jacket, -1.0, (0.045, -0.252, 1.310), back=-0.030) + extras.cape(jacket, 0.460, 0.365, over=[collar], held=0.900))


def bob_girl() -> list:
    """Dungarees with legs as wide as a skirt, turned up fat; a striped shirt with puffed sleeves."""
    shirt = Top([(1.10, 0.134, 0.103, 0.002), (0.98, 0.130, 0.106, 0.004), (0.870, 0.130, 0.108, 0.002)], [(0.0, 0.056), (0.045, 0.076), (0.095, 0.087), (0.140, 0.074), (0.170, 0.050)], 0.166, 0.870, chest=0.020, neck=0.068, cuffed=True)
    cloth = shirt.made("top", 2500, "tee")
    rows = [(1.12, 0.128, 0.108, 0.004), (0.98, 0.140, 0.117, 0.004), (0.90, 0.142, 0.120, 0.002)]
    legs = Legs([(0.80, 0.090), (0.66, 0.096), (0.48, 0.108), (0.285, 0.122)], 0.285, 0.050, 0.012, folds=1.3, crotch=0.690, waist=((1.00, 0.138, 0.114, 0.002), (0.90, 0.140, 0.117, 0.002), (0.82, 0.144, 0.118, 0.000)))
    trousers = legs.made(2500, "denim", name="jeans", top=0.935)
    front = layer.bib(rows, [(1.10, 0.066), (1.00, 0.078), (0.93, 0.104), (0.90, 0.112)], 1.080, 0.905)
    back = layer.bib(rows, [(1.08, 0.050), (1.00, 0.062), (0.93, 0.100), (0.90, 0.112)], 1.010, 0.905, behind=True, triangles=400)
    heart = layer.padded("pocket", front, [(-0.040, 0.950), (0.040, 0.950), (0.044, 1.030), (-0.044, 1.030)], "bottom", 0.0110, 6, 5, "denim")
    heart.high = (heart.points, heart.faces, heart.normals, heart.normals)
    braces = layer.braces(shirt, rows, (0.054, 1.066), (0.046, 0.990), 0.0165)
    return ([cloth, shirt.neckband(0.022, 0.0068, "trim", paint="collar"), trousers, front, back, heart, wear.emblem(heart, 0.0, 0.992, 0.022, 0.0040, "heart", "extra")] + braces
            + legs.turned(0.060, 0.0115) + shirt.cuff(0.030, 0.0068, "trim") + arms(0.50) + robe.bare_legs(0.420) + wear.sock_roll()
            + extras.thrown(shirt, 1.0, fat=1.25, late=0.25) + extras.handbag("wicker", (0.098, 0.160, 0.112), "shoes", goods="extra") + extras.net(shirt) + extras.cape(shirt, 0.470, 0.360, over=braces) + legs.inside(""))


def waves_girl() -> list:
    """A dress that swings out wide from a high waist, puffed at the shoulders, a broad sash with a bow behind."""
    bodice = Top([(1.10, 0.130, 0.100, 0.002), (0.99, 0.119, 0.097, 0.004), (0.915, 0.116, 0.094, 0.002)], [(0.0, 0.056), (0.045, 0.074), (0.09, 0.084), (0.14, 0.074), (0.172, 0.050)], 0.168, 0.915, chest=0.018, neck=0.076, cuffed=True)
    rows = [(0.97, 0.114, 0.092, 0.002), (0.90, 0.134, 0.110, 0.002), (0.76, 0.186, 0.156, 0.002), (0.60, 0.236, 0.204, 0.000), (0.455, 0.272, 0.238, 0.000)]
    swing = layer.skirt(rows, 0.960, 0.455, (9.0, 0.0200, 0.15), triangles=2600)
    loop = np.array([vec(math.sin(a) * 0.121, math.cos(a) * 0.100 + 0.002, 0.944) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    return ([bodice.made("top", 2300, "top"), bodice.neckband(0.030, 0.0080, "trim", paint="collar"), swing] + layer.sash(loop, 0.056, 0.0080, "extra", (0.0, -1.0, 0.085)) + bodice.cuff(0.026, 0.0066, "trim") + arms(0.42) + robe.bare_legs(0.620) + layer.slouch_socks(0.180, 2)
            + extras.thrown(bodice, -1.0, fore=True) + extras.slung(bodice, 1.0, (0.385, -0.010, 0.490), "moon", region="shoes", trim="extra", skirt=(0.215, 0.780), lean=10.0) + extras.wings(bodice))


# ---------------------------------------------------------------- the first people one meets

def hazel() -> list:
    """The first gym leader: a field jacket that stands open over a T-shirt, its sleeves rolled up fat; a belt, shorts with bulging
    pockets, thick socks slipped down over big hiking boots."""
    front = ((1.215, 0.022), (1.10, 0.040), (0.95, 0.060), (0.770, 0.086))
    jacket = Top([(1.10, 0.150, 0.116, 0.002), (0.99, 0.152, 0.117, 0.006), (0.90, 0.166, 0.128, 0.006), (0.83, 0.186, 0.143, 0.005), (0.770, 0.200, 0.152, 0.004)],
                 [(0.0, 0.058), (0.10, 0.061), (0.20, 0.060), (0.27, 0.058)], 0.262, 0.770, chest=0.034, neck=0.074, front=front, drape=(5.0, 0.010, 0.94, 0.77), slope=0.004, edge=0.0014)
    cloth = jacket.made("top", 3300, "jacket")
    under = Top([(1.10, 0.132, 0.098, 0.002), (0.95, 0.123, 0.098, 0.004), (0.90, 0.121, 0.099, 0.004), (0.862, 0.106, 0.088, 0.000), (0.80, 0.100, 0.082, -0.002)], [(0.0, 0.040), (0.1, 0.040)], 0.03, 0.800, chest=0.013, neck=0.066, thick=0.006)
    shirt = layer.front_only(under.made("under", 1500, "under", "tee", solid=True), front, 0.79)
    legs = Legs([(0.80, 0.082), (0.70, 0.083), (0.58, 0.087), (0.470, 0.090)], 0.470, 0.006, 0.006)
    short = legs.made(1700)
    flaps = []
    for s in (1.0, -1.0):  # the jacket's own two pockets, each under its flap
        x = s * 0.112
        flaps += [layer.padded("pocket", cloth, [(x - 0.036, 0.812), (x + 0.036, 0.812), (x + 0.036, 0.892), (x - 0.036, 0.892)], "top", 0.0120, 5, 5), layer.padded("flap", cloth, [(x - 0.040, 0.878), (x + 0.040, 0.878), (x + 0.038, 0.915), (x - 0.038, 0.915)], "trim", 0.0165, 5, 3, puff=0.25)]
    return ([cloth, shirt, under.neckband(0.018, 0.0050, "under"), short, layer.collar(jacket, 0.046, 0.034, 36.0)] + jacket.cuff(0.056, 0.0125, "trim", "rolled", 0.005, 1.0, 22, 0.62) + flaps
            + legs.turned(0.044, 0.0100) + layer.cargo(short, 0.620, 0.100, 0.090, 0.022) + layer.belt(legs.ring(0.858), 0.036, 0.0085) + robe.bare_legs(0.560) + layer.slouch_socks(0.276, 3, tall=0.037, thick=0.0098, wide=0.004)
            + arms(1.0))


def bram() -> list:
    """The smith, broad as a door: sleeves rolled high on thick arms, a leather apron to his knees, gloves with wide cuffs, heavy boots."""
    shirt = Top([(1.10, 0.146, 0.128, 0.004), (0.99, 0.156, 0.140, 0.010), (0.90, 0.175, 0.151, 0.011), (0.80, 0.182, 0.155, -0.003), (0.755, 0.184, 0.157, -0.005)],
                [(0.0, 0.066), (0.08, 0.070), (0.13, 0.068), (0.20, 0.062)], 0.158, 0.760, chest=0.036, neck=0.076, slope=0.000, edge=0.0012)  # it ends well over the elbow, which he bends far
    cloth = layer.straight_hem(shirt.made("top", 2700, "plain_top"), 0.760)
    legs = Legs([(0.80, 0.092), (0.62, 0.090), (0.408, 0.082), (0.26, 0.080), (0.150, 0.088)], 0.126, 0.012, 0.014, bunch=0.0060)
    rows = [(1.12, 0.165, 0.136, 0.006), (0.99, 0.183, 0.155, 0.010), (0.90, 0.190, 0.165, 0.014), (0.80, 0.196, 0.166, 0.012), (0.62, 0.206, 0.168, 0.008), (0.420, 0.220, 0.172, 0.004)]
    half = [(1.10, 0.078), (1.02, 0.086), (0.965, 0.118), (0.93, 0.180), (0.90, 0.270), (0.42, 0.280)]
    hide = layer.apron(rows, half, 1.085, 0.430, 0.0110, "extra", 1700, "hide")
    front = lambda x, z: vec(x, layer.column_front(rows, z, x) + 0.004, z)
    strings = [layer.strap_over(shirt, [front(s * 0.064, 1.050), front(s * 0.069, 1.085), vec(s * 0.080, 0.110, 1.170), vec(s * 0.084, 0.010, 1.262), vec(s * 0.052, -0.120, 1.180), vec(-s * 0.040, -0.17, 1.030), vec(-s * 0.110, -0.14, 0.900)], 0.0175, 0.0085, "extra", "strap", 26, ends=(3, 0)) for s in (1.0, -1.0)]
    rivet = wear.button(front(0.064, 1.058) + vec(0, 0.0105, 0), vec(0.12, 1.0, 0.1), 0.0110, "fixed", "brass")
    rivets = [rivet, rivet.mirrored()]
    bag = layer.padded("pocket", hide, [(-0.082, 0.690), (0.082, 0.690), (0.088, 0.800), (-0.088, 0.800)], "extra", 0.0130, 8, 5, "hide")
    layer.on_coat([bag], layer.hanging)
    flame = wear.emblem(hide, 0.0, 0.985, 0.052, 0.0060, "flame", "trim")
    return ([cloth, layer.turned_hem(shirt), shirt.neckband(0.024, 0.0070, "top"), hide, bag, flame, legs.made(2300, name="jeans")] + strings + rivets + shirt.cuff(0.048, 0.0120, "top", "rolled", 0.003, 0.97, 22, 0.55) + layer.belt(shirt.girdle(0.895, 0.044, over=rows), 0.044, 0.0100)
            + layer.gauntlet(0.078, 1.0, "socks", 0.0085, flare=0.010) + layer.burly(arms(0.62), 1.42, 0.125) + legs.inside(shoe=0.150))


def snow_grandpa() -> list:
    """Grandpa Rowan: a cardigan far too long and wide, that hangs open over his shirt, with a thick knitted border and two deep pockets."""
    front = ((1.215, 0.024), (1.10, 0.044), (0.92, 0.066), (0.72, 0.092), (0.500, 0.128))
    wool = Top([(1.10, 0.150, 0.114, -0.002), (0.98, 0.160, 0.126, 0.002), (0.84, 0.184, 0.148, 0.004), (0.68, 0.216, 0.168, 0.000), (0.500, 0.252, 0.188, -0.004)],
               [(0.0, 0.058), (0.10, 0.064), (0.20, 0.062), (0.29, 0.049), (0.352, 0.036)], 0.352, 0.500, chest=0.034, neck=0.074, front=front, thick=0.0100, drape=(5.0, 0.016, 0.95, 0.50), slope=0.012, tail=0.014)
    cloth = wool.made("top", 3900, "jumper")
    under = Top([(1.10, 0.138, 0.104, 0.002), (0.95, 0.140, 0.116, 0.010), (0.86, 0.140, 0.118, 0.012), (0.770, 0.134, 0.112, 0.006)], [(0.0, 0.042), (0.1, 0.042)], 0.03, 0.770, chest=0.018, neck=0.060, thick=0.006)
    shirt = layer.front_only(under.made("under", 1500, "under", "tee", solid=True), [(z, x + 0.012) for z, x in front], 0.74)
    buttons = [wear.button(*under.spot(0.0, z), 0.0080) for z in (1.125, 1.040, 0.955, 0.870)]
    legs = Legs([(0.80, 0.082), (0.60, 0.075), (0.408, 0.063), (0.22, 0.059), (0.130, 0.067)], 0.104, 0.003, 0.010, bunch=0.0058)
    pockets = []
    for s in (1.0, -1.0):
        x = s * 0.158
        pockets += [layer.padded("pocket", cloth, [(x - 0.046, 0.590), (x + 0.046, 0.590), (x + 0.046, 0.692), (x - 0.046, 0.692)], "top", 0.0150, 6, 5), layer.padded("flap", cloth, [(x - 0.049, 0.678), (x + 0.049, 0.678), (x + 0.049, 0.712), (x - 0.049, 0.712)], "trim", 0.0185, 6, 3, puff=0.2)]
    collar = layer.without(layer.collar(under, 0.034, 0.022, 26.0, 0.0070, 0.0030, 0.012, "under", 700), lambda p: p[:, 1] < -0.030)
    return ([cloth, shirt, collar, legs.made(2300, name="jeans")] + buttons + layer.on_coat(pockets + [layer.border(wool, cloth, 0.0200, 0.0130)])
            + wool.cuff(0.046, 0.0075, "trim", "rib", 0.0, 0.88, 22, 0.5) + arms(1.0) + extras.thrown(wool, 1.0, fat=1.30, back=-0.125, elbow=0.120, fall=55.0) + extras.net(wool, -1.0, (0.410, -0.222, 1.440)) + extras.slung(wool, 1.0, (0.347, -0.010, 0.585), "tote", (0.072, 0.180, 0.162), region="shoes", hip=(0.180, 0.100, 0.890), lean=10.0) + legs.inside(shoe=0.088))


# ---------------------------------------------------------------- grown-ups and older people

def neat_man() -> list:
    """Slim and proper: a waistcoat that ends in two points over a shirt with full sleeves, a big bow tie, narrow trousers."""
    shirt = Top([(1.10, 0.134, 0.101, 0.002), (0.98, 0.126, 0.104, 0.004), (0.86, 0.120, 0.098, 0.002), (0.800, 0.118, 0.096, 0.0)], [(0.0, 0.050), (0.10, 0.060), (0.20, 0.063), (0.30, 0.067), (0.36, 0.062), (0.395, 0.046)], 0.386, 0.800, chest=0.017, neck=0.062, cuffed=True)
    vest = Top([(1.10, 0.148, 0.114, 0.002), (0.98, 0.138, 0.116, 0.005), (0.88, 0.134, 0.114, 0.001), (0.770, 0.148, 0.128, -0.009)], [(0.0, 0.058), (0.05, 0.060)], -0.004, 0.782, chest=0.029, neck=0.070, front=((1.215, 0.054), (1.14, 0.036), (1.055, 0.004), (0.90, 0.0025), (0.85, 0.006), (0.770, 0.040)), thick=0.0105, folds=0.6, tail=0.022, edge=0.0014, shoulder=0.017, hole=(0.061, 1.085, 1.226))
    cloth = vest.made("top", 2500, "vest")
    sleeves = shirt.made("under", 2500, "under", "tee", below=vest)
    legs = Legs([(0.80, 0.080), (0.60, 0.073), (0.408, 0.065), (0.20, 0.063), (0.085, 0.070)], 0.074, 0.002, 0.006)
    at, n = shirt.spot(0.0, 1.176)
    tie = hats.ribbon(at + n * 0.014 + vec(0, 0.002, 0.004), 0.064, "extra", 0.0, 0.0, n)
    for piece in tie:
        piece.name, piece.bones = "bow_tie", layer.held(piece.points)
    buttons = [wear.button(*vest.spot(0.0, z), 0.0072, "fixed", "brass") for z in (1.035, 0.985, 0.935, 0.885)]
    welts = [layer.padded("flap", cloth, [(s * 0.088 - 0.030, 0.872 + 0.004 * s * k), (s * 0.088 + 0.030, 0.872 - 0.004 * s * k), (s * 0.088 + 0.030, 0.894 - 0.004 * s * k), (s * 0.088 - 0.030, 0.894 + 0.004 * s * k)], "top", 0.0110, 5, 3, puff=0.2) for s, k in ((1.0, 1.0), (-1.0, 1.0))]
    garter = Top(shirt.rows, shirt.sleeve, 0.150, 0.800, chest=0.017, neck=0.062)
    return ([cloth, sleeves, (collar := layer.collar(shirt, 0.038, 0.022, 26.0, 0.0085, region="under", over=vest)), legs.made(2100, name="jeans")] + tie + buttons + welts + garter.cuff(0.022, 0.0052, "extra", "belt", 0.0, 1.0, 20, 0.5, False) + shirt.cuff(0.044, 0.0074, "under", "collar") + arms(1.3)
            + extras.handbag("tote", (0.066, 0.190, 0.150), "shoes") + extras.cape(vest, 0.420, 0.380, over=[collar]) + extras.thrown(vest, -1.0, 0.400, fat=1.20, over=collar) + extras.lute(vest, region="shoes") + legs.inside(shoe=0.088))


def knit_grandpa() -> list:
    """A thick jumper with a fat rolled neck under dungarees as wide as two sacks, heavy boots."""
    jumper = Top([(1.10, 0.146, 0.112, 0.002), (0.98, 0.144, 0.116, 0.006), (0.870, 0.142, 0.114, 0.004)], [(0.0, 0.058), (0.10, 0.064), (0.20, 0.066), (0.30, 0.070), (0.355, 0.068), (0.395, 0.050)], 0.388, 0.870, chest=0.028, neck=0.064, cuffed=True)
    cloth = jumper.made("top", 2900, "jumper")
    rows = [(1.12, 0.142, 0.118, 0.004), (0.98, 0.156, 0.130, 0.006), (0.90, 0.158, 0.132, 0.004)]
    legs = Legs([(0.80, 0.100), (0.62, 0.110), (0.40, 0.118), (0.24, 0.120), (0.140, 0.108)], 0.124, 0.020, 0.016, bunch=0.0070, folds=1.3, waist=((1.00, 0.154, 0.127, 0.004), (0.90, 0.156, 0.130, 0.004), (0.82, 0.156, 0.126, 0.0)))
    front = layer.bib(rows, [(1.10, 0.074), (1.00, 0.088), (0.93, 0.118), (0.90, 0.128)], 1.085, 0.905)
    back = layer.bib(rows, [(1.10, 0.054), (1.00, 0.068), (0.93, 0.112), (0.90, 0.128)], 1.020, 0.905, behind=True, triangles=420)
    bag = layer.padded("pocket", front, [(-0.050, 0.945), (0.050, 0.945), (0.050, 1.035), (-0.050, 1.035)], "bottom", 0.0120, 6, 5, "denim")
    flap = layer.padded("flap", front, [(-0.053, 1.018), (0.053, 1.018), (0.053, 1.048), (-0.053, 1.048)], "bottom", 0.0165, 6, 3, "denim", 0.2)
    sacks = legs.made(2700, "denim", name="jeans", top=0.945)
    on = extras.Over(jumper, [front, back, sacks])
    return ([cloth, layer.rolled_neck(jumper), sacks, front, back, bag, flap] + layer.braces(jumper, rows, (0.060, 1.070), (0.048, 1.000), 0.0180) + jumper.cuff(0.056, 0.0085, "top", "rib", 0.003) + arms(1.3)
            + extras.net(on, 1.0, (0.410, -0.205, 1.430), strap="shoes") + extras.slung(on, -1.0, (0.325, -0.010, 0.530), "moon", (0.066, 0.174, 0.164), region="shoes", trim="shoes", lean=8.0) + legs.inside(shoe=0.118))


def bun_granny() -> list:
    """Small and wide: a big knitted shawl like a triangle over a blouse, a long skirt that spreads to the ground."""
    blouse = Top([(1.10, 0.138, 0.104, 0.002), (0.98, 0.130, 0.108, 0.004), (0.890, 0.128, 0.106, 0.002)], [(0.0, 0.054), (0.10, 0.062), (0.20, 0.067), (0.30, 0.072), (0.355, 0.068), (0.395, 0.048)], 0.388, 0.890, chest=0.021, neck=0.066, cuffed=True)
    wrap = layer.shawl(blouse, 0.985, 1.000, 0.760, region="top")
    swing = layer.skirt([(0.95, 0.122, 0.102, 0.0), (0.84, 0.172, 0.148, 0.0), (0.62, 0.226, 0.202, 0.0), (0.40, 0.266, 0.240, 0.0), (0.225, 0.300, 0.270, 0.0)], 0.930, 0.225, (9.0, 0.0220, 0.10), triangles=2700, follow=(0.72, 0.35))
    cloth = blouse.made("under", 2700, "under", "tee")
    collar = layer.without(layer.collar(blouse, 0.036, 0.016, 30.0, 0.0085, region="under"), lambda p: p[:, 1] < -0.020)  # behind, the shawl lies over it
    return ([cloth, collar, swing] + wrap + blouse.cuff(0.040, 0.0074, "trim") + robe.bare_legs(0.440) + wear.sock_roll() + arms(1.3) + extras.slung(extras.Over(blouse, wrap[:1]), -1.0, (0.371, -0.010, 0.560), "moon", (0.064, 0.174, 0.164), region="shoes", skirt=(0.215, 0.790), lean=14.0) + extras.basket(blouse, region="shoes", kind="reeds", side=-1.0))


def curl_granny() -> list:
    """Round and merry: a flowered blouse with wide sleeves, a skirt like a balloon, an apron with two great pockets."""
    blouse = Top([(1.10, 0.144, 0.110, 0.002), (0.98, 0.142, 0.120, 0.008), (0.890, 0.142, 0.122, 0.006)], [(0.0, 0.060), (0.08, 0.076), (0.17, 0.090), (0.25, 0.088), (0.300, 0.056)], 0.294, 0.890, chest=0.026, neck=0.070, cuffed=True)
    below = [(0.95, 0.136, 0.116, 0.004), (0.84, 0.196, 0.172, 0.002), (0.66, 0.238, 0.214, 0.0), (0.50, 0.236, 0.212, 0.0), (0.405, 0.198, 0.176, 0.0)]
    swing = layer.skirt(below, 0.935, 0.405, (10.0, 0.0150, 0.10), triangles=2400)
    rows = [(1.12, 0.150, 0.126, 0.004), (0.98, 0.152, 0.133, 0.008), (0.93, 0.162, 0.141, 0.006), (0.84, 0.216, 0.192, 0.002), (0.66, 0.258, 0.234, 0.0), (0.52, 0.254, 0.230, 0.0)]
    half = [(1.10, 0.074), (1.00, 0.090), (0.95, 0.112), (0.915, 0.160), (0.84, 0.210), (0.60, 0.218), (0.530, 0.196), (0.495, 0.140)]  # its lower corners are round
    white = layer.apron(rows, half, 1.085, 0.505, 0.0085, "extra", 1700, "skirt", fall=0.0, over=layer.skirt_field(below, 0.935, 0.405, (10.0, 0.0150, 0.10)), wave=0.0100)
    bags = [layer.padded("pocket", white, [(s * 0.110 - 0.062, 0.640), (s * 0.110 + 0.062, 0.640), (s * 0.110 + 0.066, 0.790), (s * 0.110 - 0.066, 0.790)], "extra", 0.0230, 7, 6) for s in (1.0, -1.0)]
    hems = [layer.padded("flap", white, [(s * 0.110 - 0.068, 0.774), (s * 0.110 + 0.068, 0.774), (s * 0.110 + 0.068, 0.806), (s * 0.110 - 0.068, 0.806)], "bottom", 0.0280, 7, 3, puff=0.2) for s in (1.0, -1.0)]
    layer.on_coat(bags + hems, layer.hanging)
    front = lambda x, z: vec(x, layer.column_front(rows, z, x) + 0.003, z)
    strings = [layer.strap_over(blouse, [front(s * 0.058, 1.055), front(s * 0.064, 1.085), vec(s * 0.078, 0.110, 1.170), vec(s * 0.082, 0.010, 1.262), vec(s * 0.050, -0.120, 1.180), vec(-s * 0.030, -0.17, 1.060), vec(-s * 0.070, -0.15, 0.950)], 0.0175, 0.0070, "extra", "strap", 26, ends=(3, 0), paint="collar") for s in (1.0, -1.0)]
    loop = np.array([vec(math.sin(a) * 0.162, math.cos(a) * 0.140 + 0.006, 0.926) for a in np.linspace(0, 2 * math.pi, 48, endpoint=False)])
    collar = layer.collar(blouse, 0.040, 0.018, 32.0, 0.0090, 0.0140, region="trim", triangles=640)
    return ([blouse.made("top", 2700, "tee"), collar, swing, white] + bags + hems + strings + layer.sash(loop, 0.044, 0.0080, "extra", (0.0, -1.0, 0.095), on=blouse) + blouse.cuff(0.034, 0.0072, "trim") + arms(1.0) + robe.bare_legs(0.500) + layer.slouch_socks(0.200, 2)
            + extras.thrown(blouse, -1.0, region="shoes", over=collar, late=0.10, fall=57.0) + extras.basket(blouse, region="shoes") + extras.slung(blouse, -1.0, (0.312, -0.010, 0.560), "tote", (0.072, 0.180, 0.164), region="shoes", skirt=(0.225, 0.790)))


# ---------------------------------------------------------------- the gym leaders and the healer

def marlo() -> list:
    """The surfer: a shirt full of waves, open and wide as a sail, over a vest; shorts to the knees; a towel round his neck."""
    front = ((1.215, 0.044), (1.10, 0.070), (0.95, 0.098), (0.80, 0.122), (0.690, 0.142))
    over = Top([(1.10, 0.142, 0.118, 0.002), (0.98, 0.145, 0.132, 0.004), (0.86, 0.190, 0.150, 0.004), (0.76, 0.224, 0.166, 0.002), (0.690, 0.238, 0.172, 0.0)], [(0.0, 0.060), (0.07, 0.070), (0.14, 0.079), (0.20, 0.084)], 0.182, 0.690, chest=0.034, neck=0.078, front=front, drape=(6.0, 0.0140, 0.92, 0.69), slope=0.002, tail=0.020, edge=0.0014)
    cloth = over.made("top", 3800, "shirt", airy=True)
    under = Top([(1.10, 0.138, 0.103, 0.002), (0.95, 0.132, 0.106, 0.004), (0.86, 0.130, 0.104, 0.004), (0.770, 0.132, 0.106, 0.002)], [(0.0, 0.040), (0.1, 0.040)], 0.03, 0.770, chest=0.018, neck=0.070, thick=0.007)
    vest = layer.front_only(under.made("under", 1700, "under", "tee", solid=True), [(z, x + 0.012) for z, x in front], 0.74)
    legs = Legs([(0.80, 0.086), (0.66, 0.096), (0.50, 0.108), (0.400, 0.114)], 0.400, 0.012, 0.008, edge=0.0016, folds=1.1)
    waist = lambda x, z, off: sdf.march(legs.outer, np.array([vec(x, 0.40, z)]), -vec(0, 1.0, 0)[None], 0.40)[0] + vec(0, off, 0)
    knot = [layer.tongue("cord", np.array([waist(s * 0.007, 0.782, -0.002), waist(s * 0.014, 0.752, 0.0050), waist(s * 0.021, 0.712 + 0.010 * s, 0.0050)]), vec(0, 1.0, 0.2), 0.0050, 0.0040, "trim", "strap", 8, 5) for s in (1.0, -1.0)]
    return ([cloth, vest, under.neckband(0.020, 0.0062, "under", paint="collar"), legs.made(2000)] + knot + layer.towel(over) + robe.bare_legs(0.520) + arms(0.42) + wear.sock_roll())


def wren() -> list:
    """The flyer: a bomber jacket puffed at body and sleeves, narrow legs in high boots, a scarf the wind carries off to one side."""
    front = ((1.215, 0.030), (1.12, 0.018), (1.02, 0.0035), (0.840, 0.0035))
    jacket = Top([(1.10, 0.158, 0.122, 0.002), (1.00, 0.176, 0.138, 0.004), (0.92, 0.186, 0.148, 0.003), (0.865, 0.176, 0.138, 0.0), (0.835, 0.152, 0.120, 0.0)], [(0.0, 0.064), (0.10, 0.077), (0.20, 0.083), (0.30, 0.086), (0.355, 0.078), (0.395, 0.050)], 0.388, 0.835, chest=0.040, neck=0.074, front=front, gather=True, cuffed=True, thick=0.0110, folds=1.1)
    cloth = jacket.made("top", 3500, "jacket")
    under = Top([(1.10, 0.132, 0.099, 0.002), (0.95, 0.128, 0.104, 0.004), (0.85, 0.124, 0.102, 0.002)], [(0.0, 0.040), (0.1, 0.040)], 0.03, 0.845, chest=0.014, neck=0.064, thick=0.006)
    tee = layer.front_only(under.made("under", 1400, "under", "tee", solid=True), [(z, x + 0.016) for z, x in front], 0.85)  # the zip gapes a finger down to the waist
    legs = Legs([(0.80, 0.078), (0.60, 0.071), (0.408, 0.060), (0.26, 0.050), (0.175, 0.040), (0.112, 0.033)], 0.112, 0.0, 0.004)  # its legs end in the boots
    flash = wear.emblem(cloth, 0.092, 1.075, 0.034, 0.0050, "bolt", "trim")
    pockets = [layer.padded("pocket", cloth, [(s * 0.112 - 0.034, 0.885), (s * 0.112 + 0.034, 0.885), (s * 0.112 + 0.028, 0.960), (s * 0.112 - 0.028, 0.960)], "top", 0.0120, 5, 5) for s in (1.0, -1.0)]
    return ([cloth, tee, flash, jacket.rib(0.054, 0.0085, "extra", squeeze=0.95), legs.made(1800, name="jeans")] + pockets + jacket.cuff(0.048, 0.0080, "extra") + extras.blown(jacket, -1.0, 0.440, 0.062, "trim", 1.25, 0.012, second=0.0, rise=0.03, choice="", end=0.50) + layer.slouch_socks(0.196, 2, "socks", 0.034, 0.0090, 0.019) + arms(1.3))


def sol() -> list:
    """The stargazer: a long coat full of stars, its collar high round the neck, narrow at the waist, swinging out wide at the calf."""
    front = ((1.215, 0.030), (1.10, 0.044), (0.95, 0.040), (0.70, 0.076), (0.300, 0.170))
    coat = Top([(1.10, 0.150, 0.114, 0.002), (0.98, 0.140, 0.113, 0.004), (0.90, 0.140, 0.113, 0.002), (0.76, 0.180, 0.150, 0.0), (0.55, 0.236, 0.202, -0.004), (0.300, 0.304, 0.260, -0.010)], [(0.0, 0.058), (0.10, 0.061), (0.20, 0.060), (0.30, 0.049), (0.368, 0.039)], 0.368, 0.300, chest=0.030, neck=0.076, front=front, thick=0.0105, drape=(7.0, 0.0240, 0.86, 0.30), tail=0.010, slope=0.0, calf=0.35)
    cloth = coat.made("top", 4300, "jumper")
    under = Top([(1.10, 0.132, 0.099, 0.002), (0.95, 0.124, 0.100, 0.004), (0.86, 0.122, 0.099, 0.004), (0.770, 0.122, 0.099, 0.002)], [(0.0, 0.040), (0.1, 0.040)], 0.03, 0.770, chest=0.014, neck=0.062, thick=0.006)
    shirt = layer.front_only(under.made("under", 1600, "under", "tee", solid=True), [(z, x + 0.014) for z, x in front], 0.74)
    legs = Legs([(0.80, 0.080), (0.60, 0.074), (0.408, 0.064), (0.24, 0.064), (0.105, 0.077)], 0.098, 0.002, 0.006)
    clasp = [wear.button(*coat.spot(s * 0.052, 0.930), 0.0150, "fixed", "brass") for s in (1.0, -1.0)]
    chain = layer.tongue("cord", np.array([coat.spot(0.052, 0.930)[0] + vec(0, 0.007, -0.002), coat.spot(0.0, 0.905)[0] + vec(0, 0.012, 0), coat.spot(-0.052, 0.930)[0] + vec(0, 0.007, -0.002)]), vec(0, 1.0, 0.3), 0.0040, 0.0040, "trim", "strap", 8, 9)
    return ([cloth, shirt, under.neckband(0.034, 0.0080, "under", paint="collar", up=0.35), legs.made(1900, name="jeans"), layer.stand_up(coat, 0.098, 0.0105, "trim", "collar", 0.55, 0.050)] + layer.on_coat([layer.border(coat, cloth, 0.0170, 0.0115, paint="collar")]) + clasp + [chain] + coat.cuff(0.050, 0.0095, "trim", "rolled", 0.002, 0.92, 22, 0.70) + arms(1.3) + legs.inside(shoe=0.130))


def healer() -> list:
    """A white coat that swings out from the waist, its sleeves turned up, a bag with a heart on her hip."""
    front = ((1.215, 0.026), (1.10, 0.040), (0.98, 0.038), (0.80, 0.060), (0.520, 0.124))
    coat = Top([(1.10, 0.146, 0.112, 0.002), (0.98, 0.133, 0.108, 0.004), (0.91, 0.134, 0.109, 0.002), (0.78, 0.182, 0.150, 0.0), (0.520, 0.256, 0.218, -0.004)], [(0.0, 0.056), (0.10, 0.063), (0.19, 0.062), (0.26, 0.053), (0.318, 0.043)], 0.318, 0.520, chest=0.028, neck=0.074, front=front, drape=(7.0, 0.0190, 0.86, 0.52), edge=0.0014, slope=0.002)
    cloth = coat.made("top", 3800, "jacket")
    under = Top([(1.10, 0.130, 0.098, 0.002), (0.95, 0.120, 0.098, 0.004), (0.86, 0.120, 0.098, 0.002), (0.780, 0.124, 0.102, 0.0)], [(0.0, 0.040), (0.1, 0.040)], 0.03, 0.780, chest=0.013, neck=0.066, thick=0.006)
    blouse = layer.front_only(under.made("under", 1500, "under", "tee", solid=True), [(z, x + 0.014) for z, x in front], 0.75)
    legs = Legs([(0.80, 0.082), (0.60, 0.078), (0.408, 0.072), (0.20, 0.074), (0.120, 0.078)], 0.112, 0.004, 0.006)
    pockets = [layer.padded("pocket", cloth, [(s * 0.150 - 0.040, 0.660), (s * 0.150 + 0.040, 0.660), (s * 0.146 + 0.040, 0.750), (s * 0.146 - 0.040, 0.750)], "top", 0.0140, 6, 5) for s in (1.0,)]
    bag = layer.satchel(coat, cloth, -1.0, (0.205, 0.105, 0.735), 1.12, "extra", "")
    heart = wear.emblem(cloth, 0.098, 1.060, 0.026, 0.0044, "heart", "extra")
    return ([cloth, blouse, heart, under.neckband(0.022, 0.0066, "under", paint="collar"), layer.collar(coat, 0.050, 0.040, 28.0, 0.0100, region="top"), legs.made(2000, name="jeans")] + layer.on_coat(pockets) + bag + coat.cuff(0.050, 0.0100, "trim", "rolled", 0.002, 0.92, 22, 0.70) + arms(1.0) + wear.sock_roll() + legs.inside(shoe=0.086))
