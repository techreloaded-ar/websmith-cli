"""First access to a shared site, with browser login and local Git credentials."""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
from urllib.parse import urlsplit
import zipfile

from . import collaboration as c
from .self_update import download

DEFAULT_CONFIG = Path(__file__).parent / 'resources/config/collaboration.json'
AUTH_FAILURES = ('authentication', 'could not read username', 'could not read password',
                 'repository not found', 'access denied', 'permission denied', 'invalid username',
                 'terminal prompts disabled')
NETWORK_FAILURES = ('could not resolve', 'unable to access', 'failed to connect', 'connection refused',
                    'error connecting', 'network is unreachable', 'certificate', 'timed out', 'timeout',
                    'no such host', 'dial tcp')


def default_settings(args):
    selected = getattr(args, 'team_config', None) or os.environ.get('WEBSMITH_TEAM_CONFIG')
    config = c.read_json(Path(selected).expanduser() if selected else DEFAULT_CONFIG)
    c.remote_address(config.get('catalog'))
    c.branch_name(config.get('branch'))
    # A distributed team profile never supplies an individual's identity or tokens.
    return {key: config[key] for key in ('version', 'catalog', 'branch')}


def tools_directory():
    return Path(os.environ.get('XDG_CACHE_HOME', str(Path.home() / '.cache'))) / 'websmith/tools/github-cli'


def github_cli():
    existing = shutil.which('gh')
    if existing:
        return Path(existing).resolve()
    directory = tools_directory().expanduser().absolute()
    binary = directory / ('gh.exe' if os.name == 'nt' else 'gh')
    if binary.is_symlink():
        raise c.CollaborationError('Lo strumento di accesso GitHub locale è un collegamento simbolico. Verificarlo prima di proseguire.')
    if binary.is_file():
        return binary
    print('Preparo lo strumento di accesso GitHub per questo computer...', flush=True)
    try:
        release = json.loads(download('https://api.github.com/repos/cli/cli/releases/latest', 5_000_000))
        if not isinstance(release, dict):
            raise ValueError('Risposta GitHub CLI non valida.')
        tag = release.get('tag_name', '')
        if not re.fullmatch(r'v\d+\.\d+\.\d+', tag):
            raise ValueError('Versione GitHub CLI non valida.')
        version = tag[1:]
        system = {'Darwin': 'macOS', 'Linux': 'linux', 'Windows': 'windows'}.get(platform.system())
        arch = {'arm64': 'arm64', 'aarch64': 'arm64', 'x86_64': 'amd64', 'AMD64': 'amd64'}.get(platform.machine())
        if not system or not arch:
            raise ValueError('Piattaforma non supportata da GitHub CLI.')
        extension = 'tar.gz' if system == 'linux' else 'zip'
        names = [f'gh_{version}_{system}_{arch}.{extension}']
        if system == 'macOS':
            names.append(f'gh_{version}_macOS_universal.zip')
        assets = release.get('assets', [])
        if not isinstance(assets, list) or any(not isinstance(item, dict) for item in assets):
            raise ValueError('Pacchetti GitHub CLI non validi.')

        def asset(name):
            matches = [item for item in assets if item.get('name') == name]
            if len(matches) != 1:
                raise ValueError('Pacchetto GitHub CLI assente o ambiguo.')
            url = matches[0].get('browser_download_url', '')
            expected = f'https://github.com/cli/cli/releases/download/{tag}/{name}'
            if url != expected:
                raise ValueError('Origine del pacchetto GitHub CLI non valida.')
            return url

        name = next((name for name in names if any(a.get('name') == name for a in assets)), None)
        if not name:
            raise ValueError('Pacchetto GitHub CLI non disponibile per questo computer.')
        checksums = download(asset(f'gh_{version}_checksums.txt'), 1_000_000).decode('utf-8')
        hashes = [fields[0].lower() for line in checksums.splitlines()
                  if len(fields := line.split()) == 2 and fields[1].lstrip('*') == name
                  and re.fullmatch(r'[0-9a-fA-F]{64}', fields[0])]
        payload = download(asset(name), 100_000_000)
        if len(hashes) != 1 or hashlib.sha256(payload).hexdigest() != hashes[0]:
            raise ValueError('Checksum GitHub CLI non valido.')
        executable = 'gh.exe' if system == 'windows' else 'gh'
        if extension == 'zip':
            with zipfile.ZipFile(io.BytesIO(payload)) as archive:
                entries = [item for item in archive.infolist()
                           if item.filename.split('/')[-2:] == ['bin', executable] and not item.is_dir()]
                if len(entries) != 1 or entries[0].file_size > 150_000_000:
                    raise ValueError('Archivio GitHub CLI non valido.')
                content = archive.read(entries[0])
        else:
            with tarfile.open(fileobj=io.BytesIO(payload), mode='r:gz') as archive:
                entries = [item for item in archive.getmembers()
                           if item.name.split('/')[-2:] == ['bin', executable] and item.isfile()]
                if len(entries) != 1 or entries[0].size > 150_000_000:
                    raise ValueError('Archivio GitHub CLI non valido.')
                content = archive.extractfile(entries[0]).read()
        directory.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.install-', dir=directory) as folder:
            staged = Path(folder) / executable
            staged.write_bytes(content)
            staged.chmod(0o755)
            result = subprocess.run([str(staged), '--version'], capture_output=True, timeout=20)
            if result.returncode or not result.stdout.startswith(f'gh version {version}'.encode()):
                raise ValueError('Verifica di avvio GitHub CLI non riuscita.')
            os.replace(staged, binary)
        return binary
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile, tarfile.TarError,
            subprocess.SubprocessError) as exc:
        raise c.CollaborationError('Non riesco a preparare lo strumento di accesso GitHub. '
                                   'Verificare la connessione e riprovare; nessun accesso è stato salvato.') from exc


