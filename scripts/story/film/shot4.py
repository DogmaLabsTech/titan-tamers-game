# Shot 4: the five crests. They come out of the light over still water, one by one, and turn to face us.
from air import *
from crest import *

S = reset()
g = args()
L = 96
world(0.9, math.radians(48), 0.34)
r = random.Random(9)
COL = [(0.16, 0.80, 0.20), (0.06, 0.34, 1.0), (1.0, 0.20, 0.05), (1.0, 0.62, 0.06), (0.46, 0.16, 1.0)]
gold = mat('Gold', (1.0, 0.52, 0.13), 0.20, **{'Metallic': 1.0})
dark = mat('Dark', (0.35, 0.16, 0.05), 0.35, **{'Metallic': 1.0})
cr = [make(i, COL[i], gold, dark) for i in range(5)]
XS = [-2.6, -1.3, 0, 1.3, 2.6]
T0 = [0.10, 0.62, 1.10, 1.54, 1.94]
grid(
    'Water', -300, 300, -12, 600, 2, 2, lambda X, Y: X * 0, sea_mat(1.1, 0.22, stretch=(1, 1.7, 1), rough=0.045, col=(0.003, 0.012, 0.028))
)
fx = []
for i, (o, en, eb) in enumerate(cr):
    cc = COL[i]
    hot = tuple(0.4 + 0.6 * v for v in cc)
    m, e = emission('orb%d' % i, hot, 30)
    b = link(bpy.data.objects.new('orb', ball('orb%d' % i, m, 3, 0.055)))
    t = Tube('tr%d' % i, trail_mat('tr%d' % i, cc, 7, 2.0), 40)
    pl = light('POINT', (XS[i], -0.55, 0.7), (0, 0, 0), 0, tuple(0.2 + 0.8 * v for v in cc), 0.18, 'pl%d' % i)
    bk = light('POINT', (XS[i], 0.45, 0.75), (0, 0, 0), 0, cc, 0.15, 'bk%d' % i)
    fx.append((b, t, pl, bk, e))
key_ = light('AREA', (-2.5, -4.2, 3.4), (0, 0, 0.6), 70, (1, 0.86, 0.68), 2.2, 'Key')
rim = light('AREA', (2.8, 3.0, 2.6), (0, 0, 0.6), 160, (0.55, 0.74, 1), 1.6, 'Rim')
sm = [ball('sp%d' % i, emission('sp%d' % i, tuple(0.35 + 0.65 * v for v in c), 36)[0], 1) for i, c in enumerate(COL)]
sp = []
for i in range(5):
    for k in range(34):
        o = link(bpy.data.objects.new('s', sm[i]))
        a = r.random() * 6.28
        sp.append(
            (
                o,
                i,
                Vector((math.cos(a) * r.uniform(0.2, 1.2), r.uniform(-0.8, 0.8), math.sin(a) * r.uniform(0.3, 1.2) + 0.35)),
                r.uniform(0.5, 1.7),
                r.uniform(0.004, 0.011),
            )
        )
for k in range(70):
    o = link(bpy.data.objects.new('amb', sm[k % 5]))
    o.location = (r.uniform(-4, 4), r.uniform(-1.5, 6), r.uniform(0.08, 2.3))
    o.scale = (r.uniform(0.003, 0.008),) * 3


# the island on the horizon, its five lights still burning
def far(X, Y):
    d = np.hypot((X) / 150, (Y - 420) / 60)
    return (
        -3
        + np.clip(1 - d, 0, 1) ** 0.8 * 20
        + np.exp(-((np.hypot(X, (Y - 420)) / 30) ** 1.2)) * 62 * (0.7 + 0.6 * vnoise(X * 0.05, Y * 0.05, 21))
    )


fm = mat('Far', (0.02, 0.04, 0.08), 1, (0.012, 0.036, 0.085), 0.55)
fm.cycles.emission_sampling = 'NONE'
grid('Far', -170, 170, 350, 480, 220, 60, far, fm, cut=-2)
for i, x in enumerate((-118, -66, 14, 70, 120)):
    t = Tube('fp%d' % i, trail_mat('fp%d' % i, COL[i], 2.2, 2.0), 30)
    t.set([(x, 352, 150 - z_) for z_ in np.linspace(0, 150, 30)], 3.2)
