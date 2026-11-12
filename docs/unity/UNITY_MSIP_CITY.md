# MSIP całego Krakowa z pełną flotą DES

Rozszerzenie obejmuje cały dostępny model pięciu części MSIP Kraków 2023. Osobna lokalna scena: `Assets/LocalMsipProbe/MsipCity.unity`; dotychczasowe sceny miasta i korytarza 179 pozostają osobne. W szerokim kadrze widoczne są modele bazowe, a zbliżenie uruchamia ograniczone budżetem doczytywanie potomków. Pokrycie MSIP nie jest równoznaczne z pełnym zasięgiem podmiejskich tras sieci.

## Dane i obsługa

Replay pochodzi z istniejącego `m6_city/city-m6-replay.jsonl`, run `2026-11-06_city_scheduled_start_v2_s0`. Wybrano wszystkie linie w przedziale 07:30-08:00: 43418 oryginalnych wierszy, 539 trajektorii i 141 linii. Nie zmieniano czasów, pozycji ani kalibracji. Eksport zachowuje źródłowe metadane, SHA-256 i pełną sieć. Liczba trajektorii w oknie nie oznacza jednoczesnej liczby autobusów w każdym kadrze; pojazdy bez dostępnego podłoża lub poza doczytanym MSIP są ukrywane.

Scena wykorzystuje wspólny `ReplayApp`, `SelectionPanel`, `ReplayControls`, `ReplayPresentation`, wyszukiwarkę przystanków i etykiety. Kliknij autobus, aby wyświetlić dane i podświetlić linię. Przycisk wielkości autobusów przełącza ×1/×2/×4; osobne przyciski wybierają tempo ×1/×10/×60. Działają pauza, restart, oś czasu, widoczność DES i kadry. Mapa: przeciąganie LPM/`WASD`, kółko, PPM. `F` przywraca Muzeum, `Tab` wybiera i śledzi widoczny autobus, `Spacja` zatrzymuje czas, `R` wraca do 07:35:29, `1/2/3` wybierają tempo. Kadry, wyszukiwanie, przesunięcie mapy lub nowy wybór kończą śledzenie. Warstwy OSM i bryły LoD1 zastępuje MSIP.

Modele autobusów mają umowną długość 12 m. Podłoże pochodzi z istniejącego NMT CPU `city_krakow`, bez importowania jego tekstur i siatek terenu. Istniejące profile mostów są przekazywane do floty, siatki sieci i podświetlenia wybranej linii z kontrolą SHA oraz początku wysokości. Orientacja autobusów wynika ze stycznej trajektorii ±0,5 s. Model MSIP zawiera również grunt, drzewa i pojazdy ze zdjęć; miejscowe deformacje i odmienna data zdjęć pozostają cechą źródła.

## Hierarchia i pamięć

Wybrany indeks zawiera 7322 zasoby, pięć korzeni i 6573 końcowe węzły. Eksport kończy rozwijanie węzła, gdy promień poziomej obwiedni wynosi do 600 m; gotowy poziom źródła może być znacznie mniejszy. To ograniczony front natywnych LOD, a nie najwyższa rozdzielczość źródła. Wersja próbna z promieniem 220 m zawierała około 39 tysięcy zasobów. Pominięcie łańcuchów jednego potomka zachowuje pokrycie przy mniejszej liczbie poziomów pośrednich. Puste węzły I3S nie tworzą paczek.

Manifest `schema_version=1` ma opcjonalne `nodes` (`key`, `children`, `rect`, `refine_height`) i `roots`. Loader nadal obsługuje stare płaskie grupy korytarza. Korzenie pozostają obowiązkową bazą, a zestawy rodzeństwa są dopuszczane w kolejności odległości do kamery. Przy równej odległości mniejszy obszar ma pierwszeństwo, aby rozległa część miasta nie blokowała lokalnego detalu. Rodzic znika dopiero, gdy wszystkie dzieci są gotowe; zasoby przodków pozostają rezerwą. Uszkodzone dziecko lub brak miejsca pozostawia rodzica. Bardzo duże zestawy rodzeństwa mogą pozostać na dalszym poziomie przy danym budżecie.

Scena miasta ma limity 256 MiB rezerwacji tekstur, 192 MiB geometrii, 256 zasobów i dwa odczyty. Korytarz i domyślne ustawienia komponentu zachowują 96 MiB geometrii. Przy 96 MiB lokalny zestaw dzieci Muzeum nie mieścił się razem z przodkami; 192 MiB pozwala pokazać rozpoznawalne budynki. Pięć bazowych modeli rezerwuje 3,10 MiB tekstur i 37,44 MiB geometrii. Zasoby kończące anulowany odczyt nadal zajmują rezerwację. Limity nie opisują całej pamięci procesu, floty, NMT ani chwilowych buforów Unity. Sprawdzanie pokrycia dla każdego autobusu rozpoczyna się od pięciu korzeni, a awaryjnie sprawdza wyłącznie ograniczony cache, bez skanowania całego indeksu.

## Przygotowanie lokalne

```bash
# Indeks bez geometrii, następnie eksport z kontrolą cache i SHA.
uv run tools/unity/export_msip_city.py
uv run tools/unity/export_msip_city.py --download
uv run tools/unity/prepare_msip_city_replay.py
mkdir -p unity/Assets/LocalMsipProbe/Editor
cp tools/unity/MsipPackageBuilder.cs unity/Assets/LocalMsipProbe/Editor/MsipPackageBuilder.cs
cp tools/unity/MsipCorridorDemo.cs unity/Assets/LocalMsipProbe/MsipCorridorDemo.cs
```

