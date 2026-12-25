"""Opens real windows and checks that unsaved text comes back, whichever window closes last. Uses a throwaway home folder."""
import os, sys, tempfile, unittest
os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['HOME'] = tempfile.mkdtemp()
os.environ.pop('XDG_CONFIG_HOME', None)
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src', 'tuxpad')
sys.path.insert(0, SRC)
from common import *
from window import MainWindow

app = QApplication(sys.argv)
HOME = Path(os.environ['HOME'])
CHILD = '''
import sys
sys.path.insert(0, sys.argv[1])
from common import *
from window import MainWindow
app = QApplication(sys.argv)
w = MainWindow()
w.new('typed before the crash', modified=True)
w.snapshot()
print('ready', flush=True)
sys.stdin.read()
'''

def tabs(w):
    return [w_t.widget(i) for w_t in w.groups for i in range(w_t.count())]

def texts(w):
    return [e.text() for e in tabs(w)]

def write(w, text):
    w.new(text, modified=True)

class Sessions(unittest.TestCase):
    def setUp(self):
        self.windows = []
        for p in ROOT.glob('session*'):
            p.unlink()

    def tearDown(self):
        for w in self.windows:
            w.close()

    def window(self):
        w = MainWindow()
        self.windows.append(w)
        return w

    def test_one_window_gets_its_text_back(self):
        a = self.window()
        write(a, 'only notes')
        a.close()
        self.assertIn('only notes', texts(self.window()))

    def test_both_windows_get_their_text_back(self):
        for first in (0, 1):
            with self.subTest(closed_first=first):
                self.setUp()
                pair = [self.window(), self.window()]
                write(pair[0], 'notes A')
                write(pair[1], 'notes B')
                pair[first].close()
                pair[1 - first].close()
                got = texts(self.window())
                self.assertEqual((got.count('notes A'), got.count('notes B')), (1, 1), got)
                self.tearDown()

    def test_opening_a_file_while_running_keeps_unsaved_text(self):
        a = self.window()
        write(a, 'before')
        a.snapshot()
        f = HOME / 'clicked.txt'
        f.write_text('from the file manager')
        b = self.window()
        b.load(str(f))
        write(a, 'after')
        a.close()
        b.close()
        got = texts(self.window())
        self.assertEqual([got.count(t) for t in ('before', 'after', 'from the file manager')], [1, 1, 1], got)

    def test_closed_window_is_not_overwritten_while_another_stays_open(self):
        a, b = self.window(), self.window()
        write(b, 'notes B')
        b.close()
        a.snapshot()
        c = self.window()
        self.assertIn('notes B', texts(c))
        a.snapshot()
        c.close()
        a.close()
        self.assertEqual(texts(self.window()).count('notes B'), 1)

    def test_text_discarded_after_recovery_stays_gone(self):
        a, b = self.window(), self.window()
        write(b, 'notes B')
        b.close()
        a.close()
        c = self.window()
        for e in tabs(c):
            e.setModified(False)
        t = c.groups[0]
        t.setCurrentIndex(texts(c).index('notes B'))
        c.closecurrent()
        c.close()
        self.assertNotIn('notes B', texts(self.window()))

    def test_windows_do_not_pile_up_blank_tabs(self):
        for _ in range(3):
            a, b = self.window(), self.window()
            a.close()
            b.close()
        self.assertEqual(texts(self.window()), [''])

    def test_second_window_keeps_the_look(self):
        a = self.window()
        a.font.setPointSize(19)
        a.snapshot()
        self.assertEqual(self.window().font.pointSize(), 19)

    def test_crashed_window_is_recovered(self):
        a = self.window()
        child = subprocess.Popen([sys.executable, '-c', CHILD, SRC], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.assertEqual(child.stdout.readline().strip(), 'ready')
        self.assertNotIn('typed before the crash', texts(self.window()))
        child.kill()
        child.communicate()
        a.close()
        self.assertIn('typed before the crash', texts(self.window()))

    def test_session_file_from_an_older_version(self):
        f = HOME / 'saved.txt'
        f.write_text('on disk')
        STATE.write_text(json.dumps({'dark': False, 'font': QFont('Monospace', 15).toString(), 'tabs': [
            {'path': None, 'encoding': 'utf-8', 'text': 'old notes', 'modified': True},
            {'path': str(f), 'encoding': 'utf-8', 'text': None, 'modified': False}]}))
        w = self.window()
        self.assertEqual(texts(w), ['old notes', 'on disk'])
        self.assertEqual([e.isModified() for e in tabs(w)], [True, False])
        self.assertEqual(w.font.pointSize(), 15)

    def test_unreadable_extra_session_is_kept_and_does_not_block_the_rest(self):
        a = self.window()
        write(a, 'good notes')
        a.close()
        bad = ROOT / 'session-bad.json'
        bad.write_text('{"tabs": [{"text": "half a fi')
        self.assertIn('good notes', texts(self.window()))
        self.assertTrue(bad.exists())

if __name__ == '__main__':
    unittest.main()
