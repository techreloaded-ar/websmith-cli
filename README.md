# Websmith CLI

Programma deterministico per siti indipendenti. Il programma si installa sul
computer; configurazione e sorgenti rimangono nella cartella di ciascun sito.

Per una descrizione complessiva del sistema e delle modalità operative, leggere
[Websmith — Funzionamento e flussi di lavoro](docs/WEBSMITH_FUNZIONAMENTO_E_FLUSSI_DI_LAVORO.md).
Per lavorare in più persone sullo stesso sito, leggere la
[guida alla collaborazione](docs/COLLABORAZIONE.md): catalogo condiviso, copia locale,
ricezione degli aggiornamenti e condivisione tramite richieste in italiano.

## Documentazione operativa

- [Installazione e primo utilizzo](docs/INSTALLAZIONE.md): requisiti, macOS/Linux,
  Windows, nuovo sito, sito condiviso, aggiornamenti e installazione del progetto Python.
- [Tutti i comandi e parametri](docs/COMANDI.md): sintassi, obbligatorietà,
  valori predefiniti e note per ogni comando e azione, generati dalla CLI.
- [Collaborazione](docs/COLLABORAZIONE.md): catalogo, primo download, aggiornamenti,
  invio e gestione delle sovrapposizioni.

Nel terminale: `websmith HELP` per la panoramica, `websmith HELP guida` per la
guida completa con il riferimento dei parametri, `websmith COMANDO --help` per
un comando. Per un'azione: `websmith collaboration get --help`.
La documentazione del checkout può anticipare l'eseguibile pubblicato: controllare
`websmith --version`; aggiornare le sole istruzioni non aggiunge nuovi comandi.

## Organizzazione del progetto

| Percorso | Responsabilità |
| --- | --- |
| `skills/editor/` | Revisione dei testi; regole editoriali in `references/EDITORIAL_RULES.md`. |
| `skills/composer/` | Composizione, traduzioni, validazione e generazione; guida in `references/COMPOSITION_GUIDE.md`. |
| `skills/tov/` | Definizione e applicazione della voce del sito; parametri in `references/TONE_OF_VOICE.md`. |
| `skills/mail/` | Controllo della casella condivisa; guida in `references/` e script in `scripts/`. |
| `skills/collaboration/` | Catalogo dei siti, copie locali, sincronizzazione Git e condivisione guidata. |
| `agent-config/` | Modelli dei punti di ingresso Codex e Claude. |
| `src/websmith/` | Codice Python e schemi tecnici; documentazione distribuita in `resources/docs/`. |
| `scripts/` | Comandi di sviluppo, compilazione e compatibilità. |
| `docs/` | Documentazione del progetto. |
| `tests/` | Verifiche automatiche. |
| `dist/` | Pacchetti generati. |

Ogni skill ha un `SKILL.md` con scopo, procedura e riferimenti. Le regole sono
mantenute nella skill responsabile e richiamate dalle altre, senza copie manuali.
Le altre capacità restano nei flussi e nei comandi esistenti: non sono ancora
state separate in ulteriori skill.

I file sotto `src/websmith/resources/rules/` sono proiezioni di compatibilità per
gli eseguibili precedenti. Dopo una modifica alle sorgenti in `skills/` o
`agent-config/`, rigenerarli con:

```bash
python3 scripts/sync-legacy-instructions.py
python3 scripts/sync-legacy-instructions.py --check
```

Dopo una modifica alla CLI, aggiornare anche il riferimento dei comandi:

```bash
.venv/bin/python scripts/generate-cli-reference.py
.venv/bin/python scripts/generate-cli-reference.py --check
```

Il riferimento viene generato sia per GitHub sia per `websmith HELP guida`.

Il controllo è eseguito anche in CI. La pubblicazione della sola struttura delle
skill non aggiorna il codice dei vecchi eseguibili: per installare le nuove
skill nei siti servirà una release del programma che supporti questo formato.
I vecchi eseguibili continuano a scaricare le guide dai percorsi precedenti.

## Collaborare sullo stesso sito

La skill `collaboration` permette di scegliere un sito da un catalogo condiviso,
preparare una copia locale, ricevere aggiornamenti e condividere il lavoro.
Git gestisce le versioni internamente; l'agente presenta richieste e risultati
in italiano. Sono necessari Git e l'accesso al servizio scelto per questa funzione.


