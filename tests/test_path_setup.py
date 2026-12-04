"""User PATH setup preserves profiles and runs only through the installer."""
import contextlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from websmith import engine, path_setup as p


class PathSetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.directory = self.home / "bin with 'quotes' $(touch UNEXPECTED)"
        self.directory.mkdir()
        self.binary = self.directory / 'websmith'
        self.binary.write_text('test executable')
        patches = [patch.object(p.Path, 'home', return_value=self.home),
                   patch.object(p, 'executable_directory', return_value=self.directory),
                   patch.object(p.sys, 'platform', 'darwin'),
                   patch.dict(os.environ, {'SHELL': '/bin/zsh', 'PATH': '/usr/bin:/bin'}, clear=True)]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)

    def configure(self):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            p.configure_user_path()
        return stdout.getvalue(), stderr.getvalue()

    def test_zsh_preserves_profile_and_does_not_duplicate_on_repeated_init(self):
        profile = self.home / '.zshrc'
        original = b'# Personal settings\nexport CUSTOM=yes'
        profile.write_bytes(original)
        output, error = self.configure()
        self.assertIn('Riapri il terminale', output)
        self.assertEqual(error, '')
        content = profile.read_bytes()
        self.assertTrue(content.startswith(original + b'\n'))
        self.configure()
        self.assertEqual(profile.read_bytes(), content)

    @unittest.skipIf(os.name == 'nt' or not shutil.which('bash'),
                     'POSIX Bash is required to execute the generated shell fragment')
    def test_shell_fragment_handles_spaces_quotes_and_injection_and_is_idempotent(self):
        self.configure()
        # The generated fragment uses syntax shared by Bash and Zsh.
        result = subprocess.run(['bash', '-c', '. "$1"; . "$1"; printf "%s" "$PATH"',
                                 'test', str(self.home / '.zshrc')],
                                cwd=self.home, env={'PATH': '/usr/bin:/bin'},
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, f'{self.directory}:/usr/bin:/bin')
        self.assertFalse((self.home / 'UNEXPECTED').exists())

    def test_bash_updates_interactive_and_existing_login_profile(self):
        login = self.home / '.profile'
        login.write_bytes(b'export CUSTOM=yes\n')
        with patch.dict(os.environ, {'SHELL': '/bin/bash'}):
            self.configure()
        self.assertTrue((self.home / '.bashrc').is_file())
        self.assertIn(b'export CUSTOM=yes\n', login.read_bytes())
        self.assertFalse((self.home / '.bash_profile').exists())
        self.assertFalse((self.home / '.bash_login').exists())

    def test_zdotdir_is_respected(self):
        config = self.home / 'zsh-settings'
        with patch.dict(os.environ, {'ZDOTDIR': str(config)}):
            self.configure()
        self.assertTrue((config / '.zshrc').is_file())
        self.assertFalse((self.home / '.zshrc').exists())

    def test_directory_already_on_path_requires_no_profile_changes(self):
        with patch.dict(os.environ, {'PATH': f'{self.directory}{os.pathsep}/usr/bin'}):
            self.assertEqual(self.configure(), ('', ''))
        self.assertFalse((self.home / '.zshrc').exists())

    def test_unsupported_shell_and_permission_errors_do_not_block_init(self):
        with patch.dict(os.environ, {'SHELL': '/bin/fish'}):
            self.assertIn('Aggiungi al PATH', self.configure()[1])
        with patch.object(p, 'update_shell_path', side_effect=PermissionError('read only')):
            self.assertIn('read only', self.configure()[1])

    @unittest.skipIf(os.name == 'nt', 'Symlink permissions differ on Windows')
    def test_symlinked_profile_is_preserved(self):
        target = self.home / 'managed-profile'
        target.write_text('# Managed elsewhere\n')
        (self.home / '.zshrc').symlink_to(target)
        self.assertIn('collegamento simbolico', self.configure()[1])
        self.assertEqual(target.read_text(), '# Managed elsewhere\n')

    def test_windows_preserves_existing_user_path_and_value_type(self):
        registry = MagicMock()
        registry.REG_SZ, registry.REG_EXPAND_SZ = 1, 2
        key = registry.CreateKeyEx.return_value.__enter__.return_value
        previous = r'%USERPROFILE%\tools;C:\Other'
        registry.QueryValueEx.return_value = (previous, registry.REG_EXPAND_SZ)
        with patch.dict(sys.modules, {'winreg': registry}), \
             patch.object(p.sys, 'platform', 'win32'):
            output, error = self.configure()
            self.assertEqual(error, '')
            self.assertIn('PATH utente di Windows', output)
            registry.SetValueEx.assert_called_once_with(
                key, 'Path', 0, registry.REG_EXPAND_SZ, previous + ';' + str(self.directory))
            registry.QueryValueEx.return_value = (previous + ';' + str(self.directory), registry.REG_EXPAND_SZ)
            self.configure()
            self.assertEqual(registry.SetValueEx.call_count, 1)

    def test_site_commands_never_configure_path(self):
        for command, status in [('init', 0), ('init', 2), ('get', 0)]:
            with self.subTest(command=command, status=status):
                args = SimpleNamespace(command=command, site_root=None, func=lambda _: status)
                parser = MagicMock()
                parser.parse_args.return_value = args
                with patch.object(engine, 'build_parser', return_value=parser), \
                     patch('websmith.prerequisites.check_startup'), \
                     patch.object(p, 'configure_user_path') as configure:
                    self.assertEqual(engine.main(), status)
                configure.assert_not_called()

    def test_installer_handoff_configures_path_without_git_or_site(self):
        with patch.object(engine.sys, 'argv', ['websmith', '--setup-path']), \
             patch('websmith.prerequisites.check_startup') as startup, \
             patch.object(p, 'configure_user_path') as configure, \
             patch.object(engine, 'build_parser') as parser:
            self.assertEqual(engine.main(), 0)
        configure.assert_called_once_with()
        startup.assert_not_called()
        parser.assert_not_called()


class ExecutableDirectoryTests(unittest.TestCase):
    def test_source_invocation_is_ignored(self):
        with patch.object(p.sys, 'argv', ['src/websmith/__main__.py']), \
             patch.object(p.sys, 'frozen', False, create=True):
            self.assertIsNone(p.executable_directory())

    def test_installed_and_standalone_commands_use_their_own_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            binary = Path(folder) / 'websmith'
            binary.touch()
            with patch.object(p.sys, 'argv', [str(binary)]), \
                 patch.object(p.sys, 'frozen', False, create=True):
                self.assertEqual(p.executable_directory(), binary.parent)
            with patch.object(p.sys, 'executable', str(binary)), \
                 patch.object(p.sys, 'frozen', True, create=True):
                self.assertEqual(p.executable_directory(), binary.parent)
