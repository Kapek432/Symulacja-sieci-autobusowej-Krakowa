# S83 - rozpoznanie historycznych źródeł rozkładów

Stan: 06.11.2026. Dotyczy #83 i wspólnego roboczego PR #81. Użytkownik wybrał zachowanie okresu S6: 06, 08 i 14.10.2026. Brakujących źródeł nie zastępujemy listopadowymi rozkładami. To rozpoznanie danych. Część programowa porównania jest zaimplementowana i sprawdzona syntetycznie; pełnych wyników korzyści pasażerskich jeszcze nie ma.

## Aktualny stan po zalogowanym odczycie historii

Brak T dla 06.10 został usunięty: ZIP pobrano i sprawdzono. Dla M na 14.10 wybrano nowsze wydanie z 13.10, zamiast wcześniejszego kandydata z 08.10. T/M są dostępne dla wszystkich trzech dni S6 i przeszły jednolity import horyzontu 07:00-21:00 Europe/Warsaw. Do pełnego zamrożenia pozostają zgodność planów A i flag, przecięcie A/M, normalizacja ofert oraz zweryfikowany graf pieszy i punkty. Poniższe wcześniejsze sekcje zachowują historię rozpoznania; końcowe uzupełnienie opisuje bieżący wybór.

## Pierwsze rozpoznanie źródeł (05.11)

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

## Uzupełnienie Mobilis i stan po wdrożeniu silnika

