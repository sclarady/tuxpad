"""Tests for spell check, renaming from a tab, the function search, the icons and the date and time. Uses a throwaway home folder."""
import datetime
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ["QT_QPA_PLATFORM"] = "offscreen"
home = tempfile.TemporaryDirectory()
os.environ["HOME"] = home.name
os.environ["LC_ALL"] = "en_US.UTF-8"
os.environ.pop("XDG_CONFIG_HOME", None)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src/tuxpad"))
from PyQt6.QtCore import QEvent, QPoint, Qt, QTimer
from PyQt6.QtGui import QContextMenuEvent, QKeySequence
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QFileDialog, QInputDialog, QLineEdit, QMenu, QMessageBox, QPushButton, QTreeWidget

import common
import documents
import finder
import icons
import spelling
import updates
from window import MainWindow

updates.Updates.look = lambda self, asked=False: None
app = QApplication.instance() or QApplication(sys.argv)


class WindowCase(unittest.TestCase):
    def setUp(self):
        common.STATE.unlink(missing_ok=True)
        (common.ROOT / "preferences.json").unlink(missing_ok=True)
        spelling.OWN_WORDS.unlink(missing_ok=True)
        self.w = MainWindow()
        self.w.show()
        self.addCleanup(lambda: self.w.close())
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.warning = self.answer(QMessageBox, "warning", None)
        self.information = self.answer(QMessageBox, "information", None)

    def answer(self, target, name, value):
        patch = mock.patch.object(target, name, return_value=value)
        self.addCleanup(patch.stop)
        return patch.start()

    def open(self, name, text):
        path = self.folder / name
        path.write_text(text)
        self.w.load(str(path))
        return self.w.ed()

    def in_dialog(self, start, *steps):
        """Run steps one after another inside the modal dialog that start opens."""
        problems = []

        def run(left):
            dialog = app.activeModalWidget()
            try:
                left[0](dialog)
            except BaseException as ex:
                problems.append(ex)
                dialog.reject()
                return
            if left[1:]:
                QTimer.singleShot(0, lambda: run(left[1:]))
        QTimer.singleShot(0, lambda: run(steps))
        start()
        if problems:
            raise problems[0]


def underlined(e):
    """The words that have the red underline now."""
    found, position = [], 0
    while position < e.length():
        end = e.SendScintilla(e.SCI_INDICATOREND, spelling.UNDERLINE, position)
        if e.SendScintilla(e.SCI_INDICATORVALUEAT, spelling.UNDERLINE, position):
            found.append(e.text(position, end))
        if end <= position:
            break
        position = end
    return found


def press(dialog, label):
    next(b for b in dialog.findChildren(QPushButton) if b.text() == label).click()


