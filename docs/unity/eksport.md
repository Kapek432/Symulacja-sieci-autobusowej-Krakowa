# Eksport dla Unity, kontrakt v1

Model działa w Pythonie, a Unity odtwarza wyeksportowane wyniki.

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

## Trajektoria DES do odtwarzania

Przykład eksportuje istniejący przebieg 179 i graf w tej samej wersji GTFS. Z katalogu głównego projektu wykonaj:

~~~bash
uv run export-network --gtfs data/raw_A/static/GTFS_KRK_A_20261012_123022.zip --routes 179 --out data/processed/unity_samples/179
uv run export-unity --replay --sim 2026-10-14_pilot_fast_s0 --routes 179 --network data/processed/unity_samples/179/network.json --out data/processed/unity_samples/179
~~~

Przykładowy przebieg tworzy [instrukcja symulacji 179](../../README.md#przygotowanie-obserwacji-i-symulacja-linii-179). Przed odtwarzaniem własnych plików skopiuj graf, trajektorię i metadane do wybranego podkatalogu `unity/Assets/StreamingAssets/data/` oraz ustaw ścieżki w `ReplayApp`. Dla scen końcowych użyj [gotowych ustawień i eksportów](README.md#pakiety-końcowe).

Trajektoria jedzie ze stałą średnią prędkością na odcinku od odjazdu do kolejnego przyjazdu, proporcjonalnie do długości łamanej `network.json`. To przybliżenie animacji, nie model przyspieszeń ani obserwowana prędkość chwilowa. Oprócz kroku `unity_replay.step_s` (domyślnie 5 s, nadpisywane przez `--step-s`) zapisywane są dokładne czasy wierzchołków łamanej i granic postoju, więc liniowa interpolacja Unity nie ścina zakrętów. Krok nie może przekraczać 120 s, zgodnie z istniejącym limitem luk loadera.

Między arr a dep pozycja pozostaje na słupku. W czasie postoju używane jest opóźnienie przyjazdu, a od odjazdu opóźnienie odjazdu; na pętli `layover=true` i opóźnienie jest puste. Postój między kursami jest widoczny tylko przy zgodnym stop_id. Zmiana słupka bez geometrii dojazdu jest ukrywana i zliczana, bez dorysowywania przejazdu na skróty. Każdy wiersz zachowuje blok pojazdu, kurs, linię, `source=sim`, run_id, seed i datę obsługi. `sim_time_s` liczy sekundy od lokalnej północy dnia obsługi i może przekraczać 86400.

Opcjonalne pole pozycji `visible=false` ukrywa przedział aż do następnej próbki, także gdy luka jest krótsza niż 120 s. Brak tego pola w starym GPS oznacza `true`. Brak odcinka, niezgodność linii lub zbyt odległy koniec geometrii nie uruchamiają nowego prostego połączenia. Dołączenie rzutu shape do pozycji słupka jest dopuszczone w granicy `unity_replay.geometry_tolerance_m` (100 m); liczba takich łączników trafia do diagnostyki. Odcinki proste już obecne w `network.json` należy oceniać na podstawie `meta.n_straight` eksportu sieci.

Origin musi odpowiadać wspólnemu układowi, a wersja GTFS sieci musi występować w wersjach zapisanych przy runie. Metadane pozycji zachowują źródło, datę, run_id, seed, wersję GTFS, SHA sieci/zdarzeń/run.json i JSONL, liczbę kursów wejściowych/przyjętych oraz diagnostykę z identyfikatorami odrzuconych kursów. SHA służą odtworzeniu pochodzenia plików; obecny loader Unity nie wymusza ich kontroli. Nie gwarantuje to zgodności pojedynczego kursu między wszystkimi wersjami łączonego GTFS; brakująca geometria pozostaje jawna.
