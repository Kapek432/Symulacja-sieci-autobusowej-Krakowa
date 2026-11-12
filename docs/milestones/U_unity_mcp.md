# Tor U — Unity MCP (równolegle M2 → M6)

**Start:** wraz z M2 (można wcześniej na mocku)  
**Domknięcie produktowe:** M6 (20.12.2026)  
**Narzędzie:** **Unity MCP** — scena, obiekty, smoke-testy i iteracje z agenta; nie „ręcznie wszystko w Editorze bez kontraktu danych”.

## Cel

Odtwarzanie wyników symulacji (i obserwacji) w Unity: replay dnia, potem rzeczywistość ‖ symulacja. Symulacja zostaje w Pythonie.

## Zasada priorytetu

Przy konflikcie z D/M/N: **nie kasujemy Unity**. Model/sieć mają pierwszeństwo przy debugu kalibracji, ale tor U idzie równolegle na eksporcie (najpierw korytarz, potem downsamplowany city). Zakresu nie ucinamy.

## Kontrakt eksportu (zróbcie wcześnie)

Wspólny schemat (Parquet lub JSON Lines), np.:

| Pole | Znaczenie |
|------|-----------|
| `t` / `sim_time_s` | czas od północy lub epoch |
| `vehicle_id` / `trip_id` | identyfikator |
| `lat`, `lon` albo `shape_dist` + `shape_id` | pozycja |
| `delay_s` | opóźnienie (kolor) |
| `source` | `sim` \| `obs` |
| `run_id`, `seed` | reprodukowalność |

- [x] Opisać kontrakt w `docs/` lub `src/viz/EXPORT.md` (1 strona) — [`../EXPORT_UNITY.md`](../unity/EXPORT_UNITY.md) (16.10)
- [x] Exporter w Pythonie (`src/viz/export_unity.py` lub podobny) — `uv run export-unity` (`krakbus.viz.export_unity`), parquet albo JSON Lines
- [x] Jedna próbka pliku w `data/processed/unity_samples/` (mała, do gita OK jeśli bez surowego feedu) — próbki lokalnie (`2026-10-14_pilot_simpy_s0`, `obs_2026-10-14_179`), nie w gicie zgodnie z zasadą repo „bez `data/`”; każdy odtwarza je dwoma komendami z kontraktu
- [x] Wersjonowanie schematu (`schema_version: 1`) — w `<nazwa>.meta.json`

## Backlog Unity MCP

### Faza 1 — scena i smoke (‖ M2)

- [x] Instrukcja konfiguracji Unity MCP dla Codex i Claude Code, diagnostyka HTTP i rozróżnienie Unity CLI/Pipeline — [UNITY_MCP.md](../unity/UNITY_MCP.md) (17.10)
- [x] Projekt Unity w repo (albo podkatalog uzgodniony; duże Library/ w gitignore)
- [x] Przez Unity MCP: pusta scena + obiekt „Bus” + kamera
- [x] Loader pliku eksportu (Editor play mode / runtime)
- [x] Pojazd jedzie po polyline trasy 179 (z shapes lub uproszczonych punktów) — v1 odtwarza GPS; #8 dodaje trajektorie DES po łamanych `network.json` w osobnej scenie pilota (23.10)
- [x] Kolor / materiał zależny od `delay_s`
- [x] Smoke-test: załadowanie sample → 1 autobus się rusza

### Faza 2 — replay dnia (‖ M3–M4)

- [x] Wiele pojazdów naraz — 537 pojazdów, ok. 508 widocznych (replay v1, 16.10)
- [x] Suwak czasu, pauza/wznowienie, powrót na początek oraz prędkości ×1, ×10 i ×60 — issue #2 (18.10); przewijanie odświeża flotę i zaznaczenie także podczas pauzy.
- [x] Etykieta czasu symulacji
- [x] Replay eksportu DES dla pilota 179 — #8, osobna scena `BusReplayDes179`, trajektorie po sieci, postoje i jawne luki, mapa wycinka 179, kontrastowe romby i rozmiar ×1/×2/×4; [odtworzenie i ograniczenia przebiegu](../unity/EXPORT_UNITY.md) (23.10).

