# Shot 8: which beats which. Four blows, each bigger than the last: water over fire, fire over leaves, leaves over storm, storm over water.
from fx import *

S = reset()
g = args()
N = 36
L = N * 4 - 1
w = bpy.data.worlds.new('Dark')
S.world = w
nt = nodes(w)
nt.nodes['Background'].inputs[1].default_value = 1.0
WB = nt.nodes['Background'].inputs[0]
KIND = dict(
    water=dict(c=(0.05, 0.38, 1.0), hot=(0.55, 0.88, 1), dark=(0.002, 0.010, 0.035), sky=(0.004, 0.020, 0.060)),
    fire=dict(c=(1, 0.22, 0.03), hot=(1, 0.72, 0.25), dark=(0.020, 0.005, 0.002), sky=(0.050, 0.012, 0.004)),
    nature=dict(c=(0.12, 0.75, 0.10), hot=(0.75, 1, 0.35), dark=(0.003, 0.016, 0.004), sky=(0.008, 0.042, 0.012)),
    storm=dict(c=(1.0, 0.72, 0.08), hot=(1, 0.95, 0.55), dark=(0.016, 0.010, 0.030), sky=(0.030, 0.018, 0.065)),
)
A_ = dict(
    splash=Actor('splashfin', scale=0.95),
    blaze=Actor('blazehound', scale=0.95, furry=(0.030, 24000, 13)),
    thorn=Actor('thornbeast', scale=1.0),
    volt=Actor('voltjaw', scale=0.90),
)
FIG = [
    ('water', 'splash', 'blaze', 'fire'),
    ('fire', 'blaze', 'thorn', 'nature'),
    ('nature', 'thorn', 'volt', 'storm'),
    ('storm', 'volt', 'splash', 'water'),
]
for m in A_['splash'].mesh.data.materials:
    b = principled(m)
    if m.name.startswith(('M_Body', 'M_Fin')):
        b.inputs['Coat Weight'].default_value = 0.8
        b.inputs['Coat Roughness'].default_value = 0.12
        b.inputs['Roughness'].default_value = 0.38
