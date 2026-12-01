# Eksport dla Unity, kontrakt v1

Unity tylko odtwarza wyniki; model zostaje w Pythonie (tor U, `docs/milestones/U_unity_mcp.md`).

## Pliki

`uv run export-unity` zapisuje do `data/processed/unity_samples/` (lokalnie, `data/` nie idzie do gita) parę plików:

- `<nazwa>.parquet` albo `<nazwa>.jsonl` (`--format jsonl`: jeden obiekt JSON na linię),
- `<nazwa>.meta.json`: metadane.

Nazwy: symulacja `<run_id>` (np. `2026-10-14_pilot_simpy_s0`, z `_<linie>` przy `--routes`), obserwacja `obs_<dzień>_<linie|all>`.

```
uv run export-unity --sim 2026-10-14_pilot_simpy_s0
uv run export-unity --obs --date 2026-10-14 --routes 179 --format jsonl
```

## Wiersze

Jeden wiersz na przyjazd i jeden na odjazd pojazdu z przystanku, posortowane wg `vehicle_id`, potem `t` (przy równym czasie przyjazd przed odjazdem).

| Kolumna | Typ | Znaczenie |
|---|---|---|
| `t` | float | czas zdarzenia, sekundy epoki Unix (UTC) |
| `event` | str | `arr` albo `dep` |
| `vehicle_id` | str | pojazd; w symulacji klucz bloku (`service_id\|block_id`) |
| `trip_id` | str | kurs GTFS |
| `route_id` | str | linia |
| `direction_id` | str / null | kierunek z GTFS |
| `stop_id` | str | przystanek (słupek) GTFS |
| `stop_sequence` | int | kolejność przystanku w kursie |
| `lat`, `lon` | float | współrzędne przystanku (WGS84) |
| `delay_s` | float / null | opóźnienie względem rozkładu w sekundach (kolor) |
| `source` | str | `obs` albo `sim` |
| `run_id` | str | przebieg symulacji albo `obs_<dzień>` |
| `seed` | int / null | ziarno symulacji; null dla obserwacji |

Obserwacja zawiera tylko zdarzenia z `delay_class` = `ok`. W symulacji postój na przystanku pośrednim trwa tyle co w rozkładzie (w GTFS ZTP 0 s), więc `arr` i `dep` mają ten sam czas.

## Odtwarzanie

To eksport zdarzeń, nie plik pozycji obsługiwany bezpośrednio przez `PositionsLoader`. Aby odtwarzać DES po trasach, użyj trybu `--replay` opisanego poniżej. Samo połączenie przystanków prostymi mogłoby ścinać zakręty i błędnie przedstawiać luki między kursami.

## Metadane (`<nazwa>.meta.json`)

`schema_version`, `source`, `run_id`, `seed`, `service_date`, `routes` (null = wszystkie), `n_rows`, `n_vehicles`, `t_min`, `t_max`, `bbox` (`lat_min`, `lat_max`, `lon_min`, `lon_max`), `columns`, `data_file`.

## Wersjonowanie

Zmiana, która psuje istniejący loader (usunięcie albo zmiana znaczenia kolumny, inna jednostka), podnosi `schema_version`. Dodanie kolumny na końcu nie podnosi wersji; loader ignoruje nieznane kolumny.

## Graf sieci: `network.json`

Generuje go `uv run export-network --positions data/processed/unity_samples/obs_peak30.meta.json` (GTFS i linie z metadanych pozycji) albo `--gtfs ZIP [--routes 102 104 ...]`; `--out DIR` zmienia katalog (domyślnie `data/processed/unity_samples`). Układ współrzędnych: `x` na wschód, `z` na północ, metry od Rynku Głównego (`origin`: lat 50.0617, lon 19.9373), rzut equirectangular. Wartości zaokrąglone do 0,1 m.

```json
{"meta": {...}, "stops": [...], "segments": [...]}
```

