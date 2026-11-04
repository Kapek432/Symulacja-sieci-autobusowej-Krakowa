# Audyt źródeł wyposażenia sześciu przystanków - 04.11.2026

Aktualizacja po audycie: [wdrożono liczniki ZTP i modułowe modele](UNITY_STOP_EQUIPMENT.md). Poniższe ustalenia pozostają zapisem audytu; dawne warianty demonstracyjne zastąpiła inwentaryzacja, a geometria i orientacja nadal są umowne.

Zakres #43: sprawdzić, czy można programowo pozyskać wyposażenie i referencje dla sześciu demonstracyjnych przystanków z `stop_models.json`. Nie zmieniono modeli, ich rozmieszczenia ani danych symulacji. Surowe odpowiedzi i zdjęcie pozostały lokalnie w `data/processed/stop_reference_audit/2026-11-04/`.

## Wynik

Oficjalna inwentaryzacja ZTP zawiera wyposażenie dla wszystkich sześciu przystanków. Po odwróceniu lokalnego rzutu z eksportu sieci najbliższe rekordy ZTP leżą 0,155-0,647 m od punktów GTFS. Ten sam kod BusMan występuje na odpowiednim punkcie OSM w lokalnym PBF. To mocny dowód identyfikacji przystanku; odległość nie dowodzi dokładności położenia poszczególnych wiat.

