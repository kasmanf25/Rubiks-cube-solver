import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import math
from PySide6.QtWidgets import QApplication, QGroupBox
from app import Window, SolveJob, rotate
from core import *
import cube2


def test_animation_geometry_matches_model():
    for face,(axis,layer) in {'R':(0,1),'L':(0,-1),'U':(1,1),'D':(1,-1),'F':(2,1),'B':(2,-1)}.items():
        c=to_cube(solved())
        expected={tuple(p.colors): tuple(round(x) for x in rotate(tuple(p.pos),axis,-layer*math.pi/2)) for p in c.pieces if tuple(p.pos)[axis]==layer}
        # Compare piece identities by their color sets, because turns permute color axes.
        expected={frozenset(c for c in colors if c):pos for colors,pos in expected.items()}
        apply(c,face)
        for p in c.pieces:
            key=frozenset(v for v in p.colors if v)
            if key in expected: assert tuple(p.pos)==expected[key]


def test_ui_playback_and_editor():
    app=QApplication.instance() or QApplication([])
    w=Window()
    w.paint_sticker('F',0)
    assert w.faces['F'][0]=='U'
    c=to_cube(solved()); apply(c,'R'); w.set_faces(from_cube(c))
    w.solved(["R'"])
    w.step(1)
    assert not w.next.isEnabled()
    move,start=w.view.turn; w.view.turn=(move,start-10); w.view.tick()
    assert w.index==1 and w.view.cube.is_solved()
    w.step(-1)
    move,start=w.view.turn; w.view.turn=(move,start-10); w.view.tick()
    assert w.index==0 and from_cube(w.view.cube)==w.faces
    w.mode.setCurrentIndex(1); assert w.stack.currentWidget()==w.text
    w.close()


def test_ui_2x2_flow():
    app=QApplication.instance() or QApplication([])
    w=Window()
    # Size selection happens before colors are entered.
    w.size_combo.setCurrentIndex(1)
    assert w.size==2 and all(len(v)==4 for v in w.faces.values())
    assert len(w.stickers)==24 and w.view.size==2 and w.view.cube is None
    # The old 3x3 net must be gone: exactly one group box per face.
    assert len(w.findChildren(QGroupBox))==6
    # No fixed centers on a 2x2: every sticker is paintable.
    w.paint_sticker('F',0)
    assert w.faces['F'][0]=='U'
    w.randomize()
    assert not cube2.is_solved2(w.faces)
    cube2.validate2(w.faces)
    # Reset restores the 2x2 solved state (4 of each color), not the 3x3 net.
    w.reset.click()
    assert cube2.is_solved2(w.faces)
    assert all(sum(v.count(f) for v in w.faces.values())==4 for f in cube2.FACES)
    w.randomize()
    # The solve job branches on size.
    job=SolveJob(w.faces,2); got=[]; job.result.connect(got.append); job.run()
    assert got and all(m[0] in cube2.FACES for m in got[0])
    w.solved(got[0])
    # Playback animates the 2x2 model until solved.
    while w.index < len(w.moves):
        w.step(1)
        move,start=w.view.turn; w.view.turn=(move,start-10); w.view.tick()
    assert cube2.is_solved2(w.view.faces) and len(w.view.pieces)==8
    # Switching back restores the classic cube.
    w.size_combo.setCurrentIndex(0)
    assert w.size==3 and len(w.stickers)==54 and w.view.cube.is_solved()
    w.close()
