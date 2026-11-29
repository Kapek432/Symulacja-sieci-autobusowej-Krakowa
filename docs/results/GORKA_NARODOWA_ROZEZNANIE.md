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

Punktami startu i celu są wybrane słupki Górka Narodowa P+R, Papierni Prądnickich, os. Gotyk, ks. Meiera, Park Wodny i Czyżyny Dworzec. Od 16:00 do 21:55 sprawdzamy co 5 min najwcześniejsze dotarcie w obu kierunkach. Dopuszczamy dojście do 600 m na każdym końcu, 500 m na przesiadkę, 1500 m marszu łącznie i jedną przesiadkę. W pierwszym porównaniu czasy jazdy i odjazdów pochodzą z rozkładu.

## Wyniki pilotażu

Porównanie obejmuje 3456 prób podróży na wariant. Dla każdej relacji, kierunku i doby sprawdziliśmy po 72 godziny rozpoczęcia. Poniższe mediany dotyczą startów od 19:00 do 21:55 w weekend, po 72 na kierunek i wariant.

- **Górka Narodowa P+R do Parku Wodnego:** w bazie 32,7 min. Zgranie 128 pozostawiło tę samą medianę, a nowa linia w obu przebiegach skróciła ją do 26,2 min. W krótszym wariancie w 48 z 72 prób najwcześniejsza podróż była możliwa bez przesiadki. Granica, poniżej której mieści się 90% czasów, spadła z 40,4 do 34,7 min.
- **Park Wodny do Górki Narodowej P+R:** 30,5 min w bazie i po zgraniu 128, 28,5 min przy linii z Mistrzejowic i 25,0 min przy linii z Czyżyn. Każdy wariant ma własny układ odjazdów w powrocie, więc różnicę przy Parku Wodnym trzeba rozpatrywać razem z godzinami odjazdów.
- **Górka Narodowa P+R do dworca Czyżyny:** 46,0 min w bazie i po zgraniu 128. Obie nowe oferty dały medianę 41,0 min. Wariant do dworca umożliwiał najszybszy przejazd bez przesiadki w 40 z 72 prób w tym kierunku. W powrocie mediana wyniosła 45,0 min w bazie, 44,0 min po zgraniu 128 lub przy krótkiej linii i 40,0 min przy nowej linii rozpoczynającej kurs na dworcu.

Wspólna zmiana godzin całej 128 miała najlepszy wynik przy zachowaniu dotychczasowego rozkładu. W drugiej próbie najbardziej korzystne było przyspieszenie 21 wybranych wieczornych kursów w stronę Górki o 5 min, z zachowaniem obiegów. Średni planowy czas od przyjazdu do odjazdu przy badanej przesiadce w tym kierunku spadł z 16,5 do 15,0 min. Wśród 288 weekendowych podróży z Parku Wodnego do czterech punktów początkowych 94 skróciły się o więcej niż sekundę, 16 wydłużyło się, a pozostałe zmieniły się najwyżej o sekundę. Średni zysk na całej podróży wyniósł około 25 s w tym kierunku.

## Wnioski z porównania rozkładów

Jeżeli głównym celem jest skrócenie dojazdu do Parku Wodnego, krótsza linia uzyskała ok. 6,5 min oszczędności w typowej podróży w tamtą stronę przy dwóch dodatkowych autobusach i 15,4 pojazdogodzinach w badanym oknie. Przesunięcie części kursów 128 wymaga mniejszego nakładu i może pomóc pasażerom wybranych kursów powrotnych. Dla całej badanej oferty efekt takiej korekty jest niewielki.

Wariant z końcem na dworcu Czyżyny wymagał trzech autobusów i ok. 22,9 pojazdogodzin. Za dodatkowy autobus i ok. 7,4-7,5 pojazdogodziny na dobę zyskujemy więcej podróży bez przesiadki oraz ok. 4 min na medianie powrotu z dworca względem krótkiej linii. Mediana dojazdu na dworzec pozostała taka sama jak przy krótszej linii. O opłacalności wydłużenia powinno rozstrzygnąć to, ilu pasażerów korzystałoby z dworca i z odcinka za Parkiem Wodnym.

Przy podejmowaniu decyzji o wdrożeniu potrzebne będą potwierdzone dojścia, sprawdzenie obrotu i przydziału stanowisk oraz dane o popycie w obie strony.

## Porównanie po uwzględnieniu opóźnień w DES

W rozkładzie pasażer może zdążyć na przesiadkę z niewielkim zapasem. W ruchu nawet kilka minut różnicy w przyjeździe wystarczy, by czekał na kolejny autobus. W drugiej części sprawdzamy, czy proponowane zmiany skracają podróż również wtedy, gdy kursy MPK przyjeżdżają o godzinach wyznaczonych przez DES.

Użyliśmy pełnego DES wybranego po kalibracji i wykonaliśmy po 10 powtórzeń dla każdej z trzech dób. W każdej parze wariant i baza korzystają z tych samych losowań dla istniejących kursów i wspólnych zakłóceń odcinków. Zgranie linii 128 zachowuje obiegi, godziny rozpoczęcia i zakończenia pracy pojazdów oraz ograniczenia przerw. Każdą nową linię sprawdziliśmy dwukrotnie, podstawiając indywidualne parametry 128 i 139. Mobilis i tramwaje w tym porównaniu kursują według rozkładu.

Porównaliśmy te same 16 skierowanych relacji między sześcioma punktami, z rozpoczęciem podróży co 15 min od 16:00 do 21:45. Wyszukiwarka wybiera najwcześniejsze połączenie przy znajomości wszystkich czasów z danego przebiegu. W przypadku przesiadki przy Rondzie Barei liczymy osobno, czy po dojeździe pierwszym autobusem pasażer zdążyłby na pierwszy pasujący odjazd wybrany z planu. W obu wariantach bierzemy pod uwagę te same kursy dowożące. Czas od przyjazdu do najbliższego osiągalnego odjazdu obejmuje dojście, minutę zapasu i dalsze oczekiwanie.

Wyniki opisują oferty o konkretnych godzinach odjazdów. Warianty przez Park Wodny i do Czyżyn mają inne minuty odjazdów powrotnych, dobrane do pracy pojazdów. Część różnicy w czasach podróży może wynikać z tego, na ile te godziny pasują do momentów rozpoczęcia podróży na siatce co 15 min.

### Czasy podróży w weekendowe wieczory

Tabela podaje medianę czasu podróży w minutach, łącznie z dojściami i czekaniem. Każda komórka obejmuje 240 prób na kierunek. Dla nowych linii pokazujemy zakres median uzyskanych z parametrami 128 i 139.

| Relacja | Rozkład bazowy z opóźnieniami | Zgranie 128 | Nowa linia przez Park Wodny | Nowa linia do Czyżyn |
| --- | ---: | ---: | ---: | ---: |
| Górka Narodowa P+R -> Park Wodny | 34,4 | 34,4 | 31,2-31,5 | 31,3-31,5 |
| Park Wodny -> Górka Narodowa P+R | 35,6 | 35,1 | 27,8-27,9 | 22,9-25,7 |
| Górka Narodowa P+R -> Czyżyny Dworzec | 48,9 | 48,9 | 45,0-45,8 | 43,0-44,0 |
| Czyżyny Dworzec -> Górka Narodowa P+R | 51,0 | 50,7 | 48,7-50,0 | 41,2-43,7 |

Na tej samej siatce startów mediana dojazdu z Górki Narodowej do Parku Wodnego w samym rozkładzie wyniosła 30,7 min w bazie i 29,2 min przy krótkiej linii. W DES przewaga utrzymała się. Krótka linia obniżyła medianę o ok. 3 min, a czas, w którym mieści się 90% podróży, z 43,6 do 35,5 min. Zależy to również od tego, czy przy danej porze dojścia pasażer zdąży na nowy odjazd.

### Przesiadka przy Rondzie Barei

W kierunku Górki Narodowej przyspieszenie 21 wybranych odjazdów 128 skróciło średni czas od przyjazdu do osiągalnego odjazdu z 16,9 do 15,5 min. Pasażer zdążyłby na odjazd wybrany z rozkładu w 600 z 620 prób w bazie (96,8%) i 615 z 620 po korekcie (99,2%). Każdy z 62 kursów dowożących wystąpił w dziesięciu przebiegach DES. W przeciwnym kierunku obie oferty pozwalały zdążyć na odjazd z planu w 163 z 210 prób (77,6%).

Poprawa na węźle przełożyła się w niewielkim stopniu na całą podróż. Dla weekendowego powrotu z Parku Wodnego w 88 z 240 prób podróż była krótsza o co najmniej minutę, a w 33 próbach dłuższa o co najmniej minutę. Średni czas całej podróży wzrósł o 20 s. Dla powrotu z dworca Czyżyny średnia spadła o około minutę. Zgranie 128 jest więc opcją o małym nakładzie, gdy celem jest ułatwienie konkretnych przesiadek, a korzyść zależy od relacji i pory odjazdu.

### Wniosek dla organizatora

Jeżeli priorytetem jest dojazd do Parku Wodnego, wystarczą dwa autobusy na krótszej linii i ok. 15,4 pojazdogodzin dziennie. W obu wariantach nowej linii czas dojazdu z Górki Narodowej był zbliżony. Krótsza linia skracała też typowy powrót o blisko 8 min względem bazy. To punkt wyjścia do oceny popytu i sprawdzenia rozkładu na pętli Mistrzejowice.

Przy pierwotnych godzinach odjazdów i startach co 15 min wydłużenie do dworca Czyżyny dawało największy zysk w powrocie z dworca. Mediana była o 6-8 min niższa niż przy krótszej linii, a w 172-207 na 240 prób najszybsza podróż odbywała się bez przesiadki. Za tę poprawę trzeba zaplanować trzeci pojazd i ok. 7,5 dodatkowej pojazdogodziny dziennie.

## Wpływ godzin odjazdu

Powtórzyliśmy obliczenia dla czterech relacji z Górki Narodowej P+R do Parku Wodnego i dworca Czyżyny oraz z powrotem. Starty przypadają co 5 min od 19:00 do 21:55. Sprawdziliśmy godziny z pierwotnej oferty oraz przesunięcie wszystkich odjazdów danej nowej linii o 5 min wcześniej lub później w obu kierunkach. W każdej opcji zachowaliśmy takt 30 min, liczbę kursów, liczbę pojazdów i czas pracy taboru. Porównania powtórzyliśmy z parametrami 128 i 139 na tych samych dobach i losowaniach. Każdą różnicę czasu liczymy dla tej samej godziny rozpoczęcia podróży i tego samego przebiegu.

W weekendowy wieczór krótsza linia skracała dojazd do Parku Wodnego średnio o 3,5-5,5 min, a powrót o 4,9-6,0 min. Wydłużenie zmieniało średnią dojazdu do Parku Wodnego o mniej niż 0,1 min. W podróży do dworca Czyżyny dłuższa linia dawała dodatkowo 1,2-5,7 min oszczędności względem krótszej, a w powrocie 1,5-4,9 min. W piątek zysk z wydłużenia wyniósł od 0,8 do 2,1 min w zależności od kierunku, godzin i parametrów. Krótsza oferta jest punktem wyjścia, jeżeli organizator chce przede wszystkim poprawić dostęp do Parku Wodnego. Ocena zasadności trzeciego autobusu wymaga oszacowania popytu na dojazd do dworca i słupków za Parkiem Wodnym. [Mapa przebiegów](../figures/gorka-narodowa/gorka-trasy.pdf) · [Porównanie godzin odjazdu](../figures/gorka-narodowa/gorka-czasy.pdf)

## Odtworzenie

Skrypt korzysta z zamrożonego GTFS autobusów MPK z 13 listopada oraz archiwalnych wersji rozkładów [tramwajów](https://mobilitydatabase.org/feeds/gtfs/mdb-1270) z 13 listopada i [Mobilisu](https://mobilitydatabase.org/feeds/gtfs/mdb-2598) z 12 i 14 listopada. Odpowiedzi trasowania i historyczny wycinek OSM są w lokalnym katalogu wejść. `manifest.json` w wynikach zawiera sumy SHA-256 wszystkich wejść. Długości dojść i odcinków, przesunięte kursy, pojazdogodziny oraz czasy poszczególnych podróży są dostępne w CSV.

```bash
uv run python -m tools.journeys.compare_gorka_offers \
  --bus data/processed/final-v1-extended-test/raw-inputs/static/GTFS_KRK_A_20261113_122531.zip \
  --inputs data/processed/scenarios/gorka-narodowa-rozeznanie \
  --output data/processed/scenarios/gorka-narodowa-oferty
```

```bash
uv run python -m tools.journeys.compare_gorka_des \
  --inputs data/processed/scenarios/gorka-narodowa-rozeznanie \
  --plan data/processed/scenarios/gorka-narodowa-oferty \
  --output data/processed/scenarios/gorka-narodowa-des-v1 \
  --replications 10
uv run python -m tools.journeys.summarize_gorka_des data/processed/scenarios/gorka-narodowa-des-v1
```

`summary-journeys.csv` podaje czasy i porównania z bazą dla wszystkich relacji. `summary-barei.csv` zawiera liczebności i czasy przesiadek, a `summary-audit.csv` kontrole chronologii i zgodności wariantów. Manifest `run.json` przypina model, ziarna, rozkłady, wyniki planowe i kod uruchomienia.

```bash
uv run python -m tools.journeys.compare_gorka_des \
  --inputs data/processed/scenarios/gorka-narodowa-rozeznanie \
  --plan data/processed/scenarios/gorka-narodowa-oferty \
  --output data/processed/scenarios/gorka-narodowa-des-offsets-v1 \
  --replications 10 --departure-sensitivity
uv run python -m tools.journeys.summarize_gorka_des data/processed/scenarios/gorka-narodowa-des-offsets-v1
uv run python -m tools.journeys.plot_gorka_offers \
  --bus data/processed/final-v1-extended-test/raw-inputs/static/GTFS_KRK_A_20261113_122531.zip \
  --inputs data/processed/scenarios/gorka-narodowa-rozeznanie \
  --plan data/processed/scenarios/gorka-narodowa-oferty \
  --summary data/processed/scenarios/gorka-narodowa-des-offsets-v1/summary-offsets.csv \
  --output docs/figures/gorka-narodowa
```
