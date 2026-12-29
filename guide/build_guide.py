#!/usr/bin/env python3
"""Builds TuxPad-User-Guide.pdf.

Edit the text below, then run:  python3 guide/build_guide.py
Needs python3-reportlab and the DejaVu fonts (fonts-dejavu). The version number comes from
src/tuxpad/version.py. The pictures are in guide/images; guide/take_screenshots.py makes them again.
"""
import re
import sys
from pathlib import Path

from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, HRFlowable, Image, NextPageTemplate,
                                PageBreak, PageTemplate, Paragraph, Preformatted, Spacer, Table)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
VERSION = re.search(r'^VERSION = "(.+)"', (ROOT / 'src/tuxpad/version.py').read_text(), re.M)[1]

# ---------------------------------------------------------------- look

FONTS = '/usr/share/fonts/truetype/dejavu/'
for name, file in [('Sans', 'DejaVuSans'), ('Bold', 'DejaVuSans-Bold'), ('Italic', 'DejaVuSans-Oblique'),
                   ('Mono', 'DejaVuSansMono'), ('MonoBold', 'DejaVuSansMono-Bold')]:
    pdfmetrics.registerFont(TTFont(name, FONTS + file + '.ttf'))
pdfmetrics.registerFontFamily('Sans', normal='Sans', bold='Bold', italic='Italic', boldItalic='Bold')

BLUE, INK, GRAY, LINE = HexColor('#2676C5'), HexColor('#202833'), HexColor('#5C6675'), HexColor('#C9D4E2')
STRIPE, KEY, ORANGE = HexColor('#F4F7FB'), '#E7ECF3', HexColor('#E8590C')
WIDE = 484      # tables and boxes; the text itself is 472 wide


def style(name, font='Sans', size=10.3, leading=15, color=INK, **more):
    return ParagraphStyle(name, fontName=font, fontSize=size, leading=leading, textColor=color, **more)


H1 = style('h1', 'Bold', 21, 26, BLUE)
H2 = style('h2', 'Bold', 13.5, 18, spaceBefore=12, spaceAfter=4, keepWithNext=1)
BODY = style('body', spaceAfter=7)
BULLET = style('bullet', leftIndent=16, bulletIndent=3, spaceAfter=3)
STEP = style('step', leftIndent=22, bulletIndent=0, spaceAfter=4)
QUESTION = style('question', 'Bold', spaceAfter=1, keepWithNext=1)
ANSWER = style('answer', leftIndent=12, spaceAfter=8)
CELL = style('cell', size=9.4, leading=13)
HEAD = style('head', 'Bold', 9.4, 13, white)
SMALL = style('small', size=9.2, leading=13)
CAPTION = style('caption', 'Italic', 8.6, 11.5, GRAY, alignment=TA_CENTER, spaceBefore=3, spaceAfter=6)
BOX = style('box', size=9.8, leading=14)
CODE = style('code', 'Mono', 9.3, 13, leftIndent=6, spaceAfter=12)

story = []
steps = 0


def markup(text):
    """<kbd> is a key to press, <code> is a file name or command."""
    text = text.replace('<kbd>', f'<font name="MonoBold" size="9" backColor="{KEY}">').replace('</kbd>', '</font>')
    return text.replace('<code>', '<font name="Mono" size="CODESIZE">').replace('</code>', '</font>')


def add(*flowables):
    global steps
    steps = 0
    story.extend(flowables)


def text(content, look):
    return Paragraph(markup(content).replace('CODESIZE', f'{look.fontSize - 0.8:g}'), look)


def h1(title, new_page=False):
    if new_page:
        add(PageBreak())
    elif not isinstance(story[-1], PageBreak):
        add(CondPageBreak(150), Spacer(0, 8))
    heading = Paragraph(title, H1)
    heading.outline = 0
    add(heading, HRFlowable('100%', 1.2, color=BLUE, spaceBefore=6, spaceAfter=10))


def h2(title, room=110):
    """room: start a new page if less than this is left."""
    heading = Paragraph(title, H2)
    heading.outline = 1
    add(CondPageBreak(room), heading)


def p(content):
    add(text(content, BODY))


def small(content):
    add(text(content, SMALL))


def bullet(content):
    add(Paragraph(markup(content).replace('CODESIZE', '9.5'), BULLET, bulletText='\u2022'))


def step(content):
    """A numbered step. The numbers start again after anything else."""
    global steps
    number = steps + 1
    add(Paragraph(markup(content).replace('CODESIZE', '9.5'), STEP, bulletText=f'{number}.'))
    steps = number


def question(asked, answer):
    add(text(asked, QUESTION), text(answer, ANSWER))


def pre(command):
    add(Preformatted(command, CODE))


def caption(content):
    add(Paragraph(content, CAPTION))


def box(word, content, color, background):
    t = Table([[text(f'<font name="Bold" color="{color}">{word}.</font> {content}', BOX)]], [WIDE])
    t.setStyle([('BACKGROUND', (0, 0), (-1, -1), HexColor(background)), ('LINEBEFORE', (0, 0), (0, -1), 3, HexColor(color)),
                ('LEFTPADDING', (0, 0), (-1, -1), 12), ('RIGHTPADDING', (0, 0), (-1, -1), 10),
                ('TOPPADDING', (0, 0), (-1, -1), 7), ('BOTTOMPADDING', (0, 0), (-1, -1), 8)])
    t.spaceBefore, t.spaceAfter = 3, 9
    add(t)


def tip(content):
    box('Tip', content, '#2676C5', '#EAF2FB')


