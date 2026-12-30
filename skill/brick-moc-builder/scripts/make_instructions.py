#!/usr/bin/env python3
"""Printed instruction book from a stepped file made by plan_steps.py.

  python make_instructions.py stepped.mpd book.pdf --title "My model" [--credit "Based on ... by ..."] [--subtitle ""]

Needs Google Chrome and playwright for the PDF. Without them the .html beside it prints to PDF from any browser.
"""
import argparse, base64, html, io, json
from multiprocessing import Pool
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from brick import *

ORANGE = (226, 84, 20)
ABOVE = [(-35, 34), (35, 34), (-145, 34), (145, 34), (-35, 58), (35, 58)]
BELOW = [(-35, -32), (35, -32), (145, -32)]


def share_seen(g, new, cam):
    k = count(g, cam, len(g))
    alone = np.array([(draw([g[i]], cam, ids=[1])[..., 0] > 0).sum() for i in new])
    return k[new] / np.maximum(alone, 1)


def look(a):
    """how much of each new part shows from every view"""
    P, new, under, tag = a
    g = [Geo(q) for q in P]
    return tag, {v: share_seen(g, new, fit(g, *v, (460, 260), least=90)) for v in (BELOW if under else ABOVE)}


def best_view(seen, prev):
    out = []
    for v, s in seen.items():
        # keep the last view unless another is clearly better, so the reader doesn't have to turn the model each step
        out.append((.6 * s.min() + .4 * s.mean() + (.13 if v == prev else 0) + (.05 if abs(v[1]) < 40 else 0), v, s))
    return max(out, key=lambda x: x[0])


def picture(P, new, dirs, view, size, ss=2):
    g = [Geo(q) for q in P]
    cam = fit(g, *view, (size[0] * ss, size[1] * ss), pad=1.12, least=90)
    im = image(draw(g, cam, new=set(new) if len(new) < len(g) else None))
    ids = [0] * len(g)
    m = draw(g, cam, ids=[1 if i in set(new) else 1e-3 for i in range(len(g))])[..., 0] > .5
    M = Image.fromarray((m * 255).astype(np.uint8))
    im.paste(ORANGE, mask=ImageChops.subtract(M.filter(ImageFilter.MaxFilter(7)), M))
    d, done = ImageDraw.Draw(im), set()
    if len(new) < len(g):
        for i, v in zip(new, dirs):
            v = np.array(v)
            key = (*np.round(v, 1), np.sign(round(float(P[i]['t'][2]), 1)))
            if v[1] < -.9 or key in done:          # straight down is the default, so it gets no arrow
                continue
            done.add(key)
            same = [j for j, w in zip(new, dirs) if np.dot(w, v) > .99 and np.sign(round(float(P[j]['t'][2]), 1)) == key[3]]
            Q = np.concatenate([g[j].T.reshape(-1, 3) for j in same])
            lo, hi = Q.min(0), Q.max(0)
            face = (lo + hi) / 2 + v * np.abs((hi - lo) / 2 @ np.abs(v))
            (x0, y0), (x1, y1) = cam.proj(np.array([face + v * 62, face + v * 8]))[:, :2]
            n = math.hypot(x1 - x0, y1 - y0)
            if n < 20:
                continue
            ux, uy, w = (x1 - x0) / n, (y1 - y0) / n, 11 * ss
            d.line((x0, y0, x1 - ux * w, y1 - uy * w), fill=ORANGE, width=5 * ss)
            d.polygon([(x1, y1), (x1 - ux * w * 1.5 - uy * w * .8, y1 - uy * w * 1.5 + ux * w * .8), (x1 - ux * w * 1.5 + uy * w * .8, y1 - uy * w * 1.5 - ux * w * .8)], fill=ORANGE)
    im = im.resize(size, Image.LANCZOS)
    box = ImageChops.difference(im, Image.new('RGB', im.size, im.getpixel((1, 1)))).convert('L').point(lambda v: 255 if v > 9 else 0).getbbox()
    if box:
        im = im.crop((max(0, box[0] - 12), max(0, box[1] - 10), min(im.width, box[2] + 12), min(im.height, box[3] + 10)))
    return im


def uri(im, q=84):
    b = io.BytesIO(); im.save(b, 'JPEG', quality=q)
    return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()


THUMB = {}


