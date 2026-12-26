"""TuxPad spell check: red underlines while typing, suggestions on right-click, and a check of the whole document.

The dictionaries are the ones already installed on the system, read through Enchant (python3-enchant).
Nothing is sent anywhere.
"""
from common import *
from PyQt6.QtCore import QLocale

UNDERLINE = 20          # indicator number; Scintilla keeps 0-7 for lexers and 32 up for input methods
RED = '#e53935'
MAX_VISIBLE = 100_000   # bytes looked at while typing, in case one line is enormous
OWN_WORDS = ROOT / 'dictionary.txt'
HELP = ('Spell check needs a dictionary, and none was found for your language.\n\n'
        'To install the English one, open a terminal and run:\n'
        'sudo apt install python3-enchant hunspell-en-us\n\nThen start TuxPad again.')

# Web and mail addresses, paths and file names are passed over. A word may hold apostrophes.
TOKEN = re.compile(r"""(?P<skip>\w{2,10}://\S+|www\.\S+|[\w.+-]{1,64}@[\w.-]+|(?<!\S)(?:~|\.{1,2})?/\S+|\w+\.[a-z0-9]{1,4}\b)
                       |(?P<word>\w+(?:['\u2019]\w+)*)""", re.X)
# In program code only comments and quoted text are checked. These languages are mostly text instead.
MARKDOWN_CODE = {1, 12, 17, 18, 19, 20, 21}

def checkable(word):
    """Whether word is ordinary writing, not a name such as x86, my_file, NASA or TuxPad."""
    letters = word.replace("'", '').replace('\u2019', '')
    if len(letters) < 2 or not letters.isalpha() or any(c >= '\u2e80' for c in letters):
        return False
    return len(letters) > 5 if letters.isupper() else letters[1:].islower()

class Speller:
    """One dictionary plus the user's own words."""

    def __init__(self, language=''):
        self.ignored = set()
        self.dict = None
        self.language = ''
        try:
            import enchant
            self.broker = enchant.Broker()
        except ImportError:
            logger.warning('Spell check is off: python3-enchant is not installed')
            self.broker = None
        self.load_own()
        self.use(language)

    def languages(self):
        return sorted(self.broker.list_languages()) if self.broker else []

    def use(self, language=''):
        """Switch to language, or to the system's own language when it is empty or not installed."""
        self.known = {}
        self.dict = None
        self.language = self.choose(language)
        if self.language:
            try:
                self.dict = self.broker.request_dict(self.language)
            except Exception:
                logger.error('Dictionary %s could not be opened', self.language, exc_info=True)

    def choose(self, wanted):
        have = self.languages()
        system = QLocale().name()
        short = system.split('_')[0]
        choices = [wanted, system, short]
        if short in ('en', 'C'):
            choices += ['en_US', 'en']
        choices += [name for name in have if name.split('_')[0] == short]
        return next((name for name in choices if name in have), '')

    def load_own(self):
        try:
            self.own = {w.strip() for w in OWN_WORDS.read_text(encoding='utf-8').splitlines() if w.strip()}
        except FileNotFoundError:
            self.own = set()
        except (OSError, ValueError):
            logger.error('Own dictionary could not be read', exc_info=True)
            self.own = set()
        self.accepted = {w.lower() for w in self.own}

    def save_own(self, words):
        atomic(OWN_WORDS, ''.join(w + '\n' for w in sorted(words, key=str.lower)))
        self.load_own()

    def add(self, word):
        self.load_own()         # another window may have added words
        self.save_own(self.own | {word.replace('\u2019', "'")})

    def ok(self, word):
        word = word.replace('\u2019', "'")
        if word.lower() in self.accepted or word.lower() in self.ignored:
            return True
        if word not in self.known:
            self.known[word] = self.dict.check(word)
        return self.known[word]

    def suggest(self, word):
        return self.dict.suggest(word.replace('\u2019', "'"))

def is_text(e, position):
    """Whether the character at a byte position is writing rather than program code."""
    lex = e.lex
    if lex is None:
        return True
    style = e.SendScintilla(e.SCI_GETSTYLEAT, position)
    name = type(lex).__name__
    if name == 'QsciLexerMarkdown':
        return style not in MARKDOWN_CODE
    about = lex.description(style).lower()
    if name in ('QsciLexerHTML', 'QsciLexerXML'):
        return style == 0 or 'comment' in about
    return 'comment' in about or 'string' in about

def misspelled(speller, e, start, end):
    """Yield (start, end, word) in byte positions for each misspelled word between two positions."""
    if speller.dict is None or start >= end:
        return
    if e.lex is not None:
        e.SendScintilla(e.SCI_COLOURISE, start, end)
    text = e.text(start, end)
    done, position = 0, start
    for match in TOKEN.finditer(text):
        word = match['word']
        if not word or not checkable(word) or speller.ok(word):
            continue
        position += len(text[done:match.start()].encode())
        done = match.start()
        if is_text(e, position):
            yield position, position + len(word.encode()), word

