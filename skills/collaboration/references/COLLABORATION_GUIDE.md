# Collaborazione con copie locali

- [Preparazione del gruppo](#preparazione-del-gruppo)
- [Errori durante l'invio](#errori-durante-linvio)
- [Modifiche sovrapposte](#modifiche-sovrapposte)
- [Sorgenti condivise e dati personali](#sorgenti-condivise-e-dati-personali)
- [Condivisione e pubblicazione](#condivisione-e-pubblicazione)

## Preparazione del gruppo

`get`, `put` e `list` gestiscono il primo accesso. La
configurazione predefinita è distribuita nel file del programma
`resources/config/collaboration.json`: contiene versione, URL di `websmith-sites`
e ramo, senza identità personali o credenziali. Il profilo corrente usa
`https://github.com/techreloaded-ar/websmith-sites.git`, ramo `main`.
Una configurazione personale esistente prevale sempre. Per un altro gruppo
si può passare `collaboration --team-config PROFILO.json get miosito.it`,
oppure impostare `WEBSMITH_TEAM_CONFIG`; il formato è lo stesso del profilo base.

L'utente può chiedere all'agente «Voglio lavorare su miosito.it». `get` tenta
l'accesso Git già disponibile. Se il catalogo HTTPS su github.com richiede
autenticazione, riusa GitHub CLI o ne prepara una copia locale con pacchetto e
checksum ufficiali, quindi apre il login nel browser. Il codice temporaneo e il
collegamento sono visibili anche nell'output dell'agente. L'utente completa
personalmente accesso e autorizzazione; il comando riprende la preparazione del
sito. Gli errori di rete e gli account senza permesso sul repository vengono
segnalati senza riavviare inutilmente l'autenticazione.

Git deve essere già disponibile. La preparazione di GitHub CLI non richiede
privilegi di amministrazione; la copia locale è nella cache personale di
Websmith. Le credenziali sono gestite da GitHub CLI. Il suo helper viene
configurato solo nei repository Git interni di Websmith, senza modificare
la configurazione Git globale, né aggiungere credenziali nei siti.
`--no-login` su `get`, `put` e `list` disabilita login e preparazione automatica di gh.

Il primo avvio di Websmith controlla Git e suggerisce di installarlo o
ripristinarlo se necessario, senza bloccare le funzioni locali o modificare il
sito. Se Git manca, i comandi di collaborazione ne segnalano l'assenza: seguire
questo messaggio prima di tentare il login GitHub. Un launcher Git non funzionante
non equivale a un nome di ramo non valido.

Nome ed email vengono riutilizzati dalla configurazione personale o da Git.
Se mancano, l’agente li raccoglie in chat e ripete `get` o il primo `put`
con `--name` e `--email`;
nel Terminale interattivo il comando può chiederli direttamente. Dopo l'apertura
riuscita sono conservati per gli utilizzi successivi. `list` non richiede questi
dati. I file locali esistenti vengono conservati e le sovrapposizioni richiedono
una scelta esplicita.

Per il primo accesso dal Terminale, quando necessario:

```bash
websmith collaboration list
websmith collaboration get miosito.it --name "Marta" --email marta@example.test
```

La configurazione esplicita descritta sotto resta disponibile per altri provider
e per i collegamenti preparati dal responsabile. Il login guidato riguarda
github.com via HTTPS; gli accessi SSH o ad altri server usano Git già configurato.

Un solo repository Git, `websmith-sites`, contiene il catalogo `sites.json` nella
radice e i sorgenti in `sites/<site.id>/`. L'identificativo è unico nel catalogo.
Ogni sito conserva il proprio manifest e i percorsi relativi; sul computer
l'utente lavora in una cartella separata contenente soltanto il sito scelto.
Gli invii modificano solo il suo sottoalbero e, se necessario, aggiungono la sua
voce al catalogo; conservano gli altri siti e le altre voci. `register` resta
disponibile per aggiornare manualmente il solo catalogo.

Il responsabile prepara il repository e i permessi sul servizio scelto.
Websmith non crea account, repository sul provider o credenziali. Git deve
essere disponibile e l'accesso deve essere configurato con gli strumenti e il
gestore di credenziali del sistema. I permessi si applicano al repository intero:
la selezione del sito non limita l'accesso ai dati degli altri siti. La cache
Git interna può contenere oggetti dell'intero repository.

Il catalogo è comune, non assegna permessi e non contiene URL di repository
separati per sito. Una voce identifica il sito con `id`, `name`, `url` e
`path: sites/IDENTIFICATIVO`. Il formato è `{"version": 1, "sites": [...]}`.
Un catalogo precedente con repository separati viene segnalato come incompatibile,
senza migrare o modificare implicitamente le copie esistenti.

La configurazione iniziale personale è:

```bash
websmith collaboration configure --repository URL-WEBSMITH-SITES --name "Marta" --email EMAIL
```

È salvata in `~/.config/websmith/collaboration.json`, oppure sotto
`XDG_CONFIG_HOME`. `collaboration --config PERCORSO` sceglie un file alternativo
per la singola esecuzione. Nome ed email attribuiscono le modifiche; non sono
credenziali di autenticazione.

Il repository può iniziare vuoto o con un README. Il responsabile collega il
sito locale al repository comune e ne condivide la prima versione:

```bash
websmith --site-root CARTELLA collaboration put --message "Prima versione condivisa"
```

Il primo `put` prepara anche il collegamento, usando la configurazione personale
o il profilo del gruppo. Se serve avvia il login GitHub e raccoglie nome ed email
(anche con `--name` e `--email`). Conserva sempre un collegamento già presente
e ne usa repository e identità. Il comando separato di collegamento è rimosso.
Da `0.1.0a18`, `put` aggiunge automaticamente il sito al catalogo se manca, nello
stesso commit e invio dei file. Non eseguire poi `register`. Se il sito era già
caricato senza registrazione, ripetere `put` anche senza modificare i contenuti.
Il catalogo è costruito dalla versione combinata del manifest e dalla versione
remota corrente; gli altri siti e i metadati del catalogo vengono conservati.
`put --dry-run` mostra anche la registrazione prevista senza salvare un nuovo
collegamento, identità, risoluzioni o catalogo. Un conflitto o un invio rifiutato
non applica nessuna registrazione al repository remoto.
Se il primo confronto produce conflitti, conserva il collegamento per usare
`resolve` e ripetere `put`; se l’invio fallisce, permette di riprovarlo.
Il collegamento automatico richiede il nuovo eseguibile: controllare che
`collaboration put --help` esponga `--name` e `--email`. Se mancano, aggiornare
il programma prima di usare questo flusso; aggiornare le sole istruzioni non basta.
`register` resta per interventi manuali su un sito già condiviso; prepara
l’accesso GitHub anche nel repository temporaneo usato per il catalogo, riusando
l’account autenticato o avviando il login. Sia `put` sia `register` conservano
una voce esistente uguale; una voce diversa con lo stesso identificativo viene
segnalata senza sostituirla o inviare i contenuti. Un catalogo esistente deve
contenere un JSON `{"version": 1, "sites": [...]}`. Ogni voce ha `id`, `name`,
`path: sites/IDENTIFICATIVO` e, facoltativamente, `url`.

## Lavoro quotidiano

```bash
websmith collaboration list
websmith collaboration get miosito
websmith collaboration status
websmith collaboration get
websmith collaboration put --message "Aggiornata la pagina contatti"
```

`get [SITO]` usa sempre la cartella corrente come radice del sito, senza chiedere
una destinazione né creare sottocartelle. Accetta l'identificativo o il dominio.
Senza argomento aggiorna il sito collegato; al primo utilizzo elenca il catalogo
per scegliere il sito. Senza terminale interattivo l'agente raccoglie la scelta
e ripete `get IDENTIFICATIVO`. Non scegliere un sito arbitrariamente.
Un sito diverso da quello già collegato viene rifiutato: usare un'altra cartella.

I file locali sono conservati. Al primo download, file diversi sullo stesso
percorso diventano conflitti: confrontare le copie, raccogliere la scelta e usare
`resolve`, poi `get`. Il collegamento permette di completare la risoluzione
anche senza manifest locale. I file estranei ai percorsi condivisi restano locali.
Il sito viene inizializzato per Codex; `--agent claude` o `--agent none` sceglie
un altro profilo. `--offline` riguarda solo le istruzioni già disponibili: la
copia del sito richiede comunque l'accesso Git. `get --dry-run` funziona anche
al primo download senza salvare il collegamento o le scelte.

`status` confronta il lavoro locale, l'ultima versione ricevuta e la versione
condivisa corrente. `get` riceve le modifiche compatibili conservando quelle
locali, senza inviarle. `put` integra gli aggiornamenti compatibili, controlla
la configurazione del sito e invia il lavoro. `put` e `get` consentono
di scambiare anche contenuti in lavorazione: non eseguono la validazione del
frontmatter o delle pagine. Per controllare i contenuti usare esplicitamente
`validate-frontmatter` e `validate-pages` nel flusso di composizione.
Gli invii concorrenti non vengono forzati: se il
repository cambia durante l'invio, occorre ripetere l'operazione.

`get --dry-run` e `put --dry-run` mostrano il risultato senza cambiare sorgenti,
scelte salvate o versione condivisa. Il confronto aggiorna la sola cache Git
interna. La verifica non garantisce che il repository resti invariato dopo il
controllo: ogni esecuzione ricontrolla la versione corrente.

## Errori durante l'invio

Da Websmith 0.1.0a14, in caso di `RPC failed; HTTP 400` durante un push HTTPS,
`put` e `register` ritentano automaticamente una sola volta lo stesso commit
con `http.postBuffer=268435456` (256 MiB). L'impostazione vale solo per quel
processo Git: non modificare la configurazione globale per risolvere questo caso.
Il buffer maggiore permette di evitare il trasferimento HTTP a blocchi per gli
invii entro quella dimensione; non risolve errori di accesso o regole del server.
Non viene allocato nei normali invii riusciti.

Attendere l'esito del nuovo tentativo prima di dichiarare riuscita la condivisione.
Se fallisce, riportare l'operazione, il codice e il dettaglio Git oscurato;
conservare sorgenti e stato locale, senza forzare l'invio o ripetere il login.
Una riga `Everything up-to-date` non prova la riuscita se Git termina con un
codice diverso da zero. Gli errori di accesso, i conflitti e gli altri rifiuti
del server non attivano questo tentativo aggiuntivo.

## Modifiche sovrapposte

`get` e `put` confrontano la versione dell’ultimo allineamento, i file locali e
la versione attuale su GitHub: non scelgono in base a chi ha salvato per ultimo.

| Situazione | Comportamento |
| --- | --- |
| File diversi modificati dai due autori | Integra automaticamente. |
| Parti separate dello stesso testo | Prova a unire automaticamente con Git. |
| Stesso passaggio modificato in modi incompatibili | Segnala un conflitto. |
| Immagine o altro file binario modificato da entrambi in modo diverso | Richiede una scelta sull’intero file. |
| File eliminato da un autore e modificato dall’altro | Richiede una scelta tra eliminazione e versione modificata. |

Se le modifiche si sovrappongono, l'operazione si ferma prima di modificare
i sorgenti o inviare contenuti. Le copie sono conservate sotto
`.websmith/collaboration/conflicts/`: `versions.json` indica il file originale;
`base`, `local` e `shared` contengono le versioni disponibili. L'assenza di una
versione è registrata come `null` e rappresenta un file assente o cancellato.

L'agente confronta le versioni e presenta il problema con i termini del contenuto,
per esempio «Giovanni ha cambiato l'indirizzo, tu hai riscritto lo stesso
paragrafo». Non scegliere arbitrariamente quale informazione eliminare.

Dopo la scelta esplicita dell'utente:

```bash
websmith collaboration resolve PERCORSO-FILE --use local
websmith collaboration get
```

`--use local` conserva l’intero file locale; `--use shared` sceglie invece
l’intero file condiviso, compresa l’eventuale eliminazione. Non è una scelta
limitata al paragrafo in conflitto. `resolve` registra soltanto la decisione:
ripetere `get` per applicarla localmente o `put` per applicarla e condividerla.
Per combinarle, modificare
prima il file locale con il contenuto concordato, poi registrare `--use local`.
La scelta vale solo per le impronte delle tre versioni confrontate: se una cambia,
Websmith richiede un nuovo confronto. Restano obbligatori i controlli sulla
configurazione del sito e sui percorsi consentiti alla condivisione.

Se il repository cambia tra confronto e invio, Git rifiuta il `put` rimasto
indietro senza forzare la sovrascrittura. Ripetere `put` per confrontare la nuova
versione; se emergono conflitti, risolverli come sopra. Prima di applicare gli
aggiornamenti locali Websmith conserva copie di recupero in
`.websmith/collaboration/backups/`. Non inserisce marcatori di conflitto nei
file di lavoro. Suggerire `get` prima di iniziare e `put` al termine di un blocco
di lavoro: non sono previsti blocchi remoti dei file o modifica in tempo reale.

## Sorgenti condivise e dati personali

Sono condivisi il manifest, i sorgenti dichiarati dal sito, template, componenti,
CSS, media, guide di composizione, `AGENTS.md`, `CLAUDE.md`, gli script specifici
del sito in `.websmith/scripts/` e le personalizzazioni in `local-skills/`.
È condivisa anche la cartella di output dichiarata in `paths.output` nel manifest,
normalmente `web/`, con HTML, CSS e asset generati. Nel repository comune si trova
in `sites/<site.id>/web/` e viene ricevuta anche con `get`.
Il manifest può essere in `.websmith/websmith.yaml` oppure nella radice nel
formato precedente. Gli altri metadati di `.websmith/` restano locali.
Le personalizzazioni in `local-skills/` esprimono le regole del sito condivise dal gruppo; non sono preferenze personali del computer.

Restano locali le bozze email non entrate nei sorgenti, la cache,
le credenziali, lo stato dell'installazione e della collaborazione. I percorsi
riservati, `.env*`, chiavi e materiale di recupero sono esclusi. Non inserire
segreti in Markdown o asset pubblicabili: l'esclusione per percorso non analizza
il contenuto dei file. I file del repository fuori dai sorgenti selezionati e tutti gli altri siti
sono conservati nel repository senza essere copiati nella cartella di lavoro o
modificati da Websmith. I percorsi del catalogo e dello stato locale devono
corrispondere esattamente a `sites/<site.id>`; non possono sovrapporre due siti.

Le skill distribuite vengono installate separatamente da Websmith. Il repository
Git interno è in `.websmith/collaboration/repository.git`: non modifica il ramo,
l'index o lo staging di un eventuale repository Git usato direttamente dal sito.
Prima di applicare aggiornamenti ai sorgenti vengono salvate copie di recupero
in `.websmith/collaboration/backups/`. Un blocco locale impedisce due operazioni
simultanee sulla stessa cartella; non cancellare il blocco mentre una è in corso.

## Condivisione e pubblicazione

`put` condivide i sorgenti e l'output già presente con i colleghi, senza rigenerare
le pagine. Per condividere HTML aggiornato, generarlo prima con composer.
Il comando non esegue operazioni sull'hosting.
Il responsabile deve verificare eventuali automazioni già collegate al repository:
un servizio esterno potrebbe pubblicare in risposta a un invio. Il repository di
collaborazione deve avere il comportamento concordato dal gruppo.

Questa prima versione supporta Git, non la sincronizzazione tramite Google Drive,
la modifica simultanea in tempo reale o blocchi remoti dei file. La generazione
dell'anteprima e la pubblicazione seguono i flussi del sito e la skill composer.
