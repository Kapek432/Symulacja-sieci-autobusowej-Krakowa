# Symulacja sieci autobusowej Krakowa

## Drugie spotkanie projektowe - 13 listopada 2026 r.

Na poprzednim spotkaniu pokazaliśmy model propagacji opóźnień i porównanie obserwacji z symulacją na linii 179. Od tego czasu uruchomiliśmy model dla całej sieci autobusowej, porównaliśmy skutki incydentów w sześciu lokalizacjach i sprawdziliśmy pomysł nowej linii przez Miasteczko Studenckie AGH do TAURON Areny.

## 1. Od linii 179 do całej sieci

Po próbie na linii 179 chcieliśmy sprawdzić, jak model odtwarza ruch autobusów w całym Krakowie. Z rozkładu odtworzyliśmy plan przejazdów na jedną dobę, uwzględniając też pojazdy, które w ciągu dnia zmieniają linię. Następnie zestawiliśmy pozycje autobusów z symulacji i z GPS o tej samej porze.

Symulacja zdarzeń dyskretnych (DES) objęła dobę obsługi 6 listopada 2026 r., **158 linii i 10 292 kursy** w 572 obiegach pojazdów. Obieg łączy kolejne kursy zaplanowane dla tego samego pojazdu. Dzięki temu model może przenieść opóźnienie z końca jednego kursu na początek następnego. W scenie miejskiej koła oznaczają obserwacje GPS, a romby pozycje z symulacji. Obie warstwy mają wspólny zegar.

Indywidualne parametry dopasowaliśmy dla **148 linii**. Każde indywidualne dopasowanie obejmuje **8 parametrów**:

- **Dryf w szczycie porannym [s/min]** - przeciętny przyrost lub spadek opóźnienia na minutę planowej jazdy rano.
- **Dryf w szczycie popołudniowym [s/min]** - taki sam składnik dla przejazdów w szczycie popołudniowym.
- **Dryf poza szczytem [s/min]** - taki sam składnik dla pozostałych godzin.
- **Skala szumu [s]** - określa rozmiar losowych zakłóceń czasu przejazdu pojedynczego odcinka.
- **Stopnie swobody rozkładu szumu** - wpływają na częstość bardzo dużych zakłóceń; mniejsza wartość oznacza częstsze skrajne losowania.
- **Minimalny postój między kursami [s]** - czas, który model rezerwuje po zakończeniu kursu, zanim pojazd może rozpocząć następny.
- **Średnia losowej poprawki odjazdu [s]** - środek rozkładu poprawki używanej przy wyznaczaniu początku kursu.
- **Zmienność losowej poprawki odjazdu [s]** - odchylenie standardowe tej poprawki; większa wartość oznacza większy rozrzut losowań.

Przykładowo o 11:58:04 Unity pokazało **322 autobusy na podstawie GPS i 480 w symulacji (DES)**. Większość różnicy dotyczyła postojów między kursami. Jeśli autobus kończy jeden kurs i zaczyna następny na tym samym przystanku, symulacja pokazuje go tam przez całą przerwę. W GPS widzimy go tylko wtedy, gdy mamy wystarczające dane o jego położeniu, a postój rozpoznajemy na podstawie pozycji i rozkładu. Po pominięciu autobusów oznaczonych jako stojące między kursami w obu warstwach zostało **250 w GPS i 254 w DES**.

Czasy jazdy sprawdziliśmy osobno. Porównaliśmy przejazdy między tymi samymi przystankami w tych samych kursach. W **123 450 takich porównaniach** mediana różnicy wyniosła **+13,5 s**. W około połowie porównań przejazd w symulacji trwał przynajmniej o tyle dłużej niż w obserwacjach.

### Nowy widok miasta w Unity

Przygotowaliśmy **teksturowany widok 3D Krakowa z góry**, oparty na modelu MSIP z 2023 r. Budynki mają rzeczywiste kształty i wygląd ze zdjęć, co ułatwia rozpoznawanie miejsca przejazdu. Szczegóły miasta są doczytywane przy zbliżeniu. Pokaz odtwarza istniejącą symulację z 6 listopada w oknie **07:30-08:00: 539 trajektorii autobusów na 141 liniach**. Można wybrać autobus, podświetlić jego linię, powiększyć modele i zmienić prędkość odtwarzania.

W próbie na M1 Pro mediana czasu klatki dla całego miasta wyniosła 12,4 ms, a podczas przesuwania i przybliżania 5,8 ms. Zdarzały się pojedyncze dłuższe klatki; start sceny trwa około 6 s i ma wyraźne przycięcie. Model nie obejmuje całego zasięgu tras podmiejskich. Nowy widok służy prezentacji istniejących wyników symulacji. [Scena, obsługa i ograniczenia](../../unity/UNITY_MSIP_CITY.md).

## 2. Jak dokładnie DES, rozkład i pozostałe modele odtwarzają przyjazdy?

Porównaliśmy pięć sposobów wyznaczania czasów przyjazdu: pełny DES, DES bez zakłóceń wspólnych dla autobusów na tym samym odcinku, godziny z rozkładu, model autoregresyjny (AR), który uwzględnia wcześniejsze opóźnienie na trasie, oraz model empiryczny, który losuje zmiany opóźnień z danych kalibracyjnych. Sprawdziliśmy zarówno wynik dla całej sieci, jak i to, który model był najdokładniejszy na poszczególnych liniach.

### Porównanie całej sieci

Porównaliśmy modele na **704 844 przyjazdach z GPS** na 151 liniach z 28-30 października i 3-4 listopada 2026 r. Sprawdziliśmy też wynik po wyłączeniu zakłóceń wspólnych dla autobusów na tym samym odcinku.

| Wariant | MAE względem GPS [s] | RMSE względem GPS [s] | 90. percentyl odchylenia od planu [s] |
| --- | ---: | ---: | ---: |
| Rozkład | 312,4 | 1355,4 | 0,0 |
| AR | 324,4 | 1366,0 | 599,9 |
| Model empiryczny | 389,6 | 1387,7 | 481,3 |
| Pełny DES | 312,3 | 1353,0 | 456,3 |
| DES bez wspólnych zakłóceń | 298,7 | 1350,1 | 412,5 |
| Obserwacje GPS | - | - | 633,4 |

MAE to średnia bezwzględna różnica względem GPS. RMSE daje większą wagę dużym pomyłkom. Ostatnia kolumna podaje średnią z pięciu dobowych progów, których nie przekracza około 90% bezwzględnych odchyleń od rozkładu.

Najmniejszy MAE w tej próbie miał **DES bez wspólnych zakłóceń (298,7 s)**, o **13,8 s mniej** niż rozkład. Pełny DES uzyskał **312,3 s**, a rozkład **312,4 s**, więc ich średnie błędy były praktycznie takie same. Opisowy przedział 95% różnicy pełnego DES względem rozkładu wyniósł od -12,0 do +13,5 s. Dla wariantu bez wspólnych zakłóceń wyniósł od -25,0 do -1,5 s. Przedziały opisują pięć badanych dób. Skalę dużych odchyleń najbliżej GPS odtworzył AR (599,9 s wobec 633,4 s w GPS); oba warianty DES ją zaniżały. Wyniki przeliczymy po zamrożeniu końcowego zestawu danych.

Porównanie dotyczy pięciu dób i dziesięciu ustalonych losowań na dobę. Dodatkowa analiza 301 na większej liczbie losowań ujawniła skrajne wartości z ciężkiego ogona modelu; stabilność wyników wymaga dalszej kontroli przed końcowym przyjęciem parametrów.

**Na ilu liniach dany model był najlepszy?** Spośród 148 linii z indywidualnymi parametrami **145 ma wyniki w tych pięciu dniach oceny**. Dla każdej z nich wskazaliśmy model z najmniejszym RMSE przyjazdu względem GPS. Linie 156, 176 i 210 nie mają wyników w tej próbie i nie wchodzą do zliczenia.

W porównaniu tylko trzech modeli **DES bez wspólnych zakłóceń wygrał na 98 liniach, AR na 43, a pełny DES na 4**. Po uwzględnieniu również rozkładu i modelu empirycznego wyniki są następujące:

| Model | Liczba linii z najniższym RMSE |
| --- | ---: |
| DES bez wspólnych zakłóceń | 61 |
| Rozkład | 48 |
| AR | 30 |
| Model empiryczny | 4 |
| Pełny DES | 2 |

Najczęściej najmniejszy błąd miał DES bez wspólnych zakłóceń, ale na 48 liniach najlepszy był sam rozkład.

![Błędy przyjazdów względem GPS i duże odchylenia od planu według modelu](../../figures/m6/scheduled-refit-models.png)

### Przykłady wyników dla poszczególnych linii

Poniżej pokazujemy sześć linii jako przykłady szczegółowych wyników tej samej oceny z 28-30 października i 3-4 listopada 2026 r. Wartości oznaczają **RMSE czasu przyjazdu względem GPS w sekundach**. W obrębie każdej linii wszystkie modele oceniono na tych samych przyjazdach. Pogrubiono najniższy wynik w wierszu.

| Linia | Rozkład | Pełny DES | DES bez wspólnych zakłóceń | AR | Model empiryczny |
| --- | ---: | ---: | ---: | ---: | ---: |
| 124 | 1022,58 | 1033,46 | 1028,51 | **1016,66** | 1104,19 |
| 144 | 430,69 | 362,07 | **351,94** | 366,72 | 531,51 |
| 169 | 457,75 | 428,41 | 414,81 | **370,13** | 508,21 |
| 173 | 794,97 | 859,94 | 854,17 | **745,17** | 826,21 |
| 174 | 909,70 | 837,35 | **829,13** | 898,24 | 941,05 |
| 179 | 478,80 | 414,25 | **405,01** | 494,56 | 575,30 |

W tych przykładach AR miał najniższy RMSE na liniach **124, 169 i 173**, a DES bez wspólnych zakłóceń na **144, 174 i 179**. Na linii 179 ten wariant uzyskał **405,01 s**, wobec **478,80 s** dla rozkładu. Przykłady pokazują różnice między liniami; podsumowanie 145 linii powyżej opisuje szerszą próbę.

**Czy model działa też na innych liniach?** Na sześciu dodatkowych liniach oceniliśmy prognozy zapisane przed ich indywidualnym dopasowaniem. DES miał mniejszy błąd niż rozkład na pięciu z sześciu linii. Późniejsze lokalne dopasowanie poprawiło wynik czterech, ale pogorszyło dwóch. Większa liczba parametrów nie daje więc automatycznie dokładniejszych przyjazdów. To osobna ocena z 6, 8 i 14 października 2026 r., z trzema losowaniami.

## 3. Gdzie lokalne zakłócenie przenosi się na dalsze kursy

Wzięliśmy rozkład autobusów z **6 listopada 2026 r.** i wybraliśmy sześć ruchliwych odcinków między kolejnymi przystankami. Każdy odcinek badaliśmy osobno, tylko w kierunku wskazanym strzałką. Na przykład między **Muzeum Narodowym a Jubilatem** w badanym oknie rozkład przewidywał 35 kursów 16 linii, w tym 179.

Poniżej są linie z przejazdem zaplanowanym na danym odcinku między 16:30 a 17:00.

- **Muzeum Narodowe -> Jubilat** (35 kursów). Linie 124, 144, 164, 169, 173, 179, 194, 300, 301, 304, 310, 469, 494, 503, 513, 708.
- **Rondo Grunwaldzkie -> Konopnickiej** (24 kursy). Linie 124, 144, 164, 169, 173, 179, 194, 300, 494, 708.
- **Plac Inwalidów -> AGH / UR** (24 kursy). Linie 124, 169, 179, 192, 301, 304, 307, 469, 503, 513, 708.
- **Góra Borkowska -> Borek Fałęcki** (14 kursów). Linie 121, 175, 191, 204, 214, 215, 225, 235, 245, 254, 265, 275, 293, 475.
- **Nowy Kleparz -> Radio Kraków** (14 kursów). Linie 124, 139, 169, 179, 192, 199, 469.
- **Rondo Ofiar Katynia -> Bronowice SKA** (13 kursów). Linie 120, 173, 210, 230, 238, 248, 278, 288, 310, 572.

Na jednym odcinku naraz symulowaliśmy utrudnienie. Dla autobusów, które według rozkładu miały wjechać na ten odcinek między 16:30 a 17:00, dodaliśmy w modelu pięć minut jazdy. Dla każdego odcinka zrobiliśmy 30 prób. W każdej porównaliśmy wersję z utrudnieniem i bez niego, przy tym samym rozkładzie i tych samych losowo wygenerowanych warunkach. Kurs uznawaliśmy za dotknięty, jeśli autobus na choć jednym przystanku przyjechał co najmniej minutę później niż w wersji bez utrudnienia.

![Mapa sześciu lokalizacji oraz ranking według liczby kursów dotkniętych pośrednio](../../figures/m6/scheduled-refit-disruption-map.png)

Na odcinkach **Rondo Grunwaldzkie -> Konopnickiej** i **Plac Inwalidów -> AGH / UR** zaplanowano po 24 przejazdy w oknie zakłócenia. Mimo to opóźnienie objęło średnio **12,4 i 2,3 dalszego kursu na próbę**. Tę różnicę tworzą dalsze kursy tych samych autobusów i dostępne przerwy między nimi.

Najwięcej dalszych kursów ucierpiało po utrudnieniu na odcinku **Rondo Grunwaldzkie -> Konopnickiej**, średnio **12,4 kursu na próbę**. Dla **Muzeum Narodowego -> Jubilat** było to **11,2**; ten odcinek pokazujemy w Unity w dwóch wersjach, z utrudnieniem i bez niego. W obu wersjach autobusy mają te same trasy i kolejność kursów. Wyniki uwzględniają nowe dopasowanie z czekaniem na początku kursu i dotyczą rozkładu z 6 listopada oraz utrudnienia między 16:30 a 17:00.

## 4. Czy nowa linia ułatwiłaby dojazd do Tauron Areny?

Po poprzednim spotkaniu sprawdziliśmy pomysł uruchomienia nowej linii. Wybraliśmy trasę z pętli przy Przybyszewskiego przez **Miasteczko Studenckie AGH do TAURON Areny Kraków**. Chcieliśmy zobaczyć, czy pasażer dotarłby szybciej po dodaniu tej linii, czy po dołożeniu kursów na istniejących liniach **139 i 124**. W Unity można prześledzić trasę w obu kierunkach i zobaczyć przejazdy przy odjazdach co 15 lub 20 minut. Niebieski kolor wskazuje miejsca, w których trzeba jeszcze sprawdzić przebieg trasy lub możliwość przejazdu.

![Przebieg hipotetycznej linii w Unity](../../figures/s84/s6-widok-trasy.jpg)

![Schemat przystanków i obu kierunków](../../figures/s6/wybrana-trasa.png)

### Jak liczyliśmy dojście i przesiadki?

Czas podróży liczyliśmy od drzwi Klubu Studio do wejścia nr 1 Tauron Areny, a w drugą stronę od Areny do Klubu Studio. Żeby sprawdzić, ile zajmuje marsz, z danych OpenStreetMap zbudowaliśmy graf pieszy, czyli sieć połączonych chodników, ścieżek i przejść. Do tej sieci podłączyliśmy wejścia do obu budynków, przystanki autobusowe i perony tramwajowe. Dzięki temu program liczył marsz po ścieżkach zamiast mierzyć odległość w linii prostej. Przy sprawdzaniu dojść ważne było, po której stronie ulicy jest przystanek i na którym poziomie leży peron.

Z dwóch przystanków przy Miasteczku do Klubu Studio przyjęliśmy po około dwie minuty marszu na podstawie naszej własnej wiedzy. Z wejścia nr 1 Areny dojście prowadziliśmy chodnikiem zapisanym w OpenStreetMap. Ten sam graf pieszy i te same punkty startu i celu stosowaliśmy we wszystkich porównywanych ofertach danego dnia.

![Mapa kontrolna położenia Klubu Studio i wejścia nr 1 do Areny](../../figures/s83-inputs/wejscia-osm.png)

### Co wyszło?

Sprawdziliśmy **864 podróże** w obu kierunkach przez trzy dni, rozpoczynając je co pięć minut. Dla tej samej godziny porównywaliśmy dotychczasowy rozkład, rozkład z nową linią co 15 minut i rozkład z dodatkowymi kursami 139 i 124. Do czasu podróży wliczaliśmy marsz, czekanie, jazdę autobusem lub tramwajem i przesiadki.

- **Nowa linia** skróciła podróż względem dotychczasowej oferty w **339 z 864 przypadków (39,2%)**.
- **Dodatkowe kursy 139 i 124** skróciły podróż w **72 z 864 przypadków (8,3%)**.
- W obu wariantach środkowy wynik po uporządkowaniu zmian czasu podróży wyniósł **0 min**. Zysk zależał od godziny wyjścia.

Porównaliśmy warianty o podobnym koszcie obsługi. Nowa linia zajmowała **82,39 godziny pracy pojazdów dziennie**, a dodatkowe kursy 139 i 124 **82,86 godziny**. W obu liczbach uwzględniliśmy przerwy w obiegach.

![Koszt obsługi nowej linii i dodatkowych kursów 139 i 124 dla odjazdów co 10, 15 i 20 minut](../../figures/s6/scheduled-start-v2/koszt-oferty.png)

### Jak godzina wyjścia zmienia czas podróży?

Poniższe wykresy pokazują jeden dzień, **6 października 2026 r.**, i jeden kierunek, z Klubu Studio do wejścia nr 1 Areny. Obejmują 144 momenty wyjścia, od 07:00 do 18:55 co pięć minut, identyczne w każdym z trzech wariantów. Pierwszy wykres pokazuje całkowity czas podróży, a drugi średni czas marszu, czekania i jazdy. Tego dnia w wariancie nowej linii pasażerowie spędzali średnio mniej czasu na marszu i czekaniu, ale więcej w pojazdach.

![Porównanie całkowitego czasu podróży w zależności od godziny wyjścia](../../figures/s83/studio-arena-czas-podrozy.png)

![Średni czas marszu, czekania i jazdy w każdym wariancie](../../figures/s83/studio-arena-skladniki-czasu.png)

**Przykład podróży.** 6 października o 17:00 pasażer wychodzi z Klubu Studio, wsiada w 511 i przesiada się przy Rondzie Mogilskim. W dotychczasowym rozkładzie jedzie dalej tramwajem 49 i dochodzi z Wieczystej do wejścia Areny. W wariancie z nową linią przesiada się do nowego autobusu i wysiada bliżej wejścia, przy ul. Lema. Cała podróż skraca się z **42 min 27 s do 41 min 24 s**, mimo dłuższego czasu jazdy, bo pasażer krócej idzie i czeka. Są to czasy planowe z rozkładu

Dodatkowe wykresy pokazują czas oczekiwania przy różnej częstotliwości nowej linii oraz jego zmianę na wspólnych fragmentach tras.

![Czas oczekiwania przy różnej częstotliwości nowej linii](../../figures/s6/scheduled-start-v2/oczekiwanie-nowej-linii.png)

![Zmiana czasu oczekiwania na wspólnych fragmentach tras](../../figures/s6/scheduled-start-v2/wspolne-relacje.png)

## 5. Najbardziej spóźnione linie i próba poprawy

Z danych GPS wybraliśmy linie z największym średnim spóźnieniem. W pięciu dobach roboczych (28-30 października i 3-4 listopada 2026 r.) najwyżej znalazły się **301 - 7 min 51 s**, **204 - 7 min 20 s** i **307 - 7 min 05 s**. Każdą dobę ważyliśmy jednakowo, a przyjazdy przed czasem liczyliśmy jako zero. Linia 301 była w pierwszej dziesiątce każdego dnia.

![Trasy linii 301, 204 i 307 oraz odcinki z dużym przyrostem opóźnienia](../../figures/m6/gps-delay-map.png)

Punkty 1 i 2 wskazują odcinki 301 w Podłężu i przy Prokocimiu, punkt 3 dojazd do Wieliczki Kampusu, a punkty 4 i 5 okolice Michałowic P+R. Na 204 i 307 duże przyrosty występują przy końcu kursu, co wymaga dokładniejszego sprawdzenia dojazdów do pętli i wyznaczania momentu przyjazdu.

### Czy większy zapas oznacza wcześniejszy dojazd?

Dla linii 301 sprawdziliśmy, czy dodatkowy zapas między kursami poprawi punktualność i pozwoli pasażerom wcześniej dotrzeć do celu. Przeprowadziliśmy symulacje na trzech innych dobach (20 i 27 października oraz 6 listopada), po 30 powtórzeń. Dodaliśmy 5 minut zapasu przed wybranymi kursami zaplanowanymi między 15:00 a 19:00, przesuwając ich odjazdy oraz kolejne kursy tych samych pojazdów. Zachowaliśmy te same obiegi pojazdów. W obu wariantach autobus czeka na początku kursu co najmniej do godziny rozkładowej.

| Wariant | Średnie spóźnienie względem własnego planu [s] | Faktyczna zmiana godziny przyjazdu |
| --- | ---: | --- |
| Oryginalny rozkład | 329,3 | Punkt odniesienia |
| Zapas +5 min przez przesunięcie rozkładu | 297,8 | 3 min 48 s później |

Po przesunięciu rozkładu średnie spóźnienie względem nowego planu zmalało o około 31 s, ale autobusy przyjeżdżały średnio o 3 min 48 s później niż bez zmiany. Dodany zapas poprawił punktualność względem przesuniętego planu, lecz pasażerowie docierali później. Obie miary obejmują kursy linii 301 w całej dobie. [Wyniki i założenia](../../results/PRZELICZENIE_301.md).

Po zamrożeniu końcowego zestawu danych powtórzymy dopasowanie i eksperymenty na spójnie wybranych dniach. Zaktualizujemy wtedy wyniki, tabele i wykresy w materiale oraz sprawozdaniu.
