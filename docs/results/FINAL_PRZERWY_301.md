# Końcowy eksperyment z przerwami linii 301

Sprawdziliśmy, co zmieni wydłużenie przerw między kursami linii 301. W wariantach +2, +5 i +8 minut przesunęliśmy w rozkładzie początek kursu z planowym startem między 15:00 a 19:00, jeśli ma poprzednika w tym samym obiegu. Tak samo przesunęliśmy wszystkie późniejsze kursy pojazdu. Kolejna kwalifikująca się przerwa dodaje następne przesunięcie. Nie skracaliśmy czasu jazdy.

Symulację wykonaliśmy na pełnym modelu DES wybranym przed TEST. Kontrola i trzy zmienione plany używają tych samych losowań pełnej sieci. Przesunięty odjazd może trafić na inne okno wspólnych zakłóceń. Nie dopasowywaliśmy parametrów do efektów eksperymentu. Kontrola techniczna sprawdza, czy obiegi niezwiązane z 301 zachowują trajektorie.

Ocena obejmuje 2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14, po 30 sparowanych powtórzeń. Wszystkie miary przyjazdu dotyczą kursów 301 w całej dobie, z pominięciem pierwszego przystanku każdego kursu. Najpierw uśredniamy powtórzenia w dobie, następnie doby z równymi wagami.

![Zmiana punktualności i rzeczywistych godzin przyjazdu](../figures/final-v1/buffer-301.png)

Na lewym wykresie wartość ujemna oznacza mniejsze spóźnienie względem własnego, zmienionego planu. Na prawym wartość dodatnia oznacza późniejszy rzeczywisty przyjazd niż w kontroli. Szare linie pokazują poszczególne doby. Te miary odpowiadają na różne pytania: bardziej punktualny autobus nie musi dojeżdżać wcześniej.

| Dodana przerwa [min] | Średnie spóźnienie względem własnego planu [s] | Zmiana spóźnienia [s] | Faktyczna zmiana godziny przyjazdu [s] | Dodatkowa zajętość pojazdów [h/dobę] |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 107,7 | 0,0 | 0,0 | 0,0 |
| 2 | 108,1 | 0,4 | 110,4 | 0,5 |
| 5 | 108,7 | 1,0 | 276,0 | 1,2 |
| 8 | 109,1 | 1,4 | 441,4 | 1,9 |

Wariant +5 min zmienił średnie spóźnienie względem własnego planu o 1,0 s, a faktyczny przyjazd przesunął średnio o 276,0 s. Dodatkowa zajętość wyniosła 1,2 h na dobę. W uzyskanych średnich dodanie przerw nie poprawiło punktualności. Różnica spóźnienia jest mała w porównaniu ze zmianą godzin przyjazdu; wynik nie uzasadnia przesuwania całego planu jako sposobu przyspieszenia podróży.

Zajętość oznacza czas od pierwszego odjazdu do ostatniego przyjazdu w obiegu, łącznie z przerwami. Jej przyrost opisuje koszt przesuniętego planu w modelu; nie wyznacza liczby dodatkowych autobusów potrzebnych do zachowania pierwotnych godzin odjazdu.

Wyniki dotyczą pięciu ustalonych dób: dwóch roboczych i trzech weekendowych. Nie obejmują zachowania pasażerów, reakcji dyspozytora ani zmiany popytu po przesunięciu rozkładu. [Wyniki dobowe](../benchmarks/final-v1/buffer-301-daily.csv) i [pełne podsumowanie](../benchmarks/final-v1/buffer-301-summary.csv).
