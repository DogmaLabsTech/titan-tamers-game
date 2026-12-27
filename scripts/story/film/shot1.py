# Shot 1: the watcher. Night on the headland; a small fire titan looks up and the falling star's light comes over its face.
from plants import *
from land import *

S = reset()
g = args()
L = 100
world(0.9, math.radians(105), 0.50)
pup = Titan('cinderpup', (0, 0, 0), math.radians(33))


def off(f):
    t = f / FPS
    look = ease(1.0, 2.0, t)
    big = smooth(1.5, 2.3, t)
    gasp = smooth(2.0, 2.5, t)
    bl = max(0, 1 - abs(t - 0.70) / 0.09) + 0.9 * max(0, 1 - abs(t - 2.75) / 0.09)
    tw = math.exp(-(((t - 0.32) / 0.09) ** 2))
    ey = (1 + 0.10 * big) * (1 - 0.92 * min(bl, 1))
    return {
        'neck': ((-10 * look, 0, 4 * look), None, None),
        'head': ((-6 + 22 * look, 3 * look, -8 + 12 * look + 2.5 * math.sin(t * 0.9)), None, None),
        'ear.L': ((0, 0, -16 * tw - 20 * big), None, None),
        'ear.R': ((0, 0, 20 * big + 3 * tw), None, None),
        'chest': ((-4 * look, 0, 0), None, None),
        'eye.L': (None, None, (1 + 0.06 * big, ey, 1)),
        'eye.R': (None, None, (1 + 0.06 * big, ey, 1)),
        'mouth': (None, None, (1 - 0.12 * gasp, 0.62 + 0.75 * gasp, 1)),
        'tail.1': ((0, 0, 14 * math.sin(t * 3.2) * (1 - look)), None, None),
        'tail.2': ((0, 0, 10 * math.sin(t * 3.2 - 0.6) * (1 - look)), None, None),
    }


pup.bake(range(0, L + 1), off, idle_speed=0.8)
M = pup.materials()
for k in ('M_EyePaint',):
    b = principled(M[k])
    b.inputs['Roughness'].default_value = 0.25
    b.inputs['Coat Weight'].default_value = 1
    b.inputs['Coat Roughness'].default_value = 0.03
    b.inputs['Coat IOR'].default_value = 1.6
    M[k].node_tree.links.new(b.inputs['Base Color'].links[0].from_socket, b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 0.07

for m in M.values():
    m.cycles.emission_sampling = 'NONE'
b = principled(M['M_Nose'])
b.inputs['Coat Weight'].default_value = 1
b.inputs['Coat Roughness'].default_value = 0.12
fire(pup, L=L)
bb = principled(M['M_Body'])
bb.inputs['Emission Strength'].default_value = min(bb.inputs['Emission Strength'].default_value, 0.35)
if '--nofur' not in sys.argv:
    fur(pup, length=float(g('--fur', '.019')), count=int(g('--hairs', '30000')), kids=int(g('--kids', '16')))
# little lights in the ear flames, so they light the cheeks
for s in ('L', 'R'):
    l = light('POINT', (0, 0, 0), (0, 0, -1), 0.9, (1, 0.42, 0.12), 0.05, 'Ear' + s)
    l.parent = pup.arm
    l.parent_type = 'BONE'
    l.parent_bone = 'fire.' + s
    l.location = (0, 0.02, 0)
    for f in range(0, L + 1):
        l.data.energy = 0.9 * (1 + 0.18 * math.sin(f * 1.7 + (s == 'L')) + 0.12 * math.sin(f * 2.9))
        l.data.keyframe_insert('energy', frame=f)
# the headland
hill = (
    lambda X, Y: 0.10 * vnoise(X * 0.9 + 3, Y * 0.9, 5)
    - 0.05
    - 0.05 * np.clip(np.hypot(X, Y) - 0.9, 0, 9) ** 1.5
    - np.clip(Y - 1.1, 0, 9) ** 2 * 0.9
)
hz = lambda x, y: float(hill(np.array([x]), np.array([y]))[0])
grid('Hill', -4, 4, -2.4, 3, 160, 120, hill, mat('Soil', (0.012, 0.03, 0.016), 0.9))
gm = grass_mat()
petal = mat('Petal', (0.55, 0.68, 0.95), 0.5, (0.25, 0.45, 1.0), 0.35)
core = mat('Core', (1, 0.75, 0.3), 0.5, (1, 0.7, 0.25), 0.8)
cl = [grass_clump('G%d' % i, i, mats=[gm, petal, core], flowers=(3 if i in (2, 5) else 0), h=0.17 + 0.02 * (i % 4)) for i in range(8)]
r = random.Random(3)
n = 0
for i in range(5200):
    x = r.uniform(-2.6, 2.6)
    y = r.uniform(-1.75, 1.7)
    d = math.hypot(x, y + 0.02)
    if d < 0.34:
        continue
    if y < -0.55 and abs(x - 0.05) < 0.55 and r.random() < 0.93:
        continue
    if y < -1.2 and abs(x) < 1.15:
        continue
    o = link(bpy.data.objects.new('g', cl[r.randrange(8) if r.random() < 0.55 else r.choice((0, 1, 3, 4, 6, 7))]))
    o.location = (x, y, hz(x, y) - 0.005)
    k = r.uniform(0.55, 1.15) * (0.62 if d < 0.75 else 1)
    o.scale = (k, k, k)
    o.rotation_euler = (r.uniform(-0.12, 0.12), r.uniform(-0.12, 0.12), r.random() * 6.28)
    n += 1
    if i % 3 == 0:
        ph = r.random() * 6
        for f in range(0, L + 1, 10):
            o.rotation_euler.x = 0.06 * math.sin(f * 0.09 + ph + x * 1.5)
            o.keyframe_insert('rotation_euler', index=0, frame=f)
# short grass under it
for i in range(420):
    x = r.uniform(-0.75, 0.75)
    y = r.uniform(-1.0, 0.6)
    o = link(bpy.data.objects.new('gs', cl[r.choice((0, 1, 3, 4))]))
    o.location = (x, y, hz(x, y) - 0.012)
    k = r.uniform(0.22, 0.40)
    o.scale = (k * 1.5, k * 1.5, k)
    o.rotation_euler = (0, 0, r.random() * 6.28)
# sea, far island, village lights
sea = grid('Sea', -600, 600, 3, 900, 2, 2, lambda X, Y: X * 0 - 22, sea_mat(0.05, 0.9, stretch=(1, 2.2, 1)))
isl = lambda X, Y: -24 + np.clip(1 - np.hypot((X - 66) / 110, (Y - 430) / 60), 0, 1) ** 1.1 * (
    20 + 34 * np.exp(-(((X - 72) / 26) ** 2))
) * (0.65 + 0.7 * vnoise(X * 0.03, Y * 0.03, 9))
grid('Isle', -90, 280, 360, 500, 160, 60, isl, mat('Isle', (0.02, 0.05, 0.09), 1, (0.010, 0.034, 0.085), 0.5), cut=-23)
warm = [emission('W%d' % i, c, e)[0] for i, (c, e) in enumerate((((1, 0.42, 0.12), 60), ((1, 0.60, 0.26), 80), ((0.35, 0.75, 1), 40)))]
sp = bpy.data.meshes.new('dot')
import bmesh

bm = bmesh.new()
bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1)
bm.to_mesh(sp)
bm.free()
for i in range(70):
    x = r.gauss(55, 42)
    y = 372 + r.random() * 30
    me = sp.copy()
    me.materials.append(warm[r.choice((0, 0, 1, 2))])
    o = link(bpy.data.objects.new('v', me))
    o.location = (x, y, -17 + r.random() ** 2 * 22)
    o.scale = (r.uniform(0.25, 0.6),) * 3
