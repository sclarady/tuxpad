"""TuxPad documents operations."""
from common import *
import sessions

class Editor(Qsci.QsciScintilla):
    """An editor that can be marked as unsaved. QScintilla itself ignores setModified(True)."""
    unsaved = False

    def isModified(self):
        return self.unsaved or super().isModified()

    def setModified(self, modified):
        self.unsaved = modified
        super().setModified(modified)
        self.modificationChanged.emit(modified)

def _base_new(self, text='', path=None, encoding='utf-8', modified=False, group=None):
    t = group or self.active
    e = Editor()
    e.path = path
    e.encoding = encoding
    e.setUtf8(True)
    e.setFont(self.font)
    e.setMarginsFont(self.font)
    e.setMarginLineNumbers(0, True)
    e.setMarginWidth(0, '000000')
    e.setFolding(Qsci.QsciScintilla.FoldStyle.BoxedTreeFoldStyle)
    e.setAutoIndent(True)
    e.setIndentationsUseTabs(False)
    e.setTabWidth(4)
    e.setWrapMode(Qsci.QsciScintilla.WrapMode.WrapWord if getattr(self, 'settings', {}).get('word_wrap') else Qsci.QsciScintilla.WrapMode.WrapNone)
    e.setBraceMatching(Qsci.QsciScintilla.BraceMatch.SloppyBraceMatch)
    e.setAutoCompletionSource(Qsci.QsciScintilla.AutoCompletionSource.AcsDocument)
    e.setAutoCompletionThreshold(3)
    e.setCaretLineVisible(True)
    e.setText(text)
    e.setEolMode(Qsci.QsciScintilla.EolMode.EolWindows if '\r\n' in text else Qsci.QsciScintilla.EolMode.EolUnix)
    self.setlexer(e, LEX.get(Path(path).suffix.lower()) if path else None)
    e.setModified(modified)
    t.addTab(e, Path(path).name if path else 'Untitled')
    t.setCurrentWidget(e)
    self.active = t
    e.selectionChanged.connect(lambda: self.focus(t))
    e.cursorPositionChanged.connect(lambda *_: self.focus(t))
    e.modificationChanged.connect(lambda *_: self.label(t, e))
    e.setFocus()
    self.label(t, e)
    return e

def _base_label(self, t, e):
    i = t.indexOf(e)
    if i >= 0:
        t.setTabText(i, (Path(e.path).name if e.path else 'Untitled') + (' *' if e.isModified() else ''))
        t.setTabToolTip(i, e.path or 'Unsaved document')
    self.status()

def open(self):
    paths, _ = QFileDialog.getOpenFileNames(self, 'Open files')
    [self.load(p) for p in paths]

def guess_wide(b):
    """The likely encoding of UTF-16 text without a byte order mark, or None if b looks binary."""
    even, odd = b[::2].count(0), b[1::2].count(0)
    if even == odd:
        return None
    enc = 'utf-16-le' if odd > even else 'utf-16-be'
    try:
        s = b.decode(enc)
    except UnicodeDecodeError:
        return None
    return None if re.search('[\x00-\x08\x0e-\x1a\x1c-\x1f]', s) else enc

def load(self, p):
    p = str(Path(p).resolve())
    for t in self.groups:
        for i in range(t.count()):
            if t.widget(i).path == p:
                self.active = t
                t.setCurrentIndex(i)
                t.widget(i).setFocus()
                return
    try:
        b = Path(p).read_bytes()
        enc = 'utf-8-sig' if b.startswith(b'\xef\xbb\xbf') else 'utf-32' if b.startswith((b'\xff\xfe\x00\x00', b'\x00\x00\xfe\xff')) else 'utf-16' if b.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8'
        wide = guess_wide(b) if enc == 'utf-8' and b'\x00' in b else None
        try:
            s = None if wide else b.decode(enc)
        except UnicodeDecodeError:
            s = None
        if s is None:
            choices = ['cp1252', 'latin-1', 'utf-8', 'utf-16', 'utf-16-le', 'utf-16-be']
            enc, ok = QInputDialog.getItem(self, 'Encoding', 'Choose file encoding', choices, choices.index(wide or 'cp1252'), False)
            if not ok:
                return
            s = b.decode(enc)
        if '\x00' in s:
            raise ValueError('Binary file detected; not opened as text.')
        self.new(s, p, enc)
    except Exception as ex:
        logger.error('Handled exception in %s', sys._getframe().f_code.co_name, exc_info=True)
        QMessageBox.warning(self, 'Open failed', str(ex))

