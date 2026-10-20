# M4 Validation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Odtwarzalna ocena M3 na niewidzianych dniach i liniach, baseline'y i ablacje, ocena korytarza oraz rozszerzenie kalibracji do >=50% zdarzeń sieci.

**Architecture:** Pakiet `krakbus.validation` obsługuje protokół, predykcje, metryki i artefakty jednego eksperymentu. Korzysta z istniejących snapshotów, sieci, banku warunków brzegowych i silników M3. Kolejne etapy czytają niezmienne wyniki poprzedników; nie ma zależności od zmiennego aktywnego rejestru.

**Tech Stack:** Python >=3.14, pandas, NumPy, PyArrow, istniejące SciPy/SimPy/Optuna, matplotlib, pytest, Ruff; pydeck do mapy korytarza.

**Spec:** [2026-10-20-m4-validation-design.md](../specs/2026-10-20-m4-validation-design.md), zatwierdzona przez użytkownika.

## Global Constraints

- Calib: 05/07/09/12/13.10.2026; valid: 06/08/14.10.2026. Nie przenosić chronionego valid do calib.
- LOO: 123/138/139/194/494/704. Oryginalne prognozy i global/group pozostają niezmienne.
- Główna ocena losuje `e_d`; wariant oszacowany z valid jest wyłącznie diagnostyką warunkową.
- Wszystkie modele mają wspólne ustalone wsparcie; brak wymaganej predykcji przerywa porównanie.
- Bootstrap losuje całe dni, a nie zdarzenia. Trzy dni dają ograniczoną wiarygodność CI.
- Pokrycie >=50% oznacza udział poprawnych zdarzeń calib z zaakceptowanym modelem route-level, bez zaliczania fallback grupowego.
- Gamma=0 dopuszcza `fast`; gamma>0 wymaga obsługującego interakcje silnika.
- Kod w `src/krakbus/`, progi w `configs/config.yaml`, logging zamiast print, polecenia przez `uv run`.
- Nie zmieniać `TEMAT.md`, nie commitować `data/`, nie zmieniać oryginalnego szablonu AGH.
- Każdy ukończony etap aktualizuje dziennik i odpowiednie checkboxy milestone'u. Commity tylko na żądanie użytkownika, jawne ścieżki, temat `(feat|fix|docs|style|chore) opis`, bez stopek AI.

## Review Focus

- To samo `trip_id` w różnych dniach: łączenie i losowania zachowują `service_date` (testy zadania 1 i 3).
- Nieaktywna linia lub pusta kohorta weekendowa: jawny status, bez zerowej metryki i bez awarii całej oceny (zadania 1 i 8).
- AR o zerowej wariancji albo empiryczna grupa bez próbek: deterministyczny fallback, bez NaN w predykcji (zadanie 4).
- Zmieniony plik route-level lub przerwanie zapisu: wznowienie odmawia użycia starego manifestu; niepełna partycja nie trafia do raportu (zadanie 2).
- Rozcięty blok i odmienna kolejność wierszy: ablacja nie zmienia losowań niepowiązanych składników (zadanie 5).

## Struktura i kontrakty

Nowe pliki `src/krakbus/validation/`: `protocol.py` (ustawienia i role), `inputs.py`
(zweryfikowane tabele), `artifacts.py` (manifest i wznowienie), `metrics.py`,
`uncertainty.py`, `predict.py`, `baselines.py`, `ablations.py`, `blocks.py`,
`scaleout.py`, `report.py`, `cli.py`, `__init__.py`. Testy w `tests/validation/`.
Nie tworzyć pustych modułów z wyprzedzeniem: każdy powstaje z zadaniem, które go używa.

Wspólne typy w `protocol.py` i `inputs.py`:

- `Protocol`: frozen dataclass z `schema_version`, `seeds`, `bootstrap_seed`,
  `bootstrap_resamples`, `confidence`, `min_n`, `min_training_n`, `window_s`,
  `coverage_target`, `cohorts`, `routes`, `variants`, `model_mode`.
