# Unity — mapa całego Krakowa: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rozszerzyć teren, ortofotomapę i obecny styl OSM sceny `BusReplayTerrain` z wycinka 1 × 1 km na całe miasto Kraków, z działającym replayem i potwierdzonym pokryciem.

**Architecture:** Python przygotowuje lokalną paczkę `city.json` ze wspólną siatką kafelków i zagnieżdżonymi poziomami szczegółowości. Unity utrzymuje widok ogólny oraz ograniczony cache szczegółów; wspólny sampler odpowiada renderowanej geometrii, a jego zmiany odświeżają zależne obiekty. Przetwarzanie geo pozostaje w Pythonie, bez pobierania map z internetu w trakcie replayu.

**Tech Stack:** Istniejące Python/uv, rasterio, numpy, shapely, pyosmium, YAML; Unity 6000.6.6f1, C#, Newtonsoft.Json, Unity MCP i Unity CLI. Nie aktualizować pakietów Unity w ramach tego zadania.

**Spec:** [2026-10-21-unity-city-map-design.md](../specs/2026-10-21-unity-city-map-design.md), zatwierdzona przez użytkownika 21.10.2026. Plan zatwierdzony; wykonanie inline. Stan i odstępstwa: [UNITY_CITY.md](../../unity/UNITY_CITY.md) oraz lokalny ledger.

## Global Constraints

- Obszar: miasto Kraków w granicach administracyjnych; prostokąt danych może wykraczać poza granicę. Wynik dla podzbioru nie kończy #57.
- Origin 50.0617/19.9373, lokalny układ `krakbus.viz.geo`, datum PL-EVRF2007-NH, wspólne `height_origin_m=200.0`. Pierwszy wiersz wysokości południowy, góra PNG północna, wysokości bezwzględne i little-endian.
- Wartości początkowe: kafelek 1000 m, siatki 257/129/65/33, tekstury 1024/512/256/128. Zagnieżdżone węzły i zszyte brzegi LOD, jawne NoData; nie stosować Y=0 jako zastępstwa brakujących danych.
- Zachować `BusReplay`, dotychczasowe paczki `terrain_179`/`osm_179`, przełącznik stylu, sterowanie czasu, wybieranie autobusów i obecne poprawki NoData.
- Kod Python w `src/krakbus/`, wartości konfigurowalne w `configs/config.yaml`, `logging` zamiast `print`. Używać `uv run`; grupy `geodata` i `visualization` przy testach wymagających ich zależności.
- Nie edytować `TEMAT.md`, cudzej specyfikacji #31 ani `ShelterGlass.mat`. Nie wersjonować `data/` ani dużych eksportów StreamingAssets. Markdown: jeden akapit w jednej fizycznej linii.
- Po zakończeniu implementacji wpisać rzeczywiste wyniki i ograniczenia na górze `docs/DZIENNIK.md`, odczytać autora z `git config user.name`, zaktualizować tor U. Commity tylko zakresu zadania, tematy `(feat|fix|docs|style|chore) opis`, bez stopek AI.
- Edytor działa z głównego checkoutu. Przed pierwszą zmianą kodu sprawdzić izolację, stan gałęzi i pozostałą pracę; nie przełączać gałęzi innego agenta. Preferowany samodzielny przebieg w tej rozmowie; decyzja użytkownika następuje po przeglądzie planu.

## Review Focus

- Stary indeks miasta i nowa częściowo wygenerowana paczka: przerwanie nie może podmienić działającego eksportu; test w zadaniu 4.
- Kamera szybko przemieszczana przy zapełnionym cache: spóźniony wynik ładowania nie może odtworzyć wypartego kafelka lub przekroczyć limitu; test w zadaniu 7.
- Wspólny narożnik czterech kafelków i NoData po jednej stronie: poprawna powierzchnia nadal jest dostępna; test w zadaniu 5.
- Zmiana LOD podczas pauzy replayu: trasy, przystanki i wybrany autobus muszą odświeżyć wysokości mimo zatrzymanego czasu; test w zadaniu 8.
- Dwie krzyżujące się trasy na różnych poziomach: profil mostowy nie może podnosić dolnej trasy ani każdego pobliskiego GPS; test w zadaniu 8.

