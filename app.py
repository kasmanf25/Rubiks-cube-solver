"""Desktop cube tutor. Qt paints projected 3D sticker geometry without OpenGL."""
import math
import random
import sys
import time
from PySide6.QtCore import Qt, QTimer, QPointF, QThread, Signal
from PySide6.QtGui import QColor, QPainter, QPolygonF, QPen
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout,
    QVBoxLayout, QGridLayout, QLabel, QPushButton, QComboBox, QSlider,
    QPlainTextEdit, QStackedWidget, QGroupBox, QMessageBox, QScrollArea)
from core import COLORS, FACES, solved, to_cube, from_cube, apply, inverse, solve


def rotate(v, axis, angle):
    v = list(v)
    a,b = ((1,2),(2,0),(0,1))[axis]
    c,s = math.cos(angle), math.sin(angle)
    v[a],v[b] = v[a]*c-v[b]*s, v[a]*s+v[b]*c
    return v


class CubeView(QWidget):
    finished = Signal()

    def __init__(self):
        super().__init__()
        self.setMinimumSize(420,420)
        self.cube = to_cube(solved())
        self.yaw, self.pitch = -.55, .4
        self.drag = None
        self.turn = None
        self.duration = .55
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.tick)

    def animate(self, move):
        if self.turn:
            return
        self.turn = (move, time.monotonic())
        self.timer.start()
        self.update()

    def tick(self):
        if self.turn and time.monotonic()-self.turn[1] >= self.duration:
            apply(self.cube,self.turn[0])
            self.turn = None
            self.timer.stop()
            self.update()
            self.finished.emit()
        else:
            self.update()

    def mousePressEvent(self,event):
        self.drag = event.position()

    def mouseMoveEvent(self,event):
        if self.drag is not None:
            d = event.position()-self.drag
            self.yaw += d.x()*.008
            self.pitch = max(-1.4,min(1.4,self.pitch+d.y()*.008))
            self.drag = event.position()
            self.update()

    def mouseReleaseEvent(self,event):
        self.drag = None

    def paintEvent(self,event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(),QColor('#111827'))
        polygons = []
        active_axis, layer, angle = -1, 0, 0
        if self.turn:
            move,start = self.turn
            active_axis,layer = {'R':(0,1),'L':(0,-1),'U':(1,1),'D':(1,-1),'F':(2,1),'B':(2,-1)}[move[0]]
            progress = min(1,(time.monotonic()-start)/self.duration)
            ease = progress*progress*(3-2*progress)
            angle = -layer*math.pi/2 * (2 if move.endswith('2') else -1 if move.endswith("'") else 1)*ease
        def camera(v):
            return rotate(rotate(v,1,self.yaw),0,self.pitch)
        scale = min(self.width(),self.height())*.18
        for piece in self.cube.pieces:
            pos = [piece.pos.x,piece.pos.y,piece.pos.z]
            for axis,color in enumerate(piece.colors):
                if color is None:
                    continue
                normal = [0,0,0]; normal[axis] = pos[axis]
                a,b = [i for i in range(3) if i != axis]
                points = []
                for da,db in ((-.45,-.45),(.45,-.45),(.45,.45),(-.45,.45)):
                    point = list(pos)
                    point[axis] *= 1.5
                    point[a] += da; point[b] += db
                    if active_axis >= 0 and pos[active_axis] == layer:
                        point = rotate(point,active_axis,angle)
                    points.append(camera(point))
                if active_axis >= 0 and pos[active_axis] == layer:
                    normal = rotate(normal,active_axis,angle)
                normal = camera(normal)
                if normal[2] <= 0:
                    continue
                polygon = QPolygonF([QPointF(self.width()/2+p[0]*scale,self.height()/2-p[1]*scale) for p in points])
                polygons.append((sum(p[2] for p in points)/4,polygon,color))
        painter.setPen(QPen(QColor('#05080e'),3))
        for _,polygon,color in sorted(polygons,key=lambda p:p[0]):
            painter.setBrush(QColor(COLORS[color]))
            painter.drawPolygon(polygon)
        painter.setPen(QColor('#94a3b8'))
        painter.drawText(16,28,'Drag to orbit · U on top · F at front')