- `Inputs`: dataclass z `split: dict`, `networks: dict[str, Network]`, `plan`,
  `observed`, `training: pd.DataFrame`, `registry: ModelRegistry`,
  `boundary: EmpiricalBoundary`, `fingerprints: dict`, `statuses: pd.DataFrame`.
- Tabele prognoz: klucz `service_date, trip_id, stop_sequence`, kolumny zgodne
  z `SIM_COLUMNS`, dodatkowo `replication`, `variant`, `cohort`, `model_mode`.
- Wyniki metryk: `service_date, route_id, variant, cohort, model_mode, metric,
  value, n, status`; krzywe dodatkowo direction/position_bin/hour/replication.
- `model_mode`: `temporal_route`, `spatial_loo`, `post_route_fit`. Nie scalać
  trybów lub kohort w jednej średniej.

## Przygotowanie wykonania

- [ ] Po akceptacji planu zastosować skill `using-git-worktrees`, sprawdzić
  aktualny root/status i załączone worktree; wybrać izolowane miejsce pracy
  bez utraty trzech roboczych dokumentów M4 i wpisów dziennika. Gałąź
  `feature/m4-validation`, zgodnie z preferencją użytkownika. Nie przełączać
  otwartego projektu Unity na inne pliki i nie odrzucać cudzych zmian.
- [ ] Użyć wybranej metody wykonania oraz skilli wymaganych przez nią do testów
  i weryfikacji. Nie tworzyć commitów ani PR bez polecenia użytkownika.

## Task 1: Protokół i wejścia bez przecieku

**Pliki:** nowe `protocol.py`, `inputs.py`, `tests/validation/test_inputs.py`;
modyfikacja `configs/config.yaml`; wykorzystanie `calib/split.py`, `snapshot.py`,
`leave_line_out.py:plan_frame/check_schedule`, `registry.py` bez zmiany ich semantyki.

**Interfejsy:** `load_protocol(config: Path) -> Protocol`;
`load_inputs(snapshot: Path, registry: Path, protocol: Protocol) -> Inputs`.

- [ ] Dodać testy `test_refuses_valid_in_training`, `test_refuses_changed_gtfs`,
  `test_keys_include_service_date`, `test_inactive_route_has_status`: odpowiednio
  ValueError; ValueError przy przesunięciu arr_s; dwa zdarzenia o tym samym trip_id
  w dwóch dniach pozostają odrębne; status inactive i brak udawanej metryki.
- [ ] Uruchomić `uv run pytest tests/validation/test_inputs.py -q`; oczekiwany RED
  z powodu brakujących interfejsów. Po implementacji ten sam zestaw ma przejść.
- [ ] Dodać sekcję `validation` z seeds `[404,505,606,707,808,909,1010,1111,1212,1313]`,
  bootstrap_seed 1421, bootstrap_resamples 1000, confidence 0.95, min_n 10,
  min_training_n 30, window_s 7200, coverage_target 0.5 i workers 3.
  Protokół zapisuje wartości, nie odwołuje się do później edytowanego configu.
- [ ] Zaimplementować kontrolę snapshotów/GTFS, rozdział calib/valid/OOT/weekend/special,
  freeze LOO i normalizację poprawnych obserwacji. Bank brzegowy budować tylko
  z calib; w spatial_loo wykluczyć wszystkie sześć chronionych linii.
- [ ] GREEN oraz `uv run ruff check src/krakbus/validation tests/validation`.

## Task 2: Niezmienne uruchomienia i CLI

**Pliki:** nowe `artifacts.py`, `cli.py`, `tests/validation/test_artifacts.py`;
modyfikacja `pyproject.toml`, `docs/KALIBRACJA.md`.

**Interfejsy:** `open_run(output: Path, identity: dict, *, resume: bool) -> dict`;
`write_partition(output: Path, key: str, tables: dict[str, pd.DataFrame]) -> Path`;
`completed_partition(output: Path, key: str) -> bool`; `main(argv=None)`.

