# Shot 3: the breaking. From over the summit: the star bursts into five lights that fly out over the island and land.
from air import *

S = reset()
g = args()
L = 120
world(1.0, math.radians(48), 0.55)
r = random.Random(5)
COL = [(0.22, 1.0, 0.26), (0.10, 0.45, 1.0), (1.0, 0.26, 0.06), (1.0, 0.72, 0.10), (0.56, 0.22, 1.0)]
SITE = [(-128, -72), (142, -58), (20, -150), (-112, 92), (118, 108)]


def isl(X, Y):
    a = np.arctan2(Y, X)
    R = 205 + 26 * np.sin(a * 3 + 0.6) + 18 * np.sin(a * 5 + 2) + 16 * (vnoise(X * 0.02 + 9, Y * 0.02, 3) - 0.5) * 2
    d = np.hypot(X, Y * 1.08)
    base = np.clip((R - d) / 46, -1, 1)
    base = np.sign(base) * np.abs(base) ** 0.7 * 11
    hills = np.clip((R - d) / 90, 0, 1) * (vnoise(X * 0.022, Y * 0.022, 8, 4) * 34 - 6)
    pk = np.exp(-((np.hypot(X, Y) / 40) ** 1.2)) * 104 * (0.66 + 0.68 * vnoise(X * 0.05 + 4, Y * 0.05, 21, 5, 0.55))
    z = base + np.maximum(hills, 0) + pk
    for x, y in SITE:
        k = np.exp(-((np.hypot(X - x, Y - y) / 30) ** 4))
        z = z * (1 - k) + (9.5) * k
    return z


im = bpy.data.materials.new('IsleM')
nt = nodes(im)
n = nt.nodes
l = nt.links
b = principled(im)
ge = n.new('ShaderNodeNewGeometry')
sp = n.new('ShaderNodeSeparateXYZ')
l.new(ge.outputs['Position'], sp.inputs[0])
mr = n.new('ShaderNodeMapRange')
mr.inputs['From Min'].default_value = 0
mr.inputs['From Max'].default_value = 100
l.new(sp.outputs[2], mr.inputs[0])
rp = n.new('ShaderNodeValToRGB')
l.new(mr.outputs[0], rp.inputs[0])
e = rp.color_ramp.elements
e[0].color = (0.42, 0.36, 0.24, 1)
e[1].color = (0.80, 0.86, 0.98, 1)
for p, c in (
    (0.018, (0.42, 0.36, 0.24)),
    (0.035, (0.08, 0.17, 0.07)),
    (0.30, (0.06, 0.13, 0.07)),
    (0.42, (0.13, 0.15, 0.19)),
    (0.60, (0.17, 0.20, 0.28)),
    (0.70, (0.72, 0.79, 0.92)),
):
    x = e.new(p)
    x.color = (*c, 1)
