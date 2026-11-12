# Korytarz 179: MSIP, streaming i autobusy

Pierwszy etap rozszerzenia obejmuje całą geometrię linii 179 z lokalnego `m6_city/network.json`, z marginesem 180 m i rozszerzeniem do granic wybranych grup I3S. Osobna scena: `unity/Assets/LocalMsipProbe/MsipCorridor179.unity`. Nie zastępuje głównych scen projektu. Z góry widać rzeczywiste dachy, ulice i otoczenie z modelu MSIP 2023. Fotogrametria zawiera także drzewa, grunt i pojazdy ze zdjęć oraz miejscowe deformacje.

## Uruchomienie i sterowanie

Lokalne dane i scena są przygotowane. Otwórz `Assets/LocalMsipProbe/MsipCorridor179.unity`, uruchom Play i wybierz Game. Scena korzysta z tego samego `ReplayApp`, `HudView`, `ReplayControls`, `SelectionPanel` i `ReplayPresentation` co główna scena miasta. Kliknięcie autobusu pokazuje jego linię, kurs, pojazd, opóźnienie i pochodzenie danych, zaznacza model oraz podświetla całą linię. Przycisk `Autobusy ×1` przełącza wielkość modeli ×1/×2/×4; tempo ×1/×10/×60 zmienia się osobnymi przyciskami. Dostępne są pauza/wznowienie, restart od początku, suwak czasu, ukrywanie/pokazywanie DES, legenda opóźnień, kadry Miasto/Linia 179/Jubilat/Pętla, etykiety i wyszukiwanie przystanków. Kadr Miasto obejmuje dostępne granice korytarza, a nie pełny Kraków.

`F` przywraca Muzeum, `Tab` wybiera i śledzi kolejny widoczny autobus, `Spacja` zatrzymuje/wznawia czas, `R` przywraca moment startowy 07:35:29, a `1/2/3` ustawiają tempo ×1/×10/×60. Kamera: przeciąganie LPM lub `WASD`, kółko i PPM; początkowo 350 m i nachylenie 65°, standardowe granice zoomu kamery miasta. Nowy kadr, przystanek, przesunięcie mapy lub wybór innego autobusu kończy śledzenie. Pisanie w wyszukiwarce blokuje skróty. Przed pierwszym pojawieniem się obszaru trzeba poczekać na doczytanie jego modelu.

Przyciski OSM i brył budynków są w tej scenie nieaktywne: fotogrametria zastępuje te warstwy otoczenia. Pokaz zawiera DES linii 179; nie dodano nowych danych GPS ani scenariuszy. Wspólny mechanizm aplikacji obsługuje je w scenach, które mają odpowiednie paczki.

Replay to istniejący DES z 06.11.2026, linia 179, przedział 07:30-08:00: 1051 oryginalnych wierszy i 15 trajektorii. Nie uruchamiano ponownie symulacji ani nie powielano pojazdów. Modele 12 m są umowną prezentacją floty. Podłoże autobusów i kamery pochodzi z 36 siatek wysokości CPU istniejącego `city_krakow`; tekstury i siatki terenu tego miasta nie są wczytywane. Orientacja autobusów wynika ze stycznej trajektorii ±0,5 s. Autobusy są ukrywane poza doczytanym obszarem. Ich liczba w danym kadrze zależy od oryginalnego replayu.

## Dane i zarządzanie pamięcią

Eksporter sprawdził pięć części usługi MSIP. Korytarz wykorzystuje WSL2, WSL3 i WSL5: 51 grup i 746 paczek zasobów. Gotowe lokalne AssetBundle zajmują 709,4 MiB według sumy długości plików. Nie są równocześnie wczytywane. Wybór LOD używa natywnych przodków I3S: poziom bliższy dwa kroki nad liśćmi, dalszy cztery. Kompletny zbiór potomków każdej grupy zapewnia zgodność pokrycia podczas zmiany poziomu.

