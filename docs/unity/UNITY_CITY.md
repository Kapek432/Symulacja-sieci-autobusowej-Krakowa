# Mapa całego Krakowa w Unity

Pełny odbiór #10, budżet wydajności, dowody i kolejność przygotowania lokalnych danych: [UNITY_DEMO_ACCEPTANCE.md](UNITY_DEMO_ACCEPTANCE.md).

Aktualizacja #10 (24.10.2026): BusReplayCity wczytuje również lokalną paczkę 91257 budynków LoD1. Przed Play przygotuj `buildings_krakow/buildings.json` według [instrukcji budynków](UNITY_BUILDINGS.md). Dalekie siatki i cienie są ograniczane według wielkości ekranowej, a w zbliżeniu wracają pełne bryły; przełącznik Budynki pozostaje nadrzędny. [Najnowszy pomiar](UNITY_DEMO_PERFORMANCE.md) obejmuje pełny start i porównanie renderowania. Poniższe opisy i serie z 21.10 dokumentują wcześniejsze etapy mapy.

Issue #57 rozszerza dotychczasowy wycinek 1 × 1 km na całe miasto Kraków w granicach administracyjnych. Osobna scena `unity/Assets/Scenes/BusReplayCity.unity` uruchamia tryb `ReplayApp.loadCity`. Dotychczasowa `BusReplayTerrain` pozostaje sceną małego wycinka 179 z NMT i OSM. Obejmuje NMT, ortofotomapę i dotychczasowe warstwy ulic, chodników, zieleni oraz wody z OSM. Replay GPS, panel pojazdu i sterowanie czasem pozostają częścią tej samej sceny. Budynki oraz porównanie obserwacji z DES są osobnymi zadaniami.

## Uruchomienie

Przy wyłączonym Play, z korzenia repozytorium:

```bash
uv sync --group geodata --group visualization
uv run --group geodata export-city --stage plan
uv run --group geodata export-city --stage all --resume
uv run --group geodata export-city --stage check
```

Dane replayu `network.json`, plik pozycji i jego `.meta.json` przygotowuje się zgodnie z [kontraktem eksportu](EXPORT_UNITY.md). Ich nazwy ustawia komponent `ReplayApp`. Eksporter miasta korzysta z `network.json` również do przypisania profili mostów. Origin sieci musi być zgodny z mapą; niezgodność zatrzymuje ładowanie z komunikatem.

Po zakończeniu eksportu otwórz `BusReplayCity` w Unity 6000.6.6f1 i kliknij Play. Kamera zaczyna nad miastem; kółko przybliża, przeciąganie lewym przyciskiem i WASD przesuwają widok, prawy przycisk obraca. Przełącznik stylu pokazuje ortofotomapę albo mapę z OSM. Suwak czasu, pauza, prędkość i wybór autobusu działają jak w [replayu podstawowym](UNITY_MCP.md). Pierwsze budowanie geometrii jest widoczne stopniowo; do pokazu warto uruchomić scenę wcześniej.

Końcowe pakiety głównych scen są opisane w [UNITY_FINAL.md](UNITY_FINAL.md): doba 9.11, pierwszy seed i parametry wybrane przed TEST. Poniższa instrukcja przygotowania pakietu 6.11 jest historyczna i nie podmienia danych końcowych scen.

### DES i porównanie GPS z DES dla całego miasta

- `BusReplayDesCity` odtwarza całą dobę DES na mapie Krakowa.
- `BusReplayComparisonCity` używa tego samego zegara dla obserwacji GPS i symulacji. Przełączniki warstw działają jak w scenie porównawczej linii 179. Koła oznaczają GPS, a romby DES.

Obie sceny mają ustawione domyślne ścieżki. Po przygotowaniu mapy Krakowa z powyższej instrukcji zbuduj lokalną paczkę jednym poleceniem i kliknij Play w wybranej scenie. Replay aktualnego modelu odtwarza `uv run python tools/network_experiments/export_scheduled_replay.py`. Korzysta z nowego rejestru i zweryfikowanej geometrii wcześniejszego pokazu. Każdy kurs zaczyna się najwcześniej według rozkładu. [Pochodzenie aktualnych eksportów](../benchmarks/scheduled-refit-unity-exports.json).

