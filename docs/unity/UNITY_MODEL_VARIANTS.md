# Warianty modeli Unity - pierwszy etap #43

Status: zaimplementowano i sprawdzono dodatkowy autobus oraz jawne przypisania mieszanej floty. Powiązane zgłoszenie: [#43](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/43). Ten opis obejmuje autobusy; ten sam PR zawiera też [wyposażenie sześciu przystanków z ZTP](UNITY_STOP_EQUIPMENT.md). Dokładniejsza rekonstrukcja konstrukcji pozostaje otwarta w #43.

## Pierwszy etap

Wariant standardowy to autobus bez przegubu o długości około 12 m, uzupełniający istniejący model przegubowy około 18 m. Geometria powstaje w istniejącym generatorze `CityModelBuilder`, z wykorzystaniem wspólnych materiałów i konwencji projektu. Jest to własny model umowny, oparty na stylistyce wcześniejszego autobusu projektu, a nie rekonstrukcja konkretnej marki lub pojazdu. Nie wykorzystuje zewnętrznego modelu ani nowych zdjęć referencyjnych. Nie wymaga brakujących wyników kalibracji ani usług generowania modeli.

Dobór wariantu jest jawny i opcjonalny, z dotychczasowym autobusem jako domyślnym. Bez wiarygodnego powiązania pojazdu z typem taboru nie wyprowadzamy typu z identyfikatora ani nie deklarujemy zgodności z rzeczywistą obsadą kursu. Ustawienia floty i jawne przypisania pojazdów dotyczą obu źródeł replayu.

## Wybór i odtworzenie

1. Przy wyłączonym Play wybierz obiekt z komponentem `ReplayApp`.
2. Do pola `Bus Prefab` przeciągnij `Assets/Resources/CityModels/KrakowStandardBus.prefab`. Puste pole zachowuje dotychczasowy `KrakowArticulatedBus`. Zmiana jest ustawieniem sceny przed uruchomieniem, nie przełącznikiem podczas odtwarzania.
3. Uruchom scenę `BusReplay` na próbce zapisanej w repozytorium. W scenach porównania te same ustawienia wyboru modelu są używane w GPS i DES, także po wczytaniu innego scenariusza. Jawne wpisy `Bus Models`, opisane poniżej, mają pierwszeństwo przed wspólnym prefabem.
4. Zatrzymaj Play i wyczyść pole, aby wrócić do modelu domyślnego. Istniejące sceny w Git nie zostały zmienione.

## Mieszana flota

W `ReplayApp` rozwiń **Bus Models** i dodaj wpisy. Każdy wpis zawiera **Vehicle Id** zgodny dokładnie z `vehicle_id` eksportu oraz **Prefab**, do którego przeciągasz wybrany model. Ustaw listę przed Play. Nie ma automatycznego przypisania według linii, numeru pojazdu, długości identyfikatora ani losowania.

Kolejność wyboru:

1. Wpis **Bus Models** z identycznym identyfikatorem pojazdu.
2. Wspólny **Bus Prefab**, jeżeli został ustawiony.
3. Domyślny autobus przegubowy, jeżeli oba powyższe nie wskazują modelu.

Przykład: puste **Bus Prefab** oraz wpis `120 → KrakowStandardBus` dają standardowy autobus dla pojazdu 120 i przegubowe dla pozostałych. `1200` nie pasuje do `120`. Można też ustawić standardowy jako model wspólny, a wybrane pojazdy przypisać do przegubowego. Zmiana numeru linii w łańcuchu nie zmienia modelu przypisanego pojazdowi.

Ta sama lista obowiązuje w GPS i DES oraz po zmianie scenariusza. Identyfikatory obu eksportów muszą być identyczne, aby wskazywały ten sam wpis; nie tworzymy powiązania między odmiennymi systemami identyfikacji. Wpis dla pojazdu nieobecnego w danym eksporcie jest dozwolony i nie tworzy dodatkowego autobusu. Puste wpisy, brak identyfikatora, brak poprawnego prefabu i powtórzenia identyfikatora są odrzucane przed budową floty, także dla pojazdów nieobecnych w bieżącym eksporcie.

Po zaznaczeniu autobusu panel pokazuje np. **Model: 12 m (wariant umowny)**. Jest to nominalna długość wybranego modelu wizualnego, a nie informacja o rzeczywistym taborze odczytana z GPS.

### Gotowe demo obu typów

Otwórz **Assets/Scenes/BusReplayMixedFleetDemo.unity** i włącz Play. Scena korzysta z próbki `obs_peak30` zapisanej w repozytorium, bez terenu i pełnych eksportów miasta. Pojazdy **120 i 652** mają jawnie przypisany model standardowy, pozostałe używają domyślnego przegubowego. To arbitralne przypisania demonstracyjne, nie odtworzenie rzeczywistego taboru.

Kamera startuje w pobliżu pojazdów **652 i 662**, odległych o około 32,39 m na początku próbki z 14.10.2026 o 07:30. Pierwszy ma model 12 m, drugi 18 m. Tempo początkowe to ×1, aby ułatwić obejrzenie modeli; pauza i przewijanie działają jak w pozostałych scenach. Nowa scena nie zmienia ustawień istniejących scen.

Kontrola mieszanej floty: pełny EditMode 213/213, Python 729 passed. Nowe testy początkowo dały dziewięć błędów brakującej funkcjonalności; po implementacji przechodzą wybór/fallback, walidacja całej listy, panel i zmiana scenariusza. Play Mode potwierdził 537 pojazdów: dwa standardowe i 535 przegubowych. Panel pojazdu 652 pokazuje 12 m, pojazdu 662 - 18 m. Tekst panelu zajmuje 288,86 z dostępnych 306 pikseli wysokości w konfiguracji użytej do kontroli. Przegląd statyczny nie znalazł błędów.

Ograniczenie kontroli edytora: próba zrzutu przez Unity MCP po sprawdzeniu runtime wywołała wewnętrzne ostrzeżenie Unity o rekurencyjnym `PlayerLoop`; zatrzymano Play i nie powtarzano przechwytywania. To nie jest czysta kontrola Console dla tej operacji narzędzia. Nie wykonywano kolejnego benchmarku wydajności.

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

[Audyt źródeł sześciu przystanków](STOP_REFERENCE_AUDIT_2026-11-04.md) znalazł oficjalną inwentaryzację ZTP z liczbami wiat i wyposażeniem, powiązaną z punktami GTFS oraz OSM. Zawiera też wyniki sprawdzenia źródeł zdjęć i ograniczenia odtwarzania wiernej geometrii.
