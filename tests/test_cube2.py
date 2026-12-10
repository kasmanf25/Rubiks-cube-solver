import random
import pytest
import cube2
import solver2


def test_facelet_mechanics_match_abstract_solver():
    """The 2x2 facelet model and solver2 share one corner mechanics."""
    rng = random.Random(7)
    for _ in range(60):
        seq = [rng.choice(cube2.ALL_MOVES) for _ in range(rng.randint(1, 12))]
        faces = cube2.solved2()
        for m in seq:
            cube2.apply2(faces, m)
        assert cube2.to_state(faces) == solver2.apply(solver2.SOLVED, seq)


def test_solved_and_inverse():
    assert cube2.is_solved2(cube2.solved2())
    assert cube2.solve(cube2.solved2()) == []
    faces = cube2.solved2()
    for m in ("R", "U'"):
        cube2.apply2(faces, m)
    for m in ("U'", "R"):
        cube2.apply2(faces, cube2.inverse(m))
    assert cube2.is_solved2(faces)


def test_scramble_produces_valid_unsolved_cube():
    rng = random.Random(11)
    for _ in range(10):
        faces = cube2.solved2()
        cube2.scramble2(faces, turns=20, rng=rng)
        cube2.validate2(faces)
        assert not cube2.is_solved2(faces)


def test_validate_rejects_bad_cubes():
    # Wrong color count.
    faces = cube2.solved2(); faces['U'][0] = 'R'
    with pytest.raises(ValueError):
        cube2.validate2(faces)
    # Mirrored corner: swap stickers of two different corners.
    faces = cube2.solved2(); faces['U'][0], faces['F'][0] = faces['F'][0], faces['U'][0]
    with pytest.raises(ValueError):
        cube2.validate2(faces)
    # Physically impossible: a single twisted corner breaks the twist sum.
    faces = cube2.solved2()
    faces['U'][3], faces['R'][0], faces['F'][1] = 'R', 'F', 'U'
    with pytest.raises(ValueError):
        cube2.validate2(faces)


def test_random_solutions():
    rng = random.Random(42)
    for _ in range(8):
        faces = cube2.solved2()
        cube2.scramble2(faces, turns=25, rng=rng)
        cube2.validate2(faces)
        moves = cube2.solve(faces)
        assert moves
        for m in moves:
            assert m[0] in cube2.FACES
            cube2.apply2(faces, m)
        assert cube2.is_solved2(faces)


def test_pieces_cover_all_corners():
    pieces = cube2.pieces2(cube2.solved2())
    assert len(pieces) == 8
    expected = sorted(tuple(sorted(s)) for s in
                      ('URF', 'UFL', 'ULB', 'UBR', 'DFR', 'DLF', 'DBL', 'DRB'))
    assert sorted(tuple(sorted(p.colors)) for p in pieces) == expected