"""TuxPad appearance operations."""
from common import *
import icons

MIN_CONTRAST = 4.5  # WCAG AA for normal text

def _channel(v):
    v /= 255.0
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

def _luminance(c):
    return 0.2126 * _channel(c.red()) + 0.7152 * _channel(c.green()) + 0.0722 * _channel(c.blue())

def _contrast(a, b):
    la, lb = _luminance(a), _luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

def _readable(color, bg, minimum=MIN_CONTRAST):
    """Return color, nudged lighter (dark bg) or darker (light bg) until it is readable. Hue is kept."""
    color = QColor(color)
    if _contrast(color, bg) >= minimum:
        return color
    h, sat, l, _a = color.getHslF()
    h = max(h, 0.0)
    go_light = _luminance(bg) < 0.4
    for _ in range(100):
        l = min(1.0, l + 0.01) if go_light else max(0.0, l - 0.01)
        c = QColor.fromHslF(h, sat, l)
        if _contrast(c, bg) >= minimum:
            return c
    return QColor('#ffffff' if go_light else '#000000')

def _effective_color(self, lex, i, bg):
    """Color shown for a token: the user's choice if set, otherwise the default made readable."""
    mine = self.settings.get('styles', {}).get(type(lex).__name__, {}).get(str(i))
    if mine:
        return QColor(mine)
    c = lex.defaultColor(i)
    return _readable(c, bg) if self.settings.get('auto_contrast', True) else c

def _base_painteditor(self, e):
    bg = QColor('#20242b' if self.dark else '#ffffff')
    fg = QColor('#e4e8ee' if self.dark else '#202020')
    e.setColor(fg)
    e.setPaper(bg)
    e.setMarginsBackgroundColor(bg)
    e.setMarginsForegroundColor(fg)
    e.setCaretForegroundColor(fg)
    e.setCaretLineBackgroundColor(QColor('#303740' if self.dark else '#eef4ff'))
    e.setFont(self.font)
    if e.lex:
        e.lex.setFont(self.font)
        e.lex.setPaper(bg)
        if self.dark:
            for i in range(128):
                if e.lex.description(i):
                    c = e.lex.defaultColor(i)
                    e.lex.setColor(c.lighter(190) if c.lightness() < 100 and c.saturation() > 30 else fg if c.lightness() < 100 else c, i)
        else:
            for i in range(128):
                if e.lex.description(i):
                    e.lex.setColor(e.lex.defaultColor(i), i)
    e.setMarginsFont(self.font)
    e.setMarginWidth(0, '000000')

def _base_applytheme(self):
    self.setStyleSheet('QMainWindow,QDialog,QMenu,QMenuBar,QToolBar,QTabWidget,QTabBar,QStatusBar {background:#292e36;color:#eeeeee;} QTabBar::tab {background:#343b45;color:#eee;padding:7px;} QTabBar::tab:selected {background:#505c6c;} QLineEdit {background:#20242b;color:white;} QMenu::item:selected,QMenuBar::item:selected {background:#4a90d9;color:white;}' if self.dark else '')
    for t in self.groups:
        for i in range(t.count()):
            self.painteditor(t.widget(i))

def _base_theme(self):
    self.dark = not self.dark
    self.applytheme()

def applycolors(self, e):
    for k, fn in [('foreground', e.setColor), ('background', e.setPaper)]:
        if k in self.settings:
            fn(QColor(self.settings[k]))

def colors(self):
    for k in ['foreground', 'background']:
        c = QColorDialog.getColor(QColor(self.settings.get(k, '#ffffff' if k == 'background' else '#202020')), self, k)
        if c.isValid():
            self.settings[k] = c.name()
    self.applyprefs()
    self.persist()

def _document_painteditor(self, e):
    self._base_painteditor(e)
    if hasattr(self, 'settings') and e.lex:
        for k, v in self.settings.get('styles', {}).get(type(e.lex).__name__, {}).items():
            e.lex.setColor(QColor(v), int(k))

