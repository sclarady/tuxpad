"""TuxPad: search the menus and settings by name."""
import difflib
from common import *
from PyQt6.QtCore import QObject, QEvent

# Settings that are inside a window: what to call them, and the menu entry that opens the window.
INSIDE = [
    ('Theme', 'Settings/Appearance…'), ('Toolbar icon size', 'Settings/Appearance…'),
    ('Show text under icons', 'Settings/Appearance…'), ('Custom theme colors', 'Settings/Appearance…'),
    ('Add or remove toolbar buttons', 'Settings/Customize toolbar…'),
    ('Text color and background color', 'Settings/Editor colors'),
    ('Automatically brighten hard-to-read colors', 'Settings/Syntax colors…'),
    ('How many old versions to keep', 'Settings/Backup preferences'),
    ('Delete old backups', 'Settings/Backup manager'),
    ('Change a keyboard shortcut', 'Settings/Shortcut mapper'),
    ('Match case', 'Search/Find / Replace…'), ('Regular expression search', 'Search/Find / Replace…'),
    ('Version number', 'Help/About TuxPad'), ('License', 'Help/About TuxPad'),
]
# Other words people may look for.
WORDS = {
    'File/New': 'create document tab', 'File/Rename…': 'name title filename tab', 'File/Exit': 'quit close',
    'File/Secure document mode': 'private password', 'Edit/Undo': 'back mistake', 'Edit/Duplicate Line': 'copy',
    'Edit/Uppercase': 'capitals caps letter case', 'Edit/Lowercase': 'small letter case', 'Edit/Title case': 'capitals letter',
    'Edit/Insert date or time': 'today now clock calendar timestamp', 'Edit/Insert date': 'today calendar', 'Edit/Insert time': 'now clock',
    'Edit/Insert date and time': 'today now clock calendar timestamp', 'Edit/Sort ascending': 'alphabetical order', 'Edit/Sort descending': 'alphabetical order',
    'Search/Find / Replace…': 'search', 'Search/Find in files': 'search folder', 'Search/Find in open documents': 'search tabs',
    'View/Toggle Dark Theme': 'night light mode color', 'Settings/Toggle dark theme': 'night light mode color',
    'View/Split / Move Tab': 'side by side two panes', 'View/Zoom In': 'bigger larger', 'View/Zoom Out': 'smaller',
    'View/Font size': 'text bigger smaller larger', 'View/Font…': 'typeface text', 'View/Toggle Word Wrap': 'long lines',
    'View/Document summary': 'word count statistics', 'View/Read only': 'lock protect', 'Settings/Word wrap by default': 'long lines',
    'Settings/Appearance…': 'theme look icons colors', 'Settings/Shortcut mapper': 'keyboard keys hotkey', 'Settings/Customize toolbar…': 'buttons icons',
    'Settings/Export preferences': 'save options settings', 'Settings/Import preferences': 'load options settings', 'Settings/Editor colors': 'text background',
    'Settings/Backup manager': 'versions', 'Settings/Backup preferences': 'versions options', 'Utilities/File version history': 'backup restore old previous',
    'Utilities/Batch rename (preview)': 'files name', 'Utilities/Password generator': 'random secret', 'Utilities/CSV viewer / editor': 'table spreadsheet',
    'Tools/Check spelling…': 'spell checker misspelled words dictionary', 'Settings/Check spelling as you type': 'spell checker misspelled underline red',
    'Settings/Spell check language…': 'spelling dictionary', 'Settings/My dictionary…': 'spell check spelling words',
    'Language/Select language': 'syntax highlighting code', 'Tools/Change Syntax…': 'language highlighting code',
    'Help/User guide (PDF)': 'manual instructions', 'Help/Check for a new version': 'update upgrade', 'Help/Tell me about new versions': 'update notices',
    'Help/Diagnostics: open log folder': 'errors problem', 'Help/About TuxPad': 'version license',
}
FILLER = {'a', 'an', 'the', 'to', 'of', 'in', 'on', 'for', 'and', 'or', 'how', 'do', 'i', 'my', 'is', 'change', 'set'}

