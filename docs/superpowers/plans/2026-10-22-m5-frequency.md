# M5 S3 — częstotliwość: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Zachowujemy wykonanie kolejno w tej rozmowie oraz jeden niezależny przegląd całości po implementacji.

**Goal:** Zrealizować issue #31: zmienić częstotliwość 179, przebudować wykonalne obiegi i zmierzyć efekty oraz zasoby względem dwóch punktów odniesienia.

**Architecture:** Przygotowujemy niezmienne sieci i osobne plany wariantów przed replikacjami. Losowania mapujemy z oryginalnej sieci po identyfikatorach; nowe kursy dostają niezależne strumienie. Istniejący runner, analiza i raport obsługują S3 bez zmiany domyślnego zachowania S1/S2.

**Tech Stack:** Python, pandas, NumPy, PyYAML, Parquet, pytest, Ruff, istniejący silnik `fast` i infrastruktura M5; bez nowych zależności.

**Spec:** [Zaakceptowana specyfikacja](../specs/2026-10-21-m5-frequency-design.md).

## Global Constraints

- Baza: `main` po PR #58 (`39512ed0`); zachować nowe moduły mapy miasta, konfigurację, zależności i wpisy dziennika. Przed implementacją ponownie pobrać `main` i sprawdzić kolejne merge’e.
- Zweryfikować czystość istniejącego worktree `m5-scenarios`, następnie utworzyć w nim `feature/31-m5-frequency` z aktualnego `origin/main`. Nie przenosić lokalnego `ShelterGlass.mat`. Spec i plan przenieść do worktree po porównaniu kopii; nie usuwać cudzych plików ani lokalnych danych.
- Interwencja: 179, oba kierunki, 05:00–23:00 (`18000–82800` s), grupowanie po linii, kierunku i pełnej sekwencji przystanków. Selekcja co czwarty element jest deterministyczna, liczona od 1: wewnętrzne kursy przy usuwaniu, kwalifikowane przerwy przy dodawaniu. Okno obejmuje oba krańce.
- Cztery warianty: `baseline`, `reblock_control`, `fewer`, `more`. Główne efekty `fewer`/`more` względem `reblock_control`, dodatkowo wszystkie zmiany względem `baseline`.
- Obrót co najmniej 360 s i dokładna zgodność identyfikatorów terminali; bez przejazdów technicznych. Algorytm zachłanny nie dowodzi minimalnej floty.
- Zamrożone modele, bank calib, gamma=0, dni 06/08/14.10.2026, N≥30/dzień, 1000 bootstrapów sparowanych replikacji, 95% CI i równe wagi dni. Bez dopasowywania do wyników i bez modelowania zmiany popytu.
- Używać `uv run`; nie commitować `data/`, nie edytować `TEMAT.md`; akapit Markdown w jednej fizycznej linii. Commit, push i PR dopiero na osobne polecenie użytkownika.

## Review Focus

- Mieszany blok obejmuje linię poza zakresem: audyt odmawia działania i wymienia brakujące linie; test w zadaniu 2.
- Takie same odjazdy lub identyfikator syntetyczny kolidujący z istniejącym: deterministyczne remisy i jawny błąd kolizji; test w zadaniu 1.
- GTFS po północy i przesunięcie ostatniego kursu poza horyzont `u`: zachować sekundy usługi ponad 86400, odrzucić przekroczenie bazowego horyzontu; test w zadaniu 3.
- Zmodyfikowany poprawny plik Parquet planu po uruchomieniu: resume i raport odrzucają niezgodność SHA; test w zadaniu 4.
- Zmiana liczby kursów powoduje brak wsparcia metryki w jednym dniu: zachować NaN i jawną liczebność zamiast zmienić wagi dni; test w zadaniu 5.

## Podział plików

Nowe `src/krakbus/scenarios/frequency.py` odpowiada za zmianę rozkładu, plan i pochodzenie kursów; `frequency_blocks.py` za obiegi i zasoby; `frequency_noise.py` za mapowanie CRN; `frequency_report.py` za wykresy i tabele S3. Integracja pozostaje w istniejących `protocol.py`, `inputs.py`, `interventions.py`, `runner.py`, `report.py`, `uncertainty.py`. Testy nowych modułów umieszczamy w odpowiadających im `tests/scenarios/test_frequency*.py`; testy integracji dopisujemy do istniejących testów runnera i raportu. Nowa konfiguracja: `configs/scenarios/s3-frequency.yaml`.

### Task 1: Zmiana rozkładu i własny plan wariantu

**Pliki:** nowe `frequency.py`, `tests/scenarios/test_frequency.py`; zmiana `protocol.py`.

