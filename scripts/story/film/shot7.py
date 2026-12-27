# Shot 7: the catch, in a meadow late in the day. a leap from the grass, b the fight, c the throw, d the ball, e a new friend.
from fx import *
from hero import Hero

S = reset()
g = args()
CUT = [0, 44, 108, 150, 226, 276]
L = CUT[-1] - 1  # first picture of each part
day(strength=0.62, sky_view=1.0)
w_ = S.world.node_tree
rp = next(n for n in w_.nodes if n.type == 'VALTORGB')
for e, c in zip(rp.color_ramp.elements, ((1.0, 0.78, 0.50), (0.95, 0.80, 0.66), (0.42, 0.62, 0.88), (0.12, 0.30, 0.72))):
    e.color = (*c, 1)
sp = Actor('sparkit', (0, 0, 0), 0, 0.8, (0.017, 20000, 12, dict(sat=0.62, gain=1.25)))
pup = Actor('cinderpup', (0, 0, 0), 0, 0.8, (0.018, 18000, 12))
fire(pup, L=L + 1)
hero = Hero((0, 0, 0), 0)
hg = lambda X, Y: 0.16 * (vnoise(X * 0.35 + 3, Y * 0.35, 5) - 0.5) + np.clip(Y - 6, 0, 99) ** 1.3 * 0.03
hz = lambda x, y: float(hg(np.array([float(x)]), np.array([float(y)]))[0])
grid('Meadow', -40, 40, -14, 60, 200, 200, hg, mat('Soil', (0.10, 0.18, 0.04), 1))
far = lambda X, Y: -6 + 34 * vnoise(X * 0.012 + 3, Y * 0.012, 4, 4)
hm = mat('Far', (0.12, 0.26, 0.14), 1, (0.40, 0.42, 0.30), 0.22)
hm.cycles.emission_sampling = 'NONE'
grid('Hills', -420, 420, 55, 420, 120, 80, far, hm)
grid('HillsB', -420, 420, -420, -40, 100, 60, far, hm)
gm = grass_mat((0.03, 0.09, 0.015), (0.36, 0.50, 0.09))
fl = [mat('Pt%d' % i, c, 0.6) for i, c in enumerate(((0.95, 0.93, 0.85), (0.95, 0.35, 0.45), (0.98, 0.70, 0.10)))]
co = mat('Core2', (1, 0.65, 0.1), 0.6)
cl = [
    grass_clump('G%d' % i, i, mats=[gm, fl[i % 3], co], flowers=(2 if i % 2 else 0), h=0.20 + 0.03 * (i % 3), n=40, spread=0.15)
    for i in range(8)
]
tall = [grass_clump('T%d' % i, 40 + i, mats=[gm, fl[0], co], flowers=0, h=0.62 + 0.08 * i, n=60, spread=0.17) for i in range(5)]
r = random.Random(8)
gr = []
for i in range(8200):
    d = r.random() ** 0.6 * 13
    a = r.random() * 6.283
    x, y = d * math.cos(a), d * math.sin(a) * 0.9 + 1.0
    if y < -6 or (x * x / 9 + (y) ** 2 / 2.2 < 1 and r.random() < 0.72):
        continue
    o = link(bpy.data.objects.new('g', cl[r.randrange(8)]))
    k = r.uniform(0.7, 1.3)
    lo = 0.55 if x * x / 9 + y * y / 2.2 < 1 else 1
    o.location = (x, y, hz(x, y) - 0.01)
    o.scale = (k, k, k * lo)
    o.rotation_euler = (0, 0, r.random() * 6.28)
for i in range(620):  # the tall grass it hides in
    x = r.gauss(0, 1.5)
    y = 2.4 + r.gauss(0, 0.45)
    o = link(bpy.data.objects.new('t', tall[r.randrange(5)]))
    k = r.uniform(0.8, 1.2)
    o.location = (x, y, hz(x, y) - 0.01)
    o.scale = (k, k, k)
    o.rotation_euler = (0, 0, r.random() * 6.28)
    gr.append((o, x, y, r.random() * 6))
