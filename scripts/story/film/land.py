from kit import *


def vnoise(x, y, seed=0, oct=5, gain=0.5, lac=2.0):
    """Smooth value noise in numpy."""
    out = np.zeros_like(x, dtype=float)
    amp = 1
    tot = 0
    for o in range(oct):
        rs = np.random.default_rng(seed * 31 + o)
        T = rs.random((256, 256))
        xi = np.floor(x).astype(int)
        yi = np.floor(y).astype(int)
        fx = x - xi
        fy = y - yi
        fx = fx * fx * fx * (fx * (fx * 6 - 15) + 10)
        fy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
        a = T[xi % 256, yi % 256]
        b = T[(xi + 1) % 256, yi % 256]
        c = T[xi % 256, (yi + 1) % 256]
        d = T[(xi + 1) % 256, (yi + 1) % 256]
        out += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)
        tot += amp
        amp *= gain
        x = x * lac + 13.1
        y = y * lac + 7.7
    return out / tot


def grid(name, x0, x1, y0, y1, nx, ny, hf, m=None, cut=None):
    xs = np.linspace(x0, x1, nx)
    ys = np.linspace(y0, y1, ny)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    Z = hf(X, Y)
    v = np.stack([X, Y, Z], -1).reshape(-1, 3)
    i = np.arange(nx * ny).reshape(nx, ny)
    q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
    if cut is not None:
        z = v[:, 2][q].max(1)
        q = q[z > cut]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(), [], q.tolist())
    me.shade_smooth()
    me.update()
    o = link(bpy.data.objects.new(name, me))
    if m:
        me.materials.append(m)
    return o


def sea_mat(scale=1.0, bump=0.35, col=(0.004, 0.018, 0.035), rough=0.08, anim=True, detail=6, stretch=(1, 1, 1)):
    m = bpy.data.materials.new('Sea')
    nt = nodes(m)
    n = nt.nodes
    l = nt.links
    b = principled(m)
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['IOR'].default_value = 1.33
    tc = n.new('ShaderNodeTexCoord')
    mp = n.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = [scale * s for s in stretch]
    l.new(tc.outputs['Object'], mp.inputs[0])
    prev = None
    for i, (sc, st) in enumerate(((1, 1), (2.7, 0.6), (7, 0.25))):
        t = n.new('ShaderNodeTexNoise')
        t.noise_dimensions = '4D'
        t.inputs['Scale'].default_value = sc
        t.inputs['Detail'].default_value = 2 if i < 2 else 1
        l.new(mp.outputs[0], t.inputs['Vector'])
        if anim:
            t.inputs['W'].default_value = 0
            t.inputs['W'].keyframe_insert('default_value', frame=0)
            t.inputs['W'].default_value = 0.45 * (1 + i) * 10
            t.inputs['W'].keyframe_insert('default_value', frame=240)
        bp = n.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump * st
        bp.inputs['Distance'].default_value = 0.25 / scale / sc
        l.new(t.outputs[0], bp.inputs['Height'])
        if prev:
            l.new(prev.outputs[0], bp.inputs['Normal'])
        prev = bp
    l.new(prev.outputs[0], b.inputs['Normal'])
    linear(m.node_tree)
    return m


def linear(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return
    for lay in ad.action.layers:
        for st in lay.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points:
                        k.interpolation = 'LINEAR'
