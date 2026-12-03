# Installazione e primo utilizzo di Websmith

Questa guida descrive l'installazione del programma sul computer e la preparazione
di un sito. Per la sintassi completa consultare [comandi e parametri](COMANDI.md);
per il lavoro in gruppo leggere [la guida alla collaborazione](COLLABORAZIONE.md).

La documentazione del checkout può descrivere modifiche ancora da distribuire.
Controllare la versione installata con `websmith --version` e i comandi effettivamente
presenti con `websmith --help`: aggiornare le sole istruzioni non aggiunge comandi
al vecchio eseguibile.

## Scegliere l'installazione

| Modalità | Piattaforme | Requisiti |
| --- | --- | --- |
| Eseguibile autonomo, installer Bash | macOS Apple Silicon e Intel; Linux x64 compatibile con Ubuntu 22.04 o successivo | Bash, curl (oppure GitHub CLI già autenticata), unzip, awk, mktemp, shasum o sha256sum. |
| Eseguibile autonomo, ZIP | Windows x64 | ZIP della release, verifica SHA-256 e cartella dell'eseguibile nel PATH. |
| Sorgenti Python, per sviluppo | Ambiente con Python 3.11 o successivo | Git per il checkout, Python e pip; dipendenze in `requirements.lock`. |

Gli eseguibili autonomi non richiedono Python, Node.js, npm o Git per le funzioni
locali. La collaborazione richiede Git installato e un account autorizzato sul
repository del gruppo. Chrome o Edge servono solo per l'importazione browser;
in alternativa si può installare Chromium con `websmith browser-install`.
Codex o Claude sono facoltativi e vanno installati e autenticati separatamente.

## macOS e Linux x64

Dal terminale:

```bash
curl -fsSL https://raw.githubusercontent.com/techreloaded-ar/websmith-cli/main/setup.sh | bash
```

L'installer scarica il pacchetto della piattaforma dalla release GitHub indicata
come corrente, verifica `SHA256SUMS` e l'avvio, poi installa `~/.local/bin/websmith`.
Non crea siti e non cambia i profili della shell. Per il repository pubblico non
serve il login GitHub; se `gh` è disponibile e autenticato, l'installer lo usa.
Il programma precedente viene sostituito soltanto dopo le verifiche.

Se `websmith` non viene trovato, aggiungere questa riga al profilo della propria
shell (`~/.zshrc` per zsh, oppure il profilo usato da Bash) e riaprire il terminale:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Verificare l'eseguibile selezionato e la versione:

```bash
command -v websmith
websmith --version
websmith --help
```

### Parametri dell'installer

Sono variabili d'ambiente da impostare per il processo `bash`, non opzioni della CLI.

| Variabile | Valore predefinito | Significato |
| --- | --- | --- |
| `WEBSMITH_VERSION` | `latest` | Release GitHub corrente, oppure tag preciso di una release già pubblicata. |
| `WEBSMITH_INSTALL_DIR` | `$HOME/.local/bin` | Cartella in cui installare il solo eseguibile. Non seleziona la cartella di un sito. |

Esempio per scegliere un tag (sostituire il valore con quello pubblicato desiderato):

```bash
curl -fsSL https://raw.githubusercontent.com/techreloaded-ar/websmith-cli/main/setup.sh | WEBSMITH_VERSION=v0.1.0a13 WEBSMITH_INSTALL_DIR="$HOME/.local/bin" bash
```

`latest` usa il puntatore di GitHub: per una prerelease non indicata come corrente
usare il tag esplicito. È distinto da `websmith update`, che confronta anche le
prerelease pubblicate e non effettua downgrade. Rieseguire l'installer permette
di scegliere un tag preciso, anche precedente.

## Windows x64

