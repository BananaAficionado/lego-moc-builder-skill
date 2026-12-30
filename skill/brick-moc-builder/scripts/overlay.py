#!/usr/bin/env python3
"""Lay the model over a photo: find the camera from matched points, then save photo, 50%, 100% and outline sheets.

  python overlay.py model.mpd photo.jpg points.json out_prefix

points.json: {"points": [{"model": [x, y, z], "image": [u, v]}, ...], "f": 1.2}
  model = LDraw coordinates (y down), image = pixels in the full-size photo, f = optional focal length / image width.
Give at least 6 points, 8 to 12 is better, spread over the whole object and at different depths. Use hard corners
(door frames, plate edges, window corners). Leave out the area you want to judge, or the fit will hide its error.
"""
import argparse, json
from PIL import Image, ImageDraw
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
from brick import *


def project(v, X, wh, o):
    c = Ro.from_rotvec(v[1:4]).apply(X - o) + v[4:7] * 1000
    x, y = c[:, 0] / c[:, 2], c[:, 1] / c[:, 2]
    k = 1 + v[7] * (x * x + y * y)
    f = v[0] * wh[0]
    return np.stack([wh[0] / 2 + f * x * k, wh[1] / 2 + f * y * k], 1), c[:, 2]


def solve(X, uv, wh, f=None):
    o, best = X.mean(0), None
    dist = np.linalg.norm(np.ptp(X, 0)) / 1000 * 2
    for f0 in ([f] if f else (.7, 1.2, 2.2)):
        for yaw in range(0, 360, 30):
            for pit in (3, 25, 50):
                R = Ro.from_euler('x', pit, degrees=True) * Ro.from_euler('y', yaw, degrees=True)

                def res(v):
                    q, z = project(v, X, wh, o)
                    r = np.where(np.repeat(z, 2) < 50, 1e3, (q - uv).ravel() / wh[0] * 1000)
                    return np.r_[r, v[7] * (30 if len(X) > 9 else 1e4), np.log(max(v[0], .1) / f) * 200 if f else 0, 1e3 * min(0, v[0] - .3)]
                try:
                    s = least_squares(res, np.r_[f0, R.as_rotvec(), 0, 0, dist * f0, 0], loss='soft_l1', f_scale=3, max_nfev=120)
                except Exception:
                    continue
                if best is None or s.cost < best.cost:
                    best = s
    return best.x, o


class PhotoCam:
    ortho = None

    def __init__(s, v, o, wh, k):
        Rm = Ro.from_rotvec(v[1:4]).as_matrix()
        s.v, s.o, s.wh, s.k = v, o, wh, k
        s.W, s.H = int(wh[0] * k), int(wh[1] * k)
        s.f, s.u, s.r = Rm[2], -Rm[1], Rm[0]
        s.eye = o - Rm.T @ (v[4:7] * 1000)
        s.dist = np.linalg.norm(s.eye - o)

    def proj(s, P):
        q, z = project(s.v, P.reshape(-1, 3), s.wh, s.o)
        return np.concatenate([q * s.k, (1e4 / np.maximum(z, 20))[:, None]], 1).reshape(P.shape).astype(F)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file'); ap.add_argument('photo'); ap.add_argument('points'); ap.add_argument('out'); ap.add_argument('--width', type=int, default=1800)
    a = ap.parse_args()
    J, ph = json.load(open(a.points)), Image.open(a.photo).convert('RGB')
    X = np.array([p['model'] for p in J['points']], float); uv = np.array([p['image'] for p in J['points']], float)
    v, o = solve(X, uv, ph.size, J.get('f'))
    q, z = project(v, X, ph.size, o); e = np.linalg.norm(q - uv, axis=1)
    mm = e * z / (v[0] * ph.size[0]) * .4
    print(f'camera found: focal {v[0]:.2f} x width, error per point (pixels): {e.round(1).tolist()}')
    print(f'same error on the model: median {np.median(mm):.1f} mm, worst {mm.max():.1f} mm. Differences smaller than this are not evidence of anything.')
    k = min(1, a.width / ph.width); P = load(a.file); g = [Geo(x) for x in P]
    cam = PhotoCam(v, o, ph.size, k * 2); size = (cam.W // 2, cam.H // 2); photo = np.asarray(ph.resize(size, Image.LANCZOS)) / 255.
    rgb = np.asarray(image(draw(g, cam, bg=(0, 0, 0)), size)) / 255.
    m = np.asarray(image((draw(g, cam, ids=[1] * len(g))[..., :1] > 0).repeat(3, 2).astype(float), size))[..., :1] / 255.
    img = lambda x: Image.fromarray((x.clip(0, 1) * 255).astype(np.uint8))
    full, half = photo * (1 - m) + rgb, photo * (1 - .5 * m) + rgb * .5
    E = asc(cam.proj(np.concatenate([x.E for x in g])).reshape(-1, 6)); zb = np.zeros((cam.H, cam.W), F); T = asc(cam.proj(np.concatenate([x.T for x in g])).reshape(-1, 9)); li = np.zeros((cam.H, cam.W, 3), F)
    raster().tris(len(T), fp(T), fp(np.zeros((len(T), 3), F)), fp(np.ones(len(T), F)), cam.W, cam.H, fp(zb), fp(np.zeros_like(li)), 0)
    raster().lines(len(E), fp(E), fp(np.ones((len(E), 3), F)), cam.W, cam.H, fp(zb), fp(li), ctypes.c_float(min(.02, 1.6e4 / cam.dist ** 2)), ctypes.c_float(1.))
    l = np.asarray(image(li, size))[..., :1] / 255.; line_ = photo * (1 - l) + np.array([1, .08, .55]) * l
    out = {'photo': photo, 'half': half, 'full': full, 'outline': line_}
    for n, x in out.items():
        img(x).save(f'{a.out}_{n}.jpg', quality=90)
    Image.fromarray((np.dstack([rgb / np.maximum(m, 1e-3), m]).clip(0, 1) * 255).astype(np.uint8), 'RGBA').save(f'{a.out}_model.png')
    S = Image.new('RGB', (size[0] * 2 + 12, size[1] * 2 + 12), 'white'); d = ImageDraw.Draw(S)
    for i, (n, x) in enumerate(out.items()):
        S.paste(img(x), ((i % 2) * (size[0] + 12), (i // 2) * (size[1] + 12)))
    S.save(f'{a.out}_sheet.jpg', quality=88); print('saved', a.out + '_sheet.jpg')
