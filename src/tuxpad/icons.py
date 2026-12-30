"""TuxPad's icons: small drawings on a 32 by 32 grid, and which one each menu entry uses."""
import functools
from PyQt6.QtCore import QByteArray, Qt
from PyQt6.QtGui import QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

def text(letters, x, y, size, color, family='sans-serif'):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="bold" font-family="{family}" fill="{color}">{letters}</text>'

def scaled(shape, x, y, size):
    return f'<g transform="translate({x} {y}) scale({size})">{shape}</g>'

def badge(letters, color, size=15):
    return (f'<rect x="1" y="5" width="30" height="22" rx="4" fill="{color}"/>'
            f'<text x="16" y="{16 + size * .36}" font-size="{size}" font-weight="bold" font-family="sans-serif" text-anchor="middle" fill="#fff">{letters}</text>')

# Parts that several icons share. The first four sit in the bottom right corner.
PLUS = '<circle cx="24" cy="24" r="7.5" fill="#23914c"/><path stroke="#fff" stroke-width="3" d="M19.5 24h9M24 19.5v9"/>'
CROSS = '<circle cx="23" cy="23" r="8" fill="#d9483b"/><path stroke="#fff" stroke-width="3" d="M19.5 19.5l7 7m0-7l-7 7"/>'
CHECK = '<circle cx="23" cy="23" r="8.5" fill="#23914c"/><path stroke="#fff" stroke-width="3" fill="none" d="M18.5 23l3.5 3.5 6-7"/>'
LENS = '<circle cx="19" cy="19" r="6.5" fill="#e6f5ff" stroke="#347bb5" stroke-width="3"/><path stroke="#536273" stroke-width="4.5" stroke-linecap="round" d="M24.5 24.5l5 5"/>'
SWAP = '<path stroke="#fff" stroke-width="5" d="M7 21.5h18M8 28h18"/><path fill="#d9661f" d="M6 20h15v-4l9 5.5-9 3.5v-2H6zM26 26.5H12v-3L3 28l9 4v-2.5h14z"/>'
CALENDAR = '<rect x="3" y="5" width="26" height="24" rx="2" fill="#fff" stroke="#6892b7" stroke-width="2"/><path fill="#d9483b" d="M3 5h26v7H3z"/><path stroke="#536273" stroke-width="3" d="M10 2v6M22 2v6"/><path fill="#347dcc" d="M7 15h4v4H7zM14 15h4v4h-4zM21 15h4v4h-4zM7 22h4v4H7zM14 22h4v4h-4z"/>'
CLOCK = '<circle cx="16" cy="16" r="13.5" fill="#fff" stroke="#347dcc" stroke-width="4"/><path stroke="#d9661f" stroke-width="3.5" fill="none" d="M16 7v10l6 4"/>'
GLOBE = '<circle cx="16" cy="16" r="14" fill="#93d0f5" stroke="#1f64a8" stroke-width="2.5"/><g fill="none" stroke="#1f64a8" stroke-width="2.2"><ellipse cx="16" cy="16" rx="6" ry="14"/><path d="M2 16h28M4 9h24M4 23h24"/></g>'
BOX = '<path fill="#a8703a" d="M2 4h28v8H2z"/><path fill="#d5a45b" d="M4 12h24v17H4z"/>'
GEAR = '<path fill="#8193a7" d="M12 2h8l1 5 5-1 4 7-4 3 4 4-4 7-5-1-1 5h-8l-1-5-5 1-4-7 4-4-4-3 4-7 5 1z"/><circle cx="16" cy="16" r="6" fill="#e9f0f7"/>'
SAVE = '<path fill="#347dcc" d="M4 3h22l3 3v23H4z"/><path fill="#dbeafe" d="M9 3h14v10H9zM9 19h15v10H9z"/><path fill="#234a78" d="M18 4h3v7h-3z"/>'
GIT = '<path fill="#e66c36" d="M16 1l15 15-15 15L1 16z"/><path stroke="#fff" stroke-width="2.5" fill="none" d="M10 8l12 12M16 14v10"/><g fill="#fff"><circle cx="10" cy="8" r="3"/><circle cx="22" cy="20" r="3"/><circle cx="16" cy="24" r="3"/></g>'

