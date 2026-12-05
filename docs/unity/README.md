# Unity - sceny i sterowanie

Dodaj istniejący katalog projektu `unity/` w Unity Hub i użyj wersji zapisanej w [ProjectVersion.txt](../../unity/ProjectSettings/ProjectVersion.txt). Po imporcie otwórz scenę w `Assets/Scenes/` i kliknij **Play**. Próbka GPS jest w repozytorium i w ZIP-ie do oddania. ZIP zawiera również gotowe dane i mapę Libertowa.

## Sceny do pokazu

Wszystkie katalogi w tabeli umieść bezpośrednio w `unity/Assets/StreamingAssets/data/`. Przykładowo plik `city.json` z pakietu miasta powinien trafić do `unity/Assets/StreamingAssets/data/city_krakow/city.json`. Zachowaj strukturę pakietów wraz z manifestami i metadanymi plików JSONL.

| Sceny | Co pokazują | Wymagane dane i mapa | Skąd wziąć pliki? |
| --- | --- | --- | --- |
| `BusReplay`, `BusReplayMixedFleetDemo` | GPS i przykładowa mieszana flota | `network.json`, `obs_peak30.jsonl` i `obs_peak30.meta.json` | W ZIP-ie i repozytorium. |
| `BusReplayLibertow` | Trasa przez Libertów, dwa zestawy parametrów | `libertow/`, `terrain_libertow/` | W ZIP-ie. Z klonu przygotuj [odtwarzanie](#pakiety-końcowe) i [teren](mapy.md#teren-179-i-libertów). |
| `BusReplayTerrain` | GPS i teren przy Muzeum Narodowym | Próbka GPS i `terrain_179/`. Opcjonalnie `osm_179/` i `buildings_179/`. | Próbka jest w ZIP-ie i repozytorium. Wygeneruj [teren, OSM i budynki](mapy.md#teren-179-i-libertów). |
| `BusReplayCity`, `BusReplayDesCity`, `BusReplayComparisonCity` | GPS, DES lub oba źródła na wspólnym zegarze | `final_v1/`, `city_krakow/`. Opcjonalnie `buildings_krakow/`. | Wygeneruj [odtwarzanie](#pakiety-końcowe) z archiwum danych i [mapę miasta](mapy.md#mapa-całego-krakowa-i-korytarz-179). |
| `BusReplayDes179`, `BusReplayComparison179`, `BusReplayComparison179Calibrated` | DES linii 179 i dwa wejścia do tego samego porównania GPS/DES | `final_v1/`, `city_179/`. Opcjonalnie `buildings_city_179/`. | Wygeneruj [odtwarzanie](#pakiety-końcowe) z archiwum danych i [wytnij korytarz 179 z mapy miasta](mapy.md#mapa-całego-krakowa-i-korytarz-179). |
| `BusReplayCityIncident` | Kontrola i +5 min jazdy na odcinku Muzeum Narodowe - Jubilat | `final_v1/`, `city_krakow/`. Opcjonalnie `buildings_krakow/`. | Wygeneruj [odtwarzanie wraz z incydentem](#pakiety-końcowe) z archiwum danych i [mapę miasta](mapy.md#mapa-całego-krakowa-i-korytarz-179). |
| `BusReplayReserveBus` | Przebieg bez rezerwy i dwie reguły jej wysłania | `final_v1_reserve/`, `city_krakow/` | Wygeneruj [odtwarzanie rezerwy](#pakiety-końcowe) z archiwum danych i [mapę miasta](mapy.md#mapa-całego-krakowa-i-korytarz-179). |
| `BusReplayNowaLinia` | Trasa AGH - Arena, odjazdy co 15 lub 20 min | `final_v1_arena/`, `city_krakow/`. Opcjonalnie `buildings_krakow/`. | Wygeneruj [odtwarzanie Areny](#pakiety-końcowe) z archiwum danych i [mapę miasta](mapy.md#mapa-całego-krakowa-i-korytarz-179). |
| Lokalna scena MSIP | Fotogrametryczny model Krakowa i ruch autobusów | `city_krakow/`, lokalny pakiet modelu 3D i odtwarzanie MSIP | Pobierz model i zbuduj scenę według [instrukcji MSIP](mapy.md#fotogrametria-msip). |

[Instrukcja uzyskania dostępu do archiwum projektu](../../README.md#dostęp-do-archiwum-danych)

## Sterowanie

- Lewy przycisk myszy lub WASD przesuwa mapę, prawy przycisk obraca kamerę, a kółko przybliża.
- Pauza, suwak, restart oraz przyciski ×1, ×10 i ×60 sterują wspólnym zegarem. Przełączniki źródeł pokazują lub ukrywają pozycje GPS (koła) i DES (romby) w porównaniach.
- Wpisz nazwę przystanku lub jego identyfikator w wyszukiwarce. Zatwierdzenie wyniku przenosi kamerę do słupka. Przyciski kadrów ustawiają widok miasta albo rozpoznawalnych punktów wybranej sceny.
- Kliknięcie autobusu pokazuje linię, źródło pozycji i opóźnienie. Podświetlenie przedstawia przebieg linii z dostępnego grafu. W scenach z kilkoma wariantami wybierz scenariusz i użyj przycisku **Zmień**.
- Przełącznik **Mapa OSM** przełącza stylizowaną mapę i ortofotomapę tam, gdzie przygotowano obie warstwy. **Budynki** włącza lub wyłącza dostępne bryły LoD1.

## Pakiety końcowe

Sceny końcowe miasta i 179 korzystają z doby **9 listopada 2026 r.** i ziarna **60101**. Jest to jedna realizacja, podczas gdy ocena dokładności używa średniej prognozy z 30 powtórzeń. Eksport 179 zachowuje czasy tego samego przebiegu całej sieci. W pokazie rezerwy wymodelowano dodatkowy odjazd z pętli, a dalsza jazda pojazdu jest wizualizacją planu kursu wzorcowego. Niebieskie fragmenty proponowanej linii do Areny oznaczają miejsca wymagające kontroli geometrii lub przejazdu.

Jeśli masz już gotowe pakiety, skopiuj je do katalogów podanych w tabeli. Do samodzielnego wygenerowania pakietów miasta, rezerwy i Areny użyj zamrożonych artefaktów w `data/processed/final-v1/`. Eksport Areny wymaga dodatkowo lokalnej geometrii audytu trasy. Polecenia poniżej uruchom z głównego katalogu repozytorium. [Przygotowanie archiwum danych](../../README.md#odtworzenie-końcowych-wyników), [przygotowanie map](mapy.md)

~~~bash
uv run python tools/unity/export_final_demo.py --publish
uv run python tools/unity/export_final_arena.py --publish
uv run python tools/unity/export_final_reserve.py --publish
uv run python tools/unity/finalize_demo_packages.py
~~~

Jeśli odtwarzasz Libertów od nowa, użyj zapisanych przebiegów z `data/processed/scenarios/libertow-des-mpk-v1` i migawki `final-v1-extended-test`. Polecenie publikuje pakiet `libertow/`. Scena pokazuje 13 listopada dla pierwszej replikacji i pozwala przełączyć parametry przeniesione z linii 235 i 233. Dwa połączenia w Korabnikach wymagają sprawdzenia na miejscu.

~~~bash
uv run python -m tools.unity.export_libertow_demo --publish
~~~

[Kontrakt eksportu GPS i DES](eksport.md), [pochodzenie gotowych pakietów](../benchmarks/final-v1/unity-exports.json), [zapis kontroli środowiska Unity](../benchmarks/final-v1/unity-runtime-check.json) i [interpretacja liczników](../results/obserwacje-gps.md#liczniki-w-unity).

## Konfiguracja Unity MCP

W edytorze wybierz **Window > MCP for Unity > Toggle MCP Window**, ustaw lokalny transport HTTP i kliknij **Start Server**. Jeżeli edytor nie połączy się automatycznie, kliknij **Connect**. W oknie konfiguracji klienta wybierz Codex albo Claude Code. Domyślny endpoint to `http://127.0.0.1:8080/mcp`. Dla Codex można też zarejestrować serwer poleceniem `codex mcp add unityMCP --url http://127.0.0.1:8080/mcp`. Jeśli serwer jest już zapisany, ustaw właściwy adres w istniejącej konfiguracji i odśwież połączenie.

Po konfiguracji sprawdź odczyt nazwy aktywnej sceny w tym projekcie. Do uruchomienia dema ręcznie wystarczy Unity Editor. Testy projektu są w **Window > General > Test Runner**, w zakładce **EditMode**.