def note(content):
    box('Note', content, '#B8860B', '#FBF5E3')


def careful(content):
    box('Careful', content, '#C0392B', '#FBEBE9')


def table(first, rows, head=None, after=0):
    """Rows of (name, text). first is the width of the name column."""
    def cell(content, bold):
        if content.startswith('<code>') and content.endswith('</code>') and content.count('<code>') == 1:
            return Paragraph(content[6:-7], style('codecell', 'Mono', 8.6, 13))
        return text(f'<b>{content}</b>' if bold and '<kbd>' not in content else content, CELL)
    cells = [[cell(a, not head), cell(b, False)] for a, b in rows]
    if head:
        cells.insert(0, [Paragraph(h, HEAD) for h in head])
    t = Table(cells, [first, WIDE - first], repeatRows=1 if head else 0)
    t.setStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 4), ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('ROWBACKGROUNDS', (0, 0), (-1, -1), [white, STRIPE]), ('LINEBELOW', (0, 0), (-1, -1), 0.4, LINE)]
               + ([('BACKGROUND', (0, 0), (-1, 0), BLUE)] if head else []))
    t.spaceAfter = after
    add(t)


def numbers(rows):
    """What the numbered spots in a picture are."""
    t = Table([[Paragraph(str(n), style('number', 'Bold', 9.4, 13, ORANGE)), text(content, CELL)] for n, content in enumerate(rows, 1)],
              [22, WIDE - 22])
    t.setStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 4)])
    add(t)


def picture(file, width):
    """A picture with a thin frame, at its own proportions."""
    path = HERE / 'images' / file
    image = Image(str(path))
    t = Table([[Image(str(path), width, width * image.imageHeight / image.imageWidth)]])
    t.setStyle([('BOX', (0, 0), (-1, -1), 0.8, LINE)] + [(side + 'PADDING', (0, 0), (-1, -1), 1) for side in ('LEFT', 'RIGHT', 'TOP', 'BOTTOM')])
    return t


def show(file, width=484):
    add(picture(file, width))


def beside(left, first, right):
    """A picture with text, or another picture, to its right."""
    t = Table([[left, right if not isinstance(right, str) else text(right, CELL)]], [first, WIDE - first])
    t.setStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 3)])
    add(t)


# ---------------------------------------------------------------- text

add(NextPageTemplate('page'), PageBreak())
add(Paragraph('Contents', H1), HRFlowable('100%', 1.2, color=BLUE, spaceBefore=6, spaceAfter=12))
toc = TableOfContents(dotsMinLevel=0)
toc.levelStyles = [style('toc', size=11, leading=22)]
add(toc)
add(PageBreak())

h1("1. Welcome to TuxPad")
p("TuxPad is a text editor for Linux. Use it to write notes, change settings files, read and write program code, look through log files, and compare two versions of a file. If you have used Notepad++ on Windows, TuxPad will feel familiar.")
p("You do not need to use the terminal to use TuxPad. Everything in this guide is done with menus, buttons and the keyboard.")

h2("What makes TuxPad useful")
bullet("<b>Tabs.</b> Open as many files as you like. Each one gets its own tab.")
bullet("<b>Your work is protected.</b> If the computer shuts down or TuxPad closes unexpectedly, your unsaved text comes back the next time you start it. Every time you save over an existing file, TuxPad also keeps the older version.")
bullet("<b>Easy-to-read code.</b> Program code is colored automatically, and you can change the colors and the theme to suit your eyes.")
bullet("<b>Spell check.</b> Misspelled words are underlined in red while you type.")
bullet("<b>Handy tools.</b> Search a whole folder, compare files, tidy up lists, view and edit raw bytes, watch a log file live, and more.")
bullet("<b>Private.</b> Your text stays on your computer. TuxPad only goes online to look for updates.")
bullet("<b>Free software.</b> You may use, share and change TuxPad (see chapter 14).")
tip("Press <kbd>F1</kbd> at any time to open this guide, or use <b>Help → User guide (PDF)</b>.")

h1("2. Installing and starting TuxPad")

h2("Installing")
step(f"Download the package file, called <b>tuxpad_{VERSION}_all.deb</b>.")
step("Double-click it. On most Linux desktops your software installer opens.")
step("Press <b>Install</b> and type your password when asked. TuxPad installs the extra parts it needs automatically, including the English spelling dictionary.")
p("If double-clicking does nothing, you can use this one command instead. Open a terminal, then copy and paste:")
pre(f"sudo apt install ./tuxpad_{VERSION}_all.deb")

h2("Starting TuxPad")
bullet("Search for <b>TuxPad</b> in your application launcher. It is also listed under <b>Utilities</b> and <b>Development</b>.")
bullet("Right-click any text file in your file manager, choose <b>Open With</b>, then <b>TuxPad</b>.")
bullet("To keep a shortcut on your desktop, start TuxPad and choose <b>Linux → Create desktop shortcut</b>.")

h2("Updating and removing")
p("To update, install the newer package file the same way. Your settings, recovery files and backups are kept. To remove TuxPad, use your software installer, or run <code>sudo apt remove tuxpad</code> in a terminal.")

h2("Hearing about new versions")
p("At most once a day, TuxPad looks up the number of the newest version on GitHub. If yours is older, a bar appears below the toolbar.")
bullet("<b>Update now</b> downloads the new version, checks it, asks for your password and installs it. Then you can restart TuxPad. Nothing is installed until you click it.")
bullet("<b>Skip this version</b> hides the bar until an even newer version comes out.")
bullet("To look right now, choose <b>Help → Check for a new version</b>.")
bullet("To turn the notices and the daily check off, untick <b>Help → Tell me about new versions</b>.")
p("Nothing about you or your files is sent.")

h1("3. A tour of the window", new_page=True)
show('tour.png')
caption("TuxPad with two files open. The numbers are explained below.")
numbers([
    "<b>Menu bar.</b> Every feature is in one of these menus. The table below says what each menu is for.",
    "<b>Toolbar.</b> One-click buttons for common jobs: New, Open, Save, Save All, Cut, Copy, Paste, Undo, Redo, Insert date or time, Check spelling, Find / Replace, Replace, Bookmark, Font size, Terminal, Duplicate file finder, Hex editor, Appearance and Find a function or setting. Hover the mouse over a button to see its name.",
    "<b>Tabs.</b> One per open file. A star (*) after the name means the file has changes that are not saved yet. Click the small x to close a tab. Right-click a tab to rename it. You can drag tabs to put them in a different order.",
    "<b>Line numbers.</b> The small boxes with a minus sign next to them fold a block of code out of the way. Click one to hide the block, and click again to show it. The numbers grow and shrink with the text.",
    "<b>Editing area.</b> This is where you type. The line you are on is shaded lightly.",
    "<b>Status bar.</b> Shows the line and column you are on, how many lines the file has, its text encoding (utf-8 is the usual one) and where the file is stored.",
])

h2("Finding a function or setting", room=330)
p("If you do not know which menu something is in, press <kbd>Ctrl+Shift+P</kbd>, click the last button on the toolbar (a list with a magnifying glass), or choose <b>Help → Find a function or setting…</b>. Type a word or two. Everyday words such as <i>today</i>, <i>dark</i> or <i>capitals</i> work too, and small typing mistakes are forgiven.")
show('find-function.png', 330)
caption("Looking for the date functions.")
p("The list shows what TuxPad found, which menu it is in and its shortcut. Settings inside a window, such as the toolbar icon size, are listed too. Use the arrow keys to choose one and press <kbd>Enter</kbd>, or double-click it. TuxPad then does it, or opens the window it is in.")

h2("What is in each menu")
p("Every menu entry has a small picture of what it does. For settings you can switch on and off, a green tick on the picture means <b>on</b>.")
table(78, [
    ("File",
     "New, open, save, rename and close files. Also <b>Secure document mode</b> and the <b>Large text file viewer</b>."),
    ("Edit",
     "Undo, copy and paste, insert the date or time, plus tools that change your text: change letter case, sort lines, remove duplicate lines, tidy spaces, column editing and Smart paste."),
    ("Search",
     "Find and replace, go to a line, search many files at once, and bookmarks."),
    ("View",
     "Split the window in two, themes, font, font size, zoom, word wrap, read only, full screen, function list, document overview and live log monitor."),
    ("Tools",
     "Check spelling, format JSON, compare two files, change line endings, change the language and the save encoding."),
    ("Encoding",
     "Choose how the file is saved (character set and line endings)."),
    ("Language",
     "Choose which programming or file language is used for coloring."),
    ("Settings",
     "Appearance, colors, toolbar, word wrap by default, spell check, shortcuts, backups, and saving or loading your preferences."),
    ("Linux",
     "Open the folder, folder tree, command console, Git, terminal and scripts."),
    ("Utilities",
     "Version history, checksums, hex tools, duplicate finder, batch rename, password generator and more."),
    ("Macro",
     "Record a set of edits and play them back later."),
    ("Help",
     "Find a function or setting, this user guide, the About window, new versions and the diagnostics folder."),
])

h1("4. Working with files")

h2("Creating, opening and saving")
bullet("<b>New file: File → New</b> or <kbd>Ctrl+N</kbd>. You can also click the <b>+</b> button just after your last tab, or double-click the empty space beside the tabs.")
bullet("<b>Open files: File → Open…</b> or <kbd>Ctrl+O</kbd>. You can pick several files at once. You can also drag files from your file manager onto the TuxPad window.")
bullet("<b>Save:</b> <kbd>Ctrl+S</kbd>. A new file asks you where to save it and what to call it.")
bullet("<b>Save under a new name: File → Save As…</b> or <kbd>Ctrl+Shift+S</kbd>. If you pick a link to another file, TuxPad updates that file and keeps the link.")
bullet("<b>Save every open file: File → Save All</b> or <kbd>Ctrl+Alt+S</kbd>.")
bullet("<b>Close the current tab:</b> <kbd>Ctrl+W</kbd>. If there are unsaved changes, TuxPad asks whether to <b>Save</b>, <b>Discard</b> or <b>Cancel</b>.")
h2("Naming and renaming from the tab")
p("Right-click a tab and choose <b>Rename…</b>, or use <b>File → Rename…</b> for the current tab. Type the new name and press <b>OK</b>.")
bullet("<b>A document you have not saved yet</b> gets the name on its tab. When you save it, TuxPad suggests that name. The menu says <b>Name…</b> until you have given it one.")
bullet("<b>A saved file</b> is renamed on your computer too, in the same folder. Changes you have not saved stay in the tab, and the older versions stay with the file.")
bullet("TuxPad never renames over another file. If the name is taken, it tells you and nothing changes.")
bullet("If you change the ending, for example from <code>.txt</code> to <code>.py</code>, the coloring changes to match.")
note("If you open a file that is already open, TuxPad simply takes you to its tab. If a file is not text (a program or a picture, for example), TuxPad says so and does not open it as text. Use the Hex viewer or Hex editor for those (chapter 10).")

