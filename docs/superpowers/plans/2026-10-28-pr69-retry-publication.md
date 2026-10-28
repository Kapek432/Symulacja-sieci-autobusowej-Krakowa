# Poprawki retry i publikacji w PR #69

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Usunąć cztery potwierdzone problemy z review Kapek432: kod wyjścia retry, wznowienie publikacji, awarie po celu i test pamięci bez `/proc`.

**Architecture:** Retry zachowuje bazowy rejestr do ukończenia podejścia i oznacza stan w toku przed startem procesów. Niezmienny checkpoint publikacji przechowuje CSV oraz wynik JSON, a wznowienie odtwarza je przed wyborem kolejnych linii. Stan ukończenia zwykłej kolejki zależy od opublikowanego prefiksu partii.

**Tech Stack:** Python, pandas, pytest, istniejące `create_snapshot` i `atomic_write_bytes`.

**Spec:** `docs/superpowers/specs/2026-10-27-n-kolejka-retry-design.md` oraz review PR #69 z 28.10.2026.

## Ograniczenia

Zachować kolejność publikacji, dziennik awarii, wznowienie bez przeliczania gotowych raportów i tożsamość workera. Nie zmieniać danych ani obliczeń fitu. Testy przez `uv run pytest`; Ruff według AGENTS.md.

## Zakres weryfikacji

Awaria jednej z kilku linii retry; przerwanie po rejestrze, CSV i przed JSON; ponowne przerwanie odtwarzania checkpointu; awaria partii za celem dla 1/2/4 jobów; brak plików `/proc`.

### Zadanie 1: retry i publikacja

Pliki: `src/krakbus/validation/scaleout_run.py`, `tests/validation/test_scaleout_run.py`.

- [x] Dodać regresje kodu wyjścia, wznowienia tej samej próby oraz przerwań publikacji; sprawdzić, że obecna implementacja je oblewa.
- [x] Zapisywać niekompletny stan retry z identyfikatorem podejścia, umożliwić jego wznowienie i zapisywać diagnozy bez publikowania częściowych modeli.
- [x] Ustalać zakończenie podejścia na podstawie `result.json`, a nie samej obecności katalogu rejestru; wznowić także zapis przerwany na starej wersji kodu.
- [x] Zapisać kompletną publikację jako niezmienną migawkę i odtwarzać ją idempotentnie, atomowo podmieniając pliki, z JSON na końcu.
- [x] Uruchomić testy retry i publikacji.

### Zadanie 2: awarie za celem i pamięć

Pliki: `src/krakbus/validation/scaleout_run.py`, `tests/validation/test_scaleout_run.py`, `tests/validation/test_profile.py`.

- [x] Odtworzyć awarię R2 po zaakceptowaniu C/X/R1 przy coverage 0,7 i celu 0,5 dla 1/2/4 jobów.
- [x] Ustalać blokadę tylko dla awarii przed warunkiem stopu; zachować pełną diagnozę na dysku.
- [x] Testować odczyt pamięci na syntetycznych plikach `/proc` oraz brak odczytu przez kontrolowany OSError; test środowiska dopuszcza None.
- [x] Uruchomić testy profilowania i kolejki.

### Zadanie 3: dokumentacja i kontrola

Pliki: `docs/model/WALIDACJA.md`, `docs/milestones/N_siec_krakow.md`, `docs/DZIENNIK.md`.

- [x] Opisać nowe zasady wznowienia i checkpoint publikacji; zaznaczyć zakończone punkty kamienia milowego i dodać wpis dziennika.
- [x] Uruchomić pełne `uv run pytest`, `uv run ruff check src tests`, kontrolę formatowania src i zmienionych testów oraz `git diff --check`.