## Podział plików i kontrakty

Nowy pakiet Python `src/krakbus/viz/city/`: `model.py` — konfiguracja i walidacja indeksu; `boundary.py` — granica OSM i plan kafelków; `rasters.py` — źródła i reprojekcja oknami; `layers.py` — przestrzenny eksport OSM; `bundle.py` — publikacja i coverage; `bridges.py` — profile mostowe; `cli.py` — etapy komendy. Testy w `tests/viz/city/`, dane syntetyczne tworzone w katalogach tymczasowych.

Nowe C# w `Core/`: `CityManifest.cs`, `IReplaySurface.cs`, `CitySurface.cs`, `CityTileSelection.cs`, `BridgeProfiles.cs`. W `Runtime/`: `CityView.cs`, `CityTileView.cs`, `CityTileCache.cs`, `CityNetworkView.cs`. Każdy nowy asset i katalog otrzymuje stabilne `.meta` wygenerowane przez edytor; żadne `Library/` nie trafia do Git.

`city.json` v1: origin, CRS/datum i height origin, granica GeoJSON i SHA źródła, bbox lokalny i EPSG:2180, `tile_size_m`, lista poziomów, lista kafelków oraz `runtime`. Kafelek: `id`, `ix`, `iz`, lokalny prostokąt i `levels`; poziom: numer, grid/texture size, ścieżki heights/mask/texture/OSM, SHA i bajty. Dodatkowo referencja do `bridges.json` i raportu coverage. Wszystkie ścieżki względne wobec katalogu niezmiennej generacji; indeks główny wskazuje konkretną generację.

## Zadanie 1: kontrakt miasta i konfiguracja

**Pliki:** utworzyć `city/__init__.py`, `city/model.py`, `tests/viz/city/test_model.py`, `Core/CityManifest.cs`, `EditMode/CityManifestTests.cs`; zmodyfikować `configs/config.yaml`.

**Interfejsy:** `load_city_settings(config: Path) -> dict`, `validate_city_manifest(value: dict) -> dict`; C# `CityManifest.Parse(string json) -> CityManifest`. Indeksy kafelków są całkowite; poziom 0 oznacza największą szczegółowość, 3 widok ogólny. Manifest C# ma odpowiedniki wszystkich pól potrzebnych do ładowania i walidacji.

- [x] Napisać testy `test_nested_levels_and_safe_relative_paths`: poziomy 257/129/65/33 i 1024/512/256/128 przechodzą; `../x`, ścieżka bezwzględna, NaN, pusty/hash niespełniający SHA-256, powtórzone ID i niezgodne granice kończą się błędem. `CityManifestTests` sprawdzają ten sam syntetyczny indeks.
- [x] Uruchomić `uv run --group geodata pytest tests/viz/city/test_model.py -q`; potwierdzić błąd brakującej implementacji, a nie zależności.
- [x] Zaimplementować walidację i sekcję `unity_city`: osobne katalogi `data/geoportal/city`, `data/osm/city`, `unity/Assets/StreamingAssets/data/city_krakow`; rozmiary ze specyfikacji. Początkowe limity runtime: 256 MiB tekstur, 128 MiB geometrii szczegółowej, 32 szczegółowe kafelki, 4 ms budowania zasobów na klatkę; raportować i wliczać zasoby widoku ogólnego osobno.
- [x] Powtórzyć testy Python; przez MCP uruchomić EditMode `CityManifestTests` i sprawdzić wynik oraz konsolę kompilacji.
- [x] Utworzyć commit `(feat) kontrakt i konfiguracja kafelkowej mapy miasta`, stage tylko wymienionych plików i ich `.meta`.

## Zadanie 2: granica Krakowa i deterministyczny plan źródeł

**Pliki:** `city/boundary.py`, `tests/viz/city/test_boundary.py`; użyć istniejącego `ingest/osm.py::ensure_pbf`, bez zmiany jego bezpiecznego odświeżania.

