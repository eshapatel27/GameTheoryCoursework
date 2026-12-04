"""The endgame G_E (Section 2.1): draw pile gone, no face-up or face-down cards,
both hands known. Solved exactly by retrograde analysis (Section 5.1).

A state is (mover_hand, other_hand, pile, mode, r0), always written from the
point of view of the player to move.
"""
import random
from collections import Counter, deque
from .rules import ANY, legal, restriction_after, canon, deck


def start_state(hand_a, hand_b):
    """A to move, empty pile."""
    return (canon(hand_a), canon(hand_b), (), ANY, 0)


def random_deal(n, rng):
    """Each player gets n random cards from the 54-card deck."""
    cards = rng.sample(deck(), 2 * n)
    return start_state(cards[:n], cards[n:])


def moves(state):
    """Yield (move, kind, next_state).
    move = (card, copies) or ('pickup',)
    kind = 'win'  (mover has emptied their hand; next_state is None)
         | 'same' (same player moves again: an 8 or a 10)
         | 'swap' (the other player moves next)
    """
    me, op, pile, mode, r0 = state
    cnt = Counter(me)
    playable = [c for c in cnt if legal(c, mode, r0)]
    if not playable:                                    # must pick up the pile
        yield ('pickup',), 'swap', (op, canon(me + pile), (), ANY, 0)
        return
    for c in playable:
        for k in range(1, cnt[c] + 1):                  # play k copies of c
            rest = list(me)
            for _ in range(k):
                rest.remove(c)
            rest = tuple(rest)
            if not rest:
                yield (c, k), 'win', None
            elif c == 10:                               # burn: pile removed, play again
                yield (c, k), 'same', (rest, op, (), ANY, 0)
            else:
                m, r = restriction_after(c, mode, r0)
                new_pile = canon(pile + (c,) * k)
                if c == 8:                              # skip: play again
                    yield (c, k), 'same', (rest, op, new_pile, m, r)
                else:
                    yield (c, k), 'swap', (op, rest, new_pile, m, r)


def solve(start):
    """Retrograde analysis. Returns (label, succ):
    label[s] in {'W', 'L', 'D'} for the player to move in s,
    succ[s]  = list of (move, kind, next_state)."""
    # 1. List every state reachable from the deal.
    succ, pred = {}, {}
    queue, seen = deque([start]), {start}
    while queue:
        s = queue.popleft()
        succ[s] = list(moves(s))
        for _, kind, t in succ[s]:
            if t is not None:
                pred.setdefault(t, []).append((s, kind))
                if t not in seen:
                    seen.add(t)
                    queue.append(t)
    # 2. Label backwards from the immediate wins.
    label = {}
    unresolved = {s: len(v) for s, v in succ.items()}   # moves not yet known to lose
    work = deque()
    for s, v in succ.items():
        if any(kind == 'win' for _, kind, _ in v):
            label[s] = 'W'
            work.append(s)
    while work:
        t = work.popleft()
        for s, kind in pred.get(t, []):
            if s in label:
                continue
            # value of this move for the player to move in s
            v = label[t] if kind == 'same' else {'W': 'L', 'L': 'W'}[label[t]]
            if v == 'W':                     # some move wins -> W
                label[s] = 'W'
                work.append(s)
            else:                            # this move loses; if all do -> L
                unresolved[s] -= 1
                if unresolved[s] == 0:
                    label[s] = 'L'
                    work.append(s)
    # 3. Everything unlabelled is a draw (play cycles forever).
    for s in succ:
        label.setdefault(s, 'D')
    return label, succ


def after(label, kind, t):
    """Label of the position reached, from the point of view of the player who just moved."""
    if kind == 'win':
        return 'W'
    if kind == 'same':
        return label[t]
    return {'W': 'L', 'L': 'W', 'D': 'D'}[label[t]]


# ---------- Measure (i): blunder rate ----------

