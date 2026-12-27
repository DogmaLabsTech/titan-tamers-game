from land import *


def bez2(pts, n=14):
    """Closed outline from [(point, handle in, handle out)]."""
    out = []
    for i in range(len(pts)):
        p0, _, h0 = pts[i]
        p1, h1, _ = pts[(i + 1) % len(pts)]
        P = [np.array(v, float) for v in (p0, h0, h1, p1)]
        for k in range(n):
            u = k / n
            v = 1 - u
            out.append(P[0] * v**3 + 3 * P[1] * v * v * u + 3 * P[2] * v * u * u + P[3] * u**3)
    return np.array(out)


SH = bez2(
    [
        ((0, 0.50), (-0.10, 0.43), (0.10, 0.43)),
        ((0.41, 0.43), (0.27, 0.40), (0.44, 0.34)),
        ((0.40, 0.02), (0.43, 0.20), (0.37, -0.22)),
        ((0, -0.56), (0.17, -0.44), (-0.17, -0.44)),
        ((-0.40, 0.02), (-0.37, -0.22), (-0.43, 0.20)),
        ((-0.41, 0.43), (-0.44, 0.34), (-0.27, 0.40)),
    ]
)


def star(n, R_, r_, a0=math.pi / 2):
    return np.array(
        [
            ((R_ if k % 2 == 0 else r_) * math.cos(a0 + k * math.pi / n), (R_ if k % 2 == 0 else r_) * math.sin(a0 + k * math.pi / n))
            for k in range(2 * n)
        ]
    )


EM = [
    bez2([((0, 0.27), (-0.02, 0.2), (0.17, 0.16)), ((0, -0.20), (0.21, -0.08), (-0.21, -0.08))]),
    bez2(
        [
            ((0, 0.27), (-0.03, 0.17), (0.03, 0.17)),
            ((0.165, -0.06), (0.165, 0.06), (0.165, -0.17)),
            ((0, -0.21), (0.09, -0.21), (-0.09, -0.21)),
            ((-0.165, -0.06), (-0.165, -0.17), (-0.165, 0.06)),
        ]
    ),
    bez2(
        [
            ((0.03, 0.28), (-0.03, 0.20), (0.05, 0.17)),
            ((0.17, -0.04), (0.17, 0.07), (0.17, -0.15)),
            ((0, -0.21), (0.09, -0.21), (-0.09, -0.21)),
            ((-0.17, -0.05), (-0.17, -0.15), (-0.17, 0.03)),
            ((-0.11, 0.12), (-0.13, 0.05), (-0.09, 0.06)),
            ((-0.045, 0.05), (-0.07, 0.03), (-0.02, 0.13)),
        ]
    ),
    np.array([(0.07, 0.27), (-0.15, -0.01), (-0.02, -0.01), (-0.08, -0.23), (0.15, 0.07), (0.02, 0.07)]),
    star(5, 0.235, 0.105),
]


def curve(name, polys, mats, depth=0, bevel=0.02, fill=True, res=3, cyc=True):
    c = bpy.data.curves.new(name, 'CURVE')
    c.dimensions = '2D' if fill else '3D'
    c.fill_mode = 'BOTH' if fill else 'FULL'
    c.extrude = depth
    c.bevel_depth = bevel
    c.bevel_resolution = res
    for P in polys:
        s = c.splines.new('POLY')
        s.points.add(len(P) - 1)
        s.use_cyclic_u = cyc
        s.use_smooth = True
        for q, p in zip(s.points, P):
            q.co = (p[0], p[1], p[2] if len(p) > 2 else 0, 1)
    c.materials.append(mats)
    return link(bpy.data.objects.new(name, c))


def shrink(P, d):
    """The outline moved inward by d."""
    a = np.roll(P, 1, 0)
    b = np.roll(P, -1, 0)
    t = b - a
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    n = np.stack([-t[:, 1], t[:, 0]], 1)
    area = 0.5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    return P + n * d * (1 if area > 0 else -1)


