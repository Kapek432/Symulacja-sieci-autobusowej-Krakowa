# Jeden autobus rezerwowy na Os. Podwawelskim

## Protokół pilotażu

Na rozkładzie z 6 listopada 2026 r. badamy pojedynczą decyzję dyspozytora o 17:00. Zakładamy jeden autobus z kierowcą gotowy na słupku 11321 (Os. Podwawelskie). Z tego słupka w godzinach 16:00-18:00 odjeżdżają linie 124, 300 i 708, które w tej dobie mają także kursy objęte zakłóceniem Muzeum Narodowe - Jubilat. Wybieramy te trzy linie ze względu na wspólny punkt startu i możliwość wykonania jednego dodatkowego kursu po istniejącej trasie. Zakłócenie wydłuża jazdę na badanym odcinku o 5 min dla kursów zaplanowanych od 16:30 do 17:00, tak jak w zapisanym scenariuszu miejskim.

Dyspozytor zna plan, odjazdy już wykonane i ostatnie zdarzenie poprzedniego kursu dostępne o 17:00. Gdy poprzedni kurs dojechał do końca, zna jego czas przyjazdu. Gdy jeszcze jedzie, do jego ostatniego odjazdu dodaje pozostały rozkładowy czas do końca kursu. Uwzględnia planowany postój na początku następnego kursu oraz minimum obrotu modelu. Jeśli brak obserwacji poprzednika, przyjmuje jego rozkładowy koniec. W obrębie każdej linii przewiduje najbliższy odjazd spośród kursów, które jeszcze nie odjechały. Jeśli rezerwa ruszy, odjeżdża o 17:02. Linia kwalifikuje się do wysłania rezerwy, gdy spodziewana przerwa obejmuje ten moment i z obu stron pozostaje co najmniej minuta.

Porównujemy brak interwencji i dwie reguły. Pierwsza wybiera linię z największym prognozowanym opóźnieniem jej najbliższego odjazdu względem planu, druga wybiera linię z najdłuższą prognozowaną przerwą od ostatniego rzeczywistego odjazdu. Remisy rozstrzyga numer linii. Rezerwa jedzie po wzorcu najbliższego przewidywanego kursu. W modelu dodatkowy odjazd nie zmienia przebiegów pozostałych autobusów. Koszt podajemy jako rozkładowy czas od odjazdu rezerwy do końca tego kursu. Przyjmujemy gotowość rezerwy na słupku i nie modelujemy dojazdu, powrotu, załogi ani pojemności pojazdu.

Główna miara to najdłuższa z trzech przerw między odjazdami, które trwają w chwili decyzji. Jeśli rezerwa ruszy w tej przerwie, używamy dłuższej z dwóch powstałych części. Dodatkowo mierzymy średni czas do następnego odjazdu dla osób pojawiających się równomiernie od 17:00 do 18:00, z taką samą wagą dla każdej linii. To miara oferty na słupku przy założonym rozkładzie przyjść. Liczymy ją z rzeczywistych czasów odjazdów w symulacji, łącznie z rezerwą. Porównania współdzielą 30 miejskich replikacji DES (ziarna 0-29). Podamy średnie różnice i opisowe przedziały bootstrapowe sparowanych replikacji. Osobno podamy liczbę różnych decyzji, przypadków faktycznego wypełnienia przerwy i czasu zajęcia rezerwy. Pilotaż dotyczy jednej doby, jednego miejsca i jednego zakłócenia.

Porównywane relacje z Os. Podwawelskiego kończą się przy TAURON Arenie przy al. Pokoju (124), na Kraków Airport (300) i na Bronowicach Małych (708). Do porównania używamy odjazdów w tych relacjach z tego samego słupka.

## Wyniki

| Wariant | Najdłuższa przerwa w chwili decyzji | Średnie oczekiwanie od 17:00 do 18:00 | Średni czas dodatkowego kursu |
| --- | ---: | ---: | ---: |
| Bez rezerwy | 15 min 10 s | 6 min 03 s | 0 |
| Rezerwa na linię z największym opóźnieniem | 11 min 29 s | 5 min 59 s | 41 min 24 s |
| Rezerwa na linię z najdłuższą przerwą | 11 min 01 s | 5 min 58 s | 44 min 24 s |

Wysłanie w najdłuższą prognozowaną przerwę skróciło najgorszą z trzech przerw średnio o 4 min 09 s względem braku rezerwy (opisowy 95-procentowy przedział bootstrapowy skrócenia od 3 min 43 s do 4 min 33 s). Różnica względem wyboru według opóźnienia wyniosła 28 s (od 6 do 53 s). W ciągu pełnej godziny średnie oczekiwanie spadło odpowiednio o 4,4 s i 0,4 s. Jednorazowy kurs zmienia przede wszystkim sytuację osób, które pojawiły się tuż przed jego odjazdem.

Reguły wybrały różne linie w 5 z 30 powtórzeń. Reguła opóźnienia wybrała 124 w 24 powtórzeniach i 300 w 6. Reguła przerwy wybrała je odpowiednio 29 i 1 raz. Żadna nie wybrała 708. Obie reguły wysłały autobus i rzeczywiście podzieliły trwającą przerwę we wszystkich 30 powtórzeniach.

![Przykładowe odjazdy trzech linii i dwie alternatywne decyzje o wysłaniu rezerwy](../figures/m6/reserve-bus-example.png)

