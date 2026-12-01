# Ocena i aktualizacja modeli

Wyniki i ograniczenia: [WYNIKI_WALIDACJI_KORYTARZA.md](../results/WYNIKI_WALIDACJI_KORYTARZA.md). Protokół eksperymentu jest w sekcji `validation` konfiguracji. Parametry i progi ustalamy przed oceną; zmiana po obejrzeniu valid wymaga osobnego eksperymentu.

## Uruchomienie

```bash
uv sync --group dev --group visualization
uv run validate-model \
  --snapshot data/processed/calib/m3-a-corridor-v2 \
  --registry configs/calib \
  --config configs/config.yaml \
  --output data/processed/validation/moj-nowy-run --stage all
```

`all` wykonuje audit, predykcje, porównanie i eksport HTML/PNG/CSV/parquet. Etapy `audit`, `predict`, `compare` i `blocks` można wywołać oddzielnie. `blocks` wymaga protokołu wszystkich aktywnych linii i wariantów `m3`/`no_cross_route_blocks`. Eksport ukończonego runu:

```bash
uv run validate-model --snapshot data/processed/calib/m3-a-corridor-v2 \
  --registry configs/calib --output data/processed/validation/moj-nowy-run \
  --stage report
```

Raport otwieramy z `reports/final/index.html`. Mapy zawierają dane lokalnie, ale bibliotekę JavaScript pobierają przez internet. Każda mapa przedstawia osobny dzień i okno; nie wymaga tokenu mapowego. Kolory oznaczają różnicę średnich przyrostów sim − obs w sekundach, na tych samych odcinkach. Marey pokazuje pierwszy dzień i pierwszy seed każdej kohorty, wybrane bez szukania najlepiej wyglądającej realizacji.

Wznowienie obliczeń wymaga `--resume` i identycznego kodu, konfiguracji, modeli i danych. Partycje ukończone i zgodne z SHA są pomijane. Zmiana wejść wymaga nowego katalogu. Sam eksport raportu korzysta z zachowanych wyników, bez ponownego dopasowania lub uruchamiania symulacji.

## Gdy przyjdą nowe dane

Najpierw wykonujemy zwykłe przyrostowe przetwarzanie `uv run build-events`. Tylko dni kompletne mogą wejść do oceny. Stan podziału można obejrzeć bez zmian:

```bash
uv run prepare-calibration --refresh --dry-run
```

Do oceny aktualnego modelu tworzymy migawkę potomną, kopiując trening M3 bez ponownego liczenia jego wsparcia:

```bash
uv run python -m krakbus.validation.refresh \
  --snapshot data/processed/calib/m3-a-corridor-v2 \
  --output data/processed/validation/nowe-wejscia-v1
uv run validate-model \
  --snapshot data/processed/validation/nowe-wejscia-v1 \
  --registry configs/calib \
  --config data/processed/validation/nowe-wejscia-v1/evaluation-protocol.yaml \
  --output data/processed/validation/nowa-ocena-v1 --stage all
```

Oryginalny valid pozostaje osobno. Nowe dni robocze późniejsze od zamrożonego okresu trafiają do `out_of_time`; weekendy i dni specjalne do osobnych kohort. Provisional/gap nie są oceniane. Dzień specjalny musi dodatkowo spełniać zwykłe progi kompletności. Pusta kohorta ma status `unavailable`. SHA danych treningowych musi nadal odpowiadać globalnemu modelowi M3. Odświeżenie **nie kalibruje modelu**.

Ponowna kalibracja jest osobną decyzją i eksperymentem: nowe dni treningowe wybieramy jawnie przez istniejące `prepare-calibration --extend-calib ...`, zachowując chronione dni valid. Powstają nowa migawka, nowe modele i nowa ocena; nie podmieniamy historycznych wyników. Dni już ocenione nie mogą służyć do wyboru parametrów tego samego raportowanego eksperymentu.

## Kalibracja kolejnych linii

```bash
uv run python -m krakbus.validation.scaleout_snapshot \
  --source data/processed/calib/m3-a-corridor-v2 \
  --output data/processed/validation/moje-wsparcie
uv run python -m krakbus.validation.scaleout_run \
  --snapshot data/processed/validation/moje-wsparcie \
  --output data/processed/validation/moj-scaleout
# Po przerwaniu: ta sama komenda z --resume.
```

Kolejka zachowuje kopię kodu i konfiguracji w `worker/`, budżet prób, ranking wyłącznie calib, checkpointy, logi i `outcomes.csv`. Najpierw uzupełnia korytarz, potem linie LOO po sprawdzeniu freeze, następnie ranking do celu coverage. Nie zmieniamy `worker/` w trakcie joba. Aby przyjąć inny budżet lub kod, tworzymy nowy eksperyment. `result.json` wskazuje końcowy rejestr artefaktu.

Nowy rejestr przekazujemy jawnie w `--registry`; aktywne `configs/calib/` nie jest nadpisywane. Ocena lokalnie dopasowanych linii ma `model_mode=post_route_fit`. Oryginalną ocenę przestrzenną nadal wykonujemy na zamrożonych prognozach M3 z `model_mode=spatial_loo` i oryginalnymi seedami z manifestu.

