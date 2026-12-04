# Lavorare sullo stesso sito con Websmith

Prima di iniziare: [installazione](INSTALLAZIONE.md). Riferimento generale:
[tutti i comandi e parametri](COMANDI.md).

Giovanni e Marta lavorano su copie locali indipendenti di `miosito.it`.
Websmith usa Git per scambiare i sorgenti e riconoscere le versioni, mentre
l'agente presenta le operazioni in linguaggio naturale.

## Il lavoro quotidiano di Marta

Dopo la configurazione iniziale Marta può chiedere:

| Richiesta | Risultato |
| --- | --- |
| «Quali siti sono disponibili?» | Elenco dei siti del catalogo del gruppo. |
| «Voglio lavorare su miosito.it» | Preparazione della copia locale nella cartella corrente. |
| «Ci sono aggiornamenti di Giovanni?» | Confronto con la versione condivisa, senza modificare i contenuti. |
| «Ricevi gli aggiornamenti» | Integrazione delle modifiche compatibili, conservando il lavoro locale. |
| «Condividi le mie modifiche» | Controllo della configurazione e dei conflitti, integrazione degli aggiornamenti compatibili e invio delle modifiche. |

L'agente usa la skill `collaboration`. Se entrambi cambiano lo stesso passaggio,
mostra le differenze e raccoglie una scelta: conserva le copie e non decide
arbitrariamente quali informazioni perdere. Si può continuare a lavorare offline;
per confrontare o condividere serve l'accesso al repository.

## Scaricare un sito o ricevere aggiornamenti

Dalla cartella locale in cui lavorare:

```bash
websmith collaboration list
websmith collaboration get techreloaded
websmith collaboration status
websmith collaboration get
```

`list` consulta il catalogo senza scaricare la cronologia del repository. Sui
server che supportano il download parziale, tra i contenuti dei file riceve solo
`sites.json`, evitando di trasferire i siti e le loro immagini. Se il server non
supporta questa funzione, Git riceve i file della sola versione corrente.

`get techreloaded` scarica direttamente nella cartella corrente e la collega al
sito. Non crea sottocartelle e non chiede una destinazione. `get` senza argomento
riceve gli aggiornamenti del sito già collegato; al primo utilizzo mostra il
catalogo e permette di scegliere per numero, identificativo o dominio. Se eseguito
da un agente senza terminale interattivo, elenca i siti e chiede di ripetere
`get IDENTIFICATIVO` con la scelta dell'utente.

Con GitHub e gli altri server che supportano il download parziale, Websmith
conserva la cronologia dei commit necessaria per confronti, conflitti e invii,
ma scarica in un unico gruppo i file mancanti del sito selezionato (inclusi
`web/` e media), non i contenuti degli altri siti né le loro versioni storiche.
Nei successivi `get` riutilizza gli oggetti disponibili nella cache interna.
Se il server non supporta il filtro Git, il fetch trasferisce anche i contenuti
degli altri siti come in precedenza.

Ogni fetch indica l’avanzamento Git quando disponibile, con percentuale, byte
ricevuti e velocità. Può durare fino a 600 secondi; viene interrotto se per
90 secondi Git non produce attività. In caso di errore o timeout i file di
lavoro sono conservati. L’accesso al repository è verificato prima del fetch.

La cartella può contenere file: quelli estranei al sito restano locali e le
sovrapposizioni con contenuti diversi fermano il trasferimento, conservando i
sorgenti e le copie per il confronto. Usare `resolve FILE --use local|shared` e
poi ripetere `get`. Anche una cartella senza manifest può completare questo
flusso. Il collegamento viene conservato per riprendere la risoluzione.
Un sito diverso da quello già collegato viene rifiutato: usare una cartella
separata. Non occorre eseguire `init` o `register` dopo il download.

`status` confronta le versioni senza modificare i contenuti; `get` riceve gli
aggiornamenti compatibili e conserva il lavoro locale. `websmith update`
aggiorna invece il programma e le istruzioni del sito.

## Azioni e opzioni di collaboration

Sintassi: `websmith collaboration [OPZIONI-COMUNI] AZIONE [OPZIONI-AZIONE]`.
`collab` è un alias equivalente a `collaboration`.

