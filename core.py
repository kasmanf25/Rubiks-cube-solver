"""Cube model, physical validation and standard move notation."""
from collections import Counter
from rubik.cube import Cube
from rubik.solve import Solver

FACES = 'URFDLB'
COLORS = dict(U='#f1f5f9', R='#ef4444', F='#22c55e', D='#facc15', L='#fb923c', B='#3b82f6')

def solved():
    return {f: [f] * 9 for f in FACES}

def to_cube(faces):
    net = ''.join(faces['U'])
    net += ''.join(''.join(faces[f][r:r+3]) for r in (0, 3, 6) for f in 'LFRB')
    return Cube(net + ''.join(faces['D']))

def from_cube(cube):
    s = cube.flat_str()
    result = {'U': list(s[:9]), 'D': list(s[45:])}
    for i, f in enumerate('LFRB'):
        result[f] = [s[9 + r*12 + i*3+c] for r in range(3) for c in range(3)]
    return result

def apply(cube, move):
    face = move[0]
    if face not in FACES or move[1:] not in ('', "'", '2'):
        raise ValueError('Invalid move: ' + move)
    cube.sequence((face + 'i') if move.endswith("'") else ' '.join([face] * (2 if move.endswith('2') else 1)))

def inverse(move):
    return move if move.endswith('2') else move[0] if move.endswith("'") else move + "'"

def validate(faces):
    if set(faces) != set(FACES) or any(len(faces[f]) != 9 for f in FACES):
        raise ValueError('Enter all 54 stickers.')
    if Counter(c for f in FACES for c in faces[f]) != Counter({f: 9 for f in FACES}):
        raise ValueError('Each color must appear exactly nine times.')
    if any(faces[f][4] != f for f in FACES):
        raise ValueError('Centers must match the face labels.')
    s = ''.join(''.join(faces[f]) for f in FACES)
    # Standard URFDLB cubie facelets, zero-based.
    corners = [(8,9,20),(6,18,38),(0,36,47),(2,45,11),(29,26,15),(27,44,24),(33,53,42),(35,17,51)]
    cc = ['URF','UFL','ULB','UBR','DFR','DLF','DBL','DRB']
    edges = [(5,10),(7,19),(3,37),(1,46),(32,16),(28,25),(30,43),(34,52),(23,12),(21,41),(50,39),(48,14)]
    ec = ['UR','UF','UL','UB','DR','DF','DL','DB','FR','FL','BL','BR']
    cp, co, ep, eo = [], [], [], []
    for facelets in corners:
        colors = ''.join(s[i] for i in facelets)
        ori = next((i for i,c in enumerate(colors) if c in 'UD'), None)
        if ori is None:
            raise ValueError('Invalid corner colors.')
        rotated = colors[ori:] + colors[:ori]
        if rotated not in cc:
            raise ValueError('Invalid or mirrored corner. Check the face orientation.')
        cp.append(cc.index(rotated)); co.append(ori)
    for a,b in edges:
        colors = s[a] + s[b]
        if colors in ec:
            ep.append(ec.index(colors)); eo.append(0)
        elif colors[::-1] in ec:
            ep.append(ec.index(colors[::-1])); eo.append(1)
        else:
            raise ValueError('Invalid edge colors.')
    parity = lambda p: sum(p[i] > p[j] for i in range(len(p)) for j in range(i+1,len(p))) % 2
    if len(set(cp)) != 8 or len(set(ep)) != 12:
        raise ValueError('A piece appears more than once.')
    if sum(co)%3 or sum(eo)%2 or parity(cp) != parity(ep):
        raise ValueError('This cube is physically impossible. Check for a twisted corner, flipped edge or swapped pieces.')

def solve(faces):
    validate(faces)
    cube = to_cube(faces)
    if cube.is_solved():
        return []
    solver = Solver(cube)
    solver.solve()
    moves = []
    orientation = to_cube(solved())
    expanded = []
    slices = {'M': 'Xi R Li', 'E': 'Yi U Di', 'S': 'Z Fi B'}
    for m in solver.moves:
        if m[0] in slices:
            parts = slices[m[0]].split()
            if m.endswith('i'):
                parts = [p[0] if p.endswith('i') else p + 'i' for p in reversed(parts)]
            expanded.extend(parts)
        else:
            expanded.append(m)
    for m in expanded:
        if m[0] in 'XYZ':
            orientation.sequence(m)
            continue
        face = from_cube(orientation)[m[0]][4]
        turns = -1 if m.endswith('i') else 1
        if moves and moves[-1][0] == face:
            turns += moves.pop()[1]
        turns %= 4
        if turns:
            moves.append((face, turns))
    result = [f + {1:'',2:'2',3:"'"}[n] for f,n in moves]
    check = to_cube(faces)
    for m in result:
        apply(check,m)
    if not check.is_solved():
        raise ValueError('Solver could not verify the solution.')
    return result
