# Jawne przypisania modeli floty - plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pokazać oba modele autobusów jednocześnie przez jawne przypisania identyfikatorów pojazdów.

**Architecture:** Serializowana tablica `ReplayApp.busModels` zawiera `BusFleet.ModelAssignment` z `vehicleId` i `prefab`. `BusFleet.Init` waliduje całą tablicę przed tworzeniem widoków; wybór to dokładny identyfikator, następnie model floty, następnie domyślny przegubowy. Oba miejsca tworzenia flot otrzymują identyczną konfigurację. Panel zaznaczenia pokazuje umowny model; osobna scena demonstracyjna korzysta wyłącznie z próbki repozytorium.

**Tech Stack:** Unity 6000.6.6f1, C#, NUnit EditMode, Unity MCP.

**Spec:** Zatwierdzony w rozmowie następny etap #43: mieszana flota z jawnymi przypisaniami i oznaczeniem demonstracyjnego charakteru, bez brakujących danych kalibracji.

## Global Constraints

- Nie wyprowadzać typu taboru z linii ani identyfikatora; przypisania demonstracyjne nie potwierdzają rzeczywistej obsady.
- Zachować `Bus Prefab` i stare sceny, LOD, źródła obs/sim, zaznaczenie i zmianę scenariuszy.
- Wpis spoza obecnego eksportu jest dozwolony, bo konfiguracja obejmuje oba źródła i kolejne scenariusze; dopasowanie jest dokładne, bez normalizacji i prefiksów.
- Odrzucić powtórzony identyfikator, pusty identyfikator, pusty wpis i niepoprawny prefab przed utworzeniem choćby jednego autobusu.
- Zachować lokalne materiały i `.codex/` poza PR; nie commitować danych i nie edytować `TEMAT.md`.

## Review Focus

- Jawne przypisanie wygrywa z fallbackiem i przetrwa zmianę scenariusza.
- Tablica jest opcjonalna; pojazd nieobecny w mapowaniu zachowuje dotychczasowy wygląd.
- Nieważny wpis dla pojazdu spoza aktualnej próbki również jest walidowany.
- Nazwy techniczne prefabów nie trafiają do panelu użytkownika; panel odróżnia wygląd umowny od danych obserwacyjnych.

### Task 1: Przypisania, demo i weryfikacja

**Files:** `BusFleet.cs`, `ReplayApp.cs`, `BusView.cs`, `SelectionPanel.cs`, testy EditMode, nowa scena `BusReplayMixedFleetDemo`, dokumentacja wariantów i dziennik.

**Interfaces:** `[Serializable] BusFleet.ModelAssignment { public string vehicleId; public GameObject prefab; }`, `ReplayApp.busModels`, opcjonalny ostatni parametr `BusFleet.Init(..., ModelAssignment[] modelAssignments=null)`, `BusView.ModelDescription` do wyświetlenia w panelu.

- [x] Dodać i uruchomić testy mieszanej floty, fallbacku, walidacji i zachowania przypisania po zmianie scenariusza. Expected: RED przed implementacją. Wynik: 9/9 nowych przypadków RED.
- [x] Dodać serializowane przypisania i walidację przed tworzeniem floty. Przekazać konfigurację w obu ścieżkach `ReplayApp`. Expected: GREEN nowych testów. Wynik: pełny EditMode 213/213.
- [x] Pokazać opis modelu umownego w panelu zaznaczenia i sprawdzić wynik testem.
- [x] Utworzyć osobną scenę demo na próbce repozytorium, z jawnymi wpisami dla pojazdów 120 i 652 i domyślnym modelem przegubowym dla reszty. Expected: oba typy w tej samej flocie, bez zmiany podstawowych scen. Decyzja: dodatkowy wpis 652 pozwala rozpocząć pokaz obok przegubowego 662, około 32,39 m dalej; 120 jest oddalony od najbliższego autobusu o około 702 m na początku próbki.
- [x] Uruchomić pełny EditMode i wymagane kontrole Pythona/Ruff; w Play sprawdzić demo, wybrany model i panel. Wynik: 213/213 EditMode, 729 pytest; 2 modele standardowe i 535 przegubowych w Play. Ostrzeżenie wewnętrzne PlayerLoop podczas zrzutu MCP opisano w dokumentacji, Play zatrzymano.
- [x] Przegląd i dokumentacja, milestone; dziennik z commitami i aktualizacja PR #78 w commitach kończących ten etap, bez zamykania całego #43.
