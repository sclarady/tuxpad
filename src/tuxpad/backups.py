"""Opt-in retention; existing backups are not removed on upgrade."""
from pathlib import Path
from contextlib import contextmanager
import hashlib, shutil, tempfile, os, datetime
from diagnostics import logger

def backup_folder(path, root):
    return root / hashlib.sha256(str(Path(path).resolve()).encode()).hexdigest()

def move_backups(old, new, root):
    """Keep the older versions of a file with it after it is renamed."""
    source, target = backup_folder(old, root), backup_folder(new, root)
    if source.is_dir():
        target.mkdir(parents=True, exist_ok=True, mode=0o700)
        for f in source.iterdir():
            os.replace(f, target / f.name)
        source.rmdir()

def create_backup(path, root, keep=0):
    path = Path(path)
    if not path.is_file():
        return
    folder = backup_folder(path, root)
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-'))
    os.close(fd)
    try:
        shutil.copyfile(path, tmp)
    except OSError:
        Path(tmp).unlink(missing_ok=True)
        raise
    if keep > 0:
        prune(folder, keep)
    return Path(tmp)

@contextmanager
def backed_up(path, root, keep=0):
    """Back up path, then run the save inside. Older versions go only once the save has worked."""
    made = create_backup(path, root)
    try:
        yield
    except BaseException:
        if made:
            made.unlink(missing_ok=True)
        raise
    if made and keep > 0:
        try:
            prune(made.parent, keep)
        except OSError:
            logger.error('Old backups could not be deleted', exc_info=True)

def prune(folder, keep):
    files = sorted((f for f in folder.iterdir() if f.is_file() and not f.is_symlink()), key=lambda f: (f.stat().st_mtime_ns, f.name), reverse=True)
    for old in files[keep:]:
        old.unlink()
