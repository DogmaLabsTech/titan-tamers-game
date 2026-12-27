# Shot 5: graduation. Over the class to the stage, the professor opens their arms; caps and confetti.
from square import *

S = reset()
g = args()
L = int(3.4 * 24)
day()
q = Square(
    conf=750,
    front="shot10" in sys.argv[0] or "shot5" in sys.argv[0],
    back="shot6" in sys.argv[0] or "shotg" in sys.argv[0],
    grass=2600,
    conf_vol=(-5, 5, -9, 1.5, 6),
)
TEAL = '12404c'
NAVY = '1b2f78'


def prof(loc=(0, -0.55, 0.43), yaw=0, bell=1.0):
    p = Person(
        'story/people/man.glb', dict(skin=SK['tan'], hair=HR['dark'], extra=TEAL, top=TEAL, bottom='22242e', trim="e8c25a"), loc, yaw, 1.06
    )
    p.gown(hx(TEAL), bell_=bell)
    return p


KID = [
    ('boy', 'deep', 'black', (0.10, 0.045, 0.02)),
    ('girl', 'peach', 'straw', (0.03, 0.16, 0.45)),
    ('tinkerer', 'honey', 'ginger', (0.05, 0.25, 0.08)),
    ('explorer', 'tan', 'black', (0.12, 0.06, 0.02)),
    ('girl', 'fair', 'ginger', (0.03, 0.28, 0.12)),
    ('boy', 'honey', 'chestnut', (0.16, 0.08, 0.03)),
    ('tinkerer', 'brown', 'black', (0.10, 0.05, 0.02)),
    ('explorer', 'peach', 'chestnut', (0.05, 0.18, 0.4)),
]


def kid(i, loc, yaw, sub=1):
    m, s, h, ir = KID[i % 8]
    p = Person(
        'story/people/%s.glb' % m,
        dict(skin=SK[s], hair=HR[h], top=NAVY, bottom=NAVY, extra=NAVY, trim=NAVY),
        loc,
        yaw,
        1.0 - 0.03 * (i % 3),
        iris=ir,
        subsurf=sub,
    )
    p.gown(hx(NAVY))
    p.cap(hx(NAVY))
    return p


if __name__ == '__main__':
    P = prof()
    r = random.Random(3)
    kids = []
    for i, (x, y) in enumerate(
        ((-1.75, -4.6), (-0.62, -4.75), (0.60, -4.62), (1.80, -4.8), (-1.2, -5.75), (0.02, -5.9), (1.25, -5.7), (2.5, -5.85))
    ):
        kids.append((kid(i, (x, y, 0), math.pi + r.uniform(-0.1, 0.1)), r.random() * 60, r.random() * 6))
    cam = camera(40, 4.5)
    face = light('AREA', (-1.3, -4.2, 3.3), (0, -0.55, 1.9), 230, (1, 0.90, 0.76), 1.8, 'Face')
    face.visible_glossy = False

    def before(f):
        t = f / FPS
        q.before(f)
        u = ease(-0.6, 3.3, t)
        P.start('idle', f * 0.8)
        o = ease(0.35, 1.25, t)
        P.nod('chest', -5 * o)
        P.nod('head', 4 - 7 * o)
        P.yaw('head', 5 * math.sin(t * 1.1))
        for sd, s in (('R', 1), ('L', -1)):
            c = P.rest['upper_arm.' + sd].to_translation()
            H = P.rest['hand.' + sd].to_translation()
            a = Vector((s * 0.22, 0.24, 1.02)).lerp(c + Vector((s * 0.44, 0.16, 0.08 + 0.02 * math.sin(t * 2.4))), o)
            P.reach(sd, a, (s * 0.5, -0.3, -1))
            P.hand(sd, Vector((s * 0.75, 0.45, 0.45)), Vector((0, 0.2, 1)), 0.8 * o)
        P.face(smile=1.0, open_=0.35 + 0.25 * abs(math.sin(t * 7)) * (t > 0.5), browup=0.5 * o, blink=max(0, 1 - abs(t - 1.7) / 0.1))
        P.done()
        for k, (p, ph, p2) in enumerate(kids):
            p.start('idle', f * 0.8 + ph)
            hop = max(0, math.sin((t - 1.3) * 6.5 + p2)) * (k in (1, 3, 6)) * smooth(1.2, 1.7, t)
            p.move('root', (0, 0, 0.07 * hop))
            p.yaw('head', 7 * math.sin(t * 1.3 + p2))
            p.nod('head', -9)
            if k in (0, 2, 5):  # arms up
                a = ease(0.9 + 0.2 * k % 0.5, 1.6 + 0.2 * k % 0.5, t)
                for sd, s in (('R', 1), ('L', -1)):
                    c = p.rest['upper_arm.' + sd].to_translation()
                    H = p.rest['hand.' + sd].to_translation()
                    p.reach(sd, H.lerp(c + Vector((s * 0.20 + 0.03 * math.sin(t * 9 + p2), 0.12, 0.42)), a), (s, -0.1, -0.2))
                    p.hand(sd, (s * 0.15, 0.1, 1), (-s, 0, 0), a)
            p.swing = (0.02 * math.sin(t * 4 + p2), 0.02 * math.sin(t * 3 + p2))
            p.face()
            p.done()
        cam.location = (lerp(2.0, 0.75, u), lerp(-9.8, -7.6, u), lerp(3.1, 1.95, u))
        aim(cam, (lerp(0.1, 0.05, u), 0.3, lerp(1.8, 1.9, u)))
        cam.data.dof.focus_distance = (cam.location - Vector((0, -0.55, 1.6))).length

    setup(spp=10)
    flat_exposure()
    run('shot5', 0, L, before)
