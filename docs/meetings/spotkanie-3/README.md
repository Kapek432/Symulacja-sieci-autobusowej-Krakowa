# Symulacja sieci autobusowej Krakowa

## Materiał na spotkanie 27.11.2026

Od poprzedniego spotkania zamknęliśmy zbiór obserwacji, przeliczyliśmy końcową ocenę modeli oraz eksperymenty na rozszerzonym zbiorze testowym. Wyniki zebraliśmy we wstępnej wersji końcowego sprawozdania.

## 1. Zamrożenie danych i liczebności

Dane o ruchu zbieraliśmy z komunikatów GTFS Realtime. Z zapisanych raportów odtworzyliśmy czasy przyjazdów i odjazdów, a z GTFS Schedule wzięliśmy obowiązujące rozkłady. Ostatnią uwzględnioną dobą obsługi jest **19 listopada 2026 r.**

| Zbiór | Zwykłe doby | Okres | Zastosowanie |
| --- | ---: | --- | --- |
| CALIB | **19** (14 roboczych, 5 weekendowych) | 5-24 października, bez 23 października | Dopasowanie parametrów do GPS |
| SELECT | **9** roboczych | 26-30 października i 3-6 listopada | Wybór konfiguracji DES przed końcową oceną |
| TEST | **10** (6 roboczych, 4 weekendowe) | 7-9 i 13-19 listopada | Porównanie sześciu modeli na **1 157 284 przyjazdach GPS** |
| Nietypowe doby TEST | **3** | 10-12 listopada | Osobna ocena **345 485 przyjazdów** w okresie wokół Święta Niepodległości |

**Dopasowanie parametrów (CALIB) -> wybór wariantu (SELECT) -> zamrożenie modelu -> ocena względem GPS i eksperymenty scenariuszowe.** W ocenie porównujemy prognozowane przyjazdy z obserwacjami. W scenariuszach porównujemy symulację ze zmianą z odpowiadającą jej symulacją kontrolną. Indywidualne parametry dopasowaliśmy dla 155 linii. Wspólne porównanie sześciu modeli obejmuje 160 linii.

## 2. Z czego składa się sprawozdanie

- **Cel i charakterystyka problemu** (rozdziały 1-2). Pytania badawcze, mechanizmy przenoszenia opóźnień i literatura.
- **Dane porównawcze i model formalny** (rozdziały 3-4). Źródła danych, rekonstrukcja przyjazdów z GPS, podział dób oraz opis sieci, kursów, obiegów i parametrów DES.
- **Realizacja praktyczna** (rozdział 5). Kalibracja, wybór wariantu, protokół końcowej oceny, zasady porównania scenariuszy i opis narzędzi projektu.
- **Wyniki, dyskusja i podsumowanie** (rozdziały 6-8). Obserwacje GPS, dokładność i mechanizmy modeli, wyniki eksperymentów, interpretacja i możliwości dalszego rozwoju.
- **Bibliografia i dodatek**. Źródła oraz uzupełniające informacje o danych, losowaniach i odtwarzalności.

## 3. Co sprawdziliśmy

### Obserwacje GPS i ocena modelu

- **Zapas na pętli.** Łączyliśmy zakończenie jednego kursu z odjazdem tego samego autobusu na kolejny kurs. Sprawdzaliśmy, czy dłuższa przerwa między nimi pozwala odjechać punktualnie po spóźnionym przyjeździe.
- **Dokładność sześciu modeli.** Każdy model oceniliśmy na tych samych przyjazdach z GPS. Porównaliśmy pełny DES, dwa uproszczone warianty DES, godziny z rozkładu, model uczący się zależności między opóźnieniami na kolejnych przystankach i model losujący zmiany opóźnień z danych.
- **Przenoszenie parametrów na inne linie.** Odłożyliśmy dane sześciu linii. Najpierw zasymulowaliśmy je z parametrami dopasowanymi na innych liniach, a potem powtórzyliśmy symulację z parametrami dopasowanymi osobno do każdej z nich.
- **Rola obiegów i wspólnych zakłóceń.** Porównaliśmy dwa uproszczone warianty DES z pełnym modelem i danymi GPS. W jednym rozcięliśmy obiegi autobusów, a w drugim wyłączyliśmy zakłócenia wspólne dla autobusów jadących tym samym odcinkiem.
- **Krótkie odstępy i zbijanie się autobusów.** W GPS szukaliśmy autobusów tej samej linii, które przyjeżdżały blisko siebie, i śledziliśmy te same pary na następnych przystankach. W DES sprawdziliśmy, czy dodanie zależności między ruchem sąsiednich autobusów pozwala lepiej odtworzyć to zachowanie.

