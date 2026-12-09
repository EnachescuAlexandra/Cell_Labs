# P4 — measured compression results

- `benchmark.csv`: 70 codec × scenario rows from the exact P1 fixture corpus, 2 repeats for timing medians.
- Rerun from `backend/` with `python -m app.compression benchmark --output experiments/compression/benchmark_local.csv --repeats 2`.
- All methods decode losslessly; byte sizes include full `.clp4` container and metadata. Timestamps/CPU data are local and variable.
- No compressed file is needed by the simulation engine. `.clp4` exports are a separate portable P4 artifact and do not overwrite saved runs.

## Provenienta celor 30 de frame-uri

Pentru fiecare dintre cele cinci cazuri P1 mari (`life_sparse`, `life_balanced`,
`brain`, `fire`, `cyclic`), fixture-ul contine **6 traiectorii independente**,
fiecare cu **5 frame-uri**: starea initiala G0 si 4 tranzitii simulate.
`benchmark_cases()` concateneaza aceste traiectorii prin aplatizarea axelor
`(trajectory, time)` in `time`, rezultand **30 de frame-uri pentru compresie**.
Nu sunt 30 de generatii consecutive ale unei singure simulari. Limitele
dintre traiectorii nu sunt tranzitii reale ale aceluiasi automat; codec-urile
comprima doar un sir de frame-uri, fara a presupune continuitate temporala.
Cele cinci cazuri mici de referinta au cate 5 frame-uri dintr-o singura traiectorie.

## Integritatea arhivelor CLP4

Versiunea **v2** calculeaza SHA-256 din **metadatele canonice** (inclusiv ordinea
starilor, dimensiunile grilei, numarul de frame-uri, tipul numeric, codecul si
parametrii) si din **istoricul numeric decomprimat**. Schimbarea oricaruia
dintre aceste campuri invalideaza verificarea la import. Fișierele `.clp4`
vechi, v1, aveau checksum numai pe valori si trebuie reexportate in v2;
nu sunt acceptate drept "metadata verified".
