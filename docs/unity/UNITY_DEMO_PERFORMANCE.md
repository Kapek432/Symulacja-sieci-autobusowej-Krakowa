# Pomiar wydajności pokazu Unity — 23–24.10.2026

## Widoczność budynków całego miasta i pełny start (24.10)

BusReplayCity wczytuje 91257 brył LoD1 z paczki buildings_krakow. BuildingsView używa opcjonalnej polityki z manifestu: dalekie kafelki o małej wysokości ekranowej są ukrywane, a cienie wymagają większej wysokości ekranowej. Histereza i aktualizacja przy zmianie kamery ograniczają miganie oraz pracę na nieruchomym widoku. Szczegóły i odtworzenie: [budynki](UNITY_BUILDINGS.md), [pełny raport JSON](../benchmarks/city_building_visibility_2026-10-24.json).

Warunki pomiarów klatek: Apple M1 Pro, 16 GiB, Metal, Unity 6000.6.6f1, PC, Game View 2560×1440, vSync 0, targetFrameRate -1, 5 s rozgrzewki i 30 s próby. Każda para używa tego samego czasu początkowego replayu oraz skali autobusów ×1; pełna geometria jest już w pamięci. Sześć prób miało potwierdzony fokus wszystkich obserwowanych klatek. Zrzuty i nagranie wykonano dopiero po benchmarku. Statyczne kadry rozpoczynają się po zakończeniu przygotowania mapy i sieci; ruch to przesuwanie kamery ±2,5 km w poziomie i do 1,2 km w pionie mapy przy wysokości 650 m, bez zmiany zoomu.

- Daleko (24800 m), pełne renderowanie: mediana/p95/max **33,14/35,63/42,09 ms**, draw calls **19071**. Polityka: **12,55/13,25/23,47 ms**, draw calls **3167**. W tej próbie wszystkie 3976 kafelków budynków i ich cienie zostały ukryte; mapa OSM i replay pozostały widoczne. To poprawa przez pominięcie dalekiej geometrii, nie rysowanie wszystkich budynków za tę samą cenę.
- Blisko (650 m), pełne renderowanie: **4,52/5,01/15,56 ms**, draw calls **593**. Polityka: **4,51/5,01/15,56 ms**, draw calls **589**. Na końcu polityka miała 2655 włączonych rendererów i 123 renderery rzucające cienie; liczniki obejmują także obiekty poza kadrem, które Unity osobno odrzuca.
- Ruch kamery, pełne renderowanie: **4,06/4,81/16,38 ms**. Polityka: **4,09/5,26/24,15 ms**. Ta para nie potwierdza poprawy ruchu; celem zmiany był koszt szerokiego kadru. Pozostaje jedna sekwencja bez przedziałów niepewności i bez gwarancji stałych FPS.

Powtórny pomiar pełnego startu BusReplayCity w otwartym edytorze: flota i zegar po **5,83 s**, teren ogólny po **11,49 s**, mapa z zakończonym przygotowaniem sieci po **21,70 s**, następnie 30 kolejnych gotowych klatek do **22,09 s**. Wczytano 397 kafelków ogólnych, 91257 budynków i 537 trajektorii. Całe obserwowane 1288 klatek miało fokus. Ten pomiar miał Game View **3456×1826**, istniejące DisableDomainReload i rozgrzany cache plików; nie jest zimnym startem edytora ani bezpośrednim porównaniem czasów ładowania przy rozdzielczości benchmarku FPS. Pierwszy przebieg startu stracił fokus i został wykluczony; oba zachowano w raporcie.

Kontrola Play Mode potwierdziła wybór autobusu, seek, cykl rozmiaru, niezmienny zatrzymany czas/pozycję przy skalowaniu, nadrzędność ręcznego ukrycia oraz powrót brył i cieni po zbliżeniu przy zatrzymanym zegarze. Zrzuty far_verified.png i near_verified.png oraz nagranie ruchu pozostają lokalnie w unity/Logs/city_buildings_optimized_2026-10-24/. Ich zapis nie należał do pomiaru klatek. Podczas sesji nadal było obecne ostrzeżenie Graphics Ring Buffer; nie odnotowano błędów loadera.

Geometria zachowała generację **3276ffbc8113f1c9** i poprawne SHA wszystkich 3976 plików. Polityka nie zwalnia siatek z pamięci; nie deklarujemy poprawy jej szczytu. Starsza paczka bez opcjonalnej sekcji rendering zachowuje pełny widok. Testy po zmianie: **183/183 EditMode**, **567/567 pytest** w 93,94 s, Ruff bez uwag; świeży przegląd kodu bez uwag. Pełny odbiór #10, właściwy zoom i instrukcja pokazu: [UNITY_DEMO_ACCEPTANCE.md](UNITY_DEMO_ACCEPTANCE.md). Czysta para zoomu ma p95 34,68→17,70 ms, ale maksimum 80,68→82,80 ms; pojedyncze przycięcia pozostają. Po scaleniu pozostaje krótka kontrola integracji.

