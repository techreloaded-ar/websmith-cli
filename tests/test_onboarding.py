"""Browser onboarding uses isolated credentials and preserves configured teams."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import zipfile
import tarfile

from websmith import collaboration as c, onboarding as o


def result(code=0, stdout=b'', stderr=b''):
    return subprocess.CompletedProcess([], code, stdout, stderr)


class OnboardingTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='websmith access ')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / 'repository.git'
        self.args = SimpleNamespace(config=self.root / 'personal.json', team_config=None,
                                    collaboration_action='open', name=None, email=None, no_login=False)
        self.config = dict(version=1, catalog='https://github.com/example/sites.git', branch='main')

    def test_default_catalog_is_distributed_as_configuration(self):
        config = o.default_settings(self.args)
        self.assertEqual(config['catalog'], 'https://github.com/techreloaded-ar/websmith-sites.git')
        self.assertNotIn('identity', config)
        self.assertFalse(self.args.config.exists())

    def test_team_profile_can_change_repository_without_supplanting_personal_configuration(self):
        profile = self.root / 'team.json'
        profile.write_bytes(c.encoded(dict(self.config, identity={'name': 'Another person'})))
        self.args.team_config = profile
        self.assertEqual(c.settings(self.args), self.config)
        personal = dict(self.config, catalog='https://github.com/other/sites.git',
                        identity=dict(name='Marta', email='marta@example.test'))
        self.args.config.write_bytes(c.encoded(personal))
        before = self.args.config.read_bytes()
        profile.unlink()
        self.assertEqual(c.settings(self.args), personal)
        self.assertEqual(self.args.config.read_bytes(), before)

    def test_existing_git_access_needs_no_browser_or_github_cli(self):
        with patch.object(c, 'git', return_value=result()), patch.object(o, 'github_cli') as install:
            o.ensure_access(self.args, self.repo, self.config)
            install.assert_not_called()

    def test_local_or_ssh_catalog_does_not_trigger_github_login(self):
        with patch.object(c, 'git') as git, patch.object(o, 'github_cli') as install:
            for remote in (str(self.root / 'local.git'), 'git@github.com:example/sites.git', 'https://example.test/sites.git'):
                o.ensure_access(self.args, self.repo, dict(self.config, catalog=remote))
            git.assert_not_called()
            install.assert_not_called()

    def test_missing_auth_opens_browser_once_and_reuses_login(self):
        failed = result(128, stderr=b'fatal: could not read Username: terminal prompts disabled')
        with patch.object(c, 'git', side_effect=[failed, result()]), \
             patch.object(o, 'github_cli', return_value=Path('/tools/gh')), \
             patch.object(o, 'gh_run', side_effect=[result(1), result()]), \
             patch.object(o, 'configure_helper') as helper, patch.object(o, 'browser_login') as login:
            o.ensure_access(self.args, self.repo, self.config)
            login.assert_called_once_with(Path('/tools/gh'))
            helper.assert_called_once_with(self.repo, Path('/tools/gh'))
            self.assertEqual(self.args._github_cli, Path('/tools/gh'))
        self.assertFalse(self.args.config.exists())

    def test_existing_github_login_only_configures_isolated_credentials(self):
        failed = result(128, stderr=b'Repository not found')
        with patch.object(c, 'git', side_effect=[failed, result()]), \
             patch.object(o, 'github_cli', return_value=Path('/tools/gh')), \
             patch.object(o, 'gh_run', return_value=result()), \
             patch.object(o, 'configure_helper') as helper, patch.object(o, 'browser_login') as login:
            o.ensure_access(self.args, self.repo, self.config)
            login.assert_not_called()
            helper.assert_called_once()

    def test_account_without_repository_permission_is_not_reauthenticated(self):
        denied = result(128, stderr=b'Repository not found')
        with patch.object(c, 'git', return_value=denied), \
             patch.object(o, 'github_cli', return_value=Path('/tools/gh')), \
             patch.object(o, 'gh_run', return_value=result()), \
             patch.object(o, 'configure_helper'), patch.object(o, 'browser_login') as login:
            with self.assertRaisesRegex(c.CollaborationError, 'responsabile'):
                o.ensure_access(self.args, self.repo, self.config)
            login.assert_not_called()
        self.assertFalse(self.args.config.exists())

    def test_network_failure_and_no_login_do_not_install_or_open_browser(self):
        with patch.object(o, 'github_cli') as install:
            for error, no_login in [(b'Could not resolve host github.com', False),
                                    (b'could not read Username', True)]:
                self.args.no_login = no_login
                with patch.object(c, 'git', return_value=result(128, stderr=error)):
                    with self.assertRaises(c.CollaborationError):
                        o.ensure_access(self.args, self.repo, self.config)
            install.assert_not_called()

    def test_api_network_failure_does_not_start_authentication(self):
        with patch.object(c, 'git', return_value=result(128, stderr=b'could not read Username')), \
             patch.object(o, 'github_cli', return_value=Path('/tools/gh')), \
             patch.object(o, 'gh_run', return_value=result(1, stderr=b'error connecting to api.github.com')), \
             patch.object(o, 'browser_login') as login:
            with self.assertRaisesRegex(c.CollaborationError, 'raggiungibile'):
                o.ensure_access(self.args, self.repo, self.config)
            login.assert_not_called()

    def test_browser_login_streams_code_without_a_terminal_prompt(self):
        process = Mock(returncode=0)
        with patch.object(o.subprocess, 'Popen', return_value=process) as launch, \
             contextlib.redirect_stdout(io.StringIO()):
            o.browser_login(Path('/tools/gh'))
        self.assertIn('--web', launch.call_args.args[0])
        self.assertNotIn('stdout', launch.call_args.kwargs)
        self.assertNotIn('stderr', launch.call_args.kwargs)
        scoped_config = Path(launch.call_args.kwargs['env']['GIT_CONFIG_GLOBAL'])
        self.assertEqual(scoped_config.parent, Path(launch.call_args.kwargs['cwd']))
        self.assertFalse(scoped_config.parent.exists())
        process.communicate.assert_called_once_with(input=b'\n', timeout=600)

    def test_cancelled_login_does_not_continue_or_save_configuration(self):
        with patch.object(c, 'git', return_value=result(128, stderr=b'could not read Username')), \
             patch.object(o, 'github_cli', return_value=Path('/tools/gh')), \
             patch.object(o, 'gh_run', return_value=result(1)), \
             patch.object(o, 'browser_login', side_effect=c.CollaborationError('Accesso interrotto')), \
             patch.object(o, 'configure_helper') as helper:
            with self.assertRaisesRegex(c.CollaborationError, 'interrotto'):
                o.ensure_access(self.args, self.repo, self.config)
            helper.assert_not_called()
        self.assertFalse(self.args.config.exists())

    def test_expired_login_stops_the_process_before_cleaning_up(self):
        process = Mock()
        process.communicate.side_effect = [subprocess.TimeoutExpired('gh', 600), (None, None)]
        with patch.object(o.subprocess, 'Popen', return_value=process) as launch, \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(c.CollaborationError, 'scaduto'):
                o.browser_login(Path('/tools/gh'))
        process.kill.assert_called_once()
        self.assertFalse(Path(launch.call_args.kwargs['cwd']).exists())

    def test_failed_first_access_does_not_save_settings_or_create_site(self):
        profile = self.root / 'team.json'
        profile.write_bytes(c.encoded(self.config))
        self.args.team_config = profile
        self.args.site_id = 'miosito.it'
        self.args.destination = self.root / 'new site'
        with patch.object(o, 'ensure_access', side_effect=c.CollaborationError('Accesso interrotto')), \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(c.command_collaboration(self.args), 2)
        self.assertFalse(self.args.destination.exists())
        self.assertFalse(self.args.config.exists())

    def test_helper_only_changes_websmith_repository_configuration(self):
        c.init_repo(self.repo)
        o.configure_helper(self.repo, self.root / 'tools with spaces/gh')
        values = c.git('config', '--local', '--get-all', 'credential.https://github.com.helper', repo=self.repo).stdout.decode()
        self.assertIn('auth git-credential', values)
        self.assertIn('tools with spaces', values)
        self.assertEqual(values.splitlines()[0], '')  # Reset inherited helpers only for this repository/host.

    def test_missing_author_details_return_to_agent_without_prompting_in_a_pipe(self):
        with patch.object(c, 'git', return_value=result(1)), patch.object(o.sys.stdin, 'isatty', return_value=False):
            with self.assertRaisesRegex(c.CollaborationError, 'nome ed email'):
                o.author_identity(self.args, self.config)
        self.args.name, self.args.email = 'Marta', 'marta@example.test'
        with patch.object(c, 'git') as git:
            self.assertEqual(o.author_identity(self.args, self.config), dict(name='Marta', email='marta@example.test'))
            git.assert_not_called()

    def test_explicit_existing_destination_is_rejected_before_login(self):
        self.args.destination = self.root
        with patch.object(c, 'catalog') as catalog:
            with self.assertRaisesRegex(c.CollaborationError, 'esiste'):
                c.open_site(self.args)
            catalog.assert_not_called()


class GithubCliDownloadTests(unittest.TestCase):
    def package(self, system, arch):
        name = f'gh_2.99.0_{system}_{arch}.' + ('tar.gz' if system == 'linux' else 'zip')
        binary = b'test executable from release'
        stream = io.BytesIO()
        path = 'gh_2.99.0/bin/' + ('gh.exe' if system == 'windows' else 'gh')
        if system == 'linux':
            with tarfile.open(fileobj=stream, mode='w:gz') as bundle:
                entry = tarfile.TarInfo(path)
                entry.size = len(binary)
                bundle.addfile(entry, io.BytesIO(binary))
        else:
            with zipfile.ZipFile(stream, 'w') as bundle:
                bundle.writestr(path, binary)
                bundle.writestr('../../outside.txt', 'Never extract this')
        payload = stream.getvalue()
        checksum = f'{hashlib.sha256(payload).hexdigest()}  {name}\n'.encode()
        assets = [dict(name=filename, browser_download_url='https://github.com/cli/cli/releases/download/v2.99.0/' + filename)
                  for filename in (name, 'gh_2.99.0_checksums.txt')]
        release = json.dumps(dict(tag_name='v2.99.0', assets=assets)).encode()
        return release, checksum, payload, binary

    def test_portable_cli_installation_for_supported_platforms(self):
        for system, architecture, package_system, package_arch in [('Darwin', 'arm64', 'macOS', 'arm64'),
                ('Darwin', 'x86_64', 'macOS', 'amd64'), ('Linux', 'x86_64', 'linux', 'amd64'),
                ('Windows', 'AMD64', 'windows', 'amd64')]:
            with self.subTest(system=system, arch=architecture), tempfile.TemporaryDirectory() as folder:
                release, checksums, payload, binary = self.package(package_system, package_arch)
                with patch.object(o.shutil, 'which', return_value=None), \
                     patch.object(o, 'tools_directory', return_value=Path(folder) / 'tools'), \
                     patch.object(o.platform, 'system', return_value=system), \
                     patch.object(o.platform, 'machine', return_value=architecture), \
                     patch.object(o, 'download', side_effect=[release, checksums, payload]) as download, \
                     patch.object(o.subprocess, 'run', return_value=result(stdout=b'gh version 2.99.0\n')):
                    executable = o.github_cli()
                    self.assertEqual(executable.read_bytes(), binary)
                    self.assertFalse((Path(folder) / 'outside.txt').exists())
                    self.assertEqual(o.github_cli(), executable)
                    self.assertEqual(download.call_count, 3)

    def test_checksum_failure_leaves_no_executable(self):
        release, checksums, payload, _ = self.package('macOS', 'arm64')
        with tempfile.TemporaryDirectory() as folder, patch.object(o.shutil, 'which', return_value=None), \
             patch.object(o, 'tools_directory', return_value=Path(folder)), \
             patch.object(o.platform, 'system', return_value='Darwin'), \
             patch.object(o.platform, 'machine', return_value='arm64'), \
             patch.object(o, 'download', side_effect=[release, checksums, payload + b'tampered']), \
             patch.object(o.subprocess, 'run') as run:
            with self.assertRaises(c.CollaborationError):
                o.github_cli()
            self.assertEqual(list(Path(folder).iterdir()), [])
            run.assert_not_called()
