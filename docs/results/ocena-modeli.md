# Dokładność modeli na danych GPS

Czy DES daje organizatorowi lepszy punkt odniesienia niż rozkład, gdy chce sprawdzić skutki zmiany oferty? Porównaliśmy prognozy i czasy z rozkładu dla tych samych przyjazdów GPS. Na dziesięciu zwykłych dobach TEST od 7 do 19 listopada 2026 r. oceniliśmy **1 157 284 przyjazdy**. Trzy nietypowe doby 10-12 listopada są w tabelach jako osobna grupa. [Podział danych](../data/zamrozenie.md)

Dla modeli losowych najpierw uśredniliśmy 30 realizacji każdego przyjazdu. Następnie dla każdej doby policzyliśmy MAE, czyli średni błąd bezwzględny, oraz RMSE, który mocniej uwzględnia duże błędy. W podsumowaniu całej sieci każda doba ma równą wagę.

| Model | RMSE [s] | MAE [s] |
| --- | ---: | ---: |
| DES z rozciętymi obiegami | 229,09 | 145,74 |
| DES bez wspólnych zakłóceń | 233,14 | 149,56 |
| Pełny DES | 235,93 | 153,31 |
| AR | 247,74 | 181,52 |
| Rozkład | 257,22 | 162,39 |
| Model empiryczny | 271,43 | 179,77 |

![Porównanie błędów w grupach dób](../figures/final-v1/test-model-comparison.png)

Pełny DES miał na zwykłym TEST RMSE o 21,29 s niższy od rozkładu. Przedział 95% dla różnicy wyniósł od -43,28 do 4,46 s po losowaniu całych dób. W dni robocze RMSE pełnego DES i rozkładu wyniósł odpowiednio 266,53 i 312,71 s, a w weekendy 190,03 i 173,99 s. Zysk zależy więc od rodzaju dnia i miary. W panelu można wybrać konkretną linię lub dzień. [Metryki według grup dni](../benchmarks/final-v1/test-metrics.csv), [wyniki według linii](../benchmarks/final-v1/test-line-rmse.csv), [przedziały i maski jakości](../benchmarks/final-v1/detailed-quality-intervals.csv)

## Co daje pełny model

Rozcięcie obiegów usuwa przekazywanie opóźnienia między kursami tego samego autobusu, zachowując wspólne zakłócenia między pojazdami na odcinku. Wariant ten miał najniższe RMSE średniej prognozy na zwykłym TEST. Pełny DES wybrany wcześniej na SELECT pozwala śledzić skutek utrudnienia w kolejnych kursach, więc służy do eksperymentów ze zmianą obiegów i zakłóceniami.

Dodatkowa diagnostyka 390 par linii pokazała, że pełny DES zawyża siłę wspólnych zmian opóźnienia. Po odjęciu profilu CALIB średnia korelacja wyniosła 0,326 w GPS, 0,753 w pełnym DES i 0,437 po wyłączeniu wspólnego składnika. Wynik pomaga ocenić, jak wrażliwy jest wniosek o skutkach dla kilku linii naraz. [Tabela korelacji](../benchmarks/final-v1/shared-summary.csv)

## Przenoszenie parametrów na inne linie

Sześć linii odłożono przed dopasowaniem warstw wspólnej i grupowej. Na 139 095 przyjazdach tych linii w zwykłym TEST średni RMSE wyniósł 250,3 s dla parametrów przeniesionych, 242,3 s po indywidualnym dopasowaniu i 260,8 s dla rozkładu. Indywidualne dopasowanie wygrało na czterech liniach. Różnica RMSE (dopasowanie lokalne minus transfer) wyniosła -8,0 s. Przedział 95% od -18,2 do +1,3 s obejmuje zero. To wynik dla wybranych linii i dni. [Wyniki według linii](../benchmarks/final-v1/spatial-line.csv), [porównania sparowane](../benchmarks/final-v1/spatial-paired-differences.csv)

## Rozrzut, duże odchylenia i stabilność

W [kontroli przenoszenia opóźnień](kontrole-test.md) przy przerwie od 10 do poniżej 15 min i przyjeździe spóźnionym o co najmniej 10 min następny odjazd był spóźniony o co najmniej 2 min w 44,64% par GPS i 67,94% par pełnego DES. Symulacja rzadziej osiągała próg spóźnienia przyjazdu.

Do oceny dużych opóźnień użyliśmy rozkładów pojedynczych realizacji. W zwykłym TEST średni dobowy 90. percentyl bezwzględnego odchylenia od rozkładu wyniósł 441,3 s w pełnym DES i 388,7 s w GPS. Dla 99. percentyla było to odpowiednio 855,9 i 964,5 s. Osobna próba Monte Carlo na trzech dobach pokazała, że średnie z podstawowych 30 realizacji różniły się od średniej z 1000 dodatkowych realizacji o około 21-23 s według MAE. Jest to miara zmienności losowań. W diagnostyce kalibracji najlepszą wartość funkcji celu uzyskano w ostatniej ćwiartce budżetu na 99 ze 155 linii, co wskazuje, że wartość celu mogła jeszcze maleć. [Rozkłady opóźnień](../benchmarks/final-v1/distributions-summary.csv), [stabilność losowań](../benchmarks/final-v1/mc-stability-daily.csv), [historie dopasowania](../benchmarks/final-v1/fit-selected-histories.csv)

[Odtworzenie tabel i wykresów](../../README.md#odtworzenie-końcowych-wyników)
