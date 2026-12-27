# Shot 11: waking up. a the room at dawn, b the face on the pillow, c sitting up and rubbing the eyes.
from square import *
from hero import Hero

S = reset()
g = args()
CUT = [0, 66, 204, 292]
L = CUT[-1] - 1
BED = Vector((-3.3, 2.3, 1.55))
w = bpy.data.worlds.new('Dawn')
S.world = w
nt = nodes(w)
nt.nodes['Background'].inputs[0].default_value = (0.42, 0.52, 0.78, 1)
nt.nodes['Background'].inputs[1].default_value = 0.30
before_ = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=R + 'story/buildings/home/inside.glb')
bpy.context.view_layer.update()
room = [o for o in bpy.data.objects if o not in before_ and o.type == 'MESH' and not o.name.startswith('Icosphere')]
for o in room:
    for m in o.data.materials:
        m.cycles.emission_sampling = 'NONE'
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    inv = o.matrix_world
    # the window's panes go, so the morning comes in; the room's own quilt goes, as the hero's moving one takes its place
    kill = []
    bm.to_mesh(me)
    bm.free()
    if 'custom_normal' in me.attributes:
        me.attributes.remove(me.attributes['custom_normal'])
    b = o.modifiers.new('b', 'BEVEL')
    b.width = 0.012
    b.segments = 2
    b.limit_method = 'ANGLE'
    b.angle_limit = 0.65
    b.harden_normals = True
    me.shade_smooth()
# a ceiling with beams, and the back of the room
W = wood((0.30, 0.17, 0.085))
plaster = mat('Plaster', (0.62, 0.60, 0.56), 0.95)
box((0, 0, 3.75), (10.4, 8.4, 0.1), plaster, 0)
[box((x, 0, 3.62), (0.18, 8.2, 0.2), W, 0.02) for x in (-4, -2, 0, 2, 4)]
[
    box((x, y, 3.4), sz, plaster, 0)
    for x, y, sz in ((-4.7, 0, (0.15, 8, 0.9)), (4.7, 0, (0.15, 8, 0.9)), (0, 3.72, (9.6, 0.15, 0.9)), (0, -3.75, (9.6, 0.15, 8)))
]
# a round window high on the wall by the bed: the sun falls through it onto the pillow
wx = -4.62
fr = wood((0.55, 0.36, 0.20))
hero = Hero(pajamas=(0.10, 0.22, 0.55))
hip = hero.rest['hips'].to_translation()
LY = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))


def lay():
    T_ = BED + Vector((0, 0.16, 0.665))
    M = LY.to_4x4()
    M.translation = T_ - LY @ hip
    hero.root.matrix_world = M


bq = imp('story/opening/blanket.glb') if False else None
bpy.ops.import_scene.gltf(filepath=R + 'story/opening/blanket.glb')
bl = next(o for o in bpy.context.selected_objects if o.type == 'MESH')
bl.location = BED
SKB = bl.data.shape_keys.key_blocks
if bl.data.shape_keys.animation_data:
    bl.data.shape_keys.animation_data_clear()
