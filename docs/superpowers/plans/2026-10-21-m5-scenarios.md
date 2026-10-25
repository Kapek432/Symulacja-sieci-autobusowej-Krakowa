# M5 — plan implementacji runnera, metryk i S1

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Zrealizować #27, #28 i #29 przez odtwarzalny eksperyment S1 z co najmniej 30 sparowanymi replikacjami i możliwością ponowienia dla nowej wersji danych lub modelu.

**Architecture:** Pakiet `krakbus.scenarios` koordynuje istniejące modele, sieci, bank calib, silniki i artefakty M4. Protokół eksperymentu jest oddzielny od protokołu walidacji predykcji. Symulacje i raportowanie są osobnymi etapami, aby zmiana wykresu nie wymagała ponownej symulacji.

**Tech Stack:** Istniejące Python >=3.14, pandas, NumPy, PyYAML, parquet, matplotlib, pytest i Ruff; bez nowych zależności.

**Spec:** [2026-10-21-m5-scenarios-design.md](../specs/2026-10-21-m5-scenarios-design.md), zatwierdzona 2026-10-21.

## Global Constraints

- Pełny eksperyment wymaga co najmniej 30 replikacji. Krótszy smoke jest jawnie oznaczony, służy sprawdzeniu pipeline i nie spełnia kryterium ukończenia issue.
- Poprzednik spoza zakresu korzysta z banku empirycznego calib. Obserwacje badanego dnia nie trafiają do symulacji scenariusza.
- Zmiana wejść tworzy nowy eksperyment. Stare i nowe efekty pozostają osobno; nie porównujemy baseline starego modelu ze scenariuszem nowego.
- S1 jest eksperymentem wrażliwości efektywnego zapasu, bez przebudowy GTFS; nie oznacza wykonalnego nowego rozkładu.
- `sigma_e` oznacza odchylenie standardowe błędu odstępu. CI Monte Carlo jest warunkowe na modelu i wskazanych dniach.
- Nie commitujemy `data/`, nie edytujemy `TEMAT.md` ani `ShelterGlass.mat`. Akapity Markdown pozostają w jednej fizycznej linii.
- Wykonanie na gałęzi `feature/m5-scenarios` po sprawdzeniu aktualnego `main`; zachować istniejącą zmianę Unity. Użyć izolowanego checkoutu, jeśli dostępny i zgodny ze stanem sesji.
- Testy przez `uv run pytest`, lint przez `uv run ruff check src tests`. Commit i push tylko na polecenie użytkownika; propozycje tematów poniżej nie są zleceniem wykonania commitów.

## Review Focus

- YAML z literówką, NaN, bool zamiast liczby albo powtórzonym wariantem: odmowa przed obliczeniami — zadanie 1.
- Żądana linia nieaktywna lub brak poprzednika poza zakresem: jawna diagnostyka, brak przypadkowego pobrania obserwacji ocenianego dnia — zadanie 2.
- Przerwany zapis lub zmiana pliku kodu bez nowego commita: wznowienie nie może zaakceptować niezgodnego artefaktu — zadanie 3.
- Wyprzedzanie autobusów i przejazdy przez północ: odstępy według rzeczywistych przyjazdów, bez błędnego sortowania po godzinie zegarowej — zadanie 4.
- Stałe szeregi, brak par i jedna niekompletna replikacja: status braku wyniku lub odmowa podsumowania; brak sztucznych zer i zawężonych CI — zadania 4–5.

## Pliki i odpowiedzialności

- `src/krakbus/scenarios/protocol.py`: typy protokołu, walidacja YAML, seedy.
- `src/krakbus/scenarios/inputs.py`: adapter do istniejących wejść M4 i jawnej sieci dnia; audyt rejestru, banku i aktywności linii.
- `src/krakbus/scenarios/interventions.py`: czyste przekształcenia S1 i dozwolonych parametrów; diagnostyka zapasu.
- `src/krakbus/scenarios/runner.py`: sparowane przebiegi, manifest, partycje i wznowienie z użyciem `validation.artifacts`.
- `src/krakbus/scenarios/metrics.py`: metryki jednej realizacji i diagnostyka wsparcia.
- `src/krakbus/scenarios/uncertainty.py`: porównania parami i bootstrap Monte Carlo.
- `src/krakbus/scenarios/report.py`, `cli.py`, `__init__.py`: raport, publiczne polecenie i pakiet.
- `tests/scenarios/`: małe syntetyczne sieci i testy wymienionych kontraktów; brak zależności testów jednostkowych od lokalnego `data/`.
- `configs/config.yaml`, `configs/scenarios/s1-layover.yaml`, `pyproject.toml`: ustawienia, pierwszy eksperyment i entry point.
- `docs/model/SCENARIUSZE.md`, `docs/results/WYNIKI_M5.md`, `docs/milestones/M5_scenariusze.md`, `docs/DZIENNIK.md`: użycie, rzeczywiste wyniki i stan wykonania.