h2("Files with strange characters")
p("Most files use the <b>utf-8</b> encoding. If a file does not, TuxPad asks you to pick one when you open it. <b>cp1252</b> is a good first guess for files made on Windows. If you are unsure, choose <b>Utilities → Detect text encoding</b> and select the file. TuxPad gives an estimate.")
p("Some <b>utf-16</b> files do not say which kind they are. TuxPad then asks, with its best guess already selected. If the text looks wrong, close the tab without saving, open the file again and pick another one.")
p("To save a file in a different encoding, use <b>Tools → Change Save Encoding…</b> or <b>Encoding → Save encoding</b>. The tab is then marked as unsaved. Save it to write the file in the new encoding.")

h2("Line endings")
p("Windows, Linux and older Mac files end their lines differently. The <b>Encoding</b> menu has <b>Unix LF</b>, <b>Windows CRLF</b> and <b>Mac CR</b>. Choose one to convert the whole file. This matters when you share files with Windows users or programs that are fussy.")

h1("5. Two files side by side")
p("To see two files at the same time, open both, make the one you want to move the current tab, and choose <b>View → Split / Move Tab</b>. The tab jumps into a second pane. Do it again to send the tab back. Drag the thin divider between the panes to make one wider.")
show('split-view.png')
caption("A code file on the left and a notes file on the right.")

h2("Comparing two files")
bullet("<b>Tools → Side-by-side comparison</b>: choose exactly two files (hold <kbd>Ctrl</kbd> while you click the second one). TuxPad shows them next to each other and marks the differences.")
bullet("<b>Tools → Compare Two Files…</b>: the same idea, but the differences open as a list in a new tab. Lines starting with a minus sign are only in the first file. Lines starting with a plus sign are only in the second.")

h1("6. Your work is protected")

h2("Recovery after a crash or shutdown")
p("About every 15 seconds TuxPad quietly saves a recovery copy of every tab that has unsaved changes. If the power goes out or TuxPad closes unexpectedly, start it again and your tabs and text come back, including new files you never saved.")
p("When you close the whole TuxPad window, it does not ask about unsaved changes. It keeps them and brings them back next time. When you close a single tab, it does ask.")

h2("More than one window")
p("You can have several TuxPad windows open. Starting TuxPad again opens another one, and so does opening a file from your file manager. Each window keeps its own recovery copy, so no window can overwrite the unsaved text of another.")
bullet("A second window does not repeat the tabs of the first one.")
bullet("Tabs from windows you have closed come back in the next window you open, all together.")

h2("Older versions of your files")
p("Every time you save over an existing file, TuxPad first keeps a copy of what was there. To get an old copy back:")
step("Open the file, then choose <b>Utilities → File version history</b>.")
step("Pick a copy from the list. The names show the date and time they were made, and the newest is first.")
step("The old copy opens in a new tab. Nothing is overwritten. Use <b>Save As</b> to keep it.")
p("By default every version is kept. To keep only the newest few per file, choose <b>Settings → Backup preferences</b> and type how many to keep (0 means keep everything). A save that fails does not use up one of them. To clear out old copies, use <b>Settings → Backup manager</b>. It asks for an age in days, shows you the list, and only deletes after you confirm.")

h2("Private documents: Secure document mode")
p("For a tab with passwords or other private text, choose <b>File → Secure document mode</b> and confirm. TuxPad then leaves that tab out of recovery copies and version backups, and macros are not recorded in it. Because it is not kept for you, closing the window asks whether to save it. Copies made before you turned the mode on are not erased.")

h1("7. Finding things", new_page=True)

h2("Find and replace")
p("Press <kbd>Ctrl+F</kbd> (or <kbd>Ctrl+H</kbd>). If you have selected some text, it is filled in for you.")
beside(picture('find.png', 235.8), 250, "<b>Find</b>: type what you are looking for.<br/><br/><b>Replace</b>: type what it should become.<br/><br/><b>Regular expression</b>: tick this only if you want to use search patterns for advanced searches.<br/><br/><b>Match case</b>: tick it to treat capital and small letters as different.<br/><br/><b>Find next</b> jumps to the next match and goes back to the start when it reaches the end. Press <kbd>F3</kbd> to repeat it without opening the box.<br/><br/><b>Replace all</b> changes every match in the whole document in one go and tells you how many it changed.")
tip("If Replace all was not what you wanted, press <kbd>Ctrl+Z</kbd> once. It undoes the whole replacement.")

h2("Go to a line")
p("<kbd>Ctrl+G</kbd> asks for a line number and takes you there.")

h2("Searching many files")
bullet("<b>Search → Find in open documents</b> looks through every tab.")
bullet("<b>Search → Find in files</b> (<kbd>Ctrl+Shift+F</kbd>) asks for the text, then for a folder to search. The search ignores capital letters.")
bullet("The results appear in a list at the bottom of the window, showing the file, the line number and the line. <b>Double-click a result</b> to open the file at that line. TuxPad shows up to 5,000 results.")

h2("Replacing in many files")
bullet("<b>Search → Replace in open documents</b> replaces text in every open tab. It tells you how many matches it found and asks first. Your files are not saved until you save them.")
bullet("<b>Search → Replace in files (preview)</b> works on a whole folder. You choose the folder, the text to find and the new text. TuxPad shows a list of the files and match counts and waits for your OK. It only changes plain UTF-8 text files and skips any file that is open in TuxPad.")
careful("Replacing in files changes the files on disk. Read the preview list before you press OK.")

