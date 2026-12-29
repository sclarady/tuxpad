"""Opens the real window and checks the new-version bar. Uses a throwaway home folder and no internet."""
import os, sys, tempfile
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['HOME'] = tempfile.mkdtemp()
os.environ.pop('XDG_CONFIG_HOME', None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'tuxpad'))
from common import *
from PyQt6.QtTest import QTest
import version
from window import MainWindow

app = QApplication(sys.argv)
said, opened = [], []
QMessageBox.information = lambda *a: said.append(a[2])
import update_now
update_now.open_page = lambda: opened.append(update_now.PAGE)      # run from here, not from the .deb
w = MainWindow()
w.show()

def answer(latest, asked=True):
    def fetch():
        if not latest:
            raise OSError('offline')
        return latest
    w.updates.fetch = fetch
    w.updates.look(asked)
    QTest.qWait(200)

def button(text):
    return next(b for b in w.update_bar.findChildren(QPushButton) if b.text() == text)

answer('99.0', False)
assert w.update_bar.isVisible() and '99.0 is available' in w.update_bar.findChild(QLabel).text()
if len(sys.argv) > 1:
    w.grab().save(sys.argv[1])
button('Download').click()
assert opened == ['https://github.com/sclarady/tuxpad/releases/latest']
answer('99.0')
assert len([b for b in w.findChildren(QToolBar) if b.objectName() == 'updateBar' and b.isVisible()]) == 1
button('Skip this version').click()
assert w.update_bar is None
answer(version.VERSION)
answer('')
assert 'newest version' in said[0] and "Couldn't check" in said[1] and len(said) == 2, said
answer('99.1')
actions = w.actionsmap()
assert 'Help/Check for a new version' in actions
actions['Help/Tell me about new versions'].trigger()
assert not w.updates.on and w.update_bar is None
w.close()
again = MainWindow()
assert not again.updates.on
print('OK: the new-version bar works')
