# Scout AI · Risultati sperimentali ai Passi

Il [successivo studio comparativo](STUDIO_SPERIMENTALE.md) estende queste
prove a nove condizioni, tre scadenze ai Passi e quattro partenze degli
ottimizzatori. Include il rendimento esatto della politica casuale su
tutte le collocazioni ai Passi con scadenza 20.

**Spostare la sola base finale da C6 a C4 porta da 1 a 2 le pattuglie
greedy che completano la missione entro 20 minuti.** Nella prima disposizione
finisce P1 al minuto 19. Nella seconda finiscono P1 al minuto 17 e P2 al
minuto 20. La coda complessiva resta di 18 minuti-pattuglia. Sulle 504
disposizioni possibili, due completamenti sono il massimo osservabile
con queste regole e con greedy.

![Confronto delle cinque politiche sui due siti per la base finale](results/passi_v1/politiche-poster.png)

## Protocollo fissato prima delle prove

Scenario `passi_v1`, quattro pattuglie dalla stessa P, scadenza al minuto
20. A e B durano 2 e 3 minuti, F dura 2 e richiede entrambe. Ogni base
serve una pattuglia alla volta. La disposizione di partenza è A=C5, B=C8,
F=C6. I pesi dei 43 archi, le regole e gli spareggi sono quelli del motore.

1. **Scelta delle pattuglie.** Giocare con la stessa politica per tutte e
   quattro le pattuglie. Eseguire una volta vicinanza, greedy e coda visibile,
   e una volta per ciascun seme da 0 a 19 casuale e MCTS. Per MCTS fissare
   100 iterazioni UCT a decisione. Ripetere l'intero blocco sulla prima
   disposizione ottima per greedy, in ordine di siti (A, B, F) in caso di
   parità. Questa seconda condizione misura il trasferimento ad altre politiche.
2. **Scelta del progettista.** Con greedy enumerare tutte le 504 disposizioni.
   Classificarle per numero di missioni concluse, poi per somma dei minuti
   finali (21 per ciascuna pattuglia incompleta), infine per minuti di coda
   complessivi. Contare tutti gli ex aequo sui tre criteri come ottimi.
3. **Ricerca con budget.** Dalla disposizione di partenza eseguire hill
   climbing una volta, ricerca casuale e simulated annealing sui semi 0–19.
   Tetto comune di 50 disposizioni distinte inclusa quella iniziale. Per
   l'annealing temperatura iniziale 40, fattore 0,9 e massimo 200 proposte.
   Registrare il costo effettivo. Per il confronto a pari costo usare per
   ogni seme il prefisso comune di disposizioni valutate dai tre metodi.

Le unità di analisi sono la partita per le politiche e una ricerca per gli
ottimizzatori. Ogni partita produce un conteggio da 0 a 4 e un totale
di coda in minuti-pattuglia. Registrare anche i tempi individuali, i timeout,
il tempo di calcolo e i turni simulati da MCTS. Per illustrare le decisioni,
conservare una traccia per politica e disposizione, usando il seme 0 dove serve.

## 1. Quanto conta la posizione delle basi?

Con tre basi distinte e nove siti disponibili ci sono 9 × 8 × 7 = 504
disposizioni. Per ciascuna è stata giocata una partita greedy completa.

| Pattuglie che finiscono entro il minuto 20 | Disposizioni | Quota |
| ---: | ---: | ---: |
| 0 su 4 | 454 | 90,1% |
| 1 su 4 | 46 | 9,1% |
| 2 su 4 | 4 | 0,8% |
| 3 o 4 su 4 | 0 | 0% |

I quattro ottimi hanno A e B in C5 e C8, in entrambi gli ordini, e F in
C4 oppure in C9. Per tutti la somma dei tempi convenzionali è
17 + 20 + 21 + 21 = 79 e l'attesa totale è 18. Nella disposizione
iniziale la somma è 19 + 21 + 21 + 21 = 82. Per il poster è sufficiente il
confronto C6 → C4, che conserva A, B e tutte le regole.
[Tutte le disposizioni con i quattro tempi individuali](results/passi_v1/placements.jsonl)

## 2. Quanto conta la politica delle pattuglie?

Ogni colonna riporta due valori, prima con F in C6 e poi con F in C4.
I completamenti e la coda sono medie per partita. Il minuto finale è
la media fra le sole pattuglie che terminano, aggregando le partite della
stessa condizione. Il trattino indica che nessuna ha concluso.

| Politica | Partite per disposizione | Concluse su 4 (C6 → C4) | Coda totale media (minuti-pattuglia) | Minuto finale medio delle concluse |
| --- | ---: | ---: | ---: | ---: |
| Base più vicina | 1 | 1 → 2 | 18 → 18 | 19 → 18,5 |
| Greedy, viaggio + durata | 1 | 1 → 2 | 18 → 18 | 19 → 18,5 |
| Sensibile alla coda visibile | 1 | 0 → 1 | 16 → 16 | — → 19 |
| Casuale | 20 | 0,2 → 1,2 | 13,2 → 14,4 | 19 → 19,5 |
| MCTS | 20 | 1 → 2 | 18 → 18 | 19 → 18,5 |

