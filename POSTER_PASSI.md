# Istanze per il poster sul quartiere I Passi

Le due istanze usano direttamente `passi_v1()` e la configurazione delle prove passa per la stessa funzione dell'interfaccia locale. Partenza P, 33 nodi, 43 archi bidirezionali, siti C1–C9, quattro pattuglie. I tempi di viaggio sono i pesi in minuti interi dello scenario sperimentale. La calibrazione proporzionale in secondi è uno studio separato. [Mappa del quartiere](docs/maps/i-passi-bozza.png)

## Disposizione delle otto prove obbligatorie

La domanda del capo è quanto cammino si può risparmiare spostando le prove, a parità di regole.

Ogni pattuglia porta un lasciapassare alla prima base e scambia ciascun lasciapassare con quello successivo. L'ordine è A, B, C, D, E, G, H, F. Tutte le basi durano 2 minuti tranne B che ne dura 3. Il totale dei servizi è 17 minuti. A* calcola i costi lungo le strade. Per ogni assegnazione si sommano il tragitto da P ad A e i sette tragitti tra basi successive. L'enumerazione delle 362.880 assegnazioni ordinate su nove siti dà sei ottimi di cammino. La disposizione iniziale occupa il rango mediano per cammino fra tutte le assegnazioni, con spareggio lessicografico. 

| Intervento | Siti nell'ordine di visita | Cammino individuale | Primo arrivo teorico | Concluse al 49 |
| --- | --- | ---: | ---: | ---: |
| Disposizione mediana | C3–C1–C5–C4–C6–C9–C2–C7 | 51 | 68 | 0/4 |
| Miglior singolo spostamento su sito libero, H da C2 a C8 | C3–C1–C5–C4–C6–C9–C8–C7 | 41 | 58 | 0/4 |
| Un ottimo globale | C5–C4–C8–C9–C6–C3–C2–C1 | 26 | 43 | 3/4 |

Con le basi riposizionate la prima pattuglia arriva al minuto 26 + 17 = 43. Le pattuglie seguono tutte la stessa sequenza e si distanziano di tre minuti a B, la prova più lenta. Le durate successive di due minuti permettono di conservare quella distanza. La scadenza dimostrativa è fissata a primo arrivo ottimo + 6, quindi il numero di arrivi al 49 dipende anche da questa scelta. A 46 minuti finiscono in due, a 52 tutte e quattro. Il beneficio di 25 minuti di cammino tra mediana e minimo è indipendente dalla scadenza. È un risultato sui tempi modellati del quartiere.

Abbiamo calcolato analiticamente il cammino per tutte le assegnazioni e verificato nel simulatore i tre layout a tre scadenze, con quattro, sei e dieci pattuglie. Abbiamo inoltre confrontato previsione e simulazione a scadenza larga su disposizioni intermedie distribuite lungo la classifica. Le partite a sei e dieci pattuglie misurano il funzionamento del motore; il confronto principale è riproducibile con le quattro dell'editor. [Distribuzione completa dei costi e sei ottimi](results/passi_poster/landscape.json) · [Partite di controllo](results/passi_poster/chains.jsonl)

## Strategie con sei basi e due decisioni

Ogni pattuglia parte da P con un buono da scambiare in A o B per ricevere una mappa. In C o D consegna la mappa per un codice, in E ottiene un sigillo e lo porta in F. Le durate, identiche a quelle configurabili nell'editor, sono di 2 minuti in A, C, D, E e F e 3 in B. È obbligatorio presentare l'oggetto giusto e ogni scambio lo consuma. Per Casuale abbiamo enumerato le 4⁴ = 256 assegnazioni equiprobabili dei quattro itinerari possibili alle quattro pattuglie.

| Disposizione A/B/C/D/E/F | Base più vicina | Casuale, concluse medie esatte | MCTS, selezione su 4 semi |
| --- | ---: | ---: | ---: |
| C5/C7/C1/C8/C4/C6 | 4 | 2,934 | 4 |
| C7/C1/C8/C2/C6/C9 | 4 | 2,625 | 3 |
| C8/C5/C3/C7/C2/C4 | 1 | 1,586 | 2 |