```bash
uv run python tools/network_experiments/prepare_unity_city.py \
  --replay data/processed/scheduled-start-refit-v1/replay-v1
```

Paczka powstaje w `unity/Assets/StreamingAssets/data/m6_city` i wymaga GPS z archiwum `data/raw_A`. Skrypt używa tego samego rozkładu GTFS co DES, zachowuje rzeczywiste czasy raportów GPS i wybiera po jednej próbce na pojazd na 30 s oraz próbki przy zmianach kursu i dłuższych przerwach. Warstwy pokazują dobę obsługi 06.11.2026 i wspólne współrzędne. GPS zawiera obserwacje ze 155 linii. Suwak sceny porównawczej obejmuje zakres zarejestrowanych obserwacji GPS. Wspólny czas pozwala porównać ruch na mapie, a pojazdy pozostają niezależne w obu warstwach.

Pełny replay DES obejmuje 158 linii. Do szybszego pokazu można wskazać w polu `Positions File` sceny `BusReplayDesCity` jedno z czterech osobnych okien z katalogu `replay-v1/windows`. Plik `.meta.json` musi leżeć obok wybranego JSONL. [Raport pomiarów](../benchmarks/m6-unity-startup.json).

`--stage fetch` pobiera tylko rastry; `--stage export --resume` wykorzystuje istniejące źródła. `--tile 0_0` można podać wielokrotnie do prób częściowych: ich wynik pozostaje w katalogu roboczym, bez zastępowania pełnego `city.json`. `--stage check` sprawdza SHA plików i pokrycie już opublikowanej paczki, bez połączenia z WCS. `--resume` porównuje konfigurację, snapshot PBF, treść sieci, źródeł, kod eksportera i wersje bibliotek; zmiana zależności nie może po cichu zachować starych profili mostów. Źródłowy PBF jest potrzebny do ponownego eksportu, ale nie do odtwarzania gotowej paczki.

Dla istniejącej pełnej paczki można wykonać `uv run --group geodata export-city --stage overview`, a następnie `--stage check`. Migracja wypala gotowe warstwy mapy bez ponownego pobierania rastrów i bez źródłowego PBF. Wymaga zatrzymania Play; zachowuje poprzednią generację.

## Dane i pokrycie

Granica pochodzi z relacji administracyjnej OSM **2768922**, `name=Kraków`, `admin_level=8`, z lokalnego PBF Małopolski. Eksporter odmawia niejednoznacznego wyboru granicy. Plan obejmuje **397 kafelków po 1000 × 1000 m** przecinających granicę; prostokąt lokalny to `[-11000, -11000, 20000, 8000]`. Kafelki mogą wystawać poza granicę, ale kompletność jest liczona względem właściwej geometrii administracyjnej.

Zweryfikowana 21.10.2026 paczka `generations/a5bcd19116cabc7b2895`: powierzchnia miasta 325 680 854,06 m², planowane i poprawne pokrycie **100%**, lista braków pusta, `complete=true`. Wartość raportu `1.0000000000000069` to błąd zaokrąglenia arytmetyki geometrycznej. To pokrycie źródłowe miasta, bez deklarowania danych dla całego prostokąta poza nim.

NMT pochodzi z WCS Geoportalu/GUGiK, datum **PL-EVRF2007-NH**, źródłowa rozdzielczość pobrania **2 m**. Ortofotomapa jest pobrana jako RGB **1 m/piksel**. Reprojekcja korzysta ze wspólnego układu `geo.to_xz`: origin **50.0617°N / 19.9373°E**, X na wschód, Z na północ, **Y = H − 200 m**. Dane źródłowe i zdjęcia mogą pochodzić z różnych okresów; czas pobrania nie oznacza czasu pomiaru.