- [ ] Testy `test_resume_refuses_changed_route_yaml`, `test_partial_write_not_complete`,
  `test_resume_verifies_partition_sha`, `test_existing_run_requires_resume`.
  Zmiana pojedynczego bajtu i brak znacznika kompletności muszą blokować odczyt.
- [ ] RED: `uv run pytest tests/validation/test_artifacts.py -q`.
- [ ] Zaimplementować staging i atomowe publikowanie partycji, SHA wszystkich źródeł
  i produktów oraz raport końcowy tylko z kompletnych zadań. Tożsamość obejmuje
  snapshot, protokół, wszystkie używane modele, kod oraz wersje bibliotek.
- [ ] Zarejestrować `validate-model = krakbus.validation.cli:main` z argumentami
  `--snapshot`, `--registry`, `--output`, `--config`, `--resume`, `--stage`
  (`audit`, `predict`, `compare`, `blocks`, `scaleout`, `report`, `all`).
  Niedostępny etap odmawia wykonania; `audit` już teraz działa bez predykcji.
- [ ] GREEN; sprawdzić `uv run validate-model --help` i audit rzeczywistego snapshotu
  przez CLI. Dokładną ścieżkę zweryfikowanego snapshotu zapisać w wyniku audytu.

## Task 3: Predykcje M3 i metryki na wspólnym wsparciu

**Pliki:** nowe `predict.py`, `metrics.py`, `uncertainty.py`,
`tests/validation/test_predictions.py`, `test_metrics.py`, `test_uncertainty.py`.

**Interfejsy:** `predict_des(inputs: Inputs, protocol: Protocol, *, variant: str) -> pd.DataFrame`;
`score(plan: pd.DataFrame, observed: pd.DataFrame, predictions: pd.DataFrame,
protocol: Protocol) -> dict[str, pd.DataFrame]`;
`summarize_days(metrics: pd.DataFrame, protocol: Protocol) -> pd.DataFrame`.

- [ ] Testy `test_rmse_uses_replication_mean` (obs [0,10], średnia predykcji [0,0]
  daje sqrt(50)), `test_missing_prediction_refused`, `test_no_false_predecessor_across_days`,
  `test_bootstrap_samples_whole_paired_days`, `test_undefined_correlation_is_missing`.
- [ ] RED: `uv run pytest tests/validation/test_predictions.py tests/validation/test_metrics.py tests/validation/test_uncertainty.py -q`.
- [ ] Adapter spatial_loo czyta wyłącznie zamrożone events/plan i weryfikuje SHA.
  Temporal DES korzysta z `simulate` i banku calib; niczego nie fituje.
  Nie nadpisywać starszych kontraktów runtime ani ich hashy po zmianie kodu.
- [ ] Reużyć `loo_metrics.compare_events/headway_pairs/slopes`; uzupełnić korelacje
  opóźnień kolejnych kursów i wykres pętli reserve vs transfer. Wspólny predecessor
  pochodzi z pełnego GTFS, a nie z odfiltrowanych obserwacji. N i status zawsze jawne.
- [ ] W uncertainty bootstrapować sparowane dzienne średnie i różnice modeli,
  raportować 2.5/97.5 percentyl oraz n_days i ostrzeżenie przy n_days<5.
  Oddzielnie podać MC SD per dzień. Wynik ważony zdarzeniami ma osobną etykietę.
- [ ] GREEN; uruchomić `predict/compare` dla temporal i spatial_loo na istniejących valid.
  Wyniki to kontrola przebiegu, bez wyboru modelu na podstawie uzyskanego rankingu.

## Task 4: Trzy baseline'y trenowane wyłącznie na calib

**Pliki:** nowe `baselines.py`, `tests/validation/test_baselines.py`; podłączenie w CLI.

**Interfejsy:** `fit_baselines(training: pd.DataFrame, assignments: dict,
protocol: Protocol) -> dict`;
`predict_baseline(fitted: dict, name: str, inputs: Inputs, protocol: Protocol) -> pd.DataFrame`.