**Interfejsy:** `read_city_boundary(pbf: Path) -> dict` zwraca GeoJSON, identyfikator relacji i pochodzenie; `plan_city(boundary: dict, settings: dict) -> dict` zwraca kafelki X/Z oraz źródłowe bbox EPSG:2180 z zakładką. Indeksy `ix/iz` zakotwiczone w wielokrotnościach 1000 m względem lokalnego zera. Wszystkie kafelki pokrywają prostokąt miasta; coverage liczy właściwą granicę oddzielnie.

- [x] Napisać testy: `test_boundary_requires_unambiguous_city_relation`, `test_plan_covers_city_and_shared_edges`, `test_negative_indices_and_projection_margin`. Sprawdzić brak/niejednoznaczność relacji, multipolygon, ujemne X/Z i identyczne współrzędne wspólnych krawędzi; każdy fragment granicy musi leżeć wewnątrz sumy kafelków.
- [x] Uruchomić `uv run --group geodata pytest tests/viz/city/test_boundary.py -q` i potwierdzić RED.
- [x] Wyodrębnić relację administracyjną na podstawie nazwy Kraków, `boundary=administrative`, `admin_level=8`; zapisać wszystkie tagi i zweryfikować geometrię. Gdy kandydat nie jest jednoznaczny, odmówić zamiast wybierać największy obiekt. Wyznaczyć bbox przez transformację całej geometrii i dodać zakładkę co najmniej dwóch pikseli źródłowych dla interpolacji.
- [x] Potwierdzić GREEN. Odczytać realny PBF, zapisać lokalny plan i sprawdzić geometrię, liczbę kafelków, przewidywaną liczbę zapytań i bajtów przed pobieraniem rastrów.
- [x] Commit `(feat) granica Krakowa i plan kafelkow mapy`.

## Zadanie 3: eksport rastrów i zagnieżdżonych poziomów

**Pliki:** `city/rasters.py`, `tests/viz/city/test_rasters.py`; ewentualne wspólne pomocniki w `viz/export_terrain.py`, z zachowaniem dotychczasowego publicznego `export_terrain`.

**Interfejsy:** `prepare_sources(plan: dict, settings: dict) -> dict` zapisuje katalog źródeł i ich SHA; `export_raster_tile(tile: dict, sources: dict, settings: dict, out: Path) -> dict` zwraca poziomy kafelka. Pobieranie korzysta z istniejącego `fetch_area`, lecz każda partia ma własny stabilny katalog cache i mieści się w limitach.

- [x] Napisać `test_adjacent_tiles_share_heights_and_north_texture`, `test_nested_lods_preserve_nodata`, `test_source_windows_are_bounded`, `test_resume_and_changed_sources`. Syntetyczny gradient i RGB wykazują identyczne wysokości na brzegach, właściwą orientację, równość wspólnych węzłów LOD, zachowanie pojedynczej dziury i brak odczytu całej mozaiki.
- [x] Potwierdzić RED: `uv run --group geodata pytest tests/viz/city/test_rasters.py -q`.
- [x] Zaimplementować reprojekcję na wspólną lokalną siatkę z okien źródłowych; jednorazowy bufor nie przekracza limitu mozaiki istniejącego eksportera. Niższe wysokości pobierać z węzłów nadrzędnych; maski zachowują brak pokrycia we wnętrzu większej komórki, nie tylko na jej narożnikach. Tekstury downsamplować z właściwą maską i zakładką, żeby nie wprowadzać szwów. Źródła WCS i ich rozdzielczości pochodzą z konfiguracji; cache sprawdza parametry i SHA.
- [x] Potwierdzić GREEN i regresję `tests/viz/test_export_terrain.py` oraz `tests/ingest/test_geoportal.py`. Wygenerować lokalny zestaw 2 × 2 sąsiednich kafelków obejmujący istniejący wycinek; zapisać statystyki pamięci etapu.
- [x] Commit `(feat) okienkowy eksport rastrów miasta i poziomow LOD`.

