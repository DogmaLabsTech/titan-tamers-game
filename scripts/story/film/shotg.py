# Shot 6b: "We help them grow." A small fire titan in front of the class; light winds round it, and it stands there grown.
from shot5 import *
from fx import *

S = bpy.context.scene
L = 81
Y0 = -3.95
ZS = 0.43
kids = [
    (kid(1, (-1.05, Y0, 0), math.pi + 0.1), 0),
    (kid(6, (0.95, Y0 - 0.1, 0), math.pi - 0.1), 1),
    (kid(3, (-0.15, Y0 - 0.55, 0), math.pi), 2),
    (kid(4, (1.75, Y0 - 0.5, 0), math.pi - 0.15), 3),
    (kid(0, (-1.85, Y0 - 0.45, 0), math.pi + 0.15), 4),
]
pup = Actor('cinderpup', (0, -2.3, 0), math.pi, 0.85, (0.018, 18000, 12))
fire(pup, L=L + 1)
bh = Actor('blazehound', (0, -2.5, 0), math.pi, 1.0, (0.028, 24000, 14))
P0 = Vector((0, -1.55, ZS))
rib = [
    Tube('rib%d' % i, trail_mat('rib%d' % i, c, 2.6, 1.4), 46) for i, c in enumerate(((1, 0.42, 0.08), (1, 0.72, 0.20), (1, 0.25, 0.05)))
]
fl = Flash((1, 0.70, 0.38), 0.62, 'gf', 900, 7)
rg = Ring((1, 0.60, 0.20), 6, 'gr')
em1 = Sparks(170, (1, 0.50, 0.10), 50, (0.8, 4.2), (0.6, 1.6), (0.006, 0.018), 71, -0.6, 0.9, 1.8, name='ge')
up = Sparks(80, (1, 0.62, 0.22), 40, (0.3, 1.2), (0.8, 1.6), (0.004, 0.010), 72, -1.6, 1.5, 1.0, name='gu')
fill = light('AREA', (0.8, 1.4, 2.7), (0, -1.6, 1.0), 150, (1, 0.90, 0.76), 2, 'FillG')
glow = light('POINT', (0, -1.1, 1.05), (0, 0, 0), 0, (1, 0.55, 0.2), 0.5, 'GlowG')
cam = camera(38, 3.2)
TG = 1.42


