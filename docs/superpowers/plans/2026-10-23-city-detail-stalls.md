# Usunięcie przycięć podczas zmiany LOD miasta

**Cel:** przenieść odczyt, walidację i obliczanie geometrii poza główny wątek, zachowując geometrię, NoData, krawędzie terenu i dotychczasowy kafelek do bezpiecznej podmiany. Bez zmiany scen, danych wejściowych i cache Unity.

**Podejście:** jeden przygotowywany zestaw zmiany LOD naraz. Zadanie w tle operuje wyłącznie na zwykłych danych; tworzenie tekstur, siatek i obiektów Unity pozostaje na głównym wątku, rozłożone na etapy. Wynik obejmuje docelowy kafelek i zmienione krawędzie jego sąsiadów. Podmiana następuje dopiero po zakończeniu przygotowania. Ruch kamery unieważnia zadanie; jego rezerwacja pamięci pozostaje zajęta do zakończenia pracy. Błąd zachowuje poprzedni widok.

Alternatywy: samo ograniczenie liczby kafelków na klatkę nie ogranicza kosztu pojedynczego wywołania; trwałe obniżenie jakości zmienia wygląd pokazu. Wybrano zachowanie jakości i przygotowanie danych w tle. Dekodowanie/upload pojedynczej tekstury przez Unity nadal może przekroczyć nominalny budżet; pomiar po zmianie musi ujawnić ten koszt.

- [x] RED: test, że pierwszy Tick jedynie planuje szczegół i nie zastępuje widoku ogólnego.
- [x] Wydzielić bufory geometrii bez obiektów Unity i przygotowanie danych próbkowania krawędzi; zachować synchroniczne API dla starych scen i testów.
- [x] Przygotowywać pliki, geometrię i krawędzie w tle; przesyłać zasoby na głównym wątku etapami.
- [x] Wprowadzić pojedyncze oczekujące zadanie w CityView, wspólne zatwierdzenie zmiany i sąsiadów, anulowanie po ruchu kamery oraz zwolnienie rezerwacji po zakończeniu zadania.
- [x] Sprawdzić uszkodzone dane, anulowanie przed publikacją, zgodność projekcji i próbkowania oraz pełne EditMode.
- [x] Zmierzyć tę samą zmianę daleko/blisko, sprawdzić wygląd i pamięć; zaktualizować raport, dziennik i kamień milowy. Bez commitu/PR do czasu żądania użytkownika.

## Dalsza diagnoza: przebudowa sieci tras

Pomiary pojedynczych fragmentów wykazały około 34–36 ms synchronicznej przebudowy przy L0. Nominalne 4 ms było sprawdzane dopiero po całym fragmencie, więc nie ograniczało tego przycięcia.

- [x] Odtworzyć synchroniczne tworzenie geometrii testem, potem wydzielić przygotowanie czterech buforów siatki bez obiektów Unity.
- [x] Przygotować niezależną kopię zestawu niezmiennych fragmentów terenu i liczników próbkowania mostów; zachować topologię linii i NoData.
- [x] Przesyłać gotowe siatki na głównym wątku z budżetem, zachować stary korzeń do publikacji i odrzucać wyniki starszej rewizji terenu.
- [x] Sprawdzić zwalnianie siatek nigdy nieaktywnego kandydata oraz pojedyncze zadanie także po przerwaniu przez synchroniczne Refresh; pełne EditMode 169/169 i ponowny przegląd bez uwag.
- [x] Powtórzyć pomiar zbliżenia/oddalenia i dopisać wynik do raportu; zachować brak commitu/PR.

## Dalsza diagnoza 24.10: alokacje podczas aktualizacji floty

Profiler z zapisem stosów GC.Alloc wskazał 319510 bajtów/1074 zdarzenia w pojedynczej aktualizacji 537 autobusów, wywołanych przez powtarzane wyszukiwanie brakującego Renderer w BusView.EnsureInit. Cała próbka ReplayApp.Update miała 375008 bajtów. Jest to ścieżka edytora; nie zakładamy identycznego kosztu w zbudowanej aplikacji.

- [x] Potwierdzić stos alokacji i odtworzyć go testem rzeczywistego prefabu (598016 bajtów w 1000 wywołaniach po rozgrzaniu).
- [x] Zastąpić oba wyszukiwania opcjonalnych komponentów przez TryGetComponent; zachować ponowne wykrywanie później dodanego Renderer i kolory opóźnień.
- [x] Pełne EditMode 171/171, przegląd bez uwag; po poprawce ta sama pętla testowa bez wzrostu sterty. W próbce aktualizacji pełnej floty znika stos EnsureInit; całkowite alokacje próbki 52058 bajtów. Próbki mają różne pozycje/czas, więc nie są ścisłym porównaniem wszystkich pozostałych stosów.
- [x] Zakończyć zwykły pomiar zbliżenia/oddalenia z wyłączonym Profilerem i zapisać ograniczenia; bez commitu/PR.

## Dalsza diagnoza 24.10: klucze próbkowania wysokości i identyfikatory mostów

Stosy poprzedniej próbki pokazały 40298 bajtów CitySurface.TryHeight i 11632 bajty BridgeProfiles.TryRouteHeight. Wysokości używały sklejanych kluczy tekstowych kafelków, a rozpoznawanie mostu ponownie sklejało identyfikator każdego odcinka.

- [x] Odtworzyć alokacje w rozgrzanych pętlach: RED wysokości 217088 bajtów / 1000 iteracji, mosty 368640 bajtów / 10000 zapytań. Licznik per-thread w tym Mono nie ujawniał alokacji, więc testy używają licznika sterty Unity po GC.Collect.
- [x] Zmienić wewnętrzne klucze kafelków na parę liczb, parsując kanoniczne IX_IZ przy publikacji; zachować ujemne współrzędne, NoData, narożniki i niezależność snapshotów.
- [x] Przygotować identyfikatory odcinków mostów przy BindNetwork; zachować reset po ponownym wiązaniu, wybór najbliższego odcinka i odrzucanie niejednoznaczności.
- [x] Pełne EditMode 175/175, przegląd bez uwag. Pętle testowe bez wzrostu sterty; w próbce ReplayApp.Update pozostało 128 bajtów / 1 zdarzenie z tablicy frustum, bez obu poprzednich stosów.
- [x] Zakończyć diagnozę wolnych klatek i zwykły benchmark oraz zapisać ograniczenia; bez commitu/PR.

## Końcowy przegląd przed PR (24.10)

- [x] Odtworzyć wyciek nieaktywnego kandydata: dwa warianty anulowania nie zwalniały siatki, a całkowicie przygotowany kandydat zachowywał teksturę po Dispose.
- [x] Wprowadzić jawne, idempotentne ReleaseResources przy anulowaniu, błędzie synchronicznego ładowania i OnDestroy; zachować zewnętrzne szablony materiałów.
- [x] Testować obie tekstury, siatkę, materiał i podwójne Dispose; pełne 176/176 EditMode, 560/560 pytest i Ruff bez uwag; ponowny przegląd bez uwag.
- [x] Zachować historyczne SHA i wyniki FPS sprzed końcowej poprawki; dokumentacja wyraźnie oznacza brak nowej serii FPS po niej. Publikacja commitu i PR autoryzowana przez użytkownika; bez merge i bez zamykania #10.