h2("Bookmarks")
p("Bookmarks mark lines you want to come back to.")
table(170, [
    ("<kbd>Ctrl+F2</kbd>",
     "Add or remove a bookmark on the current line"),
    ("<kbd>F2</kbd>",
     "Jump to the next bookmark"),
    ("<kbd>Shift+F2</kbd>",
     "Jump to the previous bookmark"),
    ("Search → Clear bookmarks",
     "Remove all bookmarks"),
    ("Search → Copy bookmarked lines",
     "Copy the text of every bookmarked line, ready to paste elsewhere"),
])

h2("Function list and overview")
bullet("<b>View → Function list</b> lists the functions and classes in a code file. Double-click an entry, or select it and press Enter, to jump to it. The list is a snapshot, so open it again after big changes.")
bullet("<b>View → Document overview</b> adds a tiny picture of the whole file at the side. Click in it to jump to that part.")

h1("8. Making text easier to read", new_page=True)

h2("Zoom, font and wrapping")
bullet("<b>Font size:</b> click the <b>Font size</b> button on the toolbar (the two letter As), or choose <b>View → Font size</b>, and pick a size. <b>Other size…</b> takes any size from 4 to 200. It changes the text in every open tab and is remembered the next time you start TuxPad.")
bullet("<b>Quick zoom:</b> <kbd>Ctrl++</kbd> and <kbd>Ctrl+-</kbd> make the text of the current tab bigger or smaller for now. Picking a font size cancels the zoom.")
bullet("<b>Different font: View → Font…</b> (also in Settings). It is remembered too.")
bullet("<b>Long lines: View → Toggle Word Wrap</b> wraps long lines to fit the window instead of running off the side. It affects only the current tab. To have wrapping on every time you start TuxPad, tick <b>Settings → Word wrap by default</b>. That applies to all open tabs and every file you open from then on.")
bullet("<b>Show hidden characters: View → Show whitespace</b> and <b>View → Show line endings</b>.")
bullet("<b>Read only: View → Read only</b> stops you changing the current tab by accident. Choose it again to edit.")
bullet("<b>Full screen:</b> <kbd>F11</kbd>.")
bullet("<b>Counts: View → Document summary</b> shows how many characters, words, lines and bytes the file has.")

h2("Language coloring")
p("TuxPad colors a file according to its type, which it works out from the file name (for example <code>.py</code> for Python). If the coloring is wrong or missing, choose <b>Language → Select language</b> or <b>Tools → Change Syntax…</b> and pick the right language. Choose <b>Plain text</b> to turn coloring off.")

h2("Themes")
p("Choose <b>Settings → Appearance…</b> (the gear button on the toolbar). To switch quickly between light and dark, use <b>View → Toggle Dark Theme</b>.")
beside(picture('theme-classic.png', 234), 242, picture('theme-midnight.png', 234))
caption("The Classic theme (left) and the Midnight theme (right).")
beside(picture('appearance.png', 223.2), 240, "<b>Theme</b>: six TuxPad themes (Classic, Modern, Dark, Midnight, Retro and High Contrast), <b>KDE Native</b> to match your desktop, or <b>Custom</b>.<br/><br/><b>Toolbar icon size</b> makes the toolbar buttons bigger or smaller.<br/><br/><b>Show text under icons</b> adds a label below each button.<br/><br/>The five color buttons (Chrome, Paper, Text, Border, Accent) let you design your own look. Click any of them and the theme switches to Custom.")

h2("Syntax colors: fixing hard-to-read text")
p("If some code colors are hard to see, such as dark blue on a dark background, TuxPad can fix them for you. It automatically brightens (on dark themes) or darkens (on light themes) any color that is too hard to read, and it keeps the same hue. You can also pick your own colors.")
step("Open a file and make sure its language is set (see above).")
step("Choose <b>Settings → Syntax colors…</b>.")
step("Every part of the language is listed in its real color on your real background, for example <i>Comment</i>, <i>Keyword</i> or <i>String</i>. Any that are very hard to read are flagged.")
step("Double-click a part, or select it and press <b>Change color…</b>, then choose a color. Changed ones are shown in bold and marked <i>custom</i>.")
step("Press <b>OK</b> to keep your changes, or <b>Cancel</b> to throw them away.")
show('syntax-colors.png', 274)
caption("The Syntax colors window on the Midnight theme.")
bullet("<b>Reset token</b> puts one part back to normal. <b>Reset this language</b> puts all parts of that language back.")
bullet("<b>Automatically brighten colors that are hard to read</b> is ticked by default. Untick it to see the original colors. Colors you chose yourself are never changed by this option.")
bullet("Colors are remembered separately for each language, so changing Python does not change Bash.")

h2("Editor text and background colors")
p("<b>Settings → Editor colors</b> asks you to pick the main text color and then the background color for the editing area. It does not change the language colors above.")

h2("Toolbar")
p("Choose <b>Settings → Customize toolbar…</b>. Drag items to change their order, use <b>Add</b> to put a menu action on the toolbar, and <b>Remove</b> to take one off. You can also drag the toolbar itself to a different edge of the window.")
tip("If you customized your toolbar, buttons that came with a newer version are not on it yet. Pick them from the list in this window and press <b>Add</b>: <b>Edit/Insert date or time</b>, <b>Tools/Check spelling…</b> and <b>Help/Find a function or setting…</b> (new in 2.7.0), and <b>View/Font size</b> (2.6.1).")

