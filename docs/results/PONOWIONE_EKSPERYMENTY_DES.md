# Zapas między kursami, kaskady i interakcje po korekcie startów

Po ponownym dopasowaniu DES powtórzyliśmy trzy wcześniejsze serie eksperymentów: zmianę zapasu między kursami, zasięg pojedynczego zakłócenia oraz wpływ sprzężenia autobusów na regularność odstępów. Każdy kurs czeka teraz co najmniej do planowej godziny odjazdu. Parametry wspólne, grupowe i lokalne pochodzą z nowego rejestru; dni oceny nie uczestniczyły w dopasowaniu.

Zachowaliśmy dni 6, 8 i 14 października 2026 r., liczby powtórzeń, siatki interwencji i definicje miar. Panel całej sieci obejmuje aktywne linie danego dnia. Mniejszy panel nadal zawiera oryginalne 27 linii, mimo że nowy rejestr ma 148 indywidualnych dopasowań. Nowe wyniki nie zastępują plików historycznych; mają osobne katalogi, manifesty i figury.

## Zapas między kursami a zasięg utrudnienia

Dla ośmiu mnożników od 0,25 do 2 zmienialiśmy planową przerwę ponad wymagane minimum między kolejnymi kursami tego samego pojazdu. Przesuwaliśmy też dalsze kursy w obiegu. Mnożnik 1 najpierw wydłuża zbyt krótkie przerwy do minimum modelu, więc nie jest dokładnie oryginalnym rozkładem. Czasy jazdy i postoju w kursie pozostają niezmienione. To eksperyment zmiany oferty i zapasu, a nie przyspieszania autobusów.

Na trzech ustalonych odcinkach kotwic 194, 494 i 179 dodawaliśmy 0, 1, 2, 5 lub 10 minut do czasu jazdy. Kursy źródłowe wyznaczono w kontroli dla okna 07:00-07:30, zanim porównano efekty. Ten sam szok pozostaje przypisany do tych samych zdarzeń po przesunięciu planu; nie jest utrudnieniem nieruchomo działającym przy drodze w tym samym oknie zegarowym. Przyrosty losowego tła zachowano między mnożnikami.

Pełna siatka obejmuje 540 jednostek doba/powtórzenie/zakres/odcinek i 21 600 logicznych realizacji, po 30 powtórzeń na dobę. Kontrola szybkiego silnika z niezależnym skalarnym przebiegiem przeszła we wszystkich 54 jednostkach pierwszych trzech powtórzeń. Dawka 0 nie daje efektu, a dawka dodatnia jest stała między mnożnikami. Sprawdzono chronologię, minimum jazdy i obrotu oraz zerowy efekt poza osiągalnym obiegiem.

Poniżej średnia liczba dotkniętych kursów w całej sieci przy dodatkowych 5 minutach. Kurs jest dotknięty, jeżeli dodatkowy przyrost przyjazdu osiąga co najmniej 30 s względem kontroli o tym samym zapasie. Liczba obejmuje kursy bezpośrednie i dalsze; przedziały 95% opisują zmienność powtórzeń przy trzech ustalonych dobach.

| Odcinek kotwicy | Zapas x0,25: kursy [95% CI] | Zapas x1 | Zapas x2 |
| --- | ---: | ---: | ---: |
| Krowodrza Górka P+R -> Krowoderskich Zuchów (kotwica 194) | 22,92 [20,32; 25,87] | 8,44 [8,27; 8,63] | 7,88 [7,77; 7,99] |
| Kliny -> Kliny Zacisze (kotwica 494) | 31,77 [29,59; 34,16] | 10,10 [10,02; 10,19] | 10,00 [10,00; 10,00] |
| Radio Kraków -> Plac Inwalidów (kotwica 179) | 98,43 [96,48; 100,40] | 13,30 [13,20; 13,40] | 13,00 [13,00; 13,00] |

![Zmiana odsetka dotkniętych kursów przy różnych zapasach i dawkach](../figures/scenario-experiments/scheduled-start-v2/reserve-city.png)

Zmiana planu ma koszt. Przy mnożniku 1 planowy czas zajęcia obiegów jest średnio o 7,36 h na dobę większy niż w oryginalnym planie. Przy mnożniku 2 różnica wynosi 3068,33 h, czyli dodatkowe 3060,97 h względem kontroli x1. Są to godziny zajęcia pojazdów, bez modelu pracy kierowców i kosztów pieniężnych. Nie traktujemy spadku opóźnień jako wystarczającego argumentu za zwiększeniem zapasu.

[Pełne agregaty rezerwy](../benchmarks/scheduled-refit-reserve-scan-summary.csv), [sparowane sąsiednie różnice](../benchmarks/scheduled-refit-reserve-scan-adjacent.csv), [granice wygaszenia w siatce](../benchmarks/scheduled-refit-reserve-scan-transitions.csv), [koszt przesunięcia planu](../benchmarks/scheduled-refit-reserve-scan-cost.csv). Granica empiryczna oznacza brak zaobserwowanej propagacji w tej próbie, bez gwarancji zerowego ryzyka.

## Jak daleko przechodzi pojedyncze zakłócenie?

W każdym panelu i dniu najpierw wybraliśmy po 100 różnych kursów, a następnie jeden odcinek każdego z nich. Wybór poprzedza odczyt skutków. Do jednego odcinka dodaliśmy 5 min i porównaliśmy przebieg z kontrolą przy tym samym zapasie i losowaniach. Wykonano 54 000 sparowanych szoków, czyli 108 000 logicznych realizacji, dla mnożników 0,25, 1 i 2.

