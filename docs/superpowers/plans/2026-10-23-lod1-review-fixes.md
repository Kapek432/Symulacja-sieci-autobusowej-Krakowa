# Poprawki po review LoD1 — plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Usunąć dwa potwierdzone błędy PR #62 i otworzyć osobny PR do `feature/4-unity-lod1`.

**Architecture:** Zachowujemy kontrakt paczki i scen Unity. Kandydat archiwum przechodzi kontrolę SHA, integralności ZIP i formatu XML CityGML przed atomową podmianą; NoData i minimum NMT obejmują węzły komórek przecinających rzeczywisty obrys, z uwzględnieniem otworów.

**Tech Stack:** Python, zipfile, ElementTree, NumPy, Shapely, pytest; istniejące środowisko uv.

- [x] `tests/ingest/test_lod1.py`: regresje HTML, uszkodzenia ZIP, braku GML, błędnego XML i złego SHA; poprawny ZIP zachowuje sidecar, błędny kandydat pozostawia stare dane i sidecar. Uruchomić RED, poprawić `src/krakbus/ingest/lod1.py`, sprawdzić GREEN.
- [x] `tests/viz/test_export_buildings.py`: regresje NoData w dziedzińcu i poza wklęsłym obrysem, NoData pod ścianą i minimum NMT tylko w dotkniętych komórkach. Uruchomić RED, poprawić `src/krakbus/viz/export_buildings.py`, sprawdzić GREEN.
- [x] Uaktualnić `docs/unity/UNITY_BUILDINGS.md`, dziennik i milestone. Uruchomić pełny pytest oraz ruff w kanonicznej ścieżce worktree, zlecić końcowe niezależne review. Publikacja po weryfikacji: commit/push i PR do gałęzi autora. Nie scalać PR i nie zmieniać otwartego Unity.

Wynik: RED 9 błędów / 14 zaliczonych; GREEN 23/23 testy budynków, pełny zestaw 541/541 bez pominięć, ruff bez uwag i niezależne review bez otwartych usterek.
