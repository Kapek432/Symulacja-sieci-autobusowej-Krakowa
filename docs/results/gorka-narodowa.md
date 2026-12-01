# Górka Narodowa - dojazd do Parku Wodnego i Czyżyn

Uchwała Zarządu Dzielnicy IV wskazywała słabo zgrane przesiadki, szczególnie wieczorem i w weekendy. Do porównania wzięliśmy ofertę z listopada 2026 r., już po uruchomieniu tramwaju do Mistrzejowic. Sprawdziliśmy korektę 128 przy Rondzie Barei, nową linię do Parku Wodnego oraz jej wydłużenie do Czyżyn Dworca. [Uchwała dzielnicy](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=532330), [zmiany ZTP](https://ztp.krakow.pl/wszystkie-aktualnosci/kmk/pierwsze-zmiany-w-siatce-polaczen-juz-wkrotce-co-zmieni-sie-po-otwarciu-tramwaju-do-mistrzejowic.html)

![Porównanie przebiegów](../figures/gorka-narodowa/gorka-trasy.png)

Planowe porównanie uwzględniało dojścia z historycznego OSM, 1,25 m/s marszu, minutę zapasu i maksymalnie jedną przesiadkę. Następnie dla trzech dób sprawdziliśmy po dziesięć realizacji DES. Na identycznej siatce startów w weekendowy wieczór planowa mediana z Górki Narodowej do Parku Wodnego wyniosła 30,7 min w bazie i 29,2 min przy krótkiej linii. Po uwzględnieniu opóźnień było to 34,4 min w bazie i 31,2-31,5 min po dodaniu linii. Korekta 128 poprawiła niektóre przesiadki przy Rondzie Barei, ale niewiele zmieniła czas typowej całej podróży.

Przesunięcie godzin nowej linii o 5 min w obie strony pozwoliło sprawdzić, czy efekt jest zasługą pojedynczego układu rozkładu. W weekendowy wieczór krótka oferta nadal oszczędzała średnio 3,5-5,5 min w dojeździe do Parku Wodnego i 4,9-6,0 min w powrocie. Wydłużenie do Czyżyn wnosiło dodatkowo 1,2-5,7 min w podróży do dworca i 1,5-4,9 min w powrocie. [Porównanie godzin odjazdu](../figures/gorka-narodowa/gorka-czasy.pdf)

Jeżeli celem jest Park Wodny, krótsza trasa pozwala uzyskać większość korzyści dwoma autobusami i za około 15,4 pojazdogodziny. Wydłużenie wymaga trzeciego pojazdu i około 7,5 dodatkowych pojazdogodzin na dobę. Decyzja o wydłużeniu zależy od liczby podróży na odcinku za Parkiem Wodnym. Przed zmianami trzeba sprawdzić długość i dostępność dojść, w tym uwarunkowania przesiadek na Rondzie Barei.

## Odtworzenie

Potrzebne są archiwalne rozkłady autobusów MPK i Mobilis oraz tramwajów, wycinek OSM i zapisane dojścia z katalogu wejść. Sumy wejściowe są w manifeście wyników. [Archiwum tramwajów](https://mobilitydatabase.org/feeds/gtfs/mdb-1270), [archiwum Mobilis](https://mobilitydatabase.org/feeds/gtfs/mdb-2598)

~~~bash
uv run python -m tools.journeys.compare_gorka_offers \
  --bus data/processed/final-v1-extended-test/raw-inputs/static/GTFS_KRK_A_20261113_122531.zip \
  --inputs data/processed/scenarios/gorka-narodowa-rozeznanie --output data/processed/scenarios/gorka-narodowa-oferty-nowe
uv run python -m tools.journeys.compare_gorka_des \
  --inputs data/processed/scenarios/gorka-narodowa-rozeznanie --plan data/processed/scenarios/gorka-narodowa-oferty-nowe \
  --output data/processed/scenarios/gorka-narodowa-des-nowy --replications 10 --departure-sensitivity
uv run python -m tools.journeys.summarize_gorka_des data/processed/scenarios/gorka-narodowa-des-nowy
~~~
