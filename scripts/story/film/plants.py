from kit import *
import bmesh


def grass_clump(name, seed, n=46, h=0.30, spread=0.13, mats=None, flowers=0):
    r = random.Random(seed)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UV')
    for i in range(n):
        a = r.random() * 6.283
        d = spread * math.sqrt(r.random())
        x, y = d * math.cos(a), d * math.sin(a)
        hh = h * (0.45 + 0.75 * r.random())
        w = 0.0045 * (0.8 + 0.7 * r.random())
        yaw = r.random() * 6.283
        bend = hh * (0.15 + 0.6 * r.random())
        segs = 5
        prev = None
        bx, by = math.cos(yaw), math.sin(yaw)
        for s in range(segs + 1):
            t = s / segs
            z = hh * (t - 0.18 * t * t)
            o = bend * t * t
            ww = w * (1 - t**1.8)
            c = Vector((x + bx * o, y + by * o, z))
            side = Vector((-by, bx, 0)) * ww
            cur = (bm.verts.new(c - side), bm.verts.new(c + side))
            if prev:
                fc = bm.faces.new((prev[0], prev[1], cur[1], cur[0]))
                fc.smooth = True
                for lp, v in zip(fc.loops, ((0, t - 1 / segs), (1, t - 1 / segs), (1, t), (0, t))):
                    lp[uv].uv = v
            prev = cur
    for i in range(flowers):
        a = r.random() * 6.283
        d = spread * math.sqrt(r.random())
        x, y = d * math.cos(a), d * math.sin(a)
        hh = h * (0.8 + 0.5 * r.random())
        rad = 0.013 + 0.008 * r.random()
        tilt = Euler((r.uniform(-0.6, 0.6), r.uniform(-0.6, 0.6), r.random() * 6)).to_matrix()
        c = Vector((x, y, hh))
        st = [
            bm.verts.new((x - 0.0012, y, 0)),
            bm.verts.new((x + 0.0012, y, 0)),
            bm.verts.new(c + Vector((0.0012, 0, 0))),
            bm.verts.new(c - Vector((0.0012, 0, 0))),
        ]
        fc = bm.faces.new(st)
        for lp in fc.loops:
            lp[uv].uv = (0, 0.3)
        for p in range(6):
            q = p / 6 * 6.283
            di = tilt @ Vector((math.cos(q), math.sin(q), 0.25))
            sd = tilt @ Vector((-math.sin(q), math.cos(q), 0))
            vs = [
                bm.verts.new(c),
                bm.verts.new(c + di * rad * 0.6 + sd * rad * 0.42),
                bm.verts.new(c + di * rad * 1.15),
                bm.verts.new(c + di * rad * 0.6 - sd * rad * 0.42),
            ]
            fc = bm.faces.new(vs)
            fc.material_index = 1
            fc.smooth = True
        core = [
            bm.verts.new(c + tilt @ Vector((math.cos(k * 1.047) * rad * 0.28, math.sin(k * 1.047) * rad * 0.28, rad * 0.2)))
            for k in range(6)
        ]
        fc = bm.faces.new(core)
        fc.material_index = 2
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    return me


