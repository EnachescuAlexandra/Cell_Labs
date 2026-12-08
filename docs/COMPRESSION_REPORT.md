# CellLab — P4: reprezentarea și compresia istoricului

## Scop și limitări

Implementarea P4 adaugă un **modul independent de compresie fără pierderi** peste datele numerice furnizate de P1. Nu modifică motorul determinist, encoderul dense/sparse/packed al P1, modelul NN, analiza Q1–Q5, API-ul original, frontendul React sau formatele vechi de salvare. Noul format `.clp4` are propriul import/export și propria pagină de demonstrație la `localhost:8001`.

Datele de intrare sunt matrici numerice cu axele `(time, row, column)` și ID-uri conforme cu ordinea `automaton.states` din P1. Ordinea liniară este **row-major**, index = `row × width + col`. Metadatele conțin `shape`, `frames`, `states`, `dtype`, `codec`, versiune și checksum SHA-256 al istoricului original. La import sunt verificate integritatea datelor și limitele de dimensiune.

## Cele 13 observații ale profesorului și unde se regăsesc

| Nr. | Observație | Realizare concretă |
|---|---|---|
| 1 | Optimizarea reprezentării unei stări | P1 `StateMap`, numeric `uint8/16/32`; P4 operează pe ID-uri, nu pe stringuri |
| 2 | Sparse matrix | P1 `encode_sparse/decode_sparse` reutilizate în benchmarkul P4, fără dublarea codului |
| 3 | Huffman conversion | `huffman`: frecvențele simbolurilor, coduri canonice, lungimi în antet |
| 4 | Compress the matrix, count continuous sequences | `rle`: secvențe consecutive (valoare, lungime) |
| 5 | Like a language model | `lz77`: grila este o secvență de simboluri; se găsesc tipare recurente, **nu** este antrenat un LLM |
| 6 | Assign a value to that sequence | Tokenuri `literal` sau `(distance,length)` cu varint |
| 7 | Rewriting the sequence | Decodorul LZ77 reconstruiește inclusiv potrivirile suprapuse |
| 8 | When does the value change | `delta`: compară fiecare nouă generație cu cea precedentă |
| 9 | Document only the changes | `delta`: stochează indicii modificați și noile valori, plus keyframe-uri |
| 10 | References previous occurrences | `delta_ref`: identifică o generație apărută anterior și o reutilizează |
| 11 | How many steps back | `delta_ref`: înregistrează `steps_back = current - previous` |
| 12 | Look up conversion methods | `raw`, RLE, canonical Huffman, LZ77, delta, delta+ref, DEFLATE, plus P1 dense/sparse/packed |
| 13 | Better representation than a matrix | P1 sparse/packed, P4 comprimarea unui istoric întreg; evaluare comparativă |

## Metode și algoritmi

### RLE

Se aplatizează istoria `(T,H,W)` în ordine C. Pentru fiecare secvență consecutivă de stări identice se emit un `run_length` și un `state_id`, codificate ca varint. Decodorul repetă starea exact de `run_length` ori. RLE este performant pentru grile uniforme sau regiuni consecutive mari, dar poate crește dimensiunea pentru date alternante.

### Huffman canonic

Se numără frecvența fiecărei stări în toate generațiile. Din arborele Huffman se extrag lungimile codurilor, apoi se generează determinist coduri canonice, ordonate după `(lungime, ID)`. Antetul salvează lungimile și numărul biților utili. Fluxul comprimă simbolurile bit cu bit; la recuperare sunt verificate lungimea și biții de padding. Este avantajos când distribuția stărilor este dezechilibrată.

### LZ77 / dictionary references

Grila aplatizată este tratată ca o secvență de simboluri. Pentru potriviri de minimum 4 simboluri, se emit `(distance, length)`, iar pentru restul simbolurilor se emit literali. Căutarea este restrânsă la o fereastră de maximum 4096 simboluri și potriviri de maximum 255, cu un index de trigrame și limita de candidați. Decodorul copiază din output, acceptând secvențe suprapuse. Aceasta reprezintă ideea de „modelare de limbaj” prin repetiții, **nu** un model lingvistic neuronal.

### Delta Encoding + keyframe

G0 se salvează integral. Pentru fiecare altă generație, se calculează pozițiile unde ID-urile diferă față de cadrul precedent. Se salvează `changes_count` și, pentru fiecare schimbare, diferența dintre indicii succesivi și noul ID. Dacă lista schimbărilor ar fi mai mare decât cadrul complet, se salvează cadrul complet. Se introduce oricum un keyframe la intervalul configurat (implicit 20). Keyframe-urile ar permite în viitor și acces mai rapid la generații intermediare; decodorul actual reconstruiește istoricul complet secvențial.

### Delta + Historical References

