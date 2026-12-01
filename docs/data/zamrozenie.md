# Dane do kalibracji, wyboru i oceny modelu

Rozdzieliliśmy doby obsługi przed oceną wyników. CALIB służył do dopasowania parametrów, SELECT do wyboru konfiguracji DES, a TEST do porównania zamrożonego modelu z GPS oraz przeprowadzenia scenariuszy.

| Zbiór | Zwykłe dni robocze | Weekendy | Doby nietypowe, osobna grupa | Zakres |
| --- | ---: | ---: | ---: | --- |
| CALIB | 14 | 5 | 1 | Zwykłe doby 5-24 października bez 23 października |
| SELECT | 9 | 0 | 3 | Zwykłe doby 26-30 października i 3-6 listopada |
| TEST | 6 | 4 | 3 | Zwykłe doby 7-9 i 13-19 listopada oraz nietypowe 10-12 listopada |

Kwalifikacja uwzględniała luki w rejestrowaniu, liczbę zdarzeń, dostępność rozkładu i pokrycie po północy. Potrzeba danych do 04:00 czasu lokalnego kolejnego dnia. Doby wokół święta 11 listopada oceniliśmy osobno. Niedzielę 25 października, kiedy zegar cofnięto o godzinę, oznaczyliśmy jako nietypową w CALIB. Źródłowe raporty są zapisane z czasem UTC, a kursy dobieramy według lokalnej doby obsługi.

Dodatkowe archiwum uzupełniło TEST o pięć dób od 15 do 19 listopada. Dobę 20 listopada wyłączyliśmy z powodu 36-minutowej luki i braku pełnego pokrycia nocnego. Parametry i decyzja SELECT po rozszerzeniu zachowały tę samą wersję. [Kwalifikacja dodatkowych dób](../benchmarks/final-v1/test-extension-coverage.json)

## Migawki i odtwarzanie

- `data/processed/final-v1/` zawiera zamrożone dane podstawowe i zapisane przebiegi analiz o stałym zakresie. `data/processed/final-v1-extended-test/` zawiera pełny TEST.
- [Manifest danych](../benchmarks/final-v1/data-freeze.json), [rejestr kwalifikacji](../benchmarks/final-v1/day-cohorts.csv) i [podział pierwotnej migawki](../../configs/final/v1/split.yaml) dokumentują przygotowanie wejść.
- [Decyzja SELECT](../../configs/final/v1/selected-model.yaml) wskazuje konfigurację i źródła użyte w końcowej ocenie.

Sprawdzenie obu migawek i odtworzenie tabel oraz wykresów opisuje [instrukcja odtwarzania](../../README.md#odtworzenie-końcowych-wyników). Jeżeli przygotowujesz od początku źródła, obserwacje i wejścia treningowe według protokołu bazowego, wykonaj poniższą sekwencję z katalogu głównego. Polecenia wymagają archiwum loggera i rozkładów. Zmiana źródeł lub podziału wymaga osobnego identyfikatora migawki.

~~~bash
uv run --frozen python tools/calibration/run_final_freeze.py --phase sources
uv run --frozen build-events --config configs/final/v1/observations.yaml
uv run --frozen python tools/calibration/run_final_freeze.py --phase split
uv run --frozen python tools/calibration/run_final_freeze.py --phase training
~~~
