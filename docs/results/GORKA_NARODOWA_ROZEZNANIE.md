# Górka Narodowa - dojazd do Parku Wodnego i Czyżyn

Czy mieszkańcy Górki Narodowej więcej zyskają na bezpośrednim autobusie przez Dobrego Pasterza, czy na lepszym zgraniu kursów na Rondzie Barei? Uchwała Zarządu Dzielnicy IV z 28 listopada 2024 r. przywołuje słabo zgrane przesiadki, szczególnie wieczorami i w weekendy. We wrześniu 2026 r. ruszył tramwaj do Mistrzejowic i zmieniła się oferta. Dlatego punktem odniesienia są listopadowe rozkłady, a korzyść wydłużenia do Czyżyn liczymy osobno. [Uchwała](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=532330) · [Zmiany ZTP](https://ztp.krakow.pl/wszystkie-aktualnosci/kmk/pierwsze-zmiany-w-siatce-polaczen-juz-wkrotce-co-zmieni-sie-po-otwarciu-tramwaju-do-mistrzejowic.html)

## Dojścia i wykonalność na mapie

Zachowaliśmy historyczny graf pieszy OSM z 15 listopada. Dla miejsc, w których połączenie chodników ze słupkiem było niepewne, sprawdziliśmy oba kierunki w niezależnym trasowaniu po nowszym OSM. W pilotażu przejście między Rondo Barei 03 i 06 ma 243 m, a między 04 i 05 ma 125 m, z doliczonymi odległościami od słupków do trasy. Przejście między 128 a tramwajem przy Rondzie Barei wynosi 255 lub 332 m, zależnie od kierunku. Przy Parku Wodnym od stanowiska autobusowego 04 do 03 wychodzi 129 m, a z tramwaju do 03 od 96 do 110 m. W modelu liczymy 1,25 m/s i minutę zapasu na przesiadkę. Czasy przejścia przy czerwonym świetle, dostępność schodów i wind oraz dojście do wejścia do Serenady wymagają potwierdzenia na miejscu. [Trasowanie po OSM](https://routing.openstreetmap.de/) · [Informacja o układzie pieszym wzdłuż nowej trasy](https://www.tramwajdomistrzejowic.pl/mieszkancy/index.html)

Przystanek Park Wodny obsługują kursy przelotowe, dlatego krótką ofertę zamykamy na istniejącej pętli Mistrzejowice (stanowisko 05). Odcinki zaczerpnęliśmy z rozkładów linii 128, 139 i 183, a dla wariantu do Czyżyn po Parku Wodnym korzystamy z przebiegu 152 do dworca. Oba warianty mają ten sam początkowy odcinek od Górki Narodowej, Papierni Prądnickich, Banacha i ks. Meiera do Parku Wodnego. Dla os. Gotyk w pilotażu liczymy dojście do sąsiednich słupków. Dwa brakujące połączenia tras przy Rondzie Barei sprawdziliśmy w trasowaniu drogowym. Każdemu przypisaliśmy 2 min, wraz z rezerwą na przejazd przez skrzyżowanie i obsługę słupka. Przed wdrożeniem trzeba potwierdzić dostępność stanowiska do postoju i wykonanie obu skrętów przez autobus.

## Porównane warianty

- **Bazowy:** rozkłady MPK, Mobilisu i tramwajów z piątku 13, soboty 14 i niedzieli 15 listopada 2026 r.
- **Zgranie 128:** sprawdzamy wspólne przesunięcie całej linii o najwyżej 5 min i oddzielnie dopasowanie godzin dla dwóch kierunków w wieczornych kursach. W drugim przypadku modyfikujemy wyłącznie kursy wewnątrz obiegu, utrzymujemy początek i koniec pracy pojazdu i sprawdzamy czasy między kursami. Jeśli pierwotna przerwa była krótsza niż 6 min, zachowujemy co najmniej jej pierwotną długość. Wyboru przesunięć dokonujemy na podstawie sumy średnich czasów od przyjazdu do odjazdu przy przesiadkach między 128 a 138, 139 i 152 w obu kierunkach.
- **Nowa linia przez Park Wodny:** Górka Narodowa P+R - Park Wodny - Mistrzejowice. Dodatkowe odjazdy co 30 min od 15:00 do końca godziny 22:00, po 16 kursów na kierunek. Minimum 6 min na obrót na tej samej pętli. Godziny odjazdów w powrocie dobrano w krokach co 5 min, według najniższej liczby pojazdów i czasu zajęcia pojazdów.
- **Nowa linia do Czyżyn:** Górka Narodowa P+R - Park Wodny - Czyżyny Dworzec. Ten sam takt, liczba kursów i zasada wyznaczania obiegu. Odjazdy w powrocie mogą wypadać o innych minutach w godzinie.

Punktami startu i celu są wybrane słupki Górka Narodowa P+R, Papierni Prądnickich, os. Gotyk, ks. Meiera, Park Wodny i Czyżyny Dworzec. Od 16:00 do 21:55 sprawdzamy co 5 min najwcześniejsze dotarcie w obu kierunkach. Dopuszczamy dojście do 600 m na każdym końcu, 500 m na przesiadkę, 1500 m marszu łącznie i jedną przesiadkę. Dane obejmują rozkład oraz dojścia z mapy. Na tym etapie czasy jazdy i odjazdów są planowe.

## Wyniki pilotażu

Porównanie obejmuje 3456 prób podróży na wariant. Dla każdej relacji, kierunku i doby sprawdziliśmy po 72 godziny rozpoczęcia. Poniższe mediany dotyczą startów od 19:00 do 21:55 w weekend, po 72 na kierunek i wariant.

- **Górka Narodowa P+R do Parku Wodnego:** w bazie 32,7 min. Zgranie 128 pozostawiło tę samą medianę, a nowa linia w obu przebiegach skróciła ją do 26,2 min. W krótszym wariancie w 48 z 72 prób najwcześniejsza podróż była możliwa bez przesiadki. Granica, poniżej której mieści się 90% czasów, spadła z 40,4 do 34,7 min.
- **Park Wodny do Górki Narodowej P+R:** 30,5 min w bazie i po zgraniu 128, 28,5 min przy linii z Mistrzejowic i 25,0 min przy linii z Czyżyn. Każdy wariant ma własny układ odjazdów w powrocie, więc różnicę przy Parku Wodnym trzeba rozpatrywać razem z godzinami odjazdów.
- **Górka Narodowa P+R do dworca Czyżyny:** 46,0 min w bazie i po zgraniu 128. Obie nowe oferty dały medianę 41,0 min. Wariant do dworca umożliwiał najszybszy przejazd bez przesiadki w 40 z 72 prób w tym kierunku. W powrocie mediana wyniosła 45,0 min w bazie, 44,0 min po zgraniu 128 lub przy krótkiej linii i 40,0 min przy nowej linii rozpoczynającej kurs na dworcu.

Wspólna zmiana godzin całej 128 miała najlepszy wynik przy zachowaniu dotychczasowego rozkładu. W drugiej próbie najbardziej korzystne było przyspieszenie 21 wybranych wieczornych kursów w stronę Górki o 5 min, z zachowaniem obiegów. Średni planowy czas od przyjazdu do odjazdu przy badanej przesiadce w tym kierunku spadł z 16,5 do 15,0 min. Wśród 288 weekendowych podróży z Parku Wodnego do czterech punktów początkowych 94 skróciły się o więcej niż sekundę, 16 wydłużyło się, a pozostałe zmieniły się najwyżej o sekundę. Średni zysk na całej podróży wyniósł około 25 s w tym kierunku.

## Wnioski dla organizatora

Jeżeli głównym celem jest skrócenie dojazdu do Parku Wodnego, krótsza linia uzyskała ok. 6,5 min oszczędności w typowej podróży w tamtą stronę przy dwóch dodatkowych autobusach i 15,4 pojazdogodzinach w badanym oknie. Przesunięcie części kursów 128 wymaga mniejszego nakładu i może pomóc pasażerom wybranych kursów powrotnych. Dla całej badanej oferty efekt takiej korekty jest niewielki.

Wariant z końcem na dworcu Czyżyny wymagał trzech autobusów i ok. 22,9 pojazdogodzin. Za dodatkowy autobus i ok. 7,4-7,5 pojazdogodziny na dobę zyskujemy więcej podróży bez przesiadki oraz ok. 4 min na medianie powrotu z dworca względem krótkiej linii. Mediana dojazdu na dworzec pozostała taka sama jak przy krótszej linii. O opłacalności wydłużenia powinno rozstrzygnąć to, ilu pasażerów korzystałoby z dworca i z odcinka za Parkiem Wodnym.

Do kolejnego porównania z opóźnieniami warto zabrać przede wszystkim wariant przez Park Wodny, sprawdzając też, czy korzyść utrzymuje się po zmianie minut odjazdów i czasu przejścia przez Rondo Barei. Do decyzji wdrożeniowej potrzebne będą potwierdzone dojścia, sprawdzenie obrotu i przydziału stanowisk oraz dane o popycie w obie strony.

## Odtworzenie

Skrypt korzysta z zamrożonego GTFS autobusów MPK z 13 listopada oraz archiwalnych wersji rozkładów [tramwajów](https://mobilitydatabase.org/feeds/gtfs/mdb-1270) z 13 listopada i [Mobilisu](https://mobilitydatabase.org/feeds/gtfs/mdb-2598) z 12 i 14 listopada. Odpowiedzi trasowania i historyczny wycinek OSM są w lokalnym katalogu wejść. `manifest.json` w wynikach zawiera sumy SHA-256 wszystkich wejść. Długości dojść i odcinków, przesunięte kursy, pojazdogodziny oraz czasy poszczególnych podróży są dostępne w CSV.

```bash
uv run python -m tools.journeys.compare_gorka_offers \
  --bus data/processed/final-v1-extended-test/raw-inputs/static/GTFS_KRK_A_20261113_122531.zip \
  --inputs data/processed/scenarios/gorka-narodowa-rozeznanie \
  --output data/processed/scenarios/gorka-narodowa-oferty
```
