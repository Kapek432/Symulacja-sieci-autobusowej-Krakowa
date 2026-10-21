# Ulice, chodniki, zieleń i woda z OSM: wycinek linii 179

**Aktualizacja #57:** scena `BusReplayTerrain` domyślnie pokazuje całe miasto. Poniższa instrukcja opisuje zachowany tryb wycinka; dla nowej mapy użyj [UNITY_CITY.md](UNITY_CITY.md). Aby obejrzeć wycinek, wyłącz `ReplayApp.loadCity` przed Play.

Issue #5. Scena **`unity/Assets/Scenes/BusReplayTerrain.unity`** nakłada na teren NMT z ortofotomapą ([UNITY_TERRAIN.md](UNITY_TERRAIN.md)) warstwy OpenStreetMap w stylu mapy: białe jezdnie z szarą obwódką, beżowe chodniki i ścieżki, zielone tereny zielone i niebieską wodę. Ortofotomapa jest wtedy przygaszona i odbarwiona, a trasy dostają kontrastowy pomarańczowy kolor. To wyłącznie wizualizacja: graf GTFS, `network.json` i DES się nie zmieniają.

![Wycinek z warstwami OSM, widok z ok. 650 m](images/osm_179_overview.png)

![Zbliżenie przy Al. Mickiewicza i Muzeum Narodowym](images/osm_179_detail.png)

## Odtworzenie

W katalogu głównym repozytorium, przy wyłączonym Play, najpierw teren (jeśli jeszcze go nie ma), potem warstwy OSM:

```bash
uv sync --group geodata
uv run --group geodata fetch-geoportal --bbox 565800 243600 566800 244600 --out data/geoportal/rasters/179_muzeum
uv run --group geodata export-terrain
uv run --group geodata export-osm
```

Otwórz `BusReplayTerrain` i kliknij Play. Pierwsze `export-osm` pobiera wycinek województwa małopolskiego z Geofabrik (ok. 203 MB, ok. 1,5 min z wycięciem obszaru); kolejne korzystają z lokalnego cache i trwają ok. 15 s. `--refresh` pobiera i weryfikuje nowy PBF przed zastąpieniem lokalnego pliku; błąd pobierania, SHA-256 lub nagłówka zachowuje poprzedni PBF i metadane. Snapshot jest przebudowywany, gdy zmieni się SHA-256 źródła. Każde ponowne `export-terrain` zmienia manifest terenu, więc trzeba po nim powtórzyć `export-osm`.

Ustawienia są w sekcji `unity_osm` w `configs/config.yaml`. Obszar nie ma osobnego ustawienia: eksport używa `unity_terrain.bbox` i lokalnego prostokąta z `terrain.json`, więc OSM zawsze pokrywa dokładnie teren. Duże dane zostają poza Gitem: PBF i snapshot w `data/osm/`, paczka dla Unity w `unity/Assets/StreamingAssets/data/osm_179/`.

## Źródło i powtarzalność

