# Shot 2: the fall. Three titans on the headland, the bay before them; the star crosses the sky and strikes the summit.
from plants import *
from air import *

S = reset()
g = args()
L = 100
HIT = 80
world(1.0, math.radians(float(g('--rot', '48'))), 0.55)
r = random.Random(11)
# summit and island
PK = Vector((-20, 430, 74))


def isl(X, Y):
    d = np.hypot((X + 20) / 165, (Y - 440) / 80)
    base = np.clip(1 - d, 0, 1) ** 0.8 * 34
    pk = np.exp(-((np.hypot(X + 20, (Y - 430) * 1.15) / 40) ** 1.25)) * 86
    rid = 0.62 + 0.76 * vnoise(X * 0.035 + 4, Y * 0.035, 21, 6, 0.55)
    s = np.exp(-((np.hypot(X + 88, Y - 425) / 34) ** 2)) * 26 + np.exp(-((np.hypot(X - 62, Y - 440) / 38) ** 2)) * 22
    return -24 + (base + pk + s) * rid


im = bpy.data.materials.new('IsleM')
nt = nodes(im)
b = principled(im)
gm_ = nt.nodes.new('ShaderNodeNewGeometry')
sp_ = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(gm_.outputs['Position'], sp_.inputs[0])
rp = nt.nodes.new('ShaderNodeValToRGB')
mr = nt.nodes.new('ShaderNodeMapRange')
mr.inputs['From Min'].default_value = -24
mr.inputs['From Max'].default_value = 70
nt.links.new(sp_.outputs[2], mr.inputs[0])
nt.links.new(mr.outputs[0], rp.inputs[0])
e = rp.color_ramp.elements
e[0].color = (0.05, 0.10, 0.09, 1)
e[1].color = (0.75, 0.82, 0.95, 1)
x = e.new(0.45)
x.color = (0.07, 0.12, 0.16, 1)
x = e.new(0.68)
x.color = (0.14, 0.19, 0.28, 1)
x = e.new(0.80)
x.color = (0.6, 0.68, 0.82, 1)
nt.links.new(rp.outputs[0], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.85
b.inputs['Emission Color'].default_value = (0.010, 0.034, 0.085, 1)
b.inputs['Emission Strength'].default_value = 0.45
im.cycles.emission_sampling = 'NONE'
grid('Isle', -200, 170, 350, 540, 300, 160, isl, im, cut=-23.5)
grid('Sea', -900, 900, 3, 1500, 2, 2, lambda X, Y: X * 0 - 22, sea_mat(0.05, 0.8, stretch=(1, 2.4, 1), rough=0.12))
warm = [emission('W%d' % i, c, s_)[0] for i, (c, s_) in enumerate((((1, 0.45, 0.14), 40), ((1, 0.62, 0.28), 55), ((0.45, 0.8, 1), 30)))]
dots = [ball('dot%d' % i, m, 1) for i, m in enumerate(warm)]
for i in range(130):
    c = r.choice(((-95, 14), (-60, 12), (40, 20), (78, 12), (-20, 30)))
    x = r.gauss(*c)
    y = r.uniform(362, 400)
    z = float(isl(np.array([x]), np.array([y]))[0])
    if z < -22.6 or z > 8:
        continue
    o = link(bpy.data.objects.new('v', dots[r.choice((0, 0, 1, 1, 2))]))
    o.location = (x, y, z + 0.9)
    o.scale = (r.uniform(0.22, 0.5),) * 3
# clouds, in three rows
cm = cloud_mat()
cs = [cloud('C%d' % i, 40 + i, cm, 1, 0.34 + 0.06 * (i % 3), 30) for i in range(6)]
for i in range(26):
    row = i % 3
    y = (640, 950, 1300)[row]
    x = r.uniform(-1, 1) * y * 0.95
    if abs(x / y + 0.045) < 0.17:
        continue
    o = link(bpy.data.objects.new('c', cs[i % 6]))
    w = (130, 230, 420)[row] * r.uniform(0.7, 1.4)
    o.location = (x, y + r.uniform(-40, 40), (-20, 4, 20)[row] + r.random() ** 2.5 * y * 0.10)
    o.scale = (w, w * 0.6, w * 0.72)
    o.rotation_euler.z = r.choice((0, math.pi)) + r.uniform(-0.3, 0.3)
for x, y, z, w in ((205, 560, 190, 120), (-270, 600, 150, 150), (330, 680, 120, 190), (70, 560, 112, 70), (-150, 520, 86, 70)):
    o = link(bpy.data.objects.new('c', cs[r.randrange(6)]))
    o.location = (x, y, z)
    o.scale = (w, w * 0.6, w * 0.42)
# the headland and the three who watch
hill = (
    lambda X, Y: 0.12 * vnoise(X * 0.8 + 3, Y * 0.8, 5)
    - 0.06
    - 0.03 * np.clip(np.hypot(X, Y) - 1.4, 0, 9) ** 1.4
    - np.clip(Y - 0.95 + 0.25 * np.sin(X * 1.7), 0, 9) ** 1.6 * 1.6
)
hz = lambda x, y: float(hill(np.array([x]), np.array([y]))[0])
grid('Hill', -7, 7, -4.5, 3, 220, 130, hill, mat('Soil', (0.012, 0.03, 0.016), 0.9))
gm = grass_mat()
petal = mat('Petal', (0.55, 0.68, 0.95), 0.5)
core = mat('Core', (1, 0.75, 0.3), 0.5)
cl = [grass_clump('G%d' % i, i, mats=[gm, petal, core], flowers=(3 if i == 2 else 0), h=0.19 + 0.02 * (i % 4)) for i in range(8)]
for i in range(6500):
    x = r.uniform(-4.2, 4.2)
    y = r.uniform(-2.7, 1.6)
    o = link(bpy.data.objects.new('g', cl[r.randrange(8) if r.random() < 0.35 else r.choice((0, 1, 3, 4, 6, 7))]))
    o.location = (x, y, hz(x, y) - 0.01)
    k = r.uniform(0.5, 1.1)
    if min(math.hypot(x - a, y - b_) for a, b_ in ((-1.15, 0), (-0.28, 0.12), (0.45, -0.02))) < 0.30:
        k *= 0.35
    o.scale = (k, k, k)
    o.rotation_euler = (r.uniform(-0.1, 0.1), r.uniform(-0.1, 0.1), r.random() * 6.28)
A = Vector((330, 520, 330))


def star_at(t):  # seconds -> place; it speeds up
    u = max(0, (t - 0.15) / (HIT / FPS - 0.15))
    u = u**1.55
    p = A.lerp(PK, u)
    p.z += 60 * math.sin(u * math.pi) * 0.9
    return p


names = (
    ('driplet', (-1.15, 0, 0), 190, 1.0, 0.0),
    ('cinderpup', (-0.28, 0.12, 0), 172, 1.0, 0.3),
    ('vinelet', (0.45, -0.02, 0), 165, 1.02, 0.6),
)
T = []
for nm, loc, yaw, sc, ph in names:
    ti = Titan(nm, (loc[0], loc[1], hz(loc[0], loc[1]) - 0.02), math.radians(yaw), sc)
    T.append(ti)
    sg = 1 if nm != 'vinelet' else 1
    ax = ti.arm.data.bones['head'].matrix_local.to_3x3()
    xw = ax.inverted() @ Vector((1, 0, 0))
    zw = ax.inverted() @ Vector((0, 0, 1))

    def off(f, ti=ti, xw=xw, zw=zw, yaw=yaw, ph=ph, nm=nm):
        t = f / FPS
        p = star_at(max(0, t - 0.12 - 0.1 * ph)) - Vector((loc[0], loc[1], 0.6))
        az = math.degrees(math.atan2(p.x, -p.y)) - yaw
        az = (az + 180) % 360 - 180
        el = math.degrees(math.atan2(p.z, math.hypot(p.x, p.y)))
        az = max(-50, min(50, az))
        jump = max(0, math.sin((t - HIT / FPS - 0.05) * 9)) if t > HIT / FPS + 0.05 else 0
        q = Quaternion(zw, math.radians(az * 0.75)) @ Quaternion(xw, math.radians(-el * 0.62))
        e = [math.degrees(v) for v in q.to_euler()]
        d = {'head': (e, None, None)}
        if nm == 'cinderpup':
            w = math.sin(t * 13)
            d['tail.1'] = ((0, 0, 20 * w), None, None)
            d['tail.2'] = ((0, 0, 14 * math.sin(t * 13 - 0.7)), None, None)
            d['ear.L'] = ((0, 0, -14 * smooth(0.6, 1.6, t)), None, None)
            d['ear.R'] = ((0, 0, 14 * smooth(0.6, 1.6, t)), None, None)
        return d

    ti.bake(range(0, L + 1), off, idle_speed=0.9, phase=ph)
    for m in ti.materials().values():
        m.cycles.emission_sampling = 'NONE'
fire(T[1], L=L)
if '--nofur' not in sys.argv:
    fur(T[1], length=0.019, count=14000, kids=12)
for s_ in ('L', 'R'):
    l = light('POINT', (0, 0, 0), (0, 0, -1), 0.8, (1, 0.42, 0.12), 0.05, 'Ear' + s_)
    l.parent = T[1].arm
    l.parent_type = 'BONE'
    l.parent_bone = 'fire.' + s_
# the star: a white-hot head, its tail, sparks, and the light it throws
hm, he = emission('Head', (1, 0.86, 0.58), 220)
head = link(bpy.data.objects.new('Star', ball('Star', hm, 3)))
tail = Tube('Tail', trail_mat('TailM', (1, 0.52, 0.16), 26), 48)
tail2 = Tube('Tail2', trail_mat('TailH', (1, 0.75, 0.4), 3.0, 2.5), 48)
sm = [ball('sp%d' % i, emission('sp%d' % i, c, 60)[0], 1) for i, c in enumerate(((1, 0.7, 0.3), (1, 0.9, 0.65), (1, 0.5, 0.2)))]
sparks = []
for i in range(150):
    o = link(bpy.data.objects.new('sp', sm[i % 3]))
    sparks.append((o, r.uniform(0.2, HIT / FPS), Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))) * 7, r.uniform(0.35, 1.1)))
