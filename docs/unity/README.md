# Unity - sceny i sterowanie

Dodaj istniejący katalog projektu `unity/` w Unity Hub. Użyj wersji zapisanej w [ProjectVersion.txt](../../unity/ProjectSettings/ProjectVersion.txt). Po imporcie otwórz scenę w `Assets/Scenes/` i kliknij **Play**. `BusReplay` i `BusReplayMixedFleetDemo` korzystają z próbki GPS zapisanej w repozytorium i działają bez pobierania danych.

## Sceny do pokazu

Katalogi danych poniżej są względne wobec `unity/Assets/StreamingAssets/data/`. Ustawienia scen wskazują właściwe pliki. Edytor pokaże komunikat o brakującym pakiecie.

| Sceny | Co pokazują | Dane i mapa |
| --- | --- | --- |
| `BusReplay`, `BusReplayMixedFleetDemo` | GPS i przykładowa mieszana flota | Próbka w repozytorium |
| `BusReplayTerrain` | GPS i teren na wycinku przy linii 179 | Próbka GPS, `terrain_179`, opcjonalne warstwy OSM i budynki |
| `BusReplayCity`, `BusReplayDesCity`, `BusReplayComparisonCity` | GPS, DES lub oba źródła na wspólnym zegarze | `final_v1`, `city_krakow` |
| `BusReplayDes179`, `BusReplayComparison179`, `BusReplayComparison179Calibrated` | DES 179 i dwa wejścia do tego samego porównania GPS/DES | `final_v1`, `city_179` |
| `BusReplayCityIncident` | Kontrola i +5 min jazdy na odcinku Muzeum Narodowe -> Jubilat | `final_v1`, `city_krakow` |
| `BusReplayReserveBus` | Przebieg bez rezerwy i dwie reguły jej wysłania | `final_v1_reserve`, `city_krakow` |
| `BusReplayNowaLinia` | Trasa AGH - Arena, odjazdy co 15 lub 20 min | `final_v1_arena`, `city_krakow` |
| `BusReplayLibertow` | Trasa przez Libertów, dwa zestawy parametrów | `libertow`, `terrain_libertow` |

Fotogrametrię MSIP otwiera się w scenie przygotowanej lokalnie. Jej instrukcja oraz sposób tworzenia terenu, ortofotomapy i budynków są w [opisie map](mapy.md).

## Sterowanie

- Lewy przycisk myszy lub WASD przesuwa mapę, prawy przycisk obraca kamerę, a kółko przybliża.
- Pauza, suwak, restart oraz przyciski ×1, ×10 i ×60 sterują wspólnym zegarem. Przełączniki źródeł pokazują lub ukrywają pozycje GPS (koła) i DES (romby) w porównaniach.
- Wpisz nazwę przystanku lub jego identyfikator w wyszukiwarce. Zatwierdzenie wyniku przenosi kamerę do słupka. Przyciski kadrów ustawiają widok miasta albo rozpoznawalnych punktów wybranej sceny.
- Kliknięcie autobusu pokazuje linię, źródło pozycji i opóźnienie. Podświetlenie przedstawia przebieg linii z dostępnego grafu. W scenach z kilkoma wariantami wybierz scenariusz i użyj przycisku **Zmień**.
- Przełącznik **Mapa OSM** przełącza stylizowaną mapę i ortofotomapę tam, gdzie przygotowano obie warstwy. **Budynki** włącza lub wyłącza dostępne bryły LoD1.

## Pakiety końcowe

Sceny końcowe miasta i 179 korzystają z doby **9 listopada 2026 r.** i ziarna **60101**. Jest to jedna realizacja, podczas gdy ocena dokładności używa średniej prognozy z 30 powtórzeń. Eksport 179 zachowuje czasy tego samego przebiegu całej sieci. W pokazie rezerwy wymodelowano dodatkowy odjazd z pętli, a dalsza jazda pojazdu jest wizualizacją planu kursu wzorcowego. Niebieskie fragmenty proponowanej linii do Areny oznaczają miejsca wymagające kontroli geometrii lub przejazdu.

Jeśli masz gotowe paczki, skopiuj je do wskazanych katalogów i otwórz scenę. Odtworzenie wymaga zamrożonych artefaktów w `data/processed/final-v1/`, lokalnej geometrii audytu Areny i [pakietów map](mapy.md). Eksportery zapisują nowe lokalne katalogi i sprawdzają kompletność przed publikacją. Przy odtwarzaniu istniejącej wersji zachowaj jej manifest i dane obok JSONL.

~~~bash
uv run python tools/unity/export_final_demo.py --publish
uv run python tools/unity/export_final_arena.py --publish
uv run python tools/unity/export_final_reserve.py --publish
uv run python tools/unity/finalize_demo_packages.py
~~~

Libertów wymaga zapisanych przebiegów z `data/processed/scenarios/libertow-des-mpk-v1` i migawki `final-v1-extended-test`. Polecenie publikuje pakiet `libertow`. Scena pokazuje 13 listopada dla pierwszej replikacji i pozwala przełączyć parametry przeniesione z linii 235 i 233. Dwa połączenia w Korabnikach wymagają sprawdzenia na miejscu.

~~~bash
uv run python -m tools.unity.export_libertow_demo --publish
~~~

[Kontrakt eksportu GPS i DES](eksport.md), [pochodzenie gotowych pakietów](../benchmarks/final-v1/unity-exports.json), [zapis kontroli środowiska Unity](../benchmarks/final-v1/unity-runtime-check.json) i [interpretacja liczników](../results/obserwacje-gps.md#liczniki-w-unity).

## Konfiguracja Unity MCP

W edytorze wybierz **Window > MCP for Unity > Toggle MCP Window**, ustaw lokalny transport HTTP i kliknij **Start Server**. Jeżeli edytor nie połączy się automatycznie, kliknij **Connect**. W oknie konfiguracji klienta wybierz Codex albo Claude Code. Domyślny endpoint to `http://127.0.0.1:8080/mcp`. Dla Codex można też zarejestrować serwer poleceniem `codex mcp add unityMCP --url http://127.0.0.1:8080/mcp`. Jeśli serwer jest już zapisany, ustaw właściwy adres w istniejącej konfiguracji i odśwież połączenie.

Po konfiguracji sprawdź odczyt nazwy aktywnej sceny w tym projekcie. Do uruchomienia dema ręcznie wystarczy Unity Editor. Testy projektu są w **Window > General > Test Runner**, w zakładce **EditMode**.
