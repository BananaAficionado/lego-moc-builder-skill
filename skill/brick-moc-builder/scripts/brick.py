"""Core library: read LDraw files, part geometry, stud joins, solid tests and a small rasteriser.

Set LDRAW_DIR to a folder holding LDConfig.ldr, p/ and parts/ (see references/file-formats.md).
Units are LDraw units (LDU): stud pitch 20, plate 8, brick 24, 1 LDU = 0.4 mm. The y axis points DOWN.
"""
import collections, ctypes, functools, hashlib, math, os, re, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
F = np.float32
asc = np.ascontiguousarray


# ---------------------------------------------------------------- library
def _root():
    d = os.environ.get('LDRAW_DIR', '')
    if not os.path.isdir(os.path.join(d, 'parts')):
        sys.exit('Set LDRAW_DIR to an LDraw library (a folder with parts/, p/ and LDConfig.ldr). See references/file-formats.md')
    return d


@functools.lru_cache(None)
def index():
    r, ix = _root(), {}
    for d, pre in (('parts', ''), ('p', ''), ('parts/s', 's/'), ('p/48', '48/'), ('p/8', '8/')):
        p = os.path.join(r, d)
        if os.path.isdir(p):
            for f in os.listdir(p):
                if f.lower().endswith('.dat'):
                    ix.setdefault(pre + f.lower(), os.path.join(p, f))
    return ix


EMBED = {}     # shapes carried inside the model file itself: name -> lines


def norm(n):
    return n.lower().replace('\\', '/').strip()


@functools.lru_cache(None)
def lines(n):
    n = norm(n)
    if n in index():
        with open(index()[n], errors='replace') as f:
            return f.read().splitlines()
    if n in EMBED:
        return EMBED[n]
    raise KeyError(n)


def known(p):
    return norm(p) in index() or norm(p) in EMBED


@functools.lru_cache(None)
def title(p):
    try:
        l = lines(p + '.dat')
        return l[0][2:].strip() if l else p
    except KeyError:
        return p


STUD = re.compile(r'stud(2|2a|a|10|15|17|13|9|6|6a|26|p01)?\.dat$')      # solid studs
OPEN = re.compile(r'stud(3|3a|4|4a|4o|4s|5|7|8|8a|16|12|4h|21a?|22a?)')   # tubes underneath


@functools.lru_cache(None)
def geo(n):
    """triangles, colour codes, is-stud flags, studs as (position, direction, name)"""
    T, C, M, S = [], [], [], []
    for l in lines(n):
        t = l.split()
        if not t:
            continue
        if t[0] in ('3', '4') and len(t) >= 2 + 3 * int(t[0]):
            v = np.array(list(map(float, t[2:2 + 3 * int(t[0])]))).reshape(-1, 3)
            c = int(t[1], 0)
            for k in ([0, 1, 2], [0, 2, 3])[:int(t[0]) - 2]:
                T.append(v[k]); C.append(c); M.append(False)
        elif t[0] == '1':
            sub, c = norm(' '.join(t[14:])), int(t[1], 0)
            if not known(sub):
                continue
            a = np.array(list(map(float, t[2:14])))
            R, p = a[3:].reshape(3, 3), a[:3]
            g, base = geo(sub), os.path.basename(sub)
            if len(g[0]):
                T.extend(g[0] @ R.T + p)
                C.extend([c if x == 16 else x for x in g[1]])
                M.extend([True] * len(g[1]) if base.startswith('stud') and not OPEN.match(base) else g[2])
            if STUD.match(base) or base == 'studel.dat':
                S.append((p, R @ np.array([0, -1., 0]), base))
            else:
                S += [(R @ q + p, R @ d, b) for q, d, b in g[3]]
    return np.array(T).reshape(-1, 3, 3), C, M, S


def part(p):
    return geo(p + '.dat')


@functools.lru_cache(None)
def edges(n):
    out = []
    for l in lines(n):
        t = l.split()
        if not t:
            continue
        if t[0] == '2' and len(t) >= 8:
            out.append(np.array(list(map(float, t[2:8]))).reshape(1, 2, 3))
        elif t[0] == '1' and known(' '.join(t[14:])):
            a = np.array(list(map(float, t[2:14])))
            e = edges(norm(' '.join(t[14:])))
            if len(e):
                out.append(e @ a[3:].reshape(3, 3).T + a[:3])
    return np.concatenate(out) if out else np.zeros((0, 2, 3))


