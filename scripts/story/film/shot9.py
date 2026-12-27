# Shot 9: five gyms, one champion. a past the five gyms' signs in the dark, each lighting up; b the summit at sunrise.
from fx import *
from hero import Hero
import crest as CR

S = reset()
g = args()
CUT = [0, 70, 158]
L = CUT[-1] - 1
COL = [(0.16, 0.80, 0.20), (0.06, 0.34, 1.0), (1.0, 0.20, 0.05), (1.0, 0.62, 0.06), (0.46, 0.16, 1.0)]
w = bpy.data.worlds.new('Sky')
S.world = w
nt = nodes(w)
nt.nodes.clear()
s_ = Sock(nt)
tc = s_('TexCoord')
sp = s_('SeparateXYZ', {0: tc.outputs['Generated']})
mr = s_('MapRange', {0: sp.outputs[2], 1: -0.10, 2: 0.75})
rp = s_('ValToRGB', {0: mr.outputs[0]})
e = rp.color_ramp.elements
e[0].color = (1.0, 0.36, 0.10, 1)
e[1].color = (0.025, 0.05, 0.20, 1)
for p, c in ((0.12, (1.0, 0.52, 0.16)), (0.20, (0.98, 0.56, 0.34)), (0.34, (0.62, 0.40, 0.52)), (0.55, (0.16, 0.17, 0.40))):
    x = e.new(p)
    x.color = (*c, 1)
SD = Vector((0.10, 1, 0.085)).normalized()
dt = s_('VectorMath', {0: tc.outputs['Generated'], 1: tuple(SD)}, operation='DOT_PRODUCT')
gl = math_(s_, 'POWER', math_(s_, 'MAXIMUM', dt.outputs['Value'], 0), 26)
gl2 = math_(s_, 'POWER', math_(s_, 'MAXIMUM', dt.outputs['Value'], 0), 1100)
ad = s_('Mix', {0: 1.0, 6: rp.outputs[0]}, data_type='RGBA', blend_type='ADD')
gc = s_('Mix', {0: gl, 6: (0, 0, 0, 1), 7: (1.1, 0.52, 0.18, 1)}, data_type='RGBA')
nt.links.new(gc.outputs[2], ad.inputs[7])
ad2 = s_('Mix', {0: 1.0}, data_type='RGBA', blend_type='ADD')
nt.links.new(ad.outputs[2], ad2.inputs[6])
gd = s_('Mix', {0: gl2, 6: (0, 0, 0, 1), 7: (26, 16, 8, 1)}, data_type='RGBA')
ad2.clamp_result = False
nt.links.new(gd.outputs[2], ad2.inputs[7])
BG = s_('Background', {0: ad2.outputs[2], 1: 1.0})
s_('OutputWorld', {0: BG.outputs[0]})
# ---- a: the five signs, far from the summit
OA = Vector((0, -400, 0))
NAMES = ['gym-first', 'gym-tide', 'gym-ember', 'gym-gale', 'gym-star']
A_objs = []
fl = mat('Floor', (0.012, 0.014, 0.022), 0.16, **{'Coat Weight': 0.5})
fo = box((OA.x, OA.y + 2, -0.05), (40, 20, 0.1), fl, 0)
A_objs.append(fo)
cg = mat('Gold', (1.0, 0.52, 0.13), 0.22, **{'Metallic': 1.0})
cd = mat('Dark', (0.35, 0.16, 0.05), 0.35, **{'Metallic': 1.0})
CRS = []
SPOTS = []
stone = mat('Ped', (0.05, 0.055, 0.075), 0.4)
XG = [(i - 2) * 2.05 for i in range(5)]
for i, nme in enumerate(NAMES):
    x = OA.x + XG[i]
    y = OA.y + 0.16 * abs(i - 2) ** 2 * -1 + 0.6
    ms = bevel(imp('battle/arena/%s.glb' % nme), 0.008)
    A_objs += put(ms, (x, y, 1.02), 0, 0.60)
    A_objs += [cyl((x, y, 0.24), 0.62, 0.48, stone, 64, 0.03), cyl((x, y, 0.50), 0.66, 0.05, cg, 64, 0.015)]
    o, en, eb = CR.make(i, COL[i], cg, cd)
    o.scale = (0.0001,) * 3
    CRS.append((o, en, eb, Vector((x, y - 0.62, 0.80))))
    sl = light('SPOT', (x + 0.2, y - 2.1, 4.2), (x, y, 1.3), 0, tuple(0.45 + 0.55 * v for v in COL[i]), 0.12, 'sp%d' % i)
    sl.data.spot_size = math.radians(44)
    sl.data.spot_blend = 0.6
    bk = light('AREA', (x, y + 1.5, 2.6), (x, y, 1.5), 0, COL[i], 0.6, 'bk%d' % i)
    SPOTS.append((sl, bk))