`MsipStreamView` wybiera grupy w polu widzenia, najpierw zamawia model dalszy, potem dopuszcza kompletne zestawy bliższe według odległości. Domyślne limity jednej instancji to 256 MiB rezerwacji tekstur, 96 MiB siatek, 256 zasobów i dwa równoległe odczyty. Uszczegółowienie jest dostępne przy wysokości do 600 m i odległości do 350 m. Dalszy poziom pozostaje widoczny do gotowości całego zestawu bliższego. Brak budżetu pozostawia model dalszy. Sam start nowego kadru może wymagać doczytania także tego poziomu.

Paczki LZ4 są weryfikowane przez rozmiar i SHA-256 poza głównym wątkiem, a następnie wczytywane asynchronicznie przez Unity. Rezerwacja obejmuje oczekiwany koszt obiektów siatki i tekstury z narzutem; obiekty po imporcie muszą mieścić się w tej rezerwacji. Anulowany odczyt utrzymuje rezerwację do ukończenia. Spóźniony wynik nie włącza niepotrzebnego kafelka. Zwalnianie używa `AssetBundle.Unload(true)`; właściciel paczki obsługuje także ukończenie odczytu po zniszczeniu widoku. Limity dotyczą zasobów tego loadera, nie całej pamięci procesu Unity, NMT, floty ani przejściowych buforów natywnych.

Manifest zawiera hashe, koszty, granice grup, identyfikator platformy i hash sieci. Builder sprawdza hashe źródeł, wiąże katalog importu z hashem manifestu i kontroluje stemple pochodzenia cache. Przy zmianie danych trzeba zachować starą paczkę i zbudować nową; builder odmawia nadpisania gotowego `msip.json`. Bieżąca paczka została przygotowana dla macOS Editor. Inna platforma wymaga przebudowy i dopasowania identyfikatora docelowego; ten etap nie obejmuje builda Player.

## Odtworzenie

Wymagane są istniejące lokalne dane `m6_city`, `city_krakow` i modele autobusów. Kod runtime oraz testy znajdują się w zwykłych katalogach projektu. Dane MSIP, eksport, importowane assety i wygenerowane sceny pozostają ignorowane przez Git.

```bash
# Najpierw indeks i liczba grup, następnie pobranie/konwersja z cache.
uv run tools/unity/export_msip_corridor.py --out data/msip_179
uv run tools/unity/export_msip_corridor.py --out data/msip_179 --download
uv run tools/unity/prepare_msip_corridor_replay.py
mkdir -p unity/Assets/LocalMsipProbe/Editor
cp tools/unity/MsipPackageBuilder.cs unity/Assets/LocalMsipProbe/Editor/MsipPackageBuilder.cs
cp tools/unity/MsipCorridorDemo.cs unity/Assets/LocalMsipProbe/MsipCorridorDemo.cs
```

Po kompilacji w Edit Mode wykonaj przez Unity MCP `return MsipPackageBuilder.StartBuild();`. Postęp: `data/msip_179/export/build_status.json`. Po stanie `complete` wykonaj treść `tools/unity/setup_msip_corridor.csx`. Skrypt odmawia nadpisania istniejącej sceny i zamknięcia niezapisanych zmian. Dla wcześniej utworzonej sceny po ponownym eksporcie replayu i skopiowaniu helpera wykonaj `tools/unity/update_msip_corridor_controls.csx`; podłącza materiały wspólnej aplikacji do lokalnej sceny. Nie trzeba przebudowywać paczek MSIP, jeśli zmienia się tylko interfejs replayu. Eksporter współdzieli cache `data/msip_mesh_probe/cache`; nowy przebieg ogranicza nowe odpowiedzi do 2 GiB. Nie trzeba ponownie pobierać poprawnych odpowiedzi z cache.

## Sprawdzenie z 12.11.2026

