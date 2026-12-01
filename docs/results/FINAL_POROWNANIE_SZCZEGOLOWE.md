# Szczegółowa końcowa ocena modeli i kontrola jakości GPS

Porównaliśmy te same sześć zamrożonych modeli na 13 dobach TEST i tych samych 30 seedach. Uzupełniamy [główną ocenę](FINAL_TEST_MODELI.md) o zliczenie najniższych błędów linii, godziny, kierunki i części kursu. Osobno sprawdzamy wpływ par o niespójnych czasach GPS opisanych w [audycie chronologii](FINAL_AUDYT_CHRONOLOGII.md). Nie zmieniamy parametrów ani wyboru dokonanego na SELECT.

## Który model ma najniższy RMSE na liniach

Dla każdej linii łączymy błędy średnich prognoz ze zwykłych dób TEST (2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14, 2026-11-15, 2026-11-16, 2026-11-17, 2026-11-18, 2026-11-19), nadając równą wagę każdemu przyjazdowi. RMSE liczymy z sum kwadratów i liczby przyjazdów; nie uśredniamy bez wag RMSE dni o różnych liczebnościach. W tej tabeli jednostką zliczenia jest linia. W głównym rankingu całej sieci jednostką ważenia pozostaje doba, więc oba rankingi mogą mieć inną kolejność.

Pełne wyniki sześciu wariantów ma 160 linii. Dla 152 z nich próba obejmuje co najmniej 200 przyjazdów i trzy różne zwykłe doby; pokazujemy tę kontrolę oddzielnie, bez ukrywania pozostałych linii. Liczba linii z rozkładów zwykłego TEST bez ocenialnego GPS wynosi 1. Próg remisu numerycznego wynosi 0,000001 s i nie oznacza równoważności statystycznej. Remisy dotyczą 0 linii, a różnica między dwoma najniższymi wynikami nie przekracza jednej sekundy na 42 liniach.

| Model | Samodzielnie najniższy RMSE: wszystkie linie | Wspólnie najniższy | Samodzielnie: próba >=200 i >=3 doby | Wspólnie: próba >=200 i >=3 doby |
| --- | ---: | ---: | ---: | ---: |
| Rozkład | 9 | 0 | 6 | 0 |
| Pełny DES | 19 | 0 | 18 | 0 |
| DES bez wspólnych zakłóceń | 27 | 0 | 27 | 0 |
| DES z rozciętymi obiegami | 28 | 0 | 24 | 0 |
| AR | 60 | 0 | 60 | 0 |
| Model empiryczny | 17 | 0 | 17 | 0 |

Pełny DES nie jest najdokładniejszy na większości linii. Częściej najniższy RMSE uzyskują wariant bez wspólnych zakłóceń, AR lub wariant z rozciętymi obiegami. Porównanie liczy każdą linię raz; linia z niewielką liczbą obserwacji ma tu taki sam głos jak linia z tysiącami przyjazdów, dlatego obok są wyniki dla mocniej pokrytej próby.

Wspólne zwycięstwo zliczamy przy każdym remisującym wariancie. Liczby zwycięstw są opisowe: nie dowodzą istotnej przewagi, a wielkość różnicy i liczebność każdej linii są w tabeli źródłowej.

### Przykłady sześciu wcześniej badanych linii

Tabela pokazuje RMSE średniej prognozy [s] na tych samych zwykłych dobach TEST. To przykłady z szerokiego porównania, nie cała próba.

| Linia | Rozkład | Pełny DES | Bez wspólnych zakłóceń | Rozcięte obiegi | AR | Empiryczny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 124 | 217.30 | 195.08 | 193.42 | 194.35 | 169.61 | 295.73 |
| 144 | 336.49 | 250.91 | 249.99 | 254.30 | 242.14 | 380.66 |
| 169 | 285.70 | 296.15 | 289.94 | 279.65 | 231.02 | 297.03 |
| 173 | 377.90 | 247.22 | 249.36 | 266.99 | 287.48 | 359.51 |
| 174 | 405.19 | 342.79 | 342.18 | 341.34 | 307.71 | 392.89 |
| 179 | 302.38 | 236.45 | 235.27 | 236.56 | 240.39 | 322.93 |

## Pora dnia, kierunek i położenie w kursie

![Błędy według godziny i części kursu](../figures/final-v1/test-detailed-errors.png)

Na wykresie łączymy przyjazdy zwykłych dób z równą wagą zdarzeń. Pokazujemy komórki mające co najmniej 200 przyjazdów i trzy doby; pozostałe mają jawną flagę w tabelach i nie tworzą punktu wykresu. Godzina pochodzi z planowego przyjazdu, modulo 24 h, z zachowaniem przypisania doby obsługi. Położenie to udział pozycji przystanku w pełnej sekwencji kursu, nie odległość w kilometrach; końcowy przystanek należy do przedziału 80-100%.