## Zadanie 4: warstwy OSM, publikacja paczki i CLI

**Pliki:** `city/layers.py`, `city/bundle.py`, `city/cli.py`, `tests/viz/city/test_layers.py`, `tests/viz/city/test_bundle.py`, `tests/viz/city/test_cli.py`; zmienić `pyproject.toml`.

**Interfejsy:** `export_osm_tile(tile: dict, features: list, terrain: dict, settings: dict, out: Path) -> dict`; `check_coverage(manifest: dict, root: Path) -> dict`; `publish_city(staging: Path, destination: Path) -> dict`; `cli.main()`. Nowa komenda `export-city --stage plan|fetch|export|check|all --config PATH [--resume] [--tile ID]`. Selekcja `--tile` tworzy jawnie niekompletną paczkę testową i nie może podmienić kompletnego indeksu miasta.

- [x] Napisać testy: przycięcie warstw do kafelków/poziomów, otwory w wodzie, zgodność z lokalną triangulacją terenu, brak ponownego czytania PBF dla każdego kafelka; błędny SHA, przerwanie publikacji, zmiana configu przy resume i coverage z brakującym kafelkiem. `test_failed_publish_preserves_previous_city` wymaga niezmienionych bajtów starego indeksu i plików po zasymulowanym błędzie.
- [x] Potwierdzić RED: `uv run --group geodata pytest tests/viz/city/test_layers.py tests/viz/city/test_bundle.py tests/viz/city/test_cli.py -q`.
- [x] Użyć jednego snapshotu obiektów OSM oraz indeksu przestrzennego; eksportować każdą warstwę kafelka osobno, z krokami i wysokościami danego LOD. Poziomy 0/1 zachowują wszystkie obecne klasy, 2/3 mogą pomijać footway/path/steps i upraszczać obrysy z tolerancją nie większą niż połowa kroku geometrii. Sprawdzić SHA i limity plików przed atomowym zastąpieniem indeksu; zapisać coverage NMT/RGB miasta i replayu oraz błędy źródeł. Uzupełnić entry point i walidację etapów CLI.
- [x] Potwierdzić GREEN oraz regresje `test_export_osm.py`, `test_osm_layers.py` i `tests/ingest/test_osm.py`. `export-city --stage check` odmawia kompletności po usunięciu jednego wymaganego kafelka.
- [x] Commit `(feat) paczka miasta z OSM coverage i wznawialnym eksportem`.

## Zadanie 5: wspólny sampler powierzchni i zgodność starego replayu

**Pliki:** `Core/IReplaySurface.cs`, `Core/CitySurface.cs`, `Core/TerrainSurface.cs`; zmienić `CameraRig.cs`, `BusView.cs`, `BusFleet.cs`, `NetworkRenderer.cs`, `StopFurniture.cs` i pozostałe odczyty `ReplayApp.Surface`; testy `CitySurfaceTests.cs` i dotychczasowe testy terenu/modeli.

**Interfejsy:** `IReplaySurface` udostępnia `Rect Bounds`, `bool Contains(float x,float z)`, `bool TryHeight(float x,float z,out float y)`, `float SpacingAt(float x,float z)` i `event Action<Rect> Changed`. `TerrainSurface` implementuje ten kontrakt; statyczne `TerrainSurface.TryGround` przyjmuje `IReplaySurface`, zachowując dotychczasowe zachowanie poza granicą starego wycinka. `CitySurface.SetTile(string id,int lod,TerrainSurface tile,int[] indices)` rejestruje rzeczywiste trójkąty renderowanego kafelka i emituje zmianę obszaru; `indices` obejmuje zszyte brzegi. `CitySurface` nie zależy od tekstur.

