# SPDX-License-Identifier: MIT
"""2x2 (Pocket Cube) solver: IDA* over corner permutation and orientation.

The 2x2 is the corner-only subsystem of the 3x3, so the corner move tables
(permutation and orientation deltas) are shared with solver.py — the corner
mechanics there are derived from the MIT-licensed implementation attributed at
the top of that file. A 2x2 state is (cp, co): cp[i] is the corner in position
i and co[i] its twist, using the same convention as solver.faces_to_cube.

Unlike the 3x3 there is no parity constraint on the corners alone, so every
pair (cp, co) with sum(co) % 3 == 0 is reachable; the full state space is
8! * 3^7 = 88,179,840. The search is a single IDA* pass pruned by the maximum
of an orientation and a permutation distance table, both built by breadth-first
search and stored in solver2_data.bin (regenerate with gen_solver2_data.py).
"""

import os
import struct
import sys
from array import array
from collections import deque
from typing import Dict, List, Optional, Sequence, Tuple

import solver

State = Tuple[Tuple[int, ...], Tuple[int, ...]]

SOLVED: State = (tuple(range(8)), (0,) * 8)

# Corner mechanics are identical to the 3x3, so reuse its move tables.
MOVES: Dict[str, Tuple[Tuple[int, ...], Tuple[int, ...]]] = {
    m: (solver.MOVES[m][0], solver.MOVES[m][1]) for m in solver.ALL_MOVES
}
ALL_MOVES = list(solver.ALL_MOVES)
NM = len(ALL_MOVES)
_FACES = solver.FACES
_OPPOSITE = solver.OPPOSITE
_N_CO = 3 ** 7        # corner twists (the eighth is forced by sum(co) % 3 == 0)
_N_CP = 40320         # 8! corner permutations


def multiply(a: State, b: State) -> State:
    """The state a followed by the move or state b."""
    acp, aco = a
    bcp, bco = b
    return (tuple(acp[bcp[i]] for i in range(8)),
            tuple((aco[bcp[i]] + bco[i]) % 3 for i in range(8)))


def apply(state: State, seq: Sequence[str]) -> State:
    for m in seq:
        state = multiply(state, MOVES[m])
    return state


def inverse(seq: Sequence[str]) -> List[str]:
    return solver.inverse(seq)


# Coordinates ----------------------------------------------------------------

def twist(state: State) -> int:
    """Base-3 coordinate of the first seven corner twists."""
    v = 0
    for x in state[1][:7]:
        v = 3 * v + x
    return v


def perm_rank(state: State) -> int:
    """Lehmer rank of the corner permutation."""
    return solver.rank(state[0])


# Tables ---------------------------------------------------------------------
# Runtime tables are flat arrays read from solver2_data.bin; the builders below
# regenerate that file (see gen_solver2_data.py).

def _co_after(co: Tuple[int, ...], move: str) -> Tuple[int, ...]:
    mp, mco = MOVES[move]
    return tuple((co[mp[i]] + mco[i]) % 3 for i in range(8))


def _perm_after(perm: Tuple[int, ...], move: str) -> Tuple[int, ...]:
    mp, _ = MOVES[move]
    return tuple(perm[mp[i]] for i in range(8))


def _twist_of(co: Tuple[int, ...]) -> int:
    v = 0
    for x in co[:7]:
        v = 3 * v + x
    return v


def _bfs_prune(move_table: array, size: int) -> bytearray:
    """Exact distance from coordinate 0 over a flattened move table."""
    dist = bytearray([255]) * size
    dist[0] = 0
    frontier = [0]
    d = 0
    while frontier:
        d += 1
        nxt = []
        for v in frontier:
            base = v * NM
            for k in range(NM):
                w = move_table[base + k]
                if dist[w] == 255:
                    dist[w] = d
                    nxt.append(w)
        frontier = nxt
    return dist


