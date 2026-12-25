"""Tests for file saving, encoding detection and backup retention. Uses a throwaway home folder."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ["QT_QPA_PLATFORM"] = "offscreen"
home = tempfile.TemporaryDirectory()
os.environ["HOME"] = home.name
os.environ.pop("XDG_CONFIG_HOME", None)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src/tuxpad"))
from PyQt6.QtWidgets import QApplication, QFileDialog, QInputDialog, QMessageBox

import common
import updates
from backups import create_backup
from window import MainWindow

updates.Updates.look = lambda self, asked=False: None
app = QApplication.instance() or QApplication(sys.argv)
Button = QMessageBox.StandardButton


class FileCase(unittest.TestCase):
    """A real window and an empty folder. Dialogs are answered here, so none can wait for a click."""

    @classmethod
    def setUpClass(cls):
        common.STATE.unlink(missing_ok=True)            # do not restore the last window's tabs
        cls.w = MainWindow()

    @classmethod
    def tearDownClass(cls):
        cls.w.close()

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.path = self.folder / "note.txt"
        self.before = set((common.ROOT / "versions").glob("*/*"))
        self.w.settings.pop("backup_keep", None)
        self.warning = self.answer(QMessageBox, "warning", None)
        self.information = self.answer(QMessageBox, "information", None)
        self.question = self.answer(QMessageBox, "question", Button.Yes)
        self.choose = self.answer(QInputDialog, "getItem", ("", False))

    def answer(self, dialog, name, value):
        patch = mock.patch.object(dialog, name, return_value=value)
        self.addCleanup(patch.stop)
        return patch.start()

    def open(self, data):
        self.path.write_bytes(data)
        self.w.load(str(self.path))
        self.assertEqual(self.w.ed().path, str(self.path), self.warning.call_args)
        return self.w.ed()

    def reopen(self):
        self.w.active.removeTab(self.w.active.currentIndex())
        self.w.load(str(self.path))
        self.assertEqual(self.w.ed().path, str(self.path), self.warning.call_args)
        return self.w.ed()

    def versions(self):
        """The contents of every backup taken of a file in this test's folder."""
        found = []
        for f in (common.ROOT / "versions").glob("*/*"):
            if f not in self.before:
                found.append(f.read_bytes())
        return sorted(found)


class SavingTest(FileCase):
    def test_save_writes_the_text(self):
        e = self.open(b"old\n")
        e.setText("new\n")
        self.assertTrue(self.w.save())
        self.assertEqual(self.path.read_bytes(), b"new\n")
        self.assertFalse(e.isModified())

    def test_line_endings_are_kept(self):
        for data in (b"a\nb\n", b"a\r\nb\r\n", b"a\rb\r", b"a\nb\r\nc\rd"):
            with self.subTest(data):
                self.path = self.folder / f"{data.hex()}.txt"
                self.open(data)
                self.assertTrue(self.w.save())
                self.assertEqual(self.path.read_bytes(), data)

    def test_permissions_are_kept(self):
        e = self.open(b"old")
        for mode in (0o755, 0o640, 0o600):
            with self.subTest(oct(mode)):
                self.path.chmod(mode)
                e.setText(oct(mode))
                self.assertTrue(self.w.save())
                self.assertEqual(self.path.stat().st_mode & 0o777, mode)

    def test_failed_write_leaves_the_file_alone(self):
        e = self.open(b"old")
        e.setText("new")
        with mock.patch("os.replace", side_effect=OSError("disk trouble")):
            self.assertFalse(self.w.save())
        self.assertEqual(self.path.read_bytes(), b"old")
        self.assertEqual(os.listdir(self.folder), ["note.txt"])
        self.assertTrue(e.isModified())
        self.assertEqual(self.warning.call_args.args[2], "disk trouble")

    def test_text_the_encoding_cannot_hold(self):
        e = self.open(b"old")
        e.setText("price: 5 €")
        e.encoding = "latin-1"
        self.assertFalse(self.w.save())
        self.assertEqual(self.path.read_bytes(), b"old")
        self.assertEqual(os.listdir(self.folder), ["note.txt"])
        self.assertTrue(e.isModified())
        self.warning.assert_called_once()

    def test_no_save_without_a_backup(self):
        e = self.open(b"old")
        e.setText("new")
        with mock.patch("shutil.copyfile", side_effect=OSError("disk full")):
            self.assertFalse(self.w.save())
        self.assertEqual(self.path.read_bytes(), b"old")
        self.assertTrue(e.isModified())
        self.assertEqual(self.versions(), [])

    def test_save_as(self):
        e = self.open(b"old")
        e.setText("new")
        other = self.folder / "other.txt"
        dialog = self.answer(QFileDialog, "getSaveFileName", ("", ""))
        self.assertFalse(self.w.save(asnew=True))       # cancelled
        self.assertEqual((e.path, e.isModified()), (str(self.path), True))
        dialog.return_value = (str(other), "")
        self.assertTrue(self.w.save(asnew=True))
        self.assertEqual(other.read_bytes(), b"new")
        self.assertEqual(self.path.read_bytes(), b"old")
        self.assertEqual((e.path, e.isModified()), (str(other), False))

    def test_save_as_onto_a_link_updates_the_real_file(self):
        for secure in (False, True):
            with self.subTest(secure=secure):
                real, link = self.folder / f"real-{secure}.txt", self.folder / f"link-{secure}.txt"
                real.write_text("old")
                link.symlink_to(real)
                self.answer(QFileDialog, "getSaveFileName", (str(link), ""))
                e = self.w.new("new")
                if secure:
                    self.w.securemode()
                self.assertTrue(self.w.save())
                self.assertTrue(link.is_symlink())
                self.assertEqual(real.read_text(), "new")
                self.assertEqual((e.path, e.isModified()), (str(real), False))


