# Tor N — Scale-out: sieć całego Krakowa

**Równolegle:** M2 → M6  
**Cel produktu:** do **20.12.2026** wszystkie aktywne linie autobusowe w DES z **kalibracją per linia** (gęsta, nie tylko parametry zbiorcze).  
**Zakresu nie ucinamy** — przy poślizgu zwiększamy gęstość / równoległość jobów (patrz `PLAN_REALIZACJI.md`).

## Definicja „per linia”

Dla każdego `route_id` z ruchu w dniach kalibracyjnych:

- osobny zestaw parametrów route-level (co najmniej: skale dryfu / η, ewentualnie ℓ_min lub korekta pętli, wagi okresu dnia),
- nad warstwą grupową (`configs/calib/groups.yaml`, „parametry zbiorcze” z TEMAT) i globalną (`u`, `e_d`, γ z `global.yaml`, skalibrowane wspólnie na korytarzu w M3),
- artefakt: `configs/calib/routes/{route_id}.yaml` (lub jeden parquet parametrów),
- wiersz w coverage: `route_id`, n zdarzeń, udział łańcuchów `cross_route`, status calib (ok / low_n / failed / inactive), flaga `lol_frozen` dla linii walidacyjnych, metryki S.

Linie z `n` poniżej progu: nadal mają rekord; część parametrów z grupy (np. podobna częstotliwość / korytarz), reszta dociągnięta — **nie pomijamy linii w symulacji city**.

## Kolejność batchy (sugerowana)

1. [x] Pilot **179** (oba kierunki) — zweryfikowany indywidualny fit 64 prób.
2. [x] Korytarz: **169, 174, 173, 144, 124 i 608** — batch M4 ukończony.
3. [x] Walidacyjne: **194, 494, 139, 138, 123 i 704** — ukończone po freeze M3 F.
4. [x] Pozostałe linie spełniające próg, malejąco po liczbie zdarzeń w dniach roboczych
5. [x] Jawny status **100%** aktywnych `route_id` z GTFS dnia, w tym przyczyny zastosowania parametrów grupowych

Decyzja M3 F (18.10.2026): zachowujemy linię 704 jako odłożony przypadek porównawczy i przesuwamy ją do batcha 3. Wszystkie sześć linii ma zamrożone prognozy oraz flagę `lol_frozen` w `configs/calib/loo_freeze.yaml`. Publiczne polecenia odmawiają kalibracji bez zgodnego zamrożenia. Testowe uruchomienie dla linii 179 jest ukończone; następny etap toru N to pełny batch korytarza.

Stan M4 (20.10.2026): `m4-scaleout-v2` ukończył korytarz, batch 3 i ranking do 27 indywidualnych modeli, pokrywających 50,36% dobrych przyjazdów calib. Rejestr: `data/processed/validation/m4-scaleout-v2/registries/batch-017`; `coverage.csv`, `outcomes.csv` i `result.json` zachowują wynik. Global/groups i oryginalne LOO pozostają bez zmian. Pełna doba smoke obejmuje 27 lokalnych i 133 grupowe modele; 100% kalibracji nadal należy do M6.

