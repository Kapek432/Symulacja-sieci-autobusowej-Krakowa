# Symulacja sieci autobusowej Krakowa

## Materiały na spotkanie - aktualizacja po zamrożeniu danych

Od próby na linii 179 przeszliśmy do całej sieci i spójnego porównania modeli. Zamknęliśmy zbiór na dobie obsługi 14 listopada 2026 r. Parametry dopasowaliśmy na osobnych dniach CALIB, wariant wybraliśmy na SELECT, a wyniki niżej pochodzą z TEST bez dalszego dopasowania. Wyjątkiem jest jawnie wydzielone historyczne studium planowych podróży do Areny.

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

Zwykły TEST obejmuje **524 511 przyjazdów** z **7, 8, 9, 13 i 14 listopada**, czyli dwóch dni roboczych i trzech weekendowych. Dni nietypowe 10-12 listopada oceniamy osobno. Każda prognoza jest średnią z 30 powtórzeń; najpierw liczymy błąd dobowy, a następnie nadajemy dobom równe wagi. MAE opisuje przeciętną wielkość pomyłki, RMSE mocniej uwzględnia duże błędy.

| Wariant | RMSE względem GPS [s] | MAE względem GPS [s] |
| --- | ---: | ---: |
| DES z rozciętymi obiegami | 192,39 | 125,81 |
| DES bez wspólnych zakłóceń | 200,21 | 131,67 |
| Pełny DES | 205,12 | 136,58 |
| Rozkład | 209,76 | 132,79 |
| AR | 231,36 | 174,97 |
| Model empiryczny | 234,87 | 157,03 |

**Wniosek:** pełny DES ma nieco niższy RMSE, ale wyższy MAE niż rozkład. Różnica RMSE wynosi -4,64 s, z opisowym przedziałem od -24,97 do +24,63 s. Nie potwierdza to stałej przewagi pełnego DES. W dni robocze wypada lepiej, a w weekendy gorzej od rozkładu. Prostszym wariantom DES łatwiej w tej próbie trafić w średnią godzinę przyjazdu.

![Końcowe błędy modeli według rodzaju dnia](../../figures/final-v1/test-model-comparison.png)

### Na ilu liniach każdy model ma najniższy błąd?

Sześć modeli ma wspólne wyniki dla **160 linii**. Dla każdej łączymy przyjazdy pięciu dób z równą wagą zdarzeń. To inne ważenie niż średnia dobowych miar sieci powyżej. Osobno pokazujemy 135 linii z co najmniej 200 przyjazdami i trzema dobami. Nie ma remisów numerycznych, ale na 35 liniach dwa najlepsze wyniki różnią się o najwyżej sekundę.

| Model | Najniższy RMSE: wszystkie 160 linii | Mocniej pokryta próba 135 linii |
| --- | ---: | ---: |
| DES bez wspólnych zakłóceń | 39 | 36 |
| AR | 38 | 31 |
| DES z rozciętymi obiegami | 33 | 26 |
| Model empiryczny | 22 | 20 |
| Rozkład | 17 | 13 |
| Pełny DES | 11 | 9 |

To opisowy ranking, bez potwierdzenia istotności każdej różnicy. Poniżej sześć przykładów z tej samej próby; jednostką jest RMSE w sekundach.

| Linia | Rozkład | Pełny DES | Bez wspólnych zakłóceń | Rozcięte obiegi | AR | Empiryczny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 124 | 176,29 | 157,82 | 155,80 | 157,26 | **150,95** | 263,50 |
| 144 | 274,60 | 211,71 | 209,23 | 209,39 | **198,42** | 325,23 |
| 169 | **217,00** | 265,17 | 253,51 | 240,32 | 224,73 | 232,75 |
| 173 | 262,53 | 165,72 | **164,45** | 165,04 | 203,67 | 249,40 |
| 174 | 361,83 | 296,88 | 293,13 | 294,45 | **275,53** | 362,88 |
| 179 | 227,69 | 188,84 | **183,64** | 185,05 | 218,86 | 251,67 |

Dokładność zależy też od pory dnia i miejsca w kursie. W godzinie 16 RMSE pełnego DES wynosi 298,7 s wobec 360,4 s rozkładu; w godzinie 23 jest to 206,0 wobec 115,1 s. Wzrost błędu w dalszej części kursu może wynikać także z innego składu linii i pokrycia GPS.

![Błędy według godziny i części kursu](../../figures/final-v1/test-detailed-errors.png)

### Co sprawdziliśmy w samych danych GPS?

Dane zbieraliśmy samodzielnie, pobierając komunikaty GTFS-RT mniej więcej co pięć sekund. Czasy przystankowe odtwarzamy z raportów, więc nie są bezbłędnym pomiarem. W zwykłym TEST 90 par kolejnych kursów ma niespójną chronologię końców. Audyt źródeł pokazał m.in. zmiany etykiet kursu podczas pobytu przy terminalu. Po usunięciu obu kursów tych par RMSE pełnego DES zmienia się z 205,12 na 204,95 s; ranking modeli pozostaje ten sam. Podobne przypadki występują w CALIB, więc ta kontrola nie dowodzi odporności parametrów na zmianę rekonstrukcji.

**Czy parametry przenoszą się na inne linie?** W osobnym badaniu wyłączyliśmy ze wspólnych warstw sześć linii. Indywidualne dopasowanie poprawiło wynik trzech i pogorszyło trzech względem transferu grupowego. Nie gwarantuje więc lepszych prognoz na każdej linii.

## 3. Jak jedno utrudnienie opóźnia kolejne kursy?

Na jednym odcinku naraz dodaliśmy 2, 5 albo 10 minut jazdy autobusom z rozkładowym odjazdem między 16:30 a 17:00. To symulacja utrudnienia w konkretnym miejscu, bez przesuwania rozkładu. Każdą próbę porównujemy z wersją bez utrudnienia przy tych samych losowaniach. Kurs liczymy, jeśli choć jeden przyjazd nastąpił co najmniej minutę później niż w kontroli. Pięć dób i 30 powtórzeń daje 2700 porównań interwencji.

| Odcinek, kierunek zakłócenia | Bezpośrednio opóźnione kursy | Dalsze opóźnione kursy |
| --- | ---: | ---: |
| Muzeum Narodowe -> Jubilat | 26,6 | 12,2 |
| Rondo Grunwaldzkie -> Konopnickiej | 19,2 | 10,8 |
| Plac Inwalidów -> AGH / UR | 19,2 | 5,9 |
| Rondo Ofiar Katynia -> Bronowice SKA | 10,0 | 3,4 |
| Góra Borkowska -> Borek Fałęcki | 9,4 | 2,9 |
| Nowy Kleparz -> Radio Kraków | 13,6 | 2,6 |

Tabela dotyczy **pięciominutowego utrudnienia**, a liczby oznaczają średnią liczbę kursów na próbę i dobę. Dwa odcinki z 19,2 bezpośrednimi kursami dają 10,8 i 5,9 dalszego kursu ze skutkiem. Decydują też kolejne zadania pojazdów i przerwy. Przy dawce 10 min największy skutek ma Rondo Grunwaldzkie - Konopnickiej: 18,7 dalszego kursu. Kolejność zależy więc od wielkości utrudnienia.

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

**Przykład podróży.** 6 października o 17:00 pasażer wychodzi z Klubu Studio, wsiada w 511 i przesiada się przy Rondzie Mogilskim. W dotychczasowym rozkładzie jedzie dalej tramwajem 49 i dochodzi z Wieczystej do wejścia Areny. W wariancie z nową linią przesiada się do nowego autobusu i wysiada bliżej wejścia, przy ul. Lema. Cała podróż skraca się z **42 min 27 s do 41 min 24 s**, mimo dłuższego czasu jazdy, bo pasażer krócej idzie i czeka. Są to czasy planowe z rozkładu


### Końcowa symulacja bezpośredniej oferty

Osobno od historycznych podróży przeliczyliśmy **1950 przebiegów DES** na pięciu zwykłych dobach TEST. Profile jazdy i postoju pochodzą z CALIB. Przy nowej linii co 15 min i parametrach grupy częstych linii miara oczekiwania wynosi **7,7 min do Areny i 7,5 min w powrocie**. Zakłada równomierne przychodzenie między odjazdami; nie uwzględnia dojścia, przesiadek i brzegów okna.

Na wspólnym fragmencie Plac Inwalidów -> Arena miara wynosi **10,1 min bez zmiany, 6,4 min po wzmocnieniu i 5,6 min z nową linią**. Koszt nowej linii co 15 min to średnio **82,4 pojazdogodziny na dobę i siedem pojazdów w szczycie**, wobec 84,2 pojazdogodziny wzmocnienia. To koszty końcowego DES, oddzielne od historycznego studium rozkładowego. Nie prognozujemy popytu ani zapełnienia.

![Oczekiwanie na bezpośrednią nową linię w końcowym DES](../../figures/final-v1/arena-direct-wait.png)

## 5. Czy większy zapas oznacza wcześniejszy dojazd?

Na linii 301 dodaliśmy zapas przed wybranymi kursami planowanymi między 15:00 a 19:00. Oznacza to przesunięcie ich rozkładu i dalszych kursów tego pojazdu, bez skracania jazdy. Porównanie obejmuje pięć zwykłych dób TEST i 30 sparowanych powtórzeń na dobę. Wyniki dotyczą wszystkich przyjazdów 301 w dobie.

| Wariant | Średnie dodatnie spóźnienie wobec własnego planu [s] | Zmiana faktycznej godziny przyjazdu |
| --- | ---: | --- |
| Oryginalny plan | 107,7 | Punkt odniesienia |
| Zapas +5 min | 108,7 | Średnio 4 min 36 s później |

**W tej próbie dodatkowy zapas nie poprawił punktualności i przesunął dojazd na później.** Zajętość pojazdów wzrosła o 1,2 godziny na dobę. Ocena samego spóźnienia względem zmienionego planu nie wystarcza do uzasadnienia zmiany rozkładu.

![Spóźnienie, faktyczny przyjazd i koszt zapasu na 301](../../figures/final-v1/buffer-301.png)

## 6. Autobus rezerwowy po incydencie

O 17:00 wybieramy jedną z trzech linii z Os. Podwawelskiego: 124, 300 lub 708. Porównujemy regułę największego przewidywanego opóźnienia i najdłuższej przewidywanej przerwy, bez wiedzy o przyszłych opóźnieniach. Jeden autobus może uzupełnić jeden odjazd.

Obie reguły dają podobny efekt. Dla reguły przerwy przy reakcji po 2 min największa część przerwy otaczającej 17:00 maleje średnio o **4 min 44 s**, a średnie oczekiwanie na trzy oferty w całej godzinie o **4,5 s**. Jedna dodatkowa oferta poprawia konkretną lukę, lecz słabo zmienia średnią całej godziny. Badanie nie obejmuje pełnej jazdy rezerwy ani kosztu jej dyżuru.

![Reguły dysponowania rezerwą i czas reakcji](../../figures/final-v1/reserve-bus.png)

Końcowe parametry i decyzję modelu pozostawiliśmy niezmienne po otwarciu TEST. Wyniki dotyczą krótkiego okresu: dwóch zwykłych dni roboczych, trzech weekendów oraz osobno trzech dób nietypowych. [Źródła, polecenia i ograniczenia końcowej serii](../../results/FINAL_WYNIKI.md).
