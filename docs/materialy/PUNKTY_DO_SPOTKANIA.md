# Punkty do wykorzystania w materiale na kolejne spotkanie

Stan zestawienia bieżącego: 26.11.2026. Dokument zbiera wyniki i odnośniki, które można wybrać przy późniejszym składaniu finalnego materiału na spotkanie. Zakres będzie uzupełniany w miarę dalszych prac. Nie ustala kolejności, czasu wystąpienia ani terminu spotkania.

## Aktualny wybór na spotkanie 27.11.2026

Bieżący [materiał dla prowadzącego](../meetings/spotkanie-3/README.md), [szczegółowe wyniki](../meetings/spotkanie-2/README.md) i [konspekt pokazu](../meetings/spotkanie-2/KONSPEKT.md) korzystają z [końcowej serii](../results/FINAL_WYNIKI.md): dane do 19 listopada, 10 zwykłych dób TEST i trzy nietypowe osobno, 155 dopasowań lokalnych. Dodatkowa [analiza krótkich odstępów](../results/FINAL_KROTKIE_ODSTEPY.md) ma własną próbę GPS i ograniczenia odtwarzania. Historyczne planowe podróże do Areny pozostają osobnym studium z 6, 8 i 14 października.

Poniższe zestawienie zachowuje stan z 12 listopada i wcześniejszych prac. Służy jako archiwum, a jego odnośników do raportów nie należy odczytywać jako identyfikacji końcowego modelu.

## Archiwum: wyniki po korekcie startów (12.11.2026)

Aktywny materiał na spotkanie jest w [spotkanie-2/README.md](../meetings/spotkanie-2/README.md). Modele, zakłócenia, rezerwę, przykład 301, operacyjną nową linię i eksporty Unity przeliczono po ponownym dopasowaniu z czekaniem na początku kursu. [Stan i ograniczenia](../results/PRZELICZENIE_STARTOW_DES.md).

Pełny eksperyment nowej linii obejmuje po 30 powtórzeń w trzech dobach. Przy takcie 15 min wskaźnik oczekiwania wynosi 7,726 min do Areny i 7,519 min w przeciwnym kierunku. To miara regularności bez dojścia i przesiadek; planowe porównanie podróży od wejścia do wejścia pozostaje osobną analizą. [Aktualny raport](../results/M5_S6_NOWA_LINIA.md).

## Uzupełniona ocena i skany

- Przenoszenie na inne linie: DES bez danych ocenianej linii miał niższy RMSE niż rozkład na pięciu z sześciu linii. Lokalny fit poprawił cztery, a pogorszył dwie, przy tych samych trzech ziarnach i dniach. [Pełna ocena](../results/PRZENOSZENIE_DES_NA_INNE_LINIE.md).
- Powtórzono pełne skany zapasu, kaskad i interakcji po nowym dopasowaniu. Skutki krótkiego zapasu są znacznie większe niż dalszy zysk z jego podwojenia, ale zmiana planu ma koszt i przesuwa godziny oferty. Silne sprzężenie często wyprowadza model poza domenę. [Nowy raport i wykresy](../results/PONOWIONE_EKSPERYMENTY_DES.md).

## Nowy widok 3D miasta w Unity

