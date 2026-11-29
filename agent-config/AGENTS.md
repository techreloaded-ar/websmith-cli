# Istruzioni per questo sito Websmith

## Scegliere la capacità

Identificare la radice del sito e leggere il suo `.websmith/websmith.yaml`. Usare le skill
in `.websmith/skills/`, leggendo il relativo `SKILL.md` prima di svolgere il lavoro:

| Richiesta | Skill |
| --- | --- |
| Revisionare un testo esistente | `.websmith/skills/editor/SKILL.md` |
| Modificare pagine, template, componenti, CSS, asset; validare e generare HTML | `.websmith/skills/composer/SKILL.md` |
| Definire o modificare voce, pubblico e lessico; applicare il profilo | `.websmith/skills/tov/SKILL.md` |
| «C'è posta per me?», controllo messaggi e allegati | `.websmith/skills/mail/SKILL.md` |
| Siti del team, copie locali, aggiornamenti dei colleghi e condivisione del lavoro | `.websmith/skills/collaboration/SKILL.md` |

Combinare le skill necessarie: una revisione con aggiornamento della pagina usa
editor, tov e composer. Le traduzioni seguono per ora composer. Per scrivere nuovi
testi leggere comunque il profilo tov e le regole editoriali; i limiti dell'editor
si applicano alla revisione di testi già scritti. Non considerare gli esempi o le
proposte da confermare come preferenze approvate.

## Regole e personalizzazioni

Le regole autorevoli appartengono alle skill. Leggere prima la base e poi
l'eventuale personalizzazione nella cartella **`local-skills/` del sito**:

| Base della skill | Personalizzazione del sito |
| --- | --- |
| `.websmith/skills/editor/references/EDITORIAL_RULES.md` | `local-skills/EDITORIAL_RULES.local.md` |
| `.websmith/skills/composer/references/COMPOSITION_GUIDE.md` | `local-skills/COMPOSITION_GUIDE.local.md` |
| `.websmith/skills/tov/references/TONE_OF_VOICE.md` | `local-skills/TONE_OF_VOICE.local.md` |

I file `.local.md` integrano le basi e prevalgono sui punti modificati. Se assenti,
usare la base senza segnalare errori o creare file vuoti. Quando l'utente modifica
le regole del sito, scrivere solo differenze e aggiunte nel relativo `.local.md`,
conservando le personalizzazioni esistenti. Non modificare le basi distribuite.

Se il manifest indica una diversa guida di composizione, consultarla insieme
alla sua variante `.local.md`, se presente, e conservarvi le scelte del sito.
Non migrare implicitamente sorgenti o configurazioni di siti esistenti.

Nelle installazioni precedenti la configurazione è in `websmith.yaml`, le skill
sono in `skills/` e le personalizzazioni nella radice. Usare quei percorsi solo
finché `websmith update` non completa la migrazione. I percorsi del manifest
restano relativi alla radice del sito, anche quando il manifest è in `.websmith/`.
Se mancano anche le skill, leggere le guide omonime nella radice e poi i file
`.local.md` presenti nella radice: è il formato precedente alle skill.
Le guide distribuite non vanno modificate manualmente. Per guide di composizione
specifiche, la variante locale è `local-skills/<nome-guida>.local.md`.

## Installazione, aggiornamento e aiuto

Per inizializzazione e aggiornamento consultare `websmith HELP init` e
`websmith HELP update`. Conservare contenuti e personalizzazioni e usare
`websmith update --dry-run` per verificare la migrazione. Per l'aiuto generale
consultare `websmith HELP` o `websmith HELP guida`.

La pubblicazione remota richiede una richiesta dell'utente e il flusso del sito.
Conservare le modifiche dei collaboratori.

La skill collaboration distingue controllo (`status`), ricezione (`sync`) e
condivisione dei sorgenti (`share`). Usarla solo se presente e supportata dal
programma installato; nelle versioni precedenti consultare l'aiuto senza
improvvisare comandi Git. La condivisione può attivare automazioni del repository
già configurate dal responsabile: non presumere che siano assenti.