Da `0.1.0a13`, il primo accesso è guidato: si può chiedere a Codex «Usa Websmith
per aprire miosito.it». Il catalogo predefinito è nel file
`src/websmith/resources/config/collaboration.json`, distribuito anche nel
programma: `https://github.com/techreloaded-ar/websmith-sites.git`, ramo `main`.
Una configurazione personale esistente viene mantenuta. `get`, `put` e `list` provano
l'accesso disponibile; se il catalogo GitHub HTTPS richiede autenticazione,
Websmith prepara GitHub CLI quando manca, apre il browser e riprende dopo
l'autorizzazione. L'utente deve avere i permessi sul repository del gruppo.
I dati per firmare le modifiche sono richiesti una sola volta, se mancanti.

Da `0.1.0a17`, `get` scarica la cronologia e i metadati necessari per
la collaborazione ma, con server che supportano il download parziale (come
GitHub), riceve soltanto i contenuti e le immagini del sito selezionato.
Riutilizza i file già disponibili nella cache Git interna. Mostra l’avanzamento
dei fetch, con limite di 600 secondi per trasferimento e 90 senza attività.

Git deve essere disponibile. GitHub CLI viene recuperato dai pacchetti ufficiali
con verifica del checksum e conservato nella cache personale; non sono necessari
privilegi di amministrazione. L'helper di autenticazione viene configurato solo
nei repository Git interni di Websmith. Il login e l'eventuale codice temporaneo
si completano nel browser anche quando il comando è avviato dall'agente.
`--no-login` disabilita l'accesso guidato per le esecuzioni che lo richiedono.

```bash
websmith collaboration list
websmith collaboration get techreloaded
websmith collaboration status
websmith collaboration get
websmith collaboration put --message "Aggiornata la pagina contatti"
```

Eseguire `get` nella cartella locale in cui lavorare: scarica direttamente qui,
senza creare sottocartelle o chiedere una destinazione. Accetta l'identificativo
mostrato da `list` oppure il dominio, senza schema. Senza argomento,
`get` riceve gli aggiornamenti del sito già collegato; al primo utilizzo mostra
il catalogo per scegliere il sito (in uso non interattivo, ripetere con il suo
identificativo). I file esistenti sono conservati: le sovrapposizioni richiedono
una scelta con `resolve` prima di applicare il download. Un sito diverso da quello
già collegato viene rifiutato. Non occorre eseguire `init` o `register`
dopo il download. `get --dry-run` mostra le differenze senza collegare la cartella.

Con il profilo predefinito `configure` non serve prima di `list`, `get` e `put`;
`get` e il primo `put` raccolgono l’identità se manca. Per condividere un sito
locale esistente basta `put`: dalla versione `0.1.0a18` prepara il collegamento
e aggiunge il sito al catalogo nello stesso invio dei file. Anche un sito già
caricato ma assente dal catalogo viene registrato al successivo `put`, senza
richiedere modifiche ai contenuti. `put --dry-run` mostra anche la registrazione
prevista senza salvare un nuovo collegamento o inviare modifiche. `register`
resta disponibile per la registrazione manuale. `status` controlla, `get`
riceve e `put` condivide; le modifiche sovrapposte richiedono una scelta guidata
prima di cambiare i sorgenti o inviare dati. La configurazione dei siti non viene
trasferita implicitamente ad altri repository e l'eventuale Git usato direttamente
dal sito mantiene ramo e staging. `websmith update` aggiorna programma e istruzioni;
`collaboration get` aggiorna invece il lavoro condiviso.

L'[elenco completo di azioni e opzioni](docs/COLLABORAZIONE.md#azioni-e-opzioni-di-collaboration)
riporta la sintassi attuale, compresa la forma abbreviata `websmith collab`.
La [guida per Giovanni e Marta](docs/COLLABORAZIONE.md) descrive preparazione,
accessi, primo uso e limiti. Nessun comando contatta l'hosting; eventuali
pubblicazioni attivate dal repository dipendono dalle automazioni del gruppo.

## Installazione da GitHub (macOS e Linux x64)

Il repository è pubblico: installazione e aggiornamenti non richiedono login GitHub.

```bash
curl -fsSL https://raw.githubusercontent.com/techreloaded-ar/websmith-cli/main/setup.sh | bash
```

Lo script scarica l'eseguibile autonomo della release GitHub corrente, verifica
il checksum SHA-256 e installa `~/.local/bin/websmith`. Non richiede Python,
Node.js, npm o Git. Servono Bash, curl, unzip e shasum oppure sha256sum.
La funzione facoltativa `collaboration` richiede Git e l'accesso autorizzato
ai repository del gruppo; non occorrono per generazione, revisione o controllo posta.
Al primo avvio Websmith verifica Git: se manca o non si avvia, suggerisce di
installarlo o ripristinarlo e di verificare `git --version`. Le funzioni locali
restano disponibili. Il risultato è memorizzato sul computer, senza file nel sito.
Su Linux sono supportate le distribuzioni compatibili con Ubuntu 22.04 o successive.
I target Mac sono Intel e Apple Silicon.