Poziomy szczegółowości mają siatki **257/129/65/33** i tekstury **1024/512/256/128**. Wysokości na wspólnych węzłach pozostają identyczne; brzegi są zszywane przy różnicy jednego poziomu. Jawne maski NoData usuwają niepoprawne trójkąty. Sampler autobusów, tras i przystanków odpowiada renderowanym trójkątom, także na zszytym brzegu i podczas pauzy. Brak pokrycia nie jest zastępowany płaskim terenem.

Duże pliki pozostają lokalnie i poza Gitem:

- `data/geoportal/city/`: granica, plan, rejestr źródeł, GeoTIFF-y i metadane WCS.
- `data/osm/city/`: wspólny snapshot obiektów OSM.
- `unity/Assets/StreamingAssets/data/city_krakow/`: indeks i niezmienne generacje paczki; wewnątrz generacji `coverage.json`, `sources-provenance.json`, `bridges.json` i pliki kafelków.

Nowa generacja zastępuje indeks dopiero po walidacji i sprawdzeniu kompletności. Przerwany lub niepełny eksport zachowuje poprzednią działającą paczkę. Cztery timeouty WCS podczas przygotowania rozwiązano wznowieniem; konfiguracja miasta dopuszcza 120 s i trzy próby na żądanie. Wszystkie 794 źródła dla 397 kafelków były dostępne przy zakończeniu przygotowania.

## Mosty i ograniczenia

Paczka zawiera **827 przybliżonych profili** przypisanych do odcinków sieci i linii. Wysokość pomostu jest interpolowana z przyczółków; nie jest to model konstrukcji mostu ani pomiar jego niwelety. **135 przypadków nierozstrzygniętych** pozostaje w diagnostyce `bridges.json`. Samo zbliżenie współrzędnych do mostu nie wystarcza do podniesienia pojazdu: konieczny jest zgodny kontekst odcinka, a niejednoznaczność zachowuje wysokość terenu. Dolna krzyżująca się trasa nie dziedziczy pomostu górnej.

Widok ogólny jest utrzymywany stale. Szczegóły ograniczają budżety konfigurowane w `unity_city.runtime`: 256 MiB tekstur, 256 MiB geometrii i maksymalnie 32 kafelki. Do tekstur wliczane są oba warianty stylu. Planer pozostawia miejsce na jednoczesne utrzymanie starego i nowego kafelka przy zamianie LOD; zasoby oczekujące na zwolnienie nadal zajmują budżet. Brak szczegółu zachowuje działający widok ogólny. Budżet budowania 4 ms jest sprawdzany między całymi kafelkami; pojedyncze wczytanie lub przebudowanie siatki może trwać dłużej.

## Ograniczenie pracy poza kadrem i podczas ruchu

Poziomy 2/3 używają opcjonalnej wypalonej tekstury mapy 256 × 256 zamiast osobnych siatek OSM. Z bliska pozostaje geometria ulic, wody i zieleni. Zachowane są oba style, maska NoData i północ obrazu. Starsze paczki działają bez migracji; SHA obejmuje nowy PNG. Zapis PNG odbywa się przez plik tymczasowy i atomową zamianę, również przy wznowieniu po przerwanym zapisie.

Przebudowa szczegółów czeka na 200 ms spokoju kamery (`camera_settle_s`). Podczas ruchu pozostają ostatnie poprawne szczegóły i widok ogólny, a zwalnianie zasobów trwa nadal. Po zatrzymaniu dobierany jest aktualny LOD. Nie jest to asynchroniczne IO: pojedyncze budowanie kafelka i odświeżanie sieci mogą nadal zatrzymać główny wątek. Dodatkowej puli gotowych siatek nie dodano; zwiększałaby pamięć, a bramka ruchu już usunęła większość zmierzonych skoków podczas przejazdu.

