# Prezentacja końcowa

[Prezentacja PDF](main.pdf) zawiera 19 slajdów głównych i jeden do pokazu. [Źródło LaTeX](main.tex) korzysta z motywu Beamer AGH Stanisława Polaka, zaczerpniętego z prezentacji projektu XAI, i obrazów z dokumentacji symulacji.

```bash
cd docs/prezentacja
tectonic main.tex
```

## Konspekt wystąpienia

Pogrubienia to hasła do szybkiego zerknięcia podczas mówienia. Dopowiedzenia pomagają przygotować własne zdania, a szczegóły liczb można zachować na pytania. Część główna ma orientacyjnie 10 min 30 s. Slajd 20 jest do dodatkowego pokazu.

### Slajd 1. Temat projektu (20 s)

- **Jedno spóźnienie, kilka kursów** - gdy autobus kończy kurs za późno, może później ruszyć także w następny. Chcieliśmy odtworzyć ten mechanizm dla krakowskiej sieci.
- **Decyzje transportowe** - użyliśmy symulacji, żeby porównać konkretne wybory: uruchomienie linii, zmianę godzin odjazdu i wysłanie autobusu rezerwowego.

### Slajd 2. Dane i działanie modelu (55 s)

- **Rozkład GTFS** - skrót od *General Transit Feed Specification*. To standard zapisu rozkładów komunikacji. Główna symulacja obejmuje sieć autobusową MPK. Z jej rozkładu wiemy, gdzie autobus ma się zatrzymać, w jakiej kolejności, o której ma odjechać i jakie kursy przypisano temu samemu pojazdowi.
- **GTFS Realtime i GPS** - sami zbieraliśmy publikowane na bieżąco raporty o pozycjach autobusów. Z kolejnych raportów postoju odtworzyliśmy przybliżone godziny przyjazdów i odjazdów. Dzięki temu mamy obserwacje, z którymi możemy porównać symulację.
- **DES** - po angielsku *Discrete Event Simulation*, czyli symulacja zdarzeń dyskretnych. Model wyznacza czasy kolejnych przyjazdów i odjazdów. Gdy na pętli zabraknie czasu na nadrobienie spóźnienia, autobus może ruszyć w kolejny kurs z opóźnieniem. Autobusy jadące tym samym odcinkiem mogą też odczuć wspólne spowolnienie.
- **CALIB, SELECT, TEST** - na 19 dobach dobraliśmy parametry modelu, np. skalę wahań czasu jazdy. Na kolejnych 9 wybraliśmy pełny DES do eksperymentów. Po zamrożeniu tej konfiguracji oceniliśmy dokładność wszystkich wariantów i przeprowadziliśmy eksperymenty na 10 zwykłych dobach TEST. Zwykła doba oznacza tutaj typowy dzień roboczy lub weekend. Dni związane ze świętami i zmianą czasu oznaczyliśmy osobno.

### Slajd 3. Czy model przybliża czasy przyjazdu? (30 s)

- **Co porównujemy** - dla tego samego kursu i przystanku zestawiamy godzinę przyjazdu odtworzoną z GPS z godziną z rozkładu albo z prognozą modelu. Na 10 dobach mieliśmy około 1,16 mln takich przyjazdów.
- **RMSE** - *Root Mean Square Error*. To miara błędu w sekundach, w której duże pomyłki ważą więcej. Najpierw liczyliśmy ją osobno dla każdej doby, a potem braliśmy średnią. Im niższa liczba, tym bliżej do obserwacji GPS.
- **Pełny DES i rozcięte obiegi** - na TEST najniższy RMSE uzyskał DES z rozciętymi obiegami, około 229 s. Dla pełnego DES było to 236 s, a dla rozkładu 257 s. Oba warianty DES zachowują wspólne zakłócenia na odcinkach. Pełny DES pozwala też śledzić, jak opóźnienie przechodzi na kolejne kursy tego samego pojazdu. Dlatego nadaje się do badania dalszych skutków utrudnień.

### Slajd 4. Libertów i petycja mieszkańców (15 s)

- **Petycja i odpowiedź miasta** - mieszkańcy chcieli bezpośredniego autobusu do Czerwonych Maków. Miasto wskazało możliwość wzmocnienia istniejącej 235.
- **Dwa warianty** - nowa linia Borek Fałęcki - Libertów - Czerwone Maki albo częstsze kursy 235. Zbadaliśmy dojazd z Libertowa do obu punktów przesiadkowych.

