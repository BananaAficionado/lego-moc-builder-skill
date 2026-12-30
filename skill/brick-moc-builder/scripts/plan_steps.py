#!/usr/bin/env python3
"""Work out a real build order by taking the model apart, then write it back with steps.

  python plan_steps.py model.mpd stepped.mpd [--per-step 8] [--joins joins.json]

Every submodel in the file becomes its own small build, so split the model into submodels first.
A part may only leave along the direction its studs allow and only if its path is clear, so the
reverse of that order can always be built by hand. Anything that can't leave is reported as stuck.
Writes stepped.mpd and stepped.steps.json (used by make_instructions.py and make_animation.py).
"""
import argparse, collections, json
from brick import *

DIRS = [np.array(d, float) for d in ((0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0))]


class Pull:
    def __init__(s, P, joins=()):
        s.P = P
        s.L, s.H = boxes(P)
        s.C, clash = studs_in(P, s.L, s.H)
        s.S = [samples(q['p']) @ q['R'].T + q['t'] for q in P]
        s.free = [special(q['p']) for q in P]
        s.by = collections.defaultdict(list)
        s.nb = collections.defaultdict(set)
        for i, j, d in s.C + clash:
            s.by[i].append((j, -d)); s.by[j].append((i, d))
        for i, j in [c[:2] for c in s.C + clash] + touching(P, s.L, s.H) + [tuple(x) for x in joins]:
            s.nb[i].add(j); s.nb[j].add(i)

    def dirs(s, G, rest):
        v = [d for i in G for j, d in s.by[i] if j in rest]
        if not v:
            return DIRS
        return [v[0]] if all(v[0] @ x > .99 for x in v) else []

    def clear(s, G, rest, d, dist=140):
        P, L, H = s.P, s.L, s.H
        rest = np.array([r for r in rest if not s.free[r]], int)
        for g in G:
            if s.free[g] or not len(rest):
                continue
            lo, hi = np.minimum(L[g], L[g] + d * dist), np.maximum(H[g], H[g] + d * dist)
            near = rest[((lo + .7 < H[rest]) & (L[rest] + .7 < hi)).all(1)]
            for k in range(4, dist + 1, 6):
                for r in near[((L[g] + d * k + .7 < H[near]) & (L[near] + .7 < H[g] + d * k)).all(1)]:
                    if inside(P[r]['p'], (s.S[g] + d * k - P[r]['t']) @ P[r]['R'], 1.2).any() or \
                       inside(P[g]['p'], (s.S[r] - d * k - P[g]['t']) @ P[g]['R'], 1.2).any():
                        return False
        return True

    def way_out(s, G, rest):
        return next((d for d in s.dirs(G, rest) if s.clear(G, rest, d)), None)


def cut_points(nb, left):
    """groups whose removal splits the rest (articulation points, found without recursion)"""
    num, low, cut = {}, {}, set()
    for root in left:
        if root in num:
            continue
        num[root] = low[root] = len(num)
        st, kids = [(root, None, iter(nb[root] & left))], 0
        while st:
            v, par, it = st[-1]
            for w in it:
                if w == par:
                    continue
                if w in num:
                    low[v] = min(low[v], num[w])
                else:
                    num[w] = low[w] = len(num)
                    st.append((w, v, iter(nb[w] & left)))
                    break
            else:
                st.pop()
                if par is not None:
                    low[par] = min(low[par], low[v])
                    if par == root:
                        kids += 1
                    elif low[v] >= num[par]:
                        cut.add(par)
        if kids > 1:
            cut.add(root)
    return cut


def order(pull, groups):
    """groups: lists of part indices that move as one. Returns [(group, direction)] in build order, and stuck groups."""
    own = {i: g for g, ids in enumerate(groups) for i in ids}
    nb = [{own[j] for i in ids for j in pull.nb[i]} - {g} for g, ids in enumerate(groups)]
    rank = [(-pull.H[ids][:, 1].max(), -pull.L[ids][:, 1].min(), -abs(pull.L[ids][:, 2].min() + pull.H[ids][:, 2].max())) for ids in groups]
    left, out = set(range(len(groups))), []
    kind = [(pull.P[ids[0]]['p'], pull.P[ids[0]]['c']) if len(ids) == 1 else ids[0] for ids in groups]
    base = [-pull.H[ids][:, 1].max() for ids in groups]
    # Start from the biggest flat piece near the bottom, as a printed book would, not from a foot under it.
    floor = pull.H[:, 1].max()
    area = [float(np.prod((pull.H[ids].max(0) - pull.L[ids].min(0))[[0, 2]])) for ids in groups]
    low = [g for g in left if pull.H[groups[g]][:, 1].max() > floor - 40] or list(left)
    anchor = max(low, key=lambda g: area[g])
    last = None
    while left:
        # Last on, first off: highest first. Leave a part until last if taking it out would split what
        # remains in two, because in the instructions that is a part floating in the air.
        lone = cut_points(nb, left)
        hit, top = None, None
        for g in sorted(left, key=lambda g: (g != anchor, g not in lone, rank[g]), reverse=True):
            if hit and (g in lone or g == anchor or base[g] < top - 9):
                break
            d = pull.way_out(groups[g], {i for h in left if h != g for i in groups[h]})
            if d is None:
                continue
            if hit is None:
                hit, top = (g, d), base[g]
            # within one plate of the highest, prefer more of the same so steps come out in tidy batches
            if last and np.abs(d) @ np.abs(last[1]) > .99 and (kind[g] == kind[last[0]] or np.abs(hit[1]) @ np.abs(last[1]) < .99):
                hit = (g, d)
                if kind[g] == kind[last[0]]:
                    break
        if hit is None:
            break
        left.discard(hit[0]); out.append(hit); last = hit
    return out[::-1], sorted(left)


