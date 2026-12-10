import random
import core
import solver


def test_faces_to_cube_is_a_homomorphism():
    """Converting facelets to cubies must respect every move and their order."""
    solved = core.solved()
    assert solver.faces_to_cube(solved) == solver.SOLVED
    for m in solver.ALL_MOVES:
        c = core.to_cube(solved)
        core.apply(c, m)
        assert solver.faces_to_cube(core.from_cube(c)) == solver.MOVES[m], m
    rng = random.Random(1)
    for _ in range(20):
        m1, m2 = rng.choice(solver.ALL_MOVES), rng.choice(solver.ALL_MOVES)
        c = core.to_cube(solved)
        core.apply(c, m1)
        core.apply(c, m2)
        assert solver.faces_to_cube(core.from_cube(c)) == \
            solver.multiply(solver.MOVES[m1], solver.MOVES[m2]), (m1, m2)


def test_solutions_are_short():
    """Guard against regressions to bloated layer-based solutions."""
    rng = random.Random(7)
    for _ in range(5):
        c = core.to_cube(core.solved())
        for _ in range(25):
            core.apply(c, rng.choice(core.FACES) + rng.choice(['', "'", '2']))
        sol = core.solve(core.from_cube(c))
        assert 0 < len(sol) <= 30
        for m in sol:
            core.apply(c, m)
        assert c.is_solved()