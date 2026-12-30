#!/usr/bin/env python3
"""Parts list, price comparison, and flags for parts that cost far too much or are hard to get.

  python price.py model.mpd out_prefix                       # writes out_prefix_parts.csv to look prices up with
  python price.py model.mpd out_prefix --prices prices.csv   # compares sellers and flags outliers

prices.csv columns: part,colour,seller,price   optional: stock,sets,element
  one row per seller and part. Leave price empty if you looked and nobody sells it. colour is the LDraw code or name. sets = how many LEGO sets had it in that colour.
aliases.json (--aliases) maps LDraw names to shop names: {"2429": {"part": "1927", "count": 1}, "2430": {"count": 0}}
"""
import argparse, csv, json, statistics
from brick import *

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('file'); ap.add_argument('out'); ap.add_argument('--prices'); ap.add_argument('--aliases'); ap.add_argument('--skip', default='', help='parts not to buy, e.g. display track'); ap.add_argument('--postage', type=float, default=0, help='typical postage per extra seller')
a = ap.parse_args()
P = [q for q in load(a.file) if q['p'] not in a.skip.split(',')]
AL = json.load(open(a.aliases)) if a.aliases else {}
name = lambda c: colour(c)[0]
code = {v[0].lower(): k for k, v in colours().items()}
bom, hid = collections.Counter(), collections.Counter()
print('checking which parts can be seen from outside ...')
seen = seen_from_outside(P)
for q, n in zip(P, seen):
    s = AL.get(q['p'], {})
    k = (s.get('part', q['p']), q['c'])
    bom[k] += s.get('count', 1)
    hid[k] += (n == 0) * s.get('count', 1)
bom = {k: n for k, n in bom.items() if n > 0}
D = lambda p: title(p) if known(p + '.dat') else ''
order = sorted(bom, key=lambda k: (name(k[1]), k[0]))
if not a.prices:
    with open(a.out + '_parts.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['part', 'description', 'colour', 'colour_code', 'quantity', 'fully_hidden'])
        w.writerows([p, D(p), name(c), c, bom[(p, c)], hid[(p, c)]] for p, c in order)
    print(sum(bom.values()), 'pieces,', len(bom), 'lots,', sum(hid[k] for k in bom), 'pieces never visible (their colour is free to change) ->', a.out + '_parts.csv')
    sys.exit()
offers, info, anyc, looked = collections.defaultdict(dict), {}, collections.defaultdict(dict), set()
for r in csv.DictReader(open(a.prices)):
    c = int(r['colour']) if r['colour'].isdigit() else code.get(r['colour'].lower().replace(' ', '_'), -1)
    k = (r['part'], c)
    looked.add(k)
    if r.get('price'):
        x = (float(r['price']), int(r['stock']) if (r.get('stock') or '').isdigit() else None)
        offers[k][r['seller']] = x
        anyc[r['part']].setdefault(c, []).append(x[0])
    if (r.get('sets') or '').isdigit():
        info[k] = int(r['sets'])
sellers = sorted({s for o in offers.values() for s in o})
small = [min(v[0] for v in offers[k].values()) for k in bom if offers.get(k)]
mid = statistics.median(small) if small else 0
rows, flags, tot, miss = [], [], collections.Counter(), collections.Counter()
best = blank = 0
for k in order:
    p, c = k; n = bom[k]; o = offers.get(k, {}); lo = min((v[0] for v in o.values()), default=None)
    for s in sellers:
        if s in o and (o[s][1] is None or o[s][1] >= n):
            tot[s] += o[s][0] * n
        else:
            miss[s] += n
    if lo is not None:
        best += lo * n
    why, other = [], {x: min(v) for x, v in anyc[p].items() if x != c}
    if lo is None:
        if k in looked:
            why.append('no seller found')
        else:
            blank += 1
    else:
        if other and lo > 3 * statistics.median(other.values()) and lo > .1:
            why.append(f'{lo / statistics.median(other.values()):.0f} times its usual price in other colours')
        if lo > max(1, 12 * mid):
            why.append(f'dear at {lo:.2f} each')
    if k in info and info[k] < 4:
        why.append(f'only in {info[k]} sets in this colour')
    if o and all(v[1] is not None and v[1] < n for v in o.values()):
        why.append('no single seller has enough')
    tip = ''
    if why and hid[k] and other:
        x = min(other, key=other.get); tip = f'{hid[k]} of {n} are hidden: use {name(x)} at {other[x]:.2f}'
    elif why:
        tip = 'visible: try a two-part swap (see references/parts-and-prices.md) or ask the user'
    if why:
        flags.append(((lo or 0) * n, k, n, lo, '; '.join(why), tip))
    rows.append([p, D(p), name(c), n, hid[k]] + [o[s][0] if s in o else '' for s in sellers] + [lo if lo is not None else '', round(lo * n, 2) if lo is not None else '', '; '.join(why), tip])
with open(a.out + '_prices.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['part', 'description', 'colour', 'quantity', 'hidden'] + sellers + ['cheapest', 'cheapest x quantity', 'flag', 'suggestion']); w.writerows(rows)
print(f'{sum(bom.values())} pieces, {len(bom)} lots')
for s in sellers:
    print(f'  {s}: {tot[s]:.2f}' + (f', but {miss[s]} pieces missing there' if miss[s] else ''))
print(f'  cheapest seller for each lot: {best:.2f}' + (f' plus about {a.postage * (len(sellers) - 1):.2f} extra postage' if a.postage else ' before postage'))
top = sorted((r for r in rows if r[-3] != ''), key=lambda r: -r[-3])[:8]
print('Biggest lots (' + f'{100 * sum(r[-3] for r in top) / max(best, .01):.0f}% of the total):', ', '.join(f'{r[3]}x {r[0]} {r[2]} {r[-3]:.2f}' for r in top))
if blank:
    print(f'{blank} lots have no row in the price file yet, so every total above is too low')
print(f'\nFLAGGED {len(flags)} lots:')
for t, k, n, lo, why, tip in sorted(flags, reverse=True)[:25]:
    print(f"  {n}x {k[0]} {D(k[0])} in {name(k[1])}: {why}." + (f' {tip}.' if tip else ''))