h2("Starting over")
p("<b>Settings → Reset appearance</b> puts back the theme, toolbar, editor colors and syntax colors after asking you to confirm. Your font, its size and your other settings are kept.")

h1("9. Editing tools")

h2("Spell check")
p("TuxPad checks your spelling while you type and puts a wavy <b>red underline</b> under words it does not know. The word you are still typing is left alone until you finish it or pause.")
show('spelling.png', 330)
caption("Right-click an underlined word to see suggestions.")
bullet("<b>Right-click an underlined word</b> and pick the right spelling at the top of the menu.")
bullet("<b>Add to my dictionary</b> keeps a word, such as a name, from being underlined again. <b>Ignore for now</b> does so only until you close TuxPad.")
bullet("<b>Check the whole document:</b> press <kbd>F7</kbd>, click the <b>abc</b> button, or choose <b>Tools → Check spelling…</b>. TuxPad stops at each word it does not know. Pick or type the right word and press <b>Change</b>, or <b>Change all</b> to fix every copy of it from there on.")
bullet("<b>Turn the underlines off or on:</b> <b>Settings → Check spelling as you type</b>.")
bullet("<b>Remove a word you added:</b> <b>Settings → My dictionary…</b> shows your words, one on each line.")
bullet("<b>Another language:</b> <b>Settings → Spell check language…</b> lists the dictionaries on your computer. To add one, install its package with your software installer, for example <code>hunspell-es</code> for Spanish, then start TuxPad again.")
note("In program code only comments and quoted text are checked. Web addresses, file names, words with numbers in them, short words in capitals and names like TuxPad are skipped everywhere. Tabs that are read only are not checked. Spell check works on your own computer and sends nothing anywhere.")

h2("Date and time")
p("Click the calendar button on the toolbar, or choose <b>Edit → Insert date or time</b>. Then pick what to insert at the cursor:")
table(170, [
    ("Insert date and time", "<kbd>F5</kbd> &nbsp; for example 2026-12-26 14:30:00"),
    ("Insert date", "<kbd>Shift+F5</kbd> &nbsp; for example 2026-12-26"),
    ("Insert time", "<kbd>Ctrl+F5</kbd> &nbsp; for example 14:30:00"),
], after=8)

h2("Changing text")
p("These all live in the <b>Edit</b> menu. They change the <b>selected text</b>. If nothing is selected, they change the <b>whole file</b>. Each one can be undone with one press of <kbd>Ctrl+Z</kbd>.")
table(130, [
    ("Letter case",
     "Uppercase, Lowercase, Title case, Invert case, Sentence case"),
    ("Sorting and lists",
     "Sort ascending, Sort descending, Reverse lines, Remove duplicate lines, Remove empty lines, Remove blank lines, Join lines"),
    ("Tidying",
     "Trim trailing whitespace, Trim leading whitespace, Tabs to spaces, Spaces to tabs"),
    ("Quick inserts",
     "<b>Duplicate Line</b> <kbd>Ctrl+D</kbd> copies the current line below itself."),
    ("Tools menu and Utilities menu",
     "<b>Format JSON</b> and <b>Format XML</b> tidy up data files. <b>Base64</b> and <b>URL</b> encode and decode text."),
])

h2("Editing several places at once")
bullet("<b>Edit → Column selection</b> switches to block selection: drag to select a rectangle of text, so you can work on a column. Choose it again to go back to normal selection.")
bullet("<b>Edit → Enable multiple selections</b> lets you hold <kbd>Ctrl</kbd> and click to place extra cursors. What you type then appears at every cursor.")
bullet("<b>Edit → Column insert</b>: click where the new column should start, choose this, say how many lines, and type the text. TuxPad adds that text at the same position on each of those lines.")

h2("Smart paste")
p("<b>Edit → Smart paste</b> pastes what you copied and, if it is JSON or XML data, neatly lays it out so it is easy to read.")

h2("Macros: repeat your edits", room=180)
p("A macro remembers the typing and deleting you do, so you can repeat it later.")
step("Click where you want to begin and choose <b>Macro → Start recording</b>. The status bar says <i>Recording text edits</i>.")
step("Type and delete what you want to repeat.")
step("Choose <b>Macro → Stop and save</b> and pick a place to save the macro file.")
step("Later, click where you want it to happen and choose <b>Macro → Play saved macro</b>, then pick the file.")
note("Macros repeat typing and deleting only, starting from wherever your cursor is. They do not repeat menu commands. If the text where a macro tries to delete is different, TuxPad refuses to play it instead of making a mess.")