def before(f):
    t = f / FPS
    q.before(f + 60)
    a = t - TG
    pop = math.exp(-max(a, 0) / 0.16) if a >= 0 else 0
    ch = smooth(0.55, TG, t)
    pup.hide(a >= 0)
    bh.hide(a < 0)
    k = 0.85 * (1 + 0.16 * ch + 0.03 * math.sin(t * 30) * ch)
    pup.place((0, -1.5, ZS + 0.10 * ch), math.pi - 0.18 * (1 - ch), k)
    pup.act(
        'idle',
        f * 1.3,
        {'head': ((-12 - 10 * ch, 0, 6 * math.sin(t * 2) * (1 - ch)),), 'tail.1': ((0, 0, 16 * math.sin(t * 12) * (1 - ch)),)},
    )
    g_ = 1 + 0.16 * math.exp(-max(a, 0) * 5) * math.cos(max(a, 0) * 13)
    shk = smooth(0.25, 0.45, a) * (1 - smooth(0.85, 1.1, a))
    bh.place((0, -1.75, ZS), math.pi - 0.30, 1.0 * g_)
    bh.act(
        'idle',
        f * 1.1,
        {
            'head': ((lerp(-22, -6, smooth(0.0, 0.5, a)), 0, 20 * math.sin(a * 19) * shk),),
            'mane': ((0, 0, -13 * math.sin(a * 19 - 0.7) * shk),),
            'chest': ((-5 * (1 - smooth(0, 0.6, a)), 0, 0),),
            'tail.1': ((0, 0, 14 * math.sin(a * 9)),),
        },
    )
    for i, r_ in enumerate(rib):
        fade = ch * (1 - smooth(0, 0.22, a))
        r_.o.hide_render = fade < 0.02
        h = t * 7.5 + i * 2.094
        us = np.linspace(0, 1, 46)
        R_ = lerp(1.05, 0.62, ch)
        r_.set(
            [
                P0
                + Vector(
                    (
                        R_ * (1.1 - 0.35 * u) * math.cos(h + u * 5.2),
                        R_ * (1.1 - 0.35 * u) * math.sin(h + u * 5.2),
                        0.05 + (1.15 * u) * lerp(0.6, 1.15, ch) + 0.05 * i,
                    )
                )
                for u in us
            ],
            0.045 * fade + 0.0005,
        )
    c_ = P0 + Vector((0, 0.1, 0.62))
    fl.set(c_, 1.15 * pop + 0.28 * ch * (a < 0))
    rg.set(P0 + Vector((0, 0, 0.03)), 0.3 + 2.8 * (1 - math.exp(-max(a, 0) * 4)), max(0, 0.8 - a * 1.5) if a >= 0 else 0)
    em1.set(c_, a)
    up.set(P0 + Vector((0, 0, 0.1)), t - 0.5)
    glow.data.energy = 45 * ch * (a < 0) + 500 * pop + 18 * (a >= 0)
    for p, i in kids:
        p.start('idle', f * 0.8 + i * 11)
        w = smooth(TG - 0.7, TG - 0.1, t)
        y = smooth(TG + 0.05, TG + 0.4, t)
        p.nod('head', 10 - 2 * w - 6 * y)
        p.nod('chest', 4 * w - 5 * y)
        if i in (0, 1):
            for sd, s in (('R', 1), ('L', -1)):
                c = p.rest['upper_arm.' + sd].to_translation()
                H = p.G['hand.' + sd].to_translation()
                m_ = Vector((s * 0.07, 0.20, c.z - 0.03))
                u_ = c + Vector((s * (0.20 + 0.03 * math.sin(t * 12 + i)), 0.14, 0.40))
                p.reach(sd, H.lerp(m_, w).lerp(u_, y), (s, -0.1, -0.5))
                p.hand(sd, Vector((-s * 0.3, 0.1, 1)).lerp(Vector((s * 0.15, 0.1, 1)), y), (-s, 0, 0), max(w, y))
        p.move('root', (0, 0, 0.06 * max(0, math.sin((t - TG) * 10 + i)) * y))
        p.face(
            smile=0.75 + 0.4 * y,
            open_=0.15 + 0.35 * w + 0.1 * y,
            round_=0.8 * w * (1 - y),
            browup=0.3 + 0.7 * w * (1 - 0.4 * y),
            look=(0, -0.18),
            pupil=0.42 - 0.08 * w,
        )
        p.swing = (0.02 * math.sin(t * 4 + i), 0.02 * math.sin(t * 3 + i))
        p.done()
    u = ease(-0.4, 3.5, t)
    sh = 0.03 * math.exp(-max(a, 0) * 7) if a >= 0 else 0
    cam.location = Vector((lerp(0.55, 0.30, u), lerp(0.95, 1.65, smooth(TG - 0.4, TG + 0.5, t)), ZS + lerp(0.42, 0.60, u))) + Vector(
        (sh * math.sin(t * 81), 0, sh * math.cos(t * 93))
    )
    aim(cam, (0, -1.6, ZS + lerp(0.42, 0.70, smooth(TG - 0.4, TG + 0.3, t))))
    cam.data.dof.focus_distance = (cam.location - Vector((0, -1.3, ZS + 0.5))).length


for o in bpy.data.objects:  # no wide white shine of the soft lights on the eyes
    if o.type == 'LIGHT' and o.data.type == 'AREA':
        o.visible_glossy = False
    if o.type == 'MESH':
        o.cycles.shadow_terminator_offset = 0.12
        o.cycles.shadow_terminator_geometry_offset = 0.15
setup(spp=10)
flat_exposure()
if __name__ == '__main__':
    run('shotg', 0, L, lambda f: (before(f), before(f)))