sl = light('POINT', A, (0, 0, 0), 1, (1, 0.66, 0.32), 6, 'StarL')
key_ = light('AREA', (3, 2.6, 3), (0, 0, 0.3), 0, (1, 0.66, 0.34), 1.2, 'StarK')
light('SUN', (-300, -120, 260), (0, 430, 0), 0.34, (0.58, 0.76, 1), 0.02, 'Moon')
light('AREA', (-3.8, 1.8, 2.6), (-0.3, 0, 0.4), 130, (0.6, 0.8, 1), 1.0, 'MoonK')
cloud_light([o for o in bpy.data.objects if o.name.split('.')[0] == 'c'], (-900, 300, 420), (0, 800, 60), 1.3)
cam = camera(24, 4.0, 4.2)


def before(f):
    t = f / FPS
    p = star_at(min(t, HIT / FPS))
    h = smooth(HIT - 1, HIT + 3, f)
    head.location = p
    head.scale = (3.4 * (1 + 0.08 * math.sin(f * 2.3)) * (1 - h) + 0.001,) * 3
    ts = np.linspace(max(0, min(t, HIT / FPS) - 1.6), min(t, HIT / FPS) + 1e-3, 48)
    pts = [star_at(x) for x in ts]
    fade = 1 - smooth(HIT, HIT + 14, f)
    tail.set(pts, 4.4 * fade + 0.01, 0.05, t)
    tail2.set(pts, 13 * fade + 0.01, 0.12, t)
    for o, t0, v, life in sparks:
        a = (t - t0) / life
        on = 0 < a < 1
        o.scale = (0.55 * (1 - a) * (1 + 0.5 * math.sin(f * 3 + t0 * 50)) if on else 0,) * 3
        o.location = star_at(t0) + v * (1 - math.exp(-2.2 * max(a, 0) * life)) + Vector((0, 0, -9 * max(a, 0) ** 2 * life))
    sl.location = p + Vector((0, -14, 5))
    fl = smooth(0.1, 1.0, t)
    boom = math.exp(-max(0, f - HIT) / 7.0) if f >= HIT else 0
    sl.data.energy = 2.6e6 * fl * (1 + 0.06 * math.sin(f * 1.9)) * (1 - h) + 3.4e7 * boom
    sl.data.shadow_soft_size = 6 + 30 * boom
    d = (p - Vector((0, 0, 0.4))).normalized()
    key_.location = Vector((-0.3, 0, 0.4)) + d * 5
    aim(key_, (-0.3, 0, 0.4))
    key_.data.energy = (60 + 190 * fl * smooth(0, 2.6, t)) * (1 - h) + 2600 * boom
    u = smooth(-0.5, 4.2, t)
    sh = boom * 0.012
    cam.location = (lerp(-0.15, -0.35, u) + sh * math.sin(f * 2.7), lerp(-4.4, -3.95, u), lerp(0.95, 1.05, u) + sh * math.cos(f * 3.3))
    aim(cam, (lerp(5, -2, u), 60, lerp(13.5, 10.5, u)), 0)
    cam.data.dof.focus_distance = 9


setup(spp=20)
if __name__ == '__main__':
    run('shot2', 1, L, before)
