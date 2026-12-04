# Selezione delle istanze del campus

Protocollo fissato prima delle partite. Terreno sintetico nuovo: campus di
7 × 5 incroci, P=(0,2), strade ortogonali da un minuto, sei pattuglie,
una pattuglia alla volta per prova. Una recinzione separa le colonne 2 e 3.
Tre mappe candidate hanno passaggi alle righe {0,2,4}, {0,4} oppure {2}.
Così una differenza tra mappe ha una spiegazione geometrica. I dodici siti
ammessi sono fissati nel generatore prima di assegnarvi le sei prove.

**Politiche.** Ogni pattuglia riceve un buono che può spendere in A o B
per ottenere una mappa; consegna la mappa in C o D per ottenere un codice,
poi visita E e F. Le alternative lunghe e corte producono lo stesso oggetto.
Posizioni e durate identiche sulle tre mappe. A/B/C/D/E/F durano
5/2/3/2/2/1 minuti. Confrontare Vicina, Casuale e MCTS a 30 minuti.
Selezione su semi 0–3 per MCTS e 0–31 per Casuale, Vicina deterministica.
Per il poster preferire la mappa con la maggior differenza in completamenti
medi fra prima e seconda strategia, poi fra prima e ultima, poi la prima
in ordine di protocollo. La selezione può sovrastimare l'effetto.
Confermare sulla vincitrice a 27, 30 e 33 minuti con nuovi semi 100–111 per
MCTS, 100–227 per Casuale. Budget MCTS fisso di 16 iterazioni per decisione.
Riportare anche code, distribuzioni, costo e un esempio dagli eventi.

**Posizioni.** Stesse tre mappe, sei prove obbligatorie in sequenza A–F,
durate 2/3/2/3/2/1, scadenza 31. La sequenza isola l'intervento del capo.
Confrontare tutte le 12 × 11 × 10 × 9 × 8 × 7 assegnazioni
ordinate di sei siti tramite distanze stradali A*. La prima pattuglia
impiega cammino + somma servizi. Con una sola fila iniziale e lo stesso
percorso per tutti, l'intervallo a regime è la durata della prova più lenta.
Verificare i sei tempi previsti nel simulatore, applicando la scadenza.
Confrontare 21 disposizioni iniziali estratte senza ripetizione con seme 42
sulle tre mappe. Selezionare la mappa con il massimo guadagno mediano di
completamenti fra partenza e minimo cammino globale, poi di minuti di
cammino, poi ordine del protocollo. Mostrare una partenza mediana per
cammino, il miglior singolo spostamento a sito libero e l'ottimo globale.
Controllare il guadagno su 21 ulteriori partenze con seme 101 e a 28/34
minuti. Sulla partenza rappresentativa confrontare anche le ricerche del
progetto con tetto 70 valutazioni, semi 0–3, annealing 40/0,9/280 proposte.
Distinguere l'ottimo del cammino e dei completamenti dallo spareggio di coda.

**Carico.** Con lo stesso motore cronometrare cinque repliche della politica
Vicina su missioni in sequenza di 4, 6 e 8 basi, con 4, 6 e 10 pattuglie
per ogni numero di basi. Usare griglie di lato rispettivamente 5, 6 e 8,
scadenza larga; registrare tempi, turni, eventi e completamenti. I tempi a
parete sono indicativi. Il costo di MCTS si misura separatamente nelle
partite strategiche. Nessuna estrapolazione alle pattuglie reali.