## Końcowa weryfikacja przed PR: zwalnianie anulowanych zasobów (24.10)

Przegląd integracyjny przed publikacją wykrył wyciek nieaktywnego kandydata kafelka: Unity nie wywołuje OnDestroy komponentów, które nigdy nie były aktywne. Dwa rozszerzone przypadki anulowania po ruchu kamery i osobny przypadek całkowicie przygotowanego kandydata odtworzyły pozostawione zasoby. CityTileView.ReleaseResources zwalnia teraz własne tekstury, siatki i materiały idempotentnie; jest wywoływane jawnie przez CityTileTransition.Dispose, ścieżkę błędu synchronicznego ładowania i OnDestroy. Zewnętrzne szablony materiałów pozostają własnością wywołującego. Test obejmuje obie tekstury i podwójne Dispose.

Końcowy pełny zestaw po poprawce: **176/176 Unity EditMode**, **560/560 pytest** (`UV_CACHE_DIR=/tmp/krakbus57-uv uv run --no-sync pytest`) i Ruff bez uwag (`UV_CACHE_DIR=/tmp/krakbus57-uv uv run --no-sync ruff check src tests`). Powtórzony przegląd własności zasobów bez otwartych uwag. [Zapis weryfikacji i SHA plików](../benchmarks/unity_optimization_pr_verification_2026-10-24.json).

Poniższe wyniki klatek dotyczą opisanych historycznych etapów, **przed końcową poprawką zwalniania nieaktywnych kafelków**. Po niej powtórzono testy, bez nowej serii FPS. Nie zmieniano historycznych SHA ani wyników w JSON i nie deklarujemy na tej podstawie poprawy szczytu pamięci całego procesu. Pozostałe ograniczenia, w tym pojedyncze przycięcia i otwarte #10, nadal obowiązują.

## Aktualny stan: klucze wysokości i odcinków mostów bez alokacji (24.10)

Po usunięciu ponawianych alokacji Renderer pozostały głównie sklejane klucze kafelków w CitySurface.TryHeight i identyfikatory odcinków w BridgeProfiles.TryRouteHeight. Wewnętrzny indeks kafelków używa teraz pary liczb IX/IZ, a kanoniczne identyfikatory są parsowane przy publikacji kafelka. Identyfikator odcinka mostu jest przygotowywany w BindNetwork i usuwany z indeksu przy ponownym wiązaniu. Nie zmieniono kolejności próbkowania sąsiadów, maski NoData ani wyboru najbliższego i odrzucania niejednoznacznego odcinka mostu.

Regresje odtworzyły wzrost sterty **217088 bajtów / 1000 iteracji** zapytań wysokości/spacing i **368640 bajtów / 10000 zapytań** mostu; po zmianie pętle nie wykazały wzrostu sterty. Licznik per-thread w tym środowisku Mono nie wykazał alokacji, dlatego testy używają licznika sterty Unity po GC.Collect, a źródła potwierdzono niezależnie stosem Profilera. Pełne EditMode **175/175**, przegląd bez uwag. Dodatkowe przypadki obejmują ujemny kafelek i wspólny narożnik z NoData, ponowne wiązanie sieci i pokrywające się odcinki o różnych identyfikatorach.

W próbce ReplayApp.Update pełnej floty pozostało **128 bajtów / 1 zdarzenie**, pochodzące z tablicy frustum w BusFleet.Tick. Zniknęły oba stosy próbkowania, wcześniej 40298 i 11632 bajty w próbce liczącej łącznie 52058 bajtów. Są to pojedyncze klatki z różnych chwil replayu; sum nie interpretujemy jako ścisłej estymacji porównania wszystkich źródeł ani maksimum alokacji podczas ładowania mapy.

Jedna ważna para zwykłych pomiarów, po 30 s i 5 s rozgrzewki, Profiler wyłączony, aktywne okno przez całość próby, M1 Pro / Metal / 2560×1440 / PC / vSync 0:

- Zbliżenie: **4,86 ms mediana / 6,38 ms p95 / 99,25 ms max**; maksimum pełnych 35 s przejścia również 99,25 ms. Poprzednie dwie próby miały p95 7,89/7,86 ms.
- Oddalenie: **14,31 ms mediana / 16,39 ms p95 / 83,49 ms max**; maksimum pełnego przejścia 85,29 ms. Poprzednio p95 16,12/17,01 ms i mediana 13,50/13,38 ms: nie deklarujemy poprawy dalekiego kadru.

Zbliżenie zachowało 32 szczegóły (5 L0, 9 L1, 18 L2, 365 L3), oddalenie 397 L3; obie próby kończą bez oczekującej pracy mapy i tras. Końcowe bajty tekstur i geometrii CityView są identyczne z poprzednią serią. Brak nowych błędów aplikacji, nadal odnotowano Graphics Ring Buffer. Pozostaje klatka 99,25 ms i brak gwarancji stałych 60 FPS. Nie wnioskujemy o szczycie ani poprawie pamięci całego procesu na podstawie długiej sesji edytora z wcześniejszym Profilerem.

