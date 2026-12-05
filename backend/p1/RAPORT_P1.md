# Raport P1 · Deliverable 3 (L11)

Specificația de referință este [P1_REQUIREMENTS.md](../../P1_REQUIREMENTS.md), secțiunile 1–23. Am verificat componentele P1 existente înaintea completărilor. Rezultatul este un export Game of Life utilizabil de P2, un corpus numeric comun cu P4 și o comparație reproductibilă a celor trei reprezentări. Verificarea finală în mediul proiectului a dat **132 passed in 5.56s**.

## Inventarul livrării și motivele modificărilor

Căile sunt relative la `backend/`. Coloana „intervenție” folosește ca referință implementarea existentă la primirea specificației integrale. Fișierele P1 din etapa anterioară erau deja în directorul de lucru.

| Director și fișiere | Intervenție și responsabilitate |
|---|---|
| `app/datasets/__init__.py` | Păstrat. Marchează pachetul. |
| `app/datasets/__main__.py` | Extins CLI-ul cu dimensiuni validate prin modelul existent și niveluri de densitate. |
| `app/datasets/config.py` | Păstrat cititorul definițiilor L6. Adăugate tipurile contractului public. |
| `app/datasets/generation.py` | Păstrate PCG64, seed-urile, generarea și apelul motorului. Adăugate distribuția binară per traiectorie, documentație și tipuri. |
| `app/datasets/split.py` | Păstrate permutarea deterministă și rotunjirea proporțiilor. Adăugate tipuri. |
| `app/datasets/subsets.py` | **Nou**. Construirea array-urilor P2 după split, programarea densităților și verificarea intersecțiilor. |
| `app/datasets/archive.py` | Extins exportul cu cele trei arhive, manifestul v2 și verificarea conținutului. Păstrate istoricele, citirea v1 și iteratorul de perechi. |
| `app/representation/__init__.py` | Păstrat. Marchează pachetul. |
| `app/representation/mapping.py` | Păstrat mapping-ul și alegerea dtype-ului. Adăugate tipuri și detectarea intrărilor Python cu booleeni amestecați cu întregi. |
| `app/representation/codecs.py` | Păstrați algoritmii dense, sparse și packed. Adăugate tipuri și docstrings contractelor publice. |
| `app/representation/format.py` | **Nou**. Antet comun și serializare JSON canonică pentru contabilizarea datelor de decodificare. |
| `p1/__init__.py` | Păstrat. Marchează pachetul de instrumente. |
| `p1/fixtures.py` | Extins cu istorice numite și iteratorul comun tuturor scenariilor de benchmark. |
| `p1/fixtures/{life_sparse,life_balanced,brain,fire,cyclic}/` | Păstrate toate cele zece fișiere originale, câte `dataset.npz` și `metadata.json` în fiecare director. |
| `p1/demo/` | **Cinci fișiere noi**: `dataset.npz`, `train.npz`, `val.npz`, `test.npz`, `metadata.json`. |
| `p1/benchmark.py` | Păstrat nucleul de cronometrare cu warm-up, rotație și verificare a egalității. Extinse metricile, corpusul și exporturile. |
| `p1/benchmark.csv`, `p1/BENCHMARK.md` | CSV **nou**, Markdown regenerat cu rezultatele măsurării finale. |
| `p1/README.md`, `p1/RAPORT_P1.md` | Ghid actualizat pentru v2 și reproducere. Acest raport este **nou**. |
| `tests/test_p1_representation.py`, `tests/test_p1_datasets.py` | Păstrate integral. Acoperă implementarea P1 anterioară. |
| `tests/test_p1_l11.py` | **Nou**. Acoperă contractele și cazurile-limită adăugate după primirea specificației integrale. |

Verificarea directorului de lucru a confirmat că fișierele sursă L6, frontendul și testele originale nu au fost modificate de această intervenție. Fișierul de cerințe, cache-urile urmărite de Git și două salvări locale erau deja prezente cu modificări la începutul lucrului. Nu s-au efectuat instalări sau operații de scriere în Git.