h1("10. Tools for files and folders")
p("Most of these are in the <b>Utilities</b> menu. Many ask for a file or folder first.")
table(150, [
    ("File metadata",
     "Choose a file and a new tab shows facts about it, such as its size, permissions and owner."),
    ("Detect text encoding",
     "Guesses which text encoding a file uses (from its first megabyte)."),
    ("Large text file viewer",
     "(File menu.) Opens huge files a page at a time with <b>Previous</b> and <b>Next</b> buttons, so they do not slow the computer down."),
    ("Live log monitor",
     "(View menu.) Shows the end of a log file and keeps adding new lines as they are written, once a second. Good for watching what a program is doing."),
    ("CSV viewer / editor",
     "Shows the comma-separated file in the current tab (like a spreadsheet export) as a table. Change cells, press <b>OK</b>, and the text is updated."),
    ("Hex file viewer / Hex editor",
     "Shows the raw bytes of any file. The viewer shows the first megabyte. The editor can search for bytes (for example <code>ff 00</code>) and saves your changes as a <b>copy</b>, never over the original."),
    ("Recover readable text",
     "For a damaged or unknown file: pulls out any readable text fragments and puts them in a new tab."),
    ("Duplicate file finder",
     "Choose a folder and TuxPad finds files with identical contents. It shows a progress bar, has a <b>Cancel scan</b> button, and never deletes anything."),
    ("Batch rename (preview)",
     "Choose several files, the text to find in their names and what to put instead. You see a preview and confirm before anything is renamed."),
    ("File checksum / Verify SHA-256",
     "File checksum shows a file’s SHA-256 “fingerprint” in a new tab. Verify SHA-256 compares it with one you paste in and tells you whether they match, so you can tell a download was not damaged or changed."),
    ("Regular expression tester",
     "A practice area for search patterns: type a pattern, paste some text, press <b>Test</b>."),
    ("Password generator",
     "Makes a strong random password (12 to 256 characters) and has a <b>Copy to clipboard</b> button."),
])

h1("11. Linux tools")
p("The <b>Linux</b> menu connects the editor to the rest of your computer.")
table(150, [
    ("Open containing folder",
     "Opens the folder of the current file in your file manager."),
    ("Folder workspace",
     "Choose a folder and a file tree appears on the left. Double-click a file to open it."),
    ("Command console",
     "A small panel at the bottom where you type a command and see its result. It is not interactive. Use <b>Stop command</b> if something runs too long."),
    ("Open interactive terminal",
     "Opens your desktop’s terminal window in the current file’s folder. TuxPad uses the one that matches your desktop (such as Konsole or GNOME Terminal)."),
    ("Saved command library",
     "Keep commands you use often. Type a name and the command, press <b>Save command</b>, and later select it and press <b>Run command</b>. TuxPad asks before it runs anything."),
    ("Git status / Git diff / Git log",
     "If your file is in a Git project, shows the project’s state, your changes, or the 20 latest commits in a new tab."),
    ("Run custom script",
     "Choose a <code>.py</code> or <code>.sh</code> script. After you confirm, it runs in a terminal window."),
    ("Create desktop shortcut",
     "Puts a TuxPad launcher on your desktop."),
])
careful("Commands and scripts run with your own permissions, just as if you had typed them yourself. Only run things you understand and trust.")

h1("12. Settings and your data")

h2("Keyboard shortcuts")
p("Choose <b>Settings → Shortcut mapper</b>, pick an action from the list, then type the new key combination. Leave it blank to remove the shortcut. TuxPad refuses a combination that is already used.")

h2("Moving your settings")
bullet("<b>Settings → Export preferences</b> saves your settings (theme, colors, shortcuts and so on) to a file. Use it for a backup or to copy your setup to another computer. The font and its size are not in the file, so choose those again.")
bullet("<b>Settings → Import preferences</b> loads such a file.")

h2("Where TuxPad keeps things")
p("All of it stays on your computer, in your own home folder:")
table(185, [
    ("<code>~/.local/share/tuxpad/</code>",
     "Your recovery copy and font (<code>session.json</code>, and <code>session-….json</code> for extra windows), your settings (<code>preferences.json</code>), your choice about new versions (<code>updates.json</code>) and older file versions (<code>versions</code>). Words you added to the spell check are in <code>dictionary.txt</code>."),
    ("<code>~/.local/state/tuxpad/logs/</code>",
     "A diagnostic log that records problems. Open it from <b>Help → Diagnostics: open log folder</b>. It is useful if you ever need to report a bug."),
    ("<code>~/.config/tuxpad/about.json</code>",
     "Optional. Lets you change the description or add a website in the About window."),
], after=8)
small("The folder with recovery copies and old versions is private to you. The <code>~</code> symbol means your home folder.")

h1("13. Keyboard shortcuts", new_page=True)
table(175, [
    ("New / Open / Save",
     "<code>Ctrl+N / Ctrl+O / Ctrl+S</code>"),
    ("Save As",
     "<code>Ctrl+Shift+S</code>"),
    ("Save All",
     "<code>Ctrl+Alt+S</code>"),
    ("Close tab",
     "<code>Ctrl+W</code>"),
    ("Exit",
     "<code>Ctrl+Q</code>"),
    ("Undo / Redo",
     "<code>Ctrl+Z / Ctrl+Y</code>"),
    ("Cut / Copy / Paste",
     "<code>Ctrl+X / Ctrl+C / Ctrl+V</code>"),
    ("Select all",
     "<code>Ctrl+A</code>"),
    ("Duplicate line",
     "<code>Ctrl+D</code>"),
    ("Find / Replace",
     "<code>Ctrl+F / Ctrl+H</code>"),
    ("Find next",
     "<code>F3</code>"),
    ("Go to line",
     "<code>Ctrl+G</code>"),
    ("Check spelling",
     "<code>F7</code>"),
    ("Insert date and time / date / time",
     "<code>F5 / Shift+F5 / Ctrl+F5</code>"),
    ("Find a function or setting",
     "<code>Ctrl+Shift+P</code>"),
    ("Find in files",
     "<code>Ctrl+Shift+F</code>"),
    ("Toggle bookmark",
     "<code>Ctrl+F2</code>"),
    ("Next bookmark",
     "<code>F2</code>"),
    ("Previous bookmark",
     "<code>Shift+F2</code>"),
    ("Zoom in / out (current tab)",
     "<code>Ctrl++ / Ctrl+-</code>"),
    ("Full screen",
     "<code>F11</code>"),
    ("User guide",
     "<code>F1</code>"),
], head=("Action", "Keys"), after=8)
small("Every shortcut can be changed in <b>Settings → Shortcut mapper</b>.")