Pierwsza próba zbliżenia miała fokus w 84,10% klatek i została wyłączona z wniosków FPS; jej 914,96 ms nie jest wynikiem ważnej próby. Zachowano ją w JSON. Po utracie fokusu stary sterownik czekał na daleki kadr, nie ustawiając go ponownie; przywrócono go pomiędzy próbami, a źródło sterownika poprawiono, aby przyszłe powtórki same odtwarzały stan początkowy. W ważnych próbach nie wykonywano ręcznych działań.

Osobny ślad CPU Profilera miał fokus tylko w 493/4769 obserwacji, więc **nie służy do porównania płynności**. Pokazał między innymi Texture2D.GetPixels32 37,30 ms w nieaktywnej klatce, a w jednej aktywnej klatce 85,19 ms dwa znaczniki EditorLoop miały 59,35 i 17,53 ms. To wskazówki do dalszej diagnozy, bez przypisania wszystkich przycięć tym etapom. Pole player_ms pierwszego śladu zachowywało ostatni znacznik zamiast sumy i zostało wyłączone z wniosków; źródło poprawiono dla przyszłych zapisów. Obserwator śladu również ma koszt i nie jest zwykłym benchmarkiem.

[Raporty, odrzucona próba i ślad diagnostyczny](../benchmarks/demo_sampling_keys_2026-10-24.json). Odtworzenie: `tools/unity/benchmark_sampling_keys.csx`; ślad CPU: `tools/unity/profile_city_slow_frames.csx`; próbka alokacji: `tools/unity/capture_replay_allocations.csx`. Każdorazowo wybierz świeży katalog/nazwę. Bez zmian w scenach, paczkach danych i cache Unity; #10 pozostaje otwarte.

## Poprzedni etap: alokacje opcjonalnych komponentów autobusu (24.10)

Zapis stosów GC.Alloc w aktualizacji pełnej floty wskazał ponawiane `GetComponent<Renderer>()` na korzeniu prefabu, który nie zawiera tego komponentu. W próbce ReplayApp.Update było **375008 bajtów / 3118 zdarzeń**, z czego **319510 bajtów / 1074 zdarzenia** pochodziło z BusView.EnsureInit. To rzeczywisty koszt w edytorze Unity używanym do pokazu; nie zakładamy identycznego kosztu w zbudowanym Playerze.

Zastąpiono wyszukiwanie opcjonalnych BusAppearance i Renderer przez `TryGetComponent`, zachowując ponawianie po braku lub usunięciu komponentu. Dzięki temu później dodany Renderer nadal otrzymuje kolor opóźnienia i pozycję. Test na rzeczywistym prefabie po rozgrzaniu odtworzył **598016 bajtów w 1000 wywołaniach**, a po poprawce nie wykazał wzrostu sterty. Użyto licznika sterty Unity: per-thread `GC.GetAllocatedBytesForCurrentThread()` nie uwzględnił tych alokacji wykonywanych przez natywne GetComponent. Pełne EditMode **171/171**, przegląd bez uwag.

Ponowna próbka aktualizacji floty miała **52058 bajtów / 1992 zdarzenia** i nie zawierała już stosu EnsureInit. Pozostały głównie CitySurface.TryHeight (**40298 bajtów**), BridgeProfiles.TryRouteHeight (**11632 bajty**) i frustum (**128 bajtów**). Próbki pochodzą z różnych chwil replayu, więc różnica sum nie jest ścisłą estymacją wpływu na wszystkie pozostałe źródła; zniknięcie wskazanego stosu i izolowany test potwierdzają naprawę wybranej ścieżki.

Cztery zwykłe próby, po 30 s i 5 s rozgrzewki, z wyłączonym Profilerem i zapisem stosów alokacji, aktywne okno przez całą próbę, M1 Pro / Metal / 2560×1440 / PC / vSync 0:

- Zbliżenie: mediana **4,96 / 4,96 ms**, p95 **7,89 / 7,86 ms**, maksimum po rozgrzewce **76,08 / 118,42 ms**. Maksimum pełnych przejść 35 s: **82,23 / 118,42 ms**.
- Oddalenie: mediana **13,50 / 13,38 ms**, p95 **16,12 / 17,01 ms**, maksimum po rozgrzewce **69,78 / 69,77 ms**. Pełne przejścia: **76,85 / 97,44 ms**.