Modele autobusów poza kadrem są ukrywane. Dane wszystkich pojazdów pozostają próbkowane co klatkę; dalekie znaczniki odświeżają pozycję i wygląd rotacyjnie, nominalnie około 10 Hz przy szybkich klatkach. Wybrany autobus, zbliżenie, seek i zmiana wysokości terenu wymuszają aktualizację. Przy wolnych klatkach częstotliwość dalekich znaczników jest niższa. Niezmienny wygląd nie jest ponownie ustawiany. Sampler zszytych brzegów korzysta z indeksu komórek, a profile mostów odrzucają punkty poza granicami przed dokładnym sprawdzaniem odcinków.

## Weryfikacja

Python: **473 testy zaliczone**, w tym 27 testów miasta; `uv run ruff check src tests` bez uwag. Unity: **111/111 EditMode**, w tym maski NoData, narożniki, LOD, cache i pamięć przejściowa, spójność samplera, odświeżenie przy pauzie, profile mostów i niezgodny origin. Polecenie `export-city --stage check` potwierdziło kompletność opublikowanej paczki. Niezależny przegląd kodu zakończył się bez pozostałych uwag Critical/Important po poprawkach. Próba runtime zachowanych trybów: `BusReplay` — 512 widocznych pojazdów; wycinek `BusReplayTerrain` (we wcześniejszej kontroli z tymczasowo wyłączonym `loadCity`) — 513 pojazdów, NMT i OSM załadowane, konsola bez błędów. Po próbie przywrócono scenę całego miasta, bez zapisu tymczasowych ustawień.

Pomiar lokalny zapisuje komponent `CityBenchmark`: `Begin(path, label, 30, 5, moveCamera)`. Wynik zawiera medianę/p95/max czasu klatki, liczbę pojazdów, draw calls, trójkąty, pamięć, parametry kamery i sprzęt. `map_load_ms` mierzy wczytanie terenu ogólnego; nie obejmuje późniejszego budowania całej geometrii sieci. Pełne raporty pozostają w ignorowanym `unity/Logs/`.

Pomiary przed optymalizacją, po odblokowaniu Maca i uaktywnieniu Game View: Apple M1 Pro, 16 GB RAM, Metal, Unity Editor 6000.6.6f1, 2560 × 1440, około 429–433 widocznych pojazdów. Każda próba trwała 30 s po 5 s stabilizacji; inicjalizacja terenu ogólnego zajęła 24,26 s i była wyłączona z próby klatek. Wynik nie jest pomiarem samodzielnego buildu. Pełne liczby: [raport JSON](../benchmarks/city_krakow_2026-10-21.json).

- Widok ogólny, wysokość kamery 25 km: mediana **62.4 ms**, p95 **73.4 ms**; 0 kafelków szczegółowych, tekstury 49.6 MiB, geometria 121.6 MiB.
- Zbliżenie centrum, wysokość około 407 m: mediana **15.5 ms**, p95 **54.9 ms**; 16 kafelków szczegółowych, tekstury 72.6 MiB, geometria 175.7 MiB.
- Przejazd kamery ±2,5 km: mediana **97.3 ms**, p95 **460.2 ms**; 11 kafelków szczegółowych, tekstury 56.6 MiB, geometria 143.3 MiB.
- Powtórzony przejazd: mediana **67.9 ms**, p95 **420.7 ms**; 13 kafelków szczegółowych, tekstury 57.6 MiB, geometria 147.1 MiB.

**Cel p95 ≤33,3 ms nie został osiągnięty.** Szczególnie odczuwalne są skoki podczas przemieszczania kamery: odczyt plików, projekcja OSM na zszyte trójkąty oraz budowa zależnej geometrii są wykonywane na głównym wątku. Powtórzenie przejazdu poprawia medianę, ale nie usuwa skoków. Widok ogólny ma około 6097 draw calls i 6,9 mln trójkątów; zbliżenie około 390 draw calls i 1,64 mln trójkątów. Następnym krokiem wydajnościowym jest rozdzielenie IO i obliczeń od tworzenia zasobów Unity oraz zmniejszenie liczby wywołań rysowania. Odbioru płynności nie oznaczono jako ukończonego.