### Równoległe partie

```bash
uv run python -m krakbus.validation.scaleout_run \
  --snapshot data/processed/validation/moje-wsparcie \
  --output data/processed/validation/moj-scaleout --route-jobs auto
```

Kolejka uruchamia kilka partii naraz, każdą jako osobny proces `krakbus.calib.batch` z własną pulą `calibration.batch.workers` replikacji. Liczbę partii ustala `--route-jobs N|auto`, a bez flagi `calibration.queue.route_jobs` z `configs/config.yaml`. `auto` bierze mniejszą z dwóch wartości: liczba dostępnych CPU podzielona przez `batch.workers + 1` oraz `floor(MemAvailable * memory_fraction / memory_per_job_gib)`, co najmniej 1. Wybraną liczbę i uzasadnienie zapisuje log oraz kolumna `route_jobs` w `outcomes.csv`. Ustawienie dotyczy maszyny, a nie eksperymentu: `calibration.queue` nie wchodzi do tożsamości uruchomienia, więc `--resume` na innym laptopie może użyć innej liczby partii.

Wynik nie zależy od liczby partii. Każda linia jest dopasowywana wobec tego samego rejestru bazowego `worker/configs/calib`, a rejestry `registries/batch-NNN` powstają ściśle w kolejności partii, niezależnie od tego, która skończy się pierwsza. Warunek celu coverage jest sprawdzany w tej samej kolejności. Partie uruchomione przed osiągnięciem celu kończą się, ale nie są publikowane (`published=false` w `outcomes.csv`); ich artefakty zostają na dysku.

### Awarie, wznowienie i retry

Błąd dopasowania linii (dowolny wyjątek) daje status `failed` z `error_type`, `error` i tracebackiem w `batch-NNN/failures/route-<id>.json`. Awaria procesu partii, np. zabicie przez brak pamięci, nie zatrzymuje kolejki: linie partii dostają `crashed` z kodem wyjścia i ścieżką logu, a publikacja kolejnych partii czeka na tę partię. Oba przypadki trafiają do `failures.jsonl`, który jest tylko dopisywany. Po awarii `result.json` ma `complete: false` i numer partii w `blocked_batch`, a komenda kończy się kodem 1. Ta sama komenda z `--resume` ponownie uruchamia partie bez raportu, a stare wpisy diagnozy zostają. Statusy w `coverage.csv` i wybór linii do retry biorą pod uwagę tylko wyniki opublikowanych partii (oraz awarie), bo wynik partii uruchomionej za celem lub za awarią zależy od liczby jobów.

Awaria dodatkowej partii uruchomionej przed osiągnięciem celu i pozostającej poza opublikowanym prefiksem trafia do diagnozy, ale nie zmienia `complete: true` ani kodu wyjścia ukończonej kolejki. Wynik pozostaje zgodny dla jednego i wielu procesów.

```bash
uv run python -m krakbus.validation.scaleout_run \
  --snapshot data/processed/validation/moje-wsparcie \
  --output data/processed/validation/moj-scaleout --resume --retry-failed
```

Retry wybiera linie, których ostatni status to `failed`; `crashed` najpierw wznawiamy zwykłym `--resume`, a `low_n`, `inactive` i `not_in_snapshot` zostają na fallbacku grupowym. Retry wymaga ukończonej kolejki (`complete: true`). Każde wywołanie tworzy `retry-NNN/` z osobnym katalogiem na linię (`batch-<pierwotna partia>-<linia>`) i rejestr `registries/retry-NNN`; retry z awarią procesu kończymy tą samą komendą. Po wykonanym retry zwykłe `--resume` jest odrzucane, bo przebudowałoby wynik bez retry. Wolne są tylko `calibration.retry.free_parameters` (dryf trzech pór, `eta.scale_s`, `loop.l_min_s`), pozostałe parametry są ustalone na warm-starcie. Warm-start to parametry zaakceptowanej linii o największej liczbie wspólnych skierowanych odcinków w sieciach calib (co najmniej `min_shared_segments`, remis: mniejszy `route_id`), a bez takiej linii mediana linii `calibration.corridor.routes`. Linia bez żadnego źródła dostaje `failed` z przyczyną. Pochodzenie warm-startu, wolne parametry, budżet i seed są w kontrakcie fitu (`parameter_space: route-retry`); retry przechodzi przez kontrolę freeze leave-line-out i nie zmienia wcześniejszych raportów partii.

Przed startem procesów retry zapisuje `complete: false` i `retry_attempt` w `result.json`. Awaria procesu daje kod wyjścia 1; ta sama komenda z `--resume --retry-failed` wznawia wskazane podejście mimo niekompletnego wyniku. Gotowe raporty są używane ponownie, a częściowe sukcesy nie zmieniają bazowego rejestru ani wyboru warm-startów. Zwykłe `--resume` jest odrzucane już po rozpoczęciu retry.