[Raport z metadanymi i wynikami](../benchmarks/msip_corridor_2026-11-12.json). Unity 6000.6.6f1, Apple M1 Pro, Game View 2358×1701, VSync wyłączony. Trzy próby stacjonarne po 6 s oraz przejazd kamery po około 10,48 km w 30 s: zero błędów benchmarku i błędów loadera, maksymalnie dwa odczyty. W przejeździe szczytowe rezerwacje wyniosły 58,24 MiB tekstur i 94,69 MiB geometrii; w jego zakończeniu licznik wynosił 645 wczytań i 616 zwolnień od startu sceny. We wszystkich czterech próbach limity zostały zachowane. Łączny najwyższy zarejestrowany koszt tekstur to 63,81 MiB.

Edytor nie miał fokusu w żadnej próbie (`focus_valid=false`). Zapisane odstępy aktualizacji są diagnostyką pracy w tle; nie potwierdzają płynności renderowania ani docelowego FPS. Odbiór płynności wymaga aktywnego Game View lub osobnego builda i reprezentatywnej floty. Ten pomiar obejmuje 15 trajektorii jednej linii, nie obciążenie całej sieci.

Próby błędów obejmowały brak pliku bliższego LOD i zmianę bajtu paczki przy zachowanym oczekiwanym SHA. Obie zostały wykryte, dalszy model pozostał widoczny, oczekujące odczyty zakończyły się, a limity były zachowane. Po zamknięciu widoku sprawdzono zero załadowanych AssetBundle. Pełne testy EditMode: 243/243, w tym sześć testów polityki LOD i własności paczek. Testy Pythona wyboru frontu: 3/3; Ruff i formatowanie poprawne. Niezależny przegląd kodu po poprawkach nie wskazał dalszych problemów wymagających poprawy.

## Uzupełnienie interfejsu replayu

Po rozszerzeniu sterowania pełne testy EditMode przeszły 244/244. Nowy test integracji uruchamia rzeczywisty `ReplayApp` na przygotowanym podłożu i sprawdza zaznaczenie, skalę modeli, tempo oraz suwak. W Play Mode wykonano `tools/unity/verify_msip_corridor_controls.csx`: jeden zegar/aplikacja, jeden panel sterowania i jedna flota, wybór/podświetlenie, wszystkie skale i prędkości, pauza/wznowienie/restart, przewijanie, DES, raycast autobusu oraz wyszukiwanie i zmiana kadru po śledzeniu. Wyniki: [raport interfejsu](../benchmarks/msip_corridor_controls_2026-11-12.json), lokalnie `unity/Logs/msip_corridor_2026-11-12/controls.json`. Sprawdzono też gotowe podświetlenie linii 179 oraz nierosnący czas podczas pauzy. Pomiary pamięci i odstępów aktualizacji opisane wyżej dotyczą wcześniejszego prostego interfejsu; nie są benchmarkiem rozszerzonego HUD.

## Dalsze rozszerzenie

Streaming korytarza jest gotowy do lokalnego pokazu. Pełny Kraków wymaga indeksu całego miasta, dodatkowego bardzo dalekiego poziomu do szerokiego kadru, kontroli pokrycia/granic oraz pomiaru z docelową flotą. Dwa obecne poziomy nie stanowią odbioru widoku całego miasta. Wspólny fotogrametryczny grunt utrudnia także selektywne nakładanie istniejącej ortofotomapy, budynków i obiektów ulicznych.

Źródła: publiczne części `Mesh2023_84_WSL1` do `Mesh2023_84_WSL5` MSIP Kraków 2023. Pochodzenie, URL i sumy źródeł zapisano w lokalnym `provenance.json`. Obowiązują [ustalenia o jakości, wysokości i warunkach udostępniania](UNITY_MSIP_MESH_PROBE.md). Dane i model pozostają lokalne; nie publikowano ich ani nie uznano publicznego endpointu za zgodę na redystrybucję.
