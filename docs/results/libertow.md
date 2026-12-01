# Libertów - dojazd do Czerwonych Maków P+R

Petycja 85/2026 proponowała linię Borek Fałęcki - Libertów - Czerwone Maki P+R. W odpowiedzi miasto zapowiedziało rozmowę z gminą Mogilany o wzmocnieniu 235. Porównaliśmy te możliwości, bo każda pomaga w innej relacji. [Petycja](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=715012), [odpowiedź miasta, s. 1-3](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=715528)

Dla 13-15 listopada 2026 r. zestawiliśmy ofertę bazową, dodatkowe kursy 235 co 40 min i nową linię co 50 min. Obie zmiany potrzebowały dwóch dodatkowych autobusów. W DES sprawdziliśmy po 28 godzin startu i 10 wspólnych realizacji na dobę, przy co najmniej 5 min na przesiadkę. Dla ograniczonego porównania do Borku uwzględniliśmy linie 204, 233 i 235. Dla Czerwonych Maków sprawdziliśmy całą ofertę autobusową z badanego GTFS MPK.

| Relacja | Baza [min] | Dodatkowe 235 [min] | Nowa linia [min] |
| --- | ---: | ---: | ---: |
| Libertów Szkoła -> Czerwone Maki P+R | 64,7 | 54,4 | 47,0-48,4 |
| Czerwone Maki P+R -> Libertów Szkoła | 65,3 | 50,9 | 47,0-48,0 |
| Libertów Szkoła -> Borek Fałęcki, porównanie trzech linii | 52,3 | 29,8 | 33,0-34,4 |

W tabeli podano mediany, a zakres nowej linii odpowiada parametrom przeniesionym z 233 i 235. Zgranie dodatkowych kursów 235 z przesiadkami skróciło medianę do Czerwonych Maków spod szkoły z 54,4 do 53,9 min bez dodatkowej pracy taboru. Bezpośrednie połączenie nadal częściej pomaga w dojeździe do Czerwonych Maków, a częstsza 235 jest mocniejszym kandydatem do poprawy dojazdu do Borku. Pełny rachunek wymaga danych o popycie w obu relacjach i pomiaru dojść. Na pętlach potrzebny jest przydział miejsca, a w Korabnikach potwierdzenie skrętu i stanowisk. [Komunikat o pętli w Korabnikach](https://www.gminaskawina.pl/aktualnosci/2022/10/przywrocenie-kursowania-linii-233-i-korekta-rozkladow-jazdy), [wyniki w sprawozdaniu](../raport/main.pdf), [scena Unity](../unity/README.md#sceny-do-pokazu)

## Odtworzenie

Uruchom wariant `corridor` dla porównania trzech linii, `mpk-maki` dla pełniejszej oferty i `mpk-coordination` dla zgrania 235. Wskaż odrębny katalog wynikowy. Potrzebne są dane z migawki `final-v1-extended-test` i archiwa GTFS dla badanych dób. Identyfikację wejść zapisuje `run.json`.

~~~bash
uv run python -m tools.journeys.compare_libertow_des --scope mpk-maki --replications 10 --output data/processed/scenarios/libertow-des-mpk-nowy
uv run python -m tools.journeys.compare_libertow_des --scope mpk-coordination --replications 10 --output data/processed/scenarios/libertow-des-coordination-nowy
~~~
