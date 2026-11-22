# Pokrycie raportami postoju a odstępy autobusów (#21)

## Cel i zakres

Sprawdzić na lokalnych pełnych dniach roboczych, czy dostępność raportów VehiclePositions o statusie 1 wiąże się z długością odstępu i selekcją pomiarów postoju. Dostarczyć powtarzalne CLI, tabele, wykresy i opis ograniczeń. Użytkownik wybrał realizację #21; #19 pozostaje osobnym zadaniem. Nie zmieniamy zdarzeń, splitu ani modelu DES.

## Podejście

Samo grupowanie dostępnych zdarzeń pomija brakujące kursy i może sklejać odstępy. Analiza oparta wyłącznie na rozkładzie nie pokazuje natomiast dostępności raportów GPS. Łączymy oba źródła: najpierw ustalamy bezpośrednie pary rozkładowe na tym samym słupku, linii i kierunku, potem dołączamy obserwacje i liczniki unikalnych raportów. Osobno mierzymy odstępy między dostępnymi obserwacjami i pokazujemy pominięte wizyty rozkładowe. Jest to diagnostyka selekcji, nie estymata rzeczywistego ruchu brakujących autobusów.

## Kontrakt analizy

- Domyślnie wszystkie lokalne dni `complete` od poniedziałku do piątku; jawne dni i linie można zawęzić. Brak wskazanego dnia lub pliku jest błędem. Weekend, dzień niepełny i specjalny nie wchodzą do tej analizy.
- Okno godzin i koszyki odstępów są w `configs/config.yaml`, w sekcji `headway_coverage`. Wstępnie 05:00-23:00, okna dwugodzinne i granice odstępów 0, 180, 300, 600, 900, 1800, 3600, 86400 s. Godziny grupowania wynikają z planowego przyjazdu, a okno surowych raportów z ich `veh_ts`.
- Parę poprzedników wyznaczamy przed filtrowaniem obserwacji i końców tras. Wyłączamy pary obejmujące początek/koniec kursu, powtarzający się słupek kursu i remis planowych przyjazdów. Nie zastępujemy wyłączonego poprzednika wcześniejszym.
- Dobre obserwacje pochodzą z istniejącej normalizacji `arr_good`/`dep_good`; niejednoznaczny pojazd wyłącza kurs. Czasy przyjazdu/odjazdu rekonstruujemy z planu, początku doby GTFS i opóźnienia. Postój wymaga obu dobrych granic i nieujemnej długości. Parę przyjazdów muszą obsługiwać różne pojazdy; odwrócona kolejność jest raportowana osobno.
- Raporty GPS deduplikujemy po `vehicle_id`, `veh_ts`, tak jak obecny pipeline. Udział statusu 1 ma mianownik wszystkich kompletnych raportów, także statusów 0 i 2, dopasowanych do aktywnego kursu i numeru przystanku w planie dnia. To udział raportów wskazujących dany przystanek, nie niezależne potwierdzenie przyjazdu. Przepięcia kursów między dniami i raporty niedopasowane są jawnym ograniczeniem.
- Tabele pokazują liczniki i mianowniki, pokrycie obu końców pary, udział statusu 1, długości odstępów i postojów według dnia/linii/okna/koszyka. Osobna tabela dostępnych odstępów pokazuje liczbę pominiętych wizyt rozkładowych; brak pomiaru nie dowodzi niewykonania kursu.
- Dane i szczegółowe wyniki pozostają w ignorowanym `data/processed/headway_coverage/`. W repo zapisujemy kod, małe podsumowanie, figury i dokumentację wyników. Manifest zawiera SHA-256 wszystkich odczytanych wejść, konfigurację, kod, commit, dni i reguły jakości.

## Sprawdzenie

Testy syntetyczne obejmują brak środkowego autobusu, różne kierunki i słupki, deduplikację, niejednoznaczne pojazdy, złą jakość i brak granicy postoju, remisy i odwrócenie kolejności, powtarzające się słupki, puste wyniki oraz ścisły wybór dni. Następnie uruchamiamy analizę na dostępnych pełnych dniach i oceniamy wygenerowane wykresy. Wnioski ograniczamy do istniejących obserwacji, bez stwierdzania błędu względem nieznanych prawdziwych przyjazdów.