**Interfejsy:** `FrequencyChange(routes: tuple[str, ...], mode: str, every: int = 4, start_s: int = 18000, end_s: int = 82800, min_turnaround_s: int = 360)` w `protocol.py`; `Variant.frequency: FrequencyChange | None = None`. `change_timetable(net: Network, change: FrequencyChange) -> tuple[Network, pd.DataFrame]` zwraca nową sieć i lineage. `variant_plan(net: Network) -> pd.DataFrame` zwraca pełny schemat planu M4, włącznie z następnym przystankiem, pozycją i poprzednikiem.

- [x] Napisać `test_thin_preserves_endpoints_and_other_patterns`, `test_insert_shifts_all_stops_both_directions`, `test_stable_ids_and_collision`, `test_no_mutation_and_valid_offsets`: usunięty jest czwarty wewnętrzny kurs, nowy odjazd leży w połowie czwartej dodatniej przerwy, wszystkie jego czasy przesunięte jednakowo, źródłowe ramki identyczne; duplikaty ID są odrzucane.
- [x] Uruchomić `uv run pytest tests/scenarios/test_frequency.py -q`; potwierdzić RED z powodu brakującej funkcjonalności.
- [x] Zaimplementować interfejsy i walidację YAML. Tryby `control`, `thin`, `insert`; odrzucić łączenie S3 z szokiem, zmianą rezerwy lub parametrów w jednym wariancie. Kolejność stabilna po czasie i `trip_id`; przerwa o długości zero nie kwalifikuje się do wstawienia. Lineage zawiera `trip_id`, `source_trip_id`, akcję i przesunięcie w sekundach, także rekordy usunięte.
- [x] Uruchomić ten sam plik oraz testy protokołu; potwierdzić GREEN i zgodność schematu `variant_plan` z wejściem `score_replication`.

### Task 2: Wykonalne obiegi i zasoby

**Pliki:** nowe `frequency_blocks.py`, `tests/scenarios/test_frequency_blocks.py`; zmiana `frequency.py`.

**Interfejsy:** `rebuild_blocks(original: Network, changed: Network, change: FrequencyChange, scope: tuple[str, ...]) -> tuple[Network, pd.DataFrame]`; `resource_summary(net: Network, routes: tuple[str, ...]) -> pd.DataFrame`. W `frequency.py`: `FrequencyPlan(network: Network, plan: pd.DataFrame, lineage: pd.DataFrame, audit: pd.DataFrame, resources: pd.DataFrame)` i `prepare_frequency(net: Network, change: FrequencyChange, scope: tuple[str, ...]) -> FrequencyPlan` łączą zadania 1–2.

- [x] Napisać `test_mixed_block_closure_before_removal`, `test_missing_scope_rejected`, `test_terminal_and_turnaround_constraints`, `test_untouched_blocks_and_deterministic_ties`: usunięcie kursu 179 nie wyłącza z przebudowy innych kursów jego oryginalnego bloku; różne terminale wymuszają nowy pojazd; przerwa 359 s nie pozwala połączyć kursów, 360 s pozwala.
- [x] Uruchomić `uv run pytest tests/scenarios/test_frequency_blocks.py -q` i potwierdzić RED.
- [x] Zaimplementować chronologiczny przydział do najpóźniej gotowego zgodnego pojazdu, ze stabilnym remisem po ID bloku. Przeliczyć powiązania, indeksy i offsety; audyt sprawdza każdy poprzednik, terminal i brak nakładania. Nietknięte bloki zachowują dane logiczne, choć ich globalne offsety mogą się zmienić.
- [x] Dodać `test_resources_use_actual_timetable`: liczebności, odstępy, liczba bloków, szczyt równocześnie trwających kursów oraz suma czasów kursów i zajęcia bloków zgadzają się z ręcznie policzonym przykładem; przedziały czasu półotwarte. Pokazać osobno linię 179 i cały zakres, aby koszt innych linii nie zniknął.
- [x] Uruchomić oba pliki testów częstotliwości; potwierdzić GREEN. Brak kwalifikowanych kursów lub przerw interwencji ma powodować czytelny błąd audytu.

### Task 3: Wspólne losowania i symulacja różnych sieci

**Pliki:** nowe `frequency_noise.py`, `tests/scenarios/test_frequency_noise.py`; zmiana `inputs.py`, `interventions.py`.

**Interfejsy:** `remap_frequency_noise(original: Network, target: Network, noise: Noise, model: ModelParams, seed: int) -> Noise`. `ScenarioInputs.frequency: dict[tuple[str, str], FrequencyPlan]` ma domyślnie pusty słownik; klucze to dzień ISO i nazwa wariantu. Przygotowanie raz w `load_scenario_inputs`; istniejące `simulate_pair` wybiera sieć i selekcję właściwą wariantowi.