Na wykresie pokazano pierwsze powtórzenie, w którym reguły się różniły (ziarno 5). O 17:00 prognoza wskazała, że najbliższy odjazd 300 będzie o minutę opóźniony, a odjazd 124 odbędzie się o czasie. Mimo to przerwa na 124 zapowiadała się na prawie 14 min, wobec 11 min na 300. Wysłanie rezerwy na 300 nie skróciło najdłuższej przerwy, która przypadła na 124. Wysłanie jej na 124 zmniejszyło największą z trzech przerw z 14 min 09 s do 11 min 33 s. Koszt dodatkowego kursu w tym powtórzeniu wyniósł odpowiednio 27 i 45 min.

Wariant z najdłuższą przerwą częściej wybierał 124, którego dodatkowy kurs zajmował rezerwę dłużej. Przy średnim koszcie 44 min 24 s zamiast 41 min 24 s zyskiwał 28 s na najgorszej przerwie. Pilotaż dotyczy jednego terminala i jednego scenariusza. Przedziały opisują zmienność replikacji w tym scenariuszu.

## Czas reakcji rezerwy

Na tych samych 30 przebiegach porównujemy gotowość do odjazdu po 2, 5 i 10 min. W każdej wersji decyzję podejmujemy o 17:00 z tego samego zestawu informacji. Dla odjazdów o 17:02, 17:05 i 17:10 oceniamy, czy któraś z prognozowanych przerw nadal pozwala wysłać rezerwę z co najmniej minutą odstępu po obu stronach. Gdy warunek nie jest spełniony, rezerwa pozostaje na pętli. Gdy rzeczywisty autobus odjedzie wcześniej, dodatkowy kurs może pomóc w kolejnym odstępie, ale nie skraca przerwy, która trwała o 17:00. Efekt liczymy we wszystkich 30 powtórzeniach, wliczając przypadki bez wysłania rezerwy.

| Czas reakcji | Wysłania na 30 powtórzeń, każda reguła | Najdłuższa przerwa, reguła opóźnienia | Najdłuższa przerwa, reguła przerwy |
| --- | ---: | ---: | ---: |
| 2 min | 30 | 11 min 29 s | 11 min 01 s |
| 5 min | 30 | 11 min 46 s | 11 min 46 s |
| 10 min | 0 | 15 min 10 s | 15 min 10 s |

Po 5 min obie reguły podjęły te same decyzje. Wybrały linię 124 w 29 powtórzeniach i linię 300 w jednym. We wszystkich powtórzeniach rezerwa wjechała w przerwę trwającą o 17:00. Względem braku interwencji skróciła najdłuższą przerwę średnio o 3 min 24 s (opisowy 95-procentowy przedział bootstrapowy od 3 min 10 s do 3 min 37 s), a średnie oczekiwanie w godzinie 17:00-18:00 o 6,1 s. Dla reguły najdłuższej przerwy odjazd po 2 min lepiej ograniczał najgorszą lukę, podczas gdy odjazd po 5 min bardziej skrócił średnie oczekiwanie w tej godzinie.

Po 10 min żadna przerwa prognozowana o 17:00 nie spełniła warunku wysłania rezerwy. Wynik dotyczy jednej decyzji o 17:00 i przerw trwających w jej chwili. Próg przydatności rezerwy zależy od rozkładu, zakłócenia i momentu podjęcia decyzji.

## Odtworzenie

```sh
uv run python tools/m6/reserve_bus.py --out data/processed/scenarios/reserve-bus-v2
```

Skrypt odczytuje lokalną migawkę GTFS i parametry modelu ze zweryfikowanych wejść scenariusza miejskiego. Zapisuje decyzje i miary w `pairs.csv`, prognozy dostępne w chwili decyzji w `forecasts.csv`, agregaty i sumy kontrolne w `summary.json` oraz wykres w `example.png`. Wybierz nową nazwę katalogu przy kolejnym uruchomieniu.

```sh
uv run python tools/m6/reserve_bus.py --reaction-minutes 2 5 10 --out data/processed/scenarios/reserve-bus-reaction-v1
```

Przy kilku czasach reakcji skrypt zapisuje wyniki w podkatalogach `reaction-2m`, `reaction-5m` i `reaction-10m`. Wszystkie korzystają z tych samych przebiegów DES i prognoz.

## Pokaz w Unity

Po obliczeniu wariantu 2 min i przygotowaniu paczki mapy Krakowa wyeksportuj dane sceny. [Przygotowanie mapy](../unity/UNITY_CITY.md)

```sh
uv run python tools/m6/export_reserve_bus_demo.py \
  --pilot data/processed/scenarios/reserve-bus-reaction-v1/reaction-2m \
  --out unity/Assets/StreamingAssets/data/m6_reserve_bus
```

Otwórz `Assets/Scenes/BusReplayReserveBus.unity` i uruchom Play. Kamera zaczyna nad Os. Podwawelskim, a zegar około 16:50. Zatrzymaj odtwarzanie w okolicach 17:02 i zmieniaj wariant z listy przyciskiem **Wczytaj**. Zmiana zachowuje czas, pauzę i kadr. Panel po lewej pokazuje, ile czasu minęło od ostatniego odjazdu każdej linii, i podświetla świeże odjazdy. Autobus dodatkowy ma etykietę **REZERWA**. Na dole panelu podano najdłuższą przerwę spośród tych, które obejmowały chwilę decyzji o 17:00.

Pokaz używa ziarna 5 i trzech identycznych przebiegów zwykłych kursów. W wariantach z rezerwą dochodzi jeden odjazd o 17:02 i przejazd według planowych czasów kursu wzorcowego. Zegar obejmuje około 16:50-17:55. Po wyjeździe poza obszar mapy kamera może przestać pokazywać pojazd, a licznik odjazdów na Os. Podwawelskim korzysta z tego samego przebiegu.