def speller(self):
    if getattr(self, '_speller', None) is None:
        self._speller = Speller(self.settings.get('spelling_language', ''))
    return self._speller

def spelling_on(self):
    return bool(getattr(self, 'settings', {}).get('spelling', True))

def watch_spelling(self, e):
    """Check what is on screen soon after e changes, scrolls or changes size."""
    e.SendScintilla(e.SCI_INDICSETSTYLE, UNDERLINE, e.INDIC_SQUIGGLE)
    e.SendScintilla(e.SCI_INDICSETFORE, UNDERLINE, QColor(RED))
    soon, settled = QTimer(e), QTimer(e)
    for timer, wait in ((soon, 250), (settled, 1000)):
        timer.setSingleShot(True)
        timer.setInterval(wait)
    # The word being typed is left alone until typing pauses.
    soon.timeout.connect(lambda: self.underline(e, settled.isActive()))
    settled.timeout.connect(lambda: self.underline(e))
    look = e.look_again = lambda: None if soon.isActive() else soon.start()
    e.textChanged.connect(lambda: (look(), settled.start()))
    e.SCN_UPDATEUI.connect(lambda what: look() if what & (e.SC_UPDATE_V_SCROLL | e.SC_UPDATE_H_SCROLL) else None)
    e.resized.connect(look)
    look()

def clear_underlines(e, start=0, end=None):
    e.SendScintilla(e.SCI_SETINDICATORCURRENT, UNDERLINE)
    e.SendScintilla(e.SCI_INDICATORCLEARRANGE, start, (e.length() if end is None else end) - start)

def underline(self, e, typing=False):
    if not self.spelling_on() or e.isReadOnly() or self.speller().dict is None:
        return clear_underlines(e)
    if not e.isVisible():
        return
    first = e.SendScintilla(e.SCI_GETFIRSTVISIBLELINE)
    last = first + e.SendScintilla(e.SCI_LINESONSCREEN) + 1
    first, last = (e.SendScintilla(e.SCI_DOCLINEFROMVISIBLE, n) for n in (first, last))
    start = e.SendScintilla(e.SCI_POSITIONFROMLINE, first)
    end = e.SendScintilla(e.SCI_GETLINEENDPOSITION, last)
    if end - start > MAX_VISIBLE:
        end = e.SendScintilla(e.SCI_POSITIONBEFORE, start + MAX_VISIBLE)
    caret = e.SendScintilla(e.SCI_GETCURRENTPOS)
    wrong = [(a, b) for a, b, _ in misspelled(self.speller(), e, start, end) if not (typing and a <= caret <= b)]
    clear_underlines(e, start, end)
    for a, b in wrong:
        e.SendScintilla(e.SCI_INDICATORFILLRANGE, a, b - a)

def underline_all(self):
    """Check every open tab again, after the setting, the language or the dictionary changed."""
    for t in self.groups:
        for i in range(t.count()):
            clear_underlines(t.widget(i))
            t.widget(i).look_again()

def replace_word(e, start, end, text):
    data = text.encode()
    e.beginUndoAction()
    e.SendScintilla(e.SCI_SETTARGETSTART, start)
    e.SendScintilla(e.SCI_SETTARGETEND, end)
    e.SendScintilla(e.SCI_REPLACETARGET, len(data), data)
    e.endUndoAction()
    return start + len(data)

def spelling_menu(self, e, menu, position):
    """Put suggestions at the top of the right-click menu when position is in an underlined word."""
    if position < 0 or not e.SendScintilla(e.SCI_INDICATORVALUEAT, UNDERLINE, position):
        return
    start = e.SendScintilla(e.SCI_INDICATORSTART, UNDERLINE, position)
    end = e.SendScintilla(e.SCI_INDICATOREND, UNDERLINE, position)
    word = e.text(start, end)
    top = menu.actions()[0] if menu.actions() else None

    def put(label, fn=None, bold=False):
        a = QAction(label.replace('&', '&&'), menu)
        a.setEnabled(fn is not None)
        if fn:
            a.triggered.connect(lambda checked=False: fn())
        if bold:
            font = a.font()
            font.setBold(True)
            a.setFont(font)
        menu.insertAction(top, a)
    suggestions = self.speller().suggest(word)[:6]
    for s in suggestions:
        put(s, lambda s=s: replace_word(e, start, end, s), True)
    if not suggestions:
        put('No suggestions')
    menu.insertSeparator(top)
    put(f'Add "{word}" to my dictionary', lambda: self.add_word(word))
    put(f'Ignore "{word}" for now', lambda: self.ignore_word(word))
    menu.insertSeparator(top)

def add_word(self, word):
    try:
        self.speller().add(word)
    except OSError as ex:
        logger.error('Own dictionary could not be saved', exc_info=True)
        QMessageBox.warning(self, 'My dictionary', str(ex))
    self.underline_all()

