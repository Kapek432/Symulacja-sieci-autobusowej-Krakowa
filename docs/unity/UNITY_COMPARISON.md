# Porównanie GPS i DES - linia 179

**Instrukcja historyczna.** Aktualne sceny `BusReplayComparison179` i `BusReplayComparison179Calibrated` korzystają z 9 listopada 2026 r., seeda 60101 i [końcowych pakietów](UNITY_FINAL.md). Poniższe daty, ścieżki i polecenia dotyczą wcześniejszych pokazów; nie przygotowują danych obecnych scen.

Issue #9 dodaje osobną scenę `Assets/Scenes/BusReplayComparison179.unity`: obserwacje GPS i symulacja DES są odtwarzane na jednym zegarze Unix UTC, w tym samym układzie przestrzennym. Pozostałe sceny, w tym samodzielny pilot `BusReplayDes179`, pozostają dostępne. To porównanie wizualne; ocena statystyczna i dobór parametrów nie odbywają się w Unity.

## Pokaz po ponownym dopasowaniu - 12.11.2026

`Assets/Scenes/BusReplayComparison179Calibrated.unity` porównuje GPS z 26.10 i nowy DES linii 179 z tego samego dnia. Zegar sceny obejmuje obserwacje GPS 07:30-07:59:59; plik DES zachowuje pełną dobę i wszystkie 246 kursów. Model używa parametrów z `configs/calib/scheduled-start-v2/`, SimPy, ziarna 0, minimum jazdy 1 s i czekania do planowego początku każdego kursu. Lista pokazuje nazwę „DES po ponownym dopasowaniu”. Parametry pochodzą z pięciu dni kalibracyjnych w październiku, a nie z dopasowania do obserwacji tego pokazu.

Paczka `unity/Assets/StreamingAssets/data/des_179_fit_20261027/` zachowuje dotychczasowe 15 identyfikatorów GPS, geometrię, GTFS i origin. Nazwa katalogu pozostała dla zgodności ze sceną; nie oznacza wersji parametrów. Identyfikatory DES opisują obiegi i nie są parami dla identyfikatorów GPS. Historyczny kandydat z 27.10 jest opisany osobno w [archiwalnym raporcie](../results/REKALIBRACJA_179_20261027.md).

Przy wyłączonym Play odtwórz eksporty obu pokazów 179 z gotowego nowego rejestru i lokalnych danych:

```bash
uv run python tools/unity/export_scheduled_179.py --publish
```

Kontrola 12.11: obie sceny porównawcze 179 wczytały GPS i nowy DES bez pominiętych wierszy; zegar i klatki postępowały, konsola nie zgłosiła błędów. Pełny zestaw Unity EditMode zakończył się wynikiem 237/237. To kontrola funkcjonalna, bez nowego pomiaru FPS. [Tożsamość eksportów i zakres kontroli](../benchmarks/scheduled-refit-unity-exports.json).

## Dane i uruchomienie historycznej paczki 14.10

Przy wyłączonym Play, z korzenia repozytorium:

```bash
# Przygotowanie sieci i DES: komendy pilota z EXPORT_UNITY.md (#8).
uv run export-network --gtfs data/raw_A/static/GTFS_KRK_A_20261012_123022.zip --routes 179 --out unity/Assets/StreamingAssets/data/des_179
uv run export-unity --replay --sim 2026-10-14_179_m3_c1_simpy_s0 --routes 179 --network unity/Assets/StreamingAssets/data/des_179/network.json --out unity/Assets/StreamingAssets/data/des_179
uv run tools/unity/export_gps_positions.py --from 2026-10-14T07:30 --to 2026-10-14T08:00 --routes 179 --out unity/Assets/StreamingAssets/data/des_179/obs_179
```

Przebieg `2026-10-14_179_m3_c1_simpy_s0` używa osobnego wariantu `chronological-v1` (minimum odcinka 1 s), z parametrami M3 wymagającymi ponownej oceny; szczegóły w [kontroli chronologii](../model/DES_179_CHRONOLOGY.md). Musi już istnieć albo zostać wygenerowany zgodnie z [instrukcją eksportu](EXPORT_UNITY.md). Scena wskazuje `des_179/network.json`, `des_179/obs_179.jsonl` i `des_179/2026-10-14_179_m3_c1_simpy_s0_replay_179.jsonl`, wraz z metadanymi. Dane pozostają poza Gitem. Inny run wymaga zmiany `ReplayApp.comparisonFile`; plik GPS wskazuje `positionsFile`. Puste `comparisonFile` zachowuje tryb jednego źródła.

