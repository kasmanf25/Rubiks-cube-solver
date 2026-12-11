"""Desktop cube tutor. Qt paints projected 3D sticker geometry without OpenGL."""
import json
import math
import os
import random
import sys
import time
from PySide6.QtCore import Qt, QTimer, QPointF, QThread, Signal, QEvent, QStandardPaths
from PySide6.QtGui import QColor, QPainter, QPolygonF, QPen
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QHBoxLayout,
    QVBoxLayout, QGridLayout, QLabel, QPushButton, QComboBox, QSlider,
    QPlainTextEdit, QStackedWidget, QGroupBox, QMessageBox, QScrollArea, QFrame,
    QListWidget, QListWidgetItem)
from core import COLORS, FACES, solved, to_cube, from_cube, apply, inverse, solve
import cube2


HELP_3X3 = ('Choose a color, then click stickers.\nCenters stay fixed. Hold your real cube\n'
            'with white U above green F. Each grid\nis viewed directly from outside its face.')
HELP_2X2 = ('Choose a color, then click stickers.\nHold your real 2×2 with white U above\n'
            'green F. Each grid is viewed directly\nfrom outside its face.')


def best_times_file():
    """Where confirmed solve times are persisted (per-user config dir)."""
    d = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppConfigLocation)
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, 'best_times.json')


def load_best_times(path=None):
    """Read saved solve times, best first; an unreadable file means none."""
    try:
        with open(path or best_times_file(), encoding='utf-8') as fh:
            return sorted(float(t) for t in json.load(fh))
    except (OSError, ValueError, TypeError):
        return []


