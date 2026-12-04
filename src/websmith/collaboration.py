"""Guided Git sharing, using isolated snapshots rather than the user's Git index."""
from __future__ import annotations

from contextlib import contextmanager, redirect_stdout
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import signal
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from urllib.parse import urlsplit
import uuid

import yaml

from .update import checked_path, write_plan
from .layout import MANIFEST, LEGACY_MANIFEST, find_site, has_manifest, manifest_path, hide_entry_points

STATE = '.websmith/collaboration/state.json'
REPO = '.websmith/collaboration/repository.git'
MAX_FILE = 25_000_000
MAX_TOTAL = 250_000_000
HTTP_POST_BUFFER = 256 * 1024 * 1024
GIT_TIMEOUT = 90
TRANSFER_TIMEOUT = 600
TRANSFER_IDLE_TIMEOUT = 90
SITE_REMOTE = "websmith-site"
ID = re.compile(r'[a-z0-9][a-z0-9-]*\Z')
SHA = re.compile(r'(?:[a-f0-9]{40}|[a-f0-9]{64})\Z')
ROOT_RULES = ('COMPOSITION_GUIDE.md', 'EDITORIAL_RULES.md', 'TONE_OF_VOICE.md')


class CollaborationError(ValueError):
    pass


def git_diagnostic(stderr):
    """Keep Git's explanation useful without echoing credentials from URLs/helpers."""
    detail = stderr.decode('utf-8', 'replace')
    # Remote/helper URLs can contain passwords, tokens in paths or query strings.
    detail = re.sub(r'(?:https?|ssh)://[^\s\'"<>]+',
                    lambda match: match.group().split('://', 1)[0] + '://[indirizzo oscurato]', detail)
    detail = re.sub(r'\b(?:github_pat_[A-Za-z0-9_]+|gh[pousr]_[A-Za-z0-9_]+)\b', '[credenziale oscurata]', detail)
    lines = []
    for line in detail.splitlines():
        # A helper can echo a command containing arbitrary credentials. Do not
        # try to infer the boundaries of secrets in those lines.
        if re.search(r'(?i)authorization|credential|password|passwd|token|secret', line):
            line = '[dettaglio con possibili credenziali oscurato]'
        line = ''.join(char for char in line if char.isprintable()).strip()
        if line:
            lines.append(line[:500])
    return '\n'.join(lines[:8])


class GitError(CollaborationError):
    def __init__(self, result, action=None):
        self.result = result
        detail = result.stderr.decode('utf-8', 'replace').lower()
        if action == '--version':
            message = 'Git è presente ma non riesce ad avviarsi. Completare l’installazione o la configurazione di Git sul computer prima di usare la condivisione.'
        elif any(word in detail for word in ('authentication', 'permission denied', 'could not read username',
                                           'could not read password', 'repository not found', 'access denied',
                                           'write access', 'error: 403')):
            message = 'Accesso alla condivisione non riuscito. Verificare account, autorizzazioni e accesso Git sul computer.'
        elif any(word in detail for word in ('non-fast-forward', '(fetch first)', '(stale info)')):
            message = 'La versione condivisa è cambiata durante l’invio. Il lavoro locale è conservato: ripetere la condivisione per integrare gli aggiornamenti.'
        elif any(word in detail for word in ('could not resolve', 'failed to connect', 'connection refused',
                                             'network is unreachable', 'timed out')):
            message = 'La condivisione non è raggiungibile. Verificare connessione, DNS e indirizzo del repository; il lavoro locale è conservato.'
        elif 'rejected' in detail:
            message = 'Il server ha rifiutato l’invio. Verificare il dettaglio Git e le regole del repository; il lavoro locale è conservato.'
        else:
            message = 'Operazione Git non riuscita; il lavoro locale è conservato.'
        operation = f' «{action}»' if action else ''
        message += f'\nOperazione Git{operation}: codice {result.returncode}.'
        diagnostic = git_diagnostic(result.stderr)
        if diagnostic:
            message += '\nDettaglio Git:\n' + diagnostic
        super().__init__(message)


class TransferTimeout(CollaborationError):
    pass


def transfer_progress(line):
    # Only display recognized numeric Git progress, never raw remote/helper
    # output (which can contain credentials or terminal escape sequences).
    match = re.fullmatch(
        rb'(?:remote: )?(Enumerating objects|Counting objects|Compressing objects|Receiving objects|Resolving deltas): +'
        rb'([0-9]+%? *(?:\([0-9]+/[0-9]+\))?(?:, [0-9.]+ [KMG]iB(?: +\| [0-9.]+ [KMG]iB/s)?)?)(?:, done\.)? *',
        line.strip())
    if match:
        return match.group(1).decode() + ': ' + match.group(2).decode()


def run_transfer(command, environment, data, action):
    """Capture Git's diagnostics while showing progress and enforcing two deadlines."""
    print('Trasferimento Git in corso…', file=sys.stderr, flush=True)
    # Temporary files avoid pipe deadlocks even when a helper produces output
    # on both streams, and support Windows as well as Unix.
    with tempfile.TemporaryDirectory(prefix='websmith-transfer-') as folder:
        stderr_path = Path(folder) / 'stderr'
        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stdin, \
                stderr_path.open('wb') as stderr, stderr_path.open('rb') as reader:
            if data is not None:
                stdin.write(data)
                stdin.seek(0)
            process = subprocess.Popen(command, stdin=stdin, stdout=stdout, stderr=stderr,
                                       env=dict(environment, LC_ALL='C'),
                                       start_new_session=os.name != 'nt')
            start = last_activity = time.monotonic()
            last_display = start - 2
            pending = b''
            previous = None
            try:
                while True:
                    finished = process.poll() is not None
                    chunk = reader.read()
                    now = time.monotonic()
                    if chunk:
                        last_activity = now
                        lines = re.split(rb'[\r\n]', pending + chunk)
                        pending = lines.pop()[-4096:]
                        for line in lines:
                            progress = transfer_progress(line)
                            if progress and progress != previous and (now - last_display >= 2 or b'done.' in line):
                                print(progress, file=sys.stderr, flush=True)
                                previous, last_display = progress, now
                    if finished:
                        break
                    if now - start >= TRANSFER_TIMEOUT:
                        raise TransferTimeout(f'L’operazione Git «{action}» ha superato il limite di {TRANSFER_TIMEOUT} secondi. '
                                              'Il lavoro locale è conservato. Verificare la velocità della connessione e riprovare.')
                    if now - last_activity >= TRANSFER_IDLE_TIMEOUT:
                        raise TransferTimeout(f'L’operazione Git «{action}» non mostra attività da {TRANSFER_IDLE_TIMEOUT} secondi. '
                                              'Il lavoro locale è conservato. Verificare connessione e accesso Git.')
                    time.sleep(0.1)
            finally:
                if process.poll() is None:
                    if os.name != 'nt':
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    else:
                        process.kill()
                    process.wait()
            stdout.seek(0)
            reader.seek(0)
            return subprocess.CompletedProcess(command, process.returncode, stdout.read(), reader.read())


