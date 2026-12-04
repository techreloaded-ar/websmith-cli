# Comandi e parametri di Websmith

Questo riferimento descrive il codice del checkout corrente. I cambiamenti alla CLI
richiedono una release del programma: aggiornare le sole istruzioni non cambia
i comandi di un eseguibile già installato. Verificare con `websmith --version` e `websmith --help`.

Per partire: [installazione e primo utilizzo](INSTALLAZIONE.md).
Per lavorare in gruppo: [collaborazione](COLLABORAZIONE.md).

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