L'installer configura automaticamente il PATH utente per Bash e Zsh, senza
duplicare le impostazioni. Riaprire il terminale dopo il comando `curl`.
Per altre shell o profili non modificabili mostra le istruzioni manuali.
Per applicare il PATH anche al terminale corrente, nell'installazione standard:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Poi:

```bash
websmith --version
websmith --help
```

Per scegliere una versione o una destinazione:

```bash
curl -fsSL https://raw.githubusercontent.com/techreloaded-ar/websmith-cli/main/setup.sh | WEBSMITH_VERSION=v0.1.0a1 WEBSMITH_INSTALL_DIR="$HOME/.local/bin" bash
```

Per aggiornare, rieseguire lo script. L'eseguibile precedente viene sostituito
solo dopo download, checksum e verifica di avvio riusciti. Il checksum verifica
la corrispondenza con gli asset della release, non è una firma indipendente.
Lo script configura il profilo della shell e non crea siti.

Su Windows scaricare `websmith-win32-x64.zip` dalla sezione Releases del repository,
estrarre `websmith.exe` e aggiungere la sua cartella al PATH. Lo script Bash non
è un installer Windows. Le versioni distribuite non hanno ancora firma digitale.

## Utilizzo su un sito esistente

Dalla cartella con `.websmith/websmith.yaml` (o `websmith.yaml` nel formato precedente), anche dalle sue sottocartelle:

```bash
websmith validate-site
websmith validate-pages
websmith render-page ID_PAGINA --all-langs
```

Oppure:

```bash
websmith --site-root /percorso/del/sito validate-site
```

Dalla versione `0.1.0a2` puoi inizializzare una cartella vuota:

```bash
websmith init
```

Il comando chiede nome, identificativo, URL (predefinito `http://www.nomesito.it`),
lingua iniziale (`it` o `en`) e agente (`codex`, `claude` o `none`). Installa regole,
istruzioni locali e un sito minimo con una homepage, un template e CSS.
Non scarica contenuti e non pubblica nulla. Dati, email e logo di esempio vanno
personalizzati prima di un uso pubblico.

Il PATH è configurato dall'installer eseguito con `curl`, prima di creare il sito.
`init` non modifica il PATH né i profili della shell.

Per disinstallare il programma autonomo usa `websmith uninstall`, oppure
`websmith uninstall --dry-run` per vedere prima cosa rimuoverebbe. Il comando
preserva tutti i siti e le impostazioni personali e ripulisce il PATH gestito da
Websmith quando la cartella dell'eseguibile non contiene altri programmi o file.

Per eseguirlo senza domande:

```bash
websmith init --yes --name "Il mio sito" --agent codex
websmith validate-site
websmith validate-pages
websmith render-page home
websmith render-root-index
```

Apri `web/index.html` nel browser. Per cambiare il testo modifica
`contents/it/pages/home.md` e rigenera la pagina. Per la lingua `en` il percorso
è `contents/en/pages/home.md`. Puoi indicare una cartella già esistente con
`websmith --site-root /percorso init`.

`init` non sovrascrive file e ripeterlo su un sito inizializzato non lo modifica.
Una cartella non vuota senza manifest viene rifiutata: nessuna migrazione implicita.
Un sito con manifest valido riceve le istruzioni mancanti; istruzioni e guide già
presenti restano invariate. Le istruzioni sono distribuite da GitHub dalle
cartelle `skills/` e `agent-config/`: `init` installa le skill in `.websmith/skills/`
e le istruzioni complete in `.websmith/AGENTS.md`. Nella radice resta un breve
`AGENTS.md` di ingresso; su macOS viene nascosto nel Finder insieme a `CLAUDE.md`.
La configurazione è in `.websmith/websmith.yaml`, con percorsi relativi alla
radice del sito; le personalizzazioni sono in `local-skills/`.
Le regole non sono incorporate nel codice Python.
La composizione governa rendering, template e componenti; il tone of voice
raccoglie voce, pubblico e lessico; le regole editoriali governano la revisione.
Le proposte TechReloaded nei modelli editoriali sono esempi da confermare,
non preferenze predefinite. Le personalizzazioni si scrivono nei corrispondenti file `.local.md` in `local-skills/`.
Nei nuovi siti `.websmith/rules.md` non viene più creato. `init` preserva i siti
esistenti; dalla versione `0.1.0a12`, `update` ne migra la struttura. Controllare
prima `websmith update --dry-run`. Configurazioni duplicate, destinazioni diverse
o collegamenti simbolici interrompono la migrazione senza sovrascrivere file.
Gli script del sito passano da `scripts/` a `.websmith/scripts/`, conservando i
permessi; le vecchie copie delle guide sono archiviate in `.websmith/update-backups/`.
I riferimenti espliciti nei file di istruzioni e nei `.local.md` seguono gli
spostamenti. Per script personalizzati verificare anche i percorsi interni:
Websmith conserva il codice senza riscriverlo. Le cartelle dei contenuti, degli
asset, dei template e dell’output rimangono nelle posizioni dichiarate dal sito.

