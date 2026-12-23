"""Wild battle markers. Run with headless Blender from the project root.

    --out assets/battle/arena --blend-dir <scratch> [--only hearthfield] [--preview]

All coordinates are metres, Z up, -Y front. Each loft is a closed shell.
The blender file keeps the five independent pieces at their placement origins.
"""

import argparse
import itertools
import random
import sys
from functools import cache
from math import copysign, cos, pi, sin, sqrt, tau
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

UP = Vector((0, 0, 1))
FRONT = Vector((0, -1, 0))
X = Vector((1, 0, 0))
GOLD = 'ffc24a'
BLUE = '2864aa'
IVORY = 'fff1ce'


@cache
def linear(hex_color):
    def channel(v):
        return v / 12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
    return Vector(tuple(channel(c / 255) for c in bytes.fromhex(hex_color)))


def material(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = .86
    # Colour and alpha both linked: else the export writes the paint as a second colour layer behind a white one, or
    # 1 in place of the occlusion the alpha holds.
    attr = tree.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = 'Col'
    tree.links.new(attr.outputs['Color'], bsdf.inputs['Base Color'])
    tree.links.new(attr.outputs['Alpha'], bsdf.inputs['Alpha'])
    if name == 'ArenaGlow':
        tree.links.new(attr.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = .72
    return mat


# Cosine-weighted hemisphere. The ground plane also casts occlusion.
RAYS = [Vector((sqrt(t)*cos(i*2.4), sqrt(t)*sin(i*2.4), sqrt(1-t)))
        for i in range(48) for t in [(i+.5)/48]]


def openness(tree, p, n):
    start = p + n*.002
    frame = UP.rotation_difference(n)
    blocked = 0
    reach = .21
    for local in RAYS:
        ray = frame @ local
        dist = tree.ray_cast(start, ray, reach)[3]
        d = reach if dist is None else dist
        if ray.z < 0 and start.z > 0:
            d = min(d, -start.z/ray.z)
        blocked += (1 - d/reach)**.65
    return max(.35, min(.35 + 7*max(p.z, 0), 1 - blocked/len(RAYS)))


class Piece:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.bm = bmesh.new()
        self.rgb = self.bm.verts.layers.float_vector.new('paint')
        self.weight = self.bm.verts.layers.float.new('weight')

    def solid(self, rows, color, *, weight=.32, glow=False, grain=0):
        """Connect successive cross sections, rounding over the first and last.
        A single vertex row gives a pointed end. Colour can vary along the loft.
        """
        bm = self.bm
        shade = self.rng.uniform(.95,1.04)
        low = min(p[2] for row in rows for p in row)
        high = max(p[2] for row in rows for p in row)
        rings = []
        for j,row in enumerate(rows):
            ring = []
            for i,p in enumerate(row):
                v = bm.verts.new(p)
                x,y,z = p
                light = .76 + .33*(z-low)/max(.001,high-low) + .04*sin(11*x+8*y+4*z)
                light += grain * sin(15*i+1.2*z)
                base = color(j,i) if callable(color) else color
                v[self.rgb] = linear(base)*(light*shade)
                v[self.weight] = weight
                ring.append(v)
            rings.append(ring)

        def face(vs):
            f = bm.faces.new(vs)
            f.smooth = True
            f.material_index = int(glow)
        for cap in [rings[0], rings[-1]]:
            if len(cap)>1:
                face(cap)
        for a,b in itertools.pairwise(rings):
            for i in range(max(len(a),len(b))):
                side = [a[(i-1)%len(a)]]
                if len(a)>1:
                    side.append(a[i])
                if len(b)>1:
                    side.append(b[i])
                side.append(b[(i-1)%len(b)])
                face(side)

    def finish(self, name):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.normal_update()
        # Preserve broad faces while letting the bevels catch the light. Compute
        # these before triangulation so a quad's diagonal never biases the normal.
        normals = []
        bm.verts.index_update()
        for v in bm.verts:
            n = sum((f.normal*f.calc_area()**v[self.weight] for f in v.link_faces), Vector())
            normals.append(n.normalized())
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.normal_update()
        assert all(e.is_contiguous for e in bm.edges)
        tree = BVHTree.FromBMesh(bm)
        col = bm.verts.layers.float_color.new('Col')
        for v in bm.verts:
            rgb = tuple(min(1,c) for c in v[self.rgb])
            v[col] = (*rgb, openness(tree,v.co,normals[v.index]))
        uv = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            nx,ny,nz = map(abs, f.normal)
            for loop in f.loops:
                x,y,z = loop.vert.co
                loop[uv].uv = (x,y) if nz >= max(nx,ny) else (x,z) if ny>=nx else (y,z)
        bm.verts.layers.float_vector.remove(self.rgb)
        bm.verts.layers.float.remove(self.weight)
        mesh = bpy.data.meshes.new(name)
        mesh.materials.append(material('ArenaPaint'))
        if any(f.material_index for f in bm.faces):
            mesh.materials.append(material('ArenaGlow'))
        bm.to_mesh(mesh)
        bm.free()
        mesh.normals_split_custom_set_from_vertices(normals)
        # The one colour layer, for show and for export (a layer that comes out of bmesh is neither: the export then puts
        # a white one before it).
        layers = mesh.color_attributes
        layers.active_color = layers['Col']
        layers.active_color_index = layers.render_color_index = list(layers.keys()).index('Col')
        ob = bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(ob)
        return ob


def power(x, exponent):
    return copysign(abs(x)**exponent,x)


def lathe(p, at, profile, color, n=12, axis=UP, square=1, **kw):
    """Profile rows give axial distance and radius, optionally a second radius."""
    rot = UP.rotation_difference(Vector(axis).normalized())
    rows = []
    for z,r,*other in profile:
        ry = other[0] if other else r
        rows.append([Vector(at)+rot @ Vector((r*power(cos(a),square),ry*power(sin(a),square),z))
                     for a in (i*tau/n for i in range(n))])
    p.solid(rows,color,**kw)


def pad(p, at, r, h, color, n=10, axis=UP, **kw):
    lathe(p,at,[(-h*.55,r*.77),(0,r),(h*.72,r*.89),(h,r*.61)],color,n,axis,**kw)


# Stone profiles are fractions of height and half-width. A tilted crown and
# wandering shoulders break up the skyline without upsetting the planted foot.
BOULDER = [(0,.79),(.18,.98),(.60,1),(.88,.81),(1,.57)]
COBBLE = [(0,.55),(.17,.87),(.48,1),(.78,.91),(.96,.62),(1,.33)]
BLOCK = [(0,.79),(.14,1),(.81,.96),(.97,.83),(1,.65)]
FIN = [(0,.89),(.14,1),(.76,.77),(.92,.54),(1,.32)]
CHIP = [(0,.80),(.43,1),(1,.62)]


def rock(p, at, size, color, profile=BOULDER, n=9, lean=0, slope=.07, angle=0, moss=None):
    w,d,h = size
    square = .96 if profile==COBBLE else .49 if profile in (BLOCK,FIN) else .73
    noise = [p.rng.uniform(-1,1) for _ in range(n)]
    rot = Matrix.Rotation(angle,3,'Z')
    rows = []
    for t,r in profile:
        row = []
        for i in range(n):
            a = tau*(i+.42)/n
            s = r*(1+noise[i]*(.038 if profile==COBBLE else .094))
            x,y = s*power(cos(a),square),s*power(sin(a),square)
            z = t*(1+slope*(x+.32*y)+.022*noise[i])
            row.append(Vector(at)+rot @ Vector((x*w/2+lean*t,y*d/2,h*z)))
        rows.append(row)
    def paint(j,i):
        if moss and j>=len(rows)-1-(noise[i]>.03) and noise[i]>-.73:
            return moss
        return color
    p.solid(rows,paint,weight=.22 if profile==COBBLE else .66)


def lens(p, at, along, across, thick, color, n=7, cup=0, **kw):
    """Plump folded leaf, petal or dab of lichen. The two axes are half spans."""
    mid,u,v = map(Vector,(at,along,across))
    normal = u.cross(v).normalized()*thick
    rim = [mid+u*cos(a)+v*sin(a)*(1+.23*cos(a))+normal*cup*cos(a)**2
           for a in (tau*i/n for i in range(n))]
    p.solid([[mid-normal],rim,[mid+normal]],color,weight=.55,**kw)


def fan(p, at, r, colors, count, turn, tilt, n=8):
    rot = Matrix.Rotation(tilt,3,'X')
    for i in range(count):
        a = turn+tau*i/count
        u = rot @ Vector((cos(a),sin(a),.21))
        v = rot @ Vector((-sin(a),cos(a),0))
        lens(p,Vector(at)+u*r*.47,u*r*.60,v*r*.475,r*.171,colors[i%len(colors)],n,.45)


def clover(p, at, r, turn):
    fan(p,at,r,['599637','88bd3b','77af32'],3,turn,.39)


def dogwood(p, at, r, turn, pink=False):
    fan(p,at,r,['ff92ad','ffb7be'] if pink else ['fffbec','ffe6e2'],4,turn,.85,10)
    pad(p,Vector(at)+Vector((0,-.012,.014)),r*.28,r*.23,'ffbd36',6,(0,-.75,.66))


def hearth(p,k):
    x,y,w,d,h,lean = [(-.068,.026,.78,.62,.46,-.055),(.055,.04,.57,.56,.619,.09),
                      (-.07,.06,.88,.55,.38,.09)][k]
    rock(p,(x,y,-.035),(w,d,h),'b6997b',lean=lean,slope=[.11,-.13,.06][k],moss='8dae42')
    side = [1,-1,1][k]
    rock(p,(.30*side,-.12,-.022),(.37,.35,[.23,.32,.18][k]),'95816a',n=7,moss='799a3d')
    clover(p,(.24*side,-.24,[.182,.248,.138][k]),.135,.6+k)
    dogwood(p,(x+lean*.85,-.168,h-.046),.154, .25+k*.42,k==1)
    if k!=1:
        dogwood(p,(x+lean+.183,-.192,h-.035),.102,1.04,True)
    else:
        clover(p,(-.19,-.18,.28),.12,.13)


def fern(p, at, delta, width, pairs=3):
    root,stem = Vector(at),Vector(delta)
    lateral = Vector((1,0,0)) if abs(stem.z)>.18 else Vector((-stem.y,stem.x,0)).normalized()
    if abs(stem.z)>.18:
        lateral = Vector((stem.z,0,-stem.x)).normalized()
    lens(p,root+stem*.5,stem*.54,lateral*width*.21,.017,'649d46',6)
    for j in range(pairs):
        t = .13+j*.64/pairs
        for sign in (-1,1):
            arm = lateral*sign*width*(1-j*.14)+stem*.22
            across = (stem.normalized()*.045-lateral*sign*.015)*(1-j*.1)
            lens(p,root+stem*(t+sign*.028)+arm*.46,arm*.57,across,.019,
                 ['398556','57ab56','8eca55','b4d759'][j],6)


def branch(p, path, color, n=10, grain=.13):
    """A crooked limb through (x,y,z,r) knots, bent in three dimensions."""
    rows = []
    points = [Vector(k[:3]) for k in path]
    side = Vector((0,-1,0))
    for j,pt in enumerate(points):
        tangent = (points[min(j+1,len(path)-1)]-points[max(0,j-1)]).normalized()
        across = tangent.cross(side).normalized()
        side = across.cross(tangent)
        rows.append([pt+path[j][3]*(side*cos(a)+across*sin(a)) for a in (i*tau/n for i in range(n))])
    p.solid(rows,color,grain=grain)


def shellport(p,k):
    if k==0:
        rock(p,(0,0,-.03),(.87,.64,.32),'657d87',COBBLE,12,slope=-.04,moss='548660')
        rock(p,(-.042,0,.253),(.63,.53,.255),'98b5b7',COBBLE,12,slope=.08)
        rock(p,(.032,-.02,.478),(.38,.32,.182),'597787',COBBLE,10,slope=-.085)
    if k==1:
        branch(p,[(-.44,0,.19,.072),(-.39,0,.18,.132),(-.12,.05,.162,.196),
                  (.085,.025,.211,.173),(.29,.05,.345,.125),(.41,.09,.361,.097),
                  (.445,.094,.352,.072)],'b89568')
        branch(p,[(-.07,.05,.20,.115),(-.105,.07,.34,.107),(-.23,.065,.46,.079),
                  (-.24,.08,.50,.055)],'ae865b',8)
        pad(p,(-.075,-.134,.206),.115,.045,'806047',9,FRONT)
        pad(p,(-.085,-.17,.212),.071,.023,'e4bf82',8,FRONT)
        pad(p,(-.096,-.19,.208),.037,.014,'855739',6,FRONT)
        rock(p,(.235,-.115,-.017),(.35,.36,.24),'67858e',COBBLE,7,moss='649851')
    if k==2:
        rock(p,(-.135,.04,-.027),(.64,.58,.46),'819baf',COBBLE,11,lean=-.05,moss='548f55')
        rock(p,(.193,-.074,-.021),(.53,.46,.25),'516c83',COBBLE,8)
        fern(p,(.095,-.123,.15),(.185,.02,.48),.148,4)
        fern(p,(.15,-.146,.13),(.305,-.1,.23),.105)


def lichen(p, at, r):
    p.bm.normal_update()
    surface = BVHTree.FromBMesh(p.bm)
    normal = Vector((0,-.74,.67)).normalized()
    for x,y,s,c in [(0,0,1,'df5420'),(.92,.34,.62,'f99327'),(-.76,-.53,.53,'ffac39'),
                    (.25,-1.05,.31,'ef6b20')]:
        mid = Vector(at)+X*x*r+Vector((0,.67,.74))*y*r
        # Seat each patch against the actual rock beneath it, including
        # those that wrap around a shoulder or climb the log.
        point = surface.ray_cast(mid+.18*normal,-normal,.42)[0]
        if point is None:
            continue
        point += normal*(.006+.009*s)
        lens(p,point,X*s*r,normal.cross(X)*s*r*.86,.039*s+.012,c,8)


def cinder(p,k):
    if k==1:
        # Charred bark, exposed heartwood and broad growth rings on the cut end.
        axis = Vector((.75,-.57,.34)).normalized()
        base = Vector((-.31,.19,.143))
        lathe(p,base,[(0,.177),(.06,.219),(.38,.201),(.65,.235),(.70,.211),
              (.715,.181),(.722,.164),(.724,.115),(.728,.087),(.731,.049)],
              lambda j,i:['39333b','473842','302936','473637','332831','a8552c',
                          'ed9950','aa5129','fdac59','904423'][j],12,axis,grain=.19)
        branch(p,[(-.146,.079,.273,.106),(-.239,.014,.466,.087),(-.24,.018,.506,.061)],'45353a',7)
        rock(p,(.177,-.105,-.029),(.43,.39,.256),'723d38',BLOCK,7)
        lichen(p,(-.145,-.121,.343),.083)
        return
    h = .57 if k==0 else .39
    rock(p,(-.11,.05,-.03),(.67,.61,h),'493e4c',BLOCK,10,.04,-.14)
    rock(p,(.273,-.05,-.02),(.404,.49,.32),'684345',BLOCK,8,-.02,.09)
    rock(p,(-.18,-.24,-.018),(.36,.30,.177),'994932',CHIP,7)
    if k==2:
        rock(p,(.06,.032,.326),(.56,.47,.278),'3e3541',BLOCK,8,.044,.13)
    lichen(p,(-.17,-.224,h*.86-.014),.12)
    lichen(p,(.298,-.258,.292),.082)


def goldenrod(p, at, scale):
    root = Vector(at)
    for j,(dx,dz) in enumerate([(-.012,.275),(.155,.35),(.239,.223)]):
        stem = Vector((dx,(j-1)*-.077,dz))*scale
        leaf = Vector((stem.z,.084*(1.4-j),-stem.x)).normalized()
        lens(p,root+stem*.35,stem*.5,leaf*.057*scale,.027,'a19332')
        lathe(p,root+stem*.57,[(0,.034*scale),(.045*scale,.063*scale),
              (.108*scale,.047*scale),(.145*scale,.02*scale)],
              lambda i,_:['ca7224','fba523','ffce32','ffeb75'][i],6,stem)
    for j in [-1,1]:
        lens(p,root+Vector((.064*j,-.071+.022*j,.072))*scale,Vector((.093*j,-.055,.087))*scale,
             Vector((-.04*j,.024*j,.04))*scale,.03,'b79432')


def gale(p,k):
    for i,(x,y,w,h) in enumerate([
            [(-.225,.09,.41,.64),(.107,.05,.35,.414)],
            [(-.29,.08,.292,.424),(-.048,0,.388,.56),(.23,.034,.264,.289)],
            [(-.182,.05,.555,.434),(.135,.075,.221,.614)]][k]):
        rock(p,(x,y,-.032+.005*i),(w,.43-i*.048,h),['d5bb8d','eee0bf','b69776'][i],FIN,7 if k==1 else 8,
             lean=h*.41,slope=.22,angle=-.1)
    x = [.163,-.222,.191][k]
    rock(p,(x-.052,-.17,-.018),(.42,.30,.175),'b58b55',CHIP,7)
    goldenrod(p,(x,-.216,.092),[1.13,.97,.85][k])


def crystal(p,at,h,r,tilt,color='bf86fa'):
    # Separate shoulder and point, with a cool root and a warm sky reflection.
    axis = Vector((tilt,.092,1)).normalized()
    lathe(p,at,[(0,r*.72),(h*.17,r),(h*.71,r*.92),(h*.78,r*.78),(h,r*.13)],
          lambda j,i:['664da7','935bda',color,'dfbfff','fff0fc'][j],6,axis,weight=1)


def summit(p,k):
    for i,(x,y,w,h,lean) in enumerate([
            [(-.127,.038,.48,.68,-.104),(.161,.03,.302,.438,.088)],
            [(-.205,.088,.294,.492,-.114),(-.003,.034,.359,.64,.021),(.25,.098,.38,.296,.052)],
            [(-.24,.04,.341,.402,-.034),(.136,.15,.427,.375,.115)]][k]):
        rock(p,(x,y,-.029+.006*i),(w,.43-i*.052,h),['56628b','747fa5','445071'][i],
             FIN,7 if k==1 else 8,lean,[-.19,.22,-.19][i],angle=i*.26)
    x = [.186,-.194,.03][k]
    rock(p,(x,-.185,-.02),(.47,.285,.166),'464369',BLOCK,7)
    h = [.319,.29,.57][k]
    for i,(s,t) in enumerate([(.72,-.51),(1,.089),(.57,.64)]):
        crystal(p,(x+.069*(i-1),-.196-.024*i,.092),s*h,.084 if i==1 else .065,t,
                ['9a8cfa','d692ff','bca6ff'][i])


def scatter(p, place):
    # Three pockets of chips with bare ground between them.
    colors = {
        'hearthfield': ['bc9875','987965','e4c49c'],
        'shellport': ['61838e','91aeb6','3c6276'],
        'cinder-hollow': ['a64d31','453441','d06b36','352937'],
        'galecrest': ['d8bb8e','f1dfbd','b6916a'],
        'starfall-summit': ['4b5477','797fa6','65578b']
    }[place]
    for i,(x,y,r,h) in enumerate([(-.60,.071,.102,.083),(-.472,.18,.068,.056),
                (-.39,.047,.084,.115),(-.127,-.263,.102,.079),(.002,-.19,.056,.043),
                (.32,.157,.127,.108),(.494,.103,.079,.058),(.617,-.053,.08,.078)]):
        rock(p,(x,y,-.008),(2*r,r*1.45,h),colors[i%len(colors)],CHIP,6,angle=.45*sin(i*4))
    if place=='hearthfield':
        clover(p,(-.29,.181,.018),.144,.05)
        clover(p,(.27,-.12,.014),.128,-.81)
        for x,y,a in [(-.44,-.184,1),(.053,.077,-.46),(.395,-.24,.26)]:
            lens(p,(x,y,.018),(.071*cos(a),.071*sin(a),.011),(-.05*sin(a),.05*cos(a),0),
                 .024,'ff9eaa' if x!=.053 else 'fff3da',8)
    if place=='shellport':
        fern(p,(-.24,.05,.013),(.49,.025,.012),.141,4)
        rock(p,(.32,-.197,-.007),(.24,.19,.109),'456479',BOULDER,6)
    if place=='cinder-hollow':
        for i,(x,y) in enumerate([(-.51,-.127),(-.253,.13),(.041,.195),(.218,-.079),(.325,-.1)]):
            rock(p,(x,y,-.01),(.121,.093,.087),colors[(i+1)%4],CHIP,5,slope=.28)
    if place=='galecrest':
        for x,y,a in [(-.37,-.142,.72),(-.148,.156,-.32),(.186,-.081,-.9),(.406,-.191,.36)]:
            for j in (-1,0,1):
                u = a+j*.58
                ray = Vector((cos(u),sin(u),.19))*(.146-.043*abs(j))
                lens(p,Vector((x,y,.007))+ray*.43,ray*.56,(-.04*sin(u),.04*cos(u),0),.021,
                     ['ce4122','fa6329','ac2430'][j+1],6,.24)
    if place=='starfall-summit':
        for i,(x,y,t) in enumerate([(-.295,.103,.42),(-.075,.057,-.42),(.19,-.166,.22),(.46,-.064,.61)]):
            if i!=1:
                crystal(p,(x,y,-.005),.122-.012*(i%3),.049,t)


def ribbon(p, path, width, colors, vertical=False):
    # Oval fabric cross-section follows a billowing centreline. Move very
    # short distances between stripe colours for a crisp dyed border.
    rows = []
    for x,y,z,s in path:
        u = (X if vertical else UP)*width*s
        rows.append([Vector((x,y,z))+u*cos(a)+FRONT*(.039*sin(a)+.021*cos(a))
                     for a in (i*tau/8 for i in range(8))])
    p.solid(rows,lambda j,i: colors[j],weight=.46)


def cedar(p):
    branch(p,[(0,0,-.044,.216),(0,0,.136,.223),(.02,0,.39,.16),(-.02,.01,1.13,.147),
              (.01,0,1.38,.177),(.022,.014,1.76,.205),(.03,.014,1.831,.184),
              (.03,.014,1.864,.139)],'995737',12,.24)
    rock(p,(-.154,.025,-.023),(.417,.442,.273),'967657',n=8,moss='729438')
    rock(p,(.145,-.095,-.03),(.356,.357,.202),'b59474',n=8)
    clover(p,(-.208,-.074,.206),.153,.43)
    dogwood(p,(-.178,-.095,.238),.124,.72)
    pad(p,(0,.005,1.17),.208,.111,BLUE,12)
    pad(p,(0,.005,1.122),.211,.035,GOLD,12)
    for sign in [-1,1]:
        ribbon(p,[(.013+.043*sign,-.19+.012*sign,1.21+.014*sign,.65),(.14*sign,-.253,1.081,1),
                  (.217*sign,-.209,.923,1),(.294*sign,-.135,.81+sign*.06,1),
                  (.30*sign,-.134,.798+sign*.06,1),(.35*sign,-.16,.726+sign*.06,.88)],
               .079,[BLUE]*4+[GOLD]*2,True)
    # Dark socket, sunken gold ring, a domed sun and eight rounded rays.
    lathe(p,(.01,-.101,1.48),[(0,.262),(.054,.326),(.112,.32),(.139,.287),
          (.139,.247),(.126,.231),(.126,.161),(.147,.147),(.177,.104)],
          lambda j,i:['693922','a66232','da8f38',GOLD,'ffdb70','ac5121','bb5821','ffa821',
                      'ffdd55'][j],18,FRONT)
    for i in range(8):
        a = i*pi/4
        direction = Vector((cos(a),0,sin(a)))
        lens(p,Vector((.01,-.23,1.48))+direction*.194,direction*.043,
             Vector((-sin(a),0,cos(a)))*.022,.018,'ffe078',6)


def lantern(p):
    rock(p,(0,0,-.026),(.68,.53,.31),'617884',COBBLE,11,moss='548562')
    rock(p,(.194,-.144,-.01),(.356,.29,.19),'8aa4a2',COBBLE,8)
    branch(p,[(0,0,.075,.199),(.038,0,.36,.163),(-.109,.061,.697,.149),
              (-.132,.076,.969,.122),(-.011,.063,1.328,.153),(.042,.02,1.51,.15),
              (.19,.049,1.756,.108),(.186,.055,1.854,.068)],'b49267',12,.22)
    branch(p,[(-.021,.058,1.318,.115),(-.182,.077,1.545,.094),(-.292,.09,1.63,.076),
              (-.308,.097,1.72,.052)],'9e7955',9)
    for i in range(3):
        pad(p,(-.122,.061,.835+i*.067),.178,.066,['c59551','e6bb77','d6954d'][i],12)
    pad(p,(-.105,-.113,.902),.091,.07,'f3c777',9,FRONT)
    fern(p,(-.148,-.086,.156),(-.177,.026,.351),.116)
    lathe(p,(-.028,.018,1.306),[(0,.097),(.081,.117),(.193,.092)],'845840',10,FRONT)
    # Fan shell, five raised, fluted lobes opening from a brass hinge.
    for i in range(-2,3):
        a = i*.344
        u = Vector((sin(a),0,cos(a)))
        side = Vector((cos(a),0,-sin(a)))
        root = Vector((-.028,-.162,1.19))
        length = .489-.041*abs(i)
        center = root+u*length*.46+FRONT*(.054-.021*abs(i))
        lens(p,center,u*length*.56,side*.114,.086,'26758c',9)
        lens(p,center+FRONT*.053,u*length*.502,side*.088,.082,
             ['1fc0ff','40defe','56ebff'][2-abs(i)],9,glow=True)
    pad(p,(-.026,-.166,1.223),.119,.078,'cc8e47',10,FRONT)


def brazier(p):
    for i,(x,z,w,h) in enumerate([(0,-.028,.766,.365),(-.052,.294,.608,.411),
                    (.046,.659,.488,.282),(.019,.893,.537,.365),(-.012,1.195,.66,.21)]):
        rock(p,(x,0,z),(w,w*.87,h),['503a42','684245','403543','524152','784646'][i],
             BLOCK,10,lean=(-1)**i*.025,slope=(-1)**i*.06,angle=.14*i)
    lichen(p,(.123,-.305,.28),.113)
    lathe(p,(0,0,1.351),[(0,.138),(.069,.181),(.159,.298),(.241,.348),(.27,.34),
          (.28,.308),(.23,.278),(.136,.189)],
          lambda j,i:['482d39','7e4137','b06038','df883d','ffb344','c4582b','81312b','531f29'][j],16)
    for i in [-1,1,0]:
        branch_path = [(i*.13,0,1.462,.085),(i*.143,0,1.626,.103),
                       (i*.151,-.017,1.747,.076),(i*.171+.024,0,1.827,.026)]
        if not i:
            branch_path = [(0,-.061,1.451,.107),(-.033,-.06,1.678,.159),
                           (-.042,-.068,1.777,.122),(.033,-.05,1.919,.062),(.019,-.046,1.98,.018)]
        rows = [[(x+r*cos(a),y+r*sin(a),z) for a in (j*tau/10 for j in range(10))]
                for x,y,z,r in branch_path]
        p.solid(rows,lambda j,_:['ff5614','ffac19','ff8311','ff4a0a','ff7721'][j],glow=True)


def windsock(p):
    branch(p,[(0,0,.04,.136),(-.025,.012,.6,.104),(-.083,0,1.454,.086),
              (-.086,0,1.922,.095),(-.082,0,1.961,.063)],'996137',11)
    for i,(x,z,w,h) in enumerate([(0,-.039,.62,.271),(-.022,.196,.513,.212),
                                   (.013,.373,.376,.183)]):
        rock(p,(x,0,z),(w,w*.82,h),['ad804e','cdac77','ece0bd'][i],BOULDER,10,slope=.1*(-1)**i)
    goldenrod(p,(.11,-.174,.095),.89)
    for z in (.645,1.341,1.78):
        pad(p,(-.04 if z<1 else -.082,0,z),.124,.054,'d49033',12)
    red = 'd52a32'
    ribbon(p,[(-.073,-.036,1.54,.92),(.032,-.093,1.582,1),(.057,-.111,1.612,1),
              (.148,-.153,1.671,.98),(.165,-.155,1.675,.99),(.276,-.124,1.655,1),
              (.351,-.061,1.585,.99),(.363,-.047,1.577,.98),(.428,.03,1.549,.91),
              (.443,.039,1.549,.89),(.526,.05,1.612,.78),(.56,.04,1.673,.74)],
           .176,[red,red,IVORY,IVORY,red,red,red,IVORY,IVORY,red,red,red])
    pad(p,(-.084,0,1.902),.124,.093,red,12)


def spark(p, at, r, color, glow=False):
    # A cushioned five-point star with a bright raised centre.
    center = Vector(at)
    rim = [Vector((sin(a),0,cos(a)))*r*(1 if i%2==0 else .546)
           for i in range(10) for a in [i*pi/5]]
    p.solid([[center+FRONT*r*.44],[center+v*.88+FRONT*r*.19 for v in rim],
             [center+v for v in rim],[center-FRONT*r*.4]],color,glow=glow)


def beacon(p):
    rock(p,(0,0,-.036),(.777,.589,.321),'434466',BLOCK,10,slope=-.11)
    rock(p,(-.15,-.127,.223),(.502,.42,.368),'656086',FIN,8,lean=-.103)
    lathe(p,(0,0,.17),[(0,.262,.196),(.174,.304,.23),(.518,.267,.2),
          (1.17,.316,.207),(1.391,.275,.177),(1.519,.183,.147),(1.559,.122,.109)],
          lambda j,i:['434166','536084','425178','657397','747da1','9995bb','d1acc5'][j],
          12,square=.44,weight=.66)
    gold = 'ffd574'
    # A constellation set in the stone winds up to the little summit light.
    path = [(-.073,-.201,.665),(.078,-.214,.932),(-.12,-.211,1.166),
            (.04,-.215,1.401),(.001,-.169,1.625)]
    for a,b in itertools.pairwise(path):
        mid = (Vector(a)+Vector(b))*.5
        u = (Vector(b)-Vector(a))*.56
        lens(p,mid,u,u.cross(FRONT).normalized()*.024,.024,gold,8)
    for i,pt in enumerate(path):
        if i in (1,3):
            spark(p,pt,.119,gold)
        else:
            pad(p,pt,.052,.031,gold,8,FRONT)
    pad(p,(0,0,1.699),.155,.063,'d89751',12)
    spark(p,(0,0,1.852),.189,'ffc32e',True)
    for i in (-1,0,1):
        crystal(p,(.15+i*.07,-.172,.159),.39-i*.081,.089,i*.53)


SETS = {
    'hearthfield': (hearth, cedar),
    'shellport': (shellport, lantern),
    'cinder-hollow': (cinder, brazier),
    'galecrest': (gale, windsock),
    'starfall-summit': (summit, beacon),
}
PIECES = ('MarkA','MarkB','MarkC','Tall','Scatter')


def preview(folder, places):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 5
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 2
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new('Sky')
    scene.world.color = (1.06,1.16,1.35)
    scene.render.resolution_x = 2400
    scene.render.resolution_y = 540*len(places)
    scene.render.resolution_percentage = 100
    bpy.ops.mesh.primitive_plane_add(size=80)
    ground = bpy.context.object
    gray = bpy.data.materials.new('Ground')
    next(n for n in gray.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(.33,.346,.37,1)
    ground.data.materials.append(gray)
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.object
    sun.rotation_euler = (.53,-.31,.2)
    sun.data.energy = 2.68
    sun.data.angle = .38
    sun.data.color = (1,.93,.811)
    el = .51
    target = Vector((0,0,.87))
    bpy.ops.object.camera_add(location=target+Vector((0,-cos(el),sin(el)))*30)
    cam = bpy.context.object
    cam.rotation_euler = (pi/2-el,0,0)
    cam.data.type = 'ORTHO'
    cam.data.sensor_fit = 'HORIZONTAL'
    cam.data.ortho_scale = 11.9
    scene.camera = cam
    for row,place in enumerate(places):
        with bpy.data.libraries.load(str(folder/f'field-{place}.blend')) as (_,dst):
            dst.objects = list(PIECES)
        for i,ob in enumerate(dst.objects):
            scene.collection.objects.link(ob)
            y = ((len(places)-1)/2-row)*2.61/sin(el)
            x = (i-2)*2.28
            ob.location = (x+.21,y,0)
            ob.rotation_euler.z = .45
            bpy.ops.mesh.primitive_cube_add(size=1,location=(x-.707,y+.14,.6))
            child = bpy.context.object
            child.scale = (.29,.238,1.2)
            child.rotation_euler.z = .45
            child.data.materials.append(gray)
    scene.render.filepath = str(folder/'field-marks.png')
    bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--blend-dir',type=Path,required=True)
    parser.add_argument('--only',choices=SETS)
    parser.add_argument('--preview',action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    folder = args.blend_dir.resolve()
    out = args.out.resolve()
    for d in (folder,out):
        d.mkdir(parents=True,exist_ok=True)
    places = [args.only] if args.only else list(SETS)
    table = []
    for place in places:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.preferences.filepaths.save_version = 0
        small,tall = SETS[place]
        for k,name in enumerate(PIECES):
            p = Piece(place+name)
            if k<3:
                small(p,k)
            elif name=='Tall':
                tall(p)
            else:
                scatter(p,place)
            ob = p.finish(name)
            bpy.context.view_layer.update()
            dims = ' x '.join(f'{v:.3f}' for v in ob.dimensions)
            table.append(f'{place:18} {name:9} {len(ob.data.polygons):4}  {dims}')
            print('Built',table[-1],flush=True)
        stem = 'field-'+place
        bpy.ops.export_scene.gltf(filepath=str(out/(stem+'.glb')),export_format='GLB',
                                  export_yup=True,export_materials='EXPORT',export_vertex_color='ACTIVE')
        bpy.ops.wm.save_as_mainfile(filepath=str(folder/(stem+'.blend')))
    if args.preview:
        preview(folder,places)
    print('Field              Piece     Tris  Width x Depth x Height (m)')
    print('\n'.join(table))


if __name__=='__main__':
    main()
