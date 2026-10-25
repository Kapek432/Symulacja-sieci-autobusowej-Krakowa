# Odbiór zintegrowanego demo Unity — #10

Odbiór z 24.10.2026 dotyczy gałęzi `feature/10-city-buildings-check` na bazie `a8023009fceecb626b48961e55498cfcd01e4bdc` (ówczesny `origin/main`). Sześć kryteriów #10 sprawdzono przed PR; po scaleniu wystarczy kontrola integracyjna tych samych scen. [Dane odbioru i zoomu](../benchmarks/issue10_acceptance_2026-10-24.json), [pełny raport statyczny, pamięć i start](../benchmarks/city_building_visibility_2026-10-24.json), [historia optymalizacji](UNITY_DEMO_PERFORMANCE.md).

## Kryteria i dowody

- [x] Integracja: `BusReplayCity` wczytuje 397 kafelków NMT/ortofotomapy/OSM, 91257 budynków i 537 trajektorii GPS. `BusReplayComparison179` łączy 21 kafelków, 10792 budynki, GPS/DES i sześć modeli przystanków: trzy słupki i trzy wiaty. Ich wysokości odpowiadają powierzchni terenu, każdy ma LODGroup. Wyposażenie jest jawnie umowne; GTFS nie potwierdza obecności rzeczywistych wiat.
- [x] Podział i ograniczenie kosztu: istniejący LOD terenu i frustum culling floty uzupełnia opcjonalna polityka ekranowej wielkości kafelków budynków oraz osobny próg cieni z histerezą. Ograniczenie działa na scalonych kafelkach około 250 m, bez rozdzielania domów, płynnego zanikania ani zwalniania ich siatek z pamięci. Stare manifesty zachowują pełne renderowanie.
- [x] Profil blisko/daleko: sześć prób po 30 s i 5 s rozgrzewki, aktywny Game View, bez zrzutów podczas pomiaru. Daleko mediana 33,14→12,55 ms, p95 35,63→13,25 ms i draw calls 19071→3167; blisko mediana 4,52→4,51 ms, p95 5,01→5,01 ms i draw calls 593→589. Ukrycie dalekich brył odpowiada za poprawę. Pełna gotowość mapy i sieci po 21,70 s w otwartym, rozgrzanym edytorze; nie jest to zimny start aplikacji.
- [x] Warunki i budżet: Apple M1 Pro, 16 GiB, Metal, Unity 6000.6.6f1, PC, 2560×1440, vSync 0, targetFrameRate -1. Statyczne zbliżenie ma 32 szczegóły, daleki widok 397 kafelków ogólnych. Liczba pojazdów widocznych, trójkąty, draw calls i pamięć są zapisane osobno dla każdej próby w JSON; 537 oznacza trajektorie nagrania, nie stałą liczbę widocznych autobusów. Przyjmujemy lokalny budżet p95 ≤16,7 ms dla ustalonego bliskiego/dalekiego kadru oraz ≤33,3 ms dla opisanego zoomu. Wyniki spełniają te progi w tej serii; nie jest to gwarancja stałych 60 FPS ani przenośny limit dla innych komputerów.
- [x] Interakcja i czytelność: 14 kontroli sceny miasta obejmuje seek, pauzę, wybór i rozmiar autobusów ×1/×2/×4, ręczne ukrycie oraz powrót budynków i cieni przy zatrzymanym zegarze. W scenie 179 sprawdzono niezależne źródła, czyszczenie zaznaczenia po ukryciu źródła oraz zmianę scenariusza bez zmiany mapy, budynków i zatrzymanej godziny. Obejrzane obrazy OSM/ortofotomapy potwierdzają obecność budynków, autobusu i czytelny polski tekst interfejsu.
- [x] Odtwarzalność: kod, progi, diagnostyki i małe raporty są w repozytorium; dane źródłowe, wygenerowane paczki, cache i nagrania pozostają lokalne. Instrukcje poniżej określają wymagane dane i ścieżki. Kontrola opublikowanej paczki miasta zakończyła się poprawnie, bez brakujących kafelków.

## Właściwy zoom i ograniczenia

`tools/unity/benchmark_city_zoom.csx` mierzy dwa przejścia: 10 s logarytmicznego zbliżania z 24800 do 650 m, 10 s postoju, 10 s oddalania i 10 s postoju, poprzedzone 5 s rozgrzewki. Czysta para `city_zoom_r2_2026-10-24` miała fokus wszystkich 3992/4658 obserwowanych klatek. Mediana/p95/max: pełne budynki **5,13/34,68/80,68 ms**, polityka **5,45/17,70/82,80 ms**. Poprawiło się p95; mediana i najdłuższa klatka nie potwierdzają poprawy. Dziesięciosekundowy postój doszedł do 27 szczegółów, więc nie zastępuje statycznej próby z 32. Pierwszą parę wykluczono z porównania, ponieważ nakładała się na walidację danych na dysku; zachowano ją w JSON.

Panning również nie wykazał poprawy. Pojedyncze przycięcia około 83 ms przy przygotowywaniu szczegółów nadal występują. W pomiarze startu rozdzielczość wynosiła 3456×1826, inaczej niż w próbach FPS. Siatki budynków zajmują około 206 MiB w Unity i pozostają rezydentne po ukryciu; nie deklarujemy obniżenia szczytu pamięci procesu. To pojedyncze pary prób, bez przedziałów niepewności.

