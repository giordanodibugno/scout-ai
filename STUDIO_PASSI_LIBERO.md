# Sette timbri ai Passi

Quattro pattuglie partono da P. Ogni pattuglia deve ritirare un timbro in ciascuna delle sette basi A, B, C, D, E, G, H e consegnarli in F. Può decidere da quale base partire e quale visitare dopo ogni prova. Con capacità uno, due pattuglie che arrivano insieme possono scegliere bene il percorso e perdere comunque tempo in fila. A* calcola il tragitto verso la meta scelta da ciascuna politica. [Protocollo fissato prima delle partite](experiments/PROTOCOLLO_PASSI_LIBERO.md)

## Scegliere fra gli spostamenti

Conserviamo i siti del precedente gioco per il confronto iniziale. Con un sito libero (C8) esistono otto spostamenti singoli. Abbiamo enumerato tutti i 5.040 ordini in ciascuna delle nove disposizioni, senza code. La mediana riguarda gli ordini di una singola pattuglia. Prima delle partite abbiamo scelto il minor cammino possibile e, a parità, la minore mediana.

| Base spostata in C8 | Nessuna | A | B | C | D | E | G | H | F |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Minimo di cammino (min) | 30 | 28 | 29 | 31 | 27 | 29 | 30 | 31 | **27** |
| Mediana (min) | 51 | 49 | 48 | 49 | 52 | 49 | 49 | 49 | **47** |

La scelta è **spostare F da C7 a C8**. Spostare D ha lo stesso minimo, ma la mediana è persino più alta di quella iniziale. Come controllo aggiuntivo abbiamo enumerato le 72 coppie possibili di sito libero e sito finale, con 5.040 ordini ciascuna. Per il solo cammino i nomi delle altre sette basi sono intercambiabili. Il minimo globale individuale è 26 minuti. Il 27 del singolo spostamento è quindi a un minuto da quel riferimento. [Tutte le distribuzioni dei singoli interventi](results/passi_free_order/placements.json) · [Controllo geometrico](results/passi_free_order/geometry_control.json)

### Perché spostare F aiuta anche con ordine libero

A ordine di visita invariato cambia solo l'ultimo tratto verso F. Arrivando da C5 la distanza è identica. Arrivando dagli altri sei siti si risparmiano da due a sei minuti. Su 5.040 ordini, 4.320 diventano più brevi e 720 restano uguali. Per un ordine uniforme il risparmio atteso è esattamente 25/7 minuti di cammino. Questo confronto geometrico tiene fermo l'ordine. MCTS può rivedere le sue decisioni quando cambia la posizione della finale.

## Partite a scadenza 55

Per ciascuna disposizione abbiamo eseguito Base più vicina una volta, Casuale su 128 semi e MCTS su otto, con 100 iterazioni per decisione. Confrontiamo i risultati prima e dopo usando gli stessi semi. L'unità di confronto è la partita da quattro pattuglie. I decimali sono medie di conteggi interi.

| Strategia | Arrivi medi prima, su 4 | Dopo, su 4 | Partite migliorate / pari / peggiorate |
| --- | ---: | ---: | ---: |
| Base più vicina | 2 | 4 | 1 / 0 / 0 |
| Casuale | 0,070 | 0,195 | 15 / 113 / 0 |
| MCTS | 1,625 | 2,875 | 6 / 1 / 1 |

Con Base più vicina tutte seguono C–D–B–H–A–E–G–F. Il tratto finale dalla base G, a C9, scende da nove a tre minuti. Con scadenza larga gli arrivi passano da 50, 53, 56, 59 a 44, 47, 50, 53. Questa differenza di sei minuti spiega perché terminano due pattuglie in più al minuto 55.