def thumb(P, key):
    """parts share one scale (so a 1x4 looks longer than a 1x2), with a floor and a ceiling"""
    if key not in THUMB:
        g = [Geo(q) for q in P]
        cam = fit(g, -60, 32, (420, 420), pad=1.06, least=34)
        im = image(draw(g, cam, bg=(1, 1, 1)))
        im = im.crop(ImageChops.difference(im, Image.new('RGB', im.size, 'white')).getbbox())
        k = min(24, max(7.5, max(im.size) / cam.k * .155)) / max(im.size)
        THUMB[key] = (uri(im), im.width * k, im.height * k)
    return THUMB[key]


def job(a):
    P, new, dirs, v, seen, tag = a
    g = [Geo(q) for q in P]
    im, inset = picture(P, new, dirs, v, (1500, 640)), None
    if seen.min() < .12 and len(new) < len(P):         # something new is hidden: add a second view of it
        low = [i for i, x in zip(new, seen) if x < .12]
        s2, v2, seen2 = best_view({x: share_seen(g, low, fit(g, *x, (460, 260), least=90)) for x in ABOVE + BELOW if x != v}, None)
        if seen2.min() > .1:
            inset = uri(picture(P, new, dirs, v2, (620, 420)))
        return tag, uri(im), inset, float(seen2.min())
    return tag, uri(im), inset, float(seen.min())


