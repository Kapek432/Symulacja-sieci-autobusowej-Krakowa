# Lokalna próba fotogrametrii MSIP w Unity

12.11.2026 przygotowano osobną scenę `unity/Assets/LocalMsipProbe/MsipMeshProbe.unity` z fragmentem Krakowa przy Muzeum Narodowym. To próba techniczna przydatności teksturowanego modelu do naszej wizualizacji. Scena nie jest częścią replayu ani ustawień budowania aplikacji. Źródłowe dane, wygenerowane assety i scena pozostają lokalne, ignorowane przez Git.

## Wynik wizualny

Model zachowuje pełną geometrię 3D, dachy, zdjęciowe elewacje i otoczenie. Z kamery nad miastem Muzeum Narodowe i sąsiednie budynki są rozpoznawalne. Z kamery 2,8 m nad lokalną nawierzchnią widać napis na muzeum i strukturę fasady, ale wejścia, drzewa i część drobnych obiektów mają deformacje fotogrametryczne. Zbliżenie nie daje jakości ręcznie przygotowanego modelu do widoku z wnętrza autobusu.

Próbka obejmuje 58 końcowych kafelków I3S, 255442 trójkąty i 766326 niewspółdzielonych wierzchołków. OBB kafelków przecinają otoczenie o promieniu 90 m wokół `(lon=19.9239, lat=50.0603)`. Pobierane są całe kafelki, dlatego ich łączna obwiednia jest większa: lokalne x od -1100,83 do -765,37 m, z od -263,79 do -34,29 m. Nieprzetworzone krawędzie wycinka i izolowane fragmenty na jego obrzeżach nie reprezentują luk w pokryciu całego źródła.

Lokalne zrzuty w `unity/Captures/msip_probe_2026-11-12/`: `msip_aerial-1.png` - poprawny widok ukośny z góry; `street_final.png` - poprawny widok z ulicy; `alignment_final.png` - rzut z trasą GTFS nałożoną kolorem cyjanowym. Wcześniejsze zrzuty bez przyrostka final mogą przedstawiać diagnostykę importu UV i nie służą ocenie źródła.

## Współrzędne i teren

Pozycje legacy I3S odczytano jako offsety w `vertexCRS=EPSG:4326` względem środka `mbs` danego zasobu, a następnie przeliczono przez istniejące `krakbus.viz.geo.to_xz`. Początek poziomy to `(lat=50.0617, lon=19.9373)`, jak w replayu, a Y to wysokość źródłowa minus 200 m. Nie zastosowano ręcznego przesunięcia poziomego ani korekty wysokości. Współrzędna V tekstur wymaga odwrócenia przy imporcie JPEG do Unity; sprawdzono to przez porównanie tego samego kadru przed i po zmianie V.

Na próbkę nałożono fragment łamanej 179 z obecnego `network.json`. Wizualnie przebiega po jezdni na wschód od muzeum. To kontrola zgodności kontekstu, nie pomiar geodezyjnej dokładności poziomej ani certyfikacja położenia na konkretnym pasie. Wysokości linii pomocniczej są próbkowane z siatki MSIP; nie dowodzi to zgodności wysokości autobusów z NMT.

Dlatego wykonano osobne porównanie 14 punktów co około 10 m wzdłuż tego fragmentu z najwyższym poziomem NMT `city_krakow`: MSIP minus NMT od -0,149 do -0,070 m, mediana przyjęta jako środkowa wartość uporządkowanej próby -0,108 m. Odczyt NMT używa `CityManifest.LoadSurface` z kontrolą hashy i `TerrainSurface.TryHeight`, tak jak projekt. SHA-256 manifestu miasta: `627bb82f4d37b127846015f466840466de85956278b6d0d9139f7aa9397bf01a`. Surowe punkty znajdują się lokalnie w `unity/Logs/msip_mesh_probe_2026-11-12/alignment.json`.

