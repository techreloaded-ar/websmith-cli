"""Remove a standalone installation, never site files or personal settings."""
from __future__ import annotations

import base64
import os
from pathlib import Path
import subprocess
import sys

from . import path_setup as setup


def profile_changes(directory, record):
    profiles = {Path(p) for p in record.get('profiles', [])}
    home = Path.home()
    profiles.update(home / name for name in ('.zshrc', '.bashrc', '.bash_profile', '.bash_login', '.profile'))
    try:
        profiles.update(setup.shell_profiles())
    except ValueError:
        pass
    block = setup.shell_path_block(directory).encode()
    changes = []
    for path in sorted(profiles):
        if path.is_symlink():
            print(f'Profilo collegato simbolicamente conservato: {path}.')
            continue
        if not path.exists():
            continue
        original = path.read_bytes()
        updated = original.replace(block, b'')
        if updated != original:
            changes.append((path, original, updated))
    return changes


def windows_path_change(directory, record):
    if not record.get('windows'):
        return None
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment', 0,
                        winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
        try:
            original, kind = winreg.QueryValueEx(key, 'Path')
        except FileNotFoundError:
            return None
    if not isinstance(original, str) or kind not in {winreg.REG_SZ, winreg.REG_EXPAND_SZ}:
        raise ValueError('Il PATH utente di Windows ha un formato non supportato')
    normalized = os.path.normcase(os.path.normpath(str(directory)))
    entries = original.split(';')
    kept = [p for p in entries if os.path.normcase(os.path.normpath(
        os.path.expandvars(p.strip('"')))) != normalized]
    updated = ';'.join(kept)
    return (original, kind, updated) if updated != original else None


def apply_windows_path(change):
    import winreg
    original, kind, updated = change
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment', 0,
                        winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE) as key:
        if winreg.QueryValueEx(key, 'Path') != (original, kind):
            raise ValueError('Il PATH è cambiato durante la disinstallazione: riprovare')
        winreg.SetValueEx(key, 'Path', 0, kind, updated)
    setup.notify_windows_environment()


def schedule_windows_removal(target):
    """The running EXE is locked: a separate PowerShell removes it after exit."""
    helper = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    if not helper.is_file():
        raise ValueError(f'PowerShell non disponibile. Chiudere Websmith e rimuovere manualmente {target}')
    # Encode the complete script; literal quoting also handles quotes, %, & and
    # spaces in paths without invoking cmd.exe or interpolating shell commands.
    literal = "'" + str(target).replace("'", "''") + "'"
    script = (f'$target = {literal}; '
              'for ($i = 0; $i -lt 120; $i++) { '
              'Start-Sleep -Milliseconds 500; '
              'try { Remove-Item -LiteralPath $target -Force -ErrorAction Stop; exit 0 } '
              'catch { if (-not (Test-Path -LiteralPath $target)) { exit 0 } } }; exit 1')
    encoded = base64.b64encode(script.encode('utf-16le')).decode('ascii')
    subprocess.Popen([str(helper), '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded],
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), close_fds=True)


def command_uninstall(args):
    if not getattr(sys, 'frozen', False):
        print('Questa esecuzione usa Python. Disinstalla il pacchetto con '
              '«python -m pip uninstall websmith-cli» dall’ambiente in cui è installato. '
              'Sorgenti e siti sono conservati.')
        return 2
    target = setup.installed_executable()
    if target is None:
        print('Eseguibile installato non trovato. Nessun file rimosso.')
        return 2
    try:
        records = setup.path_records()
        record = records.get(str(target.parent), {})
        # Keep a shared executable directory on PATH for the other commands.
        shared = any(p != target for p in target.parent.iterdir())
        profiles, windows = [], None
        if not shared:
            if sys.platform == 'win32':
                windows = windows_path_change(target.parent, record)
            else:
                profiles = profile_changes(target.parent, record)
        verb = 'Rimuoverei' if args.dry_run else 'Rimuovo'
        print(f'{verb} l’eseguibile {target}.')
        for path, _, _ in profiles:
            print(f'{verb} il blocco PATH di Websmith da {path}.')
        if windows:
            print(f'{verb} la voce PATH utente aggiunta da Websmith.')
        if shared:
            print('PATH conservato: la cartella contiene altri programmi o file.')
        print('Siti, HTML generato, istruzioni locali, configurazione personale e cache sono conservati.')
        if args.dry_run:
            return 0
        # Remove the program before editing PATH, so a failed removal leaves a
        # usable installation. Windows queues removal because the EXE is open.
        if sys.platform == 'win32':
            schedule_windows_removal(target)
        else:
            target.unlink()
        for path, original, updated in profiles:
            from .update import write_plan
            write_plan(path.parent, {path.name: updated}, expected={path.name: original})
        if windows:
            apply_windows_path(windows)
        if not shared and str(target.parent) in records:
            records.pop(str(target.parent))
            setup.save_path_records(records)
    except (OSError, ValueError) as exc:
        print(f'Disinstallazione non completata: {exc}.', file=sys.stderr)
        return 2
    if sys.platform == 'win32':
        print('Rimozione avviata: l’eseguibile sarà eliminato dopo l’uscita del comando. '
              'Se resta presente dopo un minuto, rimuoverlo manualmente.')
    else:
        print('Websmith disinstallato.')
    print('Riapri il terminale per aggiornare il PATH.')
    return 0