md = bl.modifiers.new('s', 'SUBSURF')
md.levels = md.render_levels = 1
md = bl.modifiers.new('t', 'SOLIDIFY')
md.thickness = 0.016
for m in bl.data.materials:
    b = principled(m)
    b.inputs['Roughness'].default_value = 0.95
    b.inputs['Sheen Weight'].default_value = 0.25
    b.inputs['Specular IOR Level'].default_value = 0.05
    nt = m.node_tree
    s_ = Sock(nt)
    tc = s_('TexCoord')
    n = s_('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 9.0, 'Detail': 3.0, 'Distortion': 0.8})
    n2 = s_('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 220.0})
    b1 = s_('Bump', {'Strength': 0.4, 'Distance': 0.002, 'Height': n2.outputs[0]})
    bp = s_('Bump', {'Strength': 0.5, 'Distance': 0.025, 'Height': n.outputs[0], 'Normal': b1.outputs[0]})
    nt.links.new(bp.outputs[0], b.inputs['Normal'])
# a soft pillow under the head
pil = ball(
    'Pillow', mat('PillowM', (0.86, 0.86, 0.90), 0.9, **{'Sheen Weight': 0.3, 'Subsurface Weight': 0.15, 'Subsurface Scale': 0.03}), 5
)
P = np.empty(len(pil.vertices) * 3)
pil.vertices.foreach_get('co', P)
P = P.reshape(-1, 3)
sg = lambda v, p: np.sign(v) * np.abs(v) ** p
X, Y, Z = sg(P[:, 0], 0.55) * 0.36, sg(P[:, 1], 0.55) * 0.23, P[:, 2]
edge = 1 - np.clip(np.abs(P[:, 0]) ** 5 + np.abs(P[:, 1]) ** 5, 0, 1) * 0.55
Z = Z * 0.085 * edge
dent = np.exp(-((X / 0.13) ** 2 + ((Y + 0.02) / 0.12) ** 2))
Z -= np.where(Z > 0, 0.055 * dent, 0)
wr = 0.006 * np.sin(np.arctan2(Y + 0.02, X) * 13) * np.exp(-(((np.hypot(X, Y + 0.02) - 0.17) / 0.07) ** 2))
Z += np.where(Z > 0, wr, 0)
pil.vertices.foreach_set('co', np.stack([X, Y, Z], 1).reshape(-1).astype(np.float32))
po = link(bpy.data.objects.new('Pillow', pil))
# light: low sun through a window's shape, sky from the other side, a little lamp glow
gobo = box((-6.4, 0.2, 4.5), (0.02, 2.4, 2.4), mat('Go', (0, 0, 0), 1), 0)
bpy.data.objects.remove(gobo)
sun = light('SPOT', (-4.45, -1.75, 3.58), BED + Vector((0.05, 0.55, 0.75)), 900, (1, 0.68, 0.36), 0.02, 'Sun')
sun.data.spot_size = math.radians(38)
sun.data.spot_blend = 0.25
key_ = light('AREA', (-0.2, -0.8, 3.3), BED + Vector((0, 0.7, 0.8)), 70, (1, 0.78, 0.52), 0.9, 'Key')
cool = light('AREA', (-1.6, 0.6, 3.4), BED + Vector((0, 0.8, 0.8)), 34, (0.55, 0.70, 1), 1.2, 'Cool')
rimL = light('AREA', (-2.3, 3.3, 3.3), BED + Vector((0, 0.7, 0.9)), 34, (1, 0.80, 0.55), 0.5, 'Rim')
beam = bpy.data.materials.new('Beam')
nt = nodes(beam)
nt.nodes.clear()
s_ = Sock(nt)
uv = s_('UVMap')
sp = s_('SeparateXYZ', {0: uv.outputs[0]})
ax_ = math_(s_, 'SUBTRACT', 1, math_(s_, 'ABSOLUTE', math_(s_, 'SUBTRACT', math_(s_, 'MULTIPLY', sp.outputs[0], 2), 1)))
ed = math_(s_, 'POWER', ax_, 1.4)
ln = math_(
    s_,
    'MULTIPLY',
    s_('MapRange', {0: sp.outputs[1], 1: 0, 2: 0.12}).outputs[0],
    s_('MapRange', {0: sp.outputs[1], 1: 0.22, 2: 0.80, 3: 1, 4: 0}, interpolation_type='SMOOTHSTEP').outputs[0],
)
BK_ = s_('Math', {0: math_(s_, 'MULTIPLY', ed, ln), 1: 0.75}, operation='MULTIPLY')
em = s_('Emission', {0: (1, 0.80, 0.52, 1), 1: math_(s_, 'MULTIPLY', BK_.outputs[0], 0.62)})
tr = s_('BsdfTransparent')
mx = s_('AddShader', {0: tr.outputs[0], 1: em.outputs[0]})
s_('OutputMaterial', {0: mx.outputs[0]})
beam.cycles.emission_sampling = 'NONE'
WN = Vector((-1.95, -3.66, 2.15))


def shaft(a, b, w0, w1, name):
    a, b = Vector(a), Vector(b)
    me = bpy.data.meshes.new(name)
    d = (b - a).normalized()
    s = d.cross(Vector((-0.4, -1.6, 2.95)) - (a + b) / 2).normalized()
    me.from_pydata([tuple(a - s * w0), tuple(a + s * w0), tuple(b + s * w1), tuple(b - s * w1)], [], [(0, 1, 2, 3)])
    u = me.uv_layers.new(name='UV')
    [setattr(u.data[i], 'uv', v) for i, v in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
    me.materials.append(beam)
    o = link(bpy.data.objects.new(name, me))
    o.visible_shadow = False
    o.visible_diffuse = False
    return o


for i in range(3):
    shaft((-4.75, -1.5 + 0.50 * i, 4.0 - 0.10 * i), (-3.15 + 0.42 * i, 2.15 + 0.35 * i, 1.55), 0.15, 0.33, 'sh%d' % i)
r = random.Random(6)
dm = ball('dust', emission('dust', (1, 0.82, 0.55), 4)[0], 1)
dust = []
for i in range(170):
    u = r.random()
    c = Vector((-4.4, -1.0, 3.7)).lerp(Vector((-2.4, 2.6, 1.6)), u) + Vector((r.gauss(0, 0.45), r.gauss(0, 0.3), r.gauss(0, 0.4)))
    o = link(bpy.data.objects.new('du', dm))
    dust.append((o, c, r.random() * 6, r.uniform(0.0012, 0.0034)))
RUB = 2.6


def pose(sit, rub, clock, breath, nod=0, look=0, tilt=0):
    p = hero
    p.start()
    up = smooth(0, 1, sit)
    bend = lerp(7, 80, up)
    p.nod('hips', bend)
    for s in 'RL':
        p.nod('thigh.' + s, -bend + 4)
        p.nod('foot.' + s, lerp(38, 26, up))
    p.nod('spine', lerp(1, 5, up) - breath * 0.6)
    p.nod('chest', lerp(3, 7, up) - breath * 1.2)
    p.nod('neck', lerp(9, 2, up) + nod * 0.4)
    p.nod('head', lerp(10, -4, up) + nod * 0.6 + rub * 7)
    ax = lambda b, v: (p.G[b].to_3x3() @ p.rest[b].to_3x3().inverted() @ Vector(v))
    p.turn('neck', ax('neck', (0, 0, 1)), look * 0.4)
    p.turn('head', ax('head', (0, 0, 1)), look * 0.6 + rub * 2.5 * math.sin(clock * 2 * math.pi * RUB * 0.5))
    p.turn('head', ax('head', (0, 1, 0)), tilt)
    for sd, o in (('R', 1), ('L', -1)):
        ch = p.frame_of('chest')
        hd = p.frame_of('head')
        rw = p.rest['hand.' + sd].to_translation()
        dn = Vector((rw.x + o * 0.02, 0.02, rw.z + 0.02)).lerp(Vector((o * 0.15, 0.20, 0.62 * H_)), up)
        eye = next(e for e in p.eye if (e.x > 0) == (o > 0))
        E = hd @ eye
        hb = hd.to_3x3()
        ahead = hb @ Vector((0, 1, 0))
        rd = Vector((math.cos(clock * 2 * math.pi * RUB) * o, 0, math.sin(clock * 2 * math.pi * RUB))) * 0.011
        way = (hb @ Vector((-o * 0.42, -0.12, 0.86))).normalized()
        side = 0 if sd == 'L' else -0.010
        ae = E + ahead * 0.047 + hb @ (rd + Vector((o * side, 0, 0.016))) - way * 0.082  # the fist lands on the lid
        q = smooth(0, 1, rub)
        wr = dn.lerp(ae, q) + ch.to_3x3() @ Vector((o * 0.05, 0.10, 0)) * math.sin(q * math.pi)
        el = (ch.to_3x3() @ Vector((o * 0.75, lerp(-0.35, 0.5, q), -0.7))).normalized()
        p.reach(sd, wr, el)
        fd = Vector((0, 0, -1)).lerp(Vector((-o * 0.25, 0.35, -0.8)), up)
        td = Vector((0, 1, 0)).lerp(Vector((-o * 0.6, 0.7, 0.1)), up)
        p.hand(sd, fd.lerp(way, q), td.lerp(-ahead, q))
        p.fist(sd, lerp(lerp(12, 30, up), 96, q))


H_ = hero.rest['head'].to_translation().z / 1.36
LID = [(0, 1), (1.0, 1), (1.55, 0.55), (1.9, 1), (2.35, 1), (2.95, 0.22), (3.35, 0.95), (3.6, 0.95), (4.25, 0.12), (5.75, 0.05)]


def curve_(K, t):
    if t <= K[0][0]:
        return K[0][1]
    for (a, x), (b, y) in zip(K, K[1:]):
        if t <= b:
            return lerp(x, y, smooth(a, b, t))
    return K[-1][1]


cam = camera(35, 2.8)


def before(f):
    part = max(i for i in range(3) if f >= CUT[i])
    t = (f - CUT[part]) / FPS
    T_ = f / FPS
    br = math.sin(T_ * 2 * math.pi / 3.2)
    for o, c, ph, s in dust:
        o.location = c + Vector(
            (0.10 * math.sin(T_ * 0.5 + ph), 0.08 * math.sin(T_ * 0.4 + ph * 2), 0.06 * math.sin(T_ * 0.6 + ph * 3) - 0.015 * T_)
        )
        o.scale = (s * (0.5 + 0.7 * max(0, math.sin(T_ * 1.3 + ph * 2))),) * 3
        o.hide_render = (o.location - cam.location).length < (1.0 if part == 0 else 2.4)
    rimL.data.energy = 6 if part == 0 else 34
    po.location = BED + Vector((0, 0.83, 0.60))
    po.rotation_euler = (-0.10, 0, 0)
    if part == 0:
        pose(0, 0, 0, br)
        hero.face(blink=1, smile=0.35, open_=0.05 + 0.03 * br)
        SKB['sit'].value = 0
        SKB['breathe'].value = 0.5 + 0.5 * br
        u = ease(-0.6, 2.9, t)
        cam.data.lens = lerp(30, 38, u)
        cam.location = Vector((0.35, -2.1, 3.05)).lerp(Vector((-1.15, -0.75, 2.75)), u)
        aim(cam, BED + Vector((0.12, 0.35, 0.62)))
        cam.data.dof.aperture_fstop = 4
        cam.data.dof.focus_distance = (cam.location - (BED + Vector((0, 0.7, 0.8)))).length
    elif part == 1:  # called by name; the lids fight, a yawn, a look
        lid = curve_(LID, t)
        stir = 8 * math.sin(smooth(0.9, 2.2, t) * math.pi)
        yw = smooth(4.35, 4.9, t) * (1 - smooth(5.25, 5.65, t))
        lk = 14 * smooth(2.6, 3.3, t)
        pose(
            0,
            0,
            0,
            br * 0.6 - 1.6 * yw,
            nod=-3 + 6 * yw * -1,
            look=stir + lk * (1 - yw) * 0.8,
            tilt=5 * math.sin(smooth(0.9, 3.4, t) * math.pi),
        )
        lid = max(lid, 0.92 * yw)
        hero.face(
            blink=lid,
            smile=lerp(0.35, 0.55, smooth(3.8, 4.3, t)) * (1 - yw) + 0.1 * yw,
            open_=0.05 + 0.95 * yw,
            round_=0.75 * yw,
            width=1 - 0.12 * yw,
            browup=0.25 * smooth(2.4, 3, t) + 0.6 * yw,
            worry=0.4 * smooth(1.2, 1.6, t) * (1 - smooth(2.6, 3.2, t)),
            look=(lerp(0, 0.20, smooth(2.7, 3.1, t)), lerp(0.10, 0.0, t / 5)),
            pupil=lerp(0.50, 0.38, smooth(2.6, 4.2, t)),
        )
        SKB['sit'].value = 0
        SKB['breathe'].value = 0.5 + 0.5 * br
        u = ease(-0.5, 6, t)
        F = BED + Vector((0, 0.74, 0.80))
        cam.data.lens = 62
        cam.location = F + Vector((0.62, -0.66, 0.86)).lerp(Vector((0.50, -0.62, 0.74)), u)
        aim(cam, F + Vector((-0.02, 0.02, -0.02)), lerp(-0.10, -0.04, u))
        cam.data.dof.aperture_fstop = 2.4
        cam.data.dof.focus_distance = (cam.location - (F + Vector((0, 0, 0.03)))).length
    else:  # up; both fists to the eyes; two blinks; there you are
        sit = 0.62 + 0.38 * smooth(0, 0.55, t)
        rub = smooth(0.35, 0.75, t) * (1 - smooth(1.85, 2.25, t))
        b2 = max(0, 1 - abs(t - 2.50) / 0.075) + max(0, 1 - abs(t - 2.78) / 0.075)
        sm = smooth(2.35, 3.0, t)
        pose(
            sit,
            rub,
            max(t - 0.35, 0),
            br * 0.4,
            nod=7 * math.sin(smooth(0.1, 0.7, t) * math.pi) + 3 * rub,
            look=10 * smooth(2.4, 3.1, t),
            tilt=-3 * sm,
        )
        hero.face(
            blink=min(1, max(0.95 * (1 - smooth(2.05, 2.35, t)) if t < 2.4 else 0, b2)),
            smile=lerp(-0.05, 1.15, sm),
            open_=0.05 + 0.38 * smooth(2.75, 3.2, t),
            browup=0.7 * sm,
            worry=0.6 * rub,
            look=(0.05, 0.03),
            pupil=0.42,
        )
        SKB['sit'].value = smooth(0, 0.5, sit) if sit < 1 else 1
        SKB['breathe'].value = 0.3
        F = BED + Vector((0, 0.35, 1.20))
        u = ease(-0.3, 3.6, t)
        cam.data.lens = 50
        cam.location = F + Vector((0.42, -2.15, 0.12)).lerp(Vector((0.24, -1.70, 0.04)), u)
        aim(cam, F + Vector((0, 0.05, lerp(-0.03, 0.06, u))))
        cam.data.dof.aperture_fstop = 2.4
        cam.data.dof.focus_distance = 1.75
    lay()
    hero.done()
    bpy.context.view_layer.update()
    if part == 2:
        bpy.context.view_layer.update()
        e = hero.arm.matrix_world @ (hero.frame_of('head') @ hero.eye[0])
        cam.data.dof.focus_distance = (cam.location - e).length - 0.03


setup(spp=12)
flat_exposure()
if __name__ == '__main__':
    run('shot11', 0, L, lambda f: (before(f), before(f)))
