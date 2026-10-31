# M5 S4/S5 - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking. Wykonanie kolejno w tej rozmowie, jeden niezależny przegląd całości po implementacji.

**Goal:** Zrealizować #32: warunkowe eksperymenty przytrzymywania 179 według odstępu i redukcji indywidualnego szumu na wybranych odcinkach, z wiarygodną chronologią i kosztem czasowym.

**Architecture:** Nowa ścieżka operacyjna SimPy zwraca osobno przyjazdy, odjazdy i log decyzji. M5 otrzymuje jawny adapter zamrożonych plików modelu oraz snapshotów calib/valid; stare wejścia rejestru i interfejsy S1-S3 pozostają zgodne. Każda rodzina i każdy model mają osobny eksperyment, pełne plany, CRN, audyt i raport regionalny.

**Tech Stack:** Istniejące Python, SimPy, NumPy, pandas, PyYAML, Parquet, matplotlib, pytest i Ruff; bez nowych zależności.

**Spec:** [Zaakceptowany projekt](../specs/2026-10-30-m5-holding-priority-design.md), akceptacja użytkownika 30.10.2026.

## Global Constraints

- Przy wykonaniu ponownie pobrać `main`, zweryfikować czystość istniejącego worktree M5 i utworzyć tam `feature/32-m5-holding-priority` z `origin/main`. Nie przenosić niezacommitowanego przewodnika matematycznego, S6, dziennika, indeksów ani zmian Unity z głównego checkoutu. Przenieść tylko własny projekt i ten plan po porównaniu kopii.
- Tylko 179, oba kierunki; holding na `0/11248` i `1/12967` (Jubilat), priorytet na `10560 -> 11248` i `12940 -> 12967`. Okno rozkładowych odjazdów [18000,82800) s. Cała doba pozostaje symulowana.
- S4: `baseline`, `hold0`, `hold30`, `hold60`, `hold120`; S5: `baseline`, `eta1`, `eta075`, `eta05`. Rodziny osobno, bez zmiany rozkładu, obiegów, gamma ani parametrów fitu.
- Dwa konteksty z `configs/experiments/179_20261027/baseline.yaml` i `fitted.yaml`, oba gamma=0 i minimum jazdy 1 s; osobne raporty, bez uśredniania między modelami i bez aktywacji kandydata w rejestrze.
- Dane calib: `data/processed/recalibration179-20261027/calib/179-chronological-20261027-v1`; dane oceny: `data/processed/recalibration179-20261027/validation`. Sieci oceny są wyłącznie w drugim źródle. Bank tylko z 11 zamrożonych dni calib; ocena 06/08/14/26.10.2026, bez nowych fitów i bez bieżącego GTFS.
- N=30/dzień; seedy bazowe 406 (S4), 407 (S5), bootstrap 1421, 1000 resampli, 95% CI Monte Carlo, równe wagi dni, jawne NaN. Wspólne losowania wymagane wewnątrz kontekstu modelu; nie zakładać identycznych strumieni u pomiędzy modelami o różnych df.
- Publiczne interfejsy: polskie docstringi Google z kontraktem, jednostkami i wyjątkami. `uv run`; nowe komentarze/dokumentacja używają `-`; akapity Markdown w jednej fizycznej linii. Bez edycji `TEMAT.md`, commitowania `data/` i publikacji bez osobnego polecenia.

## Review Focus

- Odjazd poprzednika dokładnie w chwili gotowości: zaliczyć go do znanej historii, z deterministycznym porządkiem; zadanie 3.
- Pierwszy kurs jest wcześnie względem doby GTFS: nie przesuwać go zerowaniem ujemnego czasu zegara; zadanie 2.
- Poprawne pliki z różnych snapshotów/fitów: odmówić połączenia niezgodnej tożsamości mimo poprawnych lokalnych SHA; zadanie 1.
- Krótszy wzorzec albo brak wsparcia jednego dnia: archiwizować stałą siatkę regionów i NaN, nie dobierać dogodnych przystanków/dni; zadanie 6.
- Powtórzony punkt kontroli i nieunikalne odjazdy rozkładowe: odrzucić powtórzenie w kursie, remisy H pominąć z powodem zamiast samoprzytrzymywania; zadanie 3.

