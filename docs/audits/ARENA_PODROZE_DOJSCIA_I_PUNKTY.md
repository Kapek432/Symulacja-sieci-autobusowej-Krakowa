# S83 - audyt źródeł pieszych i punktów podróży

Stan: 06.11.2026. To przygotowanie zadania 6 planu #83, nie zamrożenie pełnego grafu. Żaden opisany niżej wynik nie potwierdza jeszcze czasu podróży dla Krakowa. Audyt i kandydacki graf mają routing_ready=false.

## Historyczne źródła OSM

Pobrano osobne odpowiedzi Overpass dla 06, 08 i 14.10.2026 o 12:00 UTC. Wspólny bbox S W N E wynosi 50.045, 19.885, 50.095, 20.005. Obejmuje kampus, centrum i Arenę, lecz nie całe potencjalne otoczenie przesiadek w horyzoncie dwóch godzin. Zapytanie zwraca drogi highway oraz osobne węzły barier, wejść i wind. Każde pobranie zapisuje query.ql, URL, datę odczytu, rozmiar i SHA; częściowa odpowiedź z remark jest odrzucana. Surowe dane pozostają poza Gitem.

- 06.10: 38176039 bajtów, 72731 obiektów, SHA-256 a67c799373d6c79bcdd0bbff8ff6e5c97f26cd4a67b5ee05b7396ac0fec46955. Lokalny katalog s83-walking-recon-20261106-v1, plik osm-oct06.json.
- 08.10: 38216575 bajtów, 72801 obiektów, SHA-256 79176051a893156e57417244c9cebc74a180b8d826c71de770ffd9886552b48b. Katalog s83-walking-oct08-20261106-v1, plik osm.json.
- 14.10: 38297716 bajtów, 72854 obiekty, SHA-256 a59e9457a8be5e5f16bdfc7ab959d159419b83038e2c0714338776eb426f8aae. Katalog s83-walking-oct14-20261106-v1, plik osm.json.

Daty dotyczą stanu bazy OSM, nie pomiaru dostępności terenu w danej godzinie. Zapytanie nie obejmuje wszystkich rodzajów ograniczeń na samodzielnych węzłach, np. każdego access/foot bez barrier/entrance. Przed pełnym grafem trzeba rozszerzyć kontrolę tych obiektów i pokrycia; obecność krawędzi kandydackiej nie potwierdza jej dostępności.

## Reguły i wynik wstępnego audytu

Audyt scala wyłącznie te same identyfikatory węzłów OSM. Geometryczne przecięcie albo identyczne współrzędne dwóch różnych węzłów nie tworzą przejścia. Flagi foot mają pierwszeństwo przed ogólnym access; niejasne ograniczenia, obszary, warunki czasowe i nietypowe kierunki trafiają do sprawdzenia. Domyślnymi kandydatami są footway/pedestrian/steps; pozostałe drogi wymagają jawnego dopuszczenia pieszego. To konserwatywny filtr audytu, a nie pełna implementacja wszystkich prawnie dostępnych tras. [Wytyczne piesze OSM](https://wiki.openstreetmap.org/wiki/Guidelines_for_pedestrian_navigation) opisują także chodniki mapowane jako atrybut jezdni i obszary otwarte - wymagają dalszego modelowania.

Węzły barier, wejść i wind rozcinają krawędzie do osobnego sprawdzenia; nie traktujemy ich automatycznie jako przejścia. Nie wyprowadzamy też z tego wniosku, że rzeczywiste przejście nie istnieje. Nie dodano żadnego przyłączenia GTFS ani punktu podróży.

- 06.10: 32868 dróg kandydackich, 111304 węzły, 213938 skierowanych krawędzi i 11349 słabych składowych.
- 08.10: 32912 dróg, 111428 węzłów, 214174 krawędzie i 11362 składowe.
- 14.10: 32939 dróg, 111449 węzłów, 214180 krawędzi i 11378 składowych.

Duża liczba składowych nie jest wynikiem braku komunikacji między punktami. Obejmuje odizolowane fragmenty oraz skutki konserwatywnego filtra, brakującego modelowania chodników/obszarów i rozcięć przy obiektach do kontroli. Użycie takiego grafu jako gotowego baseline mogłoby sztucznie odbierać istniejące połączenia.

## Punkty i mapa kontrolna

[Klub Studio](https://www.klubstudio.pl/kontakt) podaje Budryka 4 oraz lokalizację 50°04′05,20″N, 19°54′28,89″E (50.0681111, 19.908025). Na historycznym obrysie OSM w231815725 ten punkt leży w budynku. Nie jest jeszcze poprawnym punktem startu pieszego. [Opis dostępności klubu](https://www.klubstudio.pl/o-klubie/obecnie) wskazuje dojście przy głównym wejściu od północnego zachodu, ale trzeba wybrać i sprawdzić konkretny punkt na zewnątrz; najbliższe oznaczone wejście w otoczeniu może należeć do sąsiedniego obiektu.

Dla Areny odnaleziono wejście 1: OSM n3653156391, 50.067687, 19.9905823, na obrysie budynku w292867512. [Oficjalny opis Areny](https://www.tauronarenakrakow.pl/dla-osob-z-niepelnosprawnosciami/) identyfikuje nr 1 jako wejście główne. To kandydat celu, bez deklarowania dostępności wnętrza lub wejść podczas dowolnego wydarzenia. W porównaniu trzeba ustalić zewnętrzny punkt i zweryfikować dojścia oraz poziomy.

![Mapa kontrolna lokalizacji Studio i wejścia 1 Areny](../figures/arena-journey-inputs/wejscia-osm.png)

Mapa pokazuje geometrię i źródłowe lokalizacje, nie zweryfikowaną trasę pieszą. Obrysy budynków pobrano osobno dla 06.10: 49262 bajty, SHA-256 d17a33050f8b245d02f743b6e77c8e26890765519469c56b0c0d5eb839ebdd48. Katalog danych: s83-points-recon-20261106-v1. OSM © OpenStreetMap contributors, ODbL 1.0.

## Odtworzenie

Poniższe polecenia działają z katalogu repozytorium. Fetch i audit wymagają nowego katalogu wyjścia, bez nadpisywania wcześniejszej wersji. Zestaw geodata zapewnia certifi dla pobrania HTTPS.

```bash
uv run --group geodata python tools/journeys/fetch_walk_source.py --date 2026-10-06 --bbox 50.045 19.885 50.095 20.005 --output data/processed/scenarios/s83-walking-source-nowa-wersja
uv run python tools/journeys/audit_walks.py --source data/processed/scenarios/s83-walking-recon-20261106-v1/osm-oct06.json --output data/processed/scenarios/s83-walking-audit-nowa-wersja
uv run python tools/journeys/render_walk_points.py --walking data/processed/scenarios/s83-walking-recon-20261106-v1/osm-oct06.json --buildings data/processed/scenarios/s83-points-recon-20261106-v1/buildings.json --output docs/figures/arena-journey-inputs/wejscia-osm.png
uv run pytest tests/journeys/test_walk_audit.py -q
```

Do zamknięcia etapu pozostają: rzeczywiste przyłączenia punktów/słupków, kontrola barier i poziomów (szczególnie Dworzec), model obszarów i chodników przy jezdni, pokrycie przesiadek poza obecnym bbox oraz zgodny komplet historycznych GTFS. Dopiero potem można ustawić audits.walking=true i zamrozić pełny protokół.

## Kontrola pokrycia względem znormalizowanych ofert

Porównano trzy historyczne wycinki OSM z ofertami 15-minutowymi z `s83-prepared-offers-20261106-v2`. Licznik obejmuje unikalne identyfikatory z przestrzenią nazw, użyte w co najmniej jednym kursie zapisanym w wariancie nowej linii. Obejmuje cały plan A dnia oraz M/T z horyzontu zapytań. Granice sprawdzono na współrzędnych słupków.

- 06.10: 3259 z 4036 słupków poza wycinkiem, w tym 2543 A, 519 M i 197 T.
- 08.10: 3263 z 4042 poza wycinkiem, w tym 2547 A, 519 M i 197 T.
- 14.10: 3262 z 4038 poza wycinkiem, w tym 2546 A, 519 M i 197 T.

Liczby mierzą zasięg danych względem całych ofert. Żeby wyznaczyć wymagane pokrycie dla eksperymentu, trzeba wskazać słupki możliwe do użycia w relacjach przy zadanych limitach czasu, marszu i przesiadek. Lokalna sonda `probe_point_coverage.py` znajduje się przy plikach audytu OSM z 06.10. Kandydatów wyszukano w promieniu 30 m od punktów, stosując lokalne przybliżenie odległości płaskiej.

## Sprawdzone punkty i ograniczenia przyłączeń

- Arena: wejście nr 1 (n3653156391) jest pierwszym węzłem chodnika w360765706 we wszystkich trzech zapisach OSM. Następny węzeł n3654690244 leży ok. 21,6 m od wejścia i łączy się z chodnikiem w360924306. Przyjęto go jako zewnętrzny punkt kontrolny audytu. Osiągalność w odległości do 1000 m po istniejącym grafie kandydackim wynosi odpowiednio 2082, 2082 i 2084 węzły wraz z początkiem. Samo wejście pozostaje odcięte przez ogólną regułę audytu obiektów z tagiem entrance.
- Klub Studio: n13752891115 jest wspólnym węzłem dróg pieszych w212760101 i w1502532458. Leży ok. 7,6 m od współrzędnych ze strony klubu. Użytkownik potwierdził, że węzeł (50.0681446, 19.9079321) leży na dojściu do głównego wejścia od strony Budryka. Przyjmujemy go jako wspólny punkt przy Klubie Studio dla wszystkich wariantów i obu kierunków podróży.
- Przybyszewskiego 351-01: najbliższy znaleziony węzeł pieszy n8572163080 na w1361475325 dzieli od GTFS ok. 3,9 m. Dla Placu Inwalidów 7426 jest to n2427921957 na chodniku w1024822595, ok. 11,4 m. Obydwa kandydaty mają wychodzące krawędzie w grafie we wszystkich dniach. Do przyłączenia pozostaje kontrola właściwej strony jezdni i przebiegu między punktem GTFS a chodnikiem.
- Dworzec 17840: najbliższy węzeł n2443511761, ok. 10,5 m od GTFS, należy do obszaru w603760836 na poziomie -1. W odległości ok. 11,9 m jest również węzeł n2443511763 użyty przez obszary poziomów -1 i 0. Potrzebna jest jawna trasa po właściwym poziomie oraz sprawdzenie przejścia pionowego. Odległość w rzucie nie rozstrzyga przyłączenia.

Pełny protokół pozostaje otwarty. Następny krok to uzupełnienie pokrycia dla możliwych przesiadek oraz sprawdzenie łączników na mapie i według poziomów.

## Zakres rozszerzenia wycinków OSM

Dla dziewięciu znormalizowanych ofert wyznaczono nadzbiór słupków wsiadania i wysiadania dla sześciu kierunków podróży. Przejścia między słupkami są dopuszczone, gdy dolne ograniczenie odległości mieści się w limicie marszu. Uwzględniono kolejność obsług kursu, czasy, flagi wsiadania i wysiadania oraz najwyżej dwie przesiadki. Dla każdej grupy sześciu startów użyto okna od pierwszego startu do ostatniego startu plus 120 min. Przy tym przesiewie pominięto czas marszu, bufory, łączny limit marszu i zakazy przesiadek, więc wynik może obejmować więcej słupków niż późniejszy routing.

Łącznie wyszło 1978 identyfikatorów z przestrzenią nazw, z czego 1283 leżą poza dotychczasowym wycinkiem. Kolejne 337 leży w wycinku, ale ich otoczenie wykracza poza granice. Przy planowaniu pobrań przyjęto konserwatywny bufor 1 km, odpowiadający największemu limitowi pojedynczego dojścia. W sumie rozszerzenia danych wymaga otoczenie 1620 słupków. Prostokąt obejmujący analizowane słupki z buforem ma przybliżone granice S/W/N/E 49.97145 / 19.73292 / 50.19894 / 20.23791.

`scope.json` zawiera listy słupków w podziale na dzień, wariant i kierunek oraz identyfikatory wymagające rozszerzenia pokrycia. `tiles.json` zawiera prostokąty 0,025° × 0,025° pokrywające otoczenie tych słupków, posortowane według liczby słupków w zasięgu kafelka. Pliki są w katalogu danych `s83-walk-scope-20261106-v2`. Późniejsze sprawdzanie dojść wymaga rzeczywistego grafu oraz potwierdzonych przyłączeń.

```bash
uv run python tools/journeys/audit_walk_scope.py --prepared data/processed/scenarios/s83-prepared-offers-20261106-v2 --output data/processed/scenarios/s83-walk-scope-nowa-wersja
```

## Pobieranie dodatkowych kafelków

Narzędzie `fetch_walk_tiles.py` pobiera historyczny stan OSM z godziny 12:00 UTC. Zapisuje treść zapytania i SHA każdej partii. Wznowienie sprawdza SHA i używa już zapisanych odpowiedzi. Przy HTTP 502 lub 504 dzieli wielokafelkową partię na pół i zapisuje informację o podziale. Scalenie odrzuca sprzeczne wersje tego samego elementu. Osobne źródła bazowe zachowują pokrycie wnętrza pierwotnego wycinka.

```bash
uv run --group geodata python tools/journeys/fetch_walk_tiles.py \
  --tiles data/processed/scenarios/s83-walk-scope-20261106-v2/tiles.json \
  --output data/processed/scenarios/s83-walk-tiles-20261106-v1 \
  --dates 2026-10-06 2026-10-08 2026-10-14 \
  --base 2026-10-06=data/processed/scenarios/s83-walking-recon-20261106-v1/osm-oct06.json \
  --base 2026-10-08=data/processed/scenarios/s83-walking-oct08-20261106-v1/osm.json \
  --base 2026-10-14=data/processed/scenarios/s83-walking-oct14-20261106-v1/osm.json
```

Przy przejściowym błędzie pojedynczego kafelka skrypt może wykonać dwie kolejne próby z przerwami 10 i 30 sekund, zmieniając serwer Overpass. Metadane zapisują adres serwera, który zwrócił odpowiedź. Podział partii obejmuje także przekroczenie limitu czasu odpowiedzi.

Pobrano 114 kafelków dla każdej z trzech dat. Zweryfikowano zgodność SHA i pokrycie buforów 1 km dla 1974, 1974 i 1975 słupków. Audyty grafu zwróciły odpowiednio 300 394, 300 625 i 301 014 węzłów oraz 577 570, 578 036 i 578 752 skierowanych krawędzi. Wyniki znajdują się lokalnie w `s83-walk-tiles-20261106-v1/coverage-verification.json`.

## Kandydaci do przyłączenia

`audit_walk_connections.py` zapisuje do pięciu pobliskich odcinków grafu dla każdego słupka. Odległość jest liczona od całego odcinka w lokalnym przybliżeniu płaskim. Promień 30 m ogranicza listę do ręcznego sprawdzenia i nie wyznacza dopuszczalnego dojścia. Wynik zapisuje sumy SHA zakresu i audytu grafu.

```bash
day=2026-10-06
run=data/processed/scenarios/s83-walk-tiles-20261106-v1
uv run --group geodata python tools/journeys/audit_walk_connections.py \
  --scope data/processed/scenarios/s83-walk-scope-20261106-v2/scope.json \
  --graph-audit "$run/audit-$day/audit.json" --day "$day" \
  --output "$run/connections-$day.json"
```

W promieniu 30 m co najmniej jeden odcinek znaleziono dla 1868, 1868 i 1869 słupków. Każdego dnia 106 słupków nie ma kandydata w tym promieniu. Przy Przybyszewskiego 351-01 najbliższy odcinek leży 3,66 m od słupka i należy do w923505503. Przy Placu Inwalidów 7426 jest to 1,98 m do chodnika w1024822595. Dla 17840 najbliższy odcinek w236284075 leży 12,50 m od słupka i ma `level=-1`. Przyłączenie Dworca wymaga potwierdzenia poziomu peronu i przebiegu przejścia pionowego.

Sprawdzono osiągalność po grafie w limicie 1 km. Od punktu przy Klubie Studio można dojść do 401 węzłów w każdym dniu, a od zewnętrznego punktu Areny do 2081, 2081 i 2083 węzłów. Liczby obejmują węzeł startowy. Do próby porównania podróży pozostają jawne dojścia do wejścia Areny, słupków i przesiadek oraz kontrola strony jezdni i poziomów.

## Próba Klub Studio - Arena dla 06.10

Uruchomiono 18 zapytań: trzy warianty oferty, dwa kierunki i godziny 08:00, 12:00 oraz 17:00. Skrypt `tools/journeys/smoke_walk_comparison.py` przyłączył wejście nr 1 Areny po chodniku w360765706 i testowo dodał 1557 słupków do najbliższych odcinków w granicy 5 m. Takie przyłączenia wymagają osobnego sprawdzenia poziomu, strony ulicy i przejść. Słupek Dworca 17840 pozostawiono bez łącznika. Wynik z identyfikatorami i SHA wejść zapisano lokalnie w `s83-walk-tiles-20261106-v1/smoke-studio-arena.json`.

Wszystkie 18 zapytań zwróciło `no_connection` na próbnym grafie. W limicie 1 km wejście Areny ma sześć osiągalnych słupków w obu kierunkach, w tym A:11515 i A:11516. Punkt przy Studio nie ma żadnego w obu kierunkach, mimo że słupki Miasteczka Studenckiego i Kawiorów mają pobliskie odcinki. W pierwszej kolejności trzeba sprawdzić ciągłość dojścia od wejścia Studio do chodników obsługujących te słupki. Próba lokalizuje brak w grafie i nie dostarcza czasów podróży.

Po potwierdzeniu przez użytkownika przyjęto szacunkowo 120 s w każdym kierunku między Studio a dwoma słupkami Miasteczka Studenckiego obsługiwanymi przez projektowaną linię (A:10064 i A:10065). Te same współrzędne w rozkładzie Mobilis mają M:2235 i M:2234. Wspólne założenie we wszystkich wariantach odpowiada 156 m przy prędkości 1,3 m/s. Pełne rozbicie czasów zapisano lokalnie w `s83-walk-tiles-20261106-v1/smoke-studio-arena-2min.json`.

Router zwrócił trasy dla wszystkich 18 zapytań. Nowa linia skróciła podróż w trzech z sześciu porównań z wariantem bazowym: o 60 s w obu kierunkach przy wyjściu o 12:00 oraz o 62,23 s w kierunku Areny o 17:00. W pozostałych porównaniach czasy były równe. Wzmocnienie dało te same czasy co wariant bazowy we wszystkich sześciu przypadkach. Wynik dotyczy próbnego grafu i trzech godzin jednego dnia.

## Próba trzech relacji i trzech dat

Skrypt próbny uruchomiono z `--controls` dla 06, 08 i 14.10. Relacje Studio, Przybyszewskiego A:7423 i Plac Inwalidów A:7426 z Areną sprawdzono w obu kierunkach przy wyjściu o 08:00, 12:00 i 17:00. Każdy dzień korzystał ze swojego audytu grafu i swojej oferty. Wszystkie 162 zapytania zwróciły trasy, a suma marszu, oczekiwania i jazdy zgadzała się z czasem całej podróży.

Nowa linia skróciła czas w 9 z 18 przypadków dla Studio i w 6 z 18 dla Przybyszewskiego. Największa różnica w próbie wyniosła 231,17 s. Dla Placu Inwalidów wszystkie czasy były równe bazowym. Wzmocnienie istniejących linii dało czasy równe bazowym w całej próbie. To wyniki dla trzech godzin i próbnych przyłączeń.

Wyniki są w lokalnych plikach `smoke-controls-2026-10-DD.json` przy audycie kafelków. Lista `smoke-controls-attachment-review.json` wskazuje 35 kombinacji słupka i odcinka przy końcach dojść użytych w znalezionych trasach. Dla pierwszej próby Studio - Arena odtworzono po grafie długość wszystkich 10 różnych skierowanych dojść. Kontrola listy służy sprawdzeniu znalezionych tras. Pełny przebieg nadal wymaga sprawdzenia również dojść, które mogłyby udostępnić szybszą trasę, oraz jawnego rozstrzygnięcia słupka Dworca 17840.

## Kontrola geometrii użytych przyłączeń

`tools/journeys/review_walk_connections.py` odtworzył 35 krótkich łączników w każdym historycznym wycinku. Każdy kończy się na odcinku `footway` lub `path`. Żaden nie przecina osi innej jezdni z badanego zestawu ani nie trafia na odcinek z jawnym tagiem poziomu, mostu, tunelu lub wnętrza. Raporty `attachment-geometry-2026-10-DD.json` zawierają końce łączników, identyfikatory dróg i ich tagi. Wynik jest kontrolą geometrii OSM. Przyłączenia zachowują status do sprawdzenia, ponieważ osie jezdni nie opisują krawężników, barierek, torów ani pełnego obrysu peronu.

Te same 106 słupków nie mają kandydata w promieniu 30 m we wszystkich dniach. Zestawiono je według wystąpień w przesiewie relacji i ofert w pliku `missing-connection-priority.json`. 26 słupków występuje we wszystkich sześciu kierunkach. W przesiewie dla Studio pojawia się 52 w stronę Areny i 49 w stronę Studia. Obecność w tym przesiewie wskazuje potencjalne użycie. Przesiew korzysta z dolnych ograniczeń odległości i pomija część ograniczeń czasowych, więc nie potwierdza, że którykolwiek z tych słupków skróci podróż.

## Dworzec Główny Wschód 17840

W trzech historycznych wycinkach punkt GTFS 50.068480, 19.949430 jest wewnątrz peronu OSM w236284070, nazwanego Dworzec Główny Wschód 01, ze stanowiskami 1–2. Peron nie ma wspólnego węzła z drogami pieszymi. Jego obrys leży około 5,2 m od chodnika w236284075 na poziomie -1 i około 6,2 m od obszaru pieszego w236310978 na poziomie 0. Zapis OSM nie pokazuje, gdzie pasażer opuszcza tę wyspę. W pierwotnym audycie pozostawiono odcinek w236284075 bez łącznika. Kontrola obrysu i pobliskich dróg jest w `dworzec-platform-17840-review.json`.

Znormalizowana oferta bazowa z 14.10 zawiera 61 kursów linii 124 przez A:17840 i 61 przez A:12070. Dla 06 i 08.10 przez A:12070 przechodzi 61 kursów, a w drugim kierunku nie ma żadnego z tych dwóch identyfikatorów. To uzasadnia oddzielne zachowanie słupka 17840 w grafie. Lokalizację pętli 01 przy Wita Stwosza potwierdza [wykaz ZTP](https://ztp.krakow.pl/wp-content/uploads/2025/09/zarzadzenie_512025_przystanki_dostepne_tylko_dla_operatorow.pdf).

Użytkownik potwierdził bezpośrednie przejście z północnej strony wyspy 01 na sąsiedni chodnik. W grafie próbnym dodano dwukierunkowe przyłączenie A:17840 do odcinka n282679849–n3070903677 na w236284075. Długość modelowa 12,501 m wynika z rzutu punktu GTFS na odcinek. Potwierdzenie dotyczy możliwości przejścia, a odległość jest oszacowaniem z mapy. Zachowano źródłowy identyfikator słupka.

Po dodaniu dojścia powtórzono 162 zapytania próbne. Liczba zmian czasu podróży wyniosła 0, a liczba tras z etapem zaczynającym się lub kończącym przy A:17840 wyniosła 0. Wyniki znajdują się w lokalnych plikach `smoke-dworzec-2026-10-DD.json`.

## Siatka pięciominutowa na grafie próbnym

Skrypt porównania przyjmuje `--grid` i odczytuje okno wyjścia oraz krok z konfiguracji projektu. Z opcją `--controls` obejmuje sześć kierunków podróży, a `--variant` umożliwia uruchomienie oddzielnej partii. Dla jednej daty i wariantu powstają 864 zapytania, łącznie 2592 na wariant. Partia zapisuje SHA audytu grafu, dopasowań słupków i oferty oraz zachowuje status próbny. Pełna siatka na tym grafie mierzy wrażliwość na godzinę wyjścia. Do zatwierdzenia porównania nadal potrzebna jest kontrola przyłączeń i braków sieci.

```bash
date=2026-10-06
variant=baseline
data=data/processed/scenarios
run="$data/s83-walk-tiles-20261106-v1"
uv run python tools/journeys/smoke_walk_comparison.py --grid --controls \
  --day "$date" --variant "$variant" --audit "$run/audit-$date/audit.json" \
  --candidates "$run/connections-$date.json" --offers "$data/s83-prepared-offers-20261106-v2" \
  --output "$run/grid-$date-$variant.json"
```

Dla 06.10 każdy ze 106 słupków bez kandydata ma w promieniu 30 m co najmniej jeden odcinek wykluczony przez obecną politykę grafu. Najbliższy wykluczony odcinek to droga klasy tertiary dla 59 słupków, residential dla 34, service dla 9, unclassified dla 3 i path dla 1. Przy 15 słupkach najbliższa droga ma jawnie opisany chodnik przyległy. Osi drogi nie można użyć jako wspólnego chodnika dla obu stron, bo zniknęłoby ograniczenie przekraczania jezdni. Lista odcinków i tagów jest w `missing-connection-excluded-ways-2026-10-06.json`.

Dla 12 z 15 słupków z tagiem `sidewalk=left/right/both` prostopadły rzut na wnętrze odcinka wskazuje stronę zgodną z tagiem. Trzy wymagają osobnej kontroli geometrii. Zgodność strony wyznacza kolejność dalszej kontroli, ponieważ sam tag nie wskazuje połączenia chodnika z resztą grafu. Szczegóły zapisano w `missing-connection-sidewalk-side-2026-10-06.json`.

## Kontrola po przeliczeniu siatki pięciominutowej

Wszystkie dziewięć partii przeszło kontrolę sparowania. Znaleziono trasę w 7776 zapytaniach. W relacji Studio - Arena nowa linia poprawiła czas w 393 z 864 przypadków, a wzmocnienie w 90 z 864, przy tolerancji remisu 1 s. Wynik pochodzi z grafu próbnego.

W wybranych trasach użyto 68 automatycznych przyłączeń. W 393 porównaniach z poprawą w relacji Studio - Arena pojawia się 36 z nich po stronie bazowej lub po stronie nowej linii. Najczęściej są to A:11515 przy Arenie oraz A:10064 i M:2235 przy Miasteczku Studenckim. Kontrola geometrii wszystkich 68 przyłączeń w trzech datach nie wykryła przecięcia osi innej jezdni ani jawnego konfliktu poziomów. Raporty `grid-attachment-geometry-2026-10-DD.json` nie weryfikują fizycznej dostępności peronów ani przejść przez tory.

Dla 12 brakujących słupków ze zgodną stroną chodnika sprawdzono wspólne węzły dróg z aktywnym grafem. Tylko dwie z pięciu dróg mają takie węzły: Ojcowska w288574413 i Władysława Jagiełły w795748784. Wspólny węzeł leży na osi jezdni. Do dodania chodnika trzeba ustalić, po której stronie kończy się dojście do tego węzła i gdzie dopuszczone jest przejście przez jezdnię.

Uruchomiono analizę wrażliwości z `--max-offset-m 3`. Z 68 użytych wcześniej automatycznych przyłączeń 14 ma długość ponad 3 m. Eksperyment zachowuje ręcznie ustalone dojścia przy Studio, Arenie i Dworcu. Przy Przybyszewskiego punkt kontrolny A:7423 ma próbny łącznik 3,656 m, więc traci go w tym przebiegu. W przeliczeniu wszystkie trasy nadal znaleziono. Przy starcie z A:7423 router może wsiąść bezpośrednio na tym słupku, ale próg zmienia wybór dostępnych dojść do sąsiednich słupków. Wnioski o stabilności należy oprzeć na relacji Studio - Arena.

### Co zmienia próg 3 m

Dla Studio - Arena zachowały się wszystkie 393 przypadki poprawy z progu 5 m. Doszło 36 porównań, wszystkie w kierunku od Studia do Areny. W każdym z tych 36 przypadków trasa bazowa i trasa w wariancie nowej linii były przy 3 m dłuższe niż przy 5 m. Czas bazowy wzrósł mocniej. Próg 3 m zawsze usuwał z pierwotnych tras przyłączenie tramwajowe TAURON Arena Kraków Al. Pokoju T:stop_425_287119, a w 27 przypadkach także Rondo Grunwaldzkie T:stop_957_333829. Szczegóły zapisano w `grid-offset-extra-studio-gains.json`. Większa liczba popraw oznacza wrażliwość porównania na te dwa dojścia.

### Częstotliwość 10 i 20 min

Uruchomiono przygotowanie ofert z przypiętych planów S6 dla odstępów 600 i 1200 s. Każde przeliczenie używa tego samego grafu próbnego z progiem 5 m i tej samej siatki co przebieg 15 min. Przed użyciem wspólnego wyniku bazowego proces porównuje bajtowo ofertę bazową z wcześniej użytym plikiem. Zestawienia planowego czasu będą zapisane oddzielnie dla każdego odstępu. Ich interpretacja wymaga sprawdzenia budżetów zajętości w manifestach ofert.

Dla T:stop_957_333829 we wszystkich trzech wycinkach bliższy obrys należy do peronu Rondo Grunwaldzkie 02 (w216211345, 1,69 m od punktu GTFS). Przeciwległy peron 01 (w216211346) leży 5,23 m od punktu. Odcinek pieszy w548220353 użyty przez łącznik ma dwa wspólne węzły z peronem 02, n2255635794 i n2255635802. To potwierdza powiązanie odcinka z właściwym obrysem i przemawia za zachowaniem połączenia przy kontroli grafu. W promieniu 30 m od T:stop_425_287119 nie ma w pobranych wycinkach obrysu z tagiem `highway=platform`. Połączenie tego słupka z chodnikiem w418676443 wymaga innego źródła.

## Wynik porównania częstotliwości na grafie próbnym

Dla każdego odstępu 10, 15 i 20 min porównano 2592 identyczne godziny wyjścia i kierunki w każdym wariancie. Wszystkie zapytania zwróciły trasy. W relacji głównej Studio - Arena przypadek oznacza jedną z 864 kombinacji daty, kierunku i godziny. Poprawa oznacza skrócenie podróży o więcej niż 1 s względem obecnej siatki.

- Co 10 min. Nowa linia skraca podróż w 399 z 864 przypadków (46,2%), a wzmocnienie w 261 (30,2%). Mediany skrócenia w przypadkach poprawy wynoszą odpowiednio 4 i 7 min. Budżety dzienne to 118,25 i 117,43 godziny zajęcia pojazdów.
- Co 15 min. Nowa linia skraca podróż w 393 z 864 przypadków (45,5%), a wzmocnienie w 90 (10,4%). Mediany skrócenia w przypadkach poprawy wynoszą odpowiednio 3 i 7 min. Budżety dzienne to 82,39 i 82,86 godziny zajęcia pojazdów.
- Co 20 min. Nowa linia skraca podróż w 186 z 864 przypadków (21,5%), a wzmocnienie w 102 (11,8%). Mediany skrócenia w przypadkach poprawy wynoszą odpowiednio 2 min 46 s i 7 min. Budżety dzienne to 69,95 i 71,06 godziny zajęcia pojazdów.

Dla każdego odstępu różnica budżetów nowej linii i wzmocnienia mieści się w tolerancji 5%. Przy wszystkich częstotliwościach mediana zmiany dla całej siatki relacji głównej wynosi zero w obu wariantach. Większa liczba popraw przy nowej linii współwystępuje z mniejszą medianą skrócenia w grupie przypadków poprawy. Te grupy obejmują różne zapytania. Porównanie różnych odstępów zmienia również nakład godzin pracy pojazdów i fazę odjazdów.

Zestawienia i sumy kontrolne są w lokalnych plikach `grid-headway-600-summary.csv/json`, `grid-summary.csv/json` i `grid-headway-1200-summary.csv/json` w katalogu wyników audytu. Raport dotyczy zaplanowanych czasów na grafie próbnym. Kontrola dojść, które mogłyby udostępnić szybsze trasy, nadal warunkuje oznaczenie grafu jako gotowego.

### Korekta peronu 01 przy al. Pokoju

Węższe zapytania historyczne Overpass przekroczyły limit czasu, a jedna odpowiedź miała status 429. W bezpośrednim API OSM znaleziono peron 112-01 jako w158256303 v14 (`railway=platform`, `public_transport=platform`), zapisany 24.09.2026. Poprzednie zapytanie pobierało obrysy peronów tylko wtedy, gdy miały tag `highway`. Bieżące wersje obrysu i jego węzłów są starsze niż badane daty. Wspólny węzeł n4190339232 łączy obrys z chodnikiem w418676443. W każdym z trzech archiwów GTFS słupek T:stop_425_287119 ma kod 112-01. [Peron w OpenStreetMap](https://www.openstreetmap.org/way/158256303/history).

Punkt GTFS leży poza obrysem. Odcinek z punktu GTFS do rzutu na chodnik ma 3,981 m i przecina oś toru w459842438. Jego koniec znajduje się wewnątrz właściwego peronu 01. W skrypcie położenie punktu wsiadania utożsamiono z tym rzutem na peron, z zerową długością technicznego połączenia. Router korzysta z rzeczywistych krawędzi chodnika i nie traktuje przesunięcia punktu GTFS jako marszu przez tory. Peron pozostaje dostępny w próbach z oboma progami automatycznego przyłączenia.

Źródło geometrii zapisano lokalnie w `s83-arena-platform-20261107-v1/current-osm.json`, SHA256 `e856cafdb6e60d9a06c58a30ed0a0dd774c0cb9e8f26305b3f08e437c4c11669`. Zestawienie częstotliwości powyżej pochodzi z grafu sprzed tej korekty. Powtórzenie obliczeń zapisuje wyniki w podkatalogu `arena-platform-corrected`.

### Kontrola torów przy pozostałych peronach

W bezpośrednim API OSM sprawdzono 18 tramwajowych słupków użytych w siatce przed korektą. Dla każdego zapisano lokalny wycinek obejmujący tory i obrysy peronów. Sześć prostych przyłączeń między punktem GTFS a rzutem na chodnik przecinało oś toru. We wszystkich sześciu przypadkach rzut leży we właściwym obrysie peronu według kodu i nazwy. Wersje obrysów i ich węzłów poprzedzają badane dni. Dotyczy to Areny al. Pokoju 01, Ronda Grunwaldzkiego 02, Jubilata 02, Gałczyńskiego 01 i 02 oraz Uniwersytetu Ekonomicznego 02. W wersji próbnej v2 punkty wsiadania umieszczono na peronach, a przesunięć z GTFS nie dolicza się do marszu.

Dla Politechniki T:stop_189_7349 kod GTFS 839-04 wskazuje numer 04. Najbliższy kandydat leży w obrysie naziemnego peronu 02, a w OSM peron 04 jest w tunelu na warstwie -2. Do ustalenia pozostaje, czy kod w archiwum dotyczył naziemnego stanowiska po zmianie numeracji. W wersji v2 zachowano kursy i identyfikator GTFS, ale odłączono niepotwierdzone dojście. Wynik nie może służyć do wniosku o braku dojazdu przez Politechnikę.

Wycinki, adresy i decyzje geometryczne zapisano w lokalnym katalogu `tram-attachment-rail-check`. Wyniki grafu próbnego z sześcioma poprawkami mają osobny katalog `platforms-v2`. Przebieg z samą poprawką Areny przerwano, żeby jego kolejne partie nie mieszały wersji grafu.

### Politechnika 04 i przesiew brakujących słupków

Archiwalne kursy przy T:stop_189_7349 prowadzą od Dworca Towarowego do Dworca Głównego Tunel. W trzech archiwach odcinki kształtów tras przechodzą przy długości około 19,944796. Kod 839-04 i przebieg kursów identyfikują podziemny peron w365611993. Punkt GTFS przy peronie naziemnym traktujemy jako błąd położenia punktu. Pozycję wsiadania przeniesiono do wnętrza podziemnego obrysu. Dodano dojścia 11,635 m i 11,375 m w całości wewnątrz peronu, do węzłów n3696160154 i n3696160148. Węzły łączą się z chodnikami w365611986 i w365611988 na warstwie -2, a te ze schodami. W każdym historycznym grafie sprawdzono osiągalność obu połączeń w obu kierunkach. Z tym przyłączeniem i sześcioma korektami peronowymi 162 próbne zapytania zwróciły trasy. Wyniki zapisano oddzielnie w `platforms-v3`.

Do ustalenia kolejności kontroli użyto przesiewu ograniczonego najpóźniejszym przyjazdem w każdej grupie sześciu startów na wcześniejszym grafie. Uwzględniono dolne ograniczenie czasu marszu i bufory. Przy obliczaniu dolnych ograniczeń zastosowano zapas 150 m dla dojść do punktów podróży i 30 m przy przesiadkach. Przesiew wskazał 24 z 106 brakujących słupków. To wynik dla wcześniejszego grafu i oferty 15 min. Nie stanowi dowodu kompletności poprawionego grafu.

```bash
data=data/processed/scenarios
uv run python tools/journeys/audit_walk_scope.py \
  --prepared "$data/s83-prepared-offers-20261106-v2" \
  --bound-by-grid "$data/s83-walk-tiles-20261106-v1" \
  --output "$data/s83-walk-bounded-scope-20261107-v1"
```

Bezpośrednie API OSM zwróciło obiekty przystankowe w pobliżu wszystkich 24 punktów. W promieniu 30 m samodzielne ścieżki są przy Nowolipkach, Leśmianej 01 i Węgrzcach Pętli. Ścieżki przy Leśmianej pojawiły się w bazie 20.10, po badanych dniach. Dla pozostałych stanowisk sama obecność punktu przystanku nie rozstrzyga dostępu z chodnika. Wycinki i daty są w `competitive-platform-check`.

Rozdzielenie przesiewu na pojedyncze zapytania (`--group-size 1`) usunęło z listy konkurencyjnych czasowo tras wszystkie 106 słupków bez żadnego odcinka w promieniu 30 m na wcześniejszym grafie 15 min. Pozostało 168 identyfikatorów z odcinkiem poza automatycznym progiem 5 m. Do sprawdzenia wpływu tej drugiej grupy uruchomiono osobny wariant audytu, w którym brakujące dojścia zastępuje wyłącznie optymistyczne dolne ograniczenie odległości. Wynik tej próby wskazuje możliwy wpływ braku danych i nie jest porównaniem na rzeczywistych dojściach.

Router skraca przeszukiwanie po znalezieniu pierwszego wykonalnego przyjazdu i od razu ocenia dojście do celu po ostatnim przejeździe. W porównaniu na 18 zapytaniach dla 06.10 uzyskano identyczne czasy i sekwencje etapów. W tym pomiarze czas wyszukiwania spadł z 18,88 s do 4,78 s. Pełny zestaw 890 testów przeszedł.

### Wynik po korekcie siedmiu peronów

W przebiegu `platforms-v3` ponownie policzono wszystkie trzy częstotliwości, zachowując wspólną bazę w obrębie wersji grafu. We wszystkich wariantach znaleziono trasy dla 2592 zapytań. Dla relacji Studio - Arena liczba popraw przy nowej linii i wzmocnieniu wyniosła odpowiednio 369 i 249 przy 10 min, 393 i 90 przy 15 min oraz 168 i 102 przy 20 min, na 864 zapytania. Po ponownym sprawdzeniu tras dla 15 min pozostało 61 automatycznych łączników. Wśród nich nie pojawił się żaden nowy względem siatki sprzed korekt.

Dla oferty bazowej 15 min policzono także celowo optymistyczny wariant, dopuszczając dojścia do odłączonych słupków i od nich według dolnego oszacowania odległości w linii prostej. Tych połączeń nie włączono do grafu próbnego. W relacji Studio - Arena poluzowanie może skrócić wariant bazowy w 315 z 864 zapytań. Porównanie trasy nowej linii z grafu próbnego z tym korzystnym dla bazy wariantem zachowuje 204 przypadki skrócenia. Dla wzmocnienia utrzymuje się 21 przypadków. Wynik sprawdza wrażliwość na brakujące przyłączenia przy pozostałej topologii bez zmian. Nie ogranicza wpływu ewentualnych luk między już przyłączonymi słupkami.

W optymistycznych trasach bazowych dla wszystkich relacji wystąpiło 25 odłączonych słupków. Sprawdzono ich sąsiedztwo w API OSM. Cztery tramwajowe perony mają historyczne węzły wspólne z grafem i dojście w całości w obrysie: Teatr Bagatela 02, Poczta Główna 01, Stary Kleparz 02 i Teatr Słowackiego 01. Zapisano je jako jawne dojścia i uruchomiono kolejną siatkę 15 min w `platforms-v4`. Pozostałe kandydatury zachowano w `impacted-platform-check`; w części miejsc prosta linia z punktu GTFS przecinałaby tor lub jezdnię.

### Uzupełnienie dojść dla 25 słupków z testu wpływu

Wszystkie 25 słupków występujących w szybszych trasach optymistycznych dla bazy zostało rozpatrzonych. Cztery perony dodano w `platforms-v4`. Dla 13 słupków autobusowych znaleziono fizyczne obiekty OSM opisujące wsiadanie, odrębne od punktów zatrzymania pojazdu na osi jezdni. Wybrano odcinki aktywne we wszystkich trzech historycznych grafach. W wycinkach kontrolnych łączniki od obiektów przystankowych nie przecinają osi jezdni, torów, zmapowanych barierek ani budynków. W dwóch przypadkach Bronowice SKA 06 ma tę samą nazwę i numer stanowiska, ale odmienny numer zespołu OSM i GTFS (359 i 388). Dopasowano te identyfikatory według nazwy, numeru stanowiska i współrzędnych. Ustalenia zapisano w `anchor-versions/s83_bus_anchors.yaml`.

Dla ośmiu pozostałych słupków tramwajowych zapisano jawne dojścia od wnętrza właściwego peronu w `anchor-versions/s83_platform_anchors.yaml`. Dla Teatru Bagatela 01 odtworzono wersję 17 obrysu i współrzędnych węzłów na 06 oraz 08.10 i wersję 18 na 14.10. W sześciu lokalizacjach krótki fragment poza obrysem sprawdzono na ortofotomapie i względem przeszkód OSM. Przy Dąbiu najkrótszy rzut przeciąłby ogrodzenie w1228798213, więc dojście poprowadzono do końca peronu i po oznaczonej strefie przejścia. Ortofotomapa potwierdza położenie widocznego przejścia, a data pobrania rastra nie określa daty wykonania zdjęcia. Wycinki i odczyty wersji są w `impacted-platform-check`.

```bash
date=2026-10-06
variant=baseline
data=data/processed/scenarios
run="$data/s83-walk-tiles-20261106-v1"
uv run python tools/journeys/smoke_walk_comparison.py --grid --controls \
  --day "$date" --variant "$variant" --audit "$run/audit-$date/audit.json" \
  --candidates "$run/connections-$date.json" --offers "$data/s83-prepared-offers-20261106-v2" \
  --bus-anchors "$run/anchor-versions/s83_bus_anchors.yaml" \
  --platform-anchors "$run/anchor-versions/s83_platform_anchors.yaml" \
  --output "$run/platforms-v5/grid-$date-$variant.json"
```

W teście skrajnie optymistycznym, zastępującym wszystkie epizody marszu dolnym oszacowaniem odległości, wariant bazowy i wzmocnienie poprawiły czasy dla wszystkich 864 zapytań Studio - Arena. Żaden z wyników nowej linii na grafie v4 nie był szybszy od tych oszacowań. Ten test nie rozstrzyga realnej przewagi, bo pomija topologię, jezdnie i tory. Wskazuje, dlaczego przyjęcie wspólnego modelu dojść jest istotne.

## Odbiór grafu użytego w porównaniu

Wersja `platforms-v10` zachowuje osobne sieci dla 06, 08 i 14.10. W końcowej rundzie uzupełniono Dąbie 02 i właściwy peron Politechnika 03 w tunelu, dopasowano punkt wsiadania na Lubiczu 01 do obrysu peronu i podłączono dodatkowe słupki autobusowe. Przy Życzkowskiego 02 użyto dojścia po wschodniej stronie drogi i zmapowanego przejścia w1270938245, z podniesionymi krawężnikami. Conrada 02 przypięto do chodnika od rzeczywistego punktu OSM. Na Dworcu Głównym Wschód podłączono fizyczny słupek 02 na poziomie 0. Historyczne 01 (A:8906) i 82 (A:17840) zachowują źródłowe identyfikatory i wspólną pozycję na peronie potwierdzonym przez użytkownika. Końcowe założenia są w `configs/journeys/arena_bus_anchors_v4.yaml` i `configs/journeys/arena_platform_anchors_v5.yaml`.

Sprawdzono geometrię 68 automatycznych łączników użytych w końcowej siatce. Jedyny przypadek wymagający dodatkowego rozstrzygnięcia poziomu to Rondo Młyńskie 01 w dwóch dniach. Odcinek w1558582424 i właściwy peron w1558582426 leżą na poziomie -1, a koniec przyłączenia wypada wewnątrz peronu. Brakujące przyłączenia przetestowano na wszystkich 21 unikalnych partiach po 864 zapytania. Dopuszczenie optymistycznych dojść do odłączonych słupków i od nich nie poprawiło żadnego wyniku o więcej niż 1 s. Test zachowuje pozostałą topologię i rozkłady. Stanowi odbiór grafu dla badanych relacji, dat i limitów marszu.

Surowy graf zachowuje `routing_ready=false`. Kopie przeznaczone do zamrożenia mają osobne nazwy i sumy kontrolne raportów audytu. Wspólne zapytania, godziny wsiadania oraz sekwencje etapów są sprawdzane w pełnym przebiegu. [Wyniki i zakres interpretacji](ARENA_PODROZE_WYNIKI.md)
