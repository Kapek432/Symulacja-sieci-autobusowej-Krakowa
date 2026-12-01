# Stabilność modelu linii 301

Model 301 korzysta z lokalnie dopasowanego rozkładu t-Studenta, o 5,001 stopnia swobody i skali 47,88 s. Skala nie jest odchyleniem standardowym ani maksymalną wielkością zakłócenia. Kalibracja obejmowała osiem parametrów lokalnych, dwa restarty po 64 próby oraz 5, 7, 9, 12 i 13 października 2026 r. Parametry wybraliśmy według treningowej funkcji celu, przed oceną późniejszych dni. Minimum pięciu stopni swobody jest warunkiem przyjętym dla dopasowania, a nie fizyczną granicą czasu jazdy.

[Parametry modelu](../../configs/experiments/301.yaml), [wyniki i SHA źródeł oraz historii optymalizacji](../benchmarks/tail-301.json), [metryki każdego przebiegu](../benchmarks/tail-301-replications.csv).

## Ocena przyjazdów względem GPS

MAE jest średnią bezwzględnej różnicy między czasem przyjazdu DES i GPS. Każdą dobę oceniliśmy na 30 ziarnach. Wiersz zbiorczy nadaje każdej dobie taką samą wagę. Próba obejmuje 6197 przyjazdów i 229 odjazdów z początku kursu.

| Doba | Przyjazdy GPS [liczba] | MAE przyjazdu [s] |
| --- | ---: | ---: |
| 20.10.2026 | 2292 | 342,4 |
| 27.10.2026 | 1909 | 519,2 |
| 06.11.2026 | 1996 | 459,3 |
| Średnia trzech dób | - | 440,3 |

Mediana MAE po 90 realizacjach doby wyniosła 457,9 s, a 90. percentyl 530,7 s. Są to statystyki błędu całych przebiegów, nie percentyle opóźnień pojedynczych autobusów. Wszystkie zaplanowane ziarna pozostały w ocenie.

## Tysiąc dodatkowych powtórzeń

Dla 6 listopada wykonaliśmy 1000 dodatkowych powtórzeń, z ziarnami 1000-1999. To ocena zmienności symulacji na jednej dobie; liczba obserwacji GPS pozostaje taka sama. Próg dziesięciu minut i godziny dotyczy samego dodatniego składnika indywidualnego szumu odcinka, przed dodaniem dryfu i wspólnego zakłócenia. Nie jest to liczba rzeczywistych incydentów.

| Wielkość | Wynik |
| --- | ---: |
| MAE przyjazdu względem GPS [s] | 463,6 |
| RMSE przyjazdu względem GPS [s] | 640,4 |
| Liczba wylosowanych szumów odcinków | 2 867 000 |
| Dodatnie losowania szumu ponad 10 min [liczba] | 77 |
| Dodatnie losowania szumu ponad godzinę [liczba] | 0 |
| Największy dodatni szum odcinka [s] | 1617,3 |

RMSE wyznaczono z błędów wszystkich przyjazdów i powtórzeń łącznie. Największy dodatni szum wyniósł około 27 minut. Rozkład nadal nie ma górnej granicy: brak losowania ponad godzinę w tej próbie nie gwarantuje jego niemożliwości. Wszystkie losowania uwzględniono bez obcinania ani usuwania przebiegów.

![Maksima dodatniego szumu i stabilność średniego błędu przyjazdu DES 301](../figures/network-experiments/tail-301.png)

Lewy panel pokazuje maksimum szumu w każdym z 30 przebiegów 6 listopada. Prawy panel pokazuje, jak zmienia się średni MAE po dołączeniu kolejnych dodatkowych powtórzeń. Oba panele dotyczą tych samych parametrów modelu.

## Zakres wniosków i odtworzenie

Dni oceny są rozłączne z kalibracją, ale były już analizowane diagnostycznie. Wynik wymaga potwierdzenia po końcowym zamrożeniu danych, a także oceny odtwarzania rozkładów opóźnień i zależności między kursami. Dotyczy linii 301, nie całej sieci. [Interwencje z dodatkowym zapasem](PRZELICZENIE_301.md) wykorzystują te same parametry.

Pełne obiegi 301 zachowują poprzedników i następców z innych linii. Losowania powstają na pełnej sieci. Kontrola zgodności z całą siecią na trzech dobach i dwóch ziarnach zachowała czasy 301 z dokładnością do 0,000001 s.

Publikację odtwarza `uv run python tools/network_experiments/publish_tail_301.py`; wymaga lokalnej zamrożonej oceny w `data/processed/301-tail-pilot-v1/evaluation`. Dopasowanie i źródła są opisane w protokole `configs/experiments/tail-301.yaml`. Surowe dane i pełne przebiegi pozostają poza Gitem.
