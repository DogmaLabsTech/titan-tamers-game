# Moving titans by hand, and light: arcs, sparks, flashes, rings, the Tamer Ball.
from square import *


class Actor(Titan):
    """A titan posed anew each picture: act(clip, frame, {bone: (euler degrees, move, scale)}, blend to a second clip)."""

    def __init__(self, name, loc=(0, 0, 0), yaw=0, scale=1, furry=None, bald=None):
        super().__init__(name, loc, yaw, scale)
        self.cache = {}
        ad = self.arm.animation_data
        for m in self.mesh.data.materials:
            m.cycles.emission_sampling = 'NONE'
        if furry:
            fur(
                self,
                length=furry[0],
                count=furry[1],
                kids=furry[2],
                bald=tuple(m.name.split('.')[0] for m in self.mesh.data.materials if not m.name.startswith('M_Body')),
                face_r=0.16,
                bald_r=0.022,
                **(furry[3] if len(furry) > 3 else {}),
            )
        for c in self.acts:
            self.sample(c)
        self.arm.animation_data_clear()
        for b in self.arm.pose.bones:
            b.rotation_mode = 'QUATERNION'

    def sample(self, c):
        act = self.acts[c]
        ad = self.arm.animation_data_create()
        ad.action = act
        if act.slots:
            ad.action_slot = act.slots[0]
        a, b = act.frame_range
        self.cache[c] = []
        for i in range(int(round(b - a)) + 1):
            bpy.context.scene.frame_set(int(a) + i)
            self.cache[c].append({p.name: p.matrix_basis.copy() for p in self.arm.pose.bones})

    def _get(self, c, t, loop):
        C = self.cache[c]
        n = len(C) - 1
        t = t % n if loop else min(max(t, 0), n)
        i = int(t)
        return C[i], C[min(i + 1, n)], t - i

    def act(self, clip, t, off={}, loop=True, to=None, mix=0, to_t=0, to_loop=False):
        A, B, k = self._get(clip, t, loop)
        if to and mix > 0:
            A2, B2, k2 = self._get(to, to_t, to_loop)
        for b in self.arm.pose.bones:
            m = A[b.name].lerp(B[b.name], k)
            if to and mix > 0:
                m = m.lerp(A2[b.name].lerp(B2[b.name], k2), mix)
            if b.name in off:
                e, dl, ds = (tuple(off[b.name]) + (None, None, None))[:3]
                if e:
                    m = m @ Euler([math.radians(v) for v in e]).to_matrix().to_4x4()
                if dl:
                    m = Matrix.Translation(dl) @ m
                if ds is not None:
                    s = (ds,) * 3 if not hasattr(ds, '__len__') else ds
                    m = m @ Matrix.Diagonal((*s, 1))
            b.matrix_basis = m

    def place(self, loc, yaw=None, scale=None, pitch=0, roll=0):
        self.root.location = loc
        if yaw is not None:
            self.root.rotation_euler = (pitch, roll, yaw)
        if scale is not None:
            self.root.scale = (scale,) * 3 if not hasattr(scale, '__len__') else scale

    def hide(self, h):
        self.mesh.hide_render = h


class Arcs:
    """Lightning: jagged threads that jump anew every other picture."""

    def __init__(self, n, col=(0.45, 0.75, 1), strength=60, r=0.006, seg=9, name='arc'):
        m, _ = emission(name, col, strength)
        self.t = [Tube2(name, m, r) for _ in range(n)]
        self.seg = seg
        for t in self.t:
            t.o.hide_render = True  # nothing shows before its first set(), whichever picture is drawn first

    def set(self, f, pairs, jag=0.08, k=1.0):
        for i, t in enumerate(self.t):
            if i >= len(pairs) or k <= 0.01:
                t.o.hide_render = True
                continue
            t.o.hide_render = False
            r = random.Random(f // 2 * 131 + i * 17)
            a, b = Vector(pairs[i][0]), Vector(pairs[i][1])
            d = (b - a).length
            P = []
            for j in range(self.seg + 1):
                u = j / self.seg
                w = math.sin(u * math.pi) ** 0.6 * d * jag * 2
                P.append(a.lerp(b, u) + Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))) * w * 0.6)
            t.set(P, [k * (0.5 + 0.9 * r.random()) * (1 - 0.4 * j / self.seg) for j in range(self.seg + 1)])