| Pole | Znaczenie |
|---|---|
| `meta.schema_version` | wersja kontraktu (1) |
| `meta.gtfs` | nazwa ZIP-a GTFS, z którego zbudowano graf (porównywana z `gtfs` w metadanych pozycji) |
| `meta.origin` | `lat`, `lon`, `axes` (`x=east m, z=north m`) |
| `meta.routes` | wyeksportowane linie |
| `meta.n_stops`, `meta.n_segments` | liczby elementów |
| `meta.n_straight` | odcinki proste zamiast kształtu wg powodu: `no_shape` (kurs bez `shape_id`), `far_stop` (przystanek dalej niż 100 m od kształtu; dotyczy obu sąsiednich odcinków) |
| `meta.bbox` | `x_min`, `x_max`, `z_min`, `z_max` przystanków |
| `stops[]` | `stop_id`, `name`, `x`, `z` (tylko przystanki użyte w odcinkach) |
| `segments[]` | `from_stop`, `to_stop` (skierowany odcinek między kolejnymi przystankami), `routes` (posortowana lista linii), `points` |

`points` to płaska lista `[x0, z0, x1, z1, ...]` (co najmniej 2 punkty): fragment `shapes.txt` między rzutami przystanków, uproszczony algorytmem Douglasa-Peuckera (2 m). Odcinek wspólny dla wielu linii występuje raz, z geometrią z pierwszego wzorca.

## Pozycje GPS: `obs_peak30.jsonl`

Eksporter `tools/unity/export_gps_positions.py` zapisuje surowe raporty pozycji jako JSON Lines, po jednym wierszu na pojazd i raport. Oprócz pozycji z GPS zapisuje przybliżone opóźnienie względem rozkładu. Czyta `data/raw_A/vehicle_positions/` i `data/raw_A/static/`. Zakres czasu można zawęzić w lokalnej strefie Europe/Warsaw. Granica `--to` jest wyłączna, a numery linii przekazuje się w postaci listy rozdzielonej przecinkami.

~~~bash
uv run tools/unity/export_gps_positions.py --from 2026-10-14T07:30 --to 2026-10-14T08:00 --routes 179 --out data/processed/unity_samples/obs_179
~~~

Powstają `obs_179.jsonl` i `obs_179.meta.json`. Domyślną nazwą plików jest `obs`. Unity interpoluje pozycję między kolejnymi raportami tego samego pojazdu.

| Pole | Typ | Znaczenie |
|---|---|---|
| `t` | int | czas, sekundy epoki Unix (UTC) |
| `sim_time_s` | int | sekundy od północy dnia `service_date` (czas lokalny) |
| `service_date` | str | dzień rozkładowy |
| `vehicle_id` | str | pojazd |
| `trip_id` | str | kurs GTFS |
| `route_id` | str | linia |
| `lat`, `lon` | float | pozycja (WGS84) |
| `x`, `z` | float | pozycja w układzie `network.json` (metry) |
| `bearing` | float | kierunek jazdy, stopnie |
| `status` | int | `current_status` GTFS-RT: 0 podjeżdża, 1 stoi na przystanku, 2 w drodze |
| `delay_s` | float / null | opóźnienie w sekundach (kolor); null = brak |
| `layover` | bool | postój na pętli (kolor szary) |
| `source` | str | `obs` albo `sim` |

Metadane (`obs_peak30.meta.json`): `schema_version`, `run_id`, `gtfs` (nazwa ZIP-a w `data/raw_*/static`), `origin`, `t_min`, `t_max`, `rows`, `vehicles`, `routes`.

Przy postoju planowy czas tworzy przedział od przyjazdu do odjazdu. Opóźnienie jest zerowe podczas tego przedziału, ujemne przed nim i dodatnie po nim. Między przystankami planowy czas przybliża się proporcjonalnie do odległości od sąsiednich słupków. Raport otrzymuje bieżącą lub poprzednią lokalną dobę obsługi, w zależności od tego, która daje mniejszą wartość bezwzględną odchylenia. Pojazd czekający na rozpoczęcie kursu ma `layover=true` i puste `delay_s`. Pozycję bez pasującego kursu GTFS też można wyświetlić. Jej `delay_s` i `service_date` są puste.