h1("14. Problems, answers and about TuxPad", new_page=True)

h2("Common questions")
question("Some code colors are very hard to see.",
         "See “Syntax colors” in chapter 8. The automatic brightening is on by default. Check that it is ticked in <b>Settings → Syntax colors…</b>.")
question("Word wrap turns off every time I open a file.",
         "Tick <b>Settings → Word wrap by default</b>. TuxPad remembers it, so wrapping is on every time you start TuxPad. Untick it to turn it off again.")
question("Syntax colors says to select a language first.",
         "The file has no language yet. Choose <b>Language → Select language</b>.")
question("Correct words are underlined in red.",
         "Right-click the word and add it to your dictionary. If nearly every word is underlined, choose the right language in <b>Settings → Spell check language…</b>.")
question("I closed TuxPad and forgot to save.",
         "Start TuxPad again. Unsaved tabs come back automatically. Tabs in Secure document mode do not.")
question("I saved over something by mistake.",
         "Open the file and use <b>Utilities → File version history</b> to get an earlier copy.")
question("The terminal will not open.",
         "TuxPad needs a terminal program installed, such as Konsole, GNOME Terminal, Xfce Terminal, MATE Terminal, QTerminal or xterm. It tells you if it cannot find one.")
question("A file will not open.",
         "TuxPad refuses files that look like programs or pictures. Try the Hex viewer, or Recover readable text.")
question("The guide or license PDF will not open.",
         "Your computer needs a PDF viewer. TuxPad shows where the file is saved, so you can open it yourself.")
question("How do I start over?",
         "<b>Settings → Reset appearance</b> resets looks only. Your files are never touched.")

h2("About TuxPad")
beside(picture('about.png', 334.8), 345, "Choose <b>Help → About TuxPad</b> to see the version, the developer and the license. The About window has links to this user guide and to the license.<br/><br/><b>Developer:</b> Shawn M. Clarady<br/><b>Copyright:</b> © 2026 Shawn M. Clarady<br/><br/>TuxPad is a separate project and is not connected with Notepad++.")

h2("License")
p("TuxPad is free software. It is released under the <b>GNU General Public License, version 3 or (at your option) any later version</b>. In plain words:")
bullet("You may use TuxPad for any purpose.")
bullet("You may study how it works and change it.")
bullet("You may share copies, changed or not.")
bullet("If you share it, you must pass on the same freedoms and provide the source code.")
bullet("TuxPad comes with no warranty.")
p("The full legal text is in a separate PDF. Open it from the About window by choosing <b>View the full license (PDF)</b>.")

# ---------------------------------------------------------------- pages


def cover(canvas, doc):
    canvas.setFillColor(BLUE)
    canvas.rect(0, 462, 612, 330, stroke=0, fill=1)
    canvas.drawImage(str(HERE / 'images/logo.png'), 64, 492, 210, 210, mask='auto')
    for x, y, font, size, color, words in [
            (299, 617, 'Bold', 40, white, 'TuxPad'), (299, 580, 'Sans', 21, white, 'User Guide'),
            (299, 547, 'Sans', 12, white, f'Version {VERSION}'),
            (64, 392, 'Sans', 14, INK, 'A friendly guide to the text editor for Linux.'),
            (64, 362, 'Sans', 10.5, GRAY, 'Everything in this guide can be done with menus, buttons and the keyboard.'),
            (64, 346, 'Sans', 10.5, GRAY, 'You do not need to use the terminal.'),
            (64, 70, 'Sans', 9, GRAY, 'Copyright © 2026 Shawn M. Clarady'),
            (64, 57, 'Sans', 9, GRAY, 'TuxPad is free software, licensed under the GNU General Public License, version 3 or later.')]:
        canvas.setFillColor(color)
        canvas.setFont(font, size)
        canvas.drawString(x, y, words)


def page(canvas, doc):
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.6)
    canvas.line(64, 746, 548, 746)
    canvas.line(64, 46, 548, 46)
    canvas.setFillColor(GRAY)
    canvas.setFont('Sans', 8.5)
    canvas.drawString(64, 752, 'TuxPad User Guide')
    canvas.drawRightString(548, 752, f'Version {VERSION}')
    canvas.drawCentredString(306, 32, f'Page {doc.page}')


class Guide(BaseDocTemplate):
    def afterFlowable(self, flowable):
        level = getattr(flowable, 'outline', None)
        if level is None:
            return
        title = flowable.getPlainText()
        key = f'h{self.seq.nextf("heading")}'
        self.canv.bookmarkPage(key)
        self.canv.addOutlineEntry(title, key, level, closed=True)
        if level == 0:
            self.notify('TOCEntry', (0, title, self.page, key))


def build(out):
    doc = Guide(str(out), pagesize=letter, title=f'TuxPad User Guide (version {VERSION})', author='Shawn M. Clarady',
                subject='How to use the TuxPad text editor', creator='TuxPad')
    doc.addPageTemplates([PageTemplate('cover', Frame(64, 54, 484, 672), onPage=cover),
                          PageTemplate('page', Frame(64, 54, 484, 672), onPage=page)])
    doc.multiBuild(story)
    print(f'Wrote {out}')


if __name__ == '__main__':
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'TuxPad-User-Guide.pdf')
