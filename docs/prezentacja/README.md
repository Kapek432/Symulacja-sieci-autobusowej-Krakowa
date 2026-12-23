# Prezentacja końcowa

[Prezentacja PDF](main.pdf) zawiera 18 slajdów głównych i jeden do pokazu. [Źródło LaTeX](main.tex) korzysta z motywu Beamer AGH Stanisława Polaka, zaczerpniętego z prezentacji projektu XAI, i obrazów z dokumentacji symulacji.

```bash
cd docs/prezentacja
tectonic main.tex
```

## Konspekt wystąpienia

Część główna jest zaplanowana na 10 min 30 s. Pierwsze 2 min 30 s obejmują pytania organizatora, dane i ocenę modelu. Na zakłócenia, rezerwę i linię 301 przypadają 3 min 15 s, na cztery studia przypadku 3 min 40 s, a na rekomendacje 1 min 5 s. Pokaz jest osobno.

### Slajd 1. Kiedy jedno spóźnienie dotyka kilku kursów? (20 s)

- **Pytanie.** Autobus kończy kurs 12 minut po czasie. Za chwilę ma ruszyć w drugą stronę. Czy zdąży? Sprawdziliśmy, kiedy opóźnienie przechodzi na następny kurs i co może wtedy zrobić organizator transportu.

### Slajd 2. Jak wykorzystać dostępne autobusy? (30 s)

- **Dwie decyzje.** Dyspozytor może wysłać rezerwę na najbardziej spóźnioną linię albo tam, gdzie grozi najdłuższa przerwa. Planując rozkład, możemy przesunąć kursy albo dołożyć autobusy. W każdym przypadku pytamy, ile czasu zyskają pasażerowie i ile godzin będą pracować pojazdy.
- **Dane.** Z rozkładu GTFS znamy kolejność kursów. Z własnego zapisu GPS odtworzyliśmy przejazdy tych samych autobusów.

### Slajd 3. Które obiegi sprawdzić najpierw? (30 s)

- **Przerwa na pętli.** Gdy autobus przyjechał co najmniej 10 min po czasie, kolejny kurs ruszał co najmniej 2 min po czasie w 97,7% par z przerwą od 5 do poniżej 10 min. Przy przerwie od 15 min było to 11,5%. Zacznijmy od miejsc, gdzie brakuje czasu na obrót. Na różnych liniach potrzeby będą inne.

### Slajd 4. Czy pięć minut więcej wystarczy? (30 s)

- **Wskaż oś czasu.** Autobus przyjechał o 16:12. Potrzebuje dwóch minut na obrót. Jeśli miał ruszyć o 16:10, odjedzie cztery minuty po czasie. Przy planie na 16:15 zdąży, ale pasażerowie wyruszą minutę później niż w pierwszym wariancie. Sama poprawa punktualności może więc oznaczać późniejszy dojazd.

### Slajd 5. Na ile można zaufać symulacji? (40 s)

- **Prognoza.** Model wybraliśmy przed końcową oceną. Na dziesięciu dobach testowych najmniejszy błąd przyjazdu miał wariant z rozciętymi obiegami. Żeby sprawdzić, co stanie się z kolejnymi kursami, potrzebujemy pełnego modelu. Jego przewaga nad rozkładem jest niepewna, bo przedział obejmuje zero.
- **Ograniczenie.** Przy przerwach od 10 do poniżej 15 min po dużym spóźnieniu model za często opóźnia kolejny odjazd. Dlatego traktujemy wyniki jako wskazówkę, które kursy sprawdzić w terenie.

### Slajd 6. Gdzie utrudnienie opóźnia dalsze kursy? (75 s)