## Pliki i odpowiedzialności

Nowe pliki: `src/krakbus/scenarios/frozen_inputs.py` (adapter źródeł), `sim/operational.py` (silnik i wynik), `sim/holding.py` (geometria i reguła), `scenarios/priority.py` (maska i transformacja eta), `scenarios/operational_metrics.py` (regiony, koszty i chronologia), `scenarios/operational_report.py` (wykresy i opis). Integracja w istniejących `scenarios/{protocol,inputs,interventions,runner,report,uncertainty}.py`; stary `sim/run.py` zachowuje kontrakt i korzysta ze wspólnego schematu kolumn. Testy w `tests/sim/test_operational*.py`, `tests/scenarios/test_frozen_inputs.py`, `test_holding.py`, `test_priority.py`, `test_operational_runner.py`, `test_operational_metrics.py` i `test_operational_report.py`.

### Task 1: Jawne wejścia zamrożonych modeli i audyt tożsamości

**Files:** nowe `scenarios/frozen_inputs.py`, `tests/scenarios/test_frozen_inputs.py`; zmiana `scenarios/protocol.py`, `scenarios/inputs.py` i testów protokołu.

**Interfaces:** W `protocol.py`: `FrozenModelSource(evaluation_snapshot: Path, model_path: Path, label: str, training_sha: str, evaluation_sha: str, model_sha: str)` oraz `ScenarioProtocol.frozen_model: FrozenModelSource | None = None`. W nowym trybie `registry=None`, `snapshot` nadal oznacza calib, `model_mode='frozen_file'`, `engine='operational'`. `FrozenScenarioSource` udostępnia `networks`, `plan`, `boundary`, `stops`, `fingerprints`; `load_frozen_source(snapshot: Path, spec: FrozenModelSource, routes: tuple[str, ...], days: tuple[str, ...]) -> tuple[FrozenScenarioSource, SimConfig, dict]`. `ScenarioInputs.source` obsługuje ten typ obok istniejącego `validation.inputs.Inputs`.

- [x] Napisać `test_frozen_source_uses_separate_validation_networks`, `test_training_parent_and_model_sha_mismatch_refused`, `test_evaluation_observations_do_not_drive_boundary`, `test_frozen_protocol_excludes_registry_and_legacy_interventions`. Fixture ma dwa dni calib i dwa valid, bez kopiowania rzeczywistych danych do testów. Po zmianie samych obserwacji valid w osobnej poprawnej migawce i jawnym uaktualnieniu jej oczekiwanego SHA bank i przebieg muszą być takie same; obca kopia `training-snapshot.json` lub niezgodny SHA modelu muszą być odrzucone. Test braku wpływu obserwacji nie obchodzi integralności plików.
- [x] Uruchomić `uv run pytest tests/scenarios/test_frozen_inputs.py -q`; potwierdzić RED dla brakującej funkcjonalności.
- [x] Zaimplementować interfejsy i parser: źródła wzajemnie wykluczające się, unikalne dni, kompletne linie, finite gamma=0 i dodatnie minimum jazdy. `registry` pozostaje wymaganym argumentem dataclass, ale dopuszcza None tylko w trybie frozen_file; loader YAML uzupełnia None wyłącznie w tym trybie. Nie dodawać nowych pustych pól do zapisu starych protokołów.
- [x] Sprawdzić oba źródła przez `verify_snapshot`, porównać SHA do protokołu, a kopię `training-snapshot.json` z oceny z manifestem calib. Sieci wczytać przez `load_network` z odpowiednich źródeł; plan budować przez istniejące `variant_plan`, ograniczyć do zakresu. `CalibrationContext.load(..., partition='calib')` dostarcza bank przez `EmpiricalBoundary.from_context` dla 179/grupy pooled, bez valid. Nie tworzyć pozornego rejestru modeli. Brak geograficznych stops w źródle dopuszcza pustą ramkę o ustalonym schemacie; S4/S5 nie renderują mapy.
- [x] Uruchomić `uv run pytest tests/scenarios/test_frozen_inputs.py tests/scenarios/test_protocol.py tests/scenarios/test_inputs.py -q`; wymagane GREEN i niezmieniony zapis dawnych protokołów.

