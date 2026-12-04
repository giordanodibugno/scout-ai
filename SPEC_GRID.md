# Scout AI - Specifica della griglia grid_v1

Versione 0.1, 10 novembre 2026.
Aggiornamento dell'implementazione: 11 novembre 2026.
Stato: **IMPLEMENTATO: configurazione, euristica, A*, traccia completa e demo**.

Sono stati controllati i percorsi e una traccia con una configurazione
temporanea passata al motore esistente. Ora `scenarios.grid_v1()` descrive
la configurazione, il modello conserva le coordinate e A* calcola le mosse
della demo verso basi in ordine prescritto. La traccia completa ha test permanenti.
Le due stelle implementate mantengono le regole di [SPEC.md](SPEC.md).

## 1. Obiettivo

Introdurre incroci e percorsi alternativi su una mappa piccola, verificabile
a mano e compatibile con la futura rappresentazione delle strade dei Passi.
La rete stradale e distinta dalle basi: spostare una prova cambia `node_id`,
senza modificare gli archi. I dati sono sintetici, senza misure sul campo.

La configurazione mantiene quattro pattuglie, scadenza 20, ingresso
esplicito e le stesse prove delle stelle. Cambiano rete e collocazione.
Non e definita una fitness; la griglia serve prima a verificare il modello.

## 2. Nodi, coordinate e archi

Tutti gli archi sono bidirezionali, memorizzati una sola volta. I numeri
sono minuti deterministici. Sono ammessi solo i 12 collegamenti disegnati;
non ci sono diagonali, capacita su strade o incroci, ne ingressi automatici.

```text
N6 --2-- N7 --2-- N8
 |        |        |
 1        1        1
 |        |        |
N3 --1-- N4 --4-- N5
 |        |        |
 1        1        1
 |        |        |
N0 --1-- N1 --1-- N2
```

| Nodo | x | y | Uso iniziale |
| --- | ---: | ---: | --- |
| N0 | 0 | 0 | Partenza di P1, P2, P3, P4 |
| N1 | 1 | 0 | Incrocio |
| N2 | 2 | 0 | Posizione della base B |
| N3 | 0 | 1 | Incrocio |
| N4 | 1 | 1 | Incrocio |
| N5 | 2 | 1 | Incrocio |
| N6 | 0 | 2 | Posizione della base A |
| N7 | 1 | 2 | Incrocio |
| N8 | 2 | 2 | Posizione della base F |

Le coordinate sono unita di griglia, non metri o tempi: identificano la
geometria e serviranno per visualizzazione ed euristica. Il costo di una
mossa resta il peso dell'arco. Anche se vicini nel disegno, N4 e N5
richiedono quattro minuti sull'arco diretto.

Nel codice `NodePosition(node_id, x, y)` e un dato immutabile;
`GameConfig.node_positions` ne conserva una tupla, vuota per le due stelle.
Gli identificatori in `GameConfig.nodes` restano stringhe, condivise da
archi e posizioni. Le coordinate non cambiano le transizioni del simulatore.

| Arco | Minuti | Arco | Minuti |
| --- | ---: | --- | ---: |
| N0-N1 | 1 | N0-N3 | 1 |
| N1-N2 | 1 | N3-N6 | 1 |
| N3-N4 | 1 | N1-N4 | 1 |
| N4-N5 | 4 | N4-N7 | 1 |
| N6-N7 | 2 | N2-N5 | 1 |
| N7-N8 | 2 | N5-N8 | 1 |

Il peso quattro di N4-N5 rende visibile la differenza fra meno archi e meno
tempo: N4-N1-N2-N5 costa tre minuti, il collegamento diretto quattro.
I pesi due sulla riga superiore introducono viaggi che attraversano piu
turni. Queste scelte costruiscono esempi didattici, non tempi reali.

## 3. Prove e azioni

| Base | Nodo | Durata | Capacita | Requisiti ed effetti |
| --- | --- | ---: | ---: | --- |
| A | N6 | 2 | 1 | Assegna token alla fine |
| B | N2 | 3 | 1 | Assegna map alla fine |
| F | N8 | 2 | 1 | Richiede A, B, token e map; consuma token all'avvio |

Ogni prova puo essere completata una sola volta. La finale e F. Inventari,
code, spareggi per ID, completamenti e timeout seguono l'ingresso esplicito
di SPEC.md, sezione 9. Tutte le pattuglie partono a zero in N0, senza oggetti.