Scena korzysta z osobnej paczki `city_179/city.json`: tylko kafle przecinające pełną geometrię linii 179 z marginesem 300 m (`unity_city.corridor_margin_m` w konfiguracji; opcjonalnie `--margin-m`). Wycinek przygotuj raz z istniejącej mapy opisanej w [UNITY_CITY.md](UNITY_CITY.md), przy wyłączonym Play:

```bash
uv run --group geodata export-city-corridor --city unity/Assets/StreamingAssets/data/city_krakow --network unity/Assets/StreamingAssets/data/des_179/network.json --route 179 --out unity/Assets/StreamingAssets/data/city_179
```

Eksporter kopiuje wyłącznie wybrane kafle wszystkich LOD, tekstury OSM/ortofotomapy i pliki pomocnicze, sprawdzając SHA i pokrycie całego korytarza prawidłowym NMT. Nie pobiera danych. Brak pokrycia lub uszkodzony plik nie zastępuje poprzedniej paczki. Po eksporcie odtwarzanie wycinka nie wymaga katalogu `city_krakow`. Mapy pozostają poza Gitem; sceny `BusReplayCity` i `BusReplayTerrain` zachowują własne paczki. Obie floty porównania korzystają ze wspólnego NMT i profili mostów. Przycisk „Mapa OSM” przełącza nakładkę OSM i ortofotomapę.

Otwórz `BusReplayComparison179`, kliknij Play i przybliż wybrany fragment 179. Pauza, suwak, restart i ×1/×10/×60 sterują obiema flotami. Przyciski „GPS — koło” i „DES — romb” pokazują dostępność, liczbę widocznych w czasie pojazdów i stan warstwy; niezależnie ukrywają każde źródło. Liczba w nawiasach, np. „GPS — koło (13)”, oznacza 13 pojazdów tej warstwy z pozycją dostępną w danej chwili i prawidłowym pokryciem terenu. Obejmuje także pojazdy poza kadrem; ukrycie warstwy nie zeruje jej licznika. Koło GPS i romb DES wskazują źródło kształtem, a ich kolor odpowiada opóźnieniu według tej samej legendy co znacznik na autobusie. Ciemna obwódka zapewnia kontrast na mapie. Postój na pętli i brak danych o opóźnieniu dają kolor szary; nie zmieniamy barw malowania modelu autobusu. Kształty są zwrócone do kamery i rysowane nad mapą, dzięki czemu nie chowają się pod NMT i nie zlewają z jasnymi drogami. Mają minimalny promień 14 px przed mnożnikiem rozmiaru autobusów; grubość kolorowej linii wynosi 3 px, ciemnego podkładu 7 px. Są oznaczeniami ekranowymi, a ich obrys nie wyznacza powierzchni zajmowanej przez pojazd. Przycisk „Autobusy ×1/×2/×4” cyklicznie zmienia rozmiar obu flot; scena porównania startuje z ×2. Powiększenie obejmuje model, oznaczenie źródła, znacznik opóźnienia i obszar kliknięcia. Działa również podczas pauzy i dla chwilowo ukrytej warstwy, zachowując pozycje i wspólny czas. Jest pomocą wizualną, więc przy ×2/×4 modele nie zachowują rzeczywistych wymiarów. Panel wybranego pojazdu zawiera źródło, run i dzień obsługi. Wyłączenie warstwy czyści jej zaznaczenie; po włączeniu model wraca do aktualnej chwili.

## Zegar, zgodność i braki

Dwie floty korzystają z jednego `PlaybackClock`; ukrycie warstwy nie zatrzymuje jej danych ani zegara. Oś pokazu jest zakresem obserwacji GPS. Nie przycinamy pliku DES do tego okna, więc można go nadal użyć w samodzielnej scenie. Jeśli GPS jest niedostępne, dostępny DES wyznacza oś czasu. Poza zakresem pojedynczego pojazdu lub w jego jawnej luce model znika, a drugie źródło działa dalej.

Przed porównaniem sprawdzane są source w metadanych i wierszach, origin, wersja GTFS, spójny dzień obsługi oraz stałe przesunięcie `sim_time_s − t`. Wiersze z niefinitywnym t/x/z/sim_time_s są pomijane; zakres warstwy musi mieć skończony czas początku, końca i długość. Nie przesuwamy sekund doby ani dat automatycznie, aby pozornie dopasować przebiegi. `sim_time_s` może przekraczać 86400, więc kurs po północy może nadal należeć do poprzedniego dnia obsługi. Ten przypadek jest objęty testem.

