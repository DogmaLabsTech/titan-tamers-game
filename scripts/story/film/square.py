# The graduation's place: Hearthfield's square on a bright morning. Stage at the origin, the class at y -3..-5, camera wherever the shot wants.
import glob
import os
from people import *
from plants import *
from air import *
import crest as CR


def day(sun_el=34, sun_rot=0, strength=0.85, sky_view=1.15):
    s = bpy.context.scene
    w = bpy.data.worlds.new('Day')
    s.world = w
    nt = nodes(w)
    nt.nodes.clear()
    S = Sock(nt)
    tc = S('TexCoord')
    sp = S('SeparateXYZ', {0: tc.outputs['Generated']})
    mr = S('MapRange', {0: sp.outputs[2], 1: -0.02, 2: 0.75})
    rp = S('ValToRGB', {0: mr.outputs[0]})
    e = rp.color_ramp.elements
    e[0].color = (0.78, 0.90, 1.0, 1)
    e[1].color = (0.045, 0.20, 0.66, 1)
    x = e.new(0.16)
    x.color = (0.40, 0.68, 0.98, 1)
    x = e.new(0.45)
    x.color = (0.12, 0.38, 0.86, 1)
    b = S('Background', {0: rp.outputs[0], 1: strength})
    b2 = S('Background', {0: rp.outputs[0], 1: sky_view})
    lp = S('LightPath')
    m = S('MixShader', {0: lp.outputs['Is Camera Ray'], 1: b.outputs[0], 2: b2.outputs[0]})
    o = S('OutputWorld', {0: m.outputs[0]})
    return w


def imp(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=R + path)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    ms = [(o.data, o.matrix_world.copy()) for o in new if o.type == 'MESH' and not o.name.startswith('Icosphere')]
    [bpy.data.objects.remove(o) for o in new]
    for m, _ in ms:
        for mm in m.materials:
            if mm:
                mm.cycles.emission_sampling = 'NONE'
    return ms


def bevel(ms, w=0.018, seg=2):
    out = []
    for me, mw in ms:
        o = link(bpy.data.objects.new('t', me))
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
        bm.to_mesh(me)
        bm.free()
        for a in ('custom_normal',):
            if a in me.attributes:
                me.attributes.remove(me.attributes[a])
        b = o.modifiers.new('b', 'BEVEL')
        b.width = w
        b.segments = seg
        b.limit_method = 'ANGLE'
        b.angle_limit = 0.6
        b.harden_normals = True
        me2 = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(o)
        me2.shade_smooth()
        out.append((me2, mw))
    return out


def put(ms, loc, rot=0, k=1):
    M = Matrix.Translation(loc) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Scale(k, 4)
    out = []
    for me, mw in ms:
        o = link(bpy.data.objects.new('i', me))
        o.matrix_world = M @ mw
        out.append(o)
    return out


