# Wyposażenie przystanków z inwentaryzacji ZTP - plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Zastąpić sześć umownych wariantów konfiguracją wyposażenia z audytu ZTP i dostarczyć widoczne modele w tej samej gałęzi PR #78.

**Architecture:** Importer Python przyjmuje zapis sondy, surową odpowiedź i jawne powiązania GTFS/BusMan, zapisując źródło, czas i hash. `StopFurniture` obsługuje liczniki wyposażenia oraz starsze wpisy bez inwentaryzacji. Nowy zestaw prefabów oddziela wiaty, kosze, ławki poza wiatą i gabloty, aby uniknąć podwójnego zliczania elementów dawnego prefabu.

**Tech Stack:** Python, pytest, Unity 6000.6.6f1, C#, NUnit EditMode, Unity MCP.

**Spec:** Jawne polecenie użytkownika implementacji w istniejącym PR; źródła i powiązania w `docs/unity/STOP_REFERENCE_AUDIT_2026-11-04.md`.

## Global Constraints

- Liczby wyposażenia pochodzą z ZTP; geometria, rozstaw i orientacja są umowne. Brak danych nie oznacza zera.
- Współrzędne przystanków pochodzą z eksportu sieci; nie zmieniać logiki symulacji ani czasu replayu.
- Zachować warianty legacy, LOD, zmianę wysokości z terenem i ukrywanie starego znacznika tylko po ustawieniu modelu.
- Nie nadpisywać lokalnych materiałów, fontu, scen ani cache; nie restartować Unity, nie wykonywać zrzutów przez problematyczne przechwytywanie MCP.
- Nie commitować `data/`, nie zmieniać `TEMAT.md`, Markdown bez fizycznego zawijania akapitów.

## Review Focus

- Import wymaga jawnego kodu BusMan i odrzuca niezgodny, odległy, niepełny lub powtórzony rekord; nie wybiera strony ulicy wyłącznie po nazwie.
- Liczniki null pozostają -1; znane zero nie tworzy wyposażenia. Sumy kategorii są znane tylko wtedy, gdy znane są wszystkie składniki.
- Ponowne `Init` nie dubluje modeli; błędna konfiguracja nie usuwa działającej sceny.
- Każdy element dostaje własną wysokość terenu po obrocie i przesunięciu.
- Wiata modułowa nie zawiera dodatkowych gablot, koszy ani słupka; dzięki temu liczniki ZTP odpowiadają odrębnym modelom. Wygląd oraz ławka wewnątrz wiaty pozostają umowne.

### Task 1: Import zweryfikowanej inwentaryzacji

**Files:** `src/krakbus/viz/stop_equipment.py`, `tests/viz/test_stop_equipment.py`, `tools/geodata/probe_ztp_stops.py`, `configs/config.yaml`, `stop_models.json`.

**Interface:** `build_stop_equipment(settings, probe, response_sha256, max_distance_m)` zwraca nową konfigurację; CLI wymaga plików sondy i surowej odpowiedzi. Parametry dopasowania w `configs/config.yaml`.

- [x] Testy RED: jawny kod i zgodność źródła, odmowa niezgodnych/odległych rekordów, null vs zero, brak mutacji wejścia i sumowanie kategorii.
- [x] Implementacja, testy GREEN, import sześciu rekordów z lokalnego odczytu ZTP, źródło/data/hash w konfiguracji.

### Task 2: Modele, runtime i aktualizacja PR

**Files:** `StopFurniture.cs`, nowy `StopEquipmentPart.cs`, `CityModelBuilder.cs`, nowe prefaby wyposażenia i testy EditMode, dokumentacja i dziennik.

- [x] Testy RED: dwie wiaty w jednym punkcie, znane zero i nieznana liczba, osiem wiat w konfiguracji domyślnej, brak duplikacji po reinit i aktualizacja terenu dla poszczególnych elementów.
- [x] Dodać modułowe prefaby i składanie wyposażenia z jawnym opisem pochodzenia liczników oraz umownego rozmieszczenia.
- [ ] Pełny EditMode oraz pytest, Ruff i wymagane kontrole formatowania; sprawdzić złożenie sześciu przystanków przez MCP bez restartów i zrzutów.
- [ ] Przegląd kodu, aktualizacja dokumentacji i milestone, wpis dziennika, commity/push i pełne przepisanie opisu PR #78 wokół końcowej implementacji.

## Wyniki weryfikacji

Unity EditMode 232/232; Python 748/748; Ruff i wymagane kontrole formatowania bez uwag. Kontrola przez MCP na rzeczywistym `StreamingAssets/data/network.json`: 6 punktów, 42 obiekty (8 wiat, 10 koszy, 18 gablot, 6 umownych słupków), pochodzenie na każdej części. Bez restartu, zapisu scen i przechwytywania obrazu.

Review wykrył niepełną kontrolę atrybutów sondy i możliwość ponownego użycia rekordu źródłowego. Dodano cztery regresje RED/GREEN: niepełne atrybuty, zmieniona geometria, fałszywa odległość i ponownie użyte źródło. Import ponownie odtworzył konfigurację sześciu punktów.