## Contractele livrate

**Reprezentări.** Un singur `StateMap` atribuie ID-uri după ordinea din definiție. În toate formatele, poziția liniară este `rând × lățime + coloană`. Dense folosește o matrice unsigned contiguă. Sparse stochează indicii ordonați și valorile diferite de ID 0, indiferent de semnificația simbolică a primei stări. Packed stochează `ceil(H × W × biți / 8)` octeți per cadru, cu `biți = (K−1).bit_length()`, bitul inferior întâi și completare cu zerouri. Antetul comun descrie reconstrucția simbolică și numerică.

**P2.** În directorul `backend`, apelați `load_dataset("p1/demo")`, apoi `ds.subset("train")`, `ds.subset("validation")` sau `ds.subset("test")`. Obiectul oferă `X`, `y`, `trajectory_ids` și `generation_indices`. Seed-ul este `ds.seeds[id]`. Arhiva suplimentară de istorice conservă generația zero și permite accesul la traiectorii întregi, inclusiv în cazul cu zero tranziții.

| Subset | ID-uri de traiectorie, în ordinea exportului | Traiectorii | Exemple | Forma X și y |
|---|---|---:|---:|---|
| Train | 15, 19, 0, 13, 17, 8, 14, 18, 2, 16, 10, 7, 1, 4 | 14 | 84 | (84, 10, 12) |
| Validation | 6, 3, 9 | 3 | 18 | (18, 10, 12) |
| Test | 11, 12, 5 | 3 | 18 | (18, 10, 12) |

Cele 20 de traiectorii au 20 de seed-uri distincte și câte șapte cadre. Pentru fiecare dintre cele trei perechi de subseturi, testul demo verifică intersecția vidă a ID-urilor și a grilelor inițiale comparate octet cu octet. În toate subseturile sunt prezente densitățile țintă 0,15, 0,35 și 0,65. Fiecare dintre cele 120 de perechi este verificată față de cadrele t și t+1. Manifestul cu asocierile concrete este în [metadata.json](demo/metadata.json).

**P4.** Folosiți `benchmark_cases(Path("p1/fixtures"))` din `p1.fixtures` pentru același flux de definiții și cadre ca în benchmark. `reference_histories()` expune separat blinker, block, două istorice cu grile inițiale uniforme și unul cu densitate inițială ridicată. Pentru o traiectorie individuală din fixture-urile pe disc folosiți `load_dataset(...).frames[i]`. Exemplele pentru codecuri și antet sunt documentate în [ghid](README.md).

## Trasabilitate și checklist de acceptare

În tabel, R desemnează `tests/test_p1_representation.py`, D desemnează `tests/test_p1_datasets.py`, iar L desemnează `tests/test_p1_l11.py`. Numerele din prima coloană sunt secțiunile specificației. Rândurile tehnice acoperă criteriile din §22; toate au fost verificate pe implementarea livrată.