- **Kontrola.** Badamy jeden odcinek naraz. Planowy odjazd od 16:30 do chwili przed 17:00 kwalifikuje kurs do utrudnienia. Dodajemy pięć minut przed zastosowaniem minimum jednej sekundy jazdy. W kontroli zachowujemy te same losowania.
- **Słupki.** Liczymy kurs raz, jeśli choć jeden przyjazd był o minutę lub więcej późniejszy niż w kontroli. Szary słupek pokazuje bezpośrednio opóźnione kursy, zielony dalsze kursy tych samych autobusów.
- **Porównanie.** Przy Rondzie Grunwaldzkim i Placu Inwalidów było po 24 bezpośrednio opóźnione kursy w dzień roboczy i po 16 w weekend. To średnio po 20,8. Dalszych było 12,4 przy Rondzie i 5,4 przy Placu.
- **Czy wynik jest stabilny?** Model zawyża korelację zmian opóźnień między liniami. Zmniejszenie i wyłączenie losowego tła nie zmieniło kolejności odcinków. Zmieniła ją siła incydentu. Przy pięciu minutach prowadzi Muzeum Narodowe, przy dziesięciu Rondo Grunwaldzkie.

### Slajd 7. Dwa cele rezerwy (60 s)

- **Założenie.** Przyjmijmy ten sam incydent między Muzeum Narodowym a Jubilatem. O 17:00 na Osiedlu Podwawelskim mamy gotowy autobus z kierowcą. Porównujemy z tym samym zdarzeniem bez rezerwy.
- **Decyzja.** Wybieramy spośród linii 124, 300 i 708 według przewidywanego opóźnienia albo najdłuższej przerwy. Po dwóch minutach druga reguła wskazuje 124. Dodatkowy odjazd dzieli przerwę. Patrzymy, ile wynosi najdłuższa pozostała część.
- **Różne cele.** Skróciliśmy ją o 4 min 34 s. Średnie oczekiwanie między 17:00 a 18:00 dla trzech linii spadło o 4,4 s. Przy reakcji po pięciu minutach spadło o 5,9 s. Najlepszy moment zależy od tego, komu chcemy pomóc.

### Slajd 8. Trasa 301 (15 s)

- **Wskaż obie pętle.** Od Nowego Kleparza przez Wieliczkę do Niepołomic. Na tej linii obserwowaliśmy duże spóźnienia. Zobaczmy, co dają zmiany godzin odjazdu z Niepołomic.

### Slajd 9. Dwie zmiany rozkładu (45 s)

- **Pięć minut przerwy.** Przesunęliśmy też dalsze kursy pojazdu. Autobusy przyjeżdżały średnio o 4 min 32 s później. Planowe zajęcie taboru wzrosło o około 1,5 pojazdogodziny dziennie.
- **Ta sama flota.** Przy zmianie dwóch weekendowych odjazdów z Niepołomic najdłuższy odstęp skrócił się z 71 do 66 min. Średnie oczekiwanie spadło o 10 s. W dni robocze z Niepołomic wzrosło o 21 s mimo krótszego maksymalnego odstępu.
- **Przejście.** Zmiana godzin i nowa linia mogą też odpowiadać na różne potrzeby mieszkańców.

### Slajd 10. Petycja z Libertowa (15 s)

- **Wskaż dwa cele.** Mieszkańcy chcieli bezpośredniego dojazdu do Czerwonych Maków. Miasto rozważało częstszą 235 do Borku.

### Slajd 11. Dwa dodatkowe autobusy (40 s)

- **Ze szkoły w Libertowie.** Do Czerwonych Maków niższą medianę dała nowa linia, do Borku częstsza 235. Oba warianty potrzebują dwóch autobusów. W porównaniu do Borku ograniczyliśmy istniejącą ofertę do trzech linii. Wyszukiwarka znała czasy z całej symulacji, więc to optymistyczny wybór połączenia.
- **Decyzja.** Do Czerwonych Maków nowa linia daje około 6 do 7 minut przewagi nad częstszą 235. Do Borku to 235 jest szybsza o około 3 do 5 minut. Wybór zależy od tego, ile osób jedzie w każdą stronę.

### Slajd 12. Górka Narodowa (15 s)

- **Wskaż pętlę.** Dzielnica wnioskowała o lepszy dojazd do Parku Wodnego i Czyżyn, zwłaszcza w weekendowe wieczory.

### Slajd 13. Trzeci autobus (40 s)

