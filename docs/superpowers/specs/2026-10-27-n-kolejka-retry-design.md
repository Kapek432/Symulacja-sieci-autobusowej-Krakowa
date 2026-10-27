# Tor N: równoległa kolejka linii, profil doby city-wide, rejestr błędów i retry - projekt

Data: 2026-10-27. Issues: #22, #23. Kamień: [N](../../milestones/N_siec_krakow.md), sekcje B i C. Zatwierdzone w rozmowie 27.10.

## Cel i dlaczego

Do 20.12 wszystkie aktywne linie mają mieć indywidualną kalibrację (#24). Obecnie 27 linii ma modele lokalne, 133 korzysta z fallbacku grupowego. Kolejka `krakbus.validation.scaleout_run` dopasowuje linie po jednej, a awaria procesu jednej linii zatrzymuje całą kolejkę. Ten projekt przygotowuje narzędzia, bez których domknięcie 100% jest niepraktyczne:

- #22: kilka linii dopasowywanych jednocześnie, z liczbą jobów dobraną do maszyny, oraz zmierzony koszt pełnej doby city-wide.
- #23: awaria lub błąd linii nie gubi diagnozy, a nieudane linie można jawnie ponowić w uproszczonej przestrzeni z warm-startem.

Każdy członek zespołu uruchamia kolejkę na innym laptopie. Ustawienia równoległości są więc konfiguracją maszyny, nie częścią eksperymentu. Maszyną referencyjną benchmarku jest laptop autora (AMD Ryzen AI 9 HX 370, 12 rdzeni / 24 wątki, 30 GiB RAM).

## Cele, poza zakresem, anty-cele

Cele:

- Równoległe joby per linia w istniejącej kolejce; wynik niezależny od liczby jobów.
- Powtarzalny benchmark doby city-wide (SimPy i `sim.fast`) oraz kosztu jednego joba kalibracji, z instrukcją uruchomienia.
- Rejestr błędów z przyczynami, wznowienie po awarii bez utraty diagnozy, jawny retry z uproszczoną przestrzenią i warm-startem, coverage rozróżniający sukces, retry i `low_n`.

Poza zakresem:

- Faktyczny batch pozostałych 133 linii i coverage 100% (#24).
- Warunek brzegowy łańcuchów międzyliniowych i flaga `cross_route` w coverage (osobny punkt backlogu N C).
- Drugi przebieg wspólnego `u` (#26).

Anty-cele (porażka, nawet jeśli kod działa):

- Wynik kalibracji lub opublikowany rejestr zależy od `--route-jobs` albo od kolejności kończenia procesów.
- Retry omija `require_loo_freeze`, nadpisuje zamrożone raporty batch albo dobiera ustawienia na dniach valid.
- Ustawienie maszyny (liczba jobów, pamięć) trafia do tożsamości eksperymentu, przez co `--resume` na innym laptopie odmawia pracy.
- Benchmark na lokalnej migawce wygląda jak wynik publikowalny.

## Ograniczenie danych: lokalna migawka testowa

Migawka treningowa `m3-a-corridor-v2`, rejestr M4 `batch-017` i pilot `pilot179-v1` istnieją tylko na maszynie Kacpra. Lokalnie są przetworzone events i chains z dni calib 05/07/09/12/13.10. Rejestr `configs/calib` przypina `calibration_identity` (SHA `observed.parquet`, `boundary.parquet`, `sim.yaml` i sieci dni calib), a `build_registry` odrzuca modele z innej migawki. To zamierzone zabezpieczenie i nie zmieniamy go.

Decyzja: do pomiarów i sprawdzenia determinizmu budujemy lokalną migawkę pod własnym ID (np. `local-bench-v1`) bieżącym kodem. Ma inne SHA, więc jej wyniki nigdy nie trafiają do rejestru; pliki benchmarku oznaczają ją jawnie jako testową. Do #22 i #23 zgodne SHA nie są potrzebne: profil doby używa tylko GTFS i `sim.yaml`, koszt joba i determinizm porównujemy na tej samej migawce, a logikę retry testujemy na danych syntetycznych. Zgodna migawka jest potrzebna dopiero w #24; zapisujemy to jako otwarte w dzienniku.

## #22: równoległa kolejka linii

### Zasada działania

`scaleout_run` nadal układa partie przez `pending_batches` (korytarz, linie LOO, ranking po jednej linii) i nadal uruchamia każdą partię jako osobny proces `krakbus.calib.batch` w zarchiwizowanym `worker/`. Zmienia się tylko harmonogram:

- Co najwyżej `route_jobs` procesów partii działa jednocześnie. Partie są uruchamiane w kolejności indeksu.
- Każdy job dopasowuje linie wobec stałego rejestru bazowego `worker/configs/calib`, nie wobec rejestru publikowanego w trakcie. Joby są więc od siebie niezależne i już dziś mogą działać równolegle.
- Publikacja jest ściśle uporządkowana: rejestr `registries/batch-NNN` powstaje dla partii k dopiero, gdy partie 0..k-1 są opublikowane. Coverage i warunek stopu (`index >= 2` i coverage >= cel) liczymy w tej samej kolejności co dziś. Dzięki temu zbiór opublikowanych partii i końcowy rejestr są identyczne dla każdej liczby jobów.
- Po osiągnięciu celu kolejka nie startuje nowych partii. Partie już uruchomione kończą się normalnie, ale nie są publikowane; w `outcomes.csv` dostają `published=false`. Ich artefakty zostają na dysku do późniejszego użycia, np. w #24 z celem 1.0.

Logikę harmonogramu wydzielamy do funkcji, która przyjmuje listę partii, `route_jobs` i wywoływalny runner partii. Testy jednostkowe podstawiają runner bez symulacji, z kontrolowaną kolejnością kończenia.

### Liczba jobów

- Nowa sekcja `calibration.queue` w `configs/config.yaml`: `route_jobs: auto`, `memory_per_job_gib` (zachowawczo 2.0 do czasu pomiaru, potem wartość z benchmarku z zapasem), `memory_fraction: 0.7`.
- Flaga `--route-jobs N|auto` w `scaleout_run` nadpisuje config.
- `auto` = max(1, min(liczba CPU dostępnych procesowi // (`batch.workers` + 1), floor(dostępna pamięć * `memory_fraction` / `memory_per_job_gib`))). `+1` liczy proces główny joba obok jego puli replikacji. CPU z `os.sched_getaffinity`, pamięć z `MemAvailable` w `/proc/meminfo`; gdy pamięci nie da się odczytać, ograniczamy tylko po CPU i logujemy ostrzeżenie. Projekt już wymaga POSIX (`fcntl` w `fit.py`).
- Wybraną liczbę jobów i jej uzasadnienie (CPU, pamięć) logujemy na starcie i zapisujemy w `outcomes.csv` jako informację, nie w tożsamości.
- Tożsamość uruchomienia (`open_run`) nadal obejmuje `calibration.batch`; `calibration.queue` celowo jest poza nią. `--resume` z inną liczbą jobów jest dozwolone.

### Logowanie

Każda partia pisze do własnego `batch-NNN.log`, jak dziś. Proces główny loguje tylko start, zakończenie, publikację i coverage. Przy kilku jobach naraz nie mieszamy wyjścia procesów w konsoli.

## #22: profil doby city-wide i koszt joba

Nowy moduł `krakbus.validation.profile` z dwoma poleceniami:

- `city`: pełna doba wszystkich aktywnych linii dla wskazanej daty, osobno dla `simpy` i `fast` (gamma=0), z modelem z rejestru `configs/calib` (linie lokalne plus fallback grupowy, jak w ocenie city). Każdy silnik i każda replikacja w osobnym procesie potomnym, aby zmierzyć szczytową pamięć (`ru_maxrss`) bez wpływu poprzednich przebiegów. Mierzymy budowę sieci, losowanie szumu, czas silnika, czas całkowity, szczytową pamięć, liczbę kursów i zdarzeń; kilka seedów, raport mediany i zakresu.
- `queue`: na wskazanej migawce uruchamia kilka linii przez harmonogram kolejki z prawdziwym runnerem partii, z małym budżetem prób, raz z `route_jobs=1` i raz z większą liczbą jobów, do dwóch katalogów. Porównuje SHA `route.yaml`, `trials.parquet` i `best.yaml`. Przy okazji mierzy czas na próbę i szczytową pamięć joba; ta wartość ustala `memory_per_job_gib` w configu. Nie publikuje rejestru, więc działa na lokalnej migawce testowej.

Wynik obu poleceń trafia jako JSON do `docs/benchmarks/` (np. `city_profile_2026-10-27.json`, `queue_determinism_2026-10-27.json`), w stylu istniejących benchmarków: sprzęt (model CPU, rdzenie, RAM, OS, Python, wersje numpy/pandas/simpy), commit, ID migawki z adnotacją, że jest lokalna i testowa, oraz wyniki. Instrukcja uruchomienia i interpretacja w `docs/model/WALIDACJA.md`, sekcja kolejki.

## #23: rejestr błędów i wznowienie

- `fit_route` w `calib/batch.py` łapie dziś tylko `ValueError`. Rozszerzamy na `Exception` (nie `BaseException`: przerwanie Ctrl+C nadal zatrzymuje proces). Linia dostaje `status=failed` oraz `error_type` i `error`. Pełny traceback zapisujemy w `failures/route-<id>.json` w katalogu partii, poza `route-<id>/`, żeby nie blokować późniejszego `--resume` przez istniejący katalog fitu. Pliki trafiają do źródeł niezmiennego raportu partii.
- W `scaleout_run` niezerowy kod wyjścia procesu partii (awaria, OOM-killer) nie przerywa kolejki. Każda linia tej partii dostaje `status=crashed`, kod wyjścia i ścieżkę logu. Partia nie ma raportu, więc nic z niej nie jest publikowane, a kolejne partie są publikowane dopiero po niej. Bez raportu partii k publikacja zatrzymuje się na k-1, ale niezależne joby dalej się liczą.
- Rejestr błędów: `failures.jsonl` w katalogu uruchomienia, tylko dopisywany. Wpis: linia, partia, status (`failed` lub `crashed`), przyczyna, kod wyjścia, ścieżka logu lub tracebacku, numer podejścia. Wznowienie ani retry nie usuwają starych wpisów.
- `scaleout_run --resume` ponownie uruchamia partie bez raportu (po awarii) z `--resume`, jak dziś. Partie z raportem, także z liniami `failed`, są niezmienne i nie są liczone od nowa.

## #23: retry z uproszczoną przestrzenią i warm-startem

### Wywołanie

`scaleout_run --resume --retry-failed` po zakończonej kolejce wybiera linie, których ostatni status to `failed` (z raportu partii). Linie `crashed` najpierw wznawiamy zwykłym `--resume`; retry nie zastępuje wznowienia. Linie `low_n`, `inactive` i `not_in_snapshot` nie są ponawiane: to brak danych, nie błąd dopasowania, i zostają na fallbacku grupowym. Każde wywołanie tworzy kolejny katalog `retry-NNN/` i rejestr `registries/retry-NNN` na bazie ostatniego opublikowanego rejestru, a `result.json` wskazuje nowy rejestr. Retry wykonuje się tylko na jawne żądanie; nie ma automatycznej pętli ponowień.

W `retry-NNN/` każda linia jest osobną partią tego samego harmonogramu (`--route-jobs` działa tak samo), publikowaną w kolejności pierwotnych partii. Warunek stopu coverage nie dotyczy retry: publikowane są wszystkie udane linie. Wybór warm-startu wykonuje `scaleout_run` (zna opublikowany rejestr i migawkę) i przekazuje go procesowi partii jako plik, który wchodzi do źródeł raportu; `fit_route` dostaje go razem z trybem przestrzeni retry. Rejestrem bazowym fitu pozostaje `worker/configs/calib`, więc hashe warstw globalnej i grupowej są takie same jak w zwykłych partiach.

### Uproszczona przestrzeń

- Wolne: `drift.poza`, `drift.szczyt_rano`, `drift.szczyt_pop`, `eta.scale_s`, `loop.l_min_s` (5 zamiast 8). Ustalone na wartościach warm-startu: `eta.df`, `loop.delta_mean_s`, `loop.delta_sd_s`.
- Lista wolnych parametrów, budżet i seed samplera w nowej sekcji `calibration.retry` (`free_parameters`, `default_trials: 48`, `sampler_seed: 1517`, `min_shared_segments: 3`). Granice wolnych parametrów pochodzą z `calibration.fit.bounds`, z tym samym dolnym progiem `loop.delta_sd_s` co w batchu.
- Implementacja jako wariant `RouteSpace` z listą wolnych parametrów: `values` zwraca tylko wolne, `apply` łączy je z ustalonymi z konfiguracji startowej. `fit_study` nie wymaga zmian poza przekazaniem przefiltrowanych granic.

### Warm-start

- Linia sąsiednia: spośród linii zaakceptowanych w ostatnim opublikowanym rejestrze wybieramy tę, która dzieli z ponawianą linią najwięcej skierowanych odcinków (pary kolejnych przystanków w sieciach dni calib migawki). Remis rozstrzyga mniejszy `route_id`. Wymagamy co najmniej `min_shared_segments`.
- W przeciwnym razie mediana korytarza: mediana każdego parametru lokalnego po liniach `calibration.corridor.routes` z rejestru.
- Wartości warm-startu są baseline'em (trial 0) i wartościami ustalonych parametrów. Nie przenosimy trialów, skal ani ocen innej linii.
- Wybór zależy wyłącznie od rejestru i sieci calib, nie od valid ani od wyników retry.

### Pochodzenie i ograniczenia

- Kontrakt fitu retry ma `parameter_space: route-retry`, listę wolnych parametrów, źródło warm-startu (`neighbour` z linią i liczbą wspólnych odcinków albo `corridor_median` z listą linii), budżet, seed i numer podejścia. Inny kontrakt oznacza osobny eksperyment w `retry-NNN/`; oryginalne raporty partii pozostają nietknięte.
- `fit_route` w retry przechodzi przez `require_loo_freeze` jak w zwykłym batchu.
- `_verified_route` w `validation/scaleout.py` akceptuje `parameter_space` równe `route` lub `route-retry`. Pozostałe kontrole bez zmian.
- `route_origins` w metadanych rejestru zapisuje `attempt` (`batch-NNN` lub `retry-NNN`).

### Coverage

`coverage.csv` rozróżnia statusy: `ok` (fit w zwykłej partii), `ok_retry` (fit z retry), `low_n`, `failed`, `crashed`, `inactive`, `not_in_snapshot`, `group_only` (linia jeszcze nieobsłużona), `no_good_arrivals`. Status `ok`/`ok_retry` wynika z `attempt` w rejestrze, pozostałe z ostatniego wyniku linii w `outcomes.csv`. Udział zdarzeń liczy się nadal tylko z zaakceptowanych modeli.

## Testy

- Harmonogram (fake runner): wynik publikacji i końcowy rejestr identyczne dla 1, 2 i 4 jobów przy odwróconej kolejności kończenia; stop po celu nie publikuje partii uruchomionych za progiem; awaria partii k wstrzymuje publikację na k-1 i nie zatrzymuje pozostałych jobów; `--resume` z inną liczbą jobów jest przyjmowane.
- `auto`: dobór po CPU i pamięci, brak odczytu pamięci, minimum 1.
- `fit_route`: dowolny wyjątek daje `failed` z typem, komunikatem i plikiem tracebacku; `KeyboardInterrupt` nie jest łapany.
- Retry: przestrzeń ma tylko wolne parametry, ustalone zostają z warm-startu; wybór sąsiada, remis i fallback na medianę korytarza; kontrakt zawiera pochodzenie; linia walidacyjna bez freeze jest odrzucana; oryginalny raport partii bez zmian; `_verified_route` przyjmuje `route-retry`.
- Coverage: statusy `ok_retry`, `low_n`, `failed`, `crashed`.
- Na danych: polecenie `profile queue` na lokalnej migawce potwierdza identyczne artefakty dla 1 i N jobów.

## Dokumentacja

- `docs/model/WALIDACJA.md`: `--route-jobs`, `calibration.queue`, `--retry-failed`, statusy coverage, `failures.jsonl`, polecenia profilu i ich interpretacja.
- `docs/milestones/N_siec_krakow.md`: punkty B (profil doby, warm-start) i C (rejestr nieudanych linii + retry).
- `docs/DZIENNIK.md`: wpis z decyzjami; otwarte: zgodna migawka do #24.

## Decyzje pozostawione wykonawcy

- Mechanizm równoległości procesów w harmonogramie (np. `subprocess.Popen` z odpytywaniem lub `concurrent.futures`), byle runner był podstawialny w testach.
- Dokładny format JSON benchmarków, w zgodzie z istniejącymi plikami w `docs/benchmarks/`.
- Data i liczba seedów profilu city, tak aby pomiar zmieścił się w rozsądnym czasie na maszynie referencyjnej.
- Sposób budowy lokalnej migawki testowej (`prepare-calibration` plus `scaleout_snapshot`); jeśli `scaleout_snapshot` nie przyjmie lokalnego źródła, opisać przyczynę i ograniczyć polecenie `profile queue` do linii obecnych w migawce.