Wcześniejsze próby przy zablokowanym Macu miały p95 około 183 ms dla miasta i 120 ms dla zbliżenia; nie są podstawą powyższych wyników. Podczas końcowych prób pojawiło się ostrzeżenie Metal `Ran out of Graphics Ring Buffer space`; nie odnotowano błędu loadera mapy. Ostrzeżenie i długie klatki pozostają częścią otwartego odbioru wydajności.

Końcowa seria po optymalizacji: [raport JSON](../benchmarks/city_krakow_optimization_2026-10-21.json). Przy tych samych parametrach głównych kamer zbliżenie dało medianę **7,0 ms / p95 42,8 ms**, a przejazd **6,2 ms / p95 32,4 ms** (przed zmianą 97,3/460,2 ms). To osobne przebiegi replayu, o innych czasach i obsadzie szczegółów; nie jest to izolowany pomiar jednej zmiany. Podczas ruchu szczegół nie przebudowuje się na bieżąco. Maksymalna klatka przejazdu nadal osiągnęła **1195 ms**, więc niski p95 nie oznacza braku zacięć.

Pełny widok miasta miał **129,5 ms / p95 198,0 ms**, czyli pogorszenie względem wcześniejszej serii mimo spadku draw calls **6097 → 3192**, trójkątów **6,91 → 1,99 mln** i pamięci geometrii **121,6 → 22,5 MiB**. Tekstury wzrosły **49,6 → 124,1 MiB**; zbliżenie z 32 szczegółami zajmowało 183,6 MiB tekstur i 129,5 MiB geometrii. Powtórzony przejazd osiągnął p95 17,7 ms, ale wysokość zmieniła się do 1002 m, dlatego nie służy do porównania z poprzednim przebiegiem na 407 m. Próba powtórzenia pełnego widoku straciła fokus i została wyłączona z porównania. **Odbiór wydajności pozostaje otwarty**, zwłaszcza dla całego miasta, pojedynczych długich klatek i ostrzeżenia Metal.

Po zmianach sprawdzono ponownie oba style, pauzę, zaznaczenie, seek i zmianę LOD. Dla autobusu 516/194 przy t=1791955808 pozycja i pomost nadal miały Y=4,256378 m; po seek do 1791955830 pozycja zmieniła się natychmiast do X/Z=−699,6/−679,6. Przy zbliżeniu dane obejmowały 383 pojazdy, a renderowane były 14. Konsola nie zgłosiła błędu loadera; zachowała ostrzeżenie Graphics Ring Buffer.

Obejrzano widok całego miasta oraz zbliżenia centrum, Nowej Huty, zachodu i południa. Sprawdzono również pauzę, przewijanie i zaznaczenie autobusu oraz powrót obu stylów. W rzeczywistym replayu pojazd **516, linia 194**, przy `t=1791955808`, X/Z=`−635,0/−831,9`, korzystał z profilu mostu: Y autobusu i pomostu **4,256 m**, a NMT pod nim **−0,752 m**. Jest to kontrola zgodności wizualizacji z przybliżonym profilem, nie geodezyjna walidacja mostu.

![Widok całego Krakowa](../images/city_krakow_overview.png)

![Zbliżenie mapy centrum](../images/city_krakow_center.png)

## Powrót do wycinka

Otwórz `Assets/Scenes/BusReplayTerrain.unity` i kliknij Play — scena zachowuje mały wycinek 179, NMT, ortofotomapę i OSM. Nie wymaga przełączania opcji: ma zapisane `loadCity=false`, `loadTerrain=true`, `loadOsm=true` oraz ścieżki `terrain_179/terrain.json` i `osm_179/osm.json`. Nowa `BusReplayCity` jest niezależnym zasobem sceny z własnym GUID i `loadCity=true`. Scena `BusReplay` zachowuje tryb podstawowy bez rastrów. Instrukcje przygotowania wycinka: [NMT i ortofotomapa](UNITY_TERRAIN.md), [OSM](UNITY_OSM.md).
