# M5 #33 - ocena chronologicznego baseline C1

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Zakończono osobną ocenę C1 zgodnie z [protokołem](../experiments/M5_33_BASELINE_CHRONO.md). To baseline przy oryginalnym zapasie x1, bez szoku, bez kalibracji i bez pełnego skanu. Historyczny smoke pozostaje zachowany; C1 nie zastępuje aktywnego rejestru.

## Wykonanie i poprawność czasowa

Wykonano 18 sparowanych jednostek dzień/zakres/replikacja, łącznie 36 realizacji historycznych i C1. Trzy dni 06/08/14.10.2026, dwa zakresy city/network27, po trzy replikacje z pierwszych seedów replication_seeds(408,30). Parametry i losowania pozostają wspólne; w C1 dodano min_travel_s=1 s oraz fizyczną dostępność pojazdu, z zachowaniem planowego postoju początkowego i minimum obrotu. Dla replikacji 0 zapisano 1857578 zdarzeń.

We wszystkich 18 realizacjach C1: zero ujemnych czasów jazdy, zero nakładających się kursów i zero naruszeń minimum obrotu. Zapisane zdarzenia mają kompletne unikalne klucze i skończone czasy; wszystkie odcinki C1 mają co najmniej 1 s w tolerancji 1 mikrosekundy. Na rzeczywistym city pierwszego dnia/replikacji wynik wektorowy porównano do operational bez polityki.

Maksymalna różnica względem operational wynosi 2.54e-09 s, poniżej tolerancji 1 mikrosekundy. Zgodność nie ogranicza się do przykładu testowego. W nowym kernelu sztucznie pomnożony layover_in_s niezgodny z rozkładem jest odrzucany, zamiast być interpretowany jako dodatkowy fizyczny czas.

- `city_active_per_day`: średnia zmiana opóźnienia wszystkich symulowanych zdarzeń na realizację mieści się w [10.417; 11.266] s. To rozrzut dziewięciu pomiarów, nie CI.
- `network27`: średnia zmiana opóźnienia wszystkich symulowanych zdarzeń na realizację mieści się w [7.863; 9.171] s. To rozrzut dziewięciu pomiarów, nie CI.

## Zgodność rozkładów z obserwacjami

Porównano medianę i p90 przyjazdów na wspólnych kluczach dobrych obserwacji, przy planowych przyjazdach [05:00,23:00). Wyniki poniżej to mediana bezwzględnej luki między statystyką symulowaną a obserwowaną w dostępnych kombinacjach linia/dzień/replikacja city. Poniżej 30 par wynik ma NaN. To opis stałych dni i trzech losowań, bez naukowego CI, bez ważenia pasażerami i bez dowodzenia poprawy na nowych danych. Grupy route i group pokazano osobno.

- `group`, median: historyczna luka 49.743 s, C1 47.867 s; 1005 dostępnych porównań; luka wzrosła w 28.56% porównań.
- `group`, p90: historyczna luka 109.543 s, C1 110.411 s; 1005 dostępnych porównań; luka wzrosła w 41.79% porównań.
- `route`, median: historyczna luka 59.134 s, C1 57.815 s; 234 dostępnych porównań; luka wzrosła w 33.76% porównań.
- `route`, p90: historyczna luka 137.582 s, C1 135.737 s; 234 dostępnych porównań; luka wzrosła w 26.50% porównań.
- Wszystkie dostępne porównania city, median: mediana bezwzględnej luki 50.921 -> 50.189 s.
- Wszystkie dostępne porównania city, p90: mediana bezwzględnej luki 113.255 -> 114.316 s.

Zmiana jest mieszana: fizyczna poprawność została osiągnięta, lecz nie ma podstaw do globalnego uznania C1 za empirycznie lepszy model. Nie uruchomiono dopasowania ani nie wybrano parametrów według valid. Należy osobno ocenić kalibrację w chronologicznym kontekście; zachować granicę calib/valid i historyczne wyniki LOO. Wykres punktowy obejmuje tylko linie z pełnym wsparciem wszystkich dziewięciu porównań; pełna tabela zachowuje także NaN.

## Artefakty, odtworzenie i sprawdzenia

Katalog lokalny: data/processed/scenarios/m5-chronology-baseline-c1-v4. Wersje v1/v2/v3 pozostają próbami technicznymi. Finalna v4 ponawia całość po uporządkowaniu importów, dodaniu kontroli niefinitywnego szumu całej tablicy oraz zachowaniu w tabelach linii nocnych bez wsparcia dziennego, także przy całkowicie pustej tabeli obserwacji. Poprawki raportowania nie zmieniają symulacji ani wyboru parametrów. Zmiana nie podmienia historycznego smoke.

```bash
uv run -m krakbus.scenarios.chronology_baseline --design docs/experiments/M5_33_PROTOKOL.yaml --output data/processed/scenarios/m5-chronology-baseline-c1-v4
```

Przy istniejącym katalogu użyj --resume, zgodnej wersji kodu oraz utrwalonego inputs/design.yaml. Pełne źródła modeli, bank i sieci są w partycji inputs; opóźnienia obu kontekstów dla replikacji 0 w events.parquet, diagnostyka wszystkich replikacji w audit.parquet, a porównania wsparcia w route-comparison.parquet. Pliki audit-summary.parquet, route-comparison.csv, distribution-gap-summary.csv i dwa PNG w reports/ są pochodnymi. checks.json zawiera kontrolę SHA i wznowienia; verify_baseline.py i generate_report.py odtwarzają kontrolę i to podsumowanie. Dane pozostają poza Gitem.

Manifest run SHA `e53d9096ed47ff538e0e16ccce6486c15776199f3d4fc18d9b6bdc97a6faa4b8`. Wznowienie sprawdzono dla 106 plików partycji: wszystkie mtime pozostały identyczne. Kontrola dotyczy wszystkich 18 partycji, a pełnych zdarzeń wszystkich zapisanych realizacji replikacji 0.

Nowe testy obejmują zgodność z operational przy dodatnim pierwszym postoju, zachowanie minimum jazdy, dostępność uciętego poprzednika, odmowę sztucznego zapasu, odrzucenie niefinitywnego szumu poza wyborem oraz porównanie rozkładów wyłącznie na wspólnych kluczach. Wynik pełnej regresji, Ruff i formatowania zapisano w dzienniku.

## Co dalej z #33

C1 daje fizycznie poprawny baseline dla oryginalnego rozkładu. Nie rozstrzyga jeszcze, jak zmieniać zapas w skanie. Przy stałym rozkładzie mnożnik efektywnego L pozostaje algebraiczną zmianą reguły, a nie dodatkowym czasem między kursami. Potrzebny jest nowy projekt porównania, np. rzeczywista zmiana rozkładu lub obiegów z bilansem zasobów. Nie przenosimy starej siatki automatycznie do kernela C1 i nie maskujemy jej konfliktu przez max z granicą fizyczną. Pełny N=30 i #33 pozostają otwarte; nie wykonano #34/#35 ani rozszerzenia S4/S5.
