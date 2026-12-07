# Scout AI - Book di progetto

Aggiornamento: 22 novembre 2026.

## Come leggere questo book

Questo documento raccoglie le scelte importanti del progetto, le motivazioni,
gli esempi utili a comprenderle e gli esiti delle verifiche sul modello.
Comandi, installazione e configurazione dell'ambiente appartengono al README.
Separare sempre IMPLEMENTATO, SPECIFICATO, PROPOSTO e DA DECIDERE.
SPECIFICATO indica regole scritte, senza implicare codice eseguibile.
Il book deve aiutare a spiegare il progetto all'esame, senza diventare un
registro delle operazioni tecniche o delle conversazioni.

## 1. Contesto e obiettivo

Giordano Di Bugno lavora individualmente al progetto di Artificial Intelligence
Fundamentals 2026/2027 (Andrea Cossu, Universita di Pisa).
La proposta e stata approvata dal docente, come comunicato da Giordano.
La consegna finale e prevista a inizio dicembre; verificare la data esatta.

Giordano e capo scout: vuole uno strumento concreto per progettare e verificare
le meccaniche di grandi giochi a pattuglie. Il modello simula spostamenti,
prove, risorse, dipendenze e code. Non pretende di prevedere fedelmente i ragazzi
o certificare efficacia educativa e sicurezza delle attivita.

## 2. Due problemi distinti

1. A gioco fissato, una politica sceglie le azioni della pattuglia.
   Confronti proposti: casuale, greedy, euristica delle code, MCTS.
2. Il progettista modifica una configurazione e la valuta con partite simulate.
   Confronti proposti: ricerca casuale, ricerca locale, algoritmo genetico.

MCTS cerca azioni; l'algoritmo genetico cerca configurazioni. La generazione
ricombina elementi formalizzati, non inventa liberamente nuove attivita.
La proposta approvata cita anche A* per gli spostamenti: trovare un percorso
e distinto dallo scegliere quale base visitare. A* e implementato sui percorsi
(sezione 28); la stella iniziale resta un controllo senza percorsi alternativi.
Valutare tutti gli argomenti del corso non implica implementarli tutti.
Planning, logica, incertezza e metodi specifici per l'interazione multiagente
restano possibili estensioni motivate. Questo elenco deriva dalla proposta
del progetto, non e il programma ufficiale completo del corso.

## 3. Stato effettivo del progetto

Sono implementati configurazione, stato iniziale, partenza e arrivo su un arco,
avanzamento di un minuto, ingresso nelle code, avvio e completamento delle
prove, chiusura automatica, timeout, attesa volontaria, turno completo,
registrazione degli eventi, metriche individuali, occupazione delle basi e
riepilogo, ingresso esplicito, configurazione della griglia, euristica
Manhattan, percorsi A*, basi candidate, tre criteri deterministici, una politica casuale,
uscita dalla fila, prosecuzione su copie indipendenti e rollout con prima
meta fissata e ricompensa individuale. Sono implementati anche nodi dell'albero
e passaggi fra decisioni. MCTS usa selezione UCT, espansione, rollout e
propagazione della ricompensa per scegliere la prossima base (sezione 43).
Primitive e turni completi
riproducono la traccia manuale con partenze prescritte. Una seconda stella
separa nodi e basi e richiede `EnterBase`; con ingresso immediato mantiene
gli stessi risultati del riferimento automatico.
Il comando `scout-ai` mostra ancora la partita al minuto 0. Il modulo `demo`
esegue la partita con ingresso automatico o esplicito e mostra cronologia
in italiano, chiusura e resoconto completo. Nelle demo esplicite A* sceglie
le mosse stradali. L'esecutore comune segue l'ordine prescritto o una delle
cinque politiche di scelta (sezioni 34-35, 38 e 43). Per il progettista sono
implementate enumerazione, ricerca locale e casuale delle collocazioni. Il
primo confronto sulla griglia è nella sezione 47. Le regole del gioco sono
in [SPEC.md](SPEC.md).
[SPEC_GRID.md](SPEC_GRID.md) descrive la griglia, con coordinate e factory
implementate. L'euristica Manhattan e implementata e verificata, con
dimostrazione di ammissibilita e consistenza nella sezione 27. A*, la demo
della griglia e i test permanenti della traccia completa sono nella sezione 28.

## 4. Demo web - separata dal repository Python

Esiste una demo web esplorativa, separata dal motore Python. Le funzionalita
mostrate nella demo non dimostrano che gli stessi metodi siano implementati
nel progetto. I suoi risultati non sono evidenza sperimentale del motore Python.

## 5. Modello iniziale - Regole IMPLEMENTATE

[SPEC.md](SPEC.md) versione 0.1 definisce il primo scenario `deterministic_v1`:
quattro pattuglie, mappa a stella, tre basi con capacita uno, tempi interi e
informazione completa. Le durate delle prove sono 2, 3 e 2 minuti; ogni arco
richiede un minuto. La missione finale richiede un gettone consumabile e una
mappa che rimane alla pattuglia. La scadenza e al minuto 20.

La specifica fissa stato, azioni, prerequisiti, code, eventi simultanei,
completamento e timeout. Separa l'obiettivo della pattuglia dalle misure del
progettista; nessuna fitness e ancora definita. La traccia prescritta della
sezione 5 di SPEC.md e il riferimento per il futuro motore, non una strategia AI.
I test attuali riguardano configurazione, stato iniziale, movimento, ordine
delle code, avvio e completamento dei servizi e traccia prescritta completa.
Sono verificati anche chiusura, timeout, attesa volontaria e turno completo,
con rifiuto senza modifiche dei gruppi di decisioni non validi.

## 6. Architettura - PROPOSTA

| Modulo | Responsabilita |
| --- | --- |
| domain | Stato, mappa, prove, squadre, azioni |
| simulator | Transizioni, tempo e code |
| heuristics | Stima Manhattan del tempo stradale residuo - IMPLEMENTATO |
| pathfinding | Percorso minimo A* verso un nodo scelto - IMPLEMENTATO |
| policies | Decisioni delle pattuglie |
| constraints | Configurazioni e azioni valide |
| optimization | Ricerca di configurazioni |
| evaluation | Metriche definite esplicitamente |
| experiments | Confronti riproducibili e salvataggio risultati |
| ui | Visualizzazione dello stesso motore |

Creare moduli quando servono, evitando cartelle vuote e astrazioni premature.

## 7. Piano del lavoro - PROPOSTO, stato aggiornato 11 novembre 2026

Il punto di partenza e il motore del caso deterministico verificato con la
traccia manuale, la cronologia e le metriche individuali. Restano le ipotesi
sullo scenario supportato; le decisioni della demo sono prescritte.
Ogni fase seguente sara divisa in piccoli passi: prima spiegazione delle
scelte, poi modifica concordata, verifica e aggiornamento essenziale del book.
Il piano non autorizza l'implementazione automatica di tutte le fasi.

I due obiettivi finali sono confrontare decisioni delle pattuglie a gioco
fissato e cercare configurazioni del gioco valutandole con partite simulate.
A* sceglie percorsi, le politiche scelgono basi o attese, la ricerca di
configurazioni opera sulle variabili ammesse del progettista. Ogni livello
riusa il simulatore e le metriche dei livelli precedenti.

| Traguardo proposto | Risultato concreto | Fasi dettagliate |
| --- | --- | --- |
| Partita completamente valutabile - IMPLEMENTATO | Metriche individuali, occupazione delle basi e riepilogo con timeout espliciti | 2 |
| Partite autonome su mappa sintetica | Percorsi A*, esecutore comune, politiche casuale/greedy/code e primi confronti locali | 3-4 |
| Decisioni con MCTS | Confronto con le politiche semplici, qualita e costo entro budget dichiarati | 5 |
| Ricerca di configurazioni | Collocazioni ammesse delle basi su mappa fisica fissa, ricerca casuale e locale; genetico da valutare | 6 |
| Istanza completa dei Passi | Applicazione dei metodi gia verificati a una porzione limitata, con tempi e dati documentati | 7 |
| Studio finale riproducibile | Scenari, seed, risultati salvati localmente, relazione e visualizzazione dello stesso motore | 8 |

L'esecutore comune dovra ricevere configurazione e politiche con i rispettivi
seed, raccogliere le scelte da una stessa fotografia, chiamare `step` e
restituire eventi e risultati. Le strategie useranno lo stesso pianificatore
di percorso. Il primo confronto proposto assegna la stessa politica a tutte
le pattuglie; gruppi misti richiederanno un protocollo distinto. Prima di MCTS
andranno esplicitate anche le ipotesi sul comportamento delle altre pattuglie.

L'esecutore comune riproduce l'ordine prescritto e usa i due criteri
di scelta (sezioni 31-34).
La traccia completa di `grid_v1`, l'euristica e A* sono IMPLEMENTATI e verificati
(sezioni 26-28). Per completare il secondo traguardo restano i confronti su più partite.
Identita/posizione delle basi, missione finale configurabile e distinzione
movimento/ingresso sono IMPLEMENTATE su una stella di controllo (sezione 23).
Incroci, coordinate e pesi sono nel codice secondo SPEC_GRID.md. La traccia
della sezione 25 e ora verificata da test permanenti. La stella originaria
resta il caso di regressione.
I requisiti del quartiere dei Passi orientano fin da questa fase la struttura
dei dati; la costruzione dell'istanza completa e spostata dopo gli algoritmi,
come caso applicativo finale. Gli esperimenti controllati partono dalle mappe
sintetiche, con regole e condizioni esplicite.

Per ogni traguardo servono un esempio spiegabile, verifiche mirate e un
risultato osservabile prima di passare al successivo. Il confronto finale
richiede scenari di valutazione distinti da quelli usati per lo sviluppo,
metriche e budget fissati prima delle prove. A*, MCTS e ricerca locale sono
il percorso algoritmico prioritario; genetico ed estensioni di logica,
incertezza e coordinamento restano scelte successive, non requisiti aggiunti.

Verifica della revisione iniziale del piano: confronto con codice, README e
specifica attuali; rieseguiti gli 80 test e la demo, con risultati invariati
della traccia di riferimento.
La revisione riguarda la pianificazione: nessun nuovo algoritmo implementato.

### 1. Completare il motore sulla stella attuale

Procedere in tre incrementi separati:

| Passo | Cosa aggiungere | Quando e concluso |
| --- | --- | --- |
| 1a - Fine partita - IMPLEMENTATO | Chiusura quando tutte concludono; timeout dopo i completamenti alla scadenza, con condizione precedente conservata | Verificato: la traccia termina a 18; a scadenza 17 P2 e incompleta, il gettone resta consumato e lo stato si congela |
| 1b - Attesa - IMPLEMENTATO | Azione `Wait()` di un minuto per pattuglie libere | Verificato: nessun viaggio, risorsa o ingresso in coda aggiunto; nuova decisione al minuto successivo |
| 1c - Turno completo - IMPLEMENTATO | Decisioni da una fotografia comune, controllo di tutte le azioni prima di applicarle e ordine eventi di SPEC.md | Verificato: una decisione errata non applica nessuna azione del gruppo; arrivi simultanei riproducibili e traccia invariata |

Le regole di `deterministic_v1` e i risultati attesi restano invariati.

### 2. Rendere osservabili partite e risultati

La registrazione degli eventi e IMPLEMENTATA (sezione 18); la partita
prescritta e eseguibile fuori dai test con stampa dei tempi finali (sezione 19)
e della cronologia (sezione 20). Le metriche individuali sono IMPLEMENTATE
(sezione 21): viaggio, coda, servizio, attesa volontaria e completamento.
Occupazione delle basi e riepilogo sono IMPLEMENTATI (sezione 22).
Il primo traguardo e concluso sullo scenario supportato, senza dipendenza
da una futura interfaccia grafica.

Conclusione: risultati del resoconto e della traccia manuale coincidono;
in particolare attese 2, 6, 0, 4 e tempi finali 14, 18, 12, 16. I tempi
dei non conclusi restano assenti e la loro quota viene sempre riportata.

### 3. Percorsi alternativi e A* - IMPLEMENTATO

SPEC_GRID.md definisce nove incroci, percorsi alternativi e pesi positivi;
coordinate e configurazione sono IMPLEMENTATE (sezione 26). Mappa fisica e
collocazione delle basi restano distinte usando i campi del modello (sezione 23).
La griglia adotta l'ingresso esplicito gia verificato su `explicit_entry_v1`.
L'ingresso automatico
di SPEC.md resta il riferimento per lo scenario iniziale.

A* e un modulo separato, con euristica motivata che non sovrastima il costo
residuo. Costi e percorsi sono verificati su casi manuali e rispetto a Dijkstra,
includendo destinazioni irraggiungibili. Nella demo esplicita il percorso
trovato viene eseguito tramite le stesse transizioni sugli archi (sezione 28).

Conclusione: percorsi di costo minimo verificati e regressione della stella
superata. A* sceglie il percorso; la strategia sceglie la prossima base.
La piccola mappa dimostra correttezza, non un vantaggio prestazionale generale.

### 4. Politiche semplici e primi confronti

Definire in modo preciso politica casuale, greedy ed euristica delle code:
azioni candidate, criterio di scelta, spareggi e gestione delle attese.
La scelta della base puo usare un percorso A*, distinguendo la destinazione
dalla singola azione `Move` del motore. Tutte le politiche osservano le stesse
informazioni e usano lo stesso motore e lo stesso pianificatore di percorso.

Conclusione: partite eseguibili senza partenze scritte a mano; stessa
configurazione, politica e seed riproducono gli stessi eventi. Dichiarare
protocollo, metriche, seed e numero di partite prima dei confronti finali.
La casualita delle scelte non rende casuali le durate del gioco.

### 5. Valutare MCTS per le decisioni delle pattuglie

Prima del codice fissare stato copiabile, azioni di decisione, transizioni
simulate, comportamento delle altre pattuglie, rollout e ricompensa della
pattuglia. Le simulazioni di ricerca non devono modificare la partita reale.
Definire budget per decisione, orizzonte e seed; registrarli prima dei confronti.

Conclusione: MCTS compie azioni ammissibili e viene confrontato con le politiche
semplici sugli stessi scenari. Riportare qualita dei risultati e costo di calcolo,
anche in assenza di miglioramenti. Nei casi molto piccoli usare ricerca
esaustiva come riferimento se sostenibile: limiti di profondita e numero di
stati vanno dichiarati; una ricerca interrotta non certifica l'ottimo.

### 6. Ricerca di configurazioni del gioco

Cominciare da una scelta limitata, per esempio collocare le basi fra posizioni
ammesse della mappa fissa. Definire variabili modificabili, vincoli e criterio
del progettista prima della ricerca, separandolo dalla ricompensa della pattuglia.
Confrontare ricerca casuale e ricerca locale; valutare poi l'algoritmo genetico
come alternativa o ulteriore confronto, senza promettere entrambi i metodi
prima di averne discusso complessita e valore sperimentale.

Conclusione: configurazioni valide e confrontabili con quella iniziale.
Usare le stesse politiche di valutazione, scenari e seed e un budget esplicito
di simulazioni per metodo. Se si introduce il genetico, spiegare genotipo,
selezione, mutazione, ricombinazione e gestione dei candidati non validi.
Non modificare vincoli, durate o criteri per favorire un algoritmo.

### 7. Istanza completa del quartiere dei Passi

Dopo la verifica dei metodi sulle mappe sintetiche, scegliere insieme una
porzione limitata del quartiere: incroci e punti utili come nodi, tratti
percorribili come archi, luoghi delle prove come basi. Coordinate, tempi
stimati, arrotondamenti e origine dei dati devono essere documentati e
controllati con l'autore. Non e ancora stata rilevata una mappa reale;
nessun tempo reale o luogo specifico e dato per acquisito.

Conclusione: un percorso e una piccola partita sono ricostruibili sulla mappa
dei luoghi conosciuti, riusando simulatore, strategie, ricerca e metriche.
La mappa fisica resta fissa quando si confrontano le collocazioni delle basi.
La stella e lo scenario sintetico restano disponibili per verifiche e
confronti controllati; i Passi sono il caso applicativo finale.

### 8. Esperimenti finali, visualizzazione e relazione

Fissare scenari, metriche e budget prima delle prove finali, tenendo separati
gli scenari usati per sviluppare i metodi da quelli riservati alla valutazione
finale. Ruotare le assegnazioni delle strategie agli ID; variare le posizioni
di partenza solo in scenari che lo prevedono esplicitamente. Salvare localmente
configurazioni, seed e risultati effettivi, compresi fallimenti e timeout.

Una visualizzazione locale deve leggere lo stesso motore e mostrare posizione,
code e prove; il resoconto testuale della fase 2 resta gia un risultato usabile.
La relazione spiega algoritmi, scelte, costi e limiti, senza presentare la demo
web separata come prova sperimentale. Nessuna pubblicazione e prevista qui.

### Estensioni da scegliere successivamente

Planning e rappresentazione logica delle dipendenze, esiti probabilistici,
informazione incompleta, materiali condivisi o scambiabili e metodi specifici
di coordinamento multiagente restano DA DECIDERE. La presenza di quattro
pattuglie non equivale ad avere implementato un algoritmo di coordinamento.
Queste estensioni richiedono scenari e specifiche nuove; non devono cambiare
silenziosamente il caso deterministico di riferimento.

I passi 1a, 1b e 1c sono implementati (sezioni 15-17); della fase 2 sono
implementati cronologia, esecuzione locale e resoconto completo
(sezioni 18-22). Il prossimo intervento proposto e la specifica della mappa
sintetica con percorsi alternativi.
Il piano originale e stato confrontato con proposta, SPEC.md e codice;
gli esiti delle verifiche degli incrementi sono nelle rispettive sezioni.

## 8. Primo scenario: scelte e verifica

**Stato della traccia: SPECIFICATA, controllata aritmeticamente e riprodotta
con le primitive del simulatore in un test con partenze prescritte.**
Motivo: poter spiegare ogni transizione e riconoscere errori nel futuro motore.
Scelte principali: una stella rende espliciti i percorsi; tempi deterministici
separano le regole dalla casualita; capacita uno produce code leggibili;
una risorsa consumabile e una persistente rendono visibili gli effetti.
Il ciclo proposto avanza per minuti, fino a 21 istanti inclusa la scadenza,
senza ricerca o budget di algoritmi AI.

SPEC.md descrive prima i completamenti, poi le decisioni da una fotografia
comune, infine l'avvio dei servizi. La coda usa ordine di arrivo e ID come
spareggio: e riproducibile, ma non garantisce equita. Il token si consuma
all'inizio della missione finale; la riuscita arriva alla fine. Un timeout
intermedio non restituisce il token.

Esempio: P1/P2 visitano A-B-F, P3/P4 B-A-F, passando sempre da S. P1 arriva
in B al minuto 5 e inizia al 7; P2 arriva al 7 ma rispetta la coda esistente.
I completamenti sono P1=14, P2=18, P3=12, P4=16. Ogni pattuglia impiega
5 minuti in viaggio e 7 in servizio: la differenza e attesa in coda,
rispettivamente 2, 6, 0, 4 minuti. Attesa media 3, completamento medio 15.

Prima verifica eseguita: un controllo aritmetico della tabella ha
confermato durate, tempi di arrivo, ordine delle code, assenza di servizi
sovrapposti, avvio appena possibile, attese e metriche. Per ogni pattuglia
vale `tempo di completamento = 5 + 7 + attesa in coda`.

