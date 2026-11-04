# Modele autobusu i przystanków — issues #6 i #7

Rozszerzenie #43 dodaje drugi, standardowy autobus około 12 m i jawny wybór prefabu w `ReplayApp`. Domyślnym modelem istniejących scen pozostaje autobus przegubowy. [Instrukcja, źródła i wyniki kontroli wariantów](UNITY_MODEL_VARIANTS.md).

## Uruchomienie

Otwórz `BusReplayTerrain` i kliknij Play. Dane terenu przygotuj według [UNITY_TERRAIN.md](UNITY_TERRAIN.md). W zwykłej scenie `BusReplay` modele działają na płaskim podłożu. Przybliż kamerę kółkiem nad AGH / UR lub Muzeum Narodowym; minimalna wysokość kamery to teraz 12 m. Lewy przycisk/WASD przesuwa mapę, prawy obraca ją. Pauza i suwak ułatwiają obejrzenie pojazdu w wybranej chwili.

Autobus jest biało-niebieski z zielonymi akcentami. Kolor opóźnienia ma osobny znacznik nad dachem oraz uproszczony znacznik widoczny z daleka. Zaznaczenie pokazuje pomarańczowa ramka; nie zmienia malowania ani fizycznej skali nadwozia. Wyświetlacz pokazuje aktualną linię z replayu, a przy braku informacji „—”. Kolory i panel zachowują znaczenie z istniejącej legendy; osobna warstwa obs/sim pozostaje zadaniem #9.

## Modele i źródło

Własna, uproszczona geometria przygotowana na podstawie referencji wizualnych przekazanych przez użytkownika. Zdjęcia nie są używane jako tekstury i nie są kopiowane do repo. Nie jest to dokładna rekonstrukcja konkretnego egzemplarza. Domyślny jest model przegubowy; scena `BusReplayMixedFleetDemo` stosuje jawne przypisania do modeli 12 m i 18 m. Nie wnioskujemy typu taboru z vehicle_id. Przegub jest elementem wizualnym, bez niezależnego śledzenia toru jazdy tylnego członu.

Prefaby w `unity/Assets/Resources/CityModels/`:

- `KrakowArticulatedBus`: nadwozie około 18 × 2,55 m, trzy osie, sześć kół, okna, drzwi, lusterka, światła, przegub i wyświetlacz numeru linii. Pivot na poziomie gruntu w środku modelu, przód w lokalnym +Z, drzwi po stronie +X.
- `KrakowStandardBus`: umowny autobus około 12 m, wybierany jawnie.
- `StopEquipmentShelter`, `StopEquipmentBench`, `StopEquipmentBin`, `StopEquipmentTimetable`: modułowe wyposażenie z licznikami ZTP; [instrukcja](UNITY_STOP_EQUIPMENT.md).
- `StopPole`: słupek, znak, nazwa i mały fragment podłoża.
- `StopShelter` (legacy): metalowa rama, przezroczyste szyby, zadaszenie, ławka, tablica informacyjna, słupek z nazwą oraz fragment peronu z pasem wyróżnionej nawierzchni.

Siatki i materiały są współdzielone między instancjami. Generator oryginalnej geometrii to `CityModelBuilder.cs`; w edytorze można odtworzyć assety poleceniem **KrakBus → Rebuild city models** przy wyłączonym Play. Gotowe prefaby, siatki oraz materiały są w Git, więc normalne otwarcie demo nie wymaga regeneracji. Shader pochodzi z używanego w projekcie URP, font z istniejącego TextMesh Pro.

## Rozmieszczenie przystanków

`unity/Assets/Resources/CityModels/stop_models.json` zapisuje `stop_id`, wariant `pole`/`shelter`, `yaw_deg` oraz przesunięcia `offset_x`/`offset_z` w lokalnych metrach. Pozycję i nazwę bazową daje GTFS; Y oblicza wspólny sampler NMT po zastosowaniu przesunięcia. Brak pokrycia/NoData pomija model. Pozostałe przystanki zachowują dotychczasowe znaczniki; znaczniki pod istniejącym modelem są wyłączone, żeby nie zasłaniały peronu.