sn = n.new('ShaderNodeSeparateXYZ')
l.new(ge.outputs['Normal'], sn.inputs[0])
m2 = n.new('ShaderNodeMapRange')
m2.inputs['From Min'].default_value = 0.55
m2.inputs['From Max'].default_value = 0.80
l.new(sn.outputs[2], m2.inputs[0])
mx = n.new('ShaderNodeMix')
mx.data_type = 'RGBA'
l.new(m2.outputs[0], mx.inputs[0])
mx.inputs[6].default_value = (0.12, 0.13, 0.17, 1)
l.new(rp.outputs[0], mx.inputs[7])
l.new(mx.outputs[2], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.9
grid('Isle', -270, 270, -270, 270, 420, 420, isl, im, cut=-9)
grid(
    'Sea',
    -40000,
    40000,
    -700,
    60000,
    2,
    2,
    lambda X, Y: X * 0,
    sea_mat(0.07, 0.5, stretch=(1, 1.6, 1), rough=0.14, col=(0.004, 0.03, 0.055)),
)
shal = mat('Foam', (0.4, 0.7, 0.8), 0.5)
# forests, houses
import glob


def model(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=R + path)
    new = [o for o in bpy.data.objects if o not in before]
    ms = [(o.data, o.matrix_world.copy()) for o in new if o.type == 'MESH']
    [bpy.data.objects.remove(o) for o in new]
    for m, _ in ms:
        for mm in m.materials:
            mm.cycles.emission_sampling = 'NONE'
    return ms


kinds = [model('story/tree-pine.glb'), model('story/tree.glb')]
house = [model('story/house-red.glb'), model('story/house-blue.glb')]


def put(ms, loc, rot, k):
    M = Matrix.Translation(loc) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(k, 4)
    for me, mw in ms:
        o = link(bpy.data.objects.new('i', me))
        o.matrix_world = M @ mw


P = np.array([(r.uniform(-215, 215), r.uniform(-215, 200)) for _ in range(26000)])
Z = isl(P[:, 0], P[:, 1])
F = vnoise(P[:, 0] * 0.03, P[:, 1] * 0.03, 14, 3)
c = 0
for (x, y), z, f in zip(P, Z, F):
    if not 6 < z < 46 or f < 0.47 or min(math.hypot(x - a, y - b_) for a, b_ in SITE) < 21 or c > 5200:
        continue
    put(kinds[0 if z > 22 or f > 0.58 else 1], (x, y, z - 0.3), r.random() * 6.28, r.uniform(1.0, 1.9))
    c += 1
warm = [ball('w%d' % i, emission('W%d' % i, cc, s_)[0], 1) for i, (cc, s_) in enumerate((((1, 0.45, 0.14), 26), ((1, 0.62, 0.28), 34)))]
for sx, sy in SITE:
    for i in range(13):
        a = i / 13 * 6.28 + r.random() * 0.3
        d = r.uniform(10, 21)
        x, y = sx + d * math.cos(a), sy + d * math.sin(a)
        z = float(isl(np.array([x]), np.array([y]))[0])
        put(house[i % 2], (x, y, z), a + math.pi / 2 + r.choice((0, math.pi)), 1.15)
        o = link(bpy.data.objects.new('w', warm[i % 2]))
        o.location = (x + (sx - x) * 0.22, y + (sy - y) * 0.22, z + 2.2)
        o.scale = (0.42,) * 3
# clouds under and round the camera
cm = cloud_mat()
cs = [cloud('C%d' % i, 40 + i, cm, 1, 0.34 + 0.06 * (i % 3), 30) for i in range(5)]
cl = []
for x, y, z, w in (
    (-330, -120, 92, 150),
    (330, -60, 80, 170),
    (-250, 250, 70, 190),
    (270, 290, 88, 220),
    (60, 420, 60, 240),
    (-460, 480, 90, 330),
    (520, 560, 110, 380),
    (-90, 700, 80, 420),
    (-240, -250, 150, 110),
    (250, -265, 168, 95),
):
    o = link(bpy.data.objects.new('c', cs[r.randrange(5)]))
    o.location = (x, y, z)
    o.scale = (w, w * 0.6, w * 0.46)
    o.rotation_euler.z = r.uniform(-0.4, 0.4)
    cl.append((o, x))
# the five lights
PK = Vector((0, 0, float(isl(np.array([0.0]), np.array([0.0]))[0]) + 3))
ARR = [2.55, 2.75, 2.35, 2.95, 3.15]


def bez(i, u):
    x, y = SITE[i]
    E = Vector((x, y, 11))
    a = math.atan2(y, x)
    up = Vector((math.cos(a + 1.1) * 34, math.sin(a + 1.1) * 34, 118))
    C1 = PK + up
    C2 = Vector((x * 0.80, y * 0.80, 150 - 10 * i))
    v = 1 - u
    return PK * v**3 + C1 * 3 * v * v * u + C2 * 3 * v * u * u + E * u**3


def uu(i, t):
    q = min(max((t - 0.12 - 0.05 * i) / (ARR[i] - 0.12 - 0.05 * i), 0), 1)
    return q * 0.62 + 0.38 * q**2.6 if q < 1 else 1


heads = []
for i, cc in enumerate(COL):
    hot = tuple(0.45 + 0.55 * v for v in cc)
    h = link(bpy.data.objects.new('h', ball('h%d' % i, emission('h%d' % i, hot, 120)[0], 2)))
    t1 = Tube('t%d' % i, trail_mat('t%d' % i, cc, 9), 56)
    t2 = Tube('u%d' % i, trail_mat('u%d' % i, cc, 1.5, 3.2), 56)
    pl = light('POINT', PK, (0, 0, 0), 0, tuple(0.25 + 0.75 * v for v in cc), 3, 'pl%d' % i)
    gl = light('POINT', (SITE[i][0], SITE[i][1], 26), (0, 0, 0), 0, cc, 5, 'gl%d' % i)
    ring = Tube('r%d' % i, trail_mat('rm%d' % i, cc, 5, 1.2), 3)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, segments=48, radius1=1, radius2=0.75, depth=1, cap_ends=False)
    pm = bpy.data.meshes.new('pil')
    bm.to_mesh(pm)
    bm.free()
    uv = pm.uv_layers.new(name='UV')
    for lp in pm.loops:
        uv.data[lp.index].uv = (0, 1 - (pm.vertices[lp.vertex_index].co.z + 0.5))
    pm.shade_smooth()
    pm.materials.append(trail_mat('pm%d' % i, cc, 5.0, 2.6))
    pil = link(bpy.data.objects.new('pil', pm))
    rm = bpy.data.materials.new('rg%d' % i)
    nn = nodes(rm)
    nn.nodes.clear()
    uvn = nn.nodes.new('ShaderNodeTexCoord')
    gr = nn.nodes.new('ShaderNodeVectorMath')
    gr.operation = 'LENGTH'
    fl_ = nn.nodes.new('ShaderNodeVectorMath')
    fl_.operation = 'MULTIPLY'
    fl_.inputs[1].default_value = (1, 1, 0)
    nn.links.new(uvn.outputs['Object'], fl_.inputs[0])
    nn.links.new(fl_.outputs[0], gr.inputs[0])
    rr = nn.nodes.new('ShaderNodeValToRGB')
    E_ = rr.color_ramp.elements
    E_[0].position = 0.74
    E_[0].color = (0, 0, 0, 1)
    E_[1].position = 0.94
    E_[1].color = (1, 1, 1, 1)
    q = E_.new(1.0)
    q.color = (0, 0, 0, 1)
    nn.links.new(gr.outputs['Value'], rr.inputs[0])
    em = nn.nodes.new('ShaderNodeEmission')
    em.inputs[0].default_value = (*cc, 1)
    em.inputs[1].default_value = 4.5
    tr = nn.nodes.new('ShaderNodeBsdfTransparent')
    ms = nn.nodes.new('ShaderNodeMixShader')
    mu = nn.nodes.new('ShaderNodeMath')
    mu.operation = 'MULTIPLY'
    nn.links.new(rr.outputs[0], mu.inputs[0])
    nn.links.new(mu.outputs[0], ms.inputs[0])
    nn.links.new(tr.outputs[0], ms.inputs[1])
    nn.links.new(em.outputs[0], ms.inputs[2])
    ou = nn.nodes.new('ShaderNodeOutputMaterial')
    nn.links.new(ms.outputs[0], ou.inputs[0])
    rm.cycles.emission_sampling = 'NONE'
    rx = 80
    me = grid('ring%d' % i, -1, 1, -1, 1, 60, 60, lambda X, Y: X * 0, rm)
    base = np.zeros(len(me.data.vertices) * 3)
    me.data.vertices.foreach_get('co', base)
    base = base.reshape(-1, 3)
    heads.append((h, t1, t2, pl, gl, pil, me, base, mu))
    bpy.data.objects.remove(ring.o)