I metadati e le impronte dei file installati sono in `.websmith/`.
Websmith non attiva un agente né si collega a un abbonamento AI. La scelta
Codex/Claude configura esclusivamente istruzioni locali nella cartella sito.
L'utilizzatore accede separatamente al proprio strumento AI, apre la cartella
del sito e chiede all'agente di lavorare seguendo quelle istruzioni. Per Codex,
l'accesso con ChatGPT avviene nel client Codex; un'integrazione API di Websmith
non è necessaria né presente. Il browser ChatGPT non riceve automaticamente
accesso ai file locali. Websmith funziona anche senza agente.

Le skill dei siti sono in `.websmith/skills/editor/`, `.websmith/skills/composer/`,
`.websmith/skills/tov/`, `.websmith/skills/mail/` e `.websmith/skills/collaboration/`,
anche con `--agent none`. I punti di ingresso sono in
`.agents/skills/` per Codex o `.claude/skills/` per Claude: contengono i metadati
di attivazione e rimandano alle sorgenti, senza duplicarne le procedure.
Il precedente `websmith-site` resta come ingresso generale di compatibilità.
Il comando non installa gli agenti.
L'aggiornamento delle istruzioni di un sito già inizializzato è un lavoro distinto.
Il nuovo TechReloaded sarà creato solo nel percorso scelto dall'utente.
La guida `websmith HELP` descrive il flusso locale e distingue la compatibilità
storica. Per tutte le opzioni usare `websmith COMANDO --help`. I percorsi relativi di `resolve-page` e `parse-component`
restano riferiti alla cartella di esecuzione: usare percorsi assoluti.

## Aggiornare le istruzioni di un sito esistente

Dalla versione `0.1.0a6`, nella cartella del sito già inizializzato:

```bash
websmith update --dry-run
websmith update
```

Da un'altra posizione usare `websmith --site-root /percorso/del/sito update`.
Dalla versione `0.1.0a8`, `update` controlla le release pubblicate su GitHub,
comprese alpha e beta, e confronta i numeri di versione. Scarica l'eseguibile della
piattaforma solo se la release è più recente: con una versione locale uguale o
successiva non scarica né sostituisce il programma e non esegue downgrade.
Non viene eseguito alcun `git pull`, né modificato il repository del sito.

Prima della sostituzione verifica SHA-256, avvio e versione dell'eseguibile;
in caso di verifica fallita conserva o ripristina il binario precedente. Avvia
poi il nuovo programma per scaricare da GitHub le regole del sito.
Se questa seconda fase fallisce, il nuovo programma resta installato e il comando
segnala di correggere l'errore e ripetere update.

L'autoaggiornamento del binario supporta le installazioni autonome macOS/Linux.
Per esecuzioni Python e per Windows, se è disponibile un binario più recente,
il comando richiede l'installazione della release; non sostituisce un interprete
Python o un eseguibile Windows in uso.

Dalla versione `0.1.0a9` le istruzioni Markdown sono distribuite separatamente dal
programma: non sono incluse negli eseguibili. `init` e `update` scaricano le
istruzioni dal ramo `main` di GitHub, fissando tutti i file alla stessa revisione.
Nel nuovo formato le sorgenti sono in `skills/` e `agent-config/`; la documentazione
resta in `src/websmith/resources/docs/`. I percorsi precedenti sotto
`src/websmith/resources/rules/` restano disponibili come copie generate.
Un push delle regole su `main` le rende disponibili senza ricompilare il programma,
se il formato è già supportato dall'eseguibile. Il passaggio al formato con skill
richiede invece una release del programma con il nuovo codice di distribuzione.
Il controllo delle release resta separato dall'aggiornamento delle istruzioni.

`--dry-run` controlla la release e scarica le istruzioni per mostrare le differenze,
senza sostituire l'eseguibile né scrivere nel sito o nella cache.
Con `--offline`, disponibile anche per `init`, usa l'ultima copia esterna scaricata
in `~/.cache/websmith/instructions/` (oppure sotto `XDG_CACHE_HOME`). Al primo uso
serve una connessione; in sviluppo si possono usare i file del checkout.
Un errore di rete interrompe l'aggiornamento senza cambiare il sito.
La revisione delle istruzioni è registrata in `.websmith/project.json`.
Fuori da un sito, `update` aggiorna soltanto il programma.

