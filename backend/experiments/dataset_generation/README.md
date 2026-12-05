# CellLab P1 · Livrabilul 3 (L11)

P1 generează istorice numerice prin motorul L6, le împarte pe traiectorii și oferă aceleași cadre consumatorilor P2 și P4. Modulul de reprezentări poate fi folosit independent de generator. Comenzile PowerShell de mai jos pornesc din directorul `backend`, cu mediul virtual existent al proiectului.

## Generare și regenerare

În terminalul PowerShell din PyCharm, setați directorul de lucru la `<repository>\backend`. Comenzile folosesc mediu virtual existent; exporturile de date folosesc directoare noi. Pentru generare, succesul este indicat de codul de ieșire 0 și de fișierele create.

```powershell
$py = '..\.venv\Scripts\python.exe'
# 1. Regenerarea demonstrației livrate în experiments/dataset_generation/demo într-un director nou
& $py -B -m app.datasets automata/game_of_life.json experiments/dataset_generation/output/demo --seed 1101 --trajectories 20 --steps 6 --width 12 --height 10 --densities 0.15 0.35 0.65
# 2. Dataset mai mare pentru experimentul P2 (parametri ajustabili)
& $py -B -m app.datasets automata/game_of_life.json experiments/dataset_generation/output/life_large --seed 42 --trajectories 200 --steps 20 --width 32 --height 32 --densities 0.15 0.35 0.65 --ratios 0.70 0.15 0.15
# 3. Încărcare și inspecție. Output: (84, 10, 12) (18, 10, 12) (18, 10, 12)
& $py -B -c "from app.datasets.archive import load_dataset; d=load_dataset('experiments/dataset_generation/demo'); print(*(d.subset(s).X.shape for s in d.splits))"
# 4. Regenerarea celor cinci seturi aleatoare comune
& $py -B -m experiments.dataset_generation.fixtures experiments/dataset_generation/output/shared
# 5. Benchmark pe corpusul livrat; scrie benchmark.csv și BENCHMARK.md
& $py -B -m experiments.dataset_generation.benchmark experiments/dataset_generation/fixtures --output experiments/dataset_generation/output/measurements --repeats 15
# 6. Doar P1 (85 de cazuri)
& $py -B -m pytest -p no:cacheprovider -q tests/test_p1_representation.py tests/test_p1_datasets.py tests/test_p1_l11.py
# 7. Regresie completă, inclusiv P1 (132 de cazuri)
& $py -B -m pytest -p no:cacheprovider -q
```

Implicit, CLI-ul folosește dimensiunile definiției, 20 de traiectorii, 8 pași, seed 1101 și distribuție uniformă. Pentru un automat multistare folosiți, de exemplu, `automata/forest_fire.json` și `--probabilities 0.2 0.7 0.1`. Pentru automate binare, `--densities` specifică probabilități țintă pentru ID-ul 1 în generația zero. Distribuirea lor ciclică în ordinea permutată a fiecărui subset asigură toate nivelurile cerute atunci când subsetul are suficiente traiectorii. Densitatea observată poate varia prin eșantionare.

Generatorul citește definiția L6. Pentru fiecare ID de traiectorie pornește de la o grilă aleatoare proprie. Probabilitățile corespund ordinii stărilor din definiție, cu distribuție uniformă implicită. Celulele inițiale sunt eșantionate independent. Numai `app.engine.simulator.next_generation` calculează generațiile următoare. Pentru a porni de la o matrice simbolică deja cunoscută, se poate apela direct `trajectory(definition, grid, steps)`.

## Contract pentru P2

```python
from app.datasets.archive import load_dataset

ds = load_dataset("experiments/dataset_generation/demo")
train = ds.subset("train")
X, y = train.X, train.y
seed = ds.metadata.seeds_by_id[int(train.trajectory_ids[0])]
train_ids = ds.splits["train"]
history = ds.frames[train_ids[0]]       # (T + 1, H, W)
for trajectory_id, t, x, y in ds.pairs("train"):
    assert x.shape == y.shape == history.shape[1:]
    # x = cadrul t, y = cadrul t+1 din aceeași traiectorie
```

Un export v2 livrează `train.npz`, `val.npz`, `test.npz` și `metadata.json` împreună cu arhiva de istorice `dataset.npz`. În fiecare subset, `X` și `y` au forma `(exemple,H,W)` și dtype-ul stărilor. Vectorii `trajectory_ids` și `generation_indices` sunt int64 aliniați pe axa exemplelor. Pentru exemplul i din generația t, ținta este t+1 a aceleiași traiectorii. Loaderul verifică toate arhivele înaintea accesului. Un consumator care folosește direct NumPy poate citi fiecare fișier cu `allow_pickle=False`.

