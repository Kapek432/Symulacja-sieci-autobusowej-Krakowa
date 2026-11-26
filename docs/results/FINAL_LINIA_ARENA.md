# Końcowa symulacja hipotetycznej linii do Areny

Porównaliśmy nową linię Przybyszewskiego - Miasteczko Studenckie AGH - Arena z niezmienioną ofertą oraz wzmocnieniem linii 139/124 przy podobnej zajętości pojazdów. Nowa linia odjeżdża co 10, 15 albo 20 minut, w oknie 07:00-19:00. Dla każdej częstotliwości sprawdziliśmy transfer parametrów grupy częstych linii oraz indywidualnych modeli 139 i 124. To trzy założenia dla nieistniejącej linii, której własnych danych GPS nie mamy.

Profile planowej jazdy i postoju pochodzą z 19 dób CALIB. Model DES został wybrany przed TEST. Zachowaliśmy uzgodnioną geometrię i słupki, a nową linię obsługuje osobna flota. Między kursami dodatkowych pojazdów zaplanowaliśmy minimum sześć minut obrotu. Wzmocnienie 139/124 dobrano z tolerancją kosztu 5% osobno dla każdej doby i częstotliwości.

Seria obejmuje 2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14, 2026-11-15, 2026-11-16, 2026-11-17, 2026-11-18, 2026-11-19, po 30 sparowanych powtórzeń i 13 wariantach, łącznie 3900 przebiegów. Losowania oryginalnych zdarzeń są wspólne między ofertami. Kontrola potwierdziła zgodność trajektorii wszystkich zachowanych kursów z baseline do tolerancji 0,000001 s, a także minimalne czasy jazdy i obrotu. Parametrów nie dostrajano na podstawie tych wyników.

## Co pokazują miary

Oceniamy wyłącznie bezpośrednie przejazdy między wskazanymi słupkami, bez przesiadek. Miara oczekiwania W jest sumą kwadratów odstępów podzieloną przez podwojoną sumę odstępów. Odpowiada równomiernemu przychodzeniu pomiędzy pierwszym i ostatnim dostępnym odjazdem w oknie. Nie obejmuje uciętych odstępów na jego brzegach; tabele zawierają czas pokrycia i liczbę odjazdów.

Miara nie jest czasem podróży od drzwi do drzwi. Nie uwzględnia dojść, przesiadek ani przejazdu tramwajem. Gdy oferta nie ma bezpośredniego połączenia danej pary słupków, zapisujemy brak, zamiast zera lub nieskończonego oczekiwania. Doby mają równe wagi, a brak wymaganej miary pozostaje jawny.

![Miara oczekiwania dla nowej linii w dwóch kierunkach](../figures/final-v1/arena-direct-wait.png)

Pas pokazuje 95% przedział bootstrapowy z losowania całych dób, przy zachowaniu tych samych wylosowanych dni dla wszystkich wariantów. Opisuje zmienność w tej próbie, nie stabilność sezonową.

## Oferta bezpośrednia przy odjazdach co 15 minut

Tabela pokazuje wariant parametrów grupy częstych linii. Wzmocnienie zachowuje własne trasy 139 i 124, dlatego może poprawiać ofertę na fragmentach bez tworzenia jednej bezpośredniej relacji przez całą trasę. Brak nie oznacza, że pasażer nie może dojechać z przesiadką.

| Relacja | Baseline W [min] | Wzmocnienie W [min] | Nowa linia W [min] | Odjazdy nowej oferty [na dobę] |
| --- | ---: | ---: | ---: | ---: |
| Miasteczko Studenckie AGH 01 -> Plac Inwalidów 03 | 6,9 | 5,9 | 4,4 | 117,6 |
| Plac Inwalidów 03 -> Arena Al. Pokoju 03 | 9,7 | 6,7 | 5,5 | 86,6 |
| Arena Al. Pokoju 03 -> Plac Inwalidów 04 | 9,5 | 6,5 | 5,2 | 86,8 |
| Plac Inwalidów 04 -> Miasteczko Studenckie AGH 02 | 7,4 | 6,3 | 4,7 | 114,8 |
| Miasteczko Studenckie AGH 01 -> Arena Al. Pokoju 03 | brak | brak | 7,7 | 48,0 |
| Arena Al. Pokoju 03 -> Miasteczko Studenckie AGH 02 | brak | brak | 7,5 | 48,0 |

## Planowy koszt dodatkowej oferty

Zajętość obejmuje czas między początkiem i końcem obiegów, łącznie z obrotem. Nie obejmuje dojazdów do zajezdni, dyżuru poza obiegiem ani kosztu finansowego. Liczby są średnimi po zwykłych dobach TEST.

| Odstęp nowej linii [min] | Nowa linia [pojazdogodziny/dobę] | Wzmocnienie [pojazdogodziny/dobę] | Szczyt floty nowej linii [pojazdy] |
| ---: | ---: | ---: | ---: |
| 10 | 118,2 | 119,9 | 10,0 |
| 15 | 82,4 | 83,8 | 7,0 |
| 20 | 70,0 | 70,5 | 6,0 |

## Zakres wniosków

To warunkowa ocena działania zaprojektowanej oferty w modelu. Nie prognozuje liczby pasażerów, zapełnienia, przychodów ani skutków dla ruchu samochodów. Wyniki dotyczą sprawdzonych rozkładów. Ocena reprezentatywności wymagałaby porównania z innymi okresami. Historyczne porównanie podróży Studio-Arena z dojściami i przesiadkami jest osobną analizą; tych miar nie należy z nim utożsamiać.

[Wyniki relacji według doby](../benchmarks/final-v1/arena-direct-daily.csv), [pełne podsumowanie](../benchmarks/final-v1/arena-direct-summary.csv), [koszty dobowe](../benchmarks/final-v1/arena-resources-daily.csv). Przedziały z prób technicznych nie są końcową oceną niepewności.