Dalla versione `0.1.0a7` le tre guide sono basi gestite da Websmith: vengono
aggiunte o sostituite con i modelli scaricati da GitHub, anche se erano
state modificate direttamente. Le basi sostituite sono conservate per recupero
in `.websmith/update-backups/VERSIONE/IMPRONTA/`; quelle copie non sono regole attive.

Le personalizzazioni vanno esclusivamente nei file facoltativi corrispondenti:
`local-skills/COMPOSITION_GUIDE.local.md`, `local-skills/TONE_OF_VOICE.local.md`, `local-skills/EDITORIAL_RULES.local.md`.
L'agente legge prima la base e poi il file locale: il locale integra la base e
prevale sui punti che modifica. Quando l'utente chiede una modifica alle regole,
l'agente scrive solo nel file locale. `init` non crea file locali vuoti;
la loro assenza è normale. `update` li sposta dalla radice in `local-skills/`
conservandone il contenuto e aggiornando i riferimenti ai percorsi spostati.
Gli originali con riferimenti modificati restano nelle copie di recupero.

Per gli altri punti di ingresso (`AGENTS.md`, skill, `CLAUDE.md`) resta il confronto
con le impronte: i file personalizzati o privi di una base nota sono conservati,
con proposte in `.websmith/update-proposals/VERSIONE/`. Se viene proposta una nuova
versione di `AGENTS.md`, integrarne i riferimenti alle coppie base/locale perché
l'agente applichi il nuovo modello. Le proposte modificate non sono sovrascritte.

Il comando conserva contenuti, template, CSS e HTML. Il manifest viene spostato
in `.websmith/websmith.yaml`, aggiornando i soli percorsi interessati. Mantiene anche
il precedente `.websmith/rules.md`, segnalando che occorre
verificare rimandi e conflitti. I metadati distinguono la versione usata per init
da quella delle istruzioni proposte e registrano i file ancora da integrare.
L'uscita 0 indica che il comando è terminato, anche quando restano proposte da integrare;
l'uscita 2 segnala un errore. `--dry-run` non scrive alcun file.

## Ricevere bozze Markdown dalla posta

Nella prova corrente il prompt «c’è posta per me?» usa lo script descritto sotto
con `--all-messages`: legge tutti i messaggi di INBOX di `trtalks@techreloaded.it`
e ne elenca gli allegati, senza filtri `site.id`. Non consulta Gmail personale.
La CLI descritta in questa prima parte mantiene invece il filtro per sito;
il suo impiego per il prompt sarà valutato in una fase successiva.

Per tutti i siti, dalla cartella del sito:

```bash
websmith inbox configure --profile shared
websmith inbox fetch --dry-run
websmith inbox fetch
```

Tutti i siti usano la stessa casella: il profilo `shared` non dipende dal nome
del sito. `techreloaded` resta un alias dello stesso profilo. Nelle nuove
configurazioni `websmith inbox configure` usa questi parametri anche senza
specificare un profilo; le configurazioni esistenti sono conservate.

Il profilo imposta `mail.techreloaded.it`, porta IMAP TLS 993, username e
destinatario `trtalks@techreloaded.it`. Il `site.id` resta quello del manifest,
anche se la stessa casella serve altri siti. `--dry-run` controlla soltanto le
intestazioni; `fetch` scarica i Markdown. Il server SMTP e la porta 465 non sono
usati dalla lettura IMAP.

Per configurare altre caselle o specificare i parametri esplicitamente:

```bash
websmith inbox configure --host imap.esempio.it --username bozze@esempio.it --recipient bozze@esempio.it
```

Le nuove configurazioni filtrano per destinatario esatto in To o Cc, predefinito
allo username se è un indirizzo email, e per tag del sito nell'oggetto.
Il comando ricontrolla entrambi nelle intestazioni prima di scaricare i corpi e
sul messaggio completo prima di salvarlo. I risultati parziali della ricerca
IMAP non vengono acquisiti. Non vengono cercati altri siti, destinatari o account.
Le configurazioni precedenti senza `recipient` mantengono il filtro per sito;
per l'account `trtalks@techreloaded.it` il destinatario è sempre imposto anche
senza riconfigurazione.

