# Puts the shots together: finish, cuts, flash, dissolve, words, sound. python3 edit.py out.mp4
import subprocess, sys, os, re, json, numpy as np
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from place import ASSETS, GAME, WORK
from post import load, grade
from horizon import soften
from backdrop import hide

FPS = 24
F = WORK + 'frames/'
CUTS = [
    ('shot1', 10, 93),
    ('shot2', 14, 92),
    ('shot3', 0, 114),
    ('shot4', 8, 133),
    ('shot5', 2, 78),
    ('shot10', 0, 58),
    ('shot6', 1, 81),
    ('shotg', 2, 82),
    ('shot7', 0, 276),
    ('shot8', 0, 144),
    ('shot9', 0, 158),
    ('shot10', 58, 150),
    ('shot11', 0, 292),
]
SEQ = [(s, f) for s, a, b in CUTS for f in range(a, b)]
assert len(SEQ) == 1656
D = 8
S4 = 83 + 78 + 114  # the dissolve runs over the last frames of shot 3
LOOK = {
    'shot1': dict(exposure=1.3, bloom=0.5),
    'shot2': dict(exposure=1.02, bloom=0.55),
    'shot3': dict(exposure=1.02, bloom=0.5),
    'shot4': dict(exposure=1.1, bloom=0.55),
    'shot5': dict(exposure=1.3, bloom=0.4),
    'shot6': dict(exposure=1.3, bloom=0.4),
    'shotg': dict(exposure=1.3, bloom=0.5),
    'shot7': dict(exposure=1.6, bloom=0.5),
    'shot8': dict(exposure=1.2, bloom=0.5),
    'shot9': dict(exposure=1.2, bloom=0.5),
    'shot10': dict(exposure=1.3, bloom=0.4),
    'shot11': dict(exposure=1.2, bloom=0.45),
}
BOOK = json.load(open(GAME + '/data/story/opening.json'))
WORDS = [(l['from'], l['to'], l['text'].replace('{hero}! ', '').replace('{professor}', BOOK['professor']['name'])) for l in BOOK['film']]
FONT = [ASSETS + 'ui/fonts/inter-variable.ttf']


def near(shot, f):
    p = F + '%s/%04d.exr' % (shot, f)
    if os.path.exists(p):
        return p
    have = sorted(int(x[:4]) for x in os.listdir(F + shot) if x.endswith('.exr'))
    return F + '%s/%04d.exr' % (shot, min(have, key=lambda v: abs(v - f)))


def words(img, t):
    for a, b, s in WORDS:
        if a <= t <= b:
            al = min((t - a) / 0.35, (b - t) / 0.35, 1)
            im = Image.fromarray(img)
            L = Image.new('L', im.size, 0)
            d = ImageDraw.Draw(L)
            ft = ImageFont.truetype(FONT[0], 54)
            try:
                ft.set_variation_by_axes([14, 600])
            except Exception:
                pass
            w = d.textlength(s, font=ft)
            x = (1920 - w) / 2
            y = 940
            d.text((x, y), s, font=ft, fill=255)
            sh = L.filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, int(v * 2.4)))
            im = Image.composite(Image.new('RGB', im.size, (2, 6, 18)), im, sh.point(lambda v: int(v * 0.75 * al)))
            im = Image.composite(Image.new('RGB', im.size, (255, 248, 232)), im, L.point(lambda v: int(v * al)))
            return np.asarray(im)
    return img


