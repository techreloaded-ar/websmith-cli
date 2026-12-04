# HELP — Websmith

Websmith genera siti statici da sorgenti Markdown, in modo deterministico.
Il lavoro si divide fra te, l'agente AI (Codex o Claude) e il programma:
tu chiedi, l'agente scrive e modifica i sorgenti, Websmith valida e genera l'HTML.
Websmith non scrive testi, non traduce e non pubblica il sito online.

## Cosa puoi fare

- Creare un nuovo sito in una cartella vuota, con istruzioni per Codex o Claude.
- Scrivere e modificare pagine in Markdown, anche in più lingue.
- Controllare manifest, front matter, pagine e traduzioni prima di generare.
- Generare l'HTML delle pagine e l'anteprima locale in `web/`.
- Personalizzare tone of voice, regole editoriali e composizione del sito
  nei file `.local.md`.
- Importare un sito pubblico esistente come punto di partenza.
- Scaricare dalla posta le bozze Markdown inviate dagli agenti di intervista.
- Aggiornare il programma e le istruzioni del sito da GitHub.
- Scaricare un sito del gruppo, ricevere aggiornamenti e condividere il lavoro.

## Prompt per l'agente

Apri la cartella del sito in Codex o Claude e scrivi, per esempio:

- «Crea la pagina Chi siamo con questi contenuti: … Poi validala e generala.»
- «Nella homepage sostituisci il paragrafo di apertura con: …»
- «Traduci in inglese la pagina servizi e controlla l'allineamento delle traduzioni.»
- «Rivedi il testo della pagina contatti secondo le regole editoriali del sito.»
- «Aggiungi al tone of voice del sito che usiamo sempre il tu.»
- «Controlla che tutto il sito sia valido e dimmi cosa va corretto.»
- «Rigenera tutte le pagine in tutte le lingue e verifica link e immagini.»
- «Ho scaricato le bozze con inbox fetch: trasformale in pagine del sito.»
- «Importa https://www.esempio.it e proponi come convertirlo in pagine Markdown.»
- «Esegui websmith update --dry-run e spiegami cosa cambierebbe.»
- «HELP render-page»: l'agente spiega il comando senza eseguirlo.

L'agente legge `AGENTS.md` e le guide del sito; una richiesta di aiuto non lo
autorizza a eseguire le operazioni descritte.

## Comandi più usati

```bash
websmith init                         # nuovo sito nella cartella corrente
websmith collaboration list           # elenca i siti del gruppo
websmith collaboration get techreloaded # scarica nella cartella corrente
websmith validate-site                # controlla manifest e risorse
websmith validate-pages               # controlla tutte le pagine
websmith render-page home --all-langs # genera una pagina in tutte le lingue
websmith render-root-index            # genera l'ingresso alle lingue
websmith update --dry-run             # mostra cosa cambierebbe un aggiornamento
websmith uninstall --dry-run          # anteprima della disinstallazione del programma
websmith inbox fetch                  # scarica le bozze Markdown dalla posta
websmith import https://www.esempio.it
```

Da un'altra cartella: `websmith --site-root /percorso/del/sito COMANDO`.

<!-- websmith:guida -->

# Guida completa ai comandi

Usare `websmith HELP` (oppure `websmith help`) per la panoramica,
`websmith HELP guida` per questa guida e
`websmith HELP render-page` per le opzioni correnti di un comando.
Anche `websmith render-page --help` mostra le opzioni senza modificare file.
In chat, una richiesta HELP serve a spiegare i comandi, non a eseguirli.

## Installare il programma e iniziare

Su macOS (Intel/Apple Silicon) e Linux x64:

```bash
curl -fsSL https://raw.githubusercontent.com/techreloaded-ar/websmith-cli/main/setup.sh | bash
websmith --version
```

Il programma è installato in `~/.local/bin`; l'installer configura il PATH utente
per Bash e Zsh. Riaprire il terminale per applicarlo. Servono Bash, curl (o gh autenticato), unzip, awk, mktemp e shasum o
sha256sum. L'eseguibile autonomo non richiede Python o Node.js. L'installer non
crea siti. `WEBSMITH_VERSION` sceglie il tag pubblicato (predefinito `latest`);
`WEBSMITH_INSTALL_DIR` cambia la cartella del programma, non quella di un sito.
Su Windows x64 scaricare `websmith-win32-x64.zip` e `SHA256SUMS` dalla stessa
release, verificare SHA-256, estrarre `websmith.exe` e aggiungerne la cartella al PATH.

Per un sito nuovo aprire una cartella vuota ed eseguire `websmith init`, che
non modifica il PATH né i profili della shell.
L'URL proposto è `http://www.nomesito.it`; `--yes` usa `none` come agente se non
viene specificato `--agent`. Per un sito del catalogo eseguire invece
`websmith collaboration get SITO` direttamente nella cartella locale scelta.
La collaborazione richiede Git e un account abilitato al repository.

`websmith update --dry-run` mostra gli aggiornamenti; `websmith update` li applica.
L'autoaggiornamento del binario riguarda macOS/Linux autonomi; Windows e Python
richiedono l'installazione della nuova versione. Le istruzioni si aggiornano
separatamente: non aggiungono comandi a un vecchio programma.

`websmith uninstall --dry-run` mostra il piano di disinstallazione;
`websmith uninstall` rimuove l'eseguibile autonomo in uso e il PATH gestito da
Websmith. Conserva siti, HTML, istruzioni locali, configurazione e cache. Se la
cartella contiene altri programmi o file conserva il PATH. Su Windows la rimozione
del file avviene dopo l'uscita del comando. Riaprire il terminale dopo la rimozione.
Per installazioni Python usare `python -m pip uninstall websmith-cli`.