### Task 2: Chronologiczny silnik z osobnymi przyjazdami i odjazdami

**Files:** nowe `sim/operational.py`, `tests/sim/test_operational.py`; odczyt/współużycie `sim/model.py`, `sim/network.py`, `sim/run.py`.

**Interfaces:** `OperationalResult(arr_delay_s: np.ndarray, dep_delay_s: np.ndarray, decisions: pd.DataFrame, chronology: pd.DataFrame)` - obie tablice w kolejności pełnego `net.stop_times`, NaN poza selekcją. `run_operational(net: Network, sel: np.ndarray, noise: Noise, model: ModelParams, starts: dict[int, float], *, targets: pd.DataFrame | None = None, max_hold_s: float | None = None) -> OperationalResult`. `operational_events(net: Network, sel: np.ndarray, result: OperationalResult, run_id: str, seed: int) -> pd.DataFrame` zwraca istniejące `SIM_COLUMNS` z oddzielnymi opóźnieniami.

- [x] Napisać `test_zero_policy_matches_chronological_simpy`, `test_planned_dwell_and_positive_travel_preserved`, `test_early_gtfs_start_not_clamped`, `test_late_vehicle_propagates_to_next_trip`. Ręczna sieć ma niezerowy planowy postój 20 s, dwa kursy w bloku i minimum pętli 60 s. Oczekiwane bez holdingu: równe opóźnienia przyjazdu/odjazdu, postój 20 s i jazda co najmniej 1 s; następny odjazd nie wcześniej niż koniec poprzednika +60 s. Wczesny samodzielny kurs z ujemnym rzeczywistym początkiem zachowuje ten czas. Niezmienione publiczne `run_simpy`/`run_fast` nadal zwracają tablicę.
- [x] Uruchomić `uv run pytest tests/sim/test_operational.py -q`; potwierdzić RED.
- [x] Zaimplementować nową ścieżkę jako chronologiczny koordynator zdarzeń w SimPy, z własną kolejką o kluczu `(czas, faza, trip_id, stop_sequence)`. Fazy: odjazd 0, przyjazd 1, gotowość 2; wcześniej umieszczony odjazd w tym samym czasie jest znany przy gotowości. Faza odjazdu utworzona przez decyzję z h=0 jest wykonywana przed kolejną gotowością z tego czasu. Pełny porządek nie zależy od kolejności ramek wejścia. Zegar rozpoczyna się nie później niż najwcześniejszy początek niezależnego wybranego łańcucha i 0.
- [x] Użyć `base_increments`, `chronological_increment` i `loop_departure` bez zmiany ich równań. Czas jazdy to t_s + ograniczony przyrost; planowy postój dodajemy przed gotowością. Utrzymywać oddzielne rzeczywiste przyjazdy/odjazdy i aktualizować koniec kursu rzeczywistym przyjazdem na terminal. Audyt odrzuca NaN/Inf i ujemne postoje, niespójne czasy, overlap pojazdu i min_travel_s=None, zamiast korygować je po cichu. Dla przypadku brzegowego pierwszego postoju i przejścia bloku sprawdzić osobno gotowość pojazdu; nie interpretować odjazdu jako przyjazdu.
- [x] Uruchomić `uv run pytest tests/sim/test_operational.py tests/sim -q`; wymagane GREEN, zgodność starego i nowego silnika dla kontroli do 1 µs i zgodność eksportu z oboma tablicami.

### Task 3: Przyczynowa reguła holdingowa i maska punktów kontroli

**Files:** nowe `sim/holding.py`, `tests/scenarios/test_holding.py`, `tests/sim/test_operational_holding.py`; zmiana `sim/operational.py`, `scenarios/protocol.py`.