def leaf_mat(root=(0.05, 0.15, 0.025), tip=(0.27, 0.50, 0.07)):
    m = bpy.data.materials.new('Leaf')
    nt = nodes(m)
    S = Sock(nt)
    b = principled(m)
    a = S('Attribute', attribute_name='Lv')
    rp = S('ValToRGB', {0: a.outputs['Fac']})
    rp.color_ramp.elements[0].color = (*root, 1)
    rp.color_ramp.elements[1].color = (*tip, 1)
    nt.links.new(rp.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.45
    b.inputs['Specular IOR Level'].default_value = 0.3
    t = S('BsdfTranslucent', {0: rp.outputs[0]})
    mx = S('MixShader', {0: 0.45, 1: b.outputs[0], 2: t.outputs[0]})
    out = next(x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL')
    nt.links.new(mx.outputs[0], out.inputs[0])
    return m


def tree(seed, lm, bark, h=4.2, w=1.5, n=9500, leaf=0.15):
    """A leafy tree: a trunk with boughs and thousands of leaves on puffs."""
    r = random.Random(seed)
    g = np.random.default_rng(seed)
    puffs = [
        (Vector((r.gauss(0, 0.42) * w, r.gauss(0, 0.42) * w, h * 0.62 + r.uniform(-0.25, 0.42) * w)), r.uniform(0.42, 0.66) * w)
        for _ in range(9)
    ] + [(Vector((0, 0, h * 0.66)), 0.8 * w)]
    V = []
    F = []
    lv = []
    k = 0
    A = np.array([b * b for _, b in puffs])
    pick = g.choice(len(puffs), n, p=A / A.sum())
    for i in pick:
        c, b = puffs[i]
        d = Vector(g.normal(size=3)).normalized()
        p = c + d * b * (0.80 + 0.25 * g.random())
        if any((p - c2).length < b2 * 0.72 for j, (c2, b2) in enumerate(puffs) if j != i):
            continue
        up = Vector((0, 0, 1))
        t = d.cross(up).normalized() if abs(d.z) < 0.95 else Vector((1, 0, 0))
        t = Matrix.Rotation(g.random() * 6.28, 3, d) @ t
        nrm = (d + Vector(g.normal(size=3)) * 0.55).normalized()
        t = (t - nrm * t.dot(nrm) - up * 0.35).normalized()
        s = nrm.cross(t)
        L = leaf * (0.7 + 0.6 * g.random())
        q = len(V)
        V += [
            tuple(p),
            tuple(p + t * L * 0.5 + s * L * 0.32 + nrm * L * 0.06),
            tuple(p + t * L),
            tuple(p + t * L * 0.5 - s * L * 0.32 + nrm * L * 0.06),
        ]
        F.append((q, q + 1, q + 2, q + 3))
        hv = min(1, max(0, 0.25 + 0.45 * (d.z * 0.5 + 0.5) + 0.45 * g.random() - 0.1))
        lv += [hv] * 4
    me = bpy.data.meshes.new('crown')
    me.from_pydata(V, [], F)
    me.update()
    a = me.attributes.new('Lv', 'FLOAT', 'POINT')
    a.data.foreach_set('value', lv)
    me.materials.append(lm)
    bm = bmesh.new()

    def limb(a, b, r0, r1):
        d = b - a
        q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        bmesh.ops.create_cone(
            bm, segments=12, radius1=r0, radius2=r1, depth=d.length, cap_ends=False, matrix=Matrix.Translation((a + b) / 2) @ q
        )

    fork = Vector((0.04, 0, h * 0.42))
    limb(Vector((0, 0, -0.1)), fork, 0.17, 0.11)
    for c, b in puffs[:6]:
        limb(fork, c, 0.07, 0.03)
    t = bpy.data.meshes.new('trunk')
    bm.to_mesh(t)
    bm.free()
    t.shade_smooth()
    t.materials.append(bark)
    core = bpy.data.meshes.new('core')
    bm = bmesh.new()
    [bmesh.ops.create_icosphere(bm, subdivisions=2, radius=b * 0.70, matrix=Matrix.Translation(c)) for c, b in puffs]
    bm.to_mesh(core)
    bm.free()
    core.materials.append(mat('Core', (0.05, 0.13, 0.025), 0.9))
    return [(me, Matrix()), (t, Matrix()), (core, Matrix())]


def paving():
    m = bpy.data.materials.new('Paving')
    nt = nodes(m)
    S = Sock(nt)
    b = principled(m)
    tc = S('TexCoord')
    w = S('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 1.4})
    mxv = S('Mix', {0: 0.10, 4: tc.outputs['Object'], 5: w.outputs[1]}, data_type='VECTOR') if False else None
    v = S('TexVoronoi', {'Vector': tc.outputs['Object'], 'Scale': 3.1, 'Randomness': 0.72}, feature='DISTANCE_TO_EDGE')
    c = S('TexVoronoi', {'Vector': tc.outputs['Object'], 'Scale': 3.1, 'Randomness': 0.72})
    hs = S('SeparateColor', {0: c.outputs['Color']})
    rp = S('ValToRGB', {0: hs.outputs[0]})
    e = rp.color_ramp.elements
    e[0].color = (0.40, 0.29, 0.20, 1)
    e[1].color = (0.62, 0.50, 0.38, 1)
    x = e.new(0.5)
    x.color = (0.52, 0.38, 0.27, 1)
    n = S('TexNoise', {'Vector': tc.outputs['Object'], 'Scale': 9.0, 'Detail': 4.0})
    g = S('MapRange', {0: v.outputs[0], 1: 0.015, 2: 0.07})
    jo = S('Mix', {0: g.outputs[0], 6: (0.20, 0.16, 0.11, 1), 7: rp.outputs[0]}, data_type='RGBA')
    vv = S('MapRange', {0: n.outputs[0], 1: 0.3, 2: 0.7, 3: 0.8, 4: 1.15})
    h2 = S('HueSaturation', {'Color': jo.outputs[2], 'Value': vv.outputs[0]})
    nt.links.new(h2.outputs[0], b.inputs['Base Color'])
    g2 = S('MapRange', {0: v.outputs[0], 1: 0, 2: 0.10}, interpolation_type='SMOOTHSTEP')
    bp = S('Bump', {'Strength': 0.8, 'Distance': 0.03, 'Height': g2.outputs[0]})
    b2 = S('Bump', {'Strength': 0.25, 'Distance': 0.01, 'Height': n.outputs[0], 'Normal': bp.outputs[0]})
    nt.links.new(b2.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.75
    return m


def wood(col=(0.36, 0.19, 0.09), scale=1):
    m = bpy.data.materials.new('Wood')
    nt = nodes(m)
    S = Sock(nt)
    b = principled(m)
    tc = S('TexCoord')
    mp = S('Mapping', {0: tc.outputs['Object']})
    mp.inputs['Scale'].default_value = (9 * scale, 0.7 * scale, 9 * scale)
    n = S('TexNoise', {'Vector': mp.outputs[0], 'Scale': 2.2, 'Detail': 4.0, 'Distortion': 1.2})
    rp = S('ValToRGB', {0: n.outputs[0]})
    rp.color_ramp.elements[0].position = 0.3
    rp.color_ramp.elements[1].position = 0.72
    rp.color_ramp.elements[0].color = (*[v * 0.62 for v in col], 1)
    rp.color_ramp.elements[1].color = (*[min(1, v * 1.35) for v in col], 1)
    nt.links.new(rp.outputs[0], b.inputs['Base Color'])
    bp = S('Bump', {'Strength': 0.25, 'Distance': 0.01, 'Height': n.outputs[0]})
    nt.links.new(bp.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.55
    return m


def box(c, s, m, bev=0.02, rot=(0, 0, 0), seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot)
    o = bpy.context.object
    o.scale = s
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(m)
    if bev:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = bev
        b.segments = seg
        o.data.shade_smooth()
        wn = o.modifiers.new('w', 'WEIGHTED_NORMAL')
    return o


def cyl(c, r, h, m, seg=64, bev=0.02, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r, radius2=r2 or r, depth=h, location=c)
    o = bpy.context.object
    o.data.materials.append(m)
    if bev:
        b = o.modifiers.new('b', 'BEVEL')
        b.width = bev
        b.segments = 3
        b.limit_method = 'ANGLE'
        b.angle_limit = 0.6
    o.data.shade_smooth()
    o.modifiers.new('w', 'WEIGHTED_NORMAL')
    return o


FLAGC = [(0.75, 0.05, 0.04), (0.95, 0.55, 0.05), (0.05, 0.32, 0.75), (0.08, 0.50, 0.16), (0.42, 0.14, 0.72), (0.90, 0.88, 0.82)]


def bunting(a, b, sag, n, mats, flags, size=0.17):
    """A string of little flags from a to b; they flutter by before()."""
    a, b = Vector(a), Vector(b)
    P = lambda u: a.lerp(b, u) - Vector((0, 0, sag * 4 * u * (1 - u)))
    c = Tube2('string', mats[-1], 0.006)
    c.set([P(i / 24) for i in range(25)], [1] * 25)
    d = (b - a).normalized()
    for i in range(n):
        u = (i + 0.5) / n
        me = bpy.data.meshes.new('flag')
        K = 5
        V = []
        F = []
        for j in range(K + 1):
            for s in (-1, 1):
                V.append((s * size * 0.5 * (1 - j / K), 0, -size * 1.25 * j / K))
        F = [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(K)]
        me.from_pydata(V, [], F)
        me.materials.append(mats[i % 5])
        me.shade_smooth()
        o = link(bpy.data.objects.new('flag', me))
        o.location = P(u)
        o.rotation_mode = 'XYZ'
        o.rotation_euler = (0, 0, math.atan2(d.y, d.x))
        flags.append((o, i * 1.7 + a.x))


def confetti(n, seed, mats, vol, flags):
    """Paper bits that tumble down through the volume (x0,x1,y0,y1,z1)."""
    r = random.Random(seed)
    ms = []
    for m in mats:
        me = bpy.data.meshes.new('bit')
        me.from_pydata(
            [(-0.5, -0.3, 0), (0.5, -0.3, 0.0), (0.5, 0.3, 0.0), (-0.5, 0.3, 0), (0, -0.3, 0.12), (0, 0.3, 0.12)],
            [],
            [(0, 4, 5, 3), (4, 1, 2, 5)],
        )
        me.materials.append(m)
        ms.append(me)
    x0, x1, y0, y1, z1 = vol
    for i in range(n):
        o = link(bpy.data.objects.new('bit', ms[r.randrange(len(ms))]))
        s = r.uniform(0.022, 0.042)
        o.scale = (s,) * 3
        o.rotation_mode = 'XYZ'
        flags.append(
            (
                o,
                Vector((r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(0, z1))),
                [r.random() * 6.28 for _ in range(4)],
                r.uniform(0.45, 0.95),
                r.uniform(3, 9),
                z1,
            )
        )


class Square:
    def __init__(self, front=True, back=True, crests=True, conf=500, conf_vol=(-5, 5, -7, 1.5, 5), grass=2600):
        r = random.Random(11)
        self.flags = []
        self.bits = []
        W = wood()
        W2 = wood((0.55, 0.36, 0.19))
        white = mat('White', (0.80, 0.77, 0.70), 0.55)
        navy = mat('Navy', (0.015, 0.045, 0.17), 0.6)
        gold = mat('GoldT', (1, 0.55, 0.14), 0.25, **{'Metallic': 1.0})
        fm = [mat('Fl%d' % i, c, 0.8) for i, c in enumerate(FLAGC)]
        for m in fm:  # light comes through paper and cloth
            nt = m.node_tree
            S = Sock(nt)
            t = S('BsdfTranslucent', {0: principled(m).inputs[0].default_value})
            mx = S('MixShader', {0: 0.4, 1: principled(m).outputs[0], 2: t.outputs[0]})
            nt.links.new(mx.outputs[0], next(x for x in nt.nodes if x.type == 'OUTPUT_MATERIAL').inputs[0])
        grid('Ground', -6.4, 6.4, -60, 60, 2, 2, lambda X, Y: X * 0, paving())
        gm = grass_mat((0.02, 0.07, 0.015), (0.22, 0.42, 0.07))
        lawn = mat('Lawn', (0.05, 0.14, 0.03), 0.95)
        for x0, x1, y0, y1 in ((-60, -6.2, -60, 60), (6.2, 60, -60, 60), (-6.2, 6.2, 4.6, 60)):
            box(((x0 + x1) / 2, (y0 + y1) / 2, 0.0), (x1 - x0, y1 - y0, 0.14), lawn, 0.05)
        grid('Meadow', -500, 500, -500, 500, 2, 2, lambda X, Y: X * 0 - 0.12, mat('Meadow', (0.10, 0.24, 0.05), 1))
        # the stage
        cyl((0, 0.6, 0.17), 2.9, 0.34, white, 96, 0.03)
        cyl((0, 0.6, 0.36), 3.0, 0.05, gold, 96, 0.02)
        top = 0.40
        for i in range(24):
            x = -2.94 + i * 0.245 + 0.12
            h = math.sqrt(max(0, 2.93**2 - x * x))
            if h > 0.1:
                box((x, 0.6, 0.385), (0.236, 2 * h, 0.05), W2 if i % 2 else W, 0.006, seg=2)
        for i, (y, z) in enumerate(((-2.65, 0.11), (-2.95, 0.055))):
            box((0, y, z + 0.02), (1.8, 0.42, 0.13 if i else 0.2), W2, 0.02)
        red = mat('Carpet', (0.02, 0.07, 0.30), 0.95, **{'Sheen Weight': 0.3})
        box((0, -0.75, 0.417), (1.3, 2.6, 0.014), red, 0.005)
        [box((s * 0.66, -0.75, 0.42), (0.05, 2.6, 0.018), gold, 0.005) for s in (1, -1)]
        # the arch with the five crests
        for s in (1, -1):
            cyl((s * 2.35, 1.5, 1.85), 0.15, 3.0, navy, 32, 0.02)
            cyl((s * 2.35, 1.5, 0.48), 0.24, 0.18, gold, 32, 0.03)
            cyl((s * 2.35, 1.5, 3.36), 0.22, 0.14, gold, 32, 0.03)
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.17, location=(s * 2.35, 1.5, 3.58))
            o = bpy.context.object
            o.data.materials.append(gold)
            o.data.shade_smooth()
        arc = []
        for i in range(33):
            a = math.pi * i / 32
            arc.append((-2.35 * math.cos(a), 1.5, 3.35 + 0.95 * math.sin(a)))
        t = Tube2('arch', navy, 0.12)
        t.set([Vector(p) for p in arc], [1] * 33)
        t = Tube2('arch2', gold, 0.035)
        t.set([Vector((p[0] * 0.99, p[1] - 0.11, p[2] + 0.02)) for p in arc], [1] * 33)
        self.crests = []
        if crests:
            cg = mat('Gold', (1.0, 0.52, 0.13), 0.22, **{'Metallic': 1.0})
            cd = mat('Dark', (0.35, 0.16, 0.05), 0.35, **{'Metallic': 1.0})
            COL = [(0.16, 0.80, 0.20), (0.06, 0.34, 1.0), (1.0, 0.20, 0.05), (1.0, 0.62, 0.06), (0.46, 0.16, 1.0)]
            for i in range(5):
                o, en, eb = CR.make(i, COL[i], cg, cd)
                a = math.pi * (i + 0.75) / 5.5
                o.location = (-2.05 * math.cos(a), 1.36, 3.22 + 0.86 * math.sin(a))
                o.scale = (0.62,) * 3
                o.rotation_euler = (math.pi / 2, 0, 0)
                eb.inputs[1].default_value = 1.4
                self.crests.append(o)
        for s in (1, -1):  # tall banners
            for k, x in enumerate((3.5, 4.9)):
                self._banner((s * x, 1.6 + k * 0.5, 0), fm[(k * 2 + (s < 0)) % 5], gold, W)
        bunting((2.35, 1.5, 3.3), (6.6, -4.5, 4.0), 0.7, 15, fm, self.flags)
        bunting((-2.35, 1.5, 3.3), (-6.6, -4.5, 4.0), 0.7, 15, fm, self.flags)
        bunting((6.6, -4.5, 4.0), (5.8, -12, 3.8), 0.5, 13, fm, self.flags)
        bunting((-6.6, -4.5, 4.0), (-5.8, -12, 3.8), 0.5, 13, fm, self.flags)
        None
        lamp = bevel(imp('story/props/lamp-banner.glb'), 0.006)
        bed = bevel(imp('story/props/flower-border.glb'), 0.006)
        fb = bevel(imp('story/props/flower-bed.glb'), 0.006)
        bench = bevel(imp('story/props/bench-park.glb'), 0.008)
        for x, y, a in ((-6.6, -4.5, 0), (6.6, -4.5, math.pi), (5.8, -12, math.pi), (-5.8, -12, 0)):
            put(lamp, (x, y, 0), a, 1.2)
        for i in range(7):
            [put(bed, (s * 6.0, -9.5 + i * 2.05, 0.0), math.pi / 2) for s in (1, -1)]
        for s in (1, -1):
            put(fb, (s * 4.4, 0.6, 0), 0, 1.0)
            put(bench, (s * 5.2, -7.5, 0), -s * math.pi / 2, 1.05)
        # the town round it
        self.trees = []
        lm = leaf_mat()
        lm2 = leaf_mat((0.08, 0.17, 0.02), (0.42, 0.55, 0.08))
        bark = mat('Bark', (0.16, 0.085, 0.045), 0.9)
        T = [tree(i, lm if i % 2 else lm2, bark, h=4.2 + 0.5 * i, w=1.35 + 0.12 * i) for i in range(4)]
        home = bevel(imp('story/buildings/home/outside.glb'), 0.02)
        shop = bevel(imp('story/buildings/shop/outside.glb'), 0.02)
        med = imp('story/buildings/medical/outside.glb')
        gym = imp('story/buildings/gym/outside.glb')
        tower = imp(os.path.relpath(glob.glob(R + 'story/places/*/clock-tower.glb')[0], R))  # the first clock tower among the places
        if front:
            put(home, (-8.8, 8.5, 0), 0.5, 1.15)
            put(shop, (8.8, 8.8, 0), -0.45, 1.15)
            put(gym, (0, 17, 0), 0, 1.25)
            for i, (x, y) in enumerate(
                (
                    (-4.6, 5.8),
                    (4.7, 5.6),
                    (-6.6, 3.2),
                    (7.0, 3.0),
                    (-12.5, 5),
                    (12.5, 5),
                    (-4.4, 11),
                    (4.4, 11.5),
                    (-14, 12),
                    (14, 12),
                    (-9.5, 14.5),
                    (9.5, 15),
                    (-19, 18),
                    (19, 18),
                )
            ):
                put(T[i % 4], (x + r.uniform(-0.3, 0.3), y, 0.05), r.random() * 6.28, r.uniform(0.92, 1.25))
        if back:
            put(shop, (-9.4, -16.5, 0), math.pi - 0.5, 1.15)
            put(home, (9.4, -16.5, 0), math.pi + 0.5, 1.15)
            put(med, (0, -25, 0), math.pi, 1.3)
            for i, (x, y) in enumerate(
                (
                    (-5.4, -15.2),
                    (5.4, -15.0),
                    (-8.6, -10.5),
                    (8.6, -10.8),
                    (-13, -13),
                    (13, -13),
                    (-3.9, -20),
                    (4.0, -20.5),
                    (-15, -20),
                    (15, -20),
                    (-9.6, -6.0),
                    (9.6, -6.2),
                    (-20, -26),
                    (20, -26),
                )
            ):
                put(T[(i + 1) % 4], (x + r.uniform(-0.3, 0.3), y, 0.05), r.random() * 6.28, r.uniform(0.92, 1.25))
        cl = [
            grass_clump(
                'G%d' % i, i, mats=[gm, fm[5], fm[1]], flowers=(3 if i in (2, 5) else 0), h=0.13 + 0.02 * (i % 3), n=36, spread=0.16
            )
            for i in range(6)
        ]
        for i in range(grass):
            s = r.choice((1, -1))
            x = s * r.uniform(6.25, 11.5)
            y = r.uniform(-14, 5) if back else r.uniform(-6, 8)
            if front and r.random() < 0.35:
                x = r.uniform(-6.5, 6.5)
                y = r.uniform(4.65, 8.5)
            o = link(bpy.data.objects.new('g', cl[r.randrange(6)]))
            o.location = (x, y, 0.06)
            k = r.uniform(0.8, 1.4)
            o.scale = (k, k, k * 0.9)
            o.rotation_euler = (0, 0, r.random() * 6.28)
        # far hills, the summit, clouds
        far = (
            lambda X, Y: np.clip((Y - 70) / 130, 0, 1) ** 1.3 * (5 + 52 * vnoise(X * 0.010 + 3, Y * 0.010, 4, 4) ** 1.4)
            - 0.4
            + np.exp(-((np.hypot(X - 70 * 0, (Y - 330)) / 90) ** 1.3))
            * 150
            * (0.62 + 0.7 * vnoise(X * 0.02 + 4, Y * 0.02, 21, 5, 0.55))
            * np.clip((Y - 70) / 90, 0, 1)
        )
        hm = bpy.data.materials.new('Hills')
        nt = nodes(hm)
        S = Sock(nt)
        b = principled(hm)
        ge = S('NewGeometry')
        sp = S('SeparateXYZ', {0: ge.outputs['Position']})
        mr = S('MapRange', {0: sp.outputs[2], 1: 0, 2: 130})
        rp = S('ValToRGB', {0: mr.outputs[0]})
        e = rp.color_ramp.elements
        e[0].color = (0.24, 0.42, 0.30, 1)
        e[1].color = (0.92, 0.95, 1, 1)
        x = e.new(0.22)
        x.color = (0.30, 0.45, 0.47, 1)
        x = e.new(0.42)
        x.color = (0.36, 0.47, 0.62, 1)
        x = e.new(0.56)
        x.color = (0.44, 0.54, 0.70, 1)
        x = e.new(0.62)
        x.color = (0.86, 0.91, 1, 1)
        nt.links.new(rp.outputs[0], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 1
        nt.links.new(rp.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 0.22
        hm.cycles.emission_sampling = 'NONE'
        grid('Hills', -420, 420, 50, 460, 180, 120, far, hm)
        if front:
            for i in range(44):
                put(T[i % 4], (r.uniform(-48, 48), r.uniform(29, 70), 0.0), r.random() * 6.28, r.uniform(1.0, 1.7))
        if back:
            grid(
                'Hills2',
                -620,
                620,
                -620,
                -130,
                150,
                90,
                lambda X, Y: np.clip((-Y - 130) / 110, 0, 1) ** 1.3 * (6 + 64 * vnoise(X * 0.009 + 9, Y * 0.009, 6, 4) ** 1.4) - 0.4,
                hm,
            )
            for i in range(46):
                put(T[i % 4], (r.uniform(-46, 46), r.uniform(-78, -38), 0.0), r.random() * 6.28, r.uniform(1.0, 1.7))
        cm = cloud_mat((0.55, 0.62, 0.74), 0.55, (0.95, 0.96, 1))
        cs = [cloud('C%d' % i, 60 + i, cm, 1, 0.34 + 0.06 * (i % 3), 30) for i in range(4)]
        self.cl = []
        for x, y, z, w in (
            (-150, 300, 95, 150),
            (170, 330, 110, 170),
            (40, 420, 150, 200),
            (-300, 380, 120, 220),
            (320, 400, 150, 220),
            (-60, -300, 95, 170),
            (150, -320, 110, 200),
            (-240, -330, 140, 220),
        ):
            o = link(bpy.data.objects.new('c', cs[r.randrange(4)]))
            o.location = (x, y, z)
            o.scale = (w, w * 0.6, w * 0.44)
            self.cl.append(o)
        self.sun = light('SUN', (-7, -5.5, 7.5), (0, 0, 0), 6.2, (1, 0.86, 0.64), 0.015, 'Sun')
        confetti(conf, 5, fm[:5] + [mat('GB', (1, 0.6, 0.15), 0.3, **{'Metallic': 1.0})], conf_vol, self.bits)

    def _banner(self, p, m, gold, W):
        x, y, z = p
        t = cyl((x, y, 2.0), 0.035, 4.0, W, 16, 0)
        me = bpy.data.meshes.new('ban')
        K = 16
        V = [
            (sx * 0.32, -0.13 + 0.03 * math.sin(j * 0.7), 3.8 - j / K * 2.3 - (0.0 if sx else 0.22) * (j == K))
            for j in range(K + 1)
            for sx in (-1, 0, 1)
        ]
        F = [(3 * j + i, 3 * j + i + 1, 3 * j + 4 + i, 3 * j + 3 + i) for j in range(K) for i in range(2)]
        me.from_pydata(V, [], F)
        me.shade_smooth()
        me.materials.append(m)
        o = link(bpy.data.objects.new('ban', me))
        o.location = (x, y, 0)
        box((x, y - 0.09, 3.82), (0.74, 0.05, 0.05), gold, 0.02)
        self.flags.append((o, None))

    def before(self, f):
        t = f / FPS
        for o, ph in self.flags:
            if ph is None:
                o.rotation_euler = (0.02 * math.sin(t * 1.7 + o.location.x), 0, 0.10 * math.sin(t * 1.1 + o.location.x))
            else:
                o.rotation_euler.x = 0.28 * math.sin(t * 3.1 + ph) + 0.15 * math.sin(t * 5.3 + ph * 2)
        for o, p, ph, v, w, z1 in self.bits:
            z = (p.z - v * t) % z1
            o.location = (
                p.x + 0.22 * math.sin(t * 1.7 + ph[0]) + 0.1 * math.sin(t * 3.3 + ph[1]),
                p.y + 0.2 * math.sin(t * 1.4 + ph[2]),
                z + 0.02,
            )
            o.rotation_euler = (ph[0] + t * w, ph[1] + t * w * 0.6, ph[2])


def flat_exposure():
    bpy.context.scene.cycles.diffuse_bounces = 2