def steps(pull, groups, seq, is_sub, per):
    """batch the order into steps a person can follow"""
    out, cur, ids = [], [], set()
    for g, d in seq:
        dirn = tuple(np.abs(d).round())
        rests = any(pull.nb[i] & ids for i in groups[g])           # stands on something placed in this same step
        turn = cur and tuple(np.abs(cur[-1][1]).round()) != dirn
        new_kind = cur and (is_sub[g] or is_sub[cur[-1][0]] or (turn and (rests or len(cur) >= 4)))
        lots = len({(pull.P[groups[h][0]]['p'], pull.P[groups[h][0]]['c']) for h, _ in cur} | {(pull.P[groups[g][0]]['p'], pull.P[groups[g][0]]['c'])})
        if cur and (new_kind or len(cur) >= per or lots > 6 or (rests and len(cur) >= max(2, per // 2))):
            out.append(cur); cur, ids = [], set()
        cur.append((g, d)); ids |= set(groups[g])
    return out + ([cur] if cur else [])


def plan(models, name, per=8, joins=()):
    P, groups, is_sub = [], [], []
    for it in models[name]:
        got = [it] if it['kind'] == 'part' else flatten(models, it['name'], it['R'], it['t'], it['c'])
        groups.append(list(range(len(P), len(P) + len(got)))); is_sub.append(it['kind'] == 'sub')
        P += [dict(p=q['p'], c=q['c'], R=q['R'], t=q['t']) for q in got]
    pull = Pull(P, joins)
    seq, stuck = order(pull, groups)
    st = steps(pull, groups, seq + [(g, DIRS[0]) for g in stuck], is_sub, per)
    return dict(steps=[[dict(item=g, dir=[float(v) for v in d]) for g, d in s] for s in st], stuck=stuck)


def write(models, main, plans, path):
    out = []
    def emit(n):
        out.extend(['0 FILE ' + n, '0 ' + os.path.splitext(n)[0], '0 Name: ' + n])
        for s in plans[n]['steps']:
            for x in s:
                it = models[n][x['item']]
                out.append(line(it['c'], it['t'], it['R'], it['name'] if it['kind'] == 'sub' else it['p'] + '.dat'))
            out.append('0 STEP')
        out.append('0 NOFILE')
    for n in [main] + [n for n in models if n != main]:
        emit(n)
    for n, l in EMBED.items():
        out.extend(['0 FILE ' + n] + l + ['0 NOFILE'])
    open(path, 'w', newline='').write('\r\n'.join(out) + '\r\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file'); ap.add_argument('out'); ap.add_argument('--per-step', type=int, default=8); ap.add_argument('--joins')
    a = ap.parse_args()
    main, models = read(a.file)
    J = json.load(open(a.joins)) if a.joins else ()
    plans = {n: plan(models, n, a.per_step, J if len(models) == 1 else ()) for n in models if models[n]}
    write(models, main, plans, a.out)
    # item numbers in steps.json refer to the reordered file
    done = {n: [[dict(dir=x['dir']) for x in s] for s in p['steps']] for n, p in plans.items()}
    json.dump(dict(main=main, models=done), open(os.path.splitext(a.out)[0] + '.steps.json', 'w'))
    before, after = load(a.file), load(a.out)
    key = lambda q: (q['p'], q['c'], *(np.round(q['t'], 1) + 0.))
    assert sorted(map(key, before)) == sorted(map(key, after)), 'parts were lost or moved while writing'
    print(f"{len(after)} parts, {sum(len(p['steps']) for p in plans.values())} steps in {len(plans)} builds")
    for n, p in plans.items():
        if p['stuck']:
            print(f"STUCK in {n}: no way to fit", [models[n][g].get('p') or models[n][g]['name'] for g in p['stuck'][:10]], '- change the design or make these a submodel')