def words_of(text):
    return re.findall(r'\w+', text.lower())

def score(token, name, others):
    """How well one typed word fits: 0 is best, None is not at all."""
    for value, words in ((0, name), (2, others)):
        if any(w.startswith(token) for w in words):
            return value
        if len(token) > 2 and words is name and any(token in w for w in words):
            return 1
    # Allow for a typing mistake, also in a word that is not finished yet.
    if len(token) > 3 and any(difflib.SequenceMatcher(None, token, w[:len(token) + 1]).ratio() >= 0.75 for w in name + others if len(w) > 3):
        return 5
    return None

def search_functions(entries, query):
    """The entries that fit the query, best first. An entry is (name, key, ...)."""
    tokens = words_of(query)
    tokens = [t for t in tokens if t not in FILLER] or tokens
    if not tokens:
        return list(entries)
    found = []
    for n, entry in enumerate(entries):
        name = words_of(entry[0])
        others = words_of(entry[1]) + words_of(WORDS.get(entry[1], ''))
        scores = [score(t, name, others) for t in tokens]
        hits = [s for s in scores if s is not None]
        if hits:
            found.append((len(scores) - len(hits), sum(hits), n, entry))
    found.sort(key=lambda f: f[:3])
    return [f[3] for f in found if f[0] == found[0][0]]

class _Arrows(QObject):
    """Lets the arrow keys move through the list while the cursor stays in the search box."""

    def __init__(self, box, items):
        super().__init__(box)
        self.items = items
        box.installEventFilter(self)

    def eventFilter(self, box, ev):
        if ev.type() == QEvent.Type.KeyPress and ev.key() in (Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_PageUp, Qt.Key.Key_PageDown):
            QApplication.sendEvent(self.items, ev)
            return True
        return False

def find_function(self):
    """Search box for every menu entry and setting. Enter or double-click runs the chosen one."""
    actions = self.actionsmap()
    entries = [(key.split('/', 1)[1], key) for key in actions if key != 'Help/Find a function or setting…']
    entries += [(name, key) for name, key in INSIDE if key in actions]
    d = QDialog(self)
    d.setWindowTitle('Find a function or setting')
    d.resize(660, 460)
    layout = QVBoxLayout(d)
    box = QLineEdit()
    box.setPlaceholderText('Type what you want to do, for example: spelling, dark, date, wrap')
    box.setClearButtonEnabled(True)
    layout.addWidget(box)
    items = QTreeWidget()
    items.setColumnCount(3)
    items.setHeaderLabels(['Function or setting', 'Where it is', 'Shortcut'])
    items.setRootIsDecorated(False)
    items.setUniformRowHeights(True)
    layout.addWidget(items)
    hint = QLabel()
    layout.addWidget(hint)
    arrows = _Arrows(box, items)

    def where(menu, label):
        return f'{menu} → {self.datemenu.title()}' if actions[f'{menu}/{label}'] in self.datemenu.actions() else menu

    def fill():
        items.clear()
        for name, key in search_functions(entries, box.text()):
            a = actions[key]
            menu, label = key.split('/', 1)
            state = (' (on)' if a.isChecked() else ' (off)') if a.isCheckable() and name == label else ''
            item = QTreeWidgetItem([name + state, where(menu, label) if name == label else f'{menu} → {label}', a.shortcut().toString()])
            item.setIcon(0, a.icon())
            item.setData(0, Qt.ItemDataRole.UserRole, key)
            items.addTopLevelItem(item)
        items.setCurrentItem(items.topLevelItem(0))
        hint.setText('Press Enter or double-click to use it.' if items.topLevelItemCount() else 'Nothing found. Try another word.')

    def choose():
        if items.currentItem():
            d.accept()
    box.textChanged.connect(fill)
    box.returnPressed.connect(choose)
    items.itemActivated.connect(choose)
    fill()
    items.setColumnWidth(0, 280)
    items.setColumnWidth(1, 210)
    if d.exec():
        action = actions[items.currentItem().data(0, Qt.ItemDataRole.UserRole)]
        if action.menu():
            action.menu().exec(self.mapToGlobal(self.rect().center()))
        else:
            action.trigger()