Konfiguracja obejmuje sześć punktów AGH / UR (12306, 12307), Muzeum Narodowe (12940, 12941) i Jubilat (11248, 12967). Inwentaryzacja ZTP daje 8 wiat, 10 koszy, 18 gablot i 0 ławek poza wiatami. `equipment` i `inventory` zapisują liczniki i pochodzenie; dodatkowy słupek, geometria, odsunięcia i orientacje są umowne. [Odtwarzanie importu i oglądanie wyposażenia](UNITY_STOP_EQUIPMENT.md). Dokładniejsze rekonstrukcje pozostają otwarte w #43.

## LOD i pomiar

Poniższy pomiar i obrazy są historyczne: dotyczą sześciu dawnych modeli przystanków, przed modułowym wyposażeniem ZTP.

LODGroup przełącza pełny model na prosty znacznik według rozmiaru na ekranie. Nadwozie ma 2400 trójkątów; uproszczony znacznik 12. Wyświetlacz i wskaźnik opóźnienia są osobnymi rendererami. Kamera skaluje daleki znacznik i obszar wybierania, zamiast powiększać autobus. Przystanki także mają uproszczony LOD.

Próba w Unity 6000.6.6f1, Editor na macOS, CPU/GPU Apple M1 Pro, Game View 2560 × 1440. Sample `obs_peak30` z repo: 537 tracków, 513 widocznych w chwili 40% zakresu. Teren 1 km² z #3; załadowano sześć modeli przystanków. Zegar zatrzymany; aktualizacja floty i renderowanie nadal działały.

Każdy pomiar to 120 wywołań `RenderPipelineManager.endFrameRendering`; odrzucono pierwszych 10 próbek po zmianie kamery. Medianę czasu klatki odczytano z `Time.unscaledDeltaTime`, a draw calls i trójkąty z `UnityStats` w callbacku renderowania (odczyt między klatkami zwracał zera).

- Widok ogólny: focus = środek wycinka, wysokość 650 m, pitch 55°, yaw 0°; mediana 6,24 ms, 257 draw calls, 593084 trójkąty całej sceny.
- Widok bliski: focus (−915, 287), wysokość 18 m, pitch 32°, yaw 45°; mediana 5,02 ms, 152 draw calls, 568520 trójkątów całej sceny.

To dwie próbki działającego edytora, nie benchmark buildu ani porównanie przed/po: widoki mają inne odrzucanie obiektów poza kamerą. Trójkąty obejmują teren i sieć. Szerszy test obciążenia oraz budżet docelowego sprzętu są w #10.

![Modele przy AGH / UR](../images/city_models_close.png)

![Widok ogólny wycinka](../images/city_models_overview.png)

## Sprawdzenie

- Unity EditMode: 63/63 testy. Pierwotne testy modeli były RED (brak prefabów i bryła zamiast autobusu), następnie GREEN. Osobne regresje: brak pierwszej linii nie pokazuje przykładowej 179; wymodelowany przystanek nie ma starego kółka zasłaniającego peron; zoom schodzi poniżej dawnego limitu 150 m.
- Play Mode: działająca scena, rosnący frameCount i zegar po wznowieniu; przewinięcie 35% → 40% podczas pauzy przesunęło autobus 49 o około 485 m, zachowało zaznaczenie i wyświetlacz 179. Raycast trafia collider autobusu. Różnica pivotu wszystkich widocznych autobusów względem samplera gruntu: 0 m.
- Python: `uv run --no-sync pytest -q` — 285 passed; `uv run --no-sync ruff check src tests` — bez błędów.
- Review znalazł początkowe pozostawianie przykładowej linii na wyświetlaczu; poprawka potwierdzona RED/GREEN. Po poprawce brak dalszych P1/P2 w review.

Nie dodano budynków, interakcji pasażerów, animacji drzwi ani map-matchingu. Pozycje i kierunki nadal wynikają z nagrania GPS; drobne przesunięcia względem jezdni na zdjęciu nie są korygowane modelem wizualnym.