NMT deklaruje `PL-EVRF2007-NH`. Usługa MSIP deklaruje jedynie `gravity_related_height` i metry, bez identyfikatora pionowego CRS. Lokalnie różnice są małe, ale ta próba nie potwierdza zgodności datum na obszarze całego Krakowa.

## Koszt i ograniczenia pomiaru

Próbkę uruchomiono w Play Mode w Unity 6000.6.6f1, Metal, Apple M1 Pro, 16 GB RAM, Game View 2560×1440, VSync 0, target FPS -1. Potwierdzono przyrost `Time.frameCount` i brak błędów oraz ostrzeżeń w konsoli. Scena zawiera statyczny mesh bez floty, replayu i streamingu, z materiałami URP Unlit, ponieważ tekstury mają już wypalone oświetlenie.

Recorder wykonał próby 15 s po 3 s rozgrzewki. W powtórzeniu w `unity/Logs/msip_mesh_probe_2026-11-12_focused/` mediana czasu klatki wynosiła 2,52 ms z góry i 3,47 ms z ulicy, a p95 odpowiednio 6,82 i 5,67 ms. Kontekst z góry odnotował fokus w 3724 z 3725 obserwowanych klatek, a z ulicy w 0 z 4140. Obie próby mają `valid=false`; nie stanowią potwierdzenia docelowego FPS ani odbioru wydajności. Maksimum próby z góry przekroczyło sekundę przy utracie fokusu. Trzeba ponowić pomiar bez przełączania aplikacji, a następnie z docelowym replayem. Nie wyznaczono wydajności całego miasta.

Zdekodowane odpowiedzi zapisane przez sondę zajmują około 23,63 MiB; cache i eksport razem około 48 MiB na dysku. Wygenerowany katalog assetów Unity zajmuje około 63 MiB. Suma `Profiler.GetRuntimeMemorySizeLong` dla 58 tekstur sceny wynosi 124840928 B, około 119,1 MiB; jest to rozmiar obiektów tekstur raportowany przez Unity, nie niezależny pomiar VRAM. Nie należy skalować tej próbki na całe miasto przez jednoczesne załadowanie wszystkich końcowych kafelków. Docelowa integracja wymaga LOD i budżetowanego streamingu.

Siatka źródłowa zawiera również nawierzchnie, drzewa i pojazdy ze zdjęć. Jej połączenie z dotychczasowym terenem i LoD1 wymaga ustalenia, które powierzchnie zastąpić, aby uniknąć nakładania i konfliktów wysokości. Próbka nie rozwiązuje tego problemu.

## Otwieranie i sterowanie

Otwórz `Assets/LocalMsipProbe/MsipMeshProbe.unity` w obecnym projekcie Unity i uruchom Play. Klawisze `1`, `2`, `3` przełączają widok z góry, z jezdni i sprzed elewacji. `T` pokazuje fragment trasy GTFS, `WASD` przesuwa kamerę, `Q/E` zmienia wysokość, `Shift` przyspiesza ruch, a PPM obraca widok. Na czas obsługi klawiatury wybierz kartę Game. Przy powiększeniu Game View część przycisków ekranowych może być poza widocznym kadrem; skróty klawiaturowe pozostają dostępne.

## Odtworzenie próby

Z katalogu głównego repozytorium:

```bash
uv run --group geodata tools/unity/probe_msip_mesh.py --radius 90
mkdir -p unity/Assets/LocalMsipProbe
cp tools/unity/MsipMeshProbeControls.cs unity/Assets/LocalMsipProbe/MsipMeshProbeControls.cs
```

Po odświeżeniu assetów i zakończeniu kompilacji wykonaj przez Unity MCP `execute_code` treść `tools/unity/setup_msip_mesh_probe.csx` w Edit Mode. Skrypt tworzy scenę przez API edytora i odmawia nadpisania istniejącej sceny próby lub zamknięcia niezapisanej sceny. Wygenerowane assety i scena nie są commitowane. Skrypt pobierania obsługuje tylko jawnie sprawdzony schemat tej usługi I3S; nie jest ogólnym importerem ArcGIS.

