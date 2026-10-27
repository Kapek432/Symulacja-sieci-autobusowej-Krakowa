# Tor N: równoległa kolejka linii, profil city, rejestr błędów i retry - plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Zrealizować #22 i #23: równoległe joby per linia z wynikiem niezależnym od ich liczby, zmierzony koszt doby city-wide i joba kalibracji, rejestr błędów z wznowieniem oraz jawny retry w uproszczonej przestrzeni z warm-startem.

**Architecture:** Nowy moduł `validation/queue.py` uruchamia procesy partii z limitem równoległości i publikuje wyniki ściśle w kolejności indeksu; `scaleout_run` używa go zamiast pętli `subprocess.run`. Tryb retry to wariant `RouteSpace` z ustalonymi parametrami i baseline'em z warm-startu (`calib/warm_start.py`), przekazywany procesowi partii jako plik. Pomiary w osobnym module `validation/profile.py`, zapisywane do `docs/benchmarks/`.

**Tech Stack:** Python >=3.14, pandas, NumPy, Optuna, PyYAML, pytest, Ruff; bez nowych zależności (pamięć z `/proc/meminfo`, RSS z `resource`).

**Spec:** [2026-10-27-n-kolejka-retry-design.md](../specs/2026-10-27-n-kolejka-retry-design.md), zatwierdzona 2026-10-27.

## Global Constraints

