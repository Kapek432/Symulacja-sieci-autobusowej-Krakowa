# Issue #57 — teren i mapa całego Krakowa w Unity

Status: kierunek i specyfikacja zatwierdzone 21.10.2026; pełna mapa wdrożona i pokrycie potwierdzone. Cel wydajności pozostaje otwarty; wyniki i ograniczenia w [UNITY_CITY.md](../../unity/UNITY_CITY.md). Issue: [#57](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/57).

## Cel i granice

Rozszerzyć obecny fragment 1 × 1 km w scenie `BusReplayTerrain` na cały Kraków, zachowując teren NMT, ortofotomapę, styl mapy OSM, autobusy, przystanki i sterowanie replayem. Użytkownik zatwierdził wspólne kafelkowanie terenu, ortofotomapy i OSM oraz dobieranie szczegółowości do kamery. Sukcesem jest działający widok całego miasta i możliwość oglądania różnych jego części z bliska, z potwierdzonym pokryciem i zmierzonym kosztem.

Obszar oznacza miasto Kraków w granicach administracyjnych, a nie cały zasięg linii aglomeracyjnych. Prostokąt eksportu i kafelki mogą wykraczać poza granicę miasta. Budynki, nowe modele, most eksportu DES i porównanie obs/sim należą do osobnych zadań. Istniejący replay GPS wystarcza do odbioru #57. Dane, cache i duże eksporty pozostają poza Gitem; `TEMAT.md` pozostaje bez zmian.

## Stan zastany i konsekwencje

Konfiguracja `unity_terrain` wskazuje bbox EPSG:2180 `[565800, 243600, 566800, 244600]`, siatkę 257 × 257 i teksturę 2048 × 2048. `export_terrain.py` składa źródła w pamięci i odrzuca mozaikę ponad 16 mln pikseli. `TerrainView` wczytuje całą paczkę jako jedną siatkę i teksturę. `TerrainSurface` dostarcza wysokości autobusom, kamerze, przystankom, trasom oraz OSM.

Eksport OSM dzieli wynik na pliki, lecz wcześniej trianguluje warstwę całego wycinka; loader wczytuje wszystkie pliki. Samo powiększenie bbox nie rozwiązuje kosztu przetwarzania, pamięci ani liczby widocznych trójkątów. Obecne limity i obsługę NoData trzeba zachować, dostosowując jednostkę pracy do kafelka.

## Wybrana architektura

Python przygotowuje kompletną, lokalną paczkę miasta. Unity odczytuje jej indeks, utrzymuje lekki widok całego obszaru i dobiera szczegółowe kafelki do widocznego fragmentu. Teren, ortofotomapa i OSM używają jednego podziału w lokalnych współrzędnych replayu, ze wspólnym originem 50.0617/19.9373 i odniesieniem wysokości PL-EVRF2007-NH. Geoprzetwarzanie pozostaje w Pythonie.

Alternatywę pojedynczej tekstury całego miasta odrzucono ze względu na utratę szczegółu lub przekroczenie rozmiarów tekstury i pamięci. Wczytanie wszystkich szczegółowych kafelków naraz odrzucono ze względu na zależność kosztu od powierzchni całego miasta zamiast aktualnego widoku. Nie wprowadzamy zewnętrznego serwisu map ani pobierania danych z internetu podczas replayu.

### 1. Zasięg i przygotowanie danych

- Granicę administracyjną Krakowa pozyskać z danych OSM w używanym lokalnym PBF, zapisując identyfikator relacji, znaczniki, źródło, datę i SHA-256. Sprawdzić, że wybrana geometria opisuje gminę miejską Kraków. Brak jednoznacznej granicy kończy przygotowanie czytelnym błędem.
- Wyznaczyć bbox całej granicy po transformacji, z marginesem wymaganym przez reprojekcję i interpolację. Raport pokrycia sprawdza wnętrze granicy, dzięki czemu prostokąt obejmujący tylko centrum nie może zostać uznany za całe miasto.
- Podział docelowy zdefiniować w lokalnym układzie X/Z, ze stałą siatką zakotwiczoną względem originu. Wspólne krawędzie wynikają z całkowitych indeksów, nie z niezależnego zaokrąglania bbox kolejnych kafelków EPSG:2180.
- WCS pobiera tylko źródła potrzebne do kolejnych partii. Zgodny cache jest wykorzystywany ponownie; etap można wznowić. Rozdzielczości, rozmiar partii, limity danych i retry pochodzą z konfiguracji.
- Raster przetwarzać oknami lub kafelkami z zakładką źródłową, bez budowania mozaiki całego miasta w pamięci. Krawędzie są próbkowane z tych samych współrzędnych i źródeł; zakładka nie tworzy podwójnie renderowanych powierzchni.

### 2. Kontrakt paczki miasta

Nowy indeks `city.json` ma własne `schema_version: 1`; nie jest nową interpretacją starego `terrain.json`. Zawiera origin, CRS i datum, wspólne odniesienie Y, granicę miasta i jej pochodzenie, bbox źródłowy i lokalny, definicję siatki kafelków, poziomy szczegółowości oraz listę kafelków. Każda pozycja określa stabilny identyfikator, prostokąt lokalny, ścieżki produktów, rozmiary, SHA-256 i wskaźniki poprawnego pokrycia NMT/RGB. Ścieżki są względne wobec katalogu paczki i nie mogą z niego wychodzić.

Pliki kafelków przechowują wysokości, maski NoData, tekstury oraz siatki OSM z pochodzeniem danych. Zależność OSM od konkretnej geometrii terenu i poziomu szczegółowości jest jawna i sprawdzana przy ładowaniu. Zachowujemy konwencję południowego pierwszego wiersza wysokości, północnej góry PNG, metrów bezwzględnych w plikach i little-endian.

Konfiguracja otrzymuje osobną sekcję `unity_city` i osobne katalogi źródeł/eksportu. Próbna paczka 179 pozostaje odtwarzalna. Generowanie paczki miasta obejmuje plan, pobieranie, eksport i sprawdzenie pokrycia; dokumentacja poda dokładne polecenia po implementacji.

Publikacja odbywa się przez katalog generacji i atomową podmianę indeksu po walidacji wszystkich wymaganych plików. Przerwanie przygotowania zachowuje poprzednią kompletną paczkę. Niekompletny eksport nie jest automatycznie wybierany jako działający widok całego miasta. Zmiana źródeł lub ustawień unieważnia odpowiednie pozycje cache.

### 3. Siatka terenu i poziomy szczegółowości

Poziomy geometrii korzystają z zagnieżdżonej siatki wysokości. Wspólne węzły mają identyczne wartości, a łączenia sąsiednich kafelków o różnej szczegółowości są zszywane, aby uniknąć szczelin. Tekstury i geometria OSM są przygotowane dla odpowiadających im poziomów. Brak szczegółowego kafelka podczas jego ładowania pozostawia widoczny poprawny poziom ogólny.

Parametry początkowe do sprawdzenia na sprzęcie użytkownika: kafelek lokalny 1 km, szczegółowa siatka 257 × 257, tekstura szczegółowa 1024 × 1024, niższe poziomy siatki 129/65/33 oraz tekstur 512/256/128. Są to wartości startowe do profilowania, nie deklaracja zachowania rozdzielczości źródłowej na całym ekranie. Limity pamięci tekstur, geometrii, liczby szczegółowych kafelków i pracy na klatkę są konfigurowalne; wynik pomiaru decyduje o domyślnych wartościach runtime.

OSM przetwarzać przestrzennie i etapami, zamiast triangulować całą warstwę miasta przed podziałem. Wyższy poziom używa obecnych klas i stylu; odległy może pomijać najmniejsze ścieżki i upraszczać obrysy w zadanej tolerancji. Wisła i główne ulice pozostają czytelne na widoku ogólnym. Atrybucja OSM pozostaje widoczna podczas wyświetlania tych warstw.

### 4. Unity i wspólne wysokości

Wydzielić wspólny kontrakt odczytu powierzchni: granice, pokrycie i próbkowanie wysokości. Dotychczasowy `TerrainSurface` obsługuje stary wycinek, a powierzchnia miasta wybiera odpowiedni kafelek. Konsumenci wysokości korzystają z tego kontraktu zamiast zakładać jedną siatkę całego obszaru. Na granicy kafelków wybór poprawnej komórki uwzględnia obie strony; NoData jednej strony nie może usuwać poprawnego wspólnego brzegu.

Próbkowanie musi odpowiadać aktualnie renderowanym trójkątom, również po zmianie poziomu szczegółowości. Zmiana geometrii kafelka odświeża zależne wysokości tras, przystanków, etykiet i autobusów na tym obszarze. Potrzebne dane wysokości dla widocznych pojazdów i obiektów są dostępne niezależnie od cache tekstur; usunięcie tekstury nie przenosi autobusu na płaski poziom Y=0.

Menedżer kafelków dobiera poziomy do kamery i widoczności, utrzymuje ograniczony cache oraz zwalnia siatki, materiały i tekstury po ich wyparciu. Kolejka ładowania i budowania zasobów ma budżet na klatkę. Przełącznik OSM/ortofotomapa działa także dla później wczytywanych kafelków. Kamera rozpoczyna od kadru obejmującego miasto, pozwalając przybliżyć dotychczasowy fragment.

Wybór paczki miasta jest jawny w `ReplayApp`. Scena `BusReplay` i dotychczasowy tryb pojedynczego wycinka pozostają obsługiwane. Brak indeksu, niezgodne CRS/datum lub uszkodzona paczka daje komunikat z właściwą instrukcją. Błąd szczegółowego kafelka pozostawia jego poprawny poziom ogólny i ostrzeżenie; błąd OSM nie zatrzymuje replayu ani terenu.

### 5. NoData, mosty i uczciwe pokrycie

Maski NMT i RGB pozostają jawne na każdym poziomie. Brak danych nie staje się wysokością zero. Raport osobno liczy pokrycie miasta, obszarów poza miastem i korytarzy istniejącego replayu, wskazując brakujące kafelki. Zmiana LOD nie może wypełniać rzeczywistej dziury fikcyjną powierzchnią.

NMT opisuje grunt, więc nie wolno traktować dna doliny jako nawierzchni mostu. Na mostowych odcinkach istniejącej geometrii trasy przygotować w Pythonie jawnie oznaczony profil wysokości nawierzchni z interpolacji pomiędzy zweryfikowanymi przyczółkami; jest to przybliżenie wizualne, nie pomiar wysokości mostu. Profil współdzielą rysowana trasa i jadący nią autobus. Identyfikację opierać na geometrii i znacznikach mostowych OSM, bez dopasowywania trajektorii GPS w poziomie do jezdni. Przypadek niejednoznaczny oznaczyć ostrzeżeniem zamiast używać arbitralnej wysokości. Odbiór obejmuje co najmniej jeden most na trasie dostępnego replayu.

## Weryfikacja i odbiór

- Python: pokrycie granicy miasta, transformacje zgodne z `geo.to_xz`, deterministyczny podział, wspólne krawędzie i zakładki, NoData, zgodność poziomów, powiązanie OSM/terenu, ograniczone rozmiary partii, wznowienie, SHA i zachowanie starej paczki po przerwaniu eksportu.
- Unity EditMode: oba formaty paczek, wybór kafelka na brzegu i w narożniku, interpolacja zgodna z rysowanymi trójkątami, zszywanie LOD, NoData, budżet cache, zwalnianie zasobów, błędne pliki i przełączanie stylu podczas doładowywania. Zachować regresje wcześniejszych poprawek OSM przy sąsiedztwie NoData.
- Odbiór w działającym edytorze przez MCP: widok całego miasta, zbliżenia centrum, Nowej Huty, zachodniej i południowej części miasta; kontrola zgodności mapy z trasami i przystankami. Sprawdzić płynne przejazdy kamery przez granice kafelków, ruch autobusów w kolejnych chwilach, pauzę, przewijanie, zaznaczanie, zmianę stylu i most.
- Pomiary na tym samym komputerze i przy tej samej rozdzielczości: czas pierwszego ładowania, pamięć procesu i zasobów, liczba aktywnych kafelków, trójkątów i pojazdów, draw calls oraz medianowy i p95 czas klatki. Porównać widok ogólny, bliski i przemieszczanie kamery; powtórzyć trasę kamery po rozgrzaniu cache. Cel roboczy to p95 ≤33,3 ms po ustabilizowaniu widoku; rzeczywiste wyniki i ewentualne odstępstwa należy podać, bez deklarowania ich przed pomiarem.
- Zapisać zrzuty całego miasta i zbliżeń oraz komendy odtworzenia. Uzupełnić `docs/unity/UNITY_TERRAIN.md`, `docs/unity/UNITY_OSM.md`, checklistę toru U i po zakończonej implementacji wpis w `docs/DZIENNIK.md` z faktycznymi wynikami i ograniczeniami.

## Organizacja pracy i zależności

Zmiany obejmą eksportery i konfigurację geo, kontrakt i loader paczki, sampler powierzchni, odbiorców wysokości oraz zarządzanie kafelkami w Unity. Projekt uruchomiony w edytorze znajduje się w głównym checkout; przed implementacją ustalić izolację Git, zachowując jego działające dane i lokalne assety. Zastana zmiana `ShelterGlass.mat` oraz specyfikacja #31 są poza zakresem. Nie przełączać checkoutu innego agenta ani nie przenosić jego plików.

Kierunek architektury i specyfikacja zostały zatwierdzone. Plan implementacji: [2026-10-21-unity-city-map.md](../plans/2026-10-21-unity-city-map.md), z kolejnością: kontrakt i testowy zestaw sąsiednich kafelków, eksport i granice, integracja Unity/LOD, komplet danych miasta, odbiór i pomiary. Mały zestaw jest etapem technicznym, nie spełnieniem celu całego Krakowa.
