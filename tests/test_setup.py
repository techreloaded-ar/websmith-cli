import contextlib
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]

@unittest.skipIf(os.name == "nt", "Bash installer targets macOS and Linux")
class SetupTests(unittest.TestCase):
    @contextlib.contextmanager
    def installation(self, *, corrupt=False, shell='/bin/zsh'):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            user_home = root / 'home'
            user_home.mkdir()
            tools = root / 'tools'
            tools.mkdir()
            fixtures = root / 'fixtures'
            fixtures.mkdir()
            archive = fixtures / 'websmith-darwin-arm64.zip'
            # A disposable command exercises the actual CLI and path_setup,
            # including installer handoff and uninstall, without a native build.
            command = ('#!' + sys.executable + '\nimport sys\n'
                       f'sys.path.insert(0, {str(ROOT / "src")!r})\n'
                       'from websmith.engine import main\n'
                       'sys.frozen = True\nsys.executable = __file__\n'
                       'raise SystemExit(main())\n')
            with zipfile.ZipFile(archive, 'w') as bundle:
                bundle.writestr('websmith', command)
            digest = 'bad' if corrupt else hashlib.sha256(archive.read_bytes()).hexdigest()
            (fixtures / 'SHA256SUMS').write_text(f'{digest}  {archive.name}\n')
            commands = {
                'uname': '#!/bin/sh\nif [ "$1" = -s ]; then echo Darwin; else echo arm64; fi\n',
                'gh': '#!/bin/sh\nexit 1\n',
                'curl': '#!/bin/bash\nurl=""; out=""\nwhile [ "$#" -gt 0 ]; do\ncase "$1" in https:*) url="$1";; -o) shift; out="$1";; esac\nshift\ndone\ncp "$FIXTURES/${url##*/}" "$out"\n',
            }
            for name, content in commands.items():
                p = tools / name
                p.write_text(content)
                p.chmod(0o755)
            destination = root / "destination with spaces and 'quotes' $(touch UNEXPECTED)"
            destination.mkdir()
            binary = destination / 'websmith'
            binary.write_text('previous version')
            env = {**os.environ, 'HOME': str(user_home), 'SHELL': shell,
                   'PATH': f'{tools}:/usr/bin:/bin', 'FIXTURES': str(fixtures),
                   'WEBSMITH_INSTALL_DIR': str(destination), 'XDG_CACHE_HOME': str(root / 'cache')}
            env.pop('ZDOTDIR', None)
            yield root, user_home, binary, env

    def run_setup(self, env, cwd):
        # Feed the script on stdin, exactly as with curl ... | bash.
        return subprocess.run(['bash'], input=(ROOT / 'setup.sh').read_text(), cwd=cwd,
                              env=env, capture_output=True, text=True)

    def assert_ok(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_install(self):
        from websmith import path_setup
        with self.installation() as (root, user_home, binary, env):
            profile = user_home / '.zshrc'
            original = b'# Personal settings\nexport CUSTOM=yes\n'
            profile.write_bytes(original)
            result = self.run_setup(env, root)
            self.assert_ok(result)
            self.assertIn('PATH configurato', result.stdout)
            self.assertIn('Riapri il terminale', result.stdout)
            self.assertEqual(profile.read_bytes(), original + path_setup.shell_path_block(binary.parent).encode())
            before = profile.read_bytes()
            self.assert_ok(self.run_setup(env, root))
            self.assertEqual(profile.read_bytes(), before)
            self.assertFalse((root / 'UNEXPECTED').exists())
            self.assertFalse((root / '.websmith').exists())
            # A fresh shell finds the command even though PATH was absent in
            # the terminal that ran curl. This does not require websmith init.
            shell = subprocess.run(['bash', '-c', '. "$1"; command -v websmith; websmith --version',
                                    'test', str(profile)], env=env, capture_output=True, text=True)
            self.assert_ok(shell)
            self.assertIn(str(binary), shell.stdout)

    def test_bad_checksum_preserves_previous_version(self):
        with self.installation(corrupt=True) as (root, user_home, binary, env):
            profile = user_home / '.zshrc'
            profile.write_bytes(b'# Personal settings\n')
            result = self.run_setup(env, root)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(binary.read_text(), 'previous version')
            self.assertEqual(profile.read_bytes(), b'# Personal settings\n')
            self.assertFalse((root / 'cache/websmith/path-installations.json').exists())

    def test_bash_profiles_are_configured_during_installation(self):
        with self.installation(shell='/bin/bash') as (root, user_home, binary, env):
            login = user_home / '.profile'
            login.write_bytes(b'# Existing login profile\n')
            self.assert_ok(self.run_setup(env, root))
            self.assertTrue((user_home / '.bashrc').is_file())
            self.assertIn(b'# Existing login profile\n', login.read_bytes())
            self.assertFalse((user_home / '.bash_profile').exists())

    def test_custom_zdotdir_is_recorded_and_uninstall_removes_installer_path(self):
        with self.installation() as (root, user_home, binary, env):
            custom = user_home / 'zsh-settings'
            env['ZDOTDIR'] = str(custom)
            self.assert_ok(self.run_setup(env, root))
            profile = custom / '.zshrc'
            self.assertIn(b'Websmith', profile.read_bytes())
            # Ownership metadata survives a later change of shell / ZDOTDIR.
            env.pop('ZDOTDIR')
            env['SHELL'] = '/bin/bash'
            result = subprocess.run([str(binary), 'uninstall'], env=env, cwd=root,
                                    capture_output=True, text=True)
            self.assert_ok(result)
            self.assertFalse(binary.exists())
            self.assertEqual(profile.read_bytes(), b'')

    def test_unsupported_shell_gives_manual_instructions_without_failing_installation(self):
        with self.installation(shell='/bin/fish') as (root, user_home, binary, env):
            result = self.run_setup(env, root)
            self.assert_ok(result)
            self.assertTrue(binary.is_file())
            self.assertIn('Aggiungi al PATH', result.stderr)
            self.assertFalse((user_home / '.zshrc').exists())

    def test_linked_profile_is_preserved(self):
        with self.installation() as (root, user_home, binary, env):
            managed = root / 'managed-profile'
            managed.write_bytes(b'# Managed elsewhere\n')
            (user_home / '.zshrc').symlink_to(managed)
            result = self.run_setup(env, root)
            self.assert_ok(result)
            self.assertTrue(binary.is_file())
            self.assertIn('collegamento simbolico', result.stderr)
            self.assertEqual(managed.read_bytes(), b'# Managed elsewhere\n')