### Zadanie 1: Walidowany protokół i konfiguracja — #27

**Interfaces:** `load_protocol(path: Path, config: Path) -> ScenarioProtocol`; `replication_seeds(base_seed: int, n: int) -> tuple[int, ...]`. `ScenarioProtocol` zawiera nazwę, snapshot, registry, model_mode, routes, days, engine, base_seed, replications, smoke, variants i ustawienia metryk/bootstrapu. `Variant` zawiera nazwę, mnożnik zapasu i nadpisania parametrów; baseline ma mnożnik 1 i puste nadpisania.

- [x] Napisać `tests/scenarios/test_protocol.py`: test pełnej konfiguracji, powtarzalnych unikalnych seedów, odmowy N=29 bez smoke i dopuszczenia N=2 w smoke. Dodać parametryzację nieznanych pól, NaN/inf, bool, powtórzonych dni/linii/nazw oraz niepoprawnej daty i nazwy katalogu.
- [x] Uruchomić `uv run pytest tests/scenarios/test_protocol.py -q`; potwierdzić RED z powodu braku implementacji.
- [x] Zaimplementować protokół i konfigurację. Nadpisania ograniczyć do liczbowych liści drift, eta, loop, day_effect i u.sigma/rho; zmiana eta.df, u.window_s, u.spatial i topologii nie jest obsługiwana w pierwszej wersji. Dziedziczenie nadpisań do warstw per linia musi być jawne, bez cichego pomijania lokalnych modeli. Gamma dopuszczać tylko dla poprawnej domeny silnika.
- [x] Uruchomić testy protokołu do GREEN. Proponowany temat przyszłego commita: `(feat) protokol eksperymentow M5`.

### Zadanie 2: Wejścia, interwencje i wspólne losowania — #27/#29

**Interfaces:** `load_scenario_inputs(protocol: ScenarioProtocol, config: Path) -> ScenarioInputs`; obiekt zawiera konfigurację modelu, sieci, plany, bank calib i fingerprinty. `apply_variant(net: Network, cfg: SimConfig, variant: Variant, routes: tuple[str, ...]) -> tuple[Network, SimConfig, pd.DataFrame]`. `simulate_pair(inputs: ScenarioInputs, protocol: ScenarioProtocol, day: str, replication: int) -> dict[str, pd.DataFrame]` zwraca zdarzenia wariantów z kluczami dnia i replikacji.

- [x] Napisać `tests/scenarios/test_inputs.py` i `test_interventions.py`: mnożnik 1 zachowuje sieć, 0,5 zmienia tylko kwalifikowane przerwy, ujemne przerwy i brak poprzednika pozostają bez zmian. Potwierdzić brak mutacji wejść. Przypadek końca poprzednika=120 s, zapasu=100 s, l_min=60 s i delta=0 daje odjazd 80 s; mnożnik 1,5 daje 30 s.
- [x] Dodać testy granicy scope: ten sam wylosowany koniec poprzednika dla wszystkich wariantów; brak aktywnej żądanej linii przerywa zadanie. Zmiana obserwacji ocenianego dnia przy stałym GTFS nie zmienia symulacji. Żaden fallback nie korzysta z takich obserwacji.
- [x] Uruchomić `uv run pytest tests/scenarios/test_inputs.py tests/scenarios/test_interventions.py -q` i potwierdzić RED.
- [x] Użyć `ModelRegistry.resolve`, istniejącej kontroli pochodzenia M4 oraz `EmpiricalBoundary`. Sieci muszą odpowiadać fingerprintom GTFS. Dla S1 losować szum i granice raz dla dnia/replikacji, następnie użyć obu silników przez istniejące interfejsy. Dla nadpisań parametrów stosować zgodne losowania istniejącego `draw_noise` i zapisać zakres CRN. Fast odrzuca gamma != 0.
- [x] Uruchomić powyższe testy oraz `uv run pytest tests/sim/test_fast.py tests/sim/test_boundary.py tests/sim/test_noise.py -q`; potwierdzić GREEN. Proponowany temat: `(feat) sparowane symulacje i interwencja zapasu`.

