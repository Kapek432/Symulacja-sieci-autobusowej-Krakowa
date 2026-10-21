# Mapa całego Krakowa w Unity

Issue #57 rozszerza dotychczasowy wycinek 1 × 1 km na całe miasto Kraków w granicach administracyjnych. Scena `unity/Assets/Scenes/BusReplayTerrain.unity` uruchamia tryb `ReplayApp.loadCity`. Obejmuje NMT, ortofotomapę i dotychczasowe warstwy ulic, chodników, zieleni oraz wody z OSM. Replay GPS, panel pojazdu i sterowanie czasem pozostają częścią tej samej sceny. Budynki oraz porównanie obserwacji z DES są osobnymi zadaniami.

## Uruchomienie

Przy wyłączonym Play, z korzenia repozytorium:

```bash
uv sync --group geodata --group visualization
uv run --group geodata export-city --stage plan
uv run --group geodata export-city --stage all --resume
uv run --group geodata export-city --stage check
```

Dane replayu `network.json`, plik pozycji i jego `.meta.json` przygotowuje się zgodnie z [kontraktem eksportu](EXPORT_UNITY.md). Ich nazwy ustawia komponent `ReplayApp`. Eksporter miasta korzysta z `network.json` również do przypisania profili mostów. Origin sieci musi być zgodny z mapą; niezgodność zatrzymuje ładowanie z komunikatem.

Po zakończeniu eksportu otwórz `BusReplayTerrain` w Unity 6000.6.6f1 i kliknij Play. Kamera zaczyna nad miastem; kółko przybliża, przeciąganie lewym przyciskiem i WASD przesuwają widok, prawy przycisk obraca. Przełącznik stylu pokazuje ortofotomapę albo mapę z OSM. Suwak czasu, pauza, prędkość i wybór autobusu działają jak w [replayu podstawowym](UNITY_MCP.md). Pierwsze budowanie geometrii jest widoczne stopniowo; do pokazu warto uruchomić scenę wcześniej.

`--stage fetch` pobiera tylko rastry; `--stage export --resume` wykorzystuje istniejące źródła. `--tile 0_0` można podać wielokrotnie do prób częściowych: ich wynik pozostaje w katalogu roboczym, bez zastępowania pełnego `city.json`. `--stage check` sprawdza SHA plików i pokrycie już opublikowanej paczki, bez połączenia z WCS. `--resume` porównuje konfigurację, snapshot PBF, treść sieci, źródeł, kod eksportera i wersje bibliotek; zmiana zależności nie może po cichu zachować starych profili mostów. Źródłowy PBF jest potrzebny do ponownego eksportu, ale nie do odtwarzania gotowej paczki.

## Dane i pokrycie

Granica pochodzi z relacji administracyjnej OSM **2768922**, `name=Kraków`, `admin_level=8`, z lokalnego PBF Małopolski. Eksporter odmawia niejednoznacznego wyboru granicy. Plan obejmuje **397 kafelków po 1000 × 1000 m** przecinających granicę; prostokąt lokalny to `[-11000, -11000, 20000, 8000]`. Kafelki mogą wystawać poza granicę, ale kompletność jest liczona względem właściwej geometrii administracyjnej.

Zweryfikowana 21.10.2026 paczka `generations/6551d1a0402474440296`: powierzchnia miasta 325 680 854,06 m², planowane i poprawne pokrycie **100%**, lista braków pusta, `complete=true`. Wartość raportu `1.0000000000000069` to błąd zaokrąglenia arytmetyki geometrycznej. To pokrycie źródłowe miasta, bez deklarowania danych dla całego prostokąta poza nim.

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

## Weryfikacja

Python: **469 testów zaliczonych**, w tym 23 testy miasta; `uv run ruff check src tests` bez uwag. Unity: **104/104 EditMode**, w tym maski NoData, narożniki, LOD, cache i pamięć przejściowa, spójność samplera, odświeżenie przy pauzie, profile mostów i niezgodny origin. Polecenie `export-city --stage check` potwierdziło kompletność opublikowanej paczki. Niezależny przegląd kodu zakończył się bez pozostałych uwag Critical/Important po poprawkach. Próba runtime zachowanych trybów: `BusReplay` — 512 widocznych pojazdów; wycinek `BusReplayTerrain` z tymczasowo wyłączonym `loadCity` — 513 pojazdów, NMT i OSM załadowane, konsola bez błędów. Po próbie przywrócono scenę całego miasta, bez zapisu tymczasowych ustawień.

