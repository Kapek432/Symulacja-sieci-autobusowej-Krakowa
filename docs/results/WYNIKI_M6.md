# M6: symulacja i walidacja całej sieci autobusowej Krakowa

## Aktualizacja 12.11.2026

Nowy rejestr ma 148 indywidualnych dopasowań. Na 704 844 przyjazdach pełny DES uzyskał MAE 312,3 s, rozkład 312,4 s, a DES bez wspólnych zakłóceń 298,7 s. Nowy replay doby 6 listopada zachowuje 158 linii, 10 292 kursy i 572 obiegi. Przeliczone eksperymenty i audyt liczników są dostępne w zestawieniu poniżej.

[Aktualne porównanie modeli](POROWNANIE_MODELI_CALEJ_SIECI.md) - [pełny stan i zakres przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Archiwum wyników sprzed poprawki startów

Poniższe liczby DES dokumentują wcześniejszą wersję modelu i nie opisują nowego rejestru. Części oparte wyłącznie na GPS lub rozkładzie nie zależą od reguły startów.

Pełna doba 06.11.2026 objęła 158 aktywnych linii i 10 292 kursy w 572 blokach. Rozszerzony rejestr zawiera 146 modeli indywidualnych. Pozostałe 12 linii korzysta z parametrów grupowych z powodu zbyt małej próby (10 linii) lub braku dobrych przyjazdów treningowych (223 i 293). 99,71% to udział poprawnych przyjazdów treningowych pokrytych indywidualnymi parametrami. [Pokrycie](../benchmarks/m6-coverage.json).

W pięciu odłożonych dniach (28-30.10 i 03-04.11) sparowano 704 844 obserwacje przyjazdu z symulacją. Dla obu rejestrów użyto tych samych 10 ziaren na dobę. Średni błąd bezwzględny przyjazdu wzrósł z 319,4 do 324,1 s. Średnia z dobowych 90. percentyli bezwzględnego opóźnienia wyniosła 633,4 s w obserwacjach, 452,1 s dla rejestru bazowego i 418,6 s dla kandydata. Na czterech parach linii ze wspólnymi odcinkami średnia różnica względem obserwowanej korelacji wzrosła z 0,519 do 0,541. Dotychczasowy rejestr pozostaje bazą. [Walidacja](../benchmarks/m6-city-validation.json).

W pilotażu chronologicznym ponownie dopasowano linie 195, 301 i 610. Dodatkowa ocena na czterech dobach, rozłącznych z treningiem i pierwszym porównaniem, objęła 8 800 przyjazdów. Średni błąd spadł na 195 i 610, a wzrósł na 301 we wszystkich czterech dobach. Poprawa 90. percentyla z pierwszej oceny się nie powtórzyła. Świeża ocena na danych zbieranych od 09.11.2026 ma osobny zamrożony protokół. [Pierwsza ocena](../benchmarks/m6-chronological-pilot.json), [dodatkowa ocena](../benchmarks/m6-chronological-retro.json), [protokół przyszłej oceny](../../configs/experiments/m6_20261107/chronological-prospective.json).

Replay demonstracyjny używa istniejącego wariantu chronologicznego z minimum 1 s na odcinek i parametrów z rozszerzonego rejestru. Zawiera wszystkie 10 292 kursy. Dane punktowe zachowują czasy z wariantu użytego w walidacji sieciowej. W Unity pełny replay (524 MiB) wystartował w 25,53 s, a największe z czterech osobnych okien (185 MiB) w 12,73 s. To po jednym pomiarze startu w otwartym edytorze. [Metadane eksportu](../benchmarks/m6-city-replay.json), [pomiar w Unity](../benchmarks/m6-unity-startup.json), [instrukcja sceny](../unity/UNITY_CITY.md#des-i-porównanie-gps-z-des-dla-całego-miasta).

## Odtworzenie

Skrypty eksperymentu są w [tools/m6](../../tools/m6), a protokoły w [configs/experiments/m6_20261107](../../configs/experiments/m6_20261107). Uruchamiaj skrypty z katalogu głównego checkoutu z kodem użytym w pomiarze (`6c065567`), z jego `uv.lock` i `uv sync`. Poniżej `m6_repo` wskazuje checkout zawierający ten raport i skrypty, a `m6_out` to osobny katalog wynikowy. Skrypty wykonują symulację na pełnej sieci i weryfikują zamrożone wejścia.

Do odtworzenia potrzebne są archiwalne dane `data/raw_A` z dostawy do 07.11.2026 20:42 oraz lokalne artefakty M4: migawka `data/processed/validation/m4-scaleout-support-v1`, rejestr `data/processed/validation/m4-scaleout-v2/registries/batch-017` z sąsiednim raportem pokrycia w katalogu kolejki i `data/processed/validation/m4-city-reviewed-v1/partitions/block-graph`. Można je przenieść z lokalnego archiwum eksperymentów zespołu. Procedury tworzenia migawek i rejestrów opisuje [instrukcja M4](../model/WALIDACJA.md). Przed uruchomieniem porównaj sumy kontrolne z protokołami. Surowe dane, migawki i duże eksporty są lokalnymi wejściami i wyjściami.

```bash
m6_repo=/ścieżka/do/checkoutu-z-narzędziami-m6
m6_out="$PWD/data/processed/m6-20261107-v1"
m6_tools="$m6_repo/tools/m6"
m6_config="$m6_repo/configs/experiments/m6_20261107"

uv run python "$m6_tools/prepare_observations.py" "$m6_out"
mkdir -p "$m6_out"/{scaleout-batch-01,evaluation-v1,chronological-retro-v1}
cp "$m6_config/city.json" "$m6_out/scaleout-batch-01/protocol.json"
cp "$m6_config/city-evaluation.json" "$m6_out/evaluation-v1/protocol.json"
cp "$m6_config/chronological-retro.json" "$m6_out/chronological-retro-v1/protocol.json"

uv run python "$m6_tools/baseline.py" "$m6_out"
uv run calibrate-batch --snapshot data/processed/validation/m4-scaleout-support-v1 \
  --registry data/processed/validation/m4-scaleout-v2/registries/batch-017 \
  --routes 195 513 301 --output "$m6_out/scaleout-batch-01/batch"
uv run python "$m6_tools/publish_first_batch.py" "$m6_out"
uv run python "$m6_tools/calibrate_remaining.py" "$m6_out"
```

Kolejka wykonuje 39 partii. Ponowne wywołanie `calibrate_remaining.py` w tym samym katalogu weryfikuje ukończone raporty i wznawia przerwane partie. `M6_JOBS` ustala równoległość. Pierwszą partię można wznowić przez dodanie `--resume` do polecenia `calibrate-batch`, jeśli raport partii jeszcze nie powstał.

```bash
uv run python "$m6_tools/evaluate_city.py" "$m6_out" baseline
uv run python "$m6_tools/evaluate_city.py" "$m6_out" expanded
uv run python "$m6_tools/summarize_city.py" "$m6_out"

uv run python "$m6_tools/export_replay.py" "$m6_out"
uv run python "$m6_tools/split_replay.py" "$m6_out"
```

```bash
uv run python "$m6_tools/prepare_chronological.py" "$m6_out"
uv run calibrate-batch --snapshot data/processed/validation/m4-scaleout-support-v1 \
  --registry "$m6_out/chronological-pilot-v1/registry" \
  --routes 195 301 610 --output "$m6_out/chronological-pilot-v1/batch"
uv run python "$m6_tools/evaluate_chronological.py" "$m6_out"
uv run python "$m6_tools/evaluate_chronological_retro.py" "$m6_out"
```
