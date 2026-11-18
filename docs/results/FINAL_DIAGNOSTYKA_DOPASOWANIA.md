# Diagnostyka końcowego dopasowania

Sprawdziliśmy historie dwóch restartów lokalnych każdej ze 155 linii oraz osiem parametrów wybranego modelu. Wszystkie dane celu pochodzą z CALIB. Diagnostyka opisuje ukończoną kalibrację; nie zmienia parametrów ani budżetów po ocenie TEST.

Potwierdzono 310 pełnych restartów po 64 próby. Najlepsze rozwiązanie znaleziono w ostatnich 16 próbach na 99 z 155 linii. Poprawę celu powyżej 2% w ostatniej ćwiartce budżetu ma 71 wybranych historii. To sygnał ograniczenia budżetu, a nie dowód, że dalsze próby poprawiłyby błąd na nowych danych.

![Przebieg optymalizacji i parametry przy granicach](../figures/final-v1/fit-diagnostics.png)

Na lewym wykresie mediana i środkowe 50% historii pokazują najlepszy dotychczasowy cel podzielony przez końcowe minimum tego restartu. Wartość 1 oznacza znalezienie końcowego rozwiązania danej historii. Cel jest ważoną odległością statystyk kalibracyjnych, nie RMSE czasu przyjazdu. Historie różnych linii nie są porównywane przez surową wartość celu.

Co najmniej jeden parametr mieści się w skrajnych 5% zakresu na 81 liniach. Dla parametrów logarytmicznych odległość liczymy w skali logarytmicznej. Taki wynik może wskazywać ograniczenie przyjętego zakresu lub słabą identyfikację; sam nie rozstrzyga poprawności modelu. Granic nie rozszerzamy na podstawie wyników TEST.

## Wspólne warstwy i restarty

| Warstwa | Seed optymalizacji | Próby | Najlepsza próba (od zera) | Poprawa w ostatniej ćwiartce [%] |
| --- | ---: | ---: | ---: | ---: |
| corridor | 40101 | 256 | 226 | 0.71 |
| corridor | 40102 | 256 | 224 | 2.83 |
| groups | 40201 | 96 | 90 | 3.97 |
| groups | 40202 | 96 | 59 | 0.00 |

Tabela wspólnych warstw stosuje końcową ćwiartkę budżetu: 64 próby dla fitu wspólnego i 24 dla grup. Wcześniejsza bramka dalszego rozszerzenia wspólnego fitu sprawdzała ostatnie 16 prób; po 256 nie wykazała poprawy w tym krótszym oknie. Kolumna last16_improvement_pct zachowuje tę odrębną kontrolę w danych źródłowych.

Wspólny fit rozszerzono przed TEST z 128 do 256 prób po wcześniej określonym sygnale późnej poprawy. Zachowany raport stabilności wskazuje rozrzut parametrów między restartami. Nie jest to przedział niepewności parametrów ani dowód zbieżności. Grupy korzystają z dwóch budżetów po 96 prób.

Mediana względnej różnicy najlepszego celu między lokalnymi restartami wynosi 8.1%. Rozrzut celu i rozrzut parametrów opisują różne cechy problemu. Z dwóch restartów nie można wyznaczyć wiarygodnego przedziału identyfikacji ośmiu parametrów.

W audycie znaleziono 0 wcześniejszych historii bez pełnego budżetu; tabela zachowuje ich ślady. Nie wliczamy ich do 310 zaakceptowanych restartów. Kontrolowane ponowienia 290/608 i ich przyczyny są zapisane w dokumentacji zamrożenia.

[Historie restartów](../benchmarks/final-v1/fit-histories.csv), [wybrane historie](../benchmarks/final-v1/fit-selected-histories.csv), [parametry i odległości od granic](../benchmarks/final-v1/fit-boundaries.csv), [rozrzut restartów](../benchmarks/final-v1/fit-restart-spread.csv).
