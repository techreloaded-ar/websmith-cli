#!/usr/bin/env python3
"""Generate GitHub and distributed CLI references; --check never writes."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from websmith.engine import build_parser

START = '<!-- websmith:cli-reference:start -->'
END = '<!-- websmith:cli-reference:end -->'

# Defaults computed by the commands rather than by argparse.
RUNTIME_DEFAULTS = {
    ('init', 'name'): 'Nome della cartella',
    ('init', 'id'): 'Derivato dal nome, in minuscolo con trattini',
    ('init', 'url'): '`http://www.nomesito.it`',
    ('init', 'language'): '`it`',
    ('init', 'agent'): '`codex` proposto nel dialogo; `none` con `--yes`',
    ('collaboration', 'config'): '`$XDG_CONFIG_HOME/websmith/collaboration.json` o `~/.config/websmith/collaboration.json`',
    ('collaboration', 'team_config'): '`WEBSMITH_TEAM_CONFIG`, poi profilo distribuito; prevale la configurazione personale',
    ('collaboration get', 'site_id'): 'Sito collegato; al primo uso scelta dal catalogo',
    ('collaboration get', 'name'): 'Identità personale o Git; richiesta se manca',
    ('collaboration get', 'email'): 'Identità personale o Git; richiesta se manca',
    ('collaboration put', 'name'): 'Identità personale o Git; richiesta al primo collegamento',
    ('collaboration put', 'email'): 'Identità personale o Git; richiesta al primo collegamento',
    ('collaboration put', 'message'): '`Modifiche al sito IDENTIFICATIVO`',
    ('inbox configure', 'profile'): 'Configurazione precedente o casella condivisa',
    ('inbox configure', 'host'): 'Profilo o configurazione precedente; al primo uso `mail.techreloaded.it`',
    ('inbox configure', 'port'): 'Profilo o configurazione precedente; al primo uso `993`',
    ('inbox configure', 'username'): 'Profilo o configurazione precedente; al primo uso `trtalks@techreloaded.it`',
    ('inbox configure', 'recipient'): 'Profilo o configurazione precedente; altrimenti username se è un indirizzo email',
    ('inbox configure', 'folder'): 'Profilo o configurazione precedente; al primo uso `INBOX`',
    ('inbox configure', 'password_env'): 'Profilo o configurazione precedente; al primo uso `WEBSMITH_MAIL_PASSWORD`',
    ('import', 'output'): '`imports/NOME-DOMINIO/`; con `--browser`: `imports/NOME-DOMINIO-browser/`',
    ('render-page', 'lang'): 'Lingua canonica del manifest',
    ('HELP', 'topic'): 'Panoramica dei comandi e prompt per l’agente',
}

NOTES = {
    'init': 'Richiede una cartella esistente, vuota oppure con un manifest valido. Nel terminale interattivo propone i valori; per l’uso senza dialogo indicare `--yes`. Preserva i file esistenti. Non modifica il PATH: su macOS/Linux viene configurato dall’installer eseguito con `curl`, poi occorre riaprire il terminale. Per scaricare un sito del catalogo usare invece `collaboration get`.',
    'update': 'Aggiorna programma e istruzioni; fuori da un sito aggiorna solo il programma. `--dry-run` non scrive nel sito o nella cache né sostituisce il binario. `--offline` esclude la rete e usa le istruzioni già disponibili. Le proposte da integrare possono restare aperte anche con uscita 0.',
    'uninstall': 'Rimuove soltanto l’eseguibile autonomo in uso e la configurazione PATH riconosciuta come aggiunta da Websmith. Conserva siti, HTML, istruzioni locali, configurazione personale e cache. Se la cartella dell’eseguibile contiene altri file, conserva il PATH. Su Windows la rimozione è differita all’uscita del comando; se il file resta dopo un minuto, rimuoverlo manualmente. `--dry-run` mostra il piano senza rimuovere o modificare file e PATH. Non richiede una cartella sito. Per installazioni Python usare `python -m pip uninstall websmith-cli` nel relativo ambiente.',
    'collaboration': 'Alias: `collab`. Le opzioni di questo gruppo vanno prima dell’azione, per esempio `websmith collaboration --config FILE get SITO`.',
    'collaboration get': 'Usa direttamente la cartella corrente (o `--site-root` esplicito), anche se contiene file, senza chiedere una destinazione o creare una sottocartella. Senza SITO aggiorna il collegamento esistente oppure mostra il catalogo. Senza terminale interattivo occorre ripetere con l’identificativo scelto. Rifiuta un sito diverso da quello collegato. Conserva le sovrapposizioni per `resolve`, poi `get`, anche prima che il manifest sia installato. `--agent`, `--offline`, `--name` e `--email` servono alla preparazione iniziale; `--offline` non elimina il download Git. `--dry-run` non salva il collegamento o le scelte. Riceve anche `web/` e consente bozze senza frontmatter.',
    'collaboration put': 'Al primo invio prepara accesso GitHub, identità e collegamento usando la configurazione personale o il profilo del gruppo. `--name` e `--email` servono al primo collegamento; `--no-login` evita il login guidato. Conserva repository e autore dei collegamenti esistenti. Aggiunge automaticamente il sito al catalogo se manca, nello stesso commit e invio dei file, anche senza modifiche ai contenuti. Conserva le voci esistenti e segnala configurazioni diverse per lo stesso ID prima dell’invio. `--dry-run` mostra anche la registrazione prevista senza salvare un nuovo collegamento, identità, risoluzioni o catalogo. Conflitti e invii falliti conservano il collegamento per risolvere o riprovare e non registrano il sito remoto. `register` resta per interventi manuali. Invia sorgenti e output già presente nel percorso del manifest (normalmente `web/`), integrando gli aggiornamenti compatibili. Non rigenera HTML e non impone validazione editoriale o frontmatter. I conflitti conservano le copie; completare il primo `get` prima di inviare.',
    'collaboration status': 'Confronta le versioni senza applicare aggiornamenti o inviare lavoro. Può aggiornare la cache Git interna.',
    'collaboration configure': 'Verifica l’accesso prima di salvare la configurazione personale. Nome ed email attribuiscono i commit e non sono credenziali. Il profilo distribuito permette già `list` e il primo `get` o `put` senza questa configurazione esplicita.',
    'collaboration register': 'Registrazione manuale del sito già collegato e condiviso; put lo aggiunge automaticamente al catalogo se manca. Prepara l’accesso GitHub nella copia Git temporanea, riusando l’account autenticato o avviando il login. Conserva le voci esistenti e segnala configurazioni diverse per lo stesso ID.',
    'collaboration resolve': 'Registra la scelta sull’intero file: local conserva la versione locale, shared quella condivisa, inclusa un’eventuale eliminazione. Per combinare le versioni, comporre prima il file locale e poi scegliere local. Applicare la decisione con get o, dopo il primo download, con put. Se una delle tre versioni cambia, occorre confrontare nuovamente il file. Le copie di confronto sono in .websmith/collaboration/conflicts/; quelle di recupero in .websmith/collaboration/backups/.',
    'inbox configure': 'Salva `.websmith/inbox.json`, senza password. I valori espliciti prevalgono su profilo, configurazione precedente e valori iniziali. Nel terminale interattivo permette di confermarli o cambiarli. Il profilo `techreloaded` è un alias di `shared`.',
    'inbox fetch': 'Filtra per sito e destinatario; non equivale alla prova «c’è posta per me?» che legge tutta INBOX tramite lo script dedicato. Non segna messaggi come letti né li sposta o elimina. Salva bozze in `drafts/inbox/IMPRONTA/UIDVALIDITY-UID/`, separate per casella e sito. `--dry-run` legge solo intestazioni, senza scaricare allegati. La password viene dalla variabile configurata o da una richiesta protetta nel terminale.',
    'import': 'La radice è la cartella corrente o `--site-root`; `--output` deve essere relativo, interno e nuovo. HTTP rispetta robots.txt e non esegue JavaScript. Con `--browser` servono un terminale interattivo e conferme delle pagine: `--single-page` e `--browser-headless` richiedono questa modalità. `--max-depth` e `--delay` regolano la scansione HTTP, non la selezione manuale nel browser. Chrome è il canale predefinito; per Chromium eseguire prima `browser-install`. Salva copie e rapporto senza convertire in Markdown né pubblicare.',
    'browser-install': 'Installa soltanto il Chromium usato dall’acquisizione browser. `--check` verifica il driver incluso senza scaricare Chromium. Non serve se si usa Chrome o Edge già installato.',
    'validate-family': 'Può scrivere HTML: normalmente valida e rigenera tutte le pagine con il prefisso di ID scelto. Con `--no-render` controlla sorgenti e HTML esistente senza rigenerarlo.',
    'validate-page': 'SITE è obbligatorio per questa sintassi: può essere il percorso assoluto del sito o un nome sotto `websites/`. PAGE può essere percorso sorgente, nome senza estensione, slug o percorso di output. La lingua deve essere dichiarata nel manifest.',
    'resolve-page': 'SITE è un percorso assoluto del sito o un nome sotto `websites/`. OUTPUT è il percorso dell’HTML; se relativo parte dalla cartella di esecuzione, non dalla radice indicata con `--site-root`. Preferire un percorso assoluto.',
    'parse-component': 'SITE è un percorso assoluto del sito o un nome sotto `websites/`. FILE deve essere interno al sito; i percorsi relativi partono dalla cartella di esecuzione. Preferire un percorso assoluto. Analizza senza generare HTML.',
    'sync-translations': 'Controlla struttura e tracciabilità delle traduzioni: non traduce testi e non sincronizza Git.',
    'render-page': 'PAGE_ID è l’ID canonico del frontmatter. `--all-langs` seleziona tutte le lingue con un sorgente corrispondente; altrimenti si usa `--lang` o la lingua canonica. Valida prima di scrivere HTML e asset.',
    'render-root-index': 'Genera l’ingresso alle lingue secondo `root_redirect` nel manifest. Il selettore omesso usa il sito locale; non seleziona automaticamente TechReloaded.',
    'HELP': 'Alias: `help`. `HELP guida` mostra la guida completa; `HELP COMANDO` mostra l’aiuto del comando. Per un’azione annidata usare direttamente, per esempio, `websmith collaboration get --help`.',
}


def command_tree(parser, path=(), description=''):
    parser.prog = ' '.join(('websmith', *path))
    parser.formatter_class = lambda prog: argparse.HelpFormatter(prog, width=96)
    yield path, parser, description
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            descriptions = {entry.dest.split(' (', 1)[0]: entry.help for entry in action._choices_actions}
            seen = set()
            for name, child in action.choices.items():
                if id(child) not in seen:
                    seen.add(id(child))
                    yield from command_tree(child, (*path, name), descriptions.get(name, ''))


def cell(value):
    return str(value).replace('|', r'\|').replace('\n', ' ')


def default_value(command, action):
    if action.required:
        return '—'
    override = RUNTIME_DEFAULTS.get((command, action.dest))
    if override is not None:
        return override
    if action.dest == 'site_root':
        return 'Cartella corrente per init/get/import; altrimenti ricerca del sito locale'
    if action.dest == 'site':
        return 'Sito locale individuato o `--site-root` esplicito'
    if action.nargs == 0:
        return 'Disattivato' if isinstance(action, argparse._StoreTrueAction) else '—'
    if action.default is None or action.default == argparse.SUPPRESS:
        return 'Non impostato'
    return f'`{action.default}`'


def usage_line(parser):
    # argparse changes line wrapping between Python versions (notably 3.13's
    # subcommand ellipsis). Keep all syntax tokens but store a single line so
    # the reference does not depend on the interpreter used to generate it.
    return ' '.join(parser.format_usage().strip().removeprefix('usage: ').split())


def generate():
    entries = list(command_tree(build_parser()))
    lines = ['## Riferimento completo della CLI', '',
             'Generato da `build_parser()` con `scripts/generate-cli-reference.py`; non modificare le tabelle a mano.', '',
             'Sintassi: `websmith [OPZIONI-GLOBALI] COMANDO [AZIONE] [ARGOMENTI] [OPZIONI]`.',
             'Le parentesi quadre indicano elementi facoltativi. Ogni comando e azione accetta `-h` o `--help`.',
             'Le opzioni globali precedono il comando; quelle di `collaboration` precedono la sua azione.', '',
             'SITE o `--site` seleziona un nome storico sotto `websites/` oppure un percorso assoluto.',
             'Per un percorso locale arbitrario usare preferibilmente `--site-root` prima del comando.',
             'Nei comandi che richiedono SITE come argomento, indicare il percorso assoluto del sito.', '',
             '| Comando | Scopo |', '| --- | --- |']
    for path, _parser, description in entries[1:]:
        command = ' '.join(path)
        anchor = 'websmith-' + '-'.join(path).lower()
        lines.append(f'| [`websmith {command}`](#{anchor}) | {cell(description)} |')
    for path, parser, description in entries:
        command = ' '.join(path)
        lines += ['', f'### {parser.prog if path else "Opzioni globali"}', '']
        if description:
            lines += [description + '.', '']
        lines += ['```text', usage_line(parser), '```', '']
        actions = [action for action in parser._actions if action.dest not in {'help', 'func'}
                   and not isinstance(action, argparse._SubParsersAction) and action.help != argparse.SUPPRESS]
        if actions:
            lines += ['| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |',
                      '| --- | --- | --- | --- |']
            for action in actions:
                label = ', '.join(f'`{option}`' for option in action.option_strings) or f'`{action.dest.upper()}`'
                detail = action.help or ('Selettore del sito.' if action.dest == 'site' else '—')
                if action.choices:
                    detail = detail.rstrip('.') + '. Valori: ' + ', '.join(f'`{choice}`' for choice in action.choices) + '.'
                lines.append(f'| {label} | {"Sì" if action.required else "No"} | {cell(default_value(command, action))} | {cell(detail)} |')
            lines.append('')
        if command in NOTES:
            lines += [NOTES[command], '']
        if command.startswith('render-') and command not in {'render-page', 'render-root-index'}:
            lines += ['Scorciatoia storica specifica di TechReloaded: richiede quella struttura e può scrivere output. Nei nuovi siti usare `render-page`.', '']
    return '\n'.join(lines).rstrip() + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    reference = generate()
    document = ('# Comandi e parametri di Websmith\n\n'
                'Questo riferimento descrive il codice del checkout corrente. I cambiamenti alla CLI\n'
                'richiedono una release del programma: aggiornare le sole istruzioni non cambia\n'
                'i comandi di un eseguibile già installato. Verificare con `websmith --version` e `websmith --help`.\n\n'
                'Per partire: [installazione e primo utilizzo](INSTALLAZIONE.md).\n'
                'Per lavorare in gruppo: [collaborazione](COLLABORAZIONE.md).\n\n' + reference)
    guide_path = ROOT / 'src/websmith/resources/docs/HELP.md'
    guide = guide_path.read_text(encoding='utf-8')
    block = START + '\n\n' + reference + '\n' + END
    if START in guide:
        before, tail = guide.split(START, 1)
        _old, after = tail.split(END, 1)
        guide = before + block + after
    else:
        guide = guide.rstrip() + '\n\n' + block + '\n'
    stale = []
    for path, content in ((ROOT / 'docs/COMANDI.md', document), (guide_path, guide)):
        if not path.exists() or path.read_text(encoding='utf-8') != content:
            stale.append(str(path.relative_to(ROOT)))
            if not args.check:
                path.write_text(content, encoding='utf-8')
    if stale:
        print(('Da rigenerare: ' if args.check else 'Rigenerati: ') + ', '.join(stale))
    return 1 if args.check and stale else 0


if __name__ == '__main__':
    raise SystemExit(main())