- [ ] Testy `test_schedule_delay_zero`, `test_training_excludes_loo`,
  `test_ar_does_not_read_observed_valid`, `test_constant_ar_is_finite`,
  `test_empirical_empty_group_uses_recorded_fallback`.
  Zmiana wszystkich opóźnień valid nie może zmienić prognoz baseline'ów.
- [ ] RED: `uv run pytest tests/validation/test_baselines.py -q`.
- [ ] Rozkład zwraca zero. AR(1) z wyrazem wolnym dopasować LS na sąsiednich
  poprawnych parach calib, phi ograniczyć do [-0.99,0.99], reszty losować z calib.
  Przy stałym x: phi=0, intercept=średnia y; przy n<30 użyć grupy, potem pooled.
  Generować rekurencyjnie, bez teacher forcing na valid; początek z banku calib.
- [ ] Empiryczny generuje przyrosty opóźnienia z poolingiem route/segment/hour →
  route/hour → group/hour → pooled/hour → pooled (min 30; końcowy pooled wymaga
  niepustej próby). Dla nowej linii nie wolno sięgać do jej danych valid.
  Zapisać fitted tables, zakres dni i fallback każdej predykcji.
- [ ] GREEN, następnie porównać trzy baseline'y i M3 na wspólnych valid i wsparciu.

## Task 5: Ablacje i diagnostyka efektu dnia

**Pliki:** nowe `ablations.py`, `tests/validation/test_ablations.py`;
modyfikacja adaptera `predict.py`, bez przebudowy istniejących silników.

**Interfejsy:** `transform_network(net: Network, variant: str) -> Network`;
`transform_noise(noise: Noise, variant: str, *, day_effect: float | None = None) -> Noise`;
`estimate_day_effect(training_model: SimConfig, plan: pd.DataFrame,
observed: pd.DataFrame) -> pd.DataFrame` (dzień, e_d, n, status).

- [ ] Testy `test_without_chains_cuts_all`, `test_cross_route_cut_keeps_same_route`,
  `test_ablation_keeps_other_noise`, `test_row_permutation_preserves_noise_by_key`,
  `test_gamma_zero_ablation_is_identity`, `test_day_effect_override_is_conditional`.
- [ ] RED: `uv run pytest tests/validation/test_ablations.py -q`.
- [ ] Losować Noise na oryginalnej sieci, zmieniać wyłącznie wybrany składnik,
  a potem przekazać go do istniejących boundary/engine/to_events. Rozcinając bloki,
  zachować tożsamość tripów/segmentów i poprawić prev/next zgodnie ze strukturą
  Network. Nie przeliczać pozostałych losowań na nowej kolejności wierszy.
- [ ] Estymator A używa średniej reszt przyrostów arr_delay na kolejnych dobrych
  odcinkach po odjęciu zamrożonego dryfu; zapisuje liczebność i brak danych,
  nie zmienia gamma/u/eta. Wyniki A nie wchodzą do rankingu głównego B.
- [ ] Dodatnie warianty interakcji czytać z ukończonych artefaktów M3; jeśli nie
  ma zgodnego artefaktu, odmówić porównania z opisem źródła problemu. Nigdy nie
  dorabiać gamma na valid. GREEN i pełna tabela ablacji na valid.

## Task 6: Korytarz i zależności przez bloki

**Pliki:** nowe `blocks.py`, `tests/validation/test_blocks.py`; adapter city w `predict.py`.

**Interfejsy:** `select_pairs(training_networks: dict, training: pd.DataFrame,
protocol: Protocol) -> pd.DataFrame`;
`score_pairs(pairs: pd.DataFrame, plan: pd.DataFrame, events: pd.DataFrame,
protocol: Protocol) -> pd.DataFrame`.

- [ ] Testy `test_shared_segment_pair_is_not_block_only`, `test_pair_selection_ignores_valid`,
  `test_no_eligible_controls_has_status`, `test_window_alignment_is_day_local`.