def _editor_background(self):
    from PyQt6.QtGui import QPalette
    pal = QApplication.instance().palette()
    return QColor(self.settings.get('background', pal.color(QPalette.ColorRole.Base).name()))

def styles(self):
    """Syntax colors dialog: every token of the current language, previewed on the real background."""
    e = self.ed()
    if not e or not e.lex:
        return QMessageBox.information(self, 'Syntax colors', 'Select a syntax language first (Tools > Change Syntax...).')
    lex = e.lex
    lname = type(lex).__name__
    bg = _editor_background(self)
    fg = QColor(self.settings.get('foreground', '#e4e8ee' if bg.lightness() < 128 else '#202020'))
    mine = dict(self.settings.get('styles', {}).get(lname, {}))
    auto = [self.settings.get('auto_contrast', True)]
    tokens = [i for i in range(128) if lex.description(i)]

    def shown(i):
        if str(i) in mine:
            return QColor(mine[str(i)])
        c = lex.defaultColor(i)
        return _readable(c, bg) if auto[0] else c

    d = QDialog(self)
    d.setWindowTitle('Syntax colors - ' + lname)
    d.resize(460, 520)
    lay = QVBoxLayout(d)
    lay.addWidget(QLabel('Each token is previewed on your editor background. Double-click a token to change its color.'))
    lst = QListWidget()
    lay.addWidget(lst)

    def refresh():
        row = lst.currentRow()
        lst.clear()
        for i in tokens:
            c = shown(i)
            tag = '  (custom)' if str(i) in mine else ''
            warn = '  - low contrast' if _contrast(c, bg) < 3 else ''
            it = QListWidgetItem(f'{lex.description(i)}   {c.name()}{tag}{warn}')
            it.setData(Qt.ItemDataRole.UserRole, i)
            it.setForeground(c)
            it.setBackground(bg)
            f = QFont(self.font)
            f.setBold(str(i) in mine)
            it.setFont(f)
            lst.addItem(it)
        lst.setCurrentRow(max(row, 0))

    def current():
        it = lst.currentItem()
        return it.data(Qt.ItemDataRole.UserRole) if it else None

    def change():
        i = current()
        if i is None:
            return
        c = QColorDialog.getColor(shown(i), d, lex.description(i))
        if c.isValid():
            mine[str(i)] = c.name()
            refresh()

    def reset_token():
        i = current()
        if i is not None and mine.pop(str(i), None) is not None:
            refresh()

    def reset_all():
        mine.clear()
        refresh()

    box = QCheckBox('Automatically brighten colors that are hard to read on this background')
    box.setChecked(auto[0])

    def toggled(v):
        auto[0] = v
        refresh()

    box.toggled.connect(toggled)
    lay.addWidget(box)
    row = QHBoxLayout()
    for label, fn in [('Change color...', change), ('Reset token', reset_token), ('Reset this language', reset_all)]:
        b = QPushButton(label)
        b.clicked.connect(fn)
        row.addWidget(b)
    lay.addLayout(row)
    lst.itemDoubleClicked.connect(lambda _it: change())
    bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    bb.accepted.connect(d.accept)
    bb.rejected.connect(d.reject)
    lay.addWidget(bb)
    refresh()
    if d.exec():
        store = self.settings.setdefault('styles', {})
        if mine:
            store[lname] = mine
        else:
            store.pop(lname, None)
        self.settings['auto_contrast'] = auto[0]
        self.persist()
        self.applytheme()

def apply_default_wrap(self):
    """Give every open tab the saved word wrap choice."""
    mode = Qsci.QsciScintilla.WrapMode.WrapWord if self.settings.get('word_wrap') else Qsci.QsciScintilla.WrapMode.WrapNone
    for group in self.groups:
        for i in range(group.count()):
            group.widget(i).setWrapMode(mode)

def set_default_wrap(self, checked):
    """Remember the word wrap choice for every future start and apply it to all open tabs."""
    self.settings['word_wrap'] = bool(checked)
    self.persist()
    self.apply_default_wrap()