def frame(i):
    shot, f = SEQ[i]
    t = i / FPS
    fade = 0
    white = 0
    look = dict(LOOK[shot])
    if i < 14:
        fade = (1 - i / 14) ** 1.5
    if shot == 'shot2' and f >= 81:
        white = min(1, ((f - 81) / 9.0)) ** 1.6
    if shot == 'shot3' and f < 16:
        white = max(0, 1 - f / 15.0) ** 1.5
    if shot == 'shot4' and f >= 119:
        white = ((f - 118) / 14.0) ** 1.8
    if shot == 'shot5' and f < 14:
        white = (1 - (f - 1) / 13.0) ** 1.4
    if shot == 'shot10' and f >= 128:
        white = min(1, (f - 127) / 20.0) ** 1.7
    if shot == 'shot11' and f < 8:
        white = max(0, 1 - f / 7.0)
    a = load(near(shot, f))
    sh = 0
    if shot == 'shot3':
        a = soften(a, f)
    if shot == 'shot8':
        a = hide(a, f)
    if shot == 'shot2' and f >= 80:
        sh = 9 * np.exp(-(f - 80) / 5.0)
    if shot == 'shot3' and f < 14:
        sh = 6 * np.exp(-f / 5.0)
    if sh > 0.3:
        m = int(np.ceil(sh))
        n = int(round(m * 16 / 9))
        dx, dy = int(round(sh * np.sin(f * 2.3))), int(round(sh * np.cos(f * 3.1)))
        h, w = a.shape[:2]
        a = a[m + dy : h - m + dy, n + dx : w - n + dx]
    img = grade(a, seed=i, fade=fade, white=white, **look)
    k = i - (S4 - D)
    if 0 <= k < D and shot == 'shot3':
        b = grade(load(near('shot4', k)), seed=i + 999, **LOOK['shot4'])
        m = (k + 1) / (D + 1)
        img = (img * (1 - m) + b * m + 0.5).astype(np.uint8)
    Image.fromarray(img).save(WORK + 'frames/clean/%04d.png' % i, compress_level=1)
    return i


def worded(i):  # the copy with words ends in the dark; in the game a blink ends the film
    a = words(np.asarray(Image.open(WORK + 'frames/clean/%04d.png' % i)), i / FPS)
    k = max(0, (i - len(SEQ) + 15) / 15)
    if k > 0:
        a = (a * (1 - k**1.3)).astype(np.uint8)
    Image.fromarray(a).save(WORK + 'frames/words/%04d.png' % i, compress_level=1)


def have(i):
    shot, f = SEQ[i]
    return os.path.exists(F + '%s/%04d.exr' % (shot, f))


if __name__ == '__main__':
    # clean = the finished pictures; words = the same with subtitles, to watch outside the game (which draws its own)
    os.makedirs(WORK + 'frames/clean', exist_ok=True)
    os.makedirs(WORK + 'frames/words', exist_ok=True)
    P = int(os.environ.get('P', '3'))
    A, B = int(os.environ.get('A', '0')), int(os.environ.get('B', len(SEQ)))
    todo = [i for i in range(A, B, int(os.environ.get('STEP', '1'))) if have(i) and not os.path.exists(WORK + 'frames/clean/%04d.png' % i)]
    if todo:
        with ProcessPoolExecutor(P) as ex:
            list(ex.map(frame, todo, chunksize=2))
    print('graded', len(todo), 'of', len(SEQ))
    if len(sys.argv) > 1:
        with ProcessPoolExecutor(P) as ex:
            list(ex.map(worded, range(A, B), chunksize=8))
        subprocess.run(
            [
                'ffmpeg',
                '-v',
                'error',
                '-y',
                '-framerate',
                '24',
                '-start_number',
                str(A),
                '-i',
                WORK + 'frames/words/%04d.png',
                '-ss',
                str(A / 24),
                '-i',
                WORK + 'snd/film.wav',
                '-frames:v',
                str(B - A),
                '-c:v',
                'libx264',
                '-preset',
                'slow',
                '-crf',
                '20',
                '-maxrate',
                '9M',
                '-bufsize',
                '14M',
                '-pix_fmt',
                'yuv420p',
                '-vf',
                'scale=out_color_matrix=bt709:out_range=tv',
                '-colorspace',
                'bt709',
                '-color_primaries',
                'bt709',
                '-color_trc',
                'bt709',
                '-af',
                'volume=-1.4dB',
                '-c:a',
                'aac',
                '-b:a',
                '224k',
                '-movflags',
                '+faststart',
                '-shortest',
                sys.argv[1],
            ],
            check=True,
        )
