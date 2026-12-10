"""2x2 (Pocket Cube) model: 24 facelets, validation, face turns and solving.

The 2x2 has no edges or centers, so a state is just its eight corners. The
facelet layout uses the URFDLB order (U=0-3, R=4-7, F=8-11, D=12-15, L=16-19,
B=20-23); each face's four stickers are indexed

    0 1
    2 3

viewed directly from outside that face. Corner facelet triples and the
orientation convention (index of the U/D sticker) match solver.py, so the
corner mechanics are shared with the 3x3 solver.
"""
import math
import random
from collections import Counter
from typing import Dict, List, Tuple

import solver2

FACES = 'URFDLB'
COLORS = dict(U='#f1f5f9', R='#ef4444', F='#22c55e', D='#facc15', L='#fb923c', B='#3b82f6')

FACE_OFFSET = {'U': 0, 'R': 4, 'F': 8, 'D': 12, 'L': 16, 'B': 20}
FACE_NORMAL = {'U': (0, 1, 0), 'D': (0, -1, 0), 'R': (1, 0, 0),
               'L': (-1, 0, 0), 'F': (0, 0, 1), 'B': (0, 0, -1)}
FACE_BY_NORMAL = {v: k for k, v in FACE_NORMAL.items()}
FACE_AXIS = {'R': 0, 'L': 0, 'U': 1, 'D': 1, 'F': 2, 'B': 2}
LAYER = {'R': (0, 1), 'L': (0, -1), 'U': (1, 1), 'D': (1, -1), 'F': (2, 1), 'B': (2, -1)}
OPPOSITE = {'U': 'D', 'D': 'U', 'R': 'L', 'L': 'R', 'F': 'B', 'B': 'F'}

# Corner cubies: (index, solved position, {face: sticker index on that face}).
# Positions use +x right, +y up, +z front, matching the 3D view.
CORNERS = (
    (0, (1, 1, 1), {'U': 3, 'R': 0, 'F': 1}),    # URF
    (1, (-1, 1, 1), {'U': 2, 'F': 0, 'L': 1}),   # UFL
    (2, (-1, 1, -1), {'U': 0, 'L': 0, 'B': 1}),  # ULB
    (3, (1, 1, -1), {'U': 1, 'B': 0, 'R': 1}),   # UBR
    (4, (1, -1, 1), {'D': 1, 'F': 3, 'R': 2}),   # DFR
    (5, (-1, -1, 1), {'D': 0, 'L': 3, 'F': 2}),  # DLF
    (6, (-1, -1, -1), {'D': 2, 'B': 3, 'L': 2}), # DBL
    (7, (1, -1, -1), {'D': 3, 'R': 3, 'B': 2}),  # DRB
)
CORNER_INDEX = {pos: ci for ci, pos, _ in CORNERS}

# Each corner's three facelets listed with its U/D face first, then the two
# side faces in the same cyclic order solver.py uses for the 3x3. This keeps
# the orientation convention (and therefore the move tables) identical.
CORNER_FACELETS = ((3, 4, 9), (2, 8, 17), (0, 16, 21), (1, 20, 5),
                   (13, 11, 6), (12, 19, 10), (14, 23, 18), (15, 7, 22))
CORNER_PIECES = ('URF', 'UFL', 'ULB', 'UBR', 'DFR', 'DLF', 'DBL', 'DRB')
_CORNER_BY_COLORS = {frozenset(p): i for i, p in enumerate(CORNER_PIECES)}


def solved2() -> Dict[str, List[str]]:
    return {f: [f] * 4 for f in FACES}


def is_solved2(faces: Dict[str, List[str]]) -> bool:
    return all(len(set(faces[f])) == 1 for f in FACES)


def _rot(v, axis, angle):
    v = list(v)
    a, b = ((1, 2), (2, 0), (0, 1))[axis]
    c, s = math.cos(angle), math.sin(angle)
    v[a], v[b] = v[a] * c - v[b] * s, v[a] * s + v[b] * c
    return tuple(round(x) for x in v)


def _turn_permutation(face: str, suffix: str) -> List[int]:
    """perm[old_facelet] = new_facelet for one face turn, derived geometrically."""
    axis, layer = LAYER[face]
    mult = {'': 1, "'": -1, '2': 2}[suffix]
    angle = -layer * math.pi / 2 * mult
    perm = list(range(24))
    for ci, pos, facemaps in CORNERS:
        if pos[axis] != layer:
            continue
        newci = CORNER_INDEX[_rot(pos, axis, angle)]
        newmaps = CORNERS[newci][2]
        for f, fi in facemaps.items():
            old = FACE_OFFSET[f] + fi
            newface = FACE_BY_NORMAL[_rot(FACE_NORMAL[f], axis, angle)]
            perm[old] = FACE_OFFSET[newface] + newmaps[newface]
    return perm


