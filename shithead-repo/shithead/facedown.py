"""Endgames with face-down cards (Section 5.4).

Draw pile gone; each player has a hand, face-up cards and face-down cards, played in
that order (Section 1.1). Hands and face-up cards are known to both players. The
face-down cards are unknown to everyone, so each flip is a chance node: a uniform draw
from the multiset U of all unseen cards (Section 2.4). Values are win probabilities
(as expected payoffs in [-1, 1]), computed by value iteration.

A state is (my_hand, my_up, my_down_count, op_hand, op_up, op_down_count, U, pile, mode, r0),
written from the point of view of the player to move.
"""
import random
from collections import Counter, deque
from .rules import WILD, R, ANY, legal, restriction_after, canon, deck


def random_deal(h, u, d, rng):
    cs = rng.sample(deck(), 2 * (h + u + d))
    a, b = cs[:h + u + d], cs[h + u + d:]
    unseen = canon(a[h + u:] + b[h + u:])
    return (canon(a[:h]), canon(a[h:h + u]), d, canon(b[:h]), canon(b[h:h + u]), d, unseen, (), ANY, 0)


def _place(c, k, pile, mode, r0):
    """Put k copies of c on the pile. Returns (same_player_again, pile, mode, r0)."""
    if c == 10:
        return True, (), ANY, 0
    m, r = restriction_after(c, mode, r0)
    return c == 8, canon(pile + (c,) * k), m, r


def options(s):
    """('choice', [(move, outcome)]) at a decision, or ('chance', [(prob, outcome)]) at a flip.
    outcome = ('win',) | ('same', next_state) | ('swap', next_state)."""
    mh, mu, md, oh, ou, od, U, pile, mode, r0 = s
    if mh or mu:
        from_hand = bool(mh)
        src = mh if from_hand else mu
        cnt = Counter(src)
        ok = [c for c in cnt if legal(c, mode, r0)]
        if not ok:
            return 'choice', [(('pickup',), ('swap', (oh, ou, od, canon(mh + pile), mu, md, U, (), ANY, 0)))]
        out = []
        for c in ok:
            for k in range(1, cnt[c] + 1):
                rest = list(src)
                for _ in range(k):
                    rest.remove(c)
                rest = tuple(rest)
                nh, nu = (rest, mu) if from_hand else (mh, rest)
                if not nh and not nu and md == 0:
                    out.append(((c, k), ('win',)))
                    continue
                again, p, m, r = _place(c, k, pile, mode, r0)
                if again:
                    out.append(((c, k), ('same', (nh, nu, md, oh, ou, od, U, p, m, r))))
                else:
                    out.append(((c, k), ('swap', (oh, ou, od, nh, nu, md, U, p, m, r))))
        return 'choice', out
    # flip a face-down card
    cnt = Counter(U)
    out = []
    for c, mult in cnt.items():
        pr = mult / len(U)
        rest = list(U); rest.remove(c); rest = tuple(rest)
        if legal(c, mode, r0):
            if md == 1:
                out.append((pr, ('win',)))
                continue
            again, p, m, r = _place(c, 1, pile, mode, r0)
            nxt = ((), (), md - 1, oh, ou, od, rest, p, m, r)
            out.append((pr, ('same', nxt) if again else ('swap', (oh, ou, od, (), (), md - 1, rest, p, m, r))))
        else:   # illegal: pick up the pile together with the revealed card
            out.append((pr, ('swap', (oh, ou, od, canon(pile + (c,)), (), md - 1, rest, (), ANY, 0))))
    return 'chance', out


def value_of(V, outcome):
    """Value of an outcome for the player who has just moved."""
    if outcome[0] == 'win':
        return 1.0
    return V[outcome[1]] if outcome[0] == 'same' else -V[outcome[1]]


def solve(start, tol=1e-9, max_iter=400):
    """Value iteration: max at decisions, expectation at flips. Returns (V, opts),
    V[s] = expected payoff to the player to move (win probability = (1 + V) / 2)."""
    opts, queue, seen = {}, deque([start]), {start}
    while queue:
        s = queue.popleft()
        opts[s] = options(s)
        for _, o in opts[s][1]:
            if o[0] != 'win' and o[1] not in seen:
                seen.add(o[1]); queue.append(o[1])
    V = {s: 0.0 for s in opts}
    for _ in range(max_iter):
        delta = 0.0
        for s, (kind, lst) in opts.items():
            if kind == 'choice':
                v = max(value_of(V, o) for _, o in lst)
            else:
                v = sum(p * value_of(V, o) for p, o in lst)
            delta = max(delta, abs(v - V[s])); V[s] = v
        if delta < tol:
            break
    return V, opts


# ---------- strategies (same rules as strategies.py, applied to hand then face-up cards) ----------

def _src(s):
    return s[0] if s[0] else s[1]


def _ordinary_legal(s):
    cnt = Counter(_src(s))
    return sorted(c for c in cnt if c not in WILD and legal(c, s[8], s[9])), cnt


def L(s, high=False):
    ords, cnt = _ordinary_legal(s)
    if ords:
        c = ords[-1] if high else ords[0]
        return [(c, cnt[c])]
    for c in (2, 10, 0):
        if c in cnt:
            return [(c, 1)]
    return [('pickup',)]


