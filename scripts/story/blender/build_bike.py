"""Builds the tamer's kid's bike in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup -P scripts/story/blender/build_bike.py -- \
      --out assets/story/tamer --blend-dir <scratch folder>
The finished scene is also saved as <blend-dir>/bike.blend so an asset check can read it.

The bike stands on z = 0, facing +Y in Blender (-Z, Godot's forward, in the game), with its origin
under the tamer's feet. It is six objects, so the game can turn the moving parts on their own:
- Frame: frame, fork, handlebar, saddle, basket, bell and mudguards (never moves on the bike).
- WheelFront and WheelBack: each with its origin on its axle; turned about X by the game.
- Crank: crank arms and the chainring, origin on the bottom bracket; turned about X by the game.
- PedalL and PedalR: children of Crank, origins on the pedal axles; turned back by the game so
  they stay level.
A wheel turned by +a about X rolls backwards: the game turns wheels and crank by minus the angle.
Every object has one material whose colour comes from vertex colours (one draw call each, made
by scripts/story/piece_import.gd at import). No textures.

The measures below are also read by build_tamer.py (the ride moves put the tamer's feet on the
pedals and hands on the grips) and copied in scripts/story/bike.gd (WHEEL_RADIUS, WHEEL_TURNS_PER_CRANK,
IDLE_CRANK): change them together (tests/story/test_moves_bike.gd fails if the wheels or pedals drift). The crank angle a puts the right pedal at
BB + CRANK * (0, cos a, -sin a): a = 0 is the right arm pointing forward, and pedalling forward
makes a grow.
"""

import argparse
import itertools
import math
import os
import sys

import bpy
from mathutils import Vector

WHEEL_RADIUS = 0.25
REAR_Y = -0.42
FRONT_Y = 0.43
## Bottom bracket: where the crank turns.
BB = (0.0, -0.05, 0.27)
CRANK = 0.12
## Pedal middle, out from the bike's middle (the tamer's HIP_X, so its legs stay straight up and down).
PEDAL_X = 0.11
## Wheel turns for each turn of the crank (the gearing).
WHEEL_TURNS_PER_CRANK = 2.4
## The saddle's top, and the middle of each grip.
SEAT = (0.0, -0.24, 0.7)
GRIP = (0.22, 0.18, 0.9)
## The crank angle (degrees) a stopped rider sets: right pedal forward and up, ready to push off.
IDLE_CRANK = -30.0

def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", required=True)
    return p.parse_args(argv)


def vertex_colour_material() -> bpy.types.Material:
    """One material for every part: its base colour is the mesh's vertex colour."""
    mat = bpy.data.materials.get("Bike")
    if mat is not None:
        return mat
    mat = bpy.data.materials.new("Bike")
    mat.use_backface_culling = True
    nodes = mat.node_tree.nodes
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.6
    attr = nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mat.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# Linear paint swatches. Lighter enamel picks out the lugs and mudguard piping.
TEAL = (.015, .40, .36)
MINT = (.055, .63, .51)
DEEP = (.012, .16, .19)
TYRE = (.092, .084, .090)
STEEL = (.49, .61, .67)
SLATE = (.105, .15, .21)
CREAM = (.97, .84, .59)
RED = (.79, .047, .043)
BRASS = (.97, .51, .075)
HIDE = (.32, .094, .045)
WICKER = (.75, .395, .114)
DARK = (.12, .039, .026)


def tint(rgb, gain):
    return tuple(c * gain for c in rgb)


