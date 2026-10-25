# Budynki LoD1 z Geoportalu: wycinek linii 179

Pełny odbiór #10, budżet wydajności, dowody i kolejność przygotowania lokalnych danych: [UNITY_DEMO_ACCEPTANCE.md](UNITY_DEMO_ACCEPTANCE.md).

Issue #4. Scena **`unity/Assets/Scenes/BusReplayTerrain.unity`** stawia na terenie NMT z ortofotomapą ([UNITY_TERRAIN.md](UNITY_TERRAIN.md)) i warstwach OSM ([UNITY_OSM.md](UNITY_OSM.md)) bryły budynków LoD1 GUGiK: 703 budynki na wycinku AGH / UR – Muzeum Narodowe – Jubilat. To wyłącznie wizualizacja: graf GTFS, `network.json` i DES się nie zmieniają.

![Wycinek z budynkami LoD1 na ortofotomapie](../images/buildings_179_overview.png)

![Budynki z włączoną mapą OSM](../images/buildings_179_map.png)

## Odtworzenie

W katalogu głównym repozytorium, przy wyłączonym Play, najpierw teren (jeśli jeszcze go nie ma), potem budynki:

```bash
uv sync --group geodata
uv run --group geodata fetch-geoportal --bbox 565800 243600 566800 244600 --out data/geoportal/rasters/179_muzeum
uv run --group geodata export-terrain
uv run --group geodata export-buildings
```

Otwórz `BusReplayTerrain` i kliknij Play. Pierwsze `export-buildings` pobiera archiwum powiatu Kraków (ok. 29 MB) do `data/geoportal/LoD1_Krakow_2024/1261.zip`; kolejne używają lokalnego pliku, a cały eksport trwa ok. 2 s. GML czytamy bezpośrednio z zipa, bez rozpakowywania ok. 570 MB arkuszy. `--refresh` pobiera kandydata do katalogu tymczasowego. Przed atomową podmianą dotychczasowego ZIP-a sprawdzane są opcjonalne SHA-256, CRC wszystkich plików, obecność arkuszy GML oraz poprawność XML i element główny CityGML 2.0 każdego arkusza. Błędny kandydat pozostawia stare archiwum i sidecar bez zmian; przy pierwszym pobraniu nie zostawia uszkodzonego cache. Kontrola XML czyta arkusze strumieniowo, bez rozpakowywania ich na dysk. Każde ponowne `export-terrain` zmienia manifest terenu, więc trzeba po nim powtórzyć `export-buildings`.

Ustawienia są w sekcji `unity_buildings` w `configs/config.yaml`. Obszar nie ma osobnego ustawienia: eksport używa `unity_terrain.bbox` i siatki z `terrain.json`. Duże dane zostają poza Gitem: archiwum i sidecar `1261.zip.meta.json` w `data/geoportal/LoD1_Krakow_2024/`, paczka dla Unity w `unity/Assets/StreamingAssets/data/buildings_179/`.

## Źródło i powtarzalność

