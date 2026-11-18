# Rankingi podatności odcinków na zakłócenia

Sprawdziliśmy, czy z samego rozkładu można uporządkować sześć ustalonych lokalizacji podobnie jak według liczby kolejnych opóźnionych kursów w DES. Dla każdego dnia i dawki 2/5/10 min porównujemy dwa wcześniej istniejące wskaźniki. Pierwszy to liczba przejazdów odcinka w oknie 16:30-17:00. Drugi przenosi dodatkowe opóźnienie po planowych obiegach, odejmując nieujemne przerwy i dodając dawkę za każdy przejazd utrudnionego odcinka; liczy dalsze kursy z co najmniej 60 s opóźnienia.

Wzór drugiego wskaźnika zachowano dokładnie z historycznej implementacji bdc80c3d, sprzed końcowej serii. Nie dostrajaliśmy go do nowych efektów. Wartości dla nowych rozkładów przeliczono już po udostępnieniu końcowych wyników; jest to retrospektywne sprawdzenie stałej heurystyki, a nie nowy prospektywnie zamrożony eksperyment. Predyktory GTFS zapisano oddzielnie od efektów DES.

Efekt DES to średnia liczba kolejnych kursów z dodatkowym opóźnieniem co najmniej 60 s, po 30 sparowanych seedach na dobę. Korelację rang liczymy osobno dla każdej doby i dawki, po sześciu lokalizacjach. Remisy dostają średnie rangi, a stały ranking ma brak korelacji, zamiast zera.

![Zgodność rankingów z końcowymi skutkami DES](../figures/final-v1/disruption-rankings.png)

Punkty pokazują poszczególne doby, linie średnią z ocenialnych korelacji. Liczbę ocenialnych dób podano w tabeli. Nie jest to korelacja po wszystkich kursach ani ocena całej sieci. Wyższa wartość oznacza lepszą zgodność kolejności lokalizacji z wynikami tego modelu.

| Dawka [min] | Liczba przejazdów: średnia rho | Przerwy i obiegi: średnia rho | Ocenialne doby wskaźnika obiegów |
| ---: | ---: | ---: | ---: |
| 2 | 0.727 | brak (stały ranking) | 0 |
| 5 | 0.750 | brak (stały ranking) | 0 |
| 10 | 0.675 | 0.793 | 5 |

Dla dawek 2 i 5 min wskaźnik przerw i obiegów wskazuje zero dalszych kursów we wszystkich lokalizacjach, więc nie tworzy rankingu. DES nadal pokazuje skutki pośrednie: prosty wskaźnik pomija losowe opóźnienie istniejące przed incydentem i minimum obrotu. Przy 10 min wskaźnik staje się zróżnicowany i ma wyższą średnią korelację niż liczba przejazdów. To wynik tych przypadków, nie uniwersalna przewaga bardziej złożonego wzoru.

## Ograniczenia

Sześć lokalizacji i pięć dób to mała próba. Heurystyka obiegów i DES współdzielą strukturę planu, więc ich zgodność nie potwierdza przewidywania rzeczywistych incydentów. Wskaźnik nie uwzględnia minimum obrotu ani losowych składników modelu. Nie zmieniamy jego wzoru, progów ani lokalizacji po obejrzeniu wyników.

[Wartości wskaźników i efekty](../benchmarks/final-v1/rankings-cases.csv), [korelacje dobowe](../benchmarks/final-v1/rankings-daily.csv). Brak statystycznego dowodu uniwersalnej przewagi jednego rankingu; wyniki opisują te rozkłady, dawki i lokalizacje.