class Mesh:
    """Loft closed sections directly into one mesh per game pivot."""

    def __init__(self):
        self.points = []
        self.faces = []
        self.paint = []
        self.shade = []
        self.sharp = set()

    def loft(self, rows, colour, shade=None, loop=False, *, caps=(True, True),
             rims=(), seams=(), tips=(None, None)):
        """Keep normals continuous across paint bands. Split only at physical edges.

        Rims follow a ring, seams run along the loft. A tip closes a rounded end
        with a single shared pole so even its centre gets a smooth normal.
        """
        n = len(rows[0])
        start = len(self.points)
        faces = []
        for i, row in enumerate(rows):
            self.points.extend(map(Vector, row))
            self.shade.extend([shade[i] if shade else 1.] * n)
            if i == len(rows) - 1 and not loop:
                break
            for j in range(n):
                a = start + i * n
                b = start + (i + 1) % len(rows) * n
                k = (j + 1) % n
                faces.append((a+j, a+k, b+k, b+j))
                self.paint.append(colour(i, j) if callable(colour) else colour)
        for j in seams:
            for a in range(start+j, len(self.points)-n, n):
                self.sharp.add((a, a+n))
        if not loop:
            last = len(rows)-1
            for i, cap, tip in zip((0, last), caps, tips):
                end = start + i*n
                if tip is not None:
                    pole = len(self.points)
                    self.points.append(Vector(tip))
                    self.shade.append(self.shade[end])
                    for j in range(n):
                        a, b = end+j, end+(j+1)%n
                        faces.append((a, b, pole) if i else (b, a, pole))
                        self.paint.append(colour(i, j) if callable(colour) else colour)
                elif cap:
                    rims = (*rims, i)
                    face = tuple(range(end, end+n))
                    faces.append(face if i else face[::-1])
                    self.paint.append(colour(max(0, i-1), 0) if callable(colour) else colour)
        for i in rims:
            a = start + i*n
            self.sharp.update((a+j, a+j+1) for j in range(n-1))
            self.sharp.add((a, a+n-1))
        # Mirrored parts and hollow profiles can wind either way. Choose outward
        # winding per shell, using a nearby origin for the tiny ferrules.
        p = self.points
        origin = p[start]
        volume = sum((p[f[0]]-origin).dot((p[b]-origin).cross(p[c]-origin))
                     for f in faces for b, c in itertools.pairwise(f[1:]))
        self.faces.extend(f if volume > 0 else f[::-1] for f in faces)

    def tube(self, path, radii, colour, sides=12, shade=None, *, caps=(True, True), rims=()):
        """Parallel transport the section around bends without twisting the paint."""
        path = list(map(Vector, path))
        rows = []
        tip = None
        for i, centre in enumerate(path):
            axis = (path[min(i+1, len(path)-1)]-path[max(i-1, 0)]).normalized()
            if i == 0:
                u = Vector((1, 0, 0) if abs(axis.x) < .9 else (0, 1, 0))
            u = (u-axis*u.dot(axis)).normalized()
            v = axis.cross(u)
            r = radii[i] if isinstance(radii, (tuple, list)) else radii
            if r == 0:
                tip = centre
                break
            rows.append([centre + r*(u*math.cos(a) + v*math.sin(a)) for a in angles(sides)])
        self.loft(rows, colour, shade, caps=caps, rims=rims, tips=(None, tip))

    def rod(self, a, b, radius, colour, sides=8, *, caps=(True, True)):
        self.tube([a, b], radius, colour, sides, caps=caps)

    def turn(self, centre, axis, profile, colour, sides=10, *, caps=(True, True), rims=()):
        self.tube([Vector(centre) + Vector(axis)*d for d, r in profile],
                  [r for d, r in profile], colour, sides, caps=caps, rims=rims)

    def object(self, name, location=(0, 0, 0), normals=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.points, [], self.faces, shade_flat=False)
        for edge in me.edges:
            if edge.key in self.sharp:
                edge.use_edge_sharp = True
        me.update()
        if normals:
            # Zero tells Blender to keep the smooth or split normal at that corner.
            me.normals_split_custom_set([normals.get(loop.vertex_index, (0,0,0))
                                         for loop in me.loops])
        uv = me.uv_layers.new()
        attr = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        for face in me.polygons:
            axis = max(range(3), key=lambda k: abs(face.normal[k]))
            for idx in face.loop_indices:
                vi = me.loops[idx].vertex_index
                p = self.points[vi]
                # Soft warm light above, cooler bounce below. The joint darkening
                # is painted along the tube, so it stays put as the pedals move.
                nz = me.corner_normals[idx].vector.z
                wash = .93 + .14*nz + .035*math.sin(29*p.y+19*p.z) + .02*math.cos(56*p.x-43*p.z)
                rgb = tint(self.paint[face.index], self.shade[vi]*wash)
                attr.data[idx].color = (*(min(1., c) for c in rgb), 1.)
                uv.data[idx].uv = tuple(.5 + .65*p[k] for k in range(3) if k != axis)
        me.materials.append(vertex_colour_material())
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        ob.location = location
        return ob