În plus față de delta, se reține hashul fiecărei generații. Dacă noua generație a apărut deja, se salvează un token de referință cu `steps_back`; verificarea efectivă compară și conținutul grilei. Exemplu pentru blinker: G2 = G0, deci G2 poate fi reprezentată prin „2 pași înapoi”. La decodificare se copiază cadrul indicat.

### DEFLATE (metodă de referință)

Se folosește `zlib.compress(level=9)` din biblioteca standard Python. DEFLATE combină LZ77 cu codificarea Huffman. Acesta este un baseline de compresie generală, separat de implementările proprii P4.

## Reprezentarea portabilă

```
4 bytes   magic = CLP4
1 byte    format version = 1
4 bytes   header length (big-endian)
N bytes   JSON UTF-8 header
M bytes   payload binar, specific codecului
```

SHA-256 este calculat pentru datele originale ale grilelor, în tipul numeric P1. Înregistrările comprimate conțin nume și ordine de stări, forma grilei și numărul generațiilor. Citirea respinge metadate incompatibile, streamuri trunchiate, poziții invalide, referințe incorecte, coduri imposibile și nepotrivirea checksumului. Importul este limitat intenționat la 2 milioane de valori și 8 MB de fișier în dashboard.

## Metodologia benchmarkului

Corpul de teste folosește direct `experiments.dataset_generation.fixtures.benchmark_cases()`, **fără regenerarea** sau rescrierea fișierelor P1: cinci familii de dataseturi și cinci istorice deterministe (`blinker`, `block`, `uniform_zero`, `uniform_full`, `life_high`). Fiecare codec comprimă și decomprimă aceleași cadre; reconstrucția este comparată bit cu bit. Pentru fiecare rezultat se înregistrează:

- lungimea întregii arhive `.clp4` (antet + container + payload), nu numai `payload.nbytes`;
- procentul de economie relativ la un `.clp4` raw pentru același istoric;
- mediana timpului de compresie și decompresie din două execuții, în milisecunde;
- verificarea `decode(encode(frames)) == frames`.

**Atentie:** P1 raportează separat dimensiuni `header JSON + buffer numeric`, nu arhive `.clp4`. Este un contract diferit și nu trebuie amestecat cu ierarhia codecurilor P4. Timpii variază cu hardware-ul și încărcarea sistemului.

### Rezultate obținute pe mediul de testare

| Scenariu | Raw `.clp4` (B) | Cel mai mic `.clp4` (B) | Codec | Economie |
|---|---:|---:|---|---:|
| `life_sparse` | 46.352 | 627 | deflate | 98,65% |
| `life_balanced` | 46.352 | 6.083 | huffman | 86,88% |
| `brain` | 46.361 | 7.965 | huffman | 82,82% |
| `fire` | 46.358 | 4.746 | deflate | 89,76% |
| `cyclic` | 46.366 | 11.869 | huffman | 74,40% |
| `blinker` | 394 | 295 | deflate | 25,13% |
| `block` | 394 | 288 | lz77 | 26,90% |
| `uniform_zero` | 725 | 273 | rle | 62,34% |
| `uniform_full` | 725 | 287 | rle | 60,41% |
| `life_high` | 725 | 307 | rle | 57,66% |

Tabelul reflectă fișierul `backend/experiments/compression/benchmark.csv` al acestei execuții; nu sunt valori garantate pentru orice set de date. **Rezultat important:** codecurile au comportament diferit în funcție de densitate și repetitivitate; alegerea metodei trebuie să țină seama de tipul de automat.

## Testare și verificarea independenței

Testele nou introduse sunt exclusiv în `backend/tests/test_p4_compression.py`: **94 de teste trecute** pentru toate codecurile, toate fixture-urile P1, multistate uint16 (257 stări), grile minime, istorice repetate, import/export HTTP, JSON, corupere și verificarea SHA-256.

Suita backend **excluzând testele `ml_api` care depind de checkpointul NN neîmpachetat**: 352 teste trecute. S-a comparat checksumul SHA-256 al tuturor celor **274 fișiere originale** din arhiva de intrare: **0 modificate și 0 lipsă**. Fișierele P4 sunt adăugate numai în căi noi.

## Demonstrație în PyCharm

```powershell
cd backend
python -m uvicorn app.compression.web:app --host 127.0.0.1 --port 8001 --reload
```

Deschide `http://127.0.0.1:8001/`. Selectează un dataset P1, apasă Run comparison, descarcă un `.clp4`, apoi încarcă acel fișier pentru a demonstra reconstrucția identică și SHA-256. Poți încărca și un JSON cu un automat existent; aplicația îl validează și rulează prin motorul original fără să îl modifice.

Comenzile CLI și instrucțiunile de integrare se află în `P4_START_HERE.md`.