def ignore_word(self, word):
    self.speller().ignored.add(word.replace('\u2019', "'").lower())
    self.underline_all()

def set_spelling(self, on):
    self.settings['spelling'] = bool(on)
    self.persist()
    self.underline_all()
    if on and self.speller().dict is None:
        QMessageBox.information(self, 'Spell check', HELP)

def spelling_language(self):
    s = self.speller()
    names = s.languages()
    if not names:
        return QMessageBox.information(self, 'Spell check', HELP)
    shown = [f'{QLocale(n).nativeLanguageName() or n} ({n})' for n in names]
    pick, ok = QInputDialog.getItem(self, 'Spell check language', 'Dictionaries on this computer. To add one, install its\nhunspell package, for example hunspell-es for Spanish.', shown, names.index(s.language) if s.language else 0, False)
    if ok:
        self.settings['spelling_language'] = names[shown.index(pick)]
        s.use(self.settings['spelling_language'])
        self.persist()
        self.underline_all()

def own_words(self):
    s = self.speller()
    s.load_own()
    text, ok = QInputDialog.getMultiLineText(self, 'My dictionary', 'Words that are never marked as misspelled, one on each line:', '\n'.join(sorted(s.own, key=str.lower)))
    if ok:
        try:
            s.save_own({w.strip() for w in text.splitlines() if w.strip()})
        except OSError as ex:
            logger.error('Own dictionary could not be saved', exc_info=True)
            QMessageBox.warning(self, 'My dictionary', str(ex))
        self.underline_all()

def check_spelling(self):
    """Go through the whole document, one misspelled word at a time."""
    e = self.ed()
    if not e:
        return
    s = self.speller()
    if s.dict is None:
        return QMessageBox.information(self, 'Spell check', HELP)
    if e.isReadOnly():
        return QMessageBox.information(self, 'Spell check', 'This tab is read only, so its spelling cannot be corrected.')
    always = {}             # words to change every time, from "Change all"
    here = [0, 0, '']       # the word being asked about

    def find(position):
        """Select the next misspelled word at or after a position. False at the end of the document."""
        line = e.SendScintilla(e.SCI_LINEFROMPOSITION, position)
        while line < e.lines():
            stop = e.SendScintilla(e.SCI_GETLINEENDPOSITION, line)
            found = next(misspelled(s, e, position, stop), None)
            if found is None:
                line += 1
                position = e.SendScintilla(e.SCI_POSITIONFROMLINE, line)
            elif found[2] in always:
                position = replace_word(e, found[0], found[1], always[found[2]])
            else:
                here[:] = found
                e.SendScintilla(e.SCI_SETSEL, found[0], found[1])
                return True
        return False

    if not find(0):
        return QMessageBox.information(self, 'Spell check', 'No misspelled words were found.')
    d = QDialog(self)
    d.setWindowTitle('Check spelling')
    d.resize(480, 340)
    grid = QGridLayout(d)
    title = QLabel()
    title.setTextFormat(Qt.TextFormat.PlainText)
    title.setWordWrap(True)
    change = QLineEdit()
    choices = QListWidget()
    grid.addWidget(title, 0, 0, 1, 2)
    grid.addWidget(QLabel('Change to'), 1, 0)
    grid.addWidget(change, 2, 0)
    grid.addWidget(choices, 3, 0)
    finished = []

    def show():
        title.setText(f'Not in the dictionary: {here[2]}')
        choices.clear()
        choices.addItems(s.suggest(here[2])[:12])
        change.setText(choices.item(0).text() if choices.count() else here[2])
        change.selectAll()
        change.setFocus()

    def go_on(position):
        if find(position):
            show()
        else:
            finished.append(True)
            d.accept()

    def change_one():
        go_on(replace_word(e, here[0], here[1], change.text()))

    def change_all():
        always[here[2]] = change.text()
        change_one()

    def ignore_all():
        self.ignore_word(here[2])
        go_on(here[1])

    def add():
        self.add_word(here[2])
        go_on(here[1])

    choices.currentTextChanged.connect(lambda word: change.setText(word) if word else None)
    choices.itemDoubleClicked.connect(lambda item: change_one())
    column = QVBoxLayout()
    for label, fn in [('Change', change_one), ('Change all', change_all), ('Ignore once', lambda: go_on(here[1])), ('Ignore all', ignore_all), ('Add to my dictionary', add), ('Close', d.reject)]:
        button = QPushButton(label)
        button.setAutoDefault(label == 'Change')
        button.setDefault(label == 'Change')
        button.clicked.connect(lambda checked=False, f=fn: f())
        column.addWidget(button)
        if label == 'Add to my dictionary':
            column.addStretch()
    grid.addLayout(column, 1, 1, 3, 1)
    show()
    d.exec()
    if finished:
        QMessageBox.information(self, 'Spell check', 'The spelling check is finished.')
