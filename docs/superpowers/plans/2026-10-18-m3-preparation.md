# M3 A — Implementation Plan

**Goal:** Powtarzalne przygotowanie kalibracji, aktualizowane bez przepisywania kodu po dopływie dni. **Architecture:** Osobne moduły splitu, statystyk, snapshotu i CLI; istniejący Network jako kontekst GTFS. Optymalizacja w następnym etapie. **Tech Stack:** Python, pandas, numpy, YAML, Parquet, pytest. **Spec:** ../specs/2026-10-18-m3-calibration-design.md **Execution:** Native, w bieżącej gałęzi codex/m3-calibration; użytkownik polecił rozpocząć realizację.

## Global constraints

Nie zmieniać TEMAT.md ani lokalnych plików Unity. Dane tylko pod ignorowanym data/. Brak fitu na valid. Parametry statystyk z configs/config.yaml i sim.yaml. Brak automatycznej promocji hold-out do calib.

## Review focus

Brak pliku/dnia, zmiana źródeł, wznowienie starej migawki, provisional → complete, brak przystanku, wielokrotne epizody, zmiana vehicle_id, stałe wsparcie, warunek brzegowy i zerowa wariancja.

## Tasks

1. `calib/split.py`, `tests/calib/test_split.py`: testy RED, kwalifikacja dni, propozycja początkowa, update valid, jawne extend z ochroną całego dotychczasowego valid; niezmienny zapis wersji i jawna aktywacja. GREEN: testy splitu.
2. `calib/summary.py`, `tests/calib/test_summary.py`: testy RED; normalizacja oddzielnych flag jakości; wsparcie odcinków z sąsiadów Network i pętli z potwierdzonych bloków; summarize na stałym wsparciu, kwantyle, reset, korelacje i u. GREEN: syntetyka i porządek wierszy.
3. `calib/snapshot.py`, `tests/calib/test_snapshot.py`: testy RED; materializacja events/chains/network/support/boundary/config/split, SHA wszystkich plików; staging + atomowe zatwierdzenie katalogu; wznowienie weryfikuje własne kopie bez dostępu do źródeł. GREEN: uszkodzenie, brak źródła, podmiana pipeline.
4. `calib/prepare.py`, wpis CLI, progi i instrukcja `docs/model/KALIBRACJA.md`: domyślny dry-run, jawne --freeze/--refresh/--extend-calib, --snapshot; raport dat, pokoleń i pokrycia; nic nie zapisuje preview. Testy CLI, realny smoke na 179 i 169 (calib), pełne pytest/ruff.
5. Aktualizacja checklist i wpis dziennika; A nie oznacza ukończenia M3. Przy braku polecenia commitu wpis jawnie wskazuje zmiany robocze; po rzeczywistym commicie uzupełnić hash, bez samoodwołującego placeholdera.

## Execution ledger

- Plan i kontrakty sprawdzone względem specyfikacji; punkt startowy f0465868.

- Zadania 1–4: testy RED → GREEN dla wersji splitu, normalizacji, snapshotów i CLI. Dodano odczyt Network/wsparcia oraz powtarzalny smoke `check-calibration` — pozwala odtworzyć sprawdzenie 179 i 169 bez bieżącego GTFS.
- Review całości: wykryty błąd pomijania dni u oraz ryzyko zmiany źródeł w trakcie przygotowania; oba zabezpieczone testami regresji RED → GREEN.
- Ruling: ochrona dotyczy całego wcześniej zapisanego valid, nie tylko dni już ocenionych — konserwatywnie zapobiega przeciekowi; koszt: dodatkowe dni do fitu trzeba wybrać przed zapisaniem ich jako valid.

- Zakończenie: 179 testów passed, ruff czysto; rzeczywisty smoke 179 i 169 oraz SHA migawki v2 poprawne. Zmiany pozostawione do przeglądu bez commit/push; brak odroczonych usterek z końcowego review.