class Sparks:
    """A burst at a place and time: set(t since the burst)."""

    def __init__(
        self, n, col, strength, speed=(1, 4), life=(0.3, 0.9), size=(0.008, 0.022), seed=1, grav=3.0, up=0.3, drag=3.0, name='spark'
    ):
        m = [emission(name + str(i), tuple(min(1, c * (1 - 0.4 * i) + 0.35 * i) for c in col), strength)[0] for i in range(2)]
        ms = [ball(name + str(i), x, 2 if size[1] > 0.03 else 1) for i, x in enumerate(m)]
        r = random.Random(seed)
        self.p = []
        self.g = grav
        self.dr = drag
        for i in range(n):
            o = link(bpy.data.objects.new(name, ms[i % 2]))
            d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(up, 1))).normalized()
            o.rotation_mode = 'QUATERNION'
            o.hide_render = True
            self.p.append((o, d * r.uniform(*speed), r.uniform(*life), r.uniform(*size), r.random() * 6))

    def set(self, at, t, stretch=1.8):
        for o, v, l, s, ph in self.p:
            a = t / l
            if not 0 <= a < 1:
                o.hide_render = True
                continue
            o.hide_render = False
            k = (1 - math.exp(-self.dr * t)) / self.dr
            o.location = Vector(at) + v * k + Vector((0, 0, -0.5 * self.g * t * t))
            vel = v * math.exp(-self.dr * t) + Vector((0, 0, -self.g * t))
            st = 1 + stretch * min(1, vel.length / 3)
            o.rotation_quaternion = vel.to_track_quat('Z', 'Y')
            q = s * (1 - a) ** 0.6
            o.scale = (q, q, q * st)


class Flash:
    """A soft bloom of light that faces the camera: a hot middle, a wide glow and a few long rays."""

    def __init__(self, col=(1, 0.85, 0.6), r=0.1, name='flash', e=300, strength=8):
        me = bpy.data.meshes.new(name)
        me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new(name)
        nt = nodes(m)
        nt.nodes.clear()
        S = Sock(nt)
        tc = S('TexCoord')
        sp = S('SeparateXYZ', {0: tc.outputs['Object']})
        rr = S('VectorMath', {0: tc.outputs['Object']}, operation='LENGTH').outputs['Value']
        an = math_(S, 'ARCTAN2', sp.outputs[1], sp.outputs[0])
        ray = math_(S, 'POWER', math_(S, 'ABSOLUTE', math_(S, 'SINE', math_(S, 'MULTIPLY', an, 3))), 14)
        ray2 = math_(S, 'POWER', math_(S, 'ABSOLUTE', math_(S, 'SINE', math_(S, 'ADD', math_(S, 'MULTIPLY', an, 7), 0.6))), 9)
        fall = math_(S, 'POWER', math_(S, 'SUBTRACT', 1, rr, clamp=True), 2.6)
        core = math_(S, 'EXPONENT', math_(S, 'MULTIPLY', math_(S, 'MULTIPLY', rr, rr), -26))
        rays = math_(S, 'MULTIPLY', fall, math_(S, 'ADD', math_(S, 'MULTIPLY', ray, 0.55), math_(S, 'MULTIPLY', ray2, 0.30)))
        a = math_(S, 'ADD', math_(S, 'ADD', core, math_(S, 'MULTIPLY', fall, 0.30)), rays, clamp=True)
        self.k = S('Math', {0: a, 1: 1}, operation='MULTIPLY')
        self.k.use_clamp = True
        cm = S('Mix', {0: math_(S, 'MULTIPLY', core, 0.9), 6: (*col, 1), 7: (1, 0.97, 0.92, 1)}, data_type='RGBA')
        em = S('Emission', {0: cm.outputs[2], 1: strength})
        tr = S('BsdfTransparent')
        mx = S('MixShader', {0: self.k.outputs[0], 1: tr.outputs[0], 2: em.outputs[0]})
        S('OutputMaterial', {0: mx.outputs[0]})
        m.cycles.emission_sampling = 'NONE'
        me.materials.append(m)
        self.o = link(bpy.data.objects.new(name, me))
        self.o.hide_render = True
        self.o.rotation_mode = 'QUATERNION'
        self.o.visible_shadow = False
        self.o.visible_diffuse = False
        self.o.visible_glossy = False
        self.l = light('POINT', (0, 0, 0), (0, 0, -1), 0, col, 0.25, name + 'L')
        self.r = r
        self.en = e

    def set(self, at, k):
        c = bpy.context.scene.camera
        self.o.hide_render = k < 0.02
        d = Vector(c.location) - Vector(at)
        self.o.location = Vector(at) + (d.normalized() * 0.45 if d.length > 1 else Vector())
        self.o.scale = (self.r * 2.7 * (0.55 + 0.45 * min(k, 1.5)),) * 3
        self.o.rotation_quaternion = d.to_track_quat('Z', 'Y')
        self.k.inputs[1].default_value = k
        self.l.location = at
        self.l.data.energy = self.en * k