| Azione | Scopo | Argomenti e opzioni |
| --- | --- | --- |
| `list` | Elenca i siti registrati nel catalogo. | `--no-login` |
| `get [SITO]` | Scarica o aggiorna il sito nella cartella corrente e lo collega. | `SITO` facoltativo: identificativo oppure dominio senza schema; `--dry-run`, `--agent codex\|claude\|none`, `--name NOME`, `--email EMAIL`, `--offline`, `--no-login` |
| `status` | Confronta lavoro locale e versione condivisa senza cambiare i sorgenti. | Nessuna opzione specifica. |
| `put` | Collega e registra il sito se necessario, integra gli aggiornamenti compatibili e invia le modifiche locali. | `--dry-run`, `--message TESTO`, `--name NOME`, `--email EMAIL`, `--no-login` |
| `configure` | Salva catalogo, ramo e identità personali, verificando l'accesso Git. | Obbligatori: `--repository URL` (alias `--catalog`), `--name NOME`, `--email EMAIL`; facoltativo: `--branch RAMO` (predefinito `main`). |
| `register` | Registrazione manuale di un sito già condiviso; `put` lo registra automaticamente. | Nessuna opzione specifica. |
| `resolve FILE` | Registra quale versione usare per un file in conflitto. | `FILE`: percorso dalla radice del sito; obbligatorio `--use local\|shared`. Poi eseguire `get` o `put` per applicare la scelta. |

| Opzione | Posizione e significato |
| --- | --- |
| `--config FILE` | Prima dell'azione: usa una configurazione personale alternativa. |
| `--team-config FILE` | Prima dell'azione: seleziona il profilo iniziale del gruppo per `list`, `get` e `put`; una configurazione personale esistente prevale. |
| `--site-root CARTELLA` | Opzione globale prima di `collaboration`: seleziona un sito locale per `register`, `status`, `get`, `put` e `resolve`. |
| `--help` | Mostra l'aiuto del gruppo o della singola azione: `websmith collaboration --help` oppure `websmith collaboration get --help`. |

Per `get`, la radice locale è sempre la cartella corrente (o quella indicata
esplicitamente con `--site-root`) e l'agente iniziale è `codex`.
Nome ed email identificano l'autore delle modifiche, non sono credenziali:
vengono riutilizzati dalla configurazione personale o da Git e richiesti se mancanti.
`--offline` usa solo le istruzioni già disponibili; il download del sito richiede
comunque accesso a Git. `--no-login` evita il browser e la preparazione automatica
di GitHub CLI, usando l'accesso già disponibile.

`--dry-run` confronta senza cambiare sorgenti o inviare modifiche; può aggiornare
la cache Git interna. `--message` è facoltativo: senza testo esplicito, `put`
usa `Modifiche al sito IDENTIFICATIVO`.

Le azioni sono sottocomandi, distinti dalle opzioni che iniziano con `--`.
Il lavoro quotidiano usa `list`, `get`, `status` e `put`;
`configure` permette una configurazione esplicita; `register` resta per interventi manuali sul catalogo,
mentre `resolve` serve quando le modifiche si sovrappongono.

## Preparazione iniziale del responsabile

Preparare sul servizio Git scelto un solo repository, `websmith-sites`, con gli
accessi di Giovanni e Marta. Contiene catalogo e sorgenti di tutti i siti:

| Percorso nel repository | Contenuto |
| --- | --- |
| `sites.json` | Elenco dei siti; aggiornato da Websmith. |
| `sites/miosito/` | Manifest, contenuti, template e media di miosito.it. |
| `sites/techreloaded/` | Sorgenti del sito TechReloaded. |

La cartella usa il `site.id` del manifest, quindi ogni identificativo deve essere
unico nel gruppo. Tutti i siti usano lo stesso repository e la stessa versione
Git. Sul computer ciascuna copia di lavoro contiene solo il sito scelto;
le modifiche agli altri siti e al catalogo sono conservate durante gli invii.

Il repository può essere inizialmente vuoto o contenere un README: Websmith crea
le cartelle e il catalogo con il primo `put` di ciascun sito.
Non crea repository o utenti sul servizio Git. Verificare eventuali automazioni
già collegate, installare Git e autorizzare l'accesso sul computer tramite il
gestore di credenziali o una chiave SSH. Non inserire password o token negli URL.

I permessi sono sul repository intero: chi vi accede può accedere a tutti i siti.
La scelta di un sito in Websmith organizza il lavoro e non costituisce una
separazione dei permessi. Anche la cache Git interna può contenere oggetti degli
altri siti; la cartella di lavoro mostra soltanto quello selezionato.

Con il profilo del gruppo, il primo `put` prepara automaticamente accesso GitHub,
identità e collegamento. Per usare un altro repository o ramo si può configurare
esplicitamente il computer di Giovanni una volta:

```bash
websmith collaboration configure --repository https://github.com/ORGANIZZAZIONE/websmith-sites.git --name "Giovanni" --email giovanni@example.test
```

Dalla cartella del sito locale esistente:

```bash
websmith collaboration put --dry-run
websmith collaboration put --message "Prima versione condivisa"
```

