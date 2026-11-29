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
| «Voglio lavorare su miosito.it» | `open miosito.it`: configura il primo accesso se necessario. |
| «Ci sono aggiornamenti di Giovanni?» | `status`, che non cambia i sorgenti. |
| «Scarica gli aggiornamenti» | `sync`. |
| «Condividi le mie modifiche» | `share`, con una descrizione del lavoro. |
| «Collega questo sito» | Configurazione iniziale `connect` e, se richiesto, `register`. |

Tutti i siti sono nel repository comune `websmith-sites`, in `sites/<site.id>`.
Da Websmith 0.1.0a13 `open` e `list` usano la configurazione personale se presente,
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
`open` con `--name` e `--email`; vengono conservati dopo l'apertura riuscita.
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
