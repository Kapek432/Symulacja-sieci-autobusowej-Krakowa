# Punkty do wykorzystania w materiale na kolejne spotkanie

Stan zestawienia: 05.11.2026. Dokument zbiera wyniki i odnośniki, które można wybrać przy późniejszym składaniu finalnego materiału na spotkanie. Zakres będzie uzupełniany w miarę dalszych prac. Nie ustala kolejności, czasu wystąpienia ani terminu spotkania.

## Postęp od poprzedniego spotkania

- [Poprzedni materiał](../meetings/2026-10-30/KONSPEKT.md) obejmował model, dopasowanie kandydata 179 i pokaz Unity GPS/DES. Od tego czasu wykonano kontrolowane eksperymenty rezerwy, kaskad i interakcji autobusów, z wieloma replikacjami i niepewnością.
- Te eksperymenty korzystają z wcześniejszego zamrożonego rejestru M4 i jawnego kontekstu chronologicznego. Nie przypisujemy ich wyników nowemu kandydatowi 179 ze spotkania październikowego.
- Materiał można rozszerzyć o następne ukończone prace przed przygotowaniem finalnego dokumentu. Poniższe punkty są propozycjami treści opartymi na zapisanych wynikach.

## Efekty interwencji i koszty - punkty z syntezy

- [Synteza M5](../results/M5_SYNTEZA.md) porządkuje efekty, koszty i granice porównywalności. Nie wskazano jednej najlepszej interwencji, ponieważ modele, zakresy miar i budżety są różne.
- Pętla: historyczny reset ilorazu median wynosi 83,6%, CI [82,7%; 84,0%]. To statystyka obserwacyjna wybranych par kursów, nie przyczynowy efekt dodania rezerwy ani procent każdego pojedynczego opóźnienia.
- Więcej kursów na 179 w historycznym S3: W -18,70 s, ale sigma_e +77,72 s względem kontroli przebudowy; 17 zamiast 13 bloków i +60,8917 h zajęcia bloków dziennie. Mniej kursów daje niższe opóźnienia, lecz W rośnie o 134,00 s. Niższe opóźnienie samo nie oznacza lepszej oferty.
- Holding do 60 s, reference: agregat sigma_e całej 179 spada opisowo o 12,44%, a mediana czasu kursu rośnie o 30,586 s; dodatkowy postój wynosi 1,9647 h pojazdów dziennie. Lokalny spadek W za kontrolą jest większy od spadku w agregacie linii. Limit 60 s nie jest wybranym optimum.
- Priorytet q=0,5 na dwóch odcinkach daje mały efekt regularności, a CI zmiany mediany czasu całego kursu obejmuje zero w obu kontekstach. Zmniejszenie podpisanego szumu nie jest empirycznym testem konkretnego buspasa.
- Wszystkie te liczby mają własne baseline, definicje i konteksty opisane w syntezie. Nie sumować ich do wspólnego zysku dla pasażera; nie oszacowano popytu, kosztów pieniężnych ani wartości czasu.

## Rezerwa na pętli i propagacja opóźnień

- Pytanie: jak zmiana rezerwy wpływa na zasięg zakłócenia i jego wygaszenie?
- Wykonano city i podzbiór 27 linii, trzy źródła, osiem rezerw, pięć amplitud, trzy dni i N=30/dzień: 21600 realizacji z własnymi kontrolami i sparowaną niepewnością.
- Największa zmiana zasięgu występuje między mnożnikami 0,25 i 0,5. Empiryczna granica wygaszenia zależy od źródła i amplitudy; nie wykazano jednego uniwersalnego progu.
- Zwiększenie rezerwy przesuwa godziny oferty i kosztuje czas pojazdów. Kontrola m=1 normalizuje zbyt krótkie przerwy, więc nie jest oryginalnym GTFS. Wynik nie stanowi rekomendacji pomnożenia zapasów ZTP.
- Źródło liczb, definicji i ograniczeń: [pełny skan rezerwy](../results/M5_33_PELNY_C4.md).

![Zasięg propagacji przy różnych rezerwach](../figures/m5/reserve-city-c4.png)

## Kaskady po pojedynczym incydencie