class SpellingTest(WindowCase):
    def marks(self, text, name="note.txt"):
        e = self.open(name, text)
        self.w.underline(e)
        return underlined(e)

    def test_words_that_are_checked(self):
        self.assertEqual(self.marks("Helo wrold, this is fine. Don\u2019t or don't. \u00fcber recieve"), ["Helo", "wrold", "\u00fcber", "recieve"])

    def test_names_addresses_and_paths_are_left_alone(self):
        self.assertEqual(self.marks("https://exampel.com/abuot bob@exampel.com /usr/shrae/thnig ~/thnig notez.txt my_vraible x86 TuxPad NASA \u65e5\u672c\u8a9e"), [])

    def test_code_is_checked_only_in_comments_and_text(self):
        self.assertEqual(self.marks('def helo(wrold):  # a commment\n    return "a mesage"\n', "a.py"), ["commment", "mesage"])
        self.assertEqual(self.marks('<div clas="helo">Some txet<!-- a commment --></div>\n', "a.html"), ["txet", "commment"])
        self.assertEqual(self.marks("# Headng\n\nSome txet and `coed`\n", "a.md"), ["Headng", "txet"])

    def test_underline_appears_while_typing(self):
        e = self.w.ed()
        e.setFocus()
        QTest.keyClicks(e, "speling is hrad")
        QTest.qWait(400)
        self.assertEqual(underlined(e), ["speling"])        # the word at the cursor is not finished yet
        QTest.qWait(900)
        self.assertEqual(underlined(e), ["speling", "hrad"])
        e.setText("spelling is hard")
        QTest.qWait(400)
        self.assertEqual(underlined(e), [])

    def test_underlines_do_not_mark_a_file_as_changed(self):
        e = self.open("note.txt", "helo wrold\n")
        self.w.underline(e)
        self.assertEqual(len(underlined(e)), 2)
        self.assertFalse(e.isModified())
        self.assertFalse(e.isUndoAvailable())

    def test_scrolling_checks_the_new_lines(self):
        e = self.open("long.txt", "fine\n" * 500 + "wrold\n")
        QTest.qWait(300)
        self.assertEqual(underlined(e), [])
        e.setFirstVisibleLine(480)
        QTest.qWait(400)
        self.assertEqual(underlined(e), ["wrold"])

    def test_turning_it_off_is_remembered(self):
        e = self.open("note.txt", "helo\n")
        self.w.underline(e)
        self.w.actionsmap()["Settings/Check spelling as you type"].trigger()
        self.assertEqual(underlined(e), [])
        QTest.qWait(400)
        self.assertEqual(underlined(e), [])
        self.assertIs(json.loads(self.w.prefs.read_text())["spelling"], False)

    def menu(self, e, position):
        menu = QMenu()
        self.addCleanup(menu.deleteLater)
        menu.addAction("Undo")
        self.w.spelling_menu(e, menu, position)
        return {a.text(): a for a in menu.actions()}

    def test_right_click_suggestions(self):
        e = self.open("note.txt", "\u00fcn the wrold ends\n")
        self.w.underline(e)
        position = len("\u00fcn the wr".encode())
        self.menu(e, position)["world"].trigger()
        self.assertEqual(e.text(), "\u00fcn the world ends\n")
        e.undo()
        self.assertIn("wrold", e.text())
        self.assertEqual(list(self.menu(e, len("\u00fcn t".encode()))), ["Undo"])

    def test_real_right_click(self):
        e = self.open("note.txt", "wrold\n")
        self.w.underline(e)
        seen = []
        with mock.patch.object(QMenu, "exec", lambda menu, *a: seen.extend(x.text() for x in menu.actions())):
            app.sendEvent(e.viewport(), QContextMenuEvent(QContextMenuEvent.Reason.Mouse, QPoint(self.text_left(e), 8), e.mapToGlobal(QPoint(8, 8))))
        self.assertIn("world", seen)
        self.assertGreater(len(seen), 8)

    def text_left(self, e):
        return e.SendScintilla(e.SCI_POINTXFROMPOSITION, 0, 2)

    def test_own_dictionary(self):
        e = self.open("note.txt", "Clarady clarady wrold\n")
        self.w.underline(e)
        self.menu(e, 2)['Add "Clarady" to my dictionary'].trigger()
        self.w.underline(e)
        self.assertEqual(underlined(e), ["wrold"])
        self.assertEqual(spelling.OWN_WORDS.read_text(), "Clarady\n")
        self.assertTrue(spelling.Speller().ok("Clarady"))
        self.answer(QInputDialog, "getMultiLineText", ("", True))
        self.w.own_words()
        self.w.underline(e)
        self.assertEqual(underlined(e), ["Clarady", "clarady", "wrold"])

    def test_check_the_whole_document(self):
        e = self.open("note.txt", "teh cat\n" + "fine\n" * 300 + "teh dog\nhelo wrold Clarady\nqwertt\n")

        def expect(word):
            return lambda d: self.assertEqual(e.selectedText(), word)

        def change_all(d):
            d.findChild(QLineEdit).setText("the")
            press(d, "Change all")

        def change(d):
            d.findChild(QLineEdit).setText("hello")
            press(d, "Change")
        self.in_dialog(self.w.check_spelling, expect("teh"), change_all, expect("helo"), change, expect("wrold"), lambda d: press(d, "Ignore once"),
                       expect("Clarady"), lambda d: press(d, "Add to my dictionary"), expect("qwertt"), lambda d: press(d, "Ignore all"))
        self.assertEqual(e.text(), "the cat\n" + "fine\n" * 300 + "the dog\nhello wrold Clarady\nqwertt\n")
        self.assertIn("finished", self.information.call_args[0][2])

    def test_no_dictionary(self):
        self.w._speller = spelling.Speller()
        self.w._speller.dict = None
        e = self.open("note.txt", "wrold\n")
        self.w.underline(e)
        self.assertEqual(underlined(e), [])
        self.w.check_spelling()
        self.assertIn("sudo apt install", self.information.call_args[0][2])
        with mock.patch.dict(sys.modules, enchant=None):
            self.assertEqual(spelling.Speller().languages(), [])