Eksporter zapisuje `data/msip_city/export_status.json`. Przy kontrolowanym punkcie wznowienia przed limitem nowych odpowiedzi 2 GiB ponów tę samą komendę; poprawne wyeksportowane pliki są weryfikowane i używane ponownie. Stan `complete` oznacza gotowy `export/manifest.json`. Wspólny cache odpowiedzi: `data/msip_mesh_probe/cache`.

Po kompilacji w wolnym Edit Mode wykonaj przez Unity MCP `return MsipPackageBuilder.StartBuild("msip_city");`. Postęp: `data/msip_city/export/build_status.json`. Builder tworzy lokalne AssetBundle LZ4, zapisuje koszty, platformę i hashe, sprawdza pochodzenie cache i zwalnia obiekty importera między plikami. Odmawia nadpisania gotowego `msip.json`. Po stanie `complete` wykonaj treść `tools/unity/setup_msip_city.csx`; skrypt odmawia zamknięcia niezapisanej sceny i nadpisania istniejącej sceny miasta.

Zweryfikowano rozmiary i SHA wszystkich 7322 paczek (5088796023 bajty, około 4,74 GiB). Po imporcie usunięto odtwarzalne pliki `.bin`/`.jpg` eksportu i roboczy katalog Unity `StreamAssets_msip_city_66d22a29ca68`; zachowano manifest, metadane i 21966 poprawnych odpowiedzi cache. Aby odbudować pliki robocze, ponów eksporter `--download`; źródła są dostępne lokalnie w cache. Gotowych paczek nie trzeba budować ponownie.

Paczki, tekstury, scena, replay i zrzuty pozostają lokalne i ignorowane. Nie publikowano modelu. Zasady źródła i ograniczenia wysokości: [próba MSIP](UNITY_MSIP_MESH_PROBE.md). Gotowe AssetBundle są przeznaczone dla bieżącego macOS Editor; odbiór builda Player jest osobnym zadaniem.

## Kontrole

Unity EditMode 255/255, Python 4/4 i Ruff poprawne. Dodatkowe testy obejmują hierarchię, pierwszeństwo lokalnego obszaru przy nakładających się granicach oraz profile mostów w przygotowanym podłożu. Indeks jest kompletnym lasem bez duplikatów zasobów, brakujących potomków i dodatkowych korzeni. Kontrola interfejsu w Play Mode przeszła wszystkie 22 warunki: wybór/podświetlenie i trafienie raycastem w autobus, skale, prędkości, pauza, restart, oś czasu, DES, kadry, wyszukiwanie i zakończenie śledzenia. Sonda wywołuje zdarzenia przycisków Unity; nie symuluje wszystkich gestów systemowym kursorem.

Próby brakującej paczki i złego SHA zachowały widocznego rodzica oraz limity rezerwacji. Po każdym z trzech demontaży liczba załadowanych AssetBundle wyniosła zero; po przywróceniu prawidłowego manifestu brak błędów loadera. [Raport z wynikami](../benchmarks/msip_city_2026-11-12.json).

Pomiar w aktywnym Game View: Apple M1 Pro, 16 GiB RAM, Unity 6000.6.6f1/macOS Editor, raportowane 2358×1701, VSync wyłączony, bez limitu FPS, tempo ×10, autobusy ×2 i wspólny UI. Każda zaakceptowana próbka miała aktywne `Application.isFocused` i edytor. Pierwsze przebiegi bez fokusu odrzucono. Trzy kadry po 8 s oraz przejazd/zoom 45 s; jedna zaakceptowana próba na kadr, cache jest rozgrzany.

- Całe miasto: mediana 12,44 ms, p95 15,84 ms, maksimum 33,40 ms; 465 aktywnych trajektorii w szerokim kadrze, pięć modeli bazowych.
- Muzeum: mediana 5,07 ms, p95 6,35 ms, maksimum 23,16 ms; 21 aktywnych zasobów, 12 autobusów w obszarze kadru.
- Nowa Huta: mediana 4,81 ms, p95 7,88 ms, maksimum 22,49 ms; do 146 aktywnych zasobów i dwóch odczytów.
- Przesuwanie/zoom: mediana 5,79 ms, p95 13,43 ms, maksimum 28,35 ms; rezerwacja do 191,97 MiB geometrii i 40,94 MiB tekstur, bez błędów lub przekroczeń limitów. W Nowej Hucie tekstury dochodziły do 76,76 MiB.

Wyniki wskazują zapas na 60 FPS na tej maszynie po starcie, ale nie gwarantują minimum 60 FPS ani zachowania na innych komputerach. Start przygotowanego NMT, sieci i replayu trwał 6,06 s, z maksymalną klatką startową 2320,55 ms. Ten synchroniczny etap nadal wymaga optymalizacji przed odbiorem startu aplikacji. W konsoli edytora zaobserwowano ostrzeżenie `Ran out of Graphics Ring Buffer space`; nie przypisano go do konkretnej klatki pomiarowej. Test nie zastępuje profilowania Playera ani pomiaru całej pamięci procesu.

Pomiar wykonuje `tools/unity/benchmark_msip_city.csx`. Po uruchomieniu aktywuj kliknięciem Game View i nie wykonuj zapytań ani zrzutów podczas pomiaru. Skrypt czeka na fokus przed rozgrzewką; utrata fokusu podczas pomiaru unieważnia fazę. Kontrole UI: `tools/unity/verify_msip_corridor_controls.csx`; próby awarii: `tools/unity/verify_msip_city_faults.csx`. Lokalne wyniki i obrazy: `unity/Logs/msip_city_2026-11-12/` oraz `unity/Captures/msip_city_2026-11-12/`.
