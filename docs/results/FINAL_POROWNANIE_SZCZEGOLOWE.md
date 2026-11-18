# Szczegółowa końcowa ocena modeli i kontrola jakości GPS

Porównaliśmy te same sześć zamrożonych modeli na ośmiu dobach TEST i tych samych 30 seedach. Uzupełniamy [główną ocenę](FINAL_TEST_MODELI.md) o zliczenie najniższych błędów linii, godziny, kierunki i części kursu. Osobno sprawdzamy wpływ par o niespójnych czasach GPS opisanych w [audycie chronologii](FINAL_AUDYT_CHRONOLOGII.md). Nie zmieniamy parametrów ani wyboru dokonanego na SELECT.

## Który model ma najniższy RMSE na liniach

Dla każdej linii łączymy błędy średnich prognoz z pięciu zwykłych dób TEST (7, 8, 9, 13, 14 listopada), nadając równą wagę każdemu przyjazdowi. RMSE liczymy z sum kwadratów i liczby przyjazdów; nie uśredniamy bez wag RMSE dni o różnych liczebnościach. W tej tabeli jednostką zliczenia jest linia. W głównym rankingu całej sieci jednostką ważenia pozostaje doba, więc oba rankingi mogą mieć inną kolejność.

Pełne wyniki sześciu wariantów ma 160 linii. Dla 135 z nich próba obejmuje co najmniej 200 przyjazdów i trzy różne zwykłe doby; pokazujemy tę kontrolę oddzielnie, bez ukrywania pozostałych linii. Liczba linii z rozkładów zwykłego TEST bez ocenialnego GPS wynosi 1. Próg remisu numerycznego wynosi 0,000001 s i nie oznacza równoważności statystycznej. Remisy dotyczą 0 linii, a różnica między dwoma najniższymi wynikami nie przekracza jednej sekundy na 35 liniach.

| Model | Samodzielnie najniższy RMSE: wszystkie linie | Wspólnie najniższy | Samodzielnie: próba >=200 i >=3 doby | Wspólnie: próba >=200 i >=3 doby |
| --- | ---: | ---: | ---: | ---: |
| Rozkład | 17 | 0 | 13 | 0 |
| Pełny DES | 11 | 0 | 9 | 0 |
| DES bez wspólnych zakłóceń | 39 | 0 | 36 | 0 |
| DES z rozciętymi obiegami | 33 | 0 | 26 | 0 |
| AR | 38 | 0 | 31 | 0 |
| Model empiryczny | 22 | 0 | 20 | 0 |

Pełny DES nie jest najdokładniejszy na większości linii. Częściej najniższy RMSE uzyskują wariant bez wspólnych zakłóceń, AR lub wariant z rozciętymi obiegami. Porównanie liczy każdą linię raz; linia z niewielką liczbą obserwacji ma tu taki sam głos jak linia z tysiącami przyjazdów, dlatego obok są wyniki dla mocniej pokrytej próby.

Wspólne zwycięstwo zliczamy przy każdym remisującym wariancie. Liczby zwycięstw są opisowe: nie dowodzą istotnej przewagi, a wielkość różnicy i liczebność każdej linii są w tabeli źródłowej.

### Przykłady sześciu wcześniej badanych linii

Tabela pokazuje RMSE średniej prognozy [s] na tych samych zwykłych dobach TEST. To przykłady z szerokiego porównania, nie cała próba.

| Linia | Rozkład | Pełny DES | Bez wspólnych zakłóceń | Rozcięte obiegi | AR | Empiryczny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 124 | 176.29 | 157.82 | 155.80 | 157.26 | 150.95 | 263.50 |
| 144 | 274.60 | 211.71 | 209.23 | 209.39 | 198.42 | 325.23 |
| 169 | 217.00 | 265.17 | 253.51 | 240.32 | 224.73 | 232.75 |
| 173 | 262.53 | 165.72 | 164.45 | 165.04 | 203.67 | 249.40 |
| 174 | 361.83 | 296.88 | 293.13 | 294.45 | 275.53 | 362.88 |
| 179 | 227.69 | 188.84 | 183.64 | 185.05 | 218.86 | 251.67 |

## Pora dnia, kierunek i położenie w kursie

![Błędy według godziny i części kursu](../figures/final-v1/test-detailed-errors.png)

Na wykresie łączymy przyjazdy zwykłych dób z równą wagą zdarzeń. Pokazujemy komórki mające co najmniej 200 przyjazdów i trzy doby; pozostałe mają jawną flagę w tabelach i nie tworzą punktu wykresu. Godzina pochodzi z planowego przyjazdu, modulo 24 h, z zachowaniem przypisania doby obsługi. Położenie to udział pozycji przystanku w pełnej sekwencji kursu, nie odległość w kilometrach; końcowy przystanek należy do przedziału 80-100%.

