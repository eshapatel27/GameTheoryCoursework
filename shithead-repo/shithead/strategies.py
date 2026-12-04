"""The strategies of Sections 3 and 5, for the endgame G_E.

Each strategy maps a state (mover_hand, other_hand, pile, mode, r0) to a list of
moves (card, copies); a deterministic strategy returns one move, the random
strategy P returns all its equally likely moves. Picking up is forced when no
card is legal.
"""
from collections import Counter
from .rules import WILD, R, legal

PICKUP = [('pickup',)]


def _ordinary_legal(state):
    me, _, _, mode, r0 = state
    cnt = Counter(me)
    return sorted(c for c in cnt if c not in WILD and legal(c, mode, r0)), cnt


def L(state):
    """Lowest card first: lowest legal ordinary card (all copies);
    otherwise one wild card in the order 2 < 10 < Joker."""
    ords, cnt = _ordinary_legal(state)
    if ords:
        return [(ords[0], cnt[ords[0]])]
    for c in (2, 10, 0):
        if c in cnt:
            return [(c, 1)]
    return PICKUP


def H(state):
    """Highest card first: highest legal ordinary card (all copies);
    otherwise one wild card in the order 2 < 10 < Joker."""
    ords, cnt = _ordinary_legal(state)
    if ords:
        return [(ords[-1], cnt[ords[-1]])]
    for c in (2, 10, 0):
        if c in cnt:
            return [(c, 1)]
    return PICKUP


def _special_fallback(state, cnt):
    _, _, _, mode, r0 = state
    for c in (7, 8, 2, 10, 0):
        if c in cnt and legal(c, mode, r0):
            return [(c, 1)]
    return PICKUP


def P(state):
    """Special card preservation: a uniformly random legal card in R (all copies);
    otherwise one special card in the order 7 < 8 < 2 < 10 < Joker."""
    me, _, _, mode, r0 = state
    cnt = Counter(me)
    rs = [c for c in cnt if c in R and legal(c, mode, r0)]
    return [(c, cnt[c]) for c in rs] if rs else _special_fallback(state, cnt)


def LP(state):
    """P without the randomness: the lowest legal card in R (all copies);
    otherwise one special card in the order 7 < 8 < 2 < 10 < Joker."""
    me, _, _, mode, r0 = state
    cnt = Counter(me)
    rs = sorted(c for c in cnt if c in R and legal(c, mode, r0))
    return [(rs[0], cnt[rs[0]])] if rs else _special_fallback(state, cnt)


def L_plus(state):
    """L with two exceptions (Definition of L+ in Section 5.3):
    Finish (Section 2.2.3, Proposition 3): with exactly two distinct values left,
        play a 10, or a legal 8 when the other value is wild or at least 8.
    Block (Proposition 1): if the opponent holds copies of a single ordinary card x,
        play the lowest legal ordinary card they cannot answer with x."""
    me, op, _, mode, r0 = state
    cnt = Counter(me)
    values = set(cnt)
    if len(values) == 2:
        if 10 in values:
            return [(10, cnt[10])]
        if 8 in values and legal(8, mode, r0):
            other = (values - {8}).pop()
            if other in WILD or other >= 8:
                return [(8, cnt[8])]
    if len(set(op)) == 1 and op[0] not in WILD:
        x = op[0]
        ords, _ = _ordinary_legal(state)
        blocking = [c for c in ords if (c > x and c != 7) or (c == 7 and x > 7)]
        if blocking:
            return [(blocking[0], cnt[blocking[0]])]
    return L(state)


ALL = {'L': L, 'H': H, 'P': P, 'LP': LP, 'L+': L_plus}
