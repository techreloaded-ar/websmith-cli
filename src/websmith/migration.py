"""Build a reversible layout migration without touching editorial sources."""
from pathlib import Path
import re

import yaml

from . import __version__
from .instruction_bundle import GUIDE_SOURCES
from .layout import MANIFEST, LEGACY_MANIFEST, installed_path, manifest_path


def layout_plan(root: Path, inventory: dict) -> tuple[dict, dict, dict, dict]:
    from .update import checked_path, digest

    writes, modes, moved, originals = {}, {}, {}, {}

    def read(name):
        target = checked_path(root, name)
        content = target.read_bytes() if target.exists() else None
        if name in originals and originals[name] != content:
            raise ValueError(f'File cambiato durante update: {name}')
        originals[name] = content
        return content

    def backup(name, content):
        path = f'.websmith/update-backups/{__version__}/{digest(content)}/{name}'
        target = checked_path(root, path)
        previous = read(path)
        if previous is not None and previous != content:
            raise ValueError(f'Copia di recupero già modificata: {path}')
        if not target.exists():
            writes[path] = content

    def move(old, new):
        source, target = checked_path(root, old), checked_path(root, new)
        content = read(old)
        previous = read(new)
        if previous is not None and previous != content:
            raise ValueError(f'Migrazione interrotta: {old} e {new} contengono modifiche diverse. Nessun file modificato.')
        if not target.exists() or (target.stat().st_mode & 0o777) != (source.stat().st_mode & 0o777):
            writes[new] = content
            modes[new] = source.stat().st_mode & 0o777
        writes[old] = None
        moved[old] = new
        if old in inventory:
            inventory.setdefault(new, inventory.pop(old))

    # Validate complete trees, including directory symlinks, before planning moves.
    for folder in ('skills', 'scripts'):
        path = root / folder
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            raise ValueError(f'Percorso incompatibile: {folder}')
        if path.is_dir():
            for child in sorted(path.rglob('*')):
                if child.is_symlink():
                    raise ValueError(f'Collegamento simbolico non ammesso: {child.relative_to(root)}')
                if child.is_file():
                    name = child.relative_to(root).as_posix()
                    move(name, '.websmith/' + name)
    for local in sorted(root.glob('*.local.md')):
        move(local.name, 'local-skills/' + local.name)

    # Retire generated root guides, retaining exact originals for recovery.
    for name in GUIDE_SOURCES:
        path = checked_path(root, name)
        if path.exists():
            backup(name, read(name))
            writes[name] = None
            inventory.pop(name, None)
            moved[name] = installed_path(GUIDE_SOURCES[name])

    manifest = manifest_path(root)
    old_manifest = manifest.relative_to(root).as_posix()
    if old_manifest == LEGACY_MANIFEST:
        move(LEGACY_MANIFEST, MANIFEST)
    original_manifest = read(old_manifest)
    data = yaml.safe_load(original_manifest)

    def remap(value):
        if isinstance(value, str):
            if value in moved:
                return moved[value]
            if value.startswith(('skills/', 'scripts/')):
                return '.websmith/' + value
        if isinstance(value, dict):
            return {remap(k): remap(v) for k, v in value.items()}
        if isinstance(value, list):
            return [remap(v) for v in value]
        return value

    updated = remap(data)
    if updated != data:
        backup(old_manifest, original_manifest)
        writes[MANIFEST] = yaml.safe_dump(updated, allow_unicode=True, sort_keys=False).encode('utf-8')
    if MANIFEST in writes:
        inventory[MANIFEST] = digest(writes[MANIFEST])

    # Follow explicit path references in site instructions, leaving prose intact.
    replacements = dict(moved)
    replacements.update({LEGACY_MANIFEST: MANIFEST,
                         'skills/': '.websmith/skills/', 'scripts/': '.websmith/scripts/',
                         '../../../skills/': '../../../.websmith/skills/'})
    replacements.update({name: installed_path(source) for name, source in GUIDE_SOURCES.items()})
    replacements.update({p.name: p.relative_to(root).as_posix()
                         for p in (root / 'local-skills').glob('*.local.md')})
    if replacements:
        pattern = re.compile(r'(?<![\w./-])(' + '|'.join(re.escape(p) for p in sorted(replacements, key=len, reverse=True)) + r')')
        documents = {'AGENTS.md', 'CLAUDE.md', '.websmith/rules.md'}
        documents.update(p.relative_to(root).as_posix() for p in (root / 'local-skills').glob('*.md'))
        documents.update(new for old, new in moved.items() if old.endswith('.local.md'))
        documents.update(new for old, new in moved.items() if old.startswith('skills/') and old.endswith('.md'))
        for directory in ('.agents', '.claude'):
            documents.update(p.relative_to(root).as_posix() for p in (root / directory / 'skills').rglob('SKILL.md'))
        for name in documents:
            path = checked_path(root, name)
            original = writes.get(name, read(name))
            if original is None:
                continue
            text = original.decode('utf-8')
            changed = pattern.sub(lambda m: replacements[m[0]], text).encode('utf-8')
            if changed != original:
                backup(name, original)
                writes[name] = changed
                # Unmodified managed entry points may be upgraded normally.
                if inventory.get(name) == digest(original):
                    inventory[name] = digest(changed)
    return writes, modes, moved, originals