class EncodingTest(FileCase):
    def test_opening_and_saving_keeps_the_encoding(self):
        for name, data, encoding in (
            ("plain", b"hello", "utf-8"),
            ("utf8", b"caf\xc3\xa9", "utf-8"),
            ("utf8-bom", b"\xef\xbb\xbfcaf\xc3\xa9", "utf-8-sig"),
            ("utf16", b"\xff\xfec\x00a\x00f\x00\xe9\x00", "utf-16"),
        ):
            with self.subTest(name):
                self.path = self.folder / name
                e = self.open(data)
                self.assertEqual(e.text(), "hello" if name == "plain" else "café")
                self.assertEqual(e.encoding, encoding)
                self.assertTrue(self.w.save())
                self.assertEqual(self.path.read_bytes(), data)
        self.choose.assert_not_called()

    def test_big_endian_utf16(self):
        e = self.open(b"\xfe\xff\x00c\x00a\x00f\x00\xe9")
        self.assertEqual((e.text(), e.encoding), ("café", "utf-16"))
        self.assertTrue(self.w.save())
        self.assertEqual(self.reopen().text(), "café")

    def test_older_encodings_are_asked_about(self):
        self.choose.return_value = ("cp1252", True)
        e = self.open(b"caf\xe9 \x80")
        self.assertEqual((e.text(), e.encoding), ("café €", "cp1252"))
        self.assertTrue(self.w.save())
        self.assertEqual(self.path.read_bytes(), b"caf\xe9 \x80")

    def test_files_that_are_not_opened(self):
        tabs = self.w.active.count()
        self.path.write_bytes(b"caf\xe9")
        self.w.load(str(self.path))                     # the question was cancelled
        self.warning.assert_not_called()
        self.path.write_bytes(b"\x7fELF\x00\x01")
        self.w.load(str(self.path))
        self.assertIn("Binary", self.warning.call_args.args[2])
        self.assertEqual(self.w.active.count(), tabs)

    def test_changing_the_save_encoding(self):
        e = self.open("café".encode())
        self.choose.return_value = ("utf-8-sig", True)
        self.w.encoding()
        self.assertTrue(self.w.save())
        self.assertEqual(self.path.read_bytes(), b"\xef\xbb\xbfcaf\xc3\xa9")
        e = self.reopen()
        self.assertEqual((e.text(), e.encoding), ("café", "utf-8-sig"))

    def test_changed_save_encoding_counts_as_unsaved(self):
        e = self.open(b"hi")
        self.choose.return_value = ("utf-8-sig", True)
        self.w.encoding()
        self.assertTrue(e.isModified())
        self.assertIn("*", self.w.active.tabText(self.w.active.indexOf(e)))
        e.insertAt("!", 0, 0)
        e.undo()                                        # the text is as it was, the encoding is not
        self.assertEqual(e.text(), "hi")
        self.assertTrue(e.isModified())
        self.question.return_value = Button.Cancel
        self.w.closecurrent()
        self.question.assert_called_once()
        self.assertIs(self.w.ed(), e)
        self.w.saveall()
        self.assertEqual(self.path.read_bytes(), b"\xef\xbb\xbfhi")
        self.assertFalse(e.isModified())
        self.assertNotIn("*", self.w.active.tabText(self.w.active.indexOf(e)))

    def test_every_wide_encoding_can_be_reopened(self):
        self.choose.side_effect = lambda *a: (a[3][a[4]], True)     # accept the suggested encoding
        for encoding in ("utf-16", "utf-16-le", "utf-16-be", "utf-32"):
            for text in ("hello\n", "caf\u00e9 \u4e00\n", "\u043f\u0440\u0438\u0432\u0435\u0442\r\n\u043c\u0438\u0440\r\n"):
                with self.subTest(encoding, text=text):
                    e = self.open(b"")
                    e.setText(text)
                    e.encoding = encoding
                    self.assertTrue(self.w.save())
                    data = self.path.read_bytes()
                    e = self.reopen()
                    self.assertEqual((e.text(), e.encoding), (text, encoding))
                    self.assertTrue(self.w.save())
                    self.assertEqual(self.path.read_bytes(), data)
                    self.w.active.removeTab(self.w.active.currentIndex())

    def test_binary_files_are_still_refused(self):
        self.choose.side_effect = lambda *a: (a[3][a[4]], True)
        for data in (b"\x7fELF\x02\x01\x01\x00\x00\x00", b"\x01\x00\x02\x00\x03\x00", b"\x00" * 8, b"a\x00b", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"):
            with self.subTest(data):
                self.path.write_bytes(data)
                self.warning.reset_mock()
                self.w.load(str(self.path))
                self.warning.assert_called_once()
                self.assertNotEqual(self.w.ed().path, str(self.path))

    def test_detect_text_encoding(self):
        self.answer(QFileDialog, "getOpenFileName", (str(self.path), ""))
        for data, expected in (
            (b"\xef\xbb\xbfhi", "UTF-8 BOM"),
            (b"\xff\xfeh\x00", "UTF-16 LE"),
            (b"\xfe\xff\x00h", "UTF-16 BE"),
            (b"\xff\xfe\x00\x00h\x00\x00\x00", "UTF-32 LE"),    # starts like UTF-16 LE
            (b"\x00\x00\xfe\xff\x00\x00\x00h", "UTF-32 BE"),
            (b"h\x00i\x00", "Binary or BOM-less"),
            (b"hi", "ASCII"),
            (b"caf\xc3\xa9", "Likely UTF-8"),
            (b"caf\xe9!", "Not valid UTF-8"),
            (b"a" * (1024 * 1024 - 1) + b"\xc3\xa9", "Likely UTF-8"),   # the sample ends inside a letter
        ):
            with self.subTest(expected, size=len(data)):
                self.path.write_bytes(data)
                self.w.detect_encoding()
                self.assertTrue(self.information.call_args.args[2].startswith(expected), self.information.call_args)


class BackupTest(FileCase):
    def root(self, ages=()):
        """A backup folder for self.path holding one version per age in days, each named after its age."""
        root = self.folder / "versions"
        for age in ages:
            self.path.write_text(f"{age} days")
            known = set(root.glob("*/*"))
            create_backup(self.path, root)
            made, = set(root.glob("*/*")) - known
            when = time.time() - age * 86400
            os.utime(made, (when, when))
        return root

    def texts(self, root):
        return sorted(f.read_text() for f in root.glob("*/*"))

    def test_saving_keeps_the_previous_version(self):
        e = self.open(b"one\r\n")
        for text in ("two", "three"):
            e.setText(text)
            self.assertTrue(self.w.save())
        self.assertEqual(self.path.read_bytes(), b"three")
        self.assertEqual(self.versions(), [b"one\r\n", b"two"])

    def test_new_file_has_nothing_to_back_up(self):
        root = self.folder / "versions"
        create_backup(self.path, root, 1)
        self.assertFalse(root.exists())

    def test_kept_without_limit_by_default(self):
        root = self.root((5, 4, 3, 2, 1))
        self.path.write_text("now")
        create_backup(self.path, root)
        self.assertEqual(len(self.texts(root)), 6)

    def test_limit_removes_the_oldest(self):
        root = self.root((1, 4, 2, 3))
        self.path.write_text("now")
        create_backup(self.path, root, 3)
        self.assertEqual(self.texts(root), ["1 days", "2 days", "now"])

    def test_limit_is_per_document(self):
        root = self.root((3, 2))
        other = self.folder / "other.txt"
        other.write_text("other")
        create_backup(other, root, 1)
        self.assertEqual(self.texts(root), ["2 days", "3 days", "other"])

    def test_failed_backup_removes_nothing(self):
        root = self.root((2, 1))
        with mock.patch("shutil.copyfile", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                create_backup(self.path, root, 1)
        self.assertEqual(self.texts(root), ["1 days", "2 days"])

    def test_failed_saves_do_not_use_up_the_limit(self):
        self.w.settings["backup_keep"] = 2
        e = self.open(b"one")
        for text in ("two", "three"):
            time.sleep(0.05)                            # so the versions have different times
            e.setText(text)
            self.assertTrue(self.w.save())
        self.assertEqual(self.versions(), [b"one", b"two"])
        e.setText("price: 5 \u20ac")
        e.encoding = "latin-1"
        self.assertFalse(self.w.save())
        e.encoding = "utf-8"
        with mock.patch("os.replace", side_effect=OSError("disk trouble")):
            self.assertFalse(self.w.save())
        self.assertEqual(self.versions(), [b"one", b"two"])

    def test_cleanup_trouble_does_not_fail_the_save(self):
        self.w.settings["backup_keep"] = 1
        e = self.open(b"one")
        e.setText("two")
        with mock.patch("backups.prune", side_effect=OSError("cannot delete")):
            self.assertTrue(self.w.save())
        self.assertEqual(self.path.read_bytes(), b"two")
        self.assertFalse(e.isModified())

    def test_backups_are_private(self):
        root = self.root((1,))
        self.path.chmod(0o644)
        create_backup(self.path, root)
        for f in root.glob("*/*"):
            self.assertEqual(f.stat().st_mode & 0o077, 0)
            self.assertEqual(f.parent.stat().st_mode & 0o077, 0)

    def test_preference_applies_on_the_next_save(self):
        number = self.answer(QInputDialog, "getInt", (1, True))
        self.question.return_value = Button.No
        self.w.backup_preferences()
        self.assertEqual(self.w.settings.get("backup_keep", 0), 0)
        self.question.return_value = Button.Yes
        e = self.open(b"one")
        e.setText("two")
        self.assertTrue(self.w.save())
        self.w.backup_preferences()
        self.assertEqual(self.versions(), [b"one"])
        time.sleep(0.05)                                # so the two versions have different times
        e.setText("three")
        self.assertTrue(self.w.save())
        self.assertEqual(self.versions(), [b"two"])
        number.return_value = (0, True)
        self.w.backup_preferences()
        self.assertEqual(self.w.settings["backup_keep"], 0)

    def test_secure_document_is_not_backed_up(self):
        e = self.open(b"secret")
        self.w.securemode()
        e.setText("new secret")
        self.assertTrue(self.w.save())
        self.assertEqual(self.path.read_bytes(), b"new secret")
        self.assertEqual(self.versions(), [])

    def test_backup_manager_deletes_only_old_ones(self):
        root = self.root((40, 20, 1))
        self.answer(QInputDialog, "getInt", (30, True))
        with mock.patch("tools.ROOT", self.folder):
            with mock.patch.object(self.w, "preview", return_value=False):
                self.w.backup_manager()
            self.assertEqual(self.texts(root), ["1 days", "20 days", "40 days"])
            with mock.patch.object(self.w, "preview", return_value=True) as preview:
                self.w.backup_manager()
        self.assertEqual(len(preview.call_args.args[1]), 1)
        self.assertEqual(self.texts(root), ["1 days", "20 days"])


if __name__ == "__main__":
    unittest.main()
