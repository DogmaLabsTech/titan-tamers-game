"""Build the menu miniatures and gym badges with the shared item paints.

Run headless from the repo root with --out assets/game/menu --blend-dir <scratch>
and optionally --only pack,map. Designs are in mm, front towards -Y. Convert to
metres before the kit welds, shades and bakes. Only GLBs go in the game.
"""
import argparse
import itertools
import os
import sys
from math import cos, pi, radians, sin

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../items/blender")))
import item_kit as kit
from item_kit import Paint, box, lathe, place, prism, sphere, tube

GOLD = Paint("gold", "e0b050", "a16a20", "ffdf79", finish="Gold", sun=.12)
IVORY = Paint("ivory", "f7f0dc", "e0c99a", "fffdf5", mottle=.035)
CUT = Paint("cut", "e6f1ff", "86aeea", "ffffff", finish="Gem", facets=.4, sun=.16, smooth=False)
PEARL = Paint("pearl", "f6efe6", "a9b8e2", "ffffff", finish="Gem", mottle=.015, sun=.14)
LEATHER = Paint("leather", "825632", "45211a", "98562f", sun=.035)
GRASS = Paint("grass", "57991a", "2f5f10", "99c22e", mottle=.1, sun=.035, scale=.35)
RED = Paint("red", "dc2635", "911121", "ff5041", finish="Gem", sun=.035)
SKY = Paint("sky", "65d5ff", "2563c9", "abf6ff", finish="Gem", sun=.08)


def move(x, y, z):
    return Matrix.Translation(Vector((x, y, z)))


def turn(axis, degrees):
    return Matrix.Rotation(radians(degrees), 4, axis)


def add(it, mesh, paint, pose=None):
    if pose is not None:
        place(mesh, pose)
    it.add(place(mesh, Matrix.Scale(.001, 4)), paint)


def front(it, profile, centre, paint, sides=24):
    add(it, lathe(profile, sides), paint, move(*centre) @ turn("X", 90))


def bezel(it, centre, radius, width, height, paint=GOLD, sides=28):
    r, w, h = radius, width, height
    front(it, [(r-w, -h*.5), (r, -h*.5), (r, h*.55), (r-w*.22, h),
               (r-w*.8, h), (r-w, h*.65)], centre, paint, sides)


