# Mapy i modele terenu w Unity

Sceny korzystają z ortofotomapy, NMT oraz warstw ulic, zieleni i wody z OpenStreetMap. Warstwy wykorzystują współrzędne lokalne w metrach, z X na wschód i Z na północ. Pochodzenie współrzędnych musi zgadzać się z grafem sieci. [Pozyskanie rastrów z Geoportalu](../data/geoportal.md)

## Teren 179 i Libertów

Poniższe polecenia przygotowują mały wycinek przy Muzeum Narodowym, używany przez `BusReplayTerrain`. Rastery pochodzą z GUGiK, a warstwy OSM korzystają z pliku Małopolski wskazanego w [konfiguracji](../../configs/config.yaml).

~~~bash
uv run --group geodata fetch-geoportal --bbox 565800 243600 566800 244600 --out data/geoportal/rasters/179_muzeum
uv run --group geodata export-terrain
uv run --group geodata export-osm
~~~

Dla sceny Libertowa użyj osobnej konfiguracji. Wynik to `terrain_libertow/terrain.json` w danych Unity.

~~~bash
uv run --group geodata fetch-geoportal --config configs/unity/libertow.yaml --bbox 558600 232000 568600 241400
uv run --group geodata export-terrain --config configs/unity/libertow.yaml
~~~

## Mapa całego Krakowa i korytarz 179

Eksport całego miasta potrzebuje danych OSM Małopolski (domyślnie `data/osm/malopolskie-latest.osm.pbf`) i grafu sieci wskazanego w [konfiguracji](../../configs/config.yaml). Kafle obejmują granice administracyjne Krakowa z OSM. Szczegóły są ładowane zgodnie z położeniem kamery, a warstwa ogólna zapewnia ciągłość widoku.

~~~bash
uv sync --group geodata --group visualization
uv run --group geodata export-city --stage plan
uv run --group geodata export-city --stage all --resume
uv run --group geodata export-city --stage check
~~~

Sprawdzona paczka trafia do `unity/Assets/StreamingAssets/data/city_krakow/`. Można wznowić pobieranie lub użyć gotowej paczki z pasującym grafem. Istniejąca generacja pozostaje dostępna do chwili opublikowania kompletnego eksportu. Dane wysokościowe mają układ PL-EVRF2007-NH, a profile mostów są przybliżone.

Do porównań 179 wytnij korytarz pełnej trasy z gotowej mapy, korzystając z grafu końcowego pakietu.

~~~bash
uv run --group geodata export-city-corridor --city unity/Assets/StreamingAssets/data/city_krakow --network unity/Assets/StreamingAssets/data/final_v1/network.json --route 179 --out unity/Assets/StreamingAssets/data/city_179
~~~

Bryły LoD1 przygotuj z lokalnych plików GML Krakowa pobranych z Geoportalu. Eksporter bierze układ i wysokość z paczki mapy. Poniżej przykład dla całego miasta. Dla 179 wskaż `city_179/city.json` i wyjście `buildings_city_179`.

~~~bash
uv run --group geodata export-buildings --gml-dir data/geoportal/LoD1_Krakow_2024 --city-manifest unity/Assets/StreamingAssets/data/city_krakow/city.json --out unity/Assets/StreamingAssets/data/buildings_krakow
~~~

Zachowaj metadane źródeł. Warstwy OSM podlegają [ODbL i zasadom atrybucji OpenStreetMap](https://www.openstreetmap.org/copyright). Model terenu i ortofotomapa pochodzą z GUGiK.

## Fotogrametria MSIP

Widok wykorzystuje miejską siatkę fotogrametryczną z 2023 r. Scena i AssetBundle są lokalne. NMT z `city_krakow` nadal służy do ustawiania wysokości autobusów, a tekstury i geometrię otoczenia dostarcza MSIP. Widok pokazuje także obiekty uchwycone podczas zdjęć, w tym pojazdy i drzewa. Usługa podaje wysokość w metrach bez identyfikatora pionowego CRS. Lokalna kontrola wysokości względem NMT nie rozstrzyga zgodności na terenie całego miasta.

Do przygotowania potrzebujesz gotowego podkładu NMT i historycznego przebiegu miasta. `prepare_msip_city_replay.py` pozwala wskazać plik wejściowy przez `--source`. Domyślny wskazuje zapis z 6 listopada, przygotowany przez `tools/network_experiments/prepare_unity_city.py` z przebiegu wcześniejszej kalibracji.

~~~bash
uv run tools/unity/export_msip_city.py
uv run tools/unity/export_msip_city.py --download
uv run tools/unity/prepare_msip_city_replay.py
mkdir -p unity/Assets/LocalMsipProbe/Editor
cp tools/unity/MsipPackageBuilder.cs unity/Assets/LocalMsipProbe/Editor/MsipPackageBuilder.cs
cp tools/unity/MsipCorridorDemo.cs unity/Assets/LocalMsipProbe/MsipCorridorDemo.cs
~~~

Pobieranie korzysta z cache. Po przerwie ponów `--download` i zaczekaj na `complete` w `data/msip_city/export_status.json`. Przy wyłączonym Play uruchom z Unity MCP `return MsipPackageBuilder.StartBuild("msip_city");` i sprawdź `data/msip_city/export/build_status.json`. Po ukończeniu wykonaj zawartość `tools/unity/setup_msip_city.csx`, aby utworzyć lokalną scenę. Pakiety przygotowane w ramach projektu sprawdzono w macOS Editor. Wersja korytarza korzysta z `tools/unity/export_msip_corridor.py`, `tools/unity/prepare_msip_corridor_replay.py` oraz `tools/unity/setup_msip_corridor.csx`.

Źródło i warunki udostępniania są w [katalogu MSIP](https://msip.krakow.pl/dataset/2861) oraz [metadanych usługi](https://www.arcgis.com/sharing/rest/content/items/dc4f202eb04a4950bcd6894dd01f4df3?f=json). Metadane wskazują ograniczenia odpłatnego udostępniania oraz wymóg pisemnej zgody przy ciągłym, zorganizowanym korzystaniu z usługi w celu dalszego udostępniania. W repozytorium są skrypty i ilustracje, a źródłowy model i paczki pozostają lokalne.
