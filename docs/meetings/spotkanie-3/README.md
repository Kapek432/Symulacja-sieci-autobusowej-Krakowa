# Symulacja sieci autobusowej Krakowa

## Materiał na spotkanie po zamrożeniu danych

Od poprzedniego spotkania zamknęliśmy zbiór obserwacji, przeliczyliśmy końcową ocenę modeli oraz eksperymenty na rozszerzonym zbiorze testowym. Wyniki zebraliśmy we wstępnej wersji końcowego sprawozdania.

## 1. Zamrożenie danych i liczebności

Dane o ruchu zbieraliśmy sami z komunikatów GTFS Realtime. Z zapisanych raportów odtworzyliśmy czasy przyjazdów i odjazdów, a z GTFS Schedule wzięliśmy obowiązujące rozkłady. Ostatnią uwzględnioną dobą obsługi jest **19 listopada 2026 r.**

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

- **Zakłócenia na sześciu odcinkach.** W symulacji wydłużaliśmy jazdę na jednym odcinku naraz. Porównywaliśmy kursy jadące przez spowolniony odcinek oraz dalsze kursy obsługiwane przez te same autobusy z przebiegiem bez utrudnienia. Sprawdziliśmy też, czy z samego rozkładu da się przewidzieć, gdzie opóźnienie dotknie najwięcej kursów.
- **Dłuższa przerwa na linii 301.** Dodawaliśmy czas przed wybranymi kursami, przesuwając ich odjazdy i dalsze kursy tych samych pojazdów. Porównaliśmy punktualność względem zmienionego rozkładu, faktyczne przesunięcie przyjazdów i dodatkowy czas zajęcia pojazdów.
- **Autobus rezerwowy po zakłóceniu.** Sprawdziliśmy dwie zasady wyboru linii dla dodatkowego odjazdu. Pierwsza wybiera linię z największym przewidywanym opóźnieniem, a druga linię z najdłuższą przewidywaną przerwą między odjazdami. Porównaliśmy różne czasy reakcji i ich wpływ na czas oczekiwania na autobus na pętli Os. Podwawelskie.
- **Nowa linia przez Miasteczko AGH do Areny.** Porównaliśmy obecną ofertę, nową linię i dodatkowe kursy 139 i 124. W analizie rozkładów liczyliśmy cały czas podróży z dojściami i przesiadkami. W osobnej symulacji sprawdziliśmy regularność bezpośrednich odjazdów i ile autobusów potrzeba do obsługi oferty.

### Kontrole uzupełniające

- **Jakość danych GPS.** Sprawdziliśmy, czy przyjazdy i odjazdy da się ułożyć w poprawnej kolejności, czy raporty pozwalają wyznaczyć długość postoju i jak brak pomiaru jednego autobusu wpływa na pomiar odstępu.
- **Stabilność prognozy.** Powtarzaliśmy symulację dla tych samych danych i parametrów, żeby sprawdzić, jak liczba losowań zmienia przewidywane czasy przyjazdu i jak często pojawiają się skrajne czasy jazdy.
- **Dopasowanie parametrów i odtwarzanie wyników.** Przejrzeliśmy, jak zmieniała się jakość dopasowania w kolejnych próbach i czy wybrane wartości zbliżały się do ustalonych granic. Sprawdziliśmy też, czy z zapisanych obliczeń można ponownie uzyskać tabele i wykresy.

## 4. Trzy główne wnioski

1. **Najniższy błąd przyjazdu na zwykłym TEST miał DES z rozciętymi obiegami.** Obieg to lista kolejnych kursów tego samego autobusu. W uproszczonym wariancie model wyznacza czas rozpoczęcia każdego kursu niezależnie od tego, o której autobus skończył poprzedni kurs. **Wariant nadal uwzględnia wspólne zakłócenia. To samo utrudnienie na odcinku może opóźnić kilka autobusów.** Pełny DES pozwala śledzić, jak opóźnienie przechodzi między kursami tego samego autobusu. Porównanie pokazuje, jak wybór modelu zależy od tego, czy badamy dokładność godzin przyjazdu, czy przebieg zakłócenia.
2. **Krótkie odstępy były rzadkie i często utrzymywały się dalej.** Wśród par, które można było śledzić, większość nadal jechała blisko siebie na następnym przystanku. Dodanie słabego sprzężenia przyniosło jedynie niewielką poprawę odwzorowania tego zjawiska.
3. **Zasięg zakłócenia zależy od dalszych kursów pojazdu.** Po wydłużeniu jazdy o 5 min na odcinku Rondo Grunwaldzkie - Konopnickiej i na odcinku Plac Inwalidów - AGH / UR średnia liczba bezpośrednio dotkniętych kursów była taka sama (20,8 na przebieg). Dalsze opóźnienia objęły średnio 12,4 kursu na przebieg w pierwszym przypadku i 5,4 w drugim. Wielkość utrudnienia zmieniała też kolejność odcinków w rankingu.

## 5. Pytania

Jakie dodatkowe pytanie badawcze lub eksperyment warto byłoby rozważyć na podstawie dotychczasowych wyników?
