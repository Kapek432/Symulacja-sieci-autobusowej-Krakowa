# Symulacja sieci autobusowej Krakowa

## Szczegółowe materiały po zamrożeniu danych

Krótki [materiał na spotkanie 27.11.2026](../spotkanie-3/README.md) zbiera zakres prac i trzy główne wnioski. Ten dokument zawiera rozwinięcie wyników i wykresy; [konspekt](KONSPEKT.md) opisuje pokaz Unity.

Od próby na linii 179 przeszliśmy do porównania modeli dla całej sieci. Parametry dopasowaliśmy na dobach CALIB, a wariant wybraliśmy na SELECT. Końcowa ocena na TEST sięga 19 listopada 2026 r. Październikowe porównanie planowych podróży do Areny korzysta z osobnych rozkładów.

## 1. Od linii 179 do całej sieci

Z rozkładu budujemy pełny plan doby i następstwo kursów tego samego pojazdu, również przy zmianie linii. DES wyznacza czasy przyjazdów i odjazdów, a Unity odtwarza zapisane trajektorie. Koła oznaczają GPS, romby DES, obie warstwy korzystają ze wspólnego zegara. Liczba widocznych pozycji nie mierzy dokładności: GPS może nie raportować autobusu podczas postoju, podczas gdy DES zachowuje przerwę w obiegu. Dokładność mierzymy na tych samych kursach i przystankach.

Sprawdziliśmy też, skąd bierze się różnica liczników. **9 listopada o 12:00** mapa pokazywała **325 pozycji GPS i 484 DES**. Po odjęciu pozycji z flagą postoju pozostało **246 i 253**. Dużą część różnicy wyjaśnia sposób odtwarzania przerw między kursami, ale podobne liczniki nie oznaczają identycznych czasów jazdy: na sparowanych odcinkach mediana różnicy DES minus GPS wyniosła +15,9 s. To ilustracja jednej doby i realizacji. [Pełny audyt](../../results/FINAL_AUDYT_LICZNIKOW.md).

![Liczniki GPS i DES oraz pozycje z flagą postoju](../../figures/final-v1/replay-counts.png)

Indywidualne parametry ma **155 linii**. Linie bez własnego dopasowania korzystają z grup. Każde dopasowanie lokalne obejmuje osiem parametrów:

- **Dryf w szczycie porannym [s/min]** - przeciętny przyrost lub spadek opóźnienia na minutę planowej jazdy rano.
- **Dryf w szczycie popołudniowym [s/min]** - taki sam składnik dla przejazdów w szczycie popołudniowym.
- **Dryf poza szczytem [s/min]** - taki sam składnik dla pozostałych godzin.
- **Skala szumu [s]** - określa rozmiar losowych zakłóceń czasu przejazdu pojedynczego odcinka.
- **Stopnie swobody rozkładu szumu** - wpływają na częstość bardzo dużych zakłóceń; mniejsza wartość oznacza częstsze skrajne losowania.
- **Minimalny postój między kursami [s]** - czas, który model rezerwuje po zakończeniu kursu, zanim pojazd może rozpocząć następny.
- **Średnia losowej poprawki odjazdu [s]** - środek rozkładu poprawki używanej przy wyznaczaniu początku kursu.
- **Zmienność losowej poprawki odjazdu [s]** - odchylenie standardowe tej poprawki; większa wartość oznacza większy rozrzut losowań.

### Widok miasta w Unity

Teksturowany model 3D MSIP z 2023 r. ułatwia rozpoznawanie trasy. Miasto doczytuje się przy zbliżeniu, można wybrać autobus, podświetlić linię, wyszukać przystanek i zmieniać prędkość odtwarzania. Poniższy obraz pokazuje warstwę miasta; sam zrzut nie dokumentuje końcowej oceny modeli.

![Widok 3D Krakowa przy Muzeum Narodowym](../../figures/msip/krakow-widok-3d.png)

## 2. Jak dokładnie modele odtwarzają przyjazdy?

Sprawdzamy sześć wariantów na tych samych przyjazdach. **Rozkład** przewiduje planową godzinę. **Pełny DES** symuluje przejazdy i przekazywanie opóźnienia przez obiegi oraz wspólne zakłócenia odcinka. **DES bez wspólnych zakłóceń** wyłącza tylko ten ostatni składnik. **DES z rozciętymi obiegami** rozpoczyna każdy kurs jako nowy łańcuch. **AR** przewiduje następne opóźnienie na podstawie poprzedniego opóźnienia wygenerowanego przez siebie; nie dostaje rzeczywistego wcześniejszego GPS z TEST. **Model empiryczny** losuje przyrosty z danych CALIB. Wszystkie warianty oceniamy bez podawania im opóźnień badanego dnia.

Zwykły TEST obejmuje **1 157 284 przyjazdy** z **10 dób: sześciu roboczych i czterech weekendowych**. Dni nietypowe 10-12 listopada oceniamy osobno. Każda prognoza jest średnią z 30 powtórzeń. Najpierw liczymy błąd dla każdej doby, a potem nadajemy dobom równe wagi. MAE opisuje przeciętną wielkość pomyłki. RMSE silniej uwzględnia duże błędy.

| Wariant | RMSE względem GPS [s] | MAE względem GPS [s] |
| --- | ---: | ---: |
| DES z rozciętymi obiegami | 229,09 | 145,74 |
| DES bez wspólnych zakłóceń | 233,14 | 149,56 |
| Pełny DES | 235,93 | 153,31 |
| AR | 247,74 | 181,52 |
| Rozkład | 257,22 | 162,39 |
| Model empiryczny | 271,43 | 179,77 |

**Wniosek:** pełny DES uzyskał niższy średni dobowy RMSE niż rozkład o 21,29 s oraz niższy MAE o 9,08 s. Przedział różnicy RMSE od -43,28 do 4,46 s obejmuje zero. W tych dniach roboczych RMSE pełnego DES wynosił 266,53 s wobec 312,71 s rozkładu. W weekendy odpowiednio 190,03 s i 173,99 s.

![RMSE modeli na zwykłych i nietypowych dobach TEST](../../figures/final-v1/test-model-comparison.png)

### Na ilu liniach każdy model ma najniższy błąd?

Sześć modeli ma wspólne wyniki dla **160 linii**. Dla każdej linii wszystkie przyjazdy mają tę samą wagę. Osobno pokazujemy 152 linie z co najmniej 200 przyjazdami w co najmniej trzech dobach. Na 42 liniach dwa najlepsze wyniki różnią się o najwyżej sekundę. Remisy dokładne: 0.

| Model | Najniższy RMSE: wszystkie 160 linii | Próba 152 linii z lepszym pokryciem |
| --- | ---: | ---: |
| AR | 60 | 60 |
| DES z rozciętymi obiegami | 28 | 24 |
| DES bez wspólnych zakłóceń | 27 | 27 |
| Pełny DES | 19 | 18 |
| Model empiryczny | 17 | 17 |
| Rozkład | 9 | 6 |

To opisowy ranking, bez potwierdzenia istotności każdej różnicy. Poniżej sześć przykładów z tej samej próby; jednostką jest RMSE w sekundach.

| Linia | Rozkład | Pełny DES | Bez wspólnych zakłóceń | Rozcięte obiegi | AR | Empiryczny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 124 | 217,30 | 195,08 | 193,42 | 194,35 | **169,61** | 295,73 |
| 144 | 336,49 | 250,91 | 249,99 | 254,30 | **242,14** | 380,66 |
| 169 | 285,70 | 296,15 | 289,94 | 279,65 | **231,02** | 297,03 |
| 173 | 377,90 | **247,22** | 249,36 | 266,99 | 287,48 | 359,51 |
| 174 | 405,19 | 342,79 | 342,18 | 341,34 | **307,71** | 392,89 |
| 179 | 302,38 | 236,45 | **235,27** | 236,56 | 240,39 | 322,93 |

Dla przyjazdów planowych między 16:00 a 16:59 RMSE pełnego DES wynosi 405,0 s, a rozkładu 511,7 s. Między 23:00 a 23:59 odpowiednio 202,6 i 121,6 s. Na błędy w tych grupach wpływa skład linii i pokrycie GPS.

![Błędy według godziny i części kursu](../../figures/final-v1/test-detailed-errors.png)

### Co sprawdziliśmy w samych danych GPS?

Dane zbieraliśmy samodzielnie, pobierając komunikaty GTFS-RT mniej więcej co pięć sekund. W zwykłym TEST znaleźliśmy 238 par, w których odtworzony odjazd wypada przed poprzednim przyjazdem. W źródłach widać między innymi zmiany etykiety kursu podczas pobytu przy terminalu. Po pominięciu obu kursów z tych par RMSE pełnego DES zmienia się z 235,93 na 235,85 s. Model i prognozy pozostają te same.

**Czy parametry przenoszą się na inne linie?** W osobnym badaniu wyłączyliśmy sześć linii ze wspólnej kalibracji. Indywidualne dopasowanie miało niższy RMSE od transferu grupowego na czterech z sześciu linii. Przedział różnicy średniego błędu między tymi wariantami obejmuje zero.

## 3. Jak jedno utrudnienie opóźnia kolejne kursy?

Na jednym odcinku naraz dodaliśmy 2, 5 albo 10 minut jazdy autobusom z planowym odjazdem między 16:30 a 17:00. Porównaliśmy każdy przebieg z symulacją bez zakłócenia przy tych samych losowaniach. Kurs zaliczyliśmy do opóźnionych, gdy co najmniej jeden przyjazd przesunął się o co najmniej minutę. Oceniliśmy 5 400 interwencji w 10 dobach.

| Odcinek, kierunek zakłócenia | Bezpośrednio opóźnione kursy | Dalsze opóźnione kursy |
| --- | ---: | ---: |
| Muzeum Narodowe -> Jubilat | 29,4 | 13,9 |
| Rondo Grunwaldzkie -> Konopnickiej | 20,8 | 12,4 |
| Plac Inwalidów -> AGH / UR | 20,8 | 5,4 |
| Rondo Ofiar Katynia -> Bronowice SKA | 11,0 | 4,7 |
| Góra Borkowska -> Borek Fałęcki | 11,0 | 3,1 |
| Nowy Kleparz -> Radio Kraków | 15,4 | 3,0 |

W tabeli pokazujemy **średnią liczbę kursów na przebieg** dla pięciominutowego zakłócenia. Najwięcej dalszych kursów opóźnia odcinek Muzeum Narodowe -> Jubilat (13,9). Przy dodaniu 10 minut największy skutek ma Rondo Grunwaldzkie -> Konopnickiej (21,1). Kolejność zależy od wielkości utrudnienia i dalszych zadań pojazdów.

![Skutki trzech dawek w sześciu lokalizacjach](../../figures/final-v1/disruptions-dose.png)

## 4. Czy nowa linia ułatwiłaby dojazd do Tauron Areny?

Po poprzednim spotkaniu sprawdziliśmy pomysł uruchomienia nowej linii. Wybraliśmy trasę z pętli przy Przybyszewskiego przez **Miasteczko Studenckie AGH do TAURON Areny Kraków**. Chcieliśmy zobaczyć, czy pasażer dotarłby szybciej po dodaniu tej linii, czy po dołożeniu kursów na istniejących liniach **139 i 124**. W Unity można prześledzić trasę w obu kierunkach i zobaczyć przejazdy przy odjazdach co 15 lub 20 minut. Niebieski kolor wskazuje miejsca, w których trzeba jeszcze sprawdzić przebieg trasy lub możliwość przejazdu.

![Przebieg hipotetycznej linii w Unity](../../figures/s84/s6-widok-trasy.jpg)

![Schemat przystanków i obu kierunków](../../figures/s6/wybrana-trasa.png)

### Jak liczyliśmy dojście i przesiadki?

Czas podróży liczyliśmy od drzwi Klubu Studio do wejścia nr 1 Tauron Areny, a w drugą stronę od Areny do Klubu Studio. Żeby sprawdzić, ile zajmuje marsz, z danych OpenStreetMap zbudowaliśmy graf pieszy, czyli sieć połączonych chodników, ścieżek i przejść. Do tej sieci podłączyliśmy wejścia do obu budynków, przystanki autobusowe i perony tramwajowe. Dzięki temu program liczył marsz po ścieżkach zamiast mierzyć odległość w linii prostej. Przy sprawdzaniu dojść ważne było, po której stronie ulicy jest przystanek i na którym poziomie leży peron.

Z dwóch przystanków przy Miasteczku do Klubu Studio przyjęliśmy po około dwie minuty marszu na podstawie naszej własnej wiedzy. Z wejścia nr 1 Areny dojście prowadziliśmy chodnikiem zapisanym w OpenStreetMap. Ten sam graf pieszy i te same punkty startu i celu stosowaliśmy we wszystkich porównywanych ofertach danego dnia.

![Mapa kontrolna położenia Klubu Studio i wejścia nr 1 do Areny](../../figures/s83-inputs/wejscia-osm.png)

### Historyczne porównanie podróży od drzwi do drzwi

To osobne studium rozkładów z **6, 8 i 14 października 2026 r.**, z dojściami i przesiadkami, bez symulowanych opóźnień. Sprawdziliśmy **864 podróże** w obu kierunkach przez trzy dni, rozpoczynając je co pięć minut. Dla tej samej godziny porównywaliśmy dotychczasowy rozkład, rozkład z nową linią co 15 minut i rozkład z dodatkowymi kursami 139 i 124. Do czasu podróży wliczaliśmy marsz, czekanie, jazdę autobusem lub tramwajem i przesiadki.

- **Nowa linia** skróciła podróż względem dotychczasowej oferty w **339 z 864 przypadków (39,2%)**.
- **Dodatkowe kursy 139 i 124** skróciły podróż w **72 z 864 przypadków (8,3%)**.
- W obu wariantach środkowy wynik po uporządkowaniu zmian czasu podróży wyniósł **0 min**. Zysk zależał od godziny wyjścia.

Porównaliśmy warianty o podobnym koszcie obsługi. Nowa linia zajmowała **82,39 godziny pracy pojazdów dziennie**, a dodatkowe kursy 139 i 124 **82,86 godziny**. W obu liczbach uwzględniliśmy przerwy w obiegach.

![Koszt obsługi nowej linii i dodatkowych kursów 139 i 124 dla odjazdów co 10, 15 i 20 minut](../../figures/s6/scheduled-start-v2/koszt-oferty.png)

### Jak godzina wyjścia zmienia czas podróży?

Poniższe wykresy pokazują jeden dzień, **6 października 2026 r.**, i jeden kierunek, z Klubu Studio do wejścia nr 1 Areny. Obejmują 144 momenty wyjścia, od 07:00 do 18:55 co pięć minut, identyczne w każdym z trzech wariantów. Pierwszy wykres pokazuje całkowity czas podróży, a drugi średni czas marszu, czekania i jazdy. Tego dnia w wariancie nowej linii pasażerowie spędzali średnio mniej czasu na marszu i czekaniu, ale więcej w pojazdach.

![Porównanie całkowitego czasu podróży w zależności od godziny wyjścia](../../figures/s83/studio-arena-czas-podrozy.png)

![Średni czas marszu, czekania i jazdy w każdym wariancie](../../figures/s83/studio-arena-skladniki-czasu.png)

**Przykład podróży.** 6 października o 17:00 pasażer wychodzi z Klubu Studio, wsiada w 511 i przesiada się przy Rondzie Mogilskim. W dotychczasowym rozkładzie jedzie dalej tramwajem 49 i dochodzi z Wieczystej do wejścia Areny. W wariancie z nową linią przesiada się do nowego autobusu i wysiada bliżej wejścia, przy ul. Lema. Cała podróż skraca się z **42 min 27 s do 41 min 24 s**, mimo dłuższego czasu jazdy, bo pasażer krócej idzie i czeka. Są to czasy planowe z rozkładu.


### Końcowa symulacja bezpośredniej oferty

W symulacji bezpośredniej oferty wykonaliśmy **3 900 przebiegów DES** w 10 zwykłych dobach TEST. Przy odjazdach nowej linii co 15 min i parametrach grupy częstych linii średnie oczekiwanie między odjazdami wynosi **7,7 min do Areny i 7,5 min w powrocie**. Miara zakłada równomierne przychodzenie między pierwszym i ostatnim dostępnym odjazdem w oknie 07:00-19:00, bez uciętych odstępów na brzegach. Nie obejmuje dojść ani przesiadek. [Definicja i pełne wyniki](../../results/FINAL_LINIA_ARENA.md).

Na odcinku Plac Inwalidów -> Arena oczekiwanie wynosi **9,7 min w ofercie bez zmian, 6,7 min z dodatkowymi kursami 139 i 124 oraz 5,5 min z nową linią**. Przy takcie 15 min nowa linia wymaga średnio **82,4 pojazdogodziny na dobę i do 7 pojazdów w szczycie**. Dodatkowe kursy 139 i 124 zajmują średnio 83,8 pojazdogodziny.

![Oczekiwanie na bezpośrednią nową linię w końcowym DES](../../figures/final-v1/arena-direct-wait.png)

## 5. Czy większy zapas oznacza wcześniejszy dojazd?

Na linii 301 dodaliśmy przerwę przed wybranymi kursami planowanymi między 15:00 a 19:00. Zmiana przesuwa rozkład tych i dalszych kursów pojazdu. Porównanie obejmuje 10 zwykłych dób TEST, po 30 sparowanych powtórzeń. Wyniki dotyczą wszystkich przyjazdów linii 301.

| Wariant | Średnie dodatnie spóźnienie wobec własnego planu [s] | Zmiana faktycznej godziny przyjazdu |
| --- | ---: | --- |
| Oryginalny plan | 110,7 | Punkt odniesienia |
| Zapas +5 min | 111,6 | Średnio 4 min 32 s później |

Po dodaniu pięciu minut zapasu autobusy przyjeżdżają średnio **4 min 32 s później**. Średnie spóźnienie względem zmienionego planu zmienia się o 0,9 s, a zajętość o 1,5 pojazdogodziny na dobę.

![Spóźnienie, faktyczny przyjazd i koszt zapasu na 301](../../figures/final-v1/buffer-301.png)

## 6. Autobus rezerwowy po incydencie

O 17:00 wybieramy jedną z trzech linii z Os. Podwawelskiego: 124, 300 lub 708. Porównujemy regułę największego przewidywanego opóźnienia i najdłuższej przewidywanej przerwy, bez wiedzy o przyszłych opóźnieniach. Jeden autobus może uzupełnić jeden odjazd.

Dla reguły najdłuższej przerwy i reakcji po 2 min największa część przerwy wokół 17:00 maleje średnio o **4 min 34 s**, a średnie oczekiwanie na trzy linie w godzinie o **4,4 s**. Badanie obejmuje odjazd z jednego terminalu.

![Reguły dysponowania rezerwą i czas reakcji](../../figures/final-v1/reserve-bus.png)

Test obejmuje doby od 7 do 19 listopada. Wyniki pokazujemy osobno dla dni roboczych, weekendów i dni nietypowych. [Źródła, polecenia i ograniczenia końcowej serii](../../results/FINAL_WYNIKI.md).