**Interfaces:** W `sim/holding.py`: `HoldPoint(route_id: str, direction_id: str, stop_id: str)`, `HoldingPolicy(points: tuple[HoldPoint, ...], max_hold_s: float, start_s: int = 18000, end_s: int = 82800)`, `prepare_holding(net: Network, policy: HoldingPolicy) -> pd.DataFrame`. Tabela ma `trip_id`, `stop_sequence`, `route_id`, `direction_id`, `stop_id`, `scheduled_departure_s`, `scheduled_prev_trip`, `target_headway_s`, `eligible`, `reason`, w kolejności kluczy zdarzeń. `Variant.holding: HoldingPolicy | None = None`; silnik otrzymuje przygotowaną tabelę i cap, bez zależności sim od scenarios.

- [x] Napisać `test_holding_limits_and_separate_arrival_departure`, `test_first_trip_and_schedule_ties_skipped`, `test_repeated_control_visit_refused`, `test_window_and_direction_mask`, `test_no_future_information`, `test_simultaneous_departure_precedes_ready`, `test_overtaking_during_wait_updates_only_departed_history`. Dla H=600, P=0, R=570 cap30/60 daje h=30; dla R=500 cap60 daje h=60. Przyjazd do kontroli nie zmienia się przez własne h, odjazd i następny przyjazd rosną o h. Drugi autobus gotowy w R=600 widzi zakończony w 600 odjazd poprzednika; autobus dopiero mający odjechać w 650 nie jest znany przy R=600.
- [x] Uruchomić `uv run pytest tests/scenarios/test_holding.py tests/sim/test_operational_holding.py -q`; potwierdzić RED.
- [x] Wyznaczać H po wszystkich planowych wizytach 179/kierunku/słupka, także przed początkiem okna. Duplikat słupka kontrolnego w kursie odrzucić. Całą grupę remisujących odjazdów oznaczyć `schedule_tie`, bo poprzednik nie jest jednoznaczny; pierwszą wizytę oznaczyć `no_scheduled_predecessor`. Wykluczyć terminale i okno z interwencji, ale rzeczywiste odjazdy w punktach nadal aktualizują historię poza oknem.
- [x] W gotowości R wyznaczyć h=min(cap,max(0,H-(R-P))), jednorazowo; bez wcześniejszego rzeczywistego odjazdu h=0. Logować wszystkie wizyty punktów, także pominięte, z A/R/P/H/h/D, poprzednikiem rzeczywistym i powodem. Zaplanowanie h nie aktualizuje historii; robi to dopiero odjazd. Nie tworzyć kolejki stanowiska ani zakazu wyprzedzania. Brak polityki zwraca pusty log o tym samym schemacie; metryki kosztu używają pełnej liczby kursów, nie liczby rekordów logu, więc baseline ma rzeczywiste zera.
- [x] Uruchomić oba pliki oraz `tests/sim/test_operational.py`; wymagane GREEN, deterministyczne wyniki po permutacji wejść i dokładna zgodność hold0 z baseline.

### Task 4: Selektywny priorytet przez skalowanie eta

**Files:** nowe `scenarios/priority.py`, `tests/scenarios/test_priority.py`; zmiana `scenarios/protocol.py`.

**Interfaces:** `PrioritySegment(route_id: str, direction_id: str, from_stop: str, to_stop: str)` i `PriorityPolicy(segments: tuple[PrioritySegment, ...], eta_factor: float, start_s: int = 18000, end_s: int = 82800)` w protocol.py. `Variant.priority: PriorityPolicy | None = None`. `prepare_priority(net: Network, policy: PriorityPolicy) -> pd.DataFrame` zwraca maskę w kolejności stop_times z kluczami i ekspozycją; `apply_priority(noise: Noise, mask: pd.DataFrame, eta_factor: float) -> Noise` tworzy własną eta, nie zmieniając wejścia.