W katalogu Mobility Database odnaleziono osobny zestaw Mobilis [mdb-2598](https://mobilitydatabase.org/feeds/gtfs/mdb-2598). Pobrano dwa archiwa z udokumentowanymi odpowiedziami HTTP 200:

- [Wydanie pobrane 05.10](https://files.mobilitydatabase.org/mdb-2598/mdb-2598-202610050002/mdb-2598-202610050002.zip): 2844421 bajtów, SHA-256 300928e446d5a8f1fd04baae12a57349f335fb5c8765345faf85ae812cebb75f. Import przecinający horyzont 06.10 00:00-23:00 UTC: 2588 kursów, 771 słupków, 0 reguł transfers.
- [Wydanie pobrane 08.10](https://files.mobilitydatabase.org/mdb-2598/mdb-2598-202610080005/mdb-2598-202610080005.zip): 2843435 bajtów, SHA-256 98015aa38c8f7d42b6630c5bc8f7317d931f639c632e58dd0b141df7d3de1f80. Import przecinający horyzont 00:00-23:00 UTC dla 08 i 14.10: po 2588 kursów, 771 słupków, 0 reguł transfers. Pokrycie 14.10 nie dowodzi, że było to najnowsze wydanie opublikowane przed tym dniem; wybór wersji wymaga jeszcze potwierdzenia historii.

Pliki, metadane odpowiedzi oraz odczyt katalogu są poza Gitem w data/processed/scenarios/s83-archive-search-20261105-v1. Wcześniejsze wzmianki o braku lokalnego M opisują stan przed tym pobraniem. Aktualnym brakiem archiwalnym pozostaje przede wszystkim T obejmujący 06.10. Publiczna specyfikacja API Mobility Database przewiduje listę historycznych datasets, ale wymaga uwierzytelnienia; próba odczytu bez niego nie dostarczyła listy. Nie uznano nieudanego dostępu za dowód nieistnienia archiwum.

Po poprawkach kontroli kalendarzy importer ponownie sprawdzono na rzeczywistych T i M. Nadal nie ma zamrożenia pełnego wejścia: do przygotowania pozostają poprawny dobór historycznych wersji A/M/T, normalizacja planów z flagami źródłowymi, punkty podróży i zweryfikowany graf dojść. Nie wolno użyć syntetycznego grafu testowego do wyniku Krakowa ani potwierdzić audytu dojść bez jego wykonania.

Liczby powyżej dotyczą jawnego horyzontu UTC, nie tylko liczby trip_id z service_date=D. Kontrolny import M dla lokalnej doby 06.10 od północy do następnej północy zwrócił 2594 realizacje przecinające ten zakres, także z sąsiednich dat usług. Pełne porównanie będzie używać horyzontu zapytań i dat usług z zamrożonego protokołu.

## Kolejne rozpoznanie 06.11

Odczyt publicznych stron przez curl zadziałał i zachowano ich treść oraz SHA w s83-archive-followup-20261106-v1. Publiczny wykaz Transitland wskazuje konkretną wersję T pobraną 06.10: SHA-1 88fc9e4f29d3c226c86269327ca5e43682465912, okno kalendarza 05.10.2026-02.01.2027. [Strona wersji](https://www.transit.land/data/feeds/f-ztp~krakow~tram/versions/88fc9e4f29d3c226c86269327ca5e43682465912). To potwierdzenie metadanych archiwum, a nie pobrany lub zwalidowany ZIP. Sam zakres kalendarza nie potwierdza jeszcze konkretnej liczby aktywnych kursów 06.10.

[Pobieranie archiwów Transitland](https://www.transit.land/data/feeds/archive) jest powiązane z uprawnieniem planu Hobbyist/Academic lub Enterprise; samo bezpłatne konto Explorer nie zapewnia pobierania historycznych plików. Mobility Database wymaga zalogowanego dostępu do dalszej historii po pierwszych dziesięciu wydaniach. Nie zakładano konta, nie kupowano planu i nie wysyłano wiadomości do dostawców. Pobranie T06 pozostaje otwarte.

Pozyskano też trzy historyczne snapshoty OSM i wykonano [wstępny audyt dojść oraz punktów](ARENA_PODROZE_DOJSCIA_I_PUNKTY.md). To osobny postęp przygotowania wejść; kandydacki graf nadal nie jest zatwierdzonym źródłem pełnego porównania.

## Pozyskane T06 i właściwa wersja M dla 14.10

Po utworzeniu przez użytkownika bezpłatnego konta w Mobility Database udało się przewinąć dalszą historię wydań w zalogowanej przeglądarce. Nie było potrzeby pobierania ani zapisywania tokenów konta. Kliknięcie pobrania zakończyło się komunikatem Done, a archiwa pobrano również pod ustalonymi publicznymi adresami do lokalnych danych projektu i sprawdzono programowo.

- [T z 06.10](https://files.mobilitydatabase.org/mdb-1270/mdb-1270-202610060118/mdb-1270-202610060118.zip): 4931176 bajtów, SHA-256 c70c93b71b51c5bb39c6da24c3d7518e6f9a7443027387e170d13fd6c39c1558. SHA-1 88fc9e4f29d3c226c86269327ca5e43682465912 jest identyczny z metadanymi wersji Transitland. CRC poprawne, calendar 05.10.2026-02.01.2027, 25 linii typu 900, 3710 aktywnych trip_id dla service_date=06.10. Import horyzontu 07:00-21:00 tego dnia zwrócił 3206 realizacji, 355 słupków i 0 reguł transfers.
- [M z 13.10](https://files.mobilitydatabase.org/mdb-2598/mdb-2598-202610130128/mdb-2598-202610130128.zip): 2702722 bajty, SHA-256 505e888d7e086433d49857dad817e45203c50e15d566710c9b8b85c0acd7b602. CRC poprawne, calendar 12.10.2026-31.01.2027, 33 linie typu 3, 2590 aktywnych trip_id dla service_date=14.10. Import 14.10 07:00-21:00 zwrócił 2064 realizacje, 767 słupków i 0 reguł transfers. Zalogowana historia wskazywała kolejno wydania 17, 13, 12, 10, 08 i 05.10; dla 14.10 właściwym wybranym kandydatem jest 13.10, nie 08.10.

Pliki, URL, czasy odczytu, SHA i wyniki walidacji zapisano poza Gitem w s83-tram-oct06-20261106-v1 oraz s83-mobilis-oct13-20261106-v1. Poprzednich pobrań ani metadanych błędnych adresów nie nadpisano. Wcześniejszy HTTP 403 dotyczył zgadywanego sufiksu 202610060000; rzeczywiste wydanie ma sufiks 202610060118.

### Wspólny wybór T/M dla okresu S6

- 06.10: T pobrane przez archiwistę 06.10 01:18 UTC; M z 05.10 00:02 UTC.
- 08.10: T z 08.10 00:00 UTC; M z 08.10 00:05 UTC.
- 14.10: T z 13.10 01:06 UTC; M z 13.10 01:28 UTC.

Wszystkie sześć kombinacji dzień/źródło sprawdzono przy allow_driver_request=True, z SHA oraz identycznym horyzontem 07:00-21:00 czasu lokalnego. Manifest wyboru pozostaje w data/processed/scenarios/s83-source-selection-20261106-v1/manifest.json. Nie jest manifestem freeze_inputs: full_comparison_ready=false, ponieważ nie zatwierdza jeszcze planów A, przecięcia A/M ani grafu pieszych. Liczby kursów w horyzoncie nie są liczbą wszystkich aktywnych kursów doby ani wynikiem podróży pasażerów.

## Znormalizowane oferty

Zapisane plany A i wybrane M/T zostały zaadaptowane do dziewięciu rzeczywistych ofert JSON. Sprawdzono wszystkie 656506 obsług bazowych A i zachowanie wariantów. Ujawniono też potrzebę jawnej definicji 17840 dla hipotetycznej linii przed 12.10. Szczegóły, liczniki, budżety i ograniczenia opisuje [audyt normalizacji](ARENA_PODROZE_NORMALIZACJA_OFERT.md). Nie jest to jeszcze pełne zamrożenie ani wynik podróży.