Gli indirizzi e le email degli esempi vanno sostituiti. La versione Git condivisa
predefinita è `main`; `configure --branch` permette di cambiarla per tutti i siti.
`put` usa la configurazione personale oppure il profilo del gruppo. Nome ed
email possono essere indicati con `--name` e `--email` al primo collegamento;
`--no-login` evita il login guidato. Dopo il collegamento usa sempre repository
e identità salvati per il sito. `put --dry-run` non salva collegamento, identità
o risoluzioni e non invia file; mostra anche l’eventuale registrazione prevista.

Da `0.1.0a18`, `put` aggiunge automaticamente al catalogo i siti che mancano,
nello stesso invio dei file: diventano subito disponibili con `list` e `get`.
Se un sito è già caricato ma non compare nel catalogo, basta ripetere `put`,
anche senza modifiche ai contenuti. Le voci già presenti vengono conservate;
se lo stesso identificativo ha nome, dominio o percorso diversi, il comando
si ferma prima dell’invio e segnala l’incongruenza. Un conflitto sui contenuti
o un invio rifiutato non aggiorna il catalogo remoto.

`register` resta disponibile per interventi manuali su un sito già condiviso;
predispone l’accesso GitHub anche nella copia Git temporanea usata per aggiornare
il catalogo, riutilizzando l’account già autenticato o avviando il login se necessario.

Al primo `put`, in caso di conflitti viene conservato il collegamento per usare
`resolve` e ripetere `put`. Se l’invio fallisce, collegamento e copie di recupero
permettono di riprovare senza perdere i sorgenti. Il comando separato di
collegamento è stato rimosso; il collegamento effettivo avviene con il primo invio.
Il dominio da cui riconoscere il sito è quello del manifest `.websmith/websmith.yaml` (oppure `websmith.yaml` nei siti precedenti).

## Primo accesso di Marta

Dalla versione 0.1.0a13 Marta può chiedere a Codex «Usa Websmith per aprire
miosito.it». Il responsabile deve aver autorizzato il suo account sul repository
del gruppo e predisposto Git sul computer. Il catalogo è già configurato nel
profilo distribuito con Websmith; le configurazioni personali esistenti prevalgono.

Se serve, Websmith prepara GitHub CLI e apre il browser per l'autorizzazione.
Il codice temporaneo e il collegamento appaiono nell'output dell'agente; Marta
completa il login nel browser e il comando riprende. Non deve eseguire comandi
Git o copiare password e token in chat. Le credenziali sono gestite da GitHub CLI;
l'helper Git viene configurato solo nelle copie interne di Websmith.

Nome ed email per firmare le modifiche sono riutilizzati dalla configurazione
personale o da Git. Se mancano, Codex li chiede in chat e li passa all'apertura;
sono salvati dopo la preparazione riuscita del sito. Dal Terminale il flusso è:

```bash
websmith collaboration list
websmith collaboration get miosito.it --agent codex --name "Marta" --email marta@example.test
```

Il profilo del gruppo è `src/websmith/resources/config/collaboration.json` nel
repository di sviluppo e `resources/config/collaboration.json` nel programma.
Contiene URL e ramo di `https://github.com/techreloaded-ar/websmith-sites.git`.
Per un'altra configurazione iniziale usare `collaboration --team-config FILE`
oppure `WEBSMITH_TEAM_CONFIG`; la configurazione personale esistente prevale.
`--no-login` su `get`, `put` e `list` impedisce apertura del browser e installazione di gh.

Marta apre la cartella preparata in Codex o Claude. Le skill sono installate nel
sito e le successive richieste possono essere quelle della tabella iniziale.

`get` usa la cartella corrente e conserva i file esistenti; le sovrapposizioni
richiedono una scelta esplicita.
`--agent claude` prepara i riferimenti per Claude. `--offline` riguarda solo le
istruzioni Websmith già scaricate: il sito viene comunque acquisito da Git.

## Verifica, ricezione e condivisione

Le operazioni disponibili nella cartella del sito sono:

```bash
websmith collaboration status
websmith collaboration get --dry-run
websmith collaboration get
websmith collaboration put --dry-run
websmith collaboration put --message "Aggiornata la pagina contatti"
```

`status` controlla; `get` riceve; `put` invia il lavoro e integra gli aggiornamenti
compatibili degli altri. Le anteprime non cambiano i sorgenti e non inviano dati;
aggiornano la cache Git interna. Prima di applicare o inviare viene controllata
la configurazione della versione combinata. `put` e `get` non validano
frontmatter e pagine: anche le bozze e i contenuti incompleti possono essere
condivisi. La validazione dei contenuti si esegue esplicitamente con
`validate-frontmatter` e `validate-pages`; l'anteprima HTML si genera con composer.