def __init__(self):
    self.visual_ready = False
    self._utilities_initialize()
    self.setWindowTitle(TITLE)
    self.bar.setObjectName('mainToolbar')
    self.bar.setMovable(True)
    menu = next((a.menu() for a in self.menuBar().actions() if a.text().replace('&', '') == 'Settings'))
    menu.addAction('Appearance…').triggered.connect(self.appearance)
    menu.addAction('Customize toolbar…').triggered.connect(self.toolbar_dialog)
    wrap_default = menu.addAction('Word wrap by default')
    wrap_default.setCheckable(True)
    wrap_default.setChecked(bool(self.settings.get('word_wrap')))
    wrap_default.triggered.connect(self.set_default_wrap)
    menu.aboutToShow.connect(lambda: (wrap_default.setChecked(bool(self.settings.get('word_wrap'))), check.setChecked(self.spelling_on())))
    check = menu.addAction('Check spelling as you type')
    check.setCheckable(True)
    check.setChecked(self.spelling_on())
    check.triggered.connect(self.set_spelling)
    menu.addAction('Spell check language…').triggered.connect(lambda checked=False: self.spelling_language())
    menu.addAction('My dictionary…').triggered.connect(lambda checked=False: self.own_words())
    menu.addAction('Reset appearance').triggered.connect(self.reset_appearance)
    menu.addAction('Backup preferences').triggered.connect(self.backup_preferences)
    next(a.menu() for a in self.menuBar().actions() if a.text().replace('&', '') == 'Help').addAction('Diagnostics: open log folder').triggered.connect(self.diagnostics)
    self._updates_initialize()
    self.visual_ready = True
    self.native_palette = QApplication.instance().palette()
    self.applyprefs()
    self.apply_default_wrap()
    from PyQt6.QtCore import QByteArray
    try:
        if self.settings.get('window_geometry'):
            self.restoreGeometry(QByteArray.fromBase64(self.settings['window_geometry'].encode()))
        if self.settings.get('toolbar_state'):
            self.restoreState(QByteArray.fromBase64(self.settings['toolbar_state'].encode()))
    except Exception:
        logger.error('Handled exception in %s', sys._getframe().f_code.co_name, exc_info=True)
        pass

def icon(self, name, on_off=False):
    return icons.icon(name, on_off)

def icon_name(self, key):
    return icons.ACTIONS.get(key, 'plain')

def applyprefs(self):
    self._navigation_applyprefs()
    if self.visual_ready:
        self.applytheme()
        self.build_toolbar()

def build_toolbar(self):
    from PyQt6.QtCore import QSize
    actions = self.actionsmap()
    for k, a in actions.items():
        a.setIcon(self.icon(self.icon_name(k), a.isCheckable()))
    self.bar.clear()
    keys = self.settings.get('toolbar_items', self.DEFAULT_TOOLS)
    if not isinstance(keys, list):
        keys = self.DEFAULT_TOOLS
    for k in keys:
        if k == '|':
            self.bar.addSeparator()
        elif isinstance(k, str) and k in actions:
            self.bar.addAction(actions[k])
            if actions[k].menu():
                self.bar.widgetForAction(actions[k]).setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
    self.show_fontsize()
    try:
        size = max(16, min(48, int(self.settings.get('icon_size', 24))))
    except (ValueError, TypeError):
        size = 24
    self.bar.setIconSize(QSize(size, size))
    self.bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon if self.settings.get('icon_labels', False) else Qt.ToolButtonStyle.ToolButtonIconOnly)