@functools.lru_cache(None)
def bbox(p):
    """bounding box without the studs"""
    T, C, M, S = part(p)
    k = ~np.array(M, bool)
    q = (T[k] if k.any() else T).reshape(-1, 3)
    return q.min(0), q.max(0)


def corners(p):
    a, b = bbox(p)
    return np.array([[(a, b)[i][0], (a, b)[j][1], (a, b)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])


def boxes(P):
    w = [corners(q['p']) @ q['R'].T + q['t'] for q in P]
    return np.array([x.min(0) for x in w]).reshape(-1, 3), np.array([x.max(0) for x in w]).reshape(-1, 3)


# ---------------------------------------------------------------- colours
@functools.lru_cache(None)
def colours():
    out = {}
    with open(os.path.join(_root(), 'LDConfig.ldr'), errors='replace') as f:
        for l in f:
            m = re.search(r'!COLOUR (\S+)\s+CODE\s+(\d+)\s+VALUE #(\w{6})\s+EDGE #(\w{6})(?:\s+ALPHA\s+(\d+))?', l)
            if m:
                out[int(m[2])] = (m[1], tuple(int(m[3][i:i + 2], 16) / 255 for i in (0, 2, 4)), int(m[5] or 255) / 255)
    # LDraw's palette is brighter than the plastic. These match photos better (display only).
    for k, v in {0: (.10, .105, .11), 40: (.20, .19, .17), 10: (.29, .68, .30), 2: (.10, .50, .24), 47: (.80, .83, .88)}.items():
        if k in out:
            out[k] = (out[k][0], v, .2 if k == 47 else out[k][2])
    return out


def colour(c, fallback=7):
    return colours().get(c) or colours()[fallback]


# ---------------------------------------------------------------- model files
class Item(dict):
    """kind 'part' (p) or 'sub' (name), with colour c, rotation R, position t, step number"""


def read(path):
    """-> (name of main model, {name: [Item, ...]}). Embedded .dat shapes are registered as parts."""
    files, cur, order = {}, None, []
    raw = open(path, errors='replace').read().splitlines()
    if not any(l.strip().upper().startswith('0 FILE ') for l in raw):
        raw = ['0 FILE ' + os.path.basename(path)] + raw
    for l in raw:
        l = l.strip()
        if l.upper().startswith('0 FILE '):
            cur = norm(l[7:]); files[cur] = []; order.append(cur)
        elif l.upper() == '0 NOFILE':
            cur = None
        elif cur:
            files[cur].append(l)
    for n in list(order):
        if n.endswith('.dat'):
            EMBED[n] = files.pop(n); order.remove(n)
    models, missing = {}, collections.Counter()
    for n in order:
        it, step = [], 0
        for l in files[n]:
            k = l.split()
            if len(k) >= 2 and k[0] == '0' and k[1].upper() == 'STEP':
                step += 1
            if len(k) < 15 or k[0] != '1':
                continue
            a = np.array(list(map(float, k[2:14])))
            s = norm(' '.join(k[14:]))
            base = Item(c=int(k[1], 0), R=a[3:].reshape(3, 3), t=a[:3], step=step)
            if s in files:
                it.append(Item(base, kind='sub', name=s))
            elif known(s):
                it.append(Item(base, kind='part', p=s[:-4]))
            else:
                missing[s] += 1
        models[n] = it
    if missing:
        print('NOT IN LIBRARY (left out, results below are incomplete):', dict(missing))
    return order[0], models


def flatten(models, name, R=np.eye(3), t=np.zeros(3), c=16, path=()):
    out = []
    for k, i in enumerate(models[name]):
        R2, t2, c2 = R @ i['R'], R @ i['t'] + t, c if i['c'] == 16 else i['c']
        if i['kind'] == 'part':
            out.append(dict(p=i['p'], c=c2, R=R2, t=t2, path=path + (k,), owner=name))
        else:
            out += flatten(models, i['name'], R2, t2, c2, path + (k,))
    return out


def load(path):
    n, m = read(path)
    return flatten(m, n)


def num(v):
    return '0' if abs(v) < 5e-5 else ('%.4f' % v).rstrip('0').rstrip('.')


def line(c, t, R, name):
    return '1 %d %s %s %s' % (c, ' '.join(map(num, t)), ' '.join(map(num, np.asarray(R).flatten())), name)


# ---------------------------------------------------------------- solid tests
@functools.lru_cache(None)
def hf(p):
    """column solid: for a 2 LDU grid in x,z, the top and bottom of the body (studs left out)"""
    T, C, M, S = part(p)
    k = ~np.array(M, bool)
    T = T[k] if k.any() else T
    a, b = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
    nx, nz = max(1, round((b[0] - a[0]) / 2)), max(1, round((b[2] - a[2]) / 2))
    xs = a[0] + (np.arange(nx) + .5) * (b[0] - a[0]) / nx
    zs = a[2] + (np.arange(nz) + .5) * (b[2] - a[2]) / nz
    top, bot = np.full((nx, nz), np.inf), np.full((nx, nz), -np.inf)
    for t in T:
        i0, i1 = np.searchsorted(xs, [t[:, 0].min(), t[:, 0].max()])
        k0, k1 = np.searchsorted(zs, [t[:, 2].min(), t[:, 2].max()])
        d = (t[1, 0] - t[0, 0]) * (t[2, 2] - t[0, 2]) - (t[2, 0] - t[0, 0]) * (t[1, 2] - t[0, 2])
        if i0 == i1 or k0 == k1 or abs(d) < 1e-6:
            continue
        gx, gz = np.meshgrid(xs[i0:i1], zs[k0:k1], indexing='ij')
        u = ((gx - t[0, 0]) * (t[2, 2] - t[0, 2]) - (t[2, 0] - t[0, 0]) * (gz - t[0, 2])) / d
        v = ((t[1, 0] - t[0, 0]) * (gz - t[0, 2]) - (gx - t[0, 0]) * (t[1, 2] - t[0, 2])) / d
        ok = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
        y = t[0, 1] + u * (t[1, 1] - t[0, 1]) + v * (t[2, 1] - t[0, 1])
        A = top[i0:i1, k0:k1]; A[ok] = np.minimum(A[ok], y[ok])
        B = bot[i0:i1, k0:k1]; B[ok] = np.maximum(B[ok], y[ok])
    # Slanted outlines become stairs on this grid. Drop the stair cells, or two parts that share a diagonal
    # edge (cut tiles, wedge plates) are reported as overlapping.
    m = np.pad(np.isfinite(top), 1, constant_values=True)
    stair = (~m[:-2, 1:-1] | ~m[2:, 1:-1]) & (~m[1:-1, :-2] | ~m[1:-1, 2:])
    top[stair], bot[stair] = np.inf, -np.inf
    # The hollow underneath only takes studs, so treat it as solid. Plain parts are filled to their base.
    # Others (brackets, arches) only where a column is walled in on all four sides, to keep open sides empty.
    if re.search(r'^(Brick|Plate|Tile|Slope|Panel|Minifig (Saucer|Seat)|Technic (Brick|Plate)|Train)', title(p)) and not re.search(r'Arch|Inverted', title(p)):
        bot[np.isfinite(top)] = b[1]
        return a, b, nx, nz, top, bot
    base = np.where(np.isfinite(bot), bot, -np.inf)
    rim = np.full((4, nx, nz), np.inf)
    for k, (arr, out) in enumerate(((base, rim[0]), (base[::-1], rim[1][::-1]), (base.T, rim[2].T), (base.T[::-1], rim[3].T[::-1]))):
        for i in range(arr.shape[0]):
            for j in range(arr.shape[1]):
                w = arr[max(0, i - 20):i, j]
                hit = np.where(w > arr[i, j] + 1)[0]
                out[i, j] = w[hit[-1]] if len(hit) else -np.inf
    r = rim.min(0)
    ok = np.isfinite(r) & np.isfinite(top)
    bot = np.where(ok, np.maximum(base, r), base)
    return a, b, nx, nz, top, bot


def inside(p, q, tol=.6):
    a, b, nx, nz, top, bot = hf(p)
    i = np.floor((q[:, 0] - a[0]) / max(b[0] - a[0], 1e-6) * nx).astype(int)
    k = np.floor((q[:, 2] - a[2]) / max(b[2] - a[2], 1e-6) * nz).astype(int)
    ok = (q[:, 0] > a[0] + tol) & (q[:, 0] < b[0] - tol) & (q[:, 2] > a[2] + tol) & (q[:, 2] < b[2] - tol)
    i, k = i.clip(0, nx - 1), k.clip(0, nz - 1)
    return ok & (q[:, 1] > top[i, k] + tol) & (q[:, 1] < bot[i, k] - tol)


@functools.lru_cache(None)
def samples(p):
    a, b, nx, nz, top, bot = hf(p)
    pts = []
    for i in range(nx):
        for k in range(nz):
            if ((i % 2 or k % 2) and 0 < i < nx - 1 and 0 < k < nz - 1) or not np.isfinite(top[i, k]) or bot[i, k] - top[i, k] < 1.4:
                continue
            x, z = a[0] + (i + .5) * (b[0] - a[0]) / nx, a[2] + (k + .5) * (b[2] - a[2]) / nz
            pts += [(x, y, z) for y in np.linspace(top[i, k] + .7, bot[i, k] - .7, max(2, int((bot[i, k] - top[i, k]) / 3) + 1))]
    return np.array(pts).reshape(-1, 3)


# Clips, bars, pins, axles, hinges and wheels join without studs. The column solid can't judge them.
SPECIAL = re.compile(r'Technic|Hinge|Clip|Bar\b|Bar |Axle|Pin\b|Turntable|Towball|Ball|Minifig|Train Wheel|Wheel|Tyre|String|Hose|Antenna|Chain|Handle|Train Track', re.I)


def special(p):
    return bool(SPECIAL.search(title(p))) and not re.search(r'Technic Brick|Technic Plate', title(p))


def studs_in(P, L=None, H=None):
    """every stud that sits in another part: (from, to, world direction). Also studs that hit a side wall."""
    if L is None:
        L, H = boxes(P)
    C, clash = [], []
    for i, A in enumerate(P):
        for pos, d, base in part(A['p'])[3]:
            n = np.linalg.norm(d)
            if n < .5:
                continue
            wd = A['R'] @ (d / n)
            tip = A['R'] @ pos + A['t'] + wd * 2
            for j in np.where(((tip > L - .1) & (tip < H + .1)).all(1))[0]:
                if j == i:
                    continue
                q = P[j]
                lp, ld = (tip - q['t']) @ q['R'], q['R'].T @ wd
                e = np.cross(ld, [.3, .5, .81]); e /= np.linalg.norm(e)
                f = np.cross(ld, e)
                ring = lp + 3 * np.array([[0, 0, 0]] + [math.cos(a) * e + math.sin(a) * f for a in np.arange(0, 6.2, math.pi / 4)])
                if inside(q['p'], ring, .05).sum() >= 4:          # tip well inside, slanted parts included
                    (C if ld[1] < -.99 else clash).append((i, int(j), wd))
    return C, clash


def touching(P, L, H, slack=1.5):
    """pairs with a special part whose boxes touch: likely clip, pin or hinge joins, to be confirmed by eye"""
    out = []
    sp = [special(q['p']) for q in P]
    for i in range(len(P)):
        if sp[i]:
            for j in np.where(((L[i] - slack < H) & (L - slack < H[i])).all(1))[0]:
                if j != i and (not sp[j] or j > i):
                    out.append((i, int(j)))
    return out


# ---------------------------------------------------------------- rasteriser
@functools.lru_cache(None)
def raster():
    src = os.path.join(HERE, 'raster.c')
    so = os.path.join(tempfile.gettempdir(), 'brick_raster_%s.so' % hashlib.md5(open(src, 'rb').read()).hexdigest()[:10])
    if not os.path.exists(so):
        subprocess.run(['gcc', '-O3', '-shared', '-fPIC', '-o', so + '.tmp', src, '-lm'], check=True)
        os.replace(so + '.tmp', so)
    return ctypes.CDLL(so)


fp = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))