- [x] Napisać `test_existing_noise_survives_insert_delete_reorder`, `test_new_trip_noise_is_independent_and_repeatable`, `test_identity_noise_and_events`, `test_service_seconds_and_horizon`: istniejące `delta` i `eta` są dokładnie równe po ID, wspólne `e_d` i `u` zachowane; syntetyczna eta nie jest kopią wzorca; powtórzenie daje identyczny wynik. Poprawne sekundy po północy przechodzą, wyjście poza bazowy horyzont nie przechodzi.
- [x] Uruchomić `uv run pytest tests/scenarios/test_frequency_noise.py -q`; potwierdzić RED.
- [x] Zaimplementować mapowanie `trip_id` i `(trip_id, stop_sequence)`. Nowe strumienie wyprowadzać ze stabilnego SHA-256, seeda dnia, ID kursu i rodzaju szumu; korzystać z rozstrzygniętych lokalnych parametrów, bez wbudowanego losowego `hash()`. Sprawdzać także zgodność segmentów i siatki `u`.
- [x] Zintegrować granice i kolejność przebiegu dla każdej sieci, z bankiem calib i stabilnym kluczem oryginalnego poprzednika. Kontrola bez zmiany topologii jest testem tożsamości, ale `reblock_control` może zmieniać opóźnienia i nie podlega temu założeniu.
- [x] Uruchomić wszystkie `tests/scenarios` i testy symulatora; potwierdzić GREEN. Dopuszczać udokumentowaną tolerancję sum zmiennoprzecinkowych dla wyników po zmianie kolejności, nigdy dla samych kopiowanych losowań.

### Task 4: Archiwizacja planów i bezpieczne wznowienie

**Pliki:** zmiana `runner.py`, `inputs.py`, istniejących testów runnera; nowy `tests/scenarios/test_frequency_artifacts.py`.

**Interfejsy:** `read_variant_plan(output: Path, day: str, variant: str) -> pd.DataFrame` w `runner.py`; dla S1/S2 korzysta z dotychczasowego planu, dla S3 z archiwum wariantu po weryfikacji snapshotu. `protocol_record` pomija puste pola S3 w starych protokołach. Fingerprint planu obejmuje wartości, indeks, nazwy kolumn i typy; zapisany plik ma ponadto SHA-256.

- [x] Napisać `test_variant_plans_archived_once`, `test_resume_rejects_changed_plan`, `test_report_rejects_replaced_valid_parquet`, `test_s1_s2_protocol_compatibility`: inne liczby zdarzeń mają inne plany, poprawny plik Parquet o innej zawartości jest odrzucany, stary zapis protokołu nie dostaje pustych nowych pól.
- [x] Uruchomić `uv run pytest tests/scenarios/test_frequency_artifacts.py -q`; potwierdzić RED.
- [x] Włączyć plany, lineage, audyt i zasoby do snapshotu wejść pod `plans/<day>/<variant>.parquet` i odpowiadającymi ścieżkami tabel pomocniczych. Do tożsamości uruchomienia dodać fingerprinty wszystkich planów i wersję zasad CRN; nie przepisywać planów przy każdej replikacji.
- [x] Przeprowadzić mały przebieg, wznowić go bez nowych partycji, następnie sprawdzić odmowę po zmianie wejścia; uruchomić testy runnera i artefaktów do GREEN.

### Task 5: Dwa punkty odniesienia i raport S3

**Pliki:** nowe `frequency_report.py`, `tests/scenarios/test_frequency_report.py`; zmiana `protocol.py`, `report.py`, `uncertainty.py` i ich testów.

**Interfejsy:** `ScenarioProtocol.references: tuple[str, ...] = ("baseline",)`; `summarize_effects(metrics, protocol)` obsługuje jawne referencje. Dla S3 tabela zawiera kolumnę `reference`; dla dotychczasowych pojedynczych porównań zachować obecny schemat. `render_frequency_figures(run: Path, protocol: ScenarioProtocol, analysis: Path) -> dict[str, Path]` zwraca ścieżki wykresów wykorzystywane przez raport.