CSS = '''@page{size:297mm 210mm;margin:0}*{box-sizing:border-box}body{margin:0;font:10pt/1.4 Inter,Arial,sans-serif;color:#15181a}
.pg{width:297mm;height:210mm;padding:9mm 11mm 8mm;position:relative;page-break-after:always;overflow:hidden;background:#f4f5f7}.pg:last-child{page-break-after:auto}
header{display:flex;gap:6mm;align-items:baseline;height:9mm;font-size:12pt}header em{font-style:normal;color:#444;font-size:9.5pt}.mult{background:#15181a;color:#fff;padding:.4mm 3mm;font-size:9.5pt;font-weight:600}
.sub header{background:#f7d417;margin:-9mm -11mm 3mm;padding:3mm 11mm;height:12mm}.no{position:absolute;right:11mm;bottom:4mm;font-size:8.5pt;color:#555}
.two{display:grid;grid-template-rows:88mm 88mm;gap:4mm}.s,.q{display:grid;gap:5mm;border-top:.3mm solid #b9bec3;padding-top:2mm}.s{grid-template-columns:66mm 1fr;height:88mm}
.quad{display:grid;grid-template-columns:1fr 1fr;grid-template-rows:86mm 86mm;gap:5mm 7mm}.q{grid-template-columns:42mm 1fr;gap:3mm;height:86mm}
.n{font-size:25pt;font-weight:800;line-height:1;display:block;margin-bottom:2mm}.q .n{font-size:18pt}.box{background:#fff;border:.3mm solid #c7ccd1;padding:2mm;display:flex;flex-wrap:wrap;gap:2mm 3.5mm;align-items:flex-end}
.p{line-height:1.05}.p img{display:block;margin-bottom:.8mm}.p b{font-size:9pt}.p i{display:block;font-style:normal;font-size:7pt;color:#444;max-width:24mm}
.im{position:relative;height:100%;min-height:0;display:flex;align-items:center;justify-content:center}.im>img{max-width:100%;max-height:100%;object-fit:contain}
.ins{position:absolute;right:0;bottom:1mm;margin:0;border:.4mm solid #15181a;width:46mm;background:#f4f5f7}.ins img{width:100%;display:block}.ins figcaption{font-size:7pt;padding:.4mm 1.5mm;background:#15181a;color:#fff}
h1{font-size:38pt;line-height:1.05;margin:6mm 0 1mm}h2{font-size:17pt;font-weight:500;margin:0 0 4mm}.cv>img{display:block;width:275mm;height:128mm;object-fit:contain}h3{font-size:12.5pt;margin:4mm 0 1.5mm}.how{display:grid;grid-template-columns:1fr 1fr;gap:16mm}
table{border-collapse:collapse;width:100%}td{padding:1.1mm 0;border-top:.25mm solid #c7ccd1}td:last-child{text-align:right}.bom{display:grid;grid-template-columns:repeat(8,1fr);grid-template-rows:repeat(5,34.5mm);gap:1mm 2.5mm}.bm{font-size:7.4pt;line-height:1.25}.bi{height:20mm;display:flex;align-items:flex-end;padding-bottom:1mm}.bm b{font-size:9pt}'''


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file'); ap.add_argument('out'); ap.add_argument('--title', required=True); ap.add_argument('--subtitle', default=''); ap.add_argument('--credit', default=''); ap.add_argument('--jobs', type=int, default=os.cpu_count())
    a = ap.parse_args()
    main_, models = read(a.file)
    J = json.load(open(os.path.splitext(a.file)[0] + '.steps.json'))
    uses = collections.Counter()

    def walk(n, k):
        uses[n] += k
        for i in models[n]:
            if i['kind'] == 'sub':
                walk(i['name'], k)
    walk(main_, 1)
    # identical submodels (same parts in the same places) are drawn once and marked "make N"
    sig = lambda n: tuple(sorted((q['p'], q['c'], *(np.round(q['t'], 1) + 0.), *(np.round(q['R'], 2).ravel() + 0.)) for q in flatten(models, n)))
    first, alias = {}, {}
    for n in uses:
        alias[n] = first.setdefault(sig(n), n)
    make = collections.Counter()
    for n, k in uses.items():
        make[alias[n]] += k
    order, seen = [], set()

    def post(n):
        n = alias[n]
        if n not in seen:
            seen.add(n)
            for i in models[n]:
                if i['kind'] == 'sub':
                    post(i['name'])
            order.append(n)
    post(main_)
    nice = lambda n: os.path.splitext(n)[0].strip().capitalize() if n != main_ else 'Put it together'
    jobs, meta = [], {}
    for n in order:
        by = collections.defaultdict(list)
        for i in models[n]:
            by[i['step']].append(i)
        built = []
        for s, st in enumerate(sorted(by)):
            new, dirs, items = [], [], collections.Counter()
            D = J['models'].get(n, [])
            for k, i in enumerate(by[st]):
                d = D[s][k]['dir'] if s < len(D) and k < len(D[s]) else (0, -1, 0)
                got = [i] if i['kind'] == 'part' else flatten(models, i['name'], i['R'], i['t'], i['c'])
                new += range(len(built), len(built) + len(got)); dirs += [d] * len(got)
                built += [dict(p=q['p'], c=q['c'], R=q['R'], t=q['t']) for q in got]
                items[('part', i['p'], i['c']) if i['kind'] == 'part' else ('sub', alias[i['name']], i['c'])] += 1
            tag = (n, s)
            jobs.append((list(built), new, dirs, all(d[1] > .9 for d in dirs) and len(new) < len(built), tag)); meta[tag] = items
    print(len(jobs), 'pictures')
    with Pool(a.jobs) as pool:
        seen_by = dict(pool.imap_unordered(look, [(P, new, under, tag) for P, new, _, under, tag in jobs], chunksize=2))
        todo, prev = [], None
        for P, new, dirs, under, tag in jobs:
            _, v, s = best_view(seen_by[tag], prev if tag[1] else None)
            prev = prev if under else v
            todo.append((P, new, dirs, v, s, tag))
        res = {r[0]: r[1:] for r in pool.imap_unordered(job, todo, chunksize=2)}
    hidden = [t for t, r in res.items() if r[2] < .02]
    if hidden:
        print('NEW PARTS NOT VISIBLE in any view, split these steps:', [(n, s + 1) for n, s in hidden[:20]])

    def cell(key, k, small=1.):
        kind, x, c = key
        P = [dict(p=x, c=c, R=np.eye(3), t=np.zeros(3))] if kind == 'part' else flatten(models, x, c=c)
        if kind == 'part' and np.ptp(np.array(bbox(x))[:, 2]) > 1.3 * np.ptp(np.array(bbox(x))[:, 0]):
            P[0]['R'] = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0.]])
        u, w, h = thumb(P, key)
        return f'<div class=p><img src="{u}" style="width:{w * small:.1f}mm;height:{h * small:.1f}mm"><b>{k}x</b>' + (f'<i>{html.escape(nice(x))}</i>' if kind == 'sub' else '') + '</div>'
    pages, toc = [], []
    for n in order:
        ns = sorted(s for m, s in meta if m == n)
        small = n != main_ and len(flatten(models, n)) < 40
        toc.append((nice(n), make[n], len(pages) + 3))
        head = f'<header><b>{html.escape(nice(n))}</b>' + (f'<span class=mult>Make {make[n]}</span>' if make[n] > 1 else '') + '</header>'
        cells = []
        for s in ns:
            im, ins, _ = res[(n, s)]
            box = ''.join(cell(k, v, .8 if small else 1) for k, v in sorted(meta[(n, s)].items()))
            cells.append(f'<section class="{"q" if small else "s"}"><div class=l><span class=n>{s + 1}</span><div class=box>{box}</div></div><div class=im><img src="{im}">' + (f'<figure class=ins><img src="{ins}"><figcaption>Other view</figcaption></figure>' if ins else '') + '</div></section>')
        per = 4 if small else 2
        for i in range(0, len(cells), per):
            pages.append(('sub' if small else '', head + f'<div class="{"quad" if small else "two"}">' + ''.join(cells[i:i + per]) + '</div>'))
    full = flatten(models, main_)
    bom = collections.Counter((q['p'], q['c']) for q in full)
    inbook = collections.Counter()
    for (n, s), it in meta.items():
        for (kind, x, c), k in it.items():
            if kind == 'part':
                inbook[x] += k * make[n]
    assert sum(inbook.values()) == sum(bom.values()), f'book uses {sum(inbook.values())} parts, model has {sum(bom.values())}'
    toc.append(('Parts list', 1, len(pages) + 3))
    cells = []
    for (p, c), k in sorted(bom.items(), key=lambda x: (x[0][1], x[0][0])):
        u, w, h = thumb([dict(p=p, c=c, R=np.eye(3), t=np.zeros(3))], ('part', p, c))
        cells.append(f'<div class=bm><div class=bi><img src="{u}" style="width:{w * .8:.1f}mm;height:{h * .8:.1f}mm"></div><b>{k}x</b> {p}<br>{colour(c)[0].replace("_", " ")}</div>')
    for i in range(0, len(cells), 40):
        pages.append(('', f'<header><b>Parts list</b><em>{len(full):,} pieces, LDraw part numbers and colour names</em></header><div class=bom>' + ''.join(cells[i:i + 40]) + '</div>'))
    from render_views import shot
    hero = uri(shot(full, (-40, 24), 1900), 90)
    L, H = boxes(full); size = (H.max(0) - L.min(0)) * .04
    cover = f'<div class=cv><h1>{html.escape(a.title)}</h1><h2>{html.escape(a.subtitle)}</h2><img src="{hero}"><p style="font-size:13pt">{len(full):,} pieces. {len(jobs)} steps. {size[0]:.1f} x {size[2]:.1f} x {size[1]:.1f} cm.</p></div>'
    how = f'''<header><b>Before you start</b></header><div class=how><div><h3>How to read the steps</h3><ul><li>New parts are in full colour with an orange outline. Parts already built are paler.</li><li>An orange arrow shows a part that goes on from the side or from below. Everything else presses straight down.</li><li>Pages with a yellow bar are small builds. Finish them first.</li></ul>
<p style="font-size:8.5pt;color:#444;margin-top:9mm">{html.escape(a.credit)} Unofficial fan instructions. LEGO is a trademark of the LEGO Group, which does not sponsor or endorse them.</p></div><div><h3>Contents</h3><table>''' + ''.join(f'<tr><td>{html.escape(t)}{f" (make {k})" if k > 1 else ""}</td><td>{p}</td></tr>' for t, k, p in toc) + '</table></div></div>'
    P = [('', cover), ('', how)] + pages
    doc = '<!doctype html><meta charset=utf-8><style>' + CSS + '</style>' + ''.join(f'<div class="pg {c}">{h}<span class=no>{i if i > 1 else ""}</span></div>' for i, (c, h) in enumerate(P, 1))
    page = os.path.splitext(a.out)[0] + '.html'
    open(page, 'w').write(doc)
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            exe = next((x for x in ('/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser') if os.path.exists(x)), None)
            b = pw.chromium.launch(executable_path=exe); g = b.new_page(); g.goto('file://' + os.path.abspath(page)); g.wait_for_timeout(800)
            over = g.evaluate("[...document.querySelectorAll('.l')].filter(e=>e.scrollHeight>e.parentElement.clientHeight+1).map(e=>e.closest('.pg').querySelector('.no').textContent)")
            if over:
                print('PARTS BOX TOO TALL on pages', over, '- use a smaller --per-step in plan_steps.py')
            g.pdf(path=a.out, width='297mm', height='210mm', print_background=True)
        print(a.out, len(P), 'pages', round(os.path.getsize(a.out) / 1e6, 1), 'MB')
    except Exception as e:
        print('No PDF made (', str(e)[:120], '). Print', page, 'from a browser.')


if __name__ == '__main__':
    main()