class Geo:
    """one placed part, ready to draw"""
    cache = {}

    def __init__(s, q):
        p = q['p']
        if p not in Geo.cache:
            T, C, M, S = part(p)
            Geo.cache[p] = (T, C, edges(p + '.dat'))
        T, C, E = Geo.cache[p]
        s.T, s.E = T @ q['R'].T + q['t'], E @ q['R'].T + q['t']
        col = [colour(q['c'] if x in (16, 24) else x) for x in C]
        s.C, s.A = np.array([c[1] for c in col]).reshape(-1, 3), np.array([c[2] for c in col])
        s.dark = sum(colour(q['c'])[1]) / 3 < .2


class Cam:
    """Orthographic when `ortho` (view height in LDU) is given, otherwise perspective with `fov`.
    az/el in degrees; el > 0 looks down on the model, el < 0 looks up from underneath."""

    def __init__(s, az, el, target, size, ortho=None, fov=None, dist=None):
        a, e = math.radians(az), math.radians(el)
        d = np.array([math.cos(e) * math.cos(a), -math.sin(e), math.cos(e) * math.sin(a)])
        s.f = -d
        s.r = np.cross(s.f, [0, -1, 0]); s.r /= np.linalg.norm(s.r)
        s.u = np.cross(s.r, s.f)
        s.c = np.array(target, float)
        s.W, s.H = size
        s.ortho, s.fov, s.dist = ortho, fov, dist
        if ortho:
            s.k = s.H / ortho
        else:
            s.eye, s.k = s.c + d * dist, s.H / 2 / math.tan(math.radians(fov / 2))

    def proj(s, P):
        if s.ortho:
            d = P - s.c
            return np.stack([s.W / 2 + d @ s.r * s.k, s.H / 2 - d @ s.u * s.k, -(d @ s.f) * .01], -1).astype(F)
        d = P - s.eye
        z = np.maximum(d @ s.f, 1)
        return np.stack([s.W / 2 + d @ s.r * s.k / z, s.H / 2 - d @ s.u * s.k / z, 1e4 / z], -1).astype(F)


