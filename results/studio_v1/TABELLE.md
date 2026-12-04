# Tabelle dello studio comparativo

## Strategie

Una riga per condizione e politica. Le medie sono per partita. Viaggio e coda sono minuti-pattuglia. Il corridoio ha una pattuglia, le altre istanze quattro. La distribuzione riporta completamenti × numero di partite. IC indica l'intervallo di Wilson al 95% per la percentuale di partite in cui termina l'intero gruppo.

| Istanza | Strategia | Partite | Distribuzione | Concluse | Viaggio | Coda | Tutte concluse (IC, %) | Turni MCTS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Corridoio F presso B | Vicina | 1 | 1×1 | 1 | 7 | 0 | 100% | 0 |
| Corridoio F presso B | Casuale | 256 | 0×123, 1×133 | 0,52 | 9,4 | 0 | 51,95% [45,85; 58] | 0 |
| Corridoio F presso B | MCTS | 48 | 1×48 | 1 | 7 | 0 | 100% [92,59; 100] | 75 |
| Corridoio F presso A | Vicina | 1 | 0×1 | 0 | 12 | 0 | 0% | 0 |
| Corridoio F presso A | Casuale | 256 | 0×133, 1×123 | 0,48 | 11,04 | 0 | 48,05% [42; 54,15] | 0 |
| Corridoio F presso A | MCTS | 48 | 1×48 | 1 | 10 | 0 | 100% [92,59; 100] | 83 |
| Stella libera | Vicina | 1 | 1×1 | 1 | 13 | 24 | 0% | 0 |
| Stella libera | Casuale | 256 | 1×256 | 1 | 15,25 | 18,18 | 0% [0; 1,48] | 0 |
| Stella libera | MCTS | 48 | 1×48 | 1 | 13 | 24 | 0% [0; 7,41] | 220 |
| Stella vincolata | Vicina | 1 | 1×1 | 1 | 13 | 24 | 0% | 0 |
| Stella vincolata | Casuale | 256 | 1×256 | 1 | 13 | 24 | 0% [0; 1,48] | 0 |
| Stella vincolata | MCTS | 48 | 1×48 | 1 | 13 | 24 | 0% [0; 7,41] | 112 |
| Griglia | Vicina | 1 | 2×1 | 2 | 30 | 18 | 0% | 0 |
| Griglia | Casuale | 256 | 2×80, 3×176 | 2,69 | 35,39 | 10,76 | 0% [0; 1,48] | 0 |
| Griglia | MCTS | 48 | 2×48 | 2 | 37 | 14 | 0% [0; 7,41] | 357 |
| Passi 16 | Vicina | 1 | 0×1 | 0 | 33 | 16 | 0% | 0 |
| Passi 16 | Casuale | 256 | 0×256 | 0 | 35,04 | 12,46 | 0% [0; 1,48] | 0 |
| Passi 16 | MCTS | 48 | 0×48 | 0 | 33 | 16 | 0% [0; 7,41] | 235 |
| Passi 20 | Vicina | 1 | 1×1 | 1 | 40 | 18 | 0% | 0 |
| Passi 20 | Casuale | 256 | 0×184, 1×72 | 0,28 | 46,75 | 12,56 | 0% [0; 1,48] | 0 |
| Passi 20 | MCTS | 48 | 1×48 | 1 | 40 | 18 | 0% [0; 7,41] | 355 |
| Passi 26 | Vicina | 1 | 3×1 | 3 | 48 | 18 | 0% | 0 |
| Passi 26 | Casuale | 256 | 2×67, 3×130, 4×59 | 2,97 | 55,46 | 15,06 | 23,05% [18,31; 28,58] | 0 |
| Passi 26 | MCTS | 48 | 3×48 | 3 | 56 | 16 | 0% [0; 7,41] | 501 |
| Passi 26 + D | Vicina | 1 | 3×1 | 3 | 48 | 18 | 0% | 0 |
| Passi 26 + D | Casuale | 256 | 0×69, 1×124, 2×54, 3×9 | 1,01 | 64,77 | 7,96 | 0% [0; 1,48] | 0 |
| Passi 26 + D | MCTS | 48 | 3×18, 4×30 | 3,62 | 53,5 | 12,12 | 62,5% [48,36; 74,78] | 1533,12 |

### Controllo esplorativo della prova facoltativa

| Strategia | Partite | Partite in cui inizia D | Servizi avviati in D |
| --- | --- | --- | --- |
| Vicina | 1 | 0 | 0 |
| Casuale | 256 | 255 | 840 |
| MCTS | 48 | 18 | 18 |

## Controllo esatto della politica casuale

