# Stabilność losowań i skrajne opóźnienia

Sprawdziliśmy niezmieniony końcowy model na 2026-10-05, 2026-10-10, 2026-10-11. Są to pierwsze poniedziałek, sobota i niedziela w CALIB. Linie to 124, 144, 169, 173, 174, 179, 195, 301, 610, 476: sześć wcześniej ustalonych linii korytarza, 195, 301, nocna 610 i linia z największą liczbą obserwacji CALIB wśród fallbacków z co najmniej trzema dniami danych. Dobór nie korzysta z wyników TEST.

Na każdej dobie wykonaliśmy 30 oryginalnych oraz 1000 dodatkowych replikacji z seedami 71001-72000, łącznie 3090 przebiegów. Symulowane są pełne obiegi wybranych linii. Projekcja zachowuje losowania pełnej sieci; dla pierwszego oryginalnego i dodatkowego seeda każdej doby sprawdzono zgodność z pełnosieciową symulacją do 0,000001 s. Początki obiegów korzystają z rozkładu losowego modelu, bez GPS ocenianego dnia.

## Stabilność średniej prognozy

Referencją jest średnia z 1000 dodatkowych replikacji. Dla tych samych przyjazdów mierzymy średnią bezwzględną różnicę między średnią z mniejszej liczby replikacji a tą referencją. Wartości są w sekundach; nie są błędem względem rzeczywistości. Referencja sama ma błąd Monte Carlo. Podzbiory 30/100/300 są zagnieżdżone w 1000, dlatego przy 1000 różnica wynosi zero z definicji. Oryginalne 30 seedów stanowi osobne porównanie.

![Stabilność prognozy i skrajne szumy](../figures/final-v1/mc-stability-tails.png)

Na lewym wykresie krzyżyki oznaczają oryginalne 30 seedów. Linie pokazują podzbiory dodatkowych losowań. Każdy przyjazd ma równą wagę w danej dobie; braki wsparcia pozostają w tabeli pokrycia. Miary RMSE względem GPS w tabelach źródłowych dotyczą CALIB i służą diagnostyce, nie niezależnej walidacji.

| Doba | Oryginalne 30: różnica od 1000 [s] | Dodatkowe 30 [s] | Dodatkowe 100 [s] | Dodatkowe 300 [s] |
| --- | ---: | ---: | ---: | ---: |
| 2026-10-05 | 23,4 | 19,9 | 11,9 | 7,4 |
| 2026-10-10 | 21,1 | 21,3 | 11,0 | 5,6 |
| 2026-10-11 | 20,7 | 20,7 | 11,0 | 6,6 |

## Skrajne losowania i czasy

W dodatkowych losowaniach odnotowano 0 dodatnich szumów eta ponad godzinę oraz 0 poniżej minus godziny. Największe dodatnie eta wyniosło 764,5 s. Liczba przejazdów odcinka trwających ponad godzinę wynosi 0, a największy czas jazdy odcinka 928,9 s. Żadnego przebiegu nie usunięto ani nie obcięto skrajnego szumu.

Eta oznacza losowy składnik czasu odcinka, a nie całe opóźnienie przyjazdu. Ostateczny czas jazdy ma fizyczne minimum 1 s, więc ujemne przyrosty mogą aktywować to minimum. Dodatni ogon pozostaje nieograniczony. Brak losowania ponad próg w tej próbie nie dowodzi, że model nie może go wygenerować.

Tabela ogonów rozdziela przekroczenia eta, czasu jazdy i opóźnienia przyjazdu. Zawiera częstość aktywnego minimum oraz porównanie 90. percentyla bezwzględnego opóźnienia na wspólnych przyjazdach GPS. Wartość modelowa jest średnią percentyli poszczególnych przebiegów; nie jest percentylem średniej prognozy.

## Co wynika z diagnostyki

Oryginalne 30 losowań różni się od referencji średnio o 20,7-23,4 s na przyjazd w badanych dobach. Przy 100 dodatkowych losowaniach różnica wynosi 11,0-11,9 s, a przy 300 wynosi 5,6-7,4 s. Mniejsza różnica dla większego N jest częściowo związana ze wspólnymi losowaniami referencji. Diagnoza dotyczy poziomu średniej prognozy DES; nie jest bezpośrednią oceną niepewności sparowanej różnicy między modelami.

Brak ekstremalnych szumów godzinnych nie oznacza odtworzenia wszystkich dużych opóźnień z GPS. Przykładowo dla 301 modelowy średni 90. percentyl bezwzględnego opóźnienia w badanych dobach wynosi 379,2-431,0 s, a w GPS 557,8-1016,6 s. Wyniki dla innych linii są mieszane. Aktywne minimum jazdy i pokrycie GPS trzeba oceniać obok samej stabilności losowań; dla fallbacku 476 na weekend brak ocenialnego GPS, mimo obecności planowych kursów.

## Zakres wniosków

Ta próba mierzy zmienność losowań przy stałych parametrach i rozkładach. Nie obejmuje niepewności estymacji parametrów ani reprezentatywności całego miasta i sezonu. Dodatkowe losowania nie zmieniają modelu, jego wyboru ani głównej oceny TEST z 30 seedami. Sprawdzone dni pochodzą z CALIB, a zestaw linii jest celowy.

[Stabilność według linii](../benchmarks/final-v1/mc-stability-line.csv), [stabilność dobowa](../benchmarks/final-v1/mc-stability-daily.csv), [ogony i GPS](../benchmarks/final-v1/mc-tails.csv), [pokrycie](../benchmarks/final-v1/mc-coverage.csv).
