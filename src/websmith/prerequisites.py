"""Check optional machine prerequisites without blocking local site commands."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from .update import checked_path, write_plan


GIT_INSTALL_HINT = ('Installa Git da https://git-scm.com/install/, poi riapri il terminale '
                    'e verifica con «git --version».')
MISSING_GIT = 'Git non è disponibile sul computer. ' + GIT_INSTALL_HINT


def cache_root():
    return Path(os.environ.get('XDG_CACHE_HOME', str(Path.home() / '.cache'))).expanduser().absolute()


def probe_git(executable):
    options = dict(stdin=subprocess.DEVNULL, capture_output=True, timeout=5)
    if sys.platform == 'darwin' and executable == '/usr/bin/git':
        # Apple's launcher can open an installation dialog on a new Mac. Check
        # developer tools first so a harmless --help does not trigger that UI.
        if subprocess.run(['/usr/bin/xcode-select', '-p'], **options).returncode:
            return False
    return subprocess.run([executable, '--version'], **options).returncode == 0


def check_startup():
    """Warn once per detected problem; retry when Git is installed or repaired."""
    previous = {}
    try:
        path = checked_path(cache_root(), 'websmith/environment.json')
        value = json.loads(path.read_bytes())
        if isinstance(value, dict) and value.get('format_version') == 1:
            previous = value
    except (OSError, ValueError):
        pass

    executable = shutil.which('git')
    fingerprint = None
    if executable:
        try:
            info = Path(executable).stat()
            fingerprint = [executable, info.st_mtime_ns, info.st_size]
        except OSError:
            fingerprint = [executable, None, None]
    same = previous.get('git') == fingerprint
    if same and previous.get('status') in {'available', 'missing'}:
        return

    status = 'missing'
    if executable:
        try:
            status = 'available' if probe_git(executable) else 'unusable'
        except (OSError, subprocess.TimeoutExpired):
            status = 'unusable'

    if status != 'available' and (not same or previous.get('status') != status):
        message = MISSING_GIT if status == 'missing' else (
            'Git è presente ma non riesce ad avviarsi. Completa o ripristina '
            'l’installazione di Git. ' + GIT_INSTALL_HINT)
        print(message + '\nGit serve per la collaborazione; le funzioni locali restano disponibili.',
              file=sys.stderr)

    if same and previous.get('status') == status:
        return
    try:
        root = cache_root()
        root.mkdir(parents=True, exist_ok=True)
        value = dict(format_version=1, git=fingerprint, status=status)
        write_plan(root, {'websmith/environment.json': (json.dumps(value) + '\n').encode()})
    except (OSError, ValueError):
        # A read-only cache must not prevent use of the application.
        pass