def blunder_counts(label, succ, strategies):
    """For one solved deal: number of won states with a genuine choice, and the
    (expected) number of blunders of each strategy over those states."""
    n_won, blunders = 0, {name: 0.0 for name in strategies}
    for s, lab in label.items():
        if lab != 'W' or len(succ[s]) < 2:
            continue
        n_won += 1
        result = {mv: after(label, k, t) for mv, k, t in succ[s]}
        for name, f in strategies.items():
            options = f(s)        # a random strategy returns all its equally likely moves
            blunders[name] += sum(result[m] != 'W' for m in options) / len(options)
    return n_won, blunders


def blunder_rates(n, deals, strategies, seed=5, boot=400):
    """Blunder rate of each strategy over `deals` random deals of n cards each,
    with a 95% bootstrap interval obtained by resampling deals."""
    rng = random.Random(seed)
    rows = []
    for _ in range(deals):
        label, succ = solve(random_deal(n, rng))
        rows.append(blunder_counts(label, succ, strategies))
    total = sum(w for w, _ in rows)
    out = {}
    for name in strategies:
        est = sum(b[name] for _, b in rows) / total
        sims = []
        for _ in range(boot):
            sample = [rows[rng.randrange(deals)] for _ in range(deals)]
            w = sum(x for x, _ in sample)
            sims.append(sum(b[name] for _, b in sample) / w)
        sims.sort()
        out[name] = (est, sims[int(0.025 * boot)], sims[int(0.975 * boot) - 1])
    return total, out


# ---------- Playing games ----------

RANK = {'W': 2, 'D': 1, 'L': 0}


def optimal_move(label, s):
    """A move with the best label for the player to move (first such in move order)."""
    best = None
    for m, k, t in moves(s):
        v = after(label, k, t)
        if best is None or RANK[v] > RANK[best[0]]:
            best = (v, m)
    return best[1]


def play(start, strat_a, strat_b, rng, label=None, cap=400):
    """Play one game from `start` (player A to move). A strategy is a function
    state -> list of equally likely moves, or the string 'optimal'.
    Returns +1 if A wins, -1 if B wins, 0 if the turn cap is reached."""
    s, mover = start, 0
    for _ in range(cap):
        f = (strat_a, strat_b)[mover]
        if f == 'optimal':
            m = optimal_move(label, s)
        else:
            options = f(s)
            m = rng.choice(options) if len(options) > 1 else options[0]
        kind, t = next((k, t) for mv, k, t in moves(s) if mv == m)
        if kind == 'win':
            return 1 if mover == 0 else -1
        s = t
        if kind == 'swap':
            mover = 1 - mover
    return 0


# ---------- Measure (ii): win rate against optimal play ----------

def win_rate_vs_optimal(n, deals, strategies, seed=21):
    """Keep only deals that are W for player A, then play each strategy (as A)
    against an optimal B. Returns the fraction of games each strategy wins."""
    rng = random.Random(seed)
    wins = {name: 0 for name in strategies}
    kept = 0
    while kept < deals:
        start = random_deal(n, rng)
        label, _ = solve(start)
        if label[start] != 'W':
            continue
        kept += 1
        for name, f in strategies.items():
            wins[name] += play(start, f, 'optimal', rng, label) == 1
    return {name: w / deals for name, w in wins.items()}


# ---------- Head-to-head tournament (Section 5.3) ----------

def tournament(n, deals, strategies, seed=7):
    """Every pair plays every deal from all four seatings (each player holds each
    hand, moving first and second). Returns the payoff matrix to the row player."""
    rng = random.Random(seed)
    starts = [random_deal(n, rng) for _ in range(deals)]
    names = list(strategies)
    M = {}
    for x in names:
        for y in names:
            total = 0
            for s in starts:
                swapped = (s[1], s[0]) + s[2:]
                fx, fy = strategies[x], strategies[y]
                total += play(s, fx, fy, rng) + play(swapped, fx, fy, rng)
                total -= play(s, fy, fx, rng) + play(swapped, fy, fx, rng)
            M[x, y] = total / (4 * deals)
    return names, M