| Secțiuni și criteriu | Stare | Fișier și funcție sau artefact | Dovadă |
|---|---|---|---|
| 1–3, 19, 21. Arhitectură, delimitare P1 și păstrarea implementării | Verificat | Inventarul de mai sus, `generation.trajectory`, pachetul propriu `p1` | Inspecția surselor și a stării Git, regresia completă |
| 4. Mapping determinist, reversibil, comun, orientare, validare, intrare intactă | Verificat | `representation/mapping.py: StateMap.encode/decode` | R: `test_mapping_preserves_order_orientation_and_input`, `test_invalid_alphabet`, `test_invalid_symbols` |
| 5. Dense, tip unsigned minim, formă, overflow și bytes | Verificat | `mapping.state_dtype/numeric_grid`, `codecs.encode_dense/decode_dense` | R: `test_all_codecs`, `test_invalid_ids`; L: `test_dense_type_boundaries`; D: `test_benchmark_payload_sizes` |
| 6. Sparse autentic, fond explicit, poziții și valori valide, uniforme și complet ocupate | Verificat | `codecs.encode_sparse/decode_sparse`, `format.frame_header` | R: `test_sparse_zero_and_invalid_entries`; L: `test_sparse_occupied_and_single`; benchmark cyclic |
| 7. Bit packing, lungime, padding, transbordare între octeți, forme mici, ID-uri invalide | Verificat | `codecs.encode_packed/decode_packed` | R: `test_packed_wire_format_and_invalid_payloads`, `test_all_codecs`; L: `test_five_states_across_byte_boundary` |
| 4–8. Reconstrucție exactă binară și multistare; contract comun de decodificare | Verificat | `codecs.py`, `format.frame_header/header_bytes` | R: `test_all_codecs`; L: `test_benchmark_reports_and_header`; fiecare rând de benchmark are exact=True |
| 9. Seed-uri, PRNG local, reproducere, diversitate, validarea densităților/distribuțiilor | Verificat | `generation.trajectory_seed/initial_grid/probability_vector`, `subsets.density_schedule` | D: `test_generation_reproducibility_and_engine`, `test_initial_distribution_and_zero_steps`; L: `test_demo_contract_and_reproducibility`, `test_degenerate_or_invalid_density` |
| 9, 15. Blinker, still life, multistate și disponibilitatea Crystal Growth | Verificat | `fixtures.reference_histories/benchmark_cases`, configurațiile JSON L6 | L: `test_named_patterns_and_input_immutability`; D: `test_shared_fixtures`; căutarea în repository pentru Crystal Growth |
| 10. ID, seed, definiție, parametri, generația 0, număr de pași și tranziții L6 | Verificat | `generation.generate/trajectory`, `archive.ExportMetadata` | D: `test_generation_reproducibility_and_engine`, `test_initial_distribution_and_zero_steps`; L: `test_named_patterns_and_input_immutability` |
| 11. Dataset NN Game of Life configurabil și omogen, perechi consecutive | Verificat | `datasets/__main__.py: main`, `subsets.transition_arrays`, `demo/` | D: `test_cli_and_fixture_regeneration`, `test_export_and_pairs`; L: `test_demo_contract_and_reproducibility` |
| 12. Split pe traiectorii, determinism, proporții, rotunjire, cazuri mici | Verificat | `split.split_trajectories` | D: `test_split_partitions`, `test_invalid_split`; L: numerele exacte din testul demo |
| 12. Intersecții de ID-uri și grile inițiale, seed-uri unice, varietate de densități | Verificat | `subsets.check_partition/density_schedule`, `archive.export_dataset/_verify_subsets` | L: `test_demo_contract_and_reproducibility`, `test_degenerate_or_invalid_density` |
| 13. train.npz, val.npz, test.npz și metadata.json generate efectiv | Verificat pentru fiecare fișier | `archive.export_dataset`, `p1/demo/` | Pe disc: 22.522 B, 5.626 B, 5.626 B și respectiv 3.365 B; citire reușită |
| 13. Array-uri, metadate semantice și dataset reproductibil | Verificat | `archive.ExportMetadata/export_dataset`, `subsets.transition_arrays` | L: `test_demo_contract_and_reproducibility` regenerează și compară toate subseturile |
| 13–14. Loader documentat, fără pickle, alinierea X–y–ID–t, erori de format | Verificat | `archive.load_dataset/_verify_subsets`, `Dataset.subset/pairs` | D: `test_incompatible_metadata`, `test_corrupt_content_with_valid_digest`; L: `test_missing_export_member`, `test_wrong_indices_even_with_valid_checksum` |
| 14–15. Fixture-uri comune și contracte publice pentru P2 și P4 | Verificat | `fixtures.build_fixtures/reference_histories/benchmark_cases`, README | D: `test_shared_fixtures`, `test_cli_and_fixture_regeneration`; L: `test_named_patterns_and_input_immutability` |
| 16. Benchmark real pe aceleași cadre, mai multe dimensiuni/densități și K | Verificat | `benchmark._measure/benchmark_rows` | 10 scenarii × 3 formate, verificare exactă înaintea cronometrării |
| 16–17. Bytes, metadate, total, raport față de dense, timpi, mediana și IQR | Verificat | `format.header_bytes`, `benchmark.benchmark_rows`, coloanele CSV | D: `test_benchmark_payload_sizes`; L: `test_benchmark_reports_and_header`; rezultate măsurate |
| 17. Tabel comparativ și export CSV | Verificat | `benchmark.write_results`, `p1/BENCHMARK.md`, `p1/benchmark.csv` | L: `test_benchmark_reports_and_header`; 30 de rânduri reale |
| 18. Cazuri normale, limită, invalide și regresii | Verificat | Cele trei fișiere `test_p1_*.py` și cinci module de testare L6 | 85 cazuri P1 + 47 cazuri originale, toate trecute în aceeași execuție |
| 2, 19. Motorul și fișierele colegilor păstrate; fără componente din alte roluri | Verificat | Import și apel `next_generation` în `generation.py`, inventar de fișiere | Testul cu referința L6 și inspecția finală Git |
| 20. Documentație și comenzi reproductibile | Verificat | README, secțiunile „Generare și regenerare”, „Contract pentru P2”, „Contract pentru P4” | Testul CLI, rularea benchmarkului și inspecția executată a demo-ului |
| 21–23. Verificare finală și dovezi pentru responsabilitățile obligatorii | Verificat | Acest raport, manifest, CSV, raportul benchmark și rezultatul pytest | Artefacte livrate; limitările sunt consemnate mai jos |