- **Dwa punkty odniesienia.** Dwa autobusy skracały dojazd do Parku Wodnego o 3,5 do 5,5 min względem bazy. Trzeci pozwalał wydłużyć trasę do Czyżyn. W porównaniu z krótszą trasą zysk do Czyżyn wyniósł 1,2 do 5,7 min, w powrocie 1,5 do 4,9 min.
- **Decyzja.** Jeżeli priorytetem jest Park Wodny, krótsza trasa pozwala zostawić trzeci autobus do innych zadań. Przed wydłużeniem trasy sprawdźmy, ile osób wieczorem podróżuje do Czyżyn i wraca z Czyżyn.

### Slajd 14. Stacja Kraków Płaszów (15 s)

- **Wskaż perony.** Zestawiliśmy podjazd 143 i osobny dowóz z Kokotowa. Czy bliższy przystanek oznacza wcześniejszy pociąg?

### Slajd 15. Dojście i czas podróży (40 s)

- **Rozkłady i dojścia.** W głównym wariancie podjazd 143 nie przyspieszył żadnej z 5760 podróży. Droga bez schodów była krótsza o około 310 m względem Dworcowej 04. Trzeba sprawdzić windy. Jadący dalej tracą cztery minuty. Osobny dowóz zajmuje autobus na prawie cztery godziny dziennie.
- **Decyzja.** Osobom z bagażem krótsza droga może pomóc nawet wtedy, gdy wsiądą do tego samego pociągu. Policzmy, ile osób wysiada przy dworcu, a ile jedzie dalej i straci cztery minuty.

### Slajd 16. Własny pomysł AGH - Arena (15 s)

- **Wskaż przebieg.** Połączyliśmy fragmenty tras 139 i 124. Zamiast uruchamiać linię przez Miasteczko, moglibyśmy przy podobnej liczbie pojazdogodzin dodać kursy obu istniejących linii.

### Slajd 17. Korzyści i flota (40 s)

- **Październik.** Z 864 startów nowa linia co 15 min skracała 339 podróży, dodatkowe kursy 72. W obu wariantach mediana zmiany wyniosła zero.
- **Listopad.** W osobnej symulacji na bezpośredni autobus do Areny czekało się średnio 7,7 min. Przy takcie 15 min potrzeba siedmiu autobusów w szczycie, przy 20 min sześciu.
- **Decyzja.** Sprawdźmy, czy godziny, w których nowa linia skraca podróż, pokrywają się z rozpoczęciem i zakończeniem imprez. Od tego zależy, czy warto kierować tam siedem autobusów.

### Slajd 18. Co warto przetestować w Krakowie? (65 s)

- **Pierwszy pilotaż.** Proponujemy przesunięcie dwóch weekendowych kursów 301 z Niepołomic. Nie potrzeba dodatkowego autobusu, a najdłuższy odstęp skraca się o około pięć minut. Przed próbą sprawdzilibyśmy przesiadki. W dni robocze podobna zmiana wydłuża średnie oczekiwanie o 21 sekund.
- **Rezerwa.** Gotowy autobus pomógł głównie osobom, które trafiłyby na długą przerwę. Zanim zaplanujemy stały dyżur, sprawdźmy, jak często taka przerwa występuje i ilu pasażerów wtedy czeka.
- **Nowa oferta.** W Libertowie za te same dwa autobusy możemy poprawić dojazd do dwóch różnych celów. O wyborze między nową linią a częstszą 235 powinny zdecydować liczby pasażerów. Do rachunku kosztów trzeba też doliczyć pracę kierowców i dojazdy z zajezdni.

### Slajd 19. Pokaz dodatkowy

