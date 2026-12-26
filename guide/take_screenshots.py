#!/usr/bin/env python3
"""Takes the pictures of TuxPad's window for the user guide, using the real program.

Run:  python3 guide/take_screenshots.py
It needs what TuxPad needs (PyQt6 and QScintilla) and the Inter and DejaVu fonts (fonts-inter, fonts-dejavu).
It uses a throwaway home folder, so your own settings are not touched. The pictures of the Find / Replace,
Appearance and Syntax colors windows (find.png, appearance.png, syntax-colors.png) are not made here.
"""
import os
import sys
import tempfile
from pathlib import Path

os.environ.update(QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR='2', HOME=tempfile.mkdtemp())
os.environ.pop('XDG_CONFIG_HOME', None)
sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / 'guide/images'
sys.path.insert(0, str(ROOT / 'src/tuxpad'))

from PyQt6.QtCore import QPoint, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter
from PyQt6.QtWidgets import QApplication, QLineEdit, QMenu

import tools
import updates
from window import MainWindow

CODE = '''"""Tiny to-do list helper."""
import json
from pathlib import Path

TASKS_FILE = Path.home() / "tasks.json"


class TaskList:
    def __init__(self):
        self.tasks = []
        # Load saved tasks if the file exists
        if TASKS_FILE.exists():
            self.tasks = json.loads(TASKS_FILE.read_text())

    def add(self, title, urgent=False):
        self.tasks.append({"title": title, "urgent": urgent, "done": False})
        self.save()

    def finish(self, number):
        self.tasks[number]["done"] = True
        self.save()

    def save(self):
        TASKS_FILE.write_text(json.dumps(self.tasks, indent=2))


def show(tasks):
    for i, task in enumerate(tasks.tasks, start=1):
        mark = "x" if task["done"] else " "
        print(f"{i}. [{mark}] {task['title']}")


if __name__ == "__main__":
    todo = TaskList()
    todo.add("Water the plants")
    show(todo)
'''
LETTER = '''Dear Maria,

I have a suprise for you! We are coming to visit on Saturday.
I am realy looking forward to it.

See you soon,
Sam
'''
SHOPPING = 'Shopping list\n- coffee\n- oat milk\n- printer filament (PLA, black)\n- batteries (AA)\n- stamps\n'

# Where the numbered spots go on the first picture.
SPOTS = [(760, 11), (948, 42), (640, 84), (14, 330), (900, 380), (900, 623)]


def settle():
    for _ in range(5):
        app.processEvents()


def save(picture, name):
    picture.save(str(IMAGES / name))
    print('Saved', name)


def add_numbers(picture):
    painter = QPainter(picture)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    font = QFont('DejaVu Sans')
    font.setBold(True)
    font.setPixelSize(12)
    painter.setFont(font)
    for number, (x, y) in enumerate(SPOTS, 1):
        circle = QRectF(x - 10, y - 10, 20, 20)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#e8590c'))
        painter.drawEllipse(circle)
        painter.setPen(QColor('white'))
        painter.drawText(circle, Qt.AlignmentFlag.AlignCenter, str(number))
    painter.end()
    return picture


app = QApplication(sys.argv)
app.setStyle('Fusion')
font = QFont('Inter')
font.setPointSize(9)
app.setFont(font)
updates.Updates.look = lambda self, asked=False: None
tools.QIcon = lambda path: QIcon(str(ROOT / 'packaging/icons/tuxpad-512x512.png'))     # the installed icon

window = MainWindow()
window.resize(1040, 640)
window.show()
window.new(CODE, '/home/demo/Documents/todo.py')
window.closetab(window.active, 0)       # the empty tab it starts with
window.new(SHOPPING, '/home/demo/Documents/shopping.txt', modified=True)
code, shopping = window.active.widget(0), window.active.widget(1)
window.active.setCurrentIndex(0)
code.setCursorPosition(12, 20)
code.setFocus()
settle()
save(window.grab(), 'theme-classic.png')
save(add_numbers(window.grab()), 'tour.png')

window.settings['theme'] = 'TuxPad Midnight'
window.applytheme()
settle()
save(window.grab(), 'theme-midnight.png')
window.settings['theme'] = 'TuxPad Classic'
window.applytheme()

window.active.setCurrentIndex(1)
shopping.setCursorPosition(5, 0)
window.movesplit()
window.split.setSizes([520, 520])
settle()
save(window.grab(), 'split-view.png')


def with_menu(menu, at):
    """The window with a menu open, as it looks on screen."""
    menu.popup(window.mapToGlobal(at))
    settle()
    picture = window.grab()
    painter = QPainter(picture)
    painter.drawPixmap(at, menu.grab())
    painter.end()
    menu.close()
    return picture


def grab_dialog(open_it, name, prepare=lambda dialog: None):
    def grab():
        dialog = app.activeModalWidget()
        prepare(dialog)
        settle()
        save(dialog.grab(), name)
        dialog.reject()
    QTimer.singleShot(300, grab)
    open_it()


# Spell check, the tab menu and the function search
window.resize(760, 420)
window.new(LETTER, '/home/demo/Documents/letter.txt')
letter = window.ed()
letter.setFocus()
window.split.setSizes([0, 760])
settle()
window.underline(letter)
position = letter.positionFromLineIndex(2, 12)
menu = QMenu(window)
for label in ('Undo', 'Redo', 'Cut'):
    menu.addAction(label).setEnabled(False)
window.spelling_menu(letter, menu, position)
corner = letter.mapTo(window, QPoint(letter.SendScintilla(letter.SCI_POINTXFROMPOSITION, 0, position), letter.SendScintilla(letter.SCI_POINTYFROMPOSITION, 0, position) + 18))
save(with_menu(menu, corner), 'spelling.png')
grab_dialog(window.check_spelling, 'check-spelling.png')
grab_dialog(window.find_function, 'find-function.png', lambda dialog: dialog.findChild(QLineEdit).setText('date'))


def grab_about():
    dialog = app.activeModalWidget()
    save(dialog.grab(), 'about.png')
    dialog.reject()


QTimer.singleShot(300, grab_about)
window.about()
