# Optymalizacja istniejącej mapy Krakowa — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:executing-plans. Kontynuacja zatwierdzonego wykonania inline; użytkownik zatwierdził propozycje optymalizacji słowem „robimy”.

**Goal:** Zmniejszyć koszt widoku miasta i skoki podczas przesuwania, zachowując pełne pokrycie, wygląd mapy, teren, replay i stare paczki.

**Architecture:** Rozszerzenie istniejących poziomów kafelków: opcjonalne wypalone tekstury mapy zastępują geometrię OSM na dwóch dalekich poziomach, a bramka ruchu odracza przebudowę szczegółów do 200 ms po uspokojeniu kamery. Istniejące paczki są optymalizowane bez PBF i pobierania NMT; publikacja pozostaje atomowa. Kolejne optymalizacje floty i cache są dobierane na podstawie pomiaru wyłączeń, z zachowaniem ograniczeń pamięci.

**Tech Stack:** Istniejące Python/rasterio/numpy/Pillow i Unity 6000.6.6f1, bez zmiany wersji pakietów.

**Spec:** Zatwierdzony w rozmowie projekt: tani daleki widok, szczegóły po postoju, cache powrotów, ograniczenie pracy obiektów poza kadrem. Kontrakt pokrycia i wysokości: [specyfikacja mapy](../specs/2026-10-21-unity-city-map-design.md).

## Global Constraints

- Zachować wszystkie 397 kafelków, NMT/NoData, oba style, geometrię bliskiego OSM, trasy, mosty, wybieranie i seek. Nie przenosić symulacji do renderera.
- Brak tekstury optymalizowanej oznacza dawny tryb. Błędny SHA nie daje pozornie poprawnego obrazu.
- Nie nadpisywać starej generacji, także gdy pliki są współdzielone twardymi dowiązaniami. Nowe pliki mają nowe nazwy; indeks publikować dopiero po kontroli kompletności.
- Uwzględnić rzeczywiste rozmiary dwóch tekstur, odmienną pamięć szczegółu i koszt zasobów oczekujących na zwolnienie.
- Nie zmieniać ShelterGlass.mat, specyfikacji M5 ani TEMAT.md. Markdown bez fizycznego zawijania akapitów. Kontynuować feature/57-unity-city-map, ponieważ Editor i lokalne dane są w tym checkoutcie.

## Review Focus

- NoData i północ PNG pozostają zgodne z dawną paczką; wypalenie mapy nie zmienia samplera.
- Zmiana stylu oraz LOD nie traci ani nie podwaja OSM.
- Długotrwały ruch kamery nie głodzi zwalniania cache; stop uruchamia końcowe właściwe żądanie.
- Przerwanie migracji lub błędne źródło nie narusza starego indeksu ani starej generacji.
- Powrót do miejsca, pauza i seek nie pozostawiają starych wysokości/pozycji; budżet obejmuje cache.

## Task 1: pomiar wyłączeń

- [x] W aktywnym Unity wykonać tę samą nieruchomą kamerę i czas replayu: pełny obraz, OSM wyłączone, flota wyłączona (35 s każda). Przywrócić ustawienia po zakończeniu.
- [x] Zapisać wynik i wybrać kolejność na podstawie zmiany mediany/p95 i draw calls.

## Task 2: wypalona mapa dalekich poziomów

Pliki: `city/overview.py`, `city/layers.py`, `city/cli.py`, `city/model.py`, `Core/CityManifest.cs`, `Runtime/CityTileView.cs`, testy Python i CityTileFilesTests.

- [x] RED: orientacja północy, kolejność kolorów, maska, bezpieczne ścieżki, niezmienność starej generacji i błąd SHA. Unity: brak siatek OSM dla wypalonej tekstury, działające oba style i rzeczywista pamięć tekstur różnych rozmiarów.
- [x] GREEN: `bake_level(root, level, size)` rasteruje gotowe trójkąty do stylizowanej ortofotomapy; `--stage overview` migruje istniejącą pełną paczkę. Pole `map_texture` jest opcjonalne i objęte SHA. Pełny przyszły eksport tworzy ten sam format.
- [x] Testy, migracja pełnych lokalnych danych i sprawdzenie pokrycia, obrazu i pamięci. Commit zakresu.

## Task 3: spokojna kamera i koszt CPU

Pliki: `Core/CityCameraMotion.cs`, `Runtime/CityView.cs`, `Core/CityTileSelection.cs`, konfiguracja, testy EditMode.

- [x] RED: ruch/obrót/zoom wstrzymują przebudowę; po 200 ms bez ruchu wraca; małe drgania nie powodują wiecznego odroczenia. Początkowa kamera zachowuje zgodność testów loadera.
- [x] GREEN: zwolnienia cache są zbierane zawsze, a wybór i przebudowa LOD czekają na spokój. Planer otrzymuje rzeczywiste koszty widoku ogólnego i tańsze koszty dalekich siatek.
- [x] Na podstawie pomiaru floty ograniczyć zbędne aktualizacje wyglądu; nie pomijać zegara/danych ani zaznaczonego autobusu. Zweryfikować pauzę, seek i wyjście/wejście w kadr.
- [x] Zmierzyć przejazd, powrót i budżet pamięci; ewentualną pulę cache wdrożyć tylko w zakresie uzasadnionym pomiarem. Commit zakresu.

## Task 4: odbiór i dokumentacja

- [x] Pełne Python/Ruff i Unity EditMode, powtórzone próby miasta/zbliżenia/ruchu kamery na tych samych parametrach, kontrola wzrokowa obu stylów i replayu.
- [x] Świeży niezależny przegląd całej zmiany, poprawki istotnych uwag i wymagane regresje.
- [x] Zaktualizować UNITY_CITY, milestone U i górny wpis DZIENNIK z rzeczywistymi wynikami, bez obiecywania FPS przed pomiarem; commit.

## Wynik wykonania

Implementacja: fd11d59a. Python 473/473, Unity 111/111, Ruff i kontrola paczki bez uwag. Przegląd niezależny zakończony po poprawce atomowego PNG. Oba style, zaznaczenie, pauza, seek i zmiana LOD sprawdzone w runtime. Pomiar przejazdu p95 460,2→32,4 ms, ale pełny widok miasta uległ regresji, a długie klatki pozostały; odbiór całej wydajności jest otwarty w milestone U. Powtórzony przejazd o zmienionej wysokości oraz próba bez fokusu nie stanowią zgodnego porównania. Dodatkowy cache odłożony na podstawie kosztu pamięci i poprawy przejazdu; pełne wyniki i ograniczenia: [UNITY_CITY](../../unity/UNITY_CITY.md).
