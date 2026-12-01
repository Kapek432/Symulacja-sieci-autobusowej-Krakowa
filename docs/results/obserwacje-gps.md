# Co pokazują obserwacje GPS

## Przenoszenie opóźnienia na kolejny kurs

Czy przerwa wystarcza, aby kolejny odjazd odbył się o czasie? W zwykłym TEST znaleźliśmy 45 392 pary kolejnych kursów z wiarygodnymi czasami końca i początku oraz zgodnym pojazdem. Stanowią około 56% planowych połączeń z nieujemną przerwą. Poniżej pokazano pary, w których poprzedni kurs spóźnił się co najmniej o 10 min. Udział odnosimy do liczby par w danym przedziale.

![Spóźnione odjazdy według przerwy](../figures/final-v1/gps-propagation-test.png)

| Planowana przerwa | Pary | Odjazd co najmniej 2 min po planie |
| --- | ---: | ---: |
| Poniżej 5 min | 70 | 100,0% |
| Od 5 do poniżej 10 min | 535 | 97,4% |
| Od 10 do poniżej 15 min | 1587 | 43,4% |
| Co najmniej 15 min | 5509 | 11,1% |

Po wyłączeniu 704 zależność dla spóźnień od 10 min pozostaje podobna. Przy opóźnieniu poprzednika poniżej 5 min i przerwie krótszej niż 5 min odsetek zmienia się z 49,2% do 37,5%. Wniosek o ryzyku na konkretnym obiegu wymaga więc znajomości linii, przerwy i spóźnienia poprzednika. Osobna próba CALIB obejmowała 91 356 par tego samego pojazdu i służyła do wcześniejszego rozpoznania zjawiska. [Wyniki TEST](../benchmarks/final-v1/propagation-test-summary.csv), [kontrola 704](../benchmarks/final-v1/propagation-test-without704.csv), [wykres CALIB](../figures/final-v1/gps-propagation-calib.png)

## Jakość pomiaru

W 238 parach zwykłego TEST odtworzony odjazd wyprzedzał odtworzony przyjazd poprzednika. Dla 231 par sprzeczność pozostawała po uwzględnieniu przedziałów czasu wynikających z raportowania. Odłożenie par z odwróconą kolejnością zmienia przykład dla przerwy co najmniej 15 min z 11,1% do 11,5%. W zapisanym wsparciu CALIB punktowa sprzeczność dotyczyła 625 z 91 122 par. Źródłowe raporty pokazują m.in. ponowne pojawienie się końca poprzedniego kursu po zgłoszeniu początku kolejnego. [Kohorty](../benchmarks/final-v1/chronology-cohorts.csv), [wsparcie CALIB](../benchmarks/final-v1/chronology-fit-support.csv), [przykłady raportów](../benchmarks/final-v1/chronology-source-examples.csv)

## Krótkie odstępy

Dla każdej linii, kierunku i przystanku pośredniego badaliśmy dwugodzinne grupy z co najmniej pięcioma planowymi przyjazdami i pomiarem GPS dla każdego z nich. Za krótki uznaliśmy odstęp mniejszy niż ćwierć mediany dodatnich odstępów rozkładowych grupy. Takie odstępy wystąpiły w **676 ze 184 190 par (0,37%)** na 35 liniach. Próba obejmowała pełne grupy z 61 linii, więc odsetek opisuje tę część sieci. Na następnym wspólnym przystanku odstęp nadal był krótki w 408 z 466 ocenialnych przypadków.

W dodatkowym porównaniu DES słabe sprzężenie podniosło odsetek z 0,252% do 0,261%, wobec 0,367% w GPS, przy niewielkim wzroście RMSE. Przy silniejszym sprzężeniu cztery próby przekroczyły techniczną granicę 24 godzin opóźnienia. Wynik nie dał podstaw do zmiany przyjętego wcześniej parametru sprzężenia. [Odstępy według linii](../benchmarks/final-v1/gps-headways-daily.csv), [utrzymywanie się](../benchmarks/final-v1/gps-headway-persistence-daily.csv), [próby DES](../benchmarks/final-v1/des-gps-headway-replications.csv)

Analizę można powtórzyć skryptami [GPS](../../tools/reports/analyze_gps_headways.py) i [porównania DES](../../tools/reports/compare_des_gps_headways.py) na zamrożonych wejściach. Przed wznowieniem po zmianie silnika sprawdź jego wersję względem wszystkich zapisywanych partycji. Weryfikacja samego skryptu i manifestu TEST może nie wykryć zmiany kodu silnika.

## Liczniki w Unity

Licznik pokazuje pozycje możliwe do odtworzenia w danej sekundzie z dostępną mapą. O 12:00 w scenie z 9 listopada było 325 pozycji GPS i 484 DES. Bez pozycji z flagą przerwy między kursami zostało odpowiednio 246 i 253. Model wypełnia przerwy wynikające z obiegu, a obserwacja zależy od raportowania i możliwości interpolacji. Na 122 325 sparowanych odcinkach mediana różnicy czasu jazdy DES minus GPS wynosiła 15,9 s. To porównanie jednego dnia i jednej realizacji. [Audyt liczników i postojów](../benchmarks/final-v1/replay-counts.csv), [instrukcja scen](../unity/README.md)