Przykładowo dla planowych przyjazdów o godzinie 16 pełny DES ma RMSE 405.0 s wobec 511.7 s rozkładu, a o godzinie 23 odpowiednio 202.6 s i 121.6 s. Przewaga zależy więc od pory dnia. RMSE pełnego DES wynosi 165.8 s w pierwszej piątej kursu i 330.6 s w ostatniej. Grupy różnią się jednak także składem linii, kursów i pokryciem GPS; sam wykres nie oddziela przyczyn tego wzrostu.

W tabeli `detailed-strata.csv` są też godziny, kierunki i położenia osobno dla każdej linii, z N i liczbą dni. Kierunek 0/1 jest etykietą GTFS danej linii, a nie wspólnym kierunkiem geograficznym całego miasta. Nie interpretujemy połączenia kierunków 0 różnych linii jako jazdy na północ czy do centrum. Doby nietypowe, zwykłe robocze i weekendy pozostają osobnymi grupami.

## Wrażliwość oceny na niespójną chronologię GPS

Każdy wariant otrzymuje dokładnie te same maski, wyznaczone bez patrzenia na błędy modeli. Usuwamy kolejno tylko podejrzane przyjazdy końcowe albo oba całe kursy każdej odwróconej pary. Ostatni wariant usuwa oba kursy tylko wtedy, gdy przedziały niepewności końców są rozłączne. Wartości poniżej to średnie dobowe RMSE średniej prognozy [s], tak samo jak w głównej ocenie; N jest łączną liczbą przyjazdów zwykłych dób TEST.

| Próba | Przyjazdy N | Rozkład | Pełny DES | Bez wspólnych zakłóceń | Rozcięte obiegi | AR | Empiryczny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pełna próba | 1157284 | 257.22 | 235.93 | 233.14 | 229.09 | 247.74 | 271.43 |
| Bez podejrzanych przyjazdów końcowych | 1157046 | 256.72 | 235.57 | 232.76 | 228.71 | 247.52 | 270.99 |
| Bez obu kursów każdej odwróconej pary | 1147750 | 257.09 | 235.85 | 233.06 | 229.00 | 247.56 | 271.40 |
| Bez obu kursów par z rozłącznymi przedziałami | 1147920 | 257.13 | 235.88 | 233.09 | 229.02 | 247.57 | 271.43 |

Po wyłączeniu obu kursów odwróconych par średni dobowy RMSE pełnego DES zmienia się z 235.93 s na 235.85 s, a rozkładu z 257.22 s na 257.09 s. W tej kontroli nie zmienia się kolejność sześciu modeli według średniego dobowego RMSE. W pełnej próbie różnica pełny DES minus rozkład wynosi -21.29 s, z 95% przedziałem bootstrapu dni [-43.28; 4.46] s. Przedział obejmuje zero, więc niższy wynik punktowy nie stanowi mocnego potwierdzenia przewagi między dniami.

Przedziały różnicy pełny DES minus rozkład w każdej próbie są w tabeli `detailed-quality-intervals.csv`: 5000 losowań całych sparowanych dób, seed 69008. Zmiana zbioru ocenianych przyjazdów nie jest zmianą modelu. Stabilność tej oceny po odrzuceniu kursów nie dowodzi, że ponownie dopasowane parametry byłyby identyczne. W CALIB również występują te przypadki; [audyt](FINAL_AUDYT_CHRONOLOGII.md) podaje przecięcie z rzeczywistym wsparciem funkcji celu.

## Odtwarzalność i zakres

Każda doba odtwarza n/MAE/RMSE/bias dla wszystkich linii, sześciu modeli, 30 replikacji i średnich prognoz głównego TEST do 1e-6 s. Wyniki po godzinach i kierunkach są dodatkowymi analizami znanych już dób TEST, a nie nowym testem niezależnym od wcześniejszych wyników. Nie używają rzeczywistego wcześniejszego opóźnienia do aktualizacji prognozy AR; wszystkie prognozy są bez ocenianego GPS na wejściu modelu.

[Odtworzenie publikacji końcowej](../../README.md#odtworzenie-końcowych-wyników). [Warstwy i liczebności](../benchmarks/final-v1/detailed-strata.csv), [ranking każdej linii](../benchmarks/final-v1/detailed-line-ranks.csv), [zliczenie zwycięstw](../benchmarks/final-v1/detailed-wins.csv), [analiza jakości](../benchmarks/final-v1/detailed-quality.csv), [przedziały różnic](../benchmarks/final-v1/detailed-quality-intervals.csv), [odtworzenie głównego TEST](../benchmarks/final-v1/detailed-reproduction.csv), [statusy GPS](../benchmarks/final-v1/detailed-coverage.csv), [manifest publikacji](../benchmarks/final-v1/detailed-sources.json).