class SolveJob(QThread):
    result = Signal(object)
    failed = Signal(str)

    def __init__(self, faces):
        super().__init__()
        self.faces = {f:list(v) for f,v in faces.items()}

    def run(self):
        try:
            self.result.emit(solve(self.faces))
        except Exception as exc:
            self.failed.emit(str(exc))


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Rubik’s Cube Solver')
        self.resize(1240,820)
        self.faces = solved()
        self.moves = []
        self.index = 0
        self.pending = 0
        self.playing = False
        self.job = None
        self.selected = 'U'
        central = QWidget(); self.setCentralWidget(central)
        root = QHBoxLayout(central)
        editor = QVBoxLayout()
        title = QLabel('RUBIK’S CUBE\nColor editor'); title.setStyleSheet('font-size:24px;font-weight:700')
        editor.addWidget(title)
        helptext = QLabel('Choose a color, then click stickers.\nCenters stay fixed. Hold your real cube\nwith white U above green F. Each grid\nis viewed directly from outside its face.')
        editor.addWidget(helptext)
        palette = QHBoxLayout()
        for face in FACES:
            button = QPushButton(face)
            button.setFixedSize(44,40)
            button.setStyleSheet(f'background:{COLORS[face]};color:#111827;font-weight:700')
            button.clicked.connect(lambda checked=False,f=face:self.choose(f))
            palette.addWidget(button)
        editor.addLayout(palette)
        self.color_label = QLabel('Selected: U (white)'); editor.addWidget(self.color_label)
        net = QGridLayout(); self.stickers = {}
        for face,(row,col) in {'U':(0,1),'L':(1,0),'F':(1,1),'R':(1,2),'B':(1,3),'D':(2,1)}.items():
            group = QGroupBox(face); grid = QGridLayout(group); grid.setSpacing(3)
            for i in range(9):
                button = QPushButton(face if i==4 else '')
                button.setFixedSize(28,28)
                button.clicked.connect(lambda checked=False,f=face,n=i:self.paint_sticker(f,n))
                grid.addWidget(button,i//3,i%3)
                self.stickers[face,i] = button
            net.addWidget(group,row,col)
        editor.addLayout(net)
        self.counts = QLabel(); editor.addWidget(self.counts)
        actions = QHBoxLayout()
        self.reset = QPushButton('Reset colors'); self.scramble = QPushButton('Random scramble')
        self.reset.clicked.connect(lambda:self.set_faces(solved()))
        self.scramble.clicked.connect(self.randomize)
        actions.addWidget(self.reset); actions.addWidget(self.scramble); editor.addLayout(actions)
        self.solve_button = QPushButton('Find solution'); self.solve_button.clicked.connect(self.start_solve)
        self.solve_button.setStyleSheet('background:#4f46e5;padding:14px;font-weight:700')
        editor.addWidget(self.solve_button); editor.addStretch()
        editor_widget = QWidget(); editor_widget.setLayout(editor)
        scroll = QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(editor_widget); scroll.setMinimumWidth(490)
        root.addWidget(scroll)
        right = QVBoxLayout()
        self.mode = QComboBox(); self.mode.addItems(['3D animation','Text notation']); right.addWidget(self.mode)
        self.stack = QStackedWidget(); self.view = CubeView()
        self.text = QPlainTextEdit(); self.text.setReadOnly(True)
        self.text.setStyleSheet('font-size:24px;line-height:1.6')
        self.stack.addWidget(self.view); self.stack.addWidget(self.text)
        self.mode.currentIndexChanged.connect(self.stack.setCurrentIndex); right.addWidget(self.stack,1)
        self.step_label = QLabel('Enter colors, then find a solution.'); right.addWidget(self.step_label)
        controls = QHBoxLayout()
        self.rewind = QPushButton('Restart'); self.back = QPushButton('◀ Previous'); self.play = QPushButton('Play'); self.next = QPushButton('Next ▶')
        for b in (self.rewind,self.back,self.play,self.next): controls.addWidget(b)
        self.rewind.clicked.connect(self.restart); self.back.clicked.connect(lambda:self.step(-1)); self.next.clicked.connect(lambda:self.step(1)); self.play.clicked.connect(self.toggle_play)
        right.addLayout(controls)
        right.addWidget(QLabel('Animation speed'))
        speed = QSlider(Qt.Orientation.Horizontal); speed.setRange(150,1600); speed.setValue(550)
        speed.valueChanged.connect(lambda value:setattr(self.view,'duration',value/1000)); right.addWidget(speed)
        legend = QLabel("U = up · D = down · L = left · R = right · F = front · B = back\nR: clockwise · R′: counterclockwise · R2: 180°\nTurn direction is viewed looking directly at the named face.")
        legend.setWordWrap(True); right.addWidget(legend)
        root.addLayout(right,1)
        self.status = QLabel(); right.addWidget(self.status)
        self.view.finished.connect(self.move_finished)
        self.refresh()

    def choose(self,face):
        self.selected = face
        self.color_label.setText('Selected: '+face)

    def refresh(self):
        for (f,i),button in self.stickers.items():
            button.setStyleSheet(f'background:{COLORS[self.faces[f][i]]};color:#111827;border-radius:4px;font-weight:700')
            button.setEnabled(i!=4 and not self.view.turn and not (self.job and self.job.isRunning()))
        self.counts.setText('   '.join(f'{f}: {sum(v.count(f) for v in self.faces.values())}/9' for f in FACES))
        busy = bool(self.view.turn or (self.job and self.job.isRunning()))
        self.solve_button.setEnabled(not busy); self.scramble.setEnabled(not busy); self.reset.setEnabled(not busy)
        self.back.setEnabled(not busy and self.index>0); self.next.setEnabled(not busy and self.index<len(self.moves))
        self.rewind.setEnabled(not busy and bool(self.moves)); self.play.setEnabled(bool(self.moves) and not (self.job and self.job.isRunning()))
        if self.moves:
            upcoming = self.moves[self.index] if self.index<len(self.moves) else 'Solved!'
            self.step_label.setText(f'Step {self.index} / {len(self.moves)} · Next: {upcoming}')
        self.play.setText('Pause' if self.playing else 'Play')

    def set_faces(self,faces):
        if self.view.turn: return
        self.playing = False; self.faces = faces; self.moves = []; self.index = 0
        self.view.cube = to_cube(faces); self.view.update(); self.text.clear(); self.status.clear()
        self.step_label.setText('Enter colors, then find a solution.'); self.refresh()

    def paint_sticker(self,face,index):
        if index==4: return
        faces = {f:list(v) for f,v in self.faces.items()}; faces[face][index] = self.selected
        self.set_faces(faces)

    def randomize(self):
        cube = to_cube(solved()); previous = None
        for _ in range(25):
            face = random.choice([f for f in FACES if f != previous]); previous=face
            apply(cube,face+random.choice(['',"'",'2']))
        self.set_faces(from_cube(cube))

    def start_solve(self):
        self.playing = False; self.index=0; self.moves=[]
        self.view.cube = to_cube(self.faces); self.view.update(); self.text.clear()
        self.status.setText('Calculating solution…')
        self.job = SolveJob(self.faces)
        self.job.result.connect(self.solved); self.job.failed.connect(self.failed)
        self.job.finished.connect(self.refresh); self.job.start(); self.refresh()

    def solved(self,moves):
        self.moves = moves; self.index=0
        self.text.setPlainText(' '.join(moves) if moves else 'Already solved!')
        self.status.setText(f'Verified solution: {len(moves)} moves.' if moves else 'Already solved!')
        self.refresh()

    def failed(self,message):
        self.status.setText('Check your colors.'); QMessageBox.warning(self,'Cannot solve cube',message)

    def step(self,direction):
        if self.view.turn: return
        if direction==1 and self.index<len(self.moves): move=self.moves[self.index]
        elif direction==-1 and self.index>0: move=inverse(self.moves[self.index-1])
        else: return
        self.pending=direction; self.view.animate(move); self.refresh()

    def move_finished(self):
        self.index+=self.pending; self.pending=0
        if self.index==len(self.moves): self.playing=False
        self.refresh()
        if self.playing: QTimer.singleShot(200,self.autostep)

    def autostep(self):
        if self.playing: self.step(1)

    def toggle_play(self):
        self.playing=not self.playing
        if self.playing and self.index==len(self.moves) and not self.view.turn: self.restart(); self.playing=True
        if self.playing and not self.view.turn: self.step(1)
        self.refresh()

    def restart(self):
        if self.view.turn: return
        self.playing=False; self.index=0; self.view.cube=to_cube(self.faces); self.view.update(); self.refresh()

    def closeEvent(self,event):
        if self.job and self.job.isRunning():
            self.status.setText('Please wait for the solver to finish before closing.'); event.ignore()
        else: event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet('QWidget{background:#111827;color:#e2e8f0;font-size:13px} QPushButton,QComboBox{background:#253149;padding:8px;border-radius:5px} QPushButton:disabled{color:#64748b} QGroupBox{border:1px solid #334155;border-radius:6px;margin-top:12px;padding-top:12px} QGroupBox::title{subcontrol-origin:margin;left:8px} QPlainTextEdit{background:#0b1220;padding:16px}')
    window = Window(); window.show()
    sys.exit(app.exec())


if __name__ == '__main__': main()