def H(s):
    return L(s, high=True)


def _special_fallback(s, cnt):
    for c in (7, 8, 2, 10, 0):
        if c in cnt and legal(c, s[8], s[9]):
            return [(c, 1)]
    return [('pickup',)]


def P(s):
    cnt = Counter(_src(s))
    rs = sorted(c for c in cnt if c in R and legal(c, s[8], s[9]))
    return [(c, cnt[c]) for c in rs] if rs else _special_fallback(s, cnt)


def LP(s):
    cnt = Counter(_src(s))
    rs = sorted(c for c in cnt if c in R and legal(c, s[8], s[9]))
    return [(rs[0], cnt[rs[0]])] if rs else _special_fallback(s, cnt)


def L_plus(s):
    src = _src(s)
    cnt = Counter(src)
    mode, r0 = s[8], s[9]
    # Finish: only when these are all my remaining cards (no face-down cards left).
    if s[2] == 0 and len(s[0]) + len(s[1]) == len(src) and len(cnt) == 2:
        if 10 in cnt:
            return [(10, cnt[10])]
        if 8 in cnt and legal(8, mode, r0):
            other = (set(cnt) - {8}).pop()
            if other in WILD or other >= 8:
                return [(8, cnt[8])]
    # Block: only when all the opponent's remaining cards are known.
    opp = s[3] if s[3] else s[4]
    if s[5] == 0 and len(opp) == len(s[3]) + len(s[4]) and len(set(opp)) == 1 and opp[0] not in WILD:
        x = opp[0]
        ords, _ = _ordinary_legal(s)
        blocking = [c for c in ords if (c > x and c != 7) or (c == 7 and x > 7)]
        if blocking:
            return [(blocking[0], cnt[blocking[0]])]
    return L(s)


ALL = {'L': L, 'H': H, 'P': P, 'LP': LP, 'L+': L_plus}


# ---------- experiments ----------

def move_quality(h, u, d, deals, strategies=ALL, seed=2):
    """Over all decisions with a genuine choice: the share of non-optimal moves and
    the mean win probability given up per decision."""
    rng = random.Random(seed)
    lost = {k: 0.0 for k in strategies}; wrong = {k: 0.0 for k in strategies}; N = 0
    for _ in range(deals):
        V, opts = solve(random_deal(h, u, d, rng))
        for s, (kind, lst) in opts.items():
            if kind != 'choice' or len(lst) < 2:
                continue
            N += 1
            val = {mv: value_of(V, o) for mv, o in lst}
            best = max(val.values())
            for k, f in strategies.items():
                gaps = [(best - val[m]) / 2 for m in f(s)]
                lost[k] += sum(gaps) / len(gaps)
                wrong[k] += sum(g > 1e-6 for g in gaps) / len(gaps)
    return N, {k: wrong[k] / N for k in strategies}, {k: lost[k] / N for k in strategies}


def play(start, fa, fb, rng, V=None, cap=400):
    """One game; +1 if the first player wins, -1 if the second, 0 at the cap.
    A strategy is a function or 'optimal'."""
    s, mover = start, 0
    for _ in range(cap):
        kind, lst = options(s)
        if kind == 'chance':
            x, acc = rng.random(), 0.0
            for p, o in lst:
                acc += p
                if x <= acc:
                    break
        else:
            f = (fa, fb)[mover]
            if f == 'optimal':
                o = max(lst, key=lambda mo: value_of(V, mo[1]))[1]
            else:
                ms = f(s)
                m = rng.choice(ms)
                o = next(o for mv, o in lst if mv == m)
        if o[0] == 'win':
            return 1 if mover == 0 else -1
        s = o[1]
        if o[0] == 'swap':
            mover = 1 - mover
    return 0


def win_prob_vs_optimal(h, u, d, deals, strategies=ALL, seed=5, playouts=20):
    """Win probability of the first player: under optimal play (exact), and when the
    first player uses each strategy against an optimal opponent (simulated)."""
    rng = random.Random(seed)
    opt, res = 0.0, {k: 0.0 for k in strategies}
    for _ in range(deals):
        start = random_deal(h, u, d, rng)
        V, _ = solve(start)
        opt += (1 + V[start]) / 2
        for k, f in strategies.items():
            res[k] += sum(play(start, f, 'optimal', rng, V) == 1 for _ in range(playouts)) / playouts
    return opt / deals, {k: v / deals for k, v in res.items()}


def tournament(h, u, d, deals, strategies=ALL, seed=4):
    """Head-to-head, every deal from all four seatings. No solving needed."""
    rng = random.Random(seed)
    starts = [random_deal(h, u, d, rng) for _ in range(deals)]
    names = list(strategies); M = {}
    for x in names:
        for y in names:
            t = 0
            for s in starts:
                sw = (s[3], s[4], s[5], s[0], s[1], s[2]) + s[6:]
                fx, fy = strategies[x], strategies[y]
                t += play(s, fx, fy, rng) + play(sw, fx, fy, rng)
                t -= play(s, fy, fx, rng) + play(sw, fy, fx, rng)
            M[x, y] = t / (4 * deals)
    return names, M