# sparks thrown up by the burst
sm = [ball('sp%d' % i, emission('sp%d' % i, tuple(0.3 + 0.7 * v for v in c_), 50)[0], 1) for i, c_ in enumerate(COL + [(1, 0.8, 0.5)])]
sparks = []
for i in range(420):
    o = link(bpy.data.objects.new('s', sm[i % 6]))
    a = r.random() * 6.28
    el = r.uniform(0.25, 1.4)
    sp_ = r.uniform(40, 150)
    sparks.append(
        (o, Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))) * sp_, r.uniform(0.9, 2.6), r.uniform(0.25, 0.7))
    )
rise = []
for i in range(130):
    o = link(bpy.data.objects.new('s', sm[i % 5]))
    rise.append((o, i % 5, r.random() * 6.28, r.uniform(5, 15), r.uniform(18, 46), r.random() * 2.2, r.uniform(0.18, 0.5)))
core = link(bpy.data.objects.new('core', ball('core', emission('core', (1, 0.9, 0.72), 160)[0], 3)))
core.location = PK
bl = light('POINT', PK + Vector((0, -12, 22)), (0, 0, 0), 0, (1, 0.80, 0.55), 14, 'burst')
light('SUN', (-300, -220, 260), (0, 0, 0), 0.55, (0.62, 0.78, 1), 0.03, 'Moon')
cloud_light([o for o, _ in cl], (-500, -60, 330), (0, 100, 60), 1.5)
cam = camera(26)
cam.data.clip_end = 90000


