# Gdzie lokalne zakłócenie opóźni kolejne kursy?

Organizator może kierować uwagę na miejsca z dużą liczbą przejazdów albo na odcinki, po których autobusy mają niewiele czasu przed kolejnym kursem. Porównaliśmy oba podejścia na sześciu skierowanych odcinkach i dziesięciu zwykłych dobach TEST. Odcinki wybraliśmy z rozkładu 6 listopada według liczby planowych przejazdów co najmniej dwóch linii w badanym oknie. Ich środki dzieliło przynajmniej 750 m.

Na jednym odcinku wybieraliśmy kursy z planowym odjazdem od 16:30 do chwili przed 17:00. Dawkę 2, 5 lub 10 min dodawaliśmy przed ograniczeniem czasu jazdy do co najmniej 1 s. Przy dawce 2 min w 70 z 32 520 ekspozycji przyrost względem kontroli nie osiągnął minuty. Przy 5 i 10 min próg osiągnęły wszystkie eksponowane kursy. Kontrola zachowywała ten sam rozkład, obiegi i losowania. Wykonaliśmy po 30 par dla każdej doby, lokalizacji i dawki. Kurs liczył się jako opóźniony, gdy przynajmniej jeden przyjazd wypadł co najmniej minutę później niż w kontroli. Osobno liczyliśmy kursy z planowym przejazdem w oknie i pozostałe kursy, które przejęły opóźnienie.

![Skutki zakłóceń zależnie od odcinka i wielkości](../figures/final-v1/disruptions-dose.png)

Przy dawce pięciu minut na odcinku Muzeum Narodowe -> Jubilat skutki objęły średnio **13,9 dalszego kursu**. Rondo Grunwaldzkie -> Konopnickiej i Plac Inwalidów -> AGH / UR miały po 20,8 bezpośrednio opóźnionych kursów, a dalszych odpowiednio 12,4 i 5,4 na dobę. Przy dawce 10 min najwyższy wynik miał odcinek Rondo Grunwaldzkie -> Konopnickiej. Kolejność lokalizacji zależy od skali zakłócenia, a przedziały dla części odcinków się pokrywają.

W [kontroli wrażliwości](kontrole-test.md) osłabienie i wyłączenie losowego tła zachowało kolejność odcinków dla każdej dawki. Zmieniały się liczby kursów i czas ostatniego skutku.

Liczba przejazdów pomaga wskazać miejsca do sprawdzenia. Przy dawce 10 min wskaźnik oparty na rozkładzie przerw i obiegach miał w badanej próbie wyższą średnią zgodność z rankingiem DES (korelacja rang 0,808 wobec 0,630). Dla mniejszych dawek wskaźnik obiegów dawał stały ranking. Wniosek dotyczy wybranych miejsc i rozkładów. Jeżeli skutki utrzymywały się do końca obiegu, czas ich zaniku pozostaje nieznany.

[Wyniki dla dawek i lokalizacji](../benchmarks/final-v1/disruptions-summary.csv), [wyniki dobowe](../benchmarks/final-v1/disruptions-daily.csv), [rankingi](../benchmarks/final-v1/rankings-summary.csv), [odtworzenie i scenariusze](../model/eksperymenty.md), [pokaz incydentu w Unity](../unity/README.md#sceny-do-pokazu)
