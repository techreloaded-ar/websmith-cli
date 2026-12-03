# Lavorare sullo stesso sito con Websmith

Giovanni e Marta lavorano su copie locali indipendenti di `miosito.it`.
Websmith usa Git per scambiare i sorgenti e riconoscere le versioni, mentre
l'agente presenta le operazioni in linguaggio naturale.

## Il lavoro quotidiano di Marta

Dopo la configurazione iniziale Marta può chiedere:

| Richiesta | Risultato |
| --- | --- |
| «Quali siti sono disponibili?» | Elenco dei siti del catalogo del gruppo. |
| «Voglio lavorare su miosito.it» | Preparazione della copia locale in una nuova cartella. |
| «Ci sono aggiornamenti di Giovanni?» | Confronto con la versione condivisa, senza modificare i contenuti. |
| «Ricevi gli aggiornamenti» | Integrazione delle modifiche compatibili, conservando il lavoro locale. |
| «Condividi le mie modifiche» | Controllo dei sorgenti e invio delle modifiche agli altri collaboratori. |

L'agente usa la skill `collaboration`. Se entrambi cambiano lo stesso passaggio,
mostra le differenze e raccoglie una scelta: conserva le copie e non decide
arbitrariamente quali informazioni perdere. Si può continuare a lavorare offline;
per confrontare o condividere serve l'accesso al repository.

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
le cartelle e il catalogo quando vengono condivisi e registrati i siti.
Non crea repository o utenti sul servizio Git. Verificare eventuali automazioni
già collegate, installare Git e autorizzare l'accesso sul computer tramite il
gestore di credenziali o una chiave SSH. Non inserire password o token negli URL.

I permessi sono sul repository intero: chi vi accede può accedere a tutti i siti.
La scelta di un sito in Websmith organizza il lavoro e non costituisce una
separazione dei permessi. Anche la cache Git interna può contenere oggetti degli
altri siti; la cartella di lavoro mostra soltanto quello selezionato.

Sul computer di Giovanni configurare il repository comune una volta:

```bash
websmith collaboration configure --repository https://github.com/ORGANIZZAZIONE/websmith-sites.git --name "Giovanni" --email giovanni@example.test
```

Dalla cartella del sito locale esistente:

```bash
websmith collaboration connect
websmith collaboration share --dry-run
websmith collaboration share --message "Prima versione condivisa"
websmith collaboration register
```

Gli indirizzi e le email degli esempi vanno sostituiti. La versione Git condivisa
predefinita è `main`; `configure --branch` permette di cambiarla per tutti i siti.
`connect` usa il repository e l’identità già configurati, senza chiedere un altro URL.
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
websmith collaboration open miosito.it --destination ./miosito --agent codex --name "Marta" --email marta@example.test
```

Il profilo del gruppo è `src/websmith/resources/config/collaboration.json` nel
repository di sviluppo e `resources/config/collaboration.json` nel programma.
Contiene URL e ramo di `https://github.com/techreloaded-ar/websmith-sites.git`.
Per un'altra configurazione iniziale usare `collaboration --team-config FILE`
oppure `WEBSMITH_TEAM_CONFIG`; la configurazione personale esistente prevale.
`--no-login` su `open` e `list` impedisce apertura del browser e installazione di gh.

Marta apre la cartella preparata in Codex o Claude. Le skill sono installate nel
sito e le successive richieste possono essere quelle della tabella iniziale.

`open` richiede una cartella nuova e non sovrascrive cartelle esistenti.
`--agent claude` prepara i riferimenti per Claude. `--offline` riguarda solo le
istruzioni Websmith già scaricate: il sito viene comunque acquisito da Git.

## Verifica, ricezione e condivisione

Le operazioni disponibili nella cartella del sito sono:

```bash
websmith collaboration status
websmith collaboration sync --dry-run
websmith collaboration sync
websmith collaboration share --dry-run
websmith collaboration share --message "Aggiornata la pagina contatti"
```

`status` controlla; `sync` riceve; `share` invia il lavoro e integra gli aggiornamenti
compatibili degli altri. Le anteprime non cambiano i sorgenti e non inviano dati;
aggiornano la cache Git interna. Prima di applicare o inviare viene controllata
la configurazione della versione combinata. `share`, `sync` e `open` non validano
frontmatter e pagine: anche le bozze e i contenuti incompleti possono essere
condivisi. La validazione dei contenuti si esegue esplicitamente con
`validate-frontmatter` e `validate-pages`; l'anteprima HTML si genera con composer.

La condivisione include le regole specifiche del sito nei file `.local.md` della cartella `local-skills/`.
Include anche la cartella di output indicata nel manifest (`paths.output`, normalmente
`web/`), con HTML, CSS e asset generati, sotto `sites/<site.id>/web/` nel repository.
`open` e `sync` ricevono anche questi file. `share` invia l'output già presente:
per aggiornarlo, generare le pagine con composer prima della condivisione.
Dati personali dell'installazione e bozze email non importate
nei sorgenti rimangono locali. Il Git interno non modifica lo staging o il ramo
di un eventuale repository Git già usato nella cartella del sito.

## Limiti della prima versione

Da Websmith 0.1.0a14, se un invio HTTPS fallisce con `RPC failed; HTTP 400`,
`share` e `register` riprovano una sola volta lo stesso invio con un buffer HTTP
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
