# Stabilność losowych zakłóceń na linii 301

W dodatkowym teście obecnego DES pojedyncze losowanie szumu odcinka przekroczyło 41 godzin. Sprawdziliśmy, czy ponowne dopasowanie z rzadszymi skrajnościami poprawi stabilność i dokładność. Oba porównywane warianty używają aktualnej reguły: każdy kurs rozpoczyna się najwcześniej o godzinie rozkładowej, po uwzględnieniu dostępności pojazdu. To osobny pilotaż parametrów linii 301.

**Wynik:** w 1000 nowych powtórzeń średni błąd przyjazdu względem GPS zmalał z 543,2 do 463,6 s, czyli o 14,6%. Dodatnich losowań szumu ponad godzinę było odpowiednio 102 i 0. Jednocześnie wybrany model miał gorszy wynik funkcji celu na dniach kalibracyjnych. To obiecujący kompromis, wymagający dalszej oceny podobieństwa rozkładów opóźnień i potwierdzenia na końcowych danych.

## Co zmieniliśmy

W dopasowaniu rozkładu t-Studenta przyjęliśmy minimum 5 stopni swobody zamiast dotychczasowego minimum 2,1. Większa liczba stopni swobody oznacza rzadsze skrajne losowania. Przy wartości co najmniej 5 rozkład ma skończony czwarty moment, co pomaga w ocenie stabilności. Jest to warunek przyjęty dla pilotażu, a nie wielkość oszacowana bezpośrednio z pomiarów ani fizyczny limit jazdy.

Ponownie dopasowaliśmy wszystkie osiem parametrów lokalnych: trzy dryfy, skalę i stopnie swobody szumu oraz trzy parametry przekazywania opóźnienia między kursami. Wspólny szum, efekt dnia, parametry pozostałych linii, rozkład jazdy i obiegi pozostawiliśmy takie same. Wynik opisuje więc cały ponownie dopasowany wariant, a nie wyizolowany wpływ jednego parametru.

| Wielkość | Obecne parametry | Kandydat z lżejszym ogonem |
| --- | ---: | ---: |
| Stopnie swobody szumu | 2,1224 | 5,0010 |
| Skala szumu [s] | 37,79 | 47,88 |
| Treningowa funkcja celu, mniej oznacza lepiej | 2,1402 | 2,7315 |

Wybrany kandydat ma o 27,6% większą wartość treningowej funkcji celu. Ta miara łączy zgodność statystyk odcinków, postojów i powiązanych kursów; nie jest procentowym błędem czasu przyjazdu. Stopnie swobody są blisko nowej dolnej granicy. Dopasowane minimum postoju wynosi około 294 s przy górnej granicy 300 s. Wartości te wskazują na aktywne ograniczenia dopasowania; minimum postoju nie jest pomiarem faktycznej przerwy kierowcy.

## Jak wybraliśmy i sprawdziliśmy model

Kalibracja obejmowała wyłącznie 5, 7, 9, 12 i 13 października 2026 r. Wykonaliśmy dwa restarty po 64 próby, wliczając punkt początkowy i nieudane próby. Użyliśmy dotychczasowej funkcji celu, jej skal i wag oraz ziaren 101, 202 i 303. Punkt początkowy zachowywał obecne parametry poza podniesieniem stopni swobody do 5. Wybraliśmy minimum funkcji celu na kalibracji, przed oceną późniejszych dni. Budżet określa zakres poszukiwania i nie daje gwarancji globalnie najlepszego dopasowania.

Ocena GPS obejmuje 20 i 27 października oraz 6 listopada: łącznie 6197 przyjazdów i 229 odjazdów z początku kursu. Dla każdej doby zachowaliśmy wszystkie 30 dotychczasowych ziaren, także ziarno 21 ze skrajnym przebiegiem. Dodatkowo wykonaliśmy 1000 powtórzeń dla 6 listopada, z ziarnami 1000-1999. Progi diagnostyczne dodatniego szumu ustaliliśmy na 10 minut i godzinę. Żadne losowanie nie zostało usunięte ani obcięte.

Te późniejsze dni były już wcześniej analizowane podczas diagnozy modelu. Są rozłączne z kalibracją parametrów, ale nie stanowią całkowicie niezależnego końcowego sprawdzianu po wyborze rodziny modelu. Tysiąc powtórzeń zwiększa wiedzę o zmienności symulacji na tej samej dobie; nie zwiększa liczby obserwowanych dni ani przyjazdów GPS.

## Dokładność na trzech późniejszych dobach

MAE jest średnią bezwzględnej różnicy między czasem przyjazdu modelu i GPS. Dla DES tabela podaje średnią po wszystkich 30 przebiegach danej doby. Dla rozkładu porównujemy planowy czas przyjazdu z tymi samymi obserwacjami GPS. Ostatni wiersz nadaje każdej dobie taką samą wagę.