BG = (.957, .961, .969)


def draw(geos, cam, new=None, ids=None, fade=.42, bg=BG):
    """Colour image, or an id image when `ids` is a list of numbers (0 = nothing).
    `new`: indices kept in full colour while everything else is paled."""
    W, H = cam.W, cam.H
    img = np.ones((H, W, 3), F) * np.array(bg if ids is None else (0, 0, 0), F)
    zb = np.full((H, W), -1e9 if cam.ortho else 0, F)
    if not geos:
        return img
    T, A = np.concatenate([g.T for g in geos]), np.concatenate([g.A for g in geos])
    if ids is not None:
        C = np.concatenate([np.tile([(i, 0, 0)], (len(g.T), 1)) for g, i in zip(geos, ids)]).astype(F)
        A = np.ones(len(A))
    else:
        pale = lambda i: new is not None and i not in new
        C = np.concatenate([g.C * (1 - fade) + np.array([.86, .88, .90]) * fade if pale(i) else g.C for i, g in enumerate(geos)])
        N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        v = -cam.f[None] if cam.ortho else cam.eye - T.mean(1)
        N *= np.sign((N * v).sum(1, keepdims=True) + 1e-12)
        L = -cam.f * .5 + cam.u * .75 - cam.r * .35
        L /= np.linalg.norm(L)
        C = np.clip(C * (.55 + .45 * np.clip(N @ L, 0, 1) + .07 * np.clip(-N[:, 1], 0, 1))[:, None], 0, 1).astype(F)
    P, op, lib = cam.proj(T), A > .99, raster()

    def tris(m, trans):
        if m.any():
            t, k, a = asc(P[m].reshape(-1, 9)), asc(C[m]), asc((A[m] * 1.25).clip(0, .8).astype(F))
            lib.tris(len(t), fp(t), fp(k), fp(a), W, H, fp(zb), fp(img), trans)
    tris(op, 0)
    if ids is not None:
        return img
    E = np.concatenate([g.E for g in geos])
    ec = np.concatenate([np.tile([(.55 if g.dark else .13) * (.5 if pale(i) else 1) + (.32 if pale(i) else 0)] * 3, (len(g.E), 1)) for i, g in enumerate(geos)]).astype(F)
    if len(E):
        e = asc(cam.proj(E).reshape(-1, 6))
        bias = .02 if cam.ortho else min(.02, 1.6e4 / max(cam.dist, 1) ** 2)   # a fixed bias lets hidden edges show through at long range
        lib.lines(len(e), fp(e), fp(asc(ec)), W, H, fp(zb), fp(img), ctypes.c_float(bias), ctypes.c_float(.8))
    tris(~op, 1)
    return img