def angles(n):
    return [math.tau*i/n for i in range(n)]


def bands(*colours):
    return lambda i, j: colours[i]


def oval_box(x, y, r):
    """A rounded rectangle with half widths x and y."""
    return [(sx*(x-r) + r*math.cos(a+k*math.pi/4), sy*(y-r) + r*math.sin(a+k*math.pi/4))
            for (sx, sy), a in zip([(1,1), (-1,1), (-1,-1), (1,-1)], angles(4))
            for k in range(3)]


def chassis(m):
    # Low swooping step-through with a cream scallop in the down tube.
    m.tube([BB, (0,-.12,.42), (0,-.193,.575), (0,-.21,.61)],
           [.025,.020,.022,.023], TEAL, shade=[.63,1,.85,.65], caps=(False,False))
    m.tube([BB, (0,.044,.305), (0,.133,.358), (0,.204,.419), (0,.224,.44),
            (0,.235,.453), (0,.31,.566)], [.028,.026,.027,.028,.028,.028,.03],
           bands(TEAL,TEAL,CREAM,TEAL,CREAM,MINT), shade=[.6,1,1,1,1,1,.65], caps=(False,True))
    m.tube([(0,-.18,.548), (0,-.091,.53), (0,-.027,.526), (0,.037,.532),
            (0,.10,.548), (0,.16,.573), (0,.24,.62), (0,.305,.665)],
           [.022,.018,.017,.017,.0175,.018,.019,.022],
           MINT, 14, shade=[.55,1,1,1,1,1,1,.65], caps=(True,False))
    m.turn((0,.313,.534), (0,-.12,1),
           [(0,.032),(.01,.037),(.027,.037),(.032,.03),(.166,.03),(.172,.036),(.19,.035)],
           bands(DEEP,BRASS,TEAL,TEAL,MINT,CREAM), 12, rims=(2,3,4,5))
    m.turn((0,.329,.623), (0,1,.12), [(0,.022),(.009,.022),(.012,.017),(.015,.011)],
           bands(BRASS,CREAM,RED), 12)
    m.turn((0,-.203,.593), (0,-.445,1), [(0,.025),(.006,.028),(.021,.028),(.023,.02),(.06,.017)],
           bands(DEEP,BRASS,DEEP,STEEL), 12, rims=(2,3))
    m.rod((-.038,*BB[1:]), (.038,*BB[1:]), .033, DEEP, 12)
    # Crown, stays and axle sockets.
    m.turn((0,.315,.536), (1,0,0), [(-.056,.014),(-.046,.023),(.046,.023),(.056,.014)],
           bands(MINT,TEAL,MINT), 12)
    for s in (-1,1):
        m.tube([(.04*s,.315,.535), (.05*s,.33,.47), (.051*s,.365,.342),
                (.051*s,.392,.284), (.051*s,FRONT_Y,.25)],
               [.019,.017,.014,.013,.012], bands(MINT,TEAL,TEAL,DEEP), shade=[.58,1,1,1,.72])
        m.tube([(.014*s,-.198,.584), (.044*s,-.267,.48), (.049*s,REAR_Y,.25)],
               [.013,.011,.009], TEAL, 9, shade=[.65,1,.72], caps=(True,False))
        m.tube([(.021*s,-.05,.269), (.039*s,-.19,.25), (.049*s,REAR_Y,.25)],
               [.013,.011,.01], DEEP, 9, caps=(False,False))
        for y in (FRONT_Y,REAR_Y):
            m.turn((0,y,.25), (s,0,0), [(.039,.019),(.058,.021),(.063,.016),(.066,.01)],
                   bands(DEEP,STEEL,BRASS), 8)


def handlebar(m):
    m.tube([(0,.292,.71), (0,.285,.771), (0,.304,.803), (0,.317,.807)],
           [.019,.015,.018,.02], STEEL)
    half = [(.09,.31,.802),(.109,.307,.804),(.122,.3,.81),(.143,.272,.834),
            (.153,.234,.87),(.176,.212,.892),(.185,.181,.9)]
    m.tube([(-x,y,z) for x,y,z in reversed(half)] + half, .0125, STEEL, 14, caps=(False,False))
    m.rod((-.023,.31,.802),(.023,.31,.802),.021,DEEP,10)
    for s in (-1,1):
        m.turn((0,*GRIP[1:]), (s,0,0),
               [(.17,.018),(.175,.022),(.183,.022),(.187,.018),(.202,.019),(.206,.017),
                (.221,.019),(.225,.017),(.24,.019),(.244,.017),(.254,.018),(.258,.022),
                (.263,.020),(.267,.015),(.2693,.008),(.27,0)],
               bands(RED,RED,RED,RED,HIDE,RED,HIDE,RED,HIDE,RED,RED,RED,RED,RED,RED), 12)
        m.tube([(.154*s,.232,.87),(.166*s,.237,.881),(.196*s,.245,.884),
                (.235*s,.232,.879),(.241*s,.23,.879)],
               [.012,.011,.005,.006,.004], bands(DEEP,SLATE,STEEL,STEEL), 6)
    m.turn((.135,.267,.835), (0,0,1),
           [(0,.013),(.022,.012),(.024,.029),(.03,.03),(.044,.025),(.052,.014),(.054,0)],
           bands(SLATE,SLATE,BRASS,BRASS,BRASS,CREAM),18, rims=(1,2))
    # Lamp nestles between crown and basket.
    m.turn((0,.37,.61), (0,1,0),
           [(0,.014),(.019,.037),(.046,.043),(.054,.043),(.06,.036),(.068,.024),(.07,0)],
           bands(DEEP,TEAL,BRASS,BRASS,CREAM,(1,.96,.79)),20, rims=(2,4))
    m.rod((0,.32,.56),(0,.399,.584),.011,SLATE)


def saddle(m):
    rows = []
    for y, width, depth in [(-.111,.025,.011),(-.1,.066,.022),(-.067,.084,.027),
                            (-.025,.078,.026),(0,.064,.027),(.04,.043,.022),
                            (.074,.032,.019),(.116,.029,.017),(.128,.015,.009)]:
        rows.append([(width*math.cos(a),SEAT[1]+y, SEAT[2]-.027 + depth*math.sin(a))
                     for a in angles(12)])
    m.loft(rows, lambda i,j: HIDE if j < 6 else (tint(BRASS,.8) if j in (6,11) else DARK),
           [.79,.95,1.12,1.06,1,.9,.98,1,.9],
           tips=((0,SEAT[1]-.114,SEAT[2]-.027), (0,SEAT[1]+.132,SEAT[2]-.027)))
    m.tube([(0,-.17,.667),(0,-.227,.632),(0,-.297,.599)], [.01,.016,.011],SLATE,8)
    m.rod((-.047,-.297,.6),(.047,-.297,.6),.01,SLATE)
    for s in (-1,1):
        m.tube([(.042*s-.015*s*math.cos(a),-.297+.015*math.sin(a),.601+.053*i/14)
                for i,a in enumerate(angles(7)*2+[0])], .0048, STEEL, 4)


