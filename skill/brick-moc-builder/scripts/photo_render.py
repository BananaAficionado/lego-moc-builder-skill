#!/usr/bin/env python3
"""Lit picture of the model: real shadows, bounce light, glossy plastic, see-through parts, glowing lamps.

  python photo_render.py model.mpd out.jpg [--light studio|day|sun|night|sodium] [--az -40] [--el 14] [--fov 28]
                         [--size 1600x900] [--spp 48] [--glow 46,57]

Try --size 640x360 --spp 12 first. --glow makes parts in those LDraw colours give off light (headlights, signs, windows).
Import it to build whole scenes: Scene.parts(), .box(), .light(), .build(env); then render() and finish().
"""
import argparse, functools
import numpy as np
from brick import *


@functools.lru_cache(None)
def pt():
    src = os.path.join(HERE, 'pathtrace.cpp')
    so = os.path.join(tempfile.gettempdir(), 'brick_pt_%s.so' % hashlib.md5(open(src, 'rb').read()).hexdigest()[:10])
    if not os.path.exists(so):
        subprocess.run(['g++', '-O3', '-march=native', '-ffast-math', '-fno-finite-math-only', '-fopenmp', '-shared', '-fPIC', '-o', so + '.tmp', src], check=True)
        os.replace(so + '.tmp', so)
    l = ctypes.CDLL(so)
    l.pt_opt.argtypes = [ctypes.c_float] * 2
    return l


