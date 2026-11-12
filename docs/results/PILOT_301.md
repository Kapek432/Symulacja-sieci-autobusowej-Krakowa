# Zapas i skrócenie jazdy na linii 301 - pilotaż

Aktualna ocena po nowym dopasowaniu: [wyniki 301, przerwy i skrajne losowanie](PRZELICZENIE_301.md). Poniższe liczby zachowują znaczenie historyczne.

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Porównaliśmy osiem wariantów na rozkładach 20 i 27 października oraz 6 listopada 2026 r., po 30 sparowanych replikacji. Łącznie wykonaliśmy 720 przebiegów całej sieci. Te doby są rozłączne z dniami użytymi do wyboru linii 301 i problematycznych odcinków w rankingu GPS. Parametry modelu pochodzą z istniejącego rozszerzonego rejestru. [Protokół i założenia](../experiments/PILOT_301.md)

## Co zmienialiśmy?

Godziny kursów i przystanków pozostają takie same. W wariantach zapasu algorytm ponownie przydziela pojazdy do kursów w obiegach obejmujących 301, uwzględniając zgodność terminali i wymagany czas między kursami. W kontroli ten czas wynosi 4 min 22 s, a w kolejnych wariantach dodatkowo 2, 5 albo 8 min. To minimum planowanego odstępu, który może zostać wykorzystany do odrobienia spóźnienia. Liczbę obiegów i czas ich zajęcia wyznaczamy dla całej sieci, uwzględniając inne linie w dotkniętych obiegach.

Warianty jazdy skracają modelowy czas przejazdu o 10% albo 20% na trzech skierowanych odcinkach 301, dla planowych odjazdów z odcinka od 15:00 do 19:00. Są to Podłęże Balachówka -> Podłęże Remiza, Prokocim Szpitale Uniwersyteckie -> Jerzmanowskiego oraz Rondo Matecznego -> Rondo Grunwaldzkie. Minimalny czas przejazdu pozostaje równy 1 s. Wariant łączony stosuje zapas +5 min i skrócenie jazdy o 20%.

W obu wariantach jazdy punktem odniesienia jest kontrola po przydziale pojazdów. Oryginalne obiegi przedstawiamy osobno. Algorytm zachłanny znajduje wykonalny przydział, ale nie gwarantuje najmniejszej floty ani najlepszego układu połączeń.

## Wyniki

W każdej replikacji liczymy średnie dodatnie spóźnienie przyjazdów 301 od drugiego przystanku kursu. Przyjazdy przed czasem wnoszą zero. Następnie uśredniamy po ziarnach i po trzech dobach z równymi wagami. Dodatnia zmiana spóźnienia oznacza pogorszenie.

| Wariant | Średnie spóźnienie [s] | Zmiana do kontroli [s] | Zmiana do oryginału [s] | Zmiana pojazdogodzin do oryginału [h/dobę] | Start ponad minutę przed czasem |
| --- | ---: | ---: | ---: | ---: | ---: |
| Oryginalne obiegi | 260,9 | -147,4 | 0,0 | 0,0 | 18,3% |
| Kontrola po przydziale | 408,3 | 0,0 | 147,4 | -13,5 | 12,6% |
| Zapas +2 min | 384,0 | -24,3 | 123,1 | -12,8 | 13,6% |
| Zapas +5 min | 372,4 | -35,9 | 111,5 | 5,9 | 14,6% |
| Zapas +8 min | 247,7 | -160,6 | -13,2 | 17,1 | 19,3% |
| Jazda -10% | 396,8 | -11,5 | 136,0 | -13,5 | 12,7% |
| Jazda -20% | 385,8 | -22,6 | 124,9 | -13,5 | 12,8% |
| Zapas +5 min i jazda -20% | 350,8 | -57,5 | 89,9 | 5,9 | 14,8% |

Ponowny przydział pojazdów sam zwiększył średnie spóźnienie z 260,9 s do 408,3 s, oszczędzając przeciętnie jeden obieg i 13,5 pojazdogodziny na dobę. Dlatego porównanie wyłącznie względem tej kontroli zawyżałoby wrażenie poprawy względem oryginalnej oferty.

