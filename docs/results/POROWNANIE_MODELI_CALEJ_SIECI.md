# Porównanie modeli przyjazdów w całej sieci

Po poprawieniu początków kursów ponownie dopasowaliśmy DES i oceniliśmy go na **704 844 przyjazdach GPS na 151 liniach**, z 28-30 października i 3-4 listopada 2026 r. Każdy kurs DES rusza najwcześniej o godzinie rozkładowej, także jako następca poprzedniego kursu pojazdu. Na przystankach pośrednich nie dodaliśmy czekania do rozkładu.

Parametry wspólne, grupowe i indywidualne dopasowaliśmy wyłącznie na 5, 7, 9, 12 i 13 października. Nowy rejestr ma 148 indywidualnych dopasowań, obejmujących 99,94% z 694 572 poprawnych przyjazdów treningowych. Dziesięć linii ze zbyt małą próbą oraz dwie bez poprawnych przyjazdów treningowych korzystają z nowych parametrów grupowych. Liczba 148 dotyczy rejestru treningowego, a 151 linii obecnych w próbie oceny. [Pokrycie i pochodzenie](../benchmarks/scheduled-refit-coverage.json).

AR i model empiryczny ponownie dopasowaliśmy na tych samych pięciu dniach, z minimum 30 obserwacji dla puli lokalnej. Każdy model oceniliśmy na tych samych obserwowanych przyjazdach. DES używa minimum 1 s jazdy na odcinku i dziesięciu ustalonych ziaren na dobę. Pełny DES i wariant bez wspólnych zakłóceń różnią się tylko składnikiem wspólnym dla pojazdów na odcinku; pozostałe parametry i losowania są takie same. Nie wybieraliśmy konfiguracji na podstawie tych dni oceny.

## Błąd przyjazdów i duże odchylenia

| Wariant | MAE względem GPS [s] | RMSE względem GPS [s] | 90. percentyl odchylenia od planu [s] |
| --- | ---: | ---: | ---: |
| Rozkład | 312,4 | 1355,4 | 0,0 |
| AR | 324,4 | 1366,0 | 599,9 |
| Model empiryczny | 389,6 | 1387,7 | 481,3 |
| Pełny DES | 312,3 | 1353,0 | 456,3 |
| DES bez wspólnych zakłóceń | 298,7 | 1350,1 | 412,5 |
| Obserwacje GPS | - | - | 633,4 |

Najmniejszy MAE w tej próbie miał **DES bez wspólnych zakłóceń (298,7 s)**, o **13,8 s mniej** niż rozkład. Pełny DES uzyskał **312,3 s**, a rozkład **312,4 s**, więc ich średnie błędy były praktycznie takie same. Opisowy przedział 95% różnicy pełnego DES względem rozkładu wyniósł od -12,0 do +13,5 s. Dla wariantu bez wspólnych zakłóceń wyniósł od -25,0 do -1,5 s. Przedziały opisują pięć badanych dób. Skalę dużych odchyleń najbliżej GPS odtworzył AR (599,9 s wobec 633,4 s w GPS); oba warianty DES ją zaniżały. Wyniki przeliczymy po zamrożeniu końcowego zestawu danych.

![Błędy przyjazdów względem GPS i skala dużych odchyleń od planu](../figures/m6/scheduled-refit-models.png)

Dla każdego przebiegu liczymy MAE i średni kwadrat błędu. Uśredniamy je po ziarnach, a doby ważymy liczbą obserwowanych przyjazdów. RMSE jest pierwiastkiem z tak zagregowanego średniego kwadratu błędu. Dla dużych odchyleń od planu liczymy osobno 90. percentyl w każdej replikacji i dobie, po czym uśredniamy po ziarnach i po dobach z równymi wagami. Przedziały różnic MAE powstały z 5000 losowań całych dób, z zachowaniem sparowania wariantów. Nie opisują stabilności sezonowej ani niepewności samej kalibracji. Na korytarzu stosujemy inną miarę: RMSE średniej prognozy z replikacji, uśredniony po dobach.

## Sama reguła a ponowne dopasowanie

Przy wcześniejszych parametrach samo dodanie czekania obniżyło MAE z 320,8 do 307,5 s. Po ponownym dopasowaniu MAE wyniósł 312,3 s, czyli był o 4,9 s wyższy niż po samej korekcie reguły. Opisowy przedział różnicy wyniósł od +3,6 do +6,1 s. Nowe dopasowanie poprawiło zgodność z celem treningowym dla poszczególnych linii, ale nie przełożyło się na mniejszy MAE na odłożonych dniach. Cel kalibracji uwzględnia rozkłady i zależności czasowe, dlatego nie gwarantuje minimalnego błędu pojedynczego przyjazdu.

We wszystkich 514 370 początkach kursów z dziesięciu powtórzeń pięciu dób nowy pełny DES oraz wariant bez wspólnych zakłóceń nie miały ani jednego odjazdu przed czasem. To liczba startów w powtarzanych symulacjach, a nie niezależnych obserwacji GPS. [Osobna kontrola samej reguły](PRZELICZENIE_STARTOW_DES.md#kontrola-samej-reguły-startu---ukończone-porównanie).

[Agregaty, wyniki dobowe, starty i tożsamość źródeł](../benchmarks/scheduled-refit-models.json) · [Błędy każdej linii](../benchmarks/scheduled-refit-models-routes.csv). Starsze agregaty `m6-model-comparison*.json/csv` pozostają zapisem poprzedniej wersji, a nie wynikiem nowego modelu.

## Stabilność losowań

Osobne przeliczenie 301 na 30 ziarnach ujawniło skrajne losowanie z ciężkiego ogona dopasowanego rozkładu t-Studenta. Znacznie zwiększyło średnie błędy w tym eksperymencie. Obecne porównanie całej sieci opisuje pięć dni i ustalone dziesięć ziaren; jego przedziały po dniach nie obejmują pełnej zmienności Monte Carlo ani niepewności dopasowania. [Szczegóły i ograniczenia](PRZELICZENIE_301.md).

## Odtworzenie

```bash
PYTHONPATH=data/processed/scheduled-start-refit-v1/evaluation-runtime/src uv run python data/processed/scheduled-start-refit-v1/evaluation-runtime/tools/m6/evaluate_scheduled_refit.py --root data/processed/scheduled-start-refit-v1 --m6 data/processed/m6-20261107-v1
uv run python tools/reports/render_scheduled_refit.py
```

Ocena ma osobne partycje i manifest w `data/processed/scheduled-start-refit-v1/model-comparison-v1`. Ukończone kontrole starszych parametrów są ponownie używane dopiero po sprawdzeniu ich wejść i silników. Do dokładnego wznowienia zachowano `evaluation-runtime/` z kopią kodu i konfiguracji; ustaw `PYTHONPATH` na jego `src` i uruchom jego kopię skryptu. Zmiana tożsamości danych, rejestru lub kodu przy wznowieniu jest odrzucana.