ip = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_int))
lin = lambda c: np.where(np.asarray(c, float) <= .04045, np.asarray(c, float) / 12.92, ((np.asarray(c, float) + .055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
# plastic as it photographs, not as LDraw lists it. Real black plastic is dark grey: pure black loses all its shape.
PHOTO = {0: '1E2023', 1: '0A4FA3', 2: '118A3B', 10: '52AE45', 25: 'F07A1C', 15: 'EEEEEA', 71: '9FA4A7', 72: '63676A', 288: '14472A', 368: 'E6EB0F', 4: 'C41A17', 14: 'F5C91A', 19: 'DCCB9C', 28: '9A8560', 70: '5B2E16'}
SOLID, CLEAR, GLOW, CATCH, METAL = range(5)


def material(kind, c, rough=.12, f0=.045, e=(0, 0, 0)):
    return [kind, *c, rough, f0, *e, 0, 0, 0, 0, 0, 0, 0]


@functools.lru_cache(None)
def mesh(n):
    """smooth normals plus a tiny rounded edge, which is what makes separate bricks read as bricks"""
    T, C, M, S = geo(n)
    A = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(A, axis=1); k = ar > 1e-5
    T, A, ar, C, M = T[k], A[k], ar[k], np.array(C)[k], np.array(M, bool)[k]
    N = A / ar[:, None]
    _, inv = np.unique(np.round(T.reshape(-1, 3), 2), axis=0, return_inverse=True); inv = inv.reshape(-1, 3)
    at, ed = collections.defaultdict(list), collections.defaultdict(list)
    for i in range(len(T)):
        for j in range(3):
            a, b = inv[i, j], inv[i, (j + 1) % 3]; at[a].append(i); ed[(min(a, b), max(a, b))].append(i)
    VN, EN, EF, cs = np.zeros((len(T), 3, 3)), np.zeros((len(T), 3, 3)), np.zeros(len(T), int), math.cos(math.radians(38))
    for i in range(len(T)):
        for j in range(3):
            l = at[inv[i, j]]; d = N[l] @ N[i]; g = np.abs(d) > cs
            VN[i, j] = (N[l] * np.sign(d)[:, None] * np.minimum(ar[l], 50)[:, None])[g].sum(0)
            a, b = inv[i, j], inv[i, (j + 1) % 3]; o = [q for q in ed[(min(a, b), max(a, b))] if q != i]
            if len(o) == 1 and abs(N[o[0]] @ N[i]) < .85:
                q, e0 = o[0], T[i, j]; tb = [T[q, z] for z in range(3) if inv[q, z] not in (a, b)]
                if tb:
                    EN[i, j] = N[q] * (-np.sign(N[q] @ (T[i, (j + 2) % 3] - e0)) or 1) * (-np.sign(N[i] @ (tb[0] - e0)) or 1); EF[i] |= 1 << j
    return T, VN / (np.linalg.norm(VN, axis=2, keepdims=True) + 1e-12), EN, EF, C, M


def cube():
    T = []
    for ax in range(3):
        for s in (0, 1):
            a, b = [i for i in range(3) if i != ax]; q = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = [0, 0, 0]; p[ax], p[a], p[b] = s, u, v; q.append(p)
            T += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    T = np.array(T, float); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    return T, np.repeat(N[:, None], 3, 1), np.zeros((12, 3, 3)), np.zeros(12, int), np.full(12, 16), np.zeros(12, bool)


class Scene:
    def __init__(s, glow=None):
        pt().pt_reset(); s.m, s.mats, s.mi, s.I, s.L, s.glow = {}, [], {}, [], [], glow or {}

    def mat(s, key, m=None):
        if key not in s.mi:
            if m is None:
                n, c, a = colour(key)
                if key in s.glow:
                    m = material(GLOW, (1, 1, 1), e=np.array(s.glow[key], float))
                elif a < .99:
                    m = material(CLEAR, (.93, .95, .97) if key == 47 else (.42, .38, .33) if key == 40 else np.clip(lin(c), .04, .95), .02, .05)
                else:
                    h = PHOTO.get(key); m = material(SOLID, np.maximum(lin([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] if h else c), .012), .10 if key == 0 else .13)
            s.mi[key] = len(s.mats); s.mats.append(m)
        return s.mi[key]

    def _mesh(s, n, fn=None):
        if n not in s.m:
            T, VN, EN, EF, C, M = fn() if fn else mesh(n)
            c = np.array([-1 if x in (16, 24) else s.mat(int(x)) for x in C], np.int32); a = [asc(x, F) for x in (T, VN, EN)]; B = T[~M] if (~M).any() else T
            s.m[n] = (pt().pt_mesh(len(T), *map(fp, a), ip(asc(EF, np.int32)), ip(c)), B.reshape(-1, 3).min(0), B.reshape(-1, 3).max(0))
        return s.m[n]

    def parts(s, P, gap=.12):
        """each part is shrunk by a hair so there is a fine seam between bricks"""
        for q in P:
            k, lo, hi = s._mesh(q['p'] + '.dat'); sz = np.maximum(hi - lo, 1); sc = np.maximum((sz - 2 * gap) / sz, .9); c = (lo + hi) / 2
            s.I.append((k, q['R'] * sc[None], q['R'] @ (c - c * sc) + q['t'], s.mat(q['c'])))

    def box(s, lo, hi, key, m=None):
        lo, hi = np.array(lo, float), np.array(hi, float); s.I.append((s._mesh('box', cube)[0], np.diag(hi - lo), lo, s.mat(key, m)))

    def light(s, kind, p=(0, 0, 0), e=(1, 1, 1), r=1, u=(0, 0, 0), v=(0, 0, 0), n=(0, 1, 0), inner=-1, outer=-1):
        """'sphere' at p with radius r (e = strength, falls off with distance squared), 'rect' centred p with half sides u, v facing n, 'sun' shining along n"""
        s.L.append([dict(sphere=0, rect=1, sun=2)[kind], *p, *u, *v, *n, *e, r, inner, outer, 0])

    def build(s, env):
        l = pt(); a = np.array(s.mats, F); l.pt_mats(len(a), fp(a)); n = len(s.I)
        me, mt = np.array([i[0] for i in s.I], np.int32), np.array([i[3] for i in s.I], np.int32)
        R, t = np.array([i[1] for i in s.I]), np.array([i[2] for i in s.I]); Ri = np.linalg.inv(R); ti = -np.einsum('nij,nj->ni', Ri, t)
        M, I = (asc(np.concatenate([x, y[:, :, None]], 2).reshape(n, 12), F) for x, y in ((R, t), (Ri, ti)))
        l.pt_inst(n, ip(me), fp(M), fp(I), ip(mt)); q = np.array(s.L or [[0] * 20], F); l.pt_lights(len(s.L), fp(q))
        e = asc(env, F); l.pt_env(e.shape[1], e.shape[0], fp(e)); l.pt_opt(.35, 12); l.pt_build()


def camera(eye, target, f, W, H):
    """f in pixels. Same convention as a photo: x right, y down"""
    z = np.array(target, float) - eye; z /= np.linalg.norm(z); x = np.cross([0, 1., 0], z); x /= np.linalg.norm(x)
    return np.array([*x, *np.cross(z, x), *z, *eye, f, W / 2, H / 2, 0, 1], F)


def render(cam, W, H, spp, depth=8, seed=1):
    b = np.zeros((H, W, 29), F); pt().pt_render(fp(cam), W, H, 0, 0, W, H, spp, seed, depth, fp(b)); return b


def denoise(b, spp, k=.55, R=7):
    """average similar pixels, using the two half renders to judge noise, and colour, normal and depth to keep edges"""
    import cv2
    H, W = b.shape[:2]; h = spp / 2; d = [b[..., 0:3] / h, b[..., 6:9] / h]; s = [b[..., 3:6] / h, b[..., 9:12] / h]
    alb, nor, dep, al = b[..., 12:15] / spp, b[..., 15:18] / spp, b[..., 18:19] / spp, b[..., 19:20] / spp
    Fe = asc(np.concatenate([alb, nor, np.log(np.maximum(dep, 1e-7)), al], 2), F); fs = np.array([14, 14, 14, 5, 5, 5, 25, 6], F)
    def nlm(A, B, V):
        o = np.zeros((H, W, 4), F); pt().nlm(W, H, 3, fp(asc(A, F)), fp(asc(B, F)), fp(asc(V, F)), 8, fp(Fe), fp(fs), R, 2, ctypes.c_float(k), fp(o)); return o[..., :3] / np.maximum(o[..., 3:], 1e-6)
    out = 0
    for (A, B), q in ((d, np.maximum(alb, .02)), (s, 1.)):
        g = lambda x: np.log1p(np.maximum(x / q, 0) * 8).astype(F); A, B = g(A), g(B)
        for Z in (A, B):      # tame single bright specks before averaging
            Z[:] = np.minimum(Z, 1.6 * cv2.medianBlur(Z, 5) + .25)
        V = cv2.blur((A - B) ** 2 / 2, (7, 7)); out = out + np.expm1((nlm(A, B, V) + nlm(B, A, V)) / 2) / 8 * q
    return out


def finish(x, exposure=None, bloom=0.):
    """exposure, glow around bright lamps, and a film-like curve"""
    import cv2
    if exposure is None:
        exposure = .42 / max(np.percentile(x.mean(2), 88), 1e-4)
    x = x * exposure
    if bloom:
        hot = np.maximum(x - 1.2, 0).clip(0, 30).astype(F); x = x + bloom * sum(cv2.GaussianBlur(hot, (0, 0), s * x.shape[1] / 1600) * w for s, w in ((3, .5), (12, .3), (45, .2)))
    x = np.clip(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0, 1)
    return srgb(x)


def sky(kind, W=256, H=128):
    y = np.linspace(0, 1, H)[:, None, None]; X = np.linspace(-1, 1, W)[None, :, None]; up = np.clip(1 - 2 * y, 0, 1)
    E = np.ones((H, W, 3)) * .25
    if kind == 'studio':
        E = E * 2.2 + 2.2 * up; E += 9 * ((np.abs(X - .25) < .12) & (y > .12) & (y < .38)); E += 4 * ((np.abs(X + .55) < .10) & (y > .2) & (y < .42))
    elif kind in ('day', 'sun'):
        E = np.where(y < .5, np.array([.62, .78, 1.]) * up ** .5 * 1.5 + np.array([1, .98, .94]) * (1 - up) * 1.5, np.array([.30, .29, .28]))
    else:
        E = np.where(y < .5, np.array([.010, .013, .022]), np.array([.004, .004, .005])) * np.ones((1, W, 1))
    return E.astype(F)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file'); ap.add_argument('out'); ap.add_argument('--light', default='studio', choices=['studio', 'day', 'sun', 'night', 'sodium']); ap.add_argument('--az', type=float, default=-40); ap.add_argument('--el', type=float, default=14); ap.add_argument('--fov', type=float, default=28); ap.add_argument('--size', default='1600x900'); ap.add_argument('--spp', type=int, default=48); ap.add_argument('--glow', default=''); ap.add_argument('--exposure', type=float)
    a = ap.parse_args(); W, H = map(int, a.size.split('x')); a.spp += a.spp % 2
    from PIL import Image
    P = load(a.file); L, Hi = boxes(P); lo, hi = L.min(0), Hi.max(0); span = np.linalg.norm(hi - lo); floor = hi[1]
    night = a.light in ('night', 'sodium')
    s = Scene({int(c): lin(colour(int(c))[1]) * (14 if night else 3) for c in a.glow.split(',') if c}); s.parts(P)
    s.box([-9e4, floor, -9e4], [9e4, floor + 50, 9e4], 'ground', material(SOLID, (.16, .16, .165) if night else (.62, .62, .63), .35 if night else .5, .04))
    if a.light == 'sun':
        s.light('sun', n=np.array([-.45, 1, .5]) / 1.2, e=(3.6, 3.3, 2.9), r=.01)
    if night:
        warm = np.array([1, .42, .08]) if a.light == 'sodium' else np.array([1, .80, .58]); A, E = math.radians(a.az), span * span * .9
        for da, k, c in ((50, 1., warm), (-70, .5, warm), (180, .45, warm if a.light == 'sodium' else np.array([.55, .70, 1.]))):
            s.light('sphere', p=(lo + hi) / 2 + span * np.array([.9 * math.cos(A + math.radians(da)), -.75, .9 * math.sin(A + math.radians(da))]), e=c * E * k, r=span * .015)
    s.build(sky(a.light)); v = follow(lambda t: (L, Hi), lambda t: (a.az, a.el), 1, a.fov, W / H, margin=.88); c, dist = v(0); cam = Cam(a.az, a.el, c, (W, H), fov=a.fov, dist=dist)
    b = render(camera(cam.eye, c, cam.k, W, H), W, H, a.spp)
    Image.fromarray((finish(denoise(b, a.spp), a.exposure, .5 if night else .1).clip(0, 1) * 255).astype(np.uint8)).save(a.out, quality=94); print(a.out)