def _base_save(self, asnew=False, e=None):
    e = e or self.ed()
    if not e:
        return True
    p = e.path
    if asnew or not p:
        p, _ = QFileDialog.getSaveFileName(self, 'Save file', p or '')
    if not p:
        return False
    try:
        p = str(Path(p).resolve())      # write to the file a link points to, not over the link
        with self.backup(p):
            atomic(p, e.text(), e.encoding)
        e.path = p
        e.setModified(False)
        self.label(next((t for t in self.groups if t.indexOf(e) >= 0)), e)
        return True
    except Exception as ex:
        logger.error('Handled exception in %s', sys._getframe().f_code.co_name, exc_info=True)
        QMessageBox.warning(self, 'Save failed', str(ex))
        return False

def saveall(self):
    for t in self.groups:
        for i in range(t.count()):
            e = t.widget(i)
            if e.isModified() and (not self.save(e=e)):
                return

def confirm(self, e):
    if not e.isModified():
        return True
    r = QMessageBox.question(self, 'Unsaved changes', f"Save {e.path or 'Untitled'}?", QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel)
    return self.save(e=e) if r == QMessageBox.StandardButton.Save else r == QMessageBox.StandardButton.Discard

def closetab(self, t, i):
    e = t.widget(i)
    if e and self.confirm(e):
        t.removeTab(i)
        e.deleteLater()
        self.snapshot()
    if not sum((g.count() for g in self.groups)):
        self.new()

def closecurrent(self):
    self.closetab(self.active, self.active.currentIndex())

def _base_snapshot(self):
    try:
        atomic(self.session.path, json.dumps({'dark': self.dark, 'font': self.font.toString(), 'tabs': [{'path': e.path, 'encoding': e.encoding, 'text': e.text() if e.isModified() or not e.path else None, 'modified': e.isModified()} for t in self.groups for i in range(t.count()) for e in [t.widget(i)]]}))
    except Exception as ex:
        logger.error('Handled exception in %s', sys._getframe().f_code.co_name, exc_info=True)
        self.statusBar().showMessage('Recovery save failed: ' + str(ex))

def read_session(path):
    d = json.loads(path.read_text())
    return d, [(a['path'], a['encoding'], a['text'], a['modified']) for a in d['tabs']]

def restore(self):
    self.session = sessions.start()
    try:
        d, tabs = read_session(STATE)
        self.dark = d.get('dark', False)
        self.font.fromString(d.get('font', ''))
        self.applytheme()
        if self.session.path == STATE:
            self.restore_tabs(tabs)
    except Exception:
        logger.error('Handled exception in %s', sys._getframe().f_code.co_name, exc_info=True)
    taken = []
    for old in sessions.left_behind():
        try:
            _, tabs = read_session(old.path)
            self.restore_tabs([tab for tab in tabs if tab[0] or tab[2]])
            taken.append(old)
        except Exception:
            logger.error('Handled exception in %s', sys._getframe().f_code.co_name, exc_info=True)
            old.release()
    if not self.ed():
        self.new()
    if taken or self.session.path != STATE:
        saved = self.snapshot()
        for old in taken:
            old.remove() if saved else old.release()

def restore_tabs(self, tabs):
    for path, encoding, text, modified in tabs:
        if text is None and path:
            self.load(path)
        else:
            self.new(text or '', path, encoding, modified)