- [x] Dodać `FourTileCornerUsesValidNeighbour`, `HeightMatchesRenderedTriangles`, `LodChangeEmitsAffectedBounds`, `TextureEvictionDoesNotResetHeight`. Sprawdzić narożnik czterech kafelków z dziurą w jednym, wierzchołki wspólnych krawędzi i interpolację wewnątrz zszytych trójkątów. Stare testy nadal muszą się kompilować.
- [x] Uruchomić testy EditMode przez MCP i zapisać RED.
- [x] Wprowadzić kontrakt bez przenoszenia logiki eksportu do C#. Sampler wybiera komórkę/triangulację faktycznie wyświetlanego kafelka, a przy poprawnej wspólnej krawędzi sprawdza sąsiadów. Nie traktuje niewczytanej tekstury jako braku wysokości. Densyfikacja tras używa `SpacingAt` na odcinku, zamiast globalnego `Size` jednej siatki.
- [x] Sprawdzić kompilację, GREEN nowych testów oraz regresje `TerrainSurfaceTests`, `OsmViewTests`, `CityModelsTests`, `CameraRigTests` i podstawowego replayu.
- [x] Commit `(feat) wspolny sampler terenu dla replayu i kafelkow miasta`.

## Zadanie 6: wybór LOD, zszywanie i rysowanie kafelków

**Pliki:** `Core/CityTileSelection.cs`, `Runtime/CityTileView.cs`, `EditMode/CityTileSelectionTests.cs`, `EditMode/CityTileViewTests.cs`; wydzielić pomocniki `TerrainView`/`OsmView`, nie zmieniając starych loaderów.

**Interfejsy:** `CityTileSelection.Select(CityManifest manifest,Camera camera) -> Dictionary<string,int>` zwraca żądany LOD; `CityTileView.Load(string root,CityManifest.Tile tile,int lod,Material ground,Material osm) -> CityTileView`; `CityTileView.SetMapStyle(bool on)`; `CityTileView.BuildIndices(TerrainSurface surface,int neighbourMask) -> int[]`. Maska oznacza N/E/S/W sąsiadów o jeden poziom rzadszych; tę samą listę trójkątów otrzymuje `CitySurface.SetTile`.

- [x] Napisać testy wyboru z histerezą, ograniczenia różnicy sąsiadów do jednego LOD i zgodności krawędzi; w testach szwu każde otwarte oczko po jednej stronie ma odpowiadającą krawędź po drugiej. Sprawdzić obiekt OSM przy NoData i styl po świeżym załadowaniu.
- [x] Potwierdzić RED nowych testów EditMode.
- [x] Wybrać poziom przez ekranową wielkość kafelka: początkowe progi 512/256/128 px, histereza 15%; wyrównać różnicę sąsiadów do maksymalnie 1. Zszywać granice przez zgodną triangulację, nie przez zakrywanie szczeliny pionową ścianą. Wysokości, OSM i sampler przełączać jako jeden gotowy zestaw; w trakcie przygotowania pozostawić stary poziom.
- [x] Potwierdzić GREEN na syntetycznym zestawie 2 × 2, obejrzeć w Unity styk LOD na pochyłym terenie i sprawdzić konsolę.
- [x] Commit `(feat) poziomy szczegolowosci i zszywanie kafelkow miasta`.

## Zadanie 7: ograniczony cache, ładowanie i integracja sceny

**Pliki:** `Runtime/CityTileCache.cs`, `Runtime/CityView.cs`, `Runtime/ReplayApp.cs`, `Runtime/CameraRig.cs`, `EditMode/CityTileCacheTests.cs`; skonfigurować `Assets/Scenes/BusReplayTerrain.unity` przez edytor.

**Interfejsy:** `CityView.Load(string manifestPath,Material ground,Material osm) -> CityView`, właściwość `CitySurface Surface`, `Tick(Camera camera)`, `SetMapStyle(bool on)`. `CityTileCache` używa tożsamości `(generation,id,lod)` i tokenu żądania; limit odnosi się do rzeczywistych żywych zasobów, także oczekujących na zwolnienie. `ReplayApp` otrzymuje `bool loadCity` i `string cityFile`; publiczna `Surface` ma typ `IReplaySurface`.