La condivisione include le regole specifiche del sito nei file `.local.md` della cartella `local-skills/`.
Include anche la cartella di output indicata nel manifest (`paths.output`, normalmente
`web/`), con HTML, CSS e asset generati, sotto `sites/<site.id>/web/` nel repository.
`get` riceve anche questi file. `put` invia l'output già presente:
per aggiornarlo, generare le pagine con composer prima della condivisione.
Dati personali dell'installazione e bozze email non importate
nei sorgenti rimangono locali. Il Git interno non modifica lo staging o il ramo
di un eventuale repository Git già usato nella cartella del sito.

## Conflitti fra modifiche

Sia `get` sia `put` confrontano tre versioni: quella dell’ultimo allineamento,
i tuoi file locali e la versione attuale su GitHub.

| Situazione | Comportamento |
| --- | --- |
| Tu e Marta modificate file diversi | Integra automaticamente le modifiche. |
| Modificate parti separate dello stesso testo | Prova a unirle automaticamente. |
| Modificate lo stesso passaggio in modi incompatibili | Si ferma e segnala il conflitto. |
| Modificate entrambi un’immagine o un altro file binario in modo diverso | Richiede una scelta sull’intero file. |
| Uno elimina un file mentre l’altro lo modifica | Richiede una scelta fra eliminazione e versione modificata. |

Quando c’è un conflitto, i file di lavoro restano conservati e `put` non invia
nulla, nemmeno l’eventuale registrazione nel catalogo. Le versioni da confrontare
sono salvate in `.websmith/collaboration/conflicts/`: `versions.json` indica il
percorso originale, `base` contiene la versione dell’ultimo allineamento,
`local` quella locale e `shared` quella condivisa. Una versione assente o
cancellata è indicata come `null` nei metadati. Non vengono inseriti marcatori
di conflitto nei file di lavoro.

Per mantenere l’intero file locale:

```bash
websmith collab resolve contents/it/pages/home.md --use local
```

Per scegliere l’intero file su GitHub, compresa l’eventuale eliminazione:

```bash
websmith collab resolve contents/it/pages/home.md --use shared
```

Sostituire il percorso dell’esempio con quello segnalato. La scelta riguarda
l’intero file, non soltanto il passaggio in conflitto. Per conservare parti di
entrambe le versioni, comporre prima il testo desiderato nel file locale e poi
registrare `--use local`. Con l’agente, chiedere di confrontare le copie e
proporre una combinazione, scegliendo quali informazioni conservare.

`resolve` registra la decisione senza applicarla: ripetere `get` per applicarla
localmente, oppure `put` per applicarla e condividere il risultato. Prima di
applicare gli aggiornamenti Websmith conserva copie di recupero in
`.websmith/collaboration/backups/`. Se nel frattempo cambia una delle tre
versioni, la scelta precedente non viene riutilizzata e occorre un nuovo confronto.

Se due `put` arrivano contemporaneamente, Git rifiuta quello rimasto indietro
senza forzare la sovrascrittura. Ripetere `put` per confrontare la nuova versione
condivisa; se emergono conflitti, risolverli come sopra. Non è previsto un blocco
remoto dei file né la modifica simultanea in tempo reale. Come abitudine,
eseguire `get` prima di iniziare e `put` al termine di un blocco di lavoro.

## Limiti della prima versione

Da Websmith 0.1.0a14, se un invio HTTPS fallisce con `RPC failed; HTTP 400`,
`put` e `register` riprovano una sola volta lo stesso invio con un buffer HTTP
da 256 MiB. L'impostazione vale solo per quel tentativo, senza modificare Git
globalmente o nei repository. Se anche il nuovo tentativo fallisce, Websmith
mostra il dettaglio dell'errore e conserva il lavoro locale. La riga Git
`Everything up-to-date` non indica successo quando il codice di uscita è diverso
da zero. Gli altri errori non attivano questo recupero automatico.

Git deve essere disponibile sul computer e l'account deve avere i permessi del
provider. Il login guidato usa il flusso standard di GitHub CLI per github.com
via HTTPS; SSH e altri server usano l'accesso Git già predisposto. Gli errori
di rete non vengono interpretati come richiesta di ripetere il login. Il catalogo elenca i siti registrati,
mentre i permessi effettivi riguardano il repository comune e sono verificati dal servizio Git.

Non sono previste modifica simultanea in tempo reale, prenotazione remota dei file,
backend Google Drive o pubblicazione universale sull'hosting. Per regole complete
su sorgenti selezionati, conflitti, copie di recupero e scelte delle versioni,
consultare la [guida della collaborazione](../skills/collaboration/references/COLLABORATION_GUIDE.md).

I nuovi comandi e la skill richiedono una release del programma che li includa.
La presenza del codice nel repository non aggiorna gli eseguibili già installati.