class RenameTest(WindowCase):
    def rename(self, name, e=None):
        with mock.patch.object(MainWindow, "ask_name", return_value=name):
            self.w.rename(e)

    def tab(self):
        return self.w.active.tabText(self.w.active.currentIndex())

    def test_tab_menu(self):
        e = self.open("a.txt", "one\n")
        self.open("b.txt", "two\n")
        bar = self.w.active.tabBar()
        index = self.w.active.indexOf(e)

        def choose(menu, *a):
            self.assertEqual([x.text() for x in menu.actions()], ["Rename…"])
            menu.actions()[0].trigger()
        with mock.patch.object(QMenu, "exec", choose), mock.patch.object(MainWindow, "ask_name", return_value="c.txt"):
            bar.customContextMenuRequested.emit(bar.tabRect(index).center())
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ["b.txt", "c.txt"])
        self.assertEqual(self.w.active.tabText(index), "c.txt")

    def test_file_keeps_unsaved_changes_and_older_versions(self):
        e = self.open("a.txt", "one\n")
        e.setText("two\n")
        self.w.save()
        e.setText("three\n")
        self.rename("b.py")
        self.assertEqual((self.folder / "b.py").read_text(), "two\n")
        self.assertFalse((self.folder / "a.txt").exists())
        self.assertTrue(e.isModified())
        self.assertEqual(self.tab(), "b.py *")
        self.assertEqual(type(e.lex).__name__, "QsciLexerPython")
        self.w.save()
        self.assertEqual((self.folder / "b.py").read_text(), "three\n")
        names = self.answer(QInputDialog, "getItem", ("", False))
        self.w.history()
        self.assertEqual(len(names.call_args[0][3]), 2)

    def test_never_replaces_another_file(self):
        (self.folder / "b.txt").write_text("keep me")
        e = self.open("a.txt", "one\n")
        for no_links in (False, True):
            with mock.patch.object(documents.os, "link", side_effect=OSError(1, "no")) if no_links else mock.MagicMock():
                self.rename("b.txt")
            self.assertEqual((self.folder / "b.txt").read_text(), "keep me")
            self.assertEqual(e.path, str(self.folder / "a.txt"))
            self.assertIn("already", self.warning.call_args[0][2])

    def test_disk_without_hard_links(self):
        self.open("a.txt", "one\n")
        with mock.patch.object(documents.os, "link", side_effect=OSError(1, "no")):
            self.rename("b.txt")
        self.assertEqual([p.name for p in self.folder.iterdir()], ["b.txt"])

    def test_bad_names_and_missing_files(self):
        e = self.open("a.txt", "one\n")
        for name in ("x/y", "..", None, "", "a.txt"):
            self.rename(name)
        self.assertEqual(self.warning.call_count, 2)
        (self.folder / "a.txt").unlink()
        self.rename("b.txt")
        self.assertIn("no longer", self.warning.call_args[0][2])
        self.assertEqual(e.path, str(self.folder / "a.txt"))

    def test_name_for_a_new_document(self):
        self.w.new("draft\n", modified=True)
        self.rename("Q&A notes.md")
        self.assertEqual(self.tab(), "Q&&A notes.md *")
        self.w.close()
        self.w = MainWindow()
        e = next(e for t in self.w.groups for e in map(t.widget, range(t.count())) if e.text() == "draft\n")
        self.assertEqual(e.name, "Q&A notes.md")
        self.assertEqual(type(e.lex).__name__, "QsciLexerMarkdown")
        ask = self.answer(QFileDialog, "getSaveFileName", (str(self.folder / "final.md"), ""))
        self.assertTrue(self.w.save(e=e))
        self.assertEqual(ask.call_args[0][2], "Q&A notes.md")
        self.assertIsNone(e.name)

    def test_name_box(self):
        self.in_dialog(lambda: self.assertEqual(self.w.ask_name("notes.txt"), "plan.txt"),
                       lambda d: None,
                       lambda d: self.assertEqual(d.findChild(QLineEdit).selectedText(), "notes"),
                       lambda d: (QTest.keyClicks(d.findChild(QLineEdit), "plan"), d.accept()))


