# Due istanze nuove per il poster di Scout AI

**Per le strategie sceglierei il campus con un varco centrale e prove alternative. Per la progettazione sceglierei il campus con due varchi esterni e sei prove in sequenza.** La prima istanza permette anche di incrociare le due domande sullo stesso gioco. La seconda permette di verificare matematicamente se una disposizione è davvero ottima.

![Mappa delle prove alternative e confronto fra due disposizioni della sequenza obbligata](results/campus_v1/mappe.svg)

I campus sono sintetici. Ogni mappa ha 35 incroci, 6 pattuglie, 6 prove a capacità uno e 12 siti candidati fissati prima dei test. Ogni collegamento stradale richiede un minuto. Le tre mappe differiscono solo per i passaggi nella recinzione centrale. Abbiamo selezionato le istanze su un primo insieme di semi e disposizioni, poi verificato le conclusioni su altri casi. Il budget iniziale di MCTS è di 16 iterazioni per decisione. [Protocollo iniziale](experiments/PROTOCOLLO_CAMPUS.md)

## Quale politica aiuta la pattuglia?

Ogni pattuglia parte con un buono. A o B ritirano il buono e danno la mappa. C o D ritirano la mappa e danno il codice. E scambia il codice per un sigillo, da consegnare in F. Ogni pattuglia completa quattro prove, ma sceglie due volte. Le durate in minuti sono A=5, B=2, C=3, D=2, E=2, F=1. Una base lenta vicina e una più rapida oltre la recinzione rappresentano alternative plausibili: raggiungerle e mettersi in fila hanno costi diversi.

| Varchi | Base più vicina, concluse al 30 | Casuale, media di selezione (32 semi) | MCTS, media di selezione (4 semi) | Casuale, media esatta verificata in seguito |
| --- | ---: | ---: | ---: | ---: |
| Tre passaggi | 2 | 3,625 | 5 | 3,806 |
| Due esterni | 2 | 3,531 | 5 | 3,689 |
| **Uno centrale** | **2** | **3,281** | **5** | **3,510** |

Il varco centrale separa maggiormente le prime due politiche in selezione. L'enumerazione successiva conferma la scelta, ma ridimensiona il vantaggio di MCTS su Casuale da 1,72 a **1,49 pattuglie**. Con un campione piccolo sarebbe stato facile ingigantire l'effetto.

**Perché possiamo dirlo con precisione?** Ogni pattuglia può seguire AC, AD, BC o BD, poi passa sempre da E e F. Casuale estrae uniformemente a ciascun bivio. Con sei pattuglie ci sono 4⁶ = 4.096 assegnazioni equiprobabili. Abbiamo simulato separatamente ciascuna assegnazione su ogni mappa. Sul varco centrale ne finiscono cinque in 523 casi, quattro in 1.502, tre in 1.619, due in 446 e una in 6. Nessuna assegnazione porta tutti al traguardo entro il minuto 30. Il massimo di cinque riguarda questo insieme di itinerari con ingresso immediato e le regole di precedenza del simulatore. [Tutte le assegnazioni sul varco centrale](results/campus_v1/orders_central.jsonl)

| Scadenza, semi di verifica | Base più vicina | Casuale, 128 semi | MCTS, 12 semi |
| --- | ---: | ---: | ---: |
| 27 minuti | 1 | 2,656 | 4 in ogni partita |
| **30 minuti** | **2** | **3,477** | **5 in ogni partita** |
| 33 minuti | 2 | 4,328 | 6 in ogni partita |

Con Vicina tutte scelgono A, a un minuto dalla partenza. A serve una pattuglia ogni cinque minuti, B rimane libera. Al minuto 30 il gruppo ha accumulato 75 minuti-pattuglia di coda. Con MCTS, nel seme 100, P01 comincia in A e le altre cinque vanno in B. P02 raggiunge B al minuto 5 e conclude al 21, due minuti prima di P01. La coda totale scende a 27 e terminano in cinque. Il comportamento emerge dalle ricerche individuali, che modellano le altre pattuglie con greedy. [Partite e tempi individuali](results/campus_v1/policies.jsonl) · [Cronologie di esempio](results/campus_v1/traces.jsonl)

## Se volessimo un unico gioco per entrambe le domande

Abbiamo mantenuto il varco centrale, le regole degli oggetti, le sei pattuglie e la scadenza a 30. Il capo può spostare **una** base in uno dei sei siti liberi. Abbiamo simulato con greedy tutti i 36 spostamenti e la partenza. Sette spostamenti ottengono lo stesso miglior punteggio: 5 concluse, 156 minuti finali convenzionali e 30 minuti-pattuglia di coda. La partenza vale 2, 179 e 75. Quando si cambia politica quei sette ex aequo hanno effetti diversi.