- Teksturowany model MSIP Kraków 2023 w widoku z góry, z doczytywaniem szczegółów przy zbliżeniu i pełnym interfejsem wyboru autobusu, podświetlania linii, powiększenia i tempa odtwarzania. Pokaz DES 06.11.2026, 07:30-08:00 obejmuje 539 trajektorii i 141 linii. [Punkt w materiale spotkania](../meetings/spotkanie-2/README.md#widok-miasta-w-unity).
- Na M1 Pro: mediana klatki 12,4 ms dla całego miasta i 5,8 ms podczas przesuwania/zoomu. Start około 6 s z przycięciem; pokrycie MSIP nie obejmuje całego zasięgu podmiejskiego. [Instrukcja i ograniczenia](../unity/UNITY_MSIP_CITY.md), [raport pomiarów](../benchmarks/msip_city_2026-11-12.json).

## Archiwalne zestawienie sprzed korekty startów

Poniższe wyniki DES pozostają historią wcześniejszego modelu; nie są oceną nowego rejestru. Rozkładowe podróże, geometria i statystyki wyłącznie GPS nie zależą od poprawki startów.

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

## Nowa linia - jak wybrano przebieg

- [Audyt relacji przez Miasteczko AGH i Arenę](../audits/S6_MIASTECZKO_ARENA.md) porównuje kandydata Bronowice Małe-Arena z przedłużeniem do Czyżyn Dworca. Wariant do Areny można złożyć z fragmentów 199/124; planowe szacunki wynoszą 48-50 min w jedną stronę i 45-47 min z powrotem na kompletnych komórkach audytu.
- Audyt ujawnił brak dobrych par odjazd-przyjazd na pierwszym odcinku dawcy 199, zmiany przebiegu 124 między dniami oraz odcinki z wyłącznie nocnymi dawcami na przedłużeniu do Czyżyn. Braki nie zostały zamienione w zerowe czasy lub udokumentowaną przewagę nowej oferty.
- Po kontroli terminali wybrano Przybyszewskiego - Miasteczko AGH - TAURON Arena, po 21 przystanków w obu kierunkach. Wszystkie 40 skierowanych odcinków ma wsparcie obserwacyjne u linii-dawców, choć dwa odcinki powrotu mają plan tylko w jednym dniu kalibracji. [Projekt eksperymentu](../superpowers/specs/2026-11-05-s6-agh-arena-design.md) · [Audyt ulic i terminali](../audits/S6_ULICE_I_TERMINALE.md).

## Wyniki eksperymentu nowej linii

- [Pełne wyniki](../results/M5_S6_NOWA_LINIA.md): Przybyszewskiego - Miasteczko AGH - Arena, dwa kierunki, trzy częstotliwości i trzy zestawy parametrów. 90 sparowanych jednostek i 1170 realizacji; źródła i kod zamrożone.
- Przy ofercie co 15 min: 96 kursów, 7 bloków i około 82,4 dodatkowej pojazdogodziny/dzień. Wzmocnienie pełnych 139/124 ma podobny koszt, z rozbieżnością około 0,57%.
- Nowa bezpośrednia oferta daje wskaźnik W około 7,75 min do Areny i 7,56 min powrotu. Baseline nie ma bezpośrednich kursów między tymi słupkami w badanym zbiorze, dlatego jego W pozostaje nieokreślone. W opisuje pokrycie pełnych odstępów.
- Na czterech wspólnych podrelacjach nowa linia ma większe oszacowane spadki W niż dobrane kosztowo wzmocnienie. Dodatkowe kursy dawców obsługują także inne relacje, więc potrzebna jest szersza ocena popytu i przesiadek przed oceną globalną.
- Ograniczenia: przeniesione parametry nowej linii, gamma=0, brak modelu popytu, przesiadek i wpływu dodatkowych autobusów na korki. Wynik nie jest formalnym zatwierdzeniem przejezdności lub dostępności pętli.

## Czas podróży pasażera do TAURON Areny

- Przy odjazdach co 15 min nowa linia skróciła planowy czas podróży Klub Studio - wejście nr 1 Areny w 339 z 864 porównań (39,2%), a wzmocnienie istniejących linii w 72 (8,3%). Zapytania obejmują oba kierunki. Mediana sparowanej zmiany względem obecnej siatki wyniosła zero dla całej relacji. [Porównanie i przykład z przesiadką](../audits/S83_WYNIKI.md).
- Przy częstotliwości 15 min nowa linia kosztuje 82,39 pojazdogodziny dziennie, a wzmocnienie 82,86. Przy 20 min odpowiednio 69,95 i 71,06. To planowe godziny zajęcia pojazdów wraz z przerwami w obiegach. [Koszt nowej oferty i wzmocnienia](../results/M5_S6_NOWA_LINIA.md#koszt-oferty).
- Porównanie uwzględnia marsz, oczekiwanie, autobusy, tramwaje i przesiadki. Dotyczy planowego rozkładu. Rozkład popytu, opóźnienia i zapełnienie pojazdów nie są w nim modelowane.

## Pokaz nowej linii w Unity

- Scena `BusReplayNowaLinia` pokazuje oba kierunki, przystanki, postoje i opóźnienia autobusów. W widoku prezentacyjnym są takty 15 i 20 min, oznaczenie „hipotetyczna linia autobusowa” oraz przyciski kadru całej trasy, Miasteczka AGH i Areny. [Instrukcja uruchomienia](../unity/UNITY_S6.md).
- Pomarańczowy pokazuje przebieg trasy, a niebieski odcinki do sprawdzenia. Przykłady to tor skrętu przy Pilotów/Ułanów oraz rozbieżność położenia słupka przy Dworcu Głównym Wschód. [Znaczenie oznaczeń](../unity/UNITY_S6.md#co-oznacza-kolor-niebieski).
- Pokaz odtwarza jedną replikację z 14.10.2026. Porównanie pasażerskie obejmuje trzy dni i ma osobne wyniki. Geometria, model pojazdu i oznaczenia służą demonstracji scenariusza, a rzeczywisty przejazd i dostępność miejsca postoju wymagają potwierdzenia.

[Zrzut całej trasy](../figures/s84/s6-widok-trasy.jpg) · [Ortofotomapa przy Miasteczku AGH](../figures/s84/s6-miasteczko-ortofoto.jpg).

## Cała sieć autobusowa w Unity i porównanie GPS z DES

- [Symulacja całej sieci](../results/WYNIKI_M6.md) obejmuje 158 linii i 10 292 kursy. Osobne sceny `BusReplayDesCity` i `BusReplayComparisonCity` pokazują pełny DES albo jego zestawienie z GPS na wspólnym zegarze. [Instrukcja scen](../unity/UNITY_CITY.md#des-i-porównanie-gps-z-des-dla-całego-miasta).
- Przykład o 11:58:04: w scenie 322 GPS i 481 DES, z czego bez flagi postoju 250 i 252. Spośród 374 raportujących ID GPS do rozkładu i doby dopasowano 372. Różnica liczników wynikała w tej chwili głównie z pozycji oznaczonych jako postoje, które źródła wyznaczają inaczej. [Wykres całej doby i metodyka](../results/M6_AUDYT_LICZNIKOW.md).
- Osobne porównanie na tych samych kursach: dla 123 450 sparowanych odcinków mediana różnicy DES minus GPS wyniosła +14,1 s. Wynik dotyczy jednej doby, demonstracyjnego przebiegu DES i podzbioru odcinków z dobrymi obserwacjami.

## Gdzie zakłócenie najbardziej rozchodzi się po obiegach

- [Mapa i ranking sześciu lokalizacji](../results/M6_MAPA_ZAKLOCEN.md) porównują po 30 sparowanych symulacji z dawką +5 min w oknie 16:30-17:00. W badanym zestawie najwięcej kursów pośrednio dotknął odcinek Muzeum Narodowe → Jubilat, średnio 13,8 na replikację przy progu 60 s.
- W scenie `BusReplayCityIncident` można przełączyć kontrolę i incydent o 16:42 na wspólnym zegarze. Pokaz używa 35 bloków z jednego przebiegu. Ranking obejmuje całą sieć modelową.

## Tematy do uzupełnienia przed finalnym materiałem

- Dopisywać wyłącznie wykonane i sprawdzone kolejne prace, z wynikiem, źródłem i ograniczeniem. Dobór punktów do finalnego dokumentu nastąpi bliżej spotkania.
- Synteza efektów interwencji i kosztów jest zapisana. Pełny zestaw wizualizacji M6 i eksport korytarza do Unity mają własne zadania.

## Pochodzenie ilustracji

Wybrane figury znajdują się w docs/figures/m5. Liczby pochodzą z zapisanych eksperymentów m5-full-fixed-c4-v2, m5-cascades-full-v1 i m5-bunching-full-v2 w ignorowanym data/processed/scenarios. Tytuły ilustracji nie zawierają numerów zadań GitHuba; poprawki prezentacji są odrębne od zamrożonych wyników i nie zmieniają ich wartości. Polecenie odtworzenia oraz sumy źródeł i figur zapisano w [instrukcji](../model/SCENARIUSZE.md#ilustracje-do-materiałów) i docs/figures/m5/sources.json.