class FinderTest(WindowCase):
    def best(self, query, count=1):
        entries = [(k.split("/", 1)[1], k) for k in self.w.actionsmap()] + finder.INSIDE
        return [e[1] for e in finder.search_functions(entries, query)[:count]]

    def test_finds_by_name_other_words_and_typos(self):
        for query, key in {"word wrap": "View/Toggle Word Wrap", "spel": "Tools/Check spelling…", "speling": "Tools/Check spelling…",
                           "spell check": "Tools/Check spelling…", "bakup": "Settings/Backup manager", "how to change the theme": "Settings/Appearance…",
                           "icon size": "Settings/Appearance…", "today": "Edit/Insert date or time", "manual": "Help/User guide (PDF)",
                           "word count": "View/Document summary", "rename": "File/Rename…", "capitals": "Edit/Uppercase", "quit": "File/Exit"}.items():
            self.assertIn(key, self.best(query, 3), query)
        self.assertIn("Settings/Toggle dark theme", self.best("dark mode", 3))
        self.assertEqual(self.best("zzzzqqq"), [])

    def test_lists_point_to_real_entries(self):
        actions = self.w.actionsmap()
        self.assertEqual([k for k in list(finder.WORDS) + [k for _, k in finder.INSIDE] if k not in actions], [])

    def test_window_runs_the_choice(self):
        wrap = self.w.actionsmap()["Settings/Word wrap by default"]

        def type_it(d):
            QTest.keyClicks(d.findChild(QLineEdit), "wrap default")
            self.assertEqual(d.findChild(QTreeWidget).currentItem().text(0), "Word wrap by default (off)")

        self.in_dialog(self.w.find_function, type_it, lambda d: QTest.keyClick(d.findChild(QLineEdit), Qt.Key.Key_Return))
        self.assertTrue(self.w.settings["word_wrap"] and wrap.isChecked())

    def test_arrow_keys(self):
        def down(d):
            QTest.keyClick(d.findChild(QLineEdit), Qt.Key.Key_Down)
            items = d.findChild(QTreeWidget)
            self.assertEqual(items.indexOfTopLevelItem(items.currentItem()), 1)
            d.reject()
        self.in_dialog(self.w.find_function, down)


class IconTest(WindowCase):
    def test_every_entry_has_its_own_drawing(self):
        actions = self.w.actionsmap()
        self.assertEqual([k for k in actions if icons.ACTIONS.get(k) not in icons.SHAPES], [])
        self.assertEqual([k for k in icons.ACTIONS if k not in actions], [])
        plain = icons.icon("doc").pixmap(32, 32).toImage()
        for key, action in actions.items():
            self.assertFalse(action.icon().isNull(), key)
            self.assertNotEqual(action.icon().pixmap(32, 32).toImage(), plain, key)

    def test_icons_show_without_the_svg_picture_plugin(self):
        """Newer systems do not install qt6-svg-plugins, so QPixmap cannot read SVG there."""
        icons.icon.cache_clear()
        self.addCleanup(icons.icon.cache_clear)
        with mock.patch.object(icons.QPixmap, "loadFromData", return_value=False):
            for name in icons.SHAPES:
                picture = icons.icon(name).pixmap(32, 32).toImage()
                self.assertFalse(picture.isNull(), name)
                self.assertTrue(any(picture.pixelColor(x, y).alpha() for x in range(0, 32, 2) for y in range(0, 32, 2)), name)


class DateTest(WindowCase):
    def test_date_time_or_both(self):
        for key, shortcut, pattern in [("Edit/Insert date and time", "F5", r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d"), ("Edit/Insert date", "Shift+F5", r"\d{4}-\d\d-\d\d"), ("Edit/Insert time", "Ctrl+F5", r"\d\d:\d\d:\d\d")]:
            e = self.w.new("")
            action = self.w.actionsmap()[key]
            self.assertEqual(action.shortcut(), QKeySequence(shortcut))
            action.trigger()
            self.assertRegex(e.text(), f"^{pattern}$")
            QTest.keyClicks(e, "!")
            self.assertTrue(e.text().endswith("!"))

    def test_keys_work(self):
        e = self.w.new("")
        self.w.activateWindow()
        QTest.qWait(100)
        e.setFocus()
        QTest.keyClick(e, Qt.Key.Key_F5, Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual(e.text(), datetime.date.today().isoformat())

    def test_toolbar_button_opens_the_choices(self):
        action = self.w.actionsmap()["Edit/Insert date or time"]
        self.assertIsNotNone(self.w.bar.widgetForAction(action))
        self.assertEqual(len(action.menu().actions()), 3)

    def test_read_only(self):
        e = self.w.new("x")
        e.setReadOnly(True)
        self.w.insert_now("%Y")
        self.assertEqual(e.text(), "x")

    def test_a_key_the_user_already_gave_away_stays_theirs(self):
        self.w.settings["shortcuts"] = {"Edit/Uppercase": "F5"}
        self.w.applyprefs()
        actions = self.w.actionsmap()
        self.assertEqual(actions["Edit/Uppercase"].shortcut(), QKeySequence("F5"))
        self.assertTrue(actions["Edit/Insert date and time"].shortcut().isEmpty())


if __name__ == "__main__":
    unittest.main()