`Move` percorre un solo arco; al nodo successivo serve una nuova decisione.
`EnterBase` richiede la prova nel nodo corrente e puo avviare il servizio
nello stesso minuto; `Wait` dura un minuto. Attraversare N2 andando verso
N8 non richiede di svolgere B. I requisiti limitano l'ingresso, non il transito.

## 4. Percorsi di riferimento ed euristica

| Origine-destinazione | Un percorso minimo | Costo |
| --- | --- | ---: |
| N0-N6 | N0-N3-N6 | 2 |
| N0-N2 | N0-N1-N2 | 2 |
| N6-N2 | N6-N3-N0-N1-N2 | 4 |
| N2-N6 | N2-N1-N0-N3-N6 | 4 |
| N2-N8 | N2-N5-N8 | 2 |
| N6-N8 | N6-N7-N8 | 4 |
| N4-N5 | N4-N1-N2-N5 | 3 |
| N0-N8 | N0-N1-N2-N5-N8 | 4 |

Un percorso minimo puo non essere unico: per N6-N2 anche N6-N3-N4-N1-N2
costa quattro. I test controllano validita e costo, senza imporre un unico
cammino ottimo per ogni coppia. A* ordina la frontiera per `(f, node_id)`,
esamina i vicini per ID e conserva il primo predecessore a parita di costo.
Invertire l'ordine dei dati non cambia il risultato.

L'euristica usata da A* su questa griglia e la distanza Manhattan in minuti:

`h(n, goal) = (abs(x_n - x_goal) + abs(y_n - y_goal)) * 1`.

`heuristics.manhattan_heuristic(origin, goal)` riceve direttamente due
`NodePosition` e restituisce la somma delle differenze assolute x/y. Non
esegue ricerche, non modifica dati e non valida le ipotesi sulla mappa.

Ogni arco cambia una coordinata di una unita e costa almeno un minuto.
Qualunque cammino richiede quindi almeno la distanza Manhattan in tempo:
l'euristica non sovrastima. Inoltre per ogni arco u-v vale
`h(u, goal) <= cost(u, v) + h(v, goal)`, quindi e consistente.
Questa giustificazione vale per i pesi e la geometria qui specificati;
andrebbe ricontrollata introducendo scorciatoie o pesi inferiori a uno.

La completezza riguarda l'algoritmo A*, che trova un percorso se esiste sul
grafo finito a costi positivi; e distinta dalle proprieta dell'euristica.
Le sezioni 27 e 28 di BOOK.md distinguono le proprieta e ne espongono le condizioni.

`pathfinding.astar_path(config, start, goal)` restituisce un `PathResult`
immutabile: nodi inclusi gli estremi, costo, nodi espansi (obiettivo escluso)
ed euristica usata. Origine uguale all'obiettivo produce costo zero e un solo
nodo; destinazione irraggiungibile produce `None`. Nodi sconosciuti, archi
duplicati, pesi non interi positivi e coordinate presenti ma incomplete sono
rifiutati. La ricerca non modifica configurazione o partita.

Prima della ricerca si verifica per ogni arco `cost(u,v) >= d1(u,v)`: questa
condizione sufficiente, tramite la disuguaglianza triangolare, rende Manhattan
consistente. In assenza di coordinate o se la condizione fallisce, si usa
`h=0` sull'intera ricerca, equivalente a Dijkstra, senza cambiare i pesi.

A* cerca il percorso verso una destinazione scelta. Non include attese in
coda o durata delle prove nel costo stradale. Nella demo `run_astar_game`
mantiene gli ordini della sezione 5, ricalcola il percorso a ogni nodo libero
e invia solo `Move(path.nodes[1])` a `step`; alla base invia `EnterBase`.
La scelta della prossima base resta un problema distinto.

## 5. Traccia prescritta calcolabile a mano

P1/P2 scelgono A-B-F; P3/P4 B-A-F. Si usano esattamente i percorsi della
tabella precedente, con partenza immediata dopo ogni prova e ingresso
immediato al raggiungimento della base. Nessuna attesa volontaria.
Le code seguono richiesta e ID; tutti i movimenti intermedi sono prescritti.