def outline(it, points, y, back, paint, bevel=.65, pose=None):
    """Closed relief with concave caps, e.g. a wave curling back on itself.
    Triangulate the two caps separately so no fan crosses a notch.
    """
    bm = bmesh.new()
    rows = [[bm.verts.new((x, depth, z)) for x, z in points] for depth in (y, back)]
    rims = []
    for row in rows:
        rims.extend(bm.faces.new(row).edges)
    for i in range(len(points)):
        bm.faces.new((rows[0][i-1], rows[0][i], rows[1][i], rows[1][i-1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel:
        bmesh.ops.bevel(bm, geom=rims, offset=bevel, segments=1, clamp_overlap=True)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    add(it, bm, paint, pose)


def rounded(w, h, r, steps=4):
    result = []
    for i, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for j in range(steps+1):
            a = (i + j/steps) * pi/2
            result.append((sx*(w/2-r)+r*cos(a), sz*(h/2-r)+r*sin(a)))
    return result


def star(radius, inner=.47):
    return [(radius*f*cos(a), radius*f*sin(a)) for k in range(10)
            for a, f in [(pi/2+k*pi/5, inner if k%2 else 1)]]


def pack(it):
    canvas = Paint("canvas", "d2a046", "9a6f28", "edb755", mottle=.09, sun=.025)
    pocket = Paint("pocket", "ebb453", "b07222", "ffe88d", sun=.04)
    flap = Paint("flap", "aa5227", "652e1a", "bf692f", sun=.025)
    wool = Paint("wool", "d66834", "ae361b", "f27731", sun=.03, mottle=.08)
    add(it, box((0, 2, 57), (108, 78, 114), 26, 3), canvas)
    add(it, box((0, -34.4, 34), (89, 36, 53), 15, 3), pocket)
    add(it, box((0, -42, 51), (90, 23, 19), 8, 2), canvas)
    add(it, box((0, 0, 95), (111, 84, 41), 19, 3), flap)
    add(it, prism([(-48, 95), (-46, 74), (-39, 69), (0, 63), (39, 69),
                   (46, 74), (48, 95), (40, 102), (-40, 102)], -45, -29, 4), flap)
    # A leather handle arches over the back seam.
    add(it, tube([(-21, 29, 103), (-20, 31, 128), (-15, 32, 144), (-8, 32, 149),
                  (8, 32, 149), (15, 32, 144), (20, 31, 128), (21, 29, 103)], [5]*8), LEATHER)
    roll = move(0, -10, 126) @ turn("Y", 90)
    add(it, lathe([(0,-66),(17,-66),(20,-64),(21,-58),(21,58),(20,64),(17,66),(0,66)], 20), wool, roll)
    for side in (-1, 1):
        x = 54*side
        add(it, box((x, 1, 37), (32, 55, 58), 14, 2), canvas)
        add(it, box((x, 1, 60), (34, 56, 20), 9, 2), pocket)
        add(it, sphere((x+15*side, 0, 59), (4, 5, 5), (8, 4)), GOLD)
        end = roll @ turn("Y", 90-90*side)
        add(it, lathe([(0,65),(18,65),(18,68),(14,69),(0,69)], 16), IVORY, end)
        spiral = []
        for k in range(17):
            t = k/16
            a = t*3.2*pi
            spiral.append(((2+12*t)*cos(a), (2+12*t)*sin(a), 68.8))
        add(it, tube(spiral, [1.65]*17, 5), wool, end)
        x = 29*side
        add(it, lathe([(19,-6),(22,-6),(23,-5),(23,5),(22,6),(19,6)], 14), LEATHER, roll @ move(0,0,x))
        # Strap follows the stepped front, across the flap and pocket.
        path = [(-53, 24), (-54, 54), (-46, 69), (-46, 94), (-42, 106), (-30, 123)]
        strip = [(z, y-2.5) for y,z in path] + [(z, y+4) for y,z in reversed(path)]
        # local X -> Z, local Z -> Y, local Y -> X
        outline(it, strip, -5.55, 5.55, LEATHER, 1, move(x,0,0) @ turn("X",-90) @ turn("Z",-90))
        add(it, box((x,-48.3,80), (21,6,20), 2.6), GOLD)
        add(it, box((x,-51.3,80), (12,3,11), 1.4), LEATHER)
        add(it, sphere((x,-56,32), (3,2,3),(8,4)), GOLD)
    add(it, prism([(-12,54),(-12,42),(0,34),(12,42),(12,54)], -56,-47, 1.5), LEATHER)
    kit.horned_t(it, GOLD, .015, -.056, .0018, .044)


def map_icon(it):
    parchment = Paint("parchment", "ffdf96", "cc8841", "fff2c0")
    sea = Paint("sea", "279ada", "1656ab", "61dcf3", sun=.025)
    lawn = Paint("island", "68bb3c", "328236", "b9e557", sun=.02)
    land = [(-66,66),(-62,82),(-51,85),(-37,105),(-22,110),(-11,105),(1,92),
            (18,96),(33,89),(41,81),(59,75),(67,60),(58,45),(45,41),(36,28),
            (19,23),(-1,33),(-7,46),(-26,47),(-39,39),(-52,44),(-56,56)]
    pose = turn("Z", -18)
    def bend(x):
        return 11 - 22*abs((x+42) % 84 - 42)/42

    def fold(bm, paint):
        for x in (-77, -42, 0, 42, 77):
            bmesh.ops.bisect_plane(bm, geom=[*bm.verts, *bm.edges, *bm.faces],
                                   plane_co=(x,0,0), plane_no=(1,0,0), dist=.0001)
        bmesh.ops.triangulate(bm, faces=list(bm.faces))
        for v in bm.verts:
            x = v.co.x
            v.co.y += bend(x) - max(0, abs(x)-77)*1.25
            v.co.z += bend(x)*.36
        add(it, bm, paint, pose)

    fold(place(prism(rounded(174,130,8), 0, 6, 2), move(0,0,65)), parchment)
    fold(place(prism(rounded(153,109,5), -2.1, 1, .6, 1), move(0,0,65)), sea)
    for scale, depth, paint in ((1.08,-4,parchment),(1,-6,lawn)):
        rim = [(x*scale,65+(z-65)*scale) for x,z in land]
        # Extrude the irregular coast before slicing both faces at each fold.
        bm = bmesh.new()
        face = bm.faces.new([bm.verts.new((x,depth,z)) for x,z in rim])
        extruded = bmesh.ops.extrude_face_region(bm, geom=[face])
        for v in extruded["geom"]:
            if isinstance(v, bmesh.types.BMVert):
                v.co.y += 3
        fold(bm, paint)
    road = Paint("route", "90331c", "511829", "a04128", sun=.02)
    for x,z,angle in [(-51,52,-33),(-41,58,-24),(-30,61,2),(-20,58,33),
                      (-10,53,16),(1,54,-30),(10,61,-36),(21,65,-4)]:
        fold(place(box((0,0,0),(7,4,4),1.4,1),move(x,-7,z) @ turn("Y",angle)), road)
    for x,z,s in ((-48,71,.74),(-30,73,1),(-11,72,.67)):
        peak = move(x,0,z) @ Matrix.Scale(s,4)
        fold(place(prism([(-14,0),(14,0),(1,27)], -11,-4,1,1),peak),
             Paint("rock", "856254", "583e39", "b18c72"))
        fold(place(prism([(-6,15),(7,15),(1,28)], -13,-9,.7,1),peak), PEARL)
    # A tear-shaped pin leans out from the chart. The point pierces the island.
    pin = pose @ move(30, bend(30)-4, 65) @ turn("X", 14)
    add(it, lathe([(0,0),(6,9),(19,26),(27,39),(29,48),(28,56),(24,64),
                   (17,70),(9,74),(0,75)], 24), RED, pin @ Matrix.Diagonal((1,.55,1,1)))
    add(it, sphere((0,-14,48),(13,5,13),(20,10)), IVORY, pin)
    add(it, sphere((-14,-11,64),(4,2,3),(10,5)), PEARL, pin)


def dex(it):
    teal = Paint("binding", "279395", "125969", "36b6ae", sun=.03)
    ink = Paint("spine", "126573", "113851", "238488", sun=.03)
    jewel = Paint("sapphire", "2456b8", "071746", "4697ff", facets=.84, smooth=False,
                  sun=.17, finish="Gem", mottle=.02)
    add(it, box((3,0,80),(94,37,130),3), IVORY)
    for y in (-10,-4,6,13):
        add(it, box((5,y,80),(90.7,1,130.6),.35,1), Paint("pages","d09d57","b07134","efd391"))
    for y in (-21,21):
        add(it, box((0,y,80),(109,9,140),4,3), teal)
        for sign in (-1,1):
            add(it, prism([(30,9),(55,9),(55,34)],-6,6,1.6),
                GOLD, move(0,y,80-80*sign) @ Matrix.Diagonal((1,1,sign,1)))
    add(it, lathe([(0,9),(22,9),(27,14),(27,146),(22,151),(0,151)],24),
        ink, move(-45,0,0) @ Matrix.Diagonal((.52,1,1,1)))
    for z in (26,134):
        add(it, lathe([(24,-4),(27,-4),(28,-3),(28,3),(27,4),(24,4)],24),
            GOLD, move(-45,0,z) @ Matrix.Diagonal((.52,1,1,1)))
    outline(it, [(14,19),(32,19),(32,-6),(23,0),(14,-6)], -14,-10, RED)
    # Tooled inset frame and the horned seal.
    for x in (-19,47):
        add(it, box((x,-25.6,80),(1.8,2,111),.7,1), GOLD)
    for z in (24,136):
        add(it, box((14,-26.2,z),(67.8,2,2),.8,1), GOLD)
    bezel(it, (12,-25,80), 30, 7, 6)
    for side in (-1,1):
        add(it,tube([(12+side*x,-28,z) for x,z in ((18,98),(27,105),(32,115),(34,125),(33,131))],
                    [6,6,4,2,0],10),GOLD)
    front(it, [(0,-2),(24,-2),(25,4),(19,12),(11,16),(0,16)],(12,-25,80), jewel, 10)
    mark_start = len(it.parts)
    kit.horned_t(it, IVORY, .017, -.041, .0016, .078)
    for ob, _ in it.parts[mark_start:]:
        ob.data.transform(move(.012,0,0))
    for ob, _ in it.parts:
        ob.data.transform(turn("Z",-20))


FLAME = [(-2,-20),(-10,-18),(-16,-12),(-18,-5),(-17,3),(-13,10),(-12,4),
         (-9,1),(-6,7),(-5,15),(-8,23),(1,19),(8,12),(10,4),(13,6),
         (14,10),(18,1),(18,-7),(14,-14),(8,-18),(3,-20)]
HEART = [(-1,-17),(-6,-15),(-9,-9),(-8,-5),(-5,-7),(-2,-3),(0,6),
         (6,0),(9,-8),(7,-13),(3,-16)]
DROP = [(0,22),(-6,12),(-14,1),(-16,-6),(-14,-13),(-8,-19),(0,-21),
        (8,-19),(14,-13),(16,-6),(14,1),(6,12)]


def binder(it):
    """A card binder standing open: two boards on a spine, a page of four pockets on each with a card in
    every one, gold rings between them and one card on its way out."""
    cover = Paint("cover", "d4476a", "8a2147", "ef7390", sun=.04)
    spine = Paint("spine", "a42f55", "6b1738", "c04a6e", sun=.04)
    faces = [Paint("water", "2f86e6", "1a56b4", "62b4ff", sun=.04), Paint("fire", "f0652c", "b8351c", "ff9c4e", sun=.04),
             Paint("leaf", "3fae5a", "1f7544", "7ad873", sun=.04), Paint("star", "8a5ce0", "5230a4", "b48cff", sun=.04)]
    leaf = [(-9,-14),(-13,-5),(-12,5),(-5,13),(7,16),(12,8),(12,-2),(7,-11),(-1,-15)]
    marks = [[(x*.62, z*.62) for x, z in shape] for shape in (DROP, FLAME, [(x*.9, z*.8) for x, z in leaf], star(18, .5))]

    def card(pose, kind, size=1):
        add(it, prism(rounded(30*size, 44*size, 3.4, 2), -1.2, 1.2, .5, 1), IVORY, pose)
        add(it, prism(rounded(25*size, 38*size, 2.4, 2), -2, -.6, .4, 1), faces[kind], pose)
        outline(it, [(x*size, (z+1.5)*size) for x, z in marks[kind]], -3, -1.6, IVORY, .4, pose)

    add(it, box((0, 6, 62), (16, 6, 124), 2.4), spine)
    for side in (-1, 1):
        board = move(side*6, 4, 62) @ turn("Z", side*20) @ move(side*39, 0, 0)
        add(it, prism(rounded(80, 124, 7, 3), -3, 3, 1.2, 1), cover, board)
        add(it, prism(rounded(71, 114, 4, 2), -5.4, -2.4, .7, 1), IVORY, board)
        for column in (-1, 1):
            for row in (-1, 1):
                kind = (0 if row > 0 else 2)+(column > 0)
                kind = kind if side < 0 else 3-kind
                if side > 0 and column > 0 and row > 0:
                    # The one being taken out: higher, nearer and a little askew.
                    card(board @ move(18, -6.4, 40) @ turn("Y", 11), kind, 1.12)
                    continue
                card(board @ move(column*16.6, -6, row*26), kind)
    for z in (22, 62, 102):
        arc = [(15*cos(a), 2-15*sin(a), z) for a in (pi*k/8 for k in range(9))]
        add(it, tube(arc, [2.1]*9, 8), GOLD)


def team(it):
    """The team's sign: a plump paw on a round shield."""
    shield = Paint("shield", "f27a3c", "b8431f", "ffab5e", sun=.05, finish="Gem")
    paw = Paint("paw", "fff4dc", "e9c795", "ffffff", sun=.05)
    centre = move(0, 0, 60)
    front(it, [(44,-7),(58,-7),(60.5,-4.5),(60.5,3),(58,7),(53.5,8.4),(49,6.8),(47,3.4),(44,2)], (0,0,60), GOLD, 48)
    front(it, [(0,-5),(48,-5),(48,2),(44,4.4),(34,6.6),(18,8),(0,8.4)], (0,0,60), shield, 40)
    pad = smooth([(0,6),(-10,3),(-19,-7),(-24,-18),(-19,-27),(-9,-25),(0,-22),(9,-25),(19,-27),(24,-18),(19,-7),(10,3)], 3)
    pillow(it, pad, -10, -5, 6, paw, centre @ move(0,0,-1))
    for x, z, lean, size in ((-27,7,20,.86),(-10.5,23,7,1),(10.5,23,-7,1),(27,7,-20,.86)):
        toe = [(8.2*size*cos(a), 11.4*size*sin(a)) for a in (2*pi*k/20 for k in range(20))]
        pillow(it, toe, -9.4, -4, 5, paw, centre @ move(x,0,z) @ turn("Y", -lean))


def gear(it):
    blue = Paint("slate", "5b7fae", "34507a", "84abd7", sun=.04)
    deep = Paint("hub","355887","203358","5274a1")
    for x,y,z,r,paint in ((0,0,82,68,blue),(55,19,34,34,GOLD)):
        rim = []
        for i in range(8):
            for angle,f in ((-19,.76),(-13,.77),(-10,.94),(-7,1),(7,1),(10,.94),(13,.77),(19,.76)):
                a = radians(45*i+angle)
                rim.append((r*f*cos(a),r*f*sin(a)))
        add(it, prism(rim,-.2*r,.2*r,.052*r,2),paint,move(x,y,z))
        centre = (x,y-.2*r,z)
        bezel(it,centre,r*.58,r*.14,r*.085, deep if x else GOLD,24)
        front(it, [(0,-2),(.48*r,-2),(.46*r,.05*r),(.38*r,.15*r),(.24*r,.22*r),(0,.25*r)],
              centre, IVORY if x else SKY, 24)


def home(it):
    tile = Paint("tile","b2302c","761c24","e84b32",sun=.02)
    eave = Paint("eave","822328","541326","ae2825",sun=.02)
    bush = Paint("bush","399447","185c3c","8eda43",sun=.02)
    glow = Paint("light","ffe249","ff931a","fff990",finish="Gem",ao=.1)
    add(it,lathe([(0,0),(64,0),(79,6),(81,10),(77,15),(60,20),(0,20)],32),GRASS)
    add(it,prism([(-49,13),(49,13),(49,85),(0,134),(-49,85)],-39,39,4),IVORY)
    roof = [(-69,82),(-4,147),(4,147),(69,82),(61,73),(0,133),(-61,73)]
    outline(it,roof,-51,51,eave,3)
    for side in (-1,1):
        for i in range(3):
            at = move(side*(12+21*i),0,138-21*i) @ turn("Y",side*45)
            add(it,box((0,0,0),(38,105+2*i,15),6,2),tile,at)
    add(it,box((0,0,145),(17,110,16),7,2),tile)
    add(it,box((36,16,122),(21,24,47),3),LEATHER)
    add(it,box((36,16,144),(27,30,11),3),tile)
    # Round oak door with inset boards, brass handle and stone doorstep.
    front(it,[(0,-4),(28,-4),(28,4),(26,6),(0,6)],(0,-39,45), LEATHER)
    bezel(it,(0,-44,45),30,5,3,Paint("arch","ca8547","8a4827","efa767"))
    for x in (-14,-5,5,14):
        add(it,box((x,-45,45),(1.4,1.6,39 if abs(x)>10 else 47),.5,1),Paint("seam","562c22"))
    add(it,sphere((15,-47,45),(5,5,5),(10,6)),GOLD)
    add(it,box((0,-51,19),(41,22,9),4),IVORY)
    bezel(it,(0,-39,99),18,4,4,LEATHER)
    add(it,sphere((0,-39,99),(15,6,15),(16,8)),glow)
    for size in ((30,3,3),(3,4,30)):
        add(it,box((0,-45,99),size,1,1),GOLD)
    for side in (-1,1):
        for x,y,r in ((47,-38,16),(57,-20,15),(37,-50,11)):
            add(it,sphere((x*side,y,23),(r,r,r*1.23),(9,5)),bush)


def knoll(it):
    earth = Paint("earth","9e734f","704f38","c49868",scale=.35,mottle=.13,sun=.03)
    stone = Paint("stone","cba27c","906752","f1d39b",scale=.4)
    blade = Paint("blade","488621","346319","73ad20",sun=.03)
    pink = Paint("pink","f56bad","ab345f","ff72b1")
    white = Paint("white","f7f5e6","ffce88","fffdf4")
    yellow = Paint("yellow","ffd640","f28111","ffda38")
    add(it,lathe([(0,-160),(396,-160),(450,-149),(478,-120),(484,-80),(467,-51),(0,-41)],48),earth)
    # The crown stays planar through r=366. Only the overhanging lip ripples.
    turf = lathe([(0,0),(366,0),(435,-17),(479,-43),(500,-61),(493,-78),
                  (472,-87),(450,-69),(0,-56)],64)
    for v in turf.verts:
        a = Vector((v.co.x,v.co.y)).angle_signed(Vector((1,0)),0)
        v.co.z += max(0,min(1,(-v.co.z-43)/35))*(17*cos(12*a)+7*sin(5*a))
    add(it,turf,GRASS)
    for i in range(9):
        r = (19,27,16,24)[i%4]
        add(it,sphere((475,0,-112),(16,r,r*.68),(8,4)),stone,turn("Z",i*40+5))
    for i,colour in enumerate((pink,white,yellow,white,pink,yellow)):
        at = turn("Z",i*60-16) @ move(456,0,-32) @ turn("Y",38)
        # Five lobes on one corolla, tilted outwards to face the player.
        petals = lathe([(0,-12),(19,-5),(26,5),(20,11),(0,7)],20,
                       lambda r,z,a: r*(1+.25*cos(5*a)))
        add(it,petals,colour,at)
        add(it,sphere((0,0,11),(10,10,7),(8,4)),pink if colour is yellow else yellow,at)
        tuft = turn("Z",i*60+12) @ move(463,0,-38) @ turn("Y",39)
        for j in (-1,0,1):
            add(it,tube([(0,j*8,-5),(1,j*14,13),(5,j*33,32 if j else 48)],
                        [11,12,0],5),blade,tuft)


ENAMEL = {
    "badge-first": ("2f9e4f","14592f","4cc06a"),
    "badge-tide": ("2f7fe0","163f8f","439dfa"),
    "badge-ember": ("e2502a","8a2412","f57431"),
    "badge-gale": ("f2b92c","a86a12","ffce47"),
    "badge-star": ("7a4fd8","3a2080","9268ec"),
}


def smooth(points, steps=4, closed=True):
    """Catmull-Rom through the points, optionally ending at the last point."""
    result = []
    n = len(points)
    padded = [points[-1] if closed else points[0]] + points + (points[:2] if closed else points[-1:])
    for i in range(n if closed else n-1):
        p0, p1, p2, p3 = padded[i:i+4]
        for j in range(steps):
            t = j/steps
            result.append(tuple(.5*((2*b) + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3)
                                for a, b, c, d in zip(p0, p1, p2, p3)))
    if not closed:
        result.append(points[-1])
    return result


def grown(points, by):
    """The closed counter-clockwise outline moved `by` outwards, its corners mitred."""
    result = []
    n = len(points)
    for i, p in enumerate(points):
        before = (Vector(p)-Vector(points[i-1])).normalized()
        after = (Vector(points[(i+1) % n])-Vector(p)).normalized()
        out = Vector((before.y+after.y, -before.x-after.x))
        out = out.normalized() if out.length > 1e-6 else Vector((after.y, -after.x))
        reach = by/max(.55, out.dot(Vector((after.y, -after.x))))
        result.append((p[0]+out.x*reach, p[1]+out.y*reach))
    return result


def loops(it, rows, paint, closed_ring, pose):
    """A solid from rows of the same outline, [(points, y), ...]: a ring that closes on itself, or a
    body with a cap at both ends."""
    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, z)) for x, z in points] for points, y in rows]
    n = len(rings[0])
    pairs = list(itertools.pairwise(rings))
    if closed_ring:
        pairs.append((rings[-1], rings[0]))
    for first, second in pairs:
        for i in range(n):
            bm.faces.new((first[i-1], first[i], second[i], second[i-1]))
    if not closed_ring:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    add(it, bm, paint, pose)