- **[Panel](../../README.md#panel-walidacji-i-eksperymentów).** Wybierz dzień lub linię i porównaj błędy z GPS. W eksperymentach otwórz linię 301 i wybierz weekend z Niepołomic. Pokaż najdłuższy odstęp i średnie oczekiwanie.
- **[Unity](../unity/README.md#sceny-do-pokazu).** Zatrzymaj ruch, znajdź Muzeum Narodowe i wybierz słupek. W scenie zakłócenia prześledź kurs w kontroli i z utrudnieniem.
- **Zrzuty do otwarcia na pełnym ekranie.** [Porównanie modeli](../figures/panel-walidacji/porownanie-sieci.png), [linia 301](../figures/panel-walidacji/eksperyment-linia-301.png), [wyszukiwanie](../figures/unity-demo/wyszukiwarka.png), [incydent](../figures/unity-demo/zaklocenie.png).

## Pytania do dyskusji

Numery sekcji odnoszą się do [sprawozdania](../raport/main.pdf).

- **Jak wybraliście pary kursów?** Z 81 168 par rozkładowych w 45 392 potwierdziliśmy pojazd i oba czasy. Odrzuciliśmy 238 przypadków, w których odjazd wypadał przed przyjazdem. Pozostały 45 154 pary. Sekcja 3.2.2.

- **Dlaczego pełny DES, skoro rozcięcie obiegów daje niższy RMSE?** Wybraliśmy go na SELECT spośród wariantów zachowujących obiegi. Rozcięcie poprawia prognozę przyjazdu na TEST, ale usuwa możliwość przejęcia spóźnienia przez następny kurs. Sekcje 3.3.1 i 6.4.1.
- **Jak dobrze model przenosi spóźnienie?** Dla przerwy od 10 do poniżej 15 min po przyjeździe spóźnionym od 10 min odsetki odjazdów spóźnionych od 2 min wyniosły 44,64% w GPS, 61,88% przy znanym poprzednim spóźnieniu i 67,94% w pełnym DES. Próg przyjazdu osiągnęło 1539 par GPS i średnio 791,7 w DES. Sekcja 6.1.3, tabela 6.1.
- **Na ile można ufać wspólnym zakłóceniom?** Średnia korelacja zmian opóźnienia wynosiła 0,326 w GPS, 0,753 w pełnym DES i 0,437 bez składnika wspólnego. Jedna skala dla całej sieci może nadmiernie wiązać linie. Kolejność sześciu odcinków była stabilna, czas ostatniego skutku zależał od tła. Sekcje 6.4.2 i 6.5.4.
- **Czy 30 powtórzeń wystarcza?** Na trzech dobach CALIB średnie z 30 i 1000 przebiegów różniły się o 20,7 do 23,4 s na przyjazd. Wspólne losowania mogą zmniejszyć zmienność różnic. Efekty rzędu sekund warto sprawdzić na większej próbie. Sekcja 7.2 i dodatek A.3.
- **Dlaczego wyłączono sprzężenie od odstępu?** Przy γ = 0,001 zgodność z GPS poprawiła się nieznacznie, przy γ = 0,01 przerwano cztery przebiegi. Na 179 krótkie odstępy występują w około 0,02% par DES wobec 0,81% w GPS. Sekcja 6.2.2.
- **Czy ponad milion przyjazdów to niezależne obserwacje?** Kursy łączą obiegi i warunki dnia. Losujemy całe doby ze zwracaniem. W głównej ocenie jest 10 zwykłych dób TEST. Sekcje 5.4.4 i 6.3.3.
- **Jak ocenić nową linię bez historii GPS?** Przenosimy parametry i sprawdzamy skutki alternatywnych ustawień oraz przesunięć odjazdów. Transfer oceniliśmy na sześciu odłożonych liniach. Wyszukiwanie po zakończeniu symulacji daje optymistyczne przesiadki. Sekcje 6.3.2 i 6.7-6.9.
- **Czy nowe połączenie się opłaci?** Oszacowaliśmy czas podróży i pracę taboru. Brakuje potoków pasażerów, kosztów załóg oraz dojazdów z zajezdni. Sekcje 7.3 i 8.3.
- **Czy szybsza reakcja rezerwy jest zawsze lepsza?** Reakcja po 2 min najbardziej skróciła przerwę, po 5 min dała największą poprawę średniego oczekiwania. Porównujemy z tym samym incydentem bez rezerwy. Sekcja 6.6.3.
- **Dlaczego liczniki w Unity są różne?** W analizowanym przebiegu o 12:00 po pominięciu postojów różnica spadła ze 159 do 7. Dostępność pozycji w GPS zależy od raportowania pojazdu podczas przerw. Sekcja 6.11.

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