Poprzedni etap miał p95 zbliżenia 14,73/14,21 ms i oddalenia 22,32/21,57 ms. Typowe czasy poprawiły się w tych próbach, ale pozostała klatka 118,42 ms. To obserwacja kolejnych serii w edytorze, bez gwarancji stałych 60 FPS, deterministycznego maksimum ani rozwiązania wszystkich przycięć. Nadal odnotowano ostrzeżenie Graphics Ring Buffer, bez błędów aplikacji. Licznik Unity allocated w tej długiej sesji z wcześniejszym profilerowaniem pozostał około 4 GB, przy working set około 0,8–0,9 GB; także po wyczyszczeniu historii Profilera. Nie przypisujemy tego konkretnej poprawce i nie wnioskujemy o poprawie pamięci całego procesu bez pomiaru świeżej sesji. Bajty tekstur/geometrii CityView są identyczne z poprzednim etapem, 32 szczegóły blisko i 397 L3 daleko; każda próba kończyła bez oczekującej pracy mapy i sieci.

[Wyniki, stosy alokacji i kontekst](../benchmarks/demo_optional_lookup_2026-10-24.json). Odtworzenie: `tools/unity/benchmark_optional_lookup.csx` na gotowym BusReplayCity, każdorazowo ze świeżym katalogiem. Diagnoza pojedynczej klatki: `tools/unity/capture_replay_allocations.csx` po krótkim włączeniu Profilera i stosów GC.Alloc; przed benchmarkiem należy je wyłączyć. Context7 nie był dostępny (DNS ENOTFOUND); istnienie i sygnaturę TryGetComponent sprawdzono przez refleksję uruchomionego Unity. Bez zmian w scenach, paczkach danych i cache Unity.

## Poprzedni etap: przygotowanie geometrii sieci w tle

Dalsza diagnoza wykazała około 34–36 ms synchronicznej przebudowy pojedynczego fragmentu sieci na terenie L0. Budżet 4 ms był sprawdzany po całym fragmencie. W `CityNetworkView` obliczanie wstęg, linii i przystanków przeniesiono do jednego zadania CPU, korzystającego z niezależnego zestawu niezmiennych fragmentów terenu i liczników próbkowania mostów. Przesyłanie siatek pozostaje na głównym wątku, rozdzielone budżetem pomiędzy części. Podmiana ukrytego korzenia następuje po zakończeniu uploadu, a zmiana rewizji terenu odrzuca nieaktualny wynik. Synchroniczne `Refresh` i `NetworkRenderer.Build` zachowano dla jawnych wywołań i starszych scen.

Pełne EditMode: **169/169**. Testy obejmują zakończenie zadania, topologię linii, wysokość po zmianie terenu, odrzucanie starej rewizji podczas uploadu, zwalnianie siatek nieaktywnego kandydata oraz zachowanie pojedynczego zadania także po przerwaniu przez synchroniczne odświeżenie. Przegląd wykrył dwie ostatnie ścieżki; poprawiono je i powtórzono przegląd bez otwartych uwag. Test zwalniania siatki odtworzył wyciek przed poprawką.

Dwie diagnozy ręcznego sterownika zakończyły się na aktywnym oknie (4547/4547 i 4490/4490 klatek). Powtórka mierzy wszystkie 216 wywołań, podczas których sieć miała oczekującą pracę: maksimum **10,39 ms**, z równoczesnym GC0 +1. Maksimum wszystkich wywołań sieci, również bez oczekującej pracy, wyniosło **23,84 ms**, także z GC0 +1. Nie odjęto czasu GC i nie interpretujemy go jako kosztu samej geometrii. Pierwsze wskazanie 0,58 ms dotyczyło wyłącznie zapisanych wolnych klatek z niepustą kolejką, więc nie jest maksimum wszystkich przebudów. Wcześniejszy sterownik synchroniczny odnotował 35,97 ms przy oczekującej przebudowie bez zmiany licznika GC; utracił fokus podczas serii, więc jego FPS nie jest porównywany. Odrębne synchroniczne próby tych samych fragmentów L0 potwierdzały około 34 ms. Wynik potwierdza usunięcie tej pracy CPU z głównego wątku, ale nie wyjaśnia wszystkich przycięć.

Dwie serie zwykłego pomiaru, każda po 30 s i 5 s rozgrzewki, aktywny Game View przez całą próbę, ten sam M1 Pro / Metal / 2560×1440 / PC / vSync 0:

- Zbliżenie: mediana **6,23 / 6,21 ms**, p95 **14,73 / 14,21 ms**, maksimum po rozgrzewce **105,61 / 153,83 ms**. Pełne 35 s przejścia: **232,17 / 153,83 ms**.
- Oddalenie: mediana **15,33 / 15,32 ms**, p95 **22,32 / 21,57 ms**, maksimum po rozgrzewce **86,50 / 93,63 ms**. Pełne okno drugiej serii: **106,96 ms**; pełny wynik pierwszej jest w JSON.