def pillow(it, points, y, back, rise, paint, pose, steps=(1, .93, .72, .42, .14)):
    """A domed plate: the outline at y, swelling `rise` towards the front at its middle."""
    mid = Vector((sum(p[0] for p in points)/len(points), sum(p[1] for p in points)/len(points)))
    rows = [(points, back), (points, y)]
    for k in steps[1:]:
        rows.append(([tuple(mid+(Vector(p)-mid)*k) for p in points], y-rise*(1-k*k)))
    loops(it, rows, paint, False, pose)


def setting(it, points, enamel, pose):
    """What every badge is made on: one gold rim that follows the outline without a seam, two round beads
    side by side with a groove between them, and a domed enamel face."""
    mid = Vector((sum(p[0] for p in points)/len(points), sum(p[1] for p in points)/len(points)))
    # The inner rows are drawn in from the outline towards its middle, so they follow every corner.
    drawn = lambda k: [tuple(mid+(Vector(p)-mid)*k) for p in points]
    if it.id == "badge-tide":
        # Keep the extra samples on the scallops. The enamel ends under the lip
        # so it only needs every other point and a few rings for its dome.
        loops(it, [(drawn(.765), 2.2), (grown(points, .8), 3.2), (grown(points, 1.2), -3.2),
                   (points, -5.5), (drawn(.955), -6.4), (drawn(.91), -6.1), (drawn(.865), -4.8),
                   (drawn(.825), -5.7), (drawn(.77), -4.8)], GOLD, True, pose)
        pillow(it, drawn(.84)[::2], -1.4, 2, 2.8, enamel, pose, (1, .84, .55, .24))
        return
    loops(it, [(drawn(.765), 2.2), (grown(points, .2), 3.2), (grown(points, 1.2), 2), (grown(points, 1.2), -3.2),
               (points, -5.5), (drawn(.955), -6.4), (drawn(.91), -6.1), (drawn(.872), -4.8), (drawn(.852), -4.9),
               (drawn(.825), -5.7), (drawn(.79), -5.2), (drawn(.77), -3.8), (drawn(.765), -2.2)], GOLD, True, pose)
    pillow(it, drawn(.80), -1.4, 2, 2.8, enamel, pose, (1, .94, .82, .62, .38, .14))


