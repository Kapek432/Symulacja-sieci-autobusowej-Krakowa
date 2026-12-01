# Jeden autobus rezerwowy na Os. Podwawelskim

## Protokół pilotażu

Na rozkładzie z 6 listopada 2026 r. badamy pojedynczą decyzję dyspozytora o 17:00. Zakładamy jeden autobus z kierowcą gotowy na słupku 11321 (Os. Podwawelskie). Z tego słupka w godzinach 16:00-18:00 odjeżdżają linie 124, 300 i 708, które w tej dobie mają także kursy objęte zakłóceniem Muzeum Narodowe - Jubilat. Wybieramy te trzy linie ze względu na wspólny punkt startu i możliwość wykonania jednego dodatkowego kursu po istniejącej trasie. Zakłócenie wydłuża jazdę na badanym odcinku o 5 min dla kursów zaplanowanych od 16:30 do 17:00, tak jak w zapisanym scenariuszu miejskim.

Dyspozytor zna plan, odjazdy już wykonane i ostatnie zdarzenie poprzedniego kursu dostępne o 17:00. Gdy poprzedni kurs dojechał do końca, zna jego czas przyjazdu. Gdy jeszcze jedzie, do jego ostatniego odjazdu dodaje pozostały rozkładowy czas do końca kursu. Uwzględnia planowany postój na początku następnego kursu oraz minimum obrotu modelu. Jeśli brak obserwacji poprzednika, przyjmuje jego rozkładowy koniec. W obrębie każdej linii przewiduje najbliższy odjazd spośród kursów, które jeszcze nie odjechały. Jeśli rezerwa ruszy, odjeżdża o 17:02. Linia kwalifikuje się do wysłania rezerwy, gdy spodziewana przerwa obejmuje ten moment i z obu stron pozostaje co najmniej minuta.

Porównujemy brak interwencji i dwie reguły. Pierwsza wybiera linię z największym prognozowanym opóźnieniem jej najbliższego odjazdu względem planu, druga wybiera linię z najdłuższą prognozowaną przerwą od ostatniego rzeczywistego odjazdu. Remisy rozstrzyga numer linii. Rezerwa jedzie po wzorcu najbliższego przewidywanego kursu. W modelu dodatkowy odjazd nie zmienia przebiegów pozostałych autobusów. Koszt podajemy jako rozkładowy czas od odjazdu rezerwy do końca tego kursu. Przyjmujemy gotowość rezerwy na słupku i nie modelujemy dojazdu, powrotu, załogi ani pojemności pojazdu.

Główna miara to najdłuższa z trzech przerw między odjazdami, które trwają w chwili decyzji. Jeśli rezerwa ruszy w tej przerwie, używamy dłuższej z dwóch powstałych części. Dodatkowo mierzymy średni czas do następnego odjazdu dla osób pojawiających się równomiernie od 17:00 do 18:00, z taką samą wagą dla każdej linii. To miara oferty na słupku przy założonym rozkładzie przyjść. Liczymy ją z rzeczywistych czasów odjazdów w symulacji, łącznie z rezerwą. Porównania współdzielą 30 miejskich replikacji DES (ziarna 0-29). Podamy średnie różnice i opisowe przedziały bootstrapowe sparowanych replikacji. Osobno podamy liczbę różnych decyzji, przypadków faktycznego wypełnienia przerwy i czasu zajęcia rezerwy. Pilotaż dotyczy jednej doby, jednego miejsca i jednego zakłócenia.

Porównywane relacje z Os. Podwawelskiego kończą się przy TAURON Arenie przy al. Pokoju (124), na Kraków Airport (300) i na Bronowicach Małych (708). Do porównania używamy odjazdów w tych relacjach z tego samego słupka.

## Wyniki po ponownym dopasowaniu

Wyniki zaktualizowano 11.11.2026 z nowym rejestrem DES i czekaniem do rozkładowego początku każdego kursu. Zachowano tę samą dobę, zakłócenie, reguły i 30 ziaren. [Agregaty, decyzje i pochodzenie](../benchmarks/scheduled-refit-reserve.json).

| Wariant | Najdłuższa przerwa w chwili decyzji | Średnie oczekiwanie od 17:00 do 18:00 | Średni czas dodatkowego kursu |
| --- | ---: | ---: | ---: |
| Bez rezerwy | 15 min 14 s | 6 min 05 s | 0 min 00 s |
| Według opóźnienia | 11 min 22 s | 6 min 01 s | 43 min 12 s |
| Według przerwy | 11 min 26 s | 6 min 01 s | 45 min 00 s |

Reguła opóźnienia skróciła najdłuższą przerwę średnio o 232,2 s (opisowy przedział 95% skrócenia 192,5-267,4 s). Reguła przerwy skróciła ją o 227,8 s (191,0-262,5 s). Różnica między regułami wyniosła 4,4 s na niekorzyść reguły przerwy, z przedziałem od -16,0 do +30,5 s. W tej próbie nie ma wyraźnej przewagi jednej z dwóch reguł. Średnie oczekiwanie w całej godzinie zmalało odpowiednio o 4,5 i 4,4 s.

Reguły wybrały różne linie w 3 z 30 powtórzeń. Według opóźnienia rezerwa jechała na 124 w 27 powtórzeniach i na 300 w trzech. Według przerwy zawsze jechała na 124. Żadna reguła nie wybrała 708. Wszystkie wysłania po 2 min rzeczywiście podzieliły przerwę, która trwała o 17:00. Średni czas kursu rezerwy wyniósł 43 min 12 s według opóźnienia i 45 min według przerwy.

![Pierwsze powtórzenie z różnymi decyzjami o wysłaniu rezerwy](../figures/network-experiments/scheduled-refit-reserve-bus.png)

Na wykresie pokazano pierwsze powtórzenie z różnymi decyzjami (ziarno 6). Reguła opóźnienia wysłała rezerwę na 300, a reguła przerwy na 124. W tym przykładzie najdłuższa rzeczywista przerwa trwała na 300. Wysłanie na tę linię zmniejszyło najgorszą przerwę z 19 min 57 s do 14 min 46 s; wysłanie na 124 jej nie skróciło. Decyzje korzystają z prognoz dostępnych o 17:00, a nie z przyszłych czasów odjazdów. Po nowym dopasowaniu ten przykład daje inny wniosek niż poprzedni pokaz, dlatego aktualizujemy także jego opis.

## Czas reakcji rezerwy

Decyzja i dostępne informacje pozostają z godziny 17:00. Zmieniamy tylko gotowość rezerwy do odjazdu: po 2, 5 lub 10 min. Efekty liczymy we wszystkich 30 powtórzeniach, także wtedy, gdy autobus nie został wysłany.

| Czas reakcji | Wysłania na 30 powtórzeń, każda reguła | Najdłuższa przerwa, reguła opóźnienia | Najdłuższa przerwa, reguła przerwy |
| --- | ---: | ---: | ---: |
| 2 min | 30 | 11 min 22 s | 11 min 26 s |
| 5 min | 30 | 12 min 12 s | 12 min 12 s |
| 10 min | 0 | 15 min 14 s | 15 min 14 s |

Po 5 min obie reguły zawsze wybierały 124. Najdłuższa przerwa zmalała średnio o 182,0 s (opisowy przedział skrócenia 155,5-206,1 s), a średnie oczekiwanie o 6,0 s. Odjazd po 2 min mocniej ograniczał najgorszą lukę, a po 5 min bardziej skracał średnie oczekiwanie w badanej godzinie. To różne miary, które mogą preferować różne decyzje.

Po 10 min żadna prognozowana przerwa nie spełniła warunku wysłania rezerwy. Wynik dotyczy jednej decyzji na jednym terminalu i jednego scenariusza. Nie obejmuje dojazdu, pracy kierowcy, powrotu ani pojemności pojazdu. Przedziały opisują losowość przebiegów przy ustalonej dobie i modelu.

## Odtworzenie

```sh
uv run python tools/network_experiments/reserve_bus.py --root data/processed/scheduled-start-refit-v1 --protocol configs/experiments/scheduled-start-v2/disruptions.json --reaction-minutes 2 5 10 --out data/processed/scheduled-start-refit-v1/reserve-bus-v1
```

Skrypt odczytuje lokalną migawkę GTFS i parametry modelu ze zweryfikowanych wejść scenariusza miejskiego. Zapisuje decyzje i miary w `pairs.csv`, prognozy dostępne w chwili decyzji w `forecasts.csv`, agregaty i sumy kontrolne w `summary.json` oraz wykres w `example.png`. Wybierz nową nazwę katalogu przy kolejnym uruchomieniu.

```sh
# Wywołanie powyżej obejmuje już wszystkie trzy czasy reakcji.
```

Przy kilku czasach reakcji skrypt zapisuje wyniki w podkatalogach `reaction-2m`, `reaction-5m` i `reaction-10m`. Wszystkie korzystają z tych samych przebiegów DES i prognoz.

## Pokaz w Unity

Po obliczeniu wariantu 2 min i przygotowaniu paczki mapy Krakowa wyeksportuj dane sceny. [Przygotowanie mapy](../unity/UNITY_CITY.md)

```sh
uv run python tools/network_experiments/export_reserve_bus_demo.py \
  --root data/processed/scheduled-start-refit-v1 \
  --protocol configs/experiments/scheduled-start-v2/disruptions.json \
  --pilot data/processed/scheduled-start-refit-v1/reserve-bus-v1/reaction-2m \
  --out unity/Assets/StreamingAssets/data/m6_reserve_bus
```

Otwórz `Assets/Scenes/BusReplayReserveBus.unity` i uruchom Play. Kamera zaczyna nad Os. Podwawelskim, a zegar około 16:50. Zatrzymaj odtwarzanie w okolicach 17:02 i zmieniaj wariant z listy przyciskiem **Wczytaj**. Zmiana zachowuje czas, pauzę i kadr. Panel po lewej pokazuje, ile czasu minęło od ostatniego odjazdu każdej linii, i podświetla świeże odjazdy. Autobus dodatkowy ma etykietę **REZERWA**. Na dole panelu podano najdłuższą przerwę spośród tych, które obejmowały chwilę decyzji o 17:00.

Pokaz używa ziarna 6 i trzech identycznych przebiegów zwykłych kursów. W wariantach z rezerwą dochodzi jeden odjazd o 17:02 i przejazd według planowych czasów kursu wzorcowego. Zegar obejmuje około 16:50-17:55. Po wyjeździe poza obszar mapy kamera może przestać pokazywać pojazd, a licznik odjazdów na Os. Podwawelskim korzysta z tego samego przebiegu.

Nowa paczka przeszła kontrolę kompletności eksportu. Odbiór w Play i konsoli Unity pozostaje do wykonania po połączeniu z edytorem.