class Ring:
    """A ring of light, flat on the ground or facing the camera."""

    def __init__(self, col, strength=12, name='ring'):
        me = bpy.data.meshes.new(name)
        N = 72
        V = []
        F = []
        for i in range(N):
            a = i / N * 2 * math.pi
            [V.append((math.cos(a) * q, math.sin(a) * q, 0)) for q in (0.90, 0.97, 1.0)]
        for i in range(N):
            j = (i + 1) % N
            F += [(3 * i, 3 * i + 1, 3 * j + 1, 3 * j), (3 * i + 1, 3 * i + 2, 3 * j + 2, 3 * j + 1)]
        me.from_pydata(V, [], F)
        m = bpy.data.materials.new(name)
        nt = nodes(m)
        nt.nodes.clear()
        S = Sock(nt)
        tc = S('TexCoord')
        ln = S('VectorMath', {0: tc.outputs['Object']}, operation='LENGTH')
        mr = S('MapRange', {0: ln.outputs['Value'], 1: 0.90, 2: 0.975, 3: 0, 4: 1})
        mr2 = S('MapRange', {0: ln.outputs['Value'], 1: 0.975, 2: 1.0, 3: 1, 4: 0})
        self.k = S('Math', {0: math_(S, 'MULTIPLY', mr.outputs[0], mr2.outputs[0]), 1: 1}, operation='MULTIPLY')
        e = S('Emission', {0: (*col, 1), 1: strength})
        tr = S('BsdfTransparent')
        mx = S('MixShader', {0: self.k.outputs[0], 1: tr.outputs[0], 2: e.outputs[0]})
        S('OutputMaterial', {0: mx.outputs[0]})
        m.cycles.emission_sampling = 'NONE'
        me.materials.append(m)
        self.o = link(bpy.data.objects.new(name, me))
        self.o.hide_render = True
        self.o.rotation_mode = 'QUATERNION'

    def set(self, at, r, k, face=None):
        self.o.hide_render = k < 0.01
        self.o.location = at
        self.o.scale = (r, r, 1)
        self.k.inputs[1].default_value = k
        self.o.rotation_quaternion = (Vector(face) - Vector(at)).to_track_quat('Z', 'Y') if face is not None else Quaternion()


def tamer_ball():
    ms = bevel(imp('items/tamer-ball.glb'), 0.0008)
    r = link(bpy.data.objects.new('Ball', None))
    r.rotation_mode = 'XYZ'
    P = np.array([mw @ v.co for me, mw in ms for v in me.vertices])
    c = (P.max(0) + P.min(0)) / 2
    rad = (P.max(0) - P.min(0)).max() / 2
    for me, mw in ms:
        o = link(bpy.data.objects.new('ball', me))
        o.parent = r
        o.matrix_basis = Matrix.Translation(-Vector(c)) @ mw
        for m in me.materials:
            b = principled(m)
            b.inputs['Coat Weight'].default_value = 0.8
            b.inputs['Roughness'].default_value = 0.3
    return r, rad
