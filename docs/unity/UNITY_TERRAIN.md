# NMT i ortofotomapa: wycinek linii 179

**Aktualizacja #57:** `BusReplayTerrain` zachowuje mały wycinek 179. Całe miasto ma osobną scenę `BusReplayCity`; przygotowanie danych opisuje [UNITY_CITY.md](UNITY_CITY.md). Obie sceny uruchamiają właściwy wariant bez przełączania opcji.

Issue #3. Scena **`unity/Assets/Scenes/BusReplayTerrain.unity`** dodaje rzeczywiste podłoże do replayu GPS. Zwykła scena `BusReplay` nadal działa bez rastrów. To wizualizacja obserwacji; nie zmienia DES ani parametrów modelu.

## Odtworzenie

W katalogu głównym repozytorium, przy wyłączonym Play:

```powershell
uv sync --group geodata
uv run --group geodata fetch-geoportal --bbox 565800 243600 566800 244600 --out data/geoportal/rasters/179_muzeum
uv run --group geodata export-terrain
```

Otwórz `BusReplayTerrain` w Unity i kliknij Play. Kamera zaczyna nad wycinkiem. Sterowanie, pauza, przewijanie i wybieranie autobusów są takie jak w [podstawowym replayu](UNITY_MCP.md). Nie trzeba uruchamiać MCP do oglądania sceny. Projekt wymaga Unity 6000.6.6f1 i narzędzi opisanych w [UNITY_MCP.md](UNITY_MCP.md).

Komenda pobierania korzysta z dotychczasowego cache, retry, walidacji i limitów [fetch-geoportal](../data/GEOPORTAL.md). Ustawienia eksportu są w `unity_terrain` w `configs/config.yaml`; `--config`, `--input` i `--out` pozwalają wybrać inny pełny plik konfiguracji lub katalogi. Przy zmianie obszaru zmień także bbox w konfiguracji i argumenty pobierania. Ścieżki względne eksportera są względem katalogu uruchomienia, dlatego komendy wykonujemy z korzenia repozytorium.

Duże dane nie są dostarczane w Git. GeoTIFF-y i ich metadane trafiają do `data/geoportal/rasters/179_muzeum/`, a lokalny pakiet do `unity/Assets/StreamingAssets/data/terrain_179/` — oba katalogi są ignorowane. Brak manifestu, pliku lub poprawnego SHA-256 powoduje czytelny błąd na ekranie, zamiast pokazania pozornie poprawnej płaskiej sceny. Po wygenerowaniu plików wyłącz i włącz Play. Nie eksportuj podczas ładowania sceny.

## Obszar i odwzorowanie