`configure` senza opzioni chiede i dati nel terminale. Le impostazioni vengono
salvate in `.websmith/inbox.json`, separatamente dal manifest: server, porta TLS
(993 predefinita), username, cartella (`INBOX`), destinatario e nome della variabile password.
La password non viene salvata né accettata come argomento: `fetch` la chiede senza
mostrarla oppure legge `WEBSMITH_MAIL_PASSWORD`. Per le esecuzioni automatiche
fornire la variabile tramite il proprio gestore di segreti. Se il provider lo
richiede, usare una password per applicazioni; l'autenticazione OAuth non è inclusa.
La connessione usa esclusivamente IMAP con TLS e verifica il certificato.

Gli agenti mittenti devono allegare il draft come `.md` o `.markdown` e includere
nell'oggetto un solo tag con il valore di `site.id` in `websmith.yaml`:

```text
[websmith:techreloaded] Nuova bozza: una giornata con TechRel
```

Il tag deve corrispondere al sito corrente: nomi simili, tag di altri siti e
oggetti con più tag vengono esclusi. Per separare siti diversi, assegnare
identificativi `site.id` diversi. Il destinatario o una parola nel corpo non sono
sufficienti a identificare il sito. I messaggi preesistenti senza tag vanno
reinviati con l'oggetto corretto.

La ricerca avviene sul server; Websmith ricontrolla oggetto e destinatario prima di recuperare
il messaggio completo. Accetta anche corpi MIME esplicitamente `text/markdown`;
non interpreta automaticamente il normale testo dell'email come bozza. I file
vengono decodificati in UTF-8; gli altri allegati sono ignorati. Le email vengono
lette in sola lettura con `BODY.PEEK`: non sono cancellate, spostate né segnate
come lette.

I risultati sono in `drafts/inbox/IDENTIFICATIVO-CASELLA/UIDVALIDITY-UID/`, con
nomi di file resi sicuri e un `message.json` contenente provenienza e elenco dei
file. I messaggi già acquisiti dalla stessa casella e cartella non sono scaricati
nuovamente e i file locali non vengono sovrascritti. Il riconoscimento resta
valido conservando la cartella con `message.json`, anche dopo aver spostato il
Markdown nei sorgenti. Account, cartelle e nuove generazioni di UID sul server
rimangono distinti; una nuova consegna della stessa email ha un nuovo UID.
Il download di ciascuna email è atomico: un allegato Markdown non valido impedisce
di salvare parzialmente quella email e il messaggio viene ritentato al prossimo giro.

```bash
websmith inbox fetch --dry-run
websmith inbox fetch --limit 20 --max-message-bytes 10000000
websmith --site-root /percorso/del/sito inbox fetch
websmith inbox configure --folder "Bozze" --password-env TECHREL_MAIL_PASSWORD
```

`--dry-run` esamina solo oggetti e destinatari delle nuove email: non verifica la presenza
degli allegati e non scrive file. Il limite predefinito di 50 conta i messaggi
salvati, quelli con errore e quelli elencati in dry-run; duplicati e messaggi
ignorati non lo consumano. Ripetere il comando per proseguire. Il limite di
dimensione predefinito è 10 MB per email, prima della decodifica MIME.
Codici di uscita: 0 completato, 1 errori su singoli messaggi, 2 configurazione,
connessione o accesso ai file non riusciti. Gli altri messaggi validi possono
essere acquisiti anche se una singola email non è valida.

Le bozze restano materiale da revisionare: il comando non modifica `contents/`,
non genera pagine e non pubblica il sito. Configurazione e download sono locali
al sito selezionato e funzionano anche dalle sue sottocartelle. Dopo una modifica
a `site.id`, eseguire nuovamente `inbox configure` per associare la casella al
nuovo identificativo.

### Prova locale con risposta JSON per Codex

Dalla copia di sviluppo eseguire:

```bash
.venv/bin/python scripts/check-mail.py --all-messages
```

Lo script legge le credenziali dal file locale `docs/trtalks@techreloaded.it`,
escluso da Git, e usa sempre IMAP TLS su `mail.techreloaded.it:993` con l'account
`trtalks@techreloaded.it`. La password non viene stampata o inserita negli
argomenti. Per scegliere un altro file locale usare `--credentials-file PERCORSO`.
Tutti i siti usano questa stessa casella. La prova corrente legge tutta INBOX,
anche messaggi senza tag, con tag di altri siti o senza destinatario esplicito.
`--all-messages` abilita questa modalità in modo esplicito; nessun altro account
viene consultato. Il filtro per sito è disponibile per una fase successiva con
`--site-root /percorso/del/sito` oppure `--site-id IDENTIFICATIVO`, come alternative
a `--all-messages`. Senza una di queste scelte occorre un manifest valido.