Dane: Modele 3D budynków LoD1 2024, powiat Kraków (TERYT 1261), [Geoportal, modele 3D budynków](https://www.geoportal.gov.pl/pl/dane/inne-dane/modele-3d-budynkow/), licencja CC BY 4.0. Bezpośredni adres archiwum: `https://opendata.geoportal.gov.pl/InneDane/Budynki3D/LOD1/2024/12/1261.zip` (12 to województwo małopolskie). Napis „Budynki 3D LoD1: GUGiK, geoportal.gov.pl (CC BY 4.0)” jest w prawym dolnym rogu ekranu, nad atrybucją OSM, zawsze gdy budynki są widoczne.

Sidecar zapisuje URL, SHA-256, rozmiar i czas pobrania; to samo trafia do `buildings.json` razem z nazwami użytych arkuszy. Żeby wymusić konkretne archiwum, wpisz jego SHA-256 w `unity_buildings.zip_sha256` — niezgodny plik kończy eksport błędem.

Próba z 23.10.2026: archiwum SHA-256 `dff392bbb6e8…`, 90 arkuszy, z czego obszar przecinają dwa (`1261_M-34-64-d-d-1-2.gml`, `1261_M-34-64-d-d-1-4.gml`). W bbox leży w całości 710 budynków; 64 przecinające krawędź bbox i 7 stojących nad dziurą NMT pominięto, eksportowano 703 (14 z dziedzińcami). Wynik: 16 kafelków 250 m, 106 530 wierzchołków, 24 588 trójkątów ścian i 10 922 trójkąty dachów, 1,7 MB.

## Dane i osadzenie na terenie

Każdy budynek LoD1 GUGiK w tym obszarze to płaski graniastosłup: obrys na wysokości podstawy, dach na wysokości zmierzonej i pionowe ściany; w danych sprawdziliśmy dokładnie dwie wysokości na budynek i brak części `BuildingPart`. Współrzędne są w EPSG:2180 (kolejność wschód, północ), wysokości w EPSG:9651, czyli EVRF2007-NH — tym samym układzie co NMT (`PL-EVRF2007-NH`). Obrys z otworami (dziedzińce) zachowujemy; wielokąty podstawy łączymy, a niepoprawne naprawiamy (`make_valid`).

Eksport przelicza obrysy do lokalnego układu replayu (ten sam `LOCAL_CRS` co teren) i nadaje Y = H − `height_origin_m`, dokładnie jak `TerrainSurface`. **Wysokości gruntu nie dodajemy drugi raz** — dach ma bezwzględną zmierzoną wysokość. Podstawa LoD1 leży praktycznie na najniższym punkcie NMT pod obrysem (dla 710 budynków mediana różnicy −0,02 m, 5–95% od −1,0 do +0,2 m), więc na zboczu górna krawędź gruntu zostawiałaby szparę. Dlatego podstawę obniżamy do najniższego węzła NMT w komórkach przecinających rzeczywisty obrys minus 0,2 m (`base_margin_m`); budynku nigdy nie podnosimy. Teren jest liniowy w trójkątach siatki, więc minimum z węzłów przecinanych komórek stanowi bezpieczne dolne ograniczenie wysokości pod bryłą. Sprawdzamy faktyczne przecięcie komórek z wielokątem, z uwzględnieniem dziedzińców i wklęsłości; węzły komórek całkowicie poza bryłą nie wpływają na podstawę ani decyzję o NoData.

Pomijamy budynki przecinające krawędź bbox (przycięcie zostawiłoby otwartą bryłę) i budynki, których obrys przecina komórkę z węzłem bez danych NMT; liczniki są w `buildings.json` (`counts`) i w logu.

## Paczka dla Unity

`buildings.json` (schema_version 1) zapisuje origin, lokalny prostokąt, bbox EPSG:2180, SHA-256 manifestu terenu, odniesienie wysokości, źródło, atrybucję, liczniki, trzy punkty kontrolne (największe budynki: id, środek w EPSG:2180 i lokalnie, wysokość dachu) i listę siatek. Siatki są w kafelkach 250 m według środka obrysu, po jednym pliku na kafelek: `buildings_<generacja>_<ix>_<iz>.bin`, little-endian `int32 V`, `int32 Iw`, `int32 Ir`, `float32[3V]` (x, y, z w metrach lokalnych), `int32[Iw]` ściany, `int32[Ir]` dachy. Ściany mają własne wierzchołki, więc `RecalculateNormals` daje płaskie cieniowanie. Trójkąty są skierowane na zewnątrz (normalna Unity `cross(v1 − v0, v2 − v0)`), także ściany dziedzińców; testy sprawdzają to dla obu stron. Eksport usuwa pliki starszych generacji.

W Unity `BuildingsView` sprawdza manifest, SHA-256 manifestu terenu i SHA-256 każdego pliku, a dopiero potem tworzy obiekty: jeden `MeshRenderer` na kafelek z dwiema podsiatkami i dwoma matowymi materiałami (jasne ściany, ciemniejsze dachy), kopiami oświetlonego `Bus.mat` (URP/Lit). To 16 obiektów i 32 wywołania rysowania dla całego wycinka.

## Sterowanie i zachowanie przy problemach

- Przycisk **Budynki** w panelu sterowania oraz klawisz **B** pokazują i ukrywają bryły razem z atrybucją. Domyślnie budynki są widoczne. Przełącznik jest niezależny od **Mapa OSM** / **M**, więc można zestawić ortofotomapę lub mapę z budynkami i bez nich.
- Brak paczki, uszkodzony plik, złe SHA-256 albo paczka zbudowana dla innego terenu **nie zatrzymują replayu**: scena działa bez budynków, przycisk jest nieaktywny, a u góry pojawia się żółty komunikat z powodem i poleceniem. `BusReplay` pozostaje bez budynków. `BusReplayCity` korzysta z osobnej paczki całego miasta opisanej poniżej.

## Kontrola zgodności

![Ten sam kadr z góry: ortofotomapa bez budynków i z budynkami](../images/buildings_179_check.png)

Próba w Play Mode (Linux, Unity 6000.6.6f1, MCP), 23.10.2026: konsola „wczytano 703 budynkow LoD1”, bez błędów. Na zrzutach z góry obrysy pokrywają się z dachami i cieniami na ortofotomapie przy AGH, Muzeum Narodowym i kamienicach przy Al. Mickiewicza. Dach wysokiego budynku przy brzegu kadru odchyla się od środka przez perspektywę kamery, a sama ortofotomapa nie jest prawdziwą ortofotomapą (dachy na zdjęciu są lekko przesunięte). Z ukosa i z poziomu ulicy budynki stoją na terenie, bez szpar i bez zapadania. Punkty kontrolne z `buildings.json` (np. budynek `28BA1C4E-9D15…`, E 566089, N 244095, lokalnie x −977, z −140) pozwalają powtórzyć porównanie w innej skali.

## Ograniczenia

- LoD1 to bryły z płaskim dachem: bez kształtu dachów, detali elewacji i tekstur. Wysokość jest wysokością zmierzoną (`measuredHeight`), nie liczbą kondygnacji.
- Część dziedzińców widocznych na ortofotomapie nie ma otworu w LoD1 (np. duży gmach z dziedzińcem przy przystanku Muzeum Narodowe) — tak jest w danych źródłowych.
- 64 budynki na krawędzi wycinka i 7 nad dziurą NMT są pominięte; przy krawędziach widać więc przerwy w zabudowie.
- Lokalny LoD2 z 2017 r. zostaje późniejszą opcją po sprawdzeniu aktualności. Integracja całego miasta (`BusReplayCity`) jest częścią #10; opis aktualnego wariantu znajduje się poniżej.


## Sceny DES i porównania na mapie city_179

`BusReplayDes179` i `BusReplayComparison179` korzystają z osobnego eksportu `buildings_city_179/buildings.json`, dopasowanego do obecnej mapy `city_179/city.json`. Dane LoD1 2024 są już rozpakowane lokalnie w `data/geoportal/LoD1_Krakow_2024/` (90 arkuszy, 571727933 B); nie trzeba ich pobierać ani tworzyć dodatkowej kopii ZIP. Odtworzenie:

```bash
uv run --group geodata export-buildings --gml-dir data/geoportal/LoD1_Krakow_2024 --city-manifest unity/Assets/StreamingAssets/data/city_179/city.json --out unity/Assets/StreamingAssets/data/buildings_city_179
```

`--gml-dir` odczytuje istniejące arkusze bez pobierania, a pochodzenie eksportu zawiera listę plików z SHA-256 i wspólny hash tej listy. Bez tej opcji pozostaje wcześniejsze pobieranie ZIP-a. Dla mapy miasta wymagany jest osobny `--out`, aby nie zastąpić paczki starego fragmentu terenu.

Eksport wybiera budynki w obrębie załadowanych kafelków miasta, obsługuje bryły przecinające ich granice i sprawdza sumy plików NMT. Podstawę obniża do minimum węzłów komórek przecinających obrys we wszystkich poziomach LOD, żeby przy zmianie szczegółowości terenu nie pojawiały się szczeliny. Dach pozostaje na zmierzonej wysokości LoD1. `surface_kind: city`, `city_manifest_sha256`, datum i `height_origin_m` wiążą paczkę z konkretną mapą; Unity odrzuca paczkę innej mapy lub o innym odniesieniu wysokości. Po zmianie manifestu miasta należy powtórzyć eksport budynków.

Próba lokalna 23.10.2026: 10792 budynki (109 z dziedzińcami), 310 siatek, 1150833 wierzchołki i 18417048 B plików binarnych. Z prostokąta źródłowego odrzucono 8995 budynków poza rzeczywiście wybranymi kafelkami oraz 223 przecinające krawędź prostokąta źródłowego; w tym eksporcie nie było odrzuceń NoData. To zabudowa obecnej mapy linii 179, a nie całego Krakowa. Kontrola: [raport](../benchmarks/city179_buildings_2026-10-23.json).

Przycisk „Budynki” i klawisz B działają niezależnie od mapy OSM, GPS i DES. Zmiana scenariusza nie przebudowuje zabudowy i zachowuje jej widoczność. Pierwotny `BusReplayTerrain` oraz jego mała paczka budynków pozostają osobno dostępne. Renderery siatek korzystają ze standardowego odrzucania poza kadrem; wszystkie siatki tej paczki są w pamięci, bez osobnego streamingu budynków. To lokalny pokaz wycinka 179; rozszerzenie na całe miasto i systematyczny benchmark pozostają w #10.

## Próba LoD1 całego Krakowa (24.10.2026)

Na `main` po PR #64 sprawdzono istniejący loader w `BusReplayCity`, bez zapisywania zmiany konfiguracji sceny. Osobna lokalna paczka `buildings_krakow/buildings.json` zawiera 91257 budynków z tych samych 90 arkuszy LoD1 2024, w tym 245 brył z dziedzińcami. Wszystkie mieszczą się na obecnej mapie miasta; nie było odrzuceń NoData ani poza terenem. Sprawdzono zgodność SHA manifestu miasta i wszystkich 3976 plików siatek, długości buforów, skończoność współrzędnych oraz zakres indeksów. Łącznie: 7036539 wierzchołków, 2345513 trójkątów, 112632336 B plików binarnych.

Odtworzenie przez zwykły eksporter:

```bash
uv run --group geodata python -m krakbus.viz.export_buildings --gml-dir data/geoportal/LoD1_Krakow_2024 --city-manifest unity/Assets/StreamingAssets/data/city_krakow/city.json --out unity/Assets/StreamingAssets/data/buildings_krakow
```

Oryginalne obliczanie podstawy sprawdza każdy budynek względem wszystkich siatek NMT. Pierwszą próbę przerwano przed publikacją paczki. Do przygotowania danych pomiarowych użyto `tools/unity/export_city_buildings_probe.py` z identycznymi argumentami: lokalny filtr prostokątów pomija siatki rozłączne z obrysem, a dla kandydatów wywołuje dotychczasowy algorytm minimum. Nie zmienia źródeł produkcyjnego eksportera. Pierwsze 30 zapytań i co 10000. zapytanie porównano z pełnym przeszukiwaniem; wyniki były identyczne. Z filtrem ponowiono także komplet 24 testów odczytu/eksportu. Ta ścieżka przygotowała paczkę w około 70 s, łącznie z odczytem źródeł i budową siatek.

Przy wyłączonym Play można ustawić w komponencie `ReplayApp` sceny `BusReplayCity`: `loadBuildings=true` i `buildingsFile=buildings_krakow/buildings.json`, następnie uruchomić scenę. Samo włączenie flagi z domyślną ścieżką `buildings_179` nie wystarcza: paczka musi być powiązana z SHA `city_krakow/city.json`. W tej próbie załadowano ją tylko do bieżącej sesji Play przez `tools/unity/benchmark_city_buildings.csx`; zapisany zasób sceny nadal ma `loadBuildings=false`. Brak paczki pozostawia dotychczasową obsługę ostrzeżenia i replay bez budynków.

Wczytanie samej warstwy zajęło 4031 ms. Suma `Profiler.GetRuntimeMemorySizeLong` siatek budynków wyniosła 215996280 B (206 MiB); nie jest to szczyt pamięci procesu. Wszystkie siatki są rezydentne również po ukryciu warstwy. Przycisk Budynki działa, a kontrola funkcjonalna potwierdziła wybór autobusu, seek, cykl ×1/×2/×4 i zachowanie zatrzymanego czasu oraz pozycji przy skalowaniu.

Próby renderowania: Apple M1 Pro, 16 GiB, Metal, Unity 6000.6.6f1, Game View 2560×1440, 5 s rozgrzewki + 30 s pomiaru, ten sam początek replayu i skala autobusów ×1. We wszystkich czterech próbach fokus był potwierdzony przez cały obserwowany okres; na końcu mapa i sieć nie miały oczekujących przebudów. [Pełny raport](../benchmarks/city_krakow_buildings_probe_2026-10-24.json).

- Daleko, wysokość 24800 m: bez budynków mediana/p95 14,59/18,92 ms, z budynkami 35,98/38,19 ms. Mediana wywołań rysowania wzrosła 3174→19081, liczba trójkątów 1993142→6684260.
- Blisko, wysokość 650 m przy AGH/Muzeum: bez budynków 4,85/6,36 ms, z budynkami 4,94/5,70 ms. Wywołania rysowania 344→593. Jedna sekwencja nie uzasadnia wniosku o poprawie p95 po włączeniu budynków.

W każdej próbie wykonano dwa zrzuty w trakcie pomiaru, co mogło zawyżyć ogony rozkładu i maksimum; nie używamy tych maksimów do wnioskowania o przycięciach samego renderowania. Porównanie on/off mierzy widoczność przy załadowanych siatkach, nie oszczędność pamięci. Ostrzeżenie Graphics Ring Buffer nadal było obecne w sesji; nie odnotowano błędów loadera. LoD1 oznacza tutaj format prostych brył, a nie mechanizm przełączania szczegółowości zależny od kamery. Istnieje standardowe odrzucanie siatek poza kadrem, lecz szeroki widok nadal rysuje prawie całe miasto. Dalsza optymalizacja może dotyczyć ukrywania małych brył z daleka, uproszczonego widoku ogólnego i kosztu cieni; nie wprowadzono jej w tej próbie.

Zrzuty blisko/daleko i 8-sekundowe nagranie `city_buildings_motion.mp4` pozostają lokalnie w `unity/Logs/city_buildings_2026-10-24/`, poza Git. Nagranie powstało po benchmarku z 40 klatek przy prędkości replayu ×10; zapis pozycji potwierdził ruch ponad 1 m dla 26 pojazdów oraz wzrost czasu symulacji. Nie jest to nagranie oceny FPS. Źródła, gotowa paczka i cache Unity pozostają lokalne. Pełny czas startu sceny oraz końcowy odbiór #10 nadal są otwarte.

## Widoczność kafelków i cienie w BusReplayCity

Scena ma zapisane `loadBuildings=true` oraz `buildingsFile=buildings_krakow/buildings.json`. Po przygotowaniu mapy miasta i arkuszy LoD1 można wygenerować paczkę poleceniem z sekcji próby powyżej. Szybsze przygotowanie z tymi samymi regułami geometrii i filtracją rozłącznych siatek NMT:

```bash
uv run --group geodata python tools/unity/export_city_buildings_probe.py --gml-dir data/geoportal/LoD1_Krakow_2024 --city-manifest unity/Assets/StreamingAssets/data/city_krakow/city.json --out unity/Assets/StreamingAssets/data/buildings_krakow
```

Eksporter przekazuje `unity_buildings.rendering` z configs/config.yaml do buildings.json. Cztery wymagane wartości to `visibility_screen_height=0.025`, `shadow_screen_height=0.18`, `hysteresis_ratio=0.8`, `update_interval_s=0.1`. Python sprawdza je przed publikacją, a Unity przy odczycie. Niekompletna lub błędna sekcja jest odrzucana; starszy manifest bez sekcji zachowuje pełne renderowanie. Dotychczasowe paczki wycinka/179 pozostają zgodne bez regeneracji.

`BuildingsView` przechowuje referencje rendererów kafelków. Przy zmianie kamery przybliża wysokość ekranową siatki przez promień kuli obejmującej jej bounds względem odległości i pionowego FOV; dla projekcji ortograficznej używa orthographicSize. Poniżej progu wyłącza renderer, a bliżej włącza go ponownie. Cienie wymagają większej wysokości ekranowej niż sama bryła. W paśmie histerezy zachowuje poprzedni stan: ukrywanie następuje przy 80% progu pokazywania. W pełnym oddaleniu szczegół budynków może zniknąć, a kontekst miasta pozostaje na mapie; przy zbliżeniu wracają pełne siatki.

To selekcja całych scalonych siatek około 250 m, a nie pojedynczych domów ani nowa uproszczona geometria dalekiego miasta. Przejścia mają histerezę, ale nie płynne zanikanie. Geometria i wysokości nie zmieniają się. Ukrycie nie zwalnia pamięci siatek. Aktualizacja używa czasu niezależnego od zegara replayu i wykonuje przegląd kafelków tylko po zmianie kamery, najwyżej co 0,1 s. Pauza replayu nie blokuje LOD, a ręczne wyłączenie Budynków pozostaje nadrzędne. Brak kamery przywraca pełny widok; `SetDistanceOptimization(false)` pozwala wykonać diagnostyczne porównanie bez ponownego ładowania danych.

Pełny czas startu mierzy `tools/unity/probe_city_startup.csx` uruchomiony w Edit Mode przez MCP. Czeka na aktywne okno, mierzy od żądania Play do gotowości floty, ogólnego terenu i sieci oraz potwierdza 30 kolejnych gotowych klatek. Wymaga istniejącego ustawienia DisableDomainReload, aby callback przetrwał wejście w Play; nie zmienia ustawień edytora. Mierzy start sceny w już otwartym edytorze, z rozgrzanym cache plików, nie zimny start aplikacji Unity.

Po zakończeniu startu `tools/unity/benchmark_building_visibility.csx` porównuje pełne i ograniczone renderowanie blisko, daleko i podczas ruchu kamery. Czeka na zakończenie przygotowania statycznego widoku, potwierdza fokus całego pomiaru i zapisuje liczbę włączonych kafelków/cieni. Nie wykonuje zrzutów w mierzonym okresie. Za każdym razem wybierz nowy katalog, aby zachować poprzednie raporty. Wyniki i ograniczenia najnowszej próby uzupełnia raport wydajności.

## Testy

```bash
uv run --group geodata pytest tests/ingest/test_lod1.py tests/viz/test_export_buildings.py -q
uv run ruff check src tests
```

Unity: EditMode przez Test Runner albo MCP `run_tests`, assembly `BusReplay.Tests` (`BuildingsTests`).