Błędna, brakująca lub niezgodna warstwa jest pomijana z diagnostyką konsoli i nieaktywnym przyciskiem „brak danych”. Poprawna warstwa nadal działa; dotyczy to również braku głównego pliku GPS. Niezgodność dnia lub czasu pomiędzy dwiema osobno poprawnymi warstwami pozostawia GPS i pomija DES. Brak obu poprawnych źródeł lub niezbędnej sieci zatrzymuje scenę z komunikatem. Przełączniki nie przeładowują plików z dysku; po przygotowaniu brakujących danych trzeba ponownie uruchomić Play.

## Identyfikatory i interpretacja

`vehicle_id` z GPS jest identyfikatorem rzeczywistego pojazdu, a z DES kluczem bloku. Nie utożsamiamy ich, nie łączymy flot po numerze i nie deklarujemy par pojazd–pojazd. Każde źródło ma osobny słownik widoków; nawet identyczny tekst ID nie powoduje kolizji. Panel pokazuje surowy identyfikator wraz ze źródłem.

Możliwym punktem odniesienia jest zgodny kurs GTFS (`trip_id`) w tym samym dniu i rozkładzie. Obecny pokaz nie wymusza takiego dopasowania: brak obserwacji kursu, zmiana przypisania autobusu czy pominięty kurs DES pozostają brakami. Zbliżenie dwóch modeli na ekranie nie dowodzi, że reprezentują tę samą realizację kursu. Opóźnienia GPS są wyznaczone z pozycji i rozkładu, a DES pochodzi z modelu; rozbieżność należy oceniać również względem tych przybliżeń.

## Archiwalny przykład sprzed poprawki startów (23.10.2026)

Obserwacje z 14.10.2026 w oknie 07:30–08:00 dały 2775 próbek i 15 pojazdów 179, z GTFS `GTFS_KRK_A_20261012_123022.zip`. Zakres zapisanych GPS to t=1791955802…1791957599. Symulacja używa roboczego runu z #8: 15 bloków, 200 przyjętych kursów i 46 kursów pominiętych z powodu niespójnych czasów. Nie jest to wynik końcowej kalibracji; diagnostyka i ograniczenia modelu pozostają aktualne z [EXPORT_UNITY.md](EXPORT_UNITY.md).

Przy t=1791955808 obie floty miały po 13 pojazdów widocznych w danych. Przycisk DES ukrył wyłącznie jego modele i natychmiast wyczyścił zaznaczenie; GPS i wspólny czas pozostały aktywne. Seek w obie strony podczas pauzy przywrócił pozycje GPS 59 i bloku DES `20261013_1|179-07` z błędem 0 m względem wcześniejszej próbki. W próbach braku GPS działał sam DES, a przy braku DES działało GPS; tymczasowych ścieżek nie zapisano do sceny.

Końcowa kontrola Unity EditMode po dodaniu kolorów opóźnienia do oznaczeń: **133/133** zaliczonych. Niezależny przegląd nie pozostawił uwag Important/Critical po poprawce walidacji nieprawidłowych czasów. Panel źródła i run_id mieści się w swoim obszarze; konsola poprawnego przebiegu nie zgłasza ostrzeżeń ani błędów.

Wycinek ma 21 kafli zamiast 397 (około 95% mniej), obejmuje pełną geometrię 179 z marginesem 300 m i ma 100% pokrycia NMT korytarza. Wszystkie 2775 pozycji GPS i 166340 widocznych pozycji DES z plików pilota mieszczą się na wybranych kaflach. Przy t=1791955808 obie warstwy mają po 13 pojazdów. Sprawdzono przełączenie OSM/ortofotomapa oraz niezależne ukrywanie DES. Inicjalizacja widoku ogólnego wycinka w jednej próbie Unity Editor trwała około 362 ms; to czas inicjalizacji, nie pomiar płynności ani porównanie zimnego startu. Konsola tej próby nie zgłosiła błędów ani ostrzeżeń.

![Porównanie 179 na mapie Krakowa i panel źródła DES](../images/unity_comparison_179.png)

Przełączanie przygotowanej pary `Bazowy` / `Zakłócenie +120 s` bez restartu edytora opisuje [UNITY_SCENARIOS.md](UNITY_SCENARIOS.md). Początkowy DES obu scen wskazuje teraz `2026-10-14_179_demo_base_simpy_s0_replay_179.jsonl`; polecenie `uv run python -m krakbus.viz.scenario_demo` przygotowuje oba pliki wraz z metadanymi pary. Wcześniejsze runy pozostają lokalnie dostępne.