def grass_mat(root=(0.012, 0.045, 0.02), tip=(0.10, 0.26, 0.07)):
    m = bpy.data.materials.new('Grass')
    nt = nodes(m)
    n = nt.nodes
    l = nt.links
    b = principled(m)
    uv = n.new('ShaderNodeUVMap')
    sp = n.new('ShaderNodeSeparateXYZ')
    rp = n.new('ShaderNodeValToRGB')
    l.new(uv.outputs[0], sp.inputs[0])
    l.new(sp.outputs[1], rp.inputs[0])
    rp.color_ramp.elements[0].color = (*root, 1)
    rp.color_ramp.elements[1].color = (*tip, 1)
    oi = n.new('ShaderNodeObjectInfo')
    hs = n.new('ShaderNodeHueSaturation')
    mr = n.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 0.47
    mr.inputs['To Max'].default_value = 0.53
    l.new(oi.outputs['Random'], mr.inputs[0])
    l.new(mr.outputs[0], hs.inputs['Hue'])
    l.new(rp.outputs[0], hs.inputs['Color'])
    l.new(hs.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.45
    b.inputs['Specular IOR Level'].default_value = 0.3
    tr = n.new('ShaderNodeBsdfTranslucent')
    l.new(hs.outputs[0], tr.inputs[0])
    mx = n.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = 0.4
    out = next(x for x in n if x.type == 'OUTPUT_MATERIAL')
    l.new(b.outputs[0], mx.inputs[1])
    l.new(tr.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs[0])
    return m


def fur(
    titan,
    length=0.03,
    count=26000,
    kids=14,
    bald=('M_EyePaint', 'M_Nose', 'M_Mouth', 'M_Tongue', 'M_Dark', 'M_FlamePaint'),
    bald_r=0.026,
    face_r=0.20,
    rough=0.55,
    sat=1.0,
    gain=1.0,
):
    """Short fur over the titan's body, colored by its own picture; none on the eyes, nose, mouth and flames, shorter round them. sat and gain: how strong and how light its colour is."""
    from mathutils.kdtree import KDTree

    ob = titan.mesh
    me = ob.data
    names = [m.name.split('.')[0] for m in me.materials]
    pts = set()
    body = set()
    for p in me.polygons:
        (pts if names[p.material_index] in bald else body).update(p.vertices)
    kd = KDTree(len(pts))
    [kd.insert(me.vertices[i].co, i) for i in pts]
    kd.balance()
    vd = ob.vertex_groups.new(name='fur_d')
    vl = ob.vertex_groups.new(name='fur_l')
    for v in me.vertices:
        d = kd.find(v.co)[2]
        on = v.index in body
        vd.add([v.index], smooth(bald_r * 0.35, bald_r, d) if on else 0, 'REPLACE')
        vl.add([v.index], (0.42 + 0.58 * smooth(0.03, face_r, d) ** 1.3) if on else 0, 'REPLACE')
    src = principled(titan.materials()['M_Body'])
    tex = next(n for n in titan.materials()['M_Body'].node_tree.nodes if n.type == 'TEX_IMAGE' and 'colour' in n.image.name)
    m = bpy.data.materials.new('Fur')
    nt = nodes(m)
    n = nt.nodes
    l = nt.links
    b = principled(m)
    t = n.new('ShaderNodeTexImage')
    t.image = tex.image
    uv = n.new('ShaderNodeUVMap')
    uv.uv_map = me.uv_layers[0].name
    l.new(uv.outputs[0], t.inputs[0])
    hi = n.new('ShaderNodeHairInfo')
    mr = n.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 1.45 * gain
    mr.inputs['To Max'].default_value = 2.3 * gain
    l.new(hi.outputs['Intercept'], mr.inputs[0])
    r2 = n.new('ShaderNodeMapRange')
    r2.inputs['To Min'].default_value = 0.82
    r2.inputs['To Max'].default_value = 1.12
    l.new(hi.outputs['Random'], r2.inputs[0])
    mu = n.new('ShaderNodeMath')
    mu.operation = 'MULTIPLY'
    l.new(mr.outputs[0], mu.inputs[0])
    l.new(r2.outputs[0], mu.inputs[1])
    hs = n.new('ShaderNodeHueSaturation')
    l.new(t.outputs[0], hs.inputs['Color'])
    l.new(mu.outputs[0], hs.inputs['Value'])
    hs.inputs['Saturation'].default_value = sat
    l.new(hs.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = 0.6
    b.inputs['Sheen Weight'].default_value = 0.25
    b.inputs['Sheen Roughness'].default_value = 0.4
    tr = n.new('ShaderNodeBsdfTranslucent')
    l.new(hs.outputs[0], tr.inputs[0])
    mx = n.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = 0.42
    out = next(x for x in n if x.type == 'OUTPUT_MATERIAL')
    l.new(b.outputs[0], mx.inputs[1])
    l.new(tr.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs[0])
    l.new(hs.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 0.018
    m.cycles.emission_sampling = 'NONE'
    me.materials.append(m)
    md = ob.modifiers.new('Fur', 'PARTICLE_SYSTEM')
    ps = ob.particle_systems[-1]
    s = ps.settings
    s.type = 'HAIR'
    s.count = count
    s.hair_length = length
    s.hair_step = 4
    s.render_step = 3
    s.display_step = 2
    s.use_advanced_hair = True
    s.emit_from = 'FACE'
    s.use_emit_random = True
    s.material = len(me.materials)
    s.child_type = 'INTERPOLATED'
    s.rendered_child_count = kids
    s.child_percent = 0
    s.roughness_2 = 0.006
    s.roughness_endpoint = 0.003
    s.roughness_1 = 0.004
    s.clump_factor = 0.12
    s.root_radius = 0.55
    s.tip_radius = 0.08
    s.radius_scale = 0.0012 if hasattr(s, 'radius_scale') else 1
    s.shape = 0.2
    ps.vertex_group_density = 'fur_d'
    ps.vertex_group_length = 'fur_l'
    s.normal_factor = 0.013
    s.tangent_factor = 0.0
    s.object_align_factor = (0, 0.0045, -0.0065)
    s.factor_random = 0.004
    return ps


def fire(titan, name='M_FlamePaint', strength=2.2, L=100, power=1.7):
    """The painted flames as light: deep at the root, bright at the tips, flickering."""
    m = titan.materials()[name]
    nt = m.node_tree
    b = principled(m)
    src = b.inputs['Base Color'].links[0].from_socket
    n = nt.nodes
    l = nt.links
    g = n.new('ShaderNodeGamma')
    g.inputs[1].default_value = power
    l.new(src, g.inputs[0])
    e = n.new('ShaderNodeEmission')
    l.new(g.outputs[0], e.inputs[0])
    tc = n.new('ShaderNodeTexCoord')
    t = n.new('ShaderNodeTexNoise')
    t.noise_dimensions = '4D'
    t.inputs['Scale'].default_value = 16
    l.new(tc.outputs['Generated'], t.inputs['Vector'])
    for f in (0, L):
        t.inputs['W'].default_value = f * 0.09
        t.inputs['W'].keyframe_insert('default_value', frame=f)
    mr = n.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.3
    mr.inputs['From Max'].default_value = 0.7
    mr.inputs['To Min'].default_value = strength * 0.45
    mr.inputs['To Max'].default_value = strength * 1.5
    l.new(t.outputs[0], mr.inputs[0])
    l.new(mr.outputs[0], e.inputs[1])
    out = next(x for x in n if x.type == 'OUTPUT_MATERIAL')
    l.new(e.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = 'NONE'