def before(f):
    t = f / FPS
    fl = math.exp(-t / 0.42)
    core.scale = (1 + 15 * math.exp(-t / 0.16) + 3 * fl,) * 3 if t < 2.2 else (0.001,) * 3
    bl.data.energy = 5.0e6 * fl + 2.2e5 * math.exp(-t / 1.6)
    for i, (h, t1, t2, pl, gl, pil, ring, base, mu) in enumerate(heads):
        u = uu(i, t)
        p = bez(i, u)
        on = 0 < u < 1
        wob = 0.5 + 0.12 * math.sin(f * 2.1 + i)
        h.location = p
        h.scale = (2.1 if on else 0.001,) * 3
        fade = 1 if u < 1 else max(0, 1 - (t - ARR[i]) / 0.32)
        us = [uu(i, max(0, x)) for x in np.linspace(max(0.0, min(t, ARR[i]) - 1.15), min(t, ARR[i]) + 1e-3, 56)]
        pts = [bez(i, x) for x in us]
        if u > 0 and fade > 0:
            k = np.arange(56) * 1e-4
            pts = [q + Vector((0, 0, float(z))) for q, z in zip(pts, k)]
            t1.set(pts, 2.2 * fade + 0.01, 0.06, t)
            t2.set(pts, 7.5 * fade + 0.01, 0.12, t)
            t1.o.hide_render = t2.o.hide_render = False
        else:
            t1.o.hide_render = t2.o.hide_render = True
        pl.location = p + Vector((0, 0, 4))
        pl.data.energy = (2.6e5 if on else 0) * smooth(0.05, 0.4, t)
        a = t - ARR[i]
        land = a > 0
        pop = math.exp(-max(a, 0) / 0.35) if land else 0
        hold = smooth(0, 0.35, a)
        gl.data.energy = (1.5e6 * pop + 4.2e5 * hold * (1 + 0.08 * math.sin(f * 0.7 + i))) if land else 0
        H = 170 * hold * (1 + 0.25 * pop)
        w = (8.5 + 9 * pop) * hold + 0.01
        pil.scale = (w, w, max(H, 0.01))
        pil.location = (SITE[i][0], SITE[i][1], 8 + H / 2)
        pil.hide_render = not land
        R_ = 4 + 88 * (1 - math.exp(-max(a, 0) / 0.55))
        ring.hide_render = not land or a > 1.9
        mu.inputs[1].default_value = max(0, 0.62 - a / 2.4)
        if land and a < 1.9:
            v = base * R_
            v[:, 0] += 0
            Zz = np.maximum(isl(v[:, 0] + SITE[i][0], v[:, 1] + SITE[i][1]), 0) + 1.3
            ring.scale = (R_, R_, 1)
            ring.location = (SITE[i][0], SITE[i][1], 0)
            w_ = base.copy()
            w_[:, 2] = Zz
            ring.data.vertices.foreach_set('co', w_.reshape(-1).astype(np.float32))
            ring.data.update()
    for o, v, life, sz in sparks:
        a = t / life
        k = (1 - math.exp(-1.7 * t)) / 1.7
        o.location = PK + v * k + Vector((0, 0, -13 * t * t))
        o.scale = (sz * (1 - a) * (0.7 + 0.5 * math.sin(f * 2.7 + life * 40)) if a < 1 else 0,) * 3
    for o, i, ph, rad, v, t0, sz in rise:
        a = (t - ARR[i] - 0.1 - t0 * 0.35) % 2.2 / 2.2
        on = t > ARR[i] + 0.1 + t0 * 0.35
        o.location = (SITE[i][0] + rad * math.cos(ph + a * 3.2), SITE[i][1] + rad * math.sin(ph + a * 3.2), 10 + v * a * 2.2)
        o.scale = (sz * math.sin(a * math.pi) * 1.3 if on else 0,) * 3
    for o, x in cl:
        o.location.x = x + 2.2 * t * (1 if x > 0 else -1)
    u = ease(-0.35, 4.6, t)
    ang = lerp(-0.34, 0.05, u)
    D = lerp(150, 425, u)
    sh = math.exp(-t / 0.4) * 1.4
    cam.location = (D * math.sin(ang) + sh * math.sin(f * 2.9), -D * math.cos(ang), lerp(118, 232, u) + sh * math.cos(f * 3.7))
    aim(cam, (0, lerp(10, 26, u), lerp(98, 60, u) + 36 * math.sin(math.pi * min(max((t - 0.2) / 1.95, 0), 1)) ** 2), lerp(-0.05, 0, u))


setup(spp=16)
if __name__ == '__main__':
    run('shot3', 0, L, before)
