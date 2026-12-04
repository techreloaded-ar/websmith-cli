---
name: collaboration
description: Aiuta persone non tecniche a lavorare sullo stesso sito Websmith con copie locali e una condivisione Git. Usare per elencare i siti del team, aprire un sito, ricevere gli aggiornamenti degli altri, condividere modifiche o gestire versioni sovrapposte; anche per configurare catalogo e collegamento iniziali.
---

# Collaborare su un sito

Leggere [il flusso e le regole di collaborazione](references/COLLABORATION_GUIDE.md)
prima di usare i comandi. Leggere `AGENTS.md` del sito quando disponibile.

Interpretare le richieste senza richiedere all'utente conoscenze di Git:

| Richiesta | Operazione |
| --- | --- |
| «Quali siti posso modificare?» | `websmith collaboration list` |
| «Voglio lavorare su miosito.it» | `get miosito.it`: scarica nella cartella corrente e configura il primo accesso se necessario. |
| «Ci sono aggiornamenti di Giovanni?» | `status`, che non cambia i sorgenti. |
| «Scarica gli aggiornamenti» | `get`. |
| «Condividi le mie modifiche» | `put`, con una descrizione del lavoro. |
| «Condividi un nuovo sito locale» | `put`: prepara accesso, identità e collegamento, invia i file e registra il sito nel catalogo. |

`get` senza argomento aggiorna il sito collegato; al primo uso mostra il catalogo.
Raccogliere la scelta dell'utente e ripetere `get IDENTIFICATIVO` quando manca
un terminale interattivo. La cartella corrente è sempre la radice: non chiedere
una destinazione e non creare sottocartelle. Conservare i file locali e gestire
le sovrapposizioni con `resolve`, poi `get`. Un altro sito richiede un'altra
cartella; non sostituire il collegamento esistente.

Tutti i siti sono nel repository comune `websmith-sites`, in `sites/<site.id>`.
`get`, `put` e `list` usano la configurazione personale se presente,
altrimenti il profilo del gruppo distribuito con il programma. Non chiedere
all'utente URL o comandi di accesso già predisposti. Nelle versioni precedenti
consultare l'aiuto e spiegare che l'avvio guidato richiede l'aggiornamento.

Eseguire l'apertura per conto dell'utente. Se serve, Websmith prepara GitHub CLI
e avvia il login nel browser. Riportare codice temporaneo e collegamento mostrati
dal processo, lasciare all'utente accesso e autorizzazione nel browser, poi
continuare a seguire il processo fino all'esito. Non chiedere all'utente di
eseguire `gh auth login` nel Terminale e non chiedere password o token in chat.
Un errore di rete della sessione non implica credenziali errate: segnalare il
limite effettivo senza ripetere inutilmente il login.

Se mancano nome ed email per firmare le modifiche, chiederli in chat e ripetere
`get` o il primo `put` con `--name` e `--email`; vengono conservati dopo
la preparazione del collegamento.
Se manca Git, predisporlo con gli strumenti disponibili sul computer, spiegando
solo eventuali passaggi che richiedono l'intervento dell'utente nel sistema.
`websmith HELP collaboration` espone i comandi;
le opzioni di ciascuna azione si consultano con `--help`.

Per le modifiche ai contenuti usare [composer](../composer/SKILL.md) e le altre
skill pertinenti. Presentare stato, risultati e problemi in italiano, parlando
di aggiornamenti e versioni invece di index, stash, rebase o ref.

Se le modifiche si sovrappongono, conservare le copie, mostrare le differenze
e raccogliere la scelta dell'utente prima di scartare o sostituire informazioni.
La guida spiega come registrare la scelta per le sole versioni confrontate.
Una richiesta di sola verifica non autorizza a ricevere o inviare modifiche.

Da `0.1.0a18`, `put` collega e invia il sito, aggiungendolo al catalogo se manca
nello stesso invio. Recuperare così anche i siti caricati dalle versioni precedenti
senza registrazione. Non richiedere un successivo `register`: resta disponibile
per interventi manuali e prepara l’accesso anche nella propria copia Git temporanea.
Conservare le voci esistenti e segnalare configurazioni diverse per lo stesso ID.
`put --dry-run` mostra anche la registrazione prevista senza salvare collegamento,
identità o catalogo. Una richiesta di solo collegamento non
autorizza l’invio: spiegare il nuovo flusso. I collegamenti esistenti sono
conservati; in caso di conflitti usare `resolve`, poi ripetere `put`.