def gh_run(executable, *arguments):
    # Captured output can contain account details; callers never echo it wholesale.
    try:
        return subprocess.run([str(executable), *arguments], capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as exc:
        raise c.CollaborationError('Non riesco a verificare l’accesso GitHub. Controllare la connessione e riprovare.') from exc


def browser_login(executable):
    print('Per accedere ai siti del gruppo, autorizza GitHub nella pagina che si apre.\n'
          'Il codice temporaneo e il collegamento sono mostrati qui sotto.\n'
          'Se il browser non si apre, usa quel collegamento e inserisci il codice.', flush=True)
    with tempfile.TemporaryDirectory(prefix='websmith-github-login-') as folder:
        process = None
        try:
            # gh versions can offer to set up Git globally during login. Isolate that
            # setup while leaving gh's own credential store in its normal location.
            environment = {**os.environ, 'GH_PROMPT_DISABLED': '1',
                           'GIT_CONFIG_GLOBAL': str(Path(folder) / 'gitconfig')}
            process = subprocess.Popen([str(executable), 'auth', 'login', '--hostname', 'github.com',
                                        '--web', '--git-protocol', 'https', '--skip-ssh-key'],
                                       stdin=subprocess.PIPE, env=environment, cwd=folder)
            # Supply Enter for gh's browser-opening prompt even when invoked by an agent.
            process.communicate(input=b'\n', timeout=600)
            if process.returncode:
                raise c.CollaborationError('Accesso GitHub non completato. Puoi riprovare quando vuoi; i siti locali sono conservati.')
        except (OSError, subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
            if process is not None:
                process.kill()
                process.communicate()
            raise c.CollaborationError('Accesso GitHub interrotto o scaduto. Puoi riprovare; i siti locali sono conservati.') from exc


def configure_helper(repo, executable):
    # Only Websmith's isolated repository is changed, never the user's global Git configuration.
    key = 'credential.https://github.com.helper'
    c.git('config', '--local', '--replace-all', key, '', repo=repo)
    c.git('config', '--local', '--add', key,
          '!' + shlex.quote(Path(executable).as_posix()) + ' auth git-credential', repo=repo)


def ensure_access(args, repo, config):
    remote = config['catalog']
    parsed = urlsplit(remote)
    if parsed.scheme != 'https' or parsed.hostname != 'github.com':
        return
    probe = c.git('ls-remote', '--heads', remote, check=False, repo=repo)
    if not probe.returncode:
        return
    detail = probe.stderr.decode('utf-8', 'replace').lower()
    if not any(message in detail for message in AUTH_FAILURES) or getattr(args, 'no_login', False):
        raise c.GitError(probe)
    executable = github_cli()
    status = gh_run(executable, 'auth', 'status', '--hostname', 'github.com', '--active')
    if status.returncode:
        detail = status.stderr.decode('utf-8', 'replace').lower()
        if any(message in detail for message in NETWORK_FAILURES):
            raise c.CollaborationError('GitHub non è raggiungibile. Controllare la connessione e riprovare.')
        browser_login(executable)
        if gh_run(executable, 'auth', 'status', '--hostname', 'github.com', '--active').returncode:
            raise c.CollaborationError('L’accesso GitHub non risulta completato. Riprovare l’autorizzazione nel browser.')
    configure_helper(repo, executable)
    probe = c.git('ls-remote', '--heads', remote, check=False, repo=repo)
    if probe.returncode:
        detail = probe.stderr.decode('utf-8', 'replace').lower()
        if any(message in detail for message in AUTH_FAILURES):
            raise c.CollaborationError('L’account GitHub è collegato, ma non può accedere al repository del gruppo. '
                                       'Chiedere al responsabile di abilitare l’account e verificare eventuali autorizzazioni dell’organizzazione.')
        raise c.GitError(probe)
    args._github_cli = executable


def author_identity(args, config):
    previous = config.get('identity', {})
    values = {key: getattr(args, key, None) or previous.get(key) for key in ('name', 'email')}
    for key in ('name', 'email'):
        if not values[key]:
            result = c.git('config', '--get', 'user.' + key, check=False)
            if not result.returncode:
                values[key] = result.stdout.decode('utf-8', 'replace').strip()
    if not all(values.values()) and sys.stdin.isatty():
        for key, question in [('name', 'Come vuoi firmare le modifiche? Nome'), ('email', 'Email da associare alle modifiche')]:
            if not values[key]:
                try:
                    values[key] = input(question + ': ').strip()
                except (EOFError, KeyboardInterrupt):
                    raise c.CollaborationError('Preparazione interrotta. Nessun sito esistente è stato modificato.') from None
    if not all(values.values()):
        raise c.CollaborationError('Per preparare il sito serve sapere come firmare le modifiche: '
                                   'dimmi nome ed email. L’agente può poi ripetere l’apertura con le opzioni --name e --email.')
    return c.identity(SimpleNamespace(**values))
