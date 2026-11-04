# Warianty modeli Unity - pierwszy etap #43

Status: zaimplementowano i sprawdzono dodatkowy autobus. Powiązane zgłoszenie: [#43](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/43). Ten etap obejmuje dodatkowy autobus; dokładniejsza rekonstrukcja przystanków pozostaje otwarta w #43.

## Pierwszy etap

Wariant standardowy to autobus bez przegubu o długości około 12 m, uzupełniający istniejący model przegubowy około 18 m. Geometria powstaje w istniejącym generatorze `CityModelBuilder`, z wykorzystaniem wspólnych materiałów i konwencji projektu. Jest to własny model umowny, oparty na stylistyce wcześniejszego autobusu projektu, a nie rekonstrukcja konkretnej marki lub pojazdu. Nie wykorzystuje zewnętrznego modelu ani nowych zdjęć referencyjnych. Nie wymaga brakujących wyników kalibracji ani usług generowania modeli.

Dobór wariantu jest jawny i opcjonalny, z dotychczasowym autobusem jako domyślnym. Bez wiarygodnego powiązania pojazdu z typem taboru nie wyprowadzamy typu z identyfikatora ani nie deklarujemy zgodności z rzeczywistą obsadą kursu. Jeden wybór dotyczy obu źródeł replayu; mapowanie poszczególnych pojazdów wymaga osobno opisanej konfiguracji i źródeł.

## Wybór i odtworzenie

1. Przy wyłączonym Play wybierz obiekt z komponentem `ReplayApp`.
2. Do pola `Bus Prefab` przeciągnij `Assets/Resources/CityModels/KrakowStandardBus.prefab`. Puste pole zachowuje dotychczasowy `KrakowArticulatedBus`. Zmiana jest ustawieniem sceny przed uruchomieniem, nie przełącznikiem podczas odtwarzania.
3. Uruchom scenę `BusReplay` na próbce zapisanej w repozytorium. W scenach porównania ten sam prefab jest używany w GPS i DES, także po wczytaniu innego scenariusza.
4. Zatrzymaj Play i wyczyść pole, aby wrócić do modelu domyślnego. Istniejące sceny w Git nie zostały zmienione.

Nowy prefab zawiera korpus 12 m, dwie osie, trzy drzwi po prawej stronie, wyświetlacz, osobny wskaźnik opóźnienia, LOD i zaznaczenie. Wystające zderzaki i światła zwiększają długość granic siatki do 12,25 m. `physicalLength` w `BusAppearance` określa podstawową długość collidera: 12 m dla standardowego i 18 m dla przegubowego; z oddaleniem collider obejmuje także powiększony znacznik.

Menu **KrakBus → Rebuild standard bus** odtwarza tylko nowy autobus, odczytując istniejące materiały. **KrakBus → Rebuild city models** odtwarza wszystkie modele, włącznie z nowym, i jak wcześniej ustawia paletę materiałów. Do zwykłego uruchomienia wystarczają wersjonowane prefaby i siatki.

![Przegubowy autobus po lewej i standardowy po prawej, w tej samej skali](../images/bus_variants_2026-11-04.png)

![Dalekie znaczniki obu wariantów; standardowy po lewej jest zaznaczony](../images/bus_variants_far_2026-11-04.png)

Oba zrzuty odtwarza skrypt `tools/unity/capture_bus_variants.csx`, uruchamiany przez Unity MCP `execute_code` jako treść metody, poza Play. Tworzy tymczasowe sceny addytywne, naturalnie przełącza LOD przy oddaleniu i po zapisie usuwa sceny podglądu. Kolor znaczników odpowiada umownym 180 s opóźnienia.

## Kryteria realizacji

- [x] Dodać osobny prefab standardowego autobusu, z dwiema osiami, szybami, drzwiami i wyświetlaczem numeru linii; unikać skalowania całego autobusu przegubowego jako zamiennika nowej geometrii.
- [x] Zachować jednostki w metrach, pivot na gruncie, przód w lokalnym +Z oraz drzwi po stronie +X.
- [x] Podłączyć jawny wybór prefabu do istniejącego replayu i pozostawić domyślny model zgodny z dotychczasowymi scenami.
- [x] Zachować LOD, collider wyboru, zaznaczenie, numer linii, oznaczenie opóźnienia i rozróżnienie źródeł obs/sim.
- [x] Sprawdzić oba modele z bliska i dalekie LOD w Unity; geometrię LOD i collider dalekiego znacznika dodatkowo sprawdzić testami EditMode. Standardowy autobus sprawdzić w rzeczywistym replayu próbki repozytorium.
- [x] Uruchomić odpowiednie testy EditMode i sprawdzić Console po kompilacji; zapisać zrzuty oraz rzeczywiste wyniki kontroli.
- [x] Zaktualizować dokumentację modeli, checklistę toru U i dziennik.

## Wyniki kontroli

Unity 6000.6.6f1 na Linuksie. Bazowy zestaw EditMode: 194/194, końcowy: 204/204. Trzy nowe przypadki początkowo zgłaszały brak standardowego prefabu; testy jawnego wyboru i długości collidera wykazały następnie użycie starego modelu oraz przywracanie 18 m. Po implementacji sprawdzono oba warianty, brak pustych submeshy, kompletność referencji, zmianę numeru linii, obs/sim i zachowanie prefabu po zmianie scenariusza.

W Play Mode `BusReplay` z jawnym standardowym prefabem wczytał 537 trajektorii; przy 40% zakresu 513 było widocznych. Pojazd 120 po przesunięciu z 40% na 45% zmienił pozycję o 488,96 m i zachował zaznaczenie. Po wznowieniu rosły zegar i licznik klatek; po ponownym zatrzymaniu oraz ustawieniu kamery raycast trafił `Bus 120`, a collider miał 12 m długości. Console po tej kontroli nie zawierała błędów ani ostrzeżeń. Zrzut porównawczy pokazuje modele w tej samej skali, a nie wynik dopasowania taboru do pojazdów.

Pełny `uv run pytest -q`: 729 passed. `uv run ruff check src tests` i `uv run ruff format --check src` bez uwag. Testy źródeł obs/sim i przełączania scenariusza używają syntetycznych eksportów testowych; nie zastępują kontroli na brakujących pełnych eksportach miasta. Nie wykonano nowego benchmarku FPS ani oceny kosztu city-wide.

## Dostępne materiały i ograniczenia

Istniejący generator, prefaby i konwencje są opisane w [UNITY_MODELS.md](UNITY_MODELS.md). Próbka `network.json`, `obs_peak30.jsonl` i `obs_peak30.meta.json` w `unity/Assets/StreamingAssets/data/` wystarcza do podstawowej kontroli replayu, bez odtwarzania pełnych eksportów miasta. Pełna kontrola obu źródeł wymaga odpowiednich lokalnych eksportów obs/sim; jeśli ich brak, trzeba oddzielić test integracji od kontroli na rzeczywistych eksportach.

Dokładniejsze przystanki wymagają wyboru konkretnych miejsc i referencji. Nie oznaczamy ich jako wiernie odtworzonych na podstawie samego GTFS. Ten etap nie kończy całego #43.
