# Protocollo dello studio comparativo

Definito prima di eseguire le simulazioni. Tutte le condizioni entrano nel
resoconto, anche in caso di parità o risultato contrario all'ipotesi.
Le prove sono locali e usano il motore di produzione.

## Decisioni delle pattuglie

Confrontare le tre strategie dell'interfaccia. Una partita per la base più
vicina, 256 semi per casuale e 48 per MCTS, numerati da zero in ciascun
blocco. MCTS usa 100 iterazioni per decisione, ricompensa individuale e
modello greedy delle altre pattuglie. Unità statistica: una partita intera.
Riportare missioni, distribuzione dei completamenti, viaggio, attesa in coda,
turni simulati MCTS e frequenza di completamento dell'intero gruppo con
intervallo di Wilson al 95% per i campioni casuali. Le repliche misurano la
variabilità del generatore, non l'incertezza sui tempi del quartiere.

| Istanza | Variazione fissata | Previsione da verificare |
| --- | --- | --- |
| Corridoio, finale presso B / presso A | Una pattuglia, S–A 1, S–B 4, F a 1 dalla base indicata, scadenza 17. Durate A/B/F di 2/3/2. | Con F presso B conviene cominciare da A. Con F presso A può convenire andare prima lontano. |
| Stella bilanciata | Quattro pattuglie, ogni ramo costa 1, prove da 4/4/1, limite 16. | Iniziare in gruppi diversi può ridurre le code. |
| Stella vincolata | Stessa stella, B richiede anche A. | Eliminando la libertà di scelta sparisce il beneficio della dispersione. |
| Griglia pesata | Configurazione grid_v1 invariata, limite 20. | A parità di distanza iniziale, lo spareggio può contare. |
| Passi, tre scadenze | A=C5, B=C8, F=C6. Limiti 16, 20 e 26. | Il valore di cambiare ordine può dipendere dal tempo concesso. |
| Passi con deviazione | Limite 26, quarta prova D facoltativa in C7, durata 2 e nessun premio o requisito. | Una meta legale può costare tempo senza avvicinare alla missione. |

Per le istanze con sole A, B, F, dopo la prima scelta l'ordine è obbligato.
Riprodurre con il simulatore ogni assegnazione iniziale A/B per identificatore
di pattuglia (fino a 16 casi equiprobabili). Per la catena forzata c'è un solo
caso. Confrontare la media esatta con i 256 semi e verificare il singolo esito
condizionato alle prime scelte. Sulla stella confrontare anche una moneta
comune a tutto il gruppo e una divisione iniziale 2+2 uniforme sulle sei
assegnazioni. È un controllo del meccanismo, non una nuova politica per la UI.
Per la deviazione si conserva il campione senza applicare questa formula.

## Configurazioni del progettista

Enumerare le 504 terne ordinate sui nove siti dei Passi per ciascuna scadenza
16/20/26. Mantenere l'obiettivo originale greedy in ordine lessicografico:
massimizzare le concluse, minimizzare la somma dei tempi finali (scadenza+1
per le incomplete), poi minimizzare la coda. A 20 enumerare anche l'esito
atteso della politica casuale su **ogni** terna con le 16 assegnazioni,
usando lo stesso ordine dei criteri sulle medie. Confrontare gli ottimi
selezionati sotto le due politiche e trasferire gli ottimi greedy da 20 a
16/26. Conservare tutti gli ex aequo.

Per ogni scadenza usare la partenza del quartiere e altre tre estratte senza
ripetizione con Random(101) dalla lista lessicografica delle altre terne.
Eseguire i tre algoritmi esistenti dalla stessa partenza. Hill climbing una
volta, campionamento uniforme e annealing con semi 0–11. Tetto 50 valutazioni
distinte, annealing con T iniziale 40, fattore 0,9 e al massimo 200 proposte.
Confrontare sia al tetto sia sul prefisso delle prime 19 valutazioni
(partenza e un vicinato completo). Registrare costo effettivo, successo
sui tre criteri e perdita di completamenti rispetto all'esaustivo. Separare
le partenze e contare ogni ricerca una volta. Nessuna taratura dopo le prove.