- [x] Dodać `LateLoadCannotResurrectEvictedTile`, `CacheAccountsPendingReleases`, `MissingFineTileKeepsOverview`, `StyleChangeAppliesToFutureLoads`. Testy wielokrotnie przesuwają żądany obszar przy pełnym cache i sprawdzają brak wycieku oraz poprawność tokenów.
- [x] Potwierdzić RED przez EditMode.
- [ ] Wczytać i zweryfikować poziom ogólny, potem ładować szczegóły kolejką z budżetem 4 ms; odczyt plików oddzielić od tworzenia obiektów Unity. Limity z zadania 1 stosować do sumy materiałów, obu wariantów tekstury i siatek; odległe szczegóły zwalniać. Kamera początkowo obejmuje granice miasta; stary tryb nadal ładuje `terrainFile`/`osmFile`. Nie zapisywać sceny podczas Play ani nie zmieniać cudzych assetów.
- [x] Potwierdzić GREEN, kompilację i działanie w scenie na małej paczce; wykonać dwa odczyty pozycji/czasu w Play potwierdzające ruch, przełączenie stylu i powrót kamery do wcześniej wypartego obszaru.
- [x] Commit `(feat) strumieniowanie kafelkow miasta w scenie replayu`.

## Zadanie 8: odświeżanie obiektów i profile mostów

**Pliki:** `city/bridges.py`, `tests/viz/city/test_bridges.py`, `Core/BridgeProfiles.cs`, `Runtime/CityNetworkView.cs`; zmienić `ReplayApp`, `BusFleet`, `BusView`, `StopFurniture` i odczyty pozycji etykiet; testy `CityNetworkViewTests.cs`, `BridgeProfilesTests.cs`.

**Interfejsy:** `export_bridge_profiles(network: dict,features: list,sample_height,out: Path) -> dict` zapisuje profile z identyfikatorem segmentu trasy, punktami X/Z/Y, źródłem i statusem przyczółków. C# `BridgeProfiles.TryHeight(string segmentId,float x,float z,out float y)` wymaga kontekstu odcinka; brak jednoznacznego kontekstu nie podnosi pobliskiego GPS. `CityNetworkView.Bind(NetworkData network,IReplaySurface surface)` subskrybuje `Changed`, przebudowuje tylko dotkniętą geometrię i odświeża zależne obiekty.

- [x] Napisać `test_bridge_interpolates_verified_abutments`, `test_ambiguous_bridge_is_reported`, `PausedLodChangeRefreshesObjects`, `LowerCrossingRouteKeepsGroundHeight`. Sprawdzić zgodność Y trasy i autobusu na tym samym segmencie oraz niezmienione X/Z; dolna krzyżująca się trasa nie korzysta z profilu mostu.
- [x] Potwierdzić RED: Python `uv run --group geodata pytest tests/viz/city/test_bridges.py -q` i nowe testy EditMode.
- [x] W Pythonie wyznaczyć profile z mostowych obiektów OSM i wysokości przyczółków; zapisać jawne przybliżenie i diagnostykę przypadków niejednoznacznych. Istniejącą geometrię sieci wykorzystać do jednoznacznego przypisania odcinka bez przesuwania GPS na jezdnię. W Unity interpolować tylko profil właściwego odcinka; przy niejednoznaczności wyświetlić ostrzeżenie i ująć ograniczenie w raporcie. Subskrypcje zmian zwalniać w `OnDestroy`; obsłużyć aktualizację podczas pauzy.
- [x] Potwierdzić GREEN i realny przejazd przynajmniej przez jeden most dostępnego replayu. Sprawdzić etykiety, wybór pojazdu, oba warianty przystanku oraz brak dryfu wysokości po wielokrotnej zmianie LOD.
- [x] Implementacja wysokości i profili mostów zapisana w 5666cef2 oraz c39813d1.

## Zadanie 9: pełne dane miasta, odbiór i dokumentacja

