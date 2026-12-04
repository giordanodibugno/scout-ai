# Scout AI · Strategie delle pattuglie e progetto del gioco

**Quale decisione conta di più: l'ordine delle visite, la distribuzione delle pattuglie o la posizione delle basi?** Abbiamo isolato queste tre decisioni. Sul corridoio una sola pattuglia basta a misurare il valore della previsione. Sulla stella e sulla griglia quattro pattuglie competono per le stesse prove. Ai Passi il progettista può anche spostare le basi e cambiare la scadenza.

Lo studio comprende **2.745 partite di confronto su nove condizioni**, **1.512 valutazioni esaustive di collocazioni greedy**, **8.064 partite per calcolare esattamente il rendimento casuale delle collocazioni a 20 minuti** e **300 ricerche con budget**. Le partite simulate dentro MCTS sono lavoro dell'algoritmo e non aumentano il numero di repliche. Il confronto riguarda le tre politiche dell'interfaccia. L'ottimizzatore usa greedy viaggio + durata, come nello studio originale. [Protocollo fissato prima delle prove](experiments/PROTOCOLLO_STUDIO.md) · [Tabelle di tutte le condizioni](results/studio_v1/TABELLE.md)

## 1. Quando vale la pena guardare oltre la prossima base?

Nel corridoio S dista 1 minuto da A e 4 da B. Per muoversi fra A e B occorrono 5 minuti. Le tre prove richiedono in totale 7 minuti e il gioco chiude al minuto 17. Cambia una sola strada: F si trova a un minuto da B oppure da A.

| Posizione di F | A per prima, arrivo teorico | B per prima, arrivo teorico | Base più vicina | MCTS, 48 semi |
| --- | ---: | ---: | --- | --- |
| Presso B | 1 + 5 + 1 + 7 = **14** | 4 + 5 + 6 + 7 = 22 | Finisce al 14 | 48 arrivi al 14 |
| Presso A | 1 + 5 + 6 + 7 = 19 | 4 + 5 + 1 + 7 = **17** | Timeout | 48 arrivi al 17 |

Il limite è inclusivo. I minuti 19 e 22 sono calcoli a mano del percorso completo; nella partita il motore si ferma a 17. Con F presso B la regola della vicinanza ottiene il miglior esito possibile con una semplice scelta. Con F presso A la stessa prima mossa obbliga a tornare indietro. MCTS sceglie B e termina esattamente alla scadenza. Casuale ha probabilità esatta ½ di riuscire in entrambi i casi. [Prima scelta ed esito per ogni ordine](results/studio_v1/orders.jsonl)

## 2. In che senso scegliere a caso può essere ragionevole?

Casuale estrae uniformemente una **base raggiungibile con requisiti soddisfatti**. Per raggiungerla usa lo stesso A* delle altre politiche. Quando A e B sono entrambe obbligatorie e F viene dopo, la sola scelta aperta è quale visitare per prima. Con quattro pattuglie esistono 16 assegnazioni equiprobabili. Abbiamo giocato tutte e 16, distinguendo anche quale pattuglia prende ogni strada.

| Condizione | Missioni con base più vicina | Missioni attese con casuale, esatte | Che cosa cambia |
| --- | ---: | ---: | --- |
| Stella con ordine obbligato | 1 | 1 | Tutte le strategie seguono lo stesso ordine. |
| Stella con ordine libero | 1 | 1 | Cambia il tempo passato in fila. |
| Griglia pesata | 2 | **2,625** | 10 assegnazioni su 16 fanno terminare tre pattuglie. |
| Passi, 20 minuti | **1** | 0,3125 | In 11 assegnazioni su 16 nessuno finisce. |
| Passi, 26 minuti | **3** | 2,9375 | In 4 assegnazioni su 16 finiscono tutti. |

**La stella separa il beneficio della dispersione dal beneficio sulla missione.** Immaginiamo di lanciare una sola moneta per tutte le pattuglie. Ciascuna ha il 50% di probabilità di cominciare da A, ma tutte fanno la stessa fila: 24 minuti-pattuglia di attesa. Con estrazioni individuali la coda media è 18,375. Assegnando esattamente due pattuglie a ciascuna base scende a 17. In tutti e tre i casi termina una pattuglia sola. A parità di probabilità individuale, conta la correlazione fra le scelte.

**Sulla griglia la dispersione migliora anche il risultato principale.** Base più vicina manda tutte in A. MCTS manda P1 in A e le altre in B su tutti i 48 semi: concludono due pattuglie. Casuale ne fa concludere tre nel 62,5% esatto delle partite. È un esempio di come agenti che cercano di finire individualmente possano coordinarsi peggio di quattro estrazioni indipendenti. Questi dati riguardano MCTS con il suo modello greedy delle altre pattuglie e il budget fissato.