burst = [Sparks(46, COL[i], 60, (0.6, 2.4), (0.4, 1.0), (0.005, 0.013), 60 + i, 1.0, 0.7, name='gs%d' % i) for i in range(5)]
frontA = light('AREA', (OA.x, OA.y - 6, 3.5), (OA.x, OA.y, 1.2), 0, (0.6, 0.7, 1), 4, 'FrontA')
HALO = []
for i in range(5):  # a haze of the sign's own colour behind it, with a few soft rays
    hm = bpy.data.materials.new('Halo%d' % i)
    nt = nodes(hm)
    nt.nodes.clear()
    s_ = Sock(nt)
    tc = s_('TexCoord')
    ln = s_('VectorMath', {0: tc.outputs['Object']}, operation='LENGTH').outputs['Value']
    sp = s_('SeparateXYZ', {0: tc.outputs['Object']})
    an = math_(s_, 'ARCTAN2', sp.outputs[1], sp.outputs[0])
    ry = math_(s_, 'POWER', math_(s_, 'ABSOLUTE', math_(s_, 'SINE', math_(s_, 'ADD', math_(s_, 'MULTIPLY', an, 5.5), i * 1.3))), 3)
    fall = math_(s_, 'POWER', math_(s_, 'SUBTRACT', 1, ln, clamp=True), 2.2)
    g_ = math_(s_, 'MULTIPLY', fall, math_(s_, 'ADD', 0.55, math_(s_, 'MULTIPLY', ry, 0.45)))
    st = s_('Math', {0: g_, 1: 0}, operation='MULTIPLY')
    em = s_('Emission', {0: (*COL[i], 1), 1: st.outputs[0]})
    tr = s_('BsdfTransparent')
    ad_ = s_('AddShader', {0: tr.outputs[0], 1: em.outputs[0]})
    s_('OutputMaterial', {0: ad_.outputs[0]})
    hm.cycles.emission_sampling = 'NONE'
    me = bpy.data.meshes.new('Halo')
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(hm)
    o = link(bpy.data.objects.new('Halo', me))
    o.rotation_euler = (math.pi / 2, 0, 0)
    o.scale = (2.5, 2.5, 1)
    o.location = (OA.x + XG[i], OA.y + 2.2 + 0.05 * i, 1.7)
    o.visible_shadow = False
    o.visible_diffuse = False
    HALO.append((st, o, Vector((OA.x + XG[i], OA.y - 0.16 * abs(i - 2) ** 2 + 0.6, 1.62))))
    A_objs.append(o)