Controllati anche i confini della tabella: tutte concluse a scadenza 18;
a scadenza 17 P2 e ancora nel servizio finale [16,18). Questi controlli
verificavano la coerenza dei numeri prescritti. La successiva verifica delle
transizioni e degli inventari e descritta nella sezione 14; la gestione
del timeout e ora verificata nella sezione 15.

Limiti: un solo scenario e azioni prescritte, nessun confronto tra strategie, nessun dato
sperimentale sul campo. Fitness e protocollo degli esperimenti restano da definire.
Il riferimento resta questa sola traccia, con test delle invarianti prima
delle politiche.

## 9. Step 1 - Configurazione e stato iniziale IMPLEMENTATI

La prima separazione e fra **regole fisse** e **situazione della partita**.
`GameConfig`, in `domain.py`, descrive mappa, durate, prerequisiti, oggetti
richiesti, consumati e assegnati, pattuglie e scadenza. Le regole sono dati
immutabili: si possono condividere fra partite senza modificarle per errore.
`scenarios.py` contiene la configurazione `deterministic_v1` della specifica.
Un arco e memorizzato una sola volta e rappresenta entrambi i sensi di marcia.

`GameState` contiene invece tempo, pattuglie e basi. Ogni `PatrolState`
registra posizione, modalita, inventario, prove completate, prossima decisione
e tempo finale. Ogni `BaseState` contiene coda e occupante. Questi dati sono
modificabili e indipendenti per ciascuna partita. `create_initial_state`
li inizializza senza eseguire azioni.

Esempio: al minuto 0 P1 e in S, libera (`idle`), con inventario e prove
completate vuoti; puo decidere da subito e non ha un tempo finale.
Le altre tre pattuglie partono nelle stesse condizioni; tutte le basi sono
libere e le code vuote. Gli inventari sono insiemi, perche in questo scenario
si puo possedere al massimo un oggetto di ciascun tipo. I prerequisiti delle
prove sono distinti dagli oggetti: avere completato A resta vero anche dopo
aver consumato il gettone.

Verifica eseguita: quattro test superati su configurazione conforme alla
specifica, condizioni iniziali, indipendenza di inventari e code, indipendenza
fra due partite con le stesse regole. Il comando applicativo ha mostrato lo
stato iniziale atteso. Nessuna dipendenza aggiunta.

Limiti al termine dello step 1: erano rappresentati solo lo stato iniziale e la modalita `idle`;
le regole delle prove sono memorizzate ma non ancora applicate. Lo stato
modificabile non impedisce da solo modifiche incoerenti e la creazione iniziale
presuppone una configurazione nota, senza validatore per scenari arbitrari.
Prossimo passo: azioni di movimento, stato di viaggio e ingresso nelle code,
fino a riprodurre il minuto 1 della traccia.

## 10. Movimento - Rappresentazione del viaggio IMPLEMENTATA

Il grafo descrive i collegamenti disponibili; un viaggio descrive invece
il percorso di una pattuglia su un singolo arco, con un verso e un istante
di arrivo. La classe `Travel` contiene origine, destinazione e `arrival_time`.
Il campo `location` di `PatrolState` puo ora contenere il nome di un nodo
oppure un viaggio. Questa scelta evita di conservare separatamente una
posizione sul nodo e una sull'arco. Aggiunta la modalita `TRAVELING`.

Esempio di rappresentazione: `Travel("S", "A", 1)` significa essere in
viaggio da S verso A con arrivo al minuto 1. L'istante di arrivo e assoluto,
non e la durata del viaggio. L'arco S-A resta bidirezionale, mentre questo
specifico viaggio va da S ad A.

Verifica eseguita: i quattro test esistenti passano ancora e confermano
che la creazione dello stato iniziale mantiene il comportamento precedente.
Non sono ancora test di movimento. Le annotazioni di tipo non impongono da
sole la coerenza fra `location` e `mode`: sara la logica delle transizioni
a mantenerla. Al termine di questo passo, partenze, arrivi e avanzamento
del tempo erano ancora PROPOSTI.

## 11. Movimento - Partenza su un arco IMPLEMENTATA

`Move` descrive la destinazione scelta. `start_move`, nel nuovo modulo
`simulator.py`, applica una singola partenza modificando lo stato dopo avere
verificato disponibilita della pattuglia, arco e requisiti della base.
La separazione mantiene le strutture dati in `domain.py` e la logica delle
transizioni nel simulatore, indipendente da interfaccia e politiche.

L'arco e cercato in entrambi i versi. L'arrivo previsto e calcolato come
tempo corrente piu durata dell'arco; partire non fa avanzare l'orologio.
Esempio: P1 libera in S al minuto 0, con `Move("A")`, passa a `TRAVELING`
e ha posizione `Travel("S", "A", 1)`. Le altre pattuglie e le basi rimangono
invariate. Gettone e mappa restano nell'inventario anche partendo verso F:
il consumo del gettone avverra solo all'inizio del servizio.

Le mosse non ammesse generano `ValueError` prima di modificare lo stato.
Sono rifiutati archi inesistenti, pattuglie sconosciute, occupate, concluse o
non ancora abilitate a decidere, partenze alla scadenza o successive,
basi gia completate e requisiti mancanti.

Verifica eseguita: tutti i quindici test passano, di cui undici nuovi sulla
partenza. Controllati verso inverso, calcolo dell'arrivo dal tempo corrente
e dalla durata configurata, conservazione degli oggetti, prerequisiti e
assenza di modifiche per azioni rifiutate. Nessuna dipendenza aggiunta.

Limiti di questo passo: la funzione gestisce una singola partenza; raccolta e validazione
atomica delle decisioni simultanee restano da implementare. Presuppone una
configurazione valida. Non gestisce arrivi, attese, code, servizi o timeout:
il controllo della scadenza impedisce soltanto nuove partenze.
Prossimo passo: avanzamento di un minuto e arrivo, con ingresso automatico
in coda se la destinazione e una base.

## 12. Movimento - Arrivi e ingresso nelle code IMPLEMENTATI

`advance_time` fa avanzare il tempo di un minuto ed elabora i viaggi con
arrivo previsto in quell'istante. La posizione torna a essere il nodo di
destinazione. In S la pattuglia diventa `IDLE` e puo decidere nello stesso
minuto; in una base diventa `QUEUED`, entra in coda e registra
`queue_arrival_time`. Chi e in coda non puo partire.

Gli arrivi simultanei sono elaborati per ID, indipendentemente dall'ordine
dei dati o delle partenze. I nuovi arrivi vengono aggiunti dopo chi era gia
in coda: prima conta il tempo di arrivo, poi l'ID. Per questo il solo ordine
alfabetico degli ID non viene applicato all'intera coda.

Esempio eseguito: al minuto 0 P1/P2 partono verso A e P3/P4 verso B.
Dopo un avanzamento, al minuto 1 le code sono A=[P1, P2] e B=[P3, P4].
Le basi non hanno ancora un occupante: e la fase degli arrivi, prima di
assegnare i servizi. Viaggi piu lunghi rimangono sull'arco fino all'arrivo;
raggiungere F non consuma il gettone e non completa la missione.

Verifica eseguita: ventuno test superati, sei nuovi sugli arrivi. Controllati
ritorno in S e nuova partenza immediata, durata esatta, ordine degli arrivi
simultanei e precedenza di chi attendeva, assenza di duplicati nella coda,
conservazione degli oggetti e confine temporale. L'esempio con quattro
pattuglie ha prodotto le code attese anche partendo in ordine diverso dagli ID.

Limiti: avanzamento e arrivi sono primitive del movimento, non un turno
completo. La funzione presuppone uno stato coerente, registra gli arrivi
alla scadenza e rifiuta avanzamenti successivi; non assegna ancora `timed_out`.
Al termine di questo passo, servizi, attesa volontaria e decisioni simultanee
atomiche erano ancora PROPOSTI.
Prossimo passo: assegnare le basi libere alle prime pattuglie in coda.

## 13. Prove - Avvio del servizio IMPLEMENTATO

`start_services` assegna ogni base libera alla prima pattuglia della sua
coda. La pattuglia viene rimossa dalla coda, diventa `SERVING` e resta nel
nodo della base; la base ne registra l'ID come occupante. Il nuovo campo
`service_end_time` contiene la fine prevista della prova corrente, distinta
da `finish_time`, che registrera il completamento effettivo della missione.
L'avvio non fa avanzare il tempo e non assegna ancora premi o prove completate.

Esempio verificato con le quattro pattuglie: dopo gli arrivi al minuto 1,
A serve P1 fino al minuto 3 e mantiene P2 in coda; B serve P3 fino al minuto 4
e mantiene P4 in coda. La posizione nella coda, non il solo ID, determina
chi inizia. `queue_arrival_time` resta disponibile anche durante il servizio
per ricostruire l'attesa precedente.

La funzione ricontrolla prerequisiti e oggetti richiesti prima degli avvii.
Raccoglie e verifica tutti i candidati prima di modificare lo stato, evitando
avvii parziali se un candidato e incoerente. Consuma gli oggetti indicati
da `consumed_items`: a F il gettone viene rimosso e la mappa resta.
Richiamare la funzione su una base occupata non riavvia la prova.

Verifica eseguita: trenta test superati, nove nuovi sull'avvio dei servizi.
Controllati esempio manuale al minuto 1, capacita, ordine della coda,
impossibilita di partire durante la prova, consumo una sola volta,
requisiti, stato invariato in caso di errore e confine temporale.

Limiti: e supportata solo capacita uno, come nella specifica; capacita
diverse vengono rifiutate esplicitamente. Alla scadenza non partono servizi;
prima della scadenza possono iniziare anche se finirebbero dopo il limite.
Al termine di questo passo, completamento, premi e timeout non erano ancora
gestiti. Il chiamante deve rispettare
l'ordine arrivi, decisioni, avvio dei servizi. Prossimo passo: completare
le prove all'istante previsto e liberare le basi.

## 14. Prove - Completamento del servizio IMPLEMENTATO

`advance_time` ora completa prima tutte le prove che terminano nel nuovo
minuto e poi registra gli arrivi. Al completamento assegna gli oggetti premio,
registra la base fra le prove concluse e libera la capacita. Dopo A o B la
pattuglia torna `IDLE` e puo partire nello stesso istante; dopo F diventa
`COMPLETED`, resta nella base e registra `finish_time`. I dati temporanei
di servizio e ingresso in coda vengono cancellati. La missione finale e
riconosciuta dall'ID F, come previsto per questo scenario fisso.

Esempio: P1 serve A nell'intervallo [1,3). Al minuto 2 non ha ancora il
gettone; al minuto 3 ottiene il gettone e completa A. Puo partire subito
verso S, mentre P2 puo iniziare A nello stesso minuto. I nuovi servizi
restano affidati a `start_services`, dopo le decisioni, per rispettare
l'ordine degli eventi fissato nella specifica.

Verifica eseguita: trentasei test superati, sei nuovi sui completamenti.
Controllati premi all'istante esatto, completamenti simultanei, arrivo
contemporaneo alla liberazione della base, precedenza della coda esistente,
completamento di F e divieto di ulteriori spostamenti. Una prova che termina
esattamente alla scadenza completa; una che terminerebbe dopo resta incompleta.

Un test esegue le partenze prescritte dell'intero esempio e confronta tutti
i dodici intervalli di servizio con la tabella manuale. I tempi finali sono
P1=14, P2=18, P3=12, P4=16 e le attese totali sono 2, 6, 0, 4 minuti.
A ogni minuto sono controllate unicita delle code e dei servizi, assenza di
sovrapposizione fra coda e servizio e conservazione di gettone e mappa per
ciascuna pattuglia. Alla fine tutte conservano la mappa e hanno consumato
il gettone. Le attese sono raccolte nel test, non da un modulo di metriche.

Limiti: la traccia usa decisioni prescritte e un ciclo nel test; non e una
politica AI o un confronto sperimentale. Al termine di questo passo chiusura,
timeout, attesa volontaria e decisioni simultanee atomiche erano ancora PROPOSTI.

## 15. Fine partita e timeout IMPLEMENTATI - 8 novembre 2026

Lo stato della partita e distinto dalla modalita di ogni pattuglia.
`GameStatus` puo essere `RUNNING`, `COMPLETED` (tutte concluse) o `TIMED_OUT`
(scadenza raggiunta con almeno una incompleta). `GameState.ended_at` registra
l'istante effettivo di chiusura; durante la partita e assente.

Alla fine di `advance_time`, dopo completamenti e arrivi, la funzione interna
`_finish_game_if_needed` controlla prima se tutte le pattuglie hanno completato
F. In tal caso chiude subito, anche prima della scadenza. Altrimenti, se e
raggiunta la scadenza, le pattuglie incomplete diventano `TIMED_OUT`, mentre
quelle concluse conservano modalita e tempo finale. L'ordine dei controlli
fa risultare riuscita una partita in cui tutte concludono proprio alla scadenza.

Per ogni pattuglia incompleta `mode_before_timeout` conserva la modalita
immediatamente prima del congelamento: libera, in viaggio, in coda o in prova.
Posizione, inventario, prove completate, tempi e riferimenti nelle basi restano
come fotografia finale. Una base con occupante nel resoconto di un timeout
non continua a servire: quel riferimento descrive chi la occupava alla chiusura.
Non si restituiscono gettoni e non si assegnano premi per servizi futuri.

Esempio verificato sulla traccia prescritta: con scadenza 20 la partita chiude
a 18; con scadenza 18 chiude ugualmente con tutte concluse. Con scadenza 17
P1, P3 e P4 sono concluse; P2 e `TIMED_OUT`, prima era `SERVING` in F,
con fine prevista 18 ma `finish_time` assente. Conserva la mappa e il gettone
resta consumato. Il completamento previsto al minuto 18 non viene eseguito.

Verifica eseguita: quarantadue test superati, sei nuovi e aggiornamento dei
test dei confini temporali. Oltre alla traccia sono controllati timeout nelle
quattro modalita non concluse, ricompense di A assegnate esattamente alla
scadenza prima del congelamento, chiusura anticipata e partita ancora attiva
quando una sola pattuglia ha completato. Le invarianti della traccia al timeout
usano la modalita precedente per interpretare la fotografia di code e occupanti.

Dopo la chiusura `start_move` e `advance_time` sollevano `ValueError` senza
modificare lo stato; `start_services` non fa nulla. Chiamate ripetute mantengono
anche i dati diagnostici del timeout. Questo e un blocco attraverso le API del
motore: le dataclass dello stato restano modificabili direttamente dal codice.
Nessuna dipendenza aggiunta e nessuna regola del gioco cambiata.

Limiti di questo passo: restano le ipotesi sulle configurazioni note e coerenti;
non e ancora presente un validatore generale. Al termine di questo passaggio,
attesa volontaria e decisioni simultanee atomiche erano ancora PROPOSTE.

## 16. Attesa volontaria IMPLEMENTATA - 8 novembre 2026

`Wait()` rappresenta l'azione di restare sul nodo per un minuto. Non ha campi,
perche la durata e fissa nella specifica. `start_wait`, in `simulator.py`,
controlla che la partita sia attiva e la pattuglia sia libera su un nodo,
non conclusa e abilitata a decidere. Poi modifica soltanto
`next_decision_time`, impostandolo al tempo corrente piu uno.

La modalita rimane `IDLE`: liberta dal viaggio o dal servizio e disponibilita
a prendere una decisione sono informazioni distinte. Durante quel minuto
un nuovo movimento o un'altra attesa sono rifiutati. La chiamata non fa
avanzare l'orologio; questo avviene con `advance_time`, come per i viaggi.

Esempio verificato: al minuto 0 P1 sceglie `Wait()` e resta in S, con prossima
decisione al minuto 1. P2 puo partire nello stesso istante verso A. Dopo
l'avanzamento, P1 puo decidere nuovamente e P2 entra in coda alla base.
Una pattuglia libera dopo A puo anche attendere li senza occupare il servizio:
la successiva pattuglia in coda puo iniziare la propria prova.

Verifica eseguita: cinquanta test superati, otto nuovi sull'attesa e
aggiornamento delle verifiche di stato chiuso. Controllati stato invariato
salvo la prossima decisione, blocco delle azioni premature, indipendenza delle
altre pattuglie, conservazione di risorse e prove, attesa su una base completata,
azioni rifiutate e attese ripetute fino al timeout. La traccia senza attese
prescritte mantiene i risultati originari.

L'attesa volontaria non inserisce in una coda e non riserva capacita. Non e
ancora calcolata come metrica dal motore: distinguere le durate nei risultati
sara compito della registrazione eventi prevista dal piano. La funzione
opera su una sola pattuglia; al termine di questo passo il turno completo era
ancora PROPOSTO. Nessuna nuova
dipendenza. Prossimo passo: raccolta delle decisioni da una fotografia comune,
validazione di tutto il gruppo e applicazione senza modifiche parziali.

## 17. Turno completo IMPLEMENTATO - 8 novembre 2026

`ready_patrol_ids` restituisce in ordine di ID le pattuglie libere su un nodo,
non concluse e abilitate a decidere nel minuto corrente. La funzione non
modifica lo stato. `step(state, decisions)` riceve un dizionario con una
azione `Move` o `Wait` per ciascuna di queste pattuglie, senza altre chiavi.
Chi raccoglie le decisioni deve leggere lo stesso stato prima della chiamata;
non sono ancora presenti politiche automatiche.

La validazione e separata dagli effetti. `_prepare_action` controlla ogni
scelta senza scrivere nello stato e prepara un `Travel` oppure conserva
`Wait`. Solo dopo che tutte le scelte sono valide `_apply_action` ne applica
gli effetti. Anche `start_move` e `start_wait` usano queste funzioni interne,
cosi le regole non sono duplicate. Non serve simulare azioni sullo stato
reale per scoprire se sono ammesse, ne ripristinare modifiche gia eseguite.

Il turno opera dopo completamenti e arrivi al tempo t: controlla copertura
e validita delle decisioni, le applica, avvia i servizi a t e infine avanza
di un minuto. Il risultato e lo stato dopo completamenti e arrivi a t+1,
prima delle nuove decisioni e dei nuovi avvii. Se nessuno deve decidere,
il dizionario deve essere vuoto: servizi e tempo procedono comunque.

Esempio: al minuto 0 le quattro mosse prescritte portano, con un turno,
al minuto 1 con P1/P2 in coda ad A e P3/P4 in coda a B. Il turno al minuto 1
riceve `{}`, avvia P1 e P3 proprio a 1 e restituisce lo stato al minuto 2.
Le fini previste restano 3 e 4: non e stato introdotto un minuto di ritardo.
Se invece P4 sceglie inizialmente F senza i prerequisiti, nessuna azione
del gruppo viene applicata, anche se P1, P2 e P3 avevano scelte valide.

Verifica eseguita: sessantuno test superati, undici nuovi. Controllati gruppi
incompleti o con chiavi aggiuntive, azioni non ammesse, pattuglie occupate,
attese e movimenti nello stesso turno, ordine degli eventi, stato chiuso e
indipendenza dall'ordine dei dizionari. Il controllo dei turni confronta
stato finale, tutti gli intervalli di servizio e attese con l'esecuzione tramite
primitive, alle scadenze 20, 18 e 17: risultati identici. Nessuna dipendenza aggiunta.

Limiti: l'assenza di effetti per decisioni non valide presuppone lo stato
coerente e lo scenario supportato; non e un ripristino generale per errori
su stati manipolati direttamente. Per condurre una partita usare `step`;
le primitive restano disponibili per verificare singole transizioni.
Al termine di questo passo il motore non sceglieva le strategie e non
registrava ancora gli eventi. Il passo successivo, ora descritto nella
sezione 18, riguarda la registrazione degli eventi per seguire una partita e
ricostruire le metriche senza dipendere dai dati temporanei dello stato.

