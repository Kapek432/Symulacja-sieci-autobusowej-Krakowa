# Issue #5: ulice, woda i zieleń z OSM w replayu

## Cel i uzasadnienie

Scena `BusReplayTerrain` pokazuje teren NMT z ortofotomapą przy linii 179 (#3). Na samym zdjęciu lotniczym trudno odczytać układ ulic i terenów zielonych, więc demo wygląda jak „zdjęcie z autobusami”, a nie jak mapa miasta. Warstwy OSM mają dać czytelny kontekst miasta: gdzie są jezdnie, chodniki, parki i woda, tak żeby trasy, przystanki i autobusy dało się osadzić w znanej strukturze miasta.

Wybrany wygląd (decyzja użytkownika, porównanie trzech makiet na prawdziwych danych): **styl mapy**. Ortofotomapa jest przygaszona i odbarwiona, a na niej leżą kryjące warstwy: białe jezdnie z szarą obwódką, węższe beżowe chodniki, zielone tereny zielone i niebieska woda. Uzasadnienie użytkownika: jest najczytelniejszy. Inne warianty wyglądu mogą przyjść później.

## Cele

- Warstwy OSM na tym samym obszarze co teren #3: EPSG:2180 `565800 243600 566800 244600` (`unity_terrain.bbox` w `configs/config.yaml`), w tym samym układzie lokalnym (`krakbus.viz.geo.to_xz`) i osadzone na tym samym samplerze wysokości co autobusy i trasy.
- Warstwy:
  - **jezdnie**: `highway` = primary, primary_link, secondary, secondary_link, tertiary, tertiary_link, residential, living_street, service, unclassified;
  - **chodniki i ciągi pieszo-rowerowe**: footway, cycleway, path, steps, pedestrian, platform;
  - **zieleń**: `leisure` = park, garden, pitch; `landuse` = grass, forest, meadow, recreation_ground, allotments; `natural` = wood, scrub, grassland;
  - **woda**: `natural=water` (w obecnym kwadracie tylko jeden mały staw) i `waterway=riverbank` / `water=*`, jeśli wystąpią.
- Poprawne wielokąty wieloczęściowe i z otworami (relacje multipolygon), tak aby np. woda nie zalewała wysp, a trawnik nie zakrywał budynku w środku.
- Powtarzalne pobranie i lokalny snapshot danych z zapisanym źródłem, datą danych, czasem pobrania i SHA-256; generowanie jedną komendą.
- Atrybucja „© OpenStreetMap contributors” widoczna na ekranie, gdy warstwy są wczytane.
- Eksporter przyjmuje dowolny bbox z konfiguracji i dzieli wynik na kafelki, żeby późniejsze rozszerzenie obszaru (#10) było kwestią konfiguracji, a nie przebudowy.

## Poza zakresem

- Budynki (#4).
- Rozszerzenie obszaru, podział całego miasta na fragmenty, culling i LOD (#10). Testujemy tylko obecny kwadrat 1 km².
- Wisła i mosty. Kwadrat celowo omija rzekę, bo NMT opisuje grunt, a nie jezdnię mostu. Dokumentacja ma uczciwie napisać, że wody w kwadracie praktycznie nie ma.
- Przełącznik stylów w Unity. Teraz tylko styl mapy (z włączaniem/wyłączaniem warstw), ale parametry wyglądu są w jednym miejscu.
- Zmiany DES, grafu GTFS i `network.json`. Warstwy są czysto wizualne.
- Map-matching autobusów do jezdni OSM.

## Antycele (porażka, nawet jeśli „działa”)

- Warstwy OSM zasłaniają trasy, przystanki, autobusy, znaczniki opóźnień lub zaznaczenie.
- Migotanie (z-fighting) warstw między sobą albo z terenem przy typowych odległościach kamery.
- Powierzchnie „wiszą” nad terenem albo się w nim zapadają na pochyłościach, bo wierzchołki są tylko na końcach długich odcinków.
- Ciche udawanie: przyjęte szerokości jezdni lub brakujące obiekty nieopisane w dokumentacji.
- Dane OSM lub duże eksporty w Gicie.
- Zepsucie zwykłej sceny `BusReplay` albo działania `BusReplayTerrain` bez wygenerowanej paczki OSM.

## Ograniczenia

- Konwencje repo: kod w `src/krakbus/`, progi i ścieżki w `configs/config.yaml`, `logging` zamiast `print`, `uv run`, testy `uv run pytest`, lint `uv run ruff check src tests`. Zależności geo w grupie `geodata` w `pyproject.toml`.
- `data/` i `unity/Assets/StreamingAssets/data/*` są ignorowane przez Git; tam trafiają snapshot OSM i paczka dla Unity.
- Unity 6000.6.6f1, testy EditMode w assembly `BusReplay.Tests`. Logika przetwarzania geometrii zostaje w Pythonie, Unity tylko wczytuje i rysuje.
- Pliki Markdown: jeden akapit = jedna fizyczna linia (#51).
- Obecne poziomy nad terenem: linie tras w `NetworkRenderer` są na +0,25 m. Warstwy OSM muszą leżeć poniżej nich.

## Decyzje

**Źródło danych (moja decyzja).** Wycinek województwa małopolskiego z Geofabrik (`malopolskie-latest.osm.pbf`, ok. 203 MB, aktualizowany codziennie), pobierany do `data/osm/` i przycinany lokalnie do bbox, czytany biblioteką `osmium` (pyosmium). Publiczne Overpass API podczas rozpoznania kilkakrotnie odrzuciło zapytania z powodu przeciążenia i samo odradza automatyczne użycie. Manifest snapshotu zapisuje URL, datę danych z nagłówka PBF, czas pobrania i SHA-256; ponowne uruchomienie korzysta z cache, a świadoma aktualizacja wymaga flagi.

**Szerokości jezdni (moja decyzja).** Kolejność: tag `width` (metry) → `lanes` × umowna szerokość pasa → umowna szerokość według klasy drogi. Tabela umownych szerokości jest w configu i w dokumentacji. W kwadracie `width` ma tylko ok. 3% obiektów, a `lanes` ok. 6%, więc w praktyce dominuje tabela. Wartości startowe z makiet: primary 14 m, primary_link 7 m, secondary 11 m, tertiary 9 m, residential 6 m, living_street 5 m, service 4 m, chodnik/ścieżka rowerowa/schody 2,2 m, path 1,6 m, pedestrian 4 m, platform 3 m.

**Pomijane obiekty (moja decyzja).** `highway=construction`, `tunnel=*` oraz `layer<0`. `area=yes` przy `highway=pedestrian` rysujemy jako powierzchnię, a nie linię.

**Przetwarzanie w Pythonie.** Python buforuje linie do pasów o zadanej szerokości, składa multipolygony, przycina do bbox, triangulując z otworami, zagęszcza krawędzie i wnętrza tak, żeby żaden trójkąt nie był większy od oczka siatki terenu (~4 m), i przelicza do układu lokalnego. Jezdnie jednej klasy można scalić (union), żeby nie było nakładania pasów na skrzyżowaniach.

**Paczka dla Unity.** Katalog `unity/Assets/StreamingAssets/data/osm_179/` z manifestem JSON (schema_version, origin, bbox, źródło i snapshot, atrybucja, lista kafelków i warstw, SHA-256 plików) i binarnymi siatkami nazwanymi po hashu zawartości, wzorem `terrain_179`. Wierzchołki mają x, z w metrach lokalnych, bez wysokości: Y ustala Unity z samplera terenu. Kafelki np. 250 m, aby rozszerzenie obszaru było konfiguracją.

**Unity.** Nowy loader i widok wzorem `TerrainView` / `TerrainSurface`, włączany w `ReplayApp` flagą jak `loadTerrain` i używany tylko w `BusReplayTerrain`. Każdy wierzchołek dostaje Y z `TerrainSurface.TryHeight` plus mały offset; wierzchołki poza poprawnym terenem (NoData) są pomijane razem z trójkątami. Kolejność od dołu: teren → zieleń i woda → chodniki → jezdnie (obwódka, potem wypełnienie) → trasy (+0,25 m) → przystanki i autobusy. Gdy warstwy OSM są wczytane, materiał terenu jest przygaszany i odbarwiany. Kolory, przezroczystości, przygaszenie i offsety są w jednym miejscu, żeby kolejne style były prostym dodatkiem.

**Brak lub uszkodzenie paczki OSM (moja decyzja).** Warstwy OSM są dekoracją, więc w odróżnieniu od terenu (który dziś zatrzymuje replay pełnoekranowym błędem) ich problem nie zatrzymuje sceny. Brak paczki, złe SHA-256, niezgodny origin/bbox albo paczka zbudowana dla innego terenu: replay działa na samym terenie bez przygaszenia, a w rogu ekranu pojawia się mały, nieblokujący komunikat z powodem i oczekiwaną ścieżką; pełny opis idzie do logu Unity. Wymaga to nowego, lekkiego komunikatu obok istniejącego `ErrorOverlay`.

**Powiązanie z terenem (moja decyzja).** Eksport OSM czyta wygenerowany `terrain_179/terrain.json`: bierze z niego origin, lokalny prostokąt do przycięcia (a nie obrócony kwadrat EPSG:2180) i krok siatki do zagęszczania. Teren musi więc być wygenerowany wcześniej; brak `terrain.json` albo niezgodność jego `source_bbox` z bbox z configu kończy eksport czytelnym błędem. Manifest OSM zapisuje SHA-256 manifestu terenu, a Unity porównuje je z wczytanym terenem i przy niezgodności zachowuje się jak przy uszkodzonej paczce. „Jedna komenda” oznacza pobranie/odczyt snapshotu i eksport paczki, przy założeniu wygenerowanego terenu.

**Powtarzalność danych (moja decyzja, jak dla Geoportalu).** Powtarzalna jest procedura, nie identyczne dane: `malopolskie-latest` zmienia się codziennie, więc osoby generujące w różne dni mogą mieć różne dane. Każdy snapshot zapisuje datę danych i SHA-256, a dokumentacja to wyjaśnia. Config pozwala opcjonalnie podać oczekiwane SHA-256 snapshotu; gdy jest ustawione, niezgodność kończy eksport błędem.

**Przełącznik warstw (moja rekomendacja).** Przycisk „Mapa OSM” w istniejącym panelu sterowania replayem (`ReplayControls`) oraz skrót klawiszowy `M` (wolny; WASD steruje kamerą). Domyślnie warstwy są włączone, jeśli paczka się wczytała. Wyłączenie ukrywa warstwy i przywraca normalne kolory ortofotomapy; przycisk jest nieaktywny, gdy paczki brak. Służy do pokazania na demo różnicy „zdjęcie ↔ mapa” i jest punktem zaczepienia dla późniejszych stylów, ale samych dodatkowych stylów nie robimy.

**Atrybucja.** Napis „© OpenStreetMap contributors” w rogu ekranu, zawsze gdy warstwy są widoczne (znika po ich wyłączeniu).

## Weryfikacja

- Testy Python na syntetycznych danych: multipolygon z otworem i wyspą, przycięcie do bbox, kolejność wyboru szerokości, pomijanie tuneli i budowy, zgodność z `geo.to_xz`, gęstość wierzchołków, manifest i SHA, odmowa przy niezgodnym bbox lub originie.
- Testy Unity EditMode: wczytanie manifestu, błędne SHA i brakujące pliki, pomijanie trójkątów w dziurach NoData, kolejność wysokości warstw względem tras.
- Próba w scenie: warstwy pokrywają się z ortofotomapą w kilku punktach kontrolnych (np. Al. Trzech Wieszczów, Park Jordana, Planty), brak migotania z bliska i z daleka, trasa 179 i autobusy czytelne, przewijanie i zaznaczanie działają. Zrzuty z bliska i z daleka do `docs/images/`.
- Dokumentacja `docs/unity/UNITY_OSM.md`: komendy odtworzenia, źródło i data danych, tabela szerokości, ograniczenia (brak wody, umowne szerokości, braki OSM), atrybucja.

## Pozostawione wykonawcy

Dokładny format binarny siatek, rozmiar kafelka, nazwy komend i modułów, shader i sposób przygaszenia terenu, konkretne wartości offsetów i kolorów (w duchu makiety stylu B), sposób scalania pasów jezdni oraz biblioteki do buforowania i triangulacji (np. shapely i mapbox-earcut lub triangle), o ile pasują do grupy `geodata`.