# ---- b: the summit
snow = bpy.data.materials.new('Summit')
nt = nodes(snow)
s_ = Sock(nt)
b = principled(snow)
ge = s_('NewGeometry')
sp = s_('SeparateXYZ', {0: ge.outputs['Normal']})
tc = s_('TexCoord')
n = s_('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 1.7, 'Detail': 7.0})
v = math_(s_, 'ADD', sp.outputs[2], math_(s_, 'MULTIPLY', math_(s_, 'SUBTRACT', n.outputs[0], 0.5), 0.55))
k = s_('MapRange', {0: v, 1: 0.70, 2: 0.84})
mx = s_('Mix', {0: k.outputs[0], 6: (0.095, 0.085, 0.095, 1), 7: (0.86, 0.90, 0.98, 1)}, data_type='RGBA')
nt.links.new(mx.outputs[2], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.75
b.inputs['Subsurface Weight'].default_value = 0.0
n2 = s_('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 9.0, 'Detail': 5.0})
bp = s_('Bump', {'Strength': 0.5, 'Distance': 0.06, 'Height': n2.outputs[0]})
nt.links.new(bp.outputs[0], b.inputs['Normal'])


def top(X, Y):
    d = np.hypot(X / 3.6, (Y + 0.4) / 2.5)
    return 0.16 * (vnoise(X * 0.7 + 2, Y * 0.7, 5) - 0.5) - np.clip(d - 1, 0, 99) ** 1.15 * 4.2 * (
        0.55 + 0.9 * vnoise(X * 0.55 + 6, Y * 0.55, 9, 6, 0.55)
    )


grid('Top', -22, 22, -14, 20, 260, 220, top, snow)
hz = lambda x, y: float(top(np.array([float(x)]), np.array([float(y)]))[0])
pk = lambda X, Y: -36 + sum(
    np.exp(-((np.hypot(X - a, Y - b_) / c) ** 1.25)) * h
    for a, b_, c, h in ((-150, 330, 46, 62), (-60, 470, 60, 58), (120, 380, 44, 52), (230, 480, 70, 70), (-280, 520, 80, 76))
) * (0.7 + 0.6 * vnoise(X * 0.03, Y * 0.03, 21, 5, 0.55))
pm = mat('Peaks', (0.10, 0.10, 0.17), 1, (0.42, 0.24, 0.26), 0.20)
pm.cycles.emission_sampling = 'NONE'
grid('Peaks', -420, 420, 220, 620, 220, 110, pk, pm, cut=-34)
cm = cloud_mat((0.75, 0.36, 0.22), 0.32, (1, 0.86, 0.80))
cs = [cloud('C%d' % i, 90 + i, cm, 1, 0.30 + 0.05 * (i % 3), 30) for i in range(5)]
r = random.Random(12)
cl = []
for i in range(150):
    y = 22 + 560 * r.random() ** 1.4
    x = r.uniform(-1, 1) * (30 + y * 0.85)
    wd = r.uniform(0.16, 0.34) * (40 + y * 0.55)
    o = link(bpy.data.objects.new('c', cs[r.randrange(5)]))
    o.location = (x, y, -24 - r.random() * 6 - y * 0.012)
    o.scale = (wd * 1.25, wd * 0.9, wd * 0.42)
    o.rotation_euler.z = r.random() * 6
    cl.append((o, x))
for i in range(9):
    o = link(bpy.data.objects.new('c', cs[r.randrange(5)]))
    wd = r.uniform(70, 150)
    o.location = (r.uniform(-330, 330), r.uniform(420, 640), r.uniform(60, 150))
    o.scale = (wd, wd * 0.5, wd * 0.22)
    cl.append((o, o.location.x))
sunB = light('SUN', tuple(SD * 100), (0, 0, 0), 5.5, (1, 0.62, 0.30), 0.02, 'SunB')
fillB = light('AREA', (-3, -7, 4), (0, 0, 0.8), 260, (0.62, 0.70, 1), 4, 'FillB')
rimB = light('AREA', (4, 4, 3), (0, 0, 0.8), 0, (1, 0.7, 0.4), 2, 'RimB')
hero = Hero((0, 0, 0), math.pi)
TE = [
    ('blazehound', (-1.55, 0.35), 0.35, 0.92, (0.026, 16000, 11)),
    ('cinderpup', (-0.72, -0.25), 0.25, 0.78, (0.017, 14000, 11)),
    ('driplet', (0.62, -0.30), -0.2, 0.78, None),
    ('vinelet', (1.18, 0.05), -0.35, 0.80, None),
    ('voltjaw', (2.05, 0.45), -0.35, 0.86, None),
    ('splashfin', (-2.55, 0.75), 0.45, 0.95, None),
]
team = [(Actor(n_, (x, y, hz(x, y)), math.pi + a, k_, f_), i) for i, (n_, (x, y), a, k_, f_) in enumerate(TE)]
fire(team[1][0], L=L + 1)
flake = ball('fl', emission('fl', (1, 0.80, 0.55), 3.5)[0], 1)
sn = []
for i in range(240):
    o = link(bpy.data.objects.new('f', flake))
    sn.append((o, Vector((r.uniform(-6, 6), r.uniform(-4, 6), r.uniform(-0.5, 4.5))), r.random() * 6, r.uniform(0.004, 0.011)))
B_vis = [bpy.data.objects[n_] for n_ in ('Top', 'Peaks')] + [o for o, _ in cl] + [a.mesh for a, _ in team] + [hero.mesh]
cam = camera(30, 3.5)
cam.data.clip_end = 3000


def before(f):
    part = 0 if f < CUT[1] else 1
    t = (f - CUT[part]) / FPS
    for o in B_vis:
        o.hide_render = part == 0
    for o in A_objs:
        o.hide_render = part == 1
    for o, *_ in sn:
        o.hide_render = part == 0
    if part == 0:
        hero.mo.hide_render = hero.lip.hide_render = True
        BG.inputs[1].default_value = 0
        sunB.data.energy = 0
        fillB.data.energy = 0
        frontA.data.energy = 26
        x = lerp(-5.4, 1.0, ease(-0.25, 2.75, t)) if t < 9 else 0
        u = ease(1.9, 2.95, t)
        for i, (o, en, eb, p) in enumerate(CRS):
            a = t - (0.22 + 0.42 * i)
            on = a > 0
            pop = math.exp(-a / 0.16) if on else 0
            s = (1 + 0.35 * math.exp(-a * 6) * math.cos(a * 14) - math.exp(-a * 16)) if on else 0
            o.scale = (max(0.46 * s, 0.0001),) * 3
            o.location = p + Vector((0, 0, 0.02 * math.sin(t * 2 + i)))
            o.rotation_euler = (math.pi / 2, 0, math.radians(80 * math.exp(-max(a, 0) * 4.5) * math.cos(max(a, 0) * 4)))
            eb.inputs[1].default_value = 2 + 10 * pop
            principled(en).inputs['Emission Strength'].default_value = 0.35 + 3 * pop
            SPOTS[i][0].data.energy = (1100 + 1500 * pop) * smooth(0, 0.12, a)
            SPOTS[i][1].data.energy = (300 + 300 * pop) * smooth(0, 0.12, a)
            burst[i].set(p, a)
            HALO[i][0].inputs[1].default_value = (0.65 + 1.5 * pop) * smooth(0, 0.15, a)
        cx = OA.x + lerp(-3.2, 0.0, ease(-0.2, 2.3, t))
        cam.data.lens = lerp(40, 28, ease(1.2, 2.7, t))
        cam.location = (cx + 0.4 * (1 - ease(0, 2.3, t)), OA.y + lerp(-4.3, -7.4, ease(0.9, 2.7, t)), lerp(1.35, 1.75, ease(0.9, 2.7, t)))
        aim(cam, (OA.x + lerp(-3.9, 0, ease(-0.1, 2.1, t)), OA.y, lerp(1.45, 1.62, ease(0.9, 2.7, t))), lerp(0.05, 0, ease(0, 2.5, t)))
        cam.data.dof.aperture_fstop = 4
        cam.data.dof.focus_distance = (cam.location - Vector((cx, OA.y + 0.4, 1.3))).length
        for st, o, p in HALO:
            d = (p - cam.location).normalized()
            o.location = p + d * 1.7
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = (-d).to_track_quat('Z', 'Y')  # always right behind its sign
    else:
        BG.inputs[1].default_value = 1.0
        sunB.data.energy = 5.5
        fillB.data.energy = 260
        frontA.data.energy = 0
        for sl, bk in SPOTS:
            sl.data.energy = 0
            bk.data.energy = 0
        for o, x in cl:
            o.location.x = x + 1.6 * t
        for o, p, ph, s in sn:
            q = p + Vector(
                (1.1 * t + 0.12 * math.sin(t * 2 + ph), 0.1 * math.sin(t * 1.3 + ph), -0.12 * t + 0.1 * math.sin(t * 1.7 + ph * 2))
            )
            q.x = (q.x + 6) % 12 - 6
            o.location = q
            o.scale = (s * (0.5 + 0.6 * abs(math.sin(t * 2 + ph))),) * 3
        arm = ease(1.05, 1.75, t)
        hero.root.location = (0, 0, hz(0, 0))
        hero.start('idle', f * 0.8)
        hero.nod('chest', -6 * arm)
        hero.nod('head', -8 * arm)
        c = hero.rest['upper_arm.R'].to_translation()
        H = hero.G['hand.R'].to_translation()
        hero.reach('R', H.lerp(c + Vector((0.12, 0.06, 0.62)), arm) + Vector((0.22, 0.10, 0)) * math.sin(arm * math.pi), (1, -0.1, -0.2))
        hero.hand('R', (0, 0, 1), (-0.4, -0.8, 0), arm)
        hero.fist('R', 95 * arm, 40 * arm)
        hero.face()
        hero.done()
        hero.mo.hide_render = hero.lip.hide_render = True
        for a, i in team:
            ph = i * 7
            up = ease(1.2 + 0.07 * i, 1.7 + 0.07 * i, t)
            a.act('idle', f * 1.1 + ph, {'head': ((-16 * up, 0, 0),)})
            x, y = TE[i][1]
            a.place(
                (
                    x,
                    y,
                    hz(x, y)
                    + 0.10 * max(0, math.sin((t - 1.6 - 0.05 * i) * 9)) * (t > 1.6 + 0.05 * i) * (t < 1.95 + 0.05 * i) * (i in (1, 2, 3)),
                )
            )
        u = ease(-0.5, 4.0, t)
        cam.data.lens = lerp(30, 27, u)
        cam.location = (lerp(-1.1, 0.25, u), lerp(-4.1, -5.9, u), lerp(0.75, 1.55, u))
        aim(cam, (lerp(-0.1, 0, u), 0, lerp(1.05, 1.25, u)))
        cam.data.dof.aperture_fstop = 5.6
        cam.data.dof.focus_distance = (cam.location - Vector((0, 0, 1))).length


setup(spp=10)
flat_exposure()
if __name__ == '__main__':
    run('shot9', 0, L, lambda f: (before(f), before(f)))