## 18. Cronologia degli eventi IMPLEMENTATA - 10 novembre 2026

Motivo: lo stato corrente non conserva tutta la storia. Alla fine di una prova
si cancellano i tempi temporanei, ma per spiegare code e risultati servono
anche arrivi e avvii precedenti. Un evento registra un fatto gia avvenuto;
un'azione resta una richiesta che puo essere rifiutata.

`EventKind` identifica dieci tipi di fatto. `GameEvent`, immutabile, contiene
minuto, tipo e identificatori pertinenti: pattuglia, origine, destinazione,
base. I campi non usati restano assenti (`None`); per l'attesa volontaria
`origin` indica il nodo in cui si rimane. `GameState.events` e una lista
indipendente per ogni partita, inizialmente vuota, aggiornata dalle transizioni
del simulatore. Nessuna dipendenza o modulo di infrastruttura aggiunto.

Sono registrati partenza, arrivo, ingresso in coda, inizio attesa volontaria,
inizio e fine prova, completamento o timeout della pattuglia e chiusura del
gioco per completamento o timeout. Arrivo e ingresso in coda sono distinti:
il ritorno in S produce solo l'arrivo. Fine prova e completamento della
pattuglia sono distinti: solo F produce anche il secondo evento. Premi e
consumi restano effetti dei servizi secondo la configurazione, senza eventi
separati per ogni oggetto. L'attesa volontaria dura sempre un minuto.