def applytheme(self):
    if not self.visual_ready:
        return self._base_applytheme()
    from PyQt6.QtGui import QPalette
    theme = self.settings.get('theme', 'TuxPad Classic')
    if theme == 'KDE Native':
        QApplication.instance().setPalette(self.native_palette)
        self.setStyleSheet('')
        self.dark = self.native_palette.color(QPalette.ColorRole.Base).lightness() < 128
    else:
        colors = self.THEMES.get(theme, self.THEMES['TuxPad Classic'])
        if theme == 'Custom':
            colors = tuple((self.settings.get('custom_ui', {}).get(k, v) for k, v in zip(('chrome', 'paper', 'text', 'border', 'accent'), colors)))
        chrome, paper, fg, border, accent = colors
        self.dark = QColor(paper).lightness() < 128
        hl_fg = '#000000' if QColor(accent).lightness() > 160 else '#ffffff'
        _c, _f = QColor(chrome), QColor(fg)
        dim = QColor((_c.red() + _f.red()) // 2, (_c.green() + _f.green()) // 2, (_c.blue() + _f.blue()) // 2).name()
        pal = QPalette(self.native_palette)
        for role, color in [('Window', chrome), ('WindowText', fg), ('Base', paper), ('AlternateBase', chrome), ('Text', fg), ('Button', chrome), ('ButtonText', fg), ('Highlight', accent), ('HighlightedText', hl_fg), ('ToolTipBase', paper), ('ToolTipText', fg)]:
            pal.setColor(getattr(QPalette.ColorRole, role), QColor(color))
        QApplication.instance().setPalette(pal)
        self.setStyleSheet(f'QToolBar {{spacing:4px;padding:4px;border-bottom:1px solid {border};}} QToolButton {{padding:4px;border:1px solid transparent;border-radius:4px;}} QToolButton:hover {{border-color:{accent};}} QTabBar::tab {{padding:7px 12px;background:{chrome};color:{fg};border:1px solid {border};}} QTabBar::tab:selected {{background:{paper};border-top:3px solid {accent};}} QStatusBar {{border-top:1px solid {border};}} QMenuBar {{background:{chrome};color:{fg};}} QMenuBar::item {{padding:4px 10px;background:transparent;color:{fg};}} QMenuBar::item:selected {{background:{accent};color:{hl_fg};}} QMenu {{background:{chrome};color:{fg};border:1px solid {border};}} QMenu::item {{padding:5px 24px 5px 8px;color:{fg};}} QMenu::item:selected {{background:{accent};color:{hl_fg};}} QMenu::item:disabled {{color:{dim};}} QMenu::separator {{height:1px;background:{border};margin:4px 8px;}}')
    for t in self.groups:
        for i in range(t.count()):
            self.painteditor(t.widget(i))
            self.label(t, t.widget(i))

def painteditor(self, e):
    self._document_painteditor(e)
    if not getattr(self, 'visual_ready', False):
        return
    from PyQt6.QtGui import QPalette
    pal = QApplication.instance().palette()
    bg = QColor(self.settings.get('background', pal.color(QPalette.ColorRole.Base).name()))
    fg = QColor(self.settings.get('foreground', pal.color(QPalette.ColorRole.Text).name()))
    e.setPaper(bg)
    e.setColor(fg)
    e.setMarginsBackgroundColor(bg)
    e.setMarginsForegroundColor(fg)
    e.setFoldMarginColors(bg, bg)
    for n in range(25, 32):
        e.SendScintilla(e.SCI_MARKERSETFORE, n, bg)
        e.SendScintilla(e.SCI_MARKERSETBACK, n, fg)
    e.setCaretForegroundColor(fg)
    e.setCaretLineBackgroundColor(bg.lighter(125) if bg.lightness() < 128 else bg.darker(104))
    if e.lex:
        e.lex.setPaper(bg)
        e.lex.setDefaultPaper(bg)
        for i in range(128):
            if e.lex.description(i):
                e.lex.setPaper(bg, i)
                e.lex.setColor(_effective_color(self, e.lex, i, bg), i)

def label(self, t, e):
    self._base_label(t, e)
    if getattr(self, 'visual_ready', False):
        i = t.indexOf(e)
        if i >= 0:
            t.setTabIcon(i, self.icon('dirty' if e.isModified() else 'code' if e.path and Path(e.path).suffix.lower() in LEX else 'doc'))

def theme(self):
    if not self.visual_ready:
        return self._base_theme()
    self.settings['theme'] = 'TuxPad Classic' if self.dark else 'TuxPad Dark'
    self.applytheme()
    self.persist()

def appearance(self):
    d = QDialog(self)
    d.setWindowTitle('TuxPad appearance')
    layout = QFormLayout(d)
    themes = QComboBox()
    themes.addItems(list(self.THEMES) + ['KDE Native', 'Custom'])
    themes.setCurrentText(self.settings.get('theme', 'TuxPad Classic'))
    layout.addRow('Theme', themes)
    size = QSpinBox()
    size.setRange(16, 48)
    size.setValue(self.bar.iconSize().width())
    layout.addRow('Toolbar icon size', size)
    labels = QCheckBox('Show text under icons')
    labels.setChecked(self.settings.get('icon_labels', False))
    layout.addRow(labels)
    custom = dict(self.settings.get('custom_ui', {}))
    for k, v in zip(('chrome', 'paper', 'text', 'border', 'accent'), self.THEMES['TuxPad Classic']):
        b = QPushButton(custom.get(k, v))
        layout.addRow(k.title(), b)

        def choose(checked=False, k=k, b=b):
            c = QColorDialog.getColor(QColor(b.text()), d)
            if c.isValid():
                custom[k] = c.name()
                b.setText(c.name())
                themes.setCurrentText('Custom')
        b.clicked.connect(choose)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    layout.addRow(buttons)
    buttons.accepted.connect(d.accept)
    buttons.rejected.connect(d.reject)
    if d.exec():
        self.settings.update(theme=themes.currentText(), icon_size=size.value(), icon_labels=labels.isChecked(), custom_ui=custom)
        self.applytheme()
        self.build_toolbar()
        self.persist()

def toolbar_dialog(self):
    d = QDialog(self)
    d.setWindowTitle('Customize toolbar')
    d.resize(600, 500)
    l = QVBoxLayout(d)
    l.addWidget(QLabel('Drag selected actions to reorder. Add or remove actions below.'))
    items = QListWidget()
    items.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
    l.addWidget(items)
    items.addItems(self.settings.get('toolbar_items', self.DEFAULT_TOOLS))
    combo = QComboBox()
    combo.addItems(['|'] + sorted(self.actionsmap()))
    l.addWidget(combo)
    row = QHBoxLayout()
    l.addLayout(row)
    add = QPushButton('Add')
    remove = QPushButton('Remove')
    row.addWidget(add)
    row.addWidget(remove)
    add.clicked.connect(lambda: items.addItem(combo.currentText()))
    remove.clicked.connect(lambda: items.takeItem(items.currentRow()) if items.currentRow() >= 0 else None)
    b = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    l.addWidget(b)
    b.accepted.connect(d.accept)
    b.rejected.connect(d.reject)
    if d.exec():
        self.settings['toolbar_items'] = [items.item(i).text() for i in range(items.count())]
        self.build_toolbar()
        self.persist()

def reset_appearance(self):
    if QMessageBox.question(self, 'Reset appearance', 'Reset themes, toolbar and editor colors? Other preferences will remain.') != QMessageBox.StandardButton.Yes:
        return
    for k in ('theme', 'icon_size', 'icon_labels', 'custom_ui', 'toolbar_items', 'foreground', 'background', 'styles', 'auto_contrast', 'window_geometry', 'toolbar_state'):
        self.settings.pop(k, None)
    self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.bar)
    self.bar.show()
    self.applytheme()
    self.build_toolbar()
    self.persist()

def closeEvent(self, event):
    self._document_closeEvent(event)
    if event.isAccepted():
        self.settings['window_geometry'] = bytes(self.saveGeometry().toBase64()).decode()
        self.settings['toolbar_state'] = bytes(self.saveState().toBase64()).decode()
        self.persist()