Zapas +8 min zmniejszył średnie spóźnienie o 160,6 s względem kontroli, z opisowym 95-procentowym przedziałem od 141,3 do 181,0 s poprawy. Względem oryginalnych obiegów poprawa wyniosła 13,2 s (opisowy przedział od 10,1 do 16,5 s), przy wzroście czasu zajęcia pojazdów o 17,1 h na dobę i przeciętnie jednym dodatkowym obiegu. Sam czas jazdy kursu pozostał taki sam.

Skrócenie jazdy o 20% na trzech odcinkach zmniejszyło średnie spóźnienie o 22,6 s względem kontroli, z opisowym przedziałem od 20,7 do 24,5 s poprawy. Średni rzeczywisty czas kursu 301 skrócił się o 10,3 s, po uśrednieniu wszystkich kursów całej doby. Bezpośrednia interwencja obejmuje tylko część przejazdów w czterogodzinnym oknie. Planowy koszt obiegów w tym wariancie pozostał taki sam jak w kontroli. Koszt usprawnienia infrastruktury nie został wyceniony.

Wariant łączony poprawił wynik względem kontroli o 57,5 s. Nadal jednak miał większe średnie spóźnienie niż oryginalne obiegi. W tym zestawie wariantów największy efekt pojawia się po zmianie przydziału pojazdów i liczby obiegów. Przedziały uzyskano z 5000 wspólnych losowań indeksów replikacji, po uśrednieniu wyników trzech dób. Opisują zmienność losową modelu dla tych ustalonych rozkładów.

![Zmiana średniego spóźnienia i czasu zajęcia pojazdów względem kontroli; przerywana linia oznacza oryginalne obiegi](../figures/m6/pilot-301.png)

## Ograniczenie modelu widoczne w pilotażu

W oryginalnych obiegach model przewidział 18,3% początkowych odjazdów 301 ponad minutę przed czasem, a przy zapasie +8 min było to 19,3%. Mniejsze dodatnie spóźnienie może więc współwystępować ze zbyt wczesnymi odjazdami. Model chronologiczny dopuszcza takie odjazdy i nie ma osobnej reguły czekania do planowej godziny na każdym przystanku.

Dla orientacji sprawdziliśmy także poprawne początkowe odjazdy w GPS. Ta próba obejmuje tylko kursy z obserwowanym początkiem, a statystyki DES dotyczą pełnej planowej oferty.

| Doba | Początkowe odjazdy GPS | Mediana opóźnienia [s] | Ponad minutę przed czasem |
| --- | ---: | ---: | ---: |
| 2026-10-20 | 85 | 43,0 | 1,2% |
| 2026-10-27 | 72 | 38,5 | 0,0% |
| 2026-11-06 | 72 | 37,5 | 0,0% |

Przed rekomendowaniem zmiany organizacji kursów potrzebna jest ocena i ewentualna korekta zachowania modelu na początku kursu oraz sprawdzenie wyniku na tych samych obserwowanych kursach. Pilotaż pokazał zależność efektu od przydziału pojazdów i punktu odniesienia. Wielkość spadku dodatniego spóźnienia trzeba rozpatrywać razem ze zbyt wczesnymi odjazdami i kosztem obiegów.

Nie dopasowywaliśmy parametrów po obejrzeniu tych wyników. Skrócenie jazdy jest scenariuszem modelowym. Symulacja nie wyznacza kosztu i wykonalności konkretnej inwestycji drogowej ani zmian popytu.

## Odtworzenie i kontrola

[Pełne agregaty, przedziały i wyniki dobowe](../benchmarks/pilot-301.json) · [Wersjonowany protokół](../../configs/experiments/pilot-301.json) · [Plan wykonania](../superpowers/plans/2026-11-11-pilot-301.md)

Kontrole obejmują identyczne godziny rozkładowe, zgodność terminali i minimum między kursami po przebudowie, kompletność ośmiu wariantów każdej replikacji oraz dodatni rzeczywisty czas jazdy. Losowania zachowanych kursów i zdarzeń są przenoszone przez istniejący mechanizm według identyfikatorów. Wyniki replikacji mają niezmienne partycje i mogą być wznowione po sprawdzeniu sum wejść i kodu.

```sh
uv run python tools/m6/pilot_301.py --out data/processed/scenarios/pilot-301-v1
uv run python tools/m6/report_pilot_301.py data/processed/scenarios/pilot-301-v1
```