def cut_stone(it, r, paint, pose):
    """Eight crown kites with star and upper girdle triangles, over a buried pavilion."""
    bm = bmesh.new()

    def ring(n, radius, height, phase=0):
        return [bm.verts.new((r*radius*cos(a), r*radius*sin(a), r*height))
                for a in (phase + i*2*pi/n for i in range(n))]

    tip = bm.verts.new((0, 0, -.56*r))
    base = ring(16, 1, 0)
    girdle = ring(16, 1, .10)
    table = ring(8, .5, .68)
    # Project each shoulder onto the slope from table to girdle for planar kites.
    shoulders = ring(8, .80, .10 + (.68-.10)*(1-.80*cos(pi/8))/(1-.5), pi/8)
    for i in range(16):
        bm.faces.new((tip, base[i], base[i-1]))
        bm.faces.new((base[i-1], base[i], girdle[i], girdle[i-1]))
    for i in range(8):
        j = 2*i
        bm.faces.new((table[i], shoulders[i-1], girdle[j], shoulders[i]))
        bm.faces.new((table[i-1], shoulders[i-1], table[i]))
        bm.faces.new((shoulders[i-1], girdle[j-2], girdle[j-1]))
        bm.faces.new((shoulders[i-1], girdle[j-1], girdle[j]))
    bmesh.ops.triangulate(bm, faces=[bm.faces.new(table)])
    add(it, bm, paint, pose)