# the brightest stars, so they bloom out of focus as well
for i in range(120):
    me = sp.copy()
    me.materials.append(warm[r.choice((1, 2, 2))])
    o = link(bpy.data.objects.new('st', me))
    az = r.uniform(-0.75, 0.75)
    el = r.uniform(0.06, 0.62)
    o.location = (700 * math.sin(az), 700 * math.cos(az), 700 * math.tan(el))
    o.scale = (r.uniform(0.35, 1.0) ** 2 * 1.5 + 0.15,) * 3
# fireflies near and far
ff = emission('Fly', (1, 0.82, 0.35), 22)[0]
for i in range(26):
    me = sp.copy()
    me.materials.append(ff)
    o = link(bpy.data.objects.new('fly', me))
    b0 = Vector((r.uniform(-1.1, 1.3), r.uniform(-0.9, 1.6), r.uniform(0.10, 0.85)))
    o.scale = (0.0035,) * 3
    ph = [r.random() * 6 for _ in range(6)]
    for f in range(0, L + 1, 3):
        t = f / FPS
        o.location = b0 + Vector(
            (
                0.06 * math.sin(t * 0.9 + ph[0]) + 0.03 * math.sin(t * 2.1 + ph[1]),
                0.05 * math.sin(t * 0.7 + ph[2]),
                0.05 * math.sin(t * 1.1 + ph[3]) + 0.02 * t,
            )
        )
        o.keyframe_insert('location', frame=f)
        k = 0.0055 * max(0.05, 0.55 + 0.55 * math.sin(t * 2.6 + ph[4]))
        o.scale = (k,) * 3
        o.keyframe_insert('scale', frame=f)
# light: moon behind (cool rim), sky fill, and the star (gold) that comes over the face
moon = light('AREA', (-2.2, 2.6, 2.6), (0, 0, 0.4), 950, (0.62, 0.80, 1), 0.8, 'Moon')
light('AREA', (-2.5, -2.2, 1.6), (0, 0, 0.4), 46, (0.58, 0.72, 1), 2.2, 'Fill')
star = light('AREA', (2.2, -1.7, 2.4), (0, 0, 0.5), 0, (1, 0.70, 0.36), 0.55, 'Star')
for f in range(0, L + 1):
    t = f / FPS
    e = 430 * smooth(1.35, 3.9, t) ** 1.7 * (1 + 0.05 * math.sin(f * 2.1) * smooth(2, 3, t))
    star.data.energy = e
    star.data.keyframe_insert('energy', frame=f)
    star.location = (lerp(2.6, 1.7, smooth(1.2, 4, t)), -1.9, lerp(2.0, 2.5, smooth(1.2, 4, t)))
    aim(star, (0, -0.1, 0.45))
    star.keyframe_insert('location', frame=f)
    star.keyframe_insert('rotation_quaternion', frame=f)
cam = camera(70, 2.0)
for f in range(0, L + 1):
    t = f / FPS
    u = smooth(-0.8, 4.6, t)
    cam.location = (lerp(0.30, 0.36, u), lerp(-3.0, -2.55, u), lerp(0.40, 0.37, u))
    tgt = Vector((lerp(0.17, 0.13, u), 0, lerp(0.46, 0.52, u)))
    cam.location += Vector((0.004 * math.sin(t * 1.3), 0, 0.004 * math.sin(t * 1.7 + 1)))
    aim(cam, tgt)
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)
    cam.data.dof.focus_distance = (cam.location - Vector((0.12, -0.40, 0.52))).length
    cam.data.dof.keyframe_insert('focus_distance', frame=f)
setup(spp=20)
S.cycles.diffuse_bounces = 2
print('grass', n, flush=True)
if __name__ == '__main__':
    run('shot1', 1, L)
