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

![Mapa kontrolna lokalizacji Studio i wejścia 1 Areny](../figures/s83-inputs/wejscia-osm.png)

Mapa pokazuje geometrię i źródłowe lokalizacje, nie zweryfikowaną trasę pieszą. Obrysy budynków pobrano osobno dla 06.10: 49262 bajty, SHA-256 d17a33050f8b245d02f743b6e77c8e26890765519469c56b0c0d5eb839ebdd48. Katalog danych: s83-points-recon-20261106-v1. OSM © OpenStreetMap contributors, ODbL 1.0.

## Odtworzenie

Poniższe polecenia działają z katalogu repozytorium. Fetch i audit wymagają nowego katalogu wyjścia, bez nadpisywania wcześniejszej wersji. Zestaw geodata zapewnia certifi dla pobrania HTTPS.

```bash
uv run --group geodata python tools/journeys/fetch_walk_source.py --date 2026-10-06 --bbox 50.045 19.885 50.095 20.005 --output data/processed/scenarios/s83-walking-source-nowa-wersja
uv run python tools/journeys/audit_walks.py --source data/processed/scenarios/s83-walking-recon-20261106-v1/osm-oct06.json --output data/processed/scenarios/s83-walking-audit-nowa-wersja
uv run python tools/journeys/render_walk_points.py --walking data/processed/scenarios/s83-walking-recon-20261106-v1/osm-oct06.json --buildings data/processed/scenarios/s83-points-recon-20261106-v1/buildings.json --output docs/figures/s83-inputs/wejscia-osm.png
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

Pierwszą partię 8 kafelków z 06.10 zweryfikowano razem z wcześniejszym wycinkiem. Audyt zwrócił 87 596 elementów źródłowych po deduplikacji, 119 023 węzły i 228 032 skierowane krawędzie. Kolejna pełna partia napotkała HTTP 502, a zapytanie do drugiego serwera HTTP 504. Dalsze pobieranie może korzystać z mniejszych partii. Po uzyskaniu manifestu całego pobrania należy ponowić audyt oddzielnie dla każdego dnia.