Te wyniki **nie potwierdzają poprawy maksymalnego czasu klatki całego przejścia** względem poprzedniego etapu. Typowe czasy są podobne, a maksimum zbliżenia jest wyższe; nie przypisujemy przyczyny bez pomiaru konkretnego etapu. Zmiana usuwa synchroniczną blokadę obliczania tras, lecz nie domyka problemu przycięć. Konsola edytora odnotowała Graphics Ring Buffer i wyjątek `UnityEditor.DockArea.WindowMaximizeStateOnDoubleClick`; stos wyjątku dotyczy edytora i nie wskazuje kodu sieci. Nie wykluczono tych prób z zestawienia.

W każdej próbie sieć i mapa kończyły bez oczekującej pracy. Zbliżenia zachowały 32 szczegóły (5 L0, 9 L1, 18 L2, 365 L3); oddalenia 397 L3. Końcowe bajty tekstur i geometrii CityView są identyczne z poprzednim etapem. Nie jest to pomiar szczytu pamięci całego procesu ani gwarancja 4 ms dla pojedynczego uploadu. Sceny, dane i cache Unity pozostały bez zmian.

[Raporty z kontekstem i diagnozą etapów](../benchmarks/demo_async_network_2026-10-23.json). Odtworzenie zwykłego pomiaru: `tools/unity/benchmark_async_network.csx`, po gotowości BusReplayCity; ustaw świeży katalog. Diagnoza etapów: `tools/unity/profile_city_phases.csx`; jest to ręczny sterownik wywołań, a jego wyników FPS nie należy mieszać ze zwykłym benchmarkiem. Stan #10 pozostaje otwarty: przycięcia, pełny start i materiał demonstracyjny.

## Poprzedni etap: przygotowanie szczegółów w tle

Po poprawce pustych slotów materiałów przeniesiono odczyt i SHA plików, przygotowanie terenu, projekcję OSM, indeks próbkowania krawędzi i przeliczanie kolorów mapy do zadań operujących wyłącznie na danych CPU. Jeden zestaw zmiany LOD jest przygotowywany naraz. Tworzenie zasobów Unity pozostało na głównym wątku, podzielone na etapy. Kafelek i zmienione krawędzie sąsiadów zachowują poprzednie siatki do wspólnego zatwierdzenia przygotowanych zamienników. Kamera unieważnia stare wyniki niezależnie od opóźnienia stabilizacji i ograniczenia częstotliwości wyboru kafelków. Rezerwacja nowego kafelka pozostaje zajęta do zakończenia anulowanej pracy; błąd zachowuje poprzedni widok.

Cztery zaakceptowane próbki po 30 s, po 5 s rozgrzewki, w dwóch seriach na aktywnym Game View:

- Zbliżenie: mediana **5,72 / 5,75 ms**, p95 **14,19 / 14,24 ms**, maksimum **83,92 / 93,96 ms**. Przed tą zmianą, po poprawce modeli: **6,06 / 8,93 / 1788,15 ms** (mediana/p95/max).
- Oddalenie: mediana **13,90 / 13,93 ms**, p95 **22,56 / 22,72 ms**, maksimum **87,71 / 91,45 ms**. Poprzednio: **15,24 / 19,92 / 677,33 ms**.

Najdłuższe klatki znacząco skrócono, ale p95 wzrosło: część pracy jest rozłożona na większą liczbę klatek. To poprawa przycięć, bez gwarancji stałych 60 FPS lub dotrzymania 4 ms przez każdą operację. Pojedynczego dekodowania lub przesłania tekstury/siatki do Unity nie można przerwać użytym mechanizmem; pozostają klatki rzędu 90 ms.

Powtórzona seria mierzyła również pełne 35 s od skoku kamery, przed odrzuceniem rozgrzewki: maksimum **93,96 ms** przy zbliżaniu i **92,11 ms** przy oddalaniu. Uruchomienie tej serii czeka na dwa postępujące kadry gry przed zmianą kamery. Dodatkowy licznik pełnego okna pierwszej serii odnotował 1024,89 ms na początku; nie oddzielał uruchomienia skryptu diagnostycznego od zmiany widoku i został wyłączony z wnioskowania o pełnym przejściu. Standardowe próbki tej serii po 5 s rozgrzewki pozostają w raporcie. Nie wykluczamy innych przycięć w dłuższym pokazie tylko na podstawie tych czterech prób.

Jakość i zasoby końcowe są zachowane: oba zbliżenia kończą się 32 szczegółowymi kafelkami i bez oczekującego zadania; powtórka ma 5 kafelków L0, 9 L1, 18 L2 i 365 L3. Po oddaleniu pozostaje 397 kafelków L3, zero szczegółów i brak oczekującej pracy. Tekstury/geometria CityView są identyczne z poprzednim pomiarem dla danego kadru: blisko **191,06 / 134,48 MiB**, daleko **124,06 / 22,50 MiB**. Unity allocated: około 737–738 MiB blisko i 595 MiB daleko, wobec poprzednich 733 / 591 MiB. Working set procesu zależy od przebiegu i odzyskiwania pamięci, więc pojedyncze odczyty nie są pomiarem szczytu. Liczniki CityView nie obejmują przejściowych buforów CPU i niezatwierdzonych siatek sąsiadów; jeden zestaw pracy ogranicza ich współbieżność, lecz nie stanowi twardego limitu całej pamięci procesu.

