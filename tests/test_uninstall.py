"""Uninstall removes only the selected installation and its owned PATH entries."""
import base64
import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from websmith import engine, path_setup as setup, uninstall as u


class UninstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.binary = self.home / "bin with 'quotes' & spaces" / 'websmith'
        self.binary.parent.mkdir()
        self.binary.write_bytes(b'standalone executable')
        self.site = self.home / 'site'
        self.site.mkdir()
        (self.site / 'content.md').write_bytes(b'My page')
        (self.site / '.websmith').mkdir()
        (self.site / '.websmith/config.json').write_bytes(b'Personal site preferences')
        self.profile = self.home / '.zshrc'
        self.original = b'# Personal settings\nexport CUSTOM=yes\n'
        self.profile.write_bytes(self.original)
        patches = [patch.object(setup.Path, 'home', return_value=self.home),
                   patch.object(u.sys, 'frozen', True, create=True),
                   patch.object(u.sys, 'executable', str(self.binary)),
                   patch.object(u.sys, 'platform', 'darwin'),
                   patch.dict(os.environ, {'SHELL': '/bin/zsh', 'PATH': '/usr/bin:/bin'}, clear=True)]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        setup.update_shell_path(self.binary.parent)

    def run_uninstall(self, dry_run=False):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = u.command_uninstall(SimpleNamespace(dry_run=dry_run))
        return status, stdout.getvalue(), stderr.getvalue()

    def test_removes_executable_and_owned_block_while_preserving_site_and_preferences(self):
        custom = self.original + b'export PATH="/my/manual/bin:$PATH"\n'
        self.profile.write_bytes(custom + setup.shell_path_block(self.binary.parent).encode())
        status, output, error = self.run_uninstall()
        self.assertEqual(status, 0, error)
        self.assertFalse(self.binary.exists())
        self.assertTrue(self.binary.parent.is_dir())
        self.assertEqual(self.profile.read_bytes(), custom)
        self.assertEqual((self.site / 'content.md').read_bytes(), b'My page')
        self.assertEqual((self.site / '.websmith/config.json').read_bytes(), b'Personal site preferences')
        self.assertEqual(setup.path_records(), {})
        self.assertIn('Websmith disinstallato', output)

    def test_dry_run_changes_no_file_or_metadata(self):
        before = {str(p): p.read_bytes() for p in self.home.rglob('*') if p.is_file()}
        status, output, error = self.run_uninstall(dry_run=True)
        self.assertEqual(status, 0, error)
        self.assertIn('Rimuoverei', output)
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.home.rglob('*') if p.is_file()})

    def test_directory_shared_with_other_programs_keeps_path(self):
        (self.binary.parent / 'another-command').write_bytes(b'Another tool')
        before = self.profile.read_bytes()
        status, output, error = self.run_uninstall()
        self.assertEqual(status, 0, error)
        self.assertFalse(self.binary.exists())
        self.assertEqual(self.profile.read_bytes(), before)
        self.assertIn('PATH conservato', output)
        self.assertIn(str(self.binary.parent), setup.path_records())

    def test_custom_zdotdir_is_cleaned_even_after_switching_shells(self):
        custom = self.home / 'custom-zsh/.zshrc'
        self.profile.write_bytes(self.original)
        with patch.dict(os.environ, {'ZDOTDIR': str(custom.parent)}):
            setup.update_shell_path(self.binary.parent)
        with patch.dict(os.environ, {'SHELL': '/bin/bash'}):
            status, _, error = self.run_uninstall()
        self.assertEqual(status, 0, error)
        self.assertEqual(custom.read_bytes(), b'')

    def test_modified_managed_block_is_preserved(self):
        modified = self.profile.read_bytes().replace(b'export PATH=', b'export PATH=/custom:')
        self.profile.write_bytes(modified)
        status, _, error = self.run_uninstall()
        self.assertEqual(status, 0, error)
        self.assertEqual(self.profile.read_bytes(), modified)

    @unittest.skipIf(os.name == 'nt', 'Symlink permissions differ on Windows')
    def test_symlinked_profile_is_not_modified(self):
        target = self.home / 'external-profile'
        self.profile.rename(target)
        original = target.read_bytes()
        self.profile.symlink_to(target)
        status, _, error = self.run_uninstall()
        self.assertEqual(status, 0, error)
        self.assertEqual(target.read_bytes(), original)

    def test_failed_binary_removal_preserves_path_and_metadata(self):
        profile = self.profile.read_bytes()
        state = setup.path_state_file().read_bytes()
        with patch.object(u.Path, 'unlink', side_effect=PermissionError('read only')):
            status, _, error = self.run_uninstall()
        self.assertEqual(status, 2)
        self.assertIn('read only', error)
        self.assertTrue(self.binary.exists())
        self.assertEqual(self.profile.read_bytes(), profile)
        self.assertEqual(setup.path_state_file().read_bytes(), state)

    def test_python_invocation_never_removes_the_interpreter(self):
        with patch.object(u.sys, 'frozen', False):
            status, output, _ = self.run_uninstall()
        self.assertEqual(status, 2)
        self.assertIn('pip uninstall websmith-cli', output)
        self.assertTrue(self.binary.exists())

    def test_cli_uninstall_does_not_probe_git_or_create_startup_cache(self):
        with patch.object(u.sys, 'argv', ['websmith', 'uninstall', '--dry-run']), \
             patch('websmith.prerequisites.check_startup') as startup, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(engine.main(), 0)
        startup.assert_not_called()
        self.assertTrue(self.binary.exists())

    def test_windows_owned_path_entry_is_removed_after_scheduling(self):
        registry = MagicMock()
        registry.REG_SZ, registry.REG_EXPAND_SZ = 1, 2
        key = registry.OpenKey.return_value.__enter__.return_value
        original = 'C:\\Other;' + str(self.binary.parent) + ';%USERPROFILE%\\tools'
        registry.QueryValueEx.return_value = (original, registry.REG_EXPAND_SZ)
        setup.remember_path(self.binary.parent, windows=True)
        with patch.object(u.sys, 'platform', 'win32'), patch.dict(sys.modules, {'winreg': registry}), \
             patch.object(u, 'schedule_windows_removal') as schedule, \
             patch.object(setup, 'notify_windows_environment'):
            status, output, error = self.run_uninstall()
        self.assertEqual(status, 0, error)
        self.assertIn('Rimozione avviata', output)
        schedule.assert_called_once_with(self.binary)
        registry.SetValueEx.assert_called_once_with(
            key, 'Path', 0, registry.REG_EXPAND_SZ, 'C:\\Other;%USERPROFILE%\\tools')

    def test_windows_manual_path_is_preserved_and_preview_does_not_schedule(self):
        for dry_run in [True, False]:
            with self.subTest(dry_run=dry_run), patch.object(u.sys, 'platform', 'win32'), \
                 patch.object(u, 'schedule_windows_removal') as schedule, \
                 patch.object(u, 'apply_windows_path') as apply:
                status, _, error = self.run_uninstall(dry_run=dry_run)
                self.assertEqual(status, 0, error)
                self.assertEqual(schedule.call_count, int(not dry_run))
                apply.assert_not_called()

    def test_windows_helper_quotes_literal_target_and_never_uses_cmd(self):
        with patch.object(u.Path, 'is_file', return_value=True), \
             patch.object(u.subprocess, 'Popen') as launch:
            u.schedule_windows_removal(self.binary)
        command = launch.call_args.args[0]
        self.assertEqual(command[-2], '-EncodedCommand')
        script = base64.b64decode(command[-1]).decode('utf-16le')
        self.assertIn(str(self.binary).replace("'", "''"), script)
        self.assertIn('Remove-Item -LiteralPath $target', script)
        self.assertNotIn('shell', launch.call_args.kwargs)

    def test_windows_missing_helper_keeps_binary_and_path(self):
        original = self.profile.read_bytes()
        with patch.object(u.sys, 'platform', 'win32'), \
             patch.object(u, 'schedule_windows_removal', side_effect=ValueError('PowerShell non disponibile')):
            status, _, error = self.run_uninstall()
        self.assertEqual(status, 2)
        self.assertIn('PowerShell non disponibile', error)
        self.assertTrue(self.binary.exists())
        self.assertEqual(self.profile.read_bytes(), original)