def jewel(it, x, z, r, paint, pose):
    """A small stone in a gold collar, sunk in the rim."""
    collar = pose @ move(x, -5.2, z) @ turn("X", 90)
    add(it, lathe([(0,-3),(r+1.5,-3),(r+1.7,.4),(r+1,1.7),(0,1.45)], 18), GOLD, collar)
    cut_stone(it, r, paint, collar @ move(0, 0, 1.57))


def tide_wave(it, pose):
    """Two tangent-continuous edges winding into one tip, with foam between them."""
    def curve(start, *segments):
        points = [Vector(start)]
        for count, b, c, d in segments:
            a, b, c, d = points[-1], Vector(b), Vector(c), Vector(d)
            for i in range(1, count+1):
                t = i/count
                points.append(a*(1-t)**3 + b*(3*t*(1-t)**2) + c*(3*t*t*(1-t)) + d*t**3)
        return points

    tip = (9.8, 2.3)
    outer = curve((-17.2,-8.4), (16, (-10,-3.7), (-11,14.8), (4,14.8)),
                  (10, (11.4,14.8), (16.6,9.6), (16.6,3)),
                  (8, (16.6,-1.4), (13.6,-4.9), (9.4,-4.9)),
                  (7, (6.6,-4.9), (4.7,-2.7), (4.7,0)),
                  (6, (4.7,2.8), (7.8,4.1), tip))
    inner = curve((-2.7,-2), (16, (-2.7,3.6), (.3,7.6), (5,7.6)),
                  (10, (8.6,7.6), (11.7,5.5), (11.7,2.3)),
                  (8, (11.7,.5), (10.6,-.8), (9.2,-.8)),
                  (7, (8.3,-.8), (7.7,-.1), (7.7,.7)),
                  (6, (7.7,1.6), (8.6,2.2), tip))
    base = curve(inner[0], (13, (-2.7,-10.6), (8.1,-13.2), (16.7,-9.3)),
                 (16, (10.8,-19.7), (-10.2,-19.8), outer[0]))
    wave = outer + inner[-2::-1] + base[1:-1]
    loops(it, [(wave, -2), (wave, -7)], GOLD, False, pose)

    # Follow the same spiral on both sides of the stripe, tapering at both ends.
    left, right = [], []
    end = len(outer)-5
    for i in range(end+1):
        a, b = outer[i], inner[i]
        width = .22 * sin(pi*i/end)**.6
        left.append(a.lerp(b, .42-width))
        right.append(a.lerp(b, .42+width))
    foam = left + right[-2:0:-1]
    loops(it, [(foam, -6.5), (foam, -8.2)], PEARL, False, pose)