## Replay DES linii 179 — issue #8

Osobna scena `Assets/Scenes/BusReplayDes179.unity` odtwarza wyłącznie symulację po geometrii sieci na wycinku mapy pełnej trasy 179 (`city_179/city.json`). Przygotowanie paczki mapy opisano w [UNITY_COMPARISON.md](UNITY_COMPARISON.md); po eksporcie nie wymaga ona danych całego Krakowa. Scena ma te same kontrastowe romby DES w kolorach opóźnienia i przycisk „Autobusy ×1/×2/×4” co porównanie, domyślnie ×2, oraz przełącznik DES z liczbą aktywnych bloków. Kamera przy starcie kadruje pierwszy aktywny autobus zamiast widoku całej trasy, w którym pojedynczy model mógł wypadać pod panelem. Nie zmienia `BusReplay`, małego wycinka `BusReplayTerrain` ani mapy `BusReplayCity`. Wspólny replay obs/sim jest dostępny w `BusReplayComparison179` (#9). Samodzielny DES zachowuje pełny zakres czasu przebiegu, więc na jego początku może być aktywny tylko pierwszy blok; okno 07:30–08:00 odpowiada pokazowi porównawczemu. C# nadal odpowiada tylko za odtwarzanie; model i budowanie trajektorii działają w Pythonie.

Z korzenia repozytorium, przy wyłączonym Play:

```bash
# Jeśli nie ma jeszcze wskazanego przebiegu: osobny wariant chronologiczny.
uv run simulate --date 2026-10-14 --scope 179_m3_c1 --seed 0 --engine simpy --config configs/replay/179_m3_chronological.yaml
uv run export-network --gtfs data/raw_A/static/GTFS_KRK_A_20261012_123022.zip --routes 179 --out unity/Assets/StreamingAssets/data/des_179
uv run export-unity --replay --sim 2026-10-14_179_m3_c1_simpy_s0 --routes 179 --network unity/Assets/StreamingAssets/data/des_179/network.json --out unity/Assets/StreamingAssets/data/des_179
```

Ostatnia komenda zapisuje `2026-10-14_179_m3_c1_simpy_s0_replay_179.jsonl` i pasujące `.meta.json`, czyli pliki wskazane przez scenę. Dla innego runu trzeba zmienić `ReplayApp.positionsFile`; nazwa zawiera run_id i filtr linii. Bez `--replay` dotychczasowy eksport zdarzeń pozostaje dostępny. Oba tryby nie nadpisują sobie wyników. Dane w `StreamingAssets/data/` i `data/` pozostają lokalne i ignorowane przez Git.

Trajektoria jedzie ze stałą średnią prędkością na odcinku od odjazdu do kolejnego przyjazdu, proporcjonalnie do długości łamanej `network.json`. To przybliżenie animacji, nie model przyspieszeń ani obserwowana prędkość chwilowa. Oprócz kroku `unity_replay.step_s` (domyślnie 5 s, nadpisywane przez `--step-s`) zapisywane są dokładne czasy wierzchołków łamanej i granic postoju, więc liniowa interpolacja Unity nie ścina zakrętów. Krok nie może przekraczać 120 s, zgodnie z istniejącym limitem luk loadera.

Między arr a dep pozycja pozostaje na słupku. W czasie postoju używane jest opóźnienie przyjazdu, a od odjazdu opóźnienie odjazdu; na pętli `layover=true` i opóźnienie jest puste. Postój między kursami jest widoczny tylko przy zgodnym stop_id. Zmiana słupka bez geometrii dojazdu jest ukrywana i zliczana, bez dorysowywania przejazdu na skróty. Każdy wiersz zachowuje blok pojazdu, kurs, linię, `source=sim`, run_id, seed i datę obsługi. `sim_time_s` liczy sekundy od lokalnej północy dnia obsługi i może przekraczać 86400.

Opcjonalne pole pozycji `visible=false` ukrywa przedział aż do następnej próbki, także gdy luka jest krótsza niż 120 s. Brak tego pola w starym GPS oznacza `true`. Brak odcinka, niezgodność linii lub zbyt odległy koniec geometrii nie uruchamiają nowego prostego połączenia. Dołączenie rzutu shape do pozycji słupka jest dopuszczone w granicy `unity_replay.geometry_tolerance_m` (100 m); liczba takich łączników trafia do diagnostyki. Odcinki proste już obecne w `network.json` należy oceniać na podstawie `meta.n_straight` eksportu sieci.

Origin musi odpowiadać wspólnemu układowi, a wersja GTFS sieci musi występować w wersjach zapisanych przy runie. Metadane pozycji zachowują źródło, datę, run_id, seed, wersję GTFS, SHA sieci/zdarzeń/run.json i JSONL, liczbę kursów wejściowych/przyjętych oraz diagnostykę z identyfikatorami odrzuconych kursów. SHA służą odtworzeniu pochodzenia plików; obecny loader Unity nie wymusza ich kontroli. Nie gwarantuje to zgodności pojedynczego kursu między wszystkimi wersjami łączonego GTFS; brakująca geometria pozostaje jawna.

### Kontrola lokalnego pilota (23.10.2026)

Aktualne demo korzysta z osobnego `chronological-v1`: run `2026-10-14_179_m3_c1_simpy_s0`, minimum 1 s wewnątrz obu silników. Eksport przyjął 246/246 kursów i 212672 próbki, bez błędów chronologii ani brakujących odcinków. Parametry M3 stanowią punkt startowy i wymagają ponownej oceny po zmianie równania; zamrożonych wyników nie zastąpiono. Przyczyna i odtworzenie: [DES_179_CHRONOLOGY.md](../model/DES_179_CHRONOLOGY.md).

Historyczny run `2026-10-14_pilot_simpy_s0` ma robocze parametry M2 zapisane w swoim `run.json`; nie przedstawia końcowego wyniku kalibracji. Zawiera 246 kursów. W 46 z nich występuje co najmniej jeden przyjazd przed poprzednim odjazdem (łącznie 48 takich odcinków). Eksporter pomija te kursy i zapisuje ich identyfikatory; nie przestawia czasów, nie naprawia modelu i nie łączy sąsiednich kursów przez pominięty fragment. Dla pozostałych 200 kursów powstało 166371 próbek, 15 bloków pojazdów i brak brakujących odcinków sieci. Sieć 179 obejmuje 47 słupków i 47 odcinków bez zastępczych prostych. Powtórna symulacja na zmienionych parametrach może dać inne liczby.

Dla historycznego M2 w Unity sprawdzono postęp klatek i zegara, 13 widocznych pojazdów przy t=1791955808, pauzę, wznowienie, wybór autobusu oraz seek w obie strony. Dla bloku `20261013_1|179-07` powrót do tej chwili przywrócił X/Z=1425,45/−3647,75. Trzy czasy przyjazdów z surowego `events.parquet` (1791955804,6046014; 1791956013,9411213; 1791956236,7920976) dały po seek pozycję słupka i pozycję modelu z błędem 0 m przy precyzji float Unity. Testy syntetyczne obejmują również postój, zakręt, zmianę kursu, brak geometrii, nakładające się kursy i przejazd po północy. Kontrola eksportu i animacji nie jest walidacją statystyczną modelu.

Porównanie GPS i DES na wspólnym zegarze oraz instrukcję sceny `BusReplayComparison179` opisuje [UNITY_COMPARISON.md](UNITY_COMPARISON.md).

![Samodzielny DES 179 z rombami w kolorach opóźnienia](../images/unity_des179.png)

Przełączanie przygotowanej pary `Bazowy` / `Zakłócenie +120 s` bez restartu edytora opisuje [UNITY_SCENARIOS.md](UNITY_SCENARIOS.md). Początkowy DES obu scen wskazuje teraz `2026-10-14_179_demo_base_simpy_s0_replay_179.jsonl`; polecenie `uv run python -m krakbus.viz.scenario_demo` przygotowuje oba pliki wraz z metadanymi pary. Wcześniejsze runy pozostają lokalnie dostępne.
