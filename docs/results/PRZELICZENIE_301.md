# Aktualna ocena DES i zapasu w obiegach linii 301

Analiza obejmuje 20 i 27 października oraz 6 listopada 2026 r., po 30 wspólnych ziaren na dobę. Dla każdego z czterech wariantów wykonaliśmy 90 przebiegów, łącznie 360. Parametry linii pochodzą z [aktualnego dopasowania](../../configs/experiments/301.yaml); dane do kalibracji obejmują wyłącznie 5, 7, 9, 12 i 13 października. Początkowy odjazd każdego kursu następuje najwcześniej o godzinie rozkładowej, po uwzględnieniu dostępności pojazdu i wymaganego postoju.

## Dokładność względem GPS

Na wspólnej próbie 229 początkowych odjazdów i 6197 przyjazdów średni błąd bezwzględny wyniósł odpowiednio 211,3 i 440,3 s. Średnie nadają każdej dobie taką samą wagę i obejmują wszystkie 30 ziaren. Dokładność względem GPS oceniamy dla niezmienionego rozkładu. Dla rozkładu z dodatkowym zapasem mierzymy efekt interwencji w modelu; obserwacje GPS nie pochodzą z tak zmienionej oferty.

[Ocena stabilności na 1000 dodatkowych ziaren](PILOT_OGONA_301.md). [Agregaty, przedziały i pochodzenie wyników](../benchmarks/scheduled-refit-301.json).

## Dodatkowy zapas przez przesunięcie rozkładu

Dla kursów 301 z planowym początkiem w oknie 15:00-19:00 dodaliśmy 2, 5 lub 8 minut przerwy przed kursem. Przesunęliśmy jego odjazd i dalszy plan tego samego pojazdu. Zachowaliśmy liczbę pojazdów, przypisanie kursów do obiegów, czasy jazdy i postoju na przystankach. Wszystkie warianty używają tych samych losowań z pełnej sieci. To zmiana oferty rozkładowej: autobus dostaje więcej czasu przed odjazdem, ale rusza później.

Poniższe średnie obejmują wszystkie przyjazdy 301 poza pierwszym przystankiem w całej dobie, także kursy poza oknem interwencji. Każda doba ma taką samą wagę. Spóźnienia liczymy jako dodatnią część odchylenia od planu; przyjazd przed czasem wnosi zero.

| Wariant | Średnie dodatnie opóźnienie wobec pierwotnego planu [s] | Wobec własnego planu [s] | Średnia zmiana godziny przyjazdu [s] |
| --- | ---: | ---: | ---: |
| Bez zmiany przerw | 329,3 | 329,3 | 0,0 |
| Przerwa +2 min | 412,4 | 313,0 | +87,5 |
| Przerwa +5 min | 552,7 | 297,8 | +228,2 |
| Przerwa +8 min | 701,2 | 289,9 | +376,7 |

Przy zapasie pięciu minut spóźnienie wobec przesuniętego planu maleje średnio o 31,4 s, ale przyjazd następuje o 3 min 48 s później. Dłuższy zapas poprawia punktualność wobec nowego planu, a jednocześnie opóźnia faktyczną godzinę dojazdu. Sam spadek opóźnienia wobec przesuniętego rozkładu nie dowodzi korzyści dla pasażera.

Liczba obiegów pozostaje taka sama. Średni planowy czas zajęcia pojazdów całej sieci rośnie odpowiednio o 0,8, 2,0 i 3,2 godziny na dobę. To rozpiętość od pierwszego do ostatniego kursu obiegu, bez modelu pracy kierowcy.

## Kontrola i ograniczenia

Symulacja obejmuje kompletne obiegi zawierające 301, wraz z kursami innych linii na tych samych pojazdach. Losowania powstają na pełnej sieci. Dla ziarna 21 w każdej dobie sprawdziliśmy wariant bez zmiany i zapas pięciu minut wobec pełnej symulacji miasta; wszystkie sześć porównań było zgodnych przy tolerancji 0,000001 s. Przyspieszenie wymaga gamma=0 i zewnętrznego wspólnego zakłócenia.

Wyniki dotyczą wybranych trzech dób i parametrów 301. Kolejne ziarna nie zwiększają liczby obserwowanych dni. Po końcowym zamrożeniu danych powtórzymy kalibrację i ocenę na uzgodnionym podziale próby.

## Odtworzenie

```bash
uv run python tools/network_experiments/evaluate_scheduled_301.py
uv run python tools/reports/summarize_scheduled_301.py
```

Pełne przebiegi znajdują się w ignorowanym `data/processed/301-current-v2`. Publiczny JSON zawiera SHA parametrów, danych i kodu oraz wyniki sparowanych powtórzeń i przedziały różnic. Dane surowe pozostają poza Gitem.