| Doba | Przyjazdy GPS [liczba] | Rozkład MAE [s] | Obecny DES MAE [s] | Kandydat MAE [s] |
| --- | ---: | ---: | ---: | ---: |
| 20.10.2026 | 2292 | 369,8 | 1091,3 | 342,4 |
| 27.10.2026 | 1909 | 606,2 | 1272,0 | 519,2 |
| 06.11.2026 | 1996 | 530,9 | 1208,1 | 459,3 |
| Średnia trzech dób | - | 502,3 | 1190,5 | 440,3 |

Duża poprawa średniej względem obecnego DES wynika częściowo z ograniczenia skrajnego przebiegu. Poprawił się także typowy przebieg: mediana MAE po 90 realizacjach doby zmalała z 517,2 do 457,9 s, a 90. percentyl tych błędów z 624,6 do 530,7 s. Są to statystyki błędu całych przebiegów, nie percentyle opóźnień pojedynczych autobusów. Kandydat uzyskał mniejszy MAE niż rozkład w każdej z tych trzech dób; wynik dotyczy tej linii, próby i definicji prognozy.

## Tysiąc dodatkowych powtórzeń

Wszystkie poniższe wyniki dotyczą jednej doby, 6 listopada, i 1000 nowych ziaren. W każdym wariancie wylosowano 2 867 000 szumów odcinków linii 301. Zliczamy sam dodatni składnik indywidualnego szumu, przed dodaniem dryfu i wspólnych zakłóceń. Nie jest to liczba rzeczywistych incydentów. RMSE wyznaczono z błędów wszystkich przyjazdów i powtórzeń łącznie; nie jest średnią z RMSE poszczególnych przebiegów.

| Wielkość | Obecne parametry | Kandydat z lżejszym ogonem |
| --- | ---: | ---: |
| MAE przyjazdu względem GPS [s] | 543,2 | 463,6 |
| RMSE przyjazdu względem GPS [s] | 804,0 | 640,4 |
| Dodatnie losowania szumu ponad 10 min [liczba] | 4285 | 77 |
| Dodatnie losowania szumu ponad godzinę [liczba] | 102 | 0 |
| Największy dodatni szum odcinka [s] | 17 639,3 | 1617,3 |

Największy szum kandydata wyniósł około 27 minut, wobec około 4 godzin i 54 minut w obecnym wariancie. Rozkład t-Studenta nadal nie ma górnej granicy: brak losowania ponad godzinę w tej próbie nie gwarantuje jego niemożliwości. MAE rozkładu na tej samej próbie GPS wynosi 530,9 s. Kandydat ma o 12,7% niższy MAE, a obecny DES o 2,3% wyższy. Nie jest to wynik dla całej sieci.

![Maksima dodatniego szumu dla zachowanych ziaren oraz stabilność średniego błędu na nowych ziarnach](../figures/m6/tail-301.png)

Lewy panel zachowuje wszystkie pierwotne ziarna i pokazuje maksimum szumu w każdym przebiegu 6 listopada; oś pionowa jest logarytmiczna. Prawy panel pokazuje, jak zmienia się średni MAE po dołączeniu kolejnych nowych powtórzeń. Oba warianty korzystają z tej samej reguły startu, danych GPS i ziaren.

## Wniosek i dalsza decyzja

Warunek dotyczący ogona zmniejszył częstość skrajności oraz poprawił błąd przyjazdu na badanych późniejszych dniach. Ceną jest gorsze odtworzenie statystyk wybranych jako cel kalibracji. Sam MAE nie rozstrzyga, czy model właściwie oddaje duże rzeczywiste opóźnienia i zależności między kursami. Następny krok przed szerszym zastosowaniem to porównanie tych statystyk na późniejszych dniach i ocena innych linii, a po zamrożeniu danych niezależne potwierdzenie.

Parametry pilotażu są zapisane osobno. Główny rejestr, wyniki całej sieci, scenariusze interwencji i replaye Unity nadal odnoszą się do dotychczasowego, ponownie dopasowanego DES. Test nie powtarza interwencji z dodatkowymi przerwami i nie aktualizuje ich wyników. Nie uogólniamy pilotażu na 148 linii.

## Odtworzenie i kontrola

- [Protokół przed obliczeniami](../../configs/experiments/tail-301.yaml), [parametry kandydata](../../configs/experiments/tail-301/fitted.yaml), [agregaty i SHA źródeł](../benchmarks/tail-301.json), [metryki każdego przebiegu](../benchmarks/tail-301-replications.csv).
- Dopasowanie: `uv run python tools/m6/tail_301.py fit`. Ocena: `uv run python tools/m6/evaluate_tail_301.py`. Publikacja: `uv run python tools/m6/publish_tail_301.py`. Wymagane są lokalne zamrożone migawki danych, pozostające poza Gitem.
- Przed oceną każdej doby porównano projekcję kompletnych obiegów 301 z pełną symulacją miasta, dla obu modeli i ziaren 0 oraz 21. Wszystkie 12 porównań zachowało czasy 301 z dokładnością do 0,000001 s. Projekcja zachowuje poprzednie i następne kursy innych linii, a losowania powstają na pełnej sieci. Przyspieszenie wymaga gamma=0 i zewnętrznego wspólnego zakłócenia.
