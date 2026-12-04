# Sette timbri ai Passi

Protocollo fissato prima di eseguire le partite. Quattro pattuglie partono
insieme da P. A, B, C, D, E, G e H danno ciascuna un timbro distinto e si
possono visitare in qualunque ordine. F richiede tutti e sette. Restano le
durate dell'editor (tre minuti in B, due nelle altre basi), capacità uno e
tempi interi del grafo dei Passi. Il tempo di servizio completo è 17 minuti.

1. Partiamo dagli stessi siti della disposizione iniziale a otto basi del
   precedente esperimento. La sua mediana riguardava il vecchio gioco.
   Consideriamo tutti gli otto spostamenti di una base, F inclusa, nell'unico
   sito libero. Per ogni disposizione enumeriamo i 5.040 ordini individuali
   da P a F. Scegliamo lo spostamento col minor cammino possibile, poi con
   la minore mediana di cammino fra gli ordini, poi per ID della base.
   Confrontiamo la scelta con l'iniziale anche in caso di parità o peggioramento.
   Le simulazioni delle pattuglie non partecipano alla selezione.
2. Confrontiamo Base più vicina, Casuale e MCTS nella disposizione iniziale
   e in quella selezionata. La misura primaria è il numero di arrivi entro
   55 minuti. A 100 minuti rigiochiamo tutto per osservare percorsi completi,
   cammino, coda, servizio e ultimo arrivo. La scadenza entra nella ricompensa
   di MCTS. Una partita lunga troncata a 55 risponderebbe a un'altra domanda.
3. Base più vicina è deterministica. Per Casuale usiamo i semi 100–227,
   per MCTS i semi 100–107 e 100 iterazioni per decisione. Gli stessi semi
   si usano prima e dopo. L'unità di replica è la partita. Archiviamo i
   risultati individuali, l'ordine delle prove completate, il lavoro di MCTS
   e le differenze appaiate fra disposizioni. Per la media dei cambiamenti
   riportiamo anche intervalli bootstrap descrittivi (10.000 ricampionamenti
   di partite, seme 2026). Otto semi MCTS consentono un confronto esplorativo.
4. Verifichiamo A* con distanze indipendenti calcolate dagli archi, ordini
   validi per ogni pattuglia, piano minimo eseguibile con una pattuglia e
   contabilità del tempo anche per i timeout. Il minimo di cammino individuale
   è un riferimento geometrico, il completamento delle quattro pattuglie è
   un risultato del simulatore con le code.