### Eksperymenty scenariuszowe

- **Zakłócenia na sześciu odcinkach.** W każdej symulacji utrudnienie dotyczyło tylko jednego odcinka, np. Muzeum Narodowe - Jubilat. Do czasu jazdy dodawaliśmy 2, 5 albo 10 minut autobusom, które według rozkładu miały wjechać na ten odcinek między 16:30 a 17:00. Śledziliśmy, czy spóźniony autobus zdąży na swój następny kurs, także na innej linii. Porównując z symulacją bez utrudnienia, osobno liczyliśmy opóźnione kursy na badanym odcinku i dalsze kursy tych samych autobusów. Sprawdziliśmy też, czy miejsca o największym zasięgu skutków da się wskazać z samego rozkładu, na podstawie liczby przejazdów oraz zapasu czasu między kursami.
- **Dłuższa przerwa na linii 301.** Wybraliśmy linię 301, bo w rankingu z pięciu wcześniej badanych dni roboczych miała najwyższe średnie spóźnienie przyjazdów według GPS. Na pętli dodawaliśmy 2, 5 albo 8 minut przerwy przed wybranymi kursami popołudniowymi. Przykładowo przy dodatkowych 5 minutach planowy odjazd o 17:00 przesuwał się na 17:05, a kolejne kursy tego samego autobusu również przesuwały się w rozkładzie. Chcieliśmy ocenić, ile daje taki zapas. Porównaliśmy, czy autobus przyjeżdża punktualniej względem nowego rozkładu, o której autobus przyjeżdża na przystanek w porównaniu z pierwotną ofertą oraz jak długo autobus jest zajęty.
- **Autobus rezerwowy po zakłóceniu.** Po spowolnieniu na odcinku Muzeum Narodowe - Jubilat o 17:00 mieliśmy do dyspozycji jeden dodatkowy autobus na pętli Os. Podwawelskie. Mógł wykonać dodatkowy odjazd na linii 124, 300 albo 708. W jednej wersji wybieraliśmy linię, której najbliższy autobus miał według prognozy największe spóźnienie. W drugiej wybieraliśmy linię, na której groziła najdłuższa przerwa między kolejnymi odjazdami. Sprawdzaliśmy, jak odjazd rezerwy po 2, 5 albo 10 minutach zmienia największą część przerwy między regularnymi odjazdami otaczającymi 17:00 oraz średnie oczekiwanie między 17:00 a 18:00, z równą wagą trzech linii. Kontrola zawiera ten sam incydent, bez rezerwy. Badanie obejmuje dodatkowy odjazd z terminalu; dalsza jazda rezerwy w Unity jest ilustracją według rozkładu.
- **Nowa linia przez Miasteczko AGH do Areny.** Porównaliśmy obecną ofertę, nową linię i dodatkowe kursy 139 i 124. W analizie rozkładów liczyliśmy cały czas podróży z dojściami i przesiadkami. W osobnej symulacji sprawdziliśmy regularność bezpośrednich odjazdów i ile autobusów potrzeba do obsługi oferty.

### Kontrole uzupełniające