def git(*args, repo=None, data=None, env=None, check=True, config=None):
    environment = {k: v for k, v in os.environ.items()
                   if not k.startswith(('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX', 'GIT_OBJECT', 'GIT_ALTERNATE', 'GIT_CONFIG'))}
    environment.update(GIT_TERMINAL_PROMPT='0', GIT_OPTIONAL_LOCKS='0')
    environment.update(env or {})
    command = ['git', '-c', 'core.hooksPath=' + os.devnull, '-c', 'core.fsmonitor=false',
               '-c', 'protocol.ext.allow=never']
    for key, value in (config or {}).items():
        command += ['-c', f'{key}={value}']
    if repo is not None:
        command += ['--git-dir', str(repo)]
    try:
        if args and args[0] == 'fetch':
            result = run_transfer([*command, 'fetch', '--progress', *map(str, args[1:])],
                                  environment, data, 'fetch')
        else:
            result = subprocess.run([*command, *map(str, args)], input=data, capture_output=True,
                                    env=environment, timeout=GIT_TIMEOUT)
    except FileNotFoundError:
        from .prerequisites import MISSING_GIT
        raise CollaborationError(MISSING_GIT) from None
    except subprocess.TimeoutExpired:
        action = str(args[0]) if args else 'git'
        raise CollaborationError(f'L’operazione Git «{action}» ha superato il limite di {GIT_TIMEOUT} secondi. '
                                 'Il lavoro locale è conservato. Verificare connessione e accesso Git; '
                                 'se l’accesso funziona, il trasferimento potrebbe essere troppo lento.') from None
    if check and result.returncode:
        raise GitError(result, action=str(args[0]) if args else None)
    return result


def push(repo, remote, commit, branch):
    arguments = ('push', remote, commit + ':refs/heads/' + branch)
    try:
        return git(*arguments, repo=repo)
    except GitError as error:
        detail = error.result.stderr.decode('utf-8', 'replace').lower()
        if (urlsplit(remote).scheme != 'https' or 'rpc failed' not in detail
                or not re.search(r'\bhttp 400\b', detail)):
            raise
    # Some servers/proxies reject chunked POSTs. Allocate a larger buffer only
    # after this specific failure, and only for one retry of the same commit.
    # Command-scoped settings leave both global and repository config intact.
    print('Invio HTTP interrotto. Riprovo una volta con una modalità di trasferimento compatibile.', flush=True)
    return git(*arguments, repo=repo, config={'http.postBuffer': HTTP_POST_BUFFER})


def remote_address(value):
    if not isinstance(value, str) or not value or value.startswith('-') or any(ord(c) < 32 for c in value):
        raise CollaborationError('Indirizzo della condivisione non valido.')
    if '://' in value:
        parsed = urlsplit(value)
        if (parsed.scheme not in {'https', 'ssh', 'file'} or parsed.password or parsed.query
                or parsed.fragment or (parsed.scheme == 'https' and parsed.username)):
            raise CollaborationError('Usare un indirizzo HTTPS o SSH senza password o token; per le prove è ammesso un percorso locale.')
        if parsed.scheme in {'https', 'ssh'} and not parsed.hostname:
            raise CollaborationError('Indirizzo della condivisione incompleto.')
        if parsed.scheme == 'file' and parsed.netloc not in {'', 'localhost'}:
            raise CollaborationError('Il repository di prova deve essere locale.')
        return value
    if re.fullmatch(r'[\w.-]+@[\w.-]+:[\w./~-]+', value):
        return value
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise CollaborationError('Usare un indirizzo HTTPS/SSH o un percorso locale assoluto.')
    return str(path)


def branch_name(value):
    if not isinstance(value, str) or value.startswith('-'):
        raise CollaborationError('Nome della versione condivisa non valido.')
    result = git('check-ref-format', '--branch', value, check=False)
    if result.returncode:
        # A Git launcher can exist without a working installation (for example,
        # macOS without developer tools). Do not misreport that as a bad branch.
        git('--version')
        if result.returncode != 128:
            raise GitError(result, action='check-ref-format')
        raise CollaborationError('Nome della versione condivisa non valido.')
    return value


def relative_name(value):
    if (not isinstance(value, str) or not value or '\\' in value or ':' in value
            or any(ord(c) < 32 for c in value)):
        raise CollaborationError('Percorso del sito non valido.')
    path = PurePosixPath(value)
    if path.is_absolute() or '..' in path.parts or '.' in value.split('/') or str(path) != value:
        raise CollaborationError('Un percorso del sito esce dalla cartella consentita.')
    return value


def private_path(name):
    parts = PurePosixPath(name).parts
    technical_allowed = (name == MANIFEST or name.startswith(('.websmith/skills/', '.websmith/scripts/')))
    return ((any(part.lower() == '.websmith' for part in parts) and
             (not technical_allowed or any(part.lower() == '.websmith' for part in parts[1:])))
            or any(part.lower() in {'.git', '.venv', '.aws', '.ssh', '.codex', '__pycache__', 'node_modules'} for part in parts)
            or any(part.lower().startswith('.env') or 'recovery_codes' in part.lower() for part in parts)
            or Path(name).suffix.lower() in {'.pem', '.key', '.p12', '.pfx'})


def config_path(args):
    if args.config:
        return args.config.expanduser().absolute()
    return Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'websmith/collaboration.json'


def read_json(path):
    if path.is_symlink():
        raise CollaborationError('La configurazione non può essere un collegamento simbolico.')
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict) or value.get('version') != 1:
        raise CollaborationError('Configurazione della collaborazione non valida.')
    return value


def settings(args):
    path = config_path(args)
    if not path.is_file():
        if path.is_symlink():
            raise CollaborationError('La configurazione non può essere un collegamento simbolico.')
        if path.exists():
            raise CollaborationError('Il percorso della configurazione non è un file. Verificarlo prima di proseguire.')
        if getattr(args, 'collaboration_action', None) in {'get', 'put', 'list'}:
            from .onboarding import default_settings
            return default_settings(args)
        raise CollaborationError('La collaborazione non è ancora configurata. Chiedere il collegamento al catalogo e usare «collaboration configure».')
    config = read_json(path)
    remote_address(config.get('catalog'))
    branch_name(config.get('branch'))
    return config


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()


