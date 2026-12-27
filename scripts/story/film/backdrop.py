# Shot 8's painted sky is a board: where its sides end in view (-1..1 across the picture) is kept in snd/board8.npy, and hide() lets the sky go dark before them.
from place import HERE, WORK
import sys, numpy as np

B = WORK + 'snd/board8.npy'


def hide(a, f, T=[None]):
    if T[0] is None:
        T[0] = np.load(B)
    l, r = T[0][f]
    h, w = a.shape[:2]
    x = np.linspace(-1, 1, w)[None, :]
    k = np.clip((x - l - 0.02) / 0.34, 0, 1) * np.clip((r - x - 0.02) / 0.34, 0, 1)
    k = k * k * (3 - 2 * k)
    y = np.linspace(0, 1, h)[:, None]
    up = np.clip((0.60 - y) / 0.10, 0, 1)
    lum = a.max(-1)
    hot = np.clip((lum - 0.10) / 0.25, 0, 1)  # the sky only: not the ground, not lightning or fire
    return a * (1 - (1 - k) * up * (1 - hot))[..., None]


if __name__ == '__main__':
    import runpy

    sys.argv = [HERE + '/shot8.py', '--from', '1', '--to', '0']
    G = runpy.run_path(HERE + '/shot8.py', run_name='__main__')
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view as wc

    out = []
    for f in range(144):
        G['S'].frame_set(f)
        G['before'](f)
        G['before'](f)
        bpy.context.view_layer.update()
        o = G['BO']
        P = [wc(G['S'], G['cam'], o.matrix_world @ Vector(c)).x * 2 - 1 for c in o.bound_box]
        out.append((min(P), max(P)))
    np.save(B, np.array(out))
    print([tuple(round(v, 2) for v in out[i]) for i in range(0, 144, 6)])
