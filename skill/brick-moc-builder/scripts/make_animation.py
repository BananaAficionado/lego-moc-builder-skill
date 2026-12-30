#!/usr/bin/env python3
"""Assembly animation (MP4 and GIF) in the real build order of a stepped file from plan_steps.py.

  python make_animation.py stepped.mpd out_name --title "My model" [--seconds 24] [--look 3,12,23]

--look saves a sheet of single frames so you can check framing before the full render. Always do that first.
"""
import argparse, json, subprocess
from PIL import Image, ImageDraw, ImageFont
from brick import *

ease = lambda x: 1 - (1 - min(1, max(0, x))) ** 3
smooth = lambda x: (lambda y: y * y * y * (y * (6 * y - 15) + 10))(min(1, max(0, x)))


def font(px):
    for n in ('Inter:bold', 'Arial:bold', 'DejaVu Sans:bold'):
        try:
            return ImageFont.truetype(subprocess.run(['fc-match', '-f', '%{file}', n], capture_output=True, text=True).stdout, px)
        except Exception:
            pass
    return ImageFont.load_default()


def timeline(models, main, J):
    """[(start order, placed part, direction it arrives from)]. Sections in the main model are built in place; smaller builds arrive whole."""
    out, k = [], 0

    def add(n, R, t, c, depth):
        nonlocal k
        by = collections.defaultdict(list)
        for i in models[n]:
            by[i['step']].append(i)
        for s, st in enumerate(sorted(by)):
            D = J['models'].get(n, [])
            for m, i in enumerate(by[st]):
                d = R @ np.array(D[s][m]['dir'] if s < len(D) and m < len(D[s]) else (0, -1, 0), float)
                c2 = c if i['c'] == 16 else i['c']
                if i['kind'] == 'sub' and depth == 0:
                    add(i['name'], R @ i['R'], R @ i['t'] + t, c2, 1)
                else:
                    got = [dict(p=i['p'], c=c2, R=R @ i['R'], t=R @ i['t'] + t)] if i['kind'] == 'part' else flatten(models, i['name'], R @ i['R'], R @ i['t'] + t, c2)
                    out.extend((k, q, d) for q in got)
            k += 1
    add(main, np.eye(3), np.zeros(3), 16, 0)
    return out, k


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file'); ap.add_argument('out'); ap.add_argument('--title', default=''); ap.add_argument('--seconds', type=float, default=24); ap.add_argument('--look'); ap.add_argument('--size', default='1280x720'); ap.add_argument('--gif-width', type=int, default=800); ap.add_argument('--part', help=argparse.SUPPRESS)
    a = ap.parse_args()
    W, H = map(int, a.size.split('x')); FPS = 30
    name, models = read(a.file)
    tl, n = timeline(models, name, json.load(open(os.path.splitext(a.file)[0] + '.steps.json')))
    G = [(k, Geo(q), d) for k, q, d in tl]
    lows = np.array([g.T.reshape(-1, 3).min(0) for _, g, _ in G]); highs = np.array([g.T.reshape(-1, 3).max(0) for _, g, _ in G])
    build = a.seconds * .8; fly = .42; F1, F2 = font(H // 18), font(H // 32)
    starts = np.array([.3 + (build - fly - .3) * k / max(1, n - 1) for k, _, _ in G])
    angles = lambda t: (-66 + 30 * smooth(t / a.seconds), 38 - 18 * smooth((t - build * .7) / (a.seconds * .3)))

    def placed(t):
        m = starts <= max(t, starts.min())
        return lows[m], highs[m]
    view = follow(placed, angles, a.seconds, 30, W / H, settle=build)

    def frame(t):
        now = []
        for (k, g, d), st in zip(G, starts):
            if t < st:
                continue
            o = d * 130 * (1 - ease((t - st) / fly)); q = Geo.__new__(Geo)
            q.T, q.E, q.C, q.A, q.dark = g.T + o, g.E + o, g.C, g.A, g.dark
            now.append(q)
        c, dist = view(t)
        cam = Cam(*angles(t), c, (W * 2, H * 2), fov=30, dist=dist)
        im = image(draw(now, cam), (W, H))
        if t > build and a.title:
            d = ImageDraw.Draw(im)      # the model runs from top left to bottom right, so this corner stays free
            d.text((W * .04, H * .84), a.title, font=F1, fill=(21, 24, 26)); d.text((W * .04, H * .915), f'{len(G):,} pieces', font=F2, fill=(70, 75, 80))
        return im
    if a.look:
        ims = [frame(float(t)).resize((W // 2, H // 2)) for t in a.look.split(',')]
        S = Image.new('RGB', (W, (H // 2) * ((len(ims) + 1) // 2)), 'white')
        for i, im in enumerate(ims):
            S.paste(im, ((i % 2) * W // 2, (i // 2) * H // 2))
        S.save(a.out + '_look.png'); print(a.out + '_look.png'); return
    N = int(a.seconds * FPS)
    if a.part:
        i0, i1 = map(int, a.part.split(':')); f = f'{a.out}.{i0:05d}.mp4'
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', f], stdin=subprocess.PIPE)
        for i in range(i0, i1):
            p.stdin.write(frame(i / FPS).tobytes())
        p.stdin.close(); assert p.wait() == 0; return
    cores = os.cpu_count() or 1; cut = [int(N * (i / cores) ** .75) for i in range(cores)] + [N]      # later frames hold more parts
    ps = [subprocess.Popen([sys.executable, os.path.abspath(__file__), a.file, a.out, '--title', a.title, '--seconds', str(a.seconds), '--size', a.size, '--part', f'{x}:{y}']) for x, y in zip(cut, cut[1:])]
    assert not any(p.wait() for p in ps)
    fs = [f'{a.out}.{x:05d}.mp4' for x in cut[:-1]]
    open(a.out + '.txt', 'w').write(''.join(f"file '{os.path.abspath(f)}'\n" for f in fs))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', a.out + '.txt', '-c', 'copy', '-movflags', '+faststart', a.out + '.mp4'], check=True)
    # flat backgrounds need no dithering, and dithering would triple the file size
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', a.out + '.mp4', '-vf', f'fps=12.5,scale={a.gif_width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=160:stats_mode=full[p];[b][p]paletteuse=dither=none:diff_mode=rectangle', '-loop', '0', a.out + '.gif'], check=True)
    for f in fs + [a.out + '.txt']:
        os.remove(f)
    for e in ('.mp4', '.gif'):
        print(a.out + e, round(os.path.getsize(a.out + e) / 1e6, 1), 'MB')


if __name__ == '__main__':
    main()
