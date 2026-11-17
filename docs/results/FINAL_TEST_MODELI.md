# Końcowa ocena modeli na TEST

Po wyborze konfiguracji DES na SELECT oceniliśmy zamrożony model na pięciu zwykłych dobach TEST: 7, 8, 9, 13 i 14 listopada 2026 r. Próba obejmuje 524 511 poprawnych przyjazdów GPS. Dni 9 i 13 listopada są zwykłymi dniami roboczymi, a 7, 8 i 14 listopada weekendami. Doby 10-12 listopada tworzą osobną kohortę nietypową. W każdym wariancie i dobie użyliśmy 30 replikacji oraz identycznych kluczy przyjazdów GPS.

Podstawową prognozą jest średnia opóźnienia danego przyjazdu po 30 replikacjach. RMSE i MAE obliczamy z błędów tych średnich. W obrębie doby każde zdarzenie ma równą wagę, a w wyniku całej kohorty każda doba waży tyle samo. Tabele dobowych replikacji pozwalają również ocenić błędy losowych przebiegów.

![Porównanie błędów na TEST](../figures/final-v1/test-model-comparison.png)

| Model | Średni dobowy RMSE [s] | Średni dobowy MAE [s] |
| --- | ---: | ---: |
| DES z rozciętymi obiegami | 192,39 | 125,81 |
| DES bez wspólnych zakłóceń | 200,21 | 131,67 |
| Pełny DES | 205,12 | 136,58 |
| Rozkład | 209,76 | 132,79 |
| AR | 231,36 | 174,97 |
| Model empiryczny | 234,87 | 157,03 |

## Wyniki według rodzaju dnia

| Rodzaj dnia | Model | Doby | Przyjazdy | RMSE [s] | MAE [s] |
| --- | --- | ---: | ---: | ---: | ---: |
| Zwykłe dni robocze | DES z rozciętymi obiegami | 2 | 283573 | 218,48 | 139,99 |
| Zwykłe dni robocze | DES bez wspólnych zakłóceń | 2 | 283573 | 223,66 | 144,24 |
| Zwykłe dni robocze | Pełny DES | 2 | 283573 | 226,37 | 147,68 |
| Zwykłe dni robocze | AR | 2 | 283573 | 231,40 | 171,16 |
| Zwykłe dni robocze | Rozkład | 2 | 283573 | 249,10 | 159,00 |
| Zwykłe dni robocze | Model empiryczny | 2 | 283573 | 250,33 | 168,74 |
| Weekendy | DES z rozciętymi obiegami | 3 | 240938 | 175,00 | 116,35 |
| Weekendy | Rozkład | 3 | 240938 | 183,53 | 115,31 |
| Weekendy | DES bez wspólnych zakłóceń | 3 | 240938 | 184,57 | 123,30 |
| Weekendy | Pełny DES | 3 | 240938 | 190,96 | 129,17 |
| Weekendy | Model empiryczny | 3 | 240938 | 224,57 | 149,21 |
| Weekendy | AR | 3 | 240938 | 231,33 | 177,52 |
| Doby nietypowe | DES z rozciętymi obiegami | 3 | 345485 | 239,56 | 150,65 |
| Doby nietypowe | DES bez wspólnych zakłóceń | 3 | 345485 | 244,22 | 155,74 |
| Doby nietypowe | Pełny DES | 3 | 345485 | 246,94 | 159,31 |
| Doby nietypowe | AR | 3 | 345485 | 261,64 | 189,23 |
| Doby nietypowe | Rozkład | 3 | 345485 | 264,30 | 162,53 |
| Doby nietypowe | Model empiryczny | 3 | 345485 | 281,32 | 183,01 |

## Odczyt wyniku

Wybrany na SELECT pełny DES osiągnął RMSE 205,12 s i MAE 136,58 s na zwykłych dobach TEST. RMSE DES jest o 2,21% niższy od RMSE rozkładu. Różnica RMSE DES minus AR wynosi -26,24 s.

Zwykłe dni robocze: RMSE pełnego DES wyniósł 226,37 s, a rozkładu 249,10 s. MAE wyniósł odpowiednio 147,68 s i 159,00 s.

Weekendy: RMSE pełnego DES wyniósł 190,96 s, a rozkładu 183,53 s. MAE wyniósł odpowiednio 129,17 s i 115,31 s.

Doby nietypowe: RMSE pełnego DES wyniósł 246,94 s, a rozkładu 264,30 s. MAE wyniósł odpowiednio 159,31 s i 162,53 s.

Wariant z rozciętymi obiegami uzyskał na zwykłym TEST RMSE 192,39 s. Ten wynik pokazuje, że przekazywanie opóźnień między kursami w ocenianej konfiguracji podnosiło błąd średniej prognozy. Pełny DES pozostaje wariantem wybranym wcześniej na SELECT. Wynik ablacji jest częścią oceny mechanizmów modelu.

Pełny DES ma wyższy MAE od rozkładu w połączonej grupie zwykłych dni (136,58 s wobec 132,79 s). Niższy RMSE i wyższy MAE opisują różne własności błędu: RMSE silniej uwzględnia duże odchylenia.

Próba obejmuje dwa zwykłe dni robocze i trzy weekendowe. Wyniki opisują te obserwowane doby. Porównanie linii waży wszystkie zdarzenia zwykłego TEST jednakowo; liczba zwycięstw modeli według tej miary może różnić się od rankingu z równą wagą dób.

Model i decyzję utrwalono przed otwarciem TEST w migawce o SHA `f5baa77e7f160d2d9a6b39a1ca4699e8f62867cf410b8093eaba7110df0a7189`. Wariant DES został wybrany z porównania pełnego DES i wariantu bez wspólnych zakłóceń na SELECT. Ocena TEST użyła także AR, modelu empirycznego, rozkładu i wariantu z rozciętymi obiegami.

[Tabele i sumy kontrolne](../benchmarks/final-v1/test-complete.json), [metryki kohort](../benchmarks/final-v1/test-metrics.csv), [RMSE według linii](../benchmarks/final-v1/test-line-rmse.csv), [zliczenie najniższych RMSE](../benchmarks/final-v1/test-line-winners.csv).

Odtworzenie publikacji: `uv run python tools/reports/publish_final_test.py`.