Weryfikacja: **166/166 EditMode**, w tym regresja synchronicznej publikacji, praca na wątku bez obiektów Unity, zakończenie przygotowania, anulowanie ukrytego kafelka dla opóźnienia 0 i 0,2 s oraz zachowanie ogólnego terenu przy uszkodzonym pliku. Przegląd wskazał dwie ścieżki nieaktualnego wyboru po ruchu kamery; obie odtworzono testem i poprawiono. Dodatkowy test odtworzył błąd zaokrąglenia początkowego czasu stabilizacji kamery. Końcowy przegląd bez otwartych uwag. W pierwszej serii odnotowano ostrzeżenie Graphics Ring Buffer; nie przypisujemy go konkretnemu etapowi bez śladu Profilera.

[Pełne raporty i kontekst](../benchmarks/demo_async_lod_2026-10-23.json), [plan i zakres](../superpowers/plans/2026-10-23-city-detail-stalls.md). Odtworzenie: `tools/unity/benchmark_async_lod.csx` jako body Unity MCP execute_code, po gotowości BusReplayCity. Skrypt czeka na aktywny Game View, kończy poprzednie szczegóły, czeka na dwa kadry gry, a następnie wykonuje oba skoki kamery; ustaw nowy katalog wyników przy każdej serii. Kontrola wizualna BusReplayComparison179: dwie warstwy, 10792 budynki, 11 kafelków szczegółowych, brak oczekującej pracy i brak błędów/ostrzeżeń konsoli; zrzut lokalny `unity/Logs/demo_async_lod_repeat_2026-10-23/comparison179_near.png`. Brak zmian w scenach, paczkach danych i cache Unity. #10 nadal wymaga domknięcia pomiaru pełnego startu i materiału demonstracyjnego.

## Poprzedni etap: usunięcie pustych slotów materiałów


Po diagnozie poprawiono `CityModelBuilder.Geometry`: generator zachowuje tylko podsiatki zawierające trójkąty i przypisane do nich materiały. Przebudowano osiem siatek i trzy prefaby; wierzchołki, normalne, trójkąty według użytych materiałów, LOD, kolory opóźnień i wybieranie pojazdu zachowują dotychczasowe znaczenie. Porównanie geometrii ma SHA-256 `5aea1e3224af82a52577b8b82f62eaf0319280225508adb9459b12af9ddd05a8` po obu stronach. Lokalne zmiany ShelterGlass.mat zachowano bajt w bajt, a istniejące referencje fontów prefabów przywrócono po regeneracji.

Pomiar zapisanych prefabów, 30 s + 5 s rozgrzewki przy warunkach opisanych poniżej: blisko mediana **6,06 ms**, p95 **8,93 ms**, maksimum **1788,15 ms**; daleko mediana **15,24 ms**, p95 **19,92 ms**, maksimum **677,33 ms**. Wcześniejszy daleki pomiar wynosił 50,73/67,94 ms (mediana/p95). Odwrotność mediany zmienia się z około 19,7 do 65,6 FPS; p95 nadal przekracza budżet 16,67 ms dla 60 FPS. Seria po ponownym załadowaniu sceny obejmuje pojedynczą próbę każdego kadru, z naturalnie nieco inną obsadą replayu; nie jest gwarancją stabilnych 60 FPS. Porównanie lokalne w jednej scenie potwierdza kierunek zmiany w dwóch powtórzeniach.

[Raport diagnozy i pomiarów po poprawce](../benchmarks/demo_render_diagnosis_2026-10-23.json) zawiera 10 poprawnych prób diagnostycznych po 20 s + 5 s rozgrzewki, jedną odrzuconą próbę bez aktywnego Game View oraz dwa pomiary zapisanych prefabów po 30 s + 5 s. Wszystkie zaakceptowane próby mają focus_fraction = 1 i ten sam viewport. Kod bazowy w kontekście raportu nadal wskazuje HEAD; pomiary zapisanych prefabów dotyczą jawnie opisanych lokalnych zmian, których SHA zapisano osobno.

- Sieć widoczna: mediana 50,37/50,08 ms; sieć ukryta: 46,93/46,73 ms. Liczba draw calls spada z około 3172 do 1195, ale sama sieć wyjaśnia niewielką część opóźnienia.
- Ukrycie wyłącznie renderowania floty daje 7,16 ms; ukrycie wyłącznie mapy 47,17 ms; kontrola z wszystkimi warstwami 49,67 ms. Aktualizacje replayu i istniejąca geometria pozostają aktywne.
- Tymczasowa zmiana samego Overview z dziewięciu podsiatek i materiałów na jedną daje medianę 14,64/14,73 ms, a powrót do oryginału 49,83 ms. Ta próba wskazała koszt pustych slotów niezależnie od całkowitej liczby draw calls, która pozostaje podobna. Poprawka generatora obejmuje również pozostałe puste sloty modeli.

