# The film's professor: the game's grown man with a face, hair, beard and glasses of their own.
from people import *

SKIN, HAIR = 'c4835a', '1b1516'


def _spline(P, n):
    """n points on a smooth line through P."""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for t in np.linspace(0, len(P) - 1 - 1e-6, n):
        i = int(t)
        u = t - i
        a, b, c, d = Q[i : i + 4]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u**3))
    return np.array(out)


class Professor(Person):
    def __init__(self, loc=(0, 0, 0), yaw=0, scale=1, colours=None):
        super().__init__(
            'story/people/man.glb', dict(colours or {}, skin=SKIN, hair=HAIR, brow=HAIR), loc, yaw, scale, iris=(0.095, 0.042, 0.018)
        )
        self._face_shape()
        self.r = random.Random(11)
        self.hair_mat = self._hair_mat()
        self._hair()
        self._beard()
        self._glasses()
        self.done()

    # ---- the face: a taller forehead, a broad jaw, a fuller nose, heavier brows
    def _face_shape(self):
        me = self.mesh.data
        bm = bmesh.new()
        bm.from_mesh(me)
        hair = [i for i, m in enumerate(me.materials) if m == self.mt['hair']]
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in hair], context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(me)
        bm.free()
        self.keys = me.shape_keys.key_blocks
        brow = me.materials.find(self.mt['brow'].name)
        bi = {i for p in me.polygons if p.material_index == brow for i in p.vertices}
        base = [d.co.copy() for d in self.keys['Basis'].data]
        mid = {s: sum((base[i] for i in bi if base[i].x * s > 0), Vector()) / max(1, sum(base[i].x * s > 0 for i in bi)) for s in (1, -1)}
        fit = {}
        for s in (1, -1):  # the line each brow follows
            q = [base[i] for i in bi if base[i].x * s > 0]
            fit[s] = np.polyfit([b.x for b in q], [b.z for b in q], 2)
        self.mouth_at.z -= 0.0075
        mz = self.mouth_at.z
        for kb in self.keys:
            for i, b in enumerate(base):
                if b.z < 1.40:
                    continue
                p = kb.data[i].co.copy()
                d = Vector()
                if i in bi:  # brows: thicker, flatter
                    s = 1 if b.x > 0 else -1
                    line = np.polyval(fit[s], b.x)
                    out = (abs(b.x) - 0.024) / 0.042
                    want = mid[s].z - 0.0035 + 0.0030 * math.sin(math.pi * min(1, max(0, out)) ** 0.8) - 0.0035 * max(0, out - 0.5)
                    d.z = want + (b.z - line) * 1.30 - b.z
                elif b.z > 1.60:  # the forehead goes up under the hair
                    t = min(1, (b.z - 1.60) / 0.033)
                    d.z = (b.z - 1.60) * 1.15
                    d.x -= b.x * 0.30 * t * t
                    d.y -= b.y * 0.30 * t * t
                jaw = smooth(mz + 0.055, mz - 0.01, b.z) * smooth(1.440, 1.452, b.z)
                if i not in bi:
                    d.x += b.x * 0.135 * jaw
                    d.z -= 0.007 * smooth(mz - 0.012, mz - 0.045, b.z) * smooth(-0.02, 0.06, b.y)
                    d.y += 0.004 * smooth(mz - 0.015, mz - 0.04, b.z) * smooth(0.03, 0.08, b.y)
                    # the nose: broader and rounder, with a bridge
                    n = math.exp(-((b.x / 0.022) ** 2)) * math.exp(-(((b.z - (mz + 0.0280)) / 0.0145) ** 2)) * smooth(0.08, 0.11, b.y)
                    d.y += 0.0165 * n
                    d.x += b.x * 0.95 * n
                    for q in (1, -1):  # the sides of the nose
                        w = math.exp(-(((b.x - q * 0.0125) / 0.0065) ** 2) - (((b.z - (mz + 0.0240)) / 0.0075) ** 2)) * smooth(
                            0.08, 0.11, b.y
                        )
                        d.y += 0.008 * w
                        d.x += q * 0.004 * w
                    g = math.exp(-((b.x / 0.010) ** 2)) * smooth(mz + 0.026, mz + 0.038, b.z) * smooth(mz + 0.079, mz + 0.054, b.z)
                    d.y += 0.011 * g * smooth(0.08, 0.11, b.y)
                kb.data[i].co = p + d
        for i, v in enumerate(me.vertices):
            v.co = self.keys['Basis'].data[i].co
        me.update()
        # the skin as it is drawn, for the hairs and the mouth to sit on
        arm = next(m for m in self.mesh.modifiers if m.type == 'ARMATURE')
        arm.show_viewport = False
        bpy.context.view_layer.update()
        drawn = self.mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        sk = me.materials.find(self.mt['skin'].name)
        self.bvh = BVHTree.FromPolygons(
            [v.co.copy() for v in drawn.vertices], [tuple(p.vertices) for p in drawn.polygons if p.material_index == sk]
        )
        arm.show_viewport = True

    def _hair_mat(self):
        m = mat('ProfHair', hx(HAIR), 0.40, **{'Specular IOR Level': 0.55, 'Sheen Weight': 0.10, 'Anisotropic': 0.5})
        nt = m.node_tree
        S = Sock(nt)
        b = principled(m)
        uv = S('UVMap')
        mp = S('Mapping', {0: uv.outputs[0]})
        mp.inputs['Scale'].default_value = (11, 0.9, 1)
        n = S('TexNoise', {'Vector': mp.outputs[0], 'Scale': 1.0, 'Detail': 5.0, 'Distortion': 0.5})
        mr = S('MapRange', {0: n.outputs[0], 1: 0.3, 2: 0.7, 3: 0.5, 4: 1.7})
        hs = S('HueSaturation', {'Value': mr.outputs[0], 'Color': (*hx(HAIR), 1)})
        nt.links.new(hs.outputs[0], b.inputs['Base Color'])
        bp = S('Bump', {'Strength': 0.6, 'Distance': 0.0018, 'Height': n.outputs[0]})
        nt.links.new(bp.outputs[0], b.inputs['Normal'])
        return m

    def _worn(self, name, V, F, m, uv=None, group='head'):
        """A mesh that sits on the head."""
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in V], [], F)
        me.shade_smooth()
        me.materials.append(m)
        if uv is not None:
            u = me.uv_layers.new(name='UVMap')
            ix = np.empty(len(me.loops), int)
            me.loops.foreach_get('vertex_index', ix)
            u.data.foreach_set('uv', np.asarray(uv, np.float32)[ix].reshape(-1))
        o = link(bpy.data.objects.new(name, me))
        o.parent = self.arm
        o.vertex_groups.new(name=group).add(list(range(len(V))), 1, 'REPLACE')
        a = o.modifiers.new('A', 'ARMATURE')
        a.object = self.arm
        return o

    # ---- the hair: parted near the middle, swept back to both sides, loose at the ears and the neck
    C = Vector((0, -0.002, 1.585))
    RAD = np.array([0.1175, 0.1270, 0.1000])

    def _lock(self, P, w, th, V, F, UV, n=26, K=12):
        """One tapering lock through P, flat against the head, w wide and th thick."""
        P = _spline(P, n)
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        c = np.array(self.C)
        N = (P - c) / self.RAD**2
        N -= (N * T).sum(1, keepdims=True) * T
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        for _ in range(3):
            N[1:-1] = (N[:-2] + 2 * N[1:-1] + N[2:]) / 4
        B = np.cross(T, N)
        o = len(V)
        s0 = self.r.random() * 9
        for j in range(n):
            t = j / (n - 1)
            k = (0.55 + 0.45 * smooth(0, 0.18, t)) * (1 - smooth(0.62, 1.02, t) ** 1.7) + 0.03
            for i in range(K):
                a = i / K * 2 * math.pi
                V.append(P[j] + B[j] * math.cos(a) * w * k + N[j] * math.sin(a) * th * (0.4 + 0.6 * k) * k**0.35)
                UV.append((s0 + abs(i / K * 2 - 1), s0 * 3 + t * 2))
        for j in range(n - 1):
            for i in range(K):
                F.append((o + j * K + i, o + j * K + (i + 1) % K, o + (j + 1) * K + (i + 1) % K, o + (j + 1) * K + i))
        F.append(tuple(range(o + K - 1, o - 1, -1)))
        F.append(tuple(range(o + (n - 1) * K, o + n * K)))

    def _hair(self):
        r = self.r
        V, F, UV = [], [], []
        # rows of guide locks from the forehead round to the middle of the back; x is for the +x side
        G = [
            [
                (0.002, 0.108, 1.670),
                (0.032, 0.122, 1.696),
                (0.080, 0.112, 1.684),
                (0.117, 0.090, 1.640),
                (0.126, 0.074, 1.590),
                (0.121, 0.066, 1.548),
                (0.132, 0.062, 1.518),
            ],
            [
                (0.002, 0.080, 1.696),
                (0.038, 0.092, 1.711),
                (0.090, 0.078, 1.694),
                (0.124, 0.056, 1.640),
                (0.129, 0.044, 1.585),
                (0.123, 0.034, 1.535),
                (0.136, 0.026, 1.505),
            ],
            [
                (0.001, 0.040, 1.706),
                (0.044, 0.044, 1.716),
                (0.094, 0.030, 1.696),
                (0.124, 0.008, 1.640),
                (0.128, -0.006, 1.580),
                (0.120, -0.014, 1.525),
                (0.130, -0.022, 1.490),
            ],
            [
                (0.001, 0.000, 1.706),
                (0.040, -0.014, 1.712),
                (0.084, -0.034, 1.690),
                (0.110, -0.056, 1.635),
                (0.113, -0.068, 1.575),
                (0.104, -0.070, 1.515),
                (0.108, -0.082, 1.476),
            ],
            [
                (0.001, -0.030, 1.702),
                (0.026, -0.060, 1.700),
                (0.056, -0.092, 1.672),
                (0.074, -0.114, 1.615),
                (0.075, -0.120, 1.560),
                (0.066, -0.108, 1.500),
                (0.068, -0.114, 1.462),
            ],
            [
                (0.000, -0.044, 1.698),
                (0.004, -0.080, 1.692),
                (0.010, -0.116, 1.660),
                (0.014, -0.136, 1.605),
                (0.014, -0.137, 1.550),
                (0.010, -0.112, 1.490),
                (0.008, -0.106, 1.452),
            ],
        ]
        G = np.array(G)
        part = -0.007

        def guide(u):
            i = min(int(u * 5), 4)
            k = u * 5 - i
            return G[i] * (1 - k) + G[i + 1] * k

        for layer, (cnt, inn, w, th) in enumerate(((13, 0.93, 0.026, 0.010), (12, 1.0, 0.021, 0.0095), (9, 1.05, 0.013, 0.007))):
            for s in (1, -1):
                for i in range(cnt):
                    u = (i + (0.5 if layer else 0.1) + r.uniform(-0.25, 0.25)) / cnt
                    P = guide(min(max(u, 0), 1)).copy()
                    c = np.array(self.C)
                    grow = 1.06 if s > 0 else 0.99  # more hair falls to the one side
                    P = c + (P - c) * inn
                    P[1:, 0] *= grow
                    P[1:4, 2] += (0.006 if s > 0 else 0) + r.uniform(-0.003, 0.005) + 0.003 * (layer == 2)
                    mess = (0.4, 0.9, 1.7)[layer]
                    P[2:4] += np.array([[0, r.uniform(-0.006, 0.006) * mess, 0]])
                    P[4:] += np.array([r.uniform(-0.004, 0.007), r.uniform(-0.008, 0.008), 0]) * mess
                    P[-1] += np.array([r.uniform(-0.002, 0.012) * (1 - u * 0.7), r.uniform(-0.008, 0.008), r.uniform(-0.012, 0.012)])
                    P[-2, 2] += r.uniform(-0.006, 0.006)
                    P[:, 0] = P[:, 0] * s + part
                    self._lock(P, w * r.uniform(0.85, 1.15), th, V, F, UV)
        # over the middle of the neck, where the two sides meet
        for x in (-0.030, -0.016, -0.001, 0.013, 0.028):
            P = G[-1].copy()
            P[:, 0] = part * 0.5 + x * np.linspace(0.15, 1, len(P)) + r.uniform(-0.002, 0.002)
            P[:, 1] -= 0.003 + r.uniform(0, 0.004)
            P[-1, 2] += r.uniform(-0.010, 0.014)
            self._lock(P, 0.017, 0.0085, V, F, UV)
        # single strands out of place
        for s in (1, -1):
            for i in range(26):
                P = guide(r.random() ** 1.3).copy()
                c = np.array(self.C)
                P = c + (P - c) * r.uniform(1.05, 1.12)
                P += np.array([[r.uniform(-0.007, 0.007), r.uniform(-0.012, 0.012), r.uniform(-0.004, 0.009)] for _ in P])
                P[:, 0] = P[:, 0] * s + part
                self._lock(P[r.choice((0, 1, 2)) :], r.uniform(0.0010, 0.0026), 0.0011, V, F, UV, 32, 6)
        # a few loose ones that stand up at the part
        for x, y, h, lean in ((0.004, 0.070, 0.030, 0.020), (-0.014, 0.052, 0.026, -0.022), (0.012, 0.030, 0.022, 0.026)):
            z = 1.690
            self._lock(
                [
                    (part + x * 0.3, y, z),
                    (part + x, y + 0.004, z + h * 0.7),
                    (part + x + lean * 0.6, y + 0.010, z + h),
                    (part + x + lean * 1.6, y + 0.016, z + h * 0.8),
                ],
                0.0045,
                0.0028,
                V,
                F,
                UV,
                14,
                8,
            )
        # under the locks: the scalp's own dark
        o = len(V)
        n, k = 40, 16
        for j in range(k):
            for i in range(n):
                a = i / n * 2 * math.pi
                back = 0.5 - 0.5 * math.cos(a)  # 0 ahead, 1 behind
                low = lerp(0.50, -1.18, smooth(0.14, 0.62, back))
                e = (
                    lerp(math.pi / 2, math.asin(max(-0.98, min(0.98, low))), j / (k - 1))
                    if low > -1
                    else lerp(math.pi / 2, -1.12, j / (k - 1))
                )
                d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
                V.append(np.array(self.C) + d * self.RAD * np.array([0.955, 0.945, 0.99]))
                UV.append((i / n * 5, j / k * 2))
        for j in range(k - 1):
            for i in range(n):
                F.append((o + j * n + i, o + (j + 1) * n + i, o + (j + 1) * n + (i + 1) % n, o + j * n + (i + 1) % n))
        self.hairpiece = self._worn('ProfHair', V, F, self.hair_mat, UV)

    # ---- the beard: short hairs, thick at the chin, thin on the cheeks and over the lip
    def _beard(self):
        r = self.r
        m = self.mouth_at
        V, F, part = [], [], []

        def hair(p, n, way, l, w, kind):
            side = way.cross(n).normalized()
            o = len(V)
            for j, (t, k) in enumerate(((0, 1.0), (0.5, 0.8), (1, 0.12))):
                q = p + way * l * t + n * l * (0.30 * t - 0.16 * t * t) - n * 0.0006 * (1 - t)
                for a in (0, 2.094, 4.189):
                    V.append(q + (side * math.cos(a) + n * math.sin(a)) * w * k)
                    part.append(kind)
            for j in range(2):
                for i in range(3):
                    F.append((o + j * 3 + i, o + j * 3 + (i + 1) % 3, o + j * 3 + 3 + (i + 1) % 3, o + j * 3 + 3 + i))

        def cast(az, z):
            d = Vector((math.sin(az), math.cos(az), 0))
            h = self.bvh.ray_cast(Vector((0, 0.01, z)) + d * 0.4, -d)
            return h[0], h[1]

        got = 0
        for _ in range(60000):
            az = r.uniform(-1.75, 1.75)
            z = r.uniform(1.425, m.z + 0.045)
            p, n = cast(az, z)
            if p is None or Vector((p.x, p.y)).length < 0.066 or z < 1.438 + 0.02 * smooth(0.05, -0.02, p.y):
                continue
            if n.dot(Vector((math.sin(az), math.cos(az), 0))) < 0:
                n = -n
            x, dz = abs(p.x), p.z - m.z
            front = p.y > 0.075
            top = 0.0125 - 0.10 * max(0, x - 0.012)  # the moustache droops at its ends
            edge = lambda v, a, b, q=0.0035: smooth(a - q, a + q, v) * smooth(b + q, b - q, v)  # soft at both ends
            line = lerp(-0.036, 0.018, smooth(0.030, 0.105, x) ** 1.2)  # where the beard ends on the cheek
            chin = smooth(0.062, 0.028, x) * front * smooth(-0.028, -0.044, dz)
            patch = 0.75 + 0.45 * math.sin(p.x * 310 + 1.3 * math.sin(p.z * 420)) * math.sin(p.z * 260 + p.y * 190)
            jaw = smooth(line + 0.013, line - 0.013, dz) * lerp(0.13 * patch, 0.62, chin)
            lip = front * edge(dz, top - 0.0065, top + 0.0030, 0.0025) * smooth(0.041, 0.030, x) * lerp(0.36, 0.60, smooth(0.006, 0.026, x))
            if x < 0.016 and dz > 0.0125:  # not on the nose
                lip = 0
            soul = front * 0.60 * smooth(0.0085, 0.0015, x * (1 + max(0, -dz - 0.012) * 40)) * edge(dz, -0.0230, -0.0125, 0.002)
            side = front * edge(x, 0.0305, 0.0415) * edge(dz, -0.046, 0.002, 0.005) * 0.11 * patch
            k = max(jaw, lip, soul, side)
            if k == lip:
                kind, l = 1, 0.0075
            elif k == soul:
                kind, l = 2, 0.0065
            else:
                kind, l = (2 if front and x < 0.03 and dz > -0.04 else 0), lerp(0.0065, 0.0125, chin)
            if r.random() > k:
                continue
            way = Vector((p.x * 1.2, 0.02, -0.10 - 0.06 * r.random()))
            if kind == 1:
                way = Vector((p.x * 3.2, 0, -0.05))
            way += Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-0.6, 0.6))) * 0.035
            way = (way - way.project(n)).normalized()
            hair(p, n, way, l * r.uniform(0.7, 1.25), 0.00042, kind)
            got += 1
        print('beard', got)
        b = mat('Beard', hx('1a1413'), 0.5, **{'Specular IOR Level': 0.35})
        self.beard = self._worn('Beard', V, F, b)
        self.beard_at = np.array([tuple(v) for v in V], np.float32)
        self.beard_kind = np.repeat(np.array(part[::9]), 9)
        # the skin a shade darker under it
        me = self.mesh.data
        at = me.attributes['Tint']
        sk = me.materials.find(self.mt['skin'].name)
        base = self.keys['Basis'].data
        for f in me.polygons:
            if f.material_index != sk:
                continue
            for li in f.loop_indices:
                q = base[me.loops[li].vertex_index].co
                if not 1.42 < q.z < m.z + 0.02 or q.y < -0.03:
                    continue
                x, dz = abs(q.x), q.z - m.z
                line = lerp(-0.030, 0.018, smooth(0.030, 0.105, x) ** 1.2)
                e = 0.30 * smooth(line + 0.016, line - 0.012, dz) * smooth(1.425, 1.445, q.z)
                c = at.data[li].color
                at.data[li].color = (c[0] * (1 - e), c[1] * (1 - 0.95 * e), c[2] * (1 - 0.85 * e), c[3])

    def face(self, blink=0, **kw):
        super().face(blink=max(blink, 0.10 + 0.9 * blink), **kw)

    def mouth(self, open_=0.0, smile=0.4, width=1.0, round_=0.0, skew=0.0):
        super().mouth(open_, smile, width, round_, skew)
        if not hasattr(self, 'beard_at'):
            return
        # the hairs round the mouth make way for it
        s = max(0, min(1, smile))
        P = self.beard_at.copy()
        k = self.beard_kind
        P[k == 2, 2] -= 0.026 * open_
        P[k == 1, 2] += 0.034 * open_ * 0.10 + 0.0010 * s
        self.beard.data.vertices.foreach_set('co', P.reshape(-1))
        self.beard.data.update()

    # ---- the glasses: a thick black frame, plain, with clear lenses
    def _glasses(self):
        ez = self.eye[0].z + 0.0035
        cx, hw, hh = 0.0455, 0.0350, 0.0255
        front = self.eye[0].y + 0.026

        def at(x, z):  # the frame bends round the face
            return Vector((x, front - 2.4 * max(0, abs(x) - 0.012) ** 2, z))

        def ring(s, g, M=64):
            """One lens' outline, g wider: flat at the top, rounder below, narrower at the bottom."""
            out = []
            for i in range(M):
                a = i / M * 2 * math.pi
                c, q = math.cos(a), math.sin(a)
                e = 2 / 3.6
                x = math.copysign(abs(c) ** e, c)
                z = math.copysign(abs(q) ** e, q)
                x *= 1 - 0.09 * (z < 0) * abs(z) ** 1.5
                z += 0.10 * x * (z > 0)
                out.append((s * (cx + x * (hw + g)), ez + z * (hh + g)))
            return out

        black = mat('Frame', (0.006, 0.006, 0.007), 0.34, **{'Specular IOR Level': 0.5, 'Coat Weight': 0.15, 'Coat Roughness': 0.2})
        V, F = [], []
        for s in (1, -1):
            o = len(V)
            M = 64
            rows = [
                (0.0, 0.0),
                (0.0, 0.0050),
                (0.0012, 0.0062),
                (0.0058, 0.0062),
                (0.0070, 0.0050),
                (0.0070, 0.0),
                (0.0058, -0.0010),
                (0.0012, -0.0010),
            ]
            for g, d in rows:
                for x, z in ring(s, g):
                    V.append(at(x, z) + Vector((0, d - 0.003, 0)))
            K = len(rows)
            for j in range(K):
                for i in range(M):
                    q = (o + j * M + i, o + j * M + (i + 1) % M, o + ((j + 1) % K) * M + (i + 1) % M, o + ((j + 1) % K) * M + i)
                    F.append(q if s > 0 else q[::-1])
        self._worn('Frame', V, F, black)

        def bar(P, hz, hy, n=20, name='Bar'):
            """A flat bar through P, hz tall and hy thick."""
            Q = _spline(P, n)
            V, F = [], []
            K = 12
            for j in range(n):
                t = Vector(Q[min(j + 1, n - 1)] - Q[max(j - 1, 0)]).normalized()
                up = Vector((0, 0, 1))
                sd = t.cross(up).normalized()
                up = sd.cross(t)
                h = hz(j / (n - 1)) if callable(hz) else hz
                for i in range(K):
                    a = i / K * 2 * math.pi
                    c, q = math.cos(a), math.sin(a)
                    V.append(Vector(Q[j]) + up * math.copysign(abs(q) ** 0.55, q) * h + sd * math.copysign(abs(c) ** 0.55, c) * hy)
            for j in range(n - 1):
                for i in range(K):
                    F.append((j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i))
            F += [tuple(range(K - 1, -1, -1)), tuple(range((n - 1) * K, n * K))]
            return self._worn(name, V, F, black)

        a = cx - hw - 0.004
        bar(
            [at(-a, ez + 0.0075), at(-a * 0.4, ez + 0.0125), at(a * 0.4, ez + 0.0125), at(a, ez + 0.0075)],
            lambda t: 0.0036 + 0.003 * (2 * t - 1) ** 2,
            0.0032,
            name='Bridge',
        )
        for s in (1, -1):
            h = at(s * (cx + hw + 0.005), ez + 0.0185)
            bar(
                [
                    h,
                    h + Vector((s * 0.010, -0.010, 0)),
                    Vector((s * 0.1130, 0.060, ez + 0.017)),
                    Vector((s * 0.1165, 0.020, ez + 0.013)),
                    Vector((s * 0.1120, -0.020, ez + 0.002)),
                ],
                0.0056,
                0.0024,
                name='Temple',
            )
        # lenses: clear, with a thin shine
        m = bpy.data.materials.new('Lens')
        nt = nodes(m)
        nt.nodes.clear()
        S = Sock(nt)
        fr = S('Fresnel', {'IOR': 1.35})
        gl = S('BsdfGlossy', {'Roughness': 0.03, 'Color': (0.9, 1.0, 0.95, 1)})
        tr = S('BsdfTransparent')
        lp = S('LightPath')
        k = math_(S, 'MULTIPLY', fr.outputs[0], lp.outputs['Is Camera Ray'])
        mx = S('MixShader', {0: k, 1: tr.outputs[0], 2: gl.outputs[0]})
        S('OutputMaterial', {0: mx.outputs[0]})
        for s in (1, -1):
            R_ = ring(s, 0.001)
            V = [at(s * cx, ez)] + [at(x, z) for x, z in R_]
            F = [(0, 1 + i, 1 + (i + 1) % 64) if s < 0 else (0, 1 + (i + 1) % 64, 1 + i) for i in range(64)]
            self._worn('Lens', V, F, m)
