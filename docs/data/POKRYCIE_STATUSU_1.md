# Pokrycie statusem 1 a pomiary odstępów i postojów (#21)

## Wynik

Na ośmiu lokalnych pełnych dniach roboczych dobre przyjazdy obu autobusów są dostępne dla **746 998 z 1 435 036 par rozkładowych (52,05%)**. Liczenie odstępów wyłącznie między dostępnymi przyjazdami daje 884 437 par; **135 502 z nich (15,32%) przeskakują co najmniej jedną nieobserwowaną wewnętrzną wizytę rozkładową**. Zmiany kolejności pojazdów są liczone osobno. To dowód selekcji dostępnej próby i ryzyka sklejania odstępów, a nie pomiar błędu względem nieznanego rzeczywistego ruchu.

Przyjęty zakres to 05:00-23:00 czasu Europe/Warsaw, dni **05, 06, 07, 08, 09, 12, 13 i 14.10.2026**. Wynik obejmuje 1 482 166 wewnętrznych wizyt na 142 liniach mających takie wizyty w oknie. Statusy `gap`, `special`, `provisional` i weekendy nie wchodzą do analizy. Dane były już lokalnie; nie pobierano dodatkowych źródeł i nie przeliczano modelu.

Małe [podsumowanie JSON](../benchmarks/headway_coverage_2026-11-22.json) zawiera wszystkie wyniki dzienne, agregaty według długości odstępu, wersje bibliotek, SHA kodu oraz SHA pełnego lokalnego manifestu. Szczegółowe tabele i manifest 1583 odczytanych plików pozostają w `data/processed/headway_coverage/2026-11-22-v3/`. Surowe raporty ani zdarzenia jednostkowe nie trafiają do Git.

## Co oznaczają mianowniki

- **Udział statusu 1:** 2 813 355 / 14 603 263 = **19,27%** unikalnych kompletnych raportów GPS dopasowanych do analizowanych wizyt. Mianownik obejmuje także statusy 0 i 2. Jest to udział raportów wskazujących dany przystanek, nie udział obsłużonych przystanków ani prawdopodobieństwo zatrzymania. Numery przystanków w raportach jazdy i postoju mogą mieć różne znaczenie operacyjne.
- **Pokrycie przyjazdów:** 1 015 767 / 1 482 166 = **68,53%** wizyt ma kanoniczny dobry przyjazd. Brak raportu i raport odrzucony przez jakość pozostają brakami.
- **Pokrycie par:** 746 998 / 1 435 036 = **52,05%** dopuszczalnych par planowych ma dwa dobre przyjazdy różnych pojazdów. Dzienne wartości wynoszą 50,77-54,23%. W 1678 obserwowanych parach planowych odstęp ma znak niedodatni; są zachowane jako zmiany kolejności/remisy, a mediana dodatnich odstępów wynosi 1178 s.
- **Pokrycie postojów:** 1 009 132 / 1 482 166 = **68,08%** wizyt ma zarówno dobry przyjazd, jak i dobry odjazd oraz nieujemną różnicę czasów. Mediana tak wyznaczonego postoju to 11 s. Brak granicy postoju nie jest zastępowany zerem.

## Pokrycie a długość odstępu

Wszystkie koszyki są lewostronnie domknięte. Dla planowych odstępów 600-900 s oba przyjazdy są dostępne dla 86 534 / 107 530 par (**80,47%**); dla 1800-3600 s dla 166 877 / 381 372 (**43,76%**), a dla 3600-86400 s dla 31 182 / 198 697 (**15,69%**). Najkrótszy koszyk 0-180 s ma tylko 72 pary, więc nie daje podstaw do mocnego wniosku o tym zakresie.

![Pokrycie par i udział raportów statusu 1 według planowego odstępu](../images/headway_coverage_2026-11-22_coverage_by_headway.png)

Rysunek agreguje wybrane dni i linie; liczby przy punktach są mianownikami pokrycia par. Udział raportów statusu 1 ma własny mianownik raportów, a nie te liczby par. Przykładowo dla planowych odstępów 180-300 s udział statusu 1 wynosi 30,78%, a dla 3600-86400 s 14,41%. Różnice mogą odzwierciedlać m.in. skład linii, rozkłady i długość postoju, a nie przyczynowy wpływ odstępu na raportowanie.