cam = camera(35, 2.8, 3)


def before(f):
    t = f / FPS
    for i, (o, en, eb) in enumerate(cr):
        a = t - T0[i]
        b, tr, pl, bk, e = fx[i]
        pos = Vector((XS[i], -0.12 * abs(i - 2) ** 1.5, 0.92 - 0.045 * (i - 2) ** 2 + 0.035 * math.sin(t * 1.6 + i * 1.1)))
        fa = 0.42
        q = min(max((a + fa) / fa, 0), 1)
        P = lambda u: pos + Vector((1.9 * (1 - u) * (1 if i % 2 else -1), 2.2 * (1 - u), 2.7 * (1 - u) ** 1.4))
        b.location = P(q)
        vis = 0 < q < 1 or 0 <= a < 0.12
        b.scale = ((1 + 2.2 * smooth(-0.05, 0.05, a)) * (1 - smooth(0.03, 0.14, a)) if vis else 0.0001,) * 3
        if 0 < q and a < 0.16:
            tr.set([P(u) for u in np.linspace(max(0, q - 0.55), q + 1e-3, 40)], 0.05 * (1 - smooth(0, 0.3, a)) + 0.0005)
            tr.o.hide_render = False
        else:
            tr.o.hide_render = True
        s_ = 0 if a < 0 else 1 + 0.38 * math.exp(-a * 5.5) * math.cos(a * 13) - 1 * math.exp(-a * 16)
        o.scale = (max(s_ * 1.12, 0.0001),) * 3
        o.location = pos
        o.rotation_euler = (
            math.pi / 2,
            0,
            math.radians(
                (-88 if i % 2 else 88) * math.exp(-max(a, 0) * 3.4) * math.cos(max(a, 0) * 3.2) + 6 * math.sin(t * 1.2 + i) - (i - 2) * 4
            ),
        )
        pop = math.exp(-max(a, 0) / 0.22) if a >= 0 else 0
        on = 1 if a >= 0 else 0
        pl.data.energy = on * (9 + 190 * pop) + (26 * q if a < 0 else 0)
        pl.location = (b.location + Vector((0, -0.3, 0))) if a < 0 else Vector((XS[i], -0.75, 0.62))
        bk.data.energy = on * (34 + 240 * pop)
        principled(en).inputs['Emission Strength'].default_value = 0.35 + 5 * pop
        eb.inputs[1].default_value = 2.1 + 0.35 * math.sin(t * 2 + i) + 16 * pop
    for o, i, v, life, sz in sp:
        a = t - T0[i]
        k = a / life
        o.location = (
            Vector((XS[i], -0.12 * abs(i - 2) ** 1.5, 0.85))
            + v * (1 - math.exp(-2.6 * max(a, 0))) / 1.6
            + Vector((0, 0, -0.22 * max(a, 0) ** 2))
        )
        o.scale = (sz * (1 - k) * (0.7 + 0.45 * math.sin(f * 2.3 + life * 50)) if 0 < k < 1 else 0,) * 3
    w = ease(1.75, 3.6, t)
    x = float(np.interp(t, [-0.3] + [v + 0.18 for v in T0[:4]] + [4], [XS[0] - 0.25] + XS[:4] + [XS[3] + 0.4]))
    xs = [
        float(np.interp(t + d, [-0.6] + [v + 0.18 for v in T0[:4]] + [4], [XS[0] - 0.35] + XS[:4] + [XS[3] + 0.4]))
        for d in np.linspace(-0.4, 0.4, 17)
    ]
    x = sum(xs) / 17
    push = smooth(3.2, 5, t) * 0.25
    cam.location = (lerp(x - 0.30, 0, w), lerp(-3.0, -6.9, w) + push, lerp(0.44, 0.55, w))
    aim(cam, (lerp(x + 0.12, 0, w), 0, lerp(0.86, 1.12, w)), lerp(0.03, 0, w))
    cam.data.dof.focus_distance = (cam.location - Vector((lerp(x, 0, w), 0, 0.8))).length
    cam.data.dof.aperture_fstop = lerp(2.4, 5, w)


setup(spp=20)
if __name__ == '__main__':
    run('shot4', 0, L, before)