- **Jakość danych GPS.** Sprawdziliśmy, czy przyjazdy i odjazdy da się ułożyć w poprawnej kolejności, czy raporty pozwalają wyznaczyć długość postoju i jak brak pomiaru jednego autobusu wpływa na pomiar odstępu.
- **Stabilność prognozy.** Powtarzaliśmy symulację dla tych samych danych i parametrów, żeby sprawdzić, jak liczba losowań zmienia przewidywane czasy przyjazdu i jak często pojawiają się skrajne czasy jazdy.
- **Dopasowanie parametrów i odtwarzanie wyników.** Przejrzeliśmy, jak zmieniała się jakość dopasowania w kolejnych próbach i czy wybrane wartości zbliżały się do ustalonych granic. Sprawdziliśmy też, czy z zapisanych obliczeń można ponownie uzyskać tabele i wykresy.

## 4. Trzy główne wnioski

1. **Najniższy średni dobowy RMSE prognozy przyjazdu na zwykłym TEST miał DES z rozciętymi obiegami: 229,09 s.** Pełny DES uzyskał 235,93 s, a rozkład 257,22 s. Prognoza to średnia z 30 realizacji; doby ważą jednakowo. Przedział różnicy pełnego DES względem rozkładu obejmuje zero. Pełny DES pozostaje modelem wybranym wcześniej na SELECT. Obieg to lista kolejnych kursów tego samego autobusu. W uproszczonym wariancie model wyznacza czas rozpoczęcia każdego kursu niezależnie od tego, o której autobus skończył poprzedni kurs. **Wariant nadal uwzględnia wspólne zakłócenia. To samo utrudnienie na odcinku może opóźnić kilka autobusów.** Pełny DES pozwala śledzić, jak opóźnienie przechodzi między kursami tego samego autobusu. Porównanie pokazuje, jak wybór modelu zależy od tego, czy badamy dokładność godzin przyjazdu, czy przebieg zakłócenia.
2. **Krótkie odstępy były rzadkie w próbie z kompletem obserwacji GPS i często utrzymywały się dalej.** Odstęp poniżej jednej czwartej mediany dodatnich odstępów rozkładowych wystąpił w 676 ze 184 190 par (0,37%). Próba obejmuje 61 ze 161 linii i około 38% planowych przyjazdów w grupach spełniających warunek co najmniej pięciu kursów. Spośród 466 przypadków ocenialnych na następnym przystanku 408 (87,6%) nadal spełniało kryterium. Te same dwa autobusy mogą tworzyć obserwacje na kilku przystankach. Słabe sprzężenie gamma=0,001 nieznacznie poprawiło zgodność z GPS, a gamma=0,01 doprowadziło do przerwania 4 ze 100 przebiegów. To dodatkowa diagnostyka po analizie TEST; końcowy model zachowuje gamma=0, a zmiana wymagałaby oceny na niezależnych danych.
3. **Zasięg zakłócenia zależy od dalszych kursów pojazdu.** Po wydłużeniu jazdy o 5 min na odcinku Rondo Grunwaldzkie - Konopnickiej i na odcinku Plac Inwalidów - AGH / UR średnia liczba bezpośrednio dotkniętych kursów była taka sama (20,8 na przebieg). Dalsze opóźnienia objęły średnio 12,4 kursu na przebieg w pierwszym przypadku i 5,4 w drugim. Wielkość utrudnienia zmieniała też kolejność odcinków w rankingu.

Źródła: [ocena modeli](../../results/FINAL_TEST_MODELI.md), [szczegółowe wyniki i wagi](../../results/FINAL_POROWNANIE_SZCZEGOLOWE.md), [krótkie odstępy i sprzężenie](../../results/FINAL_KROTKIE_ODSTEPY.md), [zakłócenia](../../results/FINAL_ZAKLOCENIA.md). [Szczegółowy materiał](../spotkanie-2/README.md) i [konspekt pokazu na 10 minut](../spotkanie-2/KONSPEKT.md) zawierają wykresy i instrukcje Unity. [Źródła sprawozdania](../../raport/main.tex) i [instrukcja kompilacji](../../raport/README.md).

## 5. Pytania

Jakie dodatkowe pytanie badawcze lub eksperyment warto byłoby rozważyć na podstawie dotychczasowych wyników?
