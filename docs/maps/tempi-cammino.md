# I Passi · Tempi di cammino

![Mappa con la stima in secondi di ciascun arco](tempi-cammino.svg)

Il percorso misurato C6 → east_c6 → C9 vale 133 metri schematici e 120 s. Ogni stima vale lunghezza del percorso × 120/133 secondi. Le lunghezze seguono le strade ortogonali e le loro svolte. Si assume la stessa andatura nei due sensi. Solo il totale di riferimento è cronometrato. Le distanze dello schema sono approssimate.

## Tra partenza e siti candidati

Minuti:secondi lungo il percorso stradale di lunghezza minima. Si arrotonda al secondo solo dopo aver sommato tutte le lunghezze. Prove e code sono escluse.

| Da / a | P | C1 | C2 | C3 | C4 | C5 | C6 | C7 | C8 | C9 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| P | 0:00 | 3:53 | 4:35 | 5:16 | 3:43 | 1:57 | 5:13 | 2:42 | 3:38 | 5:50 |
| C1 | 3:53 | 0:00 | 0:42 | 2:21 | 1:55 | 3:24 | 4:48 | 4:46 | 3:44 | 5:55 |
| C2 | 4:35 | 0:42 | 0:00 | 1:38 | 1:55 | 4:06 | 4:42 | 5:28 | 3:45 | 5:56 |
| C3 | 5:16 | 2:21 | 1:38 | 0:00 | 2:36 | 4:47 | 3:03 | 6:09 | 4:25 | 4:27 |
| C4 | 3:43 | 1:55 | 1:55 | 2:36 | 0:00 | 2:11 | 2:53 | 3:33 | 1:49 | 4:01 |
| C5 | 1:57 | 3:24 | 4:06 | 4:47 | 2:11 | 0:00 | 3:25 | 1:22 | 1:50 | 4:02 |
| C6 | 5:13 | 4:48 | 4:42 | 3:03 | 2:53 | 3:25 | 0:00 | 4:47 | 3:03 | 2:00 |
| C7 | 2:42 | 4:46 | 5:28 | 6:09 | 3:33 | 1:22 | 4:47 | 0:00 | 3:12 | 5:24 |
| C8 | 3:38 | 3:44 | 3:45 | 4:25 | 1:49 | 1:50 | 3:03 | 3:12 | 0:00 | 2:12 |
| C9 | 5:50 | 5:55 | 5:56 | 4:27 | 4:01 | 4:02 | 2:00 | 5:24 | 2:12 | 0:00 |

## Tutti i segmenti

L'ultima colonna mostra il peso attualmente usato nel simulatore e negli esperimenti. Sommando valori già arrotondati si possono accumulare piccoli scarti rispetto al totale del percorso.

| Da | A | Lunghezza schematica (m) | Stima (s) | Simulatore v1 (min) |
| --- | --- | ---: | ---: | ---: |
| north_west | C1 | 53 | 48 | 1 |
| C1 | north_c4 | 23 | 21 | 1 |
| north_c4 | C2 | 24 | 22 | 1 |
| C2 | north_c3 | 77 | 69 | 2 |
| north_c3 | north_east | 41 | 37 | 1 |
| porta_west | porta_c4 | 76 | 69 | 2 |
| porta_c4 | porta_verga | 68 | 61 | 2 |
| porta_verga | porta_c3 | 33 | 30 | 1 |
| porta_c3 | porta_east | 41 | 37 | 1 |
| P | start_parish | 60 | 54 | 1 |
| start_parish | start_cuoco | 30 | 27 | 1 |
| parish_north | cuoco_parish | 30 | 27 | 1 |
| parish_south | C5 | 21 | 19 | 1 |
| C5 | sanctis_west | 14 | 13 | 1 |
| sanctis_west | sanctis_c8 | 59 | 53 | 1 |
| sanctis_c8 | sanctis_c4 | 17 | 15 | 1 |
| sanctis_c4 | sanctis_verga | 68 | 61 | 2 |
| sanctis_verga | C6 | 69 | 62 | 2 |
| giordani_west | giordani_cuoco | 90 | 81 | 2 |
| giordani_cuoco | giordani_c8 | 59 | 53 | 1 |
| giordani_c8 | C9 | 113 | 102 | 2 |
| P | giordani_west | 126 | 114 | 3 |
| start_parish | parish_north | 32 | 29 | 1 |
| parish_north | parish_south | 17 | 15 | 1 |
| parish_south | C7 | 70 | 63 | 2 |
| north_west | porta_west | 69 | 62 | 2 |
| porta_west | start_cuoco | 46 | 42 | 1 |
| start_cuoco | cuoco_parish | 32 | 29 | 1 |
| cuoco_parish | sanctis_west | 12 | 11 | 1 |
| sanctis_west | giordani_cuoco | 82 | 74 | 2 |
| north_c4 | porta_c4 | 69 | 62 | 2 |
| porta_c4 | C4 | 35 | 32 | 1 |
| C4 | sanctis_c4 | 55 | 50 | 1 |
| north_c3 | C3 | 32 | 29 | 1 |
| C3 | porta_c3 | 37 | 33 | 1 |
| porta_verga | sanctis_verga | 90 | 81 | 2 |
| sanctis_c8 | C8 | 49 | 44 | 1 |
| C8 | giordani_c8 | 33 | 30 | 1 |
| east_tip | north_east | 6 | 5 | 1 |
| north_east | porta_east | 69 | 62 | 2 |
| porta_east | east_c6 | 105 | 95 | 2 |
| C6 | east_c6 | 20 | 18 | 1 |
| east_c6 | C9 | 113 | 102 | 1 |