- [ ] RED: `uv run pytest tests/validation/test_blocks.py -q`.
- [ ] Z GTFS calib utworzyć osobne relacje shared_segment i cross_route_block.
  Dla par block_only wybierać do 5 kontrolnych par bez obu relacji, z częstością
  każdej linii w granicach ±20%; wybór deterministyczny seedem bootstrap_seed.
  Te wartości dodać do validation w configu. Brak par to wynik, nie korelacja 0.
- [ ] Korelować średnie opóźnienia linii w odpowiadających oknach 7200 s po dniu;
  raportować N okien, korelacje, sparowane różnice i CI dni dla obs/city/ablacji.
  Sprawdzić transfer na blokach i korelacje na wspólnych odcinkach poza korytarzem.
- [ ] GREEN; uruchomić pełny korytarz 179/169/174/173/144/124 (+aktywna 608)
  i city dla valid. Brak zaniku korelacji po rozcięciu bloków zapisać jako wynik.

## Task 7: Batche per linia i coverage sieci

**Pliki:** nowe `scaleout.py`, `tests/validation/test_scaleout.py`; istniejące API
`calib.batch.calibrate(snapshot, registry_path, routes, output, config, resume=...)`.

**Interfejsy:** `rank_routes(training: pd.DataFrame, target: float) -> pd.DataFrame`;
`build_registry(base: Path, route_artifacts: list[Path], output: Path) -> Path`;
`coverage(training: pd.DataFrame, registry: Path) -> pd.DataFrame`.

- [ ] Testy `test_group_fallback_not_counted_as_calibrated`, `test_ranking_uses_only_calib`,
  `test_route_publish_refuses_wrong_global_hash`, `test_loo_freeze_before_batch`.
- [ ] RED: `uv run pytest tests/validation/test_scaleout.py -q`.
- [ ] Ranking po liczbie dobrych zdarzeń calib, remis route_id leksykograficznie.
  Sprawdzić provenance sześciu istniejących route YAML. Nowy rejestr do uruchomienia
  składać w katalogu artefaktu, zachowując global/groups i SHA źródeł; nie publikować
  automatycznie do aktywnego configs/calib/routes.
- [ ] Uruchomić batch 2 dla brakujących/poprawianych modeli korytarza, potem batch 3
  sześciu LOO i kolejne linie rankingu do coverage>=0.5. Użyć obecnego budżetu
  calibration.batch z configu, zapisać go przed fitowaniem; nie zwiększać go na valid.
  Przy failed/low_n kontynuować ranking, jawnie raportując przyczynę i czas.
- [ ] GREEN; eksport CSV statuses/n_good/share/source i smoke pełnej doby city.
  Ocenę temporal modeli po fitowaniu raportować jako post_route_fit, nie spatial_loo.

## Task 8: Aktualizacja oceny, wykresy i instrukcja użytkownika

**Pliki:** nowe `report.py`, `tests/validation/test_report.py`, `docs/WALIDACJA.md`,
`docs/WYNIKI_M4.md`; użycie `viz/marey.py` i `viz/layers.py`; pydeck jako opcjonalna
grupa zależności `visualization` w pyproject i odpowiednia aktualizacja uv.lock.

**Interfejsy:** `render_report(run: Path, output: Path) -> Path` (samowystarczalny
raport z tabelami CSV/parquet, PNG i mapą HTML, zapis atomowy).

- [ ] Testy `test_report_refuses_incomplete_run`, `test_cohorts_never_averaged_together`,
  `test_empty_cohort_is_unavailable`, `test_report_links_relative_artifacts`.
- [ ] RED: `uv run pytest tests/validation/test_report.py -q`.
- [ ] Wygenerować RMSE/KS/tails, sigma_e po pozycji i godzinie, pętle, Marey real/sim,
  block-only/control, coverage i mapę pydeck z różnicami obs/sim po odcinku/oknie.
  Mapa jest opisem zależności, bez twierdzenia o dowodzie przyczynowości.
  Obejrzeć rzeczywiste PNG i HTML; testy sprawdzają treść/liczby, nie snapshot wyglądu.
