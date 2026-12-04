"""Cards and legal plays, following Section 1.1 of the report.

Cards are integers: 0 = Joker, 2..14 (11 = J, 12 = Q, 13 = K, 14 = A).
The pile restriction is stored as (mode, r0):
    ANY        no restriction (empty pile, only Jokers, or a 2 on top)
    GE, g      next ordinary card must be >= g
    LE7        next ordinary card must be <= 7 (a 7 is the governing card)
"""
WILD = (0, 2, 10)                       # the set W: playable on anything
R = (3, 4, 5, 6, 9, 11, 12, 13, 14)     # ordinary cards with no special effect
ANY, GE, LE7 = 0, 1, 2
NAMES = {0: 'Jkr', 11: 'J', 12: 'Q', 13: 'K', 14: 'A'}


def legal(card, mode, r0):
    """Is `card` legal on a pile with restriction (mode, r0)?"""
    if card in WILD or mode == ANY:
        return True
    if mode == GE:
        return card >= r0
    return card <= 7                    # mode == LE7


def restriction_after(card, mode, r0):
    """Pile restriction after `card` is played on (mode, r0). Not called for a 10 (burn)."""
    if card == 2:
        return ANY, 0                   # reset
    if card == 0:
        return mode, r0                 # Joker is transparent
    if card == 7:
        return LE7, 0                   # play lower
    return GE, card


def deck():
    """54 cards: four of each of 2..A and two Jokers. Suits play no role."""
    return [r for r in range(2, 15) for _ in range(4)] + [0, 0]


def canon(cards):
    """Hands and the pile are multisets; store them as sorted tuples."""
    return tuple(sorted(cards))


def show(cards):
    return ' '.join(NAMES.get(c, str(c)) for c in cards) or '-'