def basket(m):
    # Alternate the reeds inside and outside the stakes. A continuous return
    # folds over the lip, down the inner wall, then caps the recessed floor.
    def outline(t, offset):
        return oval_box(.118+.035*t+offset, .089+.026*t+offset, .036+offset)

    def ring(t, offset):
        return [(x,.474+y,.69+.17*t) for x,y in outline(t, offset)]

    rows = [ring(0,-.009), ring(.025,0)]
    colours = [HIDE]
    for i in range(6):
        rows.extend([ring((i+.47)/6,.005),ring((i+.95)/6,-.002)])
        reed = tint(WICKER, 1.02 if i%2 else .9)
        colours.extend([reed,tint(reed,1.12)])
    rows.extend([ring(.962,.01), ring(1.028,.011), ring(1.068,.002),
                 ring(1.038,-.011),ring(.962,-.012),ring(.08,-.014)])
    colours.extend([HIDE,tint(WICKER,.86),WICKER,tint(WICKER,1.25),WICKER,tint(WICKER,.68)])
    m.loft(rows, bands(*colours), [1,1]+[v for i in range(6) for v in (1.04,.72)]
           +[.8,1,1.1,1,.84,.56])
    for j in range(12):
        # Keep the straight runs short enough to read as wicker from the front.
        for f in ([0,.25,.5,.75] if j%3==2 else [0]):
            path = []
            # Bury the open end inside the rolled lip, above the last reed.
            for t in (.025,1.01):
                edge = ring(t,.003)
                path.append(Vector(edge[j]).lerp(Vector(edge[(j+1)%12]),f))
            m.rod(*path,.005,tint(WICKER,1.22 if j%2 else .85),4, caps=(True,False))
    for s in (-1,1):
        # Broad leather loops over the bar with brass pins on the basket side.
        path = [(.382,.715),(.344,.766),(.302,.788),(.296,.801),
                (.301,.815),(.315,.818),(.358,.816),(.373,.797)]
        rows = []
        for i,(y,z) in enumerate(path):
            a,b = path[max(0,i-1)],path[min(len(path)-1,i+1)]
            normal = Vector((a[1]-b[1], b[0]-a[0])).normalized()
            rows.append([(.074*s+dx,y+d*normal.x,z+d*normal.y)
                         for dx,d in [(-.013,-.005),(.013,-.005),(.013,.005),(-.013,.005)]])
        m.loft(rows, HIDE, seams=range(4))
        m.rod((.074*s,.342,.816),(.074*s,.342,.825),.008,BRASS)


def fender(m, axle, start, end, stay, steps):
    # Cross section includes the rolled hems and a darker underside.
    section = [(-.036,.262),(-.039,.268),(-.032,.275),(0,.282),(.032,.275),
               (.039,.268),(.036,.262),(.028,.267),(0,.273),(-.028,.267)]

    def point(x, r, degrees):
        a = math.radians(degrees)
        return (x,axle+r*math.sin(a),.25+r*math.cos(a))
    rows = [[point(x,r,start+(end-start)*i/steps) for x,r in section] for i in range(steps+1)]
    m.loft(rows, lambda i,j: (TEAL if j in (0,5) else CREAM if j < 6 else tint(CREAM,.63)),
           seams=(0,6))
    for s in (-1,1):
        m.rod((.05*s,axle,.25),point(.035*s,.27,stay),.0045,STEEL,6, caps=(False,True))
    if axle == REAR_Y:
        m.turn(point(0,.276,start+6),(0,-1,.3),
               [(0,.021),(.01,.023),(.016,.019),(.019,.013)], bands(DEEP,BRASS,RED))


def frame():
    m = Mesh()
    chassis(m)
    saddle(m)
    handlebar(m)
    basket(m)
    fender(m,REAR_Y,-78,51,-61,13)
    fender(m,FRONT_Y,-57,38,28,10)
    # Rounded chain case, with a deeply coloured lower seam.
    m.tube([(.04,REAR_Y,.28),(.04,-.38,.292),(.04,-.115,.338),(.039,-.056,.345),
            (.04,-.018,.338)], [.009,.01,.01,.011,.008], DEEP, 8)
    m.rod((.04,REAR_Y,.224),(.04,REAR_Y,.282),.009,STEEL)
    m.rod((.04,REAR_Y,.226),(.04,-.05,.205),.005,SLATE,6)
    return m.object("Frame")


