from land import *
import bmesh


def ball(name, m, sub=2, r=1):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    bm.to_mesh(me)
    bm.free()
    me.shade_smooth()
    if m:
        me.materials.append(m)
    return me


def cloud_mat(glow=(0.014, 0.030, 0.070), e=0.45, col=(0.55, 0.64, 0.86)):
    m = bpy.data.materials.new('Cloud')
    nt = nodes(m)
    n = nt.nodes
    l = nt.links
    n.clear()
    d = n.new('ShaderNodeBsdfDiffuse')
    d.inputs[0].default_value = (*col, 1)
    t = n.new('ShaderNodeBsdfTranslucent')
    t.inputs[0].default_value = (0.62, 0.62, 0.80, 1)
    mx = n.new('ShaderNodeMixShader')
    mx.inputs[0].default_value = 0.55
    l.new(d.outputs[0], mx.inputs[1])
    l.new(t.outputs[0], mx.inputs[2])
    em = n.new('ShaderNodeEmission')
    em.inputs[0].default_value = (*glow, 1)
    em.inputs[1].default_value = e
    ad = n.new('ShaderNodeAddShader')
    l.new(mx.outputs[0], ad.inputs[0])
    l.new(em.outputs[0], ad.inputs[1])
    # soft edge: thin where the surface turns away
    lw = n.new('ShaderNodeLayerWeight')
    lw.inputs[0].default_value = 0.42
    mr = n.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.45
    mr.inputs['From Max'].default_value = 0.97
    l.new(lw.outputs['Facing'], mr.inputs[0])
    tr = n.new('ShaderNodeBsdfTransparent')
    m2 = n.new('ShaderNodeMixShader')
    l.new(mr.outputs[0], m2.inputs[0])
    l.new(ad.outputs[0], m2.inputs[1])
    l.new(tr.outputs[0], m2.inputs[2])
    o = n.new('ShaderNodeOutputMaterial')
    l.new(m2.outputs[0], o.inputs[0])
    m.cycles.emission_sampling = 'NONE'
    return m


def cloud(name, seed, m, w=1.0, h=0.42, n=26, res=0.026):
    """A puffy cloud about w wide with a flattish foot: balls melted together, then roughened."""
    r = random.Random(seed)
    bm = bmesh.new()
    for i in range(n):
        x = r.gauss(0, 0.24) * w
        y = r.gauss(0, 0.10) * w
        top = h * w * max(0.15, 1 - (abs(x) / (0.55 * w)) ** 1.6)
        z = r.random() ** 1.2 * top
        rad = w * (0.055 + 0.10 * r.random()) * (1.15 - 0.55 * z / (h * w + 1e-6))
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad, matrix=Matrix.Translation((x, y, z)))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    md = o.modifiers.new('r', 'REMESH')
    md.mode = 'VOXEL'
    md.voxel_size = res * w
    sm = o.modifiers.new('s', 'SMOOTH')
    sm.iterations = 3
    for k, (sc, st) in enumerate(((0.13, 0.06), (0.05, 0.03))):
        tx = bpy.data.textures.new(name + str(k), 'CLOUDS')
        tx.noise_scale = sc * w
        tx.noise_depth = 2
        d = o.modifiers.new('d%d' % k, 'DISPLACE')
        d.texture = tx
        d.strength = st * w * 2
        d.mid_level = 0.5
        d.texture_coords = 'LOCAL'
    dg = bpy.context.evaluated_depsgraph_get()
    ev = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o)
    ev.shade_smooth()
    ev.materials.clear()
    ev.materials.append(m)
    return ev


def trail_mat(name, col, strength, soft=1.5):
    """Emission that fades along the tube (UV y: 0 tail, 1 head) and toward its edge."""
    m = bpy.data.materials.new(name)
    nt = nodes(m)
    n = nt.nodes
    l = nt.links
    n.clear()
    uv = n.new('ShaderNodeUVMap')
    sp = n.new('ShaderNodeSeparateXYZ')
    l.new(uv.outputs[0], sp.inputs[0])
    pw = n.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 2.2
    l.new(sp.outputs[1], pw.inputs[0])
    lw = n.new('ShaderNodeLayerWeight')
    lw.inputs[0].default_value = 0.5
    inv = n.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1
    l.new(lw.outputs['Facing'], inv.inputs[1])
    p2 = n.new('ShaderNodeMath')
    p2.operation = 'POWER'
    p2.inputs[1].default_value = soft
    l.new(inv.outputs[0], p2.inputs[0])
    mu = n.new('ShaderNodeMath')
    mu.operation = 'MULTIPLY'
    l.new(pw.outputs[0], mu.inputs[0])
    l.new(p2.outputs[0], mu.inputs[1])
    ramp = n.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*[c * c for c in col], 1)
    ramp.color_ramp.elements[1].color = (1, 0.96, 0.86, 1)
    el = ramp.color_ramp.elements.new(0.72)
    el.color = (*col, 1)
    l.new(sp.outputs[1], ramp.inputs[0])
    e = n.new('ShaderNodeEmission')
    e.inputs[1].default_value = strength
    l.new(ramp.outputs[0], e.inputs[0])
    tr = n.new('ShaderNodeBsdfTransparent')
    mx = n.new('ShaderNodeMixShader')
    l.new(mu.outputs[0], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1])
    l.new(e.outputs[0], mx.inputs[2])
    o = n.new('ShaderNodeOutputMaterial')
    l.new(mx.outputs[0], o.inputs[0])
    m.cycles.emission_sampling = 'NONE'
    return m


class Tube:
    """A tapering tube through moving points, rebuilt each frame: set(points tail..head, head radius)."""

    def __init__(self, name, m, n=40, k=12):
        self.n, self.k = n, k
        v = [(0, 0, 0)] * (n * k)
        f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]
        me = bpy.data.meshes.new(name)
        me.from_pydata(v, [], f)
        uv = me.uv_layers.new(name='UV')
        for p in me.polygons:
            for li in p.loop_indices:
                uv.data[li].uv = (0, (me.loops[li].vertex_index // k) / (n - 1))
        me.shade_smooth()
        me.materials.append(m)
        self.me = me
        self.o = link(bpy.data.objects.new(name, me))

    def set(self, pts, rad, wob=0, t=0):
        P = np.asarray(pts, float)
        T = np.gradient(P, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        up = np.where(np.abs(T[:, 2:3]) > 0.95, [[1.0, 0, 0]], [[0, 0, 1.0]])
        A = np.cross(T, up)
        A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9
        B = np.cross(T, A)
        u = np.linspace(0, 1, self.n)
        r = rad * u**0.8 * (1 + wob * np.sin(u * 40 - t * 30))
        r[-1] *= 0.35
        r[-2] *= 0.85
        a = np.linspace(0, 2 * np.pi, self.k, endpoint=False)
        V = P[:, None] + r[:, None, None] * (np.cos(a)[None, :, None] * A[:, None] + np.sin(a)[None, :, None] * B[:, None])
        self.me.vertices.foreach_set('co', V.reshape(-1).astype(np.float32))
        self.me.update()


def cloud_light(objs, loc, target, strength, col=(0.66, 0.80, 1)):
    """Moonlight for the clouds alone, so they have a lit side and a shaded one."""
    c = bpy.data.collections.new('CloudOnly')
    for o in objs:
        c.objects.link(o)
    l = light('SUN', loc, target, strength, col, 0.05, 'CloudMoon')
    l.light_linking.receiver_collection = c
    return l
