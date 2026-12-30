"""Signed points 1..24. White (+1) enters at 25, black (-1) at 0.
A step is (source, destination, die). Off is the opposite bar index,
but borne-off pieces are implicit and never added to that bar.
"""
from itertools import permutations
from secrets import randbelow


def initial():
    b = [0] * 26
    for i, n in [(24, 2), (13, 5), (8, 3), (6, 5)]:
        b[i], b[25-i] = n, -n
    return tuple(b)


def roll(opening=False):
    while True:
        a, b = randbelow(6)+1, randbelow(6)+1
        if not opening or a != b:
            return a, b


def off(board, side):
    return 15 - sum(max(0, side*n) for n in board)


def points(board, winner):
    """Undoubled points on a finished board, including the loser's bar."""
    if off(board,winner)!=15:
        raise ValueError('Game is still in progress')
    if off(board,-winner):
        return 1
    home_and_bar = board[:7] if winner==1 else board[19:]
    return 3 if any(n*winner<0 for n in home_and_bar) else 2


def steps(board, side, die):
    bar = 25 if side == 1 else 0
    pieces = [i for i, n in enumerate(board) if side*n > 0]
    far = max((abs(i-(25-bar)) for i in pieces), default=0)
    for src in ([bar] if board[bar] else pieces):
        dst = src - side*die
        if 1 <= dst <= 24:
            if board[dst]*side >= -1:
                yield src, dst, die
        elif far <= 6 and (dst == 25-bar or abs(src-(25-bar)) == far):
            yield src, 25-bar, die


def advance(board, side, move):
    """Apply a prefix of a previously validated turn."""
    b = list(board)
    for src, dst, _ in move:
        b[src] -= side
        if 1 <= dst <= 24:
            if b[dst] == -side:
                b[0 if side == 1 else 25] -= side
                b[dst] = 0
            b[dst] += side
    return tuple(b)


def legal(board, side, dice):
    def walk(b, remaining, path):
        options = list(steps(b, side, remaining[0])) if remaining else []
        if not options:
            yield path
        for step in options:
            yield from walk(advance(b, side, (step,)), remaining[1:], path+(step,))

    orders = [tuple(dice)*2] if dice[0] == dice[1] else permutations(dice)
    paths = [p for order in orders for p in walk(board, order, ())]
    length = max(map(len, paths))
    if length == 1:
        high = max(p[0][2] for p in paths if p)
        return [p for p in paths if p and p[0][2] == high]
    return [p for p in paths if len(p) == length] if length else [()]


def notation(move):
    return ' '.join(f"{a if 0<a<25 else 'bar'}/{b if 0<b<25 else 'off'}" for a,b,_ in move) or 'pass'
