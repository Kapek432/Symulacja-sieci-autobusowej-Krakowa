# S83 - projekt porównania czasu podróży

Status: zaakceptowany przez użytkownika 05.11.2026, przed implementacją. Zadanie #83, wspólna gałąź feature/75-new-line-audit i roboczy PR #81. Stan źródeł: [rozpoznanie](../../audits/ARENA_PODROZE_ZRODLA_ROZKLADOW.md). Ustalenia uliczne: [audyt #82](../../audits/ARENA_ULICE_I_KONCOWKI.md).

## Cel i uzgodniony zakres

Ustalić, czy hipotetyczna linia przez Miasteczko AGH i Arenę skraca planowy czas podróży względem istniejącej oferty oraz budżetowo porównywalnego wzmocnienia 139/124. Czas obejmuje dojścia, oczekiwanie, jazdę i przesiadki. Nie prognozujemy liczby pasażerów, zapełnienia, przychodów ani opłacalności.

Użytkownik wybrał zachowanie okresu S6 (06, 08 i 14.10.2026) i uzupełnianie archiwów. Wybrał relację główną Miasteczko AGH - wejście do Areny oraz kontrolne Przybyszewskiego - Arena i Plac Inwalidów - Arena, wszystkie w obu kierunkach. Poniższe parametry czasowe, dojścia i reguły wyboru są propozycją autora projektu, a nie wcześniej uzgodnionymi decyzjami użytkownika.

## Rozważone podejścia

1. Historyczny okres S6, uzupełniony o zgodne datą M i T: zachowuje powiązanie z wcześniejszym eksperymentem, wymaga odzyskania brakujących archiwów. Użytkownik wybrał to podejście.
2. Nowy wspólny okres wszystkich zestawów: łatwiej pozyskać komplet rozkładów, ale wymaga nowej wersji oferty we wszystkich wariantach i traci bezpośrednie odniesienie do dni S6. Użytkownik go nie wybrał.

W ramach wybranego podejścia najpierw porównanie planowe wszystkich środków. Nie mieszamy losowego DES autobusów z tramwajami uznanymi za idealnie punktualne i nie przenosimy autobusowych parametrów opóźnień na tramwaje. Ewentualna analiza niezawodności wymaga osobnego rozszerzenia protokołu.

## Wejścia i warunki uruchomienia

Dla każdego dnia potrzebny jest zweryfikowany zestaw A, M i T, z archiwalnym źródłem, SHA, datą publikacji/pobrania oraz kalendarzem i wyjątkami. A pochodzi z tego samego zamrożonego planu bazowego co S6; nie zastępujemy go późniejszą wersją. T dla 08 i 14.10 już pobrano i sprawdzono wstępnie, T dla 06.10 oraz M pozostają do uzupełnienia. Zakres kalendarza z długą datą końcową nie potwierdza wcześniejszych dni. Uwzględniamy tramwaje oznaczone route_type=900. Aktywne daty usług wybieramy dla wszystkich kursów, których czasy przecinają horyzont zapytania, także z wcześniejszych dni (np. kurs poprzedniej daty zapisany jako 31:00). Zakres potrzebnych dat wynika z czasów w źródłach, nie ze sztywnego ograniczenia do daty zapytania; zamrożenie wejść obejmuje również te daty usług.

Przed zamrożeniem trzeba sprawdzić chronologię stop_times (w tym godziny ponad 24:00), relacje kluczy, jednoznaczność kursów, zgodność strefy Europe/Warsaw i obsługę wsiadania/wysiadania. Identyfikatory wewnętrzne mają przestrzeń nazw zestawu; wspólna nazwa przystanku nie scala słupków. Fizyczne aliasy wymagają zgodnego kodu i sprawdzenia współrzędnych. Nakładanie kursów A/M rozstrzygamy jawnie przed wynikami; nie usuwamy ich przez samo podobieństwo numeru linii.

Potrzebny jest graf dojść z chodnikami, przejściami i rozdziałem poziomów. Najpierw audyt pokrycia danych pieszych; brak dojścia do platformy jest błędem wejścia wymagającym sprawdzenia, a nie automatycznym dowodem braku połączenia. Nie zastępujemy brakującej ścieżki prostym odcinkiem przez torowisko, budynek lub jezdnię. Źródła geometrii pieszej oraz ewentualna niezgodność czasu źródła zostają jawne w manifeście.

Obliczenia porównawcze odmawiają startu bez zamrożonego kompletu trzech dni, punktów, połączeń pieszych i zgodnych manifestów. Rozpoznanie i testy na małych danych mogą działać wcześniej. Nie zmniejszamy po cichu zakresu do A+T albo dwóch dni i nie zastępujemy danych październikowych listopadowymi.

## Punkty i godziny podróży - propozycja