### Slajd 5. Libertów na mapie (10 s)

- **Zakopianka na południe od Krakowa** - wskaż punkt wykonania zdjęcia rozbudowy DK7, a potem pokaż, gdzie względem Libertowa leżą Borek Fałęcki i Czerwone Maki. To dwa cele dojazdu w tabeli na kolejnym slajdzie.

### Slajd 6. Libertów - co dają dwa autobusy? (50 s)

- **Ten sam nakład** - porównujemy obecny rozkład z dwiema zmianami, z których każda wymaga dwóch dodatkowych autobusów. Tabela pokazuje medianę całego czasu podróży ze szkoły w Libertowie. Połowa sprawdzanych podróży mieściła się w tym czasie.
- **Czerwone Maki** - około 65 min w bazie, 54 min po wzmocnieniu 235 i 47-48 min przy nowej linii. W tym kierunku większą poprawę daje nowa trasa.
- **Borek Fałęcki** - około 52 min w bazie, 30 min po wzmocnieniu 235 i 33-34 min przy nowej linii. Tutaj korzystniejsze są częstsze kursy 235. Zakresy dla nowej linii wynikają z użycia dwóch zestawów parametrów symulacji.
- **Decyzja dla organizatora** - przy tej samej liczbie autobusów wynik zależy od celu podróży. Do wyboru potrzebna jest informacja, ilu mieszkańców jeździ w stronę Borku, a ilu w stronę Czerwonych Maków.

### Slajd 7. Górka Narodowa i uchwała dzielnicy (15 s)

- **Skąd pomysł** - Zarząd Dzielnicy IV zgłosił pomysł połączenia przez Park Wodny do Czyżyn. Problemem były trudne przesiadki wieczorem i w weekendy.
- **Przesiadka albo bezpośredni dojazd** - można lepiej zgrać odjazdy linii 128 na Rondzie Barei albo uruchomić autobus przez Park Wodny. Sprawdziliśmy dwie długości takiej trasy.

### Slajd 8. Pętla Górka Narodowa P+R (10 s)

- **Gdzie zaczyna się trasa** - wskaż pętlę na północy Krakowa przy al. 29 Listopada. W kolejnym kroku pokażemy przejazd na wschód, do Parku Wodnego i dalej w stronę Czyżyn.

### Slajd 9. Górka Narodowa - po co trzeci autobus? (40 s)

- **Dwie trasy na mapie** - obie prowadzą z Górki Narodowej przez Park Wodny. Krótsza kończy się w Mistrzejowicach, a dłuższa dojeżdża do Czyżyn Dworca. Zgranie linii 128 pomagało na przesiadce przy Rondzie Barei.
- **Dwa autobusy na krótszej trasie** - krótsza trasa pozwalała zaoszczędzić średnio od 3,5 do 5,5 min w dojeździe do Parku Wodnego w weekendowy wieczór. Zakres wynika z porównania kilku ustawień godzin odjazdu.
- **Trzeci autobus dla Czyżyn** - dodatkowy pojazd był potrzebny do obsługi dłuższej trasy. Dawał korzyść przede wszystkim osobom jadącym do Czyżyn i z powrotem. Wydłużenie warto ocenić na podstawie liczby takich podróży.

### Slajd 10. Kraków Płaszów - podjazd pod dworzec (15 s)

- **Pomysł z sesji Rady Miasta** - przy dyskusji o rejonie Wielickiej i Prokocimskiej pojawiła się możliwość dowozu autobusowego pod stację. Sprawdziliśmy go dla podróży z przesiadką na pociąg do Krakowa Głównego albo na lotnisko.
- **Dwa warianty** - część kursów 143 mogłaby podjechać na pętlę przy pl. Braci Dudzińskich. Druga możliwość to osobny autobus z Kokotowa.

### Slajd 11. Stacja Kraków Płaszów na mapie (10 s)

- **Od autobusu do peronu** - wskaż stację na południowy wschód od centrum. Zdjęcie pokazuje perony. Liczyliśmy, ile pieszy musi przejść do peronu od przystanku przy ulicy i od pętli przy stacji.

### Slajd 12. Płaszów - krótsze dojście czy szybsza podróż? (45 s)