def fit(geos, az, el, size, pad=1.1, least=0):
    """orthographic camera that frames the parts"""
    P = np.concatenate([g.T.reshape(-1, 3) for g in geos])
    c = (P.min(0) + P.max(0)) / 2
    cam = Cam(az, el, c, size, ortho=1.)
    x, y = (P - c) @ cam.r, (P - c) @ cam.u
    c = c + cam.r * (x.max() + x.min()) / 2 + cam.u * (y.max() + y.min()) / 2
    return Cam(az, el, c, size, ortho=max(np.ptp(y), np.ptp(x) * size[1] / size[0], least) * pad)


def image(a, size=None):
    from PIL import Image
    im = Image.fromarray((np.asarray(a).clip(0, 1) * 255).astype(np.uint8))
    return im.resize(size, Image.LANCZOS) if size else im


def seen_from_outside(P, px=900):
    """pixels of each part over 14 outside views. 0 means fully hidden, so its colour doesn't matter."""
    g = [Geo(q) for q in P]
    n = np.zeros(len(P), int)
    for az in range(0, 360, 60):
        for el in (12, -25) if az % 120 else (12, 45):
            n += count(g, fit(g, az + 7, el, (px, px * 2 // 3)), len(P))
    for el in (89, -89):
        n += count(g, fit(g, 0, el, (px, px * 2 // 3)), len(P))
    return n


def count(geos, cam, n):
    m = np.rint(draw(geos, cam, ids=range(1, len(geos) + 1))[..., 0]).astype(int)
    return np.bincount(m.ravel(), minlength=n + 1)[1:n + 1]


def follow(boxes_at, angles_at, seconds, fov, aspect, margin=.78, least=150, ahead=.7, step=.2, blur=1.0, settle=None):
    """Camera path that starts close and pulls back as the model grows.
    boxes_at(t) -> (lows, highs) of everything placed by time t; angles_at(t) -> (az, el). Returns f(t) -> (centre, distance)."""
    ts = np.arange(0, seconds + step, step)
    th = math.tan(math.radians(fov / 2)) * margin
    C, D = [], []
    for t in ts:
        L, H = boxes_at(min(seconds, t + ahead))           # look ahead so parts arrive inside the picture
        lo, hi = L.min(0), H.max(0)
        c = (lo + hi) / 2
        w = np.concatenate([np.where(np.array(m, bool), H, L) for m in np.ndindex(2, 2, 2)])
        cam = Cam(*angles_at(t), c, (100, 100), fov=fov, dist=1)
        for _ in range(4):
            q = w - c
            x, y, z = q @ cam.r, q @ cam.u, q @ cam.f
            need = max((np.abs(x) / (th * aspect) - z).max(), (np.abs(y) / th - z).max(), least / th)
            # re-centre on what the camera sees, not on the middle of the box
            sx, sy = x / (need + z), y / (need + z)
            c = c + (cam.r * (sx.max() + sx.min()) + cam.u * (sy.max() + sy.min())) / 2 * need
        C.append(c); D.append(need)
    C, D = np.array(C), np.array(D)
    # only ever pull back while building, or the picture pumps in and out; after `settle` it may close in on the finished model
    n = np.searchsorted(ts, seconds if settle is None else settle)
    D[:n] = np.maximum.accumulate(D[:n])
    k = np.exp(-.5 * (np.arange(-20, 21) * step / blur) ** 2); k /= k.sum()
    sm = lambda a: np.convolve(np.pad(a, 20, mode='edge'), k, 'valid')
    C, D = np.stack([sm(C[:, i]) for i in range(3)], 1), sm(np.maximum(sm(D), D * .97))
    return lambda t: (np.array([np.interp(t, ts, C[:, i]) for i in range(3)]), float(np.interp(t, ts, D)))