lm = leaf_mat((0.07, 0.15, 0.02), (0.45, 0.52, 0.09))
bark = mat('Bark', (0.16, 0.085, 0.045), 0.9)
T = [tree(i + 7, lm, bark, h=4.6 + 0.5 * i, w=1.6 + 0.12 * i) for i in range(3)]
for i, (x, y) in enumerate(
    (
        (-6.5, 9),
        (-9.5, 6),
        (7.2, 10),
        (10, 7),
        (-3.2, 13),
        (4, 14),
        (-13, 12),
        (13, 13),
        (0, 17),
        (-8, 18),
        (8, 19),
        (-7, -9),
        (6, -10),
        (0, -13),
        (-12, -8),
        (12, -7),
        (3, -15),
        (-4, -14),
    )
):
    put(T[i % 3], (x, y, hz(x, y) - 0.05), r.random() * 6.28, r.uniform(0.95, 1.3))
cm = cloud_mat((0.75, 0.55, 0.42), 0.6, (1, 0.93, 0.86))
cs = [cloud('C%d' % i, 80 + i, cm, 1, 0.34 + 0.06 * (i % 3), 30) for i in range(3)]
for x, y, z, w in ((-150, 330, 70, 170), (160, 360, 95, 190), (20, 420, 130, 210), (-120, -300, 90, 170), (140, -330, 100, 190)):
    o = link(bpy.data.objects.new('c', cs[r.randrange(3)]))
    o.location = (x, y, z)
    o.scale = (w, w * 0.6, w * 0.4)
sun = light('SUN', (-6, 7, 3.6), (0, 0, 0), 7.5, (1, 0.70, 0.40), 0.012, 'Sun')
fill = light('AREA', (2.5, -4.5, 2.6), (0, 0, 0.5), 190, (1, 0.86, 0.74), 3, 'Fill')
arcs = Arcs(9, (0.55, 0.80, 1), 70, 0.005)
arcY = Arcs(5, (1, 0.85, 0.30), 70, 0.006, name='arcy')
hitS = Sparks(90, (1, 0.62, 0.18), 90, (1.5, 5.5), (0.25, 0.8), (0.007, 0.018), 3)
hitB = Sparks(50, (0.45, 0.75, 1), 90, (1.5, 5), (0.2, 0.7), (0.006, 0.014), 4, name='sb')
fla = Flash((1, 0.86, 0.62), 0.34, 'fl', 900)
ring = Ring((1, 0.72, 0.32), 5)
dust = Sparks(60, (0.95, 0.80, 0.55), 1.6, (0.6, 2.0), (0.4, 1.0), (0.02, 0.05), 9, 1.2, 0.8, name='du')
ballR, rad = tamer_ball()
BK = 0.075 / rad
capF = Flash((0.75, 0.88, 1), 0.42, 'cf', 700)
capR = Ring((0.45, 0.72, 1), 6, 'cr')
capS = Sparks(130, (0.55, 0.80, 1), 90, (0.4, 2.2), (0.5, 1.2), (0.006, 0.015), 12, -0.6, 0.5, name='cs')
clickS = Sparks(46, (1, 0.78, 0.25), 90, (0.8, 2.6), (0.35, 0.8), (0.007, 0.016), 21, 1.5, 0.8, name='ck')
clickR = Ring((1, 0.70, 0.18), 7, 'ckr')
motes = []
mm = ball('mote', emission('mote', (1, 0.75, 0.35), 9)[0], 1)
for i in range(90):
    o = link(bpy.data.objects.new('m', mm))
    motes.append((o, Vector((r.uniform(-3.5, 3.5), r.uniform(-2.5, 4), r.uniform(0.1, 2.2))), r.random() * 6, r.uniform(0.002, 0.005)))
cam = camera(40, 2.8)
TOP = lambda x, y: hz(x, y)


