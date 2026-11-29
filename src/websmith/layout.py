"""Site layout, independent of the development repository's layout."""
from pathlib import Path
import os
import stat
import sys

MANIFEST = '.websmith/websmith.yaml'
LEGACY_MANIFEST = 'websmith.yaml'
LOCAL_SKILLS = 'local-skills'


def has_manifest(root: Path) -> bool:
    return any((root / name).is_file() for name in (MANIFEST, LEGACY_MANIFEST))


def manifest_path(root: Path) -> Path:
    current, legacy = root / MANIFEST, root / LEGACY_MANIFEST
    if (current.exists() or current.is_symlink()) and (legacy.exists() or legacy.is_symlink()):
        raise ValueError('Due manifest presenti: websmith.yaml e .websmith/websmith.yaml. Conservare una sola configurazione prima di procedere.')
    return legacy if legacy.exists() or legacy.is_symlink() else current


def find_site(start: Path) -> Path | None:
    start = start.resolve()
    for candidate in (start, *start.parents):
        if candidate.name == '.websmith' and (candidate / LEGACY_MANIFEST).is_file():
            return candidate.parent
        if has_manifest(candidate):
            return candidate
    return None


def installed_path(source: str) -> str:
    return '.websmith/' + source if source.startswith('skills/') else source


def hide_entry_points(root: Path) -> None:
    """Finder visibility is local metadata; never rename agent discovery files."""
    if sys.platform != 'darwin':
        return
    for name in ('AGENTS.md', 'CLAUDE.md'):
        path = root / name
        if path.is_file() and not path.is_symlink():
            try:
                os.chflags(path, path.stat().st_flags | stat.UF_HIDDEN)
            except OSError as exc:
                print(f'Impossibile nascondere {name} nel Finder: {exc}')