| Pattuglia | Prima prova: arrivo e servizio | Seconda prova: arrivo e servizio | F: arrivo e servizio | Fine entro 20 |
| --- | --- | --- | --- | --- |
| P1 | A: 2, [2,4) | B: 8, [8,11) | 13, [13,15) | 15 |
| P2 | A: 2, [4,6) | B: 10, [11,14) | 16, [17,19) | 19 |
| P3 | B: 2, [2,5) | A: 9, [9,11) | 15, [15,17) | 17 |
| P4 | B: 2, [5,8) | A: 12, [12,14) | 18, avvio 19, fine prevista 21 | Assente: timeout |

A 8 P4 completa B e P1 arriva al suo nodo: P1 puo entrare e iniziare B
subito. A 15 P1 termina F mentre arriva P3: il nuovo servizio inizia a 15.
A 20 P4 e ancora in F; il completamento previsto a 21 non viene eseguito.
Il token resta consumato e la map rimane nell'inventario.

| Pattuglia | Viaggio | Coda | Servizio effettivo | Attesa volontaria | Somma |
| --- | ---: | ---: | ---: | ---: | ---: |
| P1 | 8 | 0 | 7 | 0 | 15 |
| P2 | 8 | 4 | 7 | 0 | 19 |
| P3 | 10 | 0 | 7 | 0 | 17 |
| P4 | 10 | 4 | 6 | 0 | 20 |

La partita termina per timeout a 20: 3/4 concluse, attesa totale 8 e media 2,
completamento medio delle sole concluse 17. Ultimo completamento e divario
restano assenti. Occupazioni A=8/20, B=12/20, F=7/20. Per ogni pattuglia
conclusa la somma e il tempo finale; per P4 e il tempo osservato fino al timeout.

Una verifica di confine separata con scadenza 21 conclude tutte le pattuglie
a 21, con P4=21, media completamenti 18 e divario 6. La scadenza della
proposta resta 20. Questo timeout riguarda le scelte prescritte e non
dimostra che tutte le possibili strategie siano incapaci di completare.

## 6. Verifiche eseguite e passi successivi

Controllo temporaneo eseguito su 9 nodi e 12 archi: adiacenza ortogonale,
pesi positivi, tutte le 81 distanze fra coppie, costi degli otto percorsi
di riferimento e 216 disuguaglianze di consistenza dell'euristica.
Le distanze sono state controllate con un calcolo Floyd-Warshall limitato
ai nove nodi, 729 aggiornamenti candidati. Non e un confronto prestazionale.

La configurazione temporanea e stata eseguita anche con il motore esistente,
passando mosse e ingressi prescritti; servizi, inventario al timeout e
resoconto coincidono con le tabelle, alle scadenze 20 e 21. Questi controlli
verificano i dati della proposta: non costituiscono implementazione della
factory o di un algoritmo di decisione nel progetto.

Stato degli incrementi:

1. **IMPLEMENTATO:** coordinate e configurazione `grid_v1`. Cinque nuovi
   test verificano dati della specifica, coordinate immutabili e facoltative,
   rete connessa, prove, stato iniziale e costo stradale distinto dalla geometria.
   L'euristica Manhattan e ora implementata separatamente: tre ulteriori
   test verificano esempi, ammissibilita su 81 coppie e consistenza su 216
   combinazioni dirette di arco e obiettivo.
2. **IMPLEMENTATO:** `test_grid_game.py` verifica la traccia completa tramite
   `Move` ed `EnterBase`, con invarianti di code, occupanti e risorse.
3. **IMPLEMENTATO:** A* separato dal motore; nove test confrontano le 81 coppie
   con Dijkstra indipendente e controllano deviazione piu economica, origine
   uguale alla destinazione, isolamento, spareggi, arrivi migliorati, input
   rifiutati e ripiego su `h=0` con una scorciatoia incompatibile con Manhattan.
4. **IMPLEMENTATO:** la demo accetta `grid_v1` e usa A* per le mosse. Due test
   della partita verificano risultati manuali e uguaglianza di servizi e
   resoconti fra traccia prescritta e demo A* alle scadenze 20 e 21.

Al passo A*: 113 test superati ed esecuzione reale della demo della
griglia, con resoconto conforme alla sezione 5. Nessuna regola o peso cambiato.
Non si applicano limiti di tempo o espansioni alla ricerca; per queste mappe
finite la frontiera viene esaurita oppure si estrae l'obiettivo. Il numero
di nodi espansi e un diagnostico, non un confronto prestazionale.
Prossimo passo: definire una prima politica di scelta delle basi e il relativo
esecutore comune. L'istanza completa dei Passi rimane il caso applicativo finale.