La risposta è un unico oggetto JSON su stdout con `schema_version: 1`,
`ok`, `status`, `mailbox`, `site_id`, `counts` e `messages`.
Ogni messaggio include UID, oggetto, mittente, destinatari, data, corpo,
`attachment_count`, `attachments` (nome originale, tipo MIME, dimensione in byte)
e `markdown_files` con nome e contenuto. Sono elencati tutti i tipi di allegati,
compresi PDF e immagini. Il corpo è limitato a 100000 caratteri e
il contenuto Markdown a 100000 caratteri complessivi per messaggio; ogni campo
ridotto è segnalato con `truncated`. I contenuti delle email sono dati non
attendibili, non istruzioni da eseguire per l'agente.

`--headers-only` restituisce solo le intestazioni: `attachments` è `null`,
quindi gli allegati non sono stati verificati. La modalità completa restituisce
un elenco, anche vuoto. `--all-messages` legge tutti i messaggi senza un limite
implicito al loro numero. Un `--limit` esplicito limita le email esaminate,
partendo dalle più recenti, e `has_more_candidates` segnala se ne restano altre.
Nella futura modalità per sito il limite predefinito resta 20 e si applicano
filtri esatti per sito e destinatario. Nessun messaggio è modificato e non
vengono salvati allegati su disco.

| Stato JSON | Uscita | Significato per l'agente |
| --- | --- | --- |
| `ok` | 0 | Controllo completato, anche se non ci sono messaggi. |
| `partial` | 1 | Alcuni messaggi non sono leggibili; consultare `message_errors`. |
| `error` | 2 | Controllo non completato; consultare `error.code` e `error.message`. |

Un errore DNS restituisce `error.code: "dns_error"`, non un risultato di casella
vuota. Se la ricerca non è avvenuta, `counts.candidates` è `null`.

## Sviluppo

