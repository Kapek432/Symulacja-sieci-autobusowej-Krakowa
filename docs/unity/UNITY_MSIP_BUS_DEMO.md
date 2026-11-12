# Przykładowa scena MSIP z autobusami

Scena lokalna: `unity/Assets/LocalMsipProbe/MsipBusDemo.unity`. Łączy pośredni wariant MSIP przy Muzeum Narodowym (13210 trójkątów, sześć siatek, około 8,01 MiB obiektów tekstur) z wycinkiem istniejącego replayu DES z 06.11.2026. Kamera jest przeznaczona do oglądania z góry: wysokość początkowa 210 m w układzie lokalnym, pitch 65°, FOV 50°. Scena nie wczytuje pozostałych poziomów MSIP ani całej mapy miasta. [Porównanie poziomów i warunki źródła](UNITY_MSIP_MESH_PROBE.md).

## Sterowanie

Uruchom Play i wybierz kartę Game. `Spacja` włącza pauzę/wznawianie, `1/2/3` wybierają prędkość ×1/×5/×10, `R` wraca do wybranego momentu startowego, a `F` przywraca kadr z góry. `WASD`, kółko i PPM przesuwają, przybliżają i obracają widok przy zachowanym nachyleniu z góry. Te same operacje czasu są dostępne w panelu z suwakiem. Wysokość kamery jest ograniczona do 80-350 m; nie dodano widoku z ulicy.

## Dane i sposób prezentacji

Źródło: `unity/Assets/StreamingAssets/data/m6_city/city-m6-replay.jsonl`, run `2026-11-06_city_scheduled_start_v2_s0`, `source=sim`. SHA-256: `c5b380434d5dc06be18812e3d643f0c3562d0ed1d1daab925ef676b3d24231a7`. To prezentacja istniejących wyników modelu, bez ponownej kalibracji lub uruchamiania symulacji.

Z przedziału 07:30-08:00 wybrano chwilę z największą liczbą autobusów w środkowej części próbki, przy próbkowaniu co sekundę. Początek pokazuje 07:35:29 czasu lokalnego: trzy autobusy linii 179, 301 i 307. Replay obejmuje 07:34:14-07:38:14, 51 trajektorii i 588 wierszy; większość pojazdów przez część okna znajduje się poza próbką i jest wtedy ukryta. Nie powielano pojazdów ani nie przesuwano czasów w celu zagęszczenia ruchu. Eksport zachowuje oryginalne wiersze oraz punkt przed i po oknie do interpolacji. Sumy kontrolne i granice znajdują się lokalnie w `Assets/StreamingAssets/data/msip_bus_demo_des/demo.json`.

Wstępna próba z GPS 14.10 wykazała odchylenia sześciu sprawdzonych pozycji od najbliższych łamanych GTFS od około 6 do 19 m. Docelowa scena używa replayu DES po geometrii projektu. Wcześniejsze zrzuty `msip_buses_overhead.png` i `msip_des_buses_overhead.png` dokumentują etap przygotowania; końcowy zrzut to `unity/Captures/msip_bus_demo_2026-11-12/msip_bus_demo_final.png`.

Wykorzystano istniejące `BusFleet`, `BusView`, `PlaybackClock`, `CameraRig` i prefab `KrakowStandardBus`. Wszystkie modele są wariantem umownym 12 m, bez ustalania rzeczywistego typu pojazdu na podstawie identyfikatora. Skala modeli wynosi 1. Wysokość jest próbkowana wyłącznie z colliderów sześciu siatek MSIP, bez trafiania w collidery autobusów. Pozycje x/z i czasy nie są korygowane. Orientacja widoku wynika ze stycznej trajektorii w oknie ±0,5 s, aby interpolacja zapisanych kątów nie obracała modelu bokiem do kierunku ruchu. Przy postoju zachowywany jest ostatni wyznaczony kierunek, a przy braku takiego kierunku używany jest kąt ze źródła. To zmiana prezentacji w lokalnym helperze, bez zmian produkcyjnego replayu.

## Odtworzenie

Wymaga przygotowanej [sceny porównania MSIP](UNITY_MSIP_MESH_PROBE.md), istniejącego replayu miasta i lokalnego projektu Unity.

```bash
uv run tools/unity/prepare_msip_bus_demo.py --source unity/Assets/StreamingAssets/data/m6_city/city-m6-replay.jsonl --out unity/Assets/StreamingAssets/data/msip_bus_demo_des
cp tools/unity/MsipBusDemo.cs unity/Assets/LocalMsipProbe/MsipBusDemo.cs
```

Po zakończeniu kompilacji wykonaj przez Unity MCP w Edit Mode treść `tools/unity/setup_msip_bus_demo.csx`. Skrypt kopiuje scenę porównania do osobnego pliku, usuwa z kopii poziomy high/low, dodaje collidery podłoża, kamerę z góry i kontroler replayu. Odmawia nadpisania istniejącej sceny oraz zamknięcia niezapisanych zmian. Dane i wygenerowana scena pozostają ignorowane przez Git; nie publikowano modelu MSIP.

## Weryfikacja i zakres

Sprawdzono w Play Mode inicjalizację bez błędów konsoli, zgodność hashy eksportu, trzy autobusy w wybranej chwili i ruch po przewinięciu o 5 s: 22,05 m dla 179, 11,45 m dla 301 i 9,68 m dla 307. Zapis lokalny: `unity/Logs/msip_bus_demo_2026-11-12/smoke.json`. Zweryfikowano również pauzę/wznowienie i przyrost czasu z działającymi klatkami. [Metadane próby](../benchmarks/msip_bus_demo_2026-11-12.json).

To scena wyglądu i ruchu na małym obszarze, bez streamingu i benchmarku FPS całego Krakowa. Próbkowanie z fotogrametrii nie stanowi pomiaru wysokości jezdni: siatka zawiera też drzewa, pojazdy ze zdjęć i deformacje. Ograniczenia jakości oraz warunki dalszego udostępniania MSIP opisano w instrukcji źródłowej.