# the ground: dark rock with a wet shine, cracks glow in the winner's colour
gm = bpy.data.materials.new('Rock')
nt = nodes(gm)
s_ = Sock(nt)
b = principled(gm)
tc = s_('TexCoord')
n1 = s_('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 0.8, 'Detail': 6.0})
v = s_('TexVoronoi', {'Vector': tc.outputs['Object'], 'Scale': 0.9}, feature='DISTANCE_TO_EDGE')
cr = s_('MapRange', {0: v.outputs[0], 1: 0.0, 2: 0.022, 3: 1, 4: 0})
rp = s_('ValToRGB', {0: n1.outputs[0]})
rp.color_ramp.elements[0].color = (0.018, 0.020, 0.028, 1)
rp.color_ramp.elements[1].color = (0.075, 0.075, 0.09, 1)
nt.links.new(rp.outputs[0], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.42
h = s_('Math', {0: n1.outputs[0], 1: cr.outputs[0]}, operation='SUBTRACT')
bp = s_('Bump', {'Strength': 0.6, 'Distance': 0.12, 'Height': h.outputs[0]})
nt.links.new(bp.outputs[0], b.inputs['Normal'])
CRK = s_('Math', {0: cr.outputs[0], 1: 1}, operation='MULTIPLY')
nt.links.new(CRK.outputs[0], b.inputs['Emission Strength'])
gm.cycles.emission_sampling = 'NONE'
gm2 = gm.copy()
gm2.name = 'Rock2'
nt2 = gm2.node_tree
nt2.links.remove(principled(gm2).inputs['Emission Strength'].links[0])
principled(gm2).inputs['Emission Strength'].default_value = 0
ln_ = s_('VectorMath', {0: tc.outputs['Object'], 1: (0, 0, 0)}, operation='DISTANCE')
near = s_('MapRange', {0: ln_.outputs['Value'], 1: 0.3, 2: 3.4, 3: 1, 4: 0})
nt.links.new(math_(s_, 'MULTIPLY', cr.outputs[0], math_(s_, 'POWER', near.outputs[0], 1.6)), CRK.inputs[0])
grid(
    'Ground',
    -14,
    14,
    -6,
    16,
    160,
    130,
    lambda X, Y: 0.10 * (vnoise(X * 0.8, Y * 0.8, 3) - 0.5)
    + np.clip(np.hypot(X / 7, (Y - 1) / 4.5) - 1, 0, 9) ** 1.5 * 2.2 * vnoise(X * 0.5 + 4, Y * 0.5, 8),
    gm,
)
r = random.Random(4)
rk = [ball('rock%d' % i, gm2, 3) for i in range(3)]
dbm = [o[0].data for o in ()]
for k, me in enumerate(rk):
    P = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', P)
    P = P.reshape(-1, 3)
    P *= (0.75 + 0.5 * vnoise(P[:, 0] * 1.3 + k * 7 + 5, P[:, 1] * 1.3 + P[:, 2] * 1.1 + 5, k))[:, None]
    me.vertices.foreach_set('co', P.reshape(-1).astype(np.float32))
for i in range(46):
    a = r.random() * 6.28
    d = r.uniform(4.2, 9)
    o = link(bpy.data.objects.new('rk', rk[i % 3]))
    o.location = (d * math.cos(a) * 1.3, 1 + abs(d * math.sin(a)) if r.random() < 0.9 else -4, r.uniform(-0.2, 0.2))
    k = r.uniform(0.25, 1.1) * (d / 6)
    o.scale = (k, k, k * r.uniform(0.8, 1.7))
    o.rotation_euler = (r.random(), r.random(), r.random() * 6)
# each kind's own stuff
wm = bpy.data.materials.new('Wave')
nt = nodes(wm)
s_ = Sock(nt)
b = principled(wm)
at = s_('Attribute', attribute_name='foam')
mx = s_('Mix', {0: at.outputs['Fac'], 6: (0.010, 0.16, 0.52, 1), 7: (0.75, 0.92, 1, 1)}, data_type='RGBA')
nt.links.new(mx.outputs[2], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.12
b.inputs['Transmission Weight'].default_value = 0.0
b.inputs['Coat Weight'].default_value = 1
b.inputs['Coat Roughness'].default_value = 0.04
em = s_('Mix', {0: at.outputs['Fac'], 6: (0.0, 0.09, 0.40, 1), 7: (0.35, 0.70, 1, 1)}, data_type='RGBA')
nt.links.new(em.outputs[2], b.inputs['Emission Color'])
b.inputs['Emission Strength'].default_value = 0.45
tc = s_('TexCoord')
n = s_('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 5.0, 'Detail': 3.0, 'Distortion': 1.0})
bp = s_('Bump', {'Strength': 0.35, 'Distance': 0.06, 'Height': n.outputs[0]})
nt.links.new(bp.outputs[0], b.inputs['Normal'])
wm.cycles.emission_sampling = 'NONE'
WN, WM = 90, 46
wave = grid('Wave', 0, 1, 0, 1, WN, WM, lambda X, Y: X * 0, wm)
fa = wave.data.attributes.new('foam', 'FLOAT', 'POINT')


def wave_set(front, h, t):
    """A curling wall of water: front is where its face stands, h its height."""
    a = np.linspace(-1, 1, WN)[:, None] * np.ones((1, WM))
    q = np.linspace(0, 1, WM)[None, :] * np.ones((WN, 1))
    prof = h * (0.55 + 0.45 * np.cos(a * 1.25)) * (1 + 0.12 * np.sin(a * 9 + t * 7))
    th = q * 2.5
    x = np.where(q < 0.72, front - 1.9 * (1 - q / 0.72) ** 1.3, front - 0 + 0.55 * prof * np.sin((q - 0.72) / 0.28 * 2.1))
    z = np.where(q < 0.72, prof * (q / 0.72) ** 1.5, prof * (1 - 0.42 * (1 - np.cos((q - 0.72) / 0.28 * 2.1)) * 1.0))
    x = x - 0.55 * a * a
    y = a * 2.2 + 0.5
    x += 0.05 * np.sin(a * 17 + t * 11 + q * 4) * q
    z += 0.05 * np.sin(a * 23 - t * 9) * q * h
    P = np.stack([x, y, z - 0.1], -1).reshape(-1, 3)
    wave.data.vertices.foreach_set('co', P.astype(np.float32).reshape(-1))
    fm = np.clip((q - 0.62) * 3.4 + 0.35 * np.sin(a * 31 + q * 20 + t * 5), 0, 1) * np.clip(q * 2 - 1, 0, 1)
    fa.data.foreach_set('value', fm.reshape(-1).astype(np.float32))
    wave.data.update()


drops = Sparks(230, (0.25, 0.62, 1), 1.0, (2, 7), (0.35, 1.0), (0.007, 0.026), 31, 6, 0.7, 1.2, name='dp')
spray = Sparks(230, (0.65, 0.88, 1), 1.3, (1, 4.5), (0.5, 1.2), (0.006, 0.018), 32, 4, 1.0, 1.4, name='sy')


# fire: licking tongues along a path
def flame_mat(name, strength):
    m = bpy.data.materials.new(name)
    nt = nodes(m)
    nt.nodes.clear()
    s_ = Sock(nt)
    uv = s_('UVMap')
    sp = s_('SeparateXYZ', {0: uv.outputs[0]})
    tc = s_('TexCoord')
    n = s_('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 3.6, 'Detail': 4.0, 'Distortion': 1.4}, noise_dimensions='4D')
    n.inputs['W'].default_value = 0
    n.inputs['W'].keyframe_insert('default_value', frame=0)
    n.inputs['W'].default_value = 22
    n.inputs['W'].keyframe_insert('default_value', frame=L)
    lw = s_('LayerWeight', {0: 0.5})
    ed = math_(s_, 'POWER', math_(s_, 'SUBTRACT', 1, lw.outputs['Facing']), 1.3)
    hv = math_(s_, 'ADD', math_(s_, 'MULTIPLY', n.outputs[0], 1.15), math_(s_, 'MULTIPLY', ed, 0.55))
    hv = math_(s_, 'SUBTRACT', hv, math_(s_, 'MULTIPLY', math_(s_, 'SUBTRACT', 1, sp.outputs[1]), 0.35))
    rp = s_('ValToRGB', {0: hv})
    e = rp.color_ramp.elements
    e[0].position = 0.52
    e[0].color = (0.5, 0.03, 0.0, 1)
    e[1].position = 1.0
    e[1].color = (1, 0.50, 0.10, 1)
    x = e.new(0.74)
    x.color = (1, 0.17, 0.012, 1)
    al = s_('MapRange', {0: hv, 1: 0.50, 2: 0.70})
    em = s_('Emission', {0: rp.outputs[0], 1: strength})
    tr = s_('BsdfTransparent')
    mx = s_('MixShader', {0: al.outputs[0], 1: tr.outputs[0], 2: em.outputs[0]})
    s_('OutputMaterial', {0: mx.outputs[0]})
    m.cycles.emission_sampling = 'NONE'
    linear(nt)
    return m


fmt = flame_mat('Flame', 3.0)
wj = wm.copy()
wj.name = 'Jet'
nt = wj.node_tree
s_ = Sock(nt)
tc = s_('TexCoord')
mp = s_('Mapping', {0: tc.outputs['Object']})
mp.inputs['Scale'].default_value = (0.55, 1.6, 1.6)
n = s_('TexNoise', {'Vector': mp.outputs[0], 'Scale': 3.4, 'Detail': 5.0, 'Distortion': 1.6}, noise_dimensions='4D')
n.inputs['W'].default_value = 0
n.inputs['W'].keyframe_insert('default_value', frame=0)
n.inputs['W'].default_value = 26
n.inputs['W'].keyframe_insert('default_value', frame=L)
linear(nt)
fo = s_('MapRange', {0: n.outputs[0], 1: 0.50, 2: 0.66})
[nt.links.new(fo.outputs[0], x.inputs[0]) for x in nt.nodes if x.type == 'MIX']
bp = next(x for x in nt.nodes if x.type == 'BUMP')
nt.links.new(n.outputs[0], bp.inputs['Height'])
bp.inputs['Strength'].default_value = 0.8
bp.inputs['Distance'].default_value = 0.10
wjets = [Tube('wj%d' % i, wj, 40, 20) for i in range(5)]
jets = [Tube('jet%d' % i, fmt, 34, 18) for i in range(4)]
ember = Sparks(190, (1, 0.42, 0.06), 40, (0.8, 5.5), (0.4, 1.3), (0.007, 0.024), 41, -1.4, 0.6, 1.6, name='em')
# leaves and vines
vm = mat('Vine', (0.045, 0.17, 0.03), 0.55, (0.10, 0.55, 0.05), 0.25)
vines = [Tube('vine%d' % i, vm, 46, 10) for i in range(6)]
lfm = leaf_mat((0.05, 0.22, 0.03), (0.45, 0.80, 0.12))
lf = bpy.data.meshes.new('lf')
lf.from_pydata(
    [
        (0, 0, 0),
        (0.20, 0.22, 0.07),
        (0.27, 0.5, 0.10),
        (0.16, 0.78, 0.05),
        (0, 1.06, -0.08),
        (-0.16, 0.78, 0.05),
        (-0.27, 0.5, 0.10),
        (-0.20, 0.22, 0.07),
        (0, 0.5, 0),
    ],
    [],
    [(0, 1, 2, 8), (2, 3, 4, 8), (4, 5, 6, 8), (6, 7, 0, 8)],
)
lf.shade_smooth()
a_ = lf.attributes.new('Lv', 'FLOAT', 'POINT')
a_.data.foreach_set('value', [0.2, 0.7, 0.9, 1, 1, 0.9, 0.7, 0.5, 0.25])
lf.materials.append(lfm)
leaves = []
for i in range(230):
    o = link(bpy.data.objects.new('lf', lf))
    o.rotation_mode = 'XYZ'
    leaves.append((o, r.random(), r.random() * 6.28, r.uniform(0.15, 1.15), r.uniform(0.05, 0.12), r.random() * 6))
bolts = Arcs(7, (1, 0.62, 0.10), 34, 0.024, 22, 'bolt')
bolts2 = Arcs(6, (0.45, 0.60, 1), 40, 0.008, 12, 'bolt2')
imp_ = Flash((1, 0.9, 0.75), 0.62, 'imp', 1400, 7)
ringG = Ring((1, 0.8, 0.5), 6, 'rg')
debris = Sparks(60, (0.10, 0.10, 0.12), 0.05, (1.5, 5), (0.5, 1.1), (0.02, 0.07), 51, 7, 1.0, 0.8, name='db')
key_ = light('AREA', (-3.4, -3.6, 3.2), (0, 0, 0.8), 300, (1, 0.95, 0.88), 1.6, 'Key')
rimA = light('AREA', (-2.6, 3.6, 2.6), (-0.6, 0, 0.8), 900, (1, 1, 1), 1.2, 'RimA')
rimD = light('AREA', (3.4, 3.0, 2.8), (1.2, 0, 0.8), 700, (1, 1, 1), 1.2, 'RimD')
glow = light('POINT', (0, -0.3, 0.8), (0, 0, 0), 0, (1, 1, 1), 0.4, 'Glow')
bk = bpy.data.materials.new('Back')
nt = nodes(bk)
nt.nodes.clear()
s_ = Sock(nt)
tc = s_('TexCoord')
sp = s_('SeparateXYZ', {0: tc.outputs['Object']})
ds = lambda cx: math_(
    s_,
    'POWER',
    math_(s_, 'SUBTRACT', 1, s_('VectorMath', {0: tc.outputs['Object'], 1: (cx, 0, 0)}, operation='DISTANCE').outputs['Value'], clamp=True),
    2.0,
)
no = s_('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 2.2, 'Detail': 5.0, 'Distortion': 0.8})
nm = s_('MapRange', {0: no.outputs[0], 1: 0.3, 2: 0.7, 3: 0.35, 4: 1.3})
BW = s_('Mix', {6: (0, 0, 0, 1)}, data_type='RGBA')
BD = s_('Mix', {6: (0, 0, 0, 1)}, data_type='RGBA')
nt.links.new(ds(-0.42), BW.inputs[0])
nt.links.new(ds(0.42), BD.inputs[0])
ad = s_('Mix', {0: 1.0}, data_type='RGBA', blend_type='ADD')
nt.links.new(BW.outputs[2], ad.inputs[6])
nt.links.new(BD.outputs[2], ad.inputs[7])
em = s_('Emission', {0: ad.outputs[2], 1: nm.outputs[0]})
s_('OutputMaterial', {0: em.outputs[0]})
bk.cycles.emission_sampling = 'NONE'
bp_ = bpy.data.meshes.new('Back')
bp_.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
bp_.materials.append(bk)
BO = link(bpy.data.objects.new('Back', bp_))
BO.rotation_euler = (math.pi / 2, 0, 0)
BO.location = (0, 17, 3.2)
cam = camera(30, 4.5)
HOW = dict(water=(0.60, 1.0), fire=(0.50, 1.0), nature=(0.55, 1.0), storm=(0.52, 1.0))


def before(f):
    k = min(f // N, 3)
    t = (f - k * N) / FPS
    wk, an, dn, lk = FIG[k]
    W, D = KIND[wk], KIND[lk]
    A, B = A_[an], A_[dn]
    sd = 1 if k % 2 == 0 else -1  # who strikes, from which side
    for n, o in A_.items():
        o.hide(n not in (an, dn))
    WB.default_value = (*[x * 0.5 for x in W['sky']], 1)
    BO.scale = (sd * 17, 9, 1)
    BW.inputs[7].default_value = (*[x * 0.85 for x in W['c']], 1)
    BD.inputs[7].default_value = (*[x * 0.55 for x in D['c']], 1)
    b = principled(gm)
    b.inputs['Emission Color'].default_value = (*W['c'], 1)
    HT = 0.58
    a = t - HT
    wind = smooth(0, 0.30, t)
    st = smooth(0.30, HT, t)
    back = 1 - math.exp(-max(a, 0) * 4.5)
    ax = lerp(-2.35, -2.65, wind) + 1.15 * st**1.3
    A.place((sd * ax, 0, 0.02 + 0.22 * math.sin(st * math.pi)), sd * (math.pi / 2 - 0.42), pitch=-0.10 * wind + 0.16 * st)
    crouch = {'head': ((-14 * wind + 20 * st, 0, 0),), 'chest': ((-9 * wind + 14 * st, 0, 0),)}
    A.act('idle', f * 1.2, crouch, to='attack', mix=smooth(0.12, 0.42, t), to_t=lerp(0, len(A.cache['attack']) - 1, min(t / 1.25, 1)))
    B.place(
        (sd * (1.25 + 0.95 * back), 0.05, 0.02 + max(0, 0.42 * math.sin(min(max(a, 0) / 0.42, 1) * math.pi))),
        sd * (-math.pi / 2 + 0.50),
        pitch=-0.42 * back * math.exp(-max(a - 0.3, 0) * 3),
    )
    B.act('idle', f * 1.4, {'head': ((-10 * wind, 0, 0),)}, to='hit', mix=smooth(-0.03, 0.05, a), to_t=max(a, 0) * 22)
    mx_, mz_ = {'splash': (0.30, 1.36), 'blaze': (0.62, 0.93), 'thorn': (0.8, 0.6), 'volt': (0.72, 0.80)}[an]
    mouth = Vector((sd * (ax + mx_), -0.28 * mx_, 0.02 + 0.22 * math.sin(st * math.pi) + mz_ - 0.12 * wind - 0.05 * st))
    hit = Vector((sd * 0.95, -0.12, 0.85))
    pop = math.exp(-max(a, 0) / 0.13) if a >= 0 else 0
    # nothing on but this blow's own
    wave.hide_render = True
    [setattr(j.o, 'hide_render', True) for j in jets + vines + wjets]
    [setattr(o[0], 'hide_render', True) for o in leaves]
    bolts.set(0, [])
    bolts2.set(0, [])
    drops.set(hit, 9)
    spray.set(hit, 9)
    ember.set(hit, 9)
    if wk == 'water':
        src = mouth
        q = smooth(0.32, HT, t)
        fade = 1 - smooth(0.45, 0.9, a)
        for i, j in enumerate(wjets):
            j.o.hide_render = q <= 0.02 or fade < 0.02
            ph = i * 1.2566
            e = hit + Vector((sd * (0.15 + 0.12 * (i % 3)), 0.34 * math.cos(ph), 0.34 * math.sin(ph)))
            end = src.lerp(e, q)
            us = np.linspace(0, 1, 40)
            P = [
                src.lerp(end, u)
                + Vector((0, math.cos(ph + u * 7.5 - t * 17), math.sin(ph + u * 7.5 - t * 17))) * (0.05 + 0.24 * u)
                + Vector((0, 0, 0.12 * math.sin(u * math.pi)))
                for u in us
            ]
            j.set(P, (0.20 + 0.05 * (i % 2)) * fade, 0.16, t * 4)
        drops.set(hit + Vector((0, 0, 0.05)), a + 0.03)
        spray.set(hit + Vector((sd * 0.1, 0, 0.25)), a - 0.02)
    elif wk == 'fire':
        src = mouth
        q = smooth(0.34, HT, t)
        fade = 1 - smooth(0.42, 0.85, a)
        for i, j in enumerate(jets):
            j.o.hide_render = q <= 0.02 or fade < 0.02
            e = hit + Vector((sd * (0.35 + 0.25 * i % 2), (i - 1.5) * 0.28, (i - 1.5) * 0.16))
            end = src.lerp(e, q)
            us = np.linspace(0, 1, 34)
            P = [
                src.lerp(end, u)
                + Vector(
                    (
                        0,
                        0.10 * math.sin(u * 9 - t * 22 + i * 2) * u,
                        0.10 * math.sin(u * 7 - t * 19 + i * 1.6) * u + 0.16 * math.sin(u * math.pi),
                    )
                )
                for u in us
            ]
            j.set(P, (0.42 + 0.10 * i) * fade * (0.7 + 0.3 * q), 0.12, t * 3)
        ember.set(hit, a + 0.05)
    elif wk == 'nature':
        q = smooth(0.22, HT + 0.05, t)
        fade = 1 - smooth(0.6, 0.95, a) * 0.0
        for i, j in enumerate(vines):
            j.o.hide_render = q <= 0.02
            y0 = (i - 2.5) * 0.34
            s0 = Vector((sd * -1.5, y0 * 1.3 - 0.1, -0.05))
            us = np.linspace(0, q, 46)
            P = []
            for u in us:
                X = lerp(s0.x, sd * 1.45, min(u / 0.78, 1))
                z = 0.95 * math.sin(min(u / 0.78, 1) * math.pi * 0.80) * (1 + 0.25 * math.sin(i * 2.1))
                y = lerp(s0.y, y0 * 0.55, min(u / 0.78, 1))
                if u > 0.70:
                    w_ = (u - 0.70) / 0.30
                    an_ = w_ * 5.2 + i
                    c_ = Vector((sd * (1.30 + 0.95 * back * 0.9), 0.05, 0.55 + 0.12 * i - 0.25))
                    Q = c_ + Vector((math.cos(an_) * 0.55 * sd, math.sin(an_) * 0.55, w_ * 0.35))
                    p = Vector((X, y, z)).lerp(Q, smooth(0, 0.25, w_))
                else:
                    p = Vector((X, y + 0.12 * math.sin(u * 14 + i + t * 6), z))
                P.append(p)
            j.set(P, 0.075, 0, 0)
        for o, u0, ph, sp_, sz, p2 in leaves:
            o.hide_render = False
            u = (u0 + t * 1.15 * sp_) % 1.25
            X = lerp(-3.0, 2.9, u) * sd
            R_ = 0.35 + 0.8 * u0
            o.location = (X, -0.1 + R_ * math.cos(ph + t * 7 + u * 5), 0.95 + R_ * 0.9 * math.sin(ph + t * 7 + u * 5))
            o.rotation_euler = (t * 9 + ph, t * 7 + p2, ph)
            q_ = sz * 2.0 * smooth(0.05, 0.3, t) * (1 - 0.0 * a)
            o.scale = (q_,) * 3
    else:
        src = mouth
        q = 1 if 0.30 < t < 1.12 else 0
        ch = smooth(0.05, 0.35, t)
        P = (
            [
                (src + Vector((0, 0.12 * (i - 3), 0)), hit + Vector((sd * (0.3 + 0.2 * (i % 3)), (i - 3) * 0.16, 0.18 * (i % 4) - 0.3)))
                for i in (1, 3, 5)
            ]
            + [(Vector((sd * (1.0 + 0.35 * (i - 2)), 0.6, 5)), hit + Vector((sd * 0.18 * i, 0, 0.35))) for i in (0, 2)]
            if q and t > HT - 0.10
            else []
        )
        bolts.set(f, P, 0.05, (1 if a < 0.12 else 0.75) * (1 - smooth(0.35, 0.55, a)) if P else 0)
        rr = random.Random(f // 2 + 5)
        c_ = src if a < 0.0 else Vector(B.root.location) + Vector((0, 0, 0.75))
        bolts2.set(
            f,
            [
                (
                    c_ + Vector((rr.gauss(0, 0.35), rr.gauss(-0.1, 0.3), rr.gauss(0, 0.4))),
                    c_ + Vector((rr.gauss(0, 0.7), rr.gauss(-0.2, 0.4), rr.gauss(0.1, 0.6))),
                )
                for _ in range(6)
            ],
            0.10,
            ch if a < 0 else 1 - smooth(0.4, 0.8, a),
        )
        ember.set(hit, 9)
        drops.set(hit, a)
    key_.location = (-sd * 3.4, -3.6, 3.2)
    aim(key_, (0, 0, 0.8))
    rimA.location = (-sd * 2.9, 3.4, 2.6)
    aim(rimA, (-sd * 1.2, 0, 0.8))
    rimA.data.color = W['hot']
    rimD.location = (sd * 3.6, 3.0, 2.8)
    aim(rimD, (sd * 1.4, 0, 0.8))
    rimD.data.color = D['hot']
    rimA.data.energy = 900 + 900 * st
    glow.data.color = W['c']
    glow.location = hit + Vector((-sd * 0.35, -0.55, 0.25))
    glow.data.energy = 140 * smooth(0.25, HT, t) + 1100 * pop + 110 * smooth(0, 0.1, a) * (1 - smooth(0.5, 0.9, a))
    CRK.inputs[1].default_value = 9 * pop + 3.2 * smooth(-0.02, 0.06, a) * (1 - 0.6 * smooth(0.3, 0.9, a))
    ln_.inputs[1].default_value = (hit.x, hit.y, 0)
    u = ease(-0.2, 1.6, t)
    sh = 0.10 * math.exp(-max(a, 0) * 6) if a >= 0 else 0
    cam.location = Vector((sd * lerp(-0.95, 0.35, u), lerp(-4.9, -4.25, u), lerp(0.75, 0.95, u))) + Vector(
        (sh * math.sin(t * 83), 0, sh * math.cos(t * 97))
    )
    aim(cam, (sd * lerp(-0.55, 0.55, ease(0.15, 0.85, t)), 0, 0.92), sd * lerp(0.07, -0.05, u))
    cam.data.dof.focus_distance = (cam.location - Vector((sd * lerp(-1.6, 1.3, smooth(0.35, 0.7, t)), 0, 0.8))).length
    imp_.set(hit, (1.25 if wk != 'nature' else 0.8) * pop)
    ringG.set(Vector((hit.x, hit.y, 0.12)), 0.3 + 3.6 * (1 - math.exp(-max(a, 0) * 4)), max(0, 0.55 - a * 1.4) if a >= 0 else 0)
    debris.set(hit - Vector((0, 0, 0.7)), a, 0)


setup(spp=10)
if __name__ == '__main__':
    run('shot8', 0, L, lambda f: (before(f), before(f)))
