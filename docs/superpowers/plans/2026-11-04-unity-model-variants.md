# Wariant standardowego autobusu Unity - plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dodać umowny autobus 12 m i jawny wybór prefabu replayu bez zmiany domyślnego wyglądu istniejących scen.

**Architecture:** Istniejący `CityModelBuilder` generuje osobny prefab i współdzielone siatki. Opcjonalny `ReplayApp.busPrefab` trafia do `BusFleet.Init`, także przy zmianie scenariusza. `BusAppearance.physicalLength` określa minimalną długość collidera.

**Tech Stack:** Unity 6000.6.6f1, C#, NUnit EditMode, Unity MCP.

**Spec:** `docs/unity/UNITY_MODEL_VARIANTS.md`.

## Global Constraints

- Zachować domyślny model przegubowy, metry, pivot na gruncie, przód +Z, drzwi +X, LOD i oznaczenia źródeł oraz opóźnień.
- Nie wnioskować typu taboru z vehicle_id i nie deklarować wiernej rekonstrukcji konkretnego pojazdu.
- Zachować lokalne zmiany materiałów Lime i ShelterGlass poza commitami; nowe menu generatora ma tylko odczytywać istniejące materiały.
- Nie dodawać danych z `data/` i nie zmieniać `TEMAT.md`.

## Review Focus

- Domyślne wywołania `BusFleet.Init` zachowują zgodność; oba miejsca tworzenia flot w `ReplayApp` przekazują prefab.
- Zmiana scenariusza nie przywraca potajemnie domyślnego modelu.
- Collider standardowego autobusu nie pozostaje długi jak przegubowy po odświeżeniu wyglądu; daleki marker nadal jest wybieralny.
- Generator dodatkowego autobusu nie zapisuje istniejących materiałów ani prefabów.
- Standardowy prefab ma wszystkie referencje wymagane przez zaznaczenie, LOD i numer linii.

### Task 1: Model, integracja i odbiór

**Files:** `unity/Assets/Scripts/Editor/CityModelBuilder.cs`, `unity/Assets/Scripts/Runtime/{ReplayApp,BusFleet,BusAppearance}.cs`, `unity/Assets/Tests/EditMode/CityModelsTests.cs`, nowe assety `KrakowStandardBus*`, dokumentacja Unity i milestone U.

**Interfaces:** `BusFleet.Init(..., GameObject modelPrefab = null)`; `ReplayApp.busPrefab` jako opcjonalny prefab całej floty, wspólny dla źródeł; `BusAppearance.physicalLength = 18f`, standardowy prefab ustawia 12f.

- [x] Uruchomić bazowy zestaw EditMode. Expected: zielony wynik lub jawne rozpoznanie istniejących problemów. Wynik: 194/194.
- [x] Dodać testy brakującego prefabu standardowego, jego rozmiaru, LOD i referencji; uruchomić i potwierdzić brak modelu. Expected: nowe przypadki RED. Wynik: trzy przypadki RED, brak prefabu.
- [x] Dodać generator osobnego standardowego autobusu i wygenerować assety bez przebudowy starych modeli. Expected: testy geometrii GREEN, stare materiały bez zmian względem lokalnego wejścia. Wynik: 15/15, zgodne SHA-256 materiałów.
- [x] Dodać test jawnego prefabu we flocie, zachowania źródeł, kolorów, zaznaczenia, czasu i collidera dla obu wariantów. Dodać interfejsy i integrację. Expected: testy GREEN, domyślne wywołania zgodne.
- [x] Uruchomić pełny EditMode, kontrolę kompilacji, Python pytest i Ruff. Expected: brak nowych regresji; ewentualne problemy opisać z dowodem. Wynik: 204/204 EditMode, 729 pytest, Ruff bez uwag.
- [x] Sprawdzić oba modele w Unity na próbce repozytorium i wykonać zrzuty. Expected: widoczne dwa różne nadwozia, działający replay i wybór, zgodne LOD. Wynik: porównanie bliskie/dalekie obu modeli i rzeczywisty replay GPS nowego modelu; pełne obs/sim tylko w testach syntetycznych.
- [x] Uaktualnić dokumentację i dziennik, zaznaczyć zakończone elementy pierwszego etapu bez zamykania rekonstrukcji przystanków. Implementacja `8acad27`; dokumentacja w niniejszym commicie, PR #78.