SHAPES = {
    'new': '<path fill="#fff" stroke="#6892b7" stroke-width="1.5" d="M6 2h12l6 6v22H6z"/><path fill="#41b86a" d="M19 15h4v5h5v4h-5v5h-4v-5h-5v-4h5z"/>',
    'open': '<path fill="#e7a52b" d="M2 8h11l3 4h14v16H2z"/><path fill="#ffd36a" d="M4 14h27l-5 14H1z"/>',
    'save': '<path fill="#347dcc" d="M4 3h22l3 3v23H4z"/><path fill="#dbeafe" d="M9 3h14v10H9zM9 19h15v10H9z"/><path fill="#234a78" d="M18 4h3v7h-3z"/>',
    'saveall': '<g transform="translate(-1 -1) scale(.76)"><path fill="#21558d" stroke="#183b61" stroke-width="1" d="M4 3h22l3 3v23H4z"/><path fill="#b9d4ef" d="M9 3h14v10H9zM9 19h15v10H9z"/><path fill="#234a78" d="M18 4h3v7h-3z"/></g><g transform="translate(9 9) scale(.76)"><path fill="#4296e5" stroke="#173e69" stroke-width="1.3" d="M4 3h22l3 3v23H4z"/><path fill="#e5f1ff" d="M9 3h14v10H9zM9 19h15v10H9z"/><path fill="#234a78" d="M18 4h3v7h-3z"/></g>',
    'copy': '<rect x="4" y="3" width="18" height="23" rx="2" fill="#93bde8"/><rect x="10" y="8" width="18" height="23" rx="2" fill="#fff" stroke="#6892b7"/><path stroke="#4884b7" d="M14 14h10m-10 5h10m-10 5h8"/>',
    'paste': '<rect x="5" y="5" width="23" height="25" rx="3" fill="#d5a45b"/><rect x="9" y="10" width="15" height="17" fill="#fff"/><rect x="11" y="2" width="11" height="7" rx="2" fill="#9ca9b8"/>',
    'cut': '<g fill="none" stroke="#7b8795" stroke-width="3"><circle cx="7" cy="24" r="5"/><circle cx="24" cy="24" r="5"/><path d="M10 20L26 3M21 20L5 3"/></g>',
    'undo': '<path fill="#3489df" d="M2 12L13 2v7h6c15 0 16 19 1 20 8-7 5-14-2-14h-5v7z"/>',
    'redo': '<g transform="translate(32 0) scale(-1 1)"><path fill="#35a765" d="M2 12L13 2v7h6c15 0 16 19 1 20 8-7 5-14-2-14h-5v7z"/></g>',
    'find': '<circle cx="13" cy="13" r="9" fill="#b8e5ff" stroke="#347bb5" stroke-width="4"/><path stroke="#536273" stroke-width="6" stroke-linecap="round" d="M20 20l9 9"/>',
    'replace': '<path fill="#e28b27" d="M2 9h19V3l10 9-10 9v-6H2zM30 23H11v6L1 20l10-9v6h19z"/>',
    'bookmark': '<path fill="#2787d8" d="M7 3h18v27l-9-7-9 7z"/>',
    'terminal': '<rect x="2" y="4" width="28" height="24" rx="3" fill="#263445" stroke="#8193a7" stroke-width="1.5"/><path stroke="#7bea8e" stroke-width="3" fill="none" d="M7 10l6 6-6 6m9 0h9"/>',
    'duplicate': '<rect x="3" y="3" width="18" height="23" rx="2" fill="#9c77d9"/><rect x="11" y="8" width="18" height="23" rx="2" fill="#d7c3f5"/><path stroke="#7148a9" stroke-width="2" d="M15 15h10m-10 5h10m-10 5h10"/>',
    'hex': '<rect x="2" y="3" width="28" height="26" rx="4" fill="#365d91"/><g fill="#fff" font-size="10" font-family="monospace"><text x="5" y="14">01</text><text x="5" y="25">AF</text></g>',
    'key': '<circle cx="10" cy="10" r="7" fill="none" stroke="#e4aa28" stroke-width="5"/><path stroke="#e4aa28" stroke-width="5" d="M15 15l14 14m-7-7 5-5"/>',
    'settings': '<path fill="#8193a7" d="M12 2h8l1 5 5-1 4 7-4 3 4 4-4 7-5-1-1 5h-8l-1-5-5 1-4-7 4-4-4-3 4-7 5 1z"/><circle cx="16" cy="16" r="6" fill="#e9f0f7"/>',
    'code': '<rect x="3" y="3" width="26" height="26" rx="4" fill="#138b83"/><path fill="none" stroke="#fff" stroke-width="2.5" d="M12 9l-6 7 6 7m8-14 6 7-6 7m-2-15-4 16"/>',
    'doc': '<path fill="#f7fafc" stroke="#6892b7" stroke-width="1.5" d="M6 2h13l7 7v21H6z"/><path fill="#a8c4df" d="M19 2v8h7z"/><path stroke="#6892b7" stroke-width="2" d="M10 15h12m-12 5h12m-12 5h9"/>',
    'font': '<g fill="none" stroke-linecap="round"><path stroke="#e28b27" stroke-width="2.8" d="M2 28l4.5-12L11 28M3.7 24h5.6"/><path stroke="#347dcc" stroke-width="4" d="M13 28L21.5 5 30 28M16.5 20h10"/></g>',
    'dirty': '<circle cx="16" cy="16" r="11" fill="#f5a623"/><path stroke="#fff" stroke-width="3" d="M16 9v9m0 3v3"/>',
    'git': '<path fill="#e66c36" d="M16 1l15 15-15 15L1 16z"/><path stroke="#fff" stroke-width="2.5" fill="none" d="M10 8l12 12M16 14v10"/><g fill="#fff"><circle cx="10" cy="8" r="3"/><circle cx="22" cy="20" r="3"/><circle cx="16" cy="24" r="3"/></g>',

    # File
    'rename': '<path fill="#f7fafc" stroke="#6892b7" stroke-width="2" d="M2 9h28v14H2z"/><path stroke="#347dcc" stroke-width="2.5" d="M6 16h9"/><path stroke="#e28b27" stroke-width="2.5" fill="none" d="M20 4h6m-3 0v24m-3 0h6"/>',
    'closetab': '<path fill="#93bde8" d="M2 28V9q0-4 4-4h11q4 0 4 4v3h9v16z"/><circle cx="21" cy="19" r="9" fill="#d9483b"/><path stroke="#fff" stroke-width="3" d="M17 15l8 8m0-8l-8 8"/>',
    'exit': '<path fill="#a8703a" d="M4 2h15v28H4z"/><circle cx="15" cy="17" r="1.8" fill="#ffd36a"/><path stroke="#d9483b" stroke-width="4" fill="none" d="M19 16h11m-5-6l6 6-6 6"/>',
    'lock': '<path fill="none" stroke="#8193a7" stroke-width="4" d="M9 15v-5a7 7 0 0 1 14 0v5"/><rect x="5" y="14" width="22" height="16" rx="3" fill="#e4aa28"/><circle cx="16" cy="21" r="2.6" fill="#5b4310"/><path stroke="#5b4310" stroke-width="2.4" d="M16 22v5"/>',
    'largefile': '<rect x="3" y="2" width="19" height="28" fill="#f7fafc" stroke="#6892b7" stroke-width="1.5"/><path stroke="#6892b7" stroke-width="1.6" d="M6 7h13M6 11h13M6 15h13M6 19h13M6 23h13M6 27h9"/><path fill="#347dcc" d="M27 2l4 7h-8zM27 30l4-7h-8zM25.5 9h3v14h-3z"/>',

    'saveas': '<g transform="scale(.88)">' + SAVE + '</g><path fill="#ffd36a" stroke="#704a10" d="M28 11l3 3-11 12-5 2 2-5z"/>',

    # Edit
    'selectall': '<rect x="3" y="3" width="26" height="26" fill="none" stroke="#7f93a8" stroke-width="2.5" stroke-dasharray="4 3"/><path fill="#3489df" d="M8 8h16v4H8zM8 14h16v4H8zM8 20h16v4H8z"/>',
    'duplicateline': '<path stroke="#7f93a8" stroke-width="4" d="M2 8h18"/><path stroke="#3489df" stroke-width="4" d="M2 24h18"/><path stroke="#35a765" stroke-width="3" fill="none" d="M24 7q6 0 6 8t-6 9m4-5l-5 5 5 5"/>',
    'upper': text('AA', 3, 25, 20, '#347dcc'),
    'lower': text('aa', 3, 24, 23, '#347dcc'),
    'titlecase': text('A', 2, 25, 22, '#e28b27') + text('a', 17, 25, 22, '#347dcc'),
    'invert': text('a', 2, 25, 22, '#347dcc') + text('A', 15, 25, 22, '#e28b27'),
    'sentence': text('A', 1, 23, 18, '#e28b27') + text('bc.', 14, 23, 13, '#347dcc') + '<path stroke="#7f93a8" stroke-width="2.5" d="M2 28h28"/>',
    'tabstospaces': '<path stroke="#e28b27" stroke-width="3" fill="none" d="M2 9h22m-6-6l6 6-6 6M28 2v14"/><g fill="#347dcc"><circle cx="5" cy="25" r="2.7"/><circle cx="13" cy="25" r="2.7"/><circle cx="21" cy="25" r="2.7"/><circle cx="29" cy="25" r="2.7"/></g>',
    'spacestotabs': '<g fill="#347dcc"><circle cx="4" cy="7" r="2.7"/><circle cx="12" cy="7" r="2.7"/><circle cx="20" cy="7" r="2.7"/><circle cx="28" cy="7" r="2.7"/></g><path stroke="#e28b27" stroke-width="3" fill="none" d="M2 23h22m-6-6l6 6-6 6M28 16v14"/>',
    'sortup': text('A', 1, 14, 16, '#347dcc') + text('Z', 1, 30, 16, '#e28b27') + '<path stroke="#7f93a8" stroke-width="3.5" fill="none" d="M23 3v24m-6-6l6 7 6-7"/>',
    'sortdown': text('Z', 1, 14, 16, '#e28b27') + text('A', 1, 30, 16, '#347dcc') + '<path stroke="#7f93a8" stroke-width="3.5" fill="none" d="M23 3v24m-6-6l6 7 6-7"/>',
    'reverse': '<path stroke="#7f93a8" stroke-width="3" d="M2 6h12M2 13h12M2 20h12M2 27h12"/><path stroke="#3489df" stroke-width="3" fill="none" d="M20 28V5m-4 5l4-5 4 5"/><path stroke="#e28b27" stroke-width="3" fill="none" d="M28 4v23m-3-4l3 5 3-5"/>',
    'dedupe': '<path stroke="#3489df" stroke-width="4" d="M3 6h26M3 26h26"/><path stroke="#9fb0c2" stroke-width="4" d="M3 16h26"/><path stroke="#d9483b" stroke-width="3.5" d="M10 10l12 12m0-12L10 22"/>',
    'removeempty': '<path stroke="#7f93a8" stroke-width="3.5" d="M3 5h26M3 27h26"/><rect x="3" y="11" width="26" height="10" fill="none" stroke="#d9483b" stroke-width="2" stroke-dasharray="3 2"/><path stroke="#d9483b" stroke-width="3" d="M12 16h8"/>',
    'removeblank': '<path stroke="#7f93a8" stroke-width="3.5" d="M3 5h26M3 27h26"/><g fill="#347dcc"><circle cx="5" cy="16" r="2"/><circle cx="11" cy="16" r="2"/><circle cx="17" cy="16" r="2"/></g><path stroke="#d9483b" stroke-width="3" d="M22 12l8 8m0-8l-8 8"/>',
    'trimend': '<path stroke="#7f93a8" stroke-width="3" d="M2 6h15M2 13h11M2 20h15M2 27h8"/><path stroke="#d9483b" stroke-width="2.5" d="M20 2v28"/><path stroke="#3489df" stroke-width="3" fill="none" d="M31 16h-7m3-4l-4 4 4 4"/>',
    'trimstart': '<path stroke="#7f93a8" stroke-width="3" d="M15 6h15M15 13h11M15 20h15M15 27h8"/><path stroke="#d9483b" stroke-width="2.5" d="M12 2v28"/><path stroke="#3489df" stroke-width="3" fill="none" d="M1 16h7m-3-4l4 4-4 4"/>',
    'join': '<path stroke="#7f93a8" stroke-width="3.5" d="M3 5h11M18 5h11"/><path stroke="#e28b27" stroke-width="3" fill="none" d="M8 9l6 7m10-7l-6 7m-2-3v7m-4-4l4 5 4-5"/><path stroke="#3489df" stroke-width="4" d="M3 27h26"/>',
    'date': CALENDAR,
    'time': CLOCK,
    'datetime': scaled(CALENDAR, 0, 0, .8) + scaled(CLOCK, 14, 14, .56),
    'column': '<path stroke="#7f93a8" stroke-width="3" d="M2 6h28M2 13h28M2 20h28M2 27h28"/><rect x="11" y="2" width="10" height="28" fill="#3489df" fill-opacity=".55" stroke="#1f64a8" stroke-width="1.5"/>',
    'cursors': '<path stroke="#9fb0c2" stroke-width="3" d="M2 7h28M2 16h28M2 25h28"/><path stroke="#d9483b" stroke-width="3.5" d="M9 2v10M22 11v10M14 20v10"/>',
    'columninsert': '<path stroke="#7f93a8" stroke-width="3" d="M2 6h6M2 13h6M2 20h6M2 27h6M24 6h6M24 13h6"/><rect x="11" y="2" width="9" height="28" fill="#93bde8" stroke="#1f64a8" stroke-width="1.5"/>' + PLUS,
    'smartpaste': '<rect x="3" y="5" width="21" height="25" rx="3" fill="#d5a45b"/><rect x="7" y="10" width="13" height="17" fill="#fff"/><rect x="8" y="2" width="11" height="7" rx="2" fill="#9ca9b8"/><path fill="#f2b705" stroke="#8a6500" stroke-width="1" d="M23 9l2.4 5.6L31 17l-5.6 2.4L23 25l-2.4-5.6L15 17l5.6-2.4z"/>',

    # Search
    'gotoline': '<path stroke="#7f93a8" stroke-width="3" d="M14 5h16M14 27h16"/><path stroke="#3489df" stroke-width="5" d="M17 16h13"/><path stroke="#e28b27" stroke-width="3.5" fill="none" d="M1 16h11m-5-6l6 6-6 6"/>',
    'findnext': '<circle cx="12" cy="12" r="8" fill="#b8e5ff" stroke="#347bb5" stroke-width="3.5"/><path stroke="#536273" stroke-width="5" stroke-linecap="round" d="M18 18l5 5"/><path stroke="#35a765" stroke-width="3.5" fill="none" d="M26 5v13m-4-4l4 5 4-5"/>',
    'findtabs': '<path fill="#93bde8" d="M1 28V8q0-3 3-3h7q3 0 3 3v2h3V8q0-3 3-3h7q3 0 3 3v20z"/><path fill="#fff" d="M4 13h23v12H4z"/>' + LENS,
    'findfiles': '<path fill="#e7a52b" d="M1 4h11l3 4h14v18H1z"/><path fill="#ffd36a" d="M1 11h28v15H1z"/>' + LENS,
    'nextmark': '<path fill="#2787d8" d="M3 2h15v24l-7.5-6L3 26z"/><path stroke="#35a765" stroke-width="3.5" fill="none" d="M25 8v18m-5-5l5 6 5-6"/>',
    'previousmark': '<path fill="#2787d8" d="M3 2h15v24l-7.5-6L3 26z"/><path stroke="#35a765" stroke-width="3.5" fill="none" d="M25 26V8m-5 5l5-6 5 6"/>',
    'clearmarks': '<path fill="#2787d8" d="M5 2h17v26l-8.5-7L5 28z"/>' + CROSS,
    'copymarks': '<rect x="2" y="2" width="17" height="22" rx="2" fill="#93bde8"/><rect x="9" y="7" width="20" height="23" rx="2" fill="#fff" stroke="#6892b7"/><path fill="#2787d8" d="M13 7h6v11l-3-3-3 3z"/><path stroke="#6892b7" stroke-width="2" d="M21 13h5M13 22h13M13 26h9"/>',
    'replacetabs': '<path fill="#93bde8" d="M1 22V6q0-3 3-3h7q3 0 3 3v2h3V6q0-3 3-3h7q3 0 3 3v16z"/><path fill="#fff" d="M4 11h23v8H4z"/>' + SWAP,
    'replacefiles': '<path fill="#e7a52b" d="M1 2h11l3 4h14v16H1z"/><path fill="#ffd36a" d="M1 9h28v13H1z"/>' + SWAP,

    # View
    'split': '<rect x="2" y="4" width="28" height="24" rx="2" fill="#fff" stroke="#6892b7" stroke-width="2"/><path fill="#6892b7" d="M2 4h28v5H2zM15 4h2v24h-2z"/><path stroke="#e28b27" stroke-width="3" fill="none" d="M7 18h17m-5-5l5 5-5 5"/>',
    'theme': '<circle cx="16" cy="16" r="13" fill="#ffd36a" stroke="#8193a7" stroke-width="2"/><path fill="#2b3a55" d="M16 3a13 13 0 0 0 0 26z"/><circle cx="10.5" cy="12" r="1.3" fill="#fff"/><circle cx="8" cy="18" r="1" fill="#fff"/><path stroke="#c98a00" stroke-width="2" d="M20 11h4M20 16h6M20 21h4"/>',
    'fontface': text('F', 4, 27, 30, '#347dcc', 'serif') + text('f', 21, 27, 22, '#e28b27', 'serif'),
    'zoomin': '<circle cx="13" cy="13" r="10" fill="#e6f5ff" stroke="#347bb5" stroke-width="3.5"/><path stroke="#536273" stroke-width="6" stroke-linecap="round" d="M21 21l8 8"/><path stroke="#23914c" stroke-width="3.5" d="M7 13h12M13 7v12"/>',
    'zoomout': '<circle cx="13" cy="13" r="10" fill="#e6f5ff" stroke="#347bb5" stroke-width="3.5"/><path stroke="#536273" stroke-width="6" stroke-linecap="round" d="M21 21l8 8"/><path stroke="#d9483b" stroke-width="3.5" d="M7 13h12"/>',
    'wrap': '<path stroke="#7f93a8" stroke-width="3" d="M2 5h28M2 27h9"/><path stroke="#3489df" stroke-width="3.5" fill="none" d="M2 16h22q6 0 6 5.5T24 27h-7m5-5l-5 5 5 5"/>',
    'whitespace': text('a', 0, 21, 17, '#347dcc') + text('b', 20, 21, 17, '#347dcc') + '<circle cx="15.5" cy="15" r="2.5" fill="#e28b27"/><path stroke="#e28b27" stroke-width="2.5" fill="none" d="M3 24v4h26v-4"/>',
    'lineendings': '<path fill="#347dcc" d="M13 3h14v3h-3v23h-3V6h-4v23h-3V18h-1a7.5 7.5 0 0 1 0-15z"/>',
    'fullscreen': '<path stroke="#3489df" stroke-width="3.5" fill="none" d="M3 11V3h8M21 3h8v8M29 21v8h-8M11 29H3v-8"/><rect x="10" y="10" width="12" height="12" fill="#93bde8"/>',
    'fold': '<rect x="3" y="3" width="11" height="11" fill="#fff" stroke="#347dcc" stroke-width="2"/><path stroke="#347dcc" stroke-width="2.5" d="M5.5 8.5h6"/><path stroke="#347dcc" stroke-width="2" fill="none" d="M8.5 14v13h5"/><path stroke="#7f93a8" stroke-width="3" d="M18 8h12M17 18h12M17 27h12"/>',
    'readonly': '<path fill="#ffd36a" stroke="#a8703a" stroke-width="1.5" d="M5 21L21 5l6 6-16 16-8 2z"/><path fill="#e28b27" d="M21 5l3-3 6 6-3 3z"/><path stroke="#d9483b" stroke-width="3.5" d="M4 4l24 24"/>',
    'summary': '<rect x="2" y="3" width="28" height="26" rx="3" fill="#fff" stroke="#6892b7" stroke-width="2"/>' + text('123', 4, 16, 12, '#347dcc') + '<path stroke="#e28b27" stroke-width="2.5" d="M6 20.5h20M6 25h12"/>',
    'functions': text('f', 2, 23, 25, '#8e5bd0', 'serif') + '<path stroke="#7f93a8" stroke-width="3" d="M16 7h14M16 14h14M16 21h14M16 28h9"/>',
    'overview': '<rect x="2" y="3" width="28" height="26" rx="2" fill="#fff" stroke="#6892b7" stroke-width="2"/><path stroke="#9fb0c2" stroke-width="2" d="M5 9h12M5 14h9M5 19h12M5 24h7"/><path fill="#dbeafe" d="M20 4h9v24h-9z"/><path stroke="#6892b7" d="M22 7h5M22 9h3M22 19h5M22 21h4M22 23h5"/><rect x="20" y="11" width="9" height="6" fill="#e28b27"/>',
    'livelog': '<rect x="2" y="4" width="28" height="24" rx="3" fill="#263445" stroke="#8193a7" stroke-width="1.5"/><path stroke="#7bea8e" stroke-width="2.5" fill="none" d="M4 17h6l3-8 5 15 3-7h7"/>',

    # Tools, encoding and language
    'spelling': text('abc', 1, 14, 15, '#347dcc') + '<path stroke="#e53935" stroke-width="2" fill="none" d="M2 19l3-3 3 3 3-3 3 3"/><path stroke="#23914c" stroke-width="4.5" fill="none" d="M13 24l5 5 11-13"/>',
    'spellingtype': text('abc', 1, 19, 17, '#347dcc') + '<path stroke="#e53935" stroke-width="2.8" fill="none" d="M2 27l4-4 4 4 4-4 4 4 4-4 4 4 4-4"/>',
    'spellinglanguage': text('abc', 1, 13, 14, '#347dcc') + '<path stroke="#e53935" stroke-width="1.8" fill="none" d="M2 18l3-3 3 3 3-3 3 3"/>' + scaled(GLOBE, 13, 13, .6),
    'mydictionary': '<path fill="#8e5bd0" d="M5 3h20q2 0 2 2v24H7q-3 0-3-3V5z"/><path fill="#fff" d="M7 24h20v3H7z"/>' + text('A', 9, 20, 16, '#fff') + PLUS,
    'braces': '<g fill="none" stroke-width="3.5"><path stroke="#e28b27" d="M12 3Q7 3 7 8v4q0 4-4 4 4 0 4 4v4q0 5 5 5"/><path stroke="#e28b27" d="M20 3q5 0 5 5v4q0 4 4 4-4 0-4 4v4q0 5-5 5"/></g><g fill="#347dcc"><circle cx="16" cy="11" r="2.2"/><circle cx="16" cy="21" r="2.2"/></g>',
    'xml': '<g fill="none" stroke-width="4"><path stroke="#35a765" d="M11 7l-8 9 8 9M21 7l8 9-8 9"/></g><path stroke="#e28b27" stroke-width="3.5" d="M18.5 5l-5 22"/>',
    'compare': '<rect x="2" y="3" width="13" height="18" fill="#fff" stroke="#6892b7" stroke-width="2"/><rect x="17" y="3" width="13" height="18" fill="#fff" stroke="#6892b7" stroke-width="2"/><path stroke="#6892b7" stroke-width="2" d="M5 8h7M5 12h7M5 16h4M20 8h7M20 12h7M20 16h4"/><path stroke="#e28b27" stroke-width="3" d="M8 25h16M8 30h16M20 22.5l-7 9.5"/>',
    'sidecompare': '<rect x="2" y="3" width="28" height="26" rx="2" fill="#fff" stroke="#6892b7" stroke-width="2"/><path stroke="#6892b7" stroke-width="2" d="M16 3v26"/><path fill="#f6c4bf" d="M3 11h12v10H3z"/><path fill="#bfe8cd" d="M17 11h12v10H17z"/><path stroke="#c0392b" stroke-width="3" d="M5.5 16h7"/><path stroke="#23914c" stroke-width="3" d="M19.5 16h7M23 12.5v7"/>',
    'lf': badge('LF', '#35a765'),
    'crlf': badge('CRLF', '#347dcc', 10),
    'cr': badge('CR', '#8193a7'),
    'syntax': '<rect x="2" y="3" width="28" height="26" rx="3" fill="#263445" stroke="#8193a7" stroke-width="1.5"/><path stroke-width="3" stroke="#ff8f6b" d="M6 9h7"/><path stroke-width="3" stroke="#77baff" d="M15 9h11"/><path stroke-width="3" stroke="#7bea8e" d="M9 16h12"/><path stroke-width="3" stroke="#ffd36a" d="M9 23h6"/><path stroke-width="3" stroke="#c9a6ff" d="M17 23h8"/>',
    'language': '<circle cx="16" cy="16" r="14" fill="#138b83"/><path fill="none" stroke="#fff" stroke-width="3" d="M13 9l-7 7 7 7m6-14l7 7-7 7"/>',
    'encoding': '<path fill="#347dcc" d="M4 3h22l3 3v23H4z"/><path fill="#234a78" d="M10 3h12v6H10z"/><path fill="#fff" d="M7 12h19v15H7z"/>' + text('\u00e9', 11, 25, 17, '#d9661f'),
    'detectencoding': text('\u00e9', 1, 17, 20, '#d9661f') + text('?', 17, 14, 15, '#8193a7') + LENS,

    # Settings
    'keyboard': '<rect x="1" y="7" width="30" height="19" rx="3" fill="#dbe4ee" stroke="#536273" stroke-width="2"/><g fill="#536273"><path d="M5 11h3v3H5zM10 11h3v3h-3zM15 11h3v3h-3zM20 11h3v3h-3zM25 11h3v3h-3zM5 16h3v3H5zM10 16h3v3h-3zM15 16h3v3h-3zM20 16h3v3h-3zM25 16h3v3h-3zM9 21h14v3H9z"/></g>',
    'palette': '<path fill="#d9b382" stroke="#8a5f2b" stroke-width="1.5" d="M16 3C8 3 2 9 2 16s6 13 13 13c3 0 3-3 2-5s0-4 3-4h5c3 0 5-2 5-5C30 8 24 3 16 3z"/><circle cx="9" cy="13" r="2.6" fill="#d9483b"/><circle cx="15" cy="8.5" r="2.6" fill="#f2b705"/><circle cx="22" cy="10" r="2.6" fill="#23914c"/><circle cx="9" cy="20" r="2.6" fill="#2787d8"/>',
    'syntaxcolors': '<rect x="1" y="3" width="24" height="24" rx="3" fill="#263445" stroke="#8193a7" stroke-width="1.5"/><path stroke-width="3" stroke="#ff8f6b" d="M5 9h7"/><path stroke-width="3" stroke="#77baff" d="M14 9h7"/><path stroke-width="3" stroke="#7bea8e" d="M5 15h10"/><path stroke-width="3" stroke="#ffd36a" d="M5 21h5"/><path fill="#e7a52b" stroke="#704a10" d="M28 7l3 3-11 13-4-4z"/><path fill="#d9483b" d="M15 20l4 4q-2 6-8 5 3-3 4-9z"/>',
    'export': '<path fill="none" stroke="#8193a7" stroke-width="3.5" d="M4 17v11h24V17"/><path stroke="#e28b27" stroke-width="4" fill="none" d="M16 22V4m-7 7l7-7 7 7"/>',
    'import': '<path fill="none" stroke="#8193a7" stroke-width="3.5" d="M4 17v11h24V17"/><path stroke="#35a765" stroke-width="4" fill="none" d="M16 2v18m-7-7l7 7 7-7"/>',
    'backups': BOX + '<path stroke="#fff" stroke-width="3" d="M11 19h10"/>' ,
    'backupsettings': BOX + scaled(GEAR, 13, 13, .6),
    'toolbar': '<rect x="1" y="5" width="30" height="12" rx="2" fill="#dbe4ee" stroke="#536273" stroke-width="2"/><path fill="#d9483b" d="M4 8h6v6H4z"/><path fill="#35a765" d="M13 8h6v6h-6z"/><path fill="#347dcc" d="M22 8h6v6h-6z"/><path stroke="#e28b27" stroke-width="3" fill="none" d="M6 24h20M10 20l-5 4 5 5m12-9l5 4-5 5"/>',
    'reset': '<path fill="none" stroke="#e28b27" stroke-width="4" d="M7 9a12 12 0 1 1-3 10"/><path fill="#e28b27" d="M2 3l1 12 11-4z"/>',

    # Linux
    'openfolder': '<path fill="#e7a52b" d="M2 6h11l3 4h12v18H2z"/><path fill="#ffd36a" d="M7 15h25l-5 13H2z"/><path stroke="#347dcc" stroke-width="3" fill="none" d="M16 12L27 2m-8 0h8v8"/>',
    'tree': '<path fill="#e7a52b" d="M2 2h6l2 2h7v8H2z"/><path fill="none" stroke="#8193a7" stroke-width="2.2" d="M6 12v15h8M6 18h8"/><path fill="#93bde8" d="M15 14h14v7H15zM15 24h14v7H15z"/>',
    'console': '<rect x="2" y="4" width="28" height="24" rx="3" fill="#dbe4ee" stroke="#536273" stroke-width="2"/><path fill="#536273" d="M2 4h28v5H2z"/><path stroke="#23914c" stroke-width="3" fill="none" d="M7 13l5 5-5 5m8 0h9"/>',
    'commands': '<rect x="2" y="3" width="26" height="22" rx="3" fill="#263445" stroke="#8193a7" stroke-width="1.5"/><path stroke="#7bea8e" stroke-width="3" fill="none" d="M7 8l5 5-5 5"/><path fill="#f2b705" stroke="#8a6500" d="M22 13l2.7 5.7 6.3.8-4.6 4.3 1.2 6.2L22 27l-5.6 3 1.2-6.2-4.6-4.3 6.3-.8z"/>',
    'gitdiff': scaled(GIT, 0, 0, .8) + '<circle cx="23" cy="23" r="8.5" fill="#263445"/><path stroke="#7bea8e" stroke-width="2.5" d="M19 20h8M23 16v8"/><path stroke="#ff8f6b" stroke-width="2.5" d="M19 27.5h8"/>',
    'gitlog': scaled(GIT, 0, 0, .8) + scaled(CLOCK, 14, 14, .56),
    'gitstatus': scaled(GIT, 0, 0, .8) + CHECK,
    'desktop': '<rect x="2" y="3" width="28" height="20" rx="2" fill="#347dcc" stroke="#536273" stroke-width="2"/><path fill="#536273" d="M13 23h6v4h5v3H8v-3h5z"/><path stroke="#fff" stroke-width="3" fill="none" d="M11 18l9-9m-7 0h7v7"/>',
    'script': '<path fill="#f7fafc" stroke="#6892b7" stroke-width="1.5" d="M4 2h13l6 6v20H4z"/><path stroke="#6892b7" stroke-width="2" d="M8 9h7M8 14h10M8 19h5"/><circle cx="23" cy="23" r="8.5" fill="#23914c"/><path fill="#fff" d="M20.5 18.5l7 4.5-7 4.5z"/>',

    # Utilities
    'history': '<path fill="none" stroke="#347dcc" stroke-width="3.5" d="M7 8a12 12 0 1 1-3 10"/><path fill="#347dcc" d="M1 3l2 11 10-4z"/><path stroke="#e28b27" stroke-width="3" fill="none" d="M16 9v8l6 4"/>',
    'checksum': '<path stroke="#347dcc" stroke-width="3.5" d="M10 3L7 25M20 3l-3 22M3 9h22M2 18h22"/>' + CHECK,
    'verify': '<path fill="#347dcc" d="M16 2l12 4v9q0 10-12 15Q4 25 4 15V6z"/><path stroke="#fff" stroke-width="4" fill="none" d="M10 15l5 5 8-10"/>',
    'base64in': text('64', 2, 16, 19, '#8e5bd0') + '<path stroke="#e28b27" stroke-width="3.5" fill="none" d="M4 25h22m-6-6l6 6-6 6"/>',
    'base64out': text('64', 2, 16, 19, '#8e5bd0') + '<path stroke="#35a765" stroke-width="3.5" fill="none" d="M28 25H6m6-6l-6 6 6 6"/>',
    'urlin': scaled(GLOBE, 5, 0, .62) + '<path stroke="#e28b27" stroke-width="3.5" fill="none" d="M4 26h22m-5-5l5 5-5 5"/>',
    'urlout': scaled(GLOBE, 5, 0, .62) + '<path stroke="#35a765" stroke-width="3.5" fill="none" d="M28 26H6m5-5l-5 5 5 5"/>',
    'hexview': '<rect x="2" y="1" width="28" height="17" rx="3" fill="#365d91"/>' + text('01AF', 4, 13.5, 10, '#fff') + '<path fill="#fff" stroke="#365d91" stroke-width="2" d="M5 25q11-11 22 0-11 10-22 0z"/><circle cx="16" cy="25" r="3" fill="#365d91"/>',
    'regex': '<circle cx="7" cy="23" r="4" fill="#347dcc"/><path stroke="#e28b27" stroke-width="4" d="M20 4v18M12 8.5l16 9M28 8.5l-16 9"/>',
    'recover': '<circle cx="16" cy="16" r="14" fill="#d9483b"/><path stroke="#fff" stroke-width="7" d="M5 5l22 22M27 5L5 27"/><circle cx="16" cy="16" r="14" fill="none" stroke="#a83226" stroke-width="1.5"/><circle cx="16" cy="16" r="6" fill="#dbe4ee" stroke="#a83226" stroke-width="1.5"/>',
    'batchrename': '<g fill="#f7fafc" stroke="#6892b7" stroke-width="1.8"><path d="M2 3h18v7H2zM2 12.5h18v7H2zM2 22h18v7H2z"/></g><path stroke="#347dcc" stroke-width="2" d="M5 6.5h9M5 16h9M5 25.5h9"/><path stroke="#e28b27" stroke-width="2.5" fill="none" d="M23 3h7m-3.5 0v26M23 29h7"/>',
    'metadata': '<path fill="#f7fafc" stroke="#6892b7" stroke-width="1.5" d="M4 2h13l6 6v20H4z"/><path stroke="#6892b7" stroke-width="2" d="M8 11h9M8 16h5"/><circle cx="22" cy="22" r="9" fill="#347dcc"/><path stroke="#fff" stroke-width="3.5" d="M22 21v6.5M22 15.5v3"/>',
    'csv': '<rect x="2" y="4" width="28" height="24" fill="#fff" stroke="#23914c" stroke-width="2"/><path fill="#35a765" d="M2 4h28v7H2z"/><path stroke="#23914c" stroke-width="1.8" d="M2 17h28M2 22.5h28M11 4v24M20.5 4v24"/>',

    # Macro
    'record': '<circle cx="16" cy="16" r="13" fill="#fff" stroke="#8193a7" stroke-width="2.5"/><circle cx="16" cy="16" r="8" fill="#d9483b"/>',
    'stop': '<circle cx="16" cy="16" r="13" fill="#fff" stroke="#8193a7" stroke-width="2.5"/><rect x="10" y="10" width="12" height="12" rx="1" fill="#347dcc"/>',
    'play': '<circle cx="16" cy="16" r="13" fill="#fff" stroke="#8193a7" stroke-width="2.5"/><path fill="#23914c" d="M12 8l12 8-12 8z"/>',

    # Help
    'findfunction': '<path stroke="#7f93a8" stroke-width="3" d="M2 5h28M2 13h8M2 21h6M2 28h9"/><circle cx="18" cy="17" r="6.5" fill="#fff3d6" stroke="#e28b27" stroke-width="3"/><path stroke="#536273" stroke-width="4.5" stroke-linecap="round" d="M23.5 22.5l5.5 6"/>',
    'guide': '<path fill="#347dcc" d="M5 2h20q2 0 2 2v26H8q-4 0-4-4V4z"/><path fill="#fff" d="M8 24h19v3.5H8z"/>' + text('?', 10, 20, 18, '#fff'),
    'about': '<circle cx="16" cy="16" r="14" fill="#347dcc"/><path stroke="#fff" stroke-width="4.5" d="M16 14v11M16 7v4.5"/>',
    'diagnostics': '<path fill="#e7a52b" d="M1 5h11l3 4h15v19H1z"/><path fill="#ffd36a" d="M1 12h29v16H1z"/><path stroke="#c0392b" stroke-width="2.8" fill="none" d="M4 21h6l3-6 4 11 3-5h7"/>',
    'update': '<circle cx="16" cy="16" r="14" fill="#23914c"/><path stroke="#fff" stroke-width="4" fill="none" d="M16 7v12m-6-5l6 6 6-6M9 24.5h14"/>',
    'bell': '<path fill="#f2b705" stroke="#8a6500" stroke-width="1.5" d="M16 3q9 1 9 11 0 7 4 10H3q4-3 4-10Q7 4 16 3z"/><path fill="#8a6500" d="M12 26h8q0 4-4 4t-4-4z"/>',
}