def wheel(name, axle_y):
    m = Mesh()
    # One revolved section from inner rim to tyre crown and back. Stagger
    # the shallow grooves at the shoulders, keeping the centre at full radius.
    section = [(-.012,.18),(-.016,.19),(-.014,.198),(-.023,.204),(-.029,.219),
               (-.024,.238),(-.012,.247),(0,WHEEL_RADIUS),(.012,.247),(.024,.238),
               (.029,.219),(.023,.204),(.014,.198),(.016,.19),(.012,.18)]
    rows = []
    normals = {}
    around = angles(32)
    for j,(x,r) in enumerate(section):
        row = []
        for i,a in enumerate(around):
            if .237 < r < .249 and i%2:
                r1 = r-.0025
            else:
                r1 = r
            a -= (.065 if r != WHEEL_RADIUS else 0)
            row.append((x,r1*math.cos(a),r1*math.sin(a)))
            if 5 <= j <= 9:
                # Light the tread as one round casing. Keep the shallow grooves
                # in the silhouette without a ripple in every band of toon light.
                dx, dr = Vector(section[j+1]) - Vector(section[j-1])
                normals[j*len(around)+i] = Vector((-dr, dx*math.cos(a), dx*math.sin(a))).normalized()
        rows.append(row)

    def paint(i,j):
        if i in (0,13,14):
            return STEEL
        if i in (1,12):
            return CREAM
        if 5 <= i <= 8:
            return tint(TYRE,.64 if j%2 else 1.2)
        return TYRE

    m.loft(rows,paint,loop=True,rims=(0,2,12,14))
    m.turn((0,0,0),(1,0,0),
           [(-.045,.012),(-.029,.016),(-.024,.031),(-.018,.031),(-.014,.017),
            (.014,.017),(.018,.031),(.024,.031),(.029,.016),(.045,.012)],
           bands(STEEL,TEAL,BRASS,TEAL,STEEL,TEAL,BRASS,TEAL,STEEL),8,
           caps=(False,False), rims=(2,3,6,7))
    # Both ends disappear inside the hub and rim.
    for i,a in enumerate(angles(12)):
        s = 1 if i%2 else -1
        b = a+.55*s
        m.rod((s*.021,.024*math.cos(b),.024*math.sin(b)),
              (0,.185*math.cos(a),.185*math.sin(a)),.003,STEEL,4, caps=(False,False))
    return m.object(name,(0,axle_y,WHEEL_RADIUS), normals)


def crank():
    m = Mesh()
    m.rod((-.055,0,0),(.055,0,0),.017,STEEL,10)
    m.loft([[(x,r*math.cos(a),r*math.sin(a)) for a in angles(20)]
            for x,r in [(.034,.048),(.034,.071),(.045,.071),(.045,.048)]],
           bands(SLATE,STEEL,BRASS,SLATE),loop=True,rims=range(4))
    for a in angles(5):
        m.rod((.039,0,0),(.039,.058*math.cos(a),.058*math.sin(a)),.009,SLATE,6, caps=(False,True))
    for s in (-1,1):
        m.turn((.055*s,0,0),(0,s,0),
               [(-.015,.007),(-.006,.015),(.012,.014),(.09,.009),(.12,.013),(.131,.006)],
               STEEL,8)
        m.rod((.053*s,0,0),(.073*s,0,0),.009,BRASS)
    arms = m.object("Crank",BB)
    pedals = []
    for s, tag in ((-1,"L"),(1,"R")):
        m = Mesh()
        m.loft([[(x,y,z) for x,y in oval_box(.042-d,.042-d,.011)]
                for d,z in [(.005,-.011),(0,-.006),(0,.006),(.005,.01)]],
               bands(SLATE,DEEP,SLATE))
        m.rod((-.06*s,0,0),(.043*s,0,0),.008,STEEL)
        for y in (-.026,0,.026):
            m.rod((-.032,y,.009),(.032,y,.009),.0045,TYRE,6)
        ped = m.object("Pedal"+tag,(PEDAL_X*s,CRANK*s,0))
        ped.parent = arms
        pedals.append(ped)
    return arms, pedals


def export(objects: list, out_dir: str, blend_dir: str) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    glb = os.path.join(out_dir, "bike.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="ACTIVE",
                              export_normals=True, export_animations=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, "bike.blend"))
    tris = sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in objects)
    print(f"BIKE tris={tris} bytes={os.path.getsize(glb)}", flush=True)


def main() -> None:
    a = args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body = frame()
    front = wheel("WheelFront", FRONT_Y)
    back = wheel("WheelBack", REAR_Y)
    arms, pedals = crank()
    export([body, front, back, arms, *pedals], a.out, a.blend_dir)


if __name__ == "__main__":
    main()
