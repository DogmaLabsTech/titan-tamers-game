# Shared tools of the film's shots (Blender's Python module, Cycles). Run one shot: python3 shot1.py --frames 40 --pct 33
import bpy, math, sys, os, time, random
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
from place import ASSETS as R, WORK

FPS = 24


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = FPS
    return s


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def nodes(mat):
    mat.use_nodes = True
    return mat.node_tree


def mat(name, col=(1, 1, 1), rough=0.6, emit=None, estr=1, **kw):
    m = bpy.data.materials.new(name)
    nt = nodes(m)
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = estr
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m


def emission(name, col, strength, lit=False):
    m = bpy.data.materials.new(name)
    nt = nodes(m)
    nt.nodes.clear()
    e = nt.nodes.new('ShaderNodeEmission')
    e.inputs[0].default_value = (*col, 1)
    e.inputs[1].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(e.outputs[0], o.inputs[0])
    m.cycles.emission_sampling = 'AUTO' if lit else 'NONE'
    return m, e


def world(strength=1.0, rot=0.0, cam_strength=None):
    s = bpy.context.scene
    w = bpy.data.worlds.new('Night')
    s.world = w
    nt = nodes(w)
    n = nt.nodes
    n.clear()
    tc = n.new('ShaderNodeTexCoord')
    mp = n.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    im = n.new('ShaderNodeTexEnvironment')
    im.image = bpy.data.images.load(WORK + 'sky.exr')
    im.image.colorspace_settings.name = 'Linear Rec.709'
    bg = n.new('ShaderNodeBackground')
    bg.inputs[1].default_value = strength
    out = n.new('ShaderNodeOutputWorld')
    l = nt.links
    l.new(tc.outputs['Generated'], mp.inputs[0])
    l.new(mp.outputs[0], im.inputs[0])
    l.new(im.outputs[0], bg.inputs[0])
    if cam_strength is not None:
        b2 = n.new('ShaderNodeBackground')
        b2.inputs[1].default_value = cam_strength
        l.new(im.outputs[0], b2.inputs[0])
        lp = n.new('ShaderNodeLightPath')
        mx = n.new('ShaderNodeMixShader')
        l.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
        l.new(bg.outputs[0], mx.inputs[1])
        l.new(b2.outputs[0], mx.inputs[2])
        l.new(mx.outputs[0], out.inputs[0])
    else:
        l.new(bg.outputs[0], out.inputs[0])
    return w


def aim(o, target, roll=0):
    o.rotation_mode = 'QUATERNION'
    q = (Vector(target) - o.location).to_track_quat('-Z', 'Y')
    o.rotation_quaternion = q @ Quaternion((0, 0, 1), roll)


def light(kind, loc, target, energy, col, size=1.0, name='L'):
    l = bpy.data.lights.new(name, kind)
    l.energy = energy
    l.color = col
    if kind == 'AREA':
        l.size = size
    elif kind == 'SUN':
        l.angle = size
    else:
        l.shadow_soft_size = size
    o = link(bpy.data.objects.new(name, l))
    o.location = loc
    aim(o, target)
    return o


def camera(lens, f=None, focus=None):
    c = bpy.data.cameras.new('Cam')
    o = link(bpy.data.objects.new('Cam', c))
    bpy.context.scene.camera = o
    c.lens = lens
    c.clip_end = 5000
    c.clip_start = 0.02
    if f:
        c.dof.use_dof = True
        c.dof.aperture_fstop = f
        c.dof.focus_distance = focus or 5
        c.dof.aperture_blades = 0
    return o


def key(o, path, frame, value, idx=-1):
    if value is not None:
        setattr(o, path, value)
    o.keyframe_insert(path, frame=frame, index=idx)


def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)