| Istanza | Assegnazioni | Distribuzione esatta | Concluse attese | Media 256 semi meno attesa | Coda attesa |
| --- | --- | --- | --- | --- | --- |
| Corridoio F presso B | 2 | 0×1, 1×1 | 0,5 | 0,02 | 0 |
| Corridoio F presso A | 2 | 0×1, 1×1 | 0,5 | -0,02 | 0 |
| Stella libera | 16 | 1×16 | 1 | 0 | 18,38 |
| Stella vincolata | 1 | 1×1 | 1 | 0 | 24 |
| Griglia | 16 | 2×6, 3×10 | 2,62 | 0,06 | 11,25 |
| Passi 16 | 16 | 0×16 | 0 | 0 | 12,62 |
| Passi 20 | 16 | 0×11, 1×5 | 0,31 | -0,03 | 12,75 |
| Passi 26 | 16 | 2×5, 3×7, 4×4 | 2,94 | 0,03 | 15 |

| Stella libera | Assegnazioni | Concluse attese | Coda attesa |
| --- | --- | --- | --- |
| Moneta comune | 2 | 1 | 24 |
| Estrazioni individuali | 16 | 1 | 18,38 |
| Divisione 2+2 | 6 | 1 | 17 |

## Collocazioni e trasferimento

| Scadenza | Distribuzione su 504 terne | Ottimo concluse / tempi / coda | Terne ottime | Ottime anche qui fra le ottime a 20 |
| --- | --- | --- | --- | --- |
| 16 | 0×504 | 0 / 68 / 12 | 182 | 0/4 |
| 20 | 0×454, 1×46, 2×4 | 2 / 79 / 18 | 4 | 4/4 |
| 26 | 0×199, 1×124, 2×131, 3×46, 4×4 | 4 / 86 / 18 | 4 | 4/4 |

A 20 minuti ogni casella contiene concluse / somma tempi convenzionali / coda. L'asterisco indica l'ottimo di colonna.

| Disposizione A–B–F | Greedy | Casuale esatta |
| --- | --- | --- |
| C5-C8-C4 | 2 / 79 / 18 ★ | 1,31 / 81,75 / 14 |
| C5-C8-C6 | 1 / 82 / 18 | 0,31 / 83,38 / 12,75 |
| C5-C8-C9 | 2 / 79 / 18 ★ | 1 / 82,06 / 12,75 |
| C8-C5-C4 | 2 / 79 / 18 ★ | 1,69 / 80 / 11 ★ |
| C8-C5-C9 | 2 / 79 / 18 ★ | 1,62 / 80,06 / 10 |

## Ricerche a budget limitato

Ogni casella riporta successi entro le prime 19 valutazioni → successi a fine ricerca, sul numero di avvii. Un successo richiede parità con l'ottimo su tutti e tre i criteri. Il costo è il numero di disposizioni distinte effettivamente valutate.

| Scadenza | Partenza | Hill climbing | Ricerca casuale | Annealing |
| --- | --- | --- | --- | --- |
| 16 | C5-C8-C6 | 1 → 1 / 1 | 12 → 12 / 12 | 12 → 12 / 12 |
| 16 | C6-C3-C7 | 1 → 1 / 1 | 12 → 12 / 12 | 12 → 12 / 12 |
| 16 | C8-C7-C1 | 1 → 1 / 1 | 12 → 12 / 12 | 12 → 12 / 12 |
| 16 | C2-C8-C3 | 1 → 1 / 1 | 12 → 12 / 12 | 12 → 12 / 12 |
| 20 | C5-C8-C6 | 1 → 1 / 1 | 1 → 5 / 12 | 4 → 5 / 12 |
| 20 | C6-C3-C7 | 0 → 0 / 1 | 1 → 5 / 12 | 3 → 4 / 12 |
| 20 | C8-C7-C1 | 0 → 0 / 1 | 1 → 5 / 12 | 2 → 5 / 12 |
| 20 | C2-C8-C3 | 0 → 0 / 1 | 1 → 5 / 12 | 3 → 4 / 12 |
| 26 | C5-C8-C6 | 1 → 1 / 1 | 1 → 5 / 12 | 5 → 5 / 12 |
| 26 | C6-C3-C7 | 0 → 0 / 1 | 1 → 5 / 12 | 5 → 6 / 12 |
| 26 | C8-C7-C1 | 0 → 0 / 1 | 1 → 5 / 12 | 2 → 3 / 12 |
| 26 | C2-C8-C3 | 0 → 0 / 1 | 1 → 5 / 12 | 2 → 2 / 12 |

| Metodo | Avvii | Costo medio | Costo min–max | Successi a 19 | Successi finali | Missioni perse in media rispetto al massimo |
| --- | --- | --- | --- | --- | --- | --- |
| local | 12 | 30,75 | 19–42 | 6 | 6 | 0,58 |
| random | 144 | 50 | 50–50 | 56 | 88 | 0,39 |
| annealing | 144 | 44,65 | 23–50 | 74 | 82 | 0,44 |