**L'istanza nord–sud** (seconda riga) ha il maggior divario fra la prima e la seconda politica al minuto 32. Si seleziona la disposizione sui semi 0–3; sui semi 100–111 MCTS ottiene ancora 3 in tutte le partite. Vicina manda tutte in A a C7: iniziano il servizio ai minuti 5, 7, 9 e 11 e finiscono a 26, 28, 30 e 32. Nel seme 100 MCTS manda invece tre pattuglie verso B a C1: il gruppo passa meno tempo in coda (10 contro 12 minuti-pattuglia), ma una pattuglia perde la scadenza. Nel controllo al minuto 29 Vicina e MCTS pareggiano a 2, al 35 pareggiano a 4.

**Nell'istanza incrociata** (terza riga) Vicina manda tutte in B a C5. Nel seme 0 MCTS distribuisce la prima scelta fra B e A, riduce la coda da 18 a 12 e conclude due missioni ai minuti 29 e 31. L'enumerazione delle decisioni mostra che 2 è il massimo ottenibile in questa istanza con ingresso immediato e scadenza 32. Le due righe insieme mostrano perché la pianificazione può aiutare e perché una regola semplice può bastare.

**Le due domande sullo stesso gioco.** Abbiamo valutato la disposizione nord–sud e tutti i 18 spostamenti di una base su un sito libero. Per la politica Vicina si massimizzano le concluse al 32, poi si minimizzano somma dei tempi finali (33 per un timeout) e coda. Lo spostamento selezionato è **A da C7 a C5**. Le quattro pattuglie Vicina finiscono ora a 22, 24, 26 e 28. A scadenza 32 Casuale sale da 2,625 a 3,086 e MCTS da 3 a 4. A scadenza 29, sia Vicina sia MCTS passano da due a quattro. Il sito fa quindi la differenza anche a regole e politica invariate. [Risultati e distribuzioni](results/passi_poster/strategies.jsonl) · [Cronologie dei servizi](results/passi_poster/games.jsonl) · [Tutti i singoli spostamenti](results/passi_poster/moves.jsonl)

## Riproduzione

**Verifica per il paper.** Due esecuzioni integrali su Python 3.12 hanno prodotto 11 file di risultati e configurazioni identici byte per byte. Un controllo indipendente ricava le distanze dai 43 archi con Floyd–Warshall e conta i percorsi per sottoinsieme di siti visitati, ultimo sito e costo. Ritrova l'intero istogramma delle 362.880 disposizioni, compresi minimo e sei ex aequo. Per la politica Casuale, altre 128 partite del selettore di produzione sono state confrontate con gli esiti enumerati, controllando tempi individuali e coda. Tutti i 195 test del progetto sono passati. [Codice della verifica](experiments/verify_passi_poster.py)

**Quanto conta la scadenza?** Al minuto 49 solo 667 disposizioni su 362.880 consentono almeno un completamento. È una scadenza stretta scelta rispetto al miglior tempo possibile. Come controllo successivo abbiamo giocato le stesse tre disposizioni anche a scadenze più larghe:

| Scadenza | Disposizione mediana | Solo H da C2 a C8 | Disposizione di minimo cammino |
| --- | ---: | ---: | ---: |
| 60 min | 0/4 | 1/4 | 4/4 |
| 70 min | 1/4 | 4/4 | 4/4 |
| 75 min | 3/4 | 4/4 | 4/4 |

I 25 minuti di cammino risparmiati fra mediana e ottimo sono indipendenti da questi limiti. Il guadagno in missioni cambia con la scadenza. Anche l'esito MCTS è stato confermato sulle tre disposizioni a 32 minuti con i semi 100–111, separati dai semi 0–3 della selezione. Questi esempi scelti per mostrare meccanismi diversi non stimano la frequenza con cui una strategia vincerebbe su disposizioni casuali del quartiere.

Dalla radice del progetto eseguire `uv run --locked python experiments/passi_poster.py`. I file con suffisso `_editor.json` contengono gli oggetti, le posizioni e la scadenza nel formato della richiesta al simulatore locale. [Gioco a sei basi](results/passi_poster/initial_editor.json) · [Gioco dopo lo spostamento di A](results/passi_poster/relocation_editor.json) · [Sequenza a otto basi di minimo cammino](results/passi_poster/chain_optimal_editor.json)

Per una replica separata eseguire `uv run --locked python experiments/passi_poster.py --output results/replica_paper` e poi `uv run --locked python experiments/verify_passi_poster.py --replica results/replica_paper`.
