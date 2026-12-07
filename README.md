# Scout AI

Il [report del progetto in inglese](output/pdf/scout-ai-report.pdf) descrive
il simulatore, i risultati sperimentali e i controlli di riproducibilità.

Il [poster A1](output/pdf/poster-i-passi.pdf) presenta il gioco dei sette
timbri ai Passi. Lo [studio a ordine libero](STUDIO_PASSI_LIBERO.md)
raccoglie il protocollo, le 548 partite e le due configurazioni della finale.
Le [istanze precedenti](POSTER_PASSI.md) documentano i confronti con
dipendenze fra prove e con ordine obbligato.
Lo [studio sul campus sintetico](STUDIO_CAMPUS.md) confronta
strategie e posizionamento delle basi su campus sintetici più grandi.
Contiene mappe, verifiche esaustive e misure di carico.

Per stato, motivazioni e diario del lavoro, leggere [BOOK.md](BOOK.md).

## Interfaccia locale dei Passi

Avvia il simulatore dalla cartella del progetto e apri nel browser
[la mappa interattiva](http://127.0.0.1:8765/).

```powershell
uv run --locked python -m scout_ai.passi_ui
```

La configurazione iniziale dell'editor parte con A, B e F. Con **Aggiungi base** puoi
arrivare a otto prove sui nove siti. Scegli la base, poi clicca sul sito.
Un clic su un sito già occupato scambia le due basi. Le basi aggiunte
durano due minuti e servono una pattuglia alla volta.

In **Regole e oggetti** trovi le condizioni della base selezionata sulla mappa.
Apri **Catalogo e dotazione iniziale** per creare gli oggetti e
spuntare quelli con cui parte ciascuna pattuglia. Seleziona poi una base
e scegli per ciascun oggetto se è richiesto per entrare, se viene anche
consumato all'avvio della prova e se viene assegnato come premio alla fine.
Per rendere obbligatoria una prova prima di F, spuntala nella scheda di F.
In diretta e nel replay puoi leggere l'inventario di ogni pattuglia sotto
la mappa. La configurazione interattiva vale per la pagina corrente.

L'interfaccia offre **Base più vicina**, **Casuale** e **MCTS**.
Base più vicina sceglie fra le basi accessibili quella raggiungibile
nel minor tempo di cammino sulla mappa. Il primo studio a tre basi documenta
anche le due politiche sperimentali greedy (viaggio + prova) e coda visibile.

Imposta il **Tempo massimo** in minuti interi
positivi. Il gioco a tre basi del primo studio usa 20 minuti. Il report e il
poster usano invece sette timbri più F, con scadenza 55 per contare gli arrivi
e 100 per misurare i percorsi completi. Le due configurazioni descrivono
siti, inventario e requisiti esatti per la demo.
[Finale in C7](results/passi_free_order/initial_editor.json) · [Finale in C8](results/passi_free_order/moved_editor.json)

Seleziona le strategie del confronto
e scegli la strategia in **Segui in diretta**. Il seme si trova in
**Parametri di ricerca**. Premi **Esegui il confronto** per vedere
P1–P4 muoversi sulla mappa durante la simulazione. Ogni turno dura circa
mezzo secondo sullo schermo. La partita chiude alla scadenza o appena tutte
le pattuglie concludono. Ogni riga dei risultati riguarda una strategia
con lo stesso limite di tempo. Dai risultati, **Rivedi sulla mappa** porta
ai comandi del replay. Scegli la strategia e usa **Riproduci** o il cursore
del minuto. Sotto i comandi trovi gli eventi e gli inventari di quel minuto.
Puoi specificare un'altra porta con `--port`.
In un terminale in primo piano, Ctrl+C chiude il servizio.

Il [quaderno dei risultati ai Passi](BOOK_RISULTATI_PASSI.md) contiene
le tabelle, la figura, il protocollo e i registri del primo studio a tre basi.
Lo [studio comparativo](STUDIO_SPERIMENTALE.md) raccoglie le prove successive
sulle strategie, sulla casualità e sulla scelta delle posizioni. Per ripeterlo
e confrontare i risultati con l'archivio originale:

```powershell
uv run --locked python experiments/study.py all --output results/replica_studio
uv run --locked python experiments/verify_study.py --replica results/replica_studio
uv run --locked python experiments/study_tables.py results/replica_studio
```

Per riprodurre partite, ricerche e aggregati in una cartella separata:

```powershell
uv run --locked python -m scout_ai.evaluate_passi --output results/replica_passi
```

Su Windows, [plot_passi.ps1](experiments/plot_passi.ps1) rigenera la figura
dal file `games.jsonl` della directory indicata con `-Results`.

Progetto individuale di Giordano Di Bugno per Artificial Intelligence Fundamentals,
Universita di Pisa, A.A. 2026/2027.

Obiettivo: simulare grandi giochi scout, confrontare strategie delle pattuglie
e cercare configurazioni del gioco che rispettino vincoli e obiettivi espliciti.

## Ambiente

Python 3.12, uv e Git. L'ambiente virtuale locale e `.venv`.
`pyproject.toml` descrive il progetto; `uv.lock` registra le dipendenze risolte.

Da PowerShell, nella cartella del progetto:

```powershell
uv sync --locked
uv run scout-ai
```

Per eseguire tutta la partita dell'esempio manuale e vedere cronologia e metriche:

```powershell
uv run --locked python -m scout_ai.demo
```

Per la partita con ingresso esplicito nelle prove:

```powershell
uv run --locked python -m scout_ai.demo --scenario explicit_entry_v1
```

Per la griglia con percorsi calcolati da A*:

```powershell
uv run --locked python -m scout_ai.demo --scenario grid_v1
```

Per eseguire una partita sulla mappa pedonale dei Passi con la politica greedy:

```powershell
uv run --locked python -m scout_ai.demo --scenario passi_v1 --policy greedy
```

`scenarios.passi_v1()` contiene P, i nove siti candidati C1–C9 e gli incroci
della [mappa](docs/maps/i-passi-bozza.png). Le coordinate sono in metri
stimati e gli archi in minuti interi di cammino. Scala provvisoria, percorsi
di controllo e collocazione iniziale sono descritti nelle sezioni 50–51 del
BOOK. Da C6 a C9 passando dall'angolo di via Pietro Giordani si impiegano
2 minuti, secondo il tempo indicato sul campo.
La [mappa dei tempi pedonali](docs/maps/tempi-cammino.md) applica quel
riferimento a tutti i 43 segmenti e riporta i tempi stimati fra P e i nove
siti. Accanto a ciascun segmento è indicato anche il costo in minuti interi
usato nelle partite di `passi_v1`.

Sulla griglia puoi scegliere la politica con `--policy nearest` (tempo di
viaggio) oppure `--policy greedy` (viaggio più durata). Il valore predefinito
è `prescribed`. Con `--policy random --seed 0` ogni pattuglia estrae una
base fra le candidate con uguale probabilità. Il seme predefinito è 0.
Con `--policy queue` la pattuglia considera anche l'attesa visibile nel nodo
in cui si trova e può cambiare meta prima dell'ingresso o mentre è in fila.
Anche MCTS è disponibile sulla griglia e sulla stella a ingresso esplicito.
Per vedere scelte, visite dei rami, costo di ricerca e resoconto della partita:

```powershell
uv run --locked python -m scout_ai.demo --scenario grid_v1 --policy mcts --iterations 100 --seed 0
```

Il selettore `--scenario` usa `deterministic_v1` come default. Nella stella esplicita
P1/P2 seguono A-B-F e P3/P4 B-A-F, passando da S e scegliendo
`EnterBase` appena arrivano. Queste scelte prescritte producono gli stessi
tempi e statistiche, con arrivo e richiesta registrati come fatti distinti.

La demo usa lo stesso simulatore dei test. Per default l'ordine è prescritto e
nelle modalita esplicite A* calcola il percorso e la prossima mossa.
La partita sulla stella
chiude a 18, con tempi P1=14, P2=18, P3=12, P4=16. Mostra ogni evento come
frase italiana con il minuto, poi il riepilogo, i tempi individuali e
l'occupazione delle basi. Il riepilogo mostra sempre concluse e non concluse;
la media dei completamenti riguarda solo chi termina. Sulla griglia prescritta chiude
per timeout a 20: P1=15, P2=19, P3=17 e P4 incompleta. A* cerca percorsi
minimi stradali; non sceglie ancora la base o le attese strategiche.

In VS Code aprire questa cartella e selezionare l'interprete
`.venv\Scripts\python.exe` con `Python: Select Interpreter`, se necessario.

## Stato

Sono implementate `deterministic_v1`, con ingresso automatico, e
`explicit_entry_v1`, una stella di controllo con movimento e ingresso distinti.
`grid_v1()` descrive la griglia di nove nodi e dodici archi di SPEC_GRID.md.
`NodePosition` e `GameConfig.node_positions` aggiungono coordinate immutabili;
le stelle mantengono una tupla vuota. Il tempo di viaggio dipende dagli archi.
`heuristics.manhattan_heuristic(origin, goal)` riceve due `NodePosition`
e stima i minuti residui con la distanza Manhattan. E ammissibile e consistente
su `grid_v1`, con collegamenti ortogonali di una unita e pesi almeno uno.
La funzione non cerca un percorso. `pathfinding.astar_path(config, start, goal)`
restituisce nodi del percorso minimo, costo, nodi espansi ed euristica usata;
restituisce `None` se non esiste un percorso. Usa Manhattan solo se ogni arco
costa almeno la distanza Manhattan fra i suoi estremi convertita in minuti; altrimenti, o senza
coordinate, usa `h=0`, equivalente a Dijkstra. I pesi devono essere interi
positivi e le coordinate, se presenti, complete. Gli spareggi sono per ID.
`BaseConfig.node_id` separa la posizione dall'identificatore della prova;
`GameConfig.final_base_id` identifica la missione finale.
Il comando iniziale usa `deterministic_v1` e mostra quattro pattuglie libere
in S al minuto 0, con inventari vuoti e basi libere.
In `simulator.py`, `start_move` valida e avvia una singola partenza;
`advance_time` avanza di un minuto, completa le prove previste e registra
gli arrivi. Con `automatic_base_entry=True` l'arrivo inserisce nella coda
della base; con `False` lascia la pattuglia libera di muoversi, attendere o
scegliere `EnterBase(base_id)`. `start_enter_base` controlla posizione e
requisiti e registra la richiesta senza avanzare il tempo. `start_services`
avvia le prove nelle basi libere e consuma gli oggetti previsti all'ingresso.
Al completamento si assegnano i premi; dopo F si registra il tempo finale.
La partita chiude automaticamente quando tutte le pattuglie completano o
alla scadenza; chi non termina conserva la condizione precedente al timeout.
Le funzioni del motore impediscono modifiche dopo la chiusura.
`start_wait(state, patrol_id, Wait())` lascia la pattuglia libera sul nodo e
rimanda la prossima decisione di un minuto, senza far avanzare l'orologio.
`ready_patrol_ids(state)` indica chi deve scegliere; `step(state, decisions)`
valida insieme mosse, attese e ingressi, li applica, avvia i servizi e avanza
di un minuto. L'ingresso esplicito occupa la scelta del turno senza aggiungere
un minuto di trasferimento; il servizio puo iniziare nello stesso istante.
Decisioni mancanti, aggiuntive o non valide vengono rifiutate senza modifiche.
Il motore aggiunge a `state.events` eventi immutabili per partenze, arrivi,
ingressi in coda, attese volontarie, servizi, completamenti e timeout.
La lista conserva il minuto e l'ordine effettivo delle transizioni.
`evaluation.evaluate_patrols(state)` calcola a partita chiusa le metriche
individuali dalla cronologia, senza modificare lo stato. Gli intervalli ancora
aperti contano solo fino alla chiusura; il completamento dei non conclusi
resta assente. Richiede una cronologia completa e coerente del motore.
`evaluate_bases` calcola minuti occupati e frazione di utilizzo, per capacita
uno. `evaluate_game` compone un `GameReport` immutabile con metriche individuali,
basi e riepilogo: quota completata, code totali e medie, media dei completamenti,
ultimo completamento e divario solo se tutte concludono. Le metriche assenti
sono mostrate come `--`, anche quando nessuno completa.
Altre strategie, ottimizzazione e interfaccia
grafica restano da implementare.
Il primo supporto alle politiche e `decisions.candidate_bases(state, patrol_id)`:
restituisce una tupla di `BaseConfig` ordinate per ID, non completate, con
requisiti soddisfatti e raggiungibili. Usa il controllo condiviso in `rules.py`.
Richiede ingresso esplicito e restituisce una tupla vuota per chi non puo
decidere adesso. Non modifica lo stato e non esclude basi occupate o prove
che potrebbero finire oltre la scadenza. Non sceglie ancora una destinazione.
`decisions.choose_greedy_base(state, patrol_id)` sceglie fra queste basi
minimizzando costo del percorso A* piu durata della prova, poi ID della base.
Restituisce una `BaseConfig` oppure `None` senza candidate, senza modificare
lo stato. Ignora code e prove future. L'esecutore in `runner.py` mantiene la base scelta fino all'ingresso.
`decisions.choose_nearest_base(state, patrol_id)` usa lo stesso filtro e A*,
minimizzando soltanto il viaggio, poi ID. Ignora le durate: entrambe le scelte
ricevono ancora lo stato completo, senza una vista con informazioni nascoste.
Il BOOK, sezione 32, fissa il confronto futuro e i metadati da conservare negli
esperimenti, incluso lo scenario realistico; il registro non e implementato.
Il comando `scout-ai` mostra ancora soltanto lo stato iniziale; il modulo
`scout_ai.demo` esegue la partita selezionata e stampa cronologia e resoconto.

Per proseguire da un minuto intermedio, `runner.create_run(config)` crea un
`RunState` con stato della partita e destinazioni. `advance_run(run, selector)`
esegue un turno. `clone_run(run)` produce una copia indipendente e
`continue_run(copy, selector)` la porta a chiusura, conservando la cronologia.
Le politiche casuali richiedono generatori indipendenti per ciascun ramo.
Questo e il primo supporto per MCTS, descritto nel BOOK, sezione 40.

`rollouts.simulate_rollout` prova una prima destinazione su una copia, poi usa
scelte casuali per la pattuglia valutata e greedy per le nuove scelte delle
altre. Conserva le mete gia fissate e si ferma al completamento della pattuglia
o alla chiusura del gioco. Restituisce ricompensa, tempi e soli eventi nuovi:

```python
from scout_ai.rollouts import simulate_rollout
from scout_ai.runner import create_run
from scout_ai.scenarios import grid_v1

source = create_run(grid_v1())
result = simulate_rollout(source, "P1", "A", seed=0)
print(result.finish_time, result.reward)  # 15, circa 0.286
print(source.game.time)  # 0: la partita originale resta intatta
```

La pattuglia deve essere libera e senza meta gia impegnata. Il modello assume
stato e durate noti e nessuna riconsiderazione delle code. Questo e un singolo
rollout (BOOK, sezione 41).

`search_tree.py` rappresenta i nodi e le transizioni fra scelte di base:

```python
from scout_ai.search_tree import create_root, expand_node

root = create_root(source, "P1")
child = expand_node(root, "A")
print(child.run.game.time)  # 4: P1 ha completato A
print(child.available_actions)  # ('B',)
print(root.run.game.time)  # 0: il padre conserva la sua situazione
```

Il passaggio simula tutte le pattuglie fino alla prossima decisione della
pattuglia valutata o alla sua conclusione/timeout. Senza basi candidate,
`None` indica un'attesa obbligata di un minuto. I nodi conservano padre,
figli, visite e ricompensa accumulata; le statistiche restano a zero finche
non vengono valutati. Le situazioni nei nodi non vanno modificate direttamente.
`mcts.search_destination(source, "P1", iterations=100, seed=0)` esegue la
ricerca e restituisce destinazione, radice con le statistiche, turni simulati
e tempo di calcolo. Nella demo ogni pattuglia usa MCTS per le sue decisioni
e simula le altre con greedy. Il BOOK descrive l'esempio nella sezione 43.

`optimization.rank_placements(grid_v1(), GRID_V1_CANDIDATE_SITES)` valuta
esaustivamente 24 collocazioni di tre basi fra quattro siti con coordinate
già definite, usando greedy per tutte le pattuglie. Il risultato è ordinato
per missioni concluse, somma dei tempi finali (scadenza + 1 per chi non
conclude) e attesa totale in coda. Vincoli ed esiti sono nel BOOK, sezione 45.
`optimization.search_local(grid_v1(), GRID_V1_CANDIDATE_SITES, max_evaluations=10)`
prova spostamenti di una base nel sito libero. Restituisce il miglior
risultato in `best`, le partite simulate in `evaluated`, il percorso in
`history` e `stop_reason`. Sul caso iniziale si ferma dopo 6 valutazioni,
eguagliando il riferimento esaustivo sui criteri stabiliti (BOOK, sezione 46).

`optimization.search_annealing(grid_v1(), GRID_V1_CANDIDATE_SITES, seed=7)`
restituisce la migliore disposizione in `best`, il percorso accettato in
`history`, le partite distinte in `evaluated` e il numero di proposte in
`proposals`. Il comando seguente riproduce il confronto casuale/locale
sulle 24 partenze e la prova dell'annealing dall'ottimo locale da 72 minuti
(sezioni 47 e 48 del BOOK).

```powershell
uv run --locked python -m scout_ai.compare_placements
```

[SPEC.md](SPEC.md) definisce il primo gioco deterministico: regole, code,
risorse, scadenza e una traccia calcolabile a mano con quattro pattuglie.
Le verifiche effettivamente eseguite e le motivazioni sono registrate in
[BOOK.md](BOOK.md). La sezione 9 di SPEC.md descrive l'ingresso esplicito;
le regole e i risultati di `deterministic_v1` restano quelli originari.
[SPEC_GRID.md](SPEC_GRID.md) descrive la griglia, con coordinate e factory
implementate, pesi e percorsi di riferimento. A*, il test permanente della
traccia completa alle scadenze 20 e 21 e la demo della griglia sono implementati.
Le stelle restano casi di controllo. I risultati delle tre partite su griglia sono nel BOOK, sezione 34.
La sezione 7 del book contiene il piano successivo, con passi e criteri di
completamento: motore, risultati, A*, politiche, MCTS, ricerca di configurazioni
e applicazione finale ai Passi. Le fasi future sono proposte, non implementate.

## Test

I test usano `unittest`, incluso in Python, senza dipendenze aggiuntive:

```powershell
uv run --locked python -m unittest discover -s tests -v
```

Coprono configurazione, stato iniziale, indipendenza dei dati fra pattuglie
e partite, partenze valide, mosse rifiutate senza modifiche, arrivi al momento
previsto, ordine delle code, servizi, premi e completamenti. Un test riproduce
l'intera traccia di SPEC.md con partenze prescritte, verificando servizi,
attese, tempi finali e invarianti su code, occupanti e risorse. Sono verificati
anche chiusura anticipata, completamento alla scadenza, timeout e conservazione
dello stato dopo la chiusura.
I test dell'attesa volontaria controllano disponibilita al minuto successivo,
distinzione dalla coda e conservazione di posizione, oggetti e prove.
I test del turno verificano l'assenza di modifiche per gruppi non validi e
confrontano la traccia completa con quella eseguita tramite le primitive.
I test degli eventi verificano tempi, ordine, indipendenza fra partite,
assenza di registrazioni per azioni rifiutate e dopo la chiusura. Dalla
cronologia vengono ricostruiti servizi, attese e completamenti dell'esempio
manuale; al timeout non compaiono completamenti futuri. I test delle metriche
controllano durate manuali, conservazione dello stato, valutazioni ripetute,
intervalli interrotti, confini temporali e distinzione dell'attesa volontaria
dalla coda. Sono verificati anche occupazione delle basi, riepilogo manuale,
timeout parziali, zero completamenti e divario zero con una sola pattuglia.
I test dell'ingresso esplicito verificano transito libero, requisiti, code per
istante di richiesta e ID, turni misti atomici, basi nello stesso nodo e finale
configurabile. Con ingresso immediato le due stelle producono lo stesso
resoconto alle scadenze 20, 18 e 17. Un test esegue anche la nuova demo e
controlla ingressi espliciti reali e resoconto conforme al riferimento.
I cinque test di configurazione della griglia verificano coordinate, archi,
connessione, prove, stato iniziale e tempi indipendenti dalla geometria.
Tre test dell'euristica controllano esempi manuali, ammissibilita su tutte le
81 coppie di nodi e consistenza su 216 combinazioni di arco, verso e obiettivo.
Nove test di A* confrontano le 81 coppie con un Dijkstra indipendente,
controllano percorsi validi, origine uguale all'obiettivo, isolamento,
spareggi riproducibili, arrivi migliorati, input errati e uso sicuro della stima.
Due test della partita su griglia verificano la traccia manuale con invarianti
e confrontano servizi e resoconti della demo A* alle scadenze 20 e 21.
Otto test delle basi candidate verificano progressi, inventario, raggiungibilita,
transito, basi occupate o nel nodo corrente, disponibilita a decidere, chiusura,
input rifiutati, ordine riproducibile e assenza di effetti.
Sette test della scelta greedy verificano esempi manuali, viaggio piu durata,
costo effettivo invece di Manhattan, spareggi, alternative ammissibili,
assenza di effetti e comportamento senza candidate o con input non validi.
Tre test aggiuntivi e due casi estesi verificano la vicinanza, l'indipendenza
dalle durate, il confronto fra i due criteri e i relativi contratti.
Due test dell'esecutore controllano la destinazione ai nodi intermedi e la scelta dopo un'attesa.
Due test verificano le candidate della politica random e la ripetizione della partita a seme fissato.
Tre test dell'uscita dalla fila verificano partenza immediata, nuova precedenza
al rientro, attesa effettiva, rifiuto atomico e cambio di meta nel runner.
Tre test della politica di coda verificano posizione, residuo del servizio,
visibilità locale e conservazione della meta a parità di tempo.
Sei test verificano copie, prosecuzioni, mete, rami indipendenti e turni rifiutati.
Sei test verificano prima scelta, ricompensa, timeout, ripresa intermedia,
conservazione della sorgente e riproducibilita dei rollout.
Otto test verificano nodi, passaggi fra decisioni, indipendenza dei rami,
attesa obbligata, completamenti, timeout e rifiuti senza effetti.
Sette test MCTS verificano selezione, ricompensa propagata a diverse profondità,
budget, riproducibilità, timeout e decisioni simultanee. Sette test verificano
collocazioni delle basi, confronto esaustivo e ricerca locale. Altri due test
verificano campionamento e budget della ricerca casuale. Quattro verificano
costo, traiettoria, raffreddamento, riuso delle partite e limiti del simulated
annealing. Quattro test coprono il dominio dei Passi, i due raccordi,
i tempi dei cammini minimi e la prima partita. Un quinto verifica nel
simulatore il tempo da C6 a C9. La suite completa comprende 195 test.

Negli scenari a ingresso esplicito una pattuglia in coda può passare a `step`
un'azione come `LeaveQueue("A", Move("N3"))`. Per sperimentare la scelta in
una partita, `run_game(config, choose_base, reconsider=...)` consulta la funzione
facoltativa all'arrivo presso la meta e ai turni successivi in coda.
La funzione riceve stato, ID della pattuglia e base corrente. Restituire
un'altra base ammissibile cambia la destinazione. Restituire `None` la conferma.

Per eseguire soltanto le verifiche della distinzione movimento/ingresso:

```powershell
uv run --locked python -m unittest discover -s tests -p test_base_entry.py -v
```

Per verificare soltanto i dati e lo stato iniziale della griglia:

```powershell
uv run --locked python -m unittest discover -s tests -p test_grid_config.py -v
```

Per verificare soltanto l'euristica:

```powershell
uv run --locked python -m unittest discover -s tests -p test_heuristics.py -v
```

## Versionamento

Il codice, il report e i registri degli esperimenti sono disponibili nel
[repository pubblico Scout AI](https://github.com/giordanodibugno/scout-ai).
