# M5 #33 - audyt fizycznej rezerwy C2

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Wykonano [protokół C2](../experiments/M5_33_ROZKLAD_C2.md): 24 deterministyczne plany pełnej sieci, trzy dni 06/08/14.10.2026 i osiem mnożników rezerwy ponad max(minimum obrotu, pierwszy postój). Zachowano liczbę kursów, obiegów, identyfikatory i kolejność, czasy jazdy i postoje. Kursy przesunięto rzeczywiście w rozkładzie. Nie wykonano jeszcze losowego skanu szoku ani estymacji progu.

## Co pokazał audyt

We wszystkich 24 wariantach: zero planowych nakładań kursów, pełna zgodność przerw z nowymi godzinami i zachowane minimum obrotu. Dni mają odpowiednio 10279/10287/10279 kursów i 569/571/569 obiegów. Sumę zmian przerw uzgodniono ze zmianą długości obiegów. Ta długość jest liczona od pierwszego przyjazdu do terminalnego przyjazdu ostatniego kursu, bez dojazdów technicznych i grafiku kierowców.

Sama kontrola C2 m=1 normalizuje 507 przerw każdego dnia. Dodaje 12,3436 godzin łącznej długości obiegów dziennie. Największe przesunięcie pojedynczego kursu to 3028,79 s (50,48 min), choć mediana i p90 wynoszą zero. Już normalizacja przenosi 17 początków kursów z czasu przed 23:00 na 23:00 lub później. Kontrola C2 nie jest tożsama z oryginalnym GTFS ani baseline C1.

Przy m=1,25 koszt względem GTFS to 776,42-776,86 godzin obiegów dziennie, czyli 764,08-764,52 godzin ponad kontrolę C2. Mediana bezwzględnego przesunięcia wynosi około 36,8 min, p90 około 94,9 min, a maksimum 2,98 h. Około 488-489 początków kursów przekracza 23:00.

Przy m=2 koszt względem GTFS to 3068,67-3070,42 godzin obiegów dziennie. Mediana przesunięcia wynosi około 2,42 h, p90 6,09-6,10 h, maksimum 11,92 h. Około 2073-2078 kursów zaczyna po 23:00 mimo pierwotnego startu przed tą godziną. Najpóźniejszy odjazd zdarzenia to 128088-128302 s doby GTFS, czyli około 35:35-35:38. Nie dowodzi to wystarczalności tej samej floty kolejnego dnia.

Przy m=0,25 wariant skraca łączny czas obiegów o 2279,90-2281,21 h dziennie, przyspieszając niektóre kursy maksymalnie o 8,94 h. Nie jest to oszczędność przy zachowaniu godzin oferty. W dużej mierze zmienia się pora obsługi.

## Ekspozycja i interpretacja

Warianty zmieniają zbiór kursów rozpoczynających się w porannym oknie [07:00,07:30). Przy m=2 do tego okna wchodzi 182 kursy, a wychodzi 257 każdego dnia; przy m=1,25 odpowiednio 62 i 98-99. To audyt startów całej sieci, nie liczba kursów na konkretnym odcinku szoku. Właściwą ekspozycję na odcinku trzeba policzyć osobno z nowych czasów jego odjazdu.

Wniosek: globalna siatka mnożników w stałych obiegach opisuje dużą przebudowę godzin obsługi. Nie pozwala opowiedzieć wyniku jako poprawy punktualności przy niezmienionej ofercie. Przed pełnym #33 potrzebny jest sparowany smoke C2 z jawnym raportem dawki szoku i zmian pory jazdy albo inny eksperyment zachowujący ofertę przez przebudowę obiegów i jawny koszt dodatkowych pojazdów. Nie wybieramy nowej siatki po korzystniejszym wyniku opóźnień.

## Artefakty i odtworzenie

Katalog: `data/processed/scenarios/m5-reserve-timetable-c2-v1`. Pliki `run.json`, `checks.json`, `summary.csv`, `schedule-cost.png`; partycja inputs zawiera plan źródłowy, modele i protokół. Każda z 24 partycji wariantu zawiera `lineage.parquet`, `blocks.parquet`, `summary.parquet` i manifest SHA. Plan wariantu odtwarza się przez dodanie zapisanego shift_s kursu do wszystkich jego oryginalnych arr_s i dep_s oraz start_s/end_s; przerwy są zapisane jawnie.

Run SHA-256: `d9de34d943979878f42bac9a4e801d3179cd8935057a1c05dfc4aa4f2fbf20dd`. Zweryfikowano komplet 25 partycji, SHA źródeł/kodu/protokołu, zero nakładań i wznowienie bez zmiany mtime 141 plików. Dane pozostają poza Gitem. Wykres kosztu zapisano jako artefakt; linie dni niemal się pokrywają ze względu na podobne plany.

```bash
uv run -m krakbus.scenarios.reserve_audit --design docs/experiments/M5_33_PROTOKOL.yaml --output data/processed/scenarios/m5-reserve-timetable-c2-v1
# Wznowienie wymaga dokładnie tej samej tożsamości kodu, protokołu i wejść:
uv run -m krakbus.scenarios.reserve_audit --design docs/experiments/M5_33_PROTOKOL.yaml --output data/processed/scenarios/m5-reserve-timetable-c2-v1 --resume
```

Implementacja: [reserve_schedule.py](../../src/krakbus/scenarios/reserve_schedule.py), [reserve_audit.py](../../src/krakbus/scenarios/reserve_audit.py). Testy obejmują rzeczywisty bilans czasu, zachowanie oryginału i kluczy, normalizację z pierwszym postojem, zgodność z chronologicznym kernelem, niezależne korzenie, mnożnik zero, odmowę błędnych wejść, archiwizację, wznowienie i wykrywanie uszkodzonej partycji. #33 pozostaje otwarte.

Końcowa weryfikacja: 701 testów zaliczonych (90,60 s), Ruff i kontrole formatowania produkcji oraz zmienionych testów bez uwag.
