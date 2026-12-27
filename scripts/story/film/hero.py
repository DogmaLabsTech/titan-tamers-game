# The film's hero: the game's own model (story/tamer/tamer.glb) with its own painted face, posed like the other people.
# The face moves by the model's shapes (tamer_hero.py SHAPES), so it is the face the player sees in the game.
from people import *

# Loose parts of the model that are the pack's straps and buckles (their paint's middle colour), taken off for bed.
STRAPS = ('874c2e', '804629', '84492c', '82482b', 'efc251', 'efbf51')


class Hero(Person):
    def __init__(self, loc=(0, 0, 0), yaw=0, scale=1, pajamas=None):
        """yaw 0 looks along -Y (to the camera). pajamas: the colour of striped ones, and no pack."""
        before = set(bpy.data.objects)
        acts = set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=R + 'story/tamer/tamer.glb')
        for o in [o for o in bpy.data.objects if o not in before]:
            if o.name.startswith('Icosphere'):
                bpy.data.objects.remove(o)
        new = [o for o in bpy.data.objects if o not in before]
        self.arm = next(o for o in new if o.type == 'ARMATURE')
        self.mesh = next(o for o in new if o.type == 'MESH')
        self.acts = {a.name.split('.')[0]: a for a in bpy.data.actions if a not in acts}
        self.root = link(bpy.data.objects.new('Person', None))
        self.root.rotation_mode = 'XYZ'
        self.arm.parent = self.root
        self.root.location = loc
        self.root.rotation_euler = (0, 0, yaw + math.pi)
        self.root.scale = (scale,) * 3
        self.scale = scale
        self.stop_anim()
        self._dress(pajamas)
        me = self.mesh.data
        self.keys = me.shape_keys.key_blocks
        for k in self.keys:
            k.slider_min = -2
            k.slider_max = 2
            k.value = 0
        # the eyes: what a blink moves, one each side
        rest = self.keys['Basis'].data
        shut = self.keys['blink'].data
        moved = [rest[i].co for i in range(len(rest)) if (shut[i].co - rest[i].co).length > 0.001]
        self.eye = [sum((p for p in moved if p.x * s > 0), Vector()) / sum(p.x * s > 0 for p in moved) for s in (1, -1)]
        self.mo, self.lip = (link(bpy.data.objects.new(n, bpy.data.meshes.new(n))) for n in ('NoMouth', 'NoLip'))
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
        self.start()
        self.done()

    def _dress(self, pajamas):
        """Soft skin where the paint is skin; in bed, striped pyjamas over the clothes and no pack."""
        ob = self.mesh
        me = ob.data
        painted = me.materials[0]
        nt = painted.node_tree
        img = next(n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and 'colour' in n.image.name.lower())
        W, H = img.size
        px = np.empty(W * H * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(H, W, 4)
        names = {g.index: g.name for g in ob.vertex_groups}
        bm = bmesh.new()
        bm.from_mesh(me)
        uv = bm.loops.layers.uv.active
        dl = bm.verts.layers.deform.active
        colour = lambda l: px[int(l[uv].uv.y * H) % H, int(l[uv].uv.x * W) % W, :3]

        def bone(verts):
            w = {}
            for v in verts:
                for i, x in v[dl].items():
                    w[names[i]] = w.get(names[i], 0) + x
            return max(w, key=w.get)

        # the loose parts, joined across the seams of the paint
        at = {}
        for v in bm.verts:
            at.setdefault(tuple(round(c, 4) for c in v.co), []).append(v)
        near = {v: at[tuple(round(c, 4) for c in v.co)] for v in bm.verts}
        seen, kill = set(), []
        for v in bm.verts:
            if v in seen or pajamas is None:
                continue
            seen.add(v)
            todo, part = [v], []
            while todo:
                u = todo.pop()
                part.append(u)
                for w in [e.other_vert(u) for e in u.link_edges] + near[u]:
                    if w not in seen:
                        seen.add(w)
                        todo.append(w)
            q = np.median([colour(l) for v_ in part for l in v_.link_loops], axis=0)
            if bone(part) == 'pack' or min(sum(abs(x - int(c[i : i + 2], 16) / 255) for x, i in zip(q, (0, 2, 4))) for c in STRAPS) < 0.09:
                kill += part
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
        skin = painted.copy()
        skin.name = 'HeroSkin'
        b = principled(skin)
        b.inputs['Subsurface Weight'].default_value = 0.22
        b.inputs['Subsurface Radius'].default_value = (1, 0.32, 0.16)
        b.inputs['Subsurface Scale'].default_value = 0.018
        b.inputs['Roughness'].default_value = 0.46
        b.inputs['Specular IOR Level'].default_value = 0.35
        b.inputs['Sheen Weight'].default_value = 0.08
        principled(painted).inputs['Specular IOR Level'].default_value = 0.2
        me.materials.append(skin)
        if pajamas is not None:
            me.materials.append(self._stripes(pajamas))
        for f in bm.faces:
            q = np.mean([colour(l) for l in f.loops], axis=0)
            r, g, b_ = (float(x) for x in q)
            flesh = r > 0.62 and 0.55 < g / max(r, 1e-3) < 0.86 and 0.4 < b_ / max(r, 1e-3) < 0.75
            dom = bone(f.verts)
            bare = dom == 'head' or dom == 'neck' or dom.startswith(('hand', 'fingers', 'index', 'middle', 'ring', 'pinky', 'thumb', 'hair'))
            if flesh and (bare or dom == 'chest'):
                f.material_index = 1
            elif not bare and pajamas is not None:
                f.material_index = 2
        bm.to_mesh(me)
        bm.free()
        for m in me.materials:
            m.cycles.emission_sampling = 'NONE'

    def _stripes(self, col):
        m = mat('Pajamas', col, 0.95, **{'Sheen Weight': 0.1, 'Specular IOR Level': 0.02})
        S = Sock(m.node_tree)
        tc = S('TexCoord')
        sx = S('SeparateXYZ', {0: tc.outputs['Object']})
        wv = math_(S, 'SINE', math_(S, 'MULTIPLY', sx.outputs[0], 150))
        st = S('MapRange', {0: wv, 1: 0.55, 2: 0.75, 3: 0.0, 4: 0.62})
        sm = S('Mix', {0: st.outputs[0], 6: (*col, 1), 7: (0.80, 0.86, 0.95, 1)}, data_type='RGBA')
        n = S('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 17.0, 'Detail': 2.0, 'Distortion': 0.7})
        bp = S('Bump', {'Strength': 0.55, 'Distance': 0.02, 'Height': n.outputs[0]})
        b = principled(m)
        m.node_tree.links.new(sm.outputs[2], b.inputs['Base Color'])
        m.node_tree.links.new(bp.outputs[0], b.inputs['Normal'])
        return m

    def face(
        self, blink=0, smile=0.4, open_=0, width=1, round_=0, browup=0, browdown=0, worry=0, look=(0, 0), pupil=0.40, skew=0, effort=0
    ):
        """The film's face words, said with the model's shapes. A laughing eye is its own shape (joy)."""
        happy = smooth(0.8, 1.05, smile)
        yawn = smooth(0.2, 0.7, open_) * smooth(0.3, 0.7, round_)
        firm = max(effort, browdown) * (1 - yawn)
        laugh = smooth(0.1, 0.45, open_) * smooth(0.4, 1.0, smile) * (1 - yawn) * (1 - firm)
        k = self.keys
        k['blink'].value = blink * (1 - happy)
        k['joy'].value = blink * happy
        k['smile'].value = laugh
        k['wow'].value = min(1.0, yawn + 0.15 * browup * (1 - laugh))
        k['worry'].value = 0.7 * worry
        k['effort'].value = firm
        k['wide'].value = 0
        k['glance'].value = max(-1.0, min(1.0, look[0] * 3))
        k['peer'].value = max(-1.0, min(1.0, look[1] * 3))

    def fist(self, side, deg, thumb=0):
        """Closes every joint of the hand, as tamer_joints.py does for the game's moves: 0 leaves the move's own hand, 90 is a fist."""
        s = 1 if side == 'R' else -1
        turn = lambda axis, d: Matrix.Rotation(math.radians(d), 3, axis)
        shut = max(0.0, min(1.0, (deg - 14) / 60))
        flat = 1 - smooth(0, 14, deg)
        mix = smooth(0, 20, deg)
        hand = self.G['hand.' + side].to_3x3() @ self.rest['hand.' + side].to_3x3().inverted()

        def put(name, way):
            b = name + '.' + side
            M = self.G[b].copy()
            N = M.to_quaternion().slerp((way @ self.rest[b].to_3x3()).to_quaternion(), mix).to_matrix().to_4x4()
            N.translation = M.to_translation()
            self.setg(b, N)

        palm = hand @ turn('Y', s * deg)
        put('fingers', palm)
        for name, loose, spread in (('index', -6, 8), ('middle', -1, 1.5), ('ring', 5, -5), ('pinky', 11, -12)):
            own = loose * (1 - flat) * (1 - smooth(0.2, 0.8, shut))
            first = palm @ turn('Y', s * own) @ turn('X', spread * flat)
            put(name, first)
            put(name + '_tip', first @ turn('Y', s * (98 * shut - 16 * flat + 0.8 * own)))
        first = hand @ turn('X', 12 * flat - 34 * shut) @ turn('Y', s * 17 * shut)
        put('thumb', first)
        put('thumb_tip', first @ turn('X', -38 * shut) @ turn('Y', s * 10 * shut))
