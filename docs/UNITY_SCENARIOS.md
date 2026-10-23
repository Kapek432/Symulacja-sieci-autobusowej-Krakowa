# Przełączanie scenariuszy 179 w Unity (#44)

`BusReplayDes179` i `BusReplayComparison179` mają listę rozwijaną `Scenariusz do wczytania` z przygotowanymi eksportami: `Bazowy` oraz `Zakłócenie +120 s`. Wymieniana jest flota DES, a mapa, kamera i GPS pozostają na miejscu. Zachowane są bieżąca godzina, pauza, prędkość, skala autobusów oraz widoczność warstwy DES. Zaznaczenie starego autobusu DES jest zamykane; zaznaczenie GPS pozostaje. Wybór na liście pokazuje opis wariantu, a przycisk `Wczytaj` uruchamia jego wczytanie. Samo otwarcie listy ani podgląd innego wariantu nie zmienia replayu. Podpis `Aktywny` i run_id odnoszą się do rzeczywiście wczytanego przebiegu. Przycisk jest nieaktywny, gdy wybrano już aktywny wariant.

## Przygotowanie danych

Wymagany jest lokalny rozkład GTFS i `unity/Assets/StreamingAssets/data/des_179/network.json`, zgodnie z [instrukcją eksportu](EXPORT_UNITY.md). Przy wyłączonym Play, z korzenia repozytorium:

```bash
uv run python -m krakbus.viz.scenario_demo
```

Polecenie korzysta z `configs/replay/179_m3_chronological.yaml`, dnia 14.10.2026 i seeda 0. Zapisuje dwa osobne runy w `data/processed/sim/` i odpowiadające JSONL/metadane w `StreamingAssets/data/des_179/`: `2026-10-14_179_demo_base_simpy_s0_replay_179` oraz `2026-10-14_179_demo_plus120_simpy_s0_replay_179`. Nie nadpisuje istniejącej pary; przy kompletnych plikach można od razu używać scen, a nową parę przygotować przez `--seed`. Po zmianie seeda trzeba wskazać nowe pliki w `ReplayApp.scenarios` oraz początkowym `positionsFile` lub `comparisonFile`.

Oba przebiegi stosują `chronological-v1`, minimum odcinka 1 s, te same parametry, rozkład i losowania. Warunek brzegowy pokazu to `delta`; dla 179 w tym dniu nie ma kursów brzegowych. Wariant zakłócony dodaje 120 s do wspólnego pola `u` na skierowanym odcinku `10560 → 11248`, w oknach 07:00–07:30, według rozkładowego odjazdu. Przy porównaniu opóźnień należy zestawiać te same zdarzenia przyjazdu na tym samym przystanku; w tej samej chwili zegara autobusy mogą znajdować się na różnych odcinkach, więc bieżąca wartość w panelu nie musi różnić się dokładnie o 120 s. To istniejąca mechanika S2, bez logiki symulacji w C#; zakłócenie wpływa na dalsze przystanki i pętle. Nie oznacza dodania 120 s do całego replayu ani do każdego autobusu.

Parametry M3 są punktem startowym wariantu chronologicznego, który wymaga osobnej oceny kalibracji i walidacji. Pokaz jest jedną sparowaną realizacją, bez wnioskowania statystycznego o skuteczności interwencji. Historyczne wyniki i rejestry M3–M5 pozostają dostępne i nie są nadpisywane.

## Użycie i kontrola zgodności

1. Otwórz jedną z dwóch scen 179 i uruchom Play. Scenariusz początkowy to `Bazowy`.
2. Ustaw np. 07:35, zatrzymaj odtwarzanie i wybierz autobus DES `20261013_1|179-14` albo `20261013_1|179-13`.
3. Rozwiń listę `Scenariusz do wczytania`, wybierz `Zakłócenie +120 s` i przeczytaj opis: Konopnickiej → Jubilat, 07:00–07:30, dodatkowe 120 s na przejazd wskazanego odcinka. Kliknij `Wczytaj`. Po wymianie floty wybierz ponownie autobus DES; kamera i godzina pozostają na miejscu, a podpis `Aktywny` pokazuje wariant zakłócony. Aby wrócić, wybierz `Bazowy` i ponownie kliknij `Wczytaj`.
4. W scenie porównania GPS pozostaje tym samym źródłem odniesienia. GPS wyznacza zakres zegara; gdy GPS nie ma, zakres wynika z DES. W samodzielnym DES etykiety początku i końca osi aktualizują się według wybranego eksportu.

Nowy plik jest wczytywany, sprawdzany i budowany przed usunięciem starej floty. Wymagana jest zgodność źródła, origin, GTFS, daty, lokalnego zegara, `scenario_pair_id`, seeda, wariantu modelu i minimum czasu odcinka. `scenario_pair_id` jest hashem wspólnej konfiguracji pary i opisem jej interwencji; nie służy jako uniwersalny identyfikator scenariusza między różnymi eksperymentami.

Integralność kandydata jest sprawdzana przez `sha256` JSONL z nagłówka. Brak pliku lub nagłówka, ucięty albo uszkodzony eksport i niezgodne metadane wyświetlają komunikat bez wymiany działającej floty. Jeśli nowy zakres zegara nie obejmuje aktualnej godziny, przełączenie zostaje odrzucone; można przewinąć do wspólnego zakresu i spróbować ponownie. Nie przesuwamy godziny automatycznie. Przy powrocie do poprawnego eksportu komunikat znika.

## Weryfikacja

Obie trajektorie obejmują po 246/246 kursów, 6027 zdarzeń i 15 bloków; eksporty mają po 212672 próbek. W obu minimalny czas odcinka wynosi 1 s, bez błędów chronologii. Zakłócenie obejmuje cztery przejazdy odcinka i zmienia 32 zdarzenia przyjazdu w czterech kursach; maksymalna różnica opóźnienia wynosi 120 s. Szczegóły pochodzenia i kontroli są w `docs/benchmarks/unity_scenarios_2026-10-23.json`. Testy: 533/533 Python, 148/148 Unity EditMode oraz `uv run ruff check src tests` bez uwag.

W kontroli Play Mode potwierdzono rzeczywisty postęp klatek, powrót `Bazowy → Zakłócenie +120 s → Bazowy` i zachowanie GPS, mapy, kamery, pauzy i godziny 07:35. Nazwa scenariusza i run_id mieszczą się w panelu. Pierwsza zmiana scenariusza zajęła około 5 s na komputerze użytym do kontroli; plik jest wczytywany synchronicznie, więc na ten czas odtwarzanie może się zatrzymać. To pomiar pojedynczego przełączenia, nie benchmark FPS.

Rozwinięta lista przechwytuje kliknięcia, więc wybór opcji i kliknięcie poza listą w celu jej zamknięcia nie sterują kamerą ani nie zaznaczają autobusu w tle. Opis `Bazowy` oznacza brak dodatkowego zakłócenia, a nie brak zwykłych opóźnień modelu.

## Budynki na mapie 179

Obie sceny pokazu wczytują również LoD1 z `buildings_city_179/buildings.json`. Odtworzenie z już pobranych arkuszy, warunki zgodności mapy i rozmiar paczki opisano w [UNITY_BUILDINGS.md](UNITY_BUILDINGS.md#sceny-des-i-porównania-na-mapie-city_179). B / „Budynki” przełącza zabudowę niezależnie od OSM, GPS i DES; zmiana scenariusza zachowuje warstwę oraz jej widoczność.
