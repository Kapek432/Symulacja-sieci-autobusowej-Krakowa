# Czytelniejszy pokaz Unity - plan implementacji

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Gotowe kadry oraz czytelne oznaczenie klikniętego autobusu i jego linii przy małym koszcie odtwarzania.

**Architecture:** Komponent prezentacji korzysta z istniejącego SelectionPanel i CameraRig. Osobny pomocnik wyznacza kadry z dostępnej sieci, a nakładka buduje geometrię tylko jednej linii i odświeża ją po zmianie zaznaczenia lub powierzchni. Jedna etykieta ekranowa i jedna obwódka nie tworzą pracy dla całej floty.

**Tech Stack:** Unity 6000.6, C#, istniejący Canvas/TMP, EditMode NUnit i Unity CLI.

**Spec:** Krótki projekt zatwierdzony w rozmowie 28.10: Miasto/Linia/Jubilat/Pętla dopasowane do danych; etykieta linii, GPS/DES i opóźnienia klikniętego autobusu; podświetlenie całej linii, bez sugerowania dokładnej geometrii pojedynczego kursu. Kliknięcie pustego miejsca usuwa zaznaczenie, a innego pojazdu przenosi je. Bez automatycznego parowania GPS i DES.

## Ograniczenia

- Zachować dotychczasowe sceny, dane i lokalne materiały użytkownika. Nie usuwać cache Unity.
- Praca w bieżącym katalogu otwartego edytora na osobnej gałęzi, bez drugiego checkoutu i drugiej kopii cache.
- Brak nowego renderowania całej floty, cieni i efektów pełnoekranowych. Maksymalnie jedna dodatkowa geometria linii; odbudowa rozłożona na klatki, etykieta odświeżana co 0,2 s.
- Nie zmieniać parametrów symulacji i interpretacji danych. Nie nazywać zaznaczenia całej linii trasą pojedynczego kursu.

## Review Focus

- Brak linii 179 lub znanego przystanku: brak mylącego kadru i brak wyjątku.
- Zmiana kursu/linii w tym samym pojeździe: etykieta i geometria podążają za stanem.
- Ukrycie warstwy, przewinięcie poza widoczność lub zmiana scenariusza: zaznaczenie i nakładki znikają.
- Przyciski i etykieta nie powodują przypadkowego przesunięcia kamery lub wyboru pojazdu pod interfejsem.
- Zmiana wysokości terenu: nakładka nie pozostaje w starej wysokości; odbudowa ma ograniczoną pracę na klatkę.

## Zadania

- [x] 1. Zapisać bazowy pomiar sceny 179. Dodać regresje dostępności kadrów, filtrowania geometrii linii i etykiety; uruchomić je przed implementacją i potwierdzić brak nowego zachowania.
- [x] 2. Dodać ReplayCameraPresets, SelectedRouteOverlay oraz ReplayPresentation. Wpiąć komponent w ReplayApp, a prostokąty UI w istniejącą blokadę wejścia i etykiety przystanków. Uruchomić regresje i cały EditMode.
- [x] 3. Sprawdzić na żywo scenę porównania 179 oraz miasta: przyciski, zmiana zaznaczenia, pauza, przewijanie i ukrywanie warstw; obejrzeć zrzut i konsolę. Porównać koszt przy stałym kadrze, bez nakładki i z aktywnym zaznaczeniem.
- [x] 4. Wykonać niezależny przegląd całej zmiany, uzupełnić dokumentację, właściwą checklistę i dziennik. Commit/PR dopiero na polecenie użytkownika.

## Odbiór

190/190 EditMode; regresje obserwowane jako nieudane przed implementacją oraz poprawkami kadru, wstęgi i układu etykiety. Niezależny przegląd wykrył trzy usterki, poprawione i ponownie sprawdzone bez pozostałych blokad. Sześć ważnych próbek A/B z pełnym fokusem: p95 179 około 17 ms; miasto około 18 ms. Pierwszy pomiar bazowy z niespójną transformacją kamery wykluczono; porównanie oparto na parach po natychmiastowym SetView. Źródła, liczby i ograniczenia: docs/benchmarks/replay_presentation_2026-10-28.json.
