# Porównanie modeli przyjazdów w całej sieci

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Rozszerzone porównanie obejmuje dni robocze 28-30 października oraz 3-4 listopada 2026 r. Wykorzystaliśmy rejestr 146 indywidualnych dopasowań, wcześniej przygotowany dla całej sieci. Pokrywa on 99,71% poprawnych przyjazdów treningowych na liniach aktywnych w dobie referencyjnej 6 listopada. W próbie walidacyjnej własne parametry miały 143 z 151 linii, czyli 701 433 z 704 844 przyjazdów. W starszym rejestrze własne parametry miało 27 linii i 348 460 przyjazdów. Oba rejestry uruchomiliśmy w tym samym silniku chronologicznym. [Pochodzenie rejestrów i pokrycie](WYNIKI_M6.md)

AR i model empiryczny dopasowaliśmy na dniach 5, 7, 9, 12 i 13 października, czyli na tej samej migawce treningowej, z której pochodzą rejestry DES. Minimalne wsparcie puli lokalnej wynosiło 30 obserwacji. Każdy wariant oceniliśmy na tych samych poprawnych przyjazdach i czasach rozkładowych w obrębie doby. Oba rejestry i oba warianty rozszerzonego DES używają minimum 1 s jazdy na odcinku i po dziesięć ziaren na dobę. Pełny i uproszczony DES różnią się tylko wspólnym składnikiem zakłóceń na odcinku.

Dla każdego przebiegu liczymy MAE i średni kwadrat błędu. Uśredniamy te miary po ziarnach, a przy łączeniu dób ważymy je liczbą przyjazdów. Z zagregowanego średniego kwadratu błędu obliczamy RMSE. Wyniki korytarza w starszej tabeli używają RMSE średniej prognozy z replikacji i osobnych dni. Dla skali dużych odchyleń od planu liczymy 90. percentyl wartości bezwzględnych w każdej replikacji, po czym uśredniamy go po ziarnach i po dobach z równymi wagami. Opisowe przedziały 95% różnicy MAE względem rozkładu uzyskaliśmy z 5000 losowań całych dób z powtórzeniami, zachowując sparowanie modeli. Obejmują zmienność w pięciu dostępnych dobach roboczych.

[Agregaty, liczebności i MAE według dób](../benchmarks/m6-model-comparison.json) · [MAE i RMSE dla każdej linii](../benchmarks/m6-model-comparison-routes.csv) · [Porównanie graficzne](../figures/m6/model-comparison.png)

## Odtworzenie

Wymagane wejścia są takie same jak w [ocenie całej sieci](WYNIKI_M6.md#odtworzenie). Skrypt sprawdza sumy migawek, rejestrów i plików wejściowych. Gotowe partycje dobowe można wznowić tym samym poleceniem. W lokalnym katalogu wynikowym `routes.json` zawiera MAE, RMSE i liczebność osobno dla każdej linii.

```sh
uv run python tools/m6/evaluate_model_comparison.py \
  --static data/raw_A/static \
  --m6 data/processed/m6-20261107-v1 \
  --out data/processed/model-comparison-v1

uv run python tools/m6/summarize_model_comparison.py \
  data/processed/model-comparison-v1 docs/benchmarks/m6-model-comparison.json \
  --figure docs/figures/m6/model-comparison.png \
  --routes docs/benchmarks/m6-model-comparison-routes.csv
```