Pokrycie administracyjnego Krakowa wynosi 100% z tolerancją numeryczną, 325680854,06 m², bez braków. Lokalny prostokąt `[-11000,-11000,20000,8000]` obejmuje też obszary poza granicą i nie oznacza pełnego pokrycia tego prostokąta. Flota pochodzi z `obs_20261014_0730`, 14.10.2026 07:30–07:59:59, 101286 rekordów i 537 trajektorii. Dane GPS mają własne przerwy i zakres; pełnomiejski DES jest osobnym zadaniem.

## Odtworzenie demonstracji

1. Przy wyłączonym Play przygotuj zależności: `uv sync --group geodata --group visualization`. Wygeneruj `network.json`, replay i jego metadane według [EXPORT_UNITY.md](EXPORT_UNITY.md); zapis obserwacji wymaga lokalnych danych loggera, których Git nie zawiera. Dla sceny 179 przygotuj parę scenariuszy według [UNITY_SCENARIOS.md](UNITY_SCENARIOS.md) i [UNITY_COMPARISON.md](UNITY_COMPARISON.md).
2. Przygotuj mapę według [UNITY_CITY.md](UNITY_CITY.md): `uv run --group geodata export-city --stage plan`, następnie `--stage all --resume` i `--stage check`. Dla istniejącej paczki wystarczy kontrola `--stage check`; zmiana terenu wymaga ponownego eksportu budynków.
3. Przygotuj źródła LoD1 zgodnie z [UNITY_BUILDINGS.md](UNITY_BUILDINGS.md), następnie uruchom `uv run --group geodata python tools/unity/export_city_buildings_probe.py --gml-dir data/geoportal/LoD1_Krakow_2024 --city-manifest unity/Assets/StreamingAssets/data/city_krakow/city.json --out unity/Assets/StreamingAssets/data/buildings_krakow`. Skrypt wykorzystuje istniejące GML/ZIP, odrzuca rozłączne siatki przed dokładnym próbkowaniem i kontroluje próbkę względem oryginalnej ścieżki. Wynik ma sekcję `rendering` z konfiguracji; nie dodawaj paczki do Gita.
4. Otwórz `unity` w Unity 6000.6.6f1, scenę `Assets/Scenes/BusReplayCity.unity`, kliknij Play i poczekaj na mapę oraz sieć. Przybliż do centrum, sprawdź „Budynki”, OSM/ortofotomapę, pauzę, suwak i rozmiar autobusów. Zachowany mały wycinek to `BusReplayTerrain`; porównanie obu źródeł i wariantów przystanków pokazuje `BusReplayComparison179` z osobną paczką `city_179` i budynkami `buildings_city_179` opisanymi w instrukcji budynków.
5. Do powtórzenia pomiarów wykonaj treść plików `.csx` przez Unity MCP `execute_code`, zawsze z nową nazwą katalogu wynikowego: `probe_city_startup.csx` w Edit Mode przed startem, `benchmark_building_visibility.csx` w gotowym Play Mode i osobno `benchmark_city_zoom.csx`. Zachowaj Game na pierwszym planie, wyłącz Profiler i inne operacje dyskowe. Start wymaga istniejącego DisableDomainReload i go nie zmienia. Nie wykonuj zrzutów w mierzonym przedziale; sprawdź `focus_valid`/`valid` i kontekst każdej próby.

## Materiał i weryfikacja

Pomniejszone zrzuty odbioru są w repozytorium (oryginały PNG zachowano lokalnie):

![Zbliżenie miasta z budynkami](../images/issue10_city_near.jpg)

![Daleki widok z ograniczoną zabudową](../images/issue10_city_far.jpg)

![Umowny wariant przystanku z wiatą](../images/issue10_stop_shelter.jpg)

![Umowny wariant przystanku ze słupkiem](../images/issue10_stop_pole.jpg)

Lokalnie, poza Gitem: `unity/Logs/city_buildings_optimized_2026-10-24/near_verified.png`, `far_verified.png`, `city_buildings_policy_motion.mp4` (8 s; zapis pozycji potwierdza ruch 26 pojazdów), `unity/Logs/issue10_acceptance_2026-10-24/comparison179_stops_map.png` i `comparison179_stops_ortho.png`. Obrazy wykonano poza pomiarami. Dowody liczbowe i ich kontekst pozostają w małych raportach JSON w repozytorium.

Końcowe Unity EditMode: **183/183**, zadanie `f7804d8c6a7e4268a6118fab3b02fdab`. Python: **567/567** w końcowej powtórce 111,29 s; wcześniejsza seria tego samego kodu 93,94 s. Ruff bez uwag. Przegląd produkcyjnej zmiany i diagnostyki zoomu nie wykazał istotnych uwag. Niezależna komenda `uv run --no-sync python -m krakbus.viz.city.cli --stage check` zweryfikowała kompletną paczkę miasta 24.10.2026. Po scaleniu powtórzyć krótki Play obu scen jako kontrolę integracji.
