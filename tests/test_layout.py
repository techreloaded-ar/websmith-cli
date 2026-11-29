"""Exercise real legacy-to-hidden migrations, collisions, and rollback."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

from websmith.instruction_bundle import GUIDE_SOURCES
from websmith.layout import MANIFEST
from websmith.update import write_plan

ROOT = Path(__file__).resolve().parents[1]


def legacy_layout(root):
    """Restore the layout shipped by a11, including its managed inventory."""
    manifest = yaml.safe_load((root / MANIFEST).read_text())
    manifest['paths']['composition_guide'] = 'COMPOSITION_GUIDE.md'
    (root / 'websmith.yaml').write_text(yaml.safe_dump(manifest))
    (root / MANIFEST).unlink()
    shutil.move(root / '.websmith/skills', root / 'skills')
    (root / '.websmith/AGENTS.md').unlink()
    (root / 'AGENTS.md').write_bytes((ROOT / 'src/websmith/resources/rules/AGENTS.md').read_bytes())
    for name in GUIDE_SOURCES:
        (root / name).write_bytes((ROOT / 'src/websmith/resources/rules' / name).read_bytes())
    for directory in ('.agents', '.claude'):
        for path in (root / directory).rglob('SKILL.md'):
            path.write_text(path.read_text().replace('../../../.websmith/skills/', '../../../skills/'))
    inventory = {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                 for p in root.rglob('*') if p.is_file() and p.name != 'installed-files.json'}
    (root / '.websmith/installed-files.json').write_text(json.dumps(inventory))


class LayoutTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='layout site ')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cli('init', '--yes', '--agent', 'codex', '--offline')

    def cli(self, *args, code=0, cwd=None, encoding=None):
        command = ([os.environ['WEBSMITH_TEST_BINARY']] if os.environ.get('WEBSMITH_TEST_BINARY')
                   else [sys.executable, '-m', 'websmith'])
        env = {**os.environ, 'PYTHONIOENCODING': encoding} if encoding else None
        result = subprocess.run([*command, *args], cwd=cwd or self.root, capture_output=True,
                                text=True, encoding=encoding, env=env)
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def snapshot(self):
        return {p.relative_to(self.root).as_posix(): p.read_bytes()
                for p in self.root.rglob('*') if p.is_file()}

    def test_complete_migration_preserves_editorial_work_and_executable_scripts(self):
        legacy_layout(self.root)
        local = self.root / 'EDITORIAL_RULES.local.md'
        local.write_text('Regola specifica del cliente.\n')
        (self.root / 'CUSTOM.local.md').write_text('Altra personalizzazione.\n')
        script = self.root / 'scripts/check.sh'
        script.parent.mkdir()
        script.write_text('#!/bin/sh\nprintf "ok"\n')
        script.chmod(0o755)
        original_mode = script.stat().st_mode & 0o777
        self.cli('render-page', 'home')
        before = self.snapshot()
        self.cli('update', '--offline', '--dry-run', cwd=self.root / 'contents')
        self.assertEqual(before, self.snapshot())
        self.cli('update', '--offline', cwd=self.root / 'contents')
        for name, data in before.items():
            if name.startswith(('contents/', 'templates/', 'media/', 'web/')):
                self.assertEqual((self.root / name).read_bytes(), data)
        self.assertEqual((self.root / 'local-skills/EDITORIAL_RULES.local.md').read_text(), 'Regola specifica del cliente.\n')
        self.assertEqual((self.root / 'local-skills/CUSTOM.local.md').read_text(), 'Altra personalizzazione.\n')
        migrated = self.root / '.websmith/scripts/check.sh'
        self.assertEqual(migrated.read_bytes(), before['scripts/check.sh'])
        self.assertEqual(migrated.stat().st_mode & 0o777, original_mode)
        if os.name != 'nt':
            self.assertTrue(original_mode & 0o111)
        for name in ('websmith.yaml', 'skills', 'scripts', 'EDITORIAL_RULES.local.md', *GUIDE_SOURCES):
            self.assertFalse((self.root / name).exists(), name)
        for command in [('validate-site',), ('validate-pages',), ('render-page', 'home'), ('render-root-index',)]:
            self.cli(*command, cwd=self.root / 'contents')
        self.cli('validate-site', cwd=self.root / '.websmith/skills/editor')
        after = self.snapshot()
        self.cli('update', '--offline', cwd=self.root / '.websmith/scripts')
        self.assertEqual(after, self.snapshot())

    def test_conflicting_local_files_stop_before_any_writes(self):
        (self.root / 'TONE_OF_VOICE.local.md').write_text('Versione nella radice')
        (self.root / 'local-skills/TONE_OF_VOICE.local.md').write_text('Altra versione')
        before = self.snapshot()
        self.cli('update', '--offline', code=2)
        self.assertEqual(before, self.snapshot())

    def test_migration_works_with_windows_console_encoding(self):
        (self.root / 'TONE_OF_VOICE.local.md').write_text('Site-specific voice')
        before = self.snapshot()
        self.assertIn('Spostamento:', self.cli('update', '--offline', '--dry-run', encoding='cp1252'))
        self.assertEqual(before, self.snapshot())
        self.cli('update', '--offline', encoding='cp1252')
        self.assertFalse((self.root / 'TONE_OF_VOICE.local.md').exists())
        self.assertEqual((self.root / 'local-skills/TONE_OF_VOICE.local.md').read_text(), 'Site-specific voice')

    def test_validation_reports_two_manifests_without_traceback(self):
        (self.root / 'websmith.yaml').write_bytes((self.root / MANIFEST).read_bytes())
        self.assertIn('Due manifest', self.cli('validate-site', code=1))

    def test_identical_local_files_are_deduplicated(self):
        for path in ('TONE_OF_VOICE.local.md', 'local-skills/TONE_OF_VOICE.local.md'):
            (self.root / path).write_text('Stessa versione')
        self.cli('update', '--offline')
        self.assertFalse((self.root / 'TONE_OF_VOICE.local.md').exists())
        self.assertEqual((self.root / 'local-skills/TONE_OF_VOICE.local.md').read_text(), 'Stessa versione')

    def test_two_manifests_are_rejected_without_mutation(self):
        (self.root / 'websmith.yaml').write_bytes((self.root / MANIFEST).read_bytes())
        before = self.snapshot()
        self.cli('update', '--offline', code=2)
        self.assertEqual(before, self.snapshot())

    def test_conflicting_script_destinations_stop_without_writes(self):
        for name, content in [('scripts/custom.py', 'old'), ('.websmith/scripts/custom.py', 'new')]:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        before = self.snapshot()
        self.cli('update', '--offline', code=2)
        self.assertEqual(before, self.snapshot())

    @unittest.skipIf(os.name == 'nt', 'Symlink permissions differ on Windows')
    def test_symlinked_local_destination_is_rejected(self):
        with tempfile.TemporaryDirectory() as outside:
            shutil.rmtree(self.root / 'local-skills')
            (self.root / 'local-skills').symlink_to(outside, target_is_directory=True)
            (self.root / 'CUSTOM.local.md').write_text('Da conservare')
            self.cli('update', '--offline', code=2)
            self.assertEqual(list(Path(outside).iterdir()), [])
            self.assertEqual((self.root / 'CUSTOM.local.md').read_text(), 'Da conservare')

    def test_failed_write_restores_deleted_files_and_permissions(self):
        script = self.root / 'old.sh'
        script.write_bytes(b'original')
        script.chmod(0o755)
        original_mode = script.stat().st_mode & 0o777
        before = self.snapshot()
        with patch('websmith.update.os.replace', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                write_plan(self.root, {'old.sh': None, 'nested/new.sh': b'original'})
        self.assertEqual(before, self.snapshot())
        self.assertEqual(script.stat().st_mode & 0o777, original_mode)

    def test_edits_during_migration_are_not_deleted(self):
        from websmith.migration import layout_plan
        legacy_layout(self.root)
        inventory = json.loads((self.root / '.websmith/installed-files.json').read_text())
        writes, modes, _, originals = layout_plan(self.root, inventory)
        source = self.root / 'skills/editor/SKILL.md'
        source.write_text('Modifica appena salvata da un collega')
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, 'File cambiato'):
            write_plan(self.root, writes, modes, expected=originals)
        self.assertEqual(before, self.snapshot())

    def test_custom_instruction_references_follow_moved_files(self):
        legacy_layout(self.root)
        (self.root / 'CUSTOM.local.md').write_text('Leggere `EDITORIAL_RULES.local.md` e `scripts/test.py`.\n')
        (self.root / 'EDITORIAL_RULES.local.md').write_text('Regole del sito')
        (self.root / 'AGENTS.md').write_text('Istruzioni specifiche: leggere `websmith.yaml` e `skills/editor/SKILL.md`.\n')
        self.cli('update', '--offline')
        self.assertIn('`.websmith/websmith.yaml`', (self.root / 'AGENTS.md').read_text())
        self.assertEqual((self.root / 'local-skills/CUSTOM.local.md').read_text(),
                         'Leggere `local-skills/EDITORIAL_RULES.local.md` e `.websmith/scripts/test.py`.\n')
        self.assertTrue(list((self.root / '.websmith/update-proposals').glob('*/AGENTS.md')))