- [ ] Udokumentować działające `validate-model` oraz odświeżenie snapshotu przez
  prepare-calibration. Wykonać przykład na lokalnych danych; nowe dni automatycznie
  osobno jako OOT, weekendy/special jako osobne kohorty. Nie pobierać ani nie
  deklarować nieistniejących dni jako ukończonej walidacji.
- [ ] GREEN; zapisać w WYNIKI_M4 rzeczywiste run-id, komendy, liczby, CI, ograniczenia
  i odnośniki do artefaktów, bez ręcznego przepisywania danych do wykresów.

## Task 9: Draft AGH i odbiór całego M4

**Pliki:** nowy projekt `docs/raport/` z `main.tex` i lokalnymi plikami stylu,
bibliografii, rozdziałów; modyfikacje `docs/DZIENNIK.md`, `docs/milestones/M4_walidacja.md`,
`docs/milestones/N_siec_krakow.md`, `docs/milestones/M7_raport.md`.

**Interfejs:** raport czyta identyfikowany eksport figur z zadania 8; w Git są
źródła, a generowane figury mają instrukcję odtworzenia i sprawdzone ścieżki.

- [ ] Przeczytać skill `pdf:pdf` przy renderowaniu i ocenie PDF. Przez
  create_latex_project utworzyć dedykowane docs/raport i przenieść kopię szablonu
  na osiem rozdziałów: cel, problem/literatura, dane porównawcze, model formalny,
  realizacja praktyczna, rezultaty, dyskusja, podsumowanie. Oryginału nie zmieniać.
- [ ] Napisać faktyczne sekcje danych, modelu, weryfikacji i kalibracji; usunąć
  przykładowe treści i metadane szablonu. Wskazać ograniczenia identyfikowalności,
  trzy dni valid, warunkowy wariant A i rozróżnienie przestrzeń/czas.
- [ ] Skompilować wbudowanym kompilatorem, sprawdzić diagnostykę i wyrenderowane
  strony. Jeśli brak dostępnego kompilatora, zachować źródła i jawnie zgłosić
  brak weryfikacji PDF zamiast deklarować ukończony draft z PDF.
- [ ] Uruchomić `uv run pytest -q`, `uv run ruff check src tests`, `git diff --check`.
  Wykonać CLI audit/compare/report rzeczywistego run i sprawdzić coverage>=0.5,
  kompletność LOO/ablacji/korytarza/city oraz brak zmian frozen SHA.
- [ ] Przejrzeć całą zmianę pod kątem przecieku danych, błędnej agregacji i
  pozornego coverage. Zapisać wyniki przeglądu i naprawić znalezione błędy.
  Zgodnie z wybraną metodą wykonania zlecić niezależny przegląd przed domknięciem.
- [ ] Dziennik i checkboxy uzupełnić tylko na podstawie wyników. Nowe dni OOT
  i special bez danych pozostają jawną zależnością; M5 nie uruchamia się w tym planie.

## Kontrola planu i wykonanie

Pokrycie specyfikacji: wejścia/nowe dni — 1/8; odtwarzalność — 2; metryki/CI/LOO — 3;
baseline'y — 4; diagnostyka i ablacje — 5; korytarz/bloki — 6; sieć — 7;
wizualizacje — 8; sprawozdanie i odbiór — 9. Każdy Review Focus ma nazwany test.
Wszystkie etapy należą do jednego przepływu oceniania i korzystają z tych samych
kontraktów; nie wymagają niezależnych subsystemów ani dodatkowych specyfikacji.

Plan zatwierdzony do wykonania samodzielnego w tym czacie. Implementacja,
eksperymenty dostępnych kohort i końcowy review wykonane; wyniki i odstępstwa
opisują WYNIKI_M4.md, DZIENNIK.md i ledger wykonania. OOT i special bez kompletnych
danych pozostają zależnością, a nie deklarowanym wynikiem.
