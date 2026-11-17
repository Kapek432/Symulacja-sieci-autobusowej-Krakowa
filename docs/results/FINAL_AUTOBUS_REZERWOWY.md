# Końcowe porównanie reguł autobusu rezerwowego

Sprawdziliśmy, na którą linię wysłać jeden dostępny autobus rezerwowy z Os. Podwawelskiego po zakłóceniu Muzeum Narodowe -> Jubilat. Incydent dodaje pięć minut jazdy przy planowych odjazdach z odcinka między 16:30 a 17:00. O 17:00 podejmujemy decyzję dla jednej z trzech ofert odjeżdżających ze słupka Os. Podwawelskie 01: linii 124 do TAURON Areny Kraków Al. Pokoju 03, linii 300 do Kraków Airport 01 albo linii 708 do Bronowic Małych 08.

Reguła opóźnienia wybiera linię z największym prognozowanym opóźnieniem następnego odjazdu. Reguła przerwy wybiera najdłuższy prognozowany odstęp między poprzednim a następnym odjazdem. Prognoza korzysta z rozkładu i wykonanych do 17:00 zdarzeń. Pozostałą jazdę poprzednika szacuje według planu. Nie zna przyszłych opóźnień. Przy remisie wybieramy niższy numer linii.

Rezerwa odjeżdża po 2, 5 lub 10 minutach od decyzji. Linia kwalifikuje się, jeśli przewidywany odjazd rezerwy dzieli prognozowaną przerwę, pozostawiając co najmniej 60 s od obu sąsiednich odjazdów. Gdy nie ma takiej oferty, autobus pozostaje na miejscu. Każdą regułę oceniamy osobno: obie dysponują tym samym pojedynczym zasobem.

Oceniliśmy 2026-11-07, 2026-11-08, 2026-11-09, 2026-11-13, 2026-11-14, po 30 sparowanych powtórzeń. Daje to 150 symulacji incydentu i 1350 ocen oferty z uwzględnieniem kontroli oraz czasów reakcji. Model i parametry wybrano przed TEST. Wyników nie użyto do ich ponownego dopasowania.

## Co mierzymy

Średni czas do odjazdu to oczekiwanie osoby przychodzącej równomiernie między 17:00 a 18:00 i wybierającej konkretną linię. Najpierw liczymy je dla każdej z trzech ofert, następnie nadajemy liniom równe wagi. Nie używamy liczby pasażerów ani rozkładu popytu.

Druga miara dotyczy przerwy między regularnymi odjazdami otaczającymi 17:00. Jeśli rezerwa ją dzieli, bierzemy większą z dwóch części; następnie maksimum spośród trzech linii. Ocenę wykonujemy na przyszłych odjazdach już po podjęciu decyzji. Nie jest to najdłuższa przerwa w całej dobie ani w całej sieci.

![Wpływ reguły i czasu reakcji na ofertę trzech linii](../figures/final-v1/reserve-bus.png)

Wartości ujemne oznaczają poprawę względem kontroli z incydentem, bez rezerwy. Pas pokazuje 95% przedział bootstrapowy z losowania całych pięciu dób, przy zachowaniu parowania reguł. Wynik ma zakres tych dwóch dni roboczych i trzech weekendowych.

| Reakcja [min] | Reguła | Czas do odjazdu [s] | Zmiana czasu do odjazdu [s] | Zmiana największej części przerwy [s] | Wysłanie rezerwy [%] |
| ---: | --- | ---: | ---: | ---: | ---: |
| 2 | Bez rezerwy | 416,0 | 0,0 | 0,0 | 0,0 |
| 2 | Największe opóźnienie | 411,6 | -4,5 | -279,5 | 100,0 |
| 2 | Najdłuższa przerwa | 411,5 | -4,5 | -283,8 | 100,0 |
| 5 | Bez rezerwy | 416,0 | 0,0 | 0,0 | 0,0 |
| 5 | Największe opóźnienie | 409,8 | -6,2 | -219,3 | 100,0 |
| 5 | Najdłuższa przerwa | 409,8 | -6,2 | -219,3 | 100,0 |
| 10 | Bez rezerwy | 416,0 | 0,0 | 0,0 | 0,0 |
| 10 | Największe opóźnienie | 413,4 | -2,6 | 0,0 | 18,7 |
| 10 | Najdłuższa przerwa | 413,4 | -2,6 | 0,0 | 18,7 |

## Co wynika z porównania

W badanej próbie obie reguły dają bardzo zbliżone wyniki. Przy reakcji 2 min wybór według najdłuższej przerwy zmniejsza średni czas do odjazdu o 4,5 s, a największą część przerwy o 283,8 s. Przy reakcji 5 min średni czas do odjazdu zmniejsza się o 6,2 s, lecz skrócenie największej części przerwy jest mniejsze. To różne cele: najlepszy moment dodatkowego odjazdu zależy także od wybranej miary, nie tylko od szybkości reakcji. Mały wpływ na średnią uwzględnia wszystkie trzy linie i całą godzinę, podczas gdy autobus dodajemy tylko raz do jednej oferty.

## Różnice decyzji

Liczba przypadków, w których reguły wybrały inną linię lub jedna z nich pozostawiła autobus na miejscu:

- Reakcja 2 min: 2 z 150 par doba/seed.
- Reakcja 5 min: 0 z 150 par doba/seed.
- Reakcja 10 min: 0 z 150 par doba/seed.

## Założenia i koszt

Przyjęliśmy, że autobus i kierowca są dostępni na Os. Podwawelskim o 17:00. Interwencja dodaje jeden odjazd wybranej oferty, bez usuwania regularnego kursu i bez zmiany jego trajektorii. Ocena dotyczy oferty na tym terminalu. Nie symulujemy przejazdu nowego pojazdu przez całą trasę, dalszego przydziału ani powrotu rezerwy; nie wyznaczamy więc całkowitego kosztu dyżuru. Tabela źródłowa zawiera planowy czas jednokierunkowego kursu jako pomocniczą miarę zakresu usługi.

Wynik nie potwierdza skuteczności w całym mieście. Nie uwzględnia zapełnienia pojazdów, popytu, reakcji dyspozytora ani wpływu nowego autobusu na ruch. [Wyniki dobowe](../benchmarks/final-v1/reserve-bus-daily.csv), [pełne podsumowanie i przedziały](../benchmarks/final-v1/reserve-bus-summary.csv), [wybrane linie i brak wysłania](../benchmarks/final-v1/reserve-bus-choices.csv).