Per Casuale la maggioranza delle partite resta a zero arrivi anche dopo lo spostamento (105 su 128). Per MCTS la differenza media è +1,25 pattuglie. Nel seme 102 si passa invece da tre a due. L'intervallo bootstrap appaiato al 95% del cambiamento medio è da +0,38 a +2,00 per MCTS e da +0,07 a +0,19 per Casuale. Il primo intervallo si basa su soli otto semi e descrive l'incertezza fra semi su questa disposizione.

## Dove finisce il tempo

Abbiamo rigiocato le due disposizioni con scadenza 100, perché MCTS usa la scadenza nel calcolo della ricompensa. Tutte le pattuglie hanno completato la missione in ogni partita. Cammino e coda sono minuti medi per pattuglia. L'ultima colonna è la media del minuto di arrivo dell'ultima pattuglia di ogni partita. Ogni cella riporta prima e dopo lo spostamento.

| Strategia | Cammino | Coda | Ultimo arrivo |
| --- | ---: | ---: | ---: |
| Base più vicina | 33,00 → 27,00 | 4,50 → 4,50 | 59 → 53 |
| Casuale | 50,88 → 47,36 | 1,44 → 1,42 | 75,69 → 72,00 |
| MCTS | 31,69 → 30,41 | 2,91 → 2,50 | 55 → 54 |

Casuale disperde il gruppo. In tutte le 128 partite iniziali le quattro pattuglie hanno seguito quattro ordini distinti. Fa risparmiare circa tre minuti di coda a pattuglia rispetto alla base più vicina, ma costa quasi 18 minuti di cammino in più. Una fila breve da sola sarebbe un criterio fuorviante per progettare il gioco.

La configurazione cambia anche quale politica fa rientrare prima il gruppo. Nella disposizione iniziale l'ultimo arrivo medio è al minuto 55 con MCTS e al 59 con la base più vicina. Dopo lo spostamento il confronto è 54 contro 53. La base più vicina raggiunge ora il minimo geometrico di 27 minuti e conserva gli stessi tempi di coda. La differenza finale di un minuto è descrittiva. Per MCTS il cambiamento appaiato dell'ultimo arrivo ha intervallo bootstrap da −2 a 0 minuti.

## Controlli e riproduzione

- Una seconda esecuzione integrale ha riprodotto byte per byte tutti e sei i file, comprese le 548 partite distinte. Sono passati anche i 195 test del progetto. La replica usa gli stessi semi e verifica la riproducibilità.
- 548 partite principali nelle quattro condizioni (due disposizioni per due scadenze), di cui 32 MCTS. Le scelte delle altre pattuglie nei rollout MCTS sono modellate con la greedy viaggio più durata. La ricerca ottimizza la ricompensa della singola pattuglia.
- Distanze confrontate con Floyd–Warshall per ciascuno dei 33 nodi verso tutti i nove siti. Per ogni disposizione candidata il simulatore ha eseguito con una pattuglia un ordine di costo minimo e verificato arrivo al minimo più 17 minuti di servizio.
- Verificate l'accessibilità delle sette prove iniziali, l'unicità dei timbri all'arrivo, la somma delle durate anche nei timeout e la coincidenza fra cammino registrato e cammino dell'ordine effettivo per ogni pattuglia arrivata. Una partita MCTS iniziale (seme 100, scadenza 55) ha dato identici ordini, tempi, arrivi e lavoro di ricerca con e senza riuso dei percorsi A*.
- Le scadenze 55 e 100 sono due condizioni del modello. I tempi reali sul campo, altre regole, altri spostamenti contemporanei e altri gruppi possono produrre esiti diversi.

Per riprodurre lo studio con Python 3.12 eseguire dalla radice del progetto:

```powershell
uv run --locked python experiments/passi_free_order.py --output results/replica_passi_libero
```

[Partite e ordini individuali](results/passi_free_order/games.jsonl) · [Aggregati, distribuzioni e intervalli appaiati](results/passi_free_order/summary.json) · [Configurazione iniziale](results/passi_free_order/initial_editor.json) · [Configurazione con F spostata](results/passi_free_order/moved_editor.json)
