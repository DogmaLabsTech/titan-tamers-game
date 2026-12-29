# Shot 10: the professor, close. a "Welcome, young tamers!"  b "It could be you..." and the light takes the picture.
from shot5 import *
from fx import *

S = bpy.context.scene
CUT = [0, 58, 150]
L = CUT[-1] - 1
P = prof((0, -0.55, 0.43), 0, bell=0.22)
fill = light('AREA', (1.6, -3.0, 2.6), (0, -0.5, 1.9), 120, (1, 0.90, 0.76), 1.6, 'FillP')
back = light('AREA', (-1.7, 1.6, 3.2), (0, -0.5, 1.9), 260, (1, 0.86, 0.62), 0.8, 'BackP')
pet = Actor('cinderpup', (0, 0, -9), 0, 0.62, (0.017, 15000, 11))
fire(pet, L=L + 1)
ball_, rad = tamer_ball()
BK = 0.076 / rad
glint = Flash((1, 0.86, 0.55), 0.075, 'gl', 14)
gs = Sparks(34, (1, 0.80, 0.35), 60, (0.15, 0.75), (0.4, 1.1), (0.003, 0.008), 7, -0.15, 0.5, name='gs')
cam = camera(60, 2.2)


def talk(t, k=1):
    return k * (0.18 + 0.34 * abs(math.sin(t * 8.3)) * (0.55 + 0.45 * math.sin(t * 3.1 + 0.7)))


def before(f):
    part = 0 if f < CUT[1] else 1
    t = (f - CUT[part]) / FPS
    q.before(f + 30)
    P.start('idle', f * 0.8)
    P.move('head', (0, 0, -0.020))
    if part == 0:
        P.root.location = (0, -0.55, 0.43)
        pet.hide(True)
        ball_.scale = (1e-4,) * 3
        ball_.location = (0, 0, -9)
        o = ease(0.10, 0.75, t)
        P.nod('chest', -4 * o)
        P.nod('head', 5 - 11 * ease(0.15, 0.6, t) + 2 * math.sin(t * 5))
        P.yaw('head', 6 * math.sin(t * 1.7))
        P.tilt('head', 3 * math.sin(t * 2.2))
        for sd, s in (('R', 1), ('L', -1)):
            c = P.rest['upper_arm.' + sd].to_translation()
            H = P.G['hand.' + sd].to_translation()
            P.reach(sd, H.lerp(c + Vector((s * 0.34, 0.30, -0.06 + 0.03 * math.sin(t * 3))), o), (s * 0.5, -0.3, -1))
            P.hand(sd, (s * 0.55, 0.65, 0.5), (0, 0.1, 1), 0.9 * o)
        sp = t < 1.75
        P.face(
            smile=1.05,
            open_=talk(t) if sp else 0.32,
            browup=0.55 * ease(0.1, 0.5, t),
            blink=max(0, 1 - abs(t - 1.35) / 0.085),
            look=(0.03, -0.05),
        )
        P.done()
        bpy.context.view_layer.update()
        F = Vector(P.at('head', P.head_c))
        u = ease(-0.5, 2.8, t)
        cam.data.lens = 74
        cam.location = Vector((lerp(0.55, 0.30, u), lerp(-2.95, -2.55, u), 1.92))
        aim(cam, F + Vector((-0.02, 0, -0.095)))
        cam.data.dof.focus_distance = (cam.location - F).length - 0.10
    else:  # down to our height, a hand on the heart, then held out to us
        d = ease(0, 0.9, t)
        P.root.location = (0, -2.05, lerp(-0.12, -0.42, d))
        P.nod('chest', 12 * d)
        P.nod('head', lerp(2, -8, d) + 2 * math.sin(t * 2.6))
        P.tilt('head', 6 * ease(1.2, 2.0, t))
        h = ease(0.05, 0.6, t) * (1 - ease(1.35, 2.0, t))
        r_ = ease(1.4, 2.1, t)
        c = P.rest['chest'].to_translation()
        H = P.G['hand.R'].to_translation()
        ch = P.frame_of('chest')
        heart = ch @ (c + Vector((0.02, 0.21, 0.10)))
        sh = P.G['upper_arm.R'].to_translation()
        out = sh + Vector((-0.03, 0.40, -0.10))
        P.reach('R', H.lerp(heart, h).lerp(out, r_), (0.8, -0.2, -0.6))
        P.hand(
            'R',
            Vector((-0.9, 0.2, 0.25)).lerp(Vector((-0.10, 1, 0.10)), r_),
            Vector((0, 0.1, 1)).lerp(Vector((1, 0.05, 0.12)), r_),
            max(h, r_),
        )
        P.face(
            smile=0.95,
            open_=talk(t + 0.3, 0.85) if 0.35 < t < 1.0 or 1.5 < t < 2.55 else 0.10,
            browup=0.35 + 0.3 * r_,
            worry=0.25 * h,
            blink=max(0, 1 - abs(t - 1.18) / 0.09),
            look=(0, 0.04),
            pupil=0.44,
        )
        P.done()
        bpy.context.view_layer.update()
        F = Vector(P.at('head', P.head_c))
        pet.hide(True)
        # a Tamer Ball for us, in the open hand
        HM = P.root.matrix_world @ P.arm.matrix_local @ P.G['hand.R'].to_translation()
        g_ = t - 1.72
        k_ = smooth(0, 0.16, g_) * (1 + 0.25 * math.exp(-max(g_, 0) * 7) * math.sin(max(g_, 0) * 22))
        bp_ = HM + Vector((0, -0.085, 0.086 + 0.004 * math.sin(t * 3)))
        ball_.location = bp_
        ball_.scale = (max(BK * k_, 1e-4),) * 3
        ball_.rotation_euler = (-0.15, 0, 0.5 - 1.1 * math.exp(-max(g_, 0) * 3))
        glint.set(bp_, 0.9 * math.exp(-abs(g_) * (14 if g_ < 0 else 5)))
        gs.set(bp_, g_)
        u = ease(-0.5, 4.2, t)
        cam.data.lens = lerp(50, 56, u)
        cam.location = Vector((lerp(0.12, 0.04, u), -4.25, 1.18))
        aim(cam, Vector((F.x - 0.06, F.y, F.z - 0.17)))
        cam.data.dof.focus_distance = (cam.location - F).length - 0.10


for o in bpy.data.objects:  # no wide white shine of the soft lights on the eyes
    if o.type == 'LIGHT' and o.data.type == 'AREA':
        o.visible_glossy = False
    if o.type == 'MESH':
        o.cycles.shadow_terminator_offset = 0.12
        o.cycles.shadow_terminator_geometry_offset = 0.15
setup(spp=10)
flat_exposure()
if __name__ == '__main__':
    run('shot10', 0, L, lambda f: (before(f), before(f)))
