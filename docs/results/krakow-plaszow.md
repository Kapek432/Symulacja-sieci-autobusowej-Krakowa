# Dowóz do dworca Kraków Płaszów

W dyskusji Rady Miasta nad koncepcją dla rejonu Wielickiej i Prokocimskiej pojawiła się możliwość linii autobusowej do dworca. Plan nie określał szczegółowego rozkładu ani przebiegu tej linii. Sprawdziliśmy więc dwie własne propozycje dla istniejących ulic: podjazd wybranych kursów 143 pod dworzec i osobny dowóz od Kokotowa. [Stenogram sesji z 21 stycznia 2026 r., s. 103 i 112](https://bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=643816), [dokumenty wniosku](https://www.bip.krakow.pl/?dok_id=236968)

Porównanie planowe na 13-15 listopada 2026 r. obejmuje Kabel, Prokocim Rynek, Bieżanów Szkołę i Złocieniową, z podróżami do Krakowa Głównego i na lotnisko. W bazie uwzględniono dojście do bliższej stacji, istniejące autobusy i tramwaje, SKA1 oraz wybrane połączenia z tabeli Tarnów - Kraków. Model zakłada marsz 1,25 m/s oraz 3 min zapasu na pociąg. Sprawdziliśmy też 0,9 m/s, 5 min zapasu i dwa możliwe perony. [Rozkład SKA1](https://bilety.kolejemalopolskie.com.pl/brepo/panel_repo/2026/10/16/r0udb2/ska1-zrj-25-x-12-xii-26.pdf), [rozkład Tarnów - Kraków](https://kolejemalopolskie.com.pl/brepo/panel_repo/2026/10/16/uac5h4/ska3-zrj-25-x-12-xii-26.pdf), [macierz dojść](../../configs/scenarios/plaszow-walks.csv)

- **Podjazd 143.** Przy podstawowych założeniach godzina dotarcia pozostała taka sama w 5760 parach. W części podróży można było dojść do peronu krótszą drogą. Dojście bez schodów od Dworcowej 04 oszacowano na 564-582 m, a od pętli na 253-271 m. Podjazd kosztuje osoby jadące dalej 4 min i zużywa część przerw potrzebnych na wyrównanie opóźnień.
- **Osobny dowóz.** Przy odjazdach o :55 szybszy dojazd o co najmniej minutę wystąpił w 8 z 720 prób z Kabla i w 12 z 720 ze Złocieniowej dla każdego celu. Wariant wymagał jednego pojazdu przez około 3 godz. 50-53 min na dobę. Ustawienie odjazdu o :45 nie skracało żadnej z badanych podróży.

Wynik nie uzasadnia osobnej stałej linii, jeśli jej celem miałoby być przyspieszenie podróży do centrum i na lotnisko przy badanej ofercie. Podjazd 143 może mieć wartość dla pasażerów z bagażem i osób potrzebujących krótszego dojścia. Do wyboru potrzebne są liczebności wysiadających i jadących dalej, rzeczywiste czasy oczekiwania przy windach oraz potwierdzenie dostępności stanowiska. Analiza dotyczy obecnego układu ulic z badanego okresu. Nowa zabudowa może zmienić źródła i kierunki podróży.

## Odtworzenie

Potrzebny jest listopadowy GTFS MPK oraz te same archiwa Mobilis i tramwajów co dla [Górki Narodowej](gorka-narodowa.md#odtworzenie). `compare_plaszow_access` odtwarza pierwszy pilotaż z Kabla. Poniższe polecenie liczy rozszerzone porównanie.

~~~bash
uv run python -m tools.journeys.compare_plaszow_journeys \
  --bus data/processed/final-v1-extended-test/raw-inputs/static/GTFS_KRK_A_20261113_122531.zip \
  --inputs data/processed/scenarios/gorka-narodowa-rozeznanie --output data/processed/scenarios/plaszow-pilot/porownanie-szersze-nowe.csv
~~~
