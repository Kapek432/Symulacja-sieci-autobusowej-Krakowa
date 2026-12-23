# Autobus rezerwowy po zakłóceniu

Gdy jeden autobus jest dostępny na pętli, dyspozytor może wysłać go na najbardziej opóźnioną linię lub w największą przewidywaną lukę. Sprawdziliśmy, czy ten wybór oraz szybkość reakcji zmieniają ofertę dla osób czekających na Os. Podwawelskim 01.

Na odcinku Muzeum Narodowe -> Jubilat wprowadziliśmy utrudnienie o sile 5 min dla planowych odjazdów od 16:30 do chwili przed 17:00. O 17:00 gotowy autobus z kierowcą mógł obsłużyć linię 124, 300 lub 708. Obie reguły korzystały z rozkładu i znanych w tej chwili zdarzeń. Porównaliśmy czasy reakcji 2, 5 i 10 min w dziesięciu zwykłych dobach TEST, po 30 sparowanych przebiegów na dzień. Kontrolą było to samo zakłócenie bez wysłania rezerwy.

![Wpływ reguły i czasu reakcji](../figures/final-v1/reserve-bus.png)

Przy reakcji po dwóch minutach obie reguły skróciły najdłuższą pozostałą część przerwy o około **4,5 min**, a średni czas do odjazdu o około **4 s** względem 399,0 s w kontroli. Przy pięciu minutach średnie oczekiwanie spadło o około 6 s, a przerwa skróciła się o około 3,5 min. Przy dziesięciu minutach wyjazd był możliwy w 17,7% przebiegów, bez średniego skrócenia miary najdłuższej przerwy. W tej próbie szybsza reakcja na długą lukę miała większe znaczenie niż wybór między dwiema regułami.

Założyliśmy jeden autobus gotowy na pętli i mierzyliśmy skutek jednego dodatkowego odjazdu. Rachunek ekonomiczny wymaga kosztu pojazdu i dyżuru, a pełna decyzja uwzględniałaby liczbę pasażerów oraz dalszy obieg. Pokaz w Unity odtwarza zapisaną decyzję, późniejszą trasę rezerwy ilustruje plan kursu wzorcowego.

[Pełne wyniki](../benchmarks/final-v1/reserve-bus-summary.csv), [wybory linii](../benchmarks/final-v1/reserve-bus-choices.csv), [uruchomienie eksperymentu](../model/eksperymenty.md), [scena Unity](../unity/README.md#sceny-do-pokazu)
