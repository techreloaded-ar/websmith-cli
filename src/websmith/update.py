"""Refresh managed rule bases; leave optional site-local overrides untouched."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import zipfile
from pathlib import Path
import tempfile

from . import __version__
from .initialize import BASE_GUIDES, MANAGED_GUIDES, agent_files
from .layout import find_site, manifest_path, hide_entry_points


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def checked_path(root: Path, name: str) -> Path:
    """Only allow ordinary files/directories inside the selected site."""
    relative = Path(name)
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError(f'Percorso non valido: {name}')
    target = root / relative
    for node in (target, *target.parents):
        if node == root:
            break
        if node.is_symlink():
            raise ValueError(f'Collegamento simbolico non ammesso: {node.relative_to(root)}')
        if node.exists() and (not node.is_file() if node == target else not node.is_dir()):
            raise ValueError(f'Percorso incompatibile: {node.relative_to(root)}')
    return target


def read_object(path: Path) -> dict:
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict):
        raise ValueError(f'Metadati non validi: {path.name}')
    return value


def write_plan(root: Path, writes: dict[str, bytes | None], modes: dict[str, int] | None = None,
               expected: dict[str, bytes | None] | None = None) -> None:
    """Preflight and stage all data; restore existing bytes if a write fails."""
    for name, content in (expected or {}).items():
        target = checked_path(root, name)
        if (target.read_bytes() if target.exists() else None) != content:
            raise ValueError(f'File cambiato durante update: {name}')
    originals = {}
    original_modes = {}
    for name in writes:
        target = checked_path(root, name)
        originals[name] = target.read_bytes() if target.exists() else None
        original_modes[name] = target.stat().st_mode & 0o777 if target.exists() else None
    created_dirs = []
    applied = []
    with tempfile.TemporaryDirectory(prefix='websmith-update-') as folder:
        stage = Path(folder)
        for index, data in enumerate(writes.values()):
            if data is not None:
                (stage / str(index)).write_bytes(data)
        try:
            for index, name in enumerate(writes):
                target = checked_path(root, name)
                current = target.read_bytes() if target.exists() else None
                if current != originals[name]:
                    raise ValueError(f'File cambiato durante update: {name}')
                if writes[name] is None:
                    target.unlink(missing_ok=True)
                    applied.append(name)
                    continue
                missing = []
                parent = target.parent
                while parent != root and not parent.exists():
                    missing.append(parent)
                    parent = parent.parent
                for parent in reversed(missing):
                    parent.mkdir()
                    created_dirs.append(parent)
                # Temporary file on the same filesystem allows atomic replacement.
                with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as stream:
                    replacement = Path(stream.name)
                    stream.write((stage / str(index)).read_bytes())
                try:
                    mode = (modes or {}).get(name, original_modes[name])
                    if mode is not None:
                        replacement.chmod(mode)
                    os.replace(replacement, target)
                finally:
                    replacement.unlink(missing_ok=True)
                applied.append(name)
        except (OSError, ValueError):
            for name in reversed(applied):
                target = root / name
                if originals[name] is None:
                    target.unlink(missing_ok=True)
                else:
                    target.write_bytes(originals[name])
                    target.chmod(original_modes[name])
            for parent in reversed(created_dirs):
                parent.rmdir()
            raise


def command_update(args) -> int:
    from .engine import validate_site_manifest
    from .self_update import update_program

    try:
        if args.site_root:
            root = args.site_root.resolve()
        else:
            root = find_site(Path.cwd())
        if root is None:
            if args.offline:
                raise ValueError('Nessun sito trovato: eseguire update nella cartella del sito o usare --site-root.')
            result = update_program(args, None)
            if result is None:
                print('Nessun sito selezionato; nessuna regola aggiornata.')
                return 0
            return result
        marker_path = checked_path(root, '.websmith/project.json')
        inventory_path = checked_path(root, '.websmith/installed-files.json')
        checked_path(root, manifest_path(root).relative_to(root).as_posix())
        if not marker_path.is_file() or not inventory_path.is_file():
            raise ValueError('Sito non inizializzato: eseguire prima websmith init.')
        marker = read_object(marker_path)
        inventory = read_object(inventory_path)
        if marker.get('format_version') != 1 or marker.get('agent') not in {'codex', 'claude', 'none'}:
            raise ValueError('Metadati di inizializzazione non supportati.')
        if any(not isinstance(v, str) or len(v) != 64 or any(c not in '0123456789abcdef' for c in v) for v in inventory.values()):
            raise ValueError('Impronte dei file installati non valide.')
        _, errors = validate_site_manifest(str(root))
        if errors:
            raise ValueError('Manifest incompatibile:\n' + '\n'.join(errors))

        if not args.offline:
            result = update_program(args, root)
            if result is not None:
                return result
        from .rule_source import load
        resources, revision = load(offline=args.offline, persist=not args.dry_run)
        print(f'Revisione istruzioni: {revision}')

        from .migration import layout_plan
        writes, modes, moved, originals = layout_plan(root, inventory)
        messages = []
        proposals = []
        for name, text in agent_files(marker['agent'], resources).items():
            desired = text.encode('utf-8')
            target = checked_path(root, name)
            actual = target.read_bytes() if target.exists() else None
            if name in originals and actual != originals[name]:
                raise ValueError(f'File cambiato durante update: {name}')
            originals[name] = actual
            current = writes.get(name, actual)
            expected = inventory.get(name)
            if current == desired:
                inventory[name] = digest(desired)
                messages.append(f'Già aggiornato: {name}')
            elif name in MANAGED_GUIDES or current is None or (expected is not None and digest(current) == expected):
                if name in MANAGED_GUIDES and current is not None:
                    # Preserve previous bytes for recovery; these are not active overrides.
                    backup = f'.websmith/update-backups/{__version__}/{digest(current)}/{name}'
                    backup_path = checked_path(root, backup)
                    if backup_path.exists() and backup_path.read_bytes() != current:
                        raise ValueError(f'Copia di recupero già modificata: {backup}')
                    if not backup_path.exists():
                        writes[backup] = current
                    messages.append(f'Base precedente conservata in: {backup}')
                writes[name] = desired
                inventory[name] = digest(desired)
                messages.append(f'{"Aggiunta" if current is None else "Aggiornamento"}: {name}')
            else:
                proposal = f'.websmith/update-proposals/{revision}/{name}'
                proposed_path = checked_path(root, proposal)
                if proposed_path.exists():
                    if proposed_path.read_bytes() != desired:
                        raise ValueError(f'Proposta già modificata: {proposal}. Conservarla altrove prima di riprovare.')
                else:
                    writes[proposal] = desired
                proposals.append(name)
                messages.append(f'Personalizzazione conservata: {name}; proposta: {proposal}')
                # Do not adopt the new hash until the proposal is actually installed.

        for name in BASE_GUIDES:
            local = root / 'local-skills' / name.replace('.md', '.local.md')
            if local.exists() or local.is_symlink():
                messages.append(f'Personalizzazioni locali conservate: {local.name}')
        marker['instructions_version'] = __version__
        marker['instructions_revision'] = revision
        marker['instruction_overrides'] = 'local-skills'
        marker['layout_version'] = 2
        marker['pending_instruction_updates'] = proposals
        marker_bytes = (json.dumps(marker, indent=2) + '\n').encode('utf-8')
        inventory['.websmith/project.json'] = digest(marker_bytes)
        inventory_bytes = (json.dumps(inventory, indent=2) + '\n').encode('utf-8')
        for name, data in (('.websmith/project.json', marker_bytes), ('.websmith/installed-files.json', inventory_bytes)):
            if (root / name).read_bytes() != data:
                writes[name] = data
        for old, new in moved.items():
            print(f'Spostamento: {old} -> {new}')
        for message in messages:
            print(message)
        if args.dry_run:
            print(f'Anteprima: {len(writes)} file da scrivere. Nessun file modificato.')
        else:
            write_plan(root, writes, modes, expected=originals)
            # Only remove empty legacy directories, never their remaining contents.
            for folder in ('skills', 'scripts'):
                path = root / folder
                if path.is_dir() and not path.is_symlink():
                    for child in sorted(path.rglob('*'), key=lambda p: len(p.parts), reverse=True):
                        if child.is_dir() and not child.is_symlink() and not any(child.iterdir()):
                            child.rmdir()
                    if not any(path.iterdir()):
                        path.rmdir()
            hide_entry_points(root)
            print(f'Istruzioni verificate con Websmith {__version__}: {len(writes)} file scritti.')
        if proposals:
            print('Integrazione manuale necessaria per i file personalizzati elencati. '
                  'Le proposte non sono attive; confrontarle con i file locali, poi ripetere update.')
        for legacy in ('.websmith/rules.md',):
            if (root / legacy).exists():
                print(f'File precedente conservato: {legacy}. Verificare eventuali rimandi o regole in conflitto.')
        print('Aggiornamento completato. Contenuti, template, CSS, output e file .local.md conservati.')
        return 0
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError) as exc:
        print(f'Aggiornamento interrotto: {exc}')
        return 2