Główny początek to publicznie dostępny punkt w głębi Miasteczka AGH, proponowane wejście do Klubu Studio od ul. Budryka, zamiast samego słupka autobusowego. Cel to konkretne publiczne wejście do Areny wskazane na oficjalnej mapie obiektu. Kontrole zaczynają się przy słupku Przybyszewskiego 351-01 i przy słupku Plac Inwalidów użytym do połączenia dawców (GTFS 7426). To kontrolowane lokalizacje, bez twierdzenia, że reprezentują rozkład mieszkań lub popytu.

Współrzędne, identyfikator wejścia Areny i przyłączenia do grafu trzeba sprawdzić na mapie i zapisać przed pierwszym porównaniem; nazwa miejsca nie wystarcza do zamrożenia. Jeden fizyczny punkt służy obu kierunkom, a wybór platformy wynika z routingu. Wybranie punktu w głębi kampusu jest propozycją projektową, do akceptacji razem z tym dokumentem.

Dla każdej z sześciu skierowanych relacji start podróży co 5 minut od 07:00 włącznie do 19:00 wyłącznie, w każdym z trzech dni: 144 chwile na kierunek i dzień, 2592 zapytania łącznie na wariant. To chwila rozpoczęcia dojścia, nie odjazdu autobusu. Kursy po 19:00 nadal mogą służyć kończeniu podróży. Horyzont wyszukiwania wynosi 120 minut od rozpoczęcia podróży; wynik bez połączenia oznacza brak w przyjętym horyzoncie i ograniczeniach, a nie nieosiągalność w całej dobie.

Proponowana prędkość marszu: 1,3 m/s, jako parametr modelu, bez twierdzenia o pomiarze populacji. Dojście początkowe i końcowe maksymalnie po 1000 m po grafie; pojedyncze dojście przesiadkowe do 600 m, suma wszystkich dojść do 2000 m. Do 2 przesiadek, czyli do 3 odcinków przejazdu. Przesiadka wymaga czasu dojścia i dodatkowych 60 s bufora modelowego, także na tym samym słupku; jawne zakazy i większe minima z transfers.txt mają pierwszeństwo. Początkowe wejście do pojazdu wymaga 30 s bufora. Bufory nie są opóźnieniami i nie wynikają z dopasowania kalibracji.

Uwzględniamy dojście wyłącznie piesze jako kandydat podróży do 2000 m. Bezpłatne pozostanie w pojeździe nie jest wnioskowane z samego block_id. Brak danych o przesiadce w pojeździe oznacza zwykłe wysiadanie i ponowne wsiadanie z regułami przesiadek.

## Warianty i reguła porównania

Pierwszy wynik główny wykorzystuje ofertę co 15 min oraz tę samą kontrolę wzmacniającą 139/124 co S6. Wariant frequent jest odniesieniem do bazowej konfiguracji DES, a nie odrębnym planem rozkładu. Trzy warianty mają ten sam pełny plan odniesienia A/M/T i identyczne punkty, graf dojść, chwile startu i ograniczenia: baseline; baseline z nową linią; baseline ze wzmocnieniem dawców. Zmienia się wyłącznie oferta wariantu. Budżet zajętych pojazdogodzin to suma po dodatkowych blokach: ostatni planowy przyjazd minus pierwszy planowy odjazd, podzielona przez 3600, wraz z przerwami między kursami, zgodnie z added_resource_hours. Dla każdego dnia zapisujemy oba budżety, różnicę bezwzględną oraz względną względem kosztu nowej linii. Kryterium porównywalności dziedziczy tolerancję S6 z konfiguracji: 5%. Przekroczenie nie jest korygowane po obejrzeniu efektów podróży: wariant ma status niezgodnego budżetu i nie służy wnioskowi o porównaniu przy zbliżonym koszcie. Nie deklarujemy idealnie identycznego kosztu ani równych pełnych kosztów finansowych.

Dodatkowe częstotliwości 10/20 min są analizą wrażliwości po wyniku głównym, na tych samych zapytaniach i z osobnym opisem budżetu. Doprecyzowanie po odczycie kodu S6: etykiety frequent/139/124 zmieniają parametry losowych opóźnień DES, ale współdzielą plan. Nie generujemy trzech pozornie różnych wyników planowych z identycznej oferty. Wrażliwość tych parametrów wymaga osobnego rozszerzenia losowego; nie wybieramy modelu po obejrzeniu efektów jako nowej podstawy.