def badge(it):
    """Five badges, one family: the same gold rim and domed enamel, each with an outline and an emblem
    of its own, told apart by the shape alone."""
    centre = move(0, 0, 34)
    enamel = Paint("enamel", *ENAMEL[it.id], mottle=.05, sun=.05, finish="Gem")
    if it.id == "badge-first":      # a seed about to open; a sprout of two leaves
        shape = smooth([(0,32.5),(-10,24),(-21,13),(-26,-1),(-22,-17),(-11,-28),(0,-31.5),
                        (11,-28),(22,-17),(26,-1),(21,13),(10,24)], 5)
        setting(it, shape, enamel, centre)
        leaf_paint = Paint("leaf", "a8e04a", "4fa02c", "e2ff8e", finish="Gem", sun=.1)
        add(it, tube([(0,-6,21),(-1,-7.5,26),(0,-8.5,33),(0,-8,37)], [3,2.5,2,1.4], 10), GOLD)
        for side, size in ((-1, 1.0), (1, .84)):
            leaf = [(0,0),(5,1.5),(12,5),(17.5,11),(19.5,18),(13,18.4),(6,15),(1.4,8.5)]
            leaf = [(x*side*size, z*size) for x, z in smooth(leaf, 3)]
            if side < 0:
                leaf.reverse()
            pose = centre @ move(0, 0, 0 if side < 0 else -3)
            pillow(it, leaf, -7, -3, 2.6, GOLD, pose)
            mid = (9.6*side*size, 10*size)
            inner = [(mid[0]+(x-mid[0])*.74, mid[1]+(z-mid[1])*.74) for x, z in leaf]
            pillow(it, inner, -9.4, -7, 1.8, leaf_paint, pose)
        # The earth it grows from, with three seeds.
        mound = smooth([(0,-9.5),(-8,-11),(-15,-15.4),(-12,-19.6),(0,-21.4),(12,-19.6),(15,-15.4),(8,-11)], 3)
        pillow(it, mound, -5.6, -2.5, 2, GOLD, centre)
        for x, z in ((-8.4,-16), (0,-17), (8.4,-16)):
            cut_stone(it, 2.7, CUT, move(x, -7.6, 34+z) @ turn("X", 90))
        jewel(it, 0, 29.5, 2.9, CUT, centre)
    elif it.id == "badge-tide":     # a scalloped shell; a curling wave
        shape = [((28.6+2.6*cos(8*a))*cos(a), (28.6+2.6*cos(8*a))*sin(a)) for a in (2*pi*k/112 for k in range(112))]
        setting(it, shape, enamel, centre)
        tide_wave(it, centre)
        for x, z, r in ((-12, 13, 3.1), (-4.6, 17.2, 2.1)):
            front(it, [(0,-2.7),(.78*r,-1.9),(r,0),(.87*r,1.3),(.5*r,2.2),(0,2.55)],
                  (x,-4.3,34+z), PEARL, 18)
        for k in (1, 3, 5, 7):
            jewel(it, 29.4*cos(pi/2+k*pi/4), 29.4*sin(pi/2+k*pi/4), 2.1, CUT, centre)
    elif it.id == "badge-ember":    # a plump diamond; a flame in a flame
        shape = smooth([(0,33),(-8,25.5),(-24,9),(-31,0),(-24,-9),(-8,-25.5),(0,-33),(8,-25.5),(24,-9),(31,0),(24,9),(8,25.5)], 5)
        setting(it, shape, enamel, centre)
        flame = smooth([(1,21),(-3,13),(-10,7),(-14,-1),(-13,-10),(-7,-16.5),(1,-18),(9,-16),(14,-9),(14.4,-1),(11,6),(8.6,2.6),(6,11)], 4)
        pillow(it, flame, -7, -3, 1.8, GOLD, centre, (1, .9))
        glow = Paint("glow", "ff9a2e", "e24a17", "ffe27a", finish="Gem", sun=.1)
        pillow(it, [(x*.74+.2, z*.76-3) for x, z in flame], -9.2, -7, 1.6, glow, centre, (1, .85, .5))
        pillow(it, [(x*.36+.4, z*.4-7.6) for x, z in flame], -11.4, -9.4, 1, IVORY, centre, (1, .8))
        for x, z in ((0,30.6),(-28.6,0),(28.6,0),(0,-30.6)):
            jewel(it, x, z, 2.8, CUT, centre)
    elif it.id == "badge-gale":     # six corners; a bolt on two curls of wind
        shape = [q for k in range(6) for q in
                 ((32.9*cos(a+d)-abs(d)*7*cos(a), 32.9*sin(a+d)-abs(d)*7*sin(a)) for a in (pi/2+k*pi/3,) for d in (-.13, -.05, .05, .13))]
        setting(it, shape, enamel, centre)
        wind = Paint("wind", "fff4cd", "ffe6a0", "fffffa", sun=.1, finish="Gem")
        curl = smooth([(5,1,1.4),(-6,.4,2.2),(-13,1,2.6),(-18,3,2.6),(-20.4,7,2.5),
                       (-19,11.4,2.2),(-15,13,1.9),(-11.6,11,1.5),(-11.4,8,.8)], 3, closed=False)
        for sign in (-1, 1):
            add(it, tube([(x*sign,-6.4,34+z*sign) for x, z, r in curl], [r for x, z, r in curl], 10), wind)
        bolt = [(3,22),(-13,-3.4),(-3.6,-3.4),(-9,-22),(13.6,5.6),(4,5.6),(14,18.6)]
        pillow(it, bolt, -9, -3.6, 1, GOLD, centre, (1, .93))
        pillow(it, [(x*.71+.2, z*.75+.1) for x, z in bolt], -11.1, -8.3, 1, IVORY, centre, (1, .8))
        for k in range(3):
            a = pi/2+k*2*pi/3
            jewel(it, 29*cos(a), 29*sin(a), 2.8, CUT, centre)
    else:                           # a plump star; a cut gem at its heart
        shape = smooth(star(35.5, .66), 7)
        setting(it, [(x, z-1.5) for x, z in shape], enamel, centre)
        for k in range(5):
            a = pi/2+k*2*pi/5
            ray = [(-1.9,9),(1.9,9),(2.7,17),(0,22.4),(-2.7,17)]
            pillow(it, ray, -5.6, -2.5, 1.4, GOLD, centre @ move(0,0,-1.5) @ turn("Y", -k*72), (1, .7))
        front(it, [(0,-3),(11.6,-3),(12,1),(10.4,2.6),(0,2.4)], (0,-5,32.5), GOLD, 20)
        gem = Paint("heart", "c79bff", "6d34d6", "fff0ff", finish="Gem", facets=.5, sun=.18, smooth=False)
        front(it, [(0,0),(9,0),(9.2,1.6),(6,5),(0,5.8)], (0,-7,32.5), gem, 10)
        for k in range(5):
            a = pi/2+k*2*pi/5
            jewel(it, 30.4*cos(a), 30.4*sin(a)-1.5, 2.2, CUT, centre)

    # Item.join applies angle smoothing to the whole mesh, including the shallow
    # edges of the crown. Restore flat facets just for this badge's brilliants.
    join = it.join

    def join_badge():
        body = join()
        cut = next(i for i, mat in enumerate(body.data.materials) if it.paints[mat.name] is CUT)
        for face in body.data.polygons:
            if face.material_index == cut:
                face.use_smooth = False
        return body

    it.join = join_badge