### Zadanie 3: Runner, artefakty i CLI — #27

**Interfaces:** `run_experiment(protocol: ScenarioProtocol, config: Path, output: Path, *, resume: bool) -> Path`. Publiczne polecenie `run-scenarios --scenario PATH --config PATH --output PATH --stage audit|run|metrics|report|all [--resume]`; etap audit nie uruchamia silnika, etapy metrics/report korzystają z kompletnych zapisanych zdarzeń.

- [x] Napisać `tests/scenarios/test_runner.py` i `test_cli.py`: dwa uruchomienia dają identyczne wartości zdarzeń; wznowienie nie uruchamia ponownie ukończonych par; uszkodzenie parquet jest wykrywane; brak manifestu, zmiana YAML/modelu/GTFS/kodu oraz niekompletne zadanie uniemożliwiają nieuprawnione wznowienie lub podsumowanie. Metadane czasu wykonania nie należą do porównania deterministyczności.
- [x] Uruchomić `uv run pytest tests/scenarios/test_runner.py tests/scenarios/test_cli.py -q`; potwierdzić RED.
- [x] Zaimplementować runner na `open_run`, `completed_partition`, `write_partition` i SHA istniejących snapshotów. Partycja dnia/replikacji obejmuje komplet wariantów, aby parowanie nie zależało od częściowego sukcesu. Manifest zapisuje również hashe źródeł przy niezacommitowanym kodzie i wersje bibliotek. Zapisać rozwiązaną konfigurację, seedy i diagnostykę CRN, banku i zapasu.
- [x] Dodać entry point w `pyproject.toml`, dokumentację `docs/model/SCENARIUSZE.md` z poleceniami smoke/full/resume/report i zakazem mieszania modeli. Uruchomić testy do GREEN. Proponowany temat: `(feat) runner M5 z kontrolowanym wznowieniem`.

### Zadanie 4: Miary pojedynczej realizacji — #28

**Interfaces:** `score_replication(events: pd.DataFrame, plan: pd.DataFrame, settings: MetricSettings) -> pd.DataFrame`; wiersze zawierają dzień, replikację, wariant, linię/parę linii, metrykę, wartość, jednostkę, liczebność i status. `MetricSettings` z protokołu definiuje min_n, okno analizy, okna czasowe korelacji i grupowanie sigma_e.

- [x] Napisać `tests/scenarios/test_metrics.py`: opóźnienia [0,10,20] dają medianę 10 i p90=18 s; odstępy [60,120] dają W=50 s; sigma_e jest liczona z błędów odstępów, a nie z opóźnień pojedynczych zdarzeń. Sprawdzić znaną parę pochłaniania na pętli i przenoszenie przez prawdziwego poprzednika.
- [x] Dodać testy wyprzedzania i przejścia przez północ: sortowanie po pełnym rzeczywistym czasie, grupowanie po przystanku/linii/kierunku, bez połączenia różnych dni. Stałe szeregi i za mało wspólnych okien dla korelacji dają NaN/status, nie zero. W odcinkach krańcowych używać wyłącznie kompletnych par przyjazdów w ustalonym wspólnym oknie; raportować liczebności.
- [x] Uruchomić `uv run pytest tests/scenarios/test_metrics.py -q`; potwierdzić RED.
- [x] Wykorzystać definicje M3/M4, `validation.loops.loop_pairs`, przygotowanie wsparcia `calib.summary` i przyrosty `validation.shared`. Kontagion opisać jako zależność na wspólnych odcinkach i oknach, bez twierdzenia, że korelacja dowodzi kierunku przyczynowego. Wyniki spoza dziedziny mają jawny status.
- [x] Uruchomić testy do GREEN oraz `uv run pytest tests/validation/test_loops.py tests/validation/test_shared.py tests/validation/test_metrics.py -q`. Proponowany temat: `(feat) metryki efektow scenariuszy M5`.

### Zadanie 5: Sparowane CI i raport — #28

**Interfaces:** `summarize_effects(metrics: pd.DataFrame, protocol: ScenarioProtocol) -> pd.DataFrame`; `render_report(run: Path, protocol: ScenarioProtocol) -> Path`. Efekt = scenariusz minus baseline, osobno dla każdej metryki i grupy; raport zawiera jednostki, n, CI i zakres interpretacji.