- **Około 310 m mniej pieszo** - z pętli przy stacji droga bez schodów do peronu jest o około 310 m krótsza niż od Dworcowej 04. Ma to znaczenie np. dla osób z bagażem. Godzina dotarcia do celu zależy też od odjazdu pociągu.
- **Cztery minuty dla jadących dalej** - przejazd przez pętlę wydłuża podróż osób, które zostają w 143. Przed zmianą trzeba porównać, ilu pasażerów zyska krótsze dojście, a ilu spędzi więcej czasu w autobusie.
- **Prawie cztery godziny pracy dodatkowego autobusu** - osobny dowóz dawał szybszy dojazd przy niewielu spośród badanych godzin startu. Jeśli celem jest dostęp do peronów, podjazd 143 jest wariantem wartym dokładniejszej oceny.

### Slajd 13. Własny pomysł - linia AGH - Arena (40 s)

- **Bezpośrednia podróż** - zaproponowaliśmy linię od Przybyszewskiego przez Miasteczko Studenckie AGH i Plac Inwalidów do TAURON Areny. Wskaż początek, Miasteczko i Arenę na mapie.
- **Fragmenty 139 i 124** - zachodnia część korzysta z przebiegu 139, a dalsza z przebiegu 124. Sprawdziliśmy, czy lepiej połączyć je w nową trasę, czy dodać kursy do tych dwóch istniejących linii.
- **Podobna praca autobusów** - warianty dobraliśmy tak, żeby autobusy były zajęte przez podobną liczbę godzin, razem z przerwami z rozkładu.

### Slajd 14. AGH - Arena - czas podróży i flota (55 s)

- **864 badane starty** - chodzi o zestaw dni, pór wyjścia i kierunków między Klubem Studio a wejściem nr 1 Areny. Każdy wariant ocenialiśmy dla tych samych startów. Liczyliśmy czas od drzwi do drzwi, z dojściem, czekaniem, jazdą i przesiadkami.
- **339 kontra 72** - na październikowym rozkładzie nowa linia co 15 min dawała szybszą podróż niż oferta bazowa dla 339 startów. Dodatkowe kursy 139 i 124 skracały podróż dla 72 startów. Zysk zależał od godziny i dostępnych przesiadek.
- **Siedem albo sześć autobusów** - oferta co 15 min potrzebuje 7 autobusów w szczycie. W osobnej listopadowej symulacji średni czas oczekiwania na bezpośredni autobus z Miasteczka w stronę Areny wyniósł 7,7 min. Przy odjazdach co 20 min wystarczało 6 pojazdów.
- **Popyt w godzinach wydarzeń** - wybór częstotliwości zależy od tego, ilu pasażerów potrzebuje połączenia o konkretnych porach, zwłaszcza przed wydarzeniami w Arenie i po nich.

### Slajd 15. Jak daleko przechodzi opóźnienie? (1 min)

- **Gdzie i kiedy dodaliśmy 5 min** - w jednej próbie zmienialiśmy jeden odcinek w kierunku pokazanym strzałką. Dłużej jechały kursy, które według rozkładu miały odjechać z początku tego odcinka między 16:30 a 17:00.
- **Szary i zielony słupek** - szary liczy opóźnione kursy objęte spowolnieniem. Zielony liczy dalsze kursy tych samych autobusów, które przejęły opóźnienie. W obu grupach liczyliśmy kurs raz, jeśli choć jeden przyjazd był o minutę lub więcej późniejszy niż w symulacji bez utrudnienia.
- **Rondo Grunwaldzkie i Plac Inwalidów** - na obu odcinkach opóźniły się po 24 kursy w dzień roboczy i po 16 w weekend. Średnia z sześciu dni roboczych i czterech weekendowych to po 20,8. Zielony słupek pokazuje dodatkowo średnio 12,4 dalszego kursu przy Rondzie i 5,4 przy Placu.
- **Co z tego wynika dla dyspozytora** - podobny ruch w miejscu utrudnienia może oznaczać różną liczbę problemów później. Warto sprawdzić, dokąd te autobusy jadą dalej i ile czasu mają na wyrównanie opóźnienia.

### Slajd 16. Kiedy wysłać autobus rezerwowy? (55 s)