BUILDERS = {"pack":pack,"map":map_icon,"dex":dex,"binder":binder,"gear":gear,"home":home,"team":team,
            "knoll":knoll, **dict.fromkeys(ENAMEL,badge)}


def check_parts(it):
    """Every solid must be closed, wound outwards and intersect the connected assembly."""
    trees = []
    for ob,_ in it.parts:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        if not all(e.is_manifold and e.is_contiguous for e in bm.edges) or bm.calc_volume(signed=True) <= 0:
            print("BAD NORMALS", ob.name)
        trees.append(BVHTree.FromBMesh(bm))
        bm.free()
    pending = set(range(1,len(trees)))
    stack = [0]
    while stack:
        tree = trees[stack.pop()]
        for i in pending.copy():
            if tree.overlap(trees[i]):
                pending.remove(i)
                stack.append(i)
    if pending:
        print("DETACHED", [it.parts[i][0].name for i in pending])


def preview(body, folder):
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("Skylight")
    background = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    background.inputs["Color"].default_value = (.72,.79,.9,1)
    background.inputs["Strength"].default_value = .82
    scene.view_settings.view_transform = "Standard"
    scene.render.resolution_x = scene.render.resolution_y = 320
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 6
    scene.cycles.use_denoising = True
    scene.render.image_settings.file_format = "PNG"
    camera = bpy.data.cameras.new("Icon view")
    camera.type = "ORTHO"
    camera.clip_start = .001
    camera.ortho_scale = max(body.dimensions)*1.23
    scene.camera = bpy.data.objects.new("Camera",camera)
    scene.collection.objects.link(scene.camera)
    for direction,power in [((-4,-5,7),1.8),((4,2,4),1.45)]:
        sun = bpy.data.lights.new("Sun","SUN")
        sun.energy = power
        sun.angle = .35
        light = bpy.data.objects.new("Light",sun)
        scene.collection.objects.link(light)
        light.rotation_euler = Vector(direction).to_track_quat("Z","Y").to_euler()
    target = sum((Vector(c) for c in body.bound_box),Vector())/8
    for angle,label in ((0,"front"),(25,"turn")):
        direction = turn("Z",angle) @ turn("X",-17) @ Vector((0,-2,0))
        scene.camera.location = target+direction
        scene.camera.rotation_euler = direction.to_track_quat("Z","Y").to_euler()
        scene.render.filepath = os.path.join(folder,f"{body.name}-{label}.png")
        bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out",required=True)
    parser.add_argument("--blend-dir",required=True)
    parser.add_argument("--only")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    folder = os.path.abspath(args.blend_dir)
    for name in args.only.split(",") if args.only else BUILDERS:
        kit.clean_scene()
        it = kit.Item(name)
        BUILDERS[name](it)
        check_parts(it)
        body = it.join()
        low, high = (Vector(body.bound_box[i]) for i in (0,6))
        if name != "knoll":
            body.data.transform(move(-(low.x+high.x)/2,-(low.y+high.y)/2,-low.z))
        tris = sum(len(p.vertices)-2 for p in body.data.polygons)
        kit.bake(body,it.paints,name,512,folder)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(folder,name+".blend"))
        kit.export(body,os.path.join(args.out,name+".glb"))
        print("ICON",name,tris,tuple(round(d*1000,2) for d in body.dimensions),flush=True)
        preview(body,folder)


if __name__ == "__main__":
    main()