**Ai Passi la risposta dipende da che cosa interessa al capo.** Con 26 minuti la base più vicina garantisce tre arrivi su questa configurazione deterministica. Casuale dà il 25% di probabilità di far finire tutti, ma anche il 31,25% di fermarsi a due. Con 20 minuti fa risparmiare attesa media (12,75 contro 18) e fa perdere completamenti. Tempi, rischio di lasciare indietro una pattuglia e probabilità di successo dell'intero gruppo rispondono a domande diverse. [Distribuzioni, campioni sui semi e intervalli](results/studio_v1/TABELLE.md)

## 3. Che cosa succede se il capo aggiunge una prova facoltativa?

Ai Passi, con 26 minuti, abbiamo aggiunto D in C7. Occupa una pattuglia per due minuti, non dà oggetti e non è richiesta da F. Le altre basi e i collegamenti restano quelli dell'esperimento a tre prove.

| Politica | Concluse medie prima → dopo | Partite con quattro arrivi prima → dopo |
| --- | ---: | ---: |
| Base più vicina | 3 → 3 | 0/1 → 0/1 |
| Casuale | 2,969 → 1,012 | 59/256 → 0/256 |
| MCTS | 3 → 3,625 | 0/48 → 30/48 |

Per casuale D è una meta ammissibile al pari delle prove utili. La coda media scende da 15,06 a 7,96 minuti-pattuglia e il viaggio sale da 55,46 a 64,77. È il caso più evidente in cui leggere soltanto la riduzione della fila porterebbe a valutare meglio un gioco che fa concludere meno pattuglie.

Per MCTS il risultato è più sorprendente. Nel seme 0, con tre basi, P1 e P2 partono verso A e P3 e P4 verso B. F inizia a servire P1 al minuto 20 e concludono in tre. Aggiungendo D, P3 parte verso A: lo schema passa da **AABB** ad **AAAB**. F serve P1 già al 17 e l'ultima pattuglia al 24, in tempo per finire al 26. Nessuna svolge D in questa cronologia. Inoltre AAAB figurava già fra le assegnazioni possibili del gioco a tre basi. L'esempio mostra come aggiungere un'alternativa cambi la scelta restituita da una ricerca a budget fisso. Il costo medio sale da **501 a 1.533 turni simulati** per partita. [Cronologie del seme 0](results/studio_v1/traces.jsonl) · [Tutte le partite](results/studio_v1/policy_games.jsonl)

Un controllo esplorativo esteso a tutti i semi conferma due soli esiti MCTS. Nei **30** casi AAAB finiscono tutti e nessuno inizia D. Negli altri **18** lo schema è AABB, una pattuglia inizia D e concludono in tre. Casuale avvia almeno un servizio in D in **255 partite su 256**. Questo spiega perché la possibilità di una deviazione merita attenzione anche quando il progettista la considera marginale. L'associazione fra prima scelta, visita a D ed esito non separa il contributo causale dei singoli fattori.

## 4. Quali disposizioni delle basi funzionano e per chi?

Per ogni scadenza abbiamo provato tutte le 504 assegnazioni ordinate di A, B e F ai nove siti dei Passi. Una disposizione si valuta prima per pattuglie concluse, poi per somma dei tempi finali, poi per coda. Un timeout contribuisce alla somma con scadenza + 1. A 16 minuti nessuna delle 504 disposizioni greedy fa concludere una pattuglia. Il criterio dichiara comunque **182 ottimi**, perché pareggiano su zero missioni e 68 minuti convenzionali e minimizzano la coda. È un caso in cui conviene rivedere il *tempo concesso al gioco* prima di decidere dove mettere le basi.

A 20 minuti quattro disposizioni fanno concludere due pattuglie greedy. Sono anche le sole quattro che a 26 minuti le fanno concludere tutte. Per scegliere fra i quattro ex aequo abbiamo valutato *l'intero spazio* anche con pattuglie casuali a 20 minuti, calcolando la media esatta sulle 16 assegnazioni per ogni terna.

| Disposizione A / B / F | Concluse greedy | Concluse attese con casuale |
| --- | ---: | ---: |
| C5 / C8 / C6, iniziale | 1 | 0,3125 |
| C5 / C8 / C4 | 2 | 1,3125 |
| C5 / C8 / C9 | 2 | 1 |
| **C8 / C5 / C4** | **2** | **1,6875** |
| C8 / C5 / C9 | 2 | 1,625 |