Weryfikacja: trzy nowe przypadki testowe najpierw odtworzyły błąd pustych slotów dla autobusu, słupka i wiaty; po regeneracji pełne Unity EditMode **161/161**. Niezależny przegląd kodu, siatek i mapowania materiałów: bez uwag. Nie zmieniano kodu Pythona ani danych wejściowych.

Osobna próba operacji CPU na kafelku −1_−1 wykazała około 343 ms na synchroniczne wczytanie L0 i 452 ms na dopasowanie OSM przy masce wszystkich czterech krawędzi. Wykonano ją w edytorze w tle, z lokalnymi danymi, poza benchmarkiem klatek; to diagnoza kosztu wywołań, nie FPS ani dowód, że każda zmiana LOD używa tej maski. Limit budowania 4 ms jest sprawdzany po całej operacji, więc nie ogranicza czasu pojedynczego kosztownego wywołania. Podział ładowania/projekcji na mniejsze etapy pozostaje następnym zadaniem; #10 nadal otwarte.

Fragmenty diagnostyczne `tools/unity/benchmark_network_ablation.csx` i `benchmark_layer_ablation.csx` pozwalają odtworzyć wyłączenie renderowania poszczególnych warstw. Historyczny `benchmark_compact_ablation.csx` wymaga oryginalnego prefabu z dziewięcioma slotami z bazy aa8a1a3d i odrzuca już poprawiony prefab. Do pomiaru bieżących zapisanych prefabów użyj standardowego `benchmark_city537.csx`. Próby wyłączania warstw uruchamiaj po zakończeniu budowania sieci w początkowym dalekim kadrze, bez szczegółowych kafelków; skrypty sprawdzają ten warunek, aby nie przechwycić rendererów wymienianych przez LOD. Katalogi wyjściowe muszą być nowe. Zrzut po poprawce pozostaje lokalnie w `unity/Logs/demo_compact_persistent_2026-10-23/city_far_compact.png`.

## Stan bazowy przed poprawką

W scenie 179 typowy czas klatki jest niski, lecz pojedyncze przycięcia pozostają widoczne. Szeroki widok całego miasta ma medianę 50,73 ms (około 19,7 FPS jako odwrotność mediany) i wymaga dalszej optymalizacji. Issue #10 pozostaje otwarte. Ta część opisuje stan wyjściowy po integracji budynków, przed poprawką pustych slotów materiałów.

## Warunki

Apple M1 Pro, 16 GiB RAM, Metal, Unity Editor 6000.6.6f1, jakość PC, Game View 2560 × 1440, vSync 0, targetFrameRate −1. Baza kodu: `aa8a1a3d5bdb00076d473193a6cccc4c2e3b4c8e`. Każda próba: 5 s rozgrzewki i 30 s pomiaru, statyczna kamera, pitch 55°, yaw 0°, OSM włączone, zegar ×1 uruchamiany od TMin + 300 s. Wszystkie 10 prób miało aktywne Unity przez cały monitorowany okres; kontrola aktywności działała w callbacku aktualizacji edytora, oddzielnie od próbkowania klatek. Nie jest to pomiar samodzielnego buildu ani zimnego startu.

`BusReplayComparison179`: 21 kafelków city_179, 10792 budynki w 310 siatkach, dwie warstwy GPS/DES, rozmiar autobusów ×2. Zbliżenie: focus (−977, −140), wysokość 650 m; oddalenie: środek granic miasta, wysokość 7200 m. Pierwsza seria ma kolejność near/on, near/off, far/on, far/off; druga near/off, near/on, far/off, far/on.

`BusReplayCity`: 397 kafelków, nagranie `obs_peak30.jsonl` z 537 pojazdami, bez budynków, autobusy ×1. Zbliżenie jak wyżej; oddalenie: focus (4500, −1500), wysokość 24800 m. W chwili końcowej pomiarów 434 pojazdy mają pozycję w czasie replayu; renderowanych jest 25 z bliska i 434 z daleka. Jest to inny obszar i inna flota niż 179, więc zestawienie nie izoluje kosztu liczby pojazdów.

## Wyniki poszczególnych prób

Czasy w ms; draw calls to mediana. `on/off` oznacza widoczność budynków. Każda linia jest osobną próbą; nie łączymy percentyli w percentyl zbiorczy.