- [x] Napisać `test_eta_factor_changes_only_selected_rows`, `test_identity_exact_and_input_immutable`, `test_priority_masks_direction_time_and_terminal`, `test_factor_is_scale_not_variance`, `test_chronological_floor_diagnostic`. Przykład eta [-8,4,10], maska [True,True,False], q=0,5 daje [-4,2,10], nie sqrt(q); delta, e_d i u pozostają identyczne. Zmiana dotyczy wiersza odjazdu z from_stop; nigdy ostatniego wiersza z seg_id=-1. Audyt wykrywa nieobecny odcinek i niewłaściwy kierunek.
- [x] Uruchomić `uv run pytest tests/scenarios/test_priority.py -q`; potwierdzić RED.
- [x] Zaimplementować politykę/maskę i walidację finite 0<=q<=1. Zostawić znak realizacji eta, df i dryf bez zmian. Ograniczenie jazdy nakładane dopiero przez silnik po złożeniu przyrostu. Zliczać przypadki dotknięcia minimum na objętych i pozostałych odcinkach osobno; nie opisywać q jako empirycznej skuteczności priorytetu.
- [x] Uruchomić `uv run pytest tests/scenarios/test_priority.py tests/scenarios/test_protocol.py -q`; wymagane GREEN. Publiczny protokół nie dopuszcza jednoczesnego S4/S5 ani łączenia ich z S1/S2/S3.

### Task 5: Sparowane realizacje, archiwum i wznowienie

**Files:** zmiana `scenarios/{inputs,interventions,runner,protocol}.py`; nowe `tests/scenarios/test_operational_runner.py`.

**Interfaces:** `ScenarioInputs.operational_targets: dict[tuple[str, str], pd.DataFrame]` - dzień/rodzaj maski; nowy `PairArtifacts(events: dict[str, pd.DataFrame], decisions: pd.DataFrame, diagnostics: pd.DataFrame)` w interventions.py. `simulate_pair_artifacts(inputs, protocol, day, replication) -> PairArtifacts` obsługuje wszystkie rodziny; istniejące `simulate_pair(...) -> dict[str, pd.DataFrame]` pozostaje zgodnym wrapperem zwracającym events. Przygotowane maski/plany są liczone raz, poza replikacjami.

- [x] Napisać `test_operational_pair_crn_and_zero_controls`, `test_masks_models_and_plans_archived`, `test_resume_rejects_changed_model_or_policy`, `test_valid_parquet_replacement_refused`, `test_legacy_protocol_record_unchanged`. Dwa powtórzenia mają identyczne zdarzenia, hold0 i eta1 są zgodne z własnym baseline; inne rodziny nie mają nowych pustych pól w manifestach i nie wymagają modeli plikowych.
- [x] Uruchomić `uv run pytest tests/scenarios/test_operational_runner.py -q`; potwierdzić RED.
- [x] Zintegrować draw_noise i bank raz na parę; dla S4 ten sam Noise, dla S5 wyłącznie transformacja maski. Kontrole i warianty obu rodzin używają nowego silnika, bez uruchamiania fast pod holding. Tożsamość zawiera SHA obu źródeł, modeli, protokołu, masek, kodu, bibliotek i zasad kolejności zdarzeń. S1-S3 zachowują dotychczasowe ścieżki.
- [x] Archiwizować przez istniejące atomowe partycje: plan, modele YAML, źródłowe manifesty, bank calib, maski i regiony w inputs; zdarzenia, holding.parquet i chronology.parquet w każdej parze. Do tabel par dodać day/variant/replication. Puste logi mają jawny schemat. Nie tworzyć fałszywego audytu reserve ze starej sieci ani pozornych zmian zasobów przy stałym rozkładzie.
- [x] Uruchomić `uv run pytest tests/scenarios -q`; wymagane GREEN, resume bez nowych zapisów oraz odmowa po zmianie poprawnego Parquet i SHA modelu. Nie zapisywać obserwacji valid jako sterowania interwencją.

### Task 6: Metryki regionalne, koszt i raporty

**Files:** nowe `scenarios/operational_metrics.py`, `scenarios/operational_report.py`, `tests/scenarios/test_operational_metrics.py`, `test_operational_report.py`; zmiana `scenarios/report.py`, `scenarios/uncertainty.py`.