| Cheie din dataset.npz | Formă și semnificație |
|---|---|
| `frames` | `(N, T+1, H, W)`, dens, contiguu în ordine C. Cadrul 0 reprezintă configurația inițială. Pentru T=0 există un singur cadru și zero perechi. |
| `seeds` | `(N,)`, uint64 little-endian. Poziția reprezintă ID-ul traiectoriei. |
| `train`, `validation`, `test` | Vectori int64 little-endian de ID-uri, disjuncți, cu reuniunea egală cu toate cele N traiectorii. |

`ds.pairs(split)` parcurge ID-urile splitului și apoi timpul în ordine crescătoare. Produce vederi NumPy, astfel încât transformările care scriu în date au nevoie de `x.copy()`. Loaderul încarcă în RAM un dataset pentru un singur automat. Memoria pentru cadre este `N × (T+1) × H × W × itemsize` octeți, la care se adaugă metadatele și memoria temporară.

Seed-ul traiectoriei `i` este un uint64 produs de `SeedSequence(master_seed, spawn_key=(0, i))`. Grila inițială folosește un generator local PCG64 cu acel seed. Splitul folosește un flux separat cu cheia `(1,)`. Se permută ID-urile, apoi se distribuie în proporțiile cerute, ajustând rotunjirea după diferența față de țintă și asigurând minimum o traiectorie în fiecare grup. Sunt necesare cel puțin trei traiectorii. Un ID aparține unui singur split la toate momentele de timp. Exportul v2 verifică unicitatea seed-urilor și compară mulțimile de ID-uri și octeții exacți ai cadrelor inițiale între fiecare pereche de subseturi. O coliziune respinge exportul cu mesaj explicit, inclusiv pe grile mici sau distribuții degenerate. Punctele fixe, oscilațiile și convergența ulterioară se păstrează. Aceste cadre repetate pot face scorurile pe perechi mai optimiste pentru un model care prezice stările frecvente.

`metadata.json` consemnează versiunea contractului, definiția completă a automatului, dicționarul stare–ID, tipul numeric, axele, ordinea, versiunea NumPy, generatorul, seed-ul principal, distribuția inițială, N, T, proporțiile și SHA-256 al arhivei. Pentru reproducere se folosesc aceiași parametri, aceeași definiție, versiune NumPy și implementare a motorului. Loaderul verifică schema, integritatea arhivei, mapping-ul, dimensiunile, domeniul ID-urilor, seed-urile și spliturile. Arhiva se citește cu `allow_pickle=False`.

Versiunea `celllab.p1.v2` adaugă schema array-urilor, hashurile fișierelor, numărul de exemple, ID-urile subseturilor, seed-urile, densitățile și convențiile de reprezentare. Versiunea `v1` rămâne lizibilă pentru cele cinci fixture-uri istorice. Regenerarea lor produce v2 cu aceleași cadre, seed-uri și ID-uri. Reproductibilitatea este verificată pe aceste array-uri și pe metadatele semantice, independent de containerul ZIP al NPZ. Datasetul demo și fixture-urile mici sunt livrate local; exporturile mari se regenerează la cerere.

## Contract pentru P4 și reprezentări

```python
from app.datasets.archive import load_dataset
from app.representation.mapping import StateMap
from app.representation.codecs import encode_packed, decode_packed

ds = load_dataset("experiments/dataset_generation/fixtures/cyclic")
mapping = StateMap(ds.metadata.automaton.states)
frame = ds.frames[0, 0]
symbols = mapping.decode(frame)
ids = mapping.encode(symbols)
packet = encode_packed(ids, len(mapping.states))
assert (decode_packed(packet) == frame).all()
```

ID-ul unei stări este poziția sa în lista ordonată din definiție, începând de la zero. Grilele au forma `(înălțime, lățime)`, cu indexare `[rând, coloană]`. În ordine row-major, indexul liniar este `rând × lățime + coloană`. Conversia păstrează orientarea. Toate decodoarele produc grile numerice noi. Conversia în simboluri trece apoi prin `StateMap.decode`.