def make(i, cc, gold, dark):
    """A crest, 1 m tall, facing -Y, about its middle. Returns root, its enamel and its emblem's light."""
    root = link(bpy.data.objects.new('CrestRoot%d' % i, None))
    parts = []
    en = bpy.data.materials.new('Enamel%d' % i)
    nt = nodes(en)
    n = nt.nodes
    l = nt.links
    b = principled(en)
    tc = n.new('ShaderNodeTexCoord')
    sp = n.new('ShaderNodeSeparateXYZ')
    l.new(tc.outputs['Object'], sp.inputs[0])
    at = n.new('ShaderNodeMath')
    at.operation = 'ARCTAN2'
    l.new(sp.outputs[0], at.inputs[0])
    l.new(sp.outputs[1], at.inputs[1])
    mu = n.new('ShaderNodeMath')
    mu.operation = 'MULTIPLY'
    mu.inputs[1].default_value = 22
    l.new(at.outputs[0], mu.inputs[0])
    si = n.new('ShaderNodeMath')
    si.operation = 'SINE'
    l.new(mu.outputs[0], si.inputs[0])
    bp = n.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.55
    bp.inputs['Distance'].default_value = 0.02
    l.new(si.outputs[0], bp.inputs['Height'])
    l.new(bp.outputs[0], b.inputs['Normal'])
    le = n.new('ShaderNodeVectorMath')
    le.operation = 'LENGTH'
    l.new(tc.outputs['Object'], le.inputs[0])
    rp = n.new('ShaderNodeValToRGB')
    rp.color_ramp.elements[0].color = (*[min(1, v * 1.0 + 0.05) for v in cc], 1)
    rp.color_ramp.elements[1].color = (*[v * 0.16 for v in cc], 1)
    rp.color_ramp.elements[1].position = 0.55
    l.new(le.outputs['Value'], rp.inputs[0])
    l.new(rp.outputs[0], b.inputs['Base Color'])
    l.new(rp.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 0.35
    b.inputs['Metallic'].default_value = 0.55
    b.inputs['Roughness'].default_value = 0.28
    b.inputs['Coat Weight'].default_value = 1
    b.inputs['Coat Roughness'].default_value = 0.04
    en.cycles.emission_sampling = 'NONE'
    N = len(SH)
    rings = [1, 0.93, 0.82, 0.66, 0.46, 0.24]
    V = [(0, 0, 0.085)]
    F = []
    In = shrink(SH, 0.035)
    for s in rings:
        V += [(x * s, y * s - 0.0 * (1 - s), 0.085 * (1 - s**2.2)) for x, y in In]
    for k in range(len(rings) - 1):
        F += [(1 + k * N + j, 1 + k * N + (j + 1) % N, 1 + (k + 1) * N + (j + 1) % N, 1 + (k + 1) * N + j) for j in range(N)]
    F += [(1 + (len(rings) - 1) * N + j, 1 + (len(rings) - 1) * N + (j + 1) % N, 0) for j in range(N)]
    me = bpy.data.meshes.new('body')
    me.from_pydata(V, [], F)
    me.update()
    me.materials.append(en)
    me.shade_smooth()
    parts.append(link(bpy.data.objects.new('body', me)))
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum(f.normal.z for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    parts.append(curve('frame', [[(x, y, 0.012) for x, y in SH]], gold, 0, 0.040, False, 5))
    parts.append(curve('line', [[(x, y, 0.040) for x, y in shrink(SH, 0.085)]], gold, 0, 0.010, False, 3))
    parts.append(curve('back', [shrink(SH, 0.01)], dark, 0.03, 0.015))
    parts[-1].location.z = -0.045
    e = EM[i]
    g = curve('emR', [e], gold, 0.018, 0.020)
    g.location = (0, 0.005, 0.085)
    parts.append(g)
    lm, le_ = emission('Lit%d' % i, cc, 2.1)
    ln = lm.node_tree
    tc2 = ln.nodes.new('ShaderNodeTexCoord')
    sx = ln.nodes.new('ShaderNodeSeparateXYZ')
    ln.links.new(tc2.outputs['Object'], sx.inputs[0])
    mr2 = ln.nodes.new('ShaderNodeMapRange')
    mr2.inputs['From Min'].default_value = -0.24
    mr2.inputs['From Max'].default_value = 0.26
    ln.links.new(sx.outputs[1], mr2.inputs[0])
    r2 = ln.nodes.new('ShaderNodeValToRGB')
    ln.links.new(mr2.outputs[0], r2.inputs[0])
    r2.color_ramp.elements[0].color = (*[0.10 + 0.90 * v for v in cc], 1)
    r2.color_ramp.elements[1].color = (*[0.62 + 0.38 * v for v in cc], 1)
    ln.links.new(r2.outputs[0], le_.inputs[0])
    q = curve('emI', [shrink(e, 0.004)], lm, 0.012, 0.006)
    q.location = (0, 0.005, 0.118)
    parts.append(q)
    if i == 0:
        v_ = curve(
            'vein',
            [[(0, 0.20, 0.142), (0.012, 0.05, 0.146), (0, -0.12, 0.142), (-0.02, -0.29, 0.12)]]
            + [[(0, y, 0.143), (0.075 * k, y + 0.075, 0.140)] for y in (-0.06, 0.03, 0.11) for k in (1, -1)],
            gold,
            0,
            0.008,
            False,
            2,
            False,
        )
        parts.append(v_)
    gm = mat('Gem%d' % i, tuple(v * 0.9 for v in cc), 0.06, cc, 1.2, **{'Coat Weight': 1.0})
    gm.cycles.emission_sampling = 'NONE'
    for x, y, s in ((0, 0.505, 0.050), (0.41, 0.43, 0.034), (-0.41, 0.43, 0.034), (0, -0.565, 0.042)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=s, location=(x, y, 0.035))
        o = bpy.context.object
        o.data.materials.append(gm)
        o.data.shade_smooth()
        parts.append(o)
        bpy.ops.mesh.primitive_torus_add(
            major_radius=s * 1.08, minor_radius=s * 0.30, location=(x, y, 0.022), major_segments=32, minor_segments=10
        )
        o = bpy.context.object
        o.data.materials.append(gold)
        o.data.shade_smooth()
        parts.append(o)
    for sd in (1, -1):  # three gold feathers a side
        for k, (y0, ln, an) in enumerate(((0.24, 0.34, 44), (0.09, 0.28, 26), (-0.06, 0.21, 8))):
            a = math.radians(an)
            f = np.array(
                [(0, -0.045), (ln * 0.35, -0.062), (ln * 0.75, -0.035), (ln, 0.035), (ln * 0.62, 0.045), (ln * 0.25, 0.045), (0, 0.045)]
            )
            P = bez2(
                [
                    (tuple(f[j]), tuple(f[j] - (f[(j + 1) % 7] - f[j - 1]) * 0.17), tuple(f[j] + (f[(j + 1) % 7] - f[j - 1]) * 0.17))
                    for j in range(7)
                ],
                6,
            )
            P = P @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + [0.33, y0]
            P[:, 0] *= sd
            o = curve('fe', [P], gold, 0.006, 0.012)
            o.location.z = -0.03 - 0.018 * k
            parts.append(o)
    for o in parts:
        o.parent = root
    root.rotation_mode = 'XYZ'
    return root, en, le_
