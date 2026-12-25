"""Checks the Find icon and the folding strip colors. Uses a throwaway home folder."""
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
w = MainWindow()
w.resize(900, 400)
w.show()
assert w.icon_name('Search/Find / Replace…') == 'find'
assert w.icon_name('Search/Replace…') == 'replace'

sample = Path(os.environ['HOME']) / 'hello.py'
sample.write_text('def hello():\n    if True:\n        return "hi"\n\n\nprint(hello())\n')
w.load(str(sample))
e = w.ed()
for theme in list(w.THEMES):
    w.settings['theme'] = theme
    w.applytheme()
    app.processEvents()
    picture = e.viewport().grab().toImage()
    # The strip sits between the line numbers and the text; look far below the last line.
    x = e.marginWidth(0) + e.marginWidth(1) + e.marginWidth(2) // 2
    strip = {picture.pixelColor(x + dx, picture.height() - 20 + dy).name() for dx in (0, 1) for dy in (0, 1)}
    paper = w.THEMES[theme][1].lower()
    assert strip == {QColor(paper).name()}, (theme, strip, paper)
    # The fold line beside line 4 must show up against the strip.
    y = int(e.SendScintilla(e.SCI_POINTYFROMPOSITION, 0, e.positionFromLineIndex(3, 0))) + 6
    left = e.marginWidth(0) + e.marginWidth(1)
    line = {picture.pixelColor(left + dx, y).name() for dx in range(e.marginWidth(2))}
    assert any(abs(QColor(c).lightness() - QColor(paper).lightness()) > 100 for c in line), (theme, line)
    if len(sys.argv) > 1:
        w.grab().save(f'{sys.argv[1]}-{theme.replace(" ", "-")}.png')
print('OK: the Find icon and folding strip are right')