Osobno zestawiono udział statusu 1 z **odstępem między dostępnymi przyjazdami**. Dla odstępu 0-180 s jest to 37 065 / 137 733 raportów (**26,91%**, 10 987 par), a dla 3600-86400 s 169 813 / 789 391 (**21,51%**, 70 268 par). Ta próba z definicji wymaga dwóch dostępnych przyjazdów i nie reprezentuje wizyt bez dobrego pomiaru. Pełne rozbicie według dnia, linii, dwugodzinnego okna i koszyka rzeczywistego dostępnego odstępu jest w `by_actual_headway.csv`; analogiczne rozbicie planowe jest w `by_scheduled_headway.csv`. Okna są zakotwiczone o północy według planowego przyjazdu: pierwszy koszyk 04:00-06:00 obejmuje tu tylko 05:00-06:00, a ostatni 22:00-24:00 tylko 22:00-23:00.

## Sklejanie dostępnych odstępów

![Rozkład odstępów dostępnych obserwacji z pominiętymi wizytami rozkładowymi i bez nich](../images/headway_coverage_2026-11-22_observed_gaps.png)

Spośród 884 437 par dostępnych przyjazdów 743 297 nie przeskakuje żadnej dopuszczalnej wizyty, 135 502 przeskakuje co najmniej jedną wizytę bez dobrego przyjazdu, a 5638 ma niezgodność kolejności z planem. Ostatnia grupa jest wyłączona z obu krzywych, ponieważ wyprzedzony, ale zaobserwowany autobus nie jest brakującą obserwacją. Dziewięć dostępnych par ma identyczne czasy przyjazdu i odstęp 0 s; pozostają jawne.

Różnica rozkładów pokazuje, że próba dostępnych odstępów zmienia się przy pomijaniu wizyt. Nie oznacza, że każda długa przerwa jest artefaktem GPS. Brak dobrego przyjazdu może oznaczać brak postoju/statusu 1, niepewny pomiar, niejednoznaczny pojazd, niezgodność identyfikatora lub niewykonanie kursu. Sama ta analiza nie odróżnia tych przyczyn.

## Postoje i decyzja dla dalszych analiz

![Mediana dostępnego postoju oraz pokrycie jego obu granic](../images/headway_coverage_2026-11-22_dwell_by_headway.png)

Dostępne postoje nie są próbą wszystkich rzeczywistych zatrzymań. Przy poprawnych statusach pierwszy i ostatni raport statusu 1 leżą wewnątrz postoju, więc ich różnica pomija nieobserwowane brzegi. Krótki postój może zmieścić się między aktualizacjami i nie dostać żadnego raportu statusu 1. Odrzucenie zdarzeń bez obu dobrych granic dodatkowo zmienia próbę. Zależność mediany postoju od odstępu na rysunku jest opisowa, bez korekty o skład linii i pory dnia.

**Decyzja:** w analizach odstępów utrzymujemy poprzednika ustalonego na pełnym rozkładzie przed dołączeniem obserwacji. Raportujemy pokrycie obu końców i braki, zamiast zastępować brakującego poprzednika wcześniejszym dostępnym autobusem. Statystyki postojów opisujemy jako warunkowe względem dostępności i jakości raportów. Audyt nie zmienia obecnego pipeline'u ani historycznych wyników. #19 (`move_ts`) pozostaje osobnym możliwym eksperymentem z innym estymatorem odjazdu.

## Odtworzenie

Wymagane są lokalne `raw_A/vehicle_positions`, cztery ZIP-y GTFS z 04/06/08/12.10, `processed/events`, `days.csv` i `manifest.json`. CLI nie przebudowuje zdarzeń. Domyślnie wybiera wszystkie pełne dni robocze dostępnego rejestru; przy większym lokalnym zbiorze należy jawnie wskazać daty poniżej, aby odtworzyć ten sam zakres. Każdy przebieg wymaga nowego katalogu wyników.

```bash
uv run audit-headway-coverage --days 2026-10-05 2026-10-06 2026-10-07 2026-10-08 2026-10-09 2026-10-12 2026-10-13 2026-10-14 --output data/processed/headway_coverage/repeat-2026-11-22
uv run python tools/reports/publish_headway_coverage.py --audit data/processed/headway_coverage/repeat-2026-11-22 --name headway_coverage_repeat_2026-11-22
```