- [x] Napisać `test_each_variant_scored_on_own_plan`, `test_two_references_and_equal_day_weights`, `test_missing_support_preserves_nan`: różne liczby zdarzeń są prawidłowe przy własnych planach, zgubione zdarzenie we własnym planie jest błędem, stały sparowany efekt +5 daje CI [5,5], brak wsparcia dnia nie powoduje niejawnego przeważenia pozostałych dni.
- [x] Uruchomić `uv run pytest tests/scenarios/test_frequency_report.py -q`; potwierdzić RED.
- [x] Zmienić ocenę na `read_variant_plan` i porównania sparowanych skalarów z identyczną siatką dni/replikacji. Nie liczyć efektu referencji względem niej samej. Główne wykresy odnoszą `fewer`/`more` do kontroli, osobna tabela pokazuje efekty względem GTFS.
- [x] Zaimplementować raport rzeczywistych kursów i headwayów, mediany/p90, sigma_e i W, kosztu zasobów i wpływu na pozostałe linie. Wykresy: odstępy rozkładowe, zajęcie bloków i efekty W/opóźnienia z CI. Podpisać ograniczenia modelu i odróżnić liczbę bloków od optimum floty.
- [x] Uruchomić testy raportu, niepewności i wszystkich scenariuszy; potwierdzić GREEN i ręcznie sprawdzić jeden mały wygenerowany HTML wraz ze zgodnością liczb z CSV.

### Task 6: Rzeczywiste eksperymenty, dokumentacja i przegląd

**Pliki:** nowe `configs/scenarios/s3-frequency.yaml`; zmiana `docs/model/SCENARIUSZE.md`, `docs/results/WYNIKI_M5.md`, `docs/milestones/M5_scenariusze.md`, `docs/DZIENNIK.md`. Opcjonalny szerszy protokół `configs/scenarios/s3-frequency-network27.yaml` dopiero po pomiarze smoke.

- [x] Zapisać protokół czterech wariantów dla sześciu linii z S2, rejestru `m4-scaleout-v2/registries/batch-017` i snapshotu `m3-a-corridor-v2`; jawne referencje `baseline`, `reblock_control`. Seed bazowy 405, dni 06/08/14.10, N=30. Osobna tymczasowa kopia smoke z N=1 i `smoke: true`, bez nadpisywania właściwego protokołu.
- [x] Uruchomić `uv run run-scenarios --scenario configs/scenarios/s3-frequency.yaml --output data/processed/scenarios/m5-s3-corridor-v1 --stage audit`; wymagany audyt OK, pełne domknięcie obiegów i brak naruszeń horyzontu. Następnie smoke przez istniejące CLI na osobnym katalogu; zapisać czas, liczby kursów i audyt bloków przed analizą efektów.
- [x] Uruchomić pełny korytarz przez `--stage all`, bez zmiany interwencji po wynikach. Szersze 27 linii wykonać tylko gdy pomiar smoke przewiduje czas pełnego przebiegu ≤20 min; decyzję i estymację zapisać przed analizą efektów. Dla 27 linii użyć zakresu z S2 network27, tego samego seeda 405 i czterech wariantów. Wyższy koszt oznacza jawnie odłożony eksperyment, nie brak ukończenia głównego S3.
- [x] Zweryfikować 90 pełnych sparowanych replikacji i 360 przebiegów głównego zakresu, SHA wszystkich partycji, osobne plany, rzeczywiste procenty zmiany, zasoby oraz zero błędnych poprzedników/kolizji. Zebrać wyniki i ograniczenia; nie interpretować wpływu częstotliwości jako prognozy zmiany popytu ani jako efektu samej częstotliwości względem oryginalnych obiegów.
- [x] Uruchomić `uv run pytest` oraz `uv run ruff check src tests` na bieżącej bazie zawierającej nowe testy mapy miasta z PR #58. Zapisać aktualną liczbę testów i wynik; wcześniejsze 446 nie jest oczekiwaniem dla nowej bazy.
- [x] Wykonać jeden świeży przegląd całej zmiany zgodnie z `superpowers:requesting-code-review`, naprawić potwierdzone uwagi i powtórzyć adekwatne sprawdzenia.
- [x] Uzupełnić wyniki, instrukcje odtwarzania i rzeczywiście ukończone punkty S3; dodać własny wpis na górze dziennika, z autorem z `git config user.name`, bez zmiany cudzych wpisów. Pokazać status i diff zakresu; zakończyć bez commita, pusha ani PR do osobnego polecenia.

## Samoprzegląd planu

Pokrycie: interwencja i lineage — zadanie 1; domknięcie, obiegi i koszt — 2; CRN i horyzont — 3; tożsamość i resume — 4; własne plany, referencje i CI — 5; dane rzeczywiste, regresje, dokumentacja — 6. Pięć ryzyk z Review Focus ma przypisane testy. Nazwy i typy interfejsów są wspólne między zadaniami; schematy S1/S2 zachowują domyślne zachowanie. Plan zaakceptowany przez użytkownika 22.10.2026; zadania 1–6 wykonane, oba zakresy N=30 sprawdzone, wyniki i dokumentacja zapisane. Po ukończeniu implementacji użytkownik zlecił commit, push i otwarcie PR do main (22.10.2026).
