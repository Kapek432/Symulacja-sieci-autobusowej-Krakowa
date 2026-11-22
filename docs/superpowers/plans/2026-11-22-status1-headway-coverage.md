# Analiza pokrycia statusem 1 - plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Zrealizować #21 na lokalnych danych, z testami i powtarzalnymi wynikami.

**Architecture:** Czyste funkcje analityczne ustalają pary na pełnym rozkładzie i dołączają obserwacje. Osobne CLI czyta surowe partycje po pliku, publikuje tabele i wykresy oraz manifest wejść; raport w repo wyjaśnia wyniki i ograniczenia.

**Tech Stack:** Python, pandas, matplotlib, PyYAML, pytest, Ruff; istniejące GTFS i normalizacja obserwacji.

**Spec:** `docs/superpowers/specs/2026-11-22-status1-headway-coverage-design.md`.

## Global Constraints

- Kod w `src/krakbus/`, progi w `configs/config.yaml`; `uv run`, polskie docstringi Google i `logging`.
- Nie zmieniać danych wejściowych, modelu, splitu ani `TEMAT.md`; nie dodawać `data/` do Git.
- Każdy akapit Markdown pozostaje w jednej fizycznej linii.

## Review Focus

- Brakujący środkowy kurs nie może zmieniać rozkładowego poprzednika; test w zadaniu 1.
- Wyłączenie końca trasy, powtarzanego słupka lub remisu nie może sklejać par; test w zadaniu 1.
- Udział raportów statusu 1 nie jest pokryciem przyjazdów ani niezależną prawdą o ruchu; sprawdzić etykiety i wnioski zadania 3.
- Brak pliku/dnia i puste dane nie mogą dawać pozornego udanego pełnego raportu; test w zadaniu 2.
- Raport musi identyfikować dokładnie odczytane dane i użyty kod; test manifestu w zadaniu 2.

## Zadanie 1: Pary rozkładowe i diagnostyka obserwacji

**Files:** `src/krakbus/observed/headway_coverage.py`, `tests/observed/test_headway_coverage.py`.

**Interfaces:** `coverage_visits(plan, events, reports, *, day_start, start_s, end_s, window_s, headway_bins_s)` zwraca tabelę kandydatów par; `observed_gaps(visits)` wyznacza odstępy dostępnych przyjazdów; `summarize_coverage(visits, by)` podaje liczniki i mianowniki agregacji.

- [x] Napisać testy brakującego środkowego kursu, złej jakości, duplikatów raportów, separacji kierunków, powtarzanych słupków, granic tras i remisów; uruchomić `uv run pytest tests/observed/test_headway_coverage.py -q` i potwierdzić brak implementacji.
- [x] Zaimplementować rdzeń, wykorzystując `normalize(events, "obs")` oraz rozkład wszystkich aktywnych kursów dnia.
- [x] Potwierdzić przejście testów oraz sensowne mianowniki i brak imputacji.

## Zadanie 2: Odczyt, CLI i publikacja

**Files:** `src/krakbus/observed/coverage_audit.py`, `tests/observed/test_coverage_audit.py`, `configs/config.yaml`, `pyproject.toml`.

**Interfaces:** `run_audit(config_path, output, days=None, routes=None)` czyta pełne dni i zapisuje `visits.parquet`, `observed_gaps.parquet`, agregaty CSV, trzy PNG i manifest JSON; CLI `audit-headway-coverage`.

- [x] Napisać i uruchomić testy ścisłego wyboru dni, brakujących wejść i pełnego małego przebiegu z prawdziwymi Parquetami/GTFS; początkowo oczekiwany brak implementacji.
- [x] Zaimplementować przetwarzanie po dniu, deduplikację raportów także pomiędzy plikami oraz hashe wejść i wyjść.
- [x] Potwierdzić przejście testów, obecność liczników na każdy dzień oraz zgodność manifestu z plikami.

## Zadanie 3: Wyniki, dokumentacja i weryfikacja

**Files:** `docs/data/POKRYCIE_STATUSU_1.md`, `docs/data/README.md`, `docs/milestones/M1_dane.md`, `docs/DZIENNIK.md`, `docs/benchmarks/`, `docs/images/`.

- [x] Uruchomić CLI na lokalnych pełnych dniach roboczych; sprawdzić liczniki, hashe oraz wykresy.
- [x] Zapisać niewielkie podsumowanie i figury poza `data/`, opisać mianowniki, zakres i ograniczenia, zaznaczyć #21 w M1 oraz dopisać wpis dziennika. Dodano powtarzalny publikator w `tools/reports/publish_headway_coverage.py`.
- [x] Uruchomić `uv run pytest`, `uv run ruff check src tests`, `uv run ruff format --check src` oraz kontrolę formatowania zmienionych testów; oczekiwane przejście wszystkich kontroli.
- [x] Wykonać niezależny przegląd kodu i metodologii, poprawić potwierdzone istotne usterki i zostawić zmiany do przeglądu użytkownika.

## Wynik wykonania

987 testów pełnego zestawu i 16 testów audytu przeszło. Oba ustalenia niezależnego przeglądu odtworzono w testach przed poprawką: wyprzedzenie nie jest brakiem obserwacji, a zmiana kodu w trakcie przebiegu blokuje publikację. Wersja v3 używa kontroli SHA przed/po i zawiera końcowe figury po ocenie wizualnej. [Wyniki i odtworzenie](../../data/POKRYCIE_STATUSU_1.md). Implementacja pozostała lokalna na osobnym branchu, bez publikowania PR i bez zmian danych wejściowych.