Stan 27.10.2026 (#22, #23): kolejka `scaleout_run` uruchamia partie równolegle (`--route-jobs N|auto`) z wynikiem niezależnym od liczby jobów, zapisuje awarie w `failures.jsonl` i ponawia nieudane linie przez `--resume --retry-failed` w uproszczonej przestrzeni z warm-startem. Pomiary maszyny referencyjnej: `docs/benchmarks/city_profile_2026-10-27.json`, `docs/benchmarks/queue_determinism_2026-10-27.json`; instrukcja w `docs/model/WALIDACJA.md`. Migawkę zgodną z rejestrem można odtworzyć lokalnie (tamże). Faktyczny batch pozostałych linii należy do #24.

Pierwsza partia M6 (07.11.2026, #24): ukończono dopasowania linii 195, 513 i 301. Rejestr kandydujący ma 30 modeli indywidualnych i pokrywa 54,11% dobrych przyjazdów treningowych. Wśród aktywnych linii z 06.11 kolejne 116 spełnia próg kalibracji. Do końcowej oceny odłożono 28-30.10 i 03-04.11. Szczegóły w [dzienniku](../DZIENNIK.md#2026-11-07---pierwsza-partia-kalibracji-całej-sieci-m6-24).

Wynik M6 (07.11.2026, #24 i #25): następne 39 partii zakończyło 116 dopasowań. Dzień 06.11 ma 146 linii z własnym modelem, 10 poniżej progu i 2 bez dobrych przyjazdów treningowych. Indywidualne modele obejmują 99,71% dobrych przyjazdów treningowych. Ocena na odłożonych dniach wskazuje większy błąd przyjazdów, więc rozszerzony rejestr pozostaje kandydatem. Szczegóły w [dzienniku](../DZIENNIK.md#2026-11-07---kalibracja-i-walidacja-całej-sieci-autobusowej-m6-24-i-25).

## Backlog

### A. Infrastruktura (start ‖ M2)

- [x] Loader: graf + łańcuchy pełnej sieci GTFS
- [x] Config: lista linii, progi zdarzeń, ścieżki i budżet
- [x] Coverage report: CSV z n_good/status/source/share i udziałem zdarzeń
- [x] Polecenia `calibrate-batch --routes ...` i kolejka `python -m krakbus.validation.scaleout_run` (patrz WALIDACJA.md)

### B. Compute i wydajność (‖ M3–M4)

- [x] Profil doby city-wide (cel orientacyjny: jedna replika w czasie akceptowalnym na CI/laptopie lub oznaczona maszyna), osobno SimPy i szybka ścieżka `sim.fast`
- [x] Joby kalibracyjne przy γ=0 na `sim.fast`; dodatnie interakcje na SimPy
- [x] Cache GTFS/grafu w migawce, logi i zamrożony kod workerów
- [x] Kolejka linii z trzema równoległymi procesami replikacji wewnątrz fitu
- [x] Warm-start: init parametrów z linii sąsiedniej / mediany korytarza
- [x] Checkpointowanie trialów Optuna i wznowienie zgodnej kolejki
- [x] Regresje PR #69: awaria partii za celem nie zmienia sukcesu kolejki dla 1/2/4 jobów; test pamięci działa także bez `/proc`

### C. Kalibracja gęsta (‖ M3–M6)

- [x] Wspólna funkcja S działająca na filtrze `route_id`
- [x] Job per linia: Optuna z zamrożonym global `u`/`e_d`/`γ`
- [ ] Warunek brzegowy łańcuchów międzyliniowych w jobie (M3 D); linie z wysokim udziałem `cross_route` oznaczone w coverage
- [x] Blokada: linia walidacyjna bez zgodnego `lol_frozen` nie wchodzi do kolejki
- [ ] Drugi przebieg (opcjonalnie, wysoka wartość): lekki refit wspólnych `u` przy zamrożonych route-level
- [x] Rejestr nieudanych linii + retry z uproszczoną przestrzenią parametrów
- [x] Regresje PR #69: niezerowy kod po awarii retry, wznowienie tego samego podejścia i odtwarzanie przerwanej publikacji CSV/JSON z checkpointu
- [ ] Test: po skalibrowaniu batcha korytarza korelacja między liniami na wspólnych odcinkach nie znika

### D. Symulacja city-wide (‖ M4–M6)

- [x] Pełna doba city z rozszerzonym rejestrem, zdarzenia i diagnostyka zapisane
- [ ] Sanity: liczba kursów / pojazdów w sim vs rząd wielkości z observed
- [x] Eksport zdarzeń przystankowych i replay z próbkami do 90 s oraz uproszczoną geometrią. Replay demonstracyjny używa wariantu chronologicznego.

### E. Jakość coverage (przed Done M6)

- [ ] Dashboard/tabela: wszystkie route_id, status, med_|delay| obs vs sim, d(S)
- [ ] Lista linii `low_n` z opisem reguły poolingu
- [ ] Ablacja sieciowa (opcjonalnie skrócona): wyłączenie łańcuchów / u na próbce linii

## Definition of Done (tor N / wkład w M6)

- Coverage kalibracji per linia = **100%** aktywnych linii dnia (z jawnymi wyjątkami tylko jeśli linia nie jeździ w danych — wtedy „inactive”, nie „skipped silently”).
- `scope=city` kończy dobę i zapisuje events.
- Coverage report zapisany w `data/processed/calib/coverage_*.csv` (lub md).

## Pułapki

- Kalibrować „całość naraz” jednym wektorem 10⁴ parametrów = nie do debugowania; **batch per route**.
- Nie blokować Unity na 100% coverage — eksport z korytarza/city sample idzie wcześniej.
- Nie mylić „linia w grafie” z „linia skalibrowana” — coverage musi rozróżniać.
- Metryki linii po jej kalibracji per linia to dopasowanie, nie walidacja — walidacją przestrzenną jest leave-line-out z M3 F.
- Job jednej linii z zerowym opóźnieniem na wejściu łańcucha z innej linii zaniża przenoszenie.