Przykładowo dla planowych przyjazdów o godzinie 16 pełny DES ma RMSE 298.7 s wobec 360.4 s rozkładu, a o godzinie 23 odpowiednio 206.0 s i 115.1 s. Przewaga zależy więc od pory dnia. RMSE pełnego DES wynosi 137.4 s w pierwszej piątej kursu i 288.9 s w ostatniej. Grupy różnią się jednak także składem linii, kursów i pokryciem GPS; sam wykres nie oddziela przyczyn tego wzrostu.

W tabeli `detailed-strata.csv` są też godziny, kierunki i położenia osobno dla każdej linii, z N i liczbą dni. Kierunek 0/1 jest etykietą GTFS danej linii, a nie wspólnym kierunkiem geograficznym całego miasta. Nie interpretujemy połączenia kierunków 0 różnych linii jako jazdy na północ czy do centrum. Doby nietypowe, zwykłe robocze i weekendy pozostają osobnymi grupami.

## Wrażliwość oceny na niespójną chronologię GPS

Każdy wariant otrzymuje dokładnie te same maski, wyznaczone bez patrzenia na błędy modeli. Usuwamy kolejno tylko podejrzane przyjazdy końcowe albo oba całe kursy każdej odwróconej pary. Ostatni wariant usuwa oba kursy tylko wtedy, gdy przedziały niepewności końców są rozłączne. Wartości poniżej to średnie dobowe RMSE średniej prognozy [s], tak samo jak w głównej ocenie; N jest łączną liczbą przyjazdów pięciu zwykłych dób.

| Próba | Przyjazdy N | Rozkład | Pełny DES | Bez wspólnych zakłóceń | Rozcięte obiegi | AR | Empiryczny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pełna próba | 524511 | 209.76 | 205.12 | 200.21 | 192.39 | 231.36 | 234.87 |
| Bez podejrzanych przyjazdów końcowych | 524421 | 209.24 | 204.79 | 199.85 | 192.02 | 231.16 | 234.42 |
| Bez obu kursów każdej odwróconej pary | 520961 | 209.51 | 204.95 | 200.03 | 192.17 | 230.99 | 234.66 |
| Bez obu kursów par z rozłącznymi przedziałami | 521051 | 209.59 | 205.00 | 200.08 | 192.22 | 231.01 | 234.73 |

Po wyłączeniu obu kursów odwróconych par średni dobowy RMSE pełnego DES zmienia się z 205.12 s na 204.95 s, a rozkładu z 209.76 s na 209.51 s. W tej kontroli nie zmienia się kolejność sześciu modeli według średniego dobowego RMSE. W pełnej próbie różnica pełny DES minus rozkład wynosi -4.64 s, z 95% przedziałem bootstrapu dni [-24.97; 24.63] s. Przedział obejmuje zero, więc niższy wynik punktowy nie stanowi mocnego potwierdzenia przewagi między dniami.

Przedziały różnicy pełny DES minus rozkład w każdej próbie są w tabeli `detailed-quality-intervals.csv`: 5000 losowań całych sparowanych dób, seed 69008. Zmiana zbioru ocenianych przyjazdów nie jest zmianą modelu. Stabilność tej oceny po odrzuceniu kursów nie dowodzi, że ponownie dopasowane parametry byłyby identyczne. W CALIB również występują te przypadki; [audyt](FINAL_AUDYT_CHRONOLOGII.md) podaje przecięcie z rzeczywistym wsparciem funkcji celu.

## Odtwarzalność i zakres

Każda doba odtwarza n/MAE/RMSE/bias dla wszystkich linii, sześciu modeli, 30 replikacji i średnich prognoz głównego TEST do 1e-6 s. Wyniki po godzinach i kierunkach są dodatkowymi analizami znanych już dób TEST, a nie nowym testem niezależnym od wcześniejszych wyników. Nie używają rzeczywistego wcześniejszego opóźnienia do aktualizacji prognozy AR; wszystkie prognozy są bez ocenianego GPS na wejściu modelu.

Polecenia: `uv run python tools/calibration/run_final_detailed.py --jobs 2` i `uv run python tools/reports/publish_final_detailed.py`. Dane lokalne: `data/processed/final-v1/comparison-detailed-test-v1`. [Warstwy i liczebności](../benchmarks/final-v1/detailed-strata.csv), [ranking każdej linii](../benchmarks/final-v1/detailed-line-ranks.csv), [zliczenie zwycięstw](../benchmarks/final-v1/detailed-wins.csv), [analiza jakości](../benchmarks/final-v1/detailed-quality.csv), [przedziały różnic](../benchmarks/final-v1/detailed-quality-intervals.csv), [odtworzenie głównego TEST](../benchmarks/final-v1/detailed-reproduction.csv), [statusy GPS](../benchmarks/final-v1/detailed-coverage.csv), [manifest publikacji](../benchmarks/final-v1/detailed-sources.json).
