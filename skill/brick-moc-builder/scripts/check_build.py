#!/usr/bin/env python3
"""Can this be built, and will it hold? Reports overlaps, blocked studs, loose parts, weak mounts and gaps.

  python check_build.py model.mpd [--gaps] [--joins joins.json] [--json out.json]

joins.json: pairs of part line numbers (from this report) that you have confirmed join without studs.
"""
import argparse, collections, json
import numpy as np
from brick import *


def groups(n, adj):
    seen, out = set(), []
    for i in range(n):
        if i not in seen:
            st, c = [i], []
            seen.add(i)
            while st:
                k = st.pop(); c.append(k)
                for j in adj[k]:
                    if j not in seen:
                        seen.add(j); st.append(j)
            out.append(c)
    return sorted(out, key=len, reverse=True)


def side(adj, a, b):
    """parts still attached to a when the join a-b is let go (None if a second route holds it)"""
    seen, st = {a}, [a]
    while st:
        k = st.pop()
        for j in adj[k]:
            if (k, j) in ((a, b), (b, a)) or j in seen:
                continue
            if j == b:
                return None
            seen.add(j); st.append(j)
    return seen


def collisions(P, L, H):
    out, sp = [], [special(q['p']) for q in P]
    for i, A in enumerate(P):
        for j in np.where(((L[i] + .8 < H) & (L + .8 < H[i])).all(1))[0]:
            if j <= i:
                continue
            B = P[j]
            a = inside(B['p'], (samples(A['p']) @ A['R'].T + A['t'] - B['t']) @ B['R']).sum()
            b = inside(A['p'], (samples(B['p']) @ B['R'].T + B['t'] - A['t']) @ A['R']).sum()
            if a + b:
                depth = float((np.minimum(H[i], H[j]) - np.maximum(L[i], L[j])).min())
                out.append((i, int(j), int(a + b), round(depth * .4, 1), sp[i] or sp[j]))
    return out


def gaps(P, L, H, joined, lo=.6, hi=5):
    """slots between flat faces that nearly meet. Only looks at parts square to the grid."""
    sq = [np.abs(np.abs(q['R']).max(0) - 1).max() < .01 for q in P]
    out = []
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            if not (sq[i] and sq[j]) or (i, j) in joined:
                continue
            d = np.maximum(L[i] - H[j], L[j] - H[i])
            ax = int(np.argmax(d))
            if lo < d[ax] < hi and all(-d[k] > 7 for k in range(3) if k != ax):
                out.append((i, j, 'xyz'[ax], round(float(d[ax]) * .4, 1)))
    return out


def report(P, want_gaps=False, joins=()):
    L, H = boxes(P)
    C, clash = studs_in(P, L, H)
    pair = collections.Counter(tuple(sorted(c[:2])) for c in C)
    spec = {tuple(sorted(x)) for x in touching(P, L, H)} - set(pair)
    ok = {tuple(sorted(x)) for x in joins}
    adj = collections.defaultdict(set)
    for a, b in list(pair) + list(spec) + list(ok):
        adj[a].add(b); adj[b].add(a)
    comp = groups(len(P), adj)
    weak = []
    for (a, b), n in pair.items():
        if n > 1:
            continue
        s, t = side(adj, a, b), None
        if s is None:
            continue
        s = s if len(s) <= len(comp[0]) / 2 else side(adj, b, a)
        if s is None:
            continue
        ids = list(s)
        size = (H[ids].max(0) - L[ids].min(0)) / 20
        reach = float(max(size[0], size[2]))
        if len(ids) > 1 or reach > 1.6:             # a 1x1 tile on one stud is normal
            weak.append(dict(join=(a, b), parts=len(ids), studs_long=round(reach, 1), ids=ids[:12]))
    weak.sort(key=lambda w: -(w['parts'] + 3 * w['studs_long']))
    col = [c for c in collisions(P, L, H) if tuple(sorted(c[:2])) not in ok]
    return dict(parts=len(P), size_cm=[round(float(v) * .04, 1) for v in (H.max(0) - L.min(0))[[0, 2, 1]]],
                overlaps=[c for c in col if not c[4]], overlaps_to_look_at=[c for c in col if c[4]],
                blocked_studs=[(a, b) for a, b, _ in clash if tuple(sorted((a, b))) not in ok],
                loose=comp[1:], one_stud=weak, unproven_joins=sorted(spec - ok),
                gaps=gaps(P, L, H, set(pair)) if want_gaps else [])


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file'); ap.add_argument('--gaps', action='store_true'); ap.add_argument('--joins'); ap.add_argument('--json'); ap.add_argument('--show', type=int, default=12)
    a = ap.parse_args()
    P = load(a.file)
    r = report(P, a.gaps, json.load(open(a.joins)) if a.joins else ())
    nm = lambda i: f"#{i} {P[i]['p']} {title(P[i]['p'])} ({colour(P[i]['c'])[0]}) at {[int(round(v)) for v in P[i]['t']]}"
    print(f"{r['parts']} parts, {' x '.join(map(str, r['size_cm']))} cm (length x width x height)")

    def sec(t, rows, f):
        print(f'\n{t}: {len(rows)}')
        for x in rows[:a.show]:
            print('  ' + f(x))
        if len(rows) > a.show:
            print(f'  ... {len(rows) - a.show} more')
    sec('OVERLAPS, must be 0', r['overlaps'], lambda c: f'{nm(c[0])}  <>  {nm(c[1])}  about {c[3]} mm')
    sec('Overlaps involving a clip, pin, hinge or wheel, look at each', r['overlaps_to_look_at'], lambda c: f'{nm(c[0])}  <>  {nm(c[1])}')
    sec('STUDS HITTING A SIDE WALL, fine only if there is a hole there', r['blocked_studs'], lambda c: f'{nm(c[0])}  ->  {nm(c[1])}')
    sec('LOOSE GROUPS, must be 0', r['loose'], lambda c: f'{len(c)} parts: ' + '; '.join(nm(i) for i in c[:3]))
    sec('HELD BY ONE STUD, worst first', r['one_stud'], lambda w: f"{w['parts']} parts, {w['studs_long']} studs long, hang on {nm(w['join'][0])} / {nm(w['join'][1])}")
    print(f"\nJoins assumed from contact only (clip, pin, hinge): {len(r['unproven_joins'])}. Confirm by eye, they are NOT proven.")
    if a.gaps:
        sec('SLOTS between flat faces, 0.2 to 2 mm', sorted(r['gaps'], key=lambda g: -g[3]), lambda g: f'{g[3]} mm along {g[2]}: {nm(g[0])} | {nm(g[1])}')
    if a.json:
        json.dump(r, open(a.json, 'w'), default=lambda o: o.tolist() if hasattr(o, 'tolist') else list(o))