**Pliki:** konfiguracja `unity_city`, `docs/unity/UNITY_CITY.md`, `docs/unity/UNITY_TERRAIN.md`, `docs/unity/UNITY_OSM.md`, `docs/milestones/U_unity_mcp.md`, `docs/DZIENNIK.md`; wybrane niewielkie zrzuty w `docs/images/`. Eksporty, coverage i duże raporty lokalnie w katalogu paczki/danych.

**Interfejsy:** ukończona komenda `export-city` z zadania 4 i paczka zgodna z `CityManifest`. Dokumentacja podaje źródła, rozdzielczości, wersję modelu mapy, katalogi, dokładne komendy i wynik `--stage check`.

- [x] Uruchomić `uv run --group geodata export-city --stage plan`, obejrzeć liczbę kafelków i przewidywany koszt; następnie `--stage all --resume`. Sprawdzić pełne pokrycie granicy miasta i raport braków źródłowych. W razie braku wymaganych danych zachować działającą paczkę i rozwiązać przyczynę; nie oznaczać #57 jako ukończonego dla wycinka.
- [x] Uruchomić `uv run --group geodata --group visualization pytest -q` i `uv run ruff check src tests`; uruchomić cały zestaw Unity EditMode przez MCP. Sprawdzić również stary `BusReplay` i próbny teren, bez nadpisywania cudzych danych/scen. Nie przypisywać starych błędów whitespace w `ShelterGlass.mat` do zakresu zadania.
- [x] Otworzyć pełną paczkę w Unity: widok miasta i zbliżenia centrum, Nowej Huty, zachodu i południa. Sprawdzić ruch w dwóch różnych chwilach, pauzę/przewijanie, wybór autobusu, most, styl, szwy LOD i brak błędów konsoli.
- [x] Na tym samym sprzęcie i rozdzielczości zapisać czas ładowania, pamięć procesu/tekstur/geometrii, liczbę kafelków, trójkątów, pojazdów i draw calls oraz medianę/p95 czasu klatki. Każdy z widoków ogólny/bliski/ruch kamery mierzyć przez 30 s po 5 s stabilizacji, powtórzyć przejazd po rozgrzaniu cache. Cel p95 ≤33,3 ms; jeśli nieosiągnięty, dostroić parametry, ponowić te same pomiary i podać faktyczne ograniczenia.
- [x] Zapisać zrzuty i dokumentację odtworzenia, w tym pochodzenie granicy, coverage NMT/RGB i ograniczenia mostów. Odhaczyć tylko potwierdzone punkty toru U. Dopisać wpis dziennika z autorem, commitami, decyzjami i rzeczywistymi wynikami.
- [x] Sprawdzić diff ograniczony do zadania, brak danych w indeksie Git i brak zmian `TEMAT.md`, cudzej specyfikacji i assetów; commit `(docs) mapa calego Krakowa instrukcja i wyniki odbioru`. Gotowość do zamknięcia #57 wynika z pełnego pokrycia i odbioru, nie z samego istnienia kodu.

## Samokontrola planu

Każda część specyfikacji ma zadanie: granica i plan (2), kontrakt (1), rastry (3), OSM/publikacja/coverage (4), wspólne wysokości (5), LOD/szwy (6), cache/scena (7), obiekty/mosty (8), pełny Kraków i pomiary (9). Pięć przypadków z Review Focus ma wskazane testy. Wszystkie nowe interfejsy są zdefiniowane powyżej; brak placeholderów oznaczających odłożone decyzje. Bieżący plik jest planem, a nie dowodem wykonania którejkolwiek implementacji lub pomiarów.

## Stan odbioru 21.10.2026

Pełne dane i funkcje są wdrożone, testy oraz przegląd kodu przechodzą. Niezaznaczony krok rozdzielenia IO od tworzenia obiektów nie został spełniony: odczyt i budowa całego kafelka nadal mogą przekroczyć 4 ms. Cel p95 33,3 ms pozostaje otwarty; pomiary i ograniczenia są częścią [UNITY_CITY.md](../../unity/UNITY_CITY.md). Checkboxy odbioru odnoszą się do faktycznie wykonanych prób, bez deklarowania płynności na podstawie samych testów.
