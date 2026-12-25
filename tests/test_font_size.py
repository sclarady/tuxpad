"""Opens the real window and checks the font size button. Uses a throwaway home folder."""
import os, sys, tempfile
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['HOME'] = tempfile.mkdtemp()
os.environ.pop('XDG_CONFIG_HOME', None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'tuxpad'))
from common import *
import updates
updates.Updates.look = lambda self, asked=False: None
from window import MainWindow

app = QApplication(sys.argv)
KEY = 'View/Font size'
w = MainWindow()
w.show()

def pick(window, text):
    menu = window.actionsmap()[KEY].menu()
    menu.aboutToShow.emit()
    next(a for a in menu.actions() if a.text() == text).trigger()

def checked(window):
    menu = window.actionsmap()[KEY].menu()
    menu.aboutToShow.emit()
    return [a.text() for a in menu.actions() if a.isChecked()]

action = w.actionsmap()[KEY]
button = w.bar.widgetForAction(action)
assert button is not None and not action.icon().isNull()
assert button.popupMode() == QToolButton.ToolButtonPopupMode.InstantPopup
assert checked(w) == ['11'] and '11' in action.toolTip()

plain = w.ed()
sample = Path(os.environ['HOME']) / 'hello.py'
sample.write_text('def hello():\n    return "hi"\n')
w.load(str(sample))
code = w.ed()
code.zoomIn(3)
margin = code.marginWidth(0)
pick(w, '24')
assert w.font.pointSize() == 24 and checked(w) == ['24'] and '24' in action.toolTip()
S = Qsci.QsciScintilla
for e in (plain, code):
    assert e.SendScintilla(S.SCI_GETZOOM) == 0
    assert e.SendScintilla(S.SCI_STYLEGETSIZE, S.STYLE_LINENUMBER) == 24
assert plain.font().pointSize() == 24 and code.lex.font(5).pointSize() == 24
assert code.marginWidth(0) > margin
assert not code.isModified()
if len(sys.argv) > 1:
    w.resize(1100, 500)
    w.grab().save(sys.argv[1])

QInputDialog.getInt = lambda *a, **k: (13, True)
pick(w, 'Other size…')
assert w.font.pointSize() == 13 and checked(w) == ['Other size…']
QInputDialog.getInt = lambda *a, **k: (50, False)
pick(w, 'Other size…')
assert w.font.pointSize() == 13

w.settings['toolbar_items'] = ['File/New']
w.build_toolbar()
assert w.bar.widgetForAction(action) is None
w.settings.pop('toolbar_items')
w.close()
again = MainWindow()
assert again.font.pointSize() == 13 and '13' in again.actionsmap()[KEY].toolTip()
print('OK: the font size button works')
