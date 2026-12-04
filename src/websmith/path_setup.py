"""Configure user PATH during installation and record ownership for uninstall."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import shutil
import sys


def installed_executable():
    if getattr(sys, 'frozen', False):
        executable = Path(sys.executable)
    else:
        # python -m websmith is a source invocation, not an installed command.
        value = sys.argv[0]
        if Path(value).name not in {'websmith', 'websmith.exe'}:
            return None
        executable = Path(shutil.which(value) or value)
    return Path(os.path.abspath(executable)) if executable.is_file() else None


def executable_directory():
    executable = installed_executable()
    return executable.parent if executable else None


def path_state_file():
    from .prerequisites import cache_root
    from .update import checked_path
    return checked_path(cache_root(), 'websmith/path-installations.json')


def path_records():
    path = path_state_file()
    if not path.exists():
        return {}
    data = json.loads(path.read_bytes())
    if not isinstance(data, dict) or any(
        not isinstance(value, dict) or not isinstance(value.get('profiles', []), list)
        or any(not isinstance(p, str) or not Path(p).is_absolute() for p in value.get('profiles', []))
        or not isinstance(value.get('windows', False), bool) for value in data.values()
    ):
        raise ValueError('Metadati della configurazione PATH non validi')
    return data


def save_path_records(records):
    from .update import write_plan
    path = path_state_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    write_plan(path.parent, {path.name: (json.dumps(records) + '\n').encode()})


def remember_path(directory, *, profiles=(), windows=False):
    records = path_records()
    record = records.setdefault(str(directory), {})
    record['profiles'] = sorted(set(record.get('profiles', [])) | {str(p) for p in profiles})
    record['windows'] = record.get('windows', False) or windows
    save_path_records(records)


def shell_profiles():
    home = Path.home()
    shell = Path(os.environ.get('SHELL', '')).name
    if shell == 'zsh':
        directory = Path(os.environ.get('ZDOTDIR') or home).expanduser()
        if not directory.is_absolute():
            raise ValueError('ZDOTDIR deve essere un percorso assoluto')
        return [directory / '.zshrc']
    if shell == 'bash':
        # Bash uses .bashrc for interactive non-login terminals, and the first
        # existing login profile. Do not mask an existing .profile.
        login = next((home / name for name in ('.bash_profile', '.bash_login', '.profile')
                      if (home / name).exists()),
                     home / ('.bash_profile' if sys.platform == 'darwin' else '.profile'))
        return [home / '.bashrc', login]
    raise ValueError('configurazione automatica disponibile per Bash e Zsh')


def shell_path_block(directory):
    quoted = shlex.quote(str(directory))
    return ('# Websmith: comando disponibile nel PATH\n'
             f'case ":$PATH:" in\n  *:{quoted}:*) ;;\n'
             f'  *) export PATH={quoted}:"$PATH" ;;\nesac\n')


def update_shell_path(directory):
    block = shell_path_block(directory)
    profiles = shell_profiles()
    # Check all targets before changing any of them.
    contents = []
    for profile in profiles:
        if profile.is_symlink():
            raise ValueError(f'il profilo {profile} è un collegamento simbolico')
        contents.append(profile.read_bytes() if profile.exists() else b'')
    changed = []
    for profile, content in zip(profiles, contents):
        if block.encode() in content:
            continue
        profile.parent.mkdir(parents=True, exist_ok=True)
        with profile.open('ab') as stream:
            stream.write((b'\n' if content and not content.endswith(b'\n') else b'') + block.encode())
        changed.append(str(profile))
    try:
        remember_path(directory, profiles=profiles)
    except (OSError, ValueError) as exc:
        print(f'Impossibile registrare i profili PATH per la disinstallazione: {exc}.', file=sys.stderr)
    return changed


def update_windows_path(directory):
    import winreg

    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, 'Environment', 0,
                            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
        try:
            value, kind = winreg.QueryValueEx(key, 'Path')
        except FileNotFoundError:
            value, kind = '', winreg.REG_EXPAND_SZ
        if kind not in {winreg.REG_SZ, winreg.REG_EXPAND_SZ} or not isinstance(value, str):
            raise ValueError('il PATH utente di Windows ha un formato non supportato')
        entries = [os.path.normcase(os.path.normpath(os.path.expandvars(p.strip('"'))))
                   for p in value.split(';') if p]
        if os.path.normcase(os.path.normpath(str(directory))) in entries:
            return []
        # Record ownership before writing: uninstall must leave manually added
        # registry entries alone. A failed metadata write leaves PATH unchanged.
        remember_path(directory, windows=True)
        winreg.SetValueEx(key, 'Path', 0, kind,
                         value + (';' if value and not value.endswith(';') else '') + str(directory))
    # Notify Explorer so newly opened terminals inherit the changed user PATH.
    notify_windows_environment()
    return ['PATH utente di Windows']


def notify_windows_environment():
    import ctypes
    try:
        result = ctypes.c_size_t()
        ctypes.windll.user32.SendMessageTimeoutW(0xffff, 0x001A, 0,
                                               ctypes.c_wchar_p('Environment'), 2, 1000,
                                               ctypes.byref(result))
    except (AttributeError, OSError):
        pass


def configure_user_path():
    """Idempotent, nonblocking setup; never change the calling shell's process."""
    directory = executable_directory()
    if directory is None:
        return
    entries = [os.path.normcase(os.path.abspath(p))
               for p in os.environ.get('PATH', '').split(os.pathsep) if p]
    if os.path.normcase(str(directory)) in entries:
        return
    try:
        if any(c in str(directory) for c in ('\n', '\r', os.pathsep)):
            raise ValueError('il percorso dell’eseguibile contiene separatori non supportati')
        changed = update_windows_path(directory) if sys.platform == 'win32' else update_shell_path(directory)
    except (OSError, ValueError) as exc:
        print(f'PATH non configurato automaticamente: {exc}. '
              f'Aggiungi al PATH utente la cartella {directory}.', file=sys.stderr)
        return
    if changed:
        print(f'PATH configurato per {directory} ({", ".join(changed)}). '
              'Riapri il terminale per usare «websmith» da ogni cartella.')
    else:
        print('Il PATH di Websmith è già configurato. Riapri il terminale per applicarlo.')