**Interfaces:** `prepare_regions(net: Network, points: tuple[HoldPoint, ...], depth: int = 3) -> pd.DataFrame` zwraca membership `(scope_id, trip_id, stop_sequence)` z opisem kierunku, punktu, odległości od kontroli i krótszych wzorców. `score_operational(events: pd.DataFrame, plan: pd.DataFrame, regions: pd.DataFrame, decisions: pd.DataFrame, settings: MetricSettings) -> pd.DataFrame`; pełny plan służy walidacji i pętlom, nigdy fragment trasy udający pełny kurs. Wynik ma dotychczasowy schemat miar oraz `scope_id`; standardowe miary całej trasy mają `scope_id='route:179'`. `render_operational_figures(run: Path, analysis: Path, output: Path, protocol: ScenarioProtocol) -> dict[str, Path]` zwraca ścieżki wykresów i tabel.

- [x] Napisać `test_arrival_waiting_ignores_same_stop_holding`, `test_downstream_regions_are_frozen_and_directional`, `test_short_pattern_missing_day_preserves_grid`, `test_trip_duration_uses_first_departure_last_arrival`, `test_hold_cost_zero_baseline`, `test_pair_ci_does_not_pool_models`. Dla rzeczywistych odstępów [60,120] W=50 s; dodanie h tylko do odjazdu na tym samym przystanku nie zmienia W. Planowy postój20+h30 daje faktyczny postój50, a czas kursu wykorzystuje ostatni przyjazd minus pierwszy odjazd. Brak wsparcia dnia daje NaN, także na wykresie.
- [x] Uruchomić oba pliki testów metryk/raportu; potwierdzić RED dla nowych funkcji.
- [x] Utrwalić regiony z geometrii przed przebiegami: punkty kontroli, trzy kolejne pozycje przystankowe osobno, oba kierunki i cała trasa. Przy krótszych wzorcach archiwizować n_available, a stałą unię scope_id ustalić z wszystkich planów dni, bez znajomości wyników. Brak regionu w dniu generuje jawny pusty wynik na wspólnej siatce. Nie wybierać przystanków po korzystniejszym efekcie.
- [x] W całej trasie użyć istniejących score_replication i loop_pairs na pełnym planie; w regionach policzyć W, sigma_e i rozkład opóźnień bez rekonstruowania fałszywych pętli z przyciętej trasy. Raportować czas objętych kompletnych odstępów i liczebności. Koszt: liczba wizyt i aktywnych decyzji, sumy/mediana/p90 h na kurs i dzień (kursy bez holdingu mają0), czas kursu oraz efekt na starty następców. S5: rzeczywisty czas jazdy między odjazdem a następnym przyjazdem oraz częstość minimum jazdy, osobno na masce i poza nią.
- [x] Rozszerzyć summarize_effects o wymiar scope_id tylko jeśli obecny, bez zmiany dawnych tabel. Zachować pełną siatkę dni/replikacji, równe wagi, wspólne indeksy bootstrapu i NaN; nie filtrować niewystarczających dni przed średnią. Porównania i CI tylko wewnątrz osobnego run modelu. Renderować regionalne W/sigma_e z CI, efekt-koszt S4 i wrażliwość q w S5; tabela opisuje oddzielne modele i ograniczenia kalibracji.
- [x] Uruchomić `uv run pytest tests/scenarios -q`; wymagane GREEN oraz sprawdzenie rzeczywistego małego HTML/CSV/PNG, podpisów, oddzielnych przyjazdów/odjazdów i widocznych braków wsparcia. Format i opisy nie mogą nazywać wyników empirycznym efektem buspasa.

### Task 7: Protokoły, pełne eksperymenty i oddanie

