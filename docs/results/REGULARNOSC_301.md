# Regularność odjazdów 301 przy tej samej flocie

Na linii 301 sprawdzamy, czy warto rozłożyć istniejący zapas czasu inaczej między kursami. W poprzednim eksperymencie wydłużaliśmy przerwy przez przesunięcie kolejnych kursów, co zwiększało zajętość pojazdów. Tutaj rozkład może przesunąć wybrane odjazdy wewnątrz obiegu przy zachowaniu liczby kursów oraz godzin pierwszego i ostatniego kursu każdego autobusu. [Poprzedni eksperyment](FINAL_PRZERWY_301.md)

## Rozeznanie

| Propozycja | Decyzja i miary | Dane i wykonalność |
| --- | --- | --- |
| Przesunięcie zapasu w obiegach 301 | Czy skorygować godziny istniejących kursów, aby ograniczyć długie odstępy? Porównać oczekiwanie, odstępy i punktualność odjazdów. | Zamrożone rozkłady, obiegi i parametry DES wystarczają do pilotażu. Do wdrożenia potrzebne są ograniczenia pracy kierowców i postoju na pętli. |
| Zgranie autobusów na wspólnym odcinku | Czy skoordynować odjazdy różnych linii, aby uniknąć dwóch bliskich odjazdów, po których powstaje długa przerwa? Mierzyć odstępy dla wspólnych kierunków podróży i uwzględnić skutki na pozostałych odcinkach. | GTFS wystarcza do znalezienia wspólnych odcinków, a DES do oceny regularności. Do ważenia skutków między kierunkami potrzebna jest liczba pasażerów. |
| Takt zależny od pory dnia przy stałej pracy pojazdów | Czy przenieść część odjazdów z godzin o mniejszym ruchu? Porównać czas oczekiwania w obu oknach, dostępność i pojazdogodziny. | Z rozkładu i DES można policzyć, kto zyskuje w poszczególnych oknach czasowych. Wybór godzin do wzmocnienia wymaga danych o popycie i sprawdzenia wykonalności nowych obiegów. |

Wybraliśmy przesunięcie zapasu w 301. Pozwala bez dodatkowych danych o popycie sprawdzić, czy poprawa regularności jest w ogóle możliwa przy obecnej liczbie kursów i tym samym czasie pracy floty. Furth i Muller opisują związek między rozkładem, niezawodnością i oczekiwaniem oraz znaczenie odjazdów skrajnie wczesnych lub późnych na liniach o dużych odstępach. Dlatego oprócz średniego oczekiwania podajemy miary długich odstępów i spóźnień. [Furth i Muller, 2006](https://doi.org/10.1177/0361198106195500110) · [Furth i Muller, 2009](https://doi.org/10.1007/s12469-008-0002-5)

## Protokół pilotażu

Porównujemy rozkład bazowy z korektami do 2 i 5 min na kurs dla odjazdów planowanych od 15:00 do 19:00. Przesunięcia są wielokrotnością jednej minuty. Kurs musi mieć poprzedni i następny kurs w obiegu, a oba przejścia muszą odbywać się przy tym samym słupku. Zachowujemy co najmniej 5 min przerwy między kursami albo większe minimum z modelu. Jeżeli rozkład dopuszczał krótszą przerwę, korekta zachowuje co najmniej jej pierwotną długość. W sześciu dobach roboczych jest po 21 kursów spełniających warunek położenia w obiegu, a w czterech dobach weekendowych po 8.

Algorytm wybiera przesunięcia poprawiające równość odstępów w rozkładzie, po czym oceniamy je na pełnej sieci w zamrożonym DES. Używamy dziesięciu zwykłych dób TEST i dziesięciu wspólnych losowań dla każdego dnia. Średnie oczekiwanie liczymy od równomiernie rozłożonych godzin przyjścia między 15:00 a 19:00 do najbliższego odjazdu z pętli. Wartości dzienne mają równe wagi. Pomiar opisuje różnice w ofercie dla tego samego zestawu godzin i rozpatruje kierunki z Nowego Kleparza oraz z dworca w Niepołomicach.

## Wyniki w DES

Tabela zestawia wariant do 5 min z bazą. Najdłuższy odstęp wyznaczamy osobno w każdym przebiegu i uśredniamy. Ujemna zmiana czasu oczekiwania oznacza krótsze czekanie.

| Dni | Przystanek początkowy | Średni najdłuższy odstęp w bazie [min] | Po korekcie [min] | Zmiana średniego oczekiwania [s] |
| --- | --- | ---: | ---: | ---: |
| Robocze | Nowy Kleparz | 30,3 | 25,4 | -9 |
| Robocze | Niepołomice Dworzec | 30,2 | 25,4 | +21 |
| Weekend | Nowy Kleparz | 62,2 | 62,2 | 0 |
| Weekend | Niepołomice Dworzec | 71,0 | 66,1 | -10 |

Korekta do 2 min skracała najdłuższy odstęp o około 2 min tam, gdzie przesuwano odjazdy. Przy korekcie do 5 min zmieniono 7 kursów na dobę roboczą i 2 w weekend. W dni robocze po większej korekcie najdłuższe odstępy się skróciły, a 90. percentyl odstępów wzrósł o około 37 s z Nowego Kleparza i 28 s z Niepołomic. W żadnym wariancie nie zmienił się odsetek odjazdów spóźnionych o ponad 5 min względem godzin danego rozkładu na badanych pętlach.

## Wniosek dla organizatora

Korekta odjazdów może ograniczyć pojedyncze najdłuższe przerwy bez dodatkowych godzin pracy pojazdów. W pierwszej kolejności warto rozważyć dwa weekendowe odjazdy z Niepołomic. W symulacji skrócił się zarówno najdłuższy odstęp, jak i średnie oczekiwanie. W dni robocze z Niepołomic maksymalna przerwa się skracała, a średni czas oczekiwania rósł.

Przed zmianą rozkładu trzeba potwierdzić przerwy wymagane w pracy kierowców oraz sprawdzić, które kursy obsługują ważne przesiadki. Założone 5 min to próg pilotażu. Znaczenie skrócenia jednej przerwy zależy od liczby pasażerów przychodzących wtedy na przystanek i od tego, czy planują przyjście według rozkładu.

## Odtworzenie

```bash
uv run python -m tools.calibration.run_final_retime_301 \
  --output data/processed/scenarios/retime-301-pilot-v1 \
  --replications 10
```

W `run.json` zapisują się dni, ziarna losowania oraz sumy źródeł i kodu. `plans.parquet` zawiera wyniki planowe, a `metrics.parquet` wskaźniki z DES w każdej partycji daty i ziarna. Do porównania obliczamy różnicę dla tego samego dnia, ziarna i pętli, a następnie uśredniamy po ziarnach i dniach danego typu.