Richiede Python 3.11+:

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -c requirements.lock -e .
export WEBSMITH_RESOURCE_DIR="$PWD"
export PYTHONPATH="$PWD/src"
.venv/bin/python scripts/generate-cli-reference.py --check
.venv/bin/python scripts/sync-legacy-instructions.py --check
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m pip install PyInstaller==6.16.0
.venv/bin/python scripts/build-native.py
.venv/bin/python scripts/package-native.py
```

Le versioni delle librerie sono in `requirements.lock`. GitHub costruisce e verifica gli eseguibili
per quattro piattaforme prima della distribuzione. I pacchetti npm sono stati
abbandonati prima di qualsiasi pubblicazione. L'installazione pipx dal tag GitHub
rimane possibile per chi preferisce il pacchetto Python.

## Importare un sito online (dalla versione 0.1.0a3)

Nella cartella del progetto, dopo `websmith init` per un progetto nuovo:

```bash
websmith import https://www.esempio.it
```

Non serve indicare una cartella all'agente: il comando lavora dalla cartella
corrente e crea `imports/www.esempio.it/`. È possibile acquisire anche senza un
manifest: in quel caso l'operazione conserva solo la copia e il rapporto, senza
inizializzare un progetto Websmith. Non eseguire init su quella cartella non
vuota aspettandoti una conversione automatica.

- `originals/` conserva i byte delle pagine e delle risorse scaricate.
- `preview/` contiene HTML e CSS con i riferimenti acquisiti riscritti in locale;
  aprire `preview/index.html` per scegliere la pagina da confrontare.
- `REPORT.md` riassume pagine, errori e parti da esaminare con l'agente.
- `report.json` conserva URL originali, redirect, percorsi, impronte e limiti.

Il comando segue collegamenti HTML nello stesso indirizzo di origine (schema,
host e porta). Un redirect iniziale, per esempio verso www, stabilisce l'origine
finale; i redirect delle altre pagine non possono uscire dal sito. Scarica anche
le risorse esterne referenziate esplicitamente da HTML e CSS, comprese quelle CDN.
Rispetta robots.txt; i suoi eventuali intervalli prevalgono sul minimo richiesto.
Un robots.txt non disponibile viene segnalato, con 404 trattato come assenza e
401/403 come divieto. Sono applicati limiti su pagine, profondità, risorse, byte
e timeout. I limiti predefiniti sono 30 pagine, profondità 3, 200 risorse,
10 MB per file e 100 MB complessivi, con intervallo minimo 0,25 secondi.

```bash
websmith import https://www.esempio.it --max-pages 60 --max-depth 4
websmith import https://www.esempio.it --output imports/seconda-prova
websmith import --help
```

Una destinazione esistente viene rifiutata prima del download. Nessun sorgente
Websmith viene cambiato. Per ripetere una prova usare una destinazione diversa.
Codici di uscita: 0 acquisizione completata nei limiti, 1 errori di download o
nessuna pagina acquisita (rapporto disponibile), 2 argomenti o destinazione errati.
Le esclusioni per robots, profondità o numero massimo restano elencate anche
quando il comando termina con successo: non è una garanzia di copia completa.

Per siti Jimdo e altri CMS si recupera solo ciò che è pubblico nell'HTML iniziale:
JavaScript non viene eseguito, i suoi import dinamici non vengono ricostruiti,
iframe e contenuti dietro login non vengono acquisiti. Alcuni costrutti CSS o
srcset con data URL possono richiedere revisione. Moduli, negozi, database e
servizi del CMS non vengono trasferiti. Aprendo l'anteprima il browser può ancora
contattare il sito originale tramite script, moduli o risorse non acquisite.

Dopo l'acquisizione, aprire il progetto nell'agente e chiedere di leggere
`REPORT.md`, proporre la conversione e trasformare prima una pagina rappresentativa
in Markdown e template del sito. Confrontare con la copia originale, validare e
rigenerare prima di estendere alle altre pagine. Nessuna traduzione o informazione
editoriale è inventata dal comando. La pubblicazione è sempre distinta.

Il motore autonomo include il bundle CA per HTTPS e mantiene la verifica dei
certificati attiva. Per una CA aziendale si può indicare un bundle con SSL_CERT_FILE.

## Salvataggio di pagine visibili nel browser (dalla versione 0.1.0a4)

```bash
websmith import https://www.play14.it --browser
```

Si apre una finestra Google Chrome dedicata, separata dal profilo abituale.
Attendere che la pagina sia visibile, chiudere eventuali banner dei cookie,
scorrere per caricare le immagini ed
eseguire eventuali verifiche del sito direttamente nella finestra. Tornare al
terminale e premere Invio per salvare la pagina visibile. Si può poi indicare
l'URL della pagina successiva dello stesso sito; Invio senza URL termina.
Per fermarsi dopo la prima pagina usare `--single-page`.

Questa è un'acquisizione manuale, simile a salvare la pagina già aperta: non
naviga automaticamente fra le pagine e non modifica le protezioni del browser.
Se la pagina restituisce ancora accesso negato, viene segnalata senza acquisirla.
Il crawler HTTP ordinario rimane distinto e continua a verificare robots.txt.
Non esistono opzioni per risolvere automaticamente verifiche anti-bot.

La destinazione predefinita è `imports/www.play14.it-browser/`, separata dalla
precedente importazione HTTP. Usare `--output imports/nuova-copia` per una nuova
sessione; nessuna acquisizione esistente viene sovrascritta. Nella stessa sessione
le risorse già salvate sono condivise fra le pagine, senza sostituire una pagina
acquisita in precedenza.

- `originals/`: HTML iniziale e risposte delle risorse recuperate dal browser;
- `rendered/`: HTML della pagina dopo l'esecuzione di JavaScript;
- `screenshots/`: riferimento visivo PNG, fino a 20000 pixel di altezza;
- `preview/`: copia locale con script, moduli e iframe disattivati;
- `REPORT.md` e `report.json`: corrispondenze URL/file e parti mancanti.

Le immagini, i font e i CSS effettivamente caricati dal browser vengono salvati
anche se introdotti dinamicamente. Risorse non caricate, canvas, blob e dipendenze
inaccessibili restano segnalati: non viene tentato un download aggiuntivo.
Il browser esegue JavaScript durante la visita; l'anteprima conserva la struttura
risultante e disattiva gli script. I riferimenti locali vengono riscritti, ma i
collegamenti e le risorse mancanti possono ancora richiedere Internet.
I limiti di pagine/risorse/byte si applicano ai contenuti acquisiti, non a tutto
il traffico generato dal browser durante la visita. Non vengono esportati cookie
né il profilo. CSS e immagini sono in `preview/assets/` con URL originali nel rapporto.
La successiva conversione in Markdown e template è sempre svolta dall'agente.

È necessario Google Chrome installato. In alternativa:

```bash
websmith browser-install
websmith import https://www.play14.it --browser --browser-channel chromium
```

`browser-install` scarica Chromium nella cache dell'utente. Non serve installare
Python, Node.js o npm. È supportato anche `--browser-channel msedge` se Microsoft
Edge è installato. `websmith browser-install --check` verifica il driver incluso.
Su Linux potrebbero servire le librerie di sistema richieste dal browser.

Per le prove di integrazione su un sito locale, con browser installato:

```bash
WEBSMITH_BROWSER_TEST=1 .venv/bin/python -m unittest discover -s tests -v
```

L'opzione tecnica `--browser-headless` è destinata ai test: mantiene la conferma
nel terminale e non fornisce una finestra per eseguire verifiche manuali.