La guida per tutte le piattaforme e per lo sviluppo Python è in
[docs/INSTALLAZIONE.md](https://github.com/techreloaded-ar/websmith-cli/blob/main/docs/INSTALLAZIONE.md).

## Selezionare il sito

Il percorso ordinario parte dalla cartella del sito con `.websmith/websmith.yaml`
(o `websmith.yaml` nel formato precedente) o da una
sua sottocartella. Non serve collocare il sito nel repository del programma.
Per sceglierlo da un'altra posizione mettere l'opzione globale prima del comando:

```bash
websmith --site-root /percorso/del/sito validate-site
websmith --site-root /percorso/del/sito render-page home
```

`page_id` è l'identificativo canonico del front matter, non il nome dell'HTML.
Lingue, percorsi e componenti dipendono dal manifest e dal catalogo del sito.
Leggere `AGENTS.md` e la guida di composizione indicata dal manifest.

## Creare un sito e preparare le istruzioni

```bash
websmith init
websmith init --yes --name "Il mio sito" --agent codex
```

`init` richiede una cartella vuota oppure un sito con manifest valido; non
sovrascrive file. Agenti: `codex`, `claude`, `none`. Lingue iniziali: `it`, `en`.
Le opzioni complete sono in `websmith init --help`.

Nei siti le skill sono in `.websmith/skills/`, le istruzioni complete in
`.websmith/AGENTS.md` e il manifest in `.websmith/websmith.yaml`. I percorsi del
manifest restano relativi alla radice del sito. I punti di ingresso sotto
`.agents/skills/` o `.claude/skills/` rimandano alle skill; nella radice restano
brevi file `AGENTS.md` e, per Claude, `CLAUDE.md`, nascosti nel Finder su macOS.
Le personalizzazioni editoriali sono in `local-skills/`.
Questa struttura richiede un programma che la supporti; gli eseguibili precedenti
continuano a installare le guide dai vecchi percorsi. Websmith non installa o avvia
l'agente, non collega un abbonamento AI e non pubblica il sito.

Durante `init` i file esistenti sono preservati. Da `0.1.0a12`, `update` migra
manifest, skill, script e file locali nelle nuove cartelle. Le vecchie guide sono
archiviate in `.websmith/update-backups/`; destinazioni con contenuti diversi
interrompono la migrazione. `--dry-run` mostra gli spostamenti senza scrivere.
Gli script conservano codice e permessi: verificare eventuali percorsi interni.
Il vecchio `.websmith/rules.md` può restare presente,
ma nei nuovi siti non viene creato.

## Collaborazione sul sito

Al primo avvio Websmith verifica che Git sia disponibile e funzionante, anche
con `--help` o `--version`. Se manca, suggerisce l'installazione e il controllo
con `git --version`; se non si avvia, invita a ripristinarlo. Le funzioni locali
restano disponibili. L'avviso viene memorizzato nella cache del computer e non
si ripete a ogni comando. GitHub CLI e il login guidato non installano Git.

Puoi chiedere
all'agente «Quali siti sono disponibili?», «Voglio lavorare su miosito.it»,
«Ci sono aggiornamenti degli altri?» oppure «Condividi le mie modifiche».
La skill `collaboration` guida il lavoro senza richiedere comandi Git all'utente.
Da `0.1.0a13`, `get`, `put` e `list` usano il profilo del gruppo distribuito con il
programma quando manca la configurazione personale. Il primo accesso GitHub
HTTPS avvia il browser se necessario e può preparare automaticamente GitHub CLI.
L'utente completa l'autorizzazione con il proprio account. Nome ed email si
passano a `get` con `--name` e `--email` quando non sono già configurati.
`--no-login` disabilita il login guidato; `collaboration --team-config FILE`
seleziona un altro profilo iniziale, senza sostituire configurazioni personali.

Un solo repository `websmith-sites` contiene `sites.json` e i siti nelle cartelle
`sites/<identificativo>/`. Ogni copia locale mostra solo il sito scelto e gli
invii conservano gli altri siti. I permessi del repository comprendono tutti i siti.

```bash
websmith collaboration list
websmith collaboration get techreloaded
websmith collaboration status
websmith collaboration get
websmith collaboration put --message "Aggiornata la pagina contatti"
```

`configure` serve per scegliere esplicitamente un altro repository o ramo;
non è richiesto prima di `list`, `get` e `put` con il profilo distribuito. Eseguire `get` dalla cartella locale in cui lavorare: accetta
l'identificativo del catalogo o il dominio senza schema e scarica direttamente
qui. Senza argomento aggiorna il sito collegato; al primo utilizzo mostra il
catalogo e permette la scelta (senza terminale interattivo, ripetere con il sito
scelto). I file esistenti sono conservati e le sovrapposizioni richiedono
`resolve` e poi `get`, anche quando manca ancora il manifest locale. Un sito
diverso da quello già collegato viene rifiutato. Nessuna sottocartella viene creata.

Non occorre eseguire `init` o `register` sul sito appena scaricato.
`collab` è un alias equivalente a `collaboration`.

| Azione | Argomenti e opzioni |
| --- | --- |
| `list` | `--no-login` |
| `get [SITO]` | `SITO` facoltativo; `--dry-run`, `--agent codex\|claude\|none` (predefinito `codex`), `--name NOME`, `--email EMAIL`, `--offline`, `--no-login` |
| `status` | Nessuna opzione specifica. |
| `put` | `--dry-run`, `--message TESTO` (predefinito `Modifiche al sito IDENTIFICATIVO`), `--name NOME`, `--email EMAIL`, `--no-login`. |
| `configure` | Obbligatori: `--repository URL` (alias `--catalog`), `--name NOME`, `--email EMAIL`; facoltativo `--branch RAMO` (predefinito `main`). |
| `register` | Registrazione manuale di un sito già condiviso; `put` lo registra automaticamente. |
| `resolve FILE` | `--use local\|shared` obbligatorio; registra la scelta, poi applicarla con `get` o `put`. |

`collaboration --config FILE AZIONE` usa una configurazione personale alternativa.
Le opzioni `--config` e `--team-config` vanno prima dell'azione.
Per un sito locale scelto da un'altra posizione:
`websmith --site-root CARTELLA collaboration AZIONE`.
`get --offline` usa istruzioni già disponibili, ma scarica comunque il sito da Git.

Dalla cartella del sito: `websmith collaboration status` controlla,
`websmith collaboration get` riceve e `websmith collaboration put` condivide.
La condivisione comprende sorgenti e cartella di output del manifest
(`paths.output`, normalmente `web/`), con HTML, CSS e asset generati.
`get` riceve anche l'output; `put` invia i file già presenti.
Generare le pagine prima di condividerle per inviare HTML aggiornato.
`put` e `get` consentono anche contenuti in lavorazione, senza validare
frontmatter e pagine. Per verificarli usare `validate-frontmatter` e
`validate-pages`. Restano i controlli sulla configurazione del sito, sui percorsi
condivisibili e sui conflitti.
`get` (anche al primo download) e `put` accettano `--dry-run`: confrontano senza cambiare sorgenti o
inviare modifiche, aggiornando solo la cache Git interna. Gli aggiornamenti
compatibili sono combinati; le sovrapposizioni conservano i file e richiedono
una scelta per le versioni confrontate. La skill spiega confronto e risoluzione.

Da `0.1.0a18`, `collaboration put` prepara accesso, identità e collegamento,
invia il sito e lo aggiunge al catalogo se manca, nello stesso invio dei file.
Recupera anche i siti già caricati ma non registrati, senza richiedere modifiche
ai contenuti. Le voci esistenti sono conservate; configurazioni diverse per lo
stesso ID fermano il comando prima dell’invio. `put --dry-run` mostra anche
la registrazione prevista senza salvare collegamento, identità o catalogo.
`collaboration register` resta per interventi manuali e prepara l’accesso GitHub
anche nella copia temporanea usata per aggiornare il catalogo.
I collegamenti esistenti sono riutilizzati senza cambiarne repository o autore. Le opzioni complete sono in
`websmith collaboration --help` e `websmith collaboration AZIONE --help`.
Sono necessari Git installato, un repository comune e accessi autorizzati;
Websmith non crea account o credenziali. Il catalogo non assegna permessi.
La funzione richiede un programma che la includa. Non esegue operazioni
sull'hosting; le eventuali automazioni del repository vanno verificate dal gruppo.
`websmith update` resta distinto dalla sincronizzazione del lavoro sul sito.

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

## Ispezione e validazione

Nelle righe con `SITO` obbligatorio usare il percorso assoluto della cartella del
sito. È una differenza ancora presente nella sintassi dei comandi: non omettere
quel parametro e non sostituirlo con `--site-root` da solo.

| Comando | Scopo | Esempio |
| --- | --- | --- |
| `inspect [SITO]` | Esamina la struttura senza scrivere output. | `websmith inspect` |
| `validate-site [SITO]` | Controlla manifest e risorse dichiarate. | `websmith validate-site` |
| `validate-frontmatter [SITO]` | Controlla il front matter YAML. | `websmith validate-frontmatter` |
| `validate-pages [SITO] [--lang LINGUA]` | Valida le pagine; per impostazione predefinita tutte le lingue. | `websmith validate-pages` |
| `validate-page SITO LINGUA PAGINA` | Valida una pagina. | `websmith validate-page /percorso/del/sito it pages/home` |
| `resolve-page SITO OUTPUT` | Risale dall'HTML al Markdown canonico. | `websmith resolve-page /percorso/del/sito /percorso/del/sito/web/it/index.html` |
| `parse-component SITO FILE COMPONENTE` | Analizza i blocchi di un componente. | `websmith parse-component /percorso/del/sito /percorso/del/sito/contents/it/pages/home.md note` |
| `sync-translations PAGE_ID [--site SITO]` | Controlla struttura e tracciabilità delle traduzioni; non traduce e non sincronizza Git. | `websmith sync-translations home` |

Gli esempi `it`, `home` e `note` si riferiscono al sito iniziale; sostituirli con
valori esistenti nel proprio sito. In `resolve-page` e `parse-component` i percorsi
relativi dei file sono riferiti alla cartella di esecuzione: preferire gli assoluti.

## Generazione

Questi comandi possono scrivere HTML, CSS e asset. La generazione controlla i
sorgenti e si ferma in caso di violazioni del contratto.

| Comando | Scopo | Esempio |
| --- | --- | --- |
| `render-page PAGE_ID [--site SITO] [--lang LINGUA] [--all-langs]` | Genera la pagina; senza lingua usa quella canonica. | `websmith render-page home --all-langs` |
| `render-root-index [--site SITO]` | Genera l'ingresso alle lingue secondo il manifest. | `websmith render-root-index` |
| `validate-family FAMILY_ID [--site SITO] [--no-render]` | Controlla una famiglia multilingue individuata dal prefisso degli ID e ne rigenera le pagine. Con `--no-render` controlla i sorgenti e l'HTML esistente senza rigenerare. | `websmith validate-family prodotto --no-render` |

Scegliere `--lang` oppure `--all-langs`. Le traduzioni devono essere già scritte
nei sorgenti: `--all-langs` genera quelle esistenti senza tradurre.

### Flusso tipico

1. Modificare il Markdown canonico e aggiornare le traduzioni esistenti.
2. Validare manifest, front matter, pagine e allineamento delle traduzioni.
3. Generare le pagine e le lingue interessate e verificare HTML, link e asset.

Per il sito minimo:

```bash
websmith validate-site
websmith validate-frontmatter
websmith validate-pages
websmith sync-translations home
websmith render-page home --all-langs
websmith render-root-index
```

Aprire `web/index.html` nel browser. Modifiche durature nei sorgenti, non soltanto
nell'HTML generato. Le note alla redazione non devono entrare nel contenuto pubblicabile.
La pubblicazione remota è un passaggio separato, configurato per il singolo sito.

## Bozze Markdown dalla posta

Nella prova corrente il prompt «c’è posta per me?» esegue lo script dalla
copia di sviluppo di Websmith:

```bash
.venv/bin/python scripts/check-mail.py --all-messages
```

Legge tutti i messaggi di INBOX di `trtalks@techreloaded.it`, senza filtri `site.id`,
e restituisce JSON con mittente, oggetto, data e allegati di ogni tipo in
`attachments`. Le credenziali sono nel file locale `docs/trtalks@techreloaded.it`.
Non consulta Gmail personale e non modifica le email. `--headers-only` non
esamina gli allegati. Il filtro per sito è previsto per una fase successiva.

La CLI qui sotto conserva il filtro per sito ed è distinta dalla prova corrente.

Dalla cartella del sito configurare il profilo condiviso:

```bash
websmith inbox configure --profile shared
websmith inbox fetch --dry-run
websmith inbox fetch
```

Tutti i siti e profili usano la stessa casella; cambia solo il `site.id`.
`shared` è il profilo comune e `techreloaded` è un alias dello stesso account.
Le nuove configurazioni usano questi parametri anche senza `--profile`.

Il profilo imposta server `mail.techreloaded.it`, porta TLS 993, username e
destinatario `trtalks@techreloaded.it`, conservando il `site.id` corrente.
Il comando filtra sul server per tag del sito e destinatario in To o Cc;
ricontrolla entrambi nelle intestazioni prima di leggere i corpi e sul messaggio
completo prima di salvare gli allegati. Il filtro destinatario per questa casella
vale anche con configurazioni precedenti. Non cercare in altri account o siti.

`inbox configure` salva le impostazioni in `.websmith/inbox.json`.
Senza opzioni chiede i dati nel terminale. Per altre caselle si possono indicare
`--host`, `--username`, `--recipient`, `--port`, `--folder` e `--password-env`.
Il destinatario predefinito delle nuove configurazioni è lo username se è un
indirizzo email; la cartella predefinita è `INBOX`. I parametri espliciti prevalgono
sul profilo. Le configurazioni precedenti di altre caselle senza `recipient`
continuano a filtrare solo per sito.

La password non viene salvata: `fetch` la chiede senza mostrarla oppure legge
`WEBSMITH_MAIL_PASSWORD` (o la variabile scelta). Per l'uso da agente rendere
la variabile disponibile al processo che esegue il comando; non scrivere la
password nei file del progetto o negli argomenti del comando. Alcuni provider
richiedono una password per applicazioni; OAuth non è incluso. SMTP non è usato.

Gli agenti devono inviare allegati `.md`/`.markdown` con un solo tag nell'oggetto:
`[websmith:IDENTIFICATIVO]`, dove IDENTIFICATIVO è `site.id` in `websmith.yaml`.
Esempio: `[websmith:techreloaded] Bozza pagina chi siamo`. Usare `site.id` diversi
per siti diversi. Email senza tag, di altri siti o con più tag vengono escluse;
non basta che il nome del sito compaia nel testo. Sono accettati anche corpi MIME
`text/markdown`, ma non normali corpi `text/plain`.

Il comando salva in `drafts/inbox/CASELLA/UIDVALIDITY-UID/` i Markdown in UTF-8 e
un `message.json` con la provenienza. Conservando questa cartella, le esecuzioni
successive saltano le email già scaricate senza sovrascrivere modifiche locali.
Il download di ciascuna email è atomico. Il server è letto in sola lettura:
nessuna cancellazione, spostamento o modifica dello stato letto/non letto.
Le bozze richiedono revisione prima di entrare nei sorgenti del sito.

`fetch --dry-run` controlla solo oggetti e destinatari, senza scaricare allegati o scrivere.
`--limit` (50) limita messaggi salvati, con errore o elencati in dry-run; i messaggi
ignorati e già presenti non lo consumano. `--max-message-bytes` (10000000) limita
la dimensione della singola email e `--timeout` (30) imposta il timeout in secondi.
Usare `websmith --site-root /percorso/del/sito inbox fetch` per un sito esplicito.
Codici di uscita: 0 completato, 1 errori su singole email, 2 errore di
configurazione, connessione o file. Il comando non genera né pubblica pagine.

## Importazione HTTP

```bash
websmith import https://www.esempio.it
websmith import https://www.esempio.it --output imports/seconda-prova
```

Acquisisce HTML pubblico e risorse sotto `imports/NOME-DOMINIO/`, con `originals/`,
`preview/`, `REPORT.md` e `report.json`. Leggere il rapporto prima della conversione.
Rispetta robots.txt e non esegue JavaScript. Non converte in Markdown e non modifica
i sorgenti del sito. Una destinazione esistente viene rifiutata.

Opzioni: `--output`, `--max-pages`, `--max-depth`, `--max-assets`,
`--max-file-bytes`, `--max-total-bytes`, `--timeout`, `--delay`.
Un sito Websmith già disponibile si copia come progetto e si valida: non esiste
un comando `import folder`. Per un progetto nuovo eseguire `init` prima dell'import.

## Acquisizione browser manuale

```bash
websmith import https://www.esempio.it --browser
```

Apre Chrome in una sessione dedicata. Controllare e scorrere la pagina, poi tornare
al terminale e premere Invio per salvarla. Indicare il prossimo URL dello stesso
sito oppure Invio per terminare. `--single-page` salva soltanto la prima pagina.

La copia è in `imports/NOME-DOMINIO-browser/`, con `originals/`, `rendered/`,
`screenshots/`, `preview/`, `REPORT.md` e `report.json`. Salva le risorse caricate
dal browser senza download supplementari delle risorse bloccate. Non esporta il
profilo e non risolve automaticamente verifiche anti-bot. Per una nuova sessione
scegliere un nuovo `--output`. La conversione resta un lavoro successivo dell'agente.

Richiede un terminale interattivo e un browser installato. Per usare Chromium:

```bash
websmith browser-install
websmith import https://www.esempio.it --browser --browser-channel chromium
```

`websmith browser-install --check` verifica il driver incluso senza installare
Chromium. È disponibile anche `--browser-channel msedge` se Edge è installato.

## Compatibilità con la struttura storica

Il programma conserva selettori di sito per la struttura `websites/<nome>/` e
scorciatoie specifiche TechReloaded. Non sono il modello richiesto ai nuovi siti.
I nomi di sito e `--site NOME` risolvono la struttura storica, non una cartella
locale arbitraria. Non combinare un nome storico con un `--site-root` diverso.
L'assenza di un selettore nei comandi generici non sceglie automaticamente
TechReloaded: occorre un sito locale individuabile o una selezione esplicita.

Dalla radice di un progetto con struttura storica, per esempio:

```bash
websmith validate-site techreloaded
websmith render-page archetipo --site techreloaded --all-langs
```

Le seguenti scorciatoie restano specifiche TechReloaded e possono scrivere output.
Accettano `--lang`, con valore storico predefinito `ita`:

| Comando | Scopo |
| --- | --- |
| `render-index` | Homepage TechReloaded. |
| `render-archetipo` | Pagina Archetipo. |
| `render-archetipo-beta` | Pagina beta Archetipo. |
| `render-documentazione` | Documentazione Archetipo. |
| `render-team` | Indice del team. |
| `render-team-pages [--slug SLUG]` | Schede delle persone, eventualmente una sola. |

Usarle soltanto se i sorgenti e i contratti del sito le supportano. Per i siti
indipendenti usare i comandi generici e gli identificativi del proprio manifest.

Per lo sviluppo nel repository, `python3 scripts/websmith.py` resta un lanciatore
di compatibilità: richiede il pacchetto installato nell'ambiente Python scelto.
Non è un requisito per chi usa l'eseguibile autonomo `websmith`.

<!-- websmith:cli-reference:start -->

## Riferimento completo della CLI

Generato da `build_parser()` con `scripts/generate-cli-reference.py`; non modificare le tabelle a mano.

Sintassi: `websmith [OPZIONI-GLOBALI] COMANDO [AZIONE] [ARGOMENTI] [OPZIONI]`.
Le parentesi quadre indicano elementi facoltativi. Ogni comando e azione accetta `-h` o `--help`.
Le opzioni globali precedono il comando; quelle di `collaboration` precedono la sua azione.

SITE o `--site` seleziona un nome storico sotto `websites/` oppure un percorso assoluto.
Per un percorso locale arbitrario usare preferibilmente `--site-root` prima del comando.
Nei comandi che richiedono SITE come argomento, indicare il percorso assoluto del sito.

| Comando | Scopo |
| --- | --- |
| [`websmith inbox`](#websmith-inbox) | Configura la casella e scarica le bozze Markdown del sito corrente |
| [`websmith inbox configure`](#websmith-inbox-configure) | Imposta server IMAP TLS e username per questo sito, senza salvare la password |
| [`websmith inbox fetch`](#websmith-inbox-fetch) | Scarica gli allegati .md/.markdown o corpi text/markdown contrassegnati per il sito |
| [`websmith collaboration`](#websmith-collaboration) | Sceglie siti condivisi, riceve aggiornamenti e condivide il lavoro con il team |
| [`websmith collaboration configure`](#websmith-collaboration-configure) | Configura il catalogo e la tua identità una volta per computer |
| [`websmith collaboration list`](#websmith-collaboration-list) | Mostra i siti nel catalogo condiviso; avvia l’accesso guidato se necessario |
| [`websmith collaboration get`](#websmith-collaboration-get) | Scarica il sito o riceve gli aggiornamenti nella cartella corrente, conservando il lavoro locale |
| [`websmith collaboration register`](#websmith-collaboration-register) | Registra manualmente il sito collegato; put lo aggiunge automaticamente |
| [`websmith collaboration status`](#websmith-collaboration-status) | Mostra il lavoro locale e gli aggiornamenti degli altri |
| [`websmith collaboration put`](#websmith-collaboration-put) | Collega e registra il sito se necessario, condivide lavoro e output e integra gli aggiornamenti compatibili |
| [`websmith collaboration resolve`](#websmith-collaboration-resolve) | Registra una scelta per un file modificato da più persone |
| [`websmith import`](#websmith-import) | Acquisisce un sito pubblico senza modificare i sorgenti Websmith |
| [`websmith browser-install`](#websmith-browser-install) | Installa Chromium per l’acquisizione browser (facoltativo se Chrome è presente) |
| [`websmith init`](#websmith-init) | Inizializza Websmith nella cartella corrente senza sovrascrivere file |
| [`websmith update`](#websmith-update) | Aggiorna Websmith da GitHub e le regole del sito, conservando i file locali |
| [`websmith uninstall`](#websmith-uninstall) | Disinstalla l’eseguibile e il PATH gestito da Websmith, conservando i siti |
| [`websmith inspect`](#websmith-inspect) | Esamina la struttura del sito senza scrivere file |
| [`websmith validate-site`](#websmith-validate-site) | Controlla il manifest websmith.yaml e le risorse locali dichiarate |
| [`websmith validate-frontmatter`](#websmith-validate-frontmatter) | Controlla il front matter YAML delle pagine Markdown |
| [`websmith validate-page`](#websmith-validate-page) | Controlla una singola pagina Markdown prima della generazione |
| [`websmith validate-pages`](#websmith-validate-pages) | Controlla tutte le pagine Markdown prima della generazione |
| [`websmith validate-family`](#websmith-validate-family) | Controlla e rigenera una famiglia di pagine multilingue per prefisso dell'ID |
| [`websmith resolve-page`](#websmith-resolve-page) | Risale da un HTML generato al Markdown canonico |
| [`websmith sync-translations`](#websmith-sync-translations) | Controlla le traduzioni configurate di una pagina |
| [`websmith parse-component`](#websmith-parse-component) | Analizza un blocco componente senza generare HTML |
| [`websmith render-root-index`](#websmith-render-root-index) | Genera la pagina di ingresso che rimanda alle lingue |
| [`websmith render-index`](#websmith-render-index) | (storico TechReloaded) Genera la homepage in web/ita/index.html |
| [`websmith render-page`](#websmith-render-page) | Genera una pagina dal suo ID canonico nel percorso configurato |
| [`websmith render-archetipo`](#websmith-render-archetipo) | (storico TechReloaded) Genera la pagina Archetipo |
| [`websmith render-archetipo-beta`](#websmith-render-archetipo-beta) | (storico TechReloaded) Genera la pagina beta di Archetipo |
| [`websmith render-documentazione`](#websmith-render-documentazione) | (storico TechReloaded) Genera la documentazione di Archetipo |
| [`websmith render-team`](#websmith-render-team) | (storico TechReloaded) Genera l'indice del team |
| [`websmith render-team-pages`](#websmith-render-team-pages) | (storico TechReloaded) Genera le schede delle persone del team |
| [`websmith HELP`](#websmith-help) | Panoramica: cosa puoi fare, prompt per l'agente e comandi (HELP guida per la guida completa) |

### Opzioni globali

```text
websmith [-h] [--site-root SITE_ROOT] [--version] {inbox,collaboration,collab,import,browser-install,init,update,uninstall,inspect,validate-site,validate-frontmatter,validate-page,validate-pages,validate-family,resolve-page,sync-translations,parse-component,render-root-index,render-index,render-page,render-archetipo,render-archetipo-beta,render-documentazione,render-team,render-team-pages,HELP,help} ...
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--site-root` | No | Cartella corrente per init/get/import; altrimenti ricerca del sito locale | Radice locale del sito; indicarla prima del comando |
| `--version` | No | — | Mostra la versione del programma ed esce |


### websmith inbox

Configura la casella e scarica le bozze Markdown del sito corrente.

```text
websmith inbox [-h] {configure,fetch} ...
```


### websmith inbox configure

Imposta server IMAP TLS e username per questo sito, senza salvare la password.

```text
websmith inbox configure [-h] [--profile {shared,techreloaded}] [--host HOST] [--port PORT] [--username USERNAME] [--recipient RECIPIENT] [--folder FOLDER] [--password-env PASSWORD_ENV]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--profile` | No | Configurazione precedente o casella condivisa | Parametri precompilati della casella; site.id resta quello del sito corrente. Valori: `shared`, `techreloaded`. |
| `--host` | No | Profilo o configurazione precedente; al primo uso `mail.techreloaded.it` | Server IMAP TLS, senza schema URL |
| `--port` | No | Profilo o configurazione precedente; al primo uso `993` | Porta TLS; predefinita 993 |
| `--username` | No | Profilo o configurazione precedente; al primo uso `trtalks@techreloaded.it` | Username della casella |
| `--recipient` | No | Profilo o configurazione precedente; altrimenti username se è un indirizzo email | Destinatario esatto in To o Cc; predefinito lo username se è un indirizzo email |
| `--folder` | No | Profilo o configurazione precedente; al primo uso `INBOX` | Cartella IMAP; predefinita INBOX |
| `--password-env` | No | Profilo o configurazione precedente; al primo uso `WEBSMITH_MAIL_PASSWORD` | Variabile da cui leggere la password; predefinita WEBSMITH_MAIL_PASSWORD |

Salva `.websmith/inbox.json`, senza password. I valori espliciti prevalgono su profilo, configurazione precedente e valori iniziali. Nel terminale interattivo permette di confermarli o cambiarli. Il profilo `techreloaded` è un alias di `shared`.


### websmith inbox fetch

Scarica gli allegati .md/.markdown o corpi text/markdown contrassegnati per il sito.

```text
websmith inbox fetch [-h] [--limit LIMIT] [--max-message-bytes MAX_MESSAGE_BYTES] [--timeout TIMEOUT] [--dry-run]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--limit` | No | `50` | Massimo messaggi salvati, segnalati con errore o elencati in dry-run; predefinito 50 |
| `--max-message-bytes` | No | `10000000` | Dimensione massima di una email; predefinita 10 MB |
| `--timeout` | No | `30` | Timeout connessione in secondi; predefinito 30 |
| `--dry-run` | No | Disattivato | Controlla oggetti e destinatari dei messaggi nuovi, senza scaricare allegati o scrivere file |

Filtra per sito e destinatario; non equivale alla prova «c’è posta per me?» che legge tutta INBOX tramite lo script dedicato. Non segna messaggi come letti né li sposta o elimina. Salva bozze in `drafts/inbox/IMPRONTA/UIDVALIDITY-UID/`, separate per casella e sito. `--dry-run` legge solo intestazioni, senza scaricare allegati. La password viene dalla variabile configurata o da una richiesta protetta nel terminale.


### websmith collaboration

Sceglie siti condivisi, riceve aggiornamenti e condivide il lavoro con il team.

```text
websmith collaboration [-h] [--config CONFIG] [--team-config TEAM_CONFIG] {configure,list,get,register,status,put,resolve} ...
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--config` | No | `$XDG_CONFIG_HOME/websmith/collaboration.json` o `~/.config/websmith/collaboration.json` | Configurazione personale alternativa (prima dell’azione) |
| `--team-config` | No | `WEBSMITH_TEAM_CONFIG`, poi profilo distribuito; prevale la configurazione personale | Profilo del gruppo per il primo accesso; la configurazione personale esistente prevale |

Alias: `collab`. Le opzioni di questo gruppo vanno prima dell’azione, per esempio `websmith collaboration --config FILE get SITO`.


### websmith collaboration configure

Configura il catalogo e la tua identità una volta per computer.

```text
websmith collaboration configure [-h] --catalog CATALOG [--branch BRANCH] --name NAME --email EMAIL
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--catalog`, `--repository` | Sì | — | Indirizzo Git del repository comune websmith-sites |
| `--branch` | No | `main` | Ramo Git comune al catalogo e ai siti |
| `--name` | Sì | — | Il tuo nome |
| `--email` | Sì | — | La tua email |

Verifica l’accesso prima di salvare la configurazione personale. Nome ed email attribuiscono i commit e non sono credenziali. Il profilo distribuito permette già `list` e il primo `get` o `put` senza questa configurazione esplicita.


### websmith collaboration list

Mostra i siti nel catalogo condiviso; avvia l’accesso guidato se necessario.

```text
websmith collaboration list [-h] [--no-login]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--no-login` | No | Disattivato | Non aprire il browser né preparare GitHub CLI |


### websmith collaboration get

Scarica il sito o riceve gli aggiornamenti nella cartella corrente, conservando il lavoro locale.

```text
websmith collaboration get [-h] [--dry-run] [--agent {codex,claude,none}] [--offline] [--name NAME] [--email EMAIL] [--no-login] [site_id]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `SITE_ID` | No | Sito collegato; al primo uso scelta dal catalogo | Identificativo o dominio; se omesso usa il collegamento locale o propone il catalogo |
| `--dry-run` | No | Disattivato | Mostra le differenze senza modificare file di lavoro, collegamento o scelte salvate |
| `--agent` | No | `codex` | Agente da predisporre al primo download. Valori: `codex`, `claude`, `none`. |
| `--offline` | No | Disattivato | Al primo download usa le istruzioni già disponibili; il sito richiede comunque Git |
| `--name` | No | Identità personale o Git; richiesta se manca | Nome con cui firmare le modifiche; chiesto una sola volta se mancante |
| `--email` | No | Identità personale o Git; richiesta se manca | Email con cui firmare le modifiche; chiesta una sola volta se mancante |
| `--no-login` | No | Disattivato | Non aprire il browser né preparare GitHub CLI |

Usa direttamente la cartella corrente (o `--site-root` esplicito), anche se contiene file, senza chiedere una destinazione o creare una sottocartella. Senza SITO aggiorna il collegamento esistente oppure mostra il catalogo. Senza terminale interattivo occorre ripetere con l’identificativo scelto. Rifiuta un sito diverso da quello collegato. Conserva le sovrapposizioni per `resolve`, poi `get`, anche prima che il manifest sia installato. `--agent`, `--offline`, `--name` e `--email` servono alla preparazione iniziale; `--offline` non elimina il download Git. `--dry-run` non salva il collegamento o le scelte. Riceve anche `web/` e consente bozze senza frontmatter.


### websmith collaboration register

Registra manualmente il sito collegato; put lo aggiunge automaticamente.

```text
websmith collaboration register [-h]
```

Registrazione manuale del sito già collegato e condiviso; put lo aggiunge automaticamente al catalogo se manca. Prepara l’accesso GitHub nella copia Git temporanea, riusando l’account autenticato o avviando il login. Conserva le voci esistenti e segnala configurazioni diverse per lo stesso ID.


### websmith collaboration status

Mostra il lavoro locale e gli aggiornamenti degli altri.

```text
websmith collaboration status [-h]
```

Confronta le versioni senza applicare aggiornamenti o inviare lavoro. Può aggiornare la cache Git interna.


### websmith collaboration put

Collega e registra il sito se necessario, condivide lavoro e output e integra gli aggiornamenti compatibili.

```text
websmith collaboration put [-h] [--dry-run] [--message MESSAGE] [--name NAME] [--email EMAIL] [--no-login]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--dry-run` | No | Disattivato | Mostra le differenze senza cambiare sorgenti, salvare un nuovo collegamento o inviare modifiche; può aggiornare la cache Git interna |
| `--message` | No | `Modifiche al sito IDENTIFICATIVO` | Breve descrizione delle modifiche |
| `--name` | No | Identità personale o Git; richiesta al primo collegamento | Nome dell’autore per il primo collegamento; riutilizzato se già configurato |
| `--email` | No | Identità personale o Git; richiesta al primo collegamento | Email dell’autore per il primo collegamento; riutilizzata se già configurata |
| `--no-login` | No | Disattivato | Non aprire il browser né preparare GitHub CLI |

Al primo invio prepara accesso GitHub, identità e collegamento usando la configurazione personale o il profilo del gruppo. `--name` e `--email` servono al primo collegamento; `--no-login` evita il login guidato. Conserva repository e autore dei collegamenti esistenti. Aggiunge automaticamente il sito al catalogo se manca, nello stesso commit e invio dei file, anche senza modifiche ai contenuti. Conserva le voci esistenti e segnala configurazioni diverse per lo stesso ID prima dell’invio. `--dry-run` mostra anche la registrazione prevista senza salvare un nuovo collegamento, identità, risoluzioni o catalogo. Conflitti e invii falliti conservano il collegamento per risolvere o riprovare e non registrano il sito remoto. `register` resta per interventi manuali. Invia sorgenti e output già presente nel percorso del manifest (normalmente `web/`), integrando gli aggiornamenti compatibili. Non rigenera HTML e non impone validazione editoriale o frontmatter. I conflitti conservano le copie; completare il primo `get` prima di inviare.


### websmith collaboration resolve

Registra una scelta per un file modificato da più persone.

```text
websmith collaboration resolve [-h] --use {local,shared} path
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `PATH` | Sì | — | Percorso del file rispetto alla radice del sito |
| `--use` | Sì | — | Versione locale o condivisa; prima confrontare entrambe. Valori: `local`, `shared`. |

Registra la scelta sull’intero file: local conserva la versione locale, shared quella condivisa, inclusa un’eventuale eliminazione. Per combinare le versioni, comporre prima il file locale e poi scegliere local. Applicare la decisione con get o, dopo il primo download, con put. Se una delle tre versioni cambia, occorre confrontare nuovamente il file. Le copie di confronto sono in .websmith/collaboration/conflicts/; quelle di recupero in .websmith/collaboration/backups/.


### websmith import

Acquisisce un sito pubblico senza modificare i sorgenti Websmith.

```text
websmith import [-h] [--output OUTPUT] [--max-pages MAX_PAGES] [--max-depth MAX_DEPTH] [--max-assets MAX_ASSETS] [--max-file-bytes MAX_FILE_BYTES] [--max-total-bytes MAX_TOTAL_BYTES] [--timeout TIMEOUT] [--delay DELAY] [--browser] [--browser-headless] [--single-page] [--browser-channel {chrome,chromium,msedge}] url
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `URL` | Sì | — | URL http/https iniziale |
| `--output` | No | `imports/NOME-DOMINIO/`; con `--browser`: `imports/NOME-DOMINIO-browser/` | Destinazione relativa nuova; predefinita imports/NOME-DOMINIO |
| `--max-pages` | No | `30` | Numero massimo di pagine; maggiore di zero |
| `--max-depth` | No | `3` | Profondità massima dei collegamenti HTTP; zero acquisisce solo la pagina iniziale |
| `--max-assets` | No | `200` | Numero massimo di risorse; maggiore di zero |
| `--max-file-bytes` | No | `10000000` | Dimensione massima per file in byte; maggiore di zero |
| `--max-total-bytes` | No | `100000000` | Dimensione totale massima in byte; maggiore di zero |
| `--timeout` | No | `15` | Timeout delle richieste in secondi; maggiore di zero |
| `--delay` | No | `0.25` | Intervallo minimo fra richieste in secondi |
| `--browser` | No | Disattivato | Salva pagine confermate in una finestra del browser |
| `--browser-headless` | No | Disattivato | Avvia senza finestra, per prove tecniche; non risolve le verifiche del sito |
| `--single-page` | No | Disattivato | Con --browser termina dopo la prima pagina |
| `--browser-channel` | No | `chrome` | Browser da usare con --browser. Valori: `chrome`, `chromium`, `msedge`. |

La radice è la cartella corrente o `--site-root`; `--output` deve essere relativo, interno e nuovo. HTTP rispetta robots.txt e non esegue JavaScript. Con `--browser` servono un terminale interattivo e conferme delle pagine: `--single-page` e `--browser-headless` richiedono questa modalità. `--max-depth` e `--delay` regolano la scansione HTTP, non la selezione manuale nel browser. Chrome è il canale predefinito; per Chromium eseguire prima `browser-install`. Salva copie e rapporto senza convertire in Markdown né pubblicare.


### websmith browser-install

Installa Chromium per l’acquisizione browser (facoltativo se Chrome è presente).

```text
websmith browser-install [-h] [--check]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--check` | No | Disattivato | Verifica il driver incluso senza scaricare Chromium |

Installa soltanto il Chromium usato dall’acquisizione browser. `--check` verifica il driver incluso senza scaricare Chromium. Non serve se si usa Chrome o Edge già installato.


### websmith init

Inizializza Websmith nella cartella corrente senza sovrascrivere file.

```text
websmith init [-h] [--yes] [--name NAME] [--id ID] [--url URL] [--language {it,en}] [--agent {codex,claude,none}] [--offline]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--yes` | No | Disattivato | Usa i valori predefiniti senza domande |
| `--name` | No | Nome della cartella | Nome del sito |
| `--id` | No | Derivato dal nome, in minuscolo con trattini | Identificativo del sito |
| `--url` | No | `http://www.nomesito.it` | URL del sito; predefinito http://www.nomesito.it |
| `--language` | No | `it` | Lingua iniziale; predefinita it. Valori: `it`, `en`. |
| `--agent` | No | `codex` proposto nel dialogo; `none` con `--yes` | Agente da configurare; proposto codex nel dialogo, none con --yes. Valori: `codex`, `claude`, `none`. |
| `--offline` | No | Disattivato | Usa la copia esterna delle istruzioni già scaricata, senza rete |

Richiede una cartella esistente, vuota oppure con un manifest valido. Nel terminale interattivo propone i valori; per l’uso senza dialogo indicare `--yes`. Preserva i file esistenti. Non modifica il PATH: su macOS/Linux viene configurato dall’installer eseguito con `curl`, poi occorre riaprire il terminale. Per scaricare un sito del catalogo usare invece `collaboration get`.


### websmith update

Aggiorna Websmith da GitHub e le regole del sito, conservando i file locali.

```text
websmith update [-h] [--dry-run] [--offline]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--dry-run` | No | Disattivato | Mostra gli aggiornamenti senza modificare file |
| `--offline` | No | Disattivato | Usa la copia esterna delle istruzioni già scaricata, senza rete |

Aggiorna programma e istruzioni; fuori da un sito aggiorna solo il programma. `--dry-run` non scrive nel sito o nella cache né sostituisce il binario. `--offline` esclude la rete e usa le istruzioni già disponibili. Le proposte da integrare possono restare aperte anche con uscita 0.


### websmith uninstall

Disinstalla l’eseguibile e il PATH gestito da Websmith, conservando i siti.

```text
websmith uninstall [-h] [--dry-run]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--dry-run` | No | Disattivato | Mostra eseguibile e modifiche al PATH senza rimuoverli |

Rimuove soltanto l’eseguibile autonomo in uso e la configurazione PATH riconosciuta come aggiunta da Websmith. Conserva siti, HTML, istruzioni locali, configurazione personale e cache. Se la cartella dell’eseguibile contiene altri file, conserva il PATH. Su Windows la rimozione è differita all’uscita del comando; se il file resta dopo un minuto, rimuoverlo manualmente. `--dry-run` mostra il piano senza rimuovere o modificare file e PATH. Non richiede una cartella sito. Per installazioni Python usare `python -m pip uninstall websmith-cli` nel relativo ambiente.


### websmith inspect

Esamina la struttura del sito senza scrivere file.

```text
websmith inspect [-h] [site]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `SITE` | No | Sito locale individuato o `--site-root` esplicito | Nome storico sotto websites/ oppure percorso assoluto del sito |


### websmith validate-site

Controlla il manifest websmith.yaml e le risorse locali dichiarate.

```text
websmith validate-site [-h] [site]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `SITE` | No | Sito locale individuato o `--site-root` esplicito | Nome storico sotto websites/ oppure percorso assoluto del sito |


### websmith validate-frontmatter

Controlla il front matter YAML delle pagine Markdown.

```text
websmith validate-frontmatter [-h] [site]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `SITE` | No | Sito locale individuato o `--site-root` esplicito | Nome storico sotto websites/ oppure percorso assoluto del sito |


### websmith validate-page

Controlla una singola pagina Markdown prima della generazione.

```text
websmith validate-page [-h] site lang page
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `SITE` | Sì | — | Nome storico sotto websites/ oppure percorso assoluto del sito |
| `LANG` | Sì | — | Lingua dichiarata nel manifest del sito |
| `PAGE` | Sì | — | Percorso sorgente, nome senza estensione, slug o percorso di output della pagina |

SITE è obbligatorio per questa sintassi: può essere il percorso assoluto del sito o un nome sotto `websites/`. PAGE può essere percorso sorgente, nome senza estensione, slug o percorso di output. La lingua deve essere dichiarata nel manifest.


### websmith validate-pages

Controlla tutte le pagine Markdown prima della generazione.

```text
websmith validate-pages [-h] [--lang LANG] [site]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `SITE` | No | Sito locale individuato o `--site-root` esplicito | Nome storico sotto websites/ oppure percorso assoluto del sito |
| `--lang` | No | `all` | Lingua dichiarata nel manifest, oppure all per tutte |


### websmith validate-family

Controlla e rigenera una famiglia di pagine multilingue per prefisso dell'ID.

```text
websmith validate-family [-h] [--site SITE] [--no-render] family_id
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `FAMILY_ID` | Sì | — | Prefisso degli ID canonici delle pagine della famiglia |
| `--site` | No | Sito locale individuato o `--site-root` esplicito | Selettore del sito. |
| `--no-render` | No | Disattivato | Valida i sorgenti e controlla l’HTML esistente senza rigenerarlo |

Può scrivere HTML: normalmente valida e rigenera tutte le pagine con il prefisso di ID scelto. Con `--no-render` controlla sorgenti e HTML esistente senza rigenerarlo.


### websmith resolve-page

Risale da un HTML generato al Markdown canonico.

```text
websmith resolve-page [-h] site output
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `SITE` | Sì | — | Nome storico sotto websites/ oppure percorso assoluto del sito |
| `OUTPUT` | Sì | — | Percorso dell’HTML generato; se relativo parte dalla cartella di esecuzione |

SITE è un percorso assoluto del sito o un nome sotto `websites/`. OUTPUT è il percorso dell’HTML; se relativo parte dalla cartella di esecuzione, non dalla radice indicata con `--site-root`. Preferire un percorso assoluto.


### websmith sync-translations

Controlla le traduzioni configurate di una pagina.

```text
websmith sync-translations [-h] [--site SITE] page_id
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `PAGE_ID` | Sì | — | ID canonico della pagina nel frontmatter Markdown |
| `--site` | No | Sito locale individuato o `--site-root` esplicito | Selettore del sito. |

Controlla struttura e tracciabilità delle traduzioni: non traduce testi e non sincronizza Git.


### websmith parse-component

Analizza un blocco componente senza generare HTML.

```text
websmith parse-component [-h] site file component
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `SITE` | Sì | — | Nome storico sotto websites/ oppure percorso assoluto del sito |
| `FILE` | Sì | — | File Markdown interno al sito; se relativo parte dalla cartella di esecuzione |
| `COMPONENT` | Sì | — | Nome canonico del componente nel catalogo del sito |

SITE è un percorso assoluto del sito o un nome sotto `websites/`. FILE deve essere interno al sito; i percorsi relativi partono dalla cartella di esecuzione. Preferire un percorso assoluto. Analizza senza generare HTML.


### websmith render-root-index

Genera la pagina di ingresso che rimanda alle lingue.

```text
websmith render-root-index [-h] [--site SITE]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--site` | No | Sito locale individuato o `--site-root` esplicito | Nome storico sotto websites/ o percorso assoluto; se omesso usa il sito locale |

Genera l’ingresso alle lingue secondo `root_redirect` nel manifest. Il selettore omesso usa il sito locale; non seleziona automaticamente TechReloaded.


### websmith render-index

(storico TechReloaded) Genera la homepage in web/ita/index.html.

```text
websmith render-index [-h] [--lang LANG]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--lang` | No | `ita` | Lingua della struttura storica TechReloaded |

Scorciatoia storica specifica di TechReloaded: richiede quella struttura e può scrivere output. Nei nuovi siti usare `render-page`.


### websmith render-page

Genera una pagina dal suo ID canonico nel percorso configurato.

```text
websmith render-page [-h] [--site SITE] [--lang LANG] [--all-langs] page_id
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `PAGE_ID` | Sì | — | ID canonico della pagina nel frontmatter Markdown |
| `--site` | No | Sito locale individuato o `--site-root` esplicito | Nome storico sotto websites/ o percorso assoluto; se omesso usa il sito locale |
| `--lang` | No | Lingua canonica del manifest | Lingua dichiarata nel manifest; se omessa usa la lingua canonica |
| `--all-langs` | No | Disattivato | Genera ogni lingua configurata con un sorgente Markdown corrispondente |

PAGE_ID è l’ID canonico del frontmatter. `--all-langs` seleziona tutte le lingue con un sorgente corrispondente; altrimenti si usa `--lang` o la lingua canonica. Valida prima di scrivere HTML e asset.


### websmith render-archetipo

(storico TechReloaded) Genera la pagina Archetipo.

```text
websmith render-archetipo [-h] [--lang LANG]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--lang` | No | `ita` | Lingua della struttura storica TechReloaded |

Scorciatoia storica specifica di TechReloaded: richiede quella struttura e può scrivere output. Nei nuovi siti usare `render-page`.


### websmith render-archetipo-beta

(storico TechReloaded) Genera la pagina beta di Archetipo.

```text
websmith render-archetipo-beta [-h] [--lang LANG]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--lang` | No | `ita` | Lingua della struttura storica TechReloaded |

Scorciatoia storica specifica di TechReloaded: richiede quella struttura e può scrivere output. Nei nuovi siti usare `render-page`.


### websmith render-documentazione

(storico TechReloaded) Genera la documentazione di Archetipo.

```text
websmith render-documentazione [-h] [--lang LANG]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--lang` | No | `ita` | Lingua della struttura storica TechReloaded |

Scorciatoia storica specifica di TechReloaded: richiede quella struttura e può scrivere output. Nei nuovi siti usare `render-page`.


### websmith render-team

(storico TechReloaded) Genera l'indice del team.

```text
websmith render-team [-h] [--lang LANG]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--lang` | No | `ita` | Lingua della struttura storica TechReloaded |

Scorciatoia storica specifica di TechReloaded: richiede quella struttura e può scrivere output. Nei nuovi siti usare `render-page`.


### websmith render-team-pages

(storico TechReloaded) Genera le schede delle persone del team.

```text
websmith render-team-pages [-h] [--lang LANG] [--slug SLUG]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `--lang` | No | `ita` | Lingua della struttura storica TechReloaded |
| `--slug` | No | Non impostato | Genera solo la scheda della persona con questo slug |

Scorciatoia storica specifica di TechReloaded: richiede quella struttura e può scrivere output. Nei nuovi siti usare `render-page`.


### websmith HELP

Panoramica: cosa puoi fare, prompt per l'agente e comandi (HELP guida per la guida completa).

```text
websmith HELP [-h] [{HELP,browser-install,collab,collaboration,guida,help,import,inbox,init,inspect,parse-component,render-archetipo,render-archetipo-beta,render-documentazione,render-index,render-page,render-root-index,render-team,render-team-pages,resolve-page,sync-translations,uninstall,update,validate-family,validate-frontmatter,validate-page,validate-pages,validate-site}]
```

| Parametro | Obbligatorio | Valore predefinito | Significato e valori ammessi |
| --- | --- | --- | --- |
| `TOPIC` | No | Panoramica dei comandi e prompt per l’agente | Comando di cui mostrare tutte le opzioni, oppure guida per la guida completa. Valori: `HELP`, `browser-install`, `collab`, `collaboration`, `guida`, `help`, `import`, `inbox`, `init`, `inspect`, `parse-component`, `render-archetipo`, `render-archetipo-beta`, `render-documentazione`, `render-index`, `render-page`, `render-root-index`, `render-team`, `render-team-pages`, `resolve-page`, `sync-translations`, `uninstall`, `update`, `validate-family`, `validate-frontmatter`, `validate-page`, `validate-pages`, `validate-site`. |

Alias: `help`. `HELP guida` mostra la guida completa; `HELP COMANDO` mostra l’aiuto del comando. Per un’azione annidata usare direttamente, per esempio, `websmith collaboration get --help`.

<!-- websmith:cli-reference:end -->