**Files:** nowe `configs/scenarios/s4-holding-reference.yaml`, `s4-holding-candidate.yaml`, `s5-priority-reference.yaml`, `s5-priority-candidate.yaml`; aktualizacja `docs/model/SCENARIUSZE.md`, `docs/results/WYNIKI_M5.md`, `docs/milestones/M5_scenariusze.md`, `docs/DZIENNIK.md` i planu. Nie modyfikować niegotowego przewodnika matematycznego w głównym checkoutu.

- [x] Zapisać cztery protokoły ze stałymi z Global Constraints. Expected SHA pobrać z zatwierdzonych źródeł przy przygotowaniu konfiguracji i zapisać jako literały; późniejsza zmiana źródła ma być odmową audytu, nie automatyczną aktualizacją SHA. Referencja wariantów to baseline wewnątrz każdego kontekstu. Tymczasowe YAML smoke N=1 mają osobne nazwy i katalogi, bez nadpisywania protokołów pełnych.
- [x] Uruchomić audyt każdego przez `uv run run-scenarios --scenario <YAML> --output <katalog> --stage audit`, potem smoke `--stage all`. Zweryfikować zgodność zerowych kontroli, geometrie obu kierunków, wszystkie audyty chronologii i czas przygotowania/symulacji/metryk; przed analizą efektów zapisać prognozę pełnego kosztu. Przy koszcie uniemożliwiającym wykonanie nie zmieniać samodzielnie zakresu; wrócić do protokołu przed pełnymi wynikami.
- [x] Uruchomić pełne cztery `--stage all` w osobnych `data/processed/scenarios/m5-s4-{reference,candidate}-v1` i `m5-s5-{reference,candidate}-v1`. Każdy ma120 par; razem480 par i2160 realizacji (S4 po5, S5 po4 warianty). Nie mieszać modeli w jednym CI. Zapisać czasy i wszystkie źródłowe tożsamości.
- [x] Zweryfikować SHA każdej partycji, kompletność kluczy planu, dokładną tożsamość hold0/eta1 i chronologię wszystkich zdarzeń; sprawdzić resume ukończonego run bez zmiany mtime plików. Zapisać checks.json i wyniki, także brak poprawy lub koszt gorszego W; nie wybierać tylko korzystnego modelu/limitu.
- [x] Uruchomić `uv run ruff format src` i format tylko nowych/zmienionych testów. Jeżeli obecna baza wymaga formatowania innych plików produkcji, zachować osobny jawny wykaz różnic formatowania. Wymagane `uv run pytest`, `uv run ruff check src tests`, `uv run ruff format --check src` i format --check zmienionych testów. Sprawdzić brak nowych publicznych interfejsów bez polskich docstringów Google i aktualność odnośników kodu w zmienianej dokumentacji.
- [x] Wykonać jeden świeży przegląd całej zmiany według requesting-code-review, naprawić potwierdzone istotne uwagi przez RED/GREEN oraz ponowić właściwe sprawdzenia. Jeśli poprawka zmienia symulację, ponowić dotknięte eksperymenty w nowej wersji, zachowując stare artefakty.
- [x] Uzupełnić wyniki, ograniczenia, instrukcję ponowienia po nowych danych/modelu, checklistę S4/S5 oraz własny wpis na górze dziennika (autor z git config user.name), bez zmiany poprzednich wpisów. Zakończyć z podsumowaniem i czystym zakresem zmian, bez automatycznego commita/pusha/PR.

## Samoprzegląd i handoff

Pokrycie projektu: zamrożone źródła i dwa modele - zadanie1; osobne przyjazdy/odjazdy oraz chronologia -2; holding online -3; selektywne eta -4; CRN/artefakty/resume -5; regiony, koszty i CI -6; cztery protokoły, eksperymenty i dokumentacja -7. Każde z pięciu ryzyk Review Focus ma test w odpowiednim zadaniu. Interfejsy współdzielone mają zgodne nazwy; stare tablice wyników pozostają kompatybilne. Stan: wykonano wszystkie siedem zadań, cztery pełne eksperymenty i kontrole. Zakończono jeden świeży niezależny przegląd oraz poprawki RED/GREEN. Użytkownik zatwierdził commit, push i otwarcie PR do main po zakończeniu implementacji.