- Opublikowany rejestr, `route.yaml`, `best.yaml` i `trials.parquet` nie mogą zależeć od `route_jobs` ani od kolejności kończenia procesów.
- `calibration.queue` jest poza tożsamością `open_run`; tożsamość nadal obejmuje `calibration.batch`. `--resume` z inną liczbą jobów jest dozwolone.
- Retry przechodzi przez `require_loo_freeze`, nie nadpisuje istniejących raportów partii, nie czyta dni valid. Wykonuje się tylko na jawne `--retry-failed`.
- Wartości z configu: `route_jobs: auto`, `memory_per_job_gib: 2.0` (do czasu pomiaru), `memory_fraction: 0.7`; retry `free_parameters: [drift.poza, drift.szczyt_rano, drift.szczyt_pop, eta.scale_s, loop.l_min_s]`, `default_trials: 48`, `sampler_seed: 1517`, `min_shared_segments: 3`.
- `auto` = max(1, min(cpu // (`batch.workers` + 1), floor(dostępna_pamięć_GiB * `memory_fraction` / `memory_per_job_gib`))).
- Statusy linii: `ok`, `ok_retry`, `low_n`, `failed`, `crashed`, `inactive`, `not_in_snapshot`, `group_only`, `no_good_arrivals`.
- Lokalna migawka testowa (`local-bench-v1`) nigdy nie trafia do rejestru; benchmarki oznaczają ją jako lokalną i testową.
- Docstringi Google po polsku, `logging` zamiast `print` w `src/`, zwykły `-` zamiast półpauz, akapity Markdown w jednej fizycznej linii. `uv run ruff format src` i formatowanie zmienionych testów.
- Commity w formacie `(feat|fix|docs|chore) opis`, bez stopek AI. Nie commitować `data/`, `.codex/` ani zmian `Lime.mat`/`ShelterGlass.mat`.
- Gałąź `feature/22-23-n-kolejka-retry`.

## Review Focus

- Ctrl+C w trakcie kolejki z kilkoma jobami: wszystkie procesy partii są zatrzymywane, wyjątek przechodzi dalej, `--resume` kontynuuje - zadanie 1 (`test_interrupt_terminates_running_jobs`).
- Wznowienie, gdy część partii ma już raport: partia nie jest liczona ponownie, a publikacja w kolejności działa - zadanie 1 (`test_already_finished_jobs_are_not_relaunched`).
- `--route-jobs 0`, ujemne lub nieliczbowe: odmowa z czytelnym błędem przed startem - zadanie 1 (`test_route_jobs_rejects_invalid_values`).
- Retry linii bez sąsiada i bez linii korytarza w rejestrze: linia dostaje `failed` z przyczyną, pozostałe retry trwają - zadania 4 i 6 (`test_no_source_raises`, `test_retry_records_missing_warm_start_as_failure`).
- Partia z awarią, a potem `--resume`: publikacja wznawia się od tej partii i zachowuje kolejność, stary wpis awarii pozostaje w `failures.jsonl` - zadanie 6 (`test_crash_then_resume_keeps_diagnosis_and_order`).

## Pliki i odpowiedzialności

- `src/krakbus/validation/queue.py` (nowy): harmonogram jobów i dobór `route_jobs`.
- `src/krakbus/calib/batch.py`: zapis awarii linii, tryb retry w `fit_route`, CLI `--warm-start`, `--attempt`.
- `src/krakbus/calib/fit.py`: `RetrySpace`.
- `src/krakbus/calib/warm_start.py` (nowy): odcinki linii z migawki, wybór sąsiada lub mediany korytarza.
- `src/krakbus/validation/scaleout.py`: `route-retry` w weryfikacji, `attempt` w rejestrze, statusy coverage.
- `src/krakbus/validation/scaleout_run.py`: kolejka równoległa, awarie, `failures.jsonl`, `--route-jobs`, `--retry-failed`.
- `src/krakbus/validation/profile.py` (nowy): polecenia `city` i `queue`.
- `configs/config.yaml`: sekcje `calibration.queue` i `calibration.retry`.
- Testy: `tests/validation/test_queue.py` (nowy), `tests/sim/test_batch.py`, `tests/calib/test_warm_start.py` (nowy), `tests/validation/test_scaleout.py`, `tests/validation/test_scaleout_run.py`, `tests/validation/test_profile.py` (nowy).
- Dokumentacja: `docs/model/WALIDACJA.md`, `docs/milestones/N_siec_krakow.md`, `docs/DZIENNIK.md`, `docs/benchmarks/*.json`.

---

### Task 1: Harmonogram jobów i dobór `route_jobs`

**Files:**
- Create: `src/krakbus/validation/queue.py`
- Modify: `configs/config.yaml` (sekcja `calibration`, obok `batch`)
- Test: `tests/validation/test_queue.py`

**Interfaces:**
- Produces:
  - `class Handle(Protocol)`: `poll() -> int | None`, `terminate() -> None`, `wait(timeout: float | None = None) -> int`. `subprocess.Popen` spełnia ten protokół.
  - `@dataclass(frozen=True) class JobResult`: `job: Any`, `returncode: int`, `published: bool`.
  - `run_ordered(jobs: list, route_jobs: int, launch: Callable[[Any], Handle | None], publish: Callable[[Any], bool], *, poll_s: float = 1.0) -> list[JobResult]`. `launch` zwraca `None`, gdy job jest już ukończony (traktowany jak kod 0). `publish(job)` wołane wyłącznie dla kodu 0, w kolejności listy, dopiero po opublikowaniu wszystkich poprzednich; zwraca `False`, gdy nie startować kolejnych jobów. Pierwszy niezerowy kod blokuje publikację wszystkich dalszych jobów, ale nie ich uruchamianie. Jobs uruchamiane w kolejności listy, co najwyżej `route_jobs` naraz. Wyniki w kolejności listy, tylko dla uruchomionych jobów. Wyjątek (w tym `KeyboardInterrupt`) w pętli: `terminate()` + `wait()` dla wszystkich działających uchwytów, potem ponowne zgłoszenie.
  - `available_cpus() -> int` (`len(os.sched_getaffinity(0))`, fallback `os.cpu_count() or 1`).
  - `available_memory_gib(meminfo: Path = Path("/proc/meminfo")) -> float | None` (`MemAvailable`; `None`, gdy pliku lub pola brak).
  - `resolve_route_jobs(setting: int | str, *, batch_workers: int, memory_per_job_gib: float, memory_fraction: float, cpus: int, memory_gib: float | None) -> tuple[int, dict]`. Liczba całkowita >= 1 jest zwracana bez zmian; `"auto"` liczy wzór z Global Constraints; inne wartości `ValueError("route_jobs: liczba >= 1 albo auto")`. Słownik uzasadnienia: `{"setting", "cpus", "memory_gib", "cpu_limit", "memory_limit", "route_jobs"}` (`memory_limit` = `None` bez odczytu pamięci).

- [ ] **Step 1: Napisz testy w `tests/validation/test_queue.py`**

Fake `Handle`: kończy się z zadanym kodem po zadanej liczbie wywołań `poll()`, zapisuje `terminated`. Testy (wszystkie z `poll_s=0`):

```python
def test_publish_order_is_independent_of_route_jobs_and_finish_order():
    # 5 jobów, czasy trwania [5, 1, 4, 1, 2] wywołań poll
    for route_jobs in (1, 2, 4):
        published = []
        results = run_ordered(list(range(5)), route_jobs, launch, published.append_and_true)
        assert published == [0, 1, 2, 3, 4]
        assert [r.job for r in results] == [0, 1, 2, 3, 4]

def test_stop_after_target_does_not_publish_later_jobs():
    # publish zwraca False po jobie 2; route_jobs=3
    assert published == [0, 1, 2]
    assert all(not r.published for r in results if r.job > 2)
    assert 4 not in launched  # job poza oknem nie wystartował

def test_crash_blocks_publication_but_other_jobs_still_run():
    # job 1 kończy się kodem 137, route_jobs=2
    assert published == [0]
    assert [r.returncode for r in results] == [0, 137, 0, 0]
    assert not any(r.published for r in results[1:])

def test_already_finished_jobs_are_not_relaunched():
    # launch zwraca None dla jobów 0 i 2 (raport istnieje)
    assert published == [0, 1, 2, 3]
    assert handles_created == [1, 3]

def test_interrupt_terminates_running_jobs():
    # publish(0) zgłasza KeyboardInterrupt przy route_jobs=3
    with pytest.raises(KeyboardInterrupt):
        run_ordered(...)
    assert all(h.terminated for h in running_handles)

def test_auto_uses_cpu_and_memory_limits():
    jobs, why = resolve_route_jobs("auto", batch_workers=3, memory_per_job_gib=2.0,
                                   memory_fraction=0.7, cpus=24, memory_gib=25.0)
    assert (jobs, why["cpu_limit"], why["memory_limit"]) == (6, 6, 8)
    jobs, _ = resolve_route_jobs("auto", batch_workers=3, memory_per_job_gib=2.0,
                                 memory_fraction=0.7, cpus=24, memory_gib=5.0)
    assert jobs == 1
    jobs, why = resolve_route_jobs("auto", batch_workers=3, memory_per_job_gib=2.0,
                                   memory_fraction=0.7, cpus=2, memory_gib=None)
    assert jobs == 1 and why["memory_limit"] is None

def test_route_jobs_rejects_invalid_values():
    for bad in (0, -1, "dwa", 1.5, True):
        with pytest.raises(ValueError, match="route_jobs"):
            resolve_route_jobs(bad, batch_workers=3, memory_per_job_gib=2.0,
                               memory_fraction=0.7, cpus=8, memory_gib=16.0)
    assert resolve_route_jobs(3, ...)[0] == 3

def test_available_memory_reads_memavailable(tmp_path):
    (tmp_path / "meminfo").write_text("MemTotal: 32000000 kB\nMemAvailable: 26214400 kB\n")
    assert available_memory_gib(tmp_path / "meminfo") == pytest.approx(25.0)
    assert available_memory_gib(tmp_path / "missing") is None
```

- [ ] **Step 2: Uruchom i potwierdź porażkę**

Run: `uv run pytest tests/validation/test_queue.py -q`
Expected: FAIL, `ModuleNotFoundError: krakbus.validation.queue`.

- [ ] **Step 3: Zaimplementuj `queue.py`**

Pętla odpytywania: lista działających `(index, handle)`, wskaźnik następnego joba, słownik zakończonych kodów, wskaźnik publikacji. W każdej iteracji: zbierz zakończone, przesuń wskaźnik publikacji po kolejnych zakończonych jobach (stop przy niezerowym kodzie, `published=False` dla dalszych), dopełnij okno, gdy nie zatrzymano; `time.sleep(poll_s)` tylko gdy nic się nie zmieniło. Cała pętla w `try/except BaseException` z terminate/wait. `bool` odrzucaj jawnie (to podklasa `int`).

- [ ] **Step 4: Dodaj config**

W `configs/config.yaml` pod `calibration:` po `batch:`:

```yaml
  # Ustawienia maszyny, poza tożsamością eksperymentu; --route-jobs nadpisuje.
  queue:
    route_jobs: auto
    # Zachowawczo do czasu pomiaru `profile queue` (#22).
    memory_per_job_gib: 2.0
    memory_fraction: 0.7
```

- [ ] **Step 5: Testy przechodzą**

Run: `uv run pytest tests/validation/test_queue.py -q`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/krakbus/validation/queue.py tests/validation/test_queue.py configs/config.yaml
git commit -m "(feat) harmonogram równoległych jobów z publikacją w kolejności (#22)"
```

---

### Task 2: Rejestr błędów linii w `calib/batch.py`

**Files:**
- Modify: `src/krakbus/calib/batch.py` (`calibrate`, pętla po liniach i `sources`; `main`)
- Test: `tests/sim/test_batch.py`

**Interfaces:**
- Consumes: istniejące `fit_route`, `create_snapshot`.
- Produces:
  - `calibrate(snapshot, registry_path, routes, output, config=DEFAULT_CONFIG, *, resume=False, warm_starts: dict | None = None, attempt: str = "batch") -> Path`. Wynik linii przy wyjątku: `{"route_id", "status": "failed", "error_type": type(exc).__name__, "error": str(exc), "failure_file": "failures/route-<id>.json"}`. Plik `output/failures/route-<id>.json`: `{"route_id", "error_type", "error", "traceback"}`. Pliki `failures/*` w źródłach raportu. Metadane raportu mają klucz `attempt`. (`warm_starts` używa zadanie 3; tu tylko parametr przekazywany dalej jako `None`.)
  - `record_failure(output: Path, route: str, exc: BaseException) -> dict` zwracające powyższy wynik linii.

- [ ] **Step 1: Test**

```python
def test_any_route_exception_is_recorded_with_traceback(tmp_path):
    result = record_failure(tmp_path, "A", RuntimeError("pula padła"))
    assert result["status"] == "failed"
    assert result["error_type"] == "RuntimeError"
    stored = json.loads((tmp_path / "failures/route-A.json").read_text())
    assert stored["error"] == "pula padła" and "RuntimeError" in stored["traceback"]
    assert not (tmp_path / "route-A").exists()

def test_calibrate_catches_exceptions_but_not_keyboard_interrupt(monkeypatch, ...):
    # monkeypatch krakbus.calib.batch.fit_route: "A" -> RuntimeError, "B" -> KeyboardInterrupt
    # przy ["A"]: raport ma results[0]["status"] == "failed" i metadata["attempt"] == "batch",
    #   a manifest raportu zawiera "failures/route-A.json"
    # przy ["B"]: pytest.raises(KeyboardInterrupt)
```

Do drugiego testu użyj migawki i rejestru z istniejących fixture'ów (`workspace` w `tests/validation/conftest.py` daje migawkę i rejestr); `CalibrationAPI.from_snapshot` można zastąpić monkeypatchem na lekki kontekst menedżera, bo `fit_route` jest podmieniony.

- [ ] **Step 2: Porażka** - `uv run pytest tests/sim/test_batch.py -q`, Expected: FAIL (`record_failure` nie istnieje).

- [ ] **Step 3: Implementacja** - `except Exception as exc: result = record_failure(output, route, exc)`; traceback przez `traceback.format_exception`; `logger.exception` z linią. W `sources` dołącz `output/failures/*`. `attempt` do metadanych raportu.

- [ ] **Step 4: PASS** - `uv run pytest tests/sim/test_batch.py -q`.

- [ ] **Step 5: Commit** - `(feat) zapis przyczyny i tracebacku nieudanej linii w batchu (#23)`.

---

### Task 3: Przestrzeń retry i tryb warm-startu w `fit_route`

**Files:**
- Modify: `src/krakbus/calib/fit.py` (po `RouteSpace`)
- Modify: `src/krakbus/calib/batch.py` (`fit_route`, `calibrate`, `main`)
- Modify: `configs/config.yaml` (sekcja `calibration.retry`)
- Test: `tests/calib/test_fit.py`, `tests/sim/test_batch.py`

**Interfaces:**
- Consumes: `RouteSpace`, `calibrate(..., warm_starts, attempt)` z zadania 2.
- Produces:
  - `class RetrySpace(RouteSpace)`: `__init__(self, route, free: list[str])`, `stage = "route-retry"`, `values(config) -> dict` tylko z kluczy `free` (w kolejności `free`), `apply(config, values) -> SimConfig` łączy `values` z pozostałymi wartościami `RouteSpace.values(config)`. Nieznana nazwa w `free` lub `values` spoza `free`: `ValueError`.
  - Warm-start (format używany też przez zadania 4 i 6): `{"values": {<8 płaskich parametrów drift.*/eta.*/loop.*>: float}, "source": {"kind": "neighbour", "route": str, "shared_segments": int} | {"kind": "corridor_median", "routes": list[str]}}`.
  - `fit_route(api, registry, route, output, raw, provenance, *, resume=False, warm_start: dict | None = None) -> dict`. Z `warm_start`: konfiguracja startowa = `RouteSpace(route).apply(config, warm_start["values"])`; przestrzeń `RetrySpace(route, raw["retry"]["free_parameters"])`; `settings["bounds"]` ograniczone do wolnych; `sampler_seed` i budżet z `raw["retry"]`; kontrakt `parameter_space: "route-retry"`, `free_parameters`, `warm_start: warm_start["source"]`; wynik `source: "route_retry"`, `status: "ok"`. Bez `warm_start` zachowanie bez zmian.
  - CLI `krakbus.calib.batch`: `--warm-start PATH` (YAML `{route_id: warm_start}`), `--attempt NAME` (domyślnie `batch`). Linia z listy `--routes` bez wpisu w pliku warm-startu: `ValueError` przed startem.

- [ ] **Step 1: Testy**

```python
# tests/calib/test_fit.py
def test_retry_space_frees_only_listed_parameters(...):
    free = ["drift.poza", "drift.szczyt_rano", "drift.szczyt_pop", "eta.scale_s", "loop.l_min_s"]
    space = RetrySpace("A", free)
    assert list(space.values(config)) == free
    out = space.apply(config, {**space.values(config), "eta.scale_s": 33.0})
    full = RouteSpace("A").values(out)
    assert full["eta.scale_s"] == 33.0
    assert full["eta.df"] == RouteSpace("A").values(config)["eta.df"]
    with pytest.raises(ValueError):
        RetrySpace("A", ["eta.nieznany"]).values(config)