def off_all():
    for s in (hitS, hitB, dust, capS, clickS):
        s.set((0, 0, -9), 9)
    for q in (fla, capF):
        q.set((0, 0, -9), 0)
    for q in (ring, capR, clickR):
        q.set((0, 0, -9), 0.1, 0)
    arcs.set(0, [])
    arcY.set(0, [])
    ballR.location = (0, 0, -9)
    sp.hide(True)
    pup.hide(True)
    hero.root.location = (0, 0, -9)
    hero.mesh.hide_render = True
    hero.lip.hide_render = True
    hero.mo.hide_render = True
    sun.data.energy = 7.5


def show_hero(loc, yaw, scale=1):
    hero.root.location = loc
    hero.root.rotation_euler = (0, 0, yaw + math.pi)
    hero.mesh.hide_render = False
    hero.lip.hide_render = False


def shake(t, k):
    return Vector((k * math.sin(t * 71), 0, k * math.cos(t * 93))) * math.exp(-max(t, 0) * 7) if t >= 0 else Vector()


def body_arcs(at, f, k=1, n=5, R=0.36):
    r_ = random.Random(f // 2 * 7 + 3)
    return [
        (
            at + Vector((r_.gauss(0, 1), r_.gauss(0, 1), r_.gauss(0.2, 1))).normalized() * R * 0.8,
            at + Vector((r_.gauss(0, 1), r_.gauss(0, 1), r_.gauss(0.2, 1))).normalized() * R * 1.35,
        )
        for _ in range(n)
    ]


SPD = 'M_Bolt'


def before(f):
    off_all()
    part = max(i for i in range(5) if f >= CUT[i])
    t = (f - CUT[part]) / FPS
    T_ = f / FPS
    rust = math.exp(-(((t - 0.25) / 0.22) ** 2)) + 0.8 * math.exp(-(((t - 0.62) / 0.12) ** 2)) if part == 0 else 0
    for o, x, y, ph in gr:
        near = math.exp(-(x * x) / 0.5)
        o.rotation_euler.x = 0.07 * math.sin(T_ * 2 + ph) + near * rust * 0.30 * math.sin(T_ * 31 + ph)
        o.rotation_euler.y = 0.05 * math.sin(T_ * 1.6 + ph * 2) + near * rust * 0.28 * math.cos(T_ * 27 + ph)
    for o, p, ph, s in motes:
        o.location = p + Vector((0.15 * math.sin(T_ * 0.8 + ph), 0.1 * math.sin(T_ * 0.6 + ph * 2), 0.12 * math.sin(T_ * 0.9 + ph * 3)))
        o.scale = (s * (0.6 + 0.6 * max(0, math.sin(T_ * 2 + ph))),) * 3
    if part == 0:  # out of the grass, slow at the top of the leap
        u = min(max((t - 0.62) / 1.15, 0), 1.15)
        q = u if u < 0.0 else (u * 1.7 if u < 0.28 else 0.476 + (u - 0.28) * 0.62)
        y = lerp(2.35, -0.62, q)
        z = TOP(0, y) - 0.35 + smooth(0, 0.12, q) * 0.35 + 0.70 * 4 * q * (1 - q) * (q < 1)
        P = Vector((0.05, y, z))
        if t > 0.55:
            sp.hide(False)
            sp.place(P, 0, 0.8, pitch=lerp(-0.55, 0.35, q))
            k = smooth(0.1, 0.4, q)
            sp.act(
                'attack',
                lerp(4, 11, q),
                {
                    'upperarm.L': ((-48 * k, 0, 0),),
                    'upperarm.R': ((-48 * k, 0, 0),),
                    'thigh.L': ((40 * k, 0, 0),),
                    'thigh.R': ((40 * k, 0, 0),),
                    'head': ((-10 * k, 0, 0),),
                    'tail.1': ((-20 * k, 0, 12 * math.sin(t * 6)),),
                    'ear.L': ((0, 0, 14 * k),),
                    'ear.R': ((0, 0, -14 * k),),
                },
                loop=False,
                mix=0,
            )
            arcs.set(f, body_arcs(P + Vector((0, 0, 0.38)), f, 1, 6, 0.36), 0.10, k)
        cam.data.lens = 34
        cam.location = Vector((-0.42, -1.75, 0.40)) + shake(t - 0.62, 0.01)
        aim(cam, (0.02, 0.5, lerp(0.42, 0.80, smooth(0.6, 1.15, t))), lerp(0.0, -0.05, t))
        cam.data.dof.aperture_fstop = 2.6
        cam.data.dof.focus_distance = max(0.9, (cam.location - (P + Vector((0, 0, 0.35)))).length) if t > 0.6 else 3.9
    elif part == 1:  # they charge, meet in the air, and it slides back, spent
        H = 0.92
        c = min(t / H, 1)
        a = ease(0, 1, c) ** 1.5
        after = t - H
        ax = lerp(-2.3, -0.30, a) if after < 0 else -0.30 - 0.42 * (1 - math.exp(-after * 4))
        bx = lerp(2.3, 0.30, a) if after < 0 else 0.30 + 1.0 * (1 - math.exp(-after * 3.2))
        hop = lambda s: (
            0.30 * math.sin(min(max((c - 0.62) / 0.38, 0), 1) * math.pi / 2)
            if after < 0
            else max(0, 0.30 - 3.2 * after * after * (1 if s else 0.8) - 0.2 * after)
        )
        run = abs(math.sin(t * 17)) * 0.07 * (c < 0.65)
        pz, sz = TOP(ax, 0) + hop(0) + run, TOP(bx, 0) + hop(1) + abs(math.sin(t * 17 + 1)) * 0.07 * (c < 0.65)
        pup.hide(False)
        sp.hide(False)
        tired = smooth(0.45, 0.9, after)
        pup.place((ax, 0, pz), math.pi / 2 - 0.32, 0.8, pitch=-0.25 * smooth(0.6, 1, c) * (after < 0.1) if True else 0)
        sp.place(
            (bx, 0, sz),
            -math.pi / 2 + 0.30 + 0.75 * smooth(0.25, 0.7, after),
            0.8,
            pitch=-0.25 * smooth(0.6, 1, c) * (after < 0) + 0.35 * math.exp(-max(after, 0) * 5) * (after >= 0),
        )
        pup.act('walk', f * 2.4, to='attack', mix=smooth(0.55, 0.9, c) * (1 - smooth(0.3, 0.7, after)), to_t=8)
        pant = math.sin(t * 15)
        sp.act(
            'walk',
            f * 2.4,
            {
                'head': ((22 * tired + 3 * pant * tired, 0, 0),),
                'ear.L': ((0, 0, -22 * tired),),
                'ear.R': ((0, 0, 22 * tired),),
                'chest': ((8 * tired + 2 * pant * tired, 0, 0),),
                'tail.1': ((30 * tired, 0, 0),),
            },
            to='hit' if after > 0 else 'attack',
            mix=(1 - smooth(0.35, 0.7, after)) if after > 0 else smooth(0.55, 0.9, c),
            to_t=max(after, 0) * 24 if after > 0 else 8,
        )
        if after > 0.35:
            sp.act(
                'idle',
                f,
                {
                    'head': ((26 * tired + 3 * pant * tired, 0, 0),),
                    'ear.L': ((0, 0, -24 * tired),),
                    'ear.R': ((0, 0, 24 * tired),),
                    'chest': ((9 * tired + 2.5 * pant * tired, 0, 0),),
                    'tail.1': ((34 * tired, 0, 0),),
                },
                to='hit',
                mix=1 - smooth(0.35, 0.75, after),
                to_t=after * 24,
            )
        M_ = Vector((0, 0, TOP(0, 0) + 0.55))
        fla.set(M_, max(0, math.exp(-after / 0.09)) if after >= 0 else 0)
        ring.set(M_, 0.15 + 2.4 * (1 - math.exp(-max(after, 0) * 6)), max(0, 0.9 - after * 2.4) if after >= 0 else 0, face=(0, -9, 1.2))
        hitS.set(M_, after)
        hitB.set(M_, after)
        dust.set((bx + 0.1, 0, TOP(bx, 0) + 0.03), after - 0.12)
        Q = Vector((bx, 0, sz + 0.38))
        arcs.set(f, body_arcs(Q, f, 1, 5, 0.36), 0.10, 1 - tired)
        cam.data.lens = 38
        o = shake(after, 0.055)
        cam.location = Vector((lerp(-0.35, 0.35, ease(0, 2.6, t)), -3.35 + 0.25 * ease(0, 2.6, t), 0.62)) + o
        aim(cam, (lerp(0, 0.62, smooth(1.0, 1.9, t)), 0, 0.54))
        cam.data.dof.aperture_fstop = 3.2
        cam.data.dof.focus_distance = 3.3
    elif part == 2:  # the hero throws, right at us
        hero.start('throw', lerp(2, len(hero.clip('throw')) - 1, min(t / 1.35, 1)), loop=False)
        show_hero((0.0, 0, TOP(0, 0)), 0.12)
        n = len(hero.clip('throw')) - 1
        rel = REL
        go = t - rel
        hero.nod('head', 4)
        a = smooth(rel - 0.35, rel, t)
        hero.face(
            smile=lerp(0.5, 1.1, a),
            open_=0.08 + 0.55 * a * (1 - 0.5 * smooth(rel + 0.1, rel + 0.5, t)),
            browdown=0.9 * (1 - smooth(rel, rel + 0.3, t)),
            browup=0.5 * smooth(rel, rel + 0.3, t),
            look=(-0.02, 0),
        )
        hero.done()
        bpy.context.view_layer.update()
        H_ = hero.at('hand.R', tuple(hero.rest['hand.R'].to_translation() + Vector((0, 0.03, -0.10))))
        if go < 0:
            before.last = H_.copy()
            ballR.location = H_
            ballR.rotation_euler = (0, 0, t * 3)
        else:
            A = RELP
            E = Vector((-0.26, -2.12, 0.84))
            u = min(go / 0.42, 1.3)
            ballR.location = A.lerp(E, u) + Vector((0, 0, 0))
            ballR.rotation_euler = (go * 22, 0.3, go * 4)
            hide = u > 1.12
            ballR.scale = (BK * (0.0001 if hide else 1),) * 3
        if go < 0:
            ballR.scale = (BK,) * 3
        cam.data.lens = 40
        cam.location = Vector((-0.30, -2.35, 0.80))
        aim(cam, (0.10, 0, 1.16), 0.03)
        cam.data.dof.aperture_fstop = 2.8
        cam.data.dof.focus_distance = lerp(2.2, 2.2, 0)
        pup.hide(False)
        pup.place((1.20, 1.15, TOP(1.2, 1.15) + 0.02), 0.25, 0.8)
        pup.act('idle', f * 1.4, {'head': ((-10, 0, 0),), 'tail.1': ((0, 0, 18 * math.sin(t * 12)),)})
    elif part == 3:  # slow, turning; it opens in light; it falls, rocks and clicks
        HIT = 0.98
        SX = Vector((0.55, 0.25, 0))
        G = TOP(0.55, 0.25)
        ballR.scale = (BK,) * 3
        hp = SX + Vector((-0.13, -0.18, G + 0.60))
        a = t - HIT
        ab = smooth(0.05, 0.55, a)
        u = min(t / HIT, 1)
        st = Vector((-1.55, -1.05, G + 0.62))
        if a < 0:
            ballR.location = st.lerp(hp, u) + Vector((0, 0, 0.30 * 4 * u * (1 - u)))
            ballR.rotation_euler = (t * 5.5, 0.35, t * 2)
        else:
            up = hp + Vector((-0.05, -0.10, 0.22))
            b = a - 0.62
            land = Vector((hp.x - 0.12, hp.y - 0.22, TOP(hp.x - 0.12, hp.y - 0.22) + 0.085))
            if b < 0:
                ballR.location = hp.lerp(up, smooth(0, 0.5, a))
                ballR.rotation_euler = (lerp(HIT * 5.5, 2 * math.pi, smooth(0, 0.4, a)), 0.35 * (1 - smooth(0, 0.4, a)), 0)
            else:
                fall = min(b / 0.30, 1)
                h = up.z + (land.z - up.z) * fall**2
                bo = b - 0.30
                h += 0.13 * abs(math.sin(min(bo / 0.30, 1) * math.pi)) if bo > 0 else 0
                h += 0.03 * abs(math.sin(min(max(bo - 0.30, 0) / 0.16, 1) * math.pi))
                w1 = math.exp(-(((bo - 0.62) / 0.09) ** 2)) - 0.9 * math.exp(-(((bo - 0.80) / 0.09) ** 2))
                ballR.location = (lerp(up.x, land.x, fall), lerp(up.y, land.y, fall), h)
                ballR.rotation_euler = (2 * math.pi, 0.42 * w1, 0)
        if a < 0.55:
            sp.hide(False)
            k = 1 - smooth(0.12, 0.5, a)
            sp.place((lerp(SX.x, hp.x, 1 - k), lerp(SX.y, hp.y - 0.05, 1 - k), lerp(G, hp.z + 0.15, 1 - k)), -0.75, max(0.8 * k, 0.001))
            w = smooth(0.35, 0.8, t)
            pant = math.sin(t * 14) * (1 - w)
            sp.act(
                'idle',
                f,
                {
                    'head': ((lerp(20, -14, w) + 3 * pant, 0, 10 * w),),
                    'ear.L': ((0, 0, lerp(-20, 10, w)),),
                    'ear.R': ((0, 0, lerp(20, -10, w)),),
                    'chest': ((lerp(8, -3, w), 0, 0),),
                },
            )
            glow = smooth(0, 0.14, a)
            for m in sp.mesh.data.materials:
                bb = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if bb:
                    if m.name not in E0:
                        E0[m.name] = (
                            bb.inputs['Emission Strength'].default_value,
                            tuple(bb.inputs['Emission Color'].default_value),
                            bool(bb.inputs['Emission Color'].links),
                        )
                    e0, c0, lk = E0[m.name]
                    bb.inputs['Emission Strength'].default_value = lerp(e0, 7.0 if not lk else 14, glow)
                    if not lk:
                        bb.inputs['Emission Color'].default_value = (
                            *[lerp(x, y, min(1, glow * 3)) for x, y in zip(c0[:3], (0.62, 0.82, 1))],
                            1,
                        )
        else:
            for m in sp.mesh.data.materials:
                bb = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if bb and m.name in E0:
                    bb.inputs['Emission Strength'].default_value = E0[m.name][0]
                    bb.inputs['Emission Color'].default_value = E0[m.name][1]
        capF.set(hp, (math.exp(-a / 0.16) + 0.35 * smooth(0, 0.1, a) * (1 - smooth(0.35, 0.6, a))) if a >= 0 else 0)
        capR.set(hp, 0.1 + 1.5 * (1 - math.exp(-max(a, 0) * 5)), max(0, 0.95 - a * 1.9) if a >= 0 else 0, face=cam.location)
        capS.set(hp, a)
        ck = a - 0.62 - 0.30 - 1.02
        C_ = Vector((hp.x - 0.12, hp.y - 0.22, TOP(hp.x - 0.12, hp.y - 0.22) + 0.09))
        clickS.set(C_, ck)
        clickR.set(
            C_ + Vector((0, 0, 0.0)),
            0.1 + 0.75 * (1 - math.exp(-max(ck, 0) * 6)),
            max(0, 1 - ck * 2.2) if ck >= 0 else 0,
            face=cam.location,
        )
        v = smooth(HIT + 0.65, HIT + 1.35, t)
        B_ = Vector(ballR.location)
        cam.data.lens = lerp(46, 78, v)
        cam.location = Vector((-1.35, -2.35, 0.62)).lerp(Vector((0.10, -1.75, 0.36)), v) + shake(a, 0.02)
        tgt = (st + Vector((0.25, 0.3, 0))).lerp(hp, smooth(0, 0.95, t)).lerp(C_ + Vector((0, 0, 0.045)), v)
        aim(cam, tgt)
        cam.data.dof.aperture_fstop = 2.4
        cam.data.dof.focus_distance = (cam.location - B_).length
    else:  # a new friend on the shoulder
        show_hero((0, 0, TOP(0, 0)), -0.22)
        hero.start('idle', f * 0.9)
        n = ease(0.35, 0.85, t)
        hero.tilt('head', -9 * n)
        hero.yaw('head', 10 * n)
        hero.nod('head', 2)
        c = hero.rest['upper_arm.L'].to_translation()
        hero.reach('L', (-0.27, 0.22, 1.30), (-0.9, 0.1, -0.5))
        hero.hand('L', (0.8, 0.25, 0.55), (0, 0.3, 1), 0.9)
        hero.face(
            smile=1.15,
            open_=0.30 + 0.25 * n,
            blink=0.95 * smooth(0.45, 0.65, t) * (1 - smooth(1.35, 1.5, t)),
            browup=0.45,
            look=(0.25, 0.05),
        )
        hero.done()
        bpy.context.view_layer.update()
        sp.hide(False)
        A = hero.at('chest', (-0.29, 0.02, 1.262))
        sp.place(A + Vector((0, 0, 0.012 * math.sin(t * 9))), -0.05, 0.40)
        nz = 6 * math.sin(t * 8) * n
        sp.act(
            'idle',
            f * 1.3,
            {'head': ((-4, 0, -16 * n + nz * 0.5),), 'ear.L': ((0, 0, 8 * math.sin(t * 7)),), 'tail.1': ((0, 0, 16 * math.sin(t * 6)),)},
        )
        arcs.set(f, body_arcs(A + Vector((0, 0, 0.2)), f, 1, 2, 0.17), 0.09, 0.45)
        pup.place((0.62, -0.10, TOP(0.6, -0.1) + 0.18 + 0.16 * abs(math.sin(t * 8))), -0.1, 0.8)
        pup.act('idle', f * 1.5, {'head': ((-12, 0, 0),), 'tail.1': ((0, 0, 20 * math.sin(t * 13)),)})
        cam.data.lens = 72
        cam.location = Vector((lerp(-0.05, 0.05, t / 2.1), lerp(-2.55, -2.30, ease(0, 2.4, t)), 1.42))
        aim(cam, (0.085, 0, 1.40))
        cam.data.dof.aperture_fstop = 2.4
        cam.data.dof.focus_distance = 2.3


E0 = {}
# where the ball leaves the hand
_n = len(hero.clip('throw')) - 1
best = (0, -1e9)
for k in range(40):
    t = k / 40 * 1.35
    hero.start('throw', lerp(2, _n, t / 1.35), loop=False)
    z = hero.G['hand.R'].to_translation().y
    if z > best[1]:
        best = (t, z)
REL = max(0.2, best[0] - 0.05)
hero.start('throw', lerp(2, _n, REL / 1.35), loop=False)
hero.root.location = (0, 0, TOP(0, 0))
hero.root.rotation_euler = (0, 0, 0.12 + math.pi)
hero.done()
bpy.context.view_layer.update()
RELP = hero.at('hand.R', tuple(hero.rest['hand.R'].to_translation() + Vector((0, 0.03, -0.10))))
print('REL', REL, RELP, _n)
setup(spp=10)
flat_exposure()
if __name__ == '__main__':
    run('shot7', 0, L, lambda f: (before(f), before(f)))