- Pytanie: ile kolejnych kursów dotknie zaburzenie +300 s na jednym odcinku jednego kursu?
- Wybrano po 100 różnych kursów na panel/dzień przed odczytem efektów, trzy dni i N=30: 54000 sparowanych szoków, 108000 logicznych realizacji. Przedziały uwzględniają powtarzane źródła i wspólne losowe tło.
- Średni rozmiar kaskady city wynosi około 7,97 kursu przy ćwierci rezerwy, 1,38 przy kontroli i 1,16 przy podwojeniu. Wynik jest warunkowy na modelu i populacji źródeł.
- Około 80% ogona city przy małej rezerwie dochodzi do granicy dostępnego łańcucha z nadal dodatnim efektem. Koniec historii nie potwierdza naturalnego wygaszenia. Sam kształt wykresu log-log nie dowodzi prawa potęgowego.
- Źródło liczb, przedziałów i definicji: [rozkłady kaskad](../results/M5_34_KASKADY.md).

![Rozkłady wielkości kaskad](../figures/m5/cascade-ccdf.png)

## Interakcje autobusów i regularność odstępów

- Pytanie: jak siła sprzężenia gamma zmienia regularność odstępów i częstość bliskich par?
- Wykonano korytarz sześciu linii i osobną 179, oba zakresy interakcji, siedem wartości gamma, trzy dni i N=30/dzień. 2520 prób: 1077 kompletnych trajektorii i 1443 przekroczenia jawnej domeny modelu.
- Dla izolowanej 179, scope=route, gamma=0.01 zwiększa CV_h z 0,194 do 0,221, a udział bliskich par z 0,028% do 0,225%. Przedziały i sparowane różnice są w raporcie.
- Dodatnia gamma wzmacnia błąd odstępu: bardziej opóźniony autobus otrzymuje dodatni przyrost na następnym odcinku; autobus z mniejszym opóźnieniem może odrabiać czas, z zachowaniem minimum jazdy.
- Silniejsze sprzężenie często wyprowadza model poza domenę opóźnienia jednej doby. Całe realizacje mają jawny status; średnie/CI nieważnego wariantu nie są liczone tylko z jego poprawnej części. Nie wykazano realistycznego progu zbijania ani nie dopasowano nowej dodatniej gamma do danych.
- Źródło liczb, niepewności, domeny i protokołu: [analiza interakcji](../results/M5_35_ZBIJANIE.md).

![Regularność odstępów i granice domeny](../figures/m5/bunching-gamma.png)

## Dostępne ilustracje trajektorii

- Statyczny i animowany Marey: plan w szarości, symulacja w kolorze, wspólny zegar, dzień i kursy. Oś pionowa to pozycja przystanku na jednym wariancie 179, a nie mapa miasta.
- Wybrano 06.10, rep=0, scope=route i gamma=0/0.01/0.05. Poranny przykład ilustruje mechanikę; nie wyszukiwano godziny największego efektu. Wynik całego dnia opisują statystyki replikacji.
- Panel „Outside model domain” oznacza odrzucenie całej doby tej realizacji; nie zastąpiono go dogodniejszym przykładem. Pokaz pochodzi z Pythona. Rozszerzenie replayu Unity jest osobną pracą.

![Trajektorie 179 na wspólnym zegarze](../figures/m5/bunching-marey.png)

![Animacja trajektorii 179](../figures/m5/bunching-marey.gif)

## Tematy do uzupełnienia przed finalnym materiałem

- Dopisywać wyłącznie wykonane i sprawdzone kolejne prace, z wynikiem, źródłem i ograniczeniem. Dobór punktów do finalnego dokumentu nastąpi bliżej spotkania.
- Synteza efektów interwencji i kosztów jest zapisana. Pełny zestaw wizualizacji M6 i eksport korytarza do Unity mają własne zadania.
- Hipotetyczna nowa linia jest zapisana w [zadaniu eksperymentu](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/75). Wymaga celu relacji, wykonalnych obiegów i porównania z wzmocnieniem obecnej oferty przy podobnym budżecie pojazdogodzin. Nie jest jeszcze wykonanym wynikiem; bez modelu popytu ocena dotyczy podaży i niezawodności.

## Pochodzenie ilustracji

Wybrane figury znajdują się w docs/figures/m5. Liczby pochodzą z zapisanych eksperymentów m5-full-fixed-c4-v2, m5-cascades-full-v1 i m5-bunching-full-v2 w ignorowanym data/processed/scenarios. Tytuły ilustracji nie zawierają numerów zadań GitHuba; poprawki prezentacji są odrębne od zamrożonych wyników i nie zmieniają ich wartości. Polecenie odtworzenia oraz sumy źródeł i figur zapisano w [instrukcji](../model/SCENARIUSZE.md#ilustracje-do-materiałów) i docs/figures/m5/sources.json.