# tests/sim/test_batch.py (fixture'y jak w istniejącym teście)
def test_retry_fit_starts_from_warm_start_and_fixes_other_parameters(small_net, tmp_path):
    raw["retry"]["default_trials"] = 2
    warm = {"values": {...pooled z eta.df=7.0, loop.delta_mean_s=11.0...},
            "source": {"kind": "corridor_median", "routes": ["A"]}}
    result = fit_route(api, reg, "A", tmp_path / "retry", raw, {}, warm_start=warm)
    assert result["status"] == "ok" and result["source"] == "route_retry"
    contract = verify_snapshot(tmp_path / "retry/prepared")["metadata"]["contract"]
    assert contract["parameter_space"] == "route-retry"
    assert contract["warm_start"] == warm["source"]
    route = yaml.safe_load((tmp_path / "retry/route.yaml").read_text())["params"]
    assert route["eta"]["df"] == 7.0 and route["loop"]["delta_mean_s"] == 11.0
    trials = pd.read_parquet(tmp_path / "retry/trials.parquet")
    assert json.loads(trials.params.iloc[0])["eta.scale_s"] == warm["values"]["eta.scale_s"]

def test_retry_on_validation_line_still_requires_freeze(small_net, tmp_path):
    with pytest.raises(ValueError, match="leave-line-out"):
        fit_route(api, reg, "X", tmp_path / "x", raw, {}, warm_start=warm)