Pomiar lokalny zapisuje komponent `CityBenchmark`: `Begin(path, label, 30, 5, moveCamera)`. Wynik zawiera medianę/p95/max czasu klatki, liczbę pojazdów, draw calls, trójkąty, pamięć, parametry kamery i sprzęt. `map_load_ms` mierzy wczytanie terenu ogólnego; nie obejmuje późniejszego budowania całej geometrii sieci. Pełne raporty pozostają w ignorowanym `unity/Logs/`.

Pomiary po odblokowaniu Maca i uaktywnieniu Game View: Apple M1 Pro, 16 GB RAM, Metal, Unity Editor 6000.6.6f1, 2560 × 1440, około 429–433 widocznych pojazdów. Każda próba trwała 30 s po 5 s stabilizacji; inicjalizacja terenu ogólnego zajęła 24,26 s i była wyłączona z próby klatek. Wynik nie jest pomiarem samodzielnego buildu. Pełne liczby: [raport JSON](benchmarks/city_krakow_2026-10-21.json).

- Widok ogólny, wysokość kamery 25 km: mediana **62.4 ms**, p95 **73.4 ms**; 0 kafelków szczegółowych, tekstury 49.6 MiB, geometria 121.6 MiB.
- Zbliżenie centrum, wysokość około 407 m: mediana **15.5 ms**, p95 **54.9 ms**; 16 kafelków szczegółowych, tekstury 72.6 MiB, geometria 175.7 MiB.
- Przejazd kamery ±2,5 km: mediana **97.3 ms**, p95 **460.2 ms**; 11 kafelków szczegółowych, tekstury 56.6 MiB, geometria 143.3 MiB.
- Powtórzony przejazd: mediana **67.9 ms**, p95 **420.7 ms**; 13 kafelków szczegółowych, tekstury 57.6 MiB, geometria 147.1 MiB.

**Cel p95 ≤33,3 ms nie został osiągnięty.** Szczególnie odczuwalne są skoki podczas przemieszczania kamery: odczyt plików, projekcja OSM na zszyte trójkąty oraz budowa zależnej geometrii są wykonywane na głównym wątku. Powtórzenie przejazdu poprawia medianę, ale nie usuwa skoków. Widok ogólny ma około 6097 draw calls i 6,9 mln trójkątów; zbliżenie około 390 draw calls i 1,64 mln trójkątów. Następnym krokiem wydajnościowym jest rozdzielenie IO i obliczeń od tworzenia zasobów Unity oraz zmniejszenie liczby wywołań rysowania. Odbioru płynności nie oznaczono jako ukończonego.

Wcześniejsze próby przy zablokowanym Macu miały p95 około 183 ms dla miasta i 120 ms dla zbliżenia; nie są podstawą powyższych wyników. Podczas końcowych prób pojawiło się ostrzeżenie Metal `Ran out of Graphics Ring Buffer space`; nie odnotowano błędu loadera mapy. Ostrzeżenie i długie klatki pozostają częścią otwartego odbioru wydajności.

Obejrzano widok całego miasta oraz zbliżenia centrum, Nowej Huty, zachodu i południa. Sprawdzono również pauzę, przewijanie i zaznaczenie autobusu oraz powrót obu stylów. W rzeczywistym replayu pojazd **516, linia 194**, przy `t=1791955808`, X/Z=`−635,0/−831,9`, korzystał z profilu mostu: Y autobusu i pomostu **4,256 m**, a NMT pod nim **−0,752 m**. Jest to kontrola zgodności wizualizacji z przybliżonym profilem, nie geodezyjna walidacja mostu.

![Widok całego Krakowa](images/city_krakow_overview.png)

![Zbliżenie mapy centrum](images/city_krakow_center.png)

## Powrót do wycinka

Scena `BusReplay` zachowuje tryb podstawowy bez rastrów. Dla poprzedniej paczki 179 wyłącz w komponencie `ReplayApp` opcję `loadCity`, pozostaw `loadTerrain` i `loadOsm` oraz ścieżki `terrain_179/terrain.json` i `osm_179/osm.json`. Instrukcje przygotowania: [NMT i ortofotomapa](UNITY_TERRAIN.md), [OSM](UNITY_OSM.md). Ustawienia można zmienić tymczasowo przed Play; nie trzeba nadpisywać gotowej sceny całego miasta.