def save_best_times(times, path=None):
    with open(path or best_times_file(), 'w', encoding='utf-8') as fh:
        json.dump(sorted(float(t) for t in times), fh)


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
        self.size = 3
        self.faces = solved()
        self.cube = to_cube(self.faces)
        self.pieces = []
        self.yaw, self.pitch = -.55, .4
        self.drag = None
        self.turn = None
        self.duration = .55
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.tick)

    def load(self, faces, size=3):
        """Point the view at a facelet state of the given cube size."""
        self.size = size
        self.faces = {f: list(v) for f, v in faces.items()}
        if size == 3:
            self.cube = to_cube(self.faces)
        else:
            self.cube = None
            self.pieces = cube2.pieces2(self.faces)
        self.update()

    def _pieces(self):
        return self.cube.pieces if self.size == 3 else self.pieces

    def animate(self, move):
        if self.turn:
            return
        self.turn = (move, time.monotonic())
        self.timer.start()
        self.update()

    def tick(self):
        if self.turn and time.monotonic()-self.turn[1] >= self.duration:
            move = self.turn[0]
            if self.size == 3:
                apply(self.cube, move)
            else:
                cube2.apply2(self.faces, move)
                self.pieces = cube2.pieces2(self.faces)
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
        # Per-size shell geometry: 3x3 stickers sit on a -1.5..1.5 shell with
        # small facelets; 2x2 corners at +-1 carry full-face stickers on a
        # -2..2 shell (reach 2, sticker half-width 1) scaled to match.
        reach, sticker, fit = (1.5,.45,1.0) if self.size == 3 else (2.0,1.0,.75)
        scale = min(self.width(),self.height())*.18*fit
        for piece in self._pieces():
            pos = [piece.pos.x,piece.pos.y,piece.pos.z]
            for axis,color in enumerate(piece.colors):
                if color is None:
                    continue
                normal = [0,0,0]; normal[axis] = pos[axis]
                a,b = [i for i in range(3) if i != axis]
                points = []
                for da,db in ((-sticker,-sticker),(sticker,-sticker),(sticker,sticker),(-sticker,sticker)):
                    point = list(pos)
                    point[axis] *= reach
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

    def __init__(self, faces, size=3):
        super().__init__()
        self.faces = {f:list(v) for f,v in faces.items()}
        self.size = size

    def run(self):
        try:
            if self.size == 2:
                self.result.emit(cube2.solve(self.faces))
            else:
                self.result.emit(solve(self.faces))
        except Exception as exc:
            self.failed.emit(str(exc))


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Rubik’s Cube Solver')
        self.resize(1240,820)
        self.size = 3
        self.faces = solved()
        self.moves = []
        self.index = 0
        self.pending = 0
        self.playing = False
        self.job = None
        self.selected = 'U'
        # Speedcubing timer state: idle -> holding (>=1s) -> running -> idle.
        self.timer_state = 'idle'
        self.hold_at = 0.0
        self.run_at = 0.0
        self.clock_tick = QTimer(self)
        self.clock_tick.setInterval(30)
        self.clock_tick.timeout.connect(self.update_clock)
        self.confirming = False
        self.best_times = load_best_times()
        QApplication.instance().installEventFilter(self)
        self.pages = QStackedWidget()
        self.pages.currentChanged.connect(self.page_changed)
        self.setCentralWidget(self.pages)
        self.pages.addWidget(self.build_menu())
        self.pages.addWidget(self.build_solver())
        self.pages.addWidget(self.build_timer())
        self.pages.addWidget(self.build_best_times())

    def build_menu(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.addStretch(1)
        title = QLabel('RUBIK’S CUBE')
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet('font-size:44px;font-weight:800;letter-spacing:2px')
        layout.addWidget(title)
        subtitle = QLabel('Main menu — choose what you want to do')
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet('color:#94a3b8;font-size:15px')
        layout.addWidget(subtitle)
        layout.addSpacing(28)
        for name, blurb, index in (
                ('Rubik’s Cube Solver', '3×3 & 2×2 · enter colors · watch the solution in 3D', 1),
                ('Timer', 'hold space ≥1s · release to start · space to stop', 2),
                ('Best times', 'confirmed solves · sorted, best first', 3)):
            button = QPushButton(name + '\n' + blurb)
            button.setFixedSize(440, 84)
            button.setStyleSheet('text-align:left;padding-left:24px;font-size:15px;font-weight:600')
            button.clicked.connect(lambda checked=False,i=index:self.pages.setCurrentIndex(i))
            row = QHBoxLayout(); row.addStretch(); row.addWidget(button); row.addStretch()
            layout.addLayout(row)
            layout.addSpacing(6)
        layout.addStretch(2)
        return page

    def build_best_times(self):
        """Best times page: confirmed solves only, sorted with the best first."""
        page = QWidget()
        layout = QVBoxLayout(page)
        header = QHBoxLayout()
        menu_button = QPushButton('← Menu'); menu_button.setFixedWidth(96)
        menu_button.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        header.addWidget(menu_button); header.addStretch()
        layout.addLayout(header)
        heading = QLabel('BEST TIMES')
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setStyleSheet('font-size:32px;font-weight:700')
        layout.addWidget(heading)
        self.best_label = QLabel('')
        self.best_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.best_label.setStyleSheet('color:#94a3b8;font-size:15px')
        layout.addWidget(self.best_label)
        layout.addSpacing(20)
        self.best_list = QListWidget()
        self.best_list.setFixedWidth(320)
        row = QHBoxLayout(); row.addStretch(); row.addWidget(self.best_list); row.addStretch()
        layout.addLayout(row)
        layout.addStretch(2)
        return page

    def page_changed(self, index):
        if index == 3:
            self.refresh_best_times()

    def refresh_best_times(self):
        """Redraw the saved-times list and the summary line above it."""
        self.best_list.clear()
        for i, t in enumerate(self.best_times, 1):
            item = QListWidgetItem(f'{i}.  {t:.2f} s')
            if i == 1:
                font = item.font(); font.setBold(True); item.setFont(font)
                item.setForeground(QColor('#38bdf8'))
            self.best_list.addItem(item)
        if self.best_times:
            self.best_label.setText(f'Best: {self.best_times[0]:.2f} s · '
                                    f'{len(self.best_times)} confirmed solve(s) saved')
        else:
            self.best_label.setText('No confirmed solves yet — stop the timer and answer '
                                    '"Solved!" to save a time.')

    def build_timer(self):
        """Speedcubing timer page: hold Space >= 1 s, release to start, Space to stop."""
        page = QWidget()
        layout = QVBoxLayout(page)
        header = QHBoxLayout()
        menu_button = QPushButton('← Menu'); menu_button.setFixedWidth(96)
        menu_button.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        header.addWidget(menu_button); header.addStretch()
        layout.addLayout(header)
        heading = QLabel('TIMER')
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.setStyleSheet('font-size:32px;font-weight:700')
        layout.addWidget(heading)
        blurb = QLabel('Hold Space for at least 1 second, then release to start.\n'
                       'Press Space again to stop and record the solve.')
        blurb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        blurb.setStyleSheet('color:#94a3b8')
        layout.addWidget(blurb)
        layout.addStretch(1)
        self.time_label = QLabel('0.00 s')
        self.time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.time_label.setStyleSheet('font-size:96px;font-weight:800;letter-spacing:2px')
        layout.addWidget(self.time_label)
        self.timer_status = QLabel('Ready — hold Space when you are set.')
        self.timer_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.timer_status.setStyleSheet('color:#94a3b8;font-size:15px')
        layout.addWidget(self.timer_status)
        layout.addSpacing(28)
        # Activation indicator: a rectangle that grows until it fills the box
        # while Space is held for the one-second arm time.
        self.hold_box = QFrame()
        self.hold_box.setFixedSize(140,140)
        self.hold_box.setStyleSheet('border:2px solid #94a3b8;border-radius:10px')
        box = QVBoxLayout(self.hold_box)
        box.setContentsMargins(0,0,0,0)
        self.hold_fill = QFrame()
        self.hold_fill.setFixedSize(0,0)
        self.hold_fill.setStyleSheet('background:#38bdf8;border-radius:8px')
        box.addWidget(self.hold_fill, 0, Qt.AlignmentFlag.AlignCenter)
        row = QHBoxLayout(); row.addStretch(); row.addWidget(self.hold_box); row.addStretch()
        layout.addLayout(row)
        layout.addStretch(2)
        return page

    def space_down(self):
        """Space press: arm the hold, or stop a running solve."""
        if self.timer_state == 'idle':
            self.timer_state = 'holding'
            self.hold_at = time.monotonic()
            self.set_hold_progress(0)
            self.clock_tick.start()
            self.timer_status.setText('Keep holding… release after 1.00 s to start.')
        elif self.timer_state == 'running':
            elapsed = time.monotonic() - self.run_at
            self.timer_state = 'idle'
            self.clock_tick.stop()
            self.set_hold_progress(0)
            self.time_label.setText(f'{elapsed:.2f} s')
            self.confirm_solve(elapsed)

    def confirm_solve(self, elapsed):
        """Ask whether the solve was completed; only confirmed times are saved."""
        self.confirming = True
        try:
            answer = QMessageBox.question(self, 'Solved the cube?',
                    f'Time: {elapsed:.2f} s.\nDid you solve the cube?',
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.Yes)
        finally:
            self.confirming = False
        if answer == QMessageBox.StandardButton.Yes:
            self.save_time(elapsed)
        else:
            self.timer_status.setText('Not saved — failed solve discarded.')

    def save_time(self, elapsed):
        """Persist a confirmed solve and refresh the Best times page."""
        self.best_times = sorted(self.best_times + [elapsed])
        save_best_times(self.best_times)
        self.refresh_best_times()
        self.timer_status.setText(f'Saved {elapsed:.2f} s to Best times.')

    def space_up(self):
        """Space release: a hold of at least 1 s starts the solve, less cancels."""
        if self.timer_state == 'holding':
            held = time.monotonic() - self.hold_at
            if held >= 1.0:
                self.timer_state = 'running'
                self.run_at = time.monotonic()
                self.set_hold_progress(1)
                self.timer_status.setText('Timing — press Space to stop.')
            else:
                self.timer_state = 'idle'
                self.clock_tick.stop()
                self.set_hold_progress(0)
                self.time_label.setText('0.00 s')
                self.timer_status.setText('Too short — hold Space for at least 1 s before releasing.')

    def update_clock(self):
        """Refresh the readout and the activation rectangle while holding/running."""
        if self.timer_state == 'holding':
            held = time.monotonic() - self.hold_at
            self.time_label.setText(f'{held:.2f} s')
            self.set_hold_progress(held)
        elif self.timer_state == 'running':
            self.time_label.setText(f'{time.monotonic() - self.run_at:.2f} s')

    def set_hold_progress(self, held):
        """Grow the indicator rectangle: held seconds of the 1 s arm time."""
        side = int(round(min(1.0, max(0.0, held)) * 136))
        self.hold_fill.setFixedSize(side, side)

    def eventFilter(self, obj, event):
        """App-wide Space key handling, but only while the timer page is open."""
        if event.type() in (QEvent.KeyPress, QEvent.KeyRelease) and event.key() == Qt.Key_Space:
            if self.confirming:
                return True  # swallow: a reflex Space must not confirm or re-arm
            if not event.isAutoRepeat() \
                    and self.isVisible() and self.pages.currentIndex() == 2:
                if event.type() == QEvent.KeyPress:
                    self.space_down()
                else:
                    self.space_up()
                return True
        return super().eventFilter(obj, event)

    def build_solver(self):
        header = QHBoxLayout()
        menu_button = QPushButton('← Menu'); menu_button.setFixedWidth(96)
        menu_button.clicked.connect(lambda: self.pages.setCurrentIndex(0))
        header.addWidget(menu_button); header.addStretch()
        root = QHBoxLayout()
        editor = QVBoxLayout()
        self.editor_title = QLabel('RUBIK’S CUBE\nColor editor'); self.editor_title.setStyleSheet('font-size:24px;font-weight:700')
        editor.addWidget(self.editor_title)
        self.helptext = QLabel(HELP_3X3); self.helptext.setWordWrap(True)
        editor.addWidget(self.helptext)
        size_row = QHBoxLayout()
        size_row.addWidget(QLabel('Cube size:'))
        self.size_combo = QComboBox()
        self.size_combo.addItems(['3×3 (classic)', '2×2 (pocket cube)'])
        self.size_combo.currentIndexChanged.connect(self.change_size)
        size_row.addWidget(self.size_combo); size_row.addStretch()
        editor.addLayout(size_row)
        palette = QHBoxLayout()
        for face in FACES:
            button = QPushButton(face)
            button.setFixedSize(44,40)
            button.setStyleSheet(f'background:{COLORS[face]};color:#111827;font-weight:700')
            button.clicked.connect(lambda checked=False,f=face:self.choose(f))
            palette.addWidget(button)
        editor.addLayout(palette)
        self.color_label = QLabel('Selected: U (white)'); editor.addWidget(self.color_label)
        self.net_layout = QVBoxLayout()
        editor.addLayout(self.net_layout)
        self.rebuild_net()
        self.counts = QLabel(); editor.addWidget(self.counts)
        actions = QHBoxLayout()
        self.reset = QPushButton('Reset colors'); self.scramble = QPushButton('Random scramble')
        self.reset.clicked.connect(self.reset_colors)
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
        speed = QSlider(Qt.Orientation.Horizontal); speed.setRange(150,1600); speed.setValue(1200)
        speed.valueChanged.connect(lambda value:setattr(self.view,'duration',(speed.minimum()+speed.maximum()-value)/1000)); right.addWidget(speed)
        legend = QLabel("U = up · D = down · L = left · R = right · F = front · B = back\nR: clockwise · R′: counterclockwise · R2: 180°\nTurn direction is viewed looking directly at the named face.")
        legend.setWordWrap(True); right.addWidget(legend)
        root.addLayout(right,1)
        self.status = QLabel(); right.addWidget(self.status)
        self.view.finished.connect(self.move_finished)
        page = QWidget(); layout = QVBoxLayout(page)
        layout.addLayout(header); layout.addLayout(root)
        self.refresh()
        return page

    def rebuild_net(self):
        """Recreate the sticker-entry grid for the current cube size (9 or 4 stickers per face)."""
        def clear(layout):
            # The net lives in a nested QGridLayout, so recurse: takeAt().widget()
            # is None for layout items and would otherwise leave the old groups on screen.
            while layout.count():
                item = layout.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.setParent(None)
                    widget.deleteLater()
                elif item.layout() is not None:
                    clear(item.layout())
                    item.layout().deleteLater()
        clear(self.net_layout)
        self.stickers = {}
        per, cols = (9, 3) if self.size == 3 else (4, 2)
        net = QGridLayout()
        for face,(row,col) in {'U':(0,1),'L':(1,0),'F':(1,1),'R':(1,2),'B':(1,3),'D':(2,1)}.items():
            group = QGroupBox(face); grid = QGridLayout(group); grid.setSpacing(2)
            for i in range(per):
                button = QPushButton(face if self.size == 3 and i == 4 else '')
                button.setFixedSize(28,28)
                button.clicked.connect(lambda checked=False,f=face,n=i:self.paint_sticker(f,n))
                grid.addWidget(button,i//cols,i%cols)
                self.stickers[face,i] = button
            net.addWidget(group,row,col)
        # Center the net at its preferred width: without the side stretches the
        # wide editor panel stretches the grid columns and the fixed-size
        # stickers end up with gaps between them.
        row = QHBoxLayout(); row.addStretch(1); row.addLayout(net); row.addStretch(1)
        col = QVBoxLayout(); col.addStretch(1); col.addLayout(row); col.addStretch(1)
        self.net_layout.addLayout(col)

    def change_size(self,index):
        """Switch between the 3x3 and 2x2 editors (done before entering colors)."""
        if self.view.turn:
            self.size_combo.blockSignals(True)
            self.size_combo.setCurrentIndex(0 if self.size == 3 else 1)
            self.size_combo.blockSignals(False)
            return
        self.size = 2 if index == 1 else 3
        self.faces = cube2.solved2() if self.size == 2 else solved()
        self.playing = False; self.moves = []; self.index = 0; self.pending = 0
        self.view.load(self.faces, self.size)
        self.text.clear(); self.status.clear()
        self.editor_title.setText('POCKET CUBE\n2×2 color editor' if self.size == 2 else 'RUBIK’S CUBE\nColor editor')
        self.helptext.setText(HELP_2X2 if self.size == 2 else HELP_3X3)
        self.rebuild_net()
        self.step_label.setText('Enter colors, then find a solution.')
        self.refresh()

    def choose(self,face):
        self.selected = face
        self.color_label.setText('Selected: '+face)

    def refresh(self):
        for (f,i),button in self.stickers.items():
            button.setStyleSheet(f'background:{COLORS[self.faces[f][i]]};color:#111827;border-radius:4px;font-weight:700')
            button.setEnabled(i!=4 and not self.view.turn and not (self.job and self.job.isRunning()))
        total = 9 if self.size == 3 else 4
        self.counts.setText('   '.join(f'{f}: {sum(v.count(f) for v in self.faces.values())}/{total}' for f in FACES))
        busy = bool(self.view.turn or (self.job and self.job.isRunning()))
        self.solve_button.setEnabled(not busy); self.scramble.setEnabled(not busy); self.reset.setEnabled(not busy)
        self.size_combo.setEnabled(not busy)
        self.back.setEnabled(not busy and self.index>0); self.next.setEnabled(not busy and self.index<len(self.moves))
        self.rewind.setEnabled(not busy and bool(self.moves)); self.play.setEnabled(bool(self.moves) and not (self.job and self.job.isRunning()))
        if self.moves:
            upcoming = self.moves[self.index] if self.index<len(self.moves) else 'Solved!'
            self.step_label.setText(f'Step {self.index} / {len(self.moves)} · Next: {upcoming}')
        self.play.setText('Pause' if self.playing else 'Play')

    def set_faces(self,faces):
        if self.view.turn: return
        self.playing = False; self.faces = faces; self.moves = []; self.index = 0
        self.view.load(faces, self.size); self.text.clear(); self.status.clear()
        self.step_label.setText('Enter colors, then find a solution.'); self.refresh()

    def paint_sticker(self,face,index):
        if self.size == 3 and index == 4: return
        faces = {f:list(v) for f,v in self.faces.items()}; faces[face][index] = self.selected
        self.set_faces(faces)

    def reset_colors(self):
        """Restore solved colors for the current cube size (a 3x3 reset would
        give the 2x2 editor 54 facelets and 9/4 color counts)."""
        self.set_faces(cube2.solved2() if self.size == 2 else solved())

    def randomize(self):
        if self.size == 2:
            faces = cube2.solved2(); cube2.scramble2(faces)
            self.set_faces(faces)
            return
        cube = to_cube(solved()); previous = None
        for _ in range(25):
            face = random.choice([f for f in FACES if f != previous]); previous=face
            apply(cube,face+random.choice(['',"'",'2']))
        self.set_faces(from_cube(cube))

    def start_solve(self):
        self.playing = False; self.index=0; self.moves=[]
        self.view.load(self.faces, self.size); self.text.clear()
        self.status.setText('Calculating solution…')
        self.job = SolveJob(self.faces, self.size)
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
        self.playing=False; self.index=0; self.view.load(self.faces, self.size); self.refresh()

    def closeEvent(self,event):
        if self.job and self.job.isRunning():
            self.status.setText('Please wait for the solver to finish before closing.'); event.ignore()
        else: event.accept()


APP_STYLE = 'QWidget{background:#111827;color:#e2e8f0;font-size:13px} QPushButton,QComboBox{background:#253149;padding:8px;border-radius:5px} QPushButton:disabled{color:#64748b} QGroupBox{border:1px solid #334155;border-radius:6px;margin-top:12px;padding-top:12px} QGroupBox::title{subcontrol-origin:margin;left:8px} QPlainTextEdit{background:#0b1220;padding:16px}'


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet(APP_STYLE)
    window = Window(); window.show()
    sys.exit(app.exec())


if __name__ == '__main__': main()
