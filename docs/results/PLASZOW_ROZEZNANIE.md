# Dowóz do stacji Kraków Płaszów

Czy podjazd autobusu bliżej wejścia na stację wystarczająco skraca dojście i poprawia przesiadki na pociąg, by uzasadnić dodatkowy czas pracy pojazdu? Pierwszym kandydatem do porównania jest linia 143, która już jedzie przez Dworcową i Kabel. Badanie powinno również pokazać, ile czasu mogą stracić osoby jadące tym samym autobusem dalej.

## Co wynika z dokumentów

21 stycznia 2026 r. Rada Miasta Krakowa zgodziła się na przystąpienie do sporządzenia zintegrowanego planu inwestycyjnego „Rejon ulic Wielickiej i Prokocimskiej”. W dyskusji, przy omawianiu koncepcji zagospodarowania, przedstawiono możliwość obsługi terenu nową linią do dworca i wspomniano o trzech przystankach autobusowych. BIP wykazuje plan jako sporządzany. W publicznym tekście i na rysunku planu znaleźliśmy planowany układ ulic. Brakuje na nich szczegółowej trasy autobusu i położenia słupków dla tej linii. [Stenogram sesji, s. 103 i 112](https://bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=643816) · [Uchwała XLV/934/26](https://www.bip.krakow.pl/_inc/rada/uchwaly/show_pdf.php?id=143353) · [Lista sporządzanych ZPI](https://www.bip.krakow.pl/?dok_id=256645) · [Dokumenty wniosku](https://www.bip.krakow.pl/?dok_id=236968)

Wcześniejszy postulat Rady Dzielnicy XIII wskazuje trzy rejony dla przystanków: skrzyżowanie Wielickiej i Malborskiej przy Kablu, wnętrze nowej zabudowy oraz ul. Prokocimską pod estakadą. Postulat obejmuje też nową ulicę między Malborską a Prokocimską. Są to wskazania do koncepcji. W lutym 2026 r. dzielnica ponowiła postulaty poprawy dojść, rozbudowy węzła Kabel i zwiększenia oferty komunikacji miejskiej. [Postulaty dzielnicy, pkt 5](https://bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=501385) · [Załącznik do uchwały XXIX/468/2026](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=653470)

Plac Braci Dudzińskich, gdzie stoi budynek stacji, jest objęty osobnym planem. W uzasadnieniu tego projektu przewidziano rewitalizację części placu na park miejski. Dlatego lokalizację stanowiska autobusowego, jego dostęp drogowy i miejsce postoju na końcu ewentualnej linii trzeba potwierdzić oddzielnie. [Adres stacji w wykazie PKP](https://pkp.pl/pl/nieruchomosci-menu/?option=com_nieruchomosci&show=25582) · [Uzasadnienie projektu „Rejon Placu Braci Dudzińskich”](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=702500)

## Oferta w zamrożonych rozkładach

Sprawdziliśmy rozkłady MPK, Mobilisu i tramwajów z 13-15 listopada 2026 r., z uwzględnieniem kalendarza i wyjątków GTFS. Na przystanku Dworcowa zatrzymuje się 143 z Podgórza SKA do Kokotowa SKA przez Kabel, Prokocim Rynek, Bieżanów Szkołę i Złocieniową. Na Dworcowej miała 134 planowe postoje w piątek i po 58 w sobotę i niedzielę, łącznie w obu kierunkach. 127 łączyła Bagry z Podgórzem SKA w piątek, a w badany weekend nie kursowała. To osobny kandydat do sprawdzenia, jeżeli celem będzie dojazd do stacji od strony Bagier.

Tramwaje dojeżdżały bezpośrednio na przystanek Dworzec Płaszów Estakada w każdej z trzech dób. Ujęcie ich w bazie jest ważne dla oceny, czy nowy dowóz wnosi dodatkową korzyść. Do oceny przesiadek kolejowych można wykorzystać rozkład SKA1 Kolei Małopolskich ważny w badane dni, z uwzględnieniem przypisów dla poszczególnych pociągów. [Rozkład SKA1 na 25 października - 12 grudnia 2026 r.](https://bilety.kolejemalopolskie.com.pl/brepo/panel_repo/2026/10/16/r0udb2/ska1-zrj-25-x-12-xii-26.pdf)

Użyte wersje rozkładów to te same archiwa co w [analizie Górki Narodowej](GORKA_NARODOWA_ROZEZNANIE.md#odtworzenie): MPK `GTFS_KRK_A_20261113_122531.zip`, tramwaje `gtfs-tram-20261113.zip`, Mobilis `gtfs-mobilis-20261112.zip` dla 13 listopada i `gtfs-mobilis-20261114.zip` dla weekendu. Liczba postojów to liczba rekordów `stop_times` dla obu słupków o nazwie Dworcowa, po wybraniu linii 143 w `routes` i aktywnych kursów w danej dobie obsługi.

## Pierwsze porównanie

1. **Bazowy rozkład.** Policzyć dojście do peronów z obu słupków Dworcowa i z obu kierunków Estakady. Dla osób nadjeżdżających od Prokocimia lub Bieżanowa uwzględnić także przesiadkę na tramwaj i możliwość wejścia do SKA1 na bliższej stacji, jeżeli prowadzi do tego samego celu.
2. **Podjazd wybranych kursów 143 bliżej wejścia na stację.** Zacząć od wariantu po istniejących ulicach. Zweryfikować przejazd w obu kierunkach, zachowanie obsługi słupków oraz wpływ na pasażerów jadących dalej i na czasy między kursami w obiegach.
3. **Osobny dowóz jako wariant porównawczy.** Ten sam cel i wspólny zestaw badanych podróży. Przy podobnym czasie pracy autobusu zachować zwykłą 143, a dodatkowe odjazdy zgrać z pociągami w wybranych oknach. Przebieg zależy od potwierdzenia stanowiska do postoju i miejsca obrotu. Ewentualną linię przez przyszłe ulice policzyć osobno jako scenariusz z nową infrastrukturą.

Pierwsza ocena opiera się na rozkładzie. Mierzymy czas całej podróży, czas dojścia na peron, odsetek osiągalnych przesiadek na wybrane pociągi, czas stracony przez pasażerów jadących 143 dalej oraz pojazdogodziny i liczbę autobusów. Wrażliwość na dodatkowe minuty jazdy i dłuższe dojście można sprawdzić na tych samych odjazdach kolejowych. Linia 143 jest w rozkładzie Mobilisu. Jej opóźnienia wymagają odrębnego źródła danych lub jawnych założeń w scenariuszu. Potwierdzenie geometrii, stanowisk i peronów jest potrzebne przed wyliczeniem przewagi konkretnej oferty.
