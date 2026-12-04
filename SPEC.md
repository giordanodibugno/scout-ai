# Scout AI - Specifica del primo gioco deterministico

Versione 0.1, 6 novembre 2026. Stato: **SPECIFICATO; configurazione e stato
iniziale, movimento, code, servizi, chiusura automatica, timeout, attesa
volontaria, turno completo e registrazione degli eventi IMPLEMENTATI e
verificati con decisioni prescritte**.
La proposta universitaria è già approvata; queste sono le scelte del primo
modello eseguibile da discutere prima di scrivere il simulatore.

Le sezioni 1-8 mantengono le regole di `deterministic_v1`. La sezione 9
specifica l'estensione 0.2 con ingresso esplicito, implementata e verificata
su una seconda stella di controllo, `explicit_entry_v1`.

## 1. Scopo e confini

Simulare quattro pattuglie che si spostano fra basi, attendono il proprio turno
e completano una missione con prerequisiti. A configurazione e azioni fissate
deve corrispondere una sola traccia. Non sono presenti probabilità, punteggi,
fallimenti delle prove, scambi, interferenze sui sentieri o informazioni nascoste.
Le durate non rappresentano misure raccolte sul campo.

Il motore futuro sarà Python 3.12, senza dipendenze aggiuntive per questo passo,
indipendente da interfaccia, politiche e ottimizzatori. Questa specifica non
implementa né MCTS né ricerca di configurazioni.

## 2. Configurazione `deterministic_v1`

Tempo discreto in minuti interi, partenza `t = 0`, scadenza `deadline = 20`.
Pattuglie `P1`, `P2`, `P3`, `P4`, tutte inizialmente libere in `S`, senza oggetti
né prove completate. Gli identificatori stabiliscono l'ordine `P1 < P2 < P3 < P4`.

Mappa a stella, archi bidirezionali; ogni arco richiede un minuto:

```text
    A
    |
B - S - F
```

Gli unici archi sono `S-A`, `S-B`, `S-F`. Da `A` a `B` si passa da `S` e si
impiegano due minuti, con una decisione intermedia. Non si sceglie implicitamente
un percorso minimo. Nessun limite di capienza sui nodi o sugli archi.

| Base | Durata | Capacità | Prerequisiti | Effetti |
| --- | ---: | ---: | --- | --- |
| `A` - Segnale | 2 | 1 | `A` non completata | Completa `A`, consegna un `token` |
| `B` - Orientamento | 3 | 1 | `B` non completata | Completa `B`, consegna una `map` |
| `F` - Missione | 2 | 1 | `A` e `B` completate, un `token` e una `map`, `F` non completata | Consuma il `token` all'inizio; completa `F` alla fine |

Ogni prova può essere svolta una sola volta per pattuglia. Gli effetti di `A`
e `B` avvengono al termine del servizio, senza consumo di materiali all'ingresso.
Il `token` è personale, consumabile, non trasferibile. La `map` è personale,
riutilizzabile: serve per accedere a `F` e rimane dopo l'uso. In questa versione
ha un solo impiego; non stiamo ancora studiando scelte fra usi alternativi.
La capacità di ogni base è una risorsa condivisa riutilizzabile, occupata solo
durante il servizio. Gli oggetti non si perdono in coda o durante il viaggio.

## 3. Stato osservabile e azioni

Lo stato comprende tempo, configurazione, code ordinate e occupante di ogni
base. Per ogni pattuglia registra identificatore, modalità, posizione o arco
di viaggio, istante di arrivo/fine servizio/prossima decisione se pertinente,
prove completate, inventario e tempo di completamento (inizialmente assente).
Le modalità sono `idle`, `traveling`, `queued`, `serving`, `completed`,
`timed_out`. Una pattuglia ha una sola modalità e una sola collocazione:
nodo se ferma, coppia origine/destinazione se in viaggio.

L'implementazione registra anche `GameState.status` (`running`, `completed`,
`timed_out`) e `ended_at`, assente finché la partita è in corso. Per le pattuglie
incomplete `mode_before_timeout` conserva la modalità dopo gli eventi della
scadenza, prima del congelamento; gli altri dati rimangono nella fotografia
finale. `finish_time` resta assente per chi non completa F.

Una politica riceve l'intero stato e sceglie solo per pattuglie `idle` abilitate
a decidere nell'istante corrente. Ogni decisione è una delle seguenti:

| Azione concettuale | Precondizioni | Effetto |
| --- | --- | --- |
| `move(destination)` | Nodo adiacente; se destinazione è una base, prova non completata e prerequisiti posseduti | Inizia un viaggio, arrivo a `t + 1` |
| `wait()` | Pattuglia libera | Rimane al nodo; prossima decisione a `t + 1` |

Nel codice `Wait()` e un'azione senza parametri; `start_wait(state, patrol_id,
Wait())` lascia la modalita `idle` e imposta `next_decision_time = t + 1`.
La funzione non fa avanzare l'orologio. Prima del minuto successivo non
sono ammesse altre azioni della stessa pattuglia. Non modifica code, capacita,
inventari o prove completate.

Raggiungere una base comporta automaticamente richiederne il servizio. Non
esiste una scelta separata di ingresso in coda. Da una base completata si può
tornare a `S` oppure attendere. Non si può abbandonare una coda, interrompere un
servizio o cambiare destinazione in viaggio. Dopo `F` la pattuglia rimane lì
e non compie altre azioni. L'attesa volontaria non è attesa in coda.

Il motore deve rifiutare azioni non ammissibili e decisioni mancanti o aggiuntive
con un errore esplicito, senza correggerle o scegliere una politica di riserva.
Prima di applicare il gruppo di azioni verifica che tutte siano valide; in
caso di errore nessuna di esse viene applicata. L'API `step(state, decisions)`
riceve un dizionario `patrol_id -> Move | Wait`; le chiavi devono coincidere
con gli ID restituiti da `ready_patrol_ids(state)`. Le pattuglie occupate,
concluse o non ancora abilitate non devono ricevere una decisione. Se nessuno
deve decidere, si passa `{}`. Non vengono aggiunte attese implicite per
compensare decisioni mancanti.

## 4. Ordine degli eventi e code

Un intervallo di viaggio o servizio è semiaperto: un servizio iniziato a `t`
con durata `d` occupa la base in `[t, t+d)`. A `t+d` la capacità è disponibile.
Per il primo motore si propone un ciclo sui minuti, senza coda di eventi
generale: con quattro pattuglie e scadenza 20 è sufficiente e facile da leggere.

In ciascun istante `t` da 0 alla scadenza, nell'ordine:

1. Completare tutti i viaggi e servizi che terminano a `t`; assegnare gli
   effetti, liberare le basi, segnare chi ha completato `F`. Un arrivo in `S`
   rende liberi; un arrivo in una base inserisce la pattuglia nella sua coda
   in modalità `queued`, registrando l'istante di arrivo.
2. Se tutte le pattuglie hanno completato, terminare. Se `t = deadline`,
   congelare la partita e segnare le altre `timed_out`, conservando anche la
   loro condizione precedente per il resoconto. Non iniziare nuovi servizi
   o azioni. Un completamento esattamente alla scadenza è quindi valido.
3. Raccogliere le decisioni delle pattuglie libere da una stessa fotografia
   dello stato dopo i completamenti. Questa fotografia include tutti i nuovi
   arrivi nelle code. Validare l'intero gruppo, poi avviare viaggi e attese. Chi termina
   `A` o `B` può partire subito; nessuna azione ha durata zero.
4. Ordinare ciascuna coda, inclusi i nuovi arrivi, per
   `(arrival_time, patrol_id)`. Servire prima chi è arrivato prima; a parità
   esatta prevale l'identificatore. Una pattuglia già in coda precede quindi
   un nuovo arrivo. Se la base è libera, estrarre la prima pattuglia e avviare
   il servizio; a `F` consumare il `token` in questo momento. Non eseguire
   altre decisioni nello stesso minuto.

All'istante iniziale il punto 1 è vuoto. Il tempo avanza di un minuto dopo il
punto 4. Il timeout non restituisce un `token` già speso per un servizio in
corso. Al congelamento non si completano servizi futuri.

Una chiamata a `step` riceve lo stato dopo completamenti e arrivi a t, applica
le decisioni e avvia i servizi a t, poi chiama `advance_time`.
Lascia lo stato aggiornato sul posto al tempo t+1, dopo completamenti e arrivi,
prima delle nuove decisioni e dei nuovi avvii; il valore restituito e `None`.
Per esempio, il turno a t=0 porta alle code a t=1; il turno a t=1 avvia
i servizi a 1 prima di avanzare a 2. Non si aggiunge attesa fra arrivo e servizio.

I controlli di tutte le azioni leggono lo stato prima di qualsiasi effetto
del gruppo. Chi sceglie le azioni deve raccoglierle da quello stesso stato;
la funzione riceve scelte gia raccolte, non esegue politiche. Per gli stati
coerenti dello scenario supportato, decisioni mancanti, aggiuntive o non valide
sollevano `ValueError` senza modificare tempo, pattuglie, basi o stato di chiusura.

Nel codice, il controllo di chiusura è automatico alla fine di `advance_time`.
Dopo la chiusura, `step`, `start_move`, `start_wait` e `advance_time` rifiutano la chiamata con
`ValueError` senza modifiche; `start_services` non ha effetti. Code e occupanti
conservati al timeout descrivono la situazione finale, non attività ancora in
esecuzione. Il blocco riguarda le funzioni del motore; lo stato resta una
struttura dati modificabile direttamente dal codice.

Il criterio per gli arrivi simultanei è convenzionale e può favorire gli ID
iniziali: la riproducibilità non dimostra equità. Negli esperimenti futuri si
dovranno ruotare le assegnazioni delle politiche agli ID, mantenendo la regola.

### 4.1 Cronologia implementata

Dal 10 novembre 2026 `GameState.events` conserva in memoria i fatti gia
avvenuti, senza modificare le regole precedenti. Ogni `GameEvent` immutabile
contiene `time`, `kind` e i campi pertinenti fra `patrol_id`, `origin`,
`destination`, `base_id`; quelli non pertinenti sono `None`.

| `EventKind` | Significato e campi pertinenti oltre a `time` e `kind` |
| --- | --- |
| `MOVE_STARTED` | Partenza: pattuglia, origine, destinazione |
| `ARRIVED` | Arrivo effettivo: pattuglia, origine, destinazione |
| `QUEUE_ENTERED` | Ingresso automatico in coda: pattuglia, base |
| `WAIT_STARTED` | Inizio attesa volontaria di un minuto: pattuglia, `origin` come nodo corrente |
| `SERVICE_STARTED` | Inizio prova e relativi consumi: pattuglia, base |
| `SERVICE_COMPLETED` | Fine effettiva della prova e relativi premi: pattuglia, base |
| `PATROL_COMPLETED` | Missione conclusa dopo F: pattuglia, base |
| `PATROL_TIMED_OUT` | Pattuglia incompleta alla scadenza: pattuglia |
| `GAME_COMPLETED` | Chiusura con tutte concluse, nessun altro campo |
| `GAME_TIMED_OUT` | Chiusura alla scadenza con incomplete, nessun altro campo |

La cronologia nasce vuota. La posizione nella lista conserva l'ordine delle
transizioni nello stesso minuto: completamenti nell'ordine delle basi nella
configurazione, arrivi per ID, controllo di chiusura, poi eventuali decisioni
e avvii dei servizi. `QUEUE_ENTERED` segue il corrispondente `ARRIVED`;
in S non si entra in coda. `PATROL_COMPLETED` segue la fine di F.
I timeout individuali sono ordinati per ID e precedono `GAME_TIMED_OUT`.
Un turno termina dopo completamenti, arrivi e controllo di chiusura;
decisioni e nuovi avvii appartengono alla chiamata successiva allo stesso minuto.

Le azioni vengono registrate solo dopo la validazione: un gruppo rifiutato
non cambia neanche la cronologia. Nessun evento preannuncia completamenti
futuri; al timeout non si registra la fine di servizi incompleti. Dopo la
chiusura non vengono aggiunti eventi dalle API del motore.
Premi e consumi sono quelli della configurazione, senza eventi separati
per oggetto. `scout_ai.demo` esegue la traccia prescritta e stampa gli eventi
in italiano, nell'ordine della lista, prima dei tempi finali. La formattazione
resta fuori dal simulatore e non modifica lo stato. Metriche individuali,
occupazione delle basi e riepilogo sono implementati come descritto nella
sezione 6. Il ripristino dello stato dalla cronologia resta futuro.
La lista e modificabile direttamente; eventi costruiti manualmente non sono
validati e modifiche dirette allo stato non vengono registrate.

## 5. Primo esempio calcolabile a mano

Questa è una **sequenza prescritta per verificare il motore**, non una politica
intelligente e non un risultato sperimentale. `P1` e `P2` scelgono l'ordine
`A, B, F`; `P3` e `P4` scelgono `B, A, F`. A ogni servizio completato partono
subito verso `S`, poi alla decisione successiva verso la prossima base.
Nessuno sceglie `wait()`.

| Pattuglia | Prima base: arrivo, servizio | Seconda base: arrivo, servizio | Finale: arrivo, servizio | Fine | Attesa totale in coda |
| --- | --- | --- | --- | ---: | ---: |
| `P1` | `A`: 1, [1,3) | `B`: 5, [7,10) | `F`: 12, [12,14) | 14 | 0 + 2 + 0 = 2 |
| `P2` | `A`: 1, [3,5) | `B`: 7, [10,13) | `F`: 15, [16,18) | 18 | 2 + 3 + 1 = 6 |
| `P3` | `B`: 1, [1,4) | `A`: 6, [6,8) | `F`: 10, [10,12) | 12 | 0 + 0 + 0 = 0 |
| `P4` | `B`: 1, [4,7) | `A`: 9, [9,11) | `F`: 13, [14,16) | 16 | 3 + 0 + 1 = 4 |

Passaggi che fissano le ambiguità principali:

- A `t = 1` gli arrivi sono simultanei: `P1` precede `P2` in `A`, `P3`
  precede `P4` in `B`.
- A `t = 3` `P1` ottiene il `token` e parte per `S`; `P2` inizia `A`
  nello stesso istante, senza un minuto di pausa.
- A `t = 5` `P1` arriva in `B`, già occupata da `P4`, e si mette in coda.
- A `t = 7` `P4` termina `B` mentre arriva `P2`: la coda preesistente dà
  il turno a `P1`, che attendeva da `t = 5`.
- A `t = 10` `P3` entra in `F` con entrambi i prerequisiti, spende il
  `token` e conserva la `map`; il completamento arriva soltanto a `t = 12`.
- A `t = 12` `P3` termina `F` mentre arriva `P1`: `P1` inizia subito.
- A `t = 18` termina `P2`; la partita si chiude prima della scadenza 20.

Controllo aritmetico per ogni pattuglia: cinque archi percorsi = 5 minuti di
viaggio; tre servizi = `2 + 3 + 2 = 7` minuti. Quindi
`finish_time = 5 + 7 + queue_wait`: rispettivamente 14, 18, 12, 16.
La somma delle attese è 12, la media 3, la media dei completamenti 15,
il completamento dell'ultima pattuglia 18 e il divario massimo 6 minuti.
Alla fine ciascuna pattuglia conserva una `map`, zero `token` e tre prove
completate; quattro `token` sono stati prodotti e quattro consumati.

## 6. Obiettivi e misure, senza ottimizzazione implementata

Obiettivo della pattuglia: completare `F` entro la scadenza e cercare di
ridurre il proprio tempo di completamento. Non c'è una classifica a punti.
La competizione riguarda la capacità condivisa delle basi.

Il progettista osserva separatamente:

- frazione delle pattuglie che completano entro la scadenza;
- tempi individuali e media dei completamenti delle sole pattuglie concluse;
- tempo dell'ultima conclusione e divario massimo, solo se tutte concludono;
- attesa totale e media in coda, e occupazione di ciascuna base.

L'attesa in coda è `service_start - arrival_time`, zero se il servizio parte
subito. Se il timeout interrompe una coda, si conta solo fino alla scadenza.
L'occupazione è il tempo in servizio entro la durata effettiva della partita
diviso tale durata. Nell'esempio le occupazioni di `A`, `B`, `F` sono
`8/18`, `12/18`, `8/18`. Viaggi e attese volontarie vanno registrati a parte.

Per chi non termina, il tempo di completamento resta assente; con zero
completamenti anche la media resta assente. La media sui soli completamenti
non va confrontata ignorando la frazione completata. Non fissiamo ancora una
fitness, pesi fra equità/attese/durata o criteri di accettabilità educativa.

Dal 10 novembre 2026 sono IMPLEMENTATE le metriche individuali tramite
`evaluation.evaluate_patrols(state)`: `PatrolMetrics` contiene identificatore,
minuti in viaggio, coda, servizio e attesa volontaria, oltre al completamento
eventuale. Il calcolo richiede una partita chiusa e una cronologia completa
e coerente; legge gli eventi senza modificare lo stato. Gli intervalli ancora
aperti sono troncati a `ended_at`, senza attribuire completamenti futuri.
La demo mostra una tabella per pattuglia, con `--` per un completamento assente.
Sono IMPLEMENTATI anche `evaluate_bases` e `evaluate_game`. `BaseMetrics`
contiene minuti occupati e frazione di utilizzo, per capacita uno; i servizi
incompleti contano solo fino alla chiusura. Il denominatore e la durata
effettiva da zero a `ended_at`, non la scadenza configurata. Con durata nulla
il rapporto e assente. `GameReport` riunisce metriche individuali e delle
basi come tuple immutabili e il riepilogo del gioco: conteggio e frazione
delle concluse, attesa totale e media su tutte le pattuglie, media dei
completamenti delle sole concluse, ultimo completamento e divario soltanto
se tutte terminano. Con zero completamenti la media resta assente.
Il riepilogo richiede almeno una pattuglia. La demo mostra sempre anche
conteggio e quota delle non concluse, prima delle medie, e usa `--` per i
valori assenti. I criteri sono quelli definiti sopra, senza fitness introdotta.

## 7. Invarianti e verifiche future

Questi sono criteri per il motore completo. I test attuali verificano
configurazione, condizioni iniziali, indipendenza dei dati, partenze e arrivi
(archi bidirezionali, durata, prerequisiti, mosse rifiutate senza modifiche),
ordine delle code, avvio e completamento dei servizi, consumo all'ingresso,
premi e limiti temporali. Un test con partenze prescritte riproduce la traccia
della sezione 5, verificando servizi, attese, tempi finali e invarianti su code,
occupanti e risorse a ogni minuto. Chiusura anticipata, completamento esattamente
alla scadenza, timeout e stato invariato dopo la chiusura sono verificati.
L'attesa volontaria e verificata per disponibilita, distinzione dalla coda e
assenza di effetti su risorse e altre pattuglie. Il turno completo e verificato
per copertura delle decisioni, rifiuto senza modifiche dei gruppi non validi e
indipendenza dall'ordine dei dizionari. La traccia tramite turni e confrontata
con le primitive alle scadenze 20, 18 e 17, includendo la cronologia degli eventi.
I test ricostruiscono servizi, attese e tempi finali dai soli eventi e controllano
ordine, indipendenza fra partite, rifiuti senza eventi e chiusura senza
completamenti futuri. Le metriche verificano anche occupazione effettiva,
riepilogo manuale, timeout parziale, zero completamenti e divario zero nel
caso con una sola pattuglia. Restano criteri di riferimento:

1. Ogni pattuglia occupa esattamente un nodo o un arco e una sola modalità;
   nessuna compare in due code o è contemporaneamente in coda e in servizio.
2. Una base serve al massimo una pattuglia; nessun servizio o viaggio termina
   prima della propria durata; il tempo non torna indietro.
3. Le prove non si ripetono e `F` inizia solo con entrambi i prerequisiti.
   Inventari mai negativi; per ogni pattuglia `token` prodotti = posseduti +
   consumati, anche se il timeout interrompe `F`; la `map` non si consuma.
4. La traccia prescritta riproduce tabella, ordine delle code, inventari e
   metriche della sezione 5, senza dipendere dall'ordine di iterazione dei dati.
5. Casi mirati: movimento non adiacente, ingresso prematuro in `F`, ripetizione
   di una prova, azione di una pattuglia occupata e gruppo di decisioni invalido.
6. Confine temporale: con le stesse azioni e scadenza 18 tutte concludono;
   con scadenza 17 `P2` è in servizio a `F`, ha già speso il `token` ma non
   completa. Un'attesa volontaria deve differire dalla permanenza in coda.

## 8. Budget, limiti e prossimo passo

Il primo controllo riguarda un solo scenario e una sola sequenza prescritta:
quattro pattuglie, al massimo 21 istanti da 0 a 20 inclusi. È un limite del
ciclo temporale, non una misura di prestazioni. Nessuna ricerca, rollout o
budget algoritmico è ancora implementato; non esistono seed per questa traccia.

La mappa simmetrica e le durate piccole servono a spiegare le regole. Il caso
non dimostra efficacia delle strategie né validità per un vero grande gioco.
Configurazioni arbitrarie, cooperazione, materiali scambiabili, incertezza,
politiche automatiche e interfaccia sono passi successivi distinti.

Implementati: configurazione, stato iniziale, partenze, arrivi, ingresso in coda
e servizi fino al completamento. La traccia della sezione 5 e riprodotta in
un test con partenze prescritte; chiusura automatica e timeout sono implementati.
Attesa volontaria, turno completo e registrazione degli eventi sono implementati.
La demo mostra localmente la cronologia della partita prescritta e i tempi finali.
Sono implementate anche durate individuali, occupazione delle basi e
statistiche complessive della sezione 6, verificate sull'esempio e su timeout
con intervalli incompleti. Le coordinate e la configurazione della griglia
sono implementate secondo SPEC_GRID.md; il prossimo passo e un test
permanente della traccia completa prima di A*.
Nessun algoritmo AI prima di verificare questa
traccia. Le regole e l'esempio restano il riferimento: eventuali revisioni
andranno motivate e versionate, senza adattarle per migliorare i risultati.

## 9. Estensione 0.2 - Movimento e ingresso distinti

Stato: **IMPLEMENTATO e verificato, 10 novembre 2026**. Questa estensione
prepara mappe stradali con transito attraverso i luoghi delle prove. La
specifica della griglia con percorsi alternativi e in [SPEC_GRID.md](SPEC_GRID.md).
Coordinate, factory della griglia, euristica Manhattan e ricerca A* sono
implementate; l'ordine delle basi nelle demo rimane prescritto.

### 9.1 Identita e posizione

`BaseConfig.base_id` identifica la prova, `node_id` indica dove si trova.
Code, oggetti e prerequisiti si riferiscono agli ID delle basi; la posizione
della pattuglia e un nodo o un viaggio. `GameConfig.final_base_id` indica
la prova che conclude la missione: la logica non dipende dalla lettera F.

`GameConfig.automatic_base_entry` seleziona esplicitamente la regola:

- `True` in `deterministic_v1`: arrivare al nodo della base inserisce in
  coda; i requisiti sono controllati prima della partenza, come nelle sezioni
  precedenti. In questa modalita e ammessa al massimo una base per nodo.
- `False` in `explicit_entry_v1`: arrivare lascia la pattuglia `IDLE` e
  abilitata a scegliere. I requisiti della prova non limitano il transito;
  si puo attraversare anche il nodo di una prova gia conclusa.

La stella di controllo `explicit_entry_v1` ha nodi S, N1, N2, N3, con tre
archi bidirezionali di durata uno da S agli altri nodi. A si trova in N1,
B in N2, F in N3. Pattuglie, scadenza, durate, capacita, premi e requisiti
sono quelli di `deterministic_v1`. Due basi possono condividere un nodo in
modalita esplicita: l'azione sceglie la base tramite il suo ID.

### 9.2 Azione EnterBase e tempo

`EnterBase(base_id)` e ammessa solo nella modalita esplicita, per una
pattuglia libera su un nodo, abilitata a decidere e prima della chiusura.
La base deve esistere e trovarsi nel nodo corrente; deve essere ancora da
completare, con prerequisiti e oggetti richiesti posseduti.

L'azione inserisce in coda e occupa la scelta di quel turno. Non aggiunge
un minuto di trasferimento: la richiesta avviene a t e il servizio puo
iniziare a t, dopo tutte le decisioni. Non si puo scegliere anche un
movimento nello stesso turno. Se la base e occupata si attende in coda.
La sezione 11 disciplina l'uscita volontaria nei turni successivi. Oggetti e consumi cambiano all'avvio effettivo
del servizio, come nel primo scenario, non alla richiesta.

La primitiva `start_enter_base(state, patrol_id, action)` registra la
richiesta senza avanzare l'orologio o avviare servizi. `step` accetta
`Move | Wait | EnterBase`, valida il gruppo prima degli effetti, avvia
i servizi e avanza di un minuto come prima. Una richiesta rifiutata non
modifica nemmeno gli eventi. A partita chiusa le nuove richieste sono rifiutate.

### 9.3 Code ed eventi

In modalita esplicita `queue_arrival_time` indica l'istante della richiesta,
distinto dall'arrivo fisico al nodo. La coda e ordinata per
`(request_time, patrol_id)`: restare vicino alla base senza richiedere
l'ingresso non concede precedenza. Chi gia attende precede richieste nuove.

L'arrivo produce solo `ARRIVED`. L'ingresso produce `QUEUE_ENTERED`, seguito
da `SERVICE_STARTED` solo quando c'e capacita libera. Non serve un nuovo
tipo di evento: richiesta, attesa e servizio restano ricostruibili dalle
metriche esistenti. Le code vengono ordinate anche usando la primitiva;
gli avvii vanno eseguiti dopo tutte le richieste simultanee. `step` garantisce
questa sequenza e l'indipendenza dall'ordine dei dizionari.

Completamenti, arrivi e chiusura sono elaborati prima delle nuove decisioni.
Arrivare a una base esattamente alla scadenza lascia quindi la pattuglia
libera prima del timeout, senza una successiva possibilita di ingresso.

### 9.4 Esempio e verifiche

Esempio locale con una pattuglia:

| Minuto della decisione | Scelta | Effetto e stato restituito da step |
| --- | --- | --- |
| 0 | Move("N1") | Arrivo a 1: libera in N1, coda A vuota |
| 1 | EnterBase("A") | Richiesta e servizio a 1, fine prevista 3; stato restituito a 2 |
| 2 | Nessuna, gruppo vuoto | A completa a 3, token assegnato, pattuglia libera in N1 |

I 13 nuovi test verificano posizione/identita, transito, requisiti all'ingresso,
consumo solo all'avvio, code per richiesta e ID, due basi nello stesso nodo,
missione finale configurabile, rifiuti senza effetti e turni misti atomici.
Con rotte prescritte e richieste immediate, il resoconto completo coincide
con quello di `deterministic_v1` alle scadenze 20, 18 e 17. I test del primo
scenario continuano a verificare le sue regole originarie. La demo permette
di selezionare `explicit_entry_v1` e riprodurre la partita completa, con
P1/P2 su A-B-F, P3/P4 su B-A-F e ingresso immediato. Un ulteriore test
controlla questa esecuzione e il suo resoconto. Totale a quel passo: 94 test.

## 10. Griglia sintetica e percorsi A* - IMPLEMENTATI

[SPEC_GRID.md](SPEC_GRID.md) definisce nove incroci e dodici archi, coordinate,
posizioni delle basi e costi di riferimento. `scenarios.grid_v1()`, le coordinate
e l'euristica Manhattan sono implementati. `pathfinding.astar_path` cerca il
percorso minimo e la demo lo traduce in singoli `Move`, seguiti da `EnterBase`
alla destinazione. P1/P2 mantengono A-B-F, P3/P4 B-A-F: non e una ricerca
dell'ordine ottimo delle basi. La traccia completa e verificata stabilmente
alle scadenze 20 e 21; A* e confrontato con Dijkstra su tutte le 81 coppie.
Il progetto ha 131 test superati, incluse le successive verifiche delle basi
candidate e dei due criteri di scelta descritte nel BOOK, sezioni 30-32.
Le regole delle stelle restano invariate.

## 11. Uscita volontaria dalla fila — regola di dominio concordata

**Implementato per il gioco a ingresso esplicito.** All'arrivo una
pattuglia può osservare la fila prima di chiedere l'ingresso. Anche dopo
essersi accodata, finché aspetta, può rinunciare al posto e scegliere
un'altra destinazione. Una visita successiva richiede un nuovo ingresso in
fondo alla fila. Una prova già in servizio prosegue fino al completamento.

Nel turno la pattuglia in coda può fornire `LeaveQueue(base_id, next_action)`.
L'omissione conserva il posto. Il motore valida insieme l'uscita e l'azione
successiva prima di applicarle. All'istante t registra `QUEUE_LEFT`, seguito
allo stesso t dalla partenza, dall'attesa volontaria o dalla richiesta a
un'altra prova nello stesso nodo. Poi assegna i servizi liberi. Al ritorno
valgono il nuovo istante di richiesta e lo spareggio ordinario per ID.

La rinuncia termina l'intervallo di attesa. Per esempio, ingresso a 2 e
uscita a 5 danno 3 minuti di coda. Le pattuglie rimaste conservano il loro
ordine. Per stimare l'attesa di chi è già in fila conta la sua posizione:
chi entra dopo di lei non la ritarda.

La politica `queue` assume durate note e visibilità delle file nel nodo
corrente. Il capo base comunica il tempo residuo del servizio attivo.
Il punteggio in minuti è viaggio minimo + attesa stimata + propria prova.
Con capacità uno l'attesa sul posto è il residuo più la durata della prova
per ogni pattuglia davanti. All'arrivo conta tutta la fila già formata.
Per le basi remote l'attesa stimata è zero (ipotesi ottimistica).
Si conserva la meta corrente a parità, poi si spareggia per ID.