def _base_closeEvent(self, event):
    self.snapshot()
    self.timer.stop()
    if self.session:
        self.session.release()
        self.session = None
    event.accept()

def backup(self, p):
    """Use as "with self.backup(p):" around the code that writes p."""
    from backups import backed_up
    return backed_up(p, ROOT / 'versions', int(self.settings.get('backup_keep', 0)))

def history(self):
    e = self.ed()
    if not e or not e.path:
        return
    d = ROOT / 'versions' / hashlib.sha256(str(Path(e.path).resolve()).encode()).hexdigest()
    files = sorted(d.glob('*'), reverse=True)
    name, ok = QInputDialog.getItem(self, 'Version history', 'Open backup as new document', [p.name for p in files], 0, False)
    if ok and name:
        try:
            self.new((d / name).read_bytes().decode(e.encoding), modified=True)
        except Exception as ex:
            logger.error('Handled exception in %s', sys._getframe().f_code.co_name, exc_info=True)
            QMessageBox.warning(self, 'Backup', str(ex))

def _navigation_new(self, *args, **kwargs):
    e = self._base_new(*args, **kwargs)
    e.markerDefine(Qsci.QsciScintilla.MarkerSymbol.Circle, 1)
    e.setMarkerBackgroundColor(QColor('#2196f3'), 1)
    e.setMarginWidth(1, 16)
    e.setMarginMarkerMask(1, 2)
    e.setMarginSensitivity(1, True)
    e.marginClicked.connect(lambda m, l, s: e.markerDelete(l, 1) if e.markersAtLine(l) & 2 else e.markerAdd(l, 1))
    if hasattr(self, 'settings'):
        self.applycolors(e)
    return e

def new(self, *a, **kw):
    e = self._navigation_new(*a, **kw)
    e.SCN_MODIFIED.connect(lambda *args: self.capture(e, *args))
    return e

def securemode(self):
    e = self.ed()
    if not e:
        return
    if e in self.secure:
        self.secure.remove(e)
    else:
        if QMessageBox.question(self, 'Secure mode', 'Exclude this tab from future recovery and version backups? Existing backups are not erased.') != QMessageBox.StandardButton.Yes:
            return
        self.secure.add(e)
        self.record = None
    self.snapshot()
    self.statusBar().showMessage('Secure mode ' + ('enabled' if e in self.secure else 'disabled'))

def snapshot(self):
    if not self.session:
        return False
    try:
        atomic(self.session.path, json.dumps({'dark': self.dark, 'font': self.font.toString(), 'tabs': [{'path': e.path, 'encoding': e.encoding, 'text': e.text() if e.isModified() or not e.path else None, 'modified': e.isModified()} for t in self.groups for i in range(t.count()) for e in [t.widget(i)] if e not in self.secure]}))
        return True
    except Exception as ex:
        logger.error('Handled exception in %s', sys._getframe().f_code.co_name, exc_info=True)
        self.statusBar().showMessage(str(ex))
        return False

def save(self, asnew=False, e=None):
    e = e or self.ed()
    if e not in self.secure:
        return self._base_save(asnew, e)
    p = e.path
    if asnew or not p:
        p, _ = QFileDialog.getSaveFileName(self, 'Save secure document', p or '')
    if not p:
        return False
    try:
        p = str(Path(p).resolve())
        atomic(p, e.text(), e.encoding)
        e.path = p
        e.setModified(False)
        return True
    except Exception as ex:
        logger.error('Handled exception in %s', sys._getframe().f_code.co_name, exc_info=True)
        QMessageBox.warning(self, 'Save', str(ex))
        return False

def _document_closeEvent(self, event):
    for t in self.groups:
        for i in range(t.count()):
            e = t.widget(i)
            if e in self.secure and (not self.confirm(e)):
                event.ignore()
                return
    self._base_closeEvent(event)