**Uno spareggio irrilevante per la politica usata dal progettista diventa una decisione concreta per il capo.** Fra le disposizioni ottime greedy l'esito casuale va da 1 a 1,6875. Se si vogliono coprire entrambi i comportamenti, C8/C5/C4 raggiunge l'ottimo dei due criteri di progetto, ciascuno valutato separatamente sulla sua politica. Questa conclusione vale per la scadenza di 20 minuti e lo spazio dei nove siti. [Valutazioni greedy](results/studio_v1/layouts.jsonl) · [8.064 assegnazioni con pattuglie casuali](results/studio_v1/layout_orders.jsonl)

## 5. Quanto conta il punto da cui parte la ricerca?

Partendo dalla disposizione iniziale, l'hill climbing trova un ottimo a 20 minuti in 31 valutazioni. Partendo da C6/C3/C7 termina dopo **19 valutazioni**, con **zero** pattuglie concluse. Ha verificato la partenza e tutti i 18 modi di spostare una sola base su un sito libero. Nessuna di quelle mosse migliora strettamente i tre criteri. Qui si tratta di un vero ottimo locale per quel vicinato; restavano 31 valutazioni disponibili. A 26 minuti, dalla medesima partenza, si ferma invece per budget: il vicinato successivo non entra per intero nelle valutazioni rimaste. I due arresti hanno motivi diversi.

| Scadenza e costo | Hill climbing | Ricerca casuale | Simulated annealing |
| --- | ---: | ---: | ---: |
| 20 minuti, prime 19 valutazioni | 1/4 | 4/48 | **12/48** |
| 20 minuti, fine ricerca entro 50 | 1/4 | **20/48** | 18/48 |
| 26 minuti, prime 19 valutazioni | 1/4 | 4/48 | **14/48** |
| 26 minuti, fine ricerca entro 50 | 1/4 | **20/48** | 16/48 |

I numeratori contano gli avvii che trovano l'ottimo globale, inclusi gli ex aequo. Con poche valutazioni l'annealing trova più spesso l'ottimo del campionamento uniforme nelle partenze esaminate. Al termine il vantaggio si inverte. Il tetto è comune, il lavoro effettivo varia: sui tre limiti temporali, l'annealing valuta da 23 a 50 disposizioni e la ricerca casuale sempre 50. Il confronto a 19 è quello a costo effettivo uguale.

Esiste anche un controllo matematico per la ricerca casuale. A 20 e 26 minuti ci sono quattro ottimi su 504, nessuno fra le quattro partenze selezionate. Dopo la partenza restano 503 terne, di cui 499 senza successo. Con 49 ulteriori estrazioni distinte, la probabilità di avere visto almeno un ottimo è **1 − C(499,49)/C(503,49) = 33,72%**. I 5 successi su 12 semi per ciascuna partenza sono compatibili con una discreta variabilità. Gli stessi semi riusano molte delle stesse terne fra partenze e scadenze: sommare gli avvii descrive il carico sperimentale, ma non crea 48 estrazioni statisticamente indipendenti. [Esito, costo e sequenza visitata di ogni ricerca](results/studio_v1/searches.jsonl)

## Portata delle conclusioni

**Verifica di riproducibilità.** Lo studio è stato eseguito integralmente due volte su Python 3.12.10 in directory distinte. I sette registri coincidono riga per riga, esclusa la durata a parete. I quattro casi del corridoio concordano con il calcolo manuale. Tutte le 504 collocazioni greedy a 20 minuti e le 41 partite direttamente sovrapponibili al precedente studio concordano con l'archivio storico sulle metriche controllate. La suite del progetto supera 195 test su 195. [Controlli ripetibili](experiments/verify_study.py) · [Esecutore](experiments/study.py)

Le medie esatte eliminano l'errore di campionamento **all'interno del modello specificato**. Le 48 repliche MCTS e le 256 casuali descrivono la variabilità fra semi fissati a priori. L'intervallo di Wilson nelle tabelle riguarda l'esito binario «terminano tutti» per singola condizione. Le pattuglie della stessa partita condividono le code. Considerarle repliche indipendenti restringerebbe artificiosamente l'incertezza.

Il quartiere ha un solo tragitto calibrato sul campo. Il tempo sulle altre strade e la durata delle prove sono ipotesi. Le pattuglie partono insieme, seguono la stessa politica e gli arrivi simultanei sono risolti dal motore con uno spareggio deterministico. MCTS riceve lo stesso seme a ciascuna decisione di una partita e modella le altre pattuglie con greedy. Variando questi aspetti si studierebbero domande ulteriori. Per organizzare un'attività, il dato più informativo da raccogliere sul campo sarebbe la distribuzione delle *prime destinazioni*: nei casi a due prove obbligatorie basta questa osservazione per ripesare i 16 esiti già calcolati, se tempi e regole restano quelli ipotizzati.