La registrazione e nelle primitive effettive: anche `step` le usa, evitando
eventi duplicati. `_prepare_action` non registra nulla. Un gruppo di decisioni
rifiutato lascia invariata anche la cronologia. Il minuto indica quando;
la posizione nella lista distingue i fatti nello stesso istante: completamenti
(nell'ordine delle basi configurate), arrivi per ID, controllo di chiusura,
poi eventuali decisioni e avvii dei servizi tramite il turno successivo.
Per ogni arrivo in base l'ingresso in coda segue immediatamente l'arrivo.
I timeout delle pattuglie sono registrati per ID prima della chiusura globale.

Esempio: P1 parte da S al minuto 0, arriva in A ed entra in coda a 1,
inizia A a 1 e termina a 3. In B l'ingresso a 5 e l'avvio a 7 permettono
di ricavare due minuti di attesa. Con scadenza 17 la storia finisce con il
timeout di P2 e del gioco: il completamento previsto di F a 18 non e un fatto
avvenuto e non viene registrato.

Verifica eseguita: 70 test superati, nove nuovi e adeguamento delle due
verifiche dell'attesa alla presenza dell'evento. I test ricostruiscono dai
soli eventi i dodici servizi, le attese 2, 6, 0, 4 e i completamenti
14, 18, 12, 16; confermano venti partenze e venti arrivi, tempi non decrescenti
e chiusura unica. Primitive e turni producono anche cronologie identiche alle
scadenze 20, 18 e 17. Controllati eventi immutabili, liste indipendenti,
ordine degli eventi simultanei, assenza di duplicati, rifiuti senza effetti,
timeout nelle quattro condizioni incomplete e assenza di eventi dopo chiusura.
Regole e risultati del riferimento non sono cambiati.

Limiti: cronologia solo in memoria; la lista resta modificabile direttamente
dal chiamante. Non e un sistema di riproduzione integrale dello stato da eventi
ne un validatore generale: i campi pertinenti sono compilati dal simulatore,
senza controlli aggiuntivi su eventi costruiti manualmente. Modifiche dirette
allo stato non generano eventi. Restano le ipotesi sullo scenario coerente e
sulla capacita uno. Non sono ancora implementati metriche applicative,
salvataggio su file o stampa di una partita completa.
Prossimo passo proposto: mostrare la cronologia locale della traccia prescritta,
poi ricavarne un resoconto distinguendo viaggio, coda e attesa volontaria.

## 19. Esecuzione della partita prescritta IMPLEMENTATA - 10 novembre 2026

Motivo: eseguire l'esempio di SPEC.md fuori dai test, usando lo stesso motore.
`demo.py` contiene `run_prescribed_game`: crea lo stato di `deterministic_v1`,
legge le partenze prescritte per il minuto corrente e chiama `step` finche
la partita chiude. Restituisce lo stato finale, compresi gli eventi.
La stampa dei risultati e separata dalla funzione ed eseguita solo avviando
il modulo come programma. Importarlo non fa partire una partita.

Le decisioni restano distinte dalle regole di `scenarios.py`: al minuto 0
P1/P2 scelgono A e P3/P4 B. Nei minuti senza decisioni il gruppo e vuoto;
servizi e tempo procedono tramite il motore. Un errore nella sequenza viene
rifiutato da `step`, senza compensarlo con attese implicite.

Verifica eseguita: avviata la demo, ottenuti stato `completed`, chiusura a 18
e tempi P1=14, P2=18, P3=12, P4=16, come nel calcolo manuale.
Eseguiti nuovamente i 70 test esistenti: tutti superati. Nessuna dipendenza
aggiunta e nessuna modifica alle regole del simulatore.

Limiti: calendario fissato per questo esempio; non e una politica AI o un
esecutore per scenari arbitrari. Al termine di questo passo la demo stampava
solo i tempi finali, senza calcolare attese e occupazioni. La formattazione
degli eventi e il passo successivo, descritto nella sezione 20.

## 20. Cronologia leggibile IMPLEMENTATA - 10 novembre 2026

Motivo: seguire come si arriva ai tempi finali, rendendo visibili viaggi,
code e servizi senza interpretare le rappresentazioni Python degli eventi.
`format_event`, in `demo.py`, restituisce una frase italiana con minuto
per ciascuno dei dieci tipi di evento. Non modifica l'evento o lo stato.
La demo scorre `final_state.events` senza riordinarli e stampa le frasi
prima dei risultati finali. La presentazione rimane fuori dal simulatore.

Esempio: `[01] P1 arriva in A`, poi `[01] P1 entra in coda alla base A`
e `[01] P1 inizia la prova A`. Una coda con servizio immediato produce
comunque entrambi i fatti. La fine della prova F e il completamento della
missione sono mostrati separatamente, come nella cronologia interna.

Verifica eseguita: avviata la demo e controllata la cronologia di 81 eventi,
con chiusura a 18 e tempi finali invariati. Un controllo aggiuntivo ha
formattato anche una partita con attese fino al timeout: coperti tutti i
dieci tipi, minuti presenti e nessun campo assente mostrato come `None`.
Il confronto dello stato prima e dopo la formattazione conferma l'assenza
di modifiche. Eseguiti i 70 test esistenti: tutti superati.

Limiti: stampa a partita terminata, senza riproduzione animata o salvataggio;
la funzione presume eventi validi prodotti dal motore. Nessuna regola o
dipendenza cambiata. Prossimo passo: resoconto delle metriche con viaggio,
attesa in coda, attesa volontaria e occupazione delle basi distinti.

## 21. Metriche per pattuglia IMPLEMENTATE - 10 novembre 2026

Motivo: trasformare la cronologia in durate confrontabili, distinguendo
movimento, congestione, prove e attese scelte. `evaluation.py` legge gli
eventi a partita terminata; non aggiunge contatori al simulatore e non modifica
lo stato. `evaluate_patrols` restituisce un `PatrolMetrics` immutabile per ID,
con `travel_time`, `queue_wait_time`, `service_time`, `voluntary_wait_time`
e `finish_time`, assente per chi non conclude. La demo stampa questi valori.

Una sola scansione memorizza gli inizi di viaggio, coda e servizio; l'evento
di fine permette di sommare la differenza e rimuovere l'inizio pendente.
Gli intervalli ancora aperti contano solo fino a `ended_at`, senza usare
le fini future previste nello stato. `Wait` dura un minuto, limitato alla
chiusura; `PATROL_COMPLETED` fornisce l'istante finale. I contatori locali
sono modificabili durante il calcolo, ma il risultato restituito e immutabile.
Costo O(E + P) e memoria aggiuntiva O(P), per E eventi e P pattuglie;
nessun algoritmo di ricerca o budget sperimentale introdotto.

Esempio verificato: tutte impiegano 5 minuti in viaggio e 7 in servizio;
le code sono 2, 6, 0, 4 e le attese volontarie zero. Le somme sono i tempi
finali 14, 18, 12, 16. Con scadenza 17 P2 ha invece viaggio 5, coda 6 e
servizio 6: totale 17, con completamento assente. La prova finale iniziata
a 16 contribuisce per un solo minuto. Chi ha gia concluso non accumula
altro tempo mentre le altre pattuglie proseguono.

Verifica eseguita: 76 test superati, sei nuovi e due verifiche esistenti
estese alle metriche a scadenza 18 e 17. Controllati calcolo manuale,
valutazioni ripetute senza modifiche, risultati immutabili, timeout con
viaggio/coda/servizio interrotti, arrivo e fine servizio esattamente alla
scadenza, attesa su una base completata senza occupare il servizio e rifiuto
di partite ancora attive. Avviata la demo: tabella conforme al riferimento.

Limiti: si richiede una cronologia completa e coerente generata dal motore;
non e un validatore di log manipolati o troncati. Solo valutazione finale,
nessuna statistica durante la partita. La conservazione del tempo e verificata
nelle esecuzioni tramite turni completi, dove ogni scelta libera e esplicita:
chiamate manuali alle primitive che omettono decisioni possono lasciare tempi
liberi senza un evento `Wait`. Nessuna dipendenza o regola cambiata.
Prossimo passo: occupazione delle basi e statistiche complessive, includendo
sempre la quota di pattuglie concluse prima delle medie dei completamenti.

## 22. Occupazione e riepilogo IMPLEMENTATI - 10 novembre 2026

Motivo: confrontare l'intera partita tenendo visibili incompleti e congestione.
`evaluate_bases` associa inizi e fini dei servizi per base, limita gli
intervalli incompleti a `ended_at` e restituisce `BaseMetrics` con minuti
occupati e utilizzo. Conta solo il servizio, senza includere code o permanenza
dopo la prova. Per capacita uno l'utilizzo e `busy_time / ended_at`, essendo
la partenza al minuto zero; una durata nulla lascia il rapporto assente.

`evaluate_game` riusa le metriche individuali e delle basi e costruisce
`GameReport`, immutabile anche nelle raccolte di risultati, conservate come
tuple. Include concluse e quota di completamento, attesa totale e media su
tutte le pattuglie, media dei completamenti delle sole concluse. Con zero
completamenti la media e assente; ultimo completamento e divario sono definiti
solo quando tutte concludono. La demo mostra anche la quota non conclusa e
rappresenta i valori assenti con `--`, senza sostituirli con la scadenza.

Esempio verificato: 4/4 concluse, attesa totale 12 e media 3, completamento
medio 15, ultima conclusione 18 e divario 6. A e F sono occupate 8 minuti,
B 12: utilizzi 8/18, 12/18, 8/18. Il denominatore e 18 e non la scadenza 20.
A scadenza 17 concludono 3/4, la media dei completamenti e 14 e F conta
7 minuti, compresa la prova interrotta di P2. Ultimo completamento e divario
restano assenti: la media sulle tre concluse non significa partita piu rapida.

Verifica eseguita: 80 test superati, quattro nuovi e verifiche esistenti
estese. Controllati riferimento manuale, durata effettiva, servizio troncato,
arrivo/fine prova alla scadenza, zero completamenti, una sola pattuglia
conclusa (divario zero), assenza di modifiche e risultati immutabili.
La somma dei minuti occupati dalle basi coincide con il servizio totale delle
pattuglie, sia a completamento sia al timeout. Avviata la demo con resoconto.

Limiti: partita chiusa, almeno una pattuglia, cronologia completa e coerente,
basi con capacita uno e tempo iniziale zero. Non e un validatore generale,
ne una fitness o un confronto sperimentale fra strategie. Il resoconto usa
due scansioni degli eventi, una per pattuglie e una per basi; costo totale
O(E + P + B), memoria aggiuntiva O(P + B). Nessuna dipendenza o regola cambiata.
Prossimo passo: specificare la seconda mappa sintetica prima di implementare A*.

## 23. Movimento e ingresso distinti IMPLEMENTATI - 10 novembre 2026

Motivo: attraversare un luogo senza richiedere una prova, mantenendo separati
rete stradale e collocazione delle basi. `BaseConfig` ha ora `base_id` e
`node_id`; la missione finale e indicata da `GameConfig.final_base_id`.
`EnterBase(base_id)` richiede il servizio nel nodo corrente. La nuova stella
`explicit_entry_v1` colloca A in N1, B in N2 e F in N3; gli archi partono
da S e durano uno. Le prove mantengono le regole del riferimento.

`automatic_base_entry=False` lascia libera la pattuglia dopo l'arrivo:
puo ripartire, attendere o chiedere la prova, anche se ha appena attraversato
una base gia conclusa o di cui non possiede i requisiti. I requisiti si
controllano all'ingresso e nuovamente all'avvio del servizio. La modalita
automatica originaria resta esplicita nella configurazione `deterministic_v1`.

L'ingresso usa la scelta del turno e inserisce subito in coda, senza un
minuto aggiuntivo. Il servizio puo iniziare nello stesso istante, dopo tutte
le decisioni. `start_enter_base` e la primitiva senza avanzamento; `step`
valida insieme `Move`, `Wait`, `EnterBase` prima di applicarli. Il consumo
del token resta all'avvio effettivo di F, non alla richiesta.

La coda usa istante di richiesta e ID: stare sul nodo non concede priorita.
`queue_arrival_time` in questa modalita e l'istante di richiesta, distinto
dall'arrivo fisico. Si riusano `ARRIVED`, `QUEUE_ENTERED` e gli eventi dei
servizi; le metriche restano valide senza modifiche. La nuova specifica e
separata dalle regole originarie nella sezione 9 di SPEC.md.

Esempio eseguito: P1 parte da S a 0, arriva libera in N1 a 1 con A vuota;
sceglie `EnterBase("A")` a 1, inizia la prova a 1 e riceve il token a 3.
Non e stato aggiunto un minuto di servizio o di attesa.

Verifica eseguita: 93 test superati, 13 nuovi. Controllati transito anche
nel nodo finale, ripassaggio su basi concluse, prerequisiti e inventario,
rifiuti senza modifiche, ordine delle richieste, gruppi misti atomici e
indipendenza dall'ordine dei dizionari. Verificati due basi nello stesso nodo
selezionate per ID e una missione finale chiamata GOAL. Le rotte prescritte
con ingresso immediato producono resoconti identici nei due scenari alle
scadenze 20, 18 e 17. La demo originaria chiude ancora a 18 con gli stessi
tempi e occupazioni. Nessuna dipendenza aggiunta.

Limiti: configurazioni coerenti, capacita uno e al massimo una base per nodo
in modalita automatica; la modalita esplicita ammette basi condividenti un
nodo, con capacita indipendenti. Nessun abbandono della coda o interruzione
della prova. La nuova stella e un controllo del modello, senza coordinate,
percorsi alternativi, A* o strategie automatiche. Al termine di questo
passo la demo usava lo scenario automatico; il nuovo comportamento era
verificato dai test e dall'esempio locale. Prossimo passo: disegnare e
specificare la griglia.

## 24. Statistiche della partita esplicita IMPLEMENTATE - 10 novembre 2026

Motivo: rendere ripetibile fuori dai test una partita completa con `EnterBase`
e consultarne le statistiche. La demo permette di scegliere lo scenario;
`run_explicit_entry_game` segue gli ordini prescritti A-B-F per P1/P2 e
B-A-F per P3/P4. Usa gli ID dei nodi della configurazione, passa da S e
richiede l'ingresso appena raggiunge la base successiva. Riusa `step`,
registrazione eventi, `evaluate_game` e stampa del resoconto.

Verifica eseguita: avviata la nuova demo, ottenute 4/4 concluse a 18,
tempi 14, 18, 12, 16, code 2, 6, 0, 4, cinque minuti di viaggio e sette
di servizio per ciascuna, nessuna attesa volontaria. Media completamenti 15,
attesa media 3, divario 6; occupazioni A=8/18, B=12/18, F=8/18.
Risultati identici al riferimento perche le richieste sono immediate e le
rotte sono le stesse; l'ingresso esplicito permette anche scelte diverse,
che questa esecuzione non esplora.

Eseguita anche la demo originaria, rimasta il default. Tutti i 94 test
superati; il nuovo test verifica scenario esplicito, arrivi prima delle
richieste, posizione finale e uguaglianza del resoconto completo.
Nessuna regola o dipendenza cambiata. Limite: rotte prescritte sulla stella,
senza pianificazione di percorsi o confronto fra strategie. Prossimo passo:
specificare la griglia con percorsi alternativi.

## 25. Griglia di controllo PROPOSTA - 10 novembre 2026

Motivo: introdurre percorsi alternativi e un esempio spiegabile per A*,
mantenendo l'ingresso esplicito. SPEC_GRID.md propone `grid_v1`: nove nodi
N0-N8 in una griglia 3x3, dodici archi bidirezionali, partenza in N0,
A in N6, B in N2, F in N8. Durate, risorse e scadenza 20 restano quelle
delle stelle. La rete e sintetica e distinta dalle posizioni delle basi.

N4-N5 costa quattro, mentre N4-N1-N2-N5 costa tre: meno archi non implica
meno tempo. Gli archi superiori costano due e gli altri uno. La distanza
Manhattan con costo minimo uno e un'euristica proposta ammissibile e
consistente, perche ogni arco cambia una sola coordinata di una unita e
costa almeno uno. Coordinate e pesi non sono misure del quartiere dei Passi.

Verifica eseguita: controllo temporaneo dei dodici archi, delle 81 distanze,
degli otto percorsi di riferimento e delle 216 disuguaglianze di consistenza.
Il calcolo delle distanze usa Floyd-Warshall su nove nodi, con 729
aggiornamenti candidati; non e un benchmark o un algoritmo aggiunto al progetto.

La configurazione temporanea e stata anche passata al motore esistente con
movimenti e ingressi prescritti. A scadenza 20 concludono P1=15, P2=19,
P3=17; P4 e in servizio finale e non completa. Le code sono 0, 4, 0, 4,
la media dei completamenti e 17 e le occupazioni 8/20, 12/20, 7/20.
Una variante di confine a scadenza 21 conclude anche P4 a 21. La proposta
mantiene la scadenza 20; questa traccia non dimostra impossibilita per altre
scelte. Tutti i valori coincidono con le tabelle calcolate a mano.

Limiti al termine del passo: proposta documentale, senza modifiche ai
sorgenti o nuovi test permanenti. Il motore poteva eseguire la traccia
tramite singoli archi; factory e coordinate sono state aggiunte nel passo
successivo (sezione 26). La demo prescritta resta limitata alle stelle.
Ricerca dei percorsi e collegamento alle decisioni restano futuri.

## 26. Coordinate e configurazione grid_v1 IMPLEMENTATE - 10 novembre 2026

Motivo: portare nel codice i dati di SPEC_GRID.md, preparando la futura
euristica senza cambiare il significato del movimento. `NodePosition`
contiene ID del nodo e coordinate intere x/y in unita di griglia; e immutabile.
`GameConfig.node_positions` contiene una tupla di posizioni, vuota per default:
le due stelle continuano a funzionare senza coordinate. Gli ID dei nodi
restano stringhe, condivise da archi, posizioni e collocazione delle basi.

`grid_v1()` definisce nove posizioni, dodici archi e partenza in N0,
con A in N6, B in N2 e F in N8. Riusa dalla stella esplicita prove, premi,
consumi, pattuglie, scadenza 20 e missione finale F, cambiando i dati della
mappa. Le coordinate descrivono geometria; `Edge.travel_time` descrive costo.
Esempio: N4=(1,1), N5=(2,1), ma il collegamento diretto dura quattro minuti.

Verifica eseguita: 99 test superati, cinque nuovi sui dati della griglia.
Controllati coordinate complete e immutabili, stelle senza coordinate,
esatta corrispondenza dei dodici archi con la specifica, connessione di tutti
i nodi, adiacenza ortogonale, pesi positivi, prove invariate e stato iniziale.
Una partenza N4-N5 produce arrivo previsto a 4 ed e ancora in viaggio a 1:
la geometria non viene usata al posto del tempo configurato.

Limiti: coordinate intere sintetiche, configurazioni note senza validatore
generale. Nessuna modifica a simulatore, metriche o dipendenze. Non sono
stati aggiunti A*, un test permanente della partita completa sulla griglia
o una nuova opzione della demo. Prossimo passo: verificare stabilmente la
traccia di SPEC_GRID.md alle scadenze 20 e 21, prima della ricerca dei percorsi.

## 27. Euristica Manhattan IMPLEMENTATA - 11 novembre 2026

Motivo: fornire alla futura ricerca A* una stima motivata del tempo stradale
residuo. `heuristics.py` contiene `manhattan_heuristic(origin, goal)`, che
riceve due `NodePosition` e restituisce `abs(dx) + abs(dy)`. Il fattore
di conversione e un minuto per unita di griglia. La funzione e pura, non
modifica configurazione o partita e non dipende dalle code o dalle prove.
Esempi verificati: h(N0,N8)=4, h(N4,N5)=1, h(N6,N8)=2 e h(N5,N5)=0.
Per N4-N5 il costo minimo reale e 3: una stima inferiore resta utile e valida.

**Ammissibilita:** la stima non supera mai il costo minimo reale `h*`:
`0 <= h(n,g) <= h*(n,g)`. In grid_v1 ogni arco cambia una sola coordinata
di una unita e costa almeno un minuto. Un cammino non puo quindi richiedere
meno minuti della distanza Manhattan tra i suoi estremi.

**Consistenza:** per ogni arco u-v e obiettivo g vale
`h(u,g) <= cost(u,v) + h(v,g)`, con `h(g,g)=0`. La disuguaglianza triangolare
della distanza Manhattan `d1` fornisce la dimostrazione:

```text
h(u,g) <= d1(u,v) + h(v,g)
        = 1 + h(v,g)
       <= cost(u,v) + h(v,g)
```

Sommando lungo un cammino fino a g si ottiene anche l'ammissibilita.
Le proprieta dipendono dai collegamenti ortogonali e dai pesi almeno uno;
vanno ricontrollate su mappe diverse o con scorciatoie.

**Completezza:** e una proprieta dell'algoritmo di ricerca: se esiste un
percorso, la ricerca lo trova. Non si attribuisce all'euristica. Sulla nostra
mappa finita e con costi positivi, una corretta ricerca A* con gestione dei
nodi ripetuti e senza interruzioni per budget e completa; le condizioni
andranno rispettate e verificate nell'implementazione. La consistenza e
l'ammissibilita motivano la scelta della stima per ottenere percorsi ottimi.
La completezza nella ricerca di un percorso non garantisce che tutte le
pattuglie possano concludere il gioco entro la scadenza.

Verifica eseguita: 102 test superati, tre nuovi. Controllati esempi manuali,
non negativita, zero sull'obiettivo, ammissibilita su tutte le 81 coppie di
nodi rispetto a distanze minime calcolate con Floyd-Warshall nei test usando
solo i pesi degli archi, senza stime geometriche, e consistenza sulle 216 combinazioni di arco,
verso e obiettivo. Il riferimento usa nove nodi e 729 aggiornamenti candidati;
non e un confronto prestazionale. Eseguita anche una chiamata diretta sui
quattro esempi numerici riportati sopra.

Limiti: costo e memoria costanti per una coppia di coordinate; la funzione
non valida il grafo e non fornisce garanzie per coordinate o pesi arbitrari.
Le stelle non hanno coordinate. Al termine di questo passo A*, integrazione
con i movimenti e test permanente della traccia completa restavano futuri;
sono aggiunti nella sezione 28. Nessuna regola del simulatore o dipendenza cambiata.

## 28. A* e decisioni di movimento IMPLEMENTATI - 11 novembre 2026

Motivo: sostituire l'elenco manuale delle mosse con una ricerca del percorso
minimo verso una base scelta, mantenendo separati il problema stradale e la
strategia di gioco. A* minimizza i minuti di viaggio, non il completamento
della partita: non considera code, prove, inventari o scadenza nel suo costo.

`pathfinding.py` contiene `astar_path(config, start, goal)`. Restituisce un
`PathResult` immutabile con nodi inclusi gli estremi, costo totale, numero
di nodi espansi ed euristica usata. Un nodo e contato quando si esaminano i
suoi vicini; l'obiettivo non e contato. Se origine e destinazione coincidono,
il percorso contiene un nodo e costa zero; se non c'e percorso restituisce
`None`. Nodi sconosciuti, duplicati, archi duplicati o con estremi sconosciuti,
pesi non interi positivi e coordinate presenti ma incomplete sono rifiutati.
Non e un validatore delle regole delle basi e non modifica la configurazione.

La frontiera e un heap ordinato per `f(n)=g(n)+h(n)`: `g` e il miglior costo
trovato dall'origine, `h` stima quello residuo. Ogni miglioramento aggiorna
costo e predecessore; le vecchie voci dell'heap vengono ignorate. Quando si
estrae l'obiettivo si ricostruisce il percorso risalendo i predecessori.
Gli spareggi usano l'ID del nodo, i vicini sono esaminati per ID e a parita
di costo si conserva il primo predecessore: il risultato e riproducibile.

Manhattan e usata solo con coordinate complete e se per ogni arco u-v vale
`cost(u,v) >= d1(u,v)`. Per disuguaglianza triangolare questa condizione
garantisce `h(u,g) <= cost(u,v) + h(v,g)`. Senza coordinate, o se anche un
arco viola la condizione, tutta la ricerca usa `h=0`, equivalente a Dijkstra.
Quindi sulle stelle non si inventano coordinate. Una scorciatoia incompatibile
con Manhattan non causa una stima scorretta e non viene eliminata dalla mappa.
Con grafo finito, pesi positivi e questa stima consistente, A* e completo e
restituisce un percorso di costo minimo. Non garantisce la conclusione del gioco.

Esempio: da N4 a N5 l'arco diretto costa 4; A* restituisce N4-N1-N2-N5,
con costo `1+1+1=3`, usando Manhattan. La stima iniziale e 1, non il costo
del percorso effettivo. La ricerca trova quindi il giro piu veloce anche
se richiede piu archi.

In `demo.py`, `run_astar_game(config)` mantiene A-B-F per P1/P2 e B-A-F per
P3/P4. Per ogni pattuglia libera, alla destinazione sceglie `EnterBase`;
altrimenti cerca il percorso e passa soltanto `Move(path.nodes[1])` a `step`.
L'orologio, la durata degli archi, le code e gli eventi restano competenza
del simulatore. Il percorso e ricalcolato a ogni nodo libero, senza cache.
Una destinazione irraggiungibile interrompe la demo con errore esplicito:
non si inventa una strategia di recupero. La demo richiede ingresso esplicito
e gli ordini prescritti per gli ID P1-P4, le basi A/B/F e finale F; non e
ancora un esecutore generale di politiche. La stella automatica resta invariata.

Verifica eseguita: **113 test superati**, 11 nuovi. Nove test controllano
il caso manuale N4-N5, tutte le 81 coppie della griglia rispetto a Dijkstra
indipendente senza heap o euristica, validita degli archi e somma dei costi,
origine uguale all'obiettivo, destinazione isolata, spareggi indipendenti
dall'ordine dei dati, arrivi migliorati e voci obsolete, input rifiutati e
assenza di modifiche. Una scorciatoia N0-N8 da un minuto impone `h=0` e
consente ancora di trovare il vero minimo. Due test rendono permanente la
traccia manuale con invarianti di code, occupanti e risorse, e confrontano
servizi e resoconti con la demo A* alle scadenze 20 e 21.

Eseguita la demo della griglia: timeout a 20, concluse P1=15, P2=19, P3=17;
P4 resta in F, con fine prevista 21. Viaggi 8, 8, 10, 10; code 0, 4, 0, 4;
servizi osservati 7, 7, 7, 6. Attesa media 2, media delle concluse 17;
occupazioni A=8/20, B=12/20, F=7/20, come nel calcolo manuale. A scadenza
21 i test verificano tutte concluse, media 18 e divario 6. La scadenza reale
resta 20: non e stata allungata per migliorare il risultato. Le regressioni
delle stelle continuano a passare. Nessuna dipendenza o regola cambiata.

Budget e limiti: nessun arresto anticipato per tempo o numero di espansioni;
si termina estraendo l'obiettivo o esaurendo la frontiera. Con V nodi ed E
archi di un grafo semplice, costo O((V+E) log V) e memoria O(V+E), includendo
adiacenze e heap. Il conteggio delle espansioni non e un benchmark. Ricostruire
il grafo e ricalcolare il percorso a ogni nodo e accettabile per nove nodi;
eventuali ottimizzazioni andranno motivate su mappe piu grandi. Prossimo passo
proposto: definire una prima politica di scelta delle basi, con azioni
ammissibili, criterio e spareggi espliciti, prima di confrontare strategie.

## 29. Ripresa e prossimi incrementi PROPOSTI - 19 novembre 2026

Verifica dello stato: riletti documenti e codice, rieseguiti tutti i 113 test,
superati, ed eseguita la demo `grid_v1`. Confermati timeout a 20, tre concluse
con tempi 15, 19, 17 e P4 ancora in servizio finale. Nessun nuovo algoritmo
implementato in questa ripresa. Il percorso stradale e automatico, ma la
sequenza delle basi e ancora prescritta in `demo.run_astar_game`.

Il prossimo traguardo proposto e una partita con scelta autonoma delle basi,
riusando A*, motore ed eventi. Scomposizione:

1. Definire le basi candidate: non completate, con prerequisiti e oggetti
   posseduti, raggiungibili dalla posizione corrente. Essere candidate a una
   visita non significa poter eseguire subito `EnterBase`: serve essere nel
   nodo della prova. La base occupata resta candidata, con possibile coda.
2. Specificare una prima greedy: minimizzare viaggio minimo piu durata della
   prova, ignorando inizialmente le code; spareggio per ID. In N0, A costa
   2+2=4 e B costa 2+3=5; F e esclusa per requisiti mancanti. E un criterio
   locale spiegabile, senza garanzia di ottimo sull'intera missione.
3. Separare scelta ed esecuzione: mantenere la destinazione fino all'ingresso,
   usare A* per i `Move`, poi `EnterBase`, e scegliere di nuovo dopo la prova.
   Fissare anche il comportamento in assenza di candidate. Verificare prima
   che un esecutore comune riproduca la sequenza prescritta esistente.
4. Aggiungere politica casuale con seed e criterio che stimi le code, quindi
   confrontare completamenti, tempi, attese e costo di calcolo sullo stesso
   scenario. Nessuna modifica delle regole per favorire una politica.

Primo incremento da discutere e implementare: il contratto e il calcolo delle
basi candidate, con esempi e test mirati. MCTS, ricerca di configurazioni e
istanza completa dei Passi restano traguardi successivi del piano, non parte
di questo incremento. Prima di MCTS serviranno ricompensa, modello delle
altre pattuglie e budget espliciti. Prima dei confronti finali serviranno
scenari distinti da quelli di sviluppo: la sola griglia non basta a stabilire
quale politica sia generalmente migliore.

## 30. Basi candidate IMPLEMENTATE - 19 novembre 2026

Motivo: prima di scegliere una destinazione serve distinguere le alternative
attualmente ammissibili. `decisions.candidate_bases(state, patrol_id)` restituisce
una tupla di `BaseConfig` ordinate per ID. Include solo basi non completate,
con prerequisiti e oggetti posseduti, raggiungibili tramite A* dal nodo corrente.
Il controllo dei requisiti gia nel simulatore e stato spostato senza cambiarlo
in `rules.check_base_requirements`: motore e selezione usano la stessa funzione.
La selezione intercetta il rifiuto dei requisiti e prosegue con la base successiva;
gli errori della mappa rilevati da A* non vengono nascosti.

La funzione richiede ingresso esplicito: in modalita automatica un percorso
potrebbe attraversare prove che impongono servizi o requisiti intermedi.
Una pattuglia sconosciuta o la modalita automatica producono `ValueError`.
Per una pattuglia nota che non puo decidere, anche a partita chiusa, restituisce
una tupla vuota, usando `ready_patrol_ids` del motore. Non modifica stato,
inventari, code o eventi. Essere gia nel nodo di una base non avvia l'ingresso;
la base resta candidata anche se occupata. Non viene ancora scelta una base.

Esempio eseguito sul motore con una sola pattuglia e ingresso esplicito nella
griglia: a 0 le candidate sono A e B; dopo il servizio A, a 4, resta B; dopo
il servizio B, a 11, resta F. Il token e la map sono stati ottenuti dai servizi
reali. Nei test, rimuovere uno dei due oggetti esclude F anche con A e B concluse.

Verifica eseguita: 121 test superati, otto nuovi. Controllati ordine stabile,
assenza di effetti, progressi e inventario, pattuglia in viaggio, in attesa
volontaria, in coda o in servizio, chiusura per completamento o timeout,
destinazione isolata, transito attraverso F senza requisiti, base occupata
e base nel nodo corrente, input rifiutati e scadenza. Le regressioni verificano
che spostare il controllo condiviso non alteri le regole del motore.

Limiti: configurazioni coerenti e ingresso esplicito. Nessun filtro su durata,
coda o possibilita di completare prima della scadenza: questi sono criteri
della politica, non requisiti della prova. Al piu una ricerca A* per base
con requisiti soddisfatti, senza cache o limite anticipato; i percorsi non
sono conservati. Il costo cresce fino a B ricerche per B basi, oltre agli
ordinamenti; accettabile sul caso piccolo, non un benchmark. Demo e ordine
prescritto restano invariati. Prossimo passo: esaminare insieme la funzione,
poi implementare separatamente il criterio greedy viaggio piu durata.

## 31. Scelta greedy IMPLEMENTATA - 19 novembre 2026

Motivo: introdurre una prima regola semplice per scegliere fra le basi
candidate, prima di affrontare code previste e ricerca su piu decisioni.
`decisions.choose_greedy_base(state, patrol_id)` restituisce la `BaseConfig`
con punteggio minimo `costo del percorso minimo + durata della prova`.
Si usa `path.cost` di A*, non l'euristica Manhattan: la stima geometrica
puo essere inferiore al tempo effettivo e non basta a confrontare le alternative.

La funzione ottiene le candidate, calcola il percorso per ciascuna e confronta
la coppia `(path.cost + base.duration, base.base_id)`: prima il tempo, poi
l'ID in caso di parita. Restituisce `None` senza candidate, anche quando la
pattuglia non puo decidere; mantiene i rifiuti della selezione per ID sconosciuto
o ingresso automatico. Non modifica stato o eventi e non conserva una destinazione.

Esempio eseguito sullo stato iniziale della griglia: A ha viaggio 2 e servizio
2, punteggio 4; B ha viaggio 2 e servizio 3, punteggio 5. La funzione sceglie
A, lasciando tempo zero e cronologia vuota. F e esclusa dal filtro dei requisiti.
Nei test un caso separato da N4 confronta A in N5 e B in N6, entrambe di
durata 2: il costo stradale porta a B (4 contro 5), mentre usare direttamente
Manhattan porterebbe erroneamente ad A (3 contro 4).

Verifica eseguita: 128 test superati, sette nuovi. Controllati scelta iniziale
e assenza di effetti, preferenza per una base piu lontana ma con prova piu
breve, uso del costo stradale, spareggi indipendenti dall'ordine dei dati,
prove gia completate e oggetti mancanti, destinazione irraggiungibile,
pattuglia non disponibile e richieste non valide. I casi sintetici dei test
non modificano le regole degli scenari di riferimento.

Limiti: criterio locale, senza code, conseguenze sulle altre pattuglie,
prerequisiti futuri o verifica della conclusione entro la scadenza. Una scelta
ottima del percorso non rende ottimo l'ordine delle prove. Il selettore non
e ancora collegato alla demo: le partite restano a ordine prescritto, senza
nuovi risultati sperimentali. Nessuna modifica a motore o dipendenze.
La chiamata esegue al piu due ricerche A* per base: una per raggiungibilita
nel filtro e una per il punteggio. E una scelta di semplicita sul caso piccolo,
senza cache o arresti anticipati, non un'ottimizzazione prestazionale.
Prossimo passo: esecutore comune con destinazione mantenuta fino all'ingresso,
prima verificato sulla sequenza prescritta e poi collegato alla greedy;
va fissato anche il comportamento quando il selettore restituisce `None`.

## 32. Due criteri di scelta IMPLEMENTATI; confronto sperimentale PROPOSTO

19 novembre 2026. Manteniamo due riferimenti espliciti:

| Funzione | Criterio | Uso della durata |
| --- | --- | --- |
| `choose_nearest_base` | Minimo costo stradale A*, poi ID | Ignorata |
| `choose_greedy_base` | Minimo costo stradale A* piu durata, poi ID | Nota e usata |

Entrambe usano lo stesso filtro delle candidate e lo stesso confronto in
`_choose_base`, con parametro interno `include_service_duration`. Restituiscono
una `BaseConfig` o `None`, senza effetti. La seconda mantiene il nome esistente
per non cambiare le chiamate precedenti. Entrambe ignorano code e prove future.
Non sono ancora collegate alla demo o a un esecutore generale.

Verifica eseguita: 131 test superati, tre nuovi e due casi esistenti estesi.
Controllati indipendenza della vicinanza dalle durate, spareggi e assenza di
effetti, costo A* anziche geometria, base nel nodo corrente, requisiti,
indisponibilita e input non validi. Eseguite anche due chiamate di confronto:
in `grid_v1` entrambe scelgono A; nella variante sintetica con A a distanza
1 e durata 10, B a distanza 2 e durata 3, la vicinanza sceglie A e la greedy
con durata B. Lo scenario di riferimento e invariato. Questo e un esempio
di decisione, non una misura di prestazione su partite complete.

**Limite sulle informazioni:** la vicinanza ignora la durata nel punteggio,
ma riceve ancora il `GameState` completo e restituisce una configurazione
che contiene anche la durata. Non e implementata una vista che nasconda le
informazioni alle politiche. Prima di esperimenti con durate sconosciute,
e soprattutto di MCTS, vanno definiti osservazioni consentite, eventuali
stime e apprendimento. Cambiare insieme informazione usata e criterio non
isola da solo l'effetto della conoscenza sulla qualita delle decisioni.

**Confronto futuro, incluso lo scenario realistico:** prevedere un registro
locale per esperimento con versione e parametri dello scenario, politica
per pattuglia, criterio e informazioni disponibili, eventuali seed e budget
computazionali, oltre al `GameReport` gia calcolato. Conservare completamenti
e timeout, tempi, code e occupazione delle basi, e misurare il costo di calcolo.
Questo registro non e ancora implementato; `evaluation.py` resta invariato.
Entrambi i criteri andranno valutati sullo stesso scenario a condizioni uguali,
anche quando producono risultati identici o peggiori. Nessuna preferenza e
stata stabilita sulla base della sola griglia. Scenario realistico e misure
dei Passi restano futuri. Il costo di selezione resta al piu due ricerche A*
per base candidata, senza cache o arresti anticipati. Prossimo passo:
esecutore comune verificato con sequenza prescritta, poi con entrambi i criteri.

## 33. Piano di lavoro per il 22 novembre 2026 — PROPOSTO

Verifica iniziale eseguita oggi. Tutti i 131 test passano. In `decisions.py`
le due politiche scelgono una base per una pattuglia. In `demo.run_astar_game`
la destinazione proviene ancora dalla sequenza prescritta. L'obiettivo della
giornata è eseguire una partita completa con ciascuna politica su `grid_v1`.

| Passo | Lavoro proposto | Verifica prevista |
| --- | --- | --- |
| 1. Seguire P1 sulla carta | Una pattuglia libera sceglie la destinazione e la mantiene fino a `EnterBase`. Dopo la prova può scegliere di nuovo. Se il selettore restituisce `None`, proponiamo `Wait()` per un minuto e una nuova valutazione. | Per A in N6, P1 parte da N0, passa per N3, chiede l'ingresso al minuto 2. Se A è libera, completa al minuto 4. La scelta della base avviene una sola volta lungo il tragitto. |
| 2. Estrarre l'esecutore comune | Raccogliere le azioni delle pattuglie pronte sullo stesso stato e passarle insieme a `step`. Usare per primo il selettore con gli ordini prescritti. | Sulla griglia ritrovare servizi e resoconto della traccia manuale. A scadenza 20 concludono P1 a 15, P2 a 19 e P3 a 17. Nel controllo a scadenza 21 conclude anche P4 a 21. |
| 3. Collegare le due politiche | Eseguire due partite della demo con identica configurazione e scadenza 20. In ciascuna tutte le pattuglie adottano lo stesso criterio. | Annotare criterio, prime destinazioni, quota conclusa, attesa totale e tempo medio delle sole concluse. Verificare eventuali differenze o coincidenze sugli eventi. |

Il passo 2 è un punto di arresto verificabile per una sessione breve. Per il
passo 3 ci aspettiamo la stessa prima scelta sulla griglia. La variante sintetica
della sezione 32 offre un controllo aggiuntivo in cui i criteri divergono.
Il confronto sul quartiere dei Passi e la definizione delle informazioni
visibili alle pattuglie restano obiettivi successivi.

## 34. Esecutore comune e verifica su griglia — 22 novembre 2026

**Implementato.** In `runner.run_game` un dizionario associa a ogni pattuglia
la base scelta fino alla richiesta di ingresso. A ogni incrocio A* indica il
prossimo arco. Raggiunta la base, l'esecutore richiede `EnterBase`. La pattuglia
torna a scegliere dopo il servizio. Se il selettore restituisce `None`, attende
un minuto e riprova. L'esecutore raccoglie tutte le azioni prima di chiamare
`step`. Il selettore riceve lo stato corrente e deve usarlo in sola lettura.

**Verificato.** P1 sceglie A a 0, arriva in N3 a 1 e in N6 a 2, inizia A a 2
e viene consultata di nuovo a 4. I 133 test superati includono la memoria della
destinazione, la nuova scelta dopo un'attesa e il confronto con il riferimento
manuale alle scadenze 20 e 21.

Partite eseguite su `grid_v1`, con quattro pattuglie e scadenza 20.

| Criterio | Prima base (P1-P4) | Concluse | Minuti totali in coda | Fine media delle concluse |
| --- | --- | --- | ---: | ---: |
| Prescritto | A, A, B, B | 3/4 | 8 | 17 |
| Vicinanza | A, A, A, A | 2/4 | 18 | 16,5 |
| Viaggio più durata | A, A, A, A | 2/4 | 18 | 16,5 |

Le due politiche producono gli stessi eventi. Tutte le pattuglie chiedono A a 2
e la capacità è uno. Solo P1 e P2 concludono, a 15 e 18. La media 16,5 riguarda
quindi due pattuglie. La differenza fra i criteri resta da misurare su scenari
con alternative diverse. Il prossimo controllo proposto è una partita completa
sulla variante sintetica della sezione 32, dove le prime scelte divergono.

## 35. Politica casuale implementata e regola proposta per la coda visibile

22 novembre 2026. La politica casuale offre un riferimento per valutare
quanto conta il criterio di scelta della destinazione. In `decisions.py`,
`make_random_selector(seed)` crea un generatore locale per la partita.
Ogni pattuglia estrae con uguale probabilità una delle proprie basi candidate
quando deve scegliere una destinazione. Il percorso segue A* e l'esecutore
mantiene la scelta fino all'ingresso. Con zero candidate si attende un minuto.

**Verifica.** Su `grid_v1`, con seme 0, P1-P4 scelgono rispettivamente
B, B, A, B. Entro il minuto 20 concludono 2 pattuglie su 4 e l'attesa totale
è 14 minuti. Un test riproduce l'intera cronologia ripartendo dal seme 0.
La suite conta 135 test superati. Il confronto sperimentale richiederà una
serie di semi fissata prima delle prove.

**Proposta per la coda.** Quando una pattuglia valuta una base, la penalità
può crescere con il numero di pattuglie che vede già in attesa. All'inizio,
con tutte le code vuote, il contributo vale zero. Il motore distingue chi è
in servizio da chi aspetta e raccoglie le scelte simultanee prima di applicarle.
Resta da concordare da quali nodi la fila è visibile, quanto pesa ciascuna
pattuglia in attesa e se si può riconsiderare la meta osservando la fila
all'arrivo, prima di scegliere `EnterBase`.

## 36. Quando una pattuglia può cambiare idea — 22 novembre 2026

**Regola concordata, da implementare.** Nel gioco reale una pattuglia può
vedere la fila sul posto, scegliere un'altra base oppure lasciare una fila
in cui sta già aspettando. La sezione 11 di SPEC.md registra la regola.
Per una politica che stima l'attesa, due pattuglie davanti contano anche
quando nessuno è dietro. Aggiungere persone dietro aumenta la lunghezza
visibile, ma lascia uguale il tempo necessario per arrivare al proprio turno.

Il controllo del codice mostra che oggi il runner invia `EnterBase` quando
raggiunge la meta e il motore raccoglie decisioni solo dalle pattuglie libere.
Primo caso da verificare nel prossimo incremento: una pattuglia entra a 2,
lascia a 5, conserva 3 minuti di attesa nel resoconto e perde la precedenza.
Resta da fissare quando può partire verso un'altra base rispetto all'uscita.

## 37. Uscire dalla fila e ripartire nello stesso minuto — implementato

Negli scenari a ingresso esplicito, `LeaveQueue("A", Move("N3"))` rinuncia
al posto e imbocca l'arco nello stesso turno. Uscita e azione successiva
sono validate insieme. Chi resta conserva la precedenza e il servizio in
corso continua. L'evento `QUEUE_LEFT` chiude il conteggio dell'attesa anche
quando la prova viene abbandonata. Il runner accetta una funzione facoltativa
`reconsider` per indicare un'altra base all'arrivo o durante l'attesa.

**Verifica del caso manuale.** Su una variante della griglia con prova A di
3 minuti, P2 entra in fila a 2. A 5 finisce il servizio di P1. P2 esce e
parte verso N3 nello stesso istante, P3 inizia A. P2 ha atteso 3 minuti.
In una verifica di rientro torna in fila a 7 dietro P4. Al timeout a 9
il resoconto di P2 somma 5 minuti di coda e 4 di viaggio. Tutti i 138 test
passano, inclusi il cambio di meta prima dell'ingresso e i rifiuti senza effetti.

**Stato delle strategie.** La demo esegue l'ordine prescritto e le politiche
vicinanza, viaggio più durata e casuale con seme. A* calcola i percorsi.
La politica sensibile alla coda resta da formalizzare e implementare. Il
prossimo passo è stabilire su un caso manuale quale attesa osservata renda
conveniente andarsene. MCTS e ricerca di configurazioni restano nel piano.

## 38. Politica sensibile alla coda — implementata

La pattuglia confronta i minuti da adesso al completamento della prossima
prova. Assume di conoscere le durate e di poter chiedere al capo base quanto
manca. Sul posto somma il servizio residuo, il lavoro delle pattuglie davanti
e la propria prova. Un arrivo in fondo lascia intatta la precedenza di chi
sta già aspettando. Per un'altra base aggiunge il viaggio A* e usa l'attesa
visibile se è nello stesso nodo. Per un nodo lontano assume ottimisticamente
zero attesa. Cambia meta solo con un vantaggio stretto. La decisione usa le
file presenti prima del turno, quindi più pattuglie possono cambiare insieme.

**Esempio verificato.** In una variante di test con A di 3 minuti, a t=3
il servizio di P1 ha 2 minuti residui. P2, P3 e P4 prevedono di finire A
fra 5, 8 e 11 minuti. B richiede 4 di viaggio e 3 di prova. P2 resta,
P3 e P4 partono. Questo confronto misura la convenienza locale stimata:
le due pattuglie potrebbero poi contendersi B.

**Verifica e limiti.** Su `grid_v1` originale la demo `queue` conclude
2/4, con 18 minuti totali di coda, media delle concluse 16,5 e zero uscite.
141 test superati. La politica usa al più una ricerca A* per base con
requisiti soddisfatti a ogni valutazione. Con tempi esatti e fila stabile,
aspettare avvicina il proprio turno. Un ritardo imprevisto o un aggiornamento
riferito dal capo potrebbero invertire la scelta in un gioco reale.
Durate incerte e aggiornamenti delle stime richiederebbero un modello futuro.
Il prossimo confronto riguarda le diverse politiche sullo stesso secondo scenario.

## 39. Primo MCTS — proposta di contratto, 22 novembre 2026

Il motore, A*, le quattro politiche e l'esecutore forniscono la base per
iniziare MCTS. Verifica di ripresa: 141 test superati. La prima versione
proposta decide la prossima base per una pattuglia libera. Le alternative
sono le basi candidate attuali; senza alternative l'esecutore attende.
Mantenere la destinazione fino all'ingresso segue il protocollo delle
politiche nearest e greedy. La riconsiderazione della fila sara un'estensione.

La ricerca deve proseguire dalla situazione corrente, comprendendo tempo,
posizioni, code, inventari, servizi e destinazioni gia fissate nel modello
delle altre pattuglie. Oggi il runner conserva le mete in una variabile
locale e run_game crea sempre una partita da zero. Il primo incremento
necessario e rendere verificabile la prosecuzione su una copia indipendente,
con un modello esplicito delle mete e del comportamento altrui. Qualunque
simulazione di ricerca deve lasciare intatta la partita reale.

Per il primo esperimento proponiamo durate e stato del motore noti,
altre pattuglie simulate con greedy viaggio piu durata, e rollout casuale
della pattuglia valutata dopo le scelte dell'albero. Le scelte simultanee
vanno raccolte sullo stesso stato prima di step. Le ipotesi sulle intenzioni
altrui devono essere esplicite prima di confronti con altre politiche.

Obiettivo proposto: completare la missione della pattuglia il prima possibile.
Con t0 istante della decisione e D scadenza, una ricompensa limitata e
R = 1 - (finish_time - t0)/(D - t0 + 1) se conclude, R = 0 al timeout.
Cosi ogni completamento entro D precede un fallimento, e finire prima vale
di piu. Tutti i timeout hanno uguale ricompensa: in scenari difficili questo
puo dare poco segnale e andra valutato senza adattare il criterio ai risultati.

Scomposizione proposta: prima copia e prosecuzione verificata; poi un rollout
completo e la ricompensa; infine nodi, selezione UCT, espansione,
rollout e aggiornamento delle statistiche. La sola media di simulazioni
indipendenti per ogni prima mossa sarebbe Monte Carlo senza albero.
Budget iniziale proposto di 100 iterazioni per decisione, seme 0 e orizzonte
fino a chiusura o completamento della pattuglia valutata. Registrare anche
tempo di calcolo e turni simulati. La griglia serve per correttezza e per
tracce spiegabili; un secondo scenario con piu scelte servira a valutare
la qualita della ricerca. Contratto e budget restano proposti.

## 40. Copia e prosecuzione della partita IMPLEMENTATE — 22 novembre 2026

Motivo: una ricerca deve poter esplorare il futuro partendo da un istante
intermedio. Il fatto che P1 si trovi in N3 non descrive completamente il
comportamento dell'esecutore: bisogna conservare anche la destinazione scelta.
In `runner.py`, `RunState` raccoglie `game` (il GameState) e `targets`
(destinazioni delle pattuglie che le hanno gia scelte). La copia viene fatta
fra due turni completi, prima delle decisioni del minuto corrente.

`create_run` inizializza questa coppia. `advance_run` esegue un solo turno,
usando A*, i selettori e `step` come prima. Prepara le nuove mete in un
dizionario temporaneo e le conserva solo dopo il successo di `step`.
`clone_run` usa `deepcopy` per copiare stato, inventari, code, eventi e mete.
`continue_run` modifica l'esecuzione ricevuta, fino alla chiusura, e ne
restituisce il GameState finale. `run_game` riusa questi passaggi dall'istante zero.

Esempio reale con greedy su grid_v1: a 5 P1 e in N3 con token e destinazione
B, P2 e in servizio ad A e P3/P4 sono in fila. La copia prosegue fino a 20,
con due pattuglie concluse. La sorgente resta a 5, con gli stessi oggetti,
eventi e destinazioni. Queste mete rappresentano impegni dell'esecutore.
La disponibilita di tali informazioni per il futuro MCTS e un'ipotesi da
esplicitare insieme al modello delle altre pattuglie.

Verifiche: 147 test superati, sei nuovi. Le riprese a 1, 3, 5, 10 e 20
producono eventi e resoconti identici alle esecuzioni continue con greedy
e politica di coda. Un viaggio di tre minuti conserva arrivo e meta nella
copia. Verificati separazione di collezioni mutabili e cronologia, due rami
con scelte future diverse, selettori casuali indipendenti, rifiuto del turno
senza cambiare mete e comportamento a partita chiusa. Eseguita anche la demo
queue, con 2/4 concluse e 18 minuti di coda.

Limiti: i selettori devono leggere lo stato senza modificarlo. La copia non
include funzioni, memoria delle politiche o generatori casuali catturati dalle
funzioni. Ogni ramo casuale deve ricevere un generatore indipendente. Ricreare
un selettore con lo stesso seme riproduce un nuovo seguito dal punto di copia;
per riprodurre esattamente il seguito di una politica casuale gia avviata
occorrerebbe conservarne anche lo stato del generatore. La copia profonda
include la cronologia e costa tempo e memoria proporzionali ai dati copiati.
Il seguito usa al massimo i minuti residui fino alla scadenza, con il costo
dei selettori e dei percorsi per turno. Nessun benchmark prestazionale eseguito.
Prossimo incremento: una simulazione con prima scelta fissata e ricompensa
della pattuglia valutata. Albero MCTS e UCT restano da implementare.

## 41. Rollout di una prima scelta e ricompensa IMPLEMENTATI — 22 novembre 2026

Motivo: prima di costruire l'albero serve poter rispondere a una domanda
verificabile: «Se P1 sceglie A adesso, come potrebbe finire la sua partita?».
`rollouts.simulate_rollout(source, patrol_id, first_base_id, seed=0)` riceve
una situazione corrente, una pattuglia libera senza meta gia fissata e una
base candidata. Rifiuta scelte non ammissibili e lavora su una copia indipendente.
Il simulatore e le regole del gioco restano quelli gia verificati.

La prima destinazione viene fissata nella copia e mantenuta fino all'ingresso.
Alle decisioni successive la pattuglia valutata estrae uniformemente una base
candidata. Le altre conservano le mete gia fissate e usano greedy viaggio piu
durata per le nuove decisioni. Ogni chiamata crea un generatore casuale locale:
stessa sorgente, prima scelta e seme riproducono lo stesso seguito.
Le decisioni simultanee sono raccolte prima del turno dal runner comune.
In questa versione nessuno riconsidera la fila.

Il rollout termina dopo il turno completo in cui la pattuglia valutata
conclude, oppure alla chiusura del gioco. Non serve aspettare la fine delle
altre per misurare il suo risultato. `RolloutResult` contiene pattuglia,
prima base, seme, istanti iniziale e finale, turni simulati, completamento,
ricompensa e soli eventi nuovi. Non e il resoconto di una partita necessariamente
chiusa per tutte le pattuglie; la cronologia originale resta intatta.

`completion_reward` implementa il criterio proposto nella sezione 39:

R = 1 - (finish_time - t0) / (D - t0 + 1) se conclude; R = 0 al timeout.

A parita di t0 e D, finire prima vale di piu. Il denominatore con +1 fa
valere un completamento esattamente alla scadenza 1/(D-t0+1), quindi piu
di un fallimento. Il criterio e individuale: non premia direttamente
l'equita fra pattuglie o la riduzione delle code complessive.

**Esempio verificato su grid_v1**, t0=0, D=20, P1 valutata, seme 0:

| Prima base di P1 | Completamento | Ricompensa | Turni simulati |
| --- | --- | --- | --- |
| A | 15 | 1 - 15/21 = 6/21, circa 0,286 | 15 |
| B | 17 | 1 - 17/21 = 4/21, circa 0,190 | 17 |

In entrambi i rami le altre scelgono inizialmente A. La sorgente resta al
minuto zero, senza eventi o destinazioni. Ripartendo invece da t0=4 dopo
quattro turni greedy, P1 ha completato A: il rollout verso B termina a 15,
simula 11 turni e vale 1-11/17 = 6/17. Le ricompense dei due istanti sono
normalizzate su orizzonti diversi e non vanno confrontate come scelte dello
stesso nodo. Su questa griglia, dopo la prima base, i requisiti rendono
obbligate le scelte successive di P1; la casualita non differenzia quei seguiti.

**Verifica effettiva:** 153 test superati, sei nuovi. Coprono i due esiti,
indipendenza della sorgente, ripresa intermedia, mete altrui conservate,
separazione degli eventi nuovi, scelte rifiutate e limiti della ricompensa.
Con scadenza 14 il ramo A fallisce e vale zero; con scadenza 15 conclude
esattamente al limite e vale 1/16. Una variante di test aggiunge una base C
facoltativa: i semi 0 e 1 producono itinerari diversi, mentre ripetere il
seme 0 riproduce esattamente il risultato. Nessuna dipendenza aggiunta.

**Ipotesi e limiti:** stato, durate e mete gia fissate sono noti al modello.
Il seguito dipende dall'ipotesi greedy sulle altre pattuglie e non prevede
necessariamente le loro decisioni reali. Una chiamata produce un solo
campione, con al massimo D-t0 turni, oltre al costo di copia e ricerche A*.
Non sono stati misurati tempi di calcolo; nessun budget di 100 iterazioni
e ancora applicato. Tutti i fallimenti valgono zero anche con progressi
diversi. Il rollout da solo non sceglie la mossa migliore e non e MCTS.
Prossimo incremento proposto: definire i nodi dell'albero, visite e ricompensa
accumulata; poi collegare selezione UCT, espansione e aggiornamento dei risultati.

## 42. Nodi dell'albero e passaggi fra decisioni IMPLEMENTATI — 22 novembre 2026

**Motivo.** L'albero deve descrivere le scelte delle basi della pattuglia
valutata. Gli incroci stradali sono gestiti da A*: raggiungere un incrocio
durante il viaggio non significa scegliere una nuova base. Un ramo dell'albero
comprende viaggio, eventuale coda e prova, fino alla decisione successiva
oppure al completamento della pattuglia o al timeout.

**Implementazione.** Il nuovo modulo `search_tree.py` contiene:

- `SearchNode`: situazione completa `run`, pattuglia valutata, padre, base
  scelta per arrivare al nodo, figli, numero di visite e ricompensa accumulata.
- `create_root(source, patrol_id)`: valida il punto di decisione e crea una
  radice con copia indipendente. Accetta anche una situazione gia terminale.
- `advance_to_next_decision(source, patrol_id, base_id)`: copia la situazione,
  fissa la meta e avanza tutte le pattuglie con il runner esistente. Si ferma
  dopo un turno completo quando la pattuglia puo scegliere senza una meta
  gia impegnata, oppure quando termina la sua simulazione.
- `expand_node(node, base_id)`: esegue quel passaggio e collega il figlio al
  padre. Rifiuta basi non ammissibili o rami gia espansi, senza alterare il nodo.

Le azioni disponibili sono gli ID delle basi candidate, ordinati; quelle
ancora inesplorate non hanno un figlio. Se non ci sono candidate, l'unica
azione e `None`, che rappresenta l'attesa obbligata di un minuto gia usata
dal runner. Questo caso non e confuso con uno stato terminale. L'attesa
strategica quando esistono basi candidate resta fuori da questa prima ricerca.
Un nodo e terminale quando la pattuglia ha concluso o la partita e chiusa,
anche se altre pattuglie devono ancora terminare. Non ha azioni disponibili.

**Esempio verificato.** Su grid_v1, P1 sceglie A al minuto zero. Percorre
N0-N3-N6 in due minuti e svolge A fra 2 e 4. Il figlio rappresenta t=4:
P1 e libera in N6, ha completato A e possiede il token; la prossima candidata
e B. P2/P3/P4 sono in fila ad A. Il servizio di P1 e appena terminato e
la base e libera: il servizio successivo parte nel turno che inizia a 4.
La copia si ferma prima delle decisioni di quel turno, come previsto dal motore.

Espandendo anche B e F si ottiene la catena:

```text
radice t=0 --A--> t=4 --B--> t=11 --F--> t=15, P1 conclusa
```

La cronologia completa coincide con il rollout gia verificato. Il ramo
alternativo iniziale B arriva invece a t=5, con P1 libera in N2 e la mappa.
Espandere un ramo conserva intatte la partita originale e le situazioni
degli altri nodi. Le altre pattuglie mantengono le mete gia fissate e scelgono
greedy per le nuove mete; nessuno riconsidera la fila. Questi passaggi sono
deterministici: ci fermiamo prima della prossima scelta della pattuglia valutata.
La politica casuale rimane nel rollout che verra collegato alle foglie.

**Statistiche e stato reale.** `visits` e `total_reward` iniziano a zero.
Creare un figlio non produce automaticamente un campione di ricompensa e
non aggiorna quei valori. Selezione UCT, rollout dalle foglie, propagazione
della ricompensa e scelta della mossa reale sono ancora da implementare.
Per quel collegamento tutte le ricompense di una ricerca dovranno usare
l'istante della radice, senza normalizzarle ogni volta sull'istante della foglia.

**Verifiche effettive.** 161 test superati, otto nuovi. Coprono l'esempio
manuale, indipendenza di inventari, code, eventi e mete fra rami, ripresa
intermedia, conservazione delle intenzioni altrui e coincidenza con il rollout.
Verificati anche prova nel nodo corrente, archi di piu minuti, completamento
esatto alla scadenza, timeout durante viaggio/coda/servizio o appena arrivati,
attesa senza candidate, nodi terminali, input rifiutati e doppia espansione.

**Limiti e prossimo passo.** Le situazioni dei nodi sono copie mutabili,
da trattare come fotografie: il chiamante non deve modificarle direttamente.
Ogni espansione copia anche la cronologia e simula al massimo i minuti residui
fino alla scadenza; ogni nodo conserva quindi dati dell'intera partita.
Nessun benchmark di memoria o tempo eseguito. Le ipotesi restano stato e
durate noti, altre pattuglie greedy con mete note. Il prossimo incremento
colleghera selezione UCT, rollout e aggiornamento dei nodi, con budget esplicito.

## 43. MCTS sceglie la prossima base — implementato

Una pattuglia può valutare una base in funzione di quando finirà **l'intera
missione**. In `mcts.py`, `search_destination` costruisce un albero a partire
dal minuto della scelta. Usa 100 iterazioni per decisione e seme 0 come valori
predefiniti. Ogni ricerca riparte dal seme indicato e genera al suo interno
le estrazioni per espansioni e rollout.

1. **Selezione.** Da un nodo con tutti i figli già provati, scende nel figlio
   con il punteggio maggiore. UCT usa `media + √(2 × ln(visite_padre) / visite_figlio)`.
   La media favorisce le basi associate a buoni esiti. Il secondo termine dà
   più peso ai rami poco visitati. A parità decide l'ID della base.
2. **Espansione.** Alla prima decisione con alternative ancora da provare,
   ne estrae una uniformemente e simula il passaggio al nuovo figlio.
3. **Rollout.** Se la pattuglia deve ancora concludere e il gioco è aperto,
   prosegue su una copia del figlio con scelte casuali per la pattuglia.
   Sia nell'albero sia nel rollout le altre conservano le mete già impegnate
   e scelgono greedy (viaggio più durata) alle decisioni successive.
4. **Propagazione.** Per ogni nodo dal figlio, o dal terminale raggiunto,
   fino alla radice aggiunge una visita e la stessa ricompensa individuale.
   Lo zero indica il timeout della pattuglia. Per un completamento si applica
   la formula della sezione 41, sempre con il minuto iniziale **della radice**.

Esaurito il budget, la pattuglia gioca il ramo della radice con più visite.
Gli spareggi usano prima la ricompensa media, poi l'ID. Se il budget è
inferiore al numero di alternative, la scelta riguarda solo quelle provate.

**Esempio verificato.** Al minuto 0 su `grid_v1`, con le altre pattuglie
simulate come greedy, P1 conclude a 15 passando prima da A e a 17 passando
prima da B. I seguiti sono obbligati su questa griglia. Dopo due iterazioni
la radice ha due visite e una ricompensa accumulata di 6/21 + 4/21 = 10/21.
Con 100 iterazioni e seme 0, A riceve 61 visite e B ne riceve 39. Per questa
ricerca il motore avanza di 65 turni complessivi. Rileggere un nodo già
terminale fornisce il suo risultato senza simulare altri minuti.

**Partita giocata.** Ogni pattuglia usa una propria ricerca sullo stesso
stato di inizio turno. Le prime mete sono A, B, B, B. P2 conclude al minuto
17, P1 al 19, P3 e P4 scadono al 20. L'attesa totale è di 14 minuti.
La differenza fra i 15 minuti previsti per P1 e i 19 effettivi deriva dalle
mete delle altre pattuglie e dalle code che ne risultano. Le 12 decisioni
richiedono 1.200 iterazioni e 357 turni simulati. La demo misura anche il
tempo di ricerca per decisione, che dipende dalla macchina.

**Verifica e limiti.** I sette test dedicati controllano anche la ricerca da
metà partita, le ricompense propagate fino ai nipoti, l'attesa obbligata, il
successo alla scadenza e la ripetibilità su una variante con una base facoltativa.
Suite complessiva di 168 test. Il modello assume stato, mete impegnate e durate
noti e mantiene il posto in coda. La griglia verifica il calcolo. Il confronto
sperimentale richiederà uno scenario con più decisioni aperte, più semi e budget
dichiarati prima delle prove.

## 44. Confronto con il testo della proposta approvata — 22 novembre 2026

Il testo condiviso dall'autore distingue due ricerche. Per le pattuglie propone
A* per gli spostamenti e di valutare MCTS per le decisioni: entrambi sono ora
implementati nel caso deterministico a ingresso esplicito. Per il progettista
propone di confrontare la configurazione iniziale con versioni migliorate
tramite **ricerca locale o algoritmi genetici**. Sono alternative citate nella
proposta, non due algoritmi da dichiarare gia realizzati. Oggi non esistono
fitness del progettista, spazio di configurazioni ammesse, ricerca locale o
algoritmo genetico. La ricerca casuale menzionata nel piano del book e un
possibile riferimento sperimentale aggiunto durante la progettazione.

Il prototipo esegue giochi configurati in Python, registra la cronologia e
calcola missioni concluse, tempi, attese e occupazione delle basi. La proposta
chiede anche scenari controllati e confronti fra strategie e configurazioni:
finora ci sono esempi e test, ma non un protocollo fissato, un registro locale
dei risultati o un confronto finale. Una ricerca esaustiva nei casi piccoli e
un controllo proposto, ancora da fare se lo spazio scelto lo permette.

La proposta cita differenze fra posizioni di partenza, risorse condivise e
possibilita di saltare attivita. Il modello ha prerequisiti, inventari e
risorse per pattuglia. Le configurazioni attuali usano un solo nodo iniziale
per tutte le pattuglie e non hanno materiali condivisi. Per valutare vantaggi
di partenza servira uno scenario esplicito con partenze diverse e criteri
misurabili. La condivisione di materiali e un'estensione da specificare solo
se necessaria agli esperimenti scelti. Le dipendenze sono oggi controlli di
requisiti, senza un algoritmo di planning o logica.

Planning, ragionamento probabilistico, informazione incompleta e coordinamento
multiagente sono presentati nella proposta come sviluppi da scegliere dopo lo
studio, non come metodi promessi per il primo prototipo. Restano da completare
la ricerca sulle configurazioni, gli esperimenti riproducibili, una piccola
istanza reale dei Passi e la relazione finale. Il prossimo passo concreto e
definire un secondo scenario con decisioni non obbligate e il protocollo di
confronto, poi fissare variabili, vincoli e fitness della configurazione prima
di scegliere fra ricerca locale e genetica.

## 45. Primo problema di collocazione delle basi — criterio concordato, riferimento esaustivo IMPLEMENTATO

Per studiare la ricerca del progettista usiamo una piccola istanza sulla
rete stradale già verificata di `grid_v1`. Il progettista può cambiare solo
il nodo di A, B e F. I quattro siti candidati sono fissati prima della ricerca:

| Sito | Coordinate sulla griglia |
| --- | --- |
| N2 | (2, 0) |
| N4 | (1, 1) |
| N6 | (0, 2) |
| N8 | (2, 2) |

Le tre basi devono
stare in nodi distinti. Restano fissi archi e pesi, partenza N0, quattro
pattuglie, capacità, durate, requisiti, risorse e scadenza 20. La collocazione
attuale (A=N6, B=N2, F=N8) appartiene allo spazio. Ci sono 4 × 3 × 2 = 24
collocazioni valide: abbastanza poche da poterle enumerare come controllo.
I nodi ammessi sono siti didattici, non luoghi certificati dei Passi.

**Criterio concordato.** Valutare ogni
collocazione con la stessa politica greedy per tutte le pattuglie. Ordinare
prima per maggior numero di missioni concluse, poi per minor somma dei
minuti finali assegnando 21 a ciascuna pattuglia incompleta, infine per
minor attesa totale in coda. Questa priorità rende esplicito che una
conclusione aggiuntiva conta più di un risparmio di minuti. Non è la
ricompensa individuale di MCTS. L'ordine delle posizioni risolve eventuali
parità complete in modo riproducibile.

**Implementazione del riferimento.** `optimization.enumerate_placements`
controlla che ogni sito sia un nodo con coordinate, che i siti siano distinti
e più numerosi delle basi. Genera tutte le assegnazioni senza sovrapporre
le basi, mantenendo le altre regole. `evaluate_placement` esegue una partita
greedy e ricava la graduatoria dal resoconto esistente. `rank_placements`
ordina tutte le valutazioni. L'ID dei siti scioglie soltanto le parità
complete dei tre criteri, senza trasformarle in miglioramenti misurati.

**Esempio verificato sulla configurazione attuale.** Una partita greedy
conclude P1 a 15 e P2 a 18, mentre P3 e P4 scadono. La somma convenzionale
è 15 + 18 + 21 + 21 = 75, con 18 minuti totali di coda. La valutazione
è quindi (2 concluse, 75 minuti convenzionali, 18 minuti di coda).

**Enumerazione verificata.** Delle 24 collocazioni, 9 concludono 3/4
pattuglie e 15 ne concludono 2/4. Nessuna conclude 4/4 entro la scadenza.
Tre collocazioni condividono il risultato migliore sui tre criteri:

| A | B | F | Concluse | Somma convenzionale | Coda |
| --- | --- | --- | ---: | ---: | ---: |
| N2 | N4 | N6 | 3 | 69 | 18 |
| N4 | N2 | N8 | 3 | 69 | 18 |
| N6 | N4 | N2 | 3 | 69 | 18 |

In ciascuna, P1/P2/P3 finiscono a 13/16/19 e P4 scade: la somma è
13 + 16 + 19 + 21 = 69. La collocazione iniziale resta a 2/4.
L'enumerazione è un riferimento esatto **per questi 24 candidati e questa
politica**, non una garanzia generale di gioco ottimo. Verifiche: 171 test
superati, tre nuovi su numero e unicità delle collocazioni, conservazione
delle regole, criterio e rifiuto di siti non validi.

**Regola per lo scenario più grande, concordata con l'autore.** Scegliere e
documentare prima le coordinate di tutti i siti dove una base potrebbe stare.
I siti candidati devono essere più numerosi delle basi da collocare. Poi
definire le collocazioni ammesse e solo dopo avviare un algoritmo di ricerca.
Il numero dei siti, i vincoli di accesso e la provenienza delle coordinate
non vanno ricavati da un risultato desiderato.

**Limiti e prossimo passo.** Questo spazio non misura vantaggi fra partenze
diverse, usa una sola politica deterministica e può essere troppo piccolo per
giustificare un algoritmo genetico. Misurare ora una ricerca locale con budget
esplicito rispetto all'enumerazione. Per valutare anche un algoritmo genetico
servirà uno spazio più ampio, con siti candidati fissati in anticipo.

## 46. Ricerca locale sulle collocazioni — IMPLEMENTATA

Motivo: il riferimento esaustivo della sezione 45 permette di misurare
quanto una ricerca guidata trova spendendo meno partite simulate. In
`optimization.search_local` una configurazione vicina si ottiene spostando
una sola base in un sito candidato libero. Il metodo prova l'intero vicinato,
sceglie il migliore con il criterio concordato e continua solo se uno dei
tre valori misurati migliora strettamente. L'ordine degli ID risolve le
parità, ma un semplice cambio di ID non conta come miglioramento.

Il budget `max_evaluations` conta le partite greedy realmente simulate,
inclusa quella iniziale. Una configurazione già visitata riusa il risultato.
Se non c'è budget per valutare tutti i vicini ancora sconosciuti, la ricerca
si ferma prima di iniziare quel giro. Il risultato conserva la sequenza
delle configurazioni accettate, tutte quelle valutate e la ragione d'arresto.
Nessun seme è necessario perché la politica e la ricerca sono deterministiche.

**Esempio verificato.** Dai siti iniziali A=N6, B=N2, F=N8, il metodo
valuta i tre spostamenti verso N4:

| Spostamento | Concluse | Minuti convenzionali | Coda |
| --- | ---: | ---: | ---: |
| Nessuno, configurazione iniziale | 2 | 75 | 18 |
| A in N4 | 3 | 69 | 18 |
| B in N4 | 3 | 72 | 18 |
| F in N4 | 2 | 75 | 18 |

Sceglie A=N4, B=N2, F=N8. Valuta poi
il vicinato della nuova configurazione e si arresta. Sono **6 partite
simulate** distinte contro le 24 dell'enumerazione. Il risultato eguaglia
il migliore dei tre criteri nel piccolo spazio fissato.

**Limite verificato.** Partendo da A=N2, B=N8, F=N4, la ricerca valuta
quattro partite e resta a (3, 72, 18): nessun singolo spostamento migliora
quel punto, mentre l'enumerazione conosce configurazioni da (3, 69, 18).
Questa è una situazione di ottimo locale rispetto al vicinato scelto.
Il successo dalla posizione iniziale non dimostra che il metodo raggiunga
sempre il risultato migliore.

Verifiche: 175 test superati, quattro nuovi. Controllati percorso reale,
conteggio delle sole partite simulate, budget di 1 e 4 partite, arresto
all'ottimo locale e rifiuto di budget o partenze non validi. Non sono
implementati riavvii casuali né algoritmi genetici. Il prossimo confronto
potrà usare più posizioni iniziali e lo stesso budget per ricerca casuale e
locale. Per uno scenario maggiore restano obbligatori siti con coordinate
scelti e documentati prima della ricerca, in numero superiore alle basi.

## 47. Ricerca casuale e locale delle collocazioni — confronto eseguito

Quanto aiuta spostare una base alla volta rispetto a provare nuove disposizioni
estratte a caso? Per ciascuna delle 24 partenze entrambi i metodi valutano
la disposizione iniziale, inclusa nel budget di 10 partite. Le quattro
pattuglie giocano sempre con greedy. `search_random` assegna uniformemente
siti distinti ad A, B e F. Scarta le disposizioni già provate prima di
simulare e conserva la migliore secondo i criteri della sezione 45.

Protocollo fissato prima delle prove: una ricerca locale per partenza,
20 ricerche casuali per partenza (semi da 0 a 19). L'enumerazione fornisce
il riferimento per misurare il risultato. Ognuna delle tre disposizioni con
3 missioni, 69 minuti convenzionali e 18 minuti di coda conta come ottimo.

| Metodo | Ottimo raggiunto | Partite medie per ricerca |
| --- | ---: | ---: |
| Locale con limite 10 | 14/24 (58,3%) | 5,67 |
| Casuale con limite 10 | 417/480 (86,9%) | 10 |
| Casuale fermata al costo della locale per la stessa partenza | 276/480 (57,5%) | 5,67 |

La terza riga usa il prefisso delle stesse estrazioni casuali. Per esempio,
alla disposizione originale la locale spende 6 partite, quindi si considerano
le prime 6 disposizioni di ciascun seme, inclusa quella di partenza. Con tutto
il budget la casuale trova più spesso un ottimo. A pari costo effettivo le
frequenze osservate sono vicine. Il confronto riguarda questa griglia con
greedy e questi semi. Verificati la ripetibilità delle estrazioni, il conteggio
della partenza, l'assenza di duplicati e l'accordo con l'enumerazione quando il
budget copre l'intero spazio. Suite completa: 177 test superati.

Il prossimo passo proposto è definire con l'autore i siti candidati e le
loro coordinate per una mappa più grande, prima di valutare altre collocazioni.

## 48. Simulated annealing per collocare le basi

La disposizione A=N2, B=N8, F=N4 è un esempio in cui conviene chiedersi cosa
succeda accettando un passo sfavorevole. La ricerca locale vi si ferma con
3 missioni concluse e 72 minuti convenzionali. Il simulated annealing estrae
uniformemente una base e un sito libero, poi valuta la partita con le stesse
pattuglie greedy. Se la disposizione migliora o pareggia, la accetta. Se
peggiora di Δ unità di costo, la accetta con probabilità `exp(-Δ / T)`.
Il raffreddamento riduce questa probabilità a ogni proposta. La ricerca
conserva la migliore disposizione valutata anche quando se ne allontana.

**Quanto costa un peggioramento?** Per P pattuglie e scadenza D, indichiamo
con M le missioni mancate, con S la somma dei tempi finali convenzionali e
con Q i minuti complessivi in coda. Usiamo il costo da minimizzare

```text
E = M × [P × (D + 1) + 1] + S + Q / (P × D + 1)
```

Una pattuglia può attendere al massimo D minuti, quindi la frazione vale
sempre meno di un minuto. Un minuto risparmiato in S ha così precedenza su
ogni differenza di coda. Poiché S arriva al massimo a P × (D + 1), anche
una sola missione completata in più ha precedenza su entrambi i tempi.
Disposizioni con gli stessi tre risultati hanno la stessa energia.

**Una traiettoria osservata.** Sulla griglia con quattro pattuglie e scadenza
20, il seme 7 produce questi primi due spostamenti accettati.

| Disposizione (A, B, F) | Missioni concluse | Minuti convenzionali | Minuti in coda |
| --- | ---: | ---: | ---: |
| N2, N8, N4 · partenza | 3 | 72 | 18 |
| N2, N8, N6 · spostamento di F | 2 | 75 | 18 |
| N2, N4, N6 · spostamento di B | 3 | 69 | 18 |

Il primo spostamento costa 85 punti per la missione persa e 3 per i minuti
aggiuntivi. A temperatura 40, un salto di 88 punti ha probabilità di
accettazione pari a circa l'11%. Il secondo spostamento migliora il costo
e raggiunge uno dei tre ottimi verificati per enumerazione. La ricerca
termina in una disposizione da 72 minuti e restituisce quella da 69.

**Esperimento eseguito.** Partenza fissa come in tabella, semi da 0 a 19,
temperatura iniziale 40 moltiplicata per 0,9 dopo ogni proposta, anche se
rifiutata. Limiti fissati prima della prova, 10 partite distinte inclusa
quella iniziale e 40 proposte. Una disposizione già simulata può essere
rivisitata riusando il risultato della partita deterministica.

| Metodo | Esito dalla stessa partenza | Partite simulate |
| --- | --- | ---: |
| Ricerca locale | Si ferma a 72 minuti | 4 |
| Simulated annealing | Ottimo da 69 minuti in 5 prove su 20 | 114 totali |
| Ricerca casuale | Ottimo da 69 minuti in 9 prove su 20 | 114 totali |

L'annealing ha fatto 735 proposte. Per ciascun seme la ricerca casuale ha
ricevuto esattamente il numero di partite distinte usate dall'annealing.
Questo risultato mostra sia un percorso di uscita dall'ottimo locale sia
il limite pratico del metodo su questa piccola griglia. Le frequenze
dipendono dalla partenza, dal raffreddamento e dal budget.

Verifica eseguita con 181 test superati. I quattro nuovi test coprono
l'ordine dei costi, la traiettoria riproducibile e la conservazione
dell'ottimo visitato, il raffreddamento su una proposta rifiutata, il riuso
delle simulazioni e i limiti di ricerca. Il prossimo passo proposto è
fissare coordinate e siti per una mappa più grande dei Passi, in numero
superiore alle basi, e confrontare gli algoritmi disponibili.

## 49. Mappa dei Passi, partenza e nove zone candidate

L'autore ha indicato sulla foto del quartiere la partenza con una P rossa e
le zone disponibili per le basi con punti blu. Il conteggio visivo dà una
partenza e nove siti candidati. Li fissiamo prima di scegliere quante prove
allestire e dove collocarle. I codici seguono la foto per fasce, da sinistra
a destra nella stessa fascia. Le coordinate sono stime visive dei centri dei
segni, in pixel dell'immagine condivisa, con origine nell'angolo superiore
sinistro. Servono a ritrovare i segni sulla foto.

| Nodo | Riferimento sulla foto | Centro approssimativo (x, y) |
| --- | --- | --- |
| P | Cerchio rosso vicino alla scuola di musica | (246, 400) |
| C1 | Primo punto della coppia in alto | (656, 80) |
| C2 | Secondo punto della coppia in alto | (785, 80) |
| C3 | In alto a destra, sopra via Carlo Porta | (1002, 190) |
| C4 | Tra i fabbricati centrali, sotto via Carlo Porta | (721, 389) |
| C5 | Vicino alla parrocchia, a sinistra di via Vincenzo Cuoco | (469, 535) |
| C6 | A destra, sotto viale Francesco De Sanctis | (1058, 592) |
| C7 | In basso a sinistra, tra la parrocchia e via Pietro Giordani | (375, 698) |
| C8 | In basso al centro, tra via Vincenzo Monti e via Pietro Giordani | (672, 682) |
| C9 | In basso a destra, a ridosso di via Pietro Giordani | (997, 744) |

Questa è la bozza dei nodi dello scenario. Per costruire gli archi occorre
individuare gli ingressi e i percorsi pedonali utilizzabili. Per esempio,
per andare da P a C5 serve sapere se si può attraversare direttamente lo
spazio tra scuola e parrocchia. Il passo successivo è segnare questi
passaggi con l'autore, poi associare i tempi ai tratti percorribili.

L'autore ha poi evidenziato i percorsi sulla foto. La
[mappa schematica dei Passi](docs/maps/i-passi-bozza.png) ne offre una
prima lettura con la partenza P e tutti i nove siti C1–C9. Il ridisegno
con ImageGen semplifica gli edifici. L'autore ha confermato i percorsi e
precisato due collegamenti. Da C6 si raggiunge direttamente la strada
verticale a destra. Da C8 si risale fino all'incrocio a T con viale De
Sanctis. Entrambi i raccordi sono visibili sulla mappa aggiornata.

## 50. Il dominio pedonale dei Passi

`passi_v1()` nella prima versione traduceva i percorsi confermati in 34 nodi e 44 archi
bidirezionali. La partenza è P. I nove siti C1–C9 sono fissati prima della
ricerca. Un sito disegnato a lato della strada è rappresentato dal punto
di accesso sul percorso. Gli altri nodi rappresentano incroci, svolte o
estremità. Ad esempio `sanctis_c8` è l'incrocio a T sopra C8.

**Unità e ipotesi.** Le coordinate locali crescono verso destra e verso
il basso, con l'origine allineata a P in orizzontale e alla strada superiore
in verticale. Sono metri di modello. Per ricavarli dalla mappa schematica
abbiamo assunto circa 30 m ogni 100 pixel e regolarizzato gli allineamenti
stradali. La velocità di riferimento è 60 m/min, cioè 3,6 km/h. Su questi
tratti ortogonali la lunghezza è la somma degli spostamenti orizzontale e
verticale, anche dove una strada svolta ad angolo retto. Il tempo di un
arco è la sua lunghezza divisa per 60 e arrotondata al minuto superiore.
Il motore usa minuti interi anche per prove, code e scadenze.

**Stima iniziale, poi calibrata nella sezione 51.** Da C6 a C9 la pattuglia percorre 20 m verso destra,
67 m lungo il lato destro fino a via Pietro Giordani e 46 m verso sinistra.
I tre archi costano 1 + 2 + 1 = **4 minuti simulati**. Su molti archi brevi
l'arrotondamento per tratto può sovrastimare il viaggio a piedi. A* usa come
stima la distanza Manhattan fino alla meta convertita in minuti. Verifica
che ogni arco rispetti quel limite, come già faceva sulla griglia.

**Prima partita di controllo.** Per rendere la mappa giocabile abbiamo
scelto una collocazione provvisoria con A in C5, B in C8 e F in C6.
Si usano le quattro pattuglie, le prove e la scadenza di 20 minuti già
definite nello scenario a ingresso esplicito. Con greedy conclude P1 al
minuto 20 e le quattro pattuglie accumulano 18 minuti complessivi di coda.

**Verifiche.** Tutti i nodi sono raggiungibili da P. I percorsi campione
C6–C9 e C8–C4 sono stati verificati nei due sensi. Il costo di A* coincide
con la ricerca a costo uniforme in 90 confronti dalla partenza o da un sito
verso i nove candidati. La valutazione della disposizione iniziale funziona
anche tramite la ricerca delle collocazioni. Suite completa di 185 test superati.
Il prossimo passo è misurare nel quartiere un percorso riconoscibile,
preferibilmente lungo più isolati, per calibrare scala e tempi prima degli
esperimenti sulle politiche.

## 51. Primo tempo di riferimento sul campo

L'autore indica **2 minuti da C6 a C9 passando dall'angolo di via Pietro
Giordani**. La stima iniziale di 4 minuti comprendeva tre arrotondamenti.
Nel grafo aggiornato la pattuglia esce da C6 verso l'incrocio `east_c6`,
dove può scegliere la direzione. Proseguendo verso sud gira all'angolo e
arriva a C9. La svolta appartiene allo stesso arco perché lì il percorso
pedonale confermato ha una sola prosecuzione. Il grafo ha ora 33 nodi e 43 archi.

Il dato sul campo riguarda l'intero percorso. Con due archi e un minimo
di un minuto per arco, il modello assegna 1 minuto a ciascuno. Per simmetria
usa lo stesso totale al ritorno. Per gli altri archi si applica la stima a
60 m/min. Per l'euristica A* usa un limite di 113 metri schematici per minuto,
ricavato dai 67 + 46 metri del secondo arco e dal suo costo di un turno.
Questo mantiene la stima ammissibile anche con l'arrotondamento del modello.

Verifica eseguita con 186 test superati. A* restituisce 2 minuti nei due
sensi. Nel simulatore una pattuglia partita da C6 al minuto 0 raggiunge
l'incrocio al minuto 1 e C9 al minuto 2. Un secondo tempo su un'altra
strada permetterà di verificare la scala anche fuori da questo percorso.

## 52. Piano per la valutazione finale — proposto

Il prototipo dispone degli algoritmi previsti e la suite rieseguita supera
186 test. Sui Passi la partita greedy di riferimento colloca A in C5, B in
C8 e F in C6. Con quattro pattuglie e scadenza 20, conclude una pattuglia
e l'attesa complessiva è di 18 minuti.

Restano due domande sperimentali distinte.

1. A basi fisse, come cambiano completamenti, tempi e code con le cinque
   politiche? Registrare i semi per casuale e MCTS, le iterazioni di MCTS
   per decisione e il tempo di calcolo. Le politiche deterministiche
   richiedono una sola esecuzione per configurazione.
2. Con pattuglie greedy, quanto migliora la disposizione iniziale con ricerca
   casuale, locale o simulated annealing? I nove siti ammettono 9 × 8 × 7 =
   504 disposizioni delle tre basi distinte. L'enumerazione può fornire il
   riferimento esatto. La locale valuta un vicinato completo di 3 × 6 = 18
   spostamenti. Le servono almeno 19 partite inclusa la partenza per compiere
   il primo passo. Fissare il budget prima delle prove e registrare anche le
   partite effettivamente spese.

Per la relazione serviranno risultati riproducibili e un esempio spiegato
attraverso gli eventi. Le conclusioni sui tempi reali terranno conto del
solo tragitto finora calibrato. Un replay grafico locale che legga la
cronologia del motore è una possibile estensione per la dimostrazione.

## 53. Valutazione finale ai Passi — eseguita

Il [quaderno dei risultati](BOOK_RISULTATI_PASSI.md) raccoglie protocollo,
dati per il poster, esempio dagli eventi e verifiche. L'enumerazione delle
504 disposizioni con greedy individua quattro ottimi. Spostando la sola F
da C6 a C4 si passa da una pattuglia conclusa al minuto 19 a due, ai minuti
17 e 20. Il minuto 19 si riferisce alla mappa calibrata della sezione 51.
Le 86 partite di confronto fra politiche e le 41 ricerche con budget sono
riproducibili dai dati locali. La suite conta 186 test superati. I risultati
valgono per la scadenza di 20 minuti e per i tempi di cammino modellati.

## 54. Interfaccia locale per sperimentare con le collocazioni

Sulla mappa dei Passi si possono assegnare A, B e F a tre dei nove siti
candidati e giocare una partita per ciascuna politica selezionata. Un sito
occupato provoca lo scambio delle due basi. La configurazione vale per il
confronto corrente. Il servizio usa la stessa funzione delle prove per il
poster e restituisce il resoconto e gli eventi della partita appena eseguita.
Il replay colloca le pattuglie sui nodi agli arrivi e interpola la posizione
lungo gli archi durante il cammino. Il seme è configurabile e MCTS usa 100
iterazioni per decisione. Le medie sui venti semi restano nel quaderno.

Verificati i risultati greedy della configurazione iniziale (P1 a 19) e
di F in C4 (P1 a 17, P2 a 20), le cinque politiche su una terza disposizione,
la ripetibilità degli eventi e il rifiuto di input non validi. La suite
comprende 189 test superati. Verificati la risposta della pagina e i nove
siti restituiti dal servizio locale. La verifica visiva dei controlli
nel browser resta da completare.

## 55. Scadenza configurabile e movimenti in diretta

Il campo **Tempo massimo** imposta la scadenza di tutte le partite del
confronto, compresi i rami esplorati da MCTS. Il valore iniziale di 20
minuti permette di ripetere la prova del poster. Per esempio, con greedy
e F in C6 la prima pattuglia conclude al minuto 19. Impostando 18 minuti
si osservano zero completamenti, impostandone 19 se ne osserva uno.

La strategia scelta per la diretta gioca per prima. Dopo ogni turno reale
il server invia gli eventi appena prodotti. Il browser anima P1–P4 lungo
gli archi, seguendo anche le svolte, e mostra coda, prova o arrivo. La
posizione fra due minuti è interpolata. Mezzo secondo di visualizzazione
rappresenta un minuto simulato. Il tempo speso a trasmettere e mostrare
i turni è escluso dal costo di calcolo riportato. Le altre strategie
producono i consueti risultati e replay con le stesse regole.

La suite comprende 191 test superati. Verificati una chiusura anticipata
con scadenza 30, il confine fra 18 e 19 e il rifiuto di limiti non validi.
Un test HTTP riceve il primo turno MCTS prima di lasciar proseguire il
motore e confronta l'intera cronologia trasmessa con la stessa partita
eseguita senza diretta. Sul servizio locale una partita di due minuti ha
prodotto nell'ordine l'avvio, due turni e il riepilogo.
Verificati anche cinque fotogrammi calcolati dal JavaScript lungo il tratto
da `east_c6` a C9, compreso il cambio di direzione. Il controllo grafico
automatico in Edge si è fermato per timeout prima del rendering.

## 56. Progettare prove e inventari ai Passi

L'editor parte dalle tre basi del poster e permette di attivarne fino a
otto sui nove siti. Ogni nuova prova occupa un sito libero, dura due
minuti e serve una pattuglia alla volta. F conclude la missione. Le
prove obbligatorie prima di F si scelgono nella sua scheda. Una base
aggiuntiva può quindi essere facoltativa oppure sbloccare un'altra prova.

Il catalogo contiene tipi di oggetto. Ogni pattuglia parte con una copia
personale della dotazione scelta e può possedere al massimo un esemplare
per tipo. Il motore verifica tutti gli oggetti richiesti per l'ingresso,
consuma quelli indicati quando inizia il servizio e assegna i premi al
completamento. Per esempio, C può premiare con una chiave e D richiederla
e consumarla per assegnare un indizio. Le politiche usano le regole della
configurazione corrente. Diretta e replay mostrano l'inventario al minuto
visualizzato, anche tornando indietro. Una configurazione con requisiti
irrealizzabili può terminare per timeout.

Verificata una catena di otto prove con dotazione iniziale «foglio»:
ciascun premio abilita la prova successiva, fino alla medaglia in F.
Con greedy e limite di 120 minuti concludono tutte e quattro le pattuglie.
Togliendo il foglio iniziale ne concludono zero. Verificati inoltre il
servizio HTTP in diretta con otto basi e tutte le cinque strategie, la
configurazione originale del poster, i riferimenti agli oggetti e i controlli
JavaScript di aggiunta, rimozione e visualizzazione degli inventari.
Suite completa di 194 test superati. Queste prove funzionali integrano il
quaderno sperimentale, che riguarda la configurazione a tre basi.

## 57. Tre strategie nell'interfaccia

Il confronto interattivo offre **Base più vicina**, **Casuale** e **MCTS**.
La scelta finale dell'autore usa il tempo di cammino come riferimento
deterministico: una pattuglia può applicarlo anche prima di conoscere la
durata delle prove. In un test sulla
griglia, A costa 1 minuto di viaggio e 10 di prova, B ne costa 2 e 3.
La vicinanza sceglie A, greedy sceglie B (5 minuti complessivi).
Greedy valuta solo la prossima prova e trascura l'attesa in coda.

Nelle due disposizioni del poster vicinanza e greedy ottengono gli stessi
completamenti e la stessa coda. La scelta dipende quindi dal criterio che
vogliamo illustrare. Il codice della coda visibile documenta l'ipotesi che
la pattuglia conosca solo la fila nel luogo in cui si trova. Il protocollo
storico del poster comprende anche greedy e coda visibile.

Verificati il catalogo inviato alla pagina e una partita per ciascuna
delle tre strategie tramite il servizio in diretta. Suite di 195 test superati.

## 58. Configurare e leggere una partita sulla mappa

Chi prepara il gioco può partire dalla disposizione del poster, scegliere
una base sopra la mappa e indicare il nuovo sito. Il contorno evidenzia
la base selezionata. Per esempio, selezionando F e cliccando sul sito di A,
le due basi si scambiano. Durata, strategie e avvio sono subito visibili.
Regole degli oggetti e seme si aprono quando servono.

Per spiegare un'attesa osservata nel riepilogo, si può tornare sulla mappa,
scegliere la strategia e spostare il cursore. Posizione, stato e inventario
si riferiscono allo stesso minuto. Gli eventi permettono di ricostruire
l'ingresso in coda e l'inizio della prova.

In Firefox è stato verificato il percorso dall'aggiunta e dallo spostamento
di una base al confronto di tre strategie con scadenza di due minuti.
Il riepilogo conteneva tre righe e il replay mostrava le quattro pattuglie
anche tornando al minuto zero. Verificati il catalogo, il blocco dei comandi
durante la diretta e la disposizione su schermo stretto. Superati i 195 test
del progetto. La prova breve verifica l'interfaccia. Per il confronto
sperimentale fra strategie restano di riferimento le partite del quaderno
dei risultati ai Passi. Il prossimo riscontro utile è osservare un capo
scout mentre configura una partita per la prima volta.

## 59. Separare scelta individuale, coordinamento e progetto delle basi

Lo [studio comparativo](STUDIO_SPERIMENTALE.md) verifica nove condizioni
con le tre strategie dell'interfaccia. Sul corridoio basta spostare la
finale da una estremità all'altra perché iniziare dalla base più vicina
porti da un arrivo al minuto 14 a un timeout. Sulla griglia la casualità
distribuisce le pattuglie e produce in media 2,625 completamenti contro
2 della vicinanza e di MCTS. Il valore 2,625 è esatto: in dieci dei
sedici ordini iniziali terminano tre pattuglie, negli altri sei due.

Ai Passi quattro disposizioni sono ottime per greedy a 20 minuti.
Enumerare i sedici ordini per ciascuna delle 504 collocazioni mostra che
una sola, A=C8, B=C5, F=C4, è ottima anche per la politica casuale.
La scadenza modifica il significato del punteggio: a 16 minuti esistono
182 ottimi greedy e nessuno consente di terminare una missione.

Due esecuzioni integrali concordano sui risultati e sulle cronologie.
I 195 test del progetto passano. I risultati descrivono i tempi e le
regole del simulatore. Per un confronto futuro con il gruppo scout,
un dato da raccogliere è la prima base scelta da ciascuna pattuglia.

## 60. Dal cammino cronometrato alla stima per tutto il quartiere

Il percorso C6–C9 via angolo misura sullo schema 20 + 67 + 46 = 133 unità.
Il tempo riferito sul campo è 120 secondi. Assumendo passo uniforme, un
tratto di lunghezza L richiede 120 × L / 133 secondi. I due archi del
percorso di riferimento pesano quindi circa 18 e 102 secondi. Solo la loro
somma è misurata. L'uso dei rapporti evita di dover conoscere la scala
assoluta della mappa purché le sue proporzioni siano attendibili.

La [mappa dei tempi](docs/maps/tempi-cammino.md) copre i 43 archi e
le 45 coppie distinte fra P e i nove siti. Per ogni coppia si minimizza la
lunghezza percorribile sul grafo, si applica la proporzione e si arrotonda
una sola volta. Da P a C5 si percorrono 130 unità, quasi quanto il riferimento:
1 minuto e 57 secondi stimati. Lo scenario dello studio assegna invece
4 minuti perché il cammino attraversa quattro archi da un turno ciascuno.

Verificati il ritorno C9–C6 in 120 secondi, la simmetria dei tempi,
la disuguaglianza triangolare e i 195 test del progetto. Il simulatore
e gli esperimenti già raccolti usano i pesi interi di `passi_v1`.
Per verificare la proporzione su una zona diversa si può cronometrare
P–C5 passando da `start_parish`, `parish_north` e `parish_south`
e confrontare il risultato con 1:57.

## 61. Cammino minimo e scelta della disposizione

Per una pattuglia che deve visitare A e B e terminare in F, il cammino
minimo si calcola confrontando P–A–B–F con P–B–A–F. Ogni tratto costa
il tempo del percorso minimo restituito da A*. Enumerando le 504 terne
di `passi_v1`, il minimo globale è 10 minuti di solo viaggio. Lo ottengono
le terne con A e B in C5 e C8, in entrambi gli ordini, e F in C4 o C9.
Il calcolo usa i pesi in minuti dello studio e presuppone la scelta libera
dell'ordine. Servizi e attese entrano poi nella simulazione della partita.

Con A=C5 e B=C8, spostare F da C6 a C4 riduce il cammino minimo da 12
a 10 minuti. Nelle partite registrate con la politica della vicinanza,
P1 finisce rispettivamente a 19 e 17, la coda totale resta di 18
minuti-pattuglia e le missioni concluse entro il minuto 20 salgono da 1 a 2.
In questa istanza le quattro terne di minimo cammino coincidono con le
quattro ottime per il criterio sperimentale greedy. La coincidenza è
verificata su questi dati e dipende dalle regole e dalla scadenza.

## 62. Scegliere due istanze più grandi per il poster

Abbiamo progettato un campus sintetico con 35 nodi, 6 pattuglie e 6 basi
da collocare su 12 siti. Tre diverse aperture nella recinzione permettono
di confrontare le mappe prima di scegliere cosa presentare.

Per le strategie, il varco centrale e due coppie di prove alternative
producono un confronto spiegabile. Al minuto 30 la vicinanza conclude
2 missioni, Casuale ne conclude 3,510 in media esatta sulle 4.096
assegnazioni e MCTS 5 in ciascuno dei 12 semi di verifica. Spostando la
sola base lenta A più lontano, Vicina passa a 5 e Casuale scende a 2,426.
Una disposizione può quindi semplificare la scelta per alcune pattuglie
e peggiorare il risultato per altre.

Per le posizioni, la sequenza obbligata sul campus con due varchi esterni
isola l'effetto del progettista. Fra 665.280 disposizioni, il minimo di
cammino è 11 minuti. La partenza mediana richiede 23 minuti di cammino
e altri 13 di prove. La disposizione ottima permette invece arrivi a
24, 27 e 30, verificati nel simulatore. Le prove di carico arrivano a
64 nodi, 8 basi e 10 pattuglie. Sono dati del motore su mappe sintetiche.
Lo [studio completo](STUDIO_CAMPUS.md) conserva anche le mappe scartate,
i controlli su nuovi semi e le istruzioni per ripetere gli esperimenti.

## 63. Istanze del poster sulla rete dei Passi

Gli esperimenti della sezione 62 usavano una rete sintetica. Per il poster
abbiamo eseguito nuovi confronti sulla rete di `passi_v1`, con la partenza,
i nove siti, i pesi degli archi e le durate delle prove del simulatore locale.
Con tre diverse disposizioni di sei basi, a scadenza 32 si osservano
sia un vantaggio della vicinanza sia un vantaggio di MCTS. Nella disposizione
nord–sud spostare la sola A da C7 a C5 anticipa di quattro minuti ciascun
arrivo con Vicina. Casuale e MCTS migliorano anch'esse.

Per la missione di otto prove in ordine obbligato abbiamo enumerato tutte
le 362.880 disposizioni. Dalla mediana all'ottimo il cammino passa da 51
a 26 minuti. I 17 minuti di servizio e la coda spiegano i completamenti a
43, 46, 49 e 52 con una scadenza abbastanza larga. Le misure valgono per
i tempi di gioco in minuti interi. [Protocollo, dati e configurazioni](POSTER_PASSI.md)

La replica integrale per il paper coincide su tutti gli 11 file. Un secondo
algoritmo ha ritrovato la distribuzione dei costi per tutte le disposizioni.
Il controllo a scadenza 70 chiarisce la differenza fra obiettivi: partendo
dalla disposizione mediana finisce una pattuglia, spostando soltanto H
finiscono tutte e quattro, come con il minimo globale. Il cammino del gruppo
è però più breve con la disposizione globale (26 contro 41 minuti a pattuglia).

## 64. Dalla scelta della pattuglia alla scelta del capo

Il [poster](docs/poster-i-passi.svg) parte dalla decisione che si può vedere
nel replay. Nell'istanza incrociata quattro pattuglie devono procurarsi una
mappa e possono sceglierla in A o in B. Con la strategia della base più
vicina vanno tutte in B e una sola termina la missione entro il minuto 32.
MCTS distribuisce gli ingressi fra A e B e ne arrivano due. Ripetere il
confronto nella disposizione nord–sud cambia il risultato: ne arrivano
quattro con la base più vicina e tre con MCTS.

La seconda domanda riguarda una decisione presa prima della partenza.
Se le otto prove hanno un ordine obbligato, a ogni tappa c'è una sola
meta utile e le tre strategie percorrono gli stessi tragitti con A*.
Questo permette di isolare l'effetto delle posizioni. Con la disposizione
mediana il percorso completo richiede 51 minuti di cammino per pattuglia.
Spostando solo H da C2 a C8 scende a 41. Il minimo globale è 26.

Abbiamo verificato le tre disposizioni con ciascuna delle tre strategie
(nove simulazioni, scadenza 70, seme 100). In quella mediana termina
una pattuglia al minuto 68. Spostando solo H terminano tutte ai minuti
58, 61, 64 e 67. In quella ottima arrivano ai minuti 43, 46, 49 e 52.
Per ciascuna disposizione gli arrivi coincidono fra le strategie.
Per la dimostrazione dal vivo si può partire dal bivio A/B e poi mostrare
lo spostamento di H sulla stessa mappa. [Protocollo e dati](POSTER_PASSI.md)

Per la presentazione su A1 le due domande si leggono dall'alto in basso.
La mappa accanto al secondo confronto permette di indicare C9 e C7, le tappe
prima e dopo H, e di spiegare dove si risparmiano dieci minuti. La colonna
del cammino esclude prove e attese, mentre quella degli arrivi le comprende.
Abbiamo verificato a schermo l'impaginazione del [PDF di stampa](output/pdf/poster-i-passi.pdf)
su una sola pagina di 594 × 841 mm. La leggibilità a distanza resta da
controllare su carta.

## 65. Sette timbri ai Passi, in ordine libero

Per studiare insieme le scelte del capo e quelle delle pattuglie, ciascuna
pattuglia raccoglie sette timbri nell'ordine che preferisce e li porta in F.
A* calcola il tragitto per la meta scelta. Fra gli otto spostamenti possibili
di una base nel sito libero, abbiamo scelto F da C7 a C8 per il minimo
cammino individuale e, a parità, per la mediana sui 5.040 ordini. A ordine
fissato si accorciano 4.320 giri e gli altri 720 hanno la stessa lunghezza.

Con la base più vicina le pattuglie scelgono tutte lo stesso ordine. Il
nuovo sito accorcia l'ultimo tratto di sei minuti e gli arrivi entro 55
minuti passano da due a quattro. Con MCTS gli arrivi medi passano da 1,625
a 2,875 su otto semi, con un peggioramento in una partita. Con Casuale
le pattuglie fanno poca coda, ma il cammino più lungo pesa sul rientro.
La replica delle 548 partite coincide su tutti e sei i file. Il risultato
riguarda questa mappa, le sue durate e le due scadenze sperimentali.
Il prossimo passo è scegliere quali confronti portare alla presentazione.
[Studio, protocollo e partite](STUDIO_PASSI_LIBERO.md)

## 66. I due confronti del poster A1

Per spiegare le strategie partiamo da una disposizione fissa e lasciamo
100 minuti al gruppo per concludere. Qui si vede il costo della dispersione:
la strategia casuale fa risparmiare in media circa tre minuti di fila a
pattuglia rispetto alla base più vicina, ma costa quasi 18 minuti di cammino.
Per spiegare la scelta del capo torniamo alla misura primaria, gli arrivi
entro 55 minuti, e confrontiamo prima e dopo lo spostamento di F.
I 4.320 ordini più brevi su 5.040 sono un conteggio esaustivo. Gli arrivi
MCTS sono medie su otto semi e in uno di questi il risultato peggiora.

Le tabelle sono state ricavate dai registri individuali. Il PDF è stato
controllato a schermo su una singola pagina A1. Nella demo si può seguire
una pattuglia che sceglie la base più vicina e indicare sulla mappa l'ultima
tappa da C9 alla finale, prima in C7 e poi in C8.
[Poster da stampare](output/pdf/poster-i-passi.pdf) · [Sorgente SVG](docs/poster-i-passi.svg)

Per l'impaginazione in inglese abbiamo estratto dal poster la mappa dei
Passi con P e tutti i nove siti. Le etichette identificano C7 come finale
iniziale, C8 come nuova finale e C9 come sede della prova G. Abbiamo
verificato la leggibilità delle etichette nell'esportazione PNG.
[Mappa vettoriale](docs/maps/i-passi-finish-en.svg) · [Immagine da allegare](docs/maps/i-passi-finish-en.png)

## 67. Report del progetto

Il [report in inglese](output/pdf/scout-ai-report.pdf) usa lo stile LaTeX
fornito dal corso. Le prime tre pagine presentano modello, protocollo,
risultati e conclusioni. L'appendice raccoglie la verifica delle distanze,
l'esempio calcolabile a mano e il confronto tra metodi di ricerca delle
posizioni. Abbiamo ricontrollato le medie a 55 minuti sui registri delle
548 partite e verificato l'impaginazione del PDF compilato. La matricola
compare nel frontespizio del PDF. La sezione
«Code and data» del [report](docs/report/project.tex) rimanda al
[repository pubblico](https://github.com/giordanodibugno/scout-ai).

La bibliografia distingue il lavoro di Coulom sulla MCTS da quello di
Kocsis e Szepesvári sulla regola UCT usata per scegliere il ramo da
esplorare. I riferimenti coprono anche A*, l'euristica della base più
vicina, hill climbing, ricerca casuale e simulated annealing. Per la
presentazione riportiamo il confronto diretto fra partite con lo stesso
seme. A 55 minuti MCTS migliora in sei casi su otto, pareggia in uno e
peggiora in uno. In appendice il replay con una sola pattuglia permette
di verificare il tempo di arrivo sommando al cammino i 17 minuti di prove.

## 68. Verifica prima della consegna

Il 7 dicembre abbiamo rieseguito lo studio dei sette timbri ai Passi. Con
gli stessi semi, i sei file della replica coincidono byte per byte con quelli
archiviati. Le 548 partite contengono 2.192 resoconti individuali. Per ogni
pattuglia abbiamo ricontato i minuti di cammino, coda, prova e attesa fino al
completamento o alla scadenza. Ricalcolando le distanze direttamente dagli
archi abbiamo ritrovato gli istogrammi dei 5.040 ordini per tutte le nove
disposizioni e i minuti di cammino di ogni pattuglia arrivata. Sono passati
i 195 test e i verificatori degli studi precedenti sui Passi e sul campus.

Nell'interfaccia, il motore che elabora le due configurazioni del report dà
due e quattro arrivi a 55 minuti con la base più vicina. Sono gli stessi
valori della tabella 2. Nel README ora si distingue il gioco iniziale
dell'editor, con tre basi, dal gioco a otto basi del report e del poster.

Nel report abbiamo esplicitato due scelte che contano per interpretare
i numeri. Il tratto C6–C9 è l'unico cronometrato. Sugli altri archi si
arrotonda per eccesso al minuto, anche quando due incroci sono molto vicini.
Inoltre ogni decisione MCTS riusa il seme della partita e assume note le
durate delle prove e le mete già impegnate. Il confronto appaia quindi le
partite intere. La scelta di F resta geometrica: 4.320 ordini si accorciano,
720 conservano il costo. Se una pattuglia cambia ordine, le code e il suo
esito possono cambiare. Lo mostra il seme 102, con tre arrivi prima e due dopo.

Il PDF finale ha tre pagine di testo e bibliografia e una di appendice.
La tabella degli arrivi, le conclusioni e il confronto tra budget di ricerca
sono nel corpo principale. Prima di usare i minuti simulati per fissare un
orario reale, la verifica sul campo più informativa sarebbe cronometrare i
due percorsi alternativi da G alla finale e la prova B.

## 69. Le due domande del capo prima del gioco

Chi prepara un gioco può avere già un orario di chiusura e voler sapere
quante pattuglie finiranno in tempo. Può anche avere un pomeriggio da
programmare e voler stimare quanto durerà il gioco per il gruppo intero.
Quest'ultima misura va dalla partenza al completamento della prova finale
da parte dell'ultima pattuglia. Se il gioco scade prima, quella partita dà
il numero di pattuglie arrivate e lascia aperta la domanda sulla durata.

Il report ora introduce pattuglie, prove, inventario e code prima
dell'istanza dei sette timbri. Ai Passi, con la base più vicina e F in C7,
due pattuglie finiscono entro i 55 minuti scelti per il test. Nella partita
con 100 minuti a disposizione l'ultima finisce al minuto 59. Con F in C8 i
due risultati sono quattro pattuglie e 53 minuti. La partita lunga è
necessaria anche perché MCTS sceglie tenendo conto della scadenza.

Abbiamo confrontato le definizioni con le regole del simulatore e verificato
il PDF ricompilato: quattro pagine di testo e bibliografia più una di
appendice. Le due tabelle dei risultati si leggono insieme a pagina 3.

Nel report abbiamo esplicitato la regola di ingresso in F. Ogni pattuglia
deve completare le sette prove nell'ordine che preferisce. Il settimo timbro
le permette di entrare in F; il tempo finale si registra quando completa
anche quest'ultima attività. Abbiamo verificato la regola nella configurazione
dello studio e controllato il testo a pagina 2 del PDF ricompilato.

La scelta organizzativa illustrata nella stessa pagina è quale base
trasferire in C8 prima della partita. Il registro delle otto alternative
mostra perché conta anche la mediana: D e F danno entrambe un minimo di
27 minuti di cammino, ma sull'insieme degli ordini la mediana è 52 spostando
D e 47 spostando F. Solo dopo questa scelta si simulano le code e si
confrontano le strategie delle pattuglie.

## 70. Che cosa conclude il progetto

Prima di organizzare un gioco, il capo può provare più disposizioni con le
stesse regole e seguire nel replay la pattuglia che finisce per ultima.
Il corridoio mostra quando conviene anticipare l'ultima tappa scegliendo
per prima una base più lontana. Ai Passi una diversa posizione della
finale rende invece sufficiente seguire la base più vicina per ottenere
il cammino minimo. Anche per la ricerca delle posizioni conta il contesto:
sulle 504 disposizioni dello studio a tre basi conosciamo l'ottimo e
possiamo misurare quanto spesso ogni metodo lo raggiunge a budget diversi.

Il calcolo a mano del corridoio compare solo nell'appendice del report
(pagina 5 del PDF verificato). Nella conclusione l'esempio dei Passi basta
a spiegare perché conviene valutare insieme disposizione e strategie.
Una partita reale permetterebbe di confrontare percorsi scelti,
code e tempi finali con quelli simulati. La partenza comune nello studio
principale lascia aperta anche la questione dell'equità fra partenze diverse.
Il valore educativo del gioco richiede il riscontro dei ragazzi e dei capi.
Abbiamo ricontrollato gli esempi nei registri e la conclusione a pagina 4
del PDF ricompilato.

## 71. Come leggere i confronti del report

Nella figura 1 le lettere indicano le attività, mentre C1–C9 identificano
i siti che possono ospitarle. Per esempio, G è la prova collocata in C9.
Nella tabella 2 si leggono due unità diverse. Il passaggio da 1,625 a
2,875 per MCTS riguarda il numero medio di pattuglie che finiscono per
partita. A destra le percentuali descrivono invece quante coppie, sul totale
della stessa strategia, hanno più arrivi con F a C8, altrettanti o meno.
Per MCTS il 75% significa che in sei coppie su otto è arrivata almeno una
pattuglia in più dopo lo spostamento. Le altre due coppie danno un pareggio
e un peggioramento, ciascuno pari al 12,5%. Abbiamo ricalcolato le quote
dai registri a 55 minuti: per Casuale migliorano 15 coppie su 128 (11,7%),
mentre per Base più vicina il 100% si riferisce all'unica coppia deterministica.

La figura 2 a pagina 3 spiega perché fra gli otto spostamenti in C8
abbiamo scelto F. Nel pannello di sinistra ogni lettera è la base spostata.
I minimi di cammino raggruppano D e F a 27 minuti, A a 28, B ed E a 29,
G a 30, C e H a 31. Nel pannello di destra restano le due alternative a
pari merito. Sui 5.040 ordini la mediana è 47 minuti spostando F e 52
spostando D. I due pannelli provengono dal registro delle disposizioni.
La tabella 2 misura poi l'effetto in partita, includendo le code.

Abbiamo reso esplicite queste convenzioni alla prima lettura e introdotto
il confronto a tre basi prima di citarne i risultati nella conclusione.
Il PDF ricompilato ha quattro pagine principali e una di appendice. Nel
controllo delle cinque pagine il corridoio compare soltanto nell'appendice.

La bibliografia finale comprende le quattro fonti citate nel corpo del
report per A*, base più vicina, MCTS e UCT. I riferimenti a Luke e
Kirkpatrick comparivano solo nel confronto supplementare in appendice
e sono stati rimossi dalla versione per la consegna.

## 72. I due effetti dello spostamento della finale

La figura 3 accosta due misure che rispondono a domande diverse. Per
Nearest, con 55 minuti disponibili gli arrivi passano da due a quattro.
Nelle partite con scadenza 100, il tempo effettivo dell'ultima pattuglia
scende da 59 a 53 minuti. Per ogni strategia abbiamo verificato i valori
delle barre sui registri individuali, sugli aggregati e sulle tabelle 1 e 2.
La figura 1 conserva i percorsi della mappa originale e indica anche quale
prova occupa ciascun sito. Il confronto delle due configurazioni conferma
che cambia soltanto F, da C7 a C8. Il report rivisto dedica una sezione
autonoma ai limiti e alle verifiche sul campo. Sono state controllate tutte
le cinque pagine principali e la pagina di appendice.