- EPSG:2180: **xmin 565800, ymin 243600, xmax 566800, ymax 244600**; x to easting, y to northing. Obszar 1 km² przy AGH/UR, Muzeum Narodowym i Jubilacie, bez mostu przez Wisłę.
- Źródło: [WCS GUGiK/Geoportal](https://www.geoportal.gov.pl/pl/usluga/uslugi-pobierania-wcs/). NMT `DTM_PL-EVRF2007-NH`, wysokości w metrach **PL-EVRF2007-NH**. Snapshot pobrano 20.10.2026 czasu polskiego; moment pobrania nie jest datą wykonania zdjęć ani pomiarów. Pełne zapytania i SHA są w manifeście.
- Cztery kafelki na warstwę: NMT 1 m i RGB 0,5 m/piksel; wszystkie osiem źródeł miało 100% poprawnych danych podczas próby.
- Siatka wynikowa 257 × 257 węzłów (około 3,95 m); tekstura 2048 × 2048. Nie jest to odtworzenie całej dokładności źródłowego NMT. Przewidziane dla próbnego fragmentu; większy zakres i wydajność są w #10.
- Lokalny układ jest dokładnie tym samym sferycznym rzutem co `geo.to_xz`: R=6371000 m, origin 50.0617°N / 19.9373°E, x na wschód, z na północ. Rasterio reprojektuje EPSG:2180 do tego układu, uwzględniając różnicę północy siatki i północy geograficznej.
- Wspólne lokalne **Y = H_NMT − 200 m**. Odniesienie 200 m nie jest poziomem morza ani dodatkową wysokością terenu. Środek bryły autobusu otrzymuje jeszcze połowę jej aktualnej wysokości, także przy zoomie i zaznaczeniu. Trasy, znaczniki i etykiety korzystają z tego samego samplera.

## Format pakietu

`terrain.json`, schema_version 1, opisuje prostokąt lokalny, origin, grid_size, height_origin_m, datum, źródła i SHA-256, czas pobrania oraz trzy punkty kontrolne. Wskazuje pliki o nazwach zależnych od zawartości:

| Plik | Układ |
|---|---|
| `terrain_<hash>.f32` | float32 little-endian, wysokości **bezwzględne**, wiersz 0 od południa, kolumny od zachodu |
| `terrain_<hash>.mask` | Jeden bajt na węzeł: 1 poprawny, 0 NoData; ta sama kolejność co wysokości |
| `terrain_<hash>.png` | Zwykły RGBA PNG, północ u góry; georeferencja jest w manifeście, nie w pliku GDAL AUX |

Wysokości są próbkowane na **węzłach**, a kolory na **środkach pikseli** tego samego prostokąta. UV (0,0) jest w południowo-zachodnim rogu. Unity tworzy siatkę mesh, po dwa trójkąty na poprawną komórkę. Sampler używa dokładnie tej samej przekątnej SW–NE, co eliminuje różnicę pomiędzy interpolacją biliniową a powierzchnią trójkąta. Nie jest wymagany moduł Unity Terrain.

NoData nie jest zastępowane zerową wysokością. Maska pokrycia używa minimum z obszaru przypadającego na węzeł, więc także pojedynczy brakujący piksel między węzłami wycina komórkę (konserwatywnie powiększa dziurę). Niepoprawne komórki nie mają geometrii; autobus i znaczniki w tych miejscach są ukrywane. Po reprojekcji prostokąta EPSG:2180 do prostokąta lokalnego powstają w narożnikach małe obszary bez pokrycia: podczas próby poprawnych było **96,798% węzłów**. Poza całym wycinkiem pozostaje dotychczasowy płaski widok sieci, bez deklaracji zmierzonej wysokości. Przy granicy wycinka może być widoczny skok wysokości.

## Punkty kontrolne i próba

Poniższe węzły pochodzą z lokalnego manifestu; jego punkty można odczytać ponownie po eksporcie. Porównano je z samplerem działającej sceny przez MCP:

| x [m] | z [m] | easting 2180 [m] | northing 2180 [m] | H NMT [m] | Y Unity [m] |
|---:|---:|---:|---:|---:|---:|
| −1019,18241 | −390,79835 | 566050,11182 | 243843,78488 | 203,132919 | 3,132919 |
| −514,27032 | −137,63456 | 566553,10811 | 244103,12198 | 203,668549 | 3,668549 |
| −766,72636 | 115,52923 | 566296,90896 | 244353,03916 | 203,814163 | 3,814162 |

Błąd Unity względem wyeksportowanego H−200 był mniejszy niż 0,000002 m (to zgodność obliczeń, **nie dokładność pomiaru NMT**). Test projekcji porównuje osobno transformację GDAL z istniejącym `geo.to_xz` z tolerancją 1 mm. Wizualnie sprawdzono aleje przy AGH/UR i Muzeum Narodowym oraz orientację zdjęcia.

W Play Mode zaznaczono autobus **49, linia 179** i podczas pauzy przewinięto z 35% do 40% zakresu: pozycja zmieniła się z (−875,50; −191,00) do (−905,30; 293,00) m, panel zachował zaznaczenie. Błąd spodu bryły względem terenu wyniósł mniej niż 0,000001 m. Zegar pozostał zatrzymany.

Widok ogólny i bliski zapisano jako niewielkie materiały kontrolne; zdjęcia są teksturą podłoża, a widoczne dachy nie są modelami budynków 3D:

![Widok wycinka przy Muzeum Narodowym](../images/terrain_179_overview.png)

![Zbliżenie przy przystankach AGH/UR](../images/terrain_179_detail.png)

## Ograniczenia i testy

NMT opisuje grunt, nie jezdnię na moście/wiadukcie ani dachy. Ten wycinek omija mosty. Rozszerzenie na Wisłę wymaga osobnych, jawnie udokumentowanych wysokości nawierzchni; samo próbkowanie NMT byłoby tam błędne. GPS może wskazywać chodnik lub pobliski budynek — nie wykonujemy nowego map-matchingu. Autobus i przystanki mają już modele 3D z issues #6/#7; ich wygląd, konfigurację umownego wyposażenia i pomiary opisuje [UNITY_MODELS.md](UNITY_MODELS.md).

```powershell
uv run --group geodata pytest tests/viz tests/ingest/test_geoportal.py -q
uv run ruff check src tests
```

Unity: EditMode przez Test Runner albo MCP `run_tests`, assembly `BusReplay.Tests`. Testy obejmują m.in. orientację, wspólne wysokości, siatkę z dziurami, SHA, brakujące pliki i niezgodny origin. Pełne `uv run --group geodata pytest -q` na Windows napotyka istniejący problem kalibracji: `import fcntl` w `src/krakbus/calib/fit.py` (12 błędów collection). Nie jest to zależność terenu; zmiana nie wprowadza ani nie naprawia tego importu. Próba z `--continue-on-collection-errors --tb=short` przed końcową poprawką maski dała 238 zaliczonych testów, 8 niezaliczonych i 12 błędów collection — wszystkie 20 problemów wskazało ten sam brak `fcntl`. Pełny lint `src tests` przeszedł.