Dane: [Geofabrik, `malopolskie-latest.osm.pbf`](https://download.geofabrik.de/europe/poland/malopolskie.html), © OpenStreetMap contributors, licencja [ODbL 1.0](https://opendatacommons.org/licenses/odbl/). Napis „© OpenStreetMap contributors” jest w prawym dolnym rogu ekranu zawsze, gdy warstwy są widoczne.

Publiczne Overpass API podczas przygotowania kilkakrotnie odrzucało zapytania z powodu przeciążenia i samo odradza automatyczne użycie, dlatego czytamy lokalny PBF. Plik `-latest` zmienia się codziennie: powtarzalna jest procedura, nie identyczne dane. Sidecar `data/osm/malopolskie-latest.osm.pbf.meta.json` zapisuje URL, SHA-256, czas pobrania i datę danych z nagłówka PBF, a `data/osm/179_muzeum/snapshot.json` także bbox, klucze i SHA-256 wyciętych obiektów; to samo trafia do `osm.json`. Żeby wymusić konkretny snapshot, wpisz jego SHA-256 w `unity_osm.pbf_sha256` — niezgodny plik kończy eksport błędem.

Próba z 20.10.2026: dane z `2026-10-19T20:21:11Z`, PBF SHA-256 `8b7ac51fa675…`, 1953 obiekty w obszarze (3 obiekty OSM bez poprawnej geometrii pominięte). Zamknięte drogi z `area=yes` (np. place piesze) są jedną powierzchnią, bez dodatkowego obrysu; relacje multipolygon z `highway` (np. `area:highway`) też są powierzchniami.

## Warstwy i reguły

| Warstwa | Tagi OSM |
|---|---|
| jezdnie | `highway` = primary, primary_link, secondary, secondary_link, tertiary, tertiary_link, residential, unclassified, living_street, service |
| chodniki i ścieżki | `highway` = footway, cycleway, path, steps, pedestrian, platform; `highway=pedestrian` z `area=yes` jako powierzchnia |
| zieleń | `leisure` = park, garden, pitch; `landuse` = grass, forest, meadow, recreation_ground, allotments; `natural` = wood, scrub, grassland |
| woda | `natural=water`, `waterway=riverbank`, dowolne `water=*` na powierzchni |

Pomijamy `highway=construction`, tunele (`tunnel` różne od `no`) i obiekty z `layer` < 0. Wielokąty z otworami (relacje multipolygon) zachowują otwory; niepoprawne geometrie są naprawiane (`make_valid`), a nienaprawialne pomijane z licznikiem w logu.

**Szerokość jezdni** to jawne przybliżenie. Kolejność: tag `width` w metrach (akceptowane `3.5`, `3,5`, `5 m`, `5m`), potem `lanes` × 3,0 m, potem umowna szerokość według klasy. W obszarze `width` ma ok. 3% obiektów, a `lanes` ok. 6%, więc w praktyce dominuje tabela:

| Klasa | m | Klasa | m |
|---|---:|---|---:|
| primary | 14 | living_street | 5 |
| secondary | 11 | service | 4 |
| tertiary | 9 | pedestrian | 4 |
| residential, unclassified | 6 | platform | 3 |
| primary_link, secondary_link | 7 | footway, cycleway, steps | 2,2 |
| tertiary_link | 6 | path | 1,6 |

Obwódka jezdni ma 0,75 m z każdej strony. Linie są buforowane płaskimi końcami i zaokrąglonymi narożnikami, a każda warstwa jest scalana, więc skrzyżowania nie nakładają się.

## Paczka dla Unity i osadzenie na terenie

Python przycina warstwy do prostokąta terenu i tnie je na trójkąty siatki NMT: każda komórka terenu (3,9446 × 3,9557 m — prostokąt nie jest kwadratem) jest dzielona przekątną SW–NE dokładnie jak w `TerrainView`, a każdy kawałek triangulowany osobno. Dzięki temu po nadaniu wysokości z tego samego samplera warstwa leży dokładnie na płaszczyźnie terenu i nie przecina wzniesień. Pierwsza wersja z jednym krokiem dla obu osi i bez przekątnej pokazywała w scenie teren przebijający przez jezdnie — dlatego oba warunki mają testy.

`osm.json` (schema_version 1) zapisuje origin, lokalny prostokąt, bbox EPSG:2180, SHA-256 manifestu terenu, kroki siatki, snapshot, atrybucję, tabelę szerokości i listę siatek. Siatki są w kafelkach 250 m, po jednym pliku na kafelek i warstwę: `osm_<generacja>_<ix>_<iz>_<warstwa>.bin`, little-endian `int32 V`, `int32 I`, `float32[2V]` (x, z w metrach lokalnych), `int32[I]`, trójkąty zgodnie z ruchem wskazówek zegara patrząc z góry. Wierzchołki nie mają wysokości — Y nadaje Unity. Eksport usuwa pliki starszych generacji. Wynik próby: 98 siatek, 193 257 trójkątów (zieleń 40 936, woda 110, chodniki 58 491, obwódki 48 603, jezdnie 45 117).

W Unity `OsmView` sprawdza manifest i SHA-256 każdego pliku, a dopiero potem tworzy obiekty. Y = teren + uniesienie warstwy: zieleń 0,04 m, woda 0,05 m, chodniki 0,08 m, obwódki 0,11 m, jezdnie 0,14 m — wszystko poniżej tras (+0,25 m). Trójkąty z wierzchołkiem w dziurze NoData są pomijane (w próbie ok. 9 tys. przy zachodnim brzegu wycinka). Materiały są kopiami nieoświetlonego `Route.mat` z kolejnością rysowania zgodną z wysokościami.

## Sterowanie i zachowanie przy problemach

- Przycisk **Mapa OSM** w panelu sterowania oraz klawisz **M** włączają i wyłączają warstwy. Wyłączenie przywraca normalne kolory ortofotomapy i szare trasy oraz ukrywa atrybucję. Domyślnie warstwy są włączone.
- Brak paczki, uszkodzony plik, złe SHA-256 albo paczka zbudowana dla innego terenu **nie zatrzymują replayu**: scena działa na samym terenie, przycisk jest nieaktywny, a u góry pojawia się żółty komunikat z powodem i poleceniem. Pełny opis trafia do Console. Zwykła scena `BusReplay` nie wczytuje OSM.

Próba w Play Mode (Linux, Unity 6000.6.6f1, MCP): warstwy zgadzają się z ortofotomapą przy Al. Mickiewicza, Muzeum Narodowym i AGH; brak przebijania terenu z 35 m, 60 m i 220 m; widok z 2000 m czytelny, przycisk podświetlony, atrybucja w rogu. Kliknięcie przycisku przełącza warstwy, atrybucję i teksturę terenu w obie strony. Usunięcie `osm.json` daje komunikat „Brak warstw OSM … export-osm”, a ponowny `export-terrain` — „Paczka OSM zbudowana dla innego terenu”; replay w obu przypadkach działa. Klawisz M korzysta z tej samej ścieżki co przycisk; nie był wciskany syntetycznie.

## Ograniczenia

- W obszarze **prawie nie ma wody**: tylko jeden mały staw. Kwadrat celowo omija Wisłę i mosty (NMT opisuje grunt, nie nawierzchnię mostu). Wisła pojawi się dopiero z rozszerzeniem terenu i obsługą mostów (#10).
- Szerokości jezdni są w większości umowne; OSM może nie mieć części chodników, trawników lub mieć je przesunięte względem zdjęcia.
- Warstwy są płaskie i nieprzezroczyste; nie odwzorowują krawężników, oznakowania ani pasów ruchu.
- Większy obszar i podział miasta na fragmenty to #10; eksporter już teraz przyjmuje dowolny bbox z configu i dzieli wynik na kafelki.

## Testy

```bash
uv run --group geodata pytest tests/ingest/test_osm.py tests/viz/test_osm_layers.py tests/viz/test_export_osm.py -q
uv run ruff check src tests
```

Unity: EditMode przez Test Runner albo MCP `run_tests`, assembly `BusReplay.Tests` (`OsmPackageTests`, `OsmViewTests`).