- `179_far_off_r1`: mediana 4.68; p95 5.27; maksimum 15.60; draw calls 255.
- `179_far_off_r2`: mediana 4.57; p95 5.15; maksimum 392.88; draw calls 254.
- `179_far_on_r1`: mediana 5.70; p95 6.24; maksimum 395.38; draw calls 1492.
- `179_far_on_r2`: mediana 5.68; p95 6.24; maksimum 18.55; draw calls 1492.
- `179_near_off_r1`: mediana 3.45; p95 6.07; maksimum 14.33; draw calls 165.
- `179_near_off_r2`: mediana 3.21; p95 5.79; maksimum 1827.71; draw calls 165.
- `179_near_on_r1`: mediana 3.95; p95 7.30; maksimum 1777.14; draw calls 394.
- `179_near_on_r2`: mediana 3.37; p95 5.71; maksimum 14.60; draw calls 394.
- `city537_far_r1`: mediana 50.73; p95 67.94; maksimum 702.27; draw calls 3182.
- `city537_near_r1`: mediana 7.46; p95 11.35; maksimum 1770.32; draw calls 343.

## Interpretacja i ograniczenia

W obu parach szerokiego kadru 179 budynki zwiększają medianę o około 1,0–1,1 ms i liczbę draw calls z 254–255 do 1492. Z bliska przyrost mediany wynosi około 0,16–0,50 ms, a draw calls rośnie ze 165 do 394. Dwa powtórzenia opisują lokalne warunki, bez oszacowania niepewności ani dowodu stałej liczby FPS.

Przycięcia do 1,83 s występują również bez widocznych budynków. Pięć sekund rozgrzewki nie gwarantuje zakończenia wszystkich zmian LOD/cache. Przyczyny nie wyizolowano; trzeba profilować aktualizację terenu i sieci. W konsoli odnotowano ostrzeżenie „Ran out of Graphics Ring Buffer space”; bez korelacji czasowej nie przypisujemy mu konkretnych przycięć.

Szeroki widok całego miasta: p95 67,94 ms, 3182 draw calls i około 1,99 mln trójkątów, przy zerowej liczbie szczegółowych kafelków i bez budynków. Spis rendererów wskazuje 1724 obiekty renderujące pod CityNetwork, 397 terenu i 434 widoczne obiekty floty. `Renderer.isVisible` nie jest liczbą draw calls: część obiektów może mieć puste siatki. Autobusy mają już LOD. Następnym krokiem jest próba z wyłączoną wyłącznie geometrią sieci i porównanie śladu Profilera. Dodatkowa próba bez sieci nie wystartowała z powodu braku aktywnego okna; została anulowana przy wyjściu z Play Mode i nie jest wynikiem.

`map_load_ms` wynosi 564,73 ms dla 179 i 14599,72 ms dla pełnego miasta: obejmuje tylko inicjalizację ogólnego terenu, nie całe uruchomienie replayu ani późniejsze budowanie sieci. Plik city537_load.json powstał po zakończeniu ładowania i został wykluczony z oceny czasu startu.

Próbka szerokiego miasta: working set procesu 672,88 MiB, Unity allocated 591,16 MiB; liczniki CityView obejmują około 124,06 MiB tekstur i 22,50 MiB geometrii. To różne zakresy pamięci, nie składniki do sumowania. CityView nie obejmuje siatek budynków; ukrycie budynków nie zwalnia ich pamięci.

## Odtworzenie

1. Przygotuj paczki według [instrukcji miasta](UNITY_CITY.md) i [budynków](UNITY_BUILDINGS.md). SHA manifestów i run_id wszystkich warstw zachowuje [raport JSON](../benchmarks/demo_performance_2026-10-23.json).
2. Otwórz BusReplayComparison179, wejdź w Play Mode, poczekaj na gotowe miasto i budynki. Użyj treści `tools/unity/benchmark_comparison179.csx` jako body wywołania Unity MCP execute_code. Dla drugiej serii otwórz BusReplayCity i analogicznie użyj `tools/unity/benchmark_city537.csx`. Są to fragmenty diagnostyczne wykonywane w edytorze, poza Assets.
3. Przed każdą nową serią ustaw nowy katalog wyjściowy w skrypcie. Skrypt odrzuca istniejący katalog, by zachować wcześniejsze dane. Nie uruchamiaj dwóch serii równocześnie. Zachowaj Game View na pierwszym planie przez około 5 minut dla 179 i około 70 s dla pełnego miasta. Zmiana aktywności unieważnia próbę; sprawdź context.valid i focus_fraction = 1.
4. Zachowaj każdy JSON i jego .context.json. Weryfikuj viewport, licznik próbek, dostępność draw calls i trójkątów oraz SHA manifestu. Zakończ Play Mode po serii; callback diagnostyczny sam się wyrejestruje. Skrypty nie zapisują zmian scen ani assetów.

Surowe raporty i zrzuty pozostają lokalnie w ignorowanym `unity/Logs/demo_2026-10-23/`: `179_far.png`, `city537_near.png`, `city537_far.png`. Zrzuty wykonano po próbach na pauzie i nie służą do pomiaru FPS. Brakuje jeszcze kompletnego zestawu zrzutów 179 z bliska i nagrania ruchu wymaganego do domknięcia #10. Cache Unity pozostawiono bez zmian.