Opcjonalne `--routes 179 144` zawęża linie i daje osobny audyt. Parametry okna i koszyków są w `configs/config.yaml`, sekcja `headway_coverage`. Publikator sprawdza sumy wszystkich wyników przed wyodrębnieniem agregatów i figur oraz odmawia nadpisania istniejącej publikacji. Baza kontrolowanego przebiegu: `5c0fefdef388c5bd8e01bd7b6319cf987d4f87ff`; dokładny kod lokalnej implementacji identyfikują SHA zapisane w JSON, ponieważ nie był jeszcze commitowany.

Wyniki lokalne:

- `visits.parquet`: każda dopuszczalna wewnętrzna wizyta, stały poprzednik z planu, flagi jakości, liczniki raportów i pomiar pary, jeśli dostępny.
- `observed_gaps.parquet`: kolejne dostępne przyjazdy, odstęp i liczba przeskoczonych nieobserwowanych wizyt albo NaN przy zmianie kolejności.
- `by_day.csv`, `by_route_period.csv`, `by_scheduled_headway.csv`, `by_headway.csv`, `by_actual_headway.csv`: liczniki, mianowniki i mediany; pusty koszyk odstępu oznacza brak dopuszczalnej pary planowej lub odstęp poza koszykami, nie odstęp zero.
- Trzy PNG oraz `manifest.json`: zakres, filtry, diagnostyka wyłączeń i raportów niedopasowanych, SHA-256 każdego odczytanego wejścia, kodu, zależności i wyników. Wejścia i kod są sprawdzane przed i po analizie; kompletne wyniki są publikowane dopiero na końcu.

## Filtry i ograniczenia techniczne

Audyt sprawdza, czy poprawne zdarzenia GPS zgadzają się z aktywnym rozkładem pod względem kursu, pozycji przystanku, linii, słupka oraz planowego czasu przyjazdu i odjazdu. Przy rozbieżności podaje datę i przerywa obliczenia przed zapisaniem wyników. Pozwala to uniknąć przesunięcia czasów GPS przy użyciu opóźnień wyznaczonych względem innego rozkładu.

Pary planowe są ustalane na aktywnych kursach z efektywnego kalendarza GTFS, osobno dla słupka, linii i kierunku. Następnie wyłączamy końce tras, powtarzające się słupki w kursie, remisy planowych przyjazdów i wizyty poza oknem. Wyłączenie poprzednika nie powoduje wyszukania wcześniejszego. W pomiarach par wymagamy różnych pojazdów. Przyjazdy i odjazdy normalizuje istniejąca funkcja `normalize(obs)` z utrwalonymi flagami `arr_good`/`dep_good`: w tym zbiorze niepewność <= 30 s i istniejące wyłączenia outlierów/dnia usługi. Kurs obsługiwany przez niejednoznaczny pojazd nie daje kanonicznego pomiaru; w analizowanych wizytach dotyczy to 8403 pozycji.

Raporty są odczytywane z partycji UTC D-1, D i D+1, filtrowane do okna `veh_ts` i deduplikowane po parze pojazd/czas; pierwszy kompletny zapis wygrywa. Obcięcie raportów na granicach 05:00 i 23:00 może wpływać na wizyty przy granicach okna. Surowe raporty są łączone po oryginalnym `trip_id` i `current_stop_sequence`; przepięć kursów między datami, wykonanych w istniejącym pipeline zdarzeń, nie nakładamy ponownie na surowe GPS. Stąd liczba zdarzeń i liczba wizyt z surowym statusem 1 nie muszą być identyczne. Diagnostyka zachowuje liczniki raportów spoza wybranego planu i liczbę przepiętych zdarzeń. Rejestr `complete` oznacza kompletność zbierania, nie niezależne potwierdzenie każdego czasu GPS ani wykonania kursu.

## Weryfikacja

16 testów audytu obejmuje brak środkowego autobusu, wyprzedzenie przy komplecie obserwacji, duplikaty między plikami, wszystkie statusy w mianowniku, jakość granic postoju, niejednoznaczność pojazdu, rozdzielenie kierunków, końce tras, powtarzające się słupki, remisy, puste obserwacje, brak plików/dni, ochronę istniejących wyników i zmianę kodu w trakcie analizy. Oba problemy znalezione w niezależnym przeglądzie odtworzono testami, które początkowo nie przechodziły, i poprawiono: klasyfikację wyprzedzeń oraz kontrolę SHA kodu przed/po przebiegu. Pełny zestaw projektu: 987 testów zaliczonych; Ruff i formatowanie produkcji oraz zmienionych testów sprawdzone. Figury obejrzano po wygenerowaniu.

Powrót do [danych](README.md) i [M1](../milestones/M1_dane.md).