Il primo spareggio per ordine delle coordinate seleziona **B da (3,0) a (2,3)**. Greedy passa da 2 a 5, mentre MCTS scende da 5 a 2,5 su 12 semi. In sei di quelle partite MCTS manda cinque pattuglie verso A, nelle altre sei tutte e sei. Vicina continua a sceglierla perché è ancora a un minuto. Avvicinare una base rapida cambia anche ciò che la ricerca prevede che le altre pattuglie faranno. La cronologia documenta le scelte effettive; l'esperimento non isola le singole componenti interne di MCTS.

Come controllo esplorativo abbiamo confrontato **tutti e sette** gli ex aequo sulle tre politiche dell'interfaccia. Il criterio aggiuntivo privilegia il più alto fra i rendimenti della politica peggiore, poi la media a pesi uguali. Il candidato selezionato è **A da (1,2) a (5,0)**. Ecco la verifica su altri semi, 700–955 per Casuale e 700–715 per MCTS.

| Politica | Partenza | Dopo lo spostamento di A |
| --- | ---: | ---: |
| Base più vicina | 2 | **5** |
| Casuale, media su 256 semi | 3,543 | 2,520 |
| MCTS, media su 16 semi | **5** | 4,313 |
| Greedy, deterministica usata per progettare | 2 | **5** |

L'enumerazione esatta della politica casuale dà **3,510 → 2,426** per lo spostamento di A e **3,510 → 3,806** per quello di B. Le frecce nelle due direzioni si confermano anche eliminando l'errore di campionamento. [Ordini dopo lo spostamento di A](results/campus_v1/orders_move_transfer.jsonl) · [Ordini dopo lo spostamento di B](results/campus_v1/orders_move_greedy.jsonl)

È un buon confronto da presentare al capo. Allontanando A, Vicina sceglie la prova più veloce B e guadagna tre arrivi. Per pattuglie casuali il costo della scelta di A aumenta. **Prima dello spostamento conviene MCTS fra le strategie dell'interfaccia; dopo, la semplice regola della vicinanza fa meglio in media.** Il beneficio dipende dal comportamento atteso delle squadre. La selezione aggiuntiva riguarda solo le sette disposizioni già ottime per greedy fra le 37 esaminate. [Tutti gli spostamenti](results/campus_v1/one_move.jsonl) · [Confronto sullo spostamento di B](results/campus_v1/crossover.jsonl) · [Confronto e verifica dei sette ex aequo](results/campus_v1/transfer.jsonl)

## Quanto può migliorare il capo la disposizione delle basi?

Per isolare questa domanda imponiamo A → B → C → D → E → F, con durate 2, 3, 2, 3, 2 e 1. Ogni pattuglia visita tutte e sei le basi. Le pattuglie partono insieme e percorrono lo stesso cammino. Per ciascuna delle tre mappe abbiamo confrontato **665.280 disposizioni** (12 siti per A, 11 per B, fino a 7 per F). A* calcola le distanze tra siti una sola volta per coppia; ogni disposizione richiede poi la somma dei sei tragitti. È un'enumerazione geometrica esatta. Le disposizioni iniziali, rappresentative e di verifica sono state anche giocate nel simulatore.

Qui esiste un controllo indipendente. Se il cammino completo richiede W minuti, la prima pattuglia finisce a **W + 13**. In una sequenza di servizi a capacità uno, a ciascuno stadio la distanza temporale fra uscite è il massimo fra la distanza degli arrivi e la durata del servizio. I tragitti percorsi da tutte aggiungono lo stesso ritardo. All'ultima base lo scarto fra pattuglie è quindi di **3 minuti**, la durata della prova più lenta. Per la pattuglia k il tempo previsto è W + 13 + 3(k−1), salvo timeout. Questo argomento richiede la sequenza comune, una partenza simultanea e tempi deterministici.

| Mappa | Cammino minimo | Disposizioni di minimo cammino | Guadagno mediano di cammino sulle 21 partenze | Guadagno mediano di concluse al 31 |
| --- | ---: | ---: | ---: | ---: |
| Tre passaggi | 11 min | 46 | 10 min | 3 |
| **Due esterni** | **11 min** | **46** | **12 min** | **3** |
| Uno centrale | 13 min | 104 | 12 min | 2 |

I due varchi esterni vincono sul criterio secondario dei minuti risparmiati. Nella partenza mediana il percorso attraversa la recinzione più volte. Il confronto seguente usa quella partenza, il miglior singolo spostamento per il cammino e una disposizione di minimo globale. Le prove da svolgere, le durate e le strade sono identiche.