Warstwa uliczna s6-street-v2-audit jest oddzielona od planowych czasów i identyfikatorów S6-v1: skorygowany łuk ronda nie przelicza automatycznie czasów. Wynik jest warunkowy względem odziedziczonych czasów rozkładu i założenia dopuszczalnego postoju. Historyczny słupek 17840/82 pozostaje bez zmiany; jego niepewność i przypisanie dojścia wymagają audytu przed zamrożeniem. Jeśli nie da się ustalić dojścia, nie publikujemy pełnego wyniku ukrywającego ten brak. Alternatywny słupek tworzy jawną wersję/sensytywność, bez nadpisywania S6-v1.

Wybór połączenia: najwcześniejszy czas dotarcia do celu, przy remisie mniej przesiadek, następnie krótszy łączny czas marszu, a na końcu stabilny porządek identyfikatorów połączenia. Wszystkie warianty używają jednej implementacji i tych samych reguł. Brak połączenia nie otrzymuje zera ani sztucznego czasu 120 min.

## Wyniki i ich interpretacja

Dla każdej podróży zapisujemy identyfikator relacji, dzień, chwilę startu, wariant, powodzenie, przyjazd i całkowity czas, czas marszu, oczekiwania (w tym bufory), jazdy, liczbę przesiadek oraz pełną sekwencję kursów i słupków. Suma składników musi być równa całkowitemu czasowi. Wybór nowej linii lub innej drogi jest widoczny w ścieżce, bez zakładania, że po dodaniu S6 każdy musi z niego korzystać.

Porównania są sparowane po relacji/dniu/chwili startu. Osobno raportujemy przypadki osiągalne w obu wariantach, osiągalne tylko w jednym i nieosiągalne w obu. Dla wspólnie osiągalnych: różnica czasu, mediana, p10/p90, udział szybszych/równych/wolniejszych i zmiana przesiadek. Granica równości wynosi 1 s i jest techniczną tolerancją porównania. Relacja główna i kontrole mają osobne wyniki; nie tworzymy ważonej „korzyści pasażerów” z równolicznej siatki zapytań.

Nie estymujemy przedziału Monte Carlo z deterministycznego rozkładu ani nie interpretujemy siatki godzin jako losowej próby pasażerów. Wykresy pokazują czas rozpoczęcia podróży i jego składniki, z jawnymi brakami połączeń, bez numerów issues w treści wykresu.

## Realizacja i odbiór

Nowy moduł routingu planowego pozostaje oddzielony od kalibracji i DES. Routing zachowuje niedominowane etykiety obejmujące czas przyjazdu, zużyte dojście i liczbę przejazdów; wcześniejszy przyjazd sam nie wystarcza do odrzucenia późniejszego stanu z mniejszym zużyciem tych limitów. Korzysta z istniejących parserów/czasów tam, gdzie kontrakty pasują; nie rozszerza autobusowego importera w sposób zmieniający wyniki M3/M4. Konfiguracja protokołu i manifesty są wersjonowane, surowe GTFS i duże wyniki poza Gitem. Każda partycja dzień/wariant ma SHA wejść i pozwala wznowić tylko zgodny przebieg; zmiana punktu, bufora lub źródła wymaga nowej tożsamości analizy.

Kolejność: komplet źródeł i audyt dojść; zamrożenie protokołu i punktów; importer intermodalny i routing; mały sprawdzalny przykład; pełna siatka; raport i materiały do #84. Zmiany pozostają na wspólnej gałęzi i w roboczym PR #81.

Testy mają sprawdzić: kursy z wyjątkami kalendarza, czas ponad 24:00 i kurs poprzedniej daty usług o 31:00, późniejszą etykietę stanu umożliwiającą jedyne połączenie dzięki mniejszemu zużyciu limitu marszu/przesiadek, pominięcie niedozwolonego wsiadania/wysiadania, brak teleportacji między słupkami i poziomami, przesiadkę możliwą i spóźnioną o sekundę, horyzont 120 min, brak połączenia, deterministyczny remis, sumę składników, zgodność zapytań między wariantami i niezmienione oryginalne kursy. Na małych sieciach wynik routingu należy porównać z prostym niezależnym przeglądem połączeń.

Przed raportem sprawdzić wybrane ścieżki na mapie, pokrycie źródeł i zakres oznaczeń Dworca. Wszystkie ograniczenia audytu #82 pozostają widoczne. Samo dopisanie nowej linii nie może pogorszyć najwcześniejszego przyjazdu w planowym modelu bez pojemności i bez zmiany istniejącej oferty; naruszenie tej własności jest sygnałem błędu lub niespójnego zakresu wyszukiwania.

## Przegląd projektu

Niezależny przegląd wykonawczy nie wskazał blokującej sprzeczności. Uzupełniono zachowanie wielu etykiet routingu, dokładny rachunek i próg porównywalności budżetu oraz obsługę wcześniejszych dat usług przecinających horyzont zapytania. Użytkownik zaakceptował projekt 05.11.2026; wdrożenie według osobnego planu.
