# Końcowa ocena modeli na TEST

Po wyborze konfiguracji DES na SELECT oceniliśmy zamrożony model na 10 zwykłych dobach TEST (2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14, 2026-11-15, 2026-11-16, 2026-11-17, 2026-11-18, 2026-11-19). Próba obejmuje 1 157 284 poprawnych przyjazdów GPS. Osobną grupę dób nietypowych tworzą 2026-11-10, 2026-11-11, 2026-11-12. W każdym wariancie i dobie użyliśmy 30 replikacji oraz identycznych kluczy przyjazdów GPS.

Podstawową prognozą jest średnia opóźnienia danego przyjazdu po 30 replikacjach. RMSE i MAE obliczamy z błędów tych średnich. W obrębie doby każde zdarzenie ma równą wagę, a w wyniku całej kohorty każda doba waży tyle samo. Tabele dobowych replikacji pozwalają również ocenić błędy losowych przebiegów.

![Porównanie błędów na TEST](../figures/final-v1/test-model-comparison.png)

| Model | Średni dobowy RMSE [s] | Średni dobowy MAE [s] |
| --- | ---: | ---: |
| DES z rozciętymi obiegami | 229,09 | 145,74 |
| DES bez wspólnych zakłóceń | 233,14 | 149,56 |
| Pełny DES | 235,93 | 153,31 |
| AR | 247,74 | 181,52 |
| Rozkład | 257,22 | 162,39 |
| Model empiryczny | 271,43 | 179,77 |

## Wyniki według rodzaju dnia

| Rodzaj dnia | Model | Doby | Przyjazdy | RMSE [s] | MAE [s] |
| --- | --- | ---: | ---: | ---: | ---: |
| Zwykłe dni robocze | AR | 6 | 841327 | 256,47 | 182,01 |
| Zwykłe dni robocze | Pełny DES | 6 | 841327 | 266,53 | 169,23 |
| Zwykłe dni robocze | DES bez wspólnych zakłóceń | 6 | 841327 | 266,62 | 167,28 |
| Zwykłe dni robocze | DES z rozciętymi obiegami | 6 | 841327 | 266,77 | 165,72 |
| Zwykłe dni robocze | Model empiryczny | 6 | 841327 | 307,20 | 203,38 |
| Zwykłe dni robocze | Rozkład | 6 | 841327 | 312,71 | 198,21 |
| Weekendy | DES z rozciętymi obiegami | 4 | 315957 | 172,59 | 115,77 |
| Weekendy | Rozkład | 4 | 315957 | 173,99 | 108,65 |
| Weekendy | DES bez wspólnych zakłóceń | 4 | 315957 | 182,91 | 122,98 |
| Weekendy | Pełny DES | 4 | 315957 | 190,03 | 129,42 |
| Weekendy | Model empiryczny | 4 | 315957 | 217,76 | 144,35 |
| Weekendy | AR | 4 | 315957 | 234,65 | 180,78 |
| Doby nietypowe | DES z rozciętymi obiegami | 3 | 345485 | 239,56 | 150,65 |
| Doby nietypowe | DES bez wspólnych zakłóceń | 3 | 345485 | 244,22 | 155,74 |
| Doby nietypowe | Pełny DES | 3 | 345485 | 246,94 | 159,31 |
| Doby nietypowe | AR | 3 | 345485 | 261,64 | 189,23 |
| Doby nietypowe | Rozkład | 3 | 345485 | 264,30 | 162,53 |
| Doby nietypowe | Model empiryczny | 3 | 345485 | 281,32 | 183,01 |

## Odczyt wyniku

Wybrany na SELECT pełny DES osiągnął RMSE 235,93 s i MAE 153,31 s na zwykłych dobach TEST. RMSE DES jest o 8,28% niższy od RMSE rozkładu. Różnica RMSE DES minus AR wynosi -11,81 s.

Zwykłe dni robocze: RMSE pełnego DES wyniósł 266,53 s, a rozkładu 312,71 s. MAE wyniósł odpowiednio 169,23 s i 198,21 s.

Weekendy: RMSE pełnego DES wyniósł 190,03 s, a rozkładu 173,99 s. MAE wyniósł odpowiednio 129,42 s i 108,65 s.

Doby nietypowe: RMSE pełnego DES wyniósł 246,94 s, a rozkładu 264,30 s. MAE wyniósł odpowiednio 159,31 s i 162,53 s.

Wariant z rozciętymi obiegami uzyskał na zwykłym TEST RMSE 229,09 s. Porównanie z pełnym DES pozwala ocenić wpływ przekazywania opóźnień na błąd średniej prognozy. Pełny DES pozostaje wariantem wybranym wcześniej na SELECT. Wynik ablacji jest częścią oceny mechanizmów modelu.

MAE pełnego DES i rozkładu w zwykłych dniach wynosi odpowiednio 153,31 s i 162,39 s. RMSE silniej uwzględnia duże odchylenia.

Próba obejmuje 6 zwykłych dni roboczych i 4 weekendowych. Wyniki opisują te obserwowane doby. Porównanie linii waży wszystkie zdarzenia zwykłego TEST jednakowo; liczba zwycięstw modeli według tej miary może różnić się od rankingu z równą wagą dób.

Model i decyzję utrwalono przed otwarciem TEST w migawce o SHA `f5baa77e7f160d2d9a6b39a1ca4699e8f62867cf410b8093eaba7110df0a7189`. Wariant DES został wybrany z porównania pełnego DES i wariantu bez wspólnych zakłóceń na SELECT. Ocena TEST użyła także AR, modelu empirycznego, rozkładu i wariantu z rozciętymi obiegami.

[Tabele i sumy kontrolne](../benchmarks/final-v1/test-complete.json), [metryki kohort](../benchmarks/final-v1/test-metrics.csv), [RMSE według linii](../benchmarks/final-v1/test-line-rmse.csv), [zliczenie najniższych RMSE](../benchmarks/final-v1/test-line-winners.csv).

[Odtworzenie publikacji końcowej](../../README.md#odtworzenie-końcowych-wyników).