| Configurazione | Cammino individuale | Primo arrivo teorico | Concluse al 28 | Al 31 | Al 34 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Partenza mediana | 23 min | 36 | 0 | 0 | 0 |
| Solo F da (5,0) a (1,4) | 19 min | 32 | 0 | 0 | 1 |
| Disposizione ottima per cammino | **11 min** | **24** | **2** | **3** | **4** |

La riga intermedia è importante. Il capo può risparmiare quattro minuti veri di gioco senza osservare un solo completamento in più al minuto 31. La disposizione globale produce arrivi ai minuti **24, 27 e 30**. Alle tre collocazioni corrispondono gli stessi 45 minuti-pattuglia di coda al 31. Su altre 21 partenze estratte separatamente, il cammino mediano è 25 minuti e la mediana dei completamenti iniziali resta zero a tutte e tre le scadenze. Questa famiglia ha quindi una scadenza impegnativa per un layout casuale. [Istogrammi esaustivi e disposizioni ottime](results/campus_v1/landscapes.jsonl) · [Partite di verifica](results/campus_v1/layout_games.jsonl)

**Cosa trovano gli algoritmi del progetto con 70 valutazioni?** Dalla partenza mediana l'hill climbing valuta 37 collocazioni e restituisce quella iniziale. I quattro avvii della ricerca casuale trovano 1–2 completamenti; i quattro di simulated annealing trovano rispettivamente 0, 3, 2 e 0. Un avvio dell'annealing raggiunge gli 11 minuti. Il punteggio greedy premia prima le missioni, poi i tempi finali convenzionali e la coda. Due disposizioni che producono solo timeout possono perciò essere difficili da distinguere anche se il cammino cambia. Quattro semi servono a illustrare il comportamento e non bastano per classificare universalmente gli ottimizzatori. [Tutti gli avvii](results/campus_v1/searches.jsonl)

## Quanto carico abbiamo davvero provato?

Con la politica Vicina abbiamo incrociato tre dimensioni del gioco con 4, 6 e 10 pattuglie e replicato cinque volte ognuna delle nove condizioni. In tabella i millisecondi mediani della partita locale, esclusi valutazione e scrittura. Tutte le pattuglie concludono con la scadenza larga di 200 minuti.

| Nodi / basi | 4 pattuglie | 6 pattuglie | 10 pattuglie |
| --- | ---: | ---: | ---: |
| 25 / 4 | 1,7 ms | 2,5 ms | 4,1 ms |
| 36 / 6 | 5,2 ms | 7,8 ms | 16,8 ms |
| 64 / 8 | 11,3 ms | 17,0 ms | 27,8 ms |

Nel caso più grande il motore produce 1.071 eventi in 75 minuti simulati. È una prova di capacità su missioni in sequenza. Il numero di basi e la dimensione della mappa crescono insieme, quindi questi dati non separano il costo delle due variabili.

Per MCTS abbiamo anche provato il campus **con scelte** a 30 minuti con 4, 6 e 10 pattuglie e budget 4, 16 e 100, quattro nuovi semi per combinazione. Con sei pattuglie tutti e tre i budget danno cinque arrivi. Con dieci pattuglie e budget 16 la media resta cinque arrivi ma la coda sale da 27 a 86 minuti-pattuglia. La ricerca usa circa 1.939 turni simulati, contro 1.361 con sei pattuglie. Con dieci pattuglie passare a 100 iterazioni porta a circa 1.941 turni simulati: in questo albero piccolo molte visite riutilizzano nodi già espansi. Le iterazioni e i turni effettivamente simulati misurano lavori diversi. Le misure riguardano il motore Python locale; l'interfaccia dei Passi continua a descrivere l'istanza del quartiere. [Test di carico](results/campus_v1/load.jsonl) · [Sensibilità di MCTS](results/campus_v1/sensitivity.jsonl)

## Riproduzione

Dalla radice del progetto, con Python 3.12 e l'ambiente uv:

```text
uv run --locked python experiments/campus.py all
uv run --locked python experiments/campus_transfer.py
uv run --locked python experiments/campus_orders.py
uv run --locked python experiments/campus_orders.py --transfer
uv run --locked python experiments/verify_campus.py
uv run --locked python experiments/campus_maps.py
```

Il controllo verifica i numeri delle assegnazioni, gli esiti osservabili nelle 4.096 combinazioni, le predizioni dei tempi, i casi a budget e i replay di riferimento. I test automatici del progetto sono passati tutti (195). La selezione iniziale è specificata nel protocollo. L'enumerazione delle scelte casuali, gli incroci fra politica e disposizione e la sensibilità del budget MCTS sono approfondimenti successivi.