### Faza 3 — rzeczywistość ‖ symulacja (‖ M4–M5)

- [x] Dwa źródła (`source=obs` i `source=sim`) zsynchronizowane tym samym zegarem — #9, osobna scena `BusReplayComparison179` na wycinku pełnej trasy 179 z marginesem 300 m, kontrola dat/origin/GTFS i niezależność braków; [instrukcja](../unity/UNITY_COMPARISON.md) (23.10).
- [x] Rozróżnienie źródeł niezależne od opóźnienia: kontrastowe koło GPS i romb DES nad mapą, oba w kolorze opóźnienia, przełączniki, wspólne powiększenie autobusów ×1/×2/×4 i panel z run_id — #9 (23.10).
- [x] Linia 179 do pokazu GPS/DES w oknie 07:30–08:00 z 14.10.2026 — #9; roboczy model i jawne pominięcia kursów (23.10).

### Faza 4 — kontekst miasta (przygotowanie równolegle z replayem)

- [x] Automatyczne pobieranie NMT i ortofotomapy z WCS Geoportalu: kafelki GeoTIFF + metadane, retry, kontrola i cache — [GEOPORTAL.md](../data/GEOPORTAL.md), decyzja 10 (17.10)
- [x] Import NMT jako terenu Unity i ortofotomapy jako tekstury; wspólny układ z autobusami i zgodne wysokości — issue #3, scena `BusReplayTerrain`, wycinek przy 179 i [instrukcja odtworzenia](../unity/UNITY_TERRAIN.md) (20.10)
- [x] NMT, ortofotomapa i OSM dla całego administracyjnego Krakowa — #57: osobna scena `BusReplayCity`, zachowany wycinek `BusReplayTerrain`, 397 kafelków, 100% pokrycia; [odtworzenie i ograniczenia](../unity/UNITY_CITY.md).
- [x] Import budynków Geoportal LoD1 (2024) na wycinku 179 — #4: 703 bryły na NMT, przycisk „Budynki” i klawisz B w `BusReplayTerrain`, [odtworzenie i ograniczenia](../unity/UNITY_BUILDINGS.md) (23.10); całe miasto w #10
- [x] Lokalna próba teksturowanej fotogrametrii MSIP 2023 przy Muzeum Narodowym: osobna scena, 58 kafelków, widok z ulicy i 14 porównań wysokości z NMT. [Wynik i odtworzenie](../unity/UNITY_MSIP_MESH_PROBE.md) (12.11.2026). Nie oznacza integracji z replayem ani odbioru FPS; pomiary utraciły fokus.
- [x] Porównanie źródłowych LOD MSIP na tym samym prostokącie i z tej samej kamery: 202720/13210/2168 trójkątów, tekstury 119,06/8,01/2,67 MiB. Wersja pośrednia zachowuje rozpoznawalność z góry; osobna scena `MsipLodComparison`, bez benchmarku FPS całego miasta. [Raport](../benchmarks/msip_lod_comparison_2026-11-12.json), [instrukcja i ograniczenia](../unity/UNITY_MSIP_MESH_PROBE.md) (12.11.2026).
- [x] Przykładowa scena `MsipBusDemo`: MSIP medium i istniejący replay DES z 06.11.2026, kamera z góry, pauza/suwak/prędkości, trzy autobusy na starcie i kontrola ruchu. [Odtworzenie](../unity/UNITY_MSIP_BUS_DEMO.md). Lokalny pokaz wycinka, bez odbioru FPS całego miasta (12.11.2026).
- [x] Korytarz całej linii 179 z lokalnym streamingiem MSIP: 51 grup, 746 paczek, dwa natywne LOD, budżety tekstur/siatek, asynchroniczny odczyt i istniejący replay DES. Przejazd kamery 10,48 km, próby uszkodzenia/braku pliku oraz zwolnienia zasobów, Unity 243/243 i Python 3/3. [Odtworzenie i ograniczenia](../unity/UNITY_MSIP_CORRIDOR.md), [raport](../benchmarks/msip_corridor_2026-11-12.json) (12.11.2026).
- [x] Wspólny interfejs miasta w scenie MSIP: wybór/panel autobusu, skala ×1/×2/×4, tempo ×1/×10/×60, pauza/restart/oś czasu, DES, kadry, wyszukiwarka/etykiety przystanków i podświetlanie linii. Jeden `ReplayApp`, flota i zegar, przygotowane NMT; EditMode 244/244 oraz kontrola Play Mode. [Raport interfejsu](../benchmarks/msip_corridor_controls_2026-11-12.json). OSM i bryły LoD1 zastępuje MSIP; nowe GPS/scenariusze nie są częścią paczki DES 179 (12.11.2026).
- [x] Cały dostępny MSIP Krakowa: 7322 paczki z hierarchicznym LOD, 539 trajektorii DES/141 linii i wspólny UI; Unity 255/255. Aktywny widok miasta mediana/p95 12,44/15,84 ms, zoom 45 s 5,79/13,43 ms na M1 Pro, bez przekroczeń budżetu. Start 6,06 s z przycięciem 2320,55 ms i odbiór Playera pozostają otwarte. [Instrukcja i ograniczenia](../unity/UNITY_MSIP_CITY.md), [raport](../benchmarks/msip_city_2026-11-12.json) (12.11.2026).
- [x] Poprawki review #62: walidacja ZIP/CRC/XML przed podmianą źródła i NoData względem rzeczywistego obrysu, z regresjami dziedzińca, wklęsłości i zachowania cache przy błędzie.
- [x] Ulice, woda i zieleń z OSM; próbny fragment przy linii 179 — issue #5, styl mapy z przełącznikiem w `BusReplayTerrain`, [instrukcja i ograniczenia](../unity/UNITY_OSM.md) (20.10); rozszerzenie obszaru do całego miasta: #57, [UNITY_CITY.md](../unity/UNITY_CITY.md)
- [x] Regresje OSM po review #52: zachowanie warstw przy NoData i bezpieczne odświeżanie PBF; scalenie main bez utraty wpisów dziennika (20.10).
- [x] Ograniczenie kosztu miasta: wypalone dalekie poziomy OSM, szczegóły po zatrzymaniu kamery, ukrywanie modeli poza kadrem i ograniczenie aktualizacji floty; 111/111 EditMode, [pomiary i ograniczenia](../unity/UNITY_CITY.md) (21.10).
- [x] Performance wizualizacji: LOD terenu, odrzucanie modeli poza kadrem oraz ekranowa widoczność kafelków budynków i cieni; lokalny profil 537 trajektorii i budżet w [odbiorze #10](../unity/UNITY_DEMO_ACCEPTANCE.md). Model Python zachowuje pełną sieć.
- [ ] Opcja: warstwa „cała sieć” jako uproszczone trajektorie + szczegół na korytarzu

#### Modele autobusów i przystanków (decyzja 11)

- [x] Jeden rozpoznawalny model autobusu 3D: koła, szyby i malowanie; prefab podłączony do pozycji i kierunku z replayu
- [x] Zachować zaznaczanie autobusu i panel danych po zamianie bryły na model
- [x] Opóźnienia jako osobny znacznik, bez utraty malowania; przegubowy autobus i sześć modeli przystanków na NMT — [modele i weryfikacja](../unity/UNITY_MODELS.md), issues #6/#7.
- [x] Rozróżnienie źródeł obs/sim niezależne od koloru opóźnienia — issue #9, koło/romb i oznaczenie źródła w panelu (23.10).
- [x] Dwa warianty przystanku: słupek z nazwą oraz słupek + wiata + ławka + fragment peronu
- [x] Rozmieścić przystanki według GTFS i dopasować do terenu; brak danych o wyposażeniu oznaczać jako standardowy wariant umowny
- [x] LOD autobusów i przystanków: szczegółowe modele z bliska, uproszczone modele/znaczniki z daleka; kontrola płynności przy setkach pojazdów
- [x] Próbny fragment linii 179: autobusy GPS/DES, trzy słupki i trzy wiaty na NMT/ortofotomapie/OSM z 10792 budynkami; wysokości, LOD i przełączniki sprawdzone 24.10, [odbiór](../unity/UNITY_DEMO_ACCEPTANCE.md).
- [ ] Po sprawdzeniu podstawy: kolejne typy autobusów i dokładniejsze modele wybranych przystanków. #43: dokładniejsza rekonstrukcja przystanków pozostaje otwarta.
- [x] #43, etap 1: standardowy autobus około 12 m obok przegubowego; jawny wybór prefabu dla obs/sim i po zmianie scenariusza, collider dopasowany do długości. [Modele, instrukcja i wyniki kontroli](../unity/UNITY_MODEL_VARIANTS.md) (04.11.2026).
- [x] #43, mieszana flota: jawne przypisania vehicle_id do prefabów z fallbackiem, walidacja listy, opis modelu umownego w panelu i scena `BusReplayMixedFleetDemo` na próbce repozytorium; 213/213 EditMode (04.11.2026).
- [x] #43, źródła przystanków: [audyt sześciu punktów ZTP/OSM i dostępu do zdjęć](../unity/STOP_REFERENCE_AUDIT_2026-11-04.md), publiczny interfejs wyposażenia i odtwarzalna sonda. Nie oznacza ukończenia rekonstrukcji przystanków (04.11.2026).
- [x] #43, wyposażenie ZTP: 8 wiat, 10 koszy, 18 gablot i 0 ławek poza wiatami dla sześciu punktów; jawne powiązania, źródło/data/hash, modułowe prefaby, LOD i wysokości każdej części. Geometria i rozstaw umowne; 232/232 EditMode. [Instrukcja](../unity/UNITY_STOP_EQUIPMENT.md) (04.11.2026).
- [x] #43, orientacja sześciu punktów: długa oś wiat równoległa do lokalnej łamanej GTFS, otwarta strona ku przebiegowi autobusu; jawne referencje odcinków i hash sieci. Nadal przybliżenie, bez pomiaru krawędzi peronu (04.11.2026).

Kolejność: przygotowanie danych miasta → próbny teren i budynki → integracja jednego autobusu i dwóch wariantów przystanku → kontrola wyglądu z bliska/z daleka i wydajności → rozszerzenie obszaru. Modele i dane miasta można przygotowywać równolegle ze sterowaniem czasem i integracją DES.

### Faza 5 — interakcja (tylko jeśli Fazy 1–3 Done i raport nie płonie)

- [x] Proste przełączanie scenariusza / run_id z wyeksportowanych plików — #44, `Bazowy` / `Zakłócenie +120 s` w obu scenach 179; lista rozwijana, opis wariantu i jawne `Wczytaj`; wymiana DES bez restartu, zachowanie GPS/kamery/godziny/pauzy, kontrola SHA i zgodności pary. Odtworzenie: [UNITY_SCENARIOS.md](../unity/UNITY_SCENARIOS.md) (23.10.2026).
- [ ] Nie budować pełnego UI „co by było gdyby” w Unity, jeśli pydeck + wykresy wystarczą do ocen

## Definition of Done (tor U na poziomie M6)

- Live demo: replay dnia z kolorami opóźnienia przez Unity, sterowane danymi z Pythona.
- Rzeczywistość ‖ symulacja działa na uzgodnionym fragmencie sieci.
- Uzgodniony fragment miasta ma rozpoznawalne autobusy 3D i przystanki (wariant słupka oraz wariant z wiatą); oznaczenia opóźnień i obs/sim pozostają czytelne na tle terenu i budynków.
- Zespół umie odtworzyć demo z README (ścieżka pliku + Play).

## Pułapki

- Nie trzymać logiki modelu w C# — tylko wizualizacja.
- Nie czekać z kontraktem eksportu na „idealną kalibrację”.
- Duże assety / Library Unity: gitignore; w repo tylko projekt + skrypty + małe sample.

## Lokalne porządki danych (23.10.2026)

- [x] Usunięto nieużywaną generację miasta i stare pochodne replaye; aktywne paczki miasta (397/21 kafelków), źródłowe zdarzenia oraz para scenariuszy zachowane. Zdeduplikowano 6353 kopie przez APFS copy-on-write, bez zmiany treści; cache i logi Unity pozostały nietknięte. Audyt: [storage_cleanup_2026-10-23.json](../benchmarks/storage_cleanup_2026-10-23.json).

## Polskie znaki interfejsu (23.10.2026)

- [x] Stały atlas domyślnego fontu TMP zawiera pełny polski alfabet i symbole kontrolek; test sprawdza także niepuste piksele glifów. EditMode: 149/149, kontrola wizualna panelu porównania 179.

## Rozmiar autobusów w pełnym mieście (24.10.2026)

- [x] BusReplayCity otrzymał przycisk „Autobusy ×1/×2/×4” w osobnym wierszu; zachowano kontrolki DES/porównania. Regresja skali, pozycji i zatrzymanego czasu, 177/177 EditMode oraz kontrola Play Mode z flotą 537 pojazdów.

## Budynki w pokazie DES/GPS na city_179 (23.10.2026)

- [x] Osobny eksport LoD1 z istniejących 90 arkuszy na obecne 21 kafelków mapy; zgodność SHA i odniesienia wysokości, podstawa uwzględniająca wszystkie LOD oraz granice kafelków.
- [x] Budynki w obu scenach DES/porównania, niezależny przełącznik B i zachowanie warstwy przy zmianie scenariusza; kontrola Play Mode oraz 560 testów Python / 158 EditMode.

## Wydajność pokazu — pomiar bazowy #10 (23.10.2026)

- [x] Próba LoD1 całego miasta (24.10): 91257 budynków w 3976 siatkach, poprawne SHA i bufory, kontrola Play i ruchu. Szeroki kadr 14,59→35,98 ms mediany po włączeniu warstwy; zbliżenie 4,85→4,94 ms. Dane przygotowano lokalnie, bez zmiany domyślnej konfiguracji sceny; [opis i ograniczenia](../unity/UNITY_BUILDINGS.md), [raport](../benchmarks/city_krakow_buildings_probe_2026-10-24.json). Ograniczenie kosztu dalekiej zabudowy i pełny czas startu pozostają otwarte.

- [x] Pierwsza seria 10 prób na aktywnym Game View: 179 blisko/daleko z budynkami i bez oraz nagranie 537 pojazdów w pełnym mieście; [warunki, wyniki i odtworzenie](../unity/UNITY_DEMO_PERFORMANCE.md).
- [x] Wyizolowano koszt geometrii sieci i ograniczono blokowanie przez przygotowanie w tle oraz etapowy upload. Aktualny profil i budżet zapisano w [odbiorze](../unity/UNITY_DEMO_ACCEPTANCE.md); pozostają pojedyncze klatki około 83 ms, bez deklaracji usunięcia wszystkich przycięć.
- [x] Pełny czas startu BusReplayCity, porównanie renderowania budynków po optymalizacji, zrzuty blisko/daleko i nagranie ruchu: 21,70 s do mapy z gotową siecią, 6 prób z pełnym fokusem; [raport i ograniczenia](../unity/UNITY_DEMO_PERFORMANCE.md) (24.10).
- [x] Pełny odbiór #10 przed PR na bazie aktualnego main a8023009: integracja 179, UI, pokrycie i właściwy zoom z kontrolą fokusu; [sześć kryteriów i odtworzenie](../unity/UNITY_DEMO_ACCEPTANCE.md). Po merge krótki smoke integracyjny.

- [x] Diagnoza kosztu warstw i poprawka pustych slotów materiałów autobusów/przystanków: daleki kadr 537 pojazdów 15,24 ms mediana / 19,92 ms p95 zamiast 50,73 / 67,94 ms; 161/161 EditMode, [raport](../unity/UNITY_DEMO_PERFORMANCE.md). Przycięcia ładowania szczegółów pozostają otwarte.

- [x] Przygotowanie szczegółów w tle, etapowy upload i wspólna podmiana krawędzi: 166/166 EditMode; w dwóch seriach max zbliżenia 83,92/93,96 ms zamiast 1788,15 ms przy zachowaniu 32 szczegółów. Pełna powtórka przejścia bez sekundowej blokady, [raport](../unity/UNITY_DEMO_PERFORMANCE.md). Pozostają klatki około 90 ms oraz brak stałych 60 FPS.

- [x] Przygotowanie geometrii sieci poza głównym wątkiem, podmiana według rewizji terenu i zwalnianie ukrytych siatek; 169/169 EditMode. Pomiar etapów potwierdza usunięcie synchronicznego liczenia fragmentu (~34–36 ms), lecz cztery próby nie potwierdzają poprawy maksimum całego przejścia; [raport z ograniczeniami](../unity/UNITY_DEMO_PERFORMANCE.md). Przycięcia i #10 nadal otwarte.

- [x] Usunięto alokacje opcjonalnego Renderer w aktualizacji autobusów w edytorze: izolowana regresja 598016→0 bajtów / 1000 wywołań, 171/171 EditMode. Dwie serie: p95 zbliżenia 7,89/7,86 ms i oddalenia 16,12/17,01 ms; [raport i ograniczenia](../unity/UNITY_DEMO_PERFORMANCE.md). Klatka 118,42 ms i pozostałe wymagania #10 pozostają otwarte (24.10).

- [x] Usunięto tworzenie tekstowych kluczy podczas próbkowania wysokości i mostów: 175/175 EditMode, brak wzrostu sterty w regresjach, próbka aktualizacji floty 128 bajtów / 1 zdarzenie. Ważna para: p95 blisko 6,38 ms, daleko 16,39 ms; brak deklaracji poprawy dalekiego kadru. Pozostają około 99 ms pojedynczej klatki oraz dalsze wymagania #10; [raport](../unity/UNITY_DEMO_PERFORMANCE.md) (24.10).

- [x] Końcowy przegląd i poprawka zwalniania nigdy nieaktywnych kafelków: jawne idempotentne zwalnianie obu tekstur, siatek i materiałów; regresje odtworzone przed poprawką, 176/176 EditMode, 560/560 pytest i Ruff bez uwag. Opis PR rozdziela historyczne pomiary FPS od końcowej weryfikacji; #10 pozostaje otwarte (24.10).

- [x] Polityka widoczności i cieni całego miasta, histereza oraz zachowanie ręcznego przełącznika; nowa paczka domyślnie w BusReplayCity, starsze paczki zgodne. 183/183 EditMode, 567/567 pytest, Ruff i świeży przegląd bez uwag. Szeroki kadr mediana 33,14→12,55 ms przez ukrycie dalekich siatek; zbliżenie bez istotnej zmiany. Panning bez potwierdzonej poprawy, pamięć siatek nadal zajęta; [raport](../benchmarks/city_building_visibility_2026-10-24.json) (24.10).

- [x] Kadry z danych sceny (miasto/linia/Jubilat/pętla), etykieta i ramka klikniętego autobusu oraz podświetlenie całej jego linii; 190/190 EditMode i sześć ważnych prób A/B w 179 oraz BusReplayCity. Mały koszt stałego kadru, bez deklaracji gwarantowanego FPS lub braku przycięć ładowania; [instrukcja i wyniki](../unity/UNITY_PRESENTATION.md) (28.10).

- [x] Panel wybranego autobusu i podświetlenie linii pozostają po wyjeździe poza kadr; culling modelu nie usuwa zaznaczenia. Koniec danych i wyłączenie warstwy nadal je usuwają; 194/194 EditMode (29.10).

## S6 - pokaz hipotetycznej nowej linii

- [x] [#84](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/84): wariant nowej linii w istniejącym replayu, odtworzenie zgodnej replikacji, geometria według audytu #82, sprawdzone pokrycie miasta, oznaczenie „linia hipotetyczna”, sterowanie czasem i instrukcja. Powiązanie z wynikami podróży #83; nie zastępuje zadania city-wide #41. [Zakres](../experiments/S6_ROZWINIECIA.md).

[Instrukcja, weryfikacja i zrzuty sceny S6](../unity/UNITY_S6.md).