# What each menu entry shows. tests/test_icons.py fails if one is missing.
ACTIONS = {
    'File/New': 'new', 'File/Open…': 'open', 'File/Save': 'save', 'File/Save As…': 'saveas', 'File/Save All': 'saveall', 'File/Rename…': 'rename',
    'File/Close Tab': 'closetab', 'File/Exit': 'exit', 'File/Secure document mode': 'lock', 'File/Large text file viewer': 'largefile',
    'Edit/Undo': 'undo', 'Edit/Redo': 'redo', 'Edit/Cut': 'cut', 'Edit/Copy': 'copy', 'Edit/Paste': 'paste', 'Edit/Select All': 'selectall',
    'Edit/Duplicate Line': 'duplicateline', 'Edit/Uppercase': 'upper', 'Edit/Lowercase': 'lower', 'Edit/Title case': 'titlecase',
    'Edit/Invert case': 'invert', 'Edit/Sentence case': 'sentence', 'Edit/Tabs to spaces': 'tabstospaces', 'Edit/Spaces to tabs': 'spacestotabs',
    'Edit/Sort ascending': 'sortup', 'Edit/Sort descending': 'sortdown', 'Edit/Reverse lines': 'reverse', 'Edit/Remove duplicate lines': 'dedupe',
    'Edit/Remove empty lines': 'removeempty', 'Edit/Remove blank lines': 'removeblank', 'Edit/Trim trailing whitespace': 'trimend',
    'Edit/Trim leading whitespace': 'trimstart', 'Edit/Join lines': 'join', 'Edit/Insert date or time': 'datetime', 'Edit/Insert date and time': 'datetime',
    'Edit/Insert date': 'date', 'Edit/Insert time': 'time', 'Edit/Column selection': 'column', 'Edit/Enable multiple selections': 'cursors',
    'Edit/Column insert': 'columninsert', 'Edit/Smart paste': 'smartpaste',
    'Search/Find / Replace…': 'find', 'Search/Replace…': 'replace', 'Search/Go to Line…': 'gotoline', 'Search/Find Next': 'findnext',
    'Search/Find in open documents': 'findtabs', 'Search/Find in files': 'findfiles', 'Search/Toggle bookmark': 'bookmark',
    'Search/Next bookmark': 'nextmark', 'Search/Previous bookmark': 'previousmark', 'Search/Clear bookmarks': 'clearmarks',
    'Search/Copy bookmarked lines': 'copymarks', 'Search/Replace in open documents': 'replacetabs', 'Search/Replace in files (preview)': 'replacefiles',
    'View/Split / Move Tab': 'split', 'View/Toggle Dark Theme': 'theme', 'View/Font…': 'fontface', 'View/Font size': 'font', 'View/Zoom In': 'zoomin',
    'View/Zoom Out': 'zoomout', 'View/Toggle Word Wrap': 'wrap', 'View/Show whitespace': 'whitespace', 'View/Show line endings': 'lineendings',
    'View/Full screen': 'fullscreen', 'View/Fold / unfold all': 'fold', 'View/Read only': 'readonly', 'View/Document summary': 'summary',
    'View/Function list': 'functions', 'View/Document overview': 'overview', 'View/Live log monitor': 'livelog',
    'Tools/Check spelling…': 'spelling', 'Tools/Format JSON': 'braces', 'Tools/Compare Two Files…': 'compare', 'Tools/Convert to LF': 'lf',
    'Tools/Convert to CRLF': 'crlf', 'Tools/Change Syntax…': 'syntax', 'Tools/Change Save Encoding…': 'encoding',
    'Tools/Side-by-side comparison': 'sidecompare',
    'Encoding/Save encoding': 'encoding', 'Encoding/Unix LF': 'lf', 'Encoding/Windows CRLF': 'crlf', 'Encoding/Mac CR': 'cr',
    'Language/Select language': 'language',
    'Settings/Font': 'fontface', 'Settings/Toggle dark theme': 'theme', 'Settings/Shortcut mapper': 'keyboard', 'Settings/Editor colors': 'palette',
    'Settings/Export preferences': 'export', 'Settings/Import preferences': 'import', 'Settings/Syntax colors…': 'syntaxcolors',
    'Settings/Backup manager': 'backups', 'Settings/Appearance…': 'settings', 'Settings/Customize toolbar…': 'toolbar',
    'Settings/Word wrap by default': 'wrap', 'Settings/Check spelling as you type': 'spellingtype', 'Settings/Spell check language…': 'spellinglanguage',
    'Settings/My dictionary…': 'mydictionary', 'Settings/Reset appearance': 'reset', 'Settings/Backup preferences': 'backupsettings',
    'Linux/Open containing folder': 'openfolder', 'Linux/Folder workspace': 'tree', 'Linux/Command console': 'console', 'Linux/Git status': 'gitstatus',
    'Linux/Git diff': 'gitdiff', 'Linux/Git log': 'gitlog', 'Linux/Create desktop shortcut': 'desktop', 'Linux/Open interactive terminal': 'terminal',
    'Linux/Run custom script': 'script', 'Linux/Saved command library': 'commands',
    'Utilities/File version history': 'history', 'Utilities/File checksum': 'checksum', 'Utilities/Password generator': 'key', 'Utilities/Format XML': 'xml',
    'Utilities/Base64 encode': 'base64in', 'Utilities/Base64 decode': 'base64out', 'Utilities/URL encode': 'urlin', 'Utilities/URL decode': 'urlout',
    'Utilities/Hex file viewer': 'hexview', 'Utilities/Regular expression tester': 'regex', 'Utilities/Duplicate file finder': 'duplicate',
    'Utilities/Verify SHA-256': 'verify', 'Utilities/Recover readable text': 'recover', 'Utilities/Batch rename (preview)': 'batchrename',
    'Utilities/File metadata': 'metadata', 'Utilities/CSV viewer / editor': 'csv', 'Utilities/Hex editor': 'hex',
    'Utilities/Detect text encoding': 'detectencoding',
    'Macro/Start recording': 'record', 'Macro/Stop and save': 'stop', 'Macro/Play saved macro': 'play',
    'Help/Find a function or setting…': 'findfunction', 'Help/User guide (PDF)': 'guide', 'Help/About TuxPad': 'about',
    'Help/Diagnostics: open log folder': 'diagnostics', 'Help/Check for a new version': 'update', 'Help/Tell me about new versions': 'bell',
}

@functools.lru_cache(maxsize=None)
def icon(name, on_off=False):
    """The drawing called name, or a plain page for a name that has none. An on/off setting gets a green tick while it is on."""
    drawing = SHAPES.get(name, SHAPES['doc'])
    result = QIcon()
    for state, shape in [(QIcon.State.Off, drawing), (QIcon.State.On, drawing + CHECK if on_off else drawing)]:
        # Drawn with QtSvg itself. QPixmap can only read SVG with an extra plugin (qt6-svg-plugins) that newer systems leave out.
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" stroke-linejoin="round">{shape}</svg>'
        pix = QPixmap(64, 64)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        QSvgRenderer(QByteArray(svg.encode())).render(painter)
        painter.end()
        result.addPixmap(pix, QIcon.Mode.Normal, state)
    return result