def ease(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def lerp(a, b, t):
    return a + (b - a) * t


class Titan:
    """A game titan with its idle move sampled, and a pose of the film's own on top: pose(frame) sets it."""

    def __init__(self, name, loc=(0, 0, 0), yaw=0, scale=1):
        before = set(bpy.data.objects)
        acts = set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=R + 'titans/%s.glb' % name)
        new = [o for o in bpy.data.objects if o not in before]
        self.arm = next(o for o in new if o.type == 'ARMATURE')
        self.mesh = next(o for o in new if o.type == 'MESH' and o.find_armature())
        for o in new:
            if o is not self.arm and o is not self.mesh and o.parent is not self.arm and o.type != 'EMPTY':
                bpy.data.objects.remove(o)
        self.acts = {a.name.split('.')[0]: a for a in bpy.data.actions if a not in acts}
        self.root = self.arm
        while self.root.parent:
            self.root = self.root.parent
        self.root.rotation_mode = 'XYZ'
        self.root.location = loc
        self.root.rotation_euler = (0, 0, yaw)
        self.root.scale = (scale,) * 3
        ad = self.arm.animation_data
        for t in list(ad.nla_tracks):
            ad.nla_tracks.remove(t)
        self.name = name
        for p in self.mesh.data.polygons:
            p.use_smooth = True

    def bake(self, frames, offset, idle_speed=1.0, phase=0.0, idle_amount=1.0, clip='idle'):
        """offset(f)-> {bone: (euler xyz degrees or None, location or None, scale or None)}, on top of the clip."""
        sc = bpy.context.scene
        ad = self.arm.animation_data
        act = self.acts[clip]
        ad.action = act
        if hasattr(ad, 'action_slot') and act.slots:
            ad.action_slot = act.slots[0]
        a0, a1 = act.frame_range
        got = {}
        for f in frames:
            t = a0 + ((f * idle_speed + phase * (a1 - a0)) % (a1 - a0))
            sc.frame_set(int(t), subframe=t - int(t))
            got[f] = {b.name: b.matrix_basis.copy() for b in self.arm.pose.bones}
        new = bpy.data.actions.new(self.name + '_film')
        ad.action = new
        if hasattr(ad, 'action_slot'):
            sl = new.slots.new(id_type='OBJECT', name='film')
            ad.action_slot = sl
        for f in frames:
            off = offset(f)
            for b in self.arm.pose.bones:
                l, q, s = got[f][b.name].decompose()
                b.rotation_mode = 'QUATERNION'
                if b.name in off:
                    e, dl, ds = off[b.name]
                    if e:
                        q = q @ Euler([math.radians(v) for v in e]).to_quaternion()
                    if dl:
                        l = l + Vector(dl)
                    if ds is not None:
                        s = Vector((ds,) * 3) if not hasattr(ds, '__len__') else Vector(ds)
                b.location = l
                b.rotation_quaternion = q
                b.scale = s
                b.keyframe_insert('location', frame=f)
                b.keyframe_insert('rotation_quaternion', frame=f)
                b.keyframe_insert('scale', frame=f)

    def materials(self):
        return {m.name.split('.')[0]: m for m in self.mesh.data.materials}


def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def setup(w=1920, h=1080, pct=75, spp=16, exposure=0.0, look='AgX - Medium High Contrast'):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'CPU'
    c.samples = spp
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03
    c.adaptive_min_samples = max(4, spp // 2)
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = 'FAST'
    c.max_bounces = 3
    c.diffuse_bounces = 1
    c.glossy_bounces = 2
    c.transmission_bounces = 3
    c.transparent_max_bounces = 6
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.sample_clamp_indirect = 4
    c.light_sampling_threshold = 0.05
    s.cycles_curves.shape = 'RIBBONS'
    c.sampling_pattern = (
        'BLUE_NOISE' if 'BLUE_NOISE' in [e.identifier for e in c.bl_rna.properties['sampling_pattern'].enum_items] else c.sampling_pattern
    )
    s.render.use_persistent_data = True
    s.render.resolution_x = w
    s.render.resolution_y = h
    s.render.resolution_percentage = pct
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.image_settings.color_depth = '16'
    s.render.image_settings.exr_codec = 'DWAA'
    s.render.film_transparent = False


def args():
    a = sys.argv[1:]
    g = lambda n, d: a[a.index(n) + 1] if n in a else d
    return g


def run(name, first, last, before=None):
    """--frames 1,50 stills or --from a --to b [--step k], --keep, --pct, --spp, --out; linear EXRs in frames/<name>/."""
    g = args()
    s = bpy.context.scene
    s.render.resolution_percentage = int(g('--pct', s.render.resolution_percentage))
    s.cycles.samples = max(1, round(int(g('--spp', s.cycles.samples)) * float(g('--k', '1'))))
    s.cycles.adaptive_min_samples = max(4, s.cycles.samples // 2)
    out = g('--out', WORK + 'frames/' + name)
    os.makedirs(out, exist_ok=True)
    fr = [int(x) for x in g('--frames', '').split(',') if x] or list(
        range(int(g('--from', first)), int(g('--to', last)) + 1, int(g('--step', 1)))
    )
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type == 'SUBSURF':
                m.use_limit_surface = False  # the same shape to the eye, without a gigabyte a person
    for f in fr:
        p = '%s/%04d.exr' % (out, f)
        if '--keep' in sys.argv and os.path.exists(p):
            continue
        t = time.time()
        s.frame_set(f)
        if before:
            before(f)
        s.render.filepath = p
        bpy.ops.render.render(write_still=True)
        print('FRAME', name, f, round(time.time() - t, 1), flush=True)
