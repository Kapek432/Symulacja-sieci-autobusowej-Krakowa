# Przenoszenie DES na inne linie po korekcie startów

Sprawdziliśmy, jak DES odtwarza przyjazdy na liniach 123, 138, 139, 194, 494 i 704 bez użycia ich danych przy dopasowaniu parametrów wspólnych i grupowych. Prognozy zapisano przed lokalną kalibracją tych sześciu linii. Dzięki temu późniejsze dopasowania nie zmieniają sprawdzianu przenoszenia modelu. Nowy wariant czeka do rozkładowego początku każdego kursu i zachowuje minimum jazdy 1 s.

Ocena obejmuje 55 185 poprawnych przyjazdów z 6, 8 i 14 października 2026 r. Parametry dopasowano na 5, 7, 9, 12 i 13 października. Linie chronione nie uczestniczą w dopasowaniu wspólnym i grupowym. Model bez ich danych porównaliśmy z rozkładem oraz, osobno, z DES po lokalnym dopasowaniu na dniach treningowych. Oba warianty DES mają te same zamrożone ziarna 1501, 1502 i 1503 oraz to samo wsparcie przyjazdów GPS.

## Błąd przyjazdów

Najpierw uśredniamy trzy prognozy dla każdego przyjazdu. Z tego liczymy dobowy RMSE, następnie średnią z trzech dób z równymi wagami. To błąd średniej prognozy; nie jest średnim błędem pojedynczego losowego przebiegu. Wartości są w sekundach, mniej oznacza lepiej.

| Linia | Rozkład [s] | DES bez danych danej linii [s] | DES po lokalnym dopasowaniu [s] |
| --- | ---: | ---: | ---: |
| 123 | 254,7 | 276,9 | 273,6 |
| 138 | 345,1 | 297,1 | 367,3 |
| 139 | 395,3 | 308,4 | 268,8 |
| 194 | 415,2 | 332,1 | 310,2 |
| 494 | 393,0 | 341,9 | 299,5 |
| 704 | 488,2 | 378,9 | 434,4 |

![Błąd średniej prognozy na sześciu liniach](../figures/network-experiments/scheduled-refit-loo.png)

DES bez danych ocenianej linii miał mniejszy RMSE niż rozkład na pięciu z sześciu linii. Wyjątkiem była 123: 276,9 s wobec 254,7 s rozkładu. Po lokalnym dopasowaniu błąd zmalał względem wariantu bez danych linii na 123, 139, 194 i 494, ale wzrósł na 138 i 704. Samo dodanie lokalnych parametrów nie gwarantuje mniejszego błędu poza treningiem. Fit optymalizuje zestaw statystyk rozkładu i zależności, a nie wyłącznie RMSE przyjazdu.

## Niepewność i pozostałe miary

Dla zmiany po lokalnym dopasowaniu wykonaliśmy sparowany bootstrap całych dób, 1000 losowań. Na 139 zmiana RMSE wyniosła -39,6 s, z opisowym przedziałem 95% od -54,0 do -30,7 s. Na 138 wzrost wyniósł +70,1 s (59,9 do 84,6), a na 704 +55,5 s (36,3 do 77,7). Dla 123, 194 i 494 przedział obejmował zero. Trzy doby to mała próba; przedziały nie uwzględniają niepewności dopasowania ani zmienności sezonowej. Nie wybieramy konfiguracji do wdrożenia na podstawie tych wyników.

Pełne zestawienie obejmuje także odległość KS rozkładów opóźnienia, 95. percentyl i udział opóźnień ponad 300 s, korelację kolejnych kursów, zmienność błędu odstępu wzdłuż trasy i według godziny, nachylenie profilu trasy, rozrzut replikacji oraz pary przyjazd-odjazd na pętli. Brak skończonej korelacji przy zbyt małym wsparciu pozostaje brakiem, bez wymuszania zera. [Dobowe metryki](../benchmarks/scheduled-refit-loo-daily.csv), [agregaty i CI](../benchmarks/scheduled-refit-loo-metrics.csv), [sparowane zmiany po dopasowaniu](../benchmarks/scheduled-refit-loo-contrasts.csv). Krzywe i pary zdarzeń pozostają w niezmiennych partycjach compare obydwu uruchomień.

## Odtworzenie i kontrola pochodzenia

Prognozy przestrzenne są odczytywane z istniejącego zamrożenia, bez regenerowania. Kontrola modelu sprawdza commit global/groups, SHA migawki i SHA prognoz zapisane w configs/calib/scheduled-start-v2/loo_freeze.yaml. Model po lokalnym dopasowaniu używa końcowego rejestru 148 linii. Wspólna próba, liczby obserwacji i wynik rozkładu są sprawdzane przy publikacji. [Tożsamość źródeł i wyniki](../benchmarks/scheduled-refit-loo.json).

```bash
PYTHONPATH=data/processed/scheduled-start-refit-v1/loo-evaluation-runtime-v1/src uv run python -m krakbus.validation.cli --snapshot data/processed/scheduled-start-refit-v1/corridor-inputs --registry configs/calib/scheduled-start-v2 --output data/processed/scheduled-start-refit-v1/loo-evaluation-v1 --config configs/experiments/scheduled-start-v2/leave-line-out.yaml --stage compare --resume
PYTHONPATH=data/processed/scheduled-start-refit-v1/loo-evaluation-runtime-v1/src uv run python -m krakbus.validation.cli --snapshot data/processed/scheduled-start-refit-v1/corridor-inputs --registry configs/calib/scheduled-start-v2 --output data/processed/scheduled-start-refit-v1/loo-post-fit-v1 --config configs/experiments/scheduled-start-v2/leave-line-out-post-fit.yaml --stage compare --resume
uv run python tools/reports/publish_scheduled_loo.py
```

Do dokładnego wznowienia należy użyć wersji kodu przypiętej w run.json. Późniejsze zmiany runnerów eksperymentów zmieniają zbiorczą tożsamość runtime, mimo że nie zmieniają algorytmu oceny; dokładny runtime oceny jest w data/processed/scheduled-start-refit-v1/loo-evaluation-runtime-v1. Wznowienie audytu z tej kopii potwierdziło zgodność tożsamości.
