# Symulacja sieci autobusowej Krakowa

**Wyniki po ponownym dopasowaniu DES.** Porównania modeli, zakłócenia, nową linię, rezerwę i przykład 301 przeliczono z czekaniem do rozkładowego początku kursu. Sceny porównawcze i liczniki sprawdzono w Unity. Ranking GPS i rozkładowe porównanie podróży do Areny pozostają niezależne od tej zmiany. [Stan prac](../../results/PRZELICZENIE_STARTOW_DES.md).

## Drugie spotkanie projektowe

Na poprzednim spotkaniu pokazaliśmy model propagacji opóźnień i porównanie obserwacji z symulacją na linii 179. Od tego czasu uruchomiliśmy model dla całej sieci autobusowej, porównaliśmy skutki incydentów w sześciu lokalizacjach i sprawdziliśmy pomysł nowej linii przez Miasteczko Studenckie AGH do TAURON Areny. [Materiał z poprzedniego spotkania](../2026-10-30/README.md)

## 1. Od linii 179 do całej sieci

Po próbie na linii 179 chcieliśmy sprawdzić, jak model odtwarza ruch autobusów w całym Krakowie. Z rozkładu odtworzyliśmy plan przejazdów na jedną dobę, uwzględniając też pojazdy, które w ciągu dnia zmieniają linię. Następnie zestawiliśmy pozycje autobusów z symulacji i z GPS o tej samej porze.

Symulacja zdarzeń dyskretnych (DES) objęła dobę obsługi 6 listopada 2026 r., **158 linii i 10 292 kursy** w 572 obiegach pojazdów. Obieg łączy kolejne kursy zaplanowane dla tego samego pojazdu. Dzięki temu model może przenieść opóźnienie z końca jednego kursu na początek następnego. W scenie miejskiej koła oznaczają obserwacje GPS, a romby pozycje z symulacji. Obie warstwy mają wspólny zegar. [Wyniki całej sieci](../../results/WYNIKI_M6.md)

O 11:58:04 Unity pokazało **322 autobusy na podstawie GPS i 480 w symulacji (DES)**. Większość różnicy dotyczyła postojów między kursami. Jeśli autobus kończy jeden kurs i zaczyna następny na tym samym przystanku, symulacja pokazuje go tam przez całą przerwę. W GPS widzimy go tylko wtedy, gdy mamy wystarczające dane o jego położeniu, a postój rozpoznajemy na podstawie pozycji i rozkładu. Po pominięciu autobusów oznaczonych jako stojące między kursami w obu warstwach zostało **250 w GPS i 254 w DES**.

Sprawdziliśmy też, czy wiele autobusów odpada przy dopasowaniu GPS do rozkładu. Raporty GPS z dwóch minut przed pomiarem dotyczyły **374 pojazdów**, z których **372** udało się przypisać do kursów w rozkładzie na ten dzień.

Czasy jazdy sprawdziliśmy osobno. Porównaliśmy przejazdy między tymi samymi przystankami w tych samych kursach. W **123 450 takich porównaniach** mediana różnicy wyniosła **+13,5 s**. W około połowie porównań przejazd w symulacji trwał przynajmniej o tyle dłużej niż w obserwacjach. [Audyt GPS i DES](../../results/M6_AUDYT_LICZNIKOW.md)

## 2. Jak dokładnie DES, rozkład i pozostałe modele odtwarzają przyjazdy?

Na sześciu liniach porównaliśmy cztery sposoby wyznaczania czasów przyjazdu: pełny DES, godziny z rozkładu, model autoregresyjny (AR), który uwzględnia wcześniejsze opóźnienie na trasie, oraz model empiryczny, który losuje zmiany opóźnień z danych kalibracyjnych. Wszystkie cztery oceniliśmy na tych samych przyjazdach z GPS z 6, 8 i 14 października 2026 r.

**Błąd czasu przyjazdu względem GPS (RMSE w sekundach).** Pogrubiono najniższy wynik dla każdej linii.

| Linia | Rozkład | Pełny DES | AR | Model empiryczny |
| --- | ---: | ---: | ---: | ---: |
| 124 | 240,70 | 251,02 | **193,80** | 324,88 |
| 144 | 325,93 | 247,73 | **228,83** | 399,74 |
| 169 | 309,18 | 233,07 | **188,79** | 337,12 |
| 173 | 437,38 | 418,11 | **294,46** | 446,46 |
| 174 | 347,08 | 289,53 | **287,78** | 307,34 |
| 179 | 272,20 | **195,87** | 221,88 | 326,13 |

Na pięciu z sześciu linii najmniejszy błąd miał AR. Na linii **179** wygrał pełny DES z wynikiem **196 s**, przed AR (**222 s**), rozkładem (**272 s**) i modelem empirycznym (**326 s**). Są to wartości RMSE średniej prognozy z powtórzeń.

Na korytarzu pełny DES miał mniejszy błąd niż rozkład na pięciu z sześciu linii. Na 179 RMSE spadł o 76 s (28%). Wyniki uwzględniają nowe czekanie na początku kursu.

### Porównanie całej sieci

Porównaliśmy modele na **704 844 przyjazdach z GPS** na 151 liniach z 28-30 października i 3-4 listopada 2026 r. Po poprawieniu reguły startu ponownie dopasowaliśmy DES: każdy kurs zaczyna się najwcześniej o czasie rozkładowym. Sprawdziliśmy też wynik po wyłączeniu zakłóceń wspólnych dla autobusów na tym samym odcinku.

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

![Błędy przyjazdów względem GPS i duże odchylenia od planu według modelu](../../figures/m6/scheduled-refit-models.png)

**Czy model działa też na innych liniach?** Na sześciu dodatkowych liniach oceniliśmy prognozy zapisane przed ich indywidualnym dopasowaniem. DES miał mniejszy błąd niż rozkład na pięciu z sześciu linii. Późniejsze lokalne dopasowanie poprawiło wynik czterech, ale pogorszyło dwóch. Większa liczba parametrów nie daje więc automatycznie dokładniejszych przyjazdów. Porównanie obejmuje te same trzy dni i trzy losowania. [Wyniki przenoszenia modelu](../../results/PRZENOSZENIE_DES_NA_INNE_LINIE.md).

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

## 4. Czy nowa linia ułatwiłaby dojazd do Areny?

Po poprzednim spotkaniu sprawdziliśmy pomysł uruchomienia nowej linii. Wybraliśmy trasę z pętli przy Przybyszewskiego przez **Miasteczko Studenckie AGH do TAURON Areny Kraków**. Chcieliśmy zobaczyć, czy pasażer dotarłby szybciej po dodaniu tej linii, czy po dołożeniu kursów na istniejących liniach **139 i 124**. W Unity można prześledzić trasę w obu kierunkach i zobaczyć przejazdy przy odjazdach co 15 lub 20 minut. Niebieski kolor wskazuje miejsca, w których trzeba jeszcze sprawdzić przebieg trasy lub możliwość przejazdu. [Scena Unity i opis trasy](../../unity/UNITY_S6.md)

![Przebieg hipotetycznej linii w Unity](../../figures/s84/s6-widok-trasy.jpg)

[Schemat przystanków i obu kierunków](../../figures/s6/wybrana-trasa.png)

### Jak liczyliśmy dojście i przesiadki?

Czas podróży liczyliśmy od drzwi Klubu Studio do wejścia nr 1 Areny, a w drugą stronę od Areny do Klubu Studio. Żeby sprawdzić, ile zajmuje marsz, z danych OpenStreetMap zbudowaliśmy graf pieszy, czyli sieć połączonych chodników, ścieżek i przejść. Do tej sieci podłączyliśmy wejścia do obu budynków, przystanki autobusowe i perony tramwajowe. Dzięki temu program liczył marsz po ścieżkach zamiast mierzyć odległość w linii prostej. Przy sprawdzaniu dojść ważne było, po której stronie ulicy jest przystanek i na którym poziomie leży peron.

Z dwóch przystanków przy Miasteczku do Klubu Studio przyjęliśmy po około dwie minuty marszu na podstawie lokalnego sprawdzenia. Z wejścia nr 1 Areny dojście prowadziliśmy chodnikiem zapisanym w OpenStreetMap. Ten sam graf pieszy i te same punkty startu i celu stosowaliśmy we wszystkich porównywanych ofertach danego dnia. [Jak sprawdziliśmy graf pieszy](../../audits/S83_DOJSCIA_I_PUNKTY.md#odbiór-grafu-użytego-w-porównaniu)

![Mapa kontrolna położenia Klubu Studio i wejścia nr 1 do Areny](../../figures/s83-inputs/wejscia-osm.png)

### Co wyszło?

Sprawdziliśmy **864 podróże** w obu kierunkach przez trzy dni, rozpoczynając je co pięć minut. Dla tej samej godziny porównywaliśmy dotychczasowy rozkład, rozkład z nową linią co 15 minut i rozkład z dodatkowymi kursami 139 i 124. Do czasu podróży wliczaliśmy marsz, czekanie, jazdę autobusem lub tramwajem i przesiadki. [Zakres porównania](../../audits/S83_WYNIKI.md#zakres)

- **Nowa linia** skróciła podróż względem dotychczasowej oferty w **339 z 864 przypadków (39,2%)**.
- **Dodatkowe kursy 139 i 124** skróciły podróż w **72 z 864 przypadków (8,3%)**.
- W obu wariantach środkowy wynik po uporządkowaniu zmian czasu podróży wyniósł **0 min**. Zysk zależał od godziny wyjścia.

Porównaliśmy warianty o podobnym koszcie obsługi. Nowa linia zajmowała **82,39 godziny pracy pojazdów dziennie**, a dodatkowe kursy 139 i 124 **82,86 godziny**. W obu liczbach uwzględniliśmy przerwy w obiegach.

![Koszt obsługi nowej linii i dodatkowych kursów 139 i 124 dla odjazdów co 10, 15 i 20 minut](../../figures/s6/scheduled-start-v2/koszt-oferty.png)

### Jak godzina wyjścia zmienia czas podróży?

Poniższe wykresy pokazują jeden dzień, **6 października 2026 r.**, i jeden kierunek, z Klubu Studio do wejścia nr 1 Areny. Obejmują 144 momenty wyjścia, od 07:00 do 18:55 co pięć minut, identyczne w każdym z trzech wariantów. Pierwszy wykres pokazuje całkowity czas podróży, a drugi średni czas marszu, czekania i jazdy. Tego dnia w wariancie nowej linii pasażerowie spędzali średnio mniej czasu na marszu i czekaniu, ale więcej w pojazdach.

![Porównanie całkowitego czasu podróży w zależności od godziny wyjścia](../../figures/s83/studio-arena-czas-podrozy.png)

![Średni czas marszu, czekania i jazdy w każdym wariancie](../../figures/s83/studio-arena-skladniki-czasu.png)

**Przykład podróży.** 6 października o 17:00 pasażer wychodzi z Klubu Studio, wsiada w 511 i przesiada się przy Rondzie Mogilskim. W dotychczasowym rozkładzie jedzie dalej tramwajem 49 i dochodzi z Wieczystej do wejścia Areny. W wariancie z nową linią przesiada się do nowego autobusu i wysiada bliżej wejścia, przy ul. Lema. Cała podróż skraca się z **42 min 27 s do 41 min 24 s**, mimo dłuższego czasu jazdy, bo pasażer krócej idzie i czeka. Są to czasy planowe z rozkładu. [Przebieg podróży i rozbicie czasu](../../audits/S83_WYNIKI.md#przykład-podróży)

Dodatkowe wykresy pokazują [czas oczekiwania przy różnej częstotliwości nowej linii](../../figures/s6/scheduled-start-v2/oczekiwanie-nowej-linii.png) oraz [zmianę czasu oczekiwania na wspólnych fragmentach tras](../../figures/s6/scheduled-start-v2/wspolne-relacje.png).

## 5. Najbardziej spóźnione linie i próba poprawy

Z danych GPS wybraliśmy linie z największym średnim spóźnieniem. W pięciu dobach roboczych (28-30 października i 3-4 listopada 2026 r.) najwyżej znalazły się **301 - 7 min 51 s**, **204 - 7 min 20 s** i **307 - 7 min 05 s**. Każdą dobę ważyliśmy jednakowo, a przyjazdy przed czasem liczyliśmy jako zero. Linia 301 była w pierwszej dziesiątce każdego dnia.

![Trasy linii 301, 204 i 307 oraz odcinki z dużym przyrostem opóźnienia](../../figures/m6/gps-delay-map.png)

Punkty 1 i 2 wskazują odcinki 301 w Podłężu i przy Prokocimiu, punkt 3 dojazd do Wieliczki Kampusu, a punkty 4 i 5 okolice Michałowic P+R. Na 204 i 307 duże przyrosty występują przy końcu kursu, co wymaga dokładniejszego sprawdzenia dojazdów do pętli i wyznaczania momentu przyjazdu.

### Czy większy zapas oznacza wcześniejszy dojazd?

Dla linii 301 sprawdziliśmy, czy dodatkowy zapas między kursami poprawi punktualność i pozwoli pasażerom wcześniej dotrzeć do celu. Przeprowadziliśmy symulacje na trzech innych dobach (20 i 27 października oraz 6 listopada), po 30 powtórzeń. Dodaliśmy 5 minut zapasu przed wybranymi kursami zaplanowanymi między 15:00 a 19:00, przesuwając ich odjazdy oraz kolejne kursy tych samych pojazdów. Zachowaliśmy te same obiegi pojazdów. W obu wariantach autobus czeka na początku kursu co najmniej do godziny rozkładowej.

| Wariant | Średnie spóźnienie względem własnego planu [s] | Faktyczna zmiana godziny przyjazdu |
| --- | ---: | --- |
| Oryginalny rozkład | 964,4 | Punkt odniesienia |
| Zapas +5 min przez przesunięcie rozkładu | 953,3 | 4 min 10 s później |

Po przesunięciu rozkładu średnie spóźnienie względem nowego planu zmalało o około 11 s, ale autobusy przyjeżdżały średnio o 4 min 10 s później niż bez zmiany. Lepsza punktualność względem przesuniętego planu nie oznacza wcześniejszego dojazdu. Obie miary obejmują kursy linii 301 w całej dobie.

**Ten wynik wymaga ostrożności.** W jednym z 30 powtórzeń model wylosował na pojedynczym odcinku dodatkowe ponad 41 godzin jazdy. Ten skrajny przypadek znacznie podnosi średnie; nie usuwaliśmy go z wyników. Pokazuje ograniczenie obecnego rozkładu losowych zakłóceń, które trzeba sprawdzić przed przyjęciem końcowych parametrów. [Wyniki i diagnoza](../../results/PRZELICZENIE_301.md).

### Co poprawiliśmy w modelu?

Każdy kurs DES zaczyna się teraz najwcześniej o godzinie rozkładowej. Jeśli autobus jest spóźniony, nadal musi najpierw skończyć poprzedni kurs i odbyć wymagany postój. Reguła dotyczy początku kursu; na przystankach pośrednich nie dodaliśmy czekania do rozkładu. Po tej korekcie ponownie dopasowaliśmy parametry i przeliczyliśmy prezentowane eksperymenty.

Po zamrożeniu końcowego zestawu danych powtórzymy dopasowanie i eksperymenty na spójnie wybranych dniach. Zaktualizujemy wtedy wyniki, tabele i wykresy w materiale oraz sprawozdaniu.
