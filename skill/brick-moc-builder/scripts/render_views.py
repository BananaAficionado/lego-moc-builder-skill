#!/usr/bin/env python3
"""Clean catalogue pictures: quarter view, both sides, both ends, top, bottom, underside, and one sheet of all.

  python render_views.py model.mpd out_folder [--hide 3034,41539] [--width 2200]

--hide leaves parts out by part number or by submodel name (e.g. a roof) to show an interior.
Flat views are true orthographic. A far-away perspective camera makes hidden edges bleed through.
"""
import argparse
from PIL import Image
from brick import *

VIEWS = dict(quarter=(-40, 24), quarter_back=(140, 24), side=(-90, 0), side_far=(90, 0), end=(0, 0), end_far=(180, 0), top=(-90, 89.9), bottom=(-90, -89.9), underneath=(-40, -28))


def shot(P, view, width, ss=2, pad=1.06):
    g = [Geo(q) for q in P]
    probe = fit(g, *view, (1000, 1000), pad=1)
    X = np.concatenate([x.T.reshape(-1, 3) for x in g]) - probe.c
    ratio = np.ptp(X @ probe.u) / max(np.ptp(X @ probe.r), 1)
    h = max(200, min(int(width * ratio * 1.04) + 20, int(width * 1.3)))
    return image(draw(g, fit(g, *view, (width * ss, h * ss), pad=pad)), (width, h))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file'); ap.add_argument('out'); ap.add_argument('--hide', default=''); ap.add_argument('--width', type=int, default=2200); ap.add_argument('--views', default=','.join(VIEWS))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    main, models = read(a.file)
    hide = {norm(x) for x in a.hide.split(',') if x}
    for n in models:
        models[n] = [i for i in models[n] if not (i.get('p', '') in hide or any(h and h in i.get('name', '') for h in hide))]
    P, made = flatten(models, main), []
    for v in a.views.split(','):
        im = shot(P, VIEWS[v], a.width if v[:3] != 'end' else a.width // 2)
        im.save(os.path.join(a.out, v + '.png')); made.append(im); print(v, im.size)
    W, y, rows = a.width + 80, 40, []
    for im in made:
        k = min(1, 900 / im.height); rows.append(im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS))
    S = Image.new('RGB', (W, sum(r.height + 40 for r in rows) + 40), tuple(int(v * 255) for v in BG))
    for r in rows:
        S.paste(r, ((W - r.width) // 2, y)); y += r.height + 40
    S.save(os.path.join(a.out, 'all_views.jpg'), quality=90)