W Play Mode treść `tools/unity/benchmark_msip_mesh_probe.csx` uruchamia pomiary, zapisuje kontekst fokusu i wynik do nowego katalogu `unity/Logs/msip_mesh_probe_<UTC>/`. Nie wykonuj w tym czasie zrzutów ani innych poleceń w edytorze. `valid=true` wymaga wszystkich obserwowanych klatek z fokusem oraz nieruchomej kamery. Treść `tools/unity/verify_msip_mesh_probe.csx` porównuje wysokości z NMT i zapisuje punkty. Ten drugi skrypt zakłada obecną próbkę i lokalne `city_krakow`.

## Źródła i warunki udostępniania

- [Katalog MSIP: model mesh 2023, pięć części](https://msip.krakow.pl/dataset/2861).
- [Użyta usługa WSL3](https://tiles-eu1.arcgis.com/svTzSt3AvH7sK6q9/arcgis/rest/services/Mesh2023_84_WSL3/SceneServer).
- [Metadane elementu, w tym `licenseInfo`](https://www.arcgis.com/sharing/rest/content/items/dc4f202eb04a4950bcd6894dd01f4df3?f=json). Zapis lokalny: `data/msip_mesh_probe/item.json`. Metadane zawierają ograniczenia odpłatnego udostępniania oraz wymóg pisemnej zgody administratora MSIP przy ciągłym, zorganizowanym wykorzystaniu serwisów w niekomercyjnych systemach w celu dalszego udostępniania. Publiczny dostęp do endpointu nie oznacza nieograniczonej redystrybucji. Próba pozostaje lokalna; nie opublikowano danych ani aplikacji z tym modelem.
- [Specyfikacja Esri: bufor legacy I3S](https://github.com/Esri/i3s-spec/blob/master/docs/1.6/defaultGeometrySchema.cmn.md) i [węzły oraz środki `mbs`](https://github.com/Esri/i3s-spec/blob/master/docs/1.7/3DNodeIndexDocument.cmn.md).

Wniosek z próby: źródło jest technicznie użyteczne do realistyczniejszego otoczenia oglądanego z góry. Integracja w głównych scenach pozostaje osobnym zadaniem, obejmującym streaming, usunięcie konfliktów z terenem, ponowny pomiar wydajności i wyjaśnienie warunków dalszego udostępniania.

## Porównanie lżejszych wariantów tego samego miejsca (12.11.2026)

Osobna lokalna scena `Assets/LocalMsipProbe/LodComparison/MsipLodComparison.unity` porównuje oryginalne końcowe kafelki z ich przodkami o dwa i cztery poziomy wyżej w hierarchii I3S. Są to źródłowe uproszczenia geometrii i tekstur MSIP, z rzeczywistym wyglądem obiektów. Nie generowano fikcyjnych fasad. Ponieważ przodkowie pokrywają większy teren, wszystkie trzy wersje przycięto do wspólnego prostokąta x od -1050 do -850 m, z od -250 do -60 m. Przy przecinaniu trójkątów współrzędne UV są interpolowane na nowych krawędziach.

Zmierzono osobno zasoby każdego wariantu w Unity, z identycznymi ustawieniami importu i materiałem URP Unlit:

- `high`: 202720 trójkątów, 58 siatek/renderów, 124840928 B obiektów tekstur (119,06 MiB), 21986096 B obiektów siatek (20,97 MiB).
- `medium`: 13210 trójkątów, 6 siatek/renderów, 8394816 B obiektów tekstur (8,01 MiB), 1436232 B obiektów siatek (1,37 MiB).
- `low`: 2168 trójkątów, 2 siatki/renderery, 2798272 B obiektów tekstur (2,67 MiB), 237328 B obiektów siatek (0,23 MiB).

Wersja pośrednia ma około 15,35 razy mniej trójkątów i około 14,87 razy mniejszy rozmiar obiektów tekstur od `high`. Te proporcje dotyczą zasobów, nie wzrostu FPS. `Profiler.GetRuntimeMemorySizeLong` raportuje rozmiar obiektów Unity, nie niezależny pomiar VRAM. Scena porównawcza trzyma wszystkie wersje w pamięci do natychmiastowego przełączania i aktywuje renderowanie tylko jednej, więc rozmiar całej sceny/procesu nie jest kosztem pojedynczego wariantu. Nie wykonano nowego benchmarku FPS.

Sześć zrzutów `unity/Captures/msip_lod_comparison_2026-11-12/{high,medium,low}_{aerial,street}.png` wykonano w 2560×1440, przy FOV 60°, z identycznymi pozycjami i orientacjami kamery dla danego widoku. Pozycja z góry: `(-821.531555, 155, -360.6729)`, cel `(-956.531555, 12, -155.6729)`. Pozycja z ulicy: `(-909, 6.25340748, -220)`, cel `(-974, 18, -147)`. Kamera nie zmienia wysokości w zależności od wariantu siatki. [Raport zasobów, kamery i hashe manifestów](../benchmarks/msip_lod_comparison_2026-11-12.json).

Ocena wizualna: `medium` zachowuje rozpoznawalne bryły muzeum, sąsiednich budynków, układ placu, drogi oraz rzeczywiste kolory i wzory elewacji w widoku z góry. Ubywa szczegółów dachów i małych obiektów, a tekstury są mniej ostre. Z ulicy rozmycie i deformacje są wyraźniejsze, w tym zanika czytelność napisu na muzeum. `low` z badanego kadru jest już mocno rozmyty i deformuje front muzeum; nadaje się jako kandydat dla dalszego widoku, a nie zamiennik szczegółowej siatki przy zbliżeniu. Nie ustalono progów przełączania LOD ani jakości dla innych części miasta.

W Play klawisze `1/2/3` przełączają `high/medium/low`, zachowując bieżącą kamerę; `V` przełącza kamerę z góry/z ulicy. `WASD`, `Q/E`, `Shift` i PPM służą do swobodnego oglądania. Na starcie wybrana jest wersja pośrednia. To odrębne sterowanie od pierwszej sceny próby, w której `1/2/3` zmieniały pozycję kamery.

Odtworzenie z katalogu głównego repozytorium:

```bash
uv run --group geodata tools/unity/probe_msip_mesh.py --radius 90
uv run --group geodata tools/unity/probe_msip_mesh.py --radius 90 --lod-up 2 --out data/msip_mesh_probe/lod2 --cache-dir data/msip_mesh_probe/cache
uv run --group geodata tools/unity/probe_msip_mesh.py --radius 90 --lod-up 4 --out data/msip_mesh_probe/lod4 --cache-dir data/msip_mesh_probe/cache
uv run --group geodata tools/unity/clip_msip_comparison.py
cp tools/unity/MsipLodComparisonControls.cs unity/Assets/LocalMsipProbe/MsipLodComparisonControls.cs
```

Po zakończeniu kompilacji wykonaj w Edit Mode treść `tools/unity/setup_msip_lod_comparison.csx` przez Unity MCP. Skrypt zachowuje istniejącą scenę porównania i odmawia jej nadpisania. Dane oraz wygenerowane assety pozostają w ignorowanych katalogach. Zweryfikowano pole powierzchni przycinanego trójkąta, zachowanie afinicznych UV, odrzucenie rozłącznej geometrii, zachowanie geometrii wewnętrznej oraz zgodność liczników eksportu i siatek Unity. Przełączanie aktywuje dokładnie jeden wariant i zachowuje transformację kamery.

Wynik uzasadnia dalszą próbę z LOD i streamingiem jako sposobem zachowania rozpoznawalnego Krakowa przy mniejszym koszcie zasobów. Nie potwierdza płynności całego miasta z flotą ani nie zmienia warunków udostępniania źródła.