| Interfață din `app.representation.codecs` | Format |
|---|---|
| `encode_dense(ids, K)`, `decode_dense(array, K)` | Matrice C-contiguă cu cel mai mic tip dintre uint8, uint16 și uint32 care reprezintă ID-urile 0…K−1. |
| `encode_sparse(ids, K)`, `decode_sparse(record)` | `SparseGrid(shape, count, indices, values)`. Fondul implicit are ID 0. Indicii liniari sunt strict crescători și folosesc cel mai mic tip unsigned suficient pentru ultima poziție a grilei. Fiecare poziție diferită de fond are un ID asociat. |
| `encode_packed(ids, K)`, `decode_packed(record)` | `PackedGrid(shape, count, data)`. Fiecare celulă ocupă `(K−1).bit_length()` biți. ID-urile sunt concatenate row-major, începând cu bitul cel mai puțin semnificativ al fiecărui ID și al fiecărui octet. Ultimul octet este completat cu zerouri. |

Toate reprezentările acceptă automate multistare. Pentru K=3, codul binar 3 este invalid. Decodorul packed verifică domeniul, lungimea și biții de completare. Decodorul sparse verifică tipurile, ordinea, limitele și unicitatea pozițiilor. Istoricele se prelucrează cadru cu cadru folosind forma temporală documentată mai sus.

## Date și benchmark comun

Fiecare dintre cele cinci seturi aleatoare conține șase istorice cu câte cinci cadre de 32 de rânduri și 48 de coloane, seed principal 1101. Cele cinci scenarii acoperă Game of Life cu două densități inițiale, Brian’s Brain, Forest Fire și automatul ciclic. Parametrii individuali se găsesc în [fixtures.py](fixtures.py) și în metadatele fiecărui dataset. P4 poate folosi `ds.frames[i, t]` pentru o grilă și `ds.frames[i]` pentru un istoric întreg.

Pentru cele cinci istorice deterministe suplimentare, P4 poate folosi direct următorul exemplu din `backend`. Blinker și block au 5 × 5 celule. Grilele uniforme și exemplul de densitate ridicată au 7 × 13 celule. Fiecare istoric include cinci cadre consecutive. Pentru întregul corpus folosiți `benchmark_cases(Path("experiments/dataset_generation/fixtures"))`. Crystal Growth nu are definiție sau contract identificabil în repository.

```python
from experiments.dataset_generation.fixtures import reference_histories

patterns = {name: frames for name, definition, frames in reference_histories()}
block = patterns["block"]             # (5, 5, 5)
assert (block == block[0]).all()
```

## Metodologie și interpretare

Benchmarkul compară cele trei reprezentări pe aceleași 175 de cadre din zece scenarii. Verifică fiecare reconstrucție și încălzește codecurile înaintea măsurării. Folosește `perf_counter_ns`, cu 15 repetări și ordine rotită între formate. Timpii sunt medianele mediilor per cadru, cu IQR. Generarea, accesul la disc, verificarea și redactarea tabelelor au loc în afara intervalelor cronometrate. CPU-ul, sistemul, Python și NumPy sunt în [raportul măsurat](BENCHMARK.md). Valorile individuale sunt în [CSV](benchmark.csv).

- **Payload** însumează `nbytes` pe toate cadrele. Pentru sparse include atât indicii, cât și valorile.
- **Metadate** măsoară octeții UTF-8 efectiv serializați de `header_bytes(frame_header(...))`. Un singur antet descrie stiva de cadre a scenariului. Include forma, mapping-ul, formatul, versiunea și tipurile. Sparse include și numărul intrărilor din fiecare cadru pentru a delimita bufferul. Packed include lățimea în biți și padding-ul.
- **Total serializat** însumează antetul JSON și bufferele numerice brute, considerate două componente delimitate. Raportul față de dense și octeții per celulă folosesc acest total. Formatul NPZ al datasetului are separat propriile antete.
- **Memorie în execuție** ar include obiectele Python, alocările temporare de codificare și de decodificare și memoria procesului. Acest benchmark măsoară datele reprezentării și timpul, fără a estima vârful de RAM.

Pe istoricul `life_sparse`, sparse ocupă 843 B în total pentru o densitate observată de 0,37%. Pe `cyclic`, la 75,98%, aceleași tipuri de indici și valori ridică totalul sparse la 105.468 B, față de 46.281 B dense. Dense a avut aici mediana de encode 6,430 µs/cadru. Packed a folosit 11.819 B și 45,627 µs/cadru. La același număr de celule, payloadul packed crește de la 5.760 B pentru două stări la 11.520 B pentru trei sau patru. Pe grilele mici, antetul are o pondere importantă. Timpii variază cu încărcarea mașinii.

Inventarul modulelor, relația dintre cerințe și teste și checklistul de acceptare se găsesc în [raportul de trasabilitate](RAPORT_P1.md).