Publikacja retry najpierw utrwala kompletny zestaw `outcomes.csv`, `coverage.csv` i `result.json` w niezmiennej migawce `retry-NNN/publication/`. Pliki główne są podmieniane atomowo, JSON jako ostatni znacznik ukończenia. Po przerwaniu zapisu wznowienie odtwarza checkpoint przed wyborem linii do następnego retry, bez ponownej kalibracji. Samo istnienie `registries/retry-NNN` nie oznacza ukończonej publikacji. Wznowienie naprawia również starszy stan, w którym CSV już zawiera wyniki retry, ale JSON nadal wskazuje bazowy rejestr.

`coverage.csv` rozróżnia: `ok` (fit w zwykłej partii), `ok_retry`, `low_n`, `failed`, `crashed`, `inactive`, `not_in_snapshot`, `group_only` (linia bez modelu lokalnego, także dopasowana po osiągnięciu celu) i `no_good_arrivals`. Udział zdarzeń liczy wyłącznie modele z rejestru.

### Pomiar maszyny

```bash
uv run python -m krakbus.validation.profile city --date 2026-10-07 \
  --engines fast simpy --seeds 1 2 3 --out docs/benchmarks/city_profile_<data>.json
uv run python -m krakbus.validation.profile queue \
  --snapshot data/processed/validation/moje-wsparcie --routes 132 192 102 \
  --trials 6 --route-jobs 3 --work data/processed/validation/moj-pomiar-kolejki \
  --out docs/benchmarks/queue_determinism_<data>.json
```

`city` mierzy pełną dobę wszystkich linii z modelem z rejestru (lokalne linie i fallback grupowy), każdy silnik i seed w osobnym procesie: czas budowy sieci, czas silnika, czas całkowity i szczytową pamięć procesu. `queue` dopasowuje te same linie dwa razy, z jednym i z N jobami, porównuje bajtowo `route.yaml`, `best.yaml` i `trials.parquet` oraz mierzy szczytowy przyrost zajętej pamięci systemu przy jednym jobie. Wynik `queue` nie trafia do rejestru; linie wybieramy spoza korytarza i walidacji. Pomiar pamięci jest przybliżony, bo obejmuje inne programy działające w tym czasie.

Maszyna referencyjna (AMD Ryzen AI 9 HX 370, 24 wątki, 30 GiB RAM), 27.10.2026: doba 2026-10-07 to 154 linie i 10279 kursów; silnik `fast` 0,31 s, SimPy 0,61 s, budowa sieci z GTFS 14,3 s, szczyt 2,3 GiB (głównie wczytanie rozkładu). Trzy linie po 6 prób: 31,0 s przy jednym jobie, 15,0 s przy trzech, artefakty identyczne (9 z 9 plików), około 1,7 s na próbę łącznie z wczytaniem migawki i 2,23 GiB na job. Stąd `memory_per_job_gib: 2.8` (pomiar razy 1,25). Inny laptop powinien powtórzyć `queue` przed długim przebiegiem i w razie potrzeby nadpisać ustawienia flagą `--route-jobs`.

### Migawka zgodna z rejestrem bez kopii M3

Rejestr `configs/calib` przyjmuje modele linii tylko z migawki o tożsamości `calibration_identity` z `global.yaml`. Lokalnie odtworzona migawka z bieżącym `configs/sim.yaml` ma inny skrót `sim.yaml`, bo plik zmienił się 23.10 (wariant chronologiczny). Z wersją `sim.yaml` sprzed tej zmiany tożsamość jest zgodna; sprawdzone 27.10.2026 na danych z loggera:

```bash
git show 2121c09^:configs/sim.yaml > /tmp/sim-m3.yaml
uv run prepare-calibration --freeze --snapshot local-m3-v1 --sim-config /tmp/sim-m3.yaml
uv run python -m krakbus.validation.scaleout_snapshot \
  --source data/processed/calib/local-m3-v1 \
  --output data/processed/validation/local-m3-v1-scaleout
```

## Interpretacja

- RMSE dotyczy średniej prognozy po replikacjach, liczonej na dobrych przyjazdach.
- `sigma_e_s` oznacza odchylenie błędu odstępu między kolejnymi kursami, nie odchylenie opóźnienia pojedynczego autobusu.
- Bootstrap losuje całe sparowane dni. Trzy dni valid i dwa weekendowe dają przedziały opisowe; zwiększenie liczby seedów nie zwiększa liczby dni.
- Wariant A szacuje efekt ocenianego dnia z jego obserwacji, więc pozostaje osobną diagnostyką warunkową. Raport odmawia eksportu, jeśli zamówiona diagnostyka nie została ukończona.
- Pary pętli wymagają rzeczywistej zgodności pojazdu w obserwacjach. Symulacje porównujemy na tych samych kluczach, także po rozcięciu bloków w ablacji.
- Brak kontroli, mała liczebność, nieaktywna linia lub nieokreślona korelacja to jawny status. Nie zastępujemy ich zerem.
- Coverage oznacza udział dobrych przyjazdów calib na liniach z ukończonym indywidualnym fitem. Nie oznacza trafności modelu.
