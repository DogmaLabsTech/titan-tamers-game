# Shot 6: the class, face on. A slow slide along four faces; a small water titan in someone's arms, a leafy one on a shoulder.
from shot5 import *

S = bpy.context.scene
L = int(3.4 * 24)
Y0 = -4.6
k1 = kid(6, (-0.90, Y0 - 0.05, 0), math.pi - 0.10)
k2 = kid(1, (-0.30, Y0 + 0.02, 0), math.pi + 0.05)
k3 = kid(3, (0.35, Y0, 0), math.pi - 0.05)
k4 = kid(0, (0.98, Y0 - 0.04, 0), math.pi + 0.12)
bk = [kid(i, (x, Y0 - 1.0, 0), math.pi) for i, x in ((2, -1.4), (5, -0.05), (4, 0.78))]
ALL = [k1, k2, k3, k4] + bk
from_t = bpy.data.objects
dr = Titan('driplet', (-0.30, Y0 + 0.25, 0.79), math.pi, 0.56)
vi = Titan('vinelet', (0.525, Y0 - 0.03, 1.185), math.pi + 0.35, 0.42)
for T_ in (dr, vi):
    for m in T_.materials().values():
        m.cycles.emission_sampling = 'NONE'
        b = principled(m)


def od(f):
    t = f / FPS
    h = max(0, math.sin((t - 1.0) * 7)) * smooth(0.9, 1.2, t)
    return {
        'body': ((0, 0, 5 * math.sin(t * 3)), None, (1 + 0.03 * h, 1 - 0.04 * h, 1 + 0.03 * h)),
        'head': ((-8, 0, 7 * math.sin(t * 2.2)), None, None),
    }


def ov(f):
    t = f / FPS
    return {'head': ((-4, 0, -10 * smooth(0.8, 1.3, t)), None, None)}


dr.bake(range(0, L + 1), od, 1.2)
vi.bake(range(0, L + 1), ov, 1.0, 0.3)


def hold(p, t, side='both'):
    pass


fill = light('AREA', (0.4, -1.9, 2.5), (0, Y0, 1.2), 150, (1, 0.90, 0.76), 2.2, 'Fill')
fill.data.use_shadow = True
cam = camera(54, 2.2)
BL = [(0.55, 1), (2.25, 0), (1.45, 2), (1.0, 3), (2.7, 2)]


def before(f):
    t = f / FPS
    q.before(f)
    u = ease(-0.5, 3.9, t)
    for i, p in enumerate(ALL):
        ph = i * 1.9
        p.start('idle', f * 0.8 + i * 13)
        p.yaw('chest', 2 * math.sin(t * 1.1 + ph))
        bl = max([0] + [1 - abs(t - a) / 0.085 for a, k in BL if k == i])
        if p is k1:  # looks up, then grins at the neighbour's titan
            a = ease(1.1, 1.7, t)
            p.nod('head', -9 + 7 * a)
            p.yaw('head', -6 - 20 * a + 2 * math.sin(t))
            p.face(
                smile=0.7 + 0.5 * a,
                open_=0.12 + 0.42 * a,
                browup=0.35 + 0.4 * a,
                look=(lerp(0.05, 0.24, a), lerp(0.16, -0.10, a)),
                blink=bl,
            )
        elif p is k2:  # holds the little one close and laughs
            j = 0.012 * math.sin(t * 11) * smooth(1.0, 1.4, t) * (1 - smooth(2.2, 2.8, t))
            p.nod('head', -3 + 9 * smooth(1.0, 1.6, t))
            p.tilt('head', 7 * smooth(0.9, 1.5, t))
            p.move('chest', (0, 0, j))
            for sd, s in (('R', 1), ('L', -1)):
                c = p.rest['upper_arm.' + sd].to_translation()
                p.reach(sd, (s * 0.11, 0.30, 0.80 if sd == 'R' else 0.87), (s * 0.8, -0.2, -0.6))
                p.hand(sd, (-s * 0.9, 0.25, 0.05), (0, 0.2, 1))
            h = smooth(1.0, 1.6, t)
            p.face(
                smile=1.0,
                open_=0.25 + 0.45 * h + 0.08 * math.sin(t * 11) * h,
                browup=0.3 + 0.3 * h,
                blink=max(bl, 0.28 * h),
                look=(0, lerp(0.10, -0.16, h)),
            )
        elif p is k3:  # surprised by the one on the shoulder
            a = ease(0.75, 1.05, t)
            c_ = ease(1.7, 2.2, t)
            p.yaw('head', -8 + 30 * 0 - 26 * a * (1 - 0.55 * c_))
            p.nod('head', -4 + 2 * a)
            p.tilt('head', -5 * a)
            p.face(
                smile=lerp(0.6, 1.05, c_),
                open_=0.05 + 0.40 * a * (1 - c_) + 0.45 * c_,
                round_=0.9 * a * (1 - c_),
                width=lerp(1, 0.75, a * (1 - c_)),
                browup=0.2 + 0.9 * a * (1 - 0.4 * c_),
                look=(0.32 * a * (1 - 0.5 * c_), 0.10),
                blink=bl,
                pupil=0.40 - 0.06 * a * (1 - c_),
            )
        elif p is k4:
            n = max(0, math.sin((t - 0.4) * 6)) * (1 - smooth(1.3, 1.6, t))
            p.nod('head', -8 + 3 * n)
            p.yaw('head', 10 + 10 * ease(1.6, 2.1, t))
            p.face(smile=0.95, open_=0.12 + 0.3 * ease(1.6, 2.1, t), browup=0.3, blink=bl, look=(-0.12, 0.12))
        else:
            p.nod('head', -7)
            p.face(smile=0.9, open_=0.2)
        p.swing = (0.018 * math.sin(t * 3.4 + ph), 0.014 * math.sin(t * 2.7 + ph))
        p.done()
    cam.location = (lerp(-1.15, 0.72, u), Y0 + 2.75 - 0.25 * u, lerp(1.38, 1.44, u))
    tx = lerp(-0.62, 0.42, u)
    aim(cam, (tx, Y0, 1.31))
    cam.data.dof.focus_distance = (cam.location - Vector((tx, Y0 + 0.1, 1.4))).length


for o in bpy.data.objects:
    if o.type == 'MESH':
        o.cycles.shadow_terminator_offset = 0.12
        o.cycles.shadow_terminator_geometry_offset = 0.15
setup(spp=12)
flat_exposure()
if __name__ == '__main__':
    run('shot6', 0, L, before)
