# Unity terrain — implementation plan

**Goal:** Domknąć issue #3 z działającym wycinkiem NMT/ortofotomapy i PR.
**Architecture:** Python reprojektuje rastry do układu replayu; Unity ładuje
siatkę i współdzieli sampler wysokości z istniejącymi widokami.
**Tech Stack:** Rasterio/GDAL, NumPy, Python 3.14, Unity 6000.6.6f1, NUnit.
**Spec:** ../specs/2026-10-20-unity-terrain-design.md

## Constraints and review focus

- Nie zmieniać TEMAT.md, nie commitować danych ani zastanej zmiany ustawień Unity.
- Zachować dotychczasową scenę, zaznaczanie i sterowanie czasu.
- Sprawdzać: obrót osi EPSG:2180, północ/południe tekstury, absolutne/lokalne Y,
  dziury NoData, brzegi kafelków i niezgodny origin.

## Tasks

- [x] 1. Baseline: testy ingest/viz i Unity; geodata; zapisany bbox linii 179.
- [x] 2. Python: testy eksportu na małych GeoTIFF-ach, wykazać RED; implementacja
  `src/krakbus/viz/export_terrain.py`, konfiguracja `unity_terrain`, CLI
  `export-terrain`; testy GREEN. Pobranie rzeczywistego wycinka przez fetch-geoportal.
- [x] 3. Unity: testy loadera/samplera RED; implementacja Core/TerrainSurface.cs,
  Runtime/TerrainView.cs, integracja ReplayApp, BusView/Fleet, NetworkRenderer,
  StopLabels/CameraRig. Regresja NUnit; wyodrębniona scena terenu.
- [x] 4. Weryfikacja rzeczywistych danych: eksport, 3 punkty kontrolne, ruch,
  wybieranie, pauza/przewijanie i screenshot. Python suite, ruff, Unity suite.
- [x] 5. Dokumentacja odtworzenia, dziennik i checklisty; przegląd całego diffu,
  commit/push, PR (bez autozamknięcia issue), etykiety zrobione/oczekuje review.

## Ledger

- Baseline Unity: 47/47 PASS.
- Geodata zainstalowane przez `uv sync --group geodata`.
- Wykonanie samodzielnie w tej sesji; autoryzacja użytkownika obejmuje przygotowania.
- Końcowe testy ingest/viz: 80 PASS; Unity: 55 PASS; ruff src tests: PASS.
- Pełny Python: 238 PASS, 8 FAIL i 12 collection errors; wszystkie problemy
  wynikają z istniejącego importu fcntl (Windows) w calib/fit.py, obecnego na main.
  Nie rozszerzamy #3 o portowanie silnika kalibracji.
- Niezależny review wykrył utratę podpikselowych dziur NoData. Dwa testy RED
  (NMT/ortho) potwierdziły problem; minimum pokrycia w footprintach węzłów oraz
  oddzielne GDAL NoData=-1 dały GREEN. Pozostałych ważnych uwag brak.
- Zastany git user.name nie jest ustawiony. Autor z zalogowanego GitHub:
  Bartosz Lech (l3chster); commit używa jednorazowego `git -c user.name`,
  z istniejącym e-mailem Git, bez zmiany globalnej konfiguracji.
- PR: https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/pull/48.
  Bez merge i automatycznego zamknięcia issue; oczekuje review.
- Kontrola automatyczna odrzuciła zbiorczą edycję checkboxów issue jako zbyt
  szeroką zmianę jego treści. Ustawiono wyłącznie autoryzowane etykiety;
  checklistę issue zachowano. Lokalna checklista toru U jest uzupełniona.