- [x] Napisać `tests/scenarios/test_uncertainty.py`: przyrost +5 w każdej sparowanej replikacji daje efekt i oba końce CI=5; wariant tożsamości daje 0; przestawienie kolejności wierszy nie zmienia wyniku. Brak partnera, duplikat lub niekompletna replikacja przerywają agregację. Losowanie całych replikacji zachowuje wspólny indeks wszystkich dni i wariantów.
- [x] Napisać `test_report.py`: krótszy smoke ma widoczne ostrzeżenie, CI jest oznaczone jako Monte Carlo warunkowe na modelu i dniach; W ma podane założenia, S1 informację o braku przebudowy rozkładu, brak danych pozostaje widoczny.
- [x] Uruchomić `uv run pytest tests/scenarios/test_uncertainty.py tests/scenarios/test_report.py -q`; potwierdzić RED.
- [x] Zaimplementować bootstrap sparowanych replikacji, najpierw równą agregację dni w replikacji, następnie CI średniego efektu po replikacjach. Zachować wyniki dzienne. Nie używać bootstrapu dni M4 jako zamiennika CI Monte Carlo. Zapisać parquet/CSV, HTML i wykresy matplotlib efektów oraz sigma_e wzdłuż trasy.
- [x] Uruchomić testy do GREEN. Proponowany temat: `(feat) sparowane przedzialy i raport M5`.

### Zadanie 6: Rzeczywisty S1, aktualizacje i domknięcie — #29

**Files:** `configs/scenarios/s1-layover.yaml`, `docs/model/SCENARIUSZE.md`, `docs/results/WYNIKI_M5.md`, milestone M5 i dziennik.

- [x] Zweryfikować na dysku snapshot oraz rejestr M4 `data/processed/validation/m4-scaleout-v2/registries/batch-017`; użyć jawnej tożsamości modelu, nie automatycznie najnowszego katalogu. Ustalić korytarz 179/169/174/173/144/124 i dni 06/08/14.10.2026 z audytem aktywności. Zamrozić YAML przed oglądaniem efektów.
- [x] Uruchomić audit i smoke N=2 dla baseline oraz mnożników 0,5/1/1,5. Potwierdzić kontrolę tożsamości 1, niezmienione hashe wejść, kompletne pary i poprawny raport. Smoke nie zaznacza #29 jako ukończonego.
- [x] Uruchomić pełny S1 N=30, te same seedy dla wszystkich wariantów. W razie przerwania użyć sprawdzonego resume, bez wybierania seedów po wynikach. Zmierzyć czas i rozmiar; dopiero na tej podstawie ocenić budżet N=50–100.
- [x] Zapisać w `docs/results/WYNIKI_M5.md` identyfikatory, hashe/protokół, liczebności, efekty i CI oraz wniosek także dla wyniku niejednoznacznego. Koszt przedstawić w sekundach zmienionego zapasu na przejście i łącznie; nie utożsamiać z kosztem floty. Dodać polecenia ponowienia na nowym snapshot/rejestrze i ponownego raportowania ze starych zdarzeń.
- [x] Uruchomić `uv run ruff check src tests` oraz `uv run --group geodata --group visualization pytest`. Sprawdzić wygenerowany wykres i HTML, zgodność tabel z metrykami, zakres diffu oraz brak danych i Unity w planowanym commicie.
- [x] Zaznaczyć tylko rzeczywiście zrealizowane pozycje M5 i dopisać własny wpis na górze `docs/DZIENNIK.md` zgodnie z szablonem i `git config user.name`. Nie oznaczać S2–S5 i pozostałego M5 jako zakończone. Proponowany temat: `(feat) eksperyment S1 i wyniki M5`.

## Stan i sposób wykonania

Plan zatwierdzony przez użytkownika 2026-10-21. Wykonanie kolejno w tej rozmowie; zadania 1–5 zaimplementowane i sprawdzone, z trzema uwagami review odtworzonymi w testach i poprawionymi. Zadanie 6 zakończone: `m5-s1-v1`, 90 par, 8 325 000 zdarzeń, 95% CI Monte Carlo i wyniki w `docs/results/WYNIKI_M5.md`. Pełna regresja: 432 testy zaliczone, Ruff bez uwag. Commit i publikacja PR zostały zlecone przez użytkownika po zakończeniu weryfikacji.
