import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import json
import math
from PySide6.QtWidgets import QApplication, QGroupBox, QMessageBox
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QKeyEvent
from app import Window, SolveJob, rotate
import app as appmod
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


def test_timer_flow(monkeypatch):
    qa=QApplication.instance() or QApplication([])
    monkeypatch.setattr(QMessageBox, 'question',
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.No))
    w=Window()
    w.pages.setCurrentIndex(2)
    w.show()
    # A hold shorter than 1 s is cancelled on release.
    w.space_down(); w.space_up()
    assert w.timer_state=='idle' and 'Too short' in w.timer_status.text()
    assert w.hold_fill.width()==0
    # Space routed through the app-level event filter while the page is open.
    qa.sendEvent(w, QKeyEvent(QEvent.KeyPress, Qt.Key_Space, Qt.KeyboardModifier.NoModifier, ' '))
    assert w.timer_state=='holding'
    w.hold_at -= 0.5
    w.update_clock()
    assert w.hold_fill.width()==68          # half-way through the 1 s activation
    w.hold_at -= 0.7
    qa.sendEvent(w, QKeyEvent(QEvent.KeyRelease, Qt.Key_Space, Qt.KeyboardModifier.NoModifier, ' '))
    assert w.timer_state=='running' and w.hold_fill.width()==136
    w.run_at -= 3.0
    w.update_clock()
    assert '3.00' in w.time_label.text()
    qa.sendEvent(w, QKeyEvent(QEvent.KeyPress, Qt.Key_Space, Qt.KeyboardModifier.NoModifier, ' '))
    assert w.timer_state=='idle' and w.hold_fill.width()==0
    # Stopping asks for confirmation; answering No discards the time.
    assert w.best_times==[] and 'Not saved' in w.timer_status.text()
    # Other pages ignore Space; hidden windows do too.
    w.pages.setCurrentIndex(1)
    qa.sendEvent(w, QKeyEvent(QEvent.KeyPress, Qt.Key_Space, Qt.KeyboardModifier.NoModifier, ' '))
    assert w.timer_state=='idle'
    w.close()


def test_best_times_flow(tmp_path, monkeypatch):
    qa=QApplication.instance() or QApplication([])
    path=tmp_path/'best_times.json'
    monkeypatch.setattr(appmod, 'best_times_file', lambda: str(path))
    monkeypatch.setattr(QMessageBox, 'question',
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.No))
    w=Window()
    w.pages.setCurrentIndex(3)
    assert w.best_list.count()==0 and 'No confirmed solves yet' in w.best_label.text()
    # A failed solve ("No") is discarded; nothing is written to disk.
    w.confirm_solve(99.0)
    assert w.best_times==[] and w.best_list.count()==0 and not path.exists()
    # A confirmed solve ("Yes") is saved to the file and shown on the page.
    monkeypatch.setattr(QMessageBox, 'question',
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    w.confirm_solve(12.5)
    assert w.best_times==[12.5] and w.best_list.count()==1
    assert json.loads(path.read_text(encoding='utf-8'))==[12.5]
    assert 'Best: 12.50 s' in w.best_label.text()
    # A fresh window loads the saved times from the file.
    w2=Window()
    assert w2.best_times==[12.5]
    w2.pages.setCurrentIndex(3)
    assert w2.best_list.count()==1
    w.close(); w2.close()