def init_repo(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    git('init', '--bare', str(path))


def remove_repository(path):
    """Remove an internal repository, including Git's read-only object files."""
    def retry_readonly(function, name, exception):
        error = exception[1]
        target = Path(name)
        if (not isinstance(error, PermissionError) or function not in (os.unlink, os.rmdir)
                or target.is_symlink()):
            raise error
        mode = target.stat().st_mode
        if mode & stat.S_IWUSR:
            raise error
        # Windows refuses to delete read-only Git objects. Change only the
        # failed internal file, then retry; all other errors still propagate.
        target.chmod(mode | stat.S_IWUSR)
        function(name)

    shutil.rmtree(path, onerror=retry_readonly)


def fetch(repo, remote, branch, *, catalog_only=False, site_only=False):
    remote_address(remote)
    branch_name(branch)
    ref = 'refs/heads/' + branch
    output = git('ls-remote', '--heads', remote, ref, repo=repo).stdout
    if not output.strip():
        return None
    if catalog_only:
        # This mode is only for the disposable catalog repository. A named
        # promisor remote lets cat-file/show retrieve sites.json on demand,
        # without fetching site contents or the history needed by get/put.
        git('config', '--local', 'remote.catalog.url', remote, repo=repo)
        git('config', '--local', 'remote.catalog.promisor', 'true', repo=repo)
        git('config', '--local', 'remote.catalog.partialclonefilter', 'blob:none', repo=repo)
        git('fetch', '--no-tags', '--no-recurse-submodules', '--depth=1',
            '--filter=blob:none', 'catalog', ref, repo=repo)
    elif site_only:
        # Retain all commit/tree history for ancestry and safe merges, but
        # download only the blobs needed for the selected site. No shallow
        # boundary is introduced into a repository used for writing.
        git('config', '--local', f'remote.{SITE_REMOTE}.url', remote, repo=repo)
        git('config', '--local', f'remote.{SITE_REMOTE}.promisor', 'true', repo=repo)
        git('config', '--local', f'remote.{SITE_REMOTE}.partialclonefilter', 'blob:none', repo=repo)
        # ls-remote has already confirmed access and the current branch tip.
        # Skip even the metadata fetch when the cached ref is still current.
        advertised = output.split()[0].decode('ascii')
        cached = git('rev-parse', '--verify', '--quiet', 'refs/websmith/shared^{commit}',
                     repo=repo, check=False)
        if SHA.fullmatch(advertised) and cached.returncode == 0 and cached.stdout.decode().strip() == advertised:
            return advertised
        git('fetch', '--no-tags', '--no-recurse-submodules', '--filter=blob:none',
            SITE_REMOTE, ref, repo=repo)
    else:
        git('fetch', '--no-tags', '--no-recurse-submodules', remote, ref, repo=repo)
    commit = git('rev-parse', '--verify', 'FETCH_HEAD^{commit}', repo=repo).stdout.decode().strip()
    if not SHA.fullmatch(commit):
        raise CollaborationError('La versione condivisa non è valida.')
    if site_only:
        # A persistent negotiation ref avoids downloading unchanged history
        # again on subsequent updates (FETCH_HEAD alone is not a normal ref).
        git('update-ref', 'refs/websmith/shared', commit, repo=repo)
    return commit


def prefetch_blobs(repo, oids):
    if not oids or git('config', '--local', '--get', f'remote.{SITE_REMOTE}.promisor',
                       repo=repo, check=False).stdout.strip() != b'true':
        return
    # --batch-all-objects enumerates stored objects without lazy network calls.
    present = set(git('cat-file', '--batch-all-objects', '--batch-check=%(objectname)',
                      repo=repo).stdout.splitlines())
    missing = sorted(set(oids) - present)
    if missing:
        print('Scarico i file del sito selezionato…', file=sys.stderr, flush=True)
        git('fetch', '--no-tags', '--no-recurse-submodules', '--no-write-fetch-head',
            '--filter=blob:none', '--stdin', SITE_REMOTE, repo=repo,
            data=b'\n'.join(missing) + b'\n')


def blob(repo, commit, name, limit=MAX_FILE):
    size = int(git('cat-file', '-s', f'{commit}:{name}', repo=repo).stdout)
    if size > limit:
        raise CollaborationError(f'Il file {name} supera il limite di {limit} byte.')
    return git('show', f'{commit}:{name}', repo=repo).stdout


def site_directory(site_id, path=None):
    if not isinstance(site_id, str) or not ID.fullmatch(site_id):
        raise CollaborationError('Identificativo del sito non valido.')
    expected = 'sites/' + site_id
    if path is not None and path != expected:
        raise CollaborationError('La cartella condivisa deve corrispondere a sites/IDENTIFICATIVO del sito.')
    return expected


def has_blob(repo, commit, name):
    return bool(commit) and git('cat-file', '-e', f'{commit}:{name}', repo=repo, check=False).returncode == 0


def catalog_entries(repo, commit):
    value = (json.loads(blob(repo, commit, 'sites.json', 1_000_000))
             if has_blob(repo, commit, 'sites.json') else {'version': 1, 'sites': []})
    if not isinstance(value, dict) or value.get('version') != 1 or not isinstance(value.get('sites'), list):
        raise CollaborationError('Il catalogo dei siti non è valido.')
    sites = []
    known = set()
    for item in value['sites']:
        if (not isinstance(item, dict) or not isinstance(item.get('id'), str)
                or not ID.fullmatch(item['id']) or item['id'] in known
                or not isinstance(item.get('name'), str) or not item['name'].strip()
                or any(ord(c) < 32 for c in item['name'])):
            raise CollaborationError('Il catalogo contiene un sito non valido o duplicato.')
        known.add(item['id'])
        url = item.get('url', '')
        if not isinstance(url, str) or any(ord(c) < 32 for c in url) or (url and (urlsplit(url).scheme not in {'https', 'http'} or not urlsplit(url).hostname or urlsplit(url).username or urlsplit(url).password)):
            raise CollaborationError('Il catalogo contiene un indirizzo del sito non valido.')
        if 'remote' in item or 'branch' in item:
            raise CollaborationError('Il catalogo usa repository separati. Occorre trasferire i siti in sites/IDENTIFICATIVO e aggiornare il catalogo; nessuna migrazione è stata eseguita.')
        sites.append(dict(item, id=item['id'], name=item['name'],
                          path=site_directory(item['id'], item.get('path')), url=url))
    return sites


def registration_changes(repo, commit, data, state):
    """Prepare a missing catalog entry without replacing an existing one."""
    sites = catalog_entries(repo, commit)
    item = dict(id=state['site_id'], name=data['site']['name'], url=data['site']['base_url'],
                path=site_directory(state['site_id'], state['path']))
    previous = next((site for site in sites if site['id'] == item['id']), None)
    if previous:
        if previous != item:
            raise CollaborationError('Esiste già un sito con questo identificativo e una configurazione diversa. Il catalogo è stato conservato.')
        return {}, {}
    old = ({'sites.json': blob(repo, commit, 'sites.json', 1_000_000)}
           if has_blob(repo, commit, 'sites.json') else {})
    value = json.loads(old['sites.json']) if old else {'version': 1}
    value['sites'] = sorted([*sites, item], key=lambda site: site['id'])
    return old, {'sites.json': encoded(value)}


def catalog(args):
    config = settings(args)
    guided = getattr(args, 'collaboration_action', None) in {'get', 'put', 'list'}
    if guided:
        args._opening_config = config
        path = config_path(args)
        args._opening_config_bytes = path.read_bytes() if path.exists() else None
    with tempfile.TemporaryDirectory(prefix='websmith-catalog-') as folder:
        repo = Path(folder) / 'catalog.git'
        init_repo(repo)
        if guided:
            from .onboarding import ensure_access
            ensure_access(args, repo, config)
        return [dict(site, remote=config['catalog'], branch=config['branch'])
                for site in catalog_entries(repo, fetch(repo, config['catalog'], config['branch'],
                                                       catalog_only=True))]


@dataclass
class Selection:
    directories: set
    files: set

    def includes(self, name):
        relative_name(name)
        if private_path(name):
            return False
        return name in self.files or any(name.startswith(p + '/') for p in self.directories)


def selection(manifests):
    directories, files = {'local-skills', '.websmith/scripts'}, {MANIFEST, LEGACY_MANIFEST, 'AGENTS.md', 'CLAUDE.md'}
    for name in ROOT_RULES:
        files.update((name, name.replace('.md', '.local.md')))
    for raw in manifests:
        if raw is None:
            continue
        data = yaml.safe_load(raw)
        if not isinstance(data, dict):
            raise CollaborationError('Manifest del sito non valido.')
        try:
            paths, assets = data['paths'], data['assets']
            for key in ('contents', 'templates', 'components', 'css', 'media', 'output'):
                directories.add(relative_name(paths[key]))
            for source in [assets['shared_images']['source'], *assets['editorial_sources'], *assets['resolution_roots']]:
                directories.add(relative_name(source))
            for name in (paths['composition_guide'], paths['component_catalog'], data['root_redirect']['template'],
                         data['brand']['logo'], *data['styles']['publish']):
                files.add(relative_name(name))
            guide = relative_name(paths['composition_guide'])
            files.add(str(PurePosixPath(guide).with_suffix('.local.md')) if not guide.startswith('.websmith/')
                      else 'local-skills/' + PurePosixPath(guide).with_suffix('.local.md').name)
        except (KeyError, TypeError, ValueError):
            raise CollaborationError('Il manifest non dichiara tutti i percorsi necessari alla condivisione.') from None
    for name in directories | files:
        if private_path(name) and name != '.websmith/scripts':
            raise CollaborationError('Il manifest include un percorso riservato; correggerlo prima di condividere.')
    return Selection(directories, files)


def remote_snapshot(repo, commit, choose, prefix=''):
    result, total = {}, 0
    if commit is None:
        return result
    scope = [prefix + '/'] if prefix else []
    entries = git('ls-tree', '-r', '-z', commit, '--', *scope, repo=repo).stdout.split(b'\0')
    selected = []
    for entry in entries:
        if not entry:
            continue
        info, raw_name = entry.split(b'\t', 1)
        name = relative_name(raw_name.decode('utf-8'))
        if prefix:
            if not name.startswith(prefix + '/'):
                raise CollaborationError('La versione condivisa include un percorso fuori dal sito scelto.')
            name = name[len(prefix) + 1:]
        if not choose.includes(name):
            continue
        if info.split()[0] not in {b'100644', b'100755'}:
            raise CollaborationError(f'Il file condiviso {name} è un collegamento o un elemento non supportato.')
        selected.append((name, info.split()[2]))
    prefetch_blobs(repo, [oid for _, oid in selected])
    for name, _ in selected:
        result[name] = blob(repo, commit, (prefix + '/' if prefix else '') + name)
        total += len(result[name])
        if total > MAX_TOTAL:
            raise CollaborationError('Il sito supera il limite di dimensione della sincronizzazione.')
    return result


def local_snapshot(root, choose):
    names = set(choose.files)
    for directory in choose.directories:
        parent = checked_path(root, directory + '/.websmith-path-check')
        folder = parent.parent
        if folder.exists():
            for path in folder.rglob('*'):
                name = path.relative_to(root).as_posix()
                if choose.includes(name):
                    if path.is_symlink():
                        raise CollaborationError(f'Il percorso {name} è un collegamento simbolico: occorre un file locale.')
                    if path.is_file():
                        names.add(name)
    result, total = {}, 0
    for name in sorted(names):
        if not choose.includes(name):
            continue
        path = checked_path(root, name)
        if path.is_file():
            if path.stat().st_size > MAX_FILE:
                raise CollaborationError(f'Il file {name} supera il limite di {MAX_FILE} byte.')
            result[name] = path.read_bytes()
            total += len(result[name])
            if total > MAX_TOTAL:
                raise CollaborationError('Il sito supera il limite di dimensione della sincronizzazione.')
    return result


def signature(value):
    return None if value is None else hashlib.sha256(value).hexdigest()


def combine(base, local, shared, resolutions):
    merged, conflicts = {}, {}
    for name in sorted(base.keys() | local.keys() | shared.keys()):
        b, l, r = base.get(name), local.get(name), shared.get(name)
        fingerprints = dict(base=signature(b), local=signature(l), shared=signature(r))
        choice = resolutions.get(name, {})
        if l == r or r == b:
            content = l
        elif l == b:
            content = r
        elif all(choice.get(key) == value for key, value in fingerprints.items()) and choice.get('use') in {'local', 'shared'}:
            content = l if choice['use'] == 'local' else r
        else:
            content = None
            if all(value is not None and b'\0' not in value for value in (b, l, r)):
                try:
                    for value in (b, l, r):
                        value.decode('utf-8')
                except UnicodeDecodeError:
                    pass
                else:
                    with tempfile.TemporaryDirectory(prefix='websmith-merge-') as folder:
                        paths = [Path(folder) / part for part in ('local', 'base', 'shared')]
                        for path, value in zip(paths, (l, b, r)):
                            path.write_bytes(value)
                        result = git('merge-file', '-p', *paths, check=False)
                        if result.returncode == 0:
                            content = result.stdout
            if content is None:
                conflicts[name] = fingerprints
                continue
        if content is not None:
            merged[name] = content
    return merged, conflicts


def validate_snapshot(files, site_id):
    """Check site configuration; unfinished content is valid to collaborate on."""
    from .engine import validate_site_manifest
    with tempfile.TemporaryDirectory(prefix='websmith-check-') as folder:
        root = Path(folder).resolve()
        for name, content in files.items():
            path = checked_path(root, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        data, errors = validate_site_manifest(str(root))
        if not errors and data['site']['id'] != site_id:
            errors.append('L’identificativo del sito non corrisponde alla condivisione scelta.')
        if errors:
            # Temp paths are implementation details, not helpful to the editor.
            readable = '\n'.join(str(error).replace(str(root) + '/', '') for error in errors[:20])
            raise CollaborationError('La configurazione del sito richiede alcune correzioni prima di procedere:\n' + readable)


def site_root(args):
    if args.site_root:
        root = args.site_root.resolve()
    else:
        current = Path.cwd().resolve()
        root = current if checked_path(current, STATE).is_file() else find_site(current)
    if root is None:
        root = Path.cwd().resolve()
    if not has_manifest(root) and not checked_path(root, STATE).is_file():
        raise CollaborationError('Aprire la cartella del sito oppure indicarla con --site-root prima del comando.')
    return root


@contextmanager
def operation(root):
    path = checked_path(root, '.websmith/collaboration/operation.lock')
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise CollaborationError('Un’altra sincronizzazione è già in corso. Attendere che termini; dopo un’interruzione chiedere di verificare il blocco locale.') from None
    os.close(fd)
    try:
        yield
    finally:
        path.unlink()


def repository_path(root):
    return checked_path(root, REPO + "/config").parent


def state_for(root):
    path = checked_path(root, STATE)
    if not path.is_file():
        raise CollaborationError('Questo sito non è collegato alla condivisione. Usare «collaboration put» per condividerlo oppure «collaboration get» per scaricarlo.')
    state = read_json(path)
    remote_address(state.get('remote'))
    branch_name(state.get('branch'))
    if not ID.fullmatch(str(state.get('site_id', ''))) or (state.get('base') is not None and not SHA.fullmatch(str(state['base']))):
        raise CollaborationError('Lo stato locale della collaborazione non è valido.')
    if 'path' not in state:
        raise CollaborationError('Il collegamento precedente usa un repository separato. Conservare la copia locale e riconfigurare la collaborazione per websmith-sites; nessun file è stato modificato.')
    site_directory(state['site_id'], state['path'])
    return state


def plan(root, state, use_resolutions=True):
    repo = repository_path(root)
    commit = fetch(repo, state['remote'], state['branch'], site_only=True)
    base = state['base']
    if base and (not commit or git('merge-base', '--is-ancestor', base, commit, repo=repo, check=False).returncode):
        raise CollaborationError('La cronologia condivisa è cambiata. Il lavoro locale è conservato: verificare il repository prima di ricollegare il sito.')
    local_path = checked_path(root, manifest_path(root).relative_to(root).as_posix())
    local_manifest = local_path.read_bytes() if local_path.exists() else None
    prefix = site_directory(state['site_id'], state['path'])
    old_manifest = repository_manifest(repo, base, prefix)
    new_manifest = repository_manifest(repo, commit, prefix)
    if old_manifest and not new_manifest:
        raise CollaborationError('Il sito è stato rimosso dalla versione condivisa. La copia locale è conservata: verificare con il responsabile prima di procedere.')
    manifests = [local_manifest] if local_manifest is not None else []
    for version in (base, commit):
        name = repository_manifest(repo, version, prefix)
        if name:
            manifests.append(blob(repo, version, name, 1_000_000))
    for raw in manifests:
        data = yaml.safe_load(raw)
        if not isinstance(data, dict) or not isinstance(data.get('site'), dict) or data['site'].get('id') != state['site_id']:
            raise CollaborationError('La versione locale o condivisa appartiene a un altro sito.')
    choose = selection(manifests)
    before = remote_snapshot(repo, base, choose, prefix)
    shared = remote_snapshot(repo, commit, choose, prefix)
    local = local_snapshot(root, choose)
    merged, conflicts = combine(before, local, shared, state.get('resolutions', {}) if use_resolutions else {})
    return commit, before, local, shared, merged, conflicts


def repository_manifest(repo, commit, prefix):
    if not commit:
        return None
    candidates = [prefix + '/' + name for name in (MANIFEST, LEGACY_MANIFEST)]
    entries = git('ls-tree', '-z', commit, '--', *candidates, repo=repo).stdout.split(b'\0')
    names, oids = [], []
    for entry in filter(None, entries):
        info, raw_name = entry.split(b'\t', 1)
        name = raw_name.decode('utf-8')
        if name in candidates:
            if info.split()[0] not in {b'100644', b'100755'}:
                raise CollaborationError('Il manifest condiviso non è un file regolare.')
            names.append(name)
            oids.append(info.split()[2])
    prefetch_blobs(repo, oids)
    if len(names) > 1:
        raise CollaborationError('La versione condivisa contiene due manifest. Conservare una sola configurazione.')
    return names[0] if names else None


def report_conflicts(root, base, local, shared, conflicts, save=True):
    print('Ci sono modifiche sovrapposte. I file di lavoro sono conservati; occorre scegliere come combinarli:')
    if save:
        writes = {}
        for name, fingerprints in conflicts.items():
            token = hashlib.sha256(encoded([name, fingerprints])).hexdigest()[:24]
            folder = f'.websmith/collaboration/conflicts/{token}'
            writes[folder + '/versions.json'] = encoded(dict(path=name, **fingerprints))
            for label, files in [('base', base), ('local', local), ('shared', shared)]:
                if name in files:
                    writes[folder + '/' + label] = files[name]
        write_plan(root, writes)
    for name in conflicts:
        print(f'  - {name}')
    print('Le copie da confrontare sono in .websmith/collaboration/conflicts/. Nessuna scelta precedente viene riusata se le versioni cambiano.')


def apply_snapshot(root, local, merged, state):
    """Back up changes and roll back source files and state together on failure."""
    changes = {name for name in local.keys() | merged.keys() if local.get(name) != merged.get(name)}
    for name in changes:
        path = checked_path(root, name)
        current = path.read_bytes() if path.exists() else None
        if current != local.get(name):
            raise CollaborationError('Un file è cambiato durante la sincronizzazione. Ripetere l’operazione per includere le nuove modifiche.')
    backup = f'.websmith/collaboration/backups/{uuid.uuid4().hex}'
    if changes:
        writes = {f'{backup}/files/{name}': local[name] for name in changes if name in local}
        writes[backup + '/changes.json'] = encoded({'version': 1, 'paths': sorted(changes),
                                                   'previously_absent': sorted(changes - local.keys())})
        write_plan(root, writes)
    state_path = checked_path(root, STATE)
    previous_state = state_path.read_bytes() if state_path.exists() else None
    writes = {name: merged[name] for name in changes if name in merged}
    writes[STATE] = encoded(state)
    try:
        write_plan(root, writes)
        for name in changes - merged.keys():
            checked_path(root, name).unlink()
    except (OSError, ValueError):
        restore = {name: local[name] for name in changes if name in local}
        restore[STATE] = previous_state
        write_plan(root, restore)
        for name in changes - local.keys():
            path = checked_path(root, name)
            if path.exists():
                path.unlink()
        raise
    return len(changes)


def commit_snapshot(repo, remote_commit, shared, merged, name, email, message, prefix=''):
    with tempfile.TemporaryDirectory(prefix='websmith-index-') as folder:
        environment = {'GIT_INDEX_FILE': str(Path(folder) / 'index'), 'GIT_AUTHOR_NAME': name,
                       'GIT_AUTHOR_EMAIL': email, 'GIT_COMMITTER_NAME': name, 'GIT_COMMITTER_EMAIL': email}
        git('read-tree', remote_commit if remote_commit else '--empty', repo=repo, env=environment)
        for path in sorted(shared.keys() | merged.keys()):
            if shared.get(path) == merged.get(path):
                continue
            source_path = path
            path = (relative_name(prefix) + '/' if prefix else '') + relative_name(path)
            if source_path not in merged:
                # --force-remove requires a working tree; mode 0 index records
                # remove paths from an isolated index in a bare repository.
                record = ('0 ' + '0' * len(remote_commit) + '\t' + path).encode() + b'\0'
                git('update-index', '-z', '--index-info', data=record, repo=repo, env=environment)
            else:
                oid = git('hash-object', '-w', '--stdin', data=merged[source_path], repo=repo).stdout.decode().strip()
                git('update-index', '--add', '--cacheinfo', '100644', oid, path, repo=repo, env=environment)
        # In a partial repository, untouched blobs belong to the existing
        # remote commit and need not be materialized just to reconstruct its tree.
        partial = git('config', '--local', '--get', f'remote.{SITE_REMOTE}.promisor',
                      repo=repo, check=False).stdout.strip() == b'true'
        tree = git('write-tree', *(['--missing-ok'] if partial else []),
                   repo=repo, env=environment).stdout.decode().strip()
        parents = ['-p', remote_commit] if remote_commit else []
        commit = git('commit-tree', tree, *parents, data=message.encode(), repo=repo, env=environment).stdout.decode().strip()
        # Keep a recovery ref even if upload or applying the local snapshot fails.
        git('update-ref', 'refs/websmith/prepared', commit, repo=repo)
        return commit


def identity(args):
    if not args.name or not args.email or any(c in args.name + args.email for c in '\r\n\0<>') or '@' not in args.email:
        raise CollaborationError('Indicare nome ed email dell’autore per riconoscere le modifiche condivise.')
    return dict(name=args.name, email=args.email)


def configure(args):
    config = dict(version=1, catalog=remote_address(args.catalog), branch=branch_name(args.branch), identity=identity(args))
    # Verify access before replacing a working configuration.
    with tempfile.TemporaryDirectory() as folder:
        repo = Path(folder) / 'catalog.git'
        init_repo(repo)
        catalog_entries(repo, fetch(repo, config['catalog'], config['branch'], catalog_only=True))
    path = config_path(args)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_plan(path.parent, {path.name: encoded(config)})
    print('Collaborazione configurata. Ora puoi chiedere «Quali siti posso modificare?».')
    return 0


@contextmanager
def put_connection(args, root):
    """Use the existing connection, or prepare one without committing a preview."""
    from .onboarding import author_identity, ensure_access
    if checked_path(root, STATE).exists():
        state = state_for(root)
        ensure_access(args, repository_path(root), dict(catalog=state['remote']))
        yield state, None, None
        return
    from .engine import validate_site_manifest
    data, errors = validate_site_manifest(str(root))
    if errors:
        raise CollaborationError('Correggere il manifest del sito prima di condividerlo.')
    # Preflight declared paths and local files before preparing access or state.
    raw = checked_path(root, manifest_path(root).relative_to(root).as_posix()).read_bytes()
    local_snapshot(root, selection([raw]))
    config = settings(args)
    personal_path = config_path(args)
    previous = personal_path.read_bytes() if personal_path.exists() else None
    repo = repository_path(root)
    if repo.exists():
        raise CollaborationError('Esiste già una preparazione locale della condivisione. Verificarla prima di riprovare.')
    init_repo(repo)
    try:
        ensure_access(args, repo, config)
        author = author_identity(args, config) if not args.dry_run else config.get('identity', {})
        state = dict(version=1, site_id=data['site']['id'], remote=config['catalog'], branch=config['branch'],
                     path=site_directory(data['site']['id']), base=None, resolutions={}, identity=author)
        yield state, config, previous
    finally:
        if not checked_path(root, STATE).exists():
            remove_repository(repo)


def save_put_connection(args, root, state, config, previous):
    if config is None:
        return
    # Save the connection only after a real comparison, so conflicts can be
    # resolved and failed uploads retried using this exact repository/identity.
    write_plan(root, {STATE: encoded(state)}, expected={STATE: None})
    personal = dict(config, identity=state['identity'])
    if personal != config or previous is None:
        path = config_path(args)
        path.parent.mkdir(parents=True, exist_ok=True)
        write_plan(path.parent, {path.name: encoded(personal)}, expected={path.name: previous})


def matches_site(site, value):
    return site['id'] == value or (site.get('url') and urlsplit(site['url']).hostname == value)


def choose_site(args):
    sites = catalog(args)
    requested = args.site_id
    if requested is None:
        if not sites:
            raise CollaborationError('Nessun sito nel catalogo condiviso. Il responsabile può condividerlo e registrarlo con «put».')
        print('Scegli il sito da scaricare nella cartella corrente:')
        for index, site in enumerate(sites, 1):
            print(f'  {index}. {site["id"]} - {site["name"]}' + (f' - {site["url"]}' if site['url'] else ''))
        if not sys.stdin.isatty():
            raise CollaborationError('Indicare il sito scelto con «websmith collaboration get IDENTIFICATIVO».')
        try:
            requested = input('Numero, identificativo o dominio del sito: ').strip()
        except (EOFError, KeyboardInterrupt):
            raise CollaborationError('Scelta interrotta. I file locali sono conservati.') from None
        if requested.isdecimal() and 1 <= int(requested) <= len(sites):
            return sites[int(requested) - 1]
    matches = [site for site in sites if matches_site(site, requested)]
    if not matches:
        raise CollaborationError('Il sito non è presente nel catalogo configurato.')
    if len(matches) != 1:
        raise CollaborationError('Più siti usano questo dominio. Scegliere l’identificativo esatto mostrato nel catalogo.')
    return matches[0]


def check_requested_site(args, root, state):
    if args.site_id is None or args.site_id == state['site_id']:
        return
    if ID.fullmatch(args.site_id):
        raise CollaborationError(f'La cartella corrente è già collegata al sito «{state["site_id"]}». '
                                 f'Il sito richiesto «{args.site_id}» è diverso. '
                                 'Usare una cartella separata; il collegamento e i file locali sono conservati.')
    # Domains are checked against the catalog in the existing connection, not
    # against a possibly different personal/team profile.
    repo = repository_path(root)
    from .onboarding import ensure_access
    ensure_access(args, repo, dict(catalog=state['remote']))
    commit = fetch(repo, state['remote'], state['branch'], site_only=True)
    matches = [site for site in catalog_entries(repo, commit) if matches_site(site, args.site_id)]
    if len(matches) != 1 or matches[0]['id'] != state['site_id']:
        raise CollaborationError(f'La cartella corrente è già collegata al sito «{state["site_id"]}». '
                                 f'Il sito richiesto «{args.site_id}» è diverso o non identificabile. '
                                 'Usare una cartella separata per scaricare un altro sito; il collegamento e i file locali sono conservati.')


def initial_instructions(args, root, merged):
    """Prepare machine instructions off-site, preserving all existing local files."""
    from .initialize import agent_files, command_init
    from .rule_source import load
    resources, revision = load(offline=args.offline)
    candidates = set(agent_files(args.agent, resources)) | {'.websmith/project.json', '.websmith/installed-files.json'}
    existing = {}
    for name in candidates - merged.keys():
        path = checked_path(root, name)
        if path.is_file():
            existing[name] = path.read_bytes()
    with tempfile.TemporaryDirectory(prefix='websmith-get-') as folder:
        stage = Path(folder)
        # Seed existing machine files so init's inventory describes only files
        # it actually installs, and existing initialization metadata is checked.
        write_plan(stage, dict(merged, **existing))
        output = io.StringIO()
        with redirect_stdout(output):
            initialized = command_init(SimpleNamespace(site_root=stage, yes=True, agent=args.agent,
                                                       offline=args.offline), instructions=(resources, revision))
        if initialized != 0:
            detail = output.getvalue().strip().replace(str(stage), str(root))
            raise CollaborationError('Preparazione delle istruzioni non riuscita. I file locali sono conservati; ripetere «get».'
                                     + ('\n' + detail if detail else ''))
        result = dict(merged, **existing)
        for path in stage.rglob('*'):
            if path.is_file():
                name = path.relative_to(stage).as_posix()
                if name not in result:
                    result[name] = path.read_bytes()
        return result, existing


def get(args):
    # Never infer a parent site or create a subdirectory: this directory is the site.
    root = (args.site_root or Path.cwd()).resolve()
    if not root.is_dir():
        raise CollaborationError('La cartella locale deve già esistere. Aprire la cartella in cui lavorare.')
    with operation(root):
        state_path = checked_path(root, STATE)
        if state_path.exists():
            state = state_for(root)
            check_requested_site(args, root, state)
            from .onboarding import ensure_access
            ensure_access(args, repository_path(root), dict(catalog=state['remote']))
            return receive(args, root, state)
        # Reject a different existing site before downloading or connecting it.
        local_manifest = checked_path(root, manifest_path(root).relative_to(root).as_posix())
        local_data = yaml.safe_load(local_manifest.read_bytes()) if local_manifest.exists() else None
        site = choose_site(args)
        if local_data is not None and (not isinstance(local_data, dict)
                or not isinstance(local_data.get('site'), dict) or local_data['site'].get('id') != site['id']):
            raise CollaborationError('La configurazione locale appartiene a un altro sito o non è valida. '
                                     'Usare una cartella separata; i file locali sono conservati.')
        from .onboarding import author_identity, configure_helper
        config = args._opening_config
        author = author_identity(args, config) if not args.dry_run else config.get('identity', {})
        repo = repository_path(root)
        if repo.exists():
            raise CollaborationError('Esiste già una preparazione locale della condivisione. Verificarla prima di riprovare.')
        init_repo(repo)
        try:
            if getattr(args, '_github_cli', None):
                configure_helper(repo, args._github_cli)
            state = dict(version=1, site_id=site['id'], remote=site['remote'], branch=site['branch'],
                         path=site_directory(site['id'], site['path']), base=None, resolutions={},
                         identity=author, initializing=True)
            result = receive(args, root, state)
            if result == 0 and not args.dry_run:
                personal = dict(config, identity=author)
                if personal != config or args._opening_config_bytes is None:
                    path = config_path(args)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    write_plan(path.parent, {path.name: encoded(personal)},
                               expected={path.name: args._opening_config_bytes})
            return result
        finally:
            if not state_path.exists():
                remove_repository(repo)


def list_sites(args):
    sites = catalog(args)
    if not sites:
        print('Nessun sito nel catalogo condiviso. Il responsabile può condividerlo e registrarlo con «put».')
    for site in sites:
        print(f'{site["id"]} - {site["name"]}' + (f' - {site["url"]}' if site['url'] else ''))
    print('Il catalogo indica i siti disponibili; l’accesso effettivo dipende dai permessi del tuo account.')
    return 0


def register(args):
    config = settings(args)
    root = site_root(args)
    with operation(root):
        state = state_for(root)
        if state['remote'] != config['catalog'] or state['branch'] != config['branch']:
            raise CollaborationError('Il sito e il catalogo devono usare lo stesso repository e la stessa versione condivisa.')
        from .engine import validate_site_manifest
        data, errors = validate_site_manifest(str(root))
        if errors or data['site']['id'] != state['site_id']:
            raise CollaborationError('Correggere il manifest prima di aggiungere il sito al catalogo.')
        with tempfile.TemporaryDirectory(prefix='websmith-register-') as folder:
            repo = Path(folder) / 'catalog.git'
            init_repo(repo)
            from .onboarding import ensure_access
            ensure_access(args, repo, config)
            commit = fetch(repo, config['catalog'], config['branch'], site_only=True)
            if not repository_manifest(repo, commit, state['path']):
                raise CollaborationError('Condividere la prima versione del sito prima di aggiungerlo al catalogo.')
            old, new = registration_changes(repo, commit, data, state)
            if not new:
                print('Il sito è già presente nel catalogo.')
                return 0
            author = identity(SimpleNamespace(**config['identity']))
            prepared = commit_snapshot(repo, commit, old, new, **author, message=f'Aggiunto sito {state["site_id"]}')
            push(repo, config['catalog'], prepared, config['branch'])
    print('Sito aggiunto al catalogo. Gli altri collaboratori possono ora trovarlo; i permessi sono gestiti dal servizio Git.')
    return 0


def changes(left, right):
    return sorted(name for name in left.keys() | right.keys() if left.get(name) != right.get(name))


def status(args):
    root = site_root(args)
    with operation(root):
        state = state_for(root)
        commit, base, local, shared, merged, conflicts = plan(root, state)
        local_changes, remote_changes = changes(base, local), changes(base, shared)
        print(f'Sito: {state["site_id"]}')
        print(f'File modificati da te rispetto all’ultimo allineamento: {len(local_changes)}')
        for name in local_changes:
            print(f'  - {name}')
        print(f'File aggiornati nella versione condivisa: {len(remote_changes)}')
        for name in remote_changes:
            print(f'  - {name}')
        if conflicts:
            print('Occorre una scelta per: ' + ', '.join(conflicts))
        elif not local_changes and not remote_changes:
            print('La tua copia è allineata alla versione condivisa.')
        else:
            print('Le modifiche possono essere combinate. «get» riceve gli aggiornamenti; «put» condivide il tuo lavoro.')
    return 0


def receive(args, root, state):
    commit, base, local, shared, merged, conflicts = plan(root, state)
    if not repository_manifest(repository_path(root), commit, state['path']):
        raise CollaborationError('Il sito non ha ancora una versione condivisa. Chiedere al responsabile di condividerla.')
    if conflicts:
        if not args.dry_run and state.get('initializing'):
            write_plan(root, {STATE: encoded(state)})
        report_conflicts(root, base, local, shared, conflicts, save=not args.dry_run)
        return 1
    validate_snapshot(merged, state['site_id'])
    if args.dry_run:
        print(f'Anteprima: aggiornerei {len(changes(local, merged))} file. Nessun sorgente o scelta salvata è stato modificato.')
        for name in changes(local, merged):
            print(f'  - {name}')
        return 0
    if state.get('initializing'):
        merged, existing = initial_instructions(args, root, merged)
        local = dict(local, **existing)
    state = dict(state)
    state.pop('initializing', None)
    state.update(base=commit, resolutions={})
    count = apply_snapshot(root, local, merged, state)
    hide_entry_points(root)
    print(f'Aggiornamenti ricevuti: {count} file in {root}. Le tue modifiche sono conservate; nessun lavoro è stato inviato agli altri.')
    return 0


def put(args):
    root = site_root(args)
    with operation(root), put_connection(args, root) as (state, config, previous):
        if state.get('initializing'):
            raise CollaborationError('Completare il primo download con «collaboration get» prima di condividere il lavoro.')
        commit, base, local, shared, merged, conflicts = plan(root, state)
        if conflicts:
            if not args.dry_run:
                save_put_connection(args, root, state, config, previous)
            report_conflicts(root, base, local, shared, conflicts, save=not args.dry_run)
            return 1
        validate_snapshot(merged, state['site_id'])
        data = yaml.safe_load(merged.get(MANIFEST, merged.get(LEGACY_MANIFEST)))
        catalog_before, catalog_after = registration_changes(repository_path(root), commit, data, state)
        outgoing = changes(shared, merged)
        if args.dry_run:
            print(f'Anteprima: condividerei {len(outgoing)} file e integrerei {len(changes(local, merged))} aggiornamenti locali. Nessun invio eseguito.')
            for name in outgoing:
                print(f'  - {name}')
            if catalog_after:
                print('Aggiungerei il sito al catalogo condiviso nello stesso invio.')
            return 0
        author = identity(SimpleNamespace(**state['identity']))
        message = args.message or f'Modifiche al sito {state["site_id"]}'
        if not message.strip() or '\0' in message:
            raise CollaborationError('Scrivere una breve descrizione delle modifiche.')
        save_put_connection(args, root, state, config, previous)
        if outgoing or catalog_after:
            # Site files and registration must reach the remote together. Start
            # from its current tree to preserve all other sites and metadata.
            before = {state['path'] + '/' + name: content for name, content in shared.items()}
            after = {state['path'] + '/' + name: content for name, content in merged.items()}
            before.update(catalog_before)
            after.update(catalog_after)
            prepared = commit_snapshot(repository_path(root), commit, before, after, **author,
                                       message=message)
            push(repository_path(root), state['remote'], prepared, state['branch'])
            commit = prepared
        state.update(base=commit, resolutions={})
        try:
            apply_snapshot(root, local, merged, state)
        except (OSError, ValueError):
            if outgoing or catalog_after:
                raise CollaborationError('Il lavoro è stato inviato alla condivisione, ma l’allineamento locale non è terminato. Le copie di recupero sono conservate: ripetere «get».') from None
            raise
        print(f'Modifiche condivise: {len(outgoing)} file. Gli altri collaboratori possono riceverle con «get».')
        if catalog_after:
            print('Sito aggiunto al catalogo condiviso: disponibile con «list» e «get».')
        print('Websmith non ha eseguito operazioni sull’hosting. Eventuali automazioni del repository seguono la configurazione del responsabile.')
    return 0


def resolve(args):
    root = site_root(args)
    name = relative_name(args.path)
    with operation(root):
        state = state_for(root)
        commit, base, local, shared, merged, conflicts = plan(root, state, use_resolutions=False)
        if name not in conflicts:
            raise CollaborationError('Il file non presenta attualmente una sovrapposizione da risolvere.')
        choices = state.setdefault('resolutions', {})
        choices[name] = dict(**conflicts[name], use=args.use)
        write_plan(root, {STATE: encoded(state)})
    print('Scelta registrata per queste versioni del file. Usa «get» per applicarla o «put» per condividere il risultato.')
    return 0


def command_collaboration(args):
    actions = dict(configure=configure, list=list_sites, get=get,
                   register=register, status=status, put=put, resolve=resolve)
    try:
        return actions[args.collaboration_action](args)
    except (OSError, ValueError, yaml.YAMLError, KeyError, TypeError) as error:
        if isinstance(error, CollaborationError):
            print(str(error))
        elif isinstance(error, (json.JSONDecodeError, yaml.YAMLError, KeyError, TypeError)):
            print('Dati della collaborazione non validi. Verificare catalogo, manifest e configurazione locale; i file di lavoro sono conservati.')
        else:
            print('Operazione non completata. Verificare i percorsi e i permessi locali; i file di lavoro sono conservati.')
        return 2


def add_parser(subparsers):
    parser = subparsers.add_parser('collaboration', aliases=['collab'], help='Sceglie siti condivisi, riceve aggiornamenti e condivide il lavoro con il team')
    parser.add_argument('--config', type=Path, help='Configurazione personale alternativa (prima dell’azione)')
    parser.add_argument('--team-config', type=Path, help='Profilo del gruppo per il primo accesso; la configurazione personale esistente prevale')
    actions = parser.add_subparsers(dest='collaboration_action', required=True)
    setup = actions.add_parser('configure', help='Configura il catalogo e la tua identità una volta per computer')
    setup.add_argument('--catalog', '--repository', dest='catalog', required=True, help='Indirizzo Git del repository comune websmith-sites')
    setup.add_argument('--branch', default='main', help='Ramo Git comune al catalogo e ai siti')
    setup.add_argument('--name', required=True, help='Il tuo nome')
    setup.add_argument('--email', required=True, help='La tua email')
    listing = actions.add_parser('list', help='Mostra i siti nel catalogo condiviso; avvia l’accesso guidato se necessario')
    listing.add_argument('--no-login', action='store_true', help='Non aprire il browser né preparare GitHub CLI')
    receiving = actions.add_parser('get', help='Scarica il sito o riceve gli aggiornamenti nella cartella corrente, conservando il lavoro locale')
    receiving.add_argument('site_id', nargs='?', help='Identificativo o dominio; se omesso usa il collegamento locale o propone il catalogo')
    receiving.add_argument('--dry-run', action='store_true', help='Mostra le differenze senza modificare file di lavoro, collegamento o scelte salvate')
    receiving.add_argument('--agent', choices=['codex', 'claude', 'none'], default='codex', help='Agente da predisporre al primo download')
    receiving.add_argument('--offline', action='store_true', help='Al primo download usa le istruzioni già disponibili; il sito richiede comunque Git')
    receiving.add_argument('--name', help='Nome con cui firmare le modifiche; chiesto una sola volta se mancante')
    receiving.add_argument('--email', help='Email con cui firmare le modifiche; chiesta una sola volta se mancante')
    receiving.add_argument('--no-login', action='store_true', help='Non aprire il browser né preparare GitHub CLI')
    actions.add_parser('register', help='Registra manualmente il sito collegato; put lo aggiunge automaticamente')
    actions.add_parser('status', help='Mostra il lavoro locale e gli aggiornamenti degli altri')
    sending = actions.add_parser('put', help='Collega e registra il sito se necessario, condivide lavoro e output e integra gli aggiornamenti compatibili')
    sending.add_argument('--dry-run', action='store_true', help='Mostra le differenze senza cambiare sorgenti, salvare un nuovo collegamento o inviare modifiche; può aggiornare la cache Git interna')
    sending.add_argument('--message', help='Breve descrizione delle modifiche')
    sending.add_argument('--name', help='Nome dell’autore per il primo collegamento; riutilizzato se già configurato')
    sending.add_argument('--email', help='Email dell’autore per il primo collegamento; riutilizzata se già configurata')
    sending.add_argument('--no-login', action='store_true', help='Non aprire il browser né preparare GitHub CLI')
    resolution = actions.add_parser('resolve', help='Registra una scelta per un file modificato da più persone')
    resolution.add_argument('path', help='Percorso del file rispetto alla radice del sito')
    resolution.add_argument('--use', choices=['local', 'shared'], required=True, help='Versione locale o condivisa; prima confrontare entrambe')
    parser.set_defaults(func=command_collaboration)