- **12306 → AGH / UR 01, 826-01:** odległość do ZTP 0,549 m; **2 wiaty**, płyty chodnikowe, zatoka; ZTP `Pasy_medialne=nie`. OSM [724399302](https://www.openstreetmap.org/node/724399302): `shelter=yes`, `bench=yes`, `bin=yes`; OSM podaje pasy dotykowe, co wymaga rozstrzygnięcia na referencji.
- **12307 → AGH / UR 02, 826-02:** odległość 0,647 m; **2 wiaty**, kostka, zatrzymanie na jezdni, pasy medialne; uwaga ZTP `zielony przystanek`. OSM [724399311](https://www.openstreetmap.org/node/724399311): wiata, ławka i kosz. Obecny umowny wariant Unity to sam słupek.
- **12940 → Muzeum Narodowe 04, 825-04:** odległość 0,448 m; **1 wiata**, płyty chodnikowe, pasy medialne i krawężnik Kassel-Kerb. OSM [9992719512](https://www.openstreetmap.org/node/9992719512) potwierdza wiatę, ławkę i kosz; obrys platformy jest w [234016003](https://www.openstreetmap.org/way/234016003).
- **12941 → Muzeum Narodowe 05, 825-05:** odległość 0,155 m; **1 wiata**, płyty chodnikowe, bez pasów medialnych według ZTP. OSM [10024407951](https://www.openstreetmap.org/node/10024407951) potwierdza wiatę, ławkę i kosz; platforma [234016004](https://www.openstreetmap.org/way/234016004). Obecny umowny wariant Unity to sam słupek.
- **11248 → Jubilat 03, 823-03:** odległość 0,233 m; **1 wiata**, płyty chodnikowe, zatoka, bez pasów medialnych według ZTP. OSM [2611219192](https://www.openstreetmap.org/node/2611219192) potwierdza wiatę, ławkę i kosz.
- **12967 → Jubilat 04, 823-04:** odległość 0,397 m; **1 wiata**, płyty chodnikowe, zatrzymanie na jezdni, bez pasów medialnych według ZTP. OSM [724399297](https://www.openstreetmap.org/node/724399297) potwierdza wiatę, ławkę i kosz. Obecny umowny wariant Unity to sam słupek.

Łącznie ZTP podaje osiem wiat na sześciu przystankach. Trzy ustawienia `pole` w demonstracji nie odzwierciedlają tej inwentaryzacji; pozostałe ustawienia `shelter` również nie odtwarzają dwóch osobnych wiat na przystankach AGH. To wskazanie dalszej pracy, a nie automatyczna zmiana konfiguracji.

## Oficjalny interfejs ZTP

Źródłem jest [warstwa ArcGIS `przystanki_kmk`](https://services-eu1.arcgis.com/svTzSt3AvH7sK6q9/arcgis/rest/services/Przystanki_Komunikacji_Miejskiej_w_Krakowie/FeatureServer/0), wskazywana przez mapę KMK na [stronie danych otwartych ZTP](https://ztp.krakow.pl/dane-otwarte). Warstwa ma identyfikator 0, item `73cfc1778d0d4305a643ef0d2cb13e1f`. Publiczne zapytanie nie wymagało tokenu.

Potwierdzone pola obejmują `Wiata_liczba`, `Ławki_poza_wiatą`, `Kosze_przystankowe`, `Gablota_rozkładowa`, `Nawierzchnia_peronu`, `Pasy_medialne`, `Krawężnik_peronowy`, `Geometria_przystanku` i `Inne_konstukcje`. Wartości null pozostają nieznane. Pole ławek dotyczy ławek poza wiatą, więc zero nie przeczy tagowi OSM `bench=yes`. Obrysu platformy nie należy traktować jako obrysu wiaty.

Zapytanie dotyczy nazw trzech zespołów, pobiera typy przystanków i geometrię w EPSG:4326, a sonda zachowuje kandydatów autobusowych i tramwajowo-autobusowych. Najbliższy kolejny kandydat ZTP dla badanych punktów jest odległy o co najmniej 52,86 m. Dodatkowe sprawdzenie kodów BusMan w OSM ogranicza ryzyko pomylenia stron ulicy lub przystanku tramwajowego.

Odtworzenie oficjalnej części audytu z korzenia repozytorium:

```bash
uv run python tools/geodata/probe_ztp_stops.py \
  --output data/processed/stop_reference_audit/2026-11-04/official_probe
```

Sonda zapisuje `response.json` i `candidates.json` z pełnym URL zapytania oraz czasem pobrania. Nie wybiera automatycznie wyposażenia do Unity. Odrzuca odpowiedź błędu API i sygnał niepełnego wyniku `exceededTransferLimit`, zamiast interpretować je jako brak danych. Przy ponownym wykonaniu powstaje aktualny odczyt, który może różnić się od niniejszego audytu.

## OSM i daty

Użyto istniejącego `data/osm/malopolskie-latest.osm.pbf`, bez nowego pobierania: znacznik danych **2026-10-19T20:21:11Z**, SHA-256 `8b7ac51fa675e9092ccbf9d2299e28bd7f2d8c9e3956c55585b0cf14ab21395b`, źródło [Geofabrik Małopolskie](https://download.geofabrik.de/europe/poland/malopolskie.html). Zebrano kandydatów w promieniu 65 m; do korelacji użyto właściwego `ref`, nie wszystkich ławek i koszy w otoczeniu. Surowe tagi i geometrie są w lokalnym `osm.json`, zestawienie powiązań w `matched.json`.

W AGH / UR 01 i Muzeum Narodowe 04 występują rozbieżności między tagami punktów a obszarów OSM dotyczącymi nawierzchni dotykowej; AGH / UR 01 ma też rozbieżność z polem ZTP. Nie rozstrzygnięto jej przez łączenie tagów. Nie potwierdzono dokładnych położeń, orientacji, wymiarów i typów konstrukcyjnych wszystkich wiat.

Eksport Unity odwołuje się do GTFS `GTFS_KRK_A_20261012_123022.zip`, OSM do migawki z 19.10, a ZTP do odczytu z 04.11.2026. `EditDate` nie jest datą wykonania zdjęcia ani gwarancją obowiązywania wszystkich atrybutów w dniu replayu. Puste `validFrom`/`validUntil` nie dowodzą zgodności historycznej z 14.10.2026.

## Zdjęcia i ograniczenia dostępu

- **Mapillary:** brak `MAPILLARY_ACCESS_TOKEN` i `MAPILLARY_TOKEN` w środowisku. Nie odpytywano API zdjęć, więc pokrycie jest **niesprawdzone**, a nie zerowe. Następny krok może użyć tokenu przez zmienną środowiskową; nie należy wpisywać go do repo ani dziennika.
- **Załączniki ZTP:** warstwa zgłasza `hasAttachments=false`, nie publikuje więc tu zdjęć przystanków jako załączników.
- **Wikimedia Commons:** wykonano po jednym zapytaniu geograficznym o promieniu 150 m dla środka każdej pary przystanków. AGH / UR i Jubilat zwróciły błąd `cirrussearch-too-busy-error`; nie są to wyniki zerowego pokrycia. Muzeum Narodowe zwróciło 15 kandydatów przy limicie 15, nie deklarujemy więc pełnego zbioru.
- Pobrano i obejrzano jeden [widok al. Krasińskiego na południe](https://commons.wikimedia.org/wiki/File:Zygmunta_Krasi%C5%84skiego_Avenue,_view_to_S,_Krak%C3%B3w,_Poland.jpg), autor Zygmunt Put, data 06.12.2020, CC BY-SA 4.0. Nadaje się do kontekstu ulicy, ale wiaty są odległe i zdjęcie nie wystarcza do rekonstrukcji wyposażenia z 2026 r. Zdjęcia nie dodano do Git.

Metadane itemu ZTP odczytane w audycie mają puste `licenseInfo` i `accessInformation`; sam dostęp do API nie określa warunków redystrybucji. Przed publikacją pobranych materiałów trzeba ustalić odpowiednie warunki i atrybucję. OSM pozostaje źródłem z obowiązkami ODbL; zdjęcia mają własne licencje. Audyt nie zmienia licencji projektu.

## Następny krok dla #43

Najprostszy kandydat do pierwszego modelu opartego na danych to **Muzeum Narodowe 04**: jeden obiekt wiaty według ZTP, obrys platformy w OSM i znane atrybuty krawężnika oraz nawierzchni. Można przygotować poprawioną konfigurację wyposażenia, ale wierna geometria wiaty nadal wymaga użytecznych zdjęć lub dokumentacji wymiarowej. AGH / UR 02 jest ciekawszym kolejnym etapem ze względu na dwie wiaty i opis zielonego przystanku.