- **Incydent przy Jubilacie** - wzięliśmy z poprzedniego eksperymentu spowolnienie o 5 min od Muzeum Narodowego do Jubilatu. O 17:00 dyspozytor ma jeden autobus gotowy na Os. Podwawelskim i może go wysłać na linię 124, 300 albo 708.
- **Dwie zasady decyzji** - pierwsza szuka najbardziej opóźnionej linii, a druga linii, na której grozi najdłuższa przerwa między odjazdami. Przy reakcji po dwóch minutach reguła najdłuższej przerwy wskazała linię 124. Obie zasady dały w tym przypadku zbliżony efekt.
- **4 min 34 s i 4,4 s** - pierwszy wynik mówi, o ile skróciła się najdłuższa pozostała część przerwy po decyzji. Drugi to skrócenie średniego oczekiwania dla trzech linii łącznie. Porównujemy z tym samym incydentem bez dodatkowego autobusu.
- **Jednym kursem można wypełnić lukę** - największą korzyść odnoszą osoby, które trafiłyby akurat na tę długą przerwę. Przy decyzji o utrzymywaniu rezerwy potrzebujemy też wiedzieć, ile kosztuje gotowość pojazdu i ile osób na tym korzysta.

### Slajd 17. Linia 301 - co poprawić w rozkładzie? (55 s)

- **Dlaczego 301** - w przeglądzie danych z pięciu dni roboczych miała najwyższe średnie spóźnienie. Sprawdziliśmy, czy pomogłoby dodanie czasu na pętli lub inne rozłożenie istniejących przerw.
- **Dodatkowe 5 min przerwy** - wydłużyliśmy wybrane postoje i przesunęliśmy dalsze kursy tego autobusu. Pasażerowie docierali średnio o 4 min 32 s później. Punktualność względem przesuniętego planu się nie poprawiła.
- **Dwa weekendowe odjazdy z Niepołomic** - korekta ich godzin przy tej samej liczbie autobusów i czasie pracy skróciła najdłuższą przerwę z około 71 do 66 min. Średnie oczekiwanie skróciło się o 10 s. W dni robocze również można było skrócić największą przerwę, ale przeciętne oczekiwanie wzrosło.
- **Od czego zacząć** - warto przyjrzeć się dwóm weekendowym odjazdom i sprawdzić, jak korekta wpłynie na przesiadki oraz przerwy kierowców.

### Slajd 18. Linia 301 - przebieg trasy (15 s)

- **Nowy Kleparz - Niepołomice Dworzec** - pokaż trasę z Krakowa przez Rondo Grunwaldzkie, Wieliczkę i Podłęże. Wskaż pętlę w Niepołomicach, z której ruszały dwa weekendowe kursy omówione na poprzednim slajdzie.

### Slajd 19. Co organizator może zrobić z wynikami? (35 s)

- **Wybrać ofertę do dopracowania** - na przykład w Libertowie te same dwa autobusy można skierować tam, gdzie jest większe zapotrzebowanie na dojazd.
- **Skorygować konkretne godziny** - przypadek 301 pokazuje, gdzie można poprawić rozkład w granicach obecnej floty. Warto jednocześnie sprawdzić średnie oczekiwanie, najdłuższą przerwę i przesiadki.
- **Ustalić, kiedy uruchamiać rezerwę** - porównać długość przerwy, której można uniknąć, z kosztem gotowości. Do decyzji wdrożeniowych potrzebna jest jeszcze liczba pasażerów w badanych relacjach i porach oraz koszty obsługi.

### Slajd 20. Pokaz dodatkowy