**Come leggere la variabilità.** Con la politica casuale nella disposizione
iniziale 16 partite su 20 finiscono con zero completamenti e 4 con uno.
Con F in C4, 16 partite ne hanno uno e 4 ne hanno due. MCTS ottiene un
completamento in tutti i 20 semi iniziali e due in tutti i 20 semi con F
in C4. Le due disposizioni favoriscono le stesse conclusioni sulle missioni
per greedy, base vicina e MCTS. La seconda è stata selezionata usando greedy.
[Risultati delle 86 partite, incluse metriche per pattuglia e base](results/passi_v1/games.jsonl)

**Costo di MCTS.** Ogni pattuglia decide per sé, valuta il proprio
completamento e modella le altre con greedy. Sulle due disposizioni MCTS
esegue in media 355 e 343 turni simulati per partita, con 11 ricerche per
partita in entrambe. Su questa macchina una partita richiede in media
76,15 e 73,26 ms con MCTS, 1,99 e 2,25 ms con greedy. È il tempo a parete
dell'esecuzione del gioco, esclusi resoconto e scrittura dei file.
I turni simulati sono una misura riproducibile del lavoro dell'algoritmo.
[Aggregati e distribuzioni](results/passi_v1/summary.jsonl)

**Una partita da raccontare.** Con F in C6, greedy lascia P4 in fila ad A.
P1 comincia B al minuto 9, entra in F al 17 e termina al 19. Con la politica
di coda, P4 lascia A al minuto 5 e comincia B al minuto 8. P1 riesce a
iniziare B all'11 e F al 19. La prova finale dura due minuti e la partita
chiude al 20. L'attesa complessiva scende da 18 a 16, ma le missioni
concluse scendono da una a zero. I due minuti risparmiati in fila,
presi da soli, avrebbero suggerito la conclusione sbagliata.
[Cronologie complete, incluse le due partite dell'esempio](results/passi_v1/traces.jsonl)

## 3. Come ritrovare l'ottimo con poche simulazioni?

Tutti i metodi partono da A=C5, B=C8, F=C6. Il successo indica che il
miglior risultato valutato eguaglia l'ottimo esaustivo sui tre criteri.
Il costo conta le partite effettivamente simulate in ciascuna ricerca.

| Metodo | Ricerche | Ottimo con tetto 50 | Partite per ricerca, media (min–max) | Ottimo nelle prime 31 valutazioni |
| --- | ---: | ---: | ---: | ---: |
| Hill climbing | 1 | 1/1 | 31 (31–31) | 1/1 |
| Ricerca casuale | 20 | 8/20 | 50 (50–50) | 7/20 |
| Simulated annealing | 20 | 11/20 | 41,5 (31–50) | 10/20 |

Il prefisso comune previsto dal protocollo vale 31 per tutti i semi. La
locale è deterministica e da qui può raggiungere un ottimo spostando una
sola base. Il risultato 1/1 riguarda questa partenza. L'annealing raggiunge
il limite di 200 proposte in 13 ricerche su 20. Le visite ripetute
riutilizzano la valutazione precedente. Le frequenze dei due metodi
stocastici descrivono i 20 semi eseguiti. [Tutte le ricerche, migliori
disposizioni e sequenze valutate](results/passi_v1/searches.jsonl)

## 4. Controlli e limiti

- Suite completa su Python 3.12.10, Windows AMD64. Tutti i **186 test**
  sono passati, compresi i cinque specifici del dominio Passi. Il file
  riporta nome ed esito di ogni test. [Registro della suite](results/passi_v1/tests.txt)
- Verificata la presenza di 504 collocazioni distinte. Per ogni ricerca
  sono stati controllati budget, assenza di duplicati e accordo di ogni
  valutazione con l'enumerazione. Per ogni pattuglia delle 86 partite,
  viaggio + coda + servizio + attesa volontaria coincide con il tempo
  effettivamente trascorso fino alla fine individuale o alla chiusura.
- Esperimento ripetuto in una directory distinta. Le 504 righe di
  collocazione, 41 ricerche, 86 partite, 10 cronologie e gli aggregati
  coincidono, esclusi i tempi a parete che dipendono dalla macchina.
  [Esecutore e calcolo degli aggregati](src/scout_ai/evaluate_passi.py)
- Il tempo sul campo disponibile è C6–C9 via angolo, 2 minuti. Gli altri
  tempi di cammino restano stime in minuti interi. Tutte le pattuglie
  partono da P e usano la stessa politica. Restano aperti gli effetti di
  partenze diverse, strategie miste e altre scadenze. L'ottimo esaustivo
  riguarda le disposizioni con greedy e i nove siti concordati.
