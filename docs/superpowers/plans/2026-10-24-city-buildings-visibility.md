# Widoczność budynków miasta — plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ograniczyć rysowanie dalekich kafelków budynków i ich cieni, zachowując pełny widok w zbliżeniu.

**Architecture:** Opcjonalna polityka w buildings.json pochodzi z configs/config.yaml. BuildingsView przechowuje renderery, stan histerezy i granice siatek; aktualizuje je przy zmianie kamery bez przebudowy geometrii. Starsze paczki działają bez nowej polityki.

**Tech Stack:** Python/pytest, Unity 6000.6.6f1/C#, NUnit EditMode, Unity MCP.

**Spec:** [projekt](../specs/2026-10-24-city-buildings-visibility.md).

## Global Constraints

- Nie zmieniać surowych danych, TEMAT.md, istniejących scen wycinka ani lokalnego ShelterGlass.mat; nie usuwać cache Unity.
- Progi: pokazanie 0,025, histereza 0,8, cienie 0,18, interwał 0,1 s; wartości w configs/config.yaml i manifeście.
- Markdown bez fizycznego zawijania akapitów; dokumentacja i dziennik po zakończeniu.
- Praca w bieżącym checkoutcie na istniejącej gałęzi feature/10-city-buildings-check: otwarty edytor i lokalne paczki wymagają tego samego projektu. Bez nowego worktree i bez PR do czasu polecenia użytkownika.

## Review Focus

- Globalne wyłączenie budynków pozostaje skuteczne także po zmianie kamery.
- Powrót do zbliżenia oraz pauza odtwarzania nie blokują przywrócenia brył i cieni.
- Zmiana FOV/kamery ortograficznej oraz brak kamery mają jawne zachowanie.
- Stare manifesty i sceny wycinka zachowują poprzednie ustawienia.
- Benchmark nie obejmuje kosztu zrzutów i potwierdza aktywność okna przez cały pomiar.

## Zadanie 1: polityka i renderery

- [x] Dodać regresje eksportu ustawień i odrzucania błędnych wartości; uruchomić RED.
- [x] Dodać sekcję rendering, walidację eksportu i parsera Unity; stare paczki pozostawić bez polityki.
- [x] Dodać regresje rzeczywistych rendererów: odległość, histereza, cienie, wyłączenie warstwy, powrót, kamera ortograficzna i brak kamery; potwierdzić RED.
- [x] Wdrożyć politykę w BuildingsView, cache rendererów i aktualizację tylko po zmianie kamery, z limitem częstotliwości.
- [x] Uruchomić pełne EditMode i testy Python związane z eksportem, Ruff oraz w razie szerszych zmian pełny pytest. Wynik: 183/183 EditMode, 567/567 pytest, Ruff bez uwag.

## Zadanie 2: scena i pomiary

- [x] Odtworzyć paczkę lokalną z tymi samymi źródłami i potwierdzić niezmienione siatki. Generacja geometrii 3276ffbc8113f1c9; wszystkie SHA plików poprawne.
- [x] W edytorze podłączyć nową paczkę do BusReplayCity; zachować stare sceny.
- [x] Zmierzyć pełny start, bliski/daleki kadr i przejście kamery. Porównać z pełnymi budynkami, bez zrzutów podczas pomiaru; zapisać fokus i liczniki. Sześć ważnych prób oraz ważny powtórny start; przejście to panning na wysokości 650 m, bez pomiaru zoomu.
- [x] Sprawdzić UI, powrót po ukryciu i ruch; wykonać zrzuty i krótki materiał poza pomiarem. 14 kontroli Play Mode, dwa obejrzane zrzuty i 8 s MP4; zapis pozycji potwierdza ruch 26 pojazdów.
- [x] Zapisać raport, dziennik, checklistę i instrukcję. Zlecić jeden końcowy przegląd świeżemu reviewerowi; poprawić istotne uwagi przed zakończeniem. Przegląd bez uwag; zmiany pozostają robocze, bez PR.

## Zadanie 3: pełny odbiór #10 przed PR

- [x] Zmierzyć właściwy zoom miasto → zbliżenie → miasto, z pełną i ograniczoną zabudową, z fazami stabilizacji LOD i bez zrzutów podczas pomiaru.
- [x] Zweryfikować aktualną scenę porównania 179: oba źródła, budynki, NMT/OSM i oba umowne warianty przystanku; zapisać zrzuty i stan.
- [x] Zmapować sześć kryteriów issue na dowody, doprecyzować osiągalny budżet i pokrycie oraz zweryfikować komendy odtworzenia.
- [x] Uzupełnić dziennik, raport i checklistę. PR dopiero po ukończeniu zakresu; sprawdzenie po merge jest kontrolą integracyjną, nie warunkiem przygotowania PR.

## Dziennik decyzji wykonania

- Ruling: filtrowanie całych kafelków — obecne siatki są scalone, a rozdzielanie pojedynczych budynków wymagałoby nowego eksportu geometrii. Ceną jest znikanie grup brył; histereza ogranicza miganie, ale nie zapewnia płynnego zanikania.
- Ruling: polityka opcjonalna w manifeście — progi pozostają w konfiguracji Pythona, bez rozjeżdżających się domyślnych wartości C#; stary eksport zachowuje zachowanie.
- Ruling: pierwsza próba startu wykluczona z powodu utraty fokusu — zachowano ją w raporcie i powtórzono pełny start, uzyskując 1288/1288 obserwowanych klatek z fokusem. Rozdzielczość startu 3456×1826 różni się od prób klatek 2560×1440 i jest jawnie zapisana.
- Ruling: brak poprawy panningu pozostaje wynikiem, nie powodem do ukrywania próby — poprawa dotyczy szerokiego kadru. Właściwy zoom/zmiana LOD i odbiór scalonego main pozostają w #10 poza ukończonym zakresem polityki budynków.

- Ruling odbioru #10: po poleceniu użytkownika zakres rozszerzono o właściwy zoom i integrację 179 przed PR. Przyjęto lokalny budżet p95 16,7 ms statycznie / 33,3 ms zoom; maksymalna klatka 82,8 ms pozostaje jawnym ograniczeniem. Kontrola po merge nie blokuje PR.
