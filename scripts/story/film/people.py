# The film's people: the game's own models with soft skin, real eyes and mouth, cloth, a gown and cap, posed by hand.
from kit import *
import bmesh
from mathutils.bvhtree import BVHTree

PARTS = ["fixed", "skin", "hair", "top", "bottom", "trim", "shoes", "extra", "under", "socks", "brow"]
SK = dict(fair="f4c6a6", peach="e9ae86", honey="d99a6c", tan="c4875a", brown="a06a44", deep="7c4e33")
HR = dict(black="2a1f1f", dark="4a2d1e", chestnut="7a4526", ginger="bf6a30", straw="d8a54e")


def hx(c):
    v = [int(c[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v)


class Sock:
    def __init__(s, nt):
        s.nt = nt

    def __call__(s, kind, ins=None, **kw):
        n = s.nt.nodes.new('ShaderNode' + kind)
        for k, v in kw.items():
            setattr(n, k, v)
        for k, v in (ins or {}).items():
            if hasattr(v, 'is_output'):
                s.nt.links.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n


def math_(S, op, a, b=0, c=None, clamp=False):
    n = S('Math', {0: a, 1: b, **({2: c} if c is not None else {})}, operation=op)
    n.use_clamp = clamp
    return n.outputs[0]


class Person:
    def __init__(self, path, colours=None, loc=(0, 0, 0), yaw=0, scale=1, iris=None, nocap=False, pajamas=None, subsurf=1):
        """yaw 0 looks along -Y (to the camera)."""
        before = set(bpy.data.objects)
        acts = set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=R + path)
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.name.startswith('Icosphere'):
                bpy.data.objects.remove(o)
        new = [o for o in bpy.data.objects if o not in before]
        self.arm = next(o for o in new if o.type == 'ARMATURE')
        self.mesh = next(o for o in new if o.type == 'MESH')
        ob = self.mesh
        me = ob.data
        self.acts = {a.name.split('.')[0]: a for a in bpy.data.actions if a not in acts}
        self.root = link(bpy.data.objects.new('Person', None))
        self.root.rotation_mode = 'XYZ'
        top = self.arm
        while top.parent:
            top = top.parent
        top.parent = self.root
        self.root.location = loc
        self.root.rotation_euler = (0, 0, yaw + math.pi)
        self.root.scale = (scale,) * 3
        self.scale = scale
        img = next(n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and 'colour' in n.image.name.lower())
        W, H = img.size
        px = np.empty(W * H * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(H, W, 4)
        [ob.shape_key_add(name=n, from_mix=False) for n in ('browup', 'browdown', 'worry')]
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
        bm.loops.layers.float_color.new('Tint')
        bm.verts.layers.float_vector.new('EyeAt')
        bm.verts.ensure_lookup_table()
        uv = bm.loops.layers.uv.active
        col = bm.loops.layers.color.get('Color')
        blink = bm.verts.layers.shape['blink']
        dl = bm.verts.layers.deform.active
        vg = {g.index: g.name for g in ob.vertex_groups}
        comps = []
        seen = set()
        for v in bm.verts:
            if v in seen:
                continue
            st = [v]
            seen.add(v)
            c = []
            while st:
                u = st.pop()
                c.append(u)
                for e in u.link_edges:
                    w = e.other_vert(u)
                    if w not in seen:
                        seen.add(w)
                        st.append(w)
            comps.append(c)
        tamer = col is None
        attr = bm.loops.layers.float_color['Tint']
        ea = bm.verts.layers.float_vector['EyeAt']
        own = {}
        MATS = ['skin', 'hair', 'cloth', 'eye', 'lash', 'brow']
        slot = {}
        kill = []
        self.eye = []
        self.brows = []
        self.lids = []
        hw = vg and next(i for i, n in vg.items() if n == 'head')
        head = lambda c: sum(v[dl].get(hw, 0) > 0.5 for v in c) > len(c) * 0.6
        ey = [c for c in comps if len(c) == 78 and head(c)]
        for c in ey:
            P = np.array([v.co for v in c])
            a, b = P.min(0), P.max(0)
            m = (a + b) / 2
            self.eye.append(Vector(m))
            half = (b[0] - a[0]) / 2
            for v in c:
                v[ea] = Vector(((v.co.x - m[0]) / half, (v.co.z - m[2]) / half, 1 if m[0] > 0 else -1))
        self.eye_w = abs(self.eye[0].x)
        ez = self.eye[0].z
        fy = self.eye[0].y
        HC = Vector((0, 0, ez + 0.01))
        self.head_c = HC
        for c in comps:
            P = np.array([v.co for v in c])
            a, b = P.min(0), P.max(0)
            m = (a + b) / 2
            n = len(c)
            k = None
            hd = head(c)
            if c in ey:
                k = 'eye'
            elif hd and n == 27 and abs(m[0]) < 0.01:
                kill += c
                self.mouth_at = Vector(m)
                continue
            elif hd and n in (39, 18, 15) and m[1] > 0.08:
                k = 'lash'
                self.lids.append(c)
            elif hd and n == 21 and m[1] > 0.08:
                k = 'brow'
                self.brows.append((1 if m[0] > 0 else -1, [v.co.copy() for v in c]))
            if tamer:
                g = max(vg.values(), key=lambda nm: 0)
                w = {}
                for v in c:
                    for i, x in v[dl].items():
                        w[vg[i]] = w.get(vg[i], 0) + x
                dom = max(w, key=w.get)
                if (nocap and dom in ('cap',)) or (pajamas is not None and dom == 'pack'):
                    kill += c
                    continue
                paj = False
                if pajamas is not None and not hd:
                    q = np.median([px[int(l[uv].uv.y * H) % H, int(l[uv].uv.x * W) % W, :3] for v in c for l in v.link_loops], axis=0)
                    body = n > 500
                    if n == 1570:
                        paj = True
                    elif (
                        'hand' not in dom
                        and 'finger' not in dom
                        and 'thumb' not in dom
                        and a[2] > 0.75 * ez / 1.44
                        and n < 500
                        and not (n in (262, 120, 116))
                    ):
                        kill += c
                        continue
                if nocap and hd and k is None and n not in (981, 116, 72):
                    kill += c
                    continue
            for f in {f for v in c for f in v.link_faces}:
                kk = k
                tint = (1, 1, 1)
                if not tamer:
                    al = f.loops[0][col][3]
                    pi = int(round(al * 255))
                    part = PARTS[pi] if pi < len(PARTS) else 'fixed'
                    old = [f.loops[i][col] for i in range(len(f.loops))]
                    lev = 0.62 if part in ('hair',) else 0.84
                    if colours and part in colours:
                        tint = tuple(x / lev for x in hx(colours[part]))
                    elif colours and part == 'brow' and 'hair' in colours:
                        tint = tuple(x * 0.8 / lev for x in hx(colours['hair']))
                    else:
                        tint = tuple(srgb_lin(old[0][i]) for i in range(3))
                    if kk is None:
                        kk = 'skin' if part == 'skin' else 'hair' if part in ('hair', 'brow') else 'cloth'
                else:
                    u = sum((l[uv].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
                    q = px[int(u.y * H) % H, int(u.x * W) % W, :3]
                    if kk is None:
                        r_, g_, b_ = q
                        mx, mn = max(q), min(q)
                        cz = f.calc_center_median()
                        skin = (
                            r_ > 0.62
                            and 0.42 < g_ / max(r_, 1e-3) < 0.86
                            and 0.25 < b_ / max(r_, 1e-3) < 0.72
                            and not (r_ > 0.8 and b_ < 0.32)
                        )
                        hair = hd and mx < 0.45 and r_ >= b_
                        kk = (
                            'skin'
                            if skin
                            and (
                                hd
                                or 'neck' in dom
                                or 'hand' in dom
                                or 'finger' in dom
                                or 'thumb' in dom
                                or 'arm' in dom
                                or 'thigh' in dom
                                or 'shin' in dom
                            )
                            else 'hair' if hair else 'cloth'
                        )
                        if paj:
                            tint = ('P',) + tuple(pajamas)
                f.material_index = MATS.index(kk)
                for l in f.loops:
                    if tint[0] == 'P':
                        l[attr] = (*tint[1:], 0)
                    else:
                        l[attr] = (*tint, 1)
        bmesh.ops.delete(bm, geom=list(set(kill)), context='VERTS')
        self.bvh = BVHTree.FromBMesh(bm)
        sh = bm.verts.layers.shape
        # looks of the face as shapes: the brows up, down, worried
        up = sh['browup']
        dn = sh['browdown']
        wo = sh['worry']
        bset = {tuple(round(x, 5) for x in p): s for s, ps in self.brows for p in ps}
        for v in bm.verts:
            for y in (up, dn, wo):
                v[y] = v.co.copy()
            s = bset.get(tuple(round(x, 5) for x in v.co))
            if s:
                inn = 1 - min(1, max(0, (abs(v.co.x) - 0.024) / 0.042))
                v[up] = self.on_face(v.co + Vector((0, 0, 0.011 + 0.003 * (1 - abs(inn * 2 - 1)))))
                v[dn] = self.on_face(v.co + Vector((-0.003 * s, 0, -0.004 - 0.006 * inn)))
                v[wo] = self.on_face(v.co + Vector((0, 0, 0.010 * inn - 0.003 * (1 - inn))))
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        for a_ in ('custom_normal', 'sharp_edge', 'sharp_face'):
            if a_ in me.attributes:
                me.attributes.remove(me.attributes[a_])
        self.keys = me.shape_keys.key_blocks
        for k_ in self.keys:
            k_.value = 0
            k_.slider_min = -1
            k_.slider_max = 2
        tex = img
        mi = [p.material_index for p in me.polygons]
        me.materials.clear()
        self.mt = {}
        for n in MATS:
            self.mt[n] = getattr(self, 'm_' + n)(tex, iris)
            me.materials.append(self.mt[n])
        me.polygons.foreach_set('material_index', mi)
        me.update()
        if subsurf:
            sb = ob.modifiers.new('Sub', 'SUBSURF')
            sb.levels = sb.render_levels = subsurf
            sb.boundary_smooth = 'PRESERVE_CORNERS'
            sb.uv_smooth = 'PRESERVE_BOUNDARIES'
        mods = [m for m in ob.modifiers]
        self._mouth_make()
        self.bones = self.arm.data.bones
        self.rest = {b.name: b.matrix_local.copy() for b in self.bones}
        self.par = {b.name: (b.parent.name if b.parent else None) for b in self.bones}
        self.order = []

        def walk(b):
            self.order.append(b.name)
            [walk(c) for c in b.children]

        [walk(b) for b in self.bones if not b.parent]
        self.clips = {}
        for pb in self.arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        self.wear = []
        self.stop_anim()
        self.start()
        self.done()

    def on_face(self, p, lift=0.0012):
        """The point moved along y onto the face's skin."""
        h = self.bvh.ray_cast(Vector((p.x, 0.4, p.z)), Vector((0, -1, 0)))
        return Vector((p.x, max(h[0].y + lift, p.y - 0.004), p.z)) if h[0] is not None else p

    # ---- materials
    def _base(self, name, tex):
        m = bpy.data.materials.new(name)
        nt = nodes(m)
        S = Sock(nt)
        b = principled(m)
        t = S('TexImage')
        t.image = tex
        at = S('Attribute', attribute_name='Tint')
        mx = S('Mix', data_type='RGBA', blend_type='MULTIPLY')
        mx.inputs[0].default_value = 1
        nt.links.new(t.outputs[0], mx.inputs[6])
        nt.links.new(at.outputs['Color'], mx.inputs[7])
        m2 = S('Mix', {0: at.outputs['Alpha'], 6: at.outputs['Color'], 7: mx.outputs[2]}, data_type='RGBA')
        m.cycles.emission_sampling = 'NONE'
        return m, nt, S, b, m2.outputs[2]

    def m_skin(self, tex, i):
        m, nt, S, b, c = self._base('Skin', tex)
        g = S('Gamma', {0: c, 1: 1.12})
        nt.links.new(g.outputs[0], b.inputs['Base Color'])
        b.inputs['Subsurface Weight'].default_value = 0.22
        b.inputs['Subsurface Radius'].default_value = (1, 0.32, 0.16)
        b.inputs['Subsurface Scale'].default_value = 0.018
        b.inputs['Roughness'].default_value = 0.46
        b.inputs['Specular IOR Level'].default_value = 0.35
        b.inputs['Sheen Weight'].default_value = 0.08
        return m

    def m_hair(self, tex, i):
        m, nt, S, b, c = self._base('Hair', tex)
        tc = S('TexCoord')
        mp = S('Mapping', {0: tc.outputs['Object']})
        mp.inputs['Scale'].default_value = (210, 210, 14)
        n = S('TexNoise', {'Vector': mp.outputs[0], 'Scale': 1.0, 'Detail': 2.0, 'Distortion': 0.4})
        mr = S('MapRange', {0: n.outputs[0], 1: 0.3, 2: 0.7, 3: 0.50, 4: 1.55})
        hs = S('HueSaturation', {'Value': mr.outputs[0], 'Color': c})
        nt.links.new(hs.outputs[0], b.inputs['Base Color'])
        bp = S('Bump', {'Strength': 0.5, 'Distance': 0.0022, 'Height': n.outputs[0]})
        nt.links.new(bp.outputs[0], b.inputs['Normal'])
        b.inputs['Roughness'].default_value = 0.44
        b.inputs['Specular IOR Level'].default_value = 0.55
        b.inputs['Anisotropic'].default_value = 0.5
        b.inputs['Sheen Weight'].default_value = 0.12
        return m

    def m_cloth(self, tex, i):
        m, nt, S, b, c = self._base('Cloth', tex)
        tc = S('TexCoord')
        at = S('Attribute', attribute_name='Tint')
        sx = S('SeparateXYZ', {0: tc.outputs['Object']})
        wv = math_(S, 'SINE', math_(S, 'MULTIPLY', sx.outputs[0], 150))
        st = S('MapRange', {0: wv, 1: 0.55, 2: 0.75, 3: 0.0, 4: 0.62})
        inv = math_(S, 'SUBTRACT', 1.0, at.outputs['Alpha'])
        sm = S('Mix', {0: math_(S, 'MULTIPLY', st.outputs[0], inv), 6: c, 7: (0.80, 0.86, 0.95, 1)}, data_type='RGBA')
        nt.links.new(sm.outputs[2], b.inputs['Base Color'])
        n = S('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 420.0, 'Detail': 1.0})
        n2 = S('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 17.0, 'Detail': 2.0, 'Distortion': 0.7})
        b1 = S('Bump', {'Strength': 0.35, 'Distance': 0.0009, 'Height': n.outputs[0]})
        b2 = S('Bump', {'Strength': 0.55, 'Distance': 0.02, 'Height': n2.outputs[0], 'Normal': b1.outputs[0]})
        nt.links.new(b2.outputs[0], b.inputs['Normal'])
        b.inputs['Roughness'].default_value = 0.95
        b.inputs['Sheen Weight'].default_value = 0.10
        b.inputs['Sheen Roughness'].default_value = 0.3
        b.inputs['Specular IOR Level'].default_value = 0.02
        return m

    def m_lash(self, tex, i):
        m, nt, S, b, c = self._base('Lash', tex)
        nt.links.new(c, b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.6
        return m

    def m_brow(self, tex, i):
        m = self.m_hair(tex, i)
        m.name = 'Brow'
        return m

    def m_eye(self, tex, iris):
        """A deep iris that can look about, a wet surface and two lights that stay put."""
        ic = iris or (0.20, 0.085, 0.03)
        m = bpy.data.materials.new('Eye')
        nt = nodes(m)
        S = Sock(nt)
        b = principled(m)
        at = S('Attribute', attribute_name='EyeAt')
        sp = S('SeparateXYZ', {0: at.outputs['Vector']})
        X, Y = sp.outputs[0], sp.outputs[1]
        self.gx = S('Value')
        self.gy = S('Value')
        self.pup = S('Value')
        self.gx.outputs[0].default_value = 0
        self.gy.outputs[0].default_value = 0
        self.pup.outputs[0].default_value = 0.30
        dx = math_(S, 'SUBTRACT', X, self.gx.outputs[0])
        dy = math_(S, 'SUBTRACT', Y, self.gy.outputs[0])
        r = math_(S, 'SQRT', math_(S, 'ADD', math_(S, 'MULTIPLY', dx, dx), math_(S, 'MULTIPLY', dy, dy)))
        IR = 0.62
        rn = math_(S, 'DIVIDE', r, IR)
        an = math_(S, 'ARCTAN2', dy, dx)
        fi = S('TexNoise', {'Scale': 1.0, 'Detail': 2.0})
        cv = S('CombineXYZ', {0: math_(S, 'MULTIPLY', an, 5.5), 1: math_(S, 'MULTIPLY', rn, 1.6)})
        nt.links.new(cv.outputs[0], fi.inputs['Vector'])
        rp = S('ValToRGB', {0: rn})
        e = rp.color_ramp.elements
        e[0].position = 0.30
        e[0].color = (*[min(1, v * 1.0) for v in ic], 1)
        e[1].position = 1.0
        e[1].color = (*[v * 0.10 for v in ic], 1)
        x = e.new(0.80)
        x.color = (*[v * 0.62 for v in ic], 1)
        dn = S('MapRange', {0: Y, 1: 0.35, 2: -0.6, 3: 0.35, 4: 2.6})
        fv = S('MapRange', {0: fi.outputs[0], 1: 0.3, 2: 0.7, 3: 0.6, 4: 1.45})
        hs = S('HueSaturation', {'Color': rp.outputs[0], 'Value': math_(S, 'MULTIPLY', dn.outputs[0], fv.outputs[0])})

        def step(v, a, w):
            return S('MapRange', {0: v, 1: a - w, 2: a + w, 3: 1.0, 4: 0.0}, interpolation_type='SMOOTHSTEP').outputs[0]

        isI = step(rn, 1.0, 0.045)
        isP = step(rn, 0.3, 0.03)
        p1 = math_(S, 'SUBTRACT', self.pup.outputs[0], 0.03)
        p2 = math_(S, 'ADD', self.pup.outputs[0], 0.03)
        nt.links.new(p1, isP.node.inputs[1])
        nt.links.new(p2, isP.node.inputs[2])
        sh = S('MapRange', {0: Y, 1: 0.0, 2: 0.62, 3: 1.0, 4: 0.45})
        wh = S('Mix', {0: 1.0, 6: (0.80, 0.78, 0.74, 1), 7: (1, 1, 1, 1)}, data_type='RGBA', blend_type='MULTIPLY')
        cs = S('CombineColor', {0: sh.outputs[0], 1: sh.outputs[0], 2: sh.outputs[0]})
        nt.links.new(cs.outputs[0], wh.inputs[7])
        c1 = S('Mix', {0: isI, 6: wh.outputs[2], 7: hs.outputs[0]}, data_type='RGBA')
        c2 = S('Mix', {0: isP, 6: c1.outputs[2], 7: (0.004, 0.003, 0.004, 1)}, data_type='RGBA')

        def spot(ax, ay, rad, xs=1):
            a = math_(S, 'MULTIPLY', math_(S, 'SUBTRACT', X, ax), xs)
            c = math_(S, 'SUBTRACT', Y, ay)
            return step(math_(S, 'SQRT', math_(S, 'ADD', math_(S, 'MULTIPLY', a, a), math_(S, 'MULTIPLY', c, c))), rad, 0.025)

        g1 = math_(S, 'MULTIPLY', self.gx.outputs[0], 0.55)
        s1 = spot(math_(S, 'ADD', g1, -0.21), math_(S, 'ADD', math_(S, 'MULTIPLY', self.gy.outputs[0], 0.55), 0.25), 0.185)
        s2 = spot(math_(S, 'ADD', g1, 0.20), math_(S, 'ADD', math_(S, 'MULTIPLY', self.gy.outputs[0], 0.55), -0.26), 0.085)
        s_ = math_(S, 'MAXIMUM', s1, s2)
        nt.links.new(c2.outputs[2], b.inputs['Base Color'])
        em = S('Mix', {0: s_, 6: (0, 0, 0, 1), 7: (1, 1, 1, 1)}, data_type='RGBA')
        ad = S('Mix', {0: 0.06, 6: em.outputs[2], 7: c2.outputs[2]}, data_type='RGBA')
        nt.links.new(ad.outputs[2], b.inputs['Emission Color'])
        self.spark = b.inputs['Emission Strength']
        self.spark.default_value = 1.1
        b.inputs['Roughness'].default_value = 0.3
        b.inputs['Coat Weight'].default_value = 0.10
        b.inputs['Specular IOR Level'].default_value = 0.15
        b.inputs['Coat Roughness'].default_value = 0.05
        m.cycles.emission_sampling = 'NONE'
        return m

    # ---- the mouth: drawn anew each picture on the face's surface
    def _mouth_make(self):
        self.MN = 28
        N = self.MN
        V = [(0, 0, 0)] * (N * 6 * 3)
        F = []
        mi = []
        for part in range(3):
            o = part * N * 6
            for j in range(5):
                for i in range(N - 1):
                    F.append((o + j * N + i, o + j * N + i + 1, o + (j + 1) * N + i + 1, o + (j + 1) * N + i))
                    mi.append(part)
        me = bpy.data.meshes.new('Mouth')
        me.from_pydata(V, [], F)
        me.shade_smooth()
        for n, c, r in (('MouthIn', (0.16, 0.018, 0.02), 0.5), ('Teeth', (0.86, 0.84, 0.80), 0.25), ('Tongue', (0.62, 0.13, 0.12), 0.4)):
            me.materials.append(mat(n, c, r))
        for p, k in zip(me.polygons, mi):
            p.material_index = k
        o = link(bpy.data.objects.new('Mouth', me))
        o.parent = self.arm
        g = o.vertex_groups.new(name='head')
        g.add(list(range(len(V))), 1, 'REPLACE')
        a = o.modifiers.new('A', 'ARMATURE')
        a.object = self.arm
        self.mo = o
        lip = bpy.data.meshes.new('Lip')
        K = 6
        VV = [(0, 0, 0)] * ((2 * N) * K)
        FF = [
            (i * K + j, ((i + 1) % (2 * N)) * K + j, ((i + 1) % (2 * N)) * K + (j + 1) % K, i * K + (j + 1) % K)
            for i in range(2 * N)
            for j in range(K)
        ]
        lip.from_pydata(VV, [], FF)
        lip.shade_smooth()
        lip.materials.append(mat('Lip', (0.20, 0.05, 0.035), 0.5))
        l = link(bpy.data.objects.new('Lip', lip))
        l.parent = self.arm
        g = l.vertex_groups.new(name='head')
        g.add(list(range(len(VV))), 1, 'REPLACE')
        a = l.modifiers.new('A', 'ARMATURE')
        a.object = self.arm
        self.lip = l
        self.lipcol = lip.materials[0]

    def mouth(self, open_=0.0, smile=0.4, width=1.0, round_=0.0, skew=0.0):
        """open_ 0..1, smile -1..1.3, width 1 = calm, round_ 1 = an O."""
        N = self.MN
        c = self.mouth_at
        w = 0.0215 * width * (1 - 0.38 * round_) * (1 + 0.22 * max(0, smile))
        h = 0.034 * open_ * (1 - 0.12 * round_)
        u = np.linspace(-1, 1, N)
        cur = lambda x: (0.0085 * smile) * (np.abs(x) ** 2.0) + skew * 0.004 * x
        prof = np.sqrt(np.clip(1 - np.abs(u) ** (2.1 + 0.9 * max(0, smile)), 0, 1))
        base = cur(u)
        up = base + h * prof * (0.20 - 0.14 * max(0, min(1, smile)) + 0.25 * round_)
        lo = base - h * prof * (0.80 + 0.1 * max(0, smile) - 0.2 * round_)
        X = c.x + u * w
        put = lambda x, z, l: self._fy(x, c.z + z) + l
        P = np.zeros((3, 6, N, 3))
        for j in range(6):
            t = j / 5
            z = up * (1 - t) + lo * t
            P[0, j] = np.stack([X, [put(x, zz, 0.0007) for x, zz in zip(X, z)], c.z + z], 1)
        tb = np.maximum(up - 0.0088 * min(1, open_ * 2.2) * np.clip(1.3 - 0.5 * u * u, 0, 1), lo)
        s = 0.90
        for j in range(6):
            t = j / 5
            z = up * (1 - t) + tb * t
            P[1, j] = np.stack([c.x + u * w * s, [put(x, zz, 0.0011) for x, zz in zip(c.x + u * w * s, z)], c.z + z], 1)
        tt = lo + h * 0.36 * np.clip(1 - (u * 1.05) ** 2, 0, 1)
        for j in range(6):
            t = j / 5
            z = np.maximum(tt, lo) * (1 - t) + lo * t
            P[2, j] = np.stack([c.x + u * w * 0.8, [put(x, zz, 0.0010) for x, zz in zip(c.x + u * w * 0.8, z)], c.z + z], 1)
        self.mo.data.vertices.foreach_set('co', P.reshape(-1).astype(np.float32))
        self.mo.data.update()
        self.mo.hide_render = open_ < 0.03
        ring = [(X[i], up[i]) for i in range(N)] + [(X[N - 1 - i], lo[N - 1 - i]) for i in range(N)]
        K = 6
        Q = np.zeros((2 * N, K, 3))
        R0 = np.array([(x, put(x, z, 0.0009), c.z + z) for x, z in ring])
        T = np.roll(R0, -1, 0) - np.roll(R0, 1, 0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        Yv = np.array([0, 1.0, 0])
        A = np.cross(T, Yv)
        A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9
        uu = np.concatenate([u, u[::-1]])
        th = 0.00115 + 0.0004 * (1 - uu * uu)
        a = np.linspace(0, 2 * np.pi, K, endpoint=False)
        for k in range(K):
            Q[:, k] = (
                R0 + (A * np.cos(a[k])[..., None] if False else A * math.cos(a[k])) * th[:, None] + Yv * math.sin(a[k]) * th[:, None] * 0.6
            )
        self.lip.data.vertices.foreach_set('co', Q.reshape(-1).astype(np.float32))
        self.lip.data.update()

    def _fy(self, x, z):
        h = self.bvh.ray_cast(Vector((x, 0.4, z)), Vector((0, -1, 0)))
        return h[0].y if h[0] is not None else self.mouth_at.y

    def face(
        self, blink=0, smile=0.4, open_=0, width=1, round_=0, browup=0, browdown=0, worry=0, look=(0, 0), pupil=0.40, skew=0, effort=0
    ):
        k = self.keys
        k['blink'].value = blink
        k['browup'].value = browup
        k['browdown'].value = browdown
        k['worry'].value = worry
        self.gx.outputs[0].default_value = look[0]
        self.gy.outputs[0].default_value = look[1]
        self.pup.outputs[0].default_value = pupil
        self.mouth(open_, smile, width, round_, skew)
        self.spark.default_value = 1.1 * (1 - smooth(0.6, 0.95, blink))

    # ---- posing in the body's own space: x its right, y ahead, z up
    def stop_anim(self):
        for o in (self.arm,):
            if o.animation_data:
                o.animation_data_clear()
        if self.mesh.data.shape_keys.animation_data:
            self.mesh.data.shape_keys.animation_data_clear()

    def clip(self, name):
        if name in self.clips:
            return self.clips[name]
        sc = bpy.context.scene
        ad = self.arm.animation_data_create()
        act = self.acts[name]
        ad.action = act
        if act.slots:
            ad.action_slot = next((s for s in act.slots if s.target_id_type == 'OBJECT'), act.slots[0])
        a, b = act.frame_range
        n = int(round(b - a))
        out = []
        f0 = sc.frame_current
        for i in range(n + 1):
            sc.frame_set(int(a) + i)
            out.append({p.name: p.matrix_basis.copy() for p in self.arm.pose.bones})
        self.arm.animation_data_clear()
        sc.frame_set(f0)
        self.clips[name] = out
        return out

    def start(self, clip=None, t=0, loop=True, mix=1.0):
        """Begin a picture's pose from rest or from a moment (frames) of a clip."""
        self.B = {n: Matrix() for n in self.order}
        if clip:
            c = self.clip(clip)
            n = len(c) - 1
            t = t % n if loop else min(max(t, 0), n)
            i = int(t)
            k = t - i
            j = min(i + 1, n)
            for b in self.order:
                m = c[i][b].lerp(c[j][b], k)
                self.B[b] = Matrix().lerp(m, mix) if mix < 1 else m
        self._all()

    def _all(self):
        self.G = {}
        for b in self.order:
            p = self.par[b]
            self.G[b] = (self.G[p] @ self.rest[p].inverted() @ self.rest[b] if p else self.rest[b].copy()) @ self.B[b]

    def setg(self, b, M):
        p = self.par[b]
        base = self.G[p] @ self.rest[p].inverted() @ self.rest[b] if p else self.rest[b]
        self.B[b] = base.inverted() @ M
        self._all()

    def turn(self, b, axis, deg):
        """Turn a bone and all on it about its joint; axis in the body's space."""
        M = self.G[b].copy()
        o = M.to_translation()
        q = Matrix.Rotation(math.radians(deg), 4, Vector(axis))
        self.setg(b, Matrix.Translation(o) @ q @ Matrix.Translation(-o) @ M)

    def nod(self, b, d):
        self.turn(b, (1, 0, 0), -d)  # + forward and down

    def yaw(self, b, d):
        self.turn(b, (0, 0, 1), d)  # + to its left

    def tilt(self, b, d):
        self.turn(b, (0, 1, 0), d)  # + to its right

    def move(self, b, v):
        M = self.G[b].copy()
        M.translation += Vector(v)
        self.setg(b, M)

    def frame_of(self, b):
        return self.G[b] @ self.rest[b].inverted()

    def point(self, b, nxt, at):
        M = self.G[b]
        o = M.to_translation()
        now = (self.G[nxt].to_translation() - o).normalized()
        q = now.rotation_difference((Vector(at) - o).normalized()).to_matrix().to_4x4()
        self.setg(b, Matrix.Translation(o) @ q @ Matrix.Translation(-o) @ M)

    def reach(self, side, target, elbow=(0, -1, -0.4), chain=('upper_arm', 'forearm', 'hand')):
        a_, b_, c_ = [x + '.' + side for x in chain]
        o = self.G[a_].to_translation()
        a = (self.rest[b_].to_translation() - self.rest[a_].to_translation()).length
        b = (self.rest[c_].to_translation() - self.rest[b_].to_translation()).length
        to = Vector(target) - o
        far = min(max(to.length, abs(a - b) + 0.01), a + b - 0.003)
        L = to.normalized()
        al = (a * a - b * b + far * far) / (2 * far)
        w = Vector(elbow)
        s = (w - w.project(L)).normalized()
        el = o + L * al + s * math.sqrt(max(a * a - al * al, 0))
        self.point(a_, b_, el)
        self.point(b_, c_, o + L * far)

    def hand(self, side, fingers, thumb, mix=1.0):
        """Point the fingers one way and the thumb's side another."""
        y = -Vector(fingers).normalized()
        t = Vector(thumb)
        z = (t - t.project(y)).normalized()
        # at rest: fingers down (-z), thumb ahead (+y)
        src = Matrix(((1, 0, 0), (0, 1, 0), (0, 0, 1)))
        X = z.cross(y)
        M3 = Matrix((X, z, y)).transposed()
        b = 'hand.' + side
        M = self.G[b].copy()
        o = M.to_translation()
        q = (M3 @ self.rest[b].to_3x3().normalized()).to_quaternion()
        q0 = M.to_quaternion()
        N = q0.slerp(q, mix).to_matrix().to_4x4()
        N.translation = o
        self.setg(b, N)

    def fist(self, side, deg, thumb=0):
        s = 1 if side == 'R' else -1
        ax = self.G['hand.' + side].to_3x3() @ self.rest['hand.' + side].to_3x3().inverted() @ Vector((0, 1, 0))
        self.turn('fingers.' + side, ax, deg * s)
        if thumb:
            self.turn('thumb.' + side, ax, thumb * s)

    def done(self):
        for p in self.arm.pose.bones:
            p.matrix_basis = self.B[p.name]
        for w in self.wear:
            w()

    def at(self, b, p=(0, 0, 0)):
        return self.root.matrix_world @ self.arm.matrix_local @ (self.frame_of(b) @ Vector(p))

    # ---- clothes for the day: a gown and a cap with a tassel
    def _ray(self, noarm):
        bm = bmesh.new()
        bm.from_mesh(self.mesh.data)
        dl = bm.verts.layers.deform.active
        names = {g.index: g.name for g in self.mesh.vertex_groups}
        arm = {
            i
            for i, n in names.items()
            if any(
                s in n
                for s in (('forearm', 'hand', 'finger', 'thumb', 'pack') if noarm == 'half' else ('arm', 'hand', 'finger', 'thumb', 'pack'))
            )
        }
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if sum(v[dl].get(i, 0) for i in arm) > 0.5], context='VERTS')
        bv = BVHTree.FromBMesh(bm)
        bm.free()
        return bv

    def _cloth(self, name, V, F, w8, m, thick=0.005, sub=1):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in V], [], F)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.materials.append(m)
        o = link(bpy.data.objects.new(name, me))
        o.parent = self.arm
        vg = {}
        for i, d in enumerate(w8):
            for n, x in d.items():
                if x > 0.001:
                    if n not in vg:
                        vg[n] = o.vertex_groups.new(name=n)
                    vg[n].add([i], x, 'REPLACE')
        a = o.modifiers.new('A', 'ARMATURE')
        a.object = self.arm
        if thick:
            s = o.modifiers.new('S', 'SOLIDIFY')
            s.thickness = thick
            s.offset = 1
        if sub:
            sb = o.modifiers.new('Sub', 'SUBSURF')
            sb.levels = sb.render_levels = sub
        return o

    def gown(self, col=(0.02, 0.05, 0.20), trim=(0.80, 0.44, 0.08), hem=0.30, bell_=1.0):
        """A graduation gown: the person's own top in its colour (give it in colours), a skirt from the chest down, bell sleeves and a gold stole."""
        k = self.rest['head'].to_translation().z / 1.36
        zs = {n: self.rest[n].to_translation().z for n in ('hips', 'spine', 'chest', 'neck', 'head')}
        bv = self._ray(True)
        half = self._ray('half')
        r = random.Random(4)
        ph = [r.random() * 6.28 for _ in range(5)]

        def cm(n, c, ro, sh):
            m = mat(n, c, ro, **{'Sheen Weight': sh * 0.4, 'Sheen Roughness': 0.3, 'Specular IOR Level': 0.04})
            S = Sock(m.node_tree)
            tc = S('TexCoord')
            t = S('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 13.0, 'Detail': 3.0, 'Distortion': 0.9})
            bp = S('Bump', {'Strength': 0.35, 'Distance': 0.012, 'Height': t.outputs[0]})
            m.node_tree.links.new(bp.outputs[0], principled(m).inputs['Normal'])
            return m

        G = cm('GownM', col, 0.85, 0.3)
        T = cm('GownT', trim, 0.5, 0.5)
        wz = lambda z: self._wz(z, zs)
        # skirt
        N = 96
        rows = 30
        top = self.rest['upper_arm.R'].to_translation().z - 0.075 * k
        P = np.zeros((rows, N, 3))
        W = []
        for j in range(rows):
            t = j / (rows - 1)
            z = lerp(top, hem * k, t**0.95)
            z_ = max(z, 0.80 * k)
            for i in range(N):
                a = i / N * 2 * math.pi
                d = Vector((math.sin(a), math.cos(a), 0))
                q = bv.ray_cast(Vector((0, 0, z_)) + d * 0.8, -d)
                body = Vector((q[0].x, q[0].y, 0)).length if q[0] is not None and Vector((q[0].x, q[0].y, 0)).dot(d) > 0 else 0.1 * k
                fl = smooth(top - 0.12 * k, hem * k, z)
                R_ = body - 0.007 + 0.016 * smooth(0, 0.22, t) + 0.095 * k * fl**1.1
                P[j, i] = (d.x * R_, d.y * R_, z)
        for _ in range(6):
            P[1:, :, :2] = 0.7 * P[1:, :, :2] + 0.15 * (np.roll(P, 1, 1)[1:, :, :2] + np.roll(P, -1, 1)[1:, :, :2])
        for j in range(rows):
            t = j / (rows - 1)
            z = P[j, 0, 2]
            fl = smooth(0.12, 1, t)
            for i in range(N):
                a = i / N * 2 * math.pi
                fo = 1 + fl * (0.075 * math.sin(9 * a + ph[0] + 1.1 * math.sin(2 * a + ph[1])) + 0.028 * math.sin(17 * a + ph[2]))
                P[j, i, :2] *= fo
                s = math.sin(a)
                g_ = 0.5 * smooth(0.78 * k, 0.40 * k, z)
                w = wz(z)
                h = w.pop('hips', 0)
                L = g_ * smooth(-0.2, 0.5, s)
                Rr = g_ * smooth(-0.2, 0.5, -s)
                w.update({'hips': h * (1 - L - Rr), 'thigh.R': h * L, 'thigh.L': h * Rr})
                W.append(w)
        F = [(j * N + i, (j + 1) * N + i, (j + 1) * N + (i + 1) % N, j * N + (i + 1) % N) for j in range(rows - 1) for i in range(N)]
        self.skirt = self._cloth('Skirt', P.reshape(-1, 3), F, W, G)
        # sleeves
        for sd, s in (('R', 1), ('L', -1)):
            a = self.rest['upper_arm.' + sd].to_translation()
            b = self.rest['forearm.' + sd].to_translation()
            c = self.rest['hand.' + sd].to_translation()
            M = 28
            rw = 20
            V = []
            W = []
            st = a.lerp(b, 0.38)
            en = c + (c - b) * 0.02
            bm = bmesh.new()
            bm.from_mesh(self.mesh.data)
            dl = bm.verts.layers.deform.active
            names = {g.index: g.name for g in self.mesh.vertex_groups}
            arm = {i for i, n in names.items() if n in ('upper_arm.' + sd, 'forearm.' + sd)}
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if sum(v[dl].get(i, 0) for i in arm) < 0.5], context='VERTS')
            av = BVHTree.FromBMesh(bm)
            bm.free()
            for j in range(rw):
                t = j / (rw - 1)
                d = t * ((b - st).length + (en - b).length)
                p = st + (b - st).normalized() * d if d < (b - st).length else b + (en - b).normalized() * (d - (b - st).length)
                T_ = (c - a).normalized()
                A = T_.cross(Vector((0, 1, 0))).normalized()
                B = T_.cross(A)
                for i in range(M):
                    an = i / M * 2 * math.pi
                    D = A * math.cos(an) + B * math.sin(an)
                    q = av.ray_cast(p + D * 0.3, -D)
                    rr = (q[0] - p).length if q[0] is not None and (q[0] - p).dot(D) > 0 else 0.035 * k
                    bell = bell_ * 0.066 * k * t**1.6 * (1 + 0.35 * max(0, -D.y))
                    rr = min(rr, 0.065 * k) - 0.006 + 0.012 * smooth(0, 0.3, t) + bell
                    rr *= 1 + 0.07 * t * math.sin(5 * an + j * 0.15) + 0.025 * math.sin(j * 1.3 + 2 * an) * (1 - t)
                    V.append(p + D * rr + T_ * (0.05 * k * t**2 * max(0, -D.y)))
                    u = smooth(-0.05, 0.05, (p - b).dot(T_))
                    W.append({'upper_arm.' + sd: 1 - u, 'forearm.' + sd: u})
            F = [(j * M + i, j * M + (i + 1) % M, (j + 1) * M + (i + 1) % M, (j + 1) * M + i) for j in range(rw - 1) for i in range(M)]
            self._cloth('Sleeve', V, F, W, G)
            o = (rw - 1) * M
            self._cloth(
                'Hem',
                [
                    Vector(V[o - M * 2 + i]).lerp(Vector(V[o + i]), u) + (Vector(V[o + i]) - (en)).normalized() * 0.004
                    for u in (0, 0.5, 1.02)
                    for i in range(M)
                ],
                [(j * M + i, j * M + (i + 1) % M, (j + 1) * M + (i + 1) % M, (j + 1) * M + i) for j in range(2) for i in range(M)],
                [W[o + i] for _ in range(3) for i in range(M)],
                T,
            )
        # stole: two bands down the front, over the shoulders and round the neck
        sk = BVHTree.FromPolygons(
            [tuple(p) for p in P.reshape(-1, 3)], self.skirt.data.polygons and [tuple(p.vertices) for p in self.skirt.data.polygons]
        )
        nz = zs['neck'] - 0.004 * k
        for s in (1, -1):
            V = []
            W = []
            M = 7
            rw = 36
            zt = self.rest['neck'].to_translation().z + 0.01 * k
            zb = 0.60 * k
            for j in range(rw):
                t = j / (rw - 1)
                over = t < 0.22
                x0 = lerp(0.074 * k, 0.050 * k, smooth(0.1, 0.5, t))
                for i in range(M):
                    x = s * (x0 + (i / (M - 1) - 0.5) * 0.052 * k)
                    if over:
                        y = lerp(-0.075 * k, 0.055 * k, t / 0.22)
                        h = half.ray_cast(Vector((x, y, 2.2)) if False else Vector((x, y, zt + 0.05 * k)), Vector((0, 0, -1)))
                        V.append([x, y, (h[0].z if h[0] is not None else zt) + 0.013])
                    else:
                        z0 = V[(int(0.22 * (rw - 1))) * M + i][2]
                        z = lerp(z0 - 0.012, zb, (t - 0.22) / 0.78)
                        y = 0
                        for bv_ in (half, sk):
                            h = bv_.ray_cast(Vector((x, 0.6, z)), Vector((0, -1, 0)))
                            if h[0] is not None:
                                y = max(y, h[0].y)
                        V.append([x, y + 0.007 + 0.006 * smooth(0.55, 0.22, t), z])
                    W.append(wz(V[-1][2]))
            Q = np.array(V).reshape(rw, M, 3)
            for _ in range(4):
                Q[9:-1, :, 1] = np.maximum(Q[9:-1, :, 1], 0.25 * Q[8:-2, :, 1] + 0.5 * Q[9:-1, :, 1] + 0.25 * Q[10:, :, 1])
                Q[1:-1] = 0.25 * Q[:-2] + 0.5 * Q[1:-1] + 0.25 * Q[2:]
            F = [
                (
                    (j * M + i, j * M + i + 1, (j + 1) * M + i + 1, (j + 1) * M + i)
                    if s < 0
                    else (j * M + i, (j + 1) * M + i, (j + 1) * M + i + 1, j * M + i + 1)
                )
                for j in range(rw - 1)
                for i in range(M - 1)
            ]
            self._cloth('Stole', Q.reshape(-1, 3), F, W, T, 0.004)

    def _wz(self, z, zs):
        c = smooth(zs['spine'], zs['chest'] + 0.03, z)
        n = smooth(zs['neck'] - 0.02, zs['neck'] + 0.03, z) * 0.4
        h = 1 - smooth(zs['hips'], zs['spine'] + 0.03, z)
        return {'chest': c * (1 - n), 'neck': c * n, 'spine': max(0, 1 - c - h), 'hips': h}

    def cap(self, col=(0.02, 0.05, 0.20), tassel=(1, 0.55, 0.08), tip=(-3, 0), hatt=True):
        hc = self.head_c
        hk = self.eye_w / 0.0433
        sk_ = Vector((0.112, 0.138, 0.122)) * hk
        me_ = self.mesh.data
        hs = self.mt['hair']
        hi = set()
        for p in me_.polygons:
            if me_.materials[p.material_index] == hs or (hatt and p.material_index == 2):
                hi.update(p.vertices)
        for kb in self.keys:
            for i in hi:
                d = kb.data[i].co - hc
                e = smooth(0.030 * hk, 0.056 * hk, d.z)
                if e > 0:
                    n = math.sqrt((d.x / sk_.x) ** 2 + (d.y / sk_.y) ** 2 + (d.z / sk_.z) ** 2)
                    q = hc + d * (1.0 / max(n, 0.01))
                    kb.data[i].co = kb.data[i].co.lerp(q, e) if n > 1.0 else kb.data[i].co
        m = mat('CapM', col, 0.6, **{'Sheen Weight': 0.5})
        gold = mat('Tassel', tassel, 0.5, **{'Sheen Weight': 0.6})
        root = link(bpy.data.objects.new('Cap', None))
        self.cap_root = root
        bm = bmesh.new()
        rings = [
            (0.1120 * hk, -0.082 * hk),
            (0.1140 * hk, -0.074 * hk),
            (0.1085 * hk, -0.045 * hk),
            (0.095 * hk, -0.012 * hk),
            (0.06 * hk, 0.010 * hk),
        ]
        prev = None
        for rr, z in rings:
            cur = [bm.verts.new((rr * math.sin(i / 40 * 6.283), rr * 1.20 * math.cos(i / 40 * 6.283), z)) for i in range(40)]
            if prev:
                [bm.faces.new((prev[i], prev[(i + 1) % 40], cur[(i + 1) % 40], cur[i])) for i in range(40)]
            prev = cur
        me = bpy.data.meshes.new('capb')
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        me.materials.append(m)
        o = link(bpy.data.objects.new('capb', me))
        o.parent = root
        s = o.modifiers.new('s', 'SOLIDIFY')
        s.thickness = 0.008
        s.offset = 1
        bpy.ops.mesh.primitive_cube_add(size=1)
        b = bpy.context.object
        b.scale = (0.275, 0.275, 0.010)
        b.rotation_euler = (0, 0, math.pi / 4)
        b.location = (0, 0, 0.022)
        b.data.materials.append(m)
        bv = b.modifiers.new('b', 'BEVEL')
        bv.width = 0.004
        bv.segments = 3
        b.parent = root
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.011, location=(0, 0, 0.030))
        q = bpy.context.object
        q.scale.z = 0.6
        q.data.materials.append(gold)
        q.data.shade_smooth()
        q.parent = root
        self.tas = Tube2('cord', gold, 0.0028)
        self.tas2 = Tube2('tuft', gold, 0.010)
        root.parent = None
        self.cap_z = hc.z + 0.136 * hk
        self.cap_tip = tip
        self.swing = (0, 0)

        def upd():
            M = (
                self.root.matrix_basis
                @ self.arm.matrix_local
                @ self.frame_of('head')
                @ Matrix.Translation((0, 0, self.cap_z))
                @ Matrix.Rotation(math.radians(self.cap_tip[0]), 4, 'X')
                @ Matrix.Rotation(math.radians(self.cap_tip[1]), 4, 'Y')
            )
            root.matrix_world = M
            e = Vector((0.095, 0.112, 0.030))
            sx, sy = self.swing
            dn = (M.to_3x3().inverted() @ Vector((0, 0, -1))).normalized()
            P = [Vector((0, 0, 0.031)), Vector((0.05, 0.06, 0.0315)), e] + [
                e + dn * (0.085 * u) + Vector((sx, sy, 0)) * u * u for u in (0.25, 0.5, 0.75, 1)
            ]
            self.tas.set([M @ p for p in P], [self.scale] * 7)
            E = [M @ (e + dn * (0.085 + 0.05 * u) + Vector((sx, sy, 0)) * (1 + u)) for u in (0, 0.15, 0.4, 0.7, 1)]
            self.tas2.set(E, [0.45 * self.scale, 0.9 * self.scale, 0.85 * self.scale, 1 * self.scale, 1.1 * self.scale])

        self.wear.append(upd)
        return root


def srgb_lin(x):
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


class Tube2:
    """A small round cord through points."""

    def __init__(s, name, m, r):
        s.r = r
        s.c = bpy.data.curves.new(name, 'CURVE')
        s.c.dimensions = '3D'
        s.c.bevel_depth = 1
        s.c.bevel_resolution = 3
        s.c.use_fill_caps = True
        s.c.materials.append(m)
        s.o = link(bpy.data.objects.new(name, s.c))
        s.sp = None

    def set(s, P, k):
        if s.sp is None:
            s.sp = s.c.splines.new('POLY')
            s.sp.points.add(len(P) - 1)
            s.sp.use_smooth = True
        for q, p, x in zip(s.c.splines[0].points, P, k):
            q.co = (*p, 1)
            q.radius = x * s.r


def borrow_hair(p, path='story/people/boy.glb', hair=HR['dark']):
    """Puts the hair of another of the game's people on `p`, whose head has the same shape."""
    o = Person(path, dict(hair=hair))
    me = o.mesh.data
    keep = o.mt['hair']
    bm = bmesh.new()
    bm.from_mesh(me)
    hi = me.materials.find(keep.name)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != hi], context='FACES')
    bm.to_mesh(me)
    bm.free()
    d = o.mesh
    if d.data.shape_keys:
        d.shape_key_clear()
    d.parent = p.arm
    d.matrix_parent_inverse = Matrix()
    d.matrix_basis = p.mesh.matrix_basis.copy()
    for m in d.modifiers:
        if m.type == 'ARMATURE':
            m.object = p.arm
    for x in (o.mo, o.lip, o.arm, o.root):
        bpy.data.objects.remove(x)
    p.hairpiece = d
    return d