```

- [ ] **Step 2: Porażka** - `uv run pytest tests/calib/test_fit.py tests/sim/test_batch.py -q`, Expected: FAIL (`RetrySpace` nie istnieje).

- [ ] **Step 3: Implementacja** `RetrySpace`, gałąź retry w `fit_route`, `warm_starts` w `calibrate` (`fit_route(..., warm_start=warm_starts[route] if warm_starts else None)`; plik warm-startu do źródeł raportu jako `inputs/warm_start.yaml`), flagi CLI.

- [ ] **Step 4: Config**

```yaml
  # Jawny retry nieudanych linii (#23); granice wolnych z calibration.fit.bounds.
  retry:
    free_parameters: [drift.poza, drift.szczyt_rano, drift.szczyt_pop, eta.scale_s, loop.l_min_s]
    default_trials: 48
    sampler_seed: 1517
    min_shared_segments: 3
```

- [ ] **Step 5: PASS** - `uv run pytest tests/calib/test_fit.py tests/sim/test_batch.py -q`.

- [ ] **Step 6: Commit** - `(feat) retry linii w uproszczonej przestrzeni z warm-startem (#23)`.

---

### Task 4: Wybór warm-startu

**Files:**
- Create: `src/krakbus/calib/warm_start.py`
- Test: `tests/calib/test_warm_start.py`

**Interfaces:**
- Produces:
  - `flat_params(params: dict) -> dict[str, float]`: z `{"drift_s_per_min": {...}, "eta": {...}, "loop": {...}}` (format `params` w `routes/<id>.yaml`) do `drift.<pora>`, `eta.<k>`, `loop.<k>`.
  - `route_segments(snapshot: Path) -> dict[str, set[tuple[str, str]]]`: dla dni `metadata.split.calib` migawki czyta `network/<dzień>/trips.parquet`, `stop_times.parquet`, `segments.parquet` i zwraca zbiór par `(from_stop, to_stop)` każdej linii (`seg_id >= 0`).
  - `accepted_params(registry: Path) -> dict[str, dict[str, float]]`: `flat_params` dla każdego `routes/*.yaml` rejestru.
  - `choose_warm_start(route: str, accepted: dict[str, dict[str, float]], segments: dict[str, set], corridor: list[str], min_shared: int) -> dict` w formacie z zadania 3. Sąsiad: max wspólnych odcinków, remis mniejszy `route_id`, z pominięciem samej linii, wymagane `>= min_shared`. Inaczej mediana każdego parametru po `corridor ∩ accepted` (posortowane `routes`). Pusty zbiór: `ValueError("brak sąsiada i linii korytarza do warm-startu")`.

- [ ] **Step 1: Testy**

```python
def test_neighbour_with_most_shared_segments_wins_ties_by_route_id():
    segs = {"F": {("a","b"), ("b","c"), ("c","d")}, "N1": {("a","b"), ("b","c"), ("c","d")},
            "N0": {("a","b"), ("b","c"), ("c","d")}, "M": {("a","b")}}
    ws = choose_warm_start("F", {"N1": p1, "N0": p0, "M": pm}, segs, ["M"], 3)
    assert ws["source"] == {"kind": "neighbour", "route": "N0", "shared_segments": 3}
    assert ws["values"] == p0

def test_falls_back_to_corridor_median_below_threshold():
    ws = choose_warm_start("F", {"C1": c1, "C2": c2, "C3": c3, "M": pm}, segs_two_shared, ["C1","C2","C3"], 3)
    assert ws["source"] == {"kind": "corridor_median", "routes": ["C1", "C2", "C3"]}
    assert ws["values"]["eta.scale_s"] == median([...])

def test_no_source_raises():
    with pytest.raises(ValueError, match="warm-startu"):
        choose_warm_start("F", {}, {"F": set()}, ["C1"], 3)

def test_route_segments_reads_only_calib_days(workspace, tmp_path):
    # migawka z prepare_scaleout_snapshot(workspace[0], ...) jak w test_scaleout_run
    segs = route_segments(snapshot)
    assert set(segs) == {"A", "B"} and all(segs[r] for r in segs)

def test_flat_params_round_trip(registry_dir):
    assert set(flat_params(params)) == set(fit_bounds_from_config)
```

- [ ] **Step 2: Porażka** - `uv run pytest tests/calib/test_warm_start.py -q`, Expected: FAIL (brak modułu).

- [ ] **Step 3: Implementacja** w `calib/warm_start.py`; mediana przez `statistics.median` lub `np.median` (wartości `float`).

- [ ] **Step 4: PASS** - `uv run pytest tests/calib/test_warm_start.py -q`.

- [ ] **Step 5: Commit** - `(feat) warm-start z linii sąsiedniej lub mediany korytarza (#23)`.

---

### Task 5: Rejestr i coverage: `route-retry`, `attempt`, statusy

**Files:**
- Modify: `src/krakbus/validation/scaleout.py` (`_verified_route`, `build_registry`, `coverage`)
- Test: `tests/validation/test_scaleout.py` (helper `route_artifact` dostaje `parameter_space="route"` i `attempt="batch"`)

**Interfaces:**
- Consumes: metadane raportu `attempt` (zadanie 2), kontrakt `route-retry` (zadanie 3).
- Produces:
  - `_verified_route` przyjmuje `parameter_space in {"route", "route-retry"}`; zwracane `origin` zawiera `attempt` (z metadanych raportu, domyślnie `"batch"`).
  - `coverage(training, registry, outcomes: pd.DataFrame | None = None) -> pd.DataFrame`: zaakceptowane linie `ok` albo `ok_retry` (gdy `route_origins[route]["attempt"]` zaczyna się od `retry-`); niezaakceptowane: ostatni `status` linii z `outcomes` (kolumny `route_id`, `status`, w kolejności zapisu), inaczej `group_only`; `n_good == 0` daje `no_good_arrivals`. Wywołanie bez `outcomes` zachowuje dotychczasowe wyniki.

- [ ] **Step 1: Testy**

```python
def test_retry_artifact_is_accepted_and_reported_as_ok_retry(workspace, tmp_path):
    source = route_artifact(tmp_path, workspace[1], parameter_space="route-retry", attempt="retry-001")
    registry = build_registry(workspace[1], [source], tmp_path / "published")
    origin = verify_snapshot(registry)["metadata"]["route_origins"]["A"]
    assert origin["attempt"] == "retry-001"
    result = coverage(training(), registry).set_index("route_id")
    assert result.loc["A", "status"] == "ok_retry"

def test_unknown_parameter_space_is_refused(workspace, tmp_path):
    source = route_artifact(tmp_path, workspace[1], parameter_space="corridor")
    with pytest.raises(ValueError, match="pochodzenie"):
        build_registry(workspace[1], [source], tmp_path / "published")

def test_coverage_uses_last_outcome_for_unaccepted_routes(workspace):
    outcomes = pd.DataFrame({"route_id": ["B", "B"], "status": ["crashed", "failed"]})
    result = coverage(training(), workspace[1], outcomes).set_index("route_id")
    assert result.loc["B", "status"] == "failed"
    low = pd.DataFrame({"route_id": ["B"], "status": ["low_n"]})
    assert coverage(training(), workspace[1], low).set_index("route_id").loc["B", "status"] == "low_n"
```

- [ ] **Step 2: Porażka** - `uv run pytest tests/validation/test_scaleout.py -q`, Expected: FAIL (brak `ok_retry`, odrzucony `route-retry`).

- [ ] **Step 3: Implementacja** zgodnie z Interfaces.

- [ ] **Step 4: PASS** - `uv run pytest tests/validation/test_scaleout.py -q`.

- [ ] **Step 5: Commit** - `(feat) rejestr przyjmuje retry, coverage rozróżnia statusy linii (#23)`.

---

### Task 6: `scaleout_run`: kolejka równoległa, awarie, `--route-jobs`, `--retry-failed`

**Files:**
- Modify: `src/krakbus/validation/scaleout_run.py`
- Test: `tests/validation/test_scaleout_run.py`

**Interfaces:**
- Consumes: `run_ordered`, `resolve_route_jobs`, `available_cpus`, `available_memory_gib` (zadanie 1); `coverage(..., outcomes)` (zadanie 5); `accepted_params`, `route_segments`, `choose_warm_start` (zadanie 4); CLI batcha z `--warm-start`, `--attempt` (zadanie 3).
- Produces:
  - `run(snapshot, output, *, resume=False, route_jobs: int | str | None = None, retry_failed: bool = False) -> Path`. `None` = `calibration.queue.route_jobs` z configu `worker/`. Wybraną liczbę i uzasadnienie loguje i dopisuje do wierszy `outcomes.csv` jako `route_jobs`; wiersze mają też `published`. Pętla partii zastąpiona `run_ordered`; `launch` buduje to samo polecenie co dziś, ze `stdout` do `batch-NNN.log`, i zwraca `None`, gdy `batch-NNN/report` istnieje; `publish` weryfikuje raport, buduje `registries/batch-NNN`, przelicza coverage z `outcomes` i zwraca `not (index + 1 >= 2 and coverage >= target)`. Niezerowy kod: wiersze `status="crashed"`, `returncode`, `log` dla każdej linii partii.
  - `append_failures(path: Path, rows: list[dict]) -> None`: dopisuje JSON Lines do `output/failures.jsonl` dla wierszy `failed` i `crashed` (linia, partia lub attempt, status, `error_type`/`error` lub `returncode`, ścieżka logu lub `failure_file`, `attempt`). Nigdy nie nadpisuje pliku.
  - `failed_routes(outcomes: pd.DataFrame) -> list[str]`: linie, których ostatni wiersz ma `status == "failed"`, w kolejności pierwszego wystąpienia.
  - `next_attempt(output: Path) -> tuple[str, bool]`: `("retry-NNN", resume)`; jeśli najnowszy `retry-NNN/` nie ma `registries/retry-NNN`, zwraca go z `resume=True`, inaczej kolejny numer.
  - Retry (`retry_failed=True`, wymaga `resume=True` i istniejącego `result.json`): dla `failed_routes` liczy warm-start (`accepted_params(ostatni rejestr)`, `route_segments(snapshot)`, `calibration.corridor.routes`, `retry.min_shared_segments` z configu `worker/`); `ValueError` z warm-startu daje wiersz `failed` z `error` i wpis w `failures.jsonl`, bez uruchamiania tej linii. Plik `retry-NNN/warm_start.yaml`, joby `retry-NNN/batch-<indeks pierwotnej partii>` (jedna linia każdy) przez `run_ordered` z `publish` zwracającym `True`; potem jeden `build_registry(ostatni, [udane route.yaml], registries/retry-NNN)`, aktualizacja `coverage.csv`, `outcomes.csv`, `result.json`. Brak sekcji `calibration.retry` w configu `worker/`: `ValueError("worker bez calibration.retry; wymagany nowy eksperyment")`.
  - CLI: `--route-jobs` (`int` albo `auto`), `--retry-failed`.

- [ ] **Step 1: Testy (bez symulacji)**

```python
def test_failed_routes_uses_last_status():
    o = pd.DataFrame({"route_id": ["A", "B", "A", "C"], "status": ["failed", "low_n", "ok", "failed"]})
    assert failed_routes(o) == ["C"]

def test_append_failures_never_overwrites(tmp_path):
    append_failures(tmp_path / "failures.jsonl", [{"route_id": "A", "status": "crashed", "returncode": 137}])
    append_failures(tmp_path / "failures.jsonl", [{"route_id": "A", "status": "failed", "error": "x"}])
    lines = (tmp_path / "failures.jsonl").read_text().splitlines()
    assert [json.loads(l)["status"] for l in lines] == ["crashed", "failed"]

def test_next_attempt_resumes_unpublished_retry(tmp_path):
    assert next_attempt(tmp_path) == ("retry-001", False)
    (tmp_path / "retry-001").mkdir()
    assert next_attempt(tmp_path) == ("retry-001", True)
    (tmp_path / "registries/retry-001").mkdir(parents=True)
    assert next_attempt(tmp_path) == ("retry-002", False)

def test_crash_then_resume_keeps_diagnosis_and_order(tmp_path, monkeypatch):
    # run() z monkeypatchem: training_frame, freeze_worker, build_registry, coverage, verify_snapshot
    # i launch przez fake Handle; partia 1 za pierwszym razem kod 137, przy --resume kod 0.
    # Po pierwszym run: failures.jsonl ma 1 wpis "crashed"; registries/ tylko dla partii 0.
    # Po run(resume=True): failures.jsonl nadal ma ten wpis; rejestry budowane w kolejności 0,1,2,...

def test_retry_records_missing_warm_start_as_failure(tmp_path, monkeypatch):
    # choose_warm_start zgłasza ValueError dla "F"; "G" ma warm-start.
    # Wynik: wiersz F status=failed z error zawierającym "warm-startu", wpis w failures.jsonl,
    # uruchomiony tylko job G; nowy rejestr registries/retry-001.
```

Dwa ostatnie testy wymagają, żeby `run` brał `launch` przez parametr modułowy możliwy do podmiany (np. funkcja `_launch_batch(command, log) -> Handle` na poziomie modułu). Pomocnicze funkcje wydzielaj tylko tyle, ile potrzeba do tych testów.

- [ ] **Step 2: Porażka** - `uv run pytest tests/validation/test_scaleout_run.py -q`, Expected: FAIL (brak nowych funkcji).

- [ ] **Step 3: Implementacja** zgodnie z Interfaces; istniejące zachowanie (kolejność `pending_batches`, `open_run`, `freeze_worker`, nazwy `batch-NNN`, `result.json`) bez zmian.

- [ ] **Step 4: PASS całego pakietu walidacji** - `uv run pytest tests/validation tests/sim/test_batch.py -q`.

- [ ] **Step 5: Commit** - `(feat) równoległa kolejka scaleout, rejestr awarii i retry nieudanych linii (#22, #23)`.

---

### Task 7: Profil doby city i kosztu joba, lokalna migawka i pomiary

**Files:**
- Create: `src/krakbus/validation/profile.py`
- Test: `tests/validation/test_profile.py`
- Create: `docs/benchmarks/city_profile_2026-10-27.json`, `docs/benchmarks/queue_determinism_2026-10-27.json`
- Modify: `configs/config.yaml` (`calibration.queue.memory_per_job_gib` z pomiaru)

**Interfaces:**
- Consumes: `simulate`, `_end_delays` z `sim/run.py`; `build_network`, `index_schedule`, `load_schedule`; `ModelRegistry.load(...).resolve(...)`; `run_ordered` (zadanie 1).
- Produces:
  - `hardware_info() -> dict`: model CPU (`/proc/cpuinfo` lub `platform.processor()`), `cpus`, `memory_total_gib`, `os`, `python`, wersje `numpy`, `pandas`, `simpy`, `optuna`, commit git.
  - `city_once(date: str, engine: str, seed: int, registry: Path) -> dict`: w bieżącym procesie: czasy `network_s`, `engine_s`, `elapsed_s`, `total_s`, `n_trips`, `n_events`, `max_rss_mib` (`resource.getrusage(RUSAGE_SELF).ru_maxrss / 1024`).
  - `profile_city(date: str, engines: list[str], seeds: list[int], registry: Path) -> dict`: każde `(engine, seed)` w osobnym procesie potomnym (`python -m krakbus.validation.profile city-once ...`, JSON na stdout); mediana i zakres per silnik.
  - `profile_queue(snapshot: Path, registry: Path, routes: list[str], trials: int, route_jobs: int, work: Path) -> dict`: config tymczasowy z `batch.default_trials = trials`; dwa przebiegi `run_ordered` (1 i `route_jobs`) z jobami jednej linii przez `python -m krakbus.calib.batch` do `work/jobs-1`, `work/jobs-N`; porównanie SHA `route.yaml`, `best.yaml`, `trials.parquet` per linia (`identical: bool` i lista różnic); czas na próbę; szczytowy przyrost zajętej pamięci systemu przy 1 jobie (próbkowanie `MemAvailable` co 0,5 s w wątku) jako `memory_per_job_gib_measured`.
  - CLI: `uv run python -m krakbus.validation.profile city --date D --engines simpy fast --seeds 1 2 3 [--registry configs/calib] --out PATH` i `... queue --snapshot S --routes R... --trials T --route-jobs N --work DIR --out PATH`. Do JSON zawsze `hardware_info()`, argumenty, a dla `queue` adnotacja `"snapshot_note": "lokalna migawka testowa, poza rejestrem"`.

- [ ] **Step 1: Testy (szybkie, na fixture'ach)**

```python
def test_city_once_reports_counts_and_memory(workspace, monkeypatch):
    # podmień ładowanie sieci na sieć z fixture'u; engine "fast"
    out = city_once(...)
    assert out["n_trips"] > 0 and out["n_events"] > 0 and out["max_rss_mib"] > 0

def test_profile_summary_takes_median_and_range():
    assert summarize_runs([{"engine_s": 3.0}, {"engine_s": 1.0}, {"engine_s": 2.0}])["engine_s"] == \
        {"median": 2.0, "min": 1.0, "max": 3.0}

def test_compare_runs_flags_differences(tmp_path):
    # dwa katalogi z route-A/route.yaml identycznym i route-B/best.yaml różnym
    result = compare_runs(tmp_path / "jobs-1", tmp_path / "jobs-3", ["A", "B"])
    assert result["identical"] is False and result["differences"] == ["B/best.yaml"]
```

(`summarize_runs(runs: list[dict]) -> dict` i `compare_runs(a: Path, b: Path, routes: list[str]) -> dict` to funkcje pomocnicze tego modułu.)

- [ ] **Step 2: Porażka** - `uv run pytest tests/validation/test_profile.py -q`, Expected: FAIL (brak modułu).

- [ ] **Step 3: Implementacja** `profile.py`.

- [ ] **Step 4: PASS** - `uv run pytest tests/validation/test_profile.py -q`.

- [ ] **Step 5: Lokalna migawka testowa**

```bash
uv run prepare-calibration --freeze --snapshot local-bench-v1
uv run python -m krakbus.validation.scaleout_snapshot --source data/processed/calib/local-bench-v1 --output data/processed/validation/local-bench-v1-scaleout
```

Expected: oba katalogi powstają. Jeśli `prepare-calibration --freeze` odmawia z powodu aktywnego splitu, użyj odpowiedniej opcji z `docs/model/KALIBRACJA.md` i zapisz przyczynę w dzienniku. Jeśli `scaleout_snapshot` odmawia, użyj `local-bench-v1` i linii korytarza poza 179 w kroku 7.

- [ ] **Step 6: Profil city**

Run: `uv run python -m krakbus.validation.profile city --date 2026-10-07 --engines fast simpy --seeds 1 2 3 --out docs/benchmarks/city_profile_2026-10-27.json`
Expected: JSON z `fast` i `simpy`, `n_trips` rzędu kilku tysięcy, czasy i `max_rss_mib`. Jeśli jeden przebieg SimPy przekracza 15 min, ogranicz do jednego seeda i zapisz to w JSON (`"note"`).

- [ ] **Step 7: Determinizm i koszt joba**

Run: `uv run python -m krakbus.validation.profile queue --snapshot data/processed/validation/local-bench-v1-scaleout --registry configs/calib --routes <3 linie z miejsc 10-12 lokalnego rankingu, spoza korytarza i walidacji> --trials 6 --route-jobs 3 --work data/processed/validation/local-bench-v1-queue --out docs/benchmarks/queue_determinism_2026-10-27.json`
Expected: `"identical": true`. Gdy `false`: nie poprawiaj testu porównania; użyj superpowers:systematic-debugging, bo to łamie główne założenie #22.

- [ ] **Step 8: Ustaw `memory_per_job_gib`** na `ceil(memory_per_job_gib_measured * 1.25 * 10) / 10` i zaktualizuj komentarz w configu (data i plik benchmarku).

- [ ] **Step 9: Commit** - `(feat) profil doby city i kosztu joba kalibracji z pomiarami (#22)`; dodaj `profile.py`, test, oba JSON i `configs/config.yaml`.

---

### Task 8: Dokumentacja, dziennik, checklisty i weryfikacja końcowa

**Files:**
- Modify: `docs/model/WALIDACJA.md` (sekcja kolejki scaleout, po bloku z `scaleout_run`)
- Modify: `docs/milestones/N_siec_krakow.md` (B: profil doby, warm-start; C: rejestr nieudanych linii + retry)
- Modify: `docs/DZIENNIK.md` (nowy wpis na górze według szablonu)

- [ ] **Step 1: `WALIDACJA.md`** - `--route-jobs N|auto` i `calibration.queue`, determinizm publikacji, `--resume` po awarii, `failures.jsonl`, `--resume --retry-failed` (warunki, przestrzeń, warm-start, `retry-NNN`), statusy coverage, polecenia `profile city` i `profile queue` z interpretacją wyników z maszyny referencyjnej; uwaga, że do #24 potrzebna jest migawka zgodna z `calibration_identity`.
- [ ] **Step 2: Milestone N** - zaznacz: profil doby city-wide; warm-start; rejestr nieudanych linii + retry. Dopisz krótki stan z datą 27.10.2026 i odnośnikami do benchmarków.
- [ ] **Step 3: `DZIENNIK.md`** - autor `trojancoding`, commity, decyzje (publikacja w kolejności, queue poza tożsamością, przestrzeń retry 5 parametrów, warm-start, lokalna migawka testowa), co sprawdzone (komendy i wyniki z zadania 7, kroki 6-7, oraz z kroków 4-5 poniżej), otwarte: zgodna migawka i rejestr M4 do #24, realny batch 133 linii.
- [ ] **Step 4: Formatowanie i lint**

```bash
uv run ruff format src
uv run ruff format tests/validation/test_queue.py tests/validation/test_profile.py tests/calib/test_warm_start.py tests/calib/test_fit.py tests/sim/test_batch.py tests/validation/test_scaleout.py tests/validation/test_scaleout_run.py
uv run ruff check src tests
uv run ruff format --check src
```

Expected: brak błędów.

- [ ] **Step 5: Pełne testy** - `uv run pytest -q`, Expected: wszystkie przechodzą (porównaj z liczbą przed zmianami).
- [ ] **Step 6: Commit** - `(docs) kolejka równoległa, retry i profil city: instrukcja, dziennik, checklista N (#22, #23)`.
- [ ] **Step 7: Checklisty issues** - po zgodzie użytkownika odhacz punkty #22 i #23 na GitHubie; push i PR tylko na polecenie użytkownika.
