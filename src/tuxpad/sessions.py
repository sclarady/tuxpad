"""One session file per open window, so windows never overwrite each other's unsaved text.

The first window uses session.json. Any other window open at the same time uses
session-<id>.json. A window holds a lock while it is open. The system drops the lock
when the window closes or crashes, and the next window to start takes over the file.
"""
import fcntl
from common import *

class Session:
    def __init__(self, path, lock):
        self.path = path
        self.lock = lock

    def release(self):
        """Leave the file for the next window that starts."""
        if self.lock is not None:
            os.close(self.lock)
            self.lock = None

    def remove(self):
        """Delete the file, once another session has everything in it."""
        self.path.unlink(missing_ok=True)
        lock_path(self.path).unlink(missing_ok=True)
        self.release()

def lock_path(path):
    return path.with_suffix('.lock')

def claim(path):
    """Take the session file at path, or return None if an open window has it."""
    fd = os.open(lock_path(path), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as ex:
        os.close(fd)
        if isinstance(ex, BlockingIOError):
            return None
        raise
    return Session(path, fd)

def start():
    """The session file for a new window."""
    try:
        return claim(STATE) or claim(ROOT / f'session-{secrets.token_hex(8)}.json')
    except OSError:
        logger.error('Session files cannot be locked', exc_info=True)
        return Session(STATE, None)

def left_behind():
    """Claim the extra session files of windows that have closed or crashed."""
    found = []
    for path in sorted(ROOT.glob('session-*.json')):
        try:
            session = claim(path)
        except OSError:
            logger.error('Session file cannot be locked', exc_info=True)
            continue
        if session and path.exists():
            found.append(session)
        elif session:
            session.remove()
    return found
