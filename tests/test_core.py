import random
import pytest
from core import *


def test_roundtrip_and_notation():
    c=to_cube(solved())
    for f in FACES:
        for suffix in ('', "'", '2'):
            before=Cube(c)
            apply(c,f+suffix); apply(c,inverse(f+suffix))
            assert c==before
    assert from_cube(c)==solved()


def test_random_solutions():
    rng=random.Random(42)
    for _ in range(25):
        c=to_cube(solved())
        for _ in range(25):
            apply(c,rng.choice(FACES)+rng.choice(['',"'",'2']))
        faces=from_cube(c); validate(faces)
        for m in solve(faces):
            assert m[0] in FACES
            apply(c,m)
        assert c.is_solved()


def test_invalid_states():
    f=solved(); f['U'][0]='R'
    with pytest.raises(ValueError): validate(f)
    f=solved(); f['U'][7],f['F'][1]=f['F'][1],f['U'][7]
    with pytest.raises(ValueError): validate(f)
    f=solved(); f['U'][8],f['R'][0],f['F'][2]='R','F','U'
    with pytest.raises(ValueError): validate(f)
    f=solved(); f['R'][1],f['F'][1]=f['F'][1],f['R'][1]
    with pytest.raises(ValueError): validate(f)


def test_solved():
    assert solve(solved())==[]