Rozmiar kaskady to liczba kursów z przyrostem co najmniej 30 s; obejmuje kurs źródłowy, jeśli przekroczył próg. P(S>=2) oznacza przejście opóźnienia na przynajmniej jeden dalszy kurs. Przedziały uwzględniają powtarzane źródła oraz wspólne losowania tła, z równymi wagami dni.

| Panel | Zapas | Średnia liczba kursów [95% CI] | P(S>=2) [%] | P(S>=10) [%] |
| --- | ---: | ---: | ---: | ---: |
| Cała sieć | 0,25 | 5,85 [5,37; 6,41] | 81,92 | 20,77 |
| Cała sieć | 1,00 | 1,33 [1,28; 1,39] | 29,60 | 0,00 |
| Cała sieć | 2,00 | 1,14 [1,11; 1,18] | 13,93 | 0,00 |
| Panel 27 linii | 0,25 | 6,87 [6,43; 7,32] | 86,87 | 28,11 |
| Panel 27 linii | 1,00 | 1,33 [1,28; 1,39] | 27,14 | 0,00 |
| Panel 27 linii | 2,00 | 1,12 [1,09; 1,16] | 12,42 | 0,00 |

![Rozkłady wielkości kaskad](../figures/scenario-experiments/scheduled-start-v2/cascade-ccdf.png)

Koniec dostępnego obiegu ogranicza obserwowany zasięg. Jeśli opóźnienie utrzymuje się przy ostatnim zapisanym kursie, nie oznacza to naturalnego wygaszenia. Krótki ogon lub brak dużych kaskad w próbie nie dowodzi braku ryzyka na innych dniach. Kształt wykresu log-log nie wystarcza do stwierdzenia prawa potęgowego.

[Agregaty i CI kaskad](../benchmarks/scheduled-refit-cascade-scan-summary.csv), [sparowane zmiany względem zapasu x1](../benchmarks/scheduled-refit-cascade-scan-paired.csv), [diagnoza ogona i granic danych](../benchmarks/scheduled-refit-cascade-scan-tails.csv).

## Sprzężenie autobusów i regularność odstępów

Dodatnie gamma wzmacnia różnice opóźnienia dwóch kolejnych autobusów: na przykład gamma=0,01 przy różnicy 100 s dodaje 1 s do czasu następnego odcinka. To uproszczony mechanizm, bez modelu popytu i wymiany pasażerów. Porównaliśmy siedem gamma od 0 do 0,5 na sześciu liniach korytarza i osobno 179, przy porównywaniu poprzednika na tej samej linii lub na całym przystanku.

Wykonano 2520 zaplanowanych przebiegów. Granica dopuszczalnego opóźnienia wynosi jedną dobę: przekroczenie odrzuca cały przebieg, bez obcinania czasu i bez liczenia wyniku z poprawnej części. Gdy którykolwiek przebieg danego wariantu przekracza domenę, jego miary regularności pozostają nieokreślone.

| Gamma | CV odstępu na 179 | Bliskie pary na 179 [%] | Odrzucone przebiegi korytarza [%] |
| ---: | ---: | ---: | ---: |
| 0,000 | 0,1774 | 0,0139 | 0,00 |
| 0,001 | 0,1792 | 0,0155 | 0,00 |
| 0,010 | 0,1988 | 0,1420 | 2,22 |

CV to odchylenie standardowe odstępu podzielone przez jego średnią, liczone w stałych grupach linii/kierunku/przystanku/pory dnia. Bliska para ma odstęp poniżej ćwierci planowej mediany; pary tego samego pojazdu są wykluczone. W tabeli wybrano porównanie poprzednika na tej samej linii.

Łącznie 1429 z 2520 przebiegów przekroczyło domenę. Największe opóźnienie wśród kompletnych przebiegów wyniosło 23,68 h. Nawet formalnie kompletny przebieg nie musi więc być realistyczny. Dodatnie gamma są analizą wrażliwości, a nie nowym dopasowaniem sprzężenia do ruchu. Operacyjny punkt odniesienia nadal ma gamma=0.

![Regularność odstępów i częstość przekroczenia domeny](../figures/scenario-experiments/scheduled-start-v2/bunching-gamma.png)

Na wykresie osobno pokazujemy linię 179 i korytarz sześciu linii. Porównanie poprzednika tej samej linii i kierunku odróżniamy od porównania linii spotykających się na wspólnym przystanku. Osie gamma przy miarach regularności powiększono do zakresu kompletnych wariantów.

[Pełne agregaty gamma](../benchmarks/scheduled-refit-bunching-scan-summary.csv), [sparowane zmiany względem gamma=0](../benchmarks/scheduled-refit-bunching-scan-paired.csv), [liczebności kohort](../benchmarks/scheduled-refit-bunching-scan-coverage.csv).

## Źródła i ograniczenia wspólne

Wyniki są warunkowe na wybranym modelu i trzech dobach. Przedziały nie obejmują niepewności parametrów, popytu, zmian rozkładu ani kolejnych miesięcy. Nie wyznaczamy optimum zapasu ani realistycznego punktu krytycznego zbijania. Po końcowym zamrożeniu danych dopasowanie i eksperymenty wymagają ponowienia według spójnego doboru dni.

[Manifest źródeł, kompletność i sumy kontrolne](../benchmarks/scheduled-refit-remaining-scans.json). Odtworzenie nowych obliczeń: tools/calibration/complete_scheduled_experiments.py. Referencja skalarna i interakcje korzystają z zapisanej kopii remaining-reference-runtime-v1, natomiast C4 i kaskady z remaining-scans-runtime-v1 w data/processed/scheduled-start-refit-v1. Kopie zachowują kod i konfiguracje przypięte do run.json. Publikacja: tools/reports/publish_scheduled_scans.py oraz tools/reports/write_scheduled_scans_report.py. Dane i pełne partycje pozostają poza Gitem.