def build_tables() -> Dict[str, object]:
    """Generate every table (slow, one-time; used by gen_solver2_data.py)."""
    # Orientation move table: BFS over the 3^7 twist coordinate. The transition
    # is independent of the permutation, so only co needs to be tracked.
    ot = array('H', [0]) * (_N_CO * NM)
    seen = [False] * _N_CO
    seen[0] = True
    queue = deque([(0,) * 8])
    while queue:
        co = queue.popleft()
        v = _twist_of(co)
        for k, m in enumerate(ALL_MOVES):
            nxt = _co_after(co, m)
            w = _twist_of(nxt)
            ot[v * NM + k] = w
            if not seen[w]:
                seen[w] = True
                queue.append(nxt)
    h_o = _bfs_prune(ot, _N_CO)

    # Permutation move table: BFS over the 8! permutations, indexed by Lehmer
    # rank so the search can recompute a coordinate on the fly.
    pt = array('H', [0]) * (_N_CP * NM)
    seen_p = [False] * _N_CP
    start = tuple(range(8))
    seen_p[solver.rank(start)] = True
    queue = deque([start])
    while queue:
        perm = queue.popleft()
        v = solver.rank(perm)
        for k, m in enumerate(ALL_MOVES):
            nxt = _perm_after(perm, m)
            w = solver.rank(nxt)
            pt[v * NM + k] = w
            if not seen_p[w]:
                seen_p[w] = True
                queue.append(nxt)
    h_p = _bfs_prune(pt, _N_CP)

    return {'ot': ot, 'pt': pt, 'h_o': h_o, 'h_p': h_p}


_MAGIC = b'RCS2'
_SECTIONS = (
    ('ot', 'H', _N_CO * NM),
    ('pt', 'H', _N_CP * NM),
    ('h_o', 'B', _N_CO),
    ('h_p', 'B', _N_CP),
)


def save_tables(path: str, tables: Dict[str, object]) -> None:
    with open(path, 'wb') as fh:
        fh.write(_MAGIC)
        for name, kind, count in _SECTIONS:
            fh.write(struct.pack('<I', count))
            if kind == 'B':
                fh.write(bytes(tables[name]))
            else:
                fh.write(tables[name].tobytes())


def _data_file() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.path.join(here, 'solver2_data.bin'),
                 os.path.join(getattr(sys, '_MEIPASS', here), 'solver2_data.bin')):
        if os.path.exists(cand):
            return cand
    raise FileNotFoundError(
        'solver2_data.bin not found; run gen_solver2_data.py to build the search tables.')


def load_tables(path: str) -> Dict[str, object]:
    tables: Dict[str, object] = {}
    with open(path, 'rb') as fh:
        if fh.read(4) != _MAGIC:
            raise ValueError('solver2_data.bin has an unexpected format.')
        for name, kind, count in _SECTIONS:
            (n,) = struct.unpack('<I', fh.read(4))
            if n != count:
                raise ValueError('solver2_data.bin section %s has the wrong size.' % name)
            item = array(kind)
            item.frombytes(fh.read(item.itemsize * count))
            tables[name] = item
    return tables


class Tables:
    """Move and pruning tables for the 2x2 solver, loaded from solver2_data.bin."""

    def __init__(self) -> None:
        data = load_tables(_data_file())
        self.ot = data['ot']
        self.pt = data['pt']
        self.h_o = data['h_o']
        self.h_p = data['h_p']

    def h(self, o: int, p: int) -> int:
        return max(self.h_o[o], self.h_p[p])


_TABLES: Optional[Tables] = None


def tables() -> Tables:
    global _TABLES
    if _TABLES is None:
        _TABLES = Tables()
    return _TABLES


# Search ---------------------------------------------------------------------

def _allowed(prev: Optional[str], move: str) -> bool:
    """Skip a turn of the same face, and fix the order of opposite faces."""
    if prev is None:
        return True
    if move[0] == prev[0]:
        return False
    return not (_OPPOSITE[move[0]] == prev[0] and _FACES.index(move[0]) < _FACES.index(prev[0]))


# The 2x2 God's number is 11 in the half-turn metric, so any legal cube is
# solved within 11 moves; the bound below is a generous safety margin.
GODS_NUMBER = 11


def solve(state: State, max_length: int = 22) -> Optional[List[str]]:
    """A shortest sequence of moves solving the 2x2, by IDA*.

    Returns None only if no solution of length at most max_length exists, which
    for a legal 2x2 cannot happen below the God's number.
    """
    t = tables()
    o0 = twist(state)
    p0 = perm_rank(state)
    path: List[str] = []
    idx = {m: k for k, m in enumerate(ALL_MOVES)}

    def dfs(o: int, p: int, left: int) -> bool:
        if o == 0 and p == 0:
            return True
        if left == 0 or t.h(o, p) > left:
            return False
        prev = path[-1] if path else None
        for m in ALL_MOVES:
            if not _allowed(prev, m):
                continue
            k = idx[m]
            path.append(m)
            if dfs(t.ot[o * NM + k], t.pt[p * NM + k], left - 1):
                return True
            path.pop()
        return False

    for bound in range(t.h(o0, p0), max_length + 1):
        if dfs(o0, p0, bound):
            return path
    return None