# Dowóz do stacji Kraków Płaszów

Czy podjazd autobusu bliżej wejścia na stację wystarczająco skraca dojście i poprawia przesiadki na pociąg, by uzasadnić dodatkowy czas pracy pojazdu? Pierwszym kandydatem do porównania jest linia 143, która już jedzie przez Dworcową i Kabel. Badanie powinno również pokazać, ile czasu mogą stracić osoby jadące tym samym autobusem dalej.

## Co wynika z dokumentów

21 stycznia 2026 r. Rada Miasta Krakowa zgodziła się na przystąpienie do sporządzenia zintegrowanego planu inwestycyjnego „Rejon ulic Wielickiej i Prokocimskiej”. W dyskusji, przy omawianiu koncepcji zagospodarowania, przedstawiono możliwość obsługi terenu nową linią do dworca i wspomniano o trzech przystankach autobusowych. BIP wykazuje plan jako sporządzany. W publicznym tekście i na rysunku planu znaleźliśmy planowany układ ulic. Brakuje na nich szczegółowej trasy autobusu i położenia słupków dla tej linii. [Stenogram sesji, s. 103 i 112](https://bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=643816) · [Uchwała XLV/934/26](https://www.bip.krakow.pl/_inc/rada/uchwaly/show_pdf.php?id=143353) · [Lista sporządzanych ZPI](https://www.bip.krakow.pl/?dok_id=256645) · [Dokumenty wniosku](https://www.bip.krakow.pl/?dok_id=236968)

Wcześniejszy postulat Rady Dzielnicy XIII wskazuje trzy rejony dla przystanków: skrzyżowanie Wielickiej i Malborskiej przy Kablu, wnętrze nowej zabudowy oraz ul. Prokocimską pod estakadą. Postulat obejmuje też nową ulicę między Malborską a Prokocimską. Są to wskazania do koncepcji. W lutym 2026 r. dzielnica ponowiła postulaty poprawy dojść, rozbudowy węzła Kabel i zwiększenia oferty komunikacji miejskiej. [Postulaty dzielnicy, pkt 5](https://bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=501385) · [Załącznik do uchwały XXIX/468/2026](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=653470)

Przed budynkiem stacji działa pętla Dworzec Płaszów 01. Jest w miejskim wykazie przystanków oraz w wykazie miejsc zatrzymywania autobusów zastępczych Kolei Śląskich. Na mapie drogę do niej widać od ul. Dworcowej, a pętla jest jednokierunkowa. Przy stałej obsłudze należy potwierdzić skręty, czasy przejazdu i dostępność stanowiska. Osobny projekt zagospodarowania przewiduje zamianę części placu w park. [Wykaz przystanków, poz. 301](https://www.bip.krakow.pl/_inc/rada/uchwaly/show_pdf.php?id=145678#page=11) · [Przystanki autobusów zastępczych](https://www.kolejeslaskie.pl/rozklad_jazdy/zastepcza-komunikacja-autobusowa/) · [Projekt dla placu Braci Dudzińskich](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=702500)

## Oferta w zamrożonych rozkładach

Sprawdziliśmy rozkłady MPK, Mobilisu i tramwajów z 13-15 listopada 2026 r., z uwzględnieniem kalendarza i wyjątków GTFS. Na przystanku Dworcowa zatrzymuje się 143 z Podgórza SKA do Kokotowa SKA przez Kabel, Prokocim Rynek, Bieżanów Szkołę i Złocieniową. Na Dworcowej miała 134 planowe postoje w piątek i po 58 w sobotę i niedzielę, łącznie w obu kierunkach. 127 łączyła Bagry z Podgórzem SKA w piątek, a w badany weekend nie kursowała. To osobny kandydat do sprawdzenia, jeżeli celem będzie dojazd do stacji od strony Bagier.

Tramwaje dojeżdżały bezpośrednio na przystanek Dworzec Płaszów Estakada w każdej z trzech dób. Ujęcie ich w bazie jest ważne dla oceny, czy nowy dowóz wnosi dodatkową korzyść. Do oceny przesiadek kolejowych można wykorzystać rozkład SKA1 Kolei Małopolskich ważny w badane dni, z uwzględnieniem przypisów dla poszczególnych pociągów. [Rozkład SKA1 na 25 października - 12 grudnia 2026 r.](https://bilety.kolejemalopolskie.com.pl/brepo/panel_repo/2026/10/16/r0udb2/ska1-zrj-25-x-12-xii-26.pdf)

Użyte wersje rozkładów to te same archiwa co w [analizie Górki Narodowej](GORKA_NARODOWA_ROZEZNANIE.md#odtworzenie): MPK `GTFS_KRK_A_20261113_122531.zip`, tramwaje `gtfs-tram-20261113.zip`, Mobilis `gtfs-mobilis-20261112.zip` dla 13 listopada i `gtfs-mobilis-20261114.zip` dla weekendu. Liczba postojów to liczba rekordów `stop_times` dla obu słupków o nazwie Dworcowa, po wybraniu linii 143 w `routes` i aktywnych kursów w danej dobie obsługi.

## Pierwsze porównanie

1. **Bazowy rozkład.** Policzyć dojście do peronów z obu słupków Dworcowa i z obu kierunków Estakady. Dla osób nadjeżdżających od Prokocimia lub Bieżanowa uwzględnić także przesiadkę na tramwaj i możliwość wejścia do SKA1 na bliższej stacji, jeżeli prowadzi do tego samego celu.
2. **Podjazd wybranych kursów 143 bliżej wejścia na stację.** Zacząć od wariantu po istniejących ulicach. Zweryfikować przejazd w obu kierunkach, zachowanie obsługi słupków oraz wpływ na pasażerów jadących dalej i na czasy między kursami w obiegach.
3. **Osobny dowóz jako wariant porównawczy.** Ten sam cel i wspólny zestaw badanych podróży. Przy podobnym czasie pracy autobusu zachować zwykłą 143, a dodatkowe odjazdy zgrać z pociągami w wybranych oknach. Przebieg zależy od potwierdzenia stanowiska do postoju i miejsca obrotu. Ewentualną linię przez przyszłe ulice policzyć osobno jako scenariusz z nową infrastrukturą.

## Pilotaż planowy z Kabla

W pierwszym pilotażu badaliśmy podróż od słupka Kabel 04 do SKA1 w Płaszowie. Pasażer może pójść na peron pieszo albo skorzystać z bezpośredniego autobusu lub tramwaju z jednego z czterech słupków na Kablu. Wybiera drogę dającą najwcześniejsze dotarcie na peron. Jedna próba to rozpoczęcie podróży o konkretnej minucie, od 15:00 do 18:59. Uwzględniono po 240 takich chwil dla każdej doby, kierunku SKA1 i założonego peronu. Porównanie dotyczy przesiadki w Płaszowie. Alternatywy z inną stacją kolejową oraz podróże z dalszych części trasy wymagają osobnego porównania.

### Dojścia

Oszacowano długości tras od słupków do punktów wejścia na perony 2 i 3. Wyznaczono je po połączonych chodnikach, przejściach, schodach i tunelu, na podstawie wycinka OSM pobranego 30 listopada. Prędkość marszu przyjęto na poziomie 1,25 m/s. Dodatkowy zapas na dojście do pociągu wynosił 3 min w głównym wariancie oraz 1 i 5 min w sprawdzeniu wrażliwości. Rozkład przewoźnika nie przypisuje peronów w użytej tabeli, więc oba wejścia są osobnymi założeniami dla każdego kierunku. Podane dystanse wymagają weryfikacji na miejscu, szczególnie dla pasażerów korzystających z wind i przejść przez jezdnię. [Mapa OSM](https://www.openstreetmap.org/?mlat=50.0348&mlon=19.9736#map=17/50.0348/19.9736) · [Modernizacja i dojścia według PKP PLK](https://www.plk-sa.pl/o-spolce/biuro-prasowe/informacje-prasowe/szczegoly/stacja-krakow-plaszow-zmienia-sie-dla-podroznych-4073)

| Miejsce wysiadania | Do peronu 2 [m] | Do peronu 3 [m] |
| --- | ---: | ---: |
| Dworcowa 04, autobus 143 w stronę Podgórza SKA | 503 | 521 |
| Dworzec Płaszów 01, pętla | 192 | 210 |
| Dworzec Płaszów Estakada 01 | 226 | 243 |
| Dworzec Płaszów Estakada 02 | 163 | 153 |

Względem słupka Dworcowa 04 podjazd pod budynek stacji skraca marsz o 311 m. Względem Estakady różnica zależy od kierunku tramwaju i peronu. Przejazd do pętli od skrzyżowania z Wielicką i z powrotem to około 0,8 km po istniejących odcinkach, w tym około 260 m na samej pętli. W głównym wariancie przyjęliśmy dodatkowe 4 min jazdy i obsługi, z przyjazdem na pętlę po 2 min od odjazdu z Dworcowej 04. W analizie wrażliwości sprawdziliśmy 3 i 5 min, z zachowaniem tej samej proporcji. Czasy przejazdu są założeniami.

### Oferta i wyniki

- **Podjazd 143.** Wybrane kursy w stronę Podgórza SKA zachowują postój na Dworcowej 04 i po podjeździe wracają na trasę. Zmianę dopuszczamy, gdy rozkład pozostawia po niej co najmniej 6 min postoju przed następnym kursem tego samego obiegu na tym samym słupku. To założenie pozwoliło zmienić 16 kursów w piątek i po 6 w sobotę i niedzielę. Przy wydłużeniu o 4 min wykorzystujemy 64 min istniejących przerw w piątek i po 24 min w weekend. Pasażer, który zostaje w autobusie po Dworcowej, jedzie o 4 min dłużej.
- **Osobny dowóz z Kokotowa.** Jeden dodatkowy autobus w każdej dobie wykonuje cztery pary kursów, z odjazdami z Kokotowa o 14:45, 15:45, 16:45 i 17:45. Korzysta z przebiegu 143 przez Kabel, a przy dworcu dojeżdża na pętlę. Godzinny obieg mieści się przy 21-22 min do dworca, 23-25 min w powrocie i minimum 6 min przerwy na każdej pętli. Minuty odjazdu dobrano pod SKA1 w stronę Wieliczki. Liczba autobusów opisuje zaplanowane cykle, a czas zajęcia wynosi 3 godz. 53 min w piątek i 3 godz. 50 min w weekend w granicach pierwszego odjazdu i ostatniego przyjazdu. Ujęto przejazdy i postoje na pętlach. Dojazd z zajezdni jest poza tym oszacowaniem.

Przy podjeździe 143 trwającym 4 min średnie skrócenie czasu od Kabla do peronu wyniosło 3,5-3,6 s w piątek i 11,4 s w weekend. Przy zapasie 3 min nikt z badanych chwil rozpoczęcia podróży nie zdążył na wcześniejszy pociąg dzięki podjazdowi. Przy zapasie 1 lub 5 min taka korzyść wystąpiła w wybranych kombinacjach, w najwyżej 16 z 240 prób dla ustalonego dnia, kierunku i peronu. Osobny dowóz przy zapasie 3 min pozwolił zdążyć na wcześniejszy pociąg do Wieliczki w 4 z 240 prób w każdej dobie weekendowej. W piątek i w stronę lotniska w tym wariancie moment pierwszego dostępnego odjazdu SKA1 pozostał taki sam.

Z punktu widzenia organizatora podjazd 143 ma wartość przede wszystkim tam, gdzie liczy się krótsze dojście po wysiadce. Przy Kablu istniejący tramwaj często prowadzi równie szybko do stacji. W badanym popołudniowym oknie korzyść z osobnego autobusu pojawiła się przy niewielkiej części minut rozpoczęcia podróży, choć oferta zajęła dodatkowy pojazd przez niemal cztery godziny. Wynik nie uzasadnia uruchomienia tej oferty wyłącznie dla badanej relacji. Do oceny szerszej linii przydałoby się porównać dojścia z dalszych punktów na jej trasie i sprawdzić, ilu podróżnym pomogłaby krótsza droga z bagażem lub bez schodów. Linia 143 jest w rozkładzie Mobilisu, więc analiza jej rzeczywistych opóźnień wymaga osobnych danych.

### Odtworzenie pilotażu

Skrypt korzysta z rozkładów GTFS wymienionych wyżej, wpisanych do niego odjazdów SKA1 i oszacowanych długości dojść. W CSV zapisuje wynik oddzielnie dla każdej doby, wariantu, kierunku, założonego peronu i zapasu. Do odtworzenia oszacowań marszu wykorzystano [wycinek OSM](https://api.openstreetmap.org/api/0.6/map?bbox=19.966,50.026,19.982,50.038) (`SHA-256 1b6541ac6bfa76a38c1408df1d6bc3757fdcf23421b5af5c6866ca23428794a2`). Dane mapy pod tym adresem zmieniają się w czasie. Punkty dojścia na perony w pomiarze odpowiadają węzłom OSM `1588783203` i `1588783241`, a punkt wysiadki na pętli to `918183050`.

```bash
uv run python -m tools.journeys.compare_plaszow_access \
  --bus data/processed/final-v1-extended-test/raw-inputs/static/GTFS_KRK_A_20261113_122531.zip \
  --inputs data/processed/scenarios/gorka-narodowa-rozeznanie \
  --output data/processed/scenarios/plaszow-pilot/porownanie.csv
```

## Podróże do Krakowa Głównego i na lotnisko

Do Kabla dodaliśmy Prokocim Rynek 01, Bieżanów Szkołę 01 i Złocieniową 01. Pasażer może dojść do bliższej stacji albo dojechać do wybranego wejścia jednym autobusem lub tramwajem. Do rozkładu SKA1 dodaliśmy popołudniowe pociągi ujęte w tabeli Tarnów - Kraków z obsługą rozpatrywanych stacji. Do Krakowa Głównego dopuszczamy też bezpośredni autobus lub tramwaj i dojście do kompleksu dworca. W podróży do stacji Kraków Lotnisko można dojechać SKA1 albo zmienić pociąg na Głównym z zapasem 5 min. Takie same opcje obowiązują we wszystkich wariantach. [Rozkład Tarnów - Kraków](https://kolejemalopolskie.com.pl/brepo/panel_repo/2026/10/16/uac5h4/ska3-zrj-25-x-12-xii-26.pdf)

Szacowane dojścia piesze z trzech nowych punktów wynoszą 426 m z Prokocimia Rynku do peronu 2 stacji Kraków Prokocim, 675 m z Bieżanowa Szkoły do peronu 3 stacji Kraków Bieżanów i 311 m ze Złocieniowej do peronu 2 Krakowa Złocienia. W Bieżanowie osobno uwzględniono dostęp do peronu przy linii od Tarnowa. Sprawdziliśmy również dojście do stacji Bieżanów Drożdżownia po wysiadce z autobusu. Dla pętli Płaszów i Estakady zachowaliśmy wcześniejsze dojścia. Punkt docelowy w centrum to kompleks Kraków Główny, a przy lotnisku stacja kolejowa.

Trzymamy się tych samych trzech dni i minut rozpoczęcia podróży. W głównej próbie marsz wynosi 1,25 m/s, zapas na pociąg 3 min. Sprawdziliśmy marsz wolniejszy (0,9 m/s) i osobno zapas 5 min. Dojścia w Płaszowie sprawdzono dla dwóch możliwych peronów. W remisie czasowym wybieramy mniej marszu. Opcje dojazdu miejskiego obejmują jeden autobus lub tramwaj bezpośrednio z osiągalnych słupków. Wyniki opisują zbadane połączenia i odjazdy w rozkładzie bez losowych opóźnień.

### Wyniki i nakład

- **Podjazdy 143.** Przy głównych założeniach czas dotarcia do Krakowa Głównego i na lotnisko był taki sam jak w bazie we wszystkich 5760 parach, liczonych raz dla jednego założonego peronu. W części podróży można było wybrać krótsze dojście przy tej samej godzinie dotarcia. Przykładowo w drodze na lotnisko marsz skrócił się o co najmniej 100 m w 247 z 720 prób z Prokocimia Rynku, w 285 z 720 z Bieżanowa Szkoły i w 327 z 720 ze Złocieniowej. Pasażer jadący zmienioną 143 dalej za Dworcową ponosi koszt 4 min. Podjazdy wykorzystują 64 min z istniejących przerw w piątek i 24 min w każdej z dwóch dób weekendowych.
- **Osobny dowóz.** Przesunęliśmy odjazdy z Kokotowa z minuty :45 na :55, aby kierunek do centrum miał szansę skorzystać z przesiadki na SKA1 o :26. Starszy wariant z minutą :45 zachowaliśmy do porównania. Przy :55 dojazd był szybszy o co najmniej minutę w 8 z 720 prób z Kabla i w 12 z 720 ze Złocieniowej dla każdego z dwóch celów. Ze Złocieniowej oznaczało to wcześniejszy przyjazd o 30 min w tych 12 próbach, przy średnim zysku 30 s na wszystkich 720 próbach do danego celu. Przy :45 żadna z badanych relacji nie zyskała czasu w tej serii. Przesunięcie nie zmienia nakładu jednego pojazdu przez ok. 3 godz. 50-53 min na dobę.
- **Wolniejszy marsz i zapas.** Przy tempie 0,9 m/s podjazd 143 skrócił czas dotarcia do Głównego w maksymalnie 16 z 240 prób z Kabla w ciągu doby, a na lotnisko w maksymalnie 6 z 240. Czasy ze wschodnich trzech punktów pozostały takie same jak w bazie. Po zmianie zapasu na 5 min poprawa po podjeździe również pojawiła się tylko dla Kabla. Korzyści czasowe zależą od przecięcia godzin autobusu, dojścia i odjazdu pociągu.

### Dojście bez schodów

Po wyłączeniu schodów w szkicu dróg pieszych od Dworcowej 04 do wejść na perony 2 i 3 wyszło odpowiednio ok. 564 i 582 m, a od pętli 253 i 271 m. W obu przypadkach nadal jest to około 310 m różnicy. To potencjalna korzyść dla osób z bagażem lub ograniczoną mobilnością. W szkicu korzystamy z mapowanych połączeń przez tunel i windy. Czasy oczekiwania przy windach, ich dostępność, przebieg od Estakady oraz dojścia bez schodów na pozostałych stacjach wymagają oddzielnego pomiaru. Wyniki dla całych podróży przy 0,9 m/s dotyczą wolniejszego marszu po tych samych drogach.

### Wniosek dla organizatora

Jeśli celem jest przyspieszenie dojazdu do centrum lub na lotnisko, wyniki nie uzasadniają stałej osobnej linii o badanym rozkładzie. Główną korzyścią podjazdu 143 jest krótszy marsz przy tej samej godzinie dotarcia, szczególnie z trzech dalszych punktów. Ma to wartość, jeśli z kursów korzystają pasażerowie, którym takie dojście sprawia trudność. Koszt to dłuższa jazda osób pozostających w autobusie i mniej czasu na wyrównanie spóźnienia przed kolejnym kursem.

Przed decyzją o podjazdach warto znać liczbę pasażerów wysiadających przy dworcu, jadących dalej i potrzebujących krótszego dojścia. Rachunek opłacalności wymaga również kosztu taboru i obsługi. Ocena dotyczy istniejących ulic i połączeń. Koncepcja nowej zabudowy może zmienić miejsca początku podróży oraz popyt, co wymaga oddzielnej analizy po doprecyzowaniu planu.

W obliczeniach użyto macierzy `configs/scenarios/plaszow-walks.csv`. Dalsze dojścia oszacowano z wycinków OSM dla Prokocimia, Bieżanowa, Drożdżowni, Złocienia i centrum pobranych 30 listopada. Połączenia marszu biegną po wspólnych węzłach dróg i chodników, a maksymalna odległość dołączenia słupka do najbliższej krawędzi wynosi 16 m. Dojście od przystanków tunelu tramwajowego na Głównym przyjęto jako 120 m do kompleksu dworca. Odległości wymagają kontroli w terenie przed wdrożeniem. Skrypt zapisuje pary zagregowane oddzielnie dla dni, relacji, wariantów, prędkości marszu, zapasów i przyjętych peronów.

```bash
uv run python -m tools.journeys.compare_plaszow_journeys \
  --bus data/processed/final-v1-extended-test/raw-inputs/static/GTFS_KRK_A_20261113_122531.zip \
  --inputs data/processed/scenarios/gorka-narodowa-rozeznanie \
  --output data/processed/scenarios/plaszow-pilot/porownanie-szersze.csv
```