TURN_PERMS = {f + s: _turn_permutation(f, s) for f in FACES for s in ('', "'", '2')}
ALL_MOVES = [f + s for f in FACES for s in ('', '2', "'")]


def apply2(faces: Dict[str, List[str]], move: str) -> None:
    """Apply a face turn in place, mutating the facelet dict."""
    face, suffix = move[0], move[1:]
    if face not in FACES or suffix not in ('', "'", '2'):
        raise ValueError('Invalid move: ' + move)
    perm = TURN_PERMS[move]
    flat = []
    for f in FACES:
        flat.extend(faces[f])
    new = [None] * 24
    for old, nw in enumerate(perm):
        new[nw] = flat[old]
    k = 0
    for f in FACES:
        faces[f][:] = new[k:k + 4]
        k += 4


def inverse(move: str) -> str:
    return move if move.endswith('2') else move[0] if move.endswith("'") else move + "'"


def to_state(faces: Dict[str, List[str]]):
    """Convert facelets to the cubie state (corner permutation, orientation)."""
    flat = []
    for f in FACES:
        flat.extend(faces[f])
    cp, co = [], []
    for a, b, c in CORNER_FACELETS:
        colors = (flat[a], flat[b], flat[c])
        cp.append(_CORNER_BY_COLORS[frozenset(colors)])
        co.append(next(k for k, ch in enumerate(colors) if ch in 'UD'))
    return (tuple(cp), tuple(co))


def validate2(faces: Dict[str, List[str]]) -> None:
    if set(faces) != set(FACES) or any(len(faces[f]) != 4 for f in FACES):
        raise ValueError('Enter all 24 stickers.')
    if Counter(c for f in FACES for c in faces[f]) != Counter({f: 4 for f in FACES}):
        raise ValueError('Each color must appear exactly four times.')
    flat = []
    for f in FACES:
        flat.extend(faces[f])
    cp, co = [], []
    for a, b, c in CORNER_FACELETS:
        colors = ''.join([flat[a], flat[b], flat[c]])
        piece = _CORNER_BY_COLORS.get(frozenset(colors))
        if piece is None:
            raise ValueError('Invalid corner colors.')
        ori = next((i for i, ch in enumerate(colors) if ch in 'UD'), None)
        if ori is None:
            raise ValueError('Invalid corner colors.')
        if (colors[ori:] + colors[:ori]) not in CORNER_PIECES:
            raise ValueError('Invalid or mirrored corner. Check the face orientation.')
        cp.append(piece)
        co.append(ori)
    if len(set(cp)) != 8:
        raise ValueError('A piece appears more than once.')
    if sum(co) % 3:
        raise ValueError('This cube is physically impossible. Check for a twisted corner.')


class Piece2:
    """One corner cubie for the 3D view: a position and its three sticker colors."""
    __slots__ = ('pos', 'colors')

    def __init__(self, pos, colors):
        self.pos = pos
        self.colors = colors


class Pos2:
    __slots__ = ('x', 'y', 'z')

    def __init__(self, xyz):
        self.x, self.y, self.z = xyz


def pieces2(faces: Dict[str, List[str]]) -> List[Piece2]:
    """The eight corner cubies, shaped like rubik.cube pieces for CubeView."""
    result = []
    for ci, pos, facemaps in CORNERS:
        colors = [None, None, None]
        for face, fi in facemaps.items():
            colors[FACE_AXIS[face]] = faces[face][fi]
        result.append(Piece2(Pos2(pos), tuple(colors)))
    return result


def scramble2(faces: Dict[str, List[str]], turns: int = 20, rng=None) -> None:
    rng = rng or random
    previous = None
    for _ in range(turns):
        face = rng.choice([f for f in FACES if f != previous])
        previous = face
        apply2(faces, face + rng.choice(['', "'", '2']))


def solve(faces: Dict[str, List[str]]) -> List[str]:
    """Validate, solve and verify a 2x2 cube; returns the move sequence."""
    validate2(faces)
    if is_solved2(faces):
        return []
    raw = solver2.solve(to_state(faces))
    if raw is None:
        raise ValueError('Solver could not find a solution for this cube.')
    moves = []
    for m in raw:
        turns = {'': 1, "'": -1, '2': 2}[m[1:]]
        if moves and moves[-1][0] == m[0]:
            turns += moves.pop()[1]
        turns %= 4
        if turns:
            moves.append((m[0], turns))
    result = [f + {1: '', 2: '2', 3: "'"}[n] for f, n in moves]
    check = {f: list(v) for f, v in faces.items()}
    for m in result:
        apply2(check, m)
    if not is_solved2(check):
        raise ValueError('Solver could not verify the solution.')
    return result