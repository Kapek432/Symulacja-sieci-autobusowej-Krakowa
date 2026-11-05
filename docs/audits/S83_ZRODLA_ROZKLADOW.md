# S83 - rozpoznanie historycznych źródeł rozkładów

Stan: 05.11.2026. Dotyczy #83 i wspólnego roboczego PR #81. Użytkownik wybrał zachowanie okresu S6: 06, 08 i 14.10.2026. Brakujących źródeł nie zastępujemy listopadowymi rozkładami. To rozpoznanie danych, bez implementacji wyszukiwania podróży i bez wyników korzyści pasażerskich.

## Sprawdzone źródła

Lokalne osiem archiwów autobusowych GTFS_KRK_A znajduje się w data/raw_A/static (w tym worktree jest to dowiązanie do głównego katalogu danych). Zbiór użyty przez S6 zawiera autobusy route_type=3, a nie tramwaje. Nie znaleziono lokalnych archiwów T ani M w katalogu danych głównego repozytorium. Zwykłe rekurencyjne wyszukiwanie w worktree nie przechodzi automatycznie przez dowiązanie data/raw_A; sprawdzono także katalog docelowy.

[Oficjalny katalog ZTP](https://gtfs.ztp.krakow.pl/) publikuje osobno A, M i T. Samo A+T nie jest pełnym autobusowo-tramwajowym odniesieniem, ponieważ pomija ofertę oddzielnego zestawu M. Rozpoznanie publicznego katalogu Transitland dla ztp.krakow.pl potwierdza wpisy A oraz T, ale ten konkretny rekord nie zawiera M; nie jest to dowód nieistnienia archiwum M w innych źródłach. [Rekord katalogowy](https://github.com/transitland/transitland-atlas/blob/main/feeds/ztp.krakow.pl.dmfr.json).

[Mobility Database, mdb-1270](https://mobilitydatabase.org/feeds/gtfs/mdb-1270) wskazuje historię pobrań oficjalnego T. Pobrano dwa archiwa. Sprawdzono ich CRC, obecność wymaganych tabel oraz kalendarz tygodniowy razem z wyjątkami calendar_dates. Daty pobrania archiwisty nie są traktowane jako daty ważności kursów.

- Wydanie pobrane przez archiwistę 08.10: 4877217 bajtów, SHA-256 be4d1553f48b9f474a3f79e2771b2b30f1c9e9aa9355b30cd6183fa34cb1ca89, 25 linii route_type=900, zakres calendar 08.10.2026-05.01.2027. Aktywne kursy: 06.10 - 0; 08.10 - 3710; 14.10 - 3710. [Archiwum](https://files.mobilitydatabase.org/mdb-1270/mdb-1270-202610080000/mdb-1270-202610080000.zip).
- Wydanie pobrane przez archiwistę 13.10: 4862704 bajty, SHA-256 bb4ed7a36e07d49cd72cc29a6ac5b1fff145c991ea0483b826799715b7ff801f, 25 linii route_type=900, zakres calendar 12.10.2026-09.01.2027. Aktywne kursy: 06.10 - 0; 08.10 - 0; 14.10 - 3710. [Archiwum](https://files.mobilitydatabase.org/mdb-1270/mdb-1270-202610130106/mdb-1270-202610130106.zip).

Dla 14.10 kandydatem jest późniejsze z powyższych wydań, obejmujące ten dzień; wcześniejsze wydanie z kursami aktywnymi 14.10 nie zastępuje sprawdzenia nowszej publikacji. Liczba aktywnych kursów potwierdza pokrycie dnia, ale nie jest jeszcze walidacją chronologii stop_times ani kompletności porównania. Route_type=900 trzeba rozpoznać w przyszłym importerze intermodalnym; filtrowanie wyłącznie route_type=0 pominęłoby te tramwaje. Nie zmieniono dotychczasowego importera autobusowego.

## Braki i kolejność dalszej pracy

1. Pozyskać i sprawdzić historyczny T obejmujący 06.10 oraz zestawy M dla wszystkich trzech dni. Nie zakładamy, że późniejszy plik z długim końcem kalendarza obejmuje wcześniejsze dni.
2. Sprawdzić chronologię, powiązania identyfikatorów i nakładanie zestawów A/M/T. Nie wolno usuwać różnych słupków tylko dlatego, że mają wspólną nazwę. Identyfikatory kursów i przystanków wymagają jawnej obsługi przestrzeni nazw.
3. Rozpoznać dane dojść pieszych, w tym przejścia przez bariery i dojścia do słupków. Bez tego nie deklarować czasu od drzwi do drzwi. Nie zakładać, że odległość w linii prostej jest wykonalnym dojściem.
4. Ustalić punkty i pory podróży, reguły przesiadek i wybór połączenia w protokole przed wynikami. Dopiero potem zaimplementować porównanie planowe baseline / nowa linia / wzmocnienie dawców.

Bez historycznego M wynik należałoby oznaczyć jako porównanie ograniczonej oferty, a nie całej komunikacji. Użytkownik wybrał uzupełnianie archiwów; nie uzgodniono ograniczania odniesienia ani przejścia na nowy okres. Nie uruchomiono porównania na niekompletnych danych.

## Integralność i ograniczenia rozpoznania

Pobrane pliki i metadane są poza Gitem w data/processed/scenarios/s83-source-recon-20261105-v1. Każda udana odpowiedź ma URL, czas odczytu, rozmiar i SHA; skrypt probe.py sprawdza ZIP i liczbę aktywnych kursów. Nie nadpisano źródeł ani wyników S6-v1. Pobranie strony indeksu przez urllib przekroczyło czas oczekiwania, a próba otwarcia strony w przeglądarce również się nie powiodła; opis historii pochodzi z odczytu strony przez narzędzie web, natomiast zawartość obu ZIP została sprawdzona lokalnie. Nie uznano nieudanego odczytu indeksu za brak danych historycznych.

Manifest lokalnego zestawu ma SHA-256 `cc5fb8a6cdc7e52ffe0ba886e419ee1658367ed75d003ab508defc6546d37181`. To częściowe rozpoznanie źródeł #83, nie zamrożenie kompletnego zestawu wejściowego i nie zakończenie zadania.

Dodatkowa próba adresu archiwalnego T dla 06.10 zakończyła się HTTP 403; zachowano odpowiedź błędu w metadanych, bez uznawania adresu za istniejące lub pobrane źródło. Publiczny wykaz mkuran.pl nie wskazał źródła Krakowa; to sprawdzony katalog, nie dowód braku archiwów w całym Internecie. Dalsze pozyskiwanie T06/M pozostaje otwarte.

## Pierwszy importer - sprawdzenie na rzeczywistych źródłach

load_feed z pakietu krakbus.journeys odczytał po 3710 kursów i 355 słupków z obu pobranych T w odpowiadających im dniach. Oba archiwa zawierają po 8958 obsług typu pickup/dropoff=3; zgodnie z [referencją GTFS](https://gtfs.org/documentation/schedule/reference/#stop_timestxt) oznacza to uzgodnienie z kierowcą. Domyślny import odrzuca ten przypadek, a jawne allow_driver_request=True dopuszcza obsługę przy założeniu zgłoszenia kierowcy bez dodatkowego czasu i zapisuje politykę w metadanych. Telefoniczne rezerwacje typu 2 i rozkłady frequencies nadal są odrzucane. To nie jest jeszcze pełna analiza podróży.