- **Panel walidacji i eksperymentów** - wybierz linię i dobę, a potem wskaż, jak zmienia się błąd modeli względem GPS. W zakładce z eksperymentami pokaż jeden przypadek omawiany wcześniej, np. warianty dojazdu do Parku Wodnego. [Instrukcja uruchomienia panelu](../../README.md#panel-walidacji-i-eksperymentów)
- **Odtwarzanie w Unity** - zatrzymaj odtwarzanie, wyszukaj przystanek i pokaż jeden kurs na mapie. W scenie incydentu można zobaczyć przebieg kontroli i prześledzić autobus po dodaniu utrudnienia. [Sceny do pokazu](../unity/README.md#sceny-do-pokazu)

## Pytania do dyskusji

- **Czemu pełny DES do eksperymentów, skoro wariant z rozciętymi obiegami ma niższy błąd?** W obydwu zachowujemy wspólne zakłócenia na odcinkach. Pełny model dodatkowo przekazuje opóźnienie na kolejny kurs pojazdu. Ten mechanizm jest potrzebny, gdy pytamy, które dalsze kursy odczują utrudnienie.
- **Czy krótki czas reakcji jest zawsze najlepszy?** Przy 2 min najbardziej skróciła się długa przerwa, a przy 5 min uzyskaliśmy największą poprawę średniego oczekiwania, o około 6 s. To przypadek jednego dodatkowego odjazdu z Os. Podwawelskiego.
- **Czy wyniki mówią, że nowa linia się opłaci?** Dają porównanie czasów podróży oraz wymaganej floty. Do oceny ekonomicznej potrzebujemy liczby pasażerów w poszczególnych relacjach i kosztów obsługi.
- **Na ile można ufać wspólnym zakłóceniom?** Pełny DES zawyżał zgodność zmian opóźnienia różnych linii. Interpretując scenariusz, sprawdzamy, czy wniosek dotyczy następstwa kursów jednego autobusu, czy ruchu wielu pojazdów na tym samym odcinku.

[Sprawozdanie](../raport/main.pdf), [ocena modeli](../results/ocena-modeli.md), [Libertów](../results/libertow.md), [Górka Narodowa](../results/gorka-narodowa.md), [Kraków Płaszów](../results/krakow-plaszow.md), [AGH - Arena](../results/agh-arena.md), [zakłócenia](../results/zaklocenia-sieci.md), [autobus rezerwowy](../results/autobus-rezerwowy.md), [linia 301](../results/linia-301.md)

## Zdjęcia

- Libertów, rozbudowa Zakopianki (9 czerwca 2026 r.), GDDKiA, Oddział Kraków. [Komunikat GDDKiA](https://www.gov.pl/web/gddkia-krakow/do-krakowa-jednym-pasem), [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/).
- Pętla Górka Narodowa P+R (2024), Kamil Czaiński. [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Krak%C3%B3w%2C_G%C3%B3rka_Narodowa%2C_p%C4%99tla_tramwajowa_Park%2BRide_03.jpg), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- Perony Kraków Płaszów (2025), Nenea hartia. [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Krak%C3%B3w_P%C5%82asz%C3%B3w_train_station.01.jpg), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

Zdjęcia z Wikimedia Commons pochodzą z pomniejszonych wersji dostępnych w serwisie. Zdjęcie GDDKiA osadzono w całości.

## Mapy lokalizacyjne

Trzy mapy zestawione ze zdjęciami pokazują Kraków i Libertów w tym samym zasięgu. Podkład wybranych dróg i rzek pochodzi z wycinka © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) z 19 października 2026 r. Punkty orientacyjne pochodzą z archiwalnego GTFS MPK z 13 listopada 2026 r. Centrum oznaczono w rejonie Placu Wszystkich Świętych, a Nową Hutę przy Placu Centralnym.

- **Libertów.** Punkt na Zakopiance oznacza miejsce wykonania zdjęcia z drona według współrzędnych zapisanych w pliku fotograficznym GDDKiA. [Komunikat i galeria zdjęć](https://www.gov.pl/web/gddkia-krakow/do-krakowa-jednym-pasem)
- **Górka Narodowa.** Punkt oznacza sfotografowaną pętlę w rejonie ulicy Papierni Prądnickich i alei 29 Listopada. [Lokalizacja pętli](https://www.krakow.pl/aktualnosci/278782,26,komunikat,otwarcie_petli__gorka_narodowa_p_r____tak_pojada_autobusy_i_tramwaje.html), [współrzędne zdjęcia](https://commons.wikimedia.org/wiki/File:Krak%C3%B3w%2C_G%C3%B3rka_Narodowa%2C_p%C4%99tla_tramwajowa_Park%2BRide_03.jpg)
- **Kraków Płaszów.** Punkt oznacza stację kolejową według katalogu PKP PLK. Pętla autobusowa znajduje się przy placu Braci Dudzińskich. [Katalog stacji](https://portalpasazera.pl/KatalogStacji?stacja=Krak%C3%B3w+P%C5%82asz%C3%B3w), [wykaz przystanków](https://ztp.krakow.pl/wp-content/uploads/2024/08/uchwala_VII10324_przystanki_ogolnodostepne.pdf#page=6)
- **Linia 301.** Mapa pokazuje główny wariant trasy w obu kierunkach według rozkładów obowiązujących w dobach TEST od 7 do 19 listopada 2026 r. W tym okresie oba przebiegi były takie same w poszczególnych dobach. [Geometria z GTFS](../benchmarks/final-v1/test-route-map.json), [podkład OpenStreetMap](../benchmarks/final-v1/panel-basemap.json)