## Măsurători, comenzi și limite

Benchmarkul a rulat pe Windows, cu Python 3.14.8 și NumPy 2.5.4. Pe 30 de cadre din istoricul ciclic, medianele encode/decode au fost 6,430/6,023 µs pentru dense, 28,253/28,217 µs pentru sparse și 45,627/56,953 µs pentru packed. Dimensiunile totale au fost 46.281, 105.468 și respectiv 11.819 B. Pe `life_sparse`, sparse a folosit doar 843 B în total. Antetul comun al fiecărei stive este inclus o singură dată. Metodologia, interpretarea și rezultatele tuturor celor 30 de comparații sunt disponibile în [ghid](README.md), [tabelul Markdown](BENCHMARK.md) și [CSV](benchmark.csv).

Cele șapte comenzi PowerShell pentru terminalul PyCharm, directorul de lucru și exemplele de output sunt în [instrucțiunile de utilizare și regenerare](README.md#generare-și-regenerare). Comanda de inspecție a produs efectiv `(84, 10, 12) (18, 10, 12) (18, 10, 12)`. Testele P1 și regresia au rulat împreună pe versiunea finală a codului. Comanda pentru datasetul mare este un exemplu de regenerare; artefactul livrat este demonstrația de 20 de traiectorii.

**Decizii și limitări.** Formatul v2 păstrează arhiva integrală v1 pentru istorice, cu un cost suplimentar pe disc pentru array-urile X și y. Loaderul verifică toate fișierele și lucrează în RAM. Un dataset corespunde unei singure definiții și dimensiuni. Coliziunile de configurații inițiale între splituri duc la respingerea explicită a exportului. Convergența naturală la pași ulteriori se păstrează și poate influența evaluarea P2. Bench­markul măsoară octeții datelor serializabile și timpii codecurilor; vârful de memorie al procesului nu a fost măsurat. Crystal Growth nu are o definiție sau un contract în proiect. Nu au fost inventate reguli. README-ul general L6 indică `requirements.txt`, iar numele existent este `requirments.txt`; această problemă preexistentă nu a împiedicat verificarea P1.