1. Aprire [le release di Websmith](https://github.com/techreloaded-ar/websmith-cli/releases).
2. Scaricare `websmith-win32-x64.zip` e `SHA256SUMS` dalla stessa release.
3. In PowerShell, nella cartella dei download, calcolare l'impronta e confrontarla
   con la riga del medesimo ZIP in `SHA256SUMS`:

```powershell
Get-FileHash .\websmith-win32-x64.zip -Algorithm SHA256
Select-String -Path .\SHA256SUMS -Pattern 'websmith-win32-x64.zip'
```

Le impronte devono coincidere, indipendentemente da maiuscole e minuscole.
Estrarre `websmith.exe` in una cartella dedicata e aggiungerla al PATH utente dalle
impostazioni di Windows. Aprire un nuovo terminale e verificare:

```powershell
Get-Command websmith
websmith --version
websmith --help
```

Lo script Bash non è un installer Windows. Per aggiornare il programma su Windows
scaricare e verificare il nuovo ZIP, quindi sostituire l'eseguibile quando non è
in esecuzione. `websmith update` può aggiornare le istruzioni, ma non sostituisce
un eseguibile Windows in uso. Gli eseguibili non hanno ancora firma digitale;
SHA-256 verifica la corrispondenza con gli asset della release.

## Creare un nuovo sito

Creare una cartella vuota e aprirla nel terminale:

```bash
mkdir miosito
cd miosito
websmith init
```

Il dialogo chiede nome, identificativo, URL, lingua iniziale e agente. L'URL
proposto è `http://www.nomesito.it`, la lingua è `it` e l'agente proposto è `codex`.
Per evitare il dialogo:

```bash
websmith init --yes --name "Il mio sito" --id miosito --url https://www.miosito.it --language it --agent codex
websmith validate-site
websmith validate-pages
websmith render-page home
websmith render-root-index
```

Con `--yes`, se non si specifica `--agent`, il valore è `none`: le skill sono
comunque installate. L'identificativo omesso è derivato dal nome; il nome omesso
è quello della cartella. Lingue iniziali: `it` o `en`. Agenti: `codex`, `claude`,
`none`. Tutti i parametri sono in [comandi e parametri](COMANDI.md#websmith-init).

Aprire `web/index.html` nel browser. Per modificare la homepage intervenire su
`contents/it/pages/home.md` e rigenerare `home`. Prima di rendere pubblico il sito
personalizzare anche email, logo e altri dati di esempio.

`init` non sovrascrive i file. Una cartella non vuota senza manifest viene rifiutata;
per scaricare un sito del gruppo usare `get`, che gestisce i file già presenti.
Il manifest è `.websmith/websmith.yaml`, le skill sono in `.websmith/skills/` e
le personalizzazioni in `local-skills/`. I sorgenti del sito rimangono separati
dal repository del programma. Websmith non installa né avvia un agente AI.

## Scaricare un sito del gruppo

Aprire la cartella locale in cui si vuole lavorare, poi:

```bash
websmith collaboration list
websmith collaboration get techreloaded
```

`get techreloaded` scarica direttamente nella cartella corrente e la collega al
sito: non crea sottocartelle e non chiede una destinazione. Senza argomento,
`get` riceve gli aggiornamenti del sito collegato; al primo utilizzo permette
la scelta dal catalogo. Senza terminale interattivo mostra il catalogo e chiede
di ripetere `get IDENTIFICATIVO` con la scelta dell'utente.

Se necessario il primo accesso GitHub apre il browser per l'autorizzazione e
prepara GitHub CLI. L'account deve avere accesso al repository del gruppo.
Nome ed email per firmare le modifiche sono richiesti se mancanti; si possono
passare a `get` con `--name` e `--email`. I file già presenti vengono conservati:
le sovrapposizioni richiedono confronto e `resolve`, poi `get`. Un sito diverso
da quello già collegato viene rifiutato.

Dalla stessa cartella, per il lavoro quotidiano:

```bash
websmith collaboration status
websmith collaboration get --dry-run
websmith collaboration get
websmith collaboration put --dry-run
websmith collaboration put --message "Aggiornata la pagina contatti"
```

Il trasferimento include `web/` e consente bozze senza frontmatter. `put` non
genera HTML e non esegue operazioni sull'hosting; eventuali automazioni del
repository seguono la configurazione del responsabile. Per preparare un sito
locale da aggiungere al catalogo, consultare [la procedura del responsabile](COLLABORAZIONE.md#preparazione-iniziale-del-responsabile).

## Aggiornare programma e istruzioni

```bash
websmith update --dry-run
websmith update
```

Da un sito aggiorna programma e istruzioni; fuori da un sito aggiorna soltanto il
programma. L'autoaggiornamento dell'eseguibile riguarda le installazioni autonome
macOS/Linux. Per Windows e per le installazioni Python seguire rispettivamente
il nuovo ZIP o la procedura di installazione Python.

`update` conserva contenuti, template, output e personalizzazioni `.local.md`.
Le guide base gestite sono aggiornate con copie di recupero; le istruzioni
personalizzate possono richiedere integrazione delle proposte in
`.websmith/update-proposals/`. Uscita 0 non significa che tutte le proposte siano
già integrate. Questo comando aggiorna il programma e le istruzioni; per ricevere
il lavoro dei colleghi usare `collaboration get`.

`init --offline` e `update --offline` usano istruzioni già disponibili; al primo
utilizzo dell'eseguibile autonomo serve la connessione. `get --offline` evita
solo il download delle istruzioni e richiede comunque l'accesso Git al sito.

## Installare il progetto per svilupparlo

Da una cartella di lavoro, con Git e Python 3.11 o successivo:

```bash
git clone https://github.com/techreloaded-ar/websmith-cli.git
cd websmith-cli
python3 -m venv .venv
.venv/bin/python -m pip install -c requirements.lock -e .
.venv/bin/websmith --version
```

Su Windows usare `py -3 -m venv .venv` e gli eseguibili sotto `.venv\Scripts\`
anziché `.venv/bin/`. L'installazione modificabile (`-e`) usa direttamente il codice
del checkout. Non serve per utilizzare l'eseguibile autonomo distribuito.

Per verificare le modifiche senza rete e senza leggere vecchie copie installate,
dalla radice del checkout su macOS/Linux:

```bash
export WEBSMITH_RESOURCE_DIR="$PWD"
export PYTHONPATH="$PWD/src"
.venv/bin/python scripts/generate-cli-reference.py --check
.venv/bin/python scripts/sync-legacy-instructions.py --check
.venv/bin/python -m unittest discover -s tests -v
```

`WEBSMITH_RESOURCE_DIR` seleziona le istruzioni del checkout per le prove offline;
`PYTHONPATH` assoluto assicura che anche i processi avviati dai test in altre
cartelle usino il codice corrente.
Dopo una modifica ai comandi rigenerare `docs/COMANDI.md` e il riferimento incluso
in `websmith HELP guida` con `.venv/bin/python scripts/generate-cli-reference.py`.
Dopo modifiche alle istruzioni usare anche `scripts/sync-legacy-instructions.py`.
Entrambi i controlli `--check` sono eseguiti in CI.

Per compilare soltanto la piattaforma del computer corrente:

```bash
.venv/bin/python -m pip install PyInstaller==6.16.0
.venv/bin/python scripts/build-native.py
.venv/bin/python scripts/package-native.py
```

GitHub Actions costruisce i quattro target autonomi (macOS arm64/x64, Linux x64,
Windows x64). Questi comandi preparano file locali e non pubblicano una release.

## Risoluzione dei problemi più comuni

| Situazione | Controllo o azione |
| --- | --- |
| `websmith` non trovato | Controllare il PATH e aprire un nuovo terminale. |
| Il comando mostrato nella documentazione non esiste | Controllare versione e percorso dell'eseguibile; le novità del checkout richiedono una release che le includa. |
| `init` rifiuta la cartella non vuota | Usare una cartella vuota per il nuovo sito, oppure `get` per un sito del catalogo. |
| `get` segnala un sito diverso | Conservare il collegamento e aprire un'altra cartella per l'altro sito. |
| `get` o `put` segnala sovrapposizioni | Confrontare le copie in `.websmith/collaboration/conflicts/`, registrare la scelta con `resolve` e ripetere l'operazione. |
| Non ci sono istruzioni disponibili offline | Eseguire il primo `init` o `update` con la connessione attiva; in sviluppo selezionare il checkout. |
| Importazione browser senza browser disponibile | Installare Chrome/Edge oppure eseguire `websmith browser-install` e scegliere `--browser-channel chromium`. |
| Rete o GitHub non raggiungibile | Conservare il lavoro e riprovare con connessione disponibile; un errore di rete non implica credenziali errate. |
