# Prezentacja końcowa

[Prezentacja PDF](main.pdf) zawiera 24 slajdy główne i jeden wprowadzający nagranie. [Źródło LaTeX](main.tex) korzysta z motywu Beamer AGH Stanisława Polaka, zaczerpniętego z prezentacji projektu XAI, i obrazów z dokumentacji symulacji.

```bash
cd docs/prezentacja
tectonic main.tex
```

## Konspekt wystąpienia

Czasy poszczególnych slajdów dają łącznie 7 min 56 s bez filmu z Unity. Na wstęp przypada 1 min 31 s, na zakłócenia, rezerwę i linię 301 przypadają 2 min 8 s, na wprowadzenie do nowych połączeń i cztery studia przypadku 3 min 4 s, na rekomendacje 52 s, na panel 9 s, a na zapowiedź filmu 12 s. W limicie 8 min 30 s zostają 34 s na film.

### Slajd 1. Symulacja propagacji opóźnień w sieci autobusowej Krakowa (12 s)

- Ten sam autobus w ciągu dnia obsługuje kilka kursów, czasem na różnych liniach. Zbudowaliśmy symulację krakowskiej sieci, żeby sprawdzić, kiedy spóźnienie przechodzi z jednego kursu na następny.

### Slajd 2. Jak zamieniliśmy rozkład i GPS w symulację? (22 s)

- Z rozkładu GTFS odczytaliśmy, które kursy wykonuje ten sam autobus. To jego obieg. Sami zbieraliśmy dane GPS i na podstawie postojów odtworzyliśmy godziny przyjazdów i odjazdów.
- W symulacji wyznaczamy te godziny dla kolejnych przystanków. Bierzemy pod uwagę, że kilka linii może jednocześnie zwolnić.
- Na podstawie 19 dni dobraliśmy parametry. Na kolejnych 9 wybraliśmy model, a ostatnie 10 zostawiliśmy na ocenę i eksperymenty. Za chwilę zobaczymy wyniki z GPS.

### Slajd 3. Kiedy opóźnienie przechodzi na następny kurs? (16 s)

- Weźmy autobusy, które przyjechały przynajmniej 10 minut po czasie. Przy planowanej przerwie od 5 do niespełna 10 minut 97,7 procent następnych kursów ruszało co najmniej 2 minuty po czasie. Przy przerwie od 15 minut było to 11,5 procent. Na kolejnym slajdzie pokażemy, jak to działa.

### Slajd 4. Czy pięć minut więcej na pętli wystarczy? (16 s)

*Wskaż oś czasu.*

- Autobus przyjeżdża o 16:12 i potrzebuje dwóch minut, żeby ruszyć dalej. Jeśli miał odjechać o 16:10, ruszy cztery minuty po czasie. Przy odjeździe zaplanowanym na 16:15 zdąży, ale pasażerowie ruszą minutę później niż w pierwszym wariancie.

### Slajd 5. Czy symulacja przybliża czasy przyjazdu z GPS? (25 s)

- Na dziesięciu dniach testowych najbliżej czasów z GPS był model, w którym każdy kurs zaczyna się niezależnie. Żeby zobaczyć, jak spóźnienie przechodzi na następny kurs, korzystamy z pełnego modelu. Jego przewaga nad samym rozkładem jest niepewna.
- Przy przerwie od 10 do niespełna 15 minut po dużym spóźnieniu model za często opóźnia kolejny odjazd. Dlatego wyniki traktujemy jako wskazówkę, które kursy sprawdzić w terenie. Na następnym slajdzie zobaczymy, jak utrudnienie na jednym odcinku wpływa na dalsze kursy.

### Slajd 6. Gdzie lokalne utrudnienie opóźni dalsze kursy? (40 s)

- Wyobraźmy sobie, że autobus traci pięć minut na jednym odcinku. Potem kończy kurs i rusza w kolejny. Jeśli na pętli nie nadrobi spóźnienia, pasażerowie następnego kursu też będą czekać. Sprawdziliśmy taki scenariusz na sześciu odcinkach, po jednym naraz.
- Spójrzmy na Rondo Grunwaldzkie i plac Inwalidów. W obu miejscach spóźniło się bezpośrednio tyle samo kursów. Słupki pokazują, na ile dalszych kursów przeszło to opóźnienie. Na każde 100 kursów spóźnionych bezpośrednio przypadało około 60 dalszych spóźnionych kursów przy Rondzie i około 26 przy placu Inwalidów.
- Dla dyspozytora to wskazówka, żeby sprawdzić też następne kursy tych autobusów. Przy silniejszym utrudnieniu kolejność odcinków może się zmienić. Na następnym slajdzie zobaczymy, jak w takiej sytuacji pomaga autobus rezerwowy.

### Slajd 7. Rezerwa skraca przede wszystkim długą przerwę (40 s)

- Tym razem utrudnienie jest między Muzeum Narodowym a Jubilatem. O 17:00 dyspozytor ma jeden wolny autobus z kierowcą. Może go wysłać na jedną z trzech linii. Jak wybrać?
- W symulacji sprawdziliśmy, co się stanie, jeśli wyślemy go tam, gdzie zapowiada się najdłuższa przerwa między odjazdami. Po dwóch minutach wybór padł na linię 124. Dodatkowy autobus odjechał w trakcie tej przerwy i skrócił jej najdłuższą pozostałą część o 4 minuty i 34 sekundy. Dla pasażerów, którzy trafiliby na tę przerwę, to kilka minut różnicy.
- Dla pasażerów wszystkich trzech linii średnie oczekiwanie skróciło się o około 4 sekundy. Przy reakcji po pięciu minutach zysk wyniósł około 6 sekund. Jeśli priorytetem jest uniknięcie długiej przerwy, patrzymy przede wszystkim na przewidywany odstęp między odjazdami.

### Slajd 8. Linia 301. Co można poprawić tą samą flotą? (36 s)

- Linia 301 często się spóźniała, więc porównaliśmy dwie zmiany godzin odjazdu z Niepołomic.
- W pierwszym wariancie dodaliśmy pięć minut przerwy na pętli i przesunęliśmy dalsze kursy tego autobusu. Przyjazdy wypadały średnio 4 minuty i 32 sekundy później. Autobusy były w sumie zajęte o około półtorej godziny dłużej dziennie.
- W drugim wariancie przesunęliśmy dwa weekendowe odjazdy z Niepołomic przy tej samej liczbie autobusów. Najdłuższa przerwa spadła z 71 do 66 minut, a średni czas oczekiwania skrócił się o 10 sekund. W dni robocze krótsza przerwa maksymalna szła w parze ze wzrostem średniego oczekiwania o 21 sekund.
- Na kolejnym slajdzie widać całą trasę linii 301.

### Slajd 9. Linia 301. Z Krakowa do Niepołomic (12 s)

*Wskaż obie pętle.*

- Linia 301 jedzie z Nowego Kleparza przez Wieliczkę do Niepołomic.
- Na kolejnym slajdzie przechodzimy do pomysłów na nowe połączenia.

### Slajd 10. Jak oceniliśmy pomysły na nowe połączenia? (20 s)

- Chcieliśmy też sprawdzić pomysły, które pojawiły się w petycji mieszkańców, we wniosku dzielnicy i podczas obrad Rady Miasta. Dodaliśmy własną propozycję połączenia AGH z Areną. W każdym przypadku pytaliśmy, co zyskają pasażerowie i ile autobusów potrzeba. Zacznijmy od Libertowa.

### Slajd 11. Libertów. Jak dojechać do Czerwonych Maków? (13 s)

- Mieszkańcy chcieli bezpośredniego autobusu do Czerwonych Maków. Miasto zapowiedziało rozmowy o częstszych kursach linii 235. Sprawdziliśmy obie propozycje, zakładając dwa dodatkowe autobusy.

### Slajd 12. Zakopianka w Libertowie (8 s)

*Wskaż Libertów, Borek Fałęcki i Czerwone Maki na mapie.*

- Tu jest Libertów. Na północ od niego leży Borek Fałęcki, a dalej na zachód są Czerwone Maki.

### Slajd 13. Jak wykorzystać dwa dodatkowe autobusy w Libertowie? (25 s)

- Ze szkoły w Libertowie do Czerwonych Maków nowa linia skracała medianę czasu dojazdu o 6 do 7 minut względem częstszych kursów 235. Do Borku Fałęckiego częstsza 235 dawała od 3 do 5 minut przewagi. W porównaniu uwzględniliśmy tylko trzy istniejące linie.
- Wybór zależy od tego, ilu mieszkańców jeździ do Czerwonych Maków, a ilu do Borku Fałęckiego.

### Slajd 14. Górka Narodowa. Jak dojechać do Parku Wodnego? (12 s)

- Dzielnica chciała poprawić wieczorny dojazd do Parku Wodnego i Czyżyn. Sprawdziliśmy, czy wystarczy zgrać odjazdy linii 128 na Rondzie Barei i co dałby bezpośredni autobus.

### Slajd 15. Pętla Górka Narodowa P+R (8 s)

*Wskaż pętlę na zdjęciu.*

- To pętla Górka Narodowa. Obie proponowane trasy prowadzą przez Park Wodny. Dłuższa jedzie dalej do Czyżyn.

### Slajd 16. Górka Narodowa. Co daje trzeci autobus? (18 s)

- Przy dwóch autobusach dojazd do Parku Wodnego był od 3,5 do 5,5 minuty krótszy niż przy obecnym rozkładzie. Trzeci autobus pozwala wydłużyć trasę do Czyżyn. W porównaniu z krótszą trasą pasażerowie zyskują od 1,2 do 5,7 minuty w drodze do Czyżyn i od 1,5 do 4,9 minuty w drodze powrotnej.
- Decyzja o trzecim autobusie zależy więc głównie od tego, ile osób jeździ do Czyżyn i z powrotem.

### Slajd 17. Kraków Płaszów. Jak podjechać pod dworzec? (12 s)

- Podczas obrad Rady Miasta padł pomysł autobusu pod dworzec w Płaszowie. Sprawdziliśmy, czy podjazd linii 143 albo autobus z Kokotowa skróciłby dojście na peron i pozwolił zdążyć na wcześniejszy pociąg.

### Slajd 18. Perony stacji Kraków Płaszów (8 s)

*Wskaż perony i położenie stacji.*

- Nawet jeśli pasażer wsiądzie do tego samego pociągu, krótsza droga na peron bez schodów robi różnicę, zwłaszcza z bagażem.

### Slajd 19. Płaszów. Krótsze dojście czy szybsza podróż? (25 s)

- W głównym wariancie z podjazdem linii 143 żadna z 5760 podróży nie była szybsza. Od przystanku przy dworcu droga bez schodów jest o około 310 metrów krótsza niż z Dworcowej 04. Pasażerowie, którzy jadą dalej autobusem, tracą cztery minuty. Osobny dowóz zająłby autobus na prawie cztery godziny dziennie.
- Decyzja o podjeździe zależy od tego, czy działają windy, ile osób skorzysta z krótszej drogi na peron i ile straci czas, jadąc dalej.

### Slajd 20. Nasz pomysł. Bezpośredni autobus z AGH do Areny (12 s)

*Wskaż przebieg na mapie.*

- Nasz pomysł to bezpośredni autobus z AGH do Tauron Areny, poprowadzony fragmentami tras 139 i 124. Przy podobnym czasie pracy autobusów można też dodać kursy na obu obecnych liniach.

### Slajd 21. AGH - Arena. Co zyskujemy za siedem autobusów? (23 s)

- Na październikowym rozkładzie sprawdziliśmy 864 podróże. Nowa linia z odjazdem co 15 minut skracała 339 z nich, a dodatkowe kursy na obecnych liniach skracały 72. W obu wariantach mediana zmiany czasu podróży wyniosła zero.
- W listopadowej symulacji na bezpośredni autobus do Areny czekało się średnio 7,7 minuty. Odjazdy co 15 minut wymagają siedmiu autobusów w szczycie. Przy odjazdach co 20 minut wystarczy sześć.
- Siedem autobusów warto rozważyć, jeśli nowa linia skróci wielu pasażerom dojazd na wydarzenia lub powrót z Areny.

### Slajd 22. Jaką decyzję można podjąć po symulacji? (16 s)

- Symulacja pomaga zdecydować, którą ofertę dopracować przy dostępnej flocie, gdzie wystarczy przesunąć odjazdy i kiedy wysłać rezerwę. Na kolejnym slajdzie pokażemy, od czego można zacząć w trzech przypadkach.

### Slajd 23. Co warto przetestować w Krakowie? (36 s)

- Przesunięcie dwóch weekendowych odjazdów linii 301 z Niepołomic skróciło najdłuższą przerwę o pięć minut przy tej samej flocie. Tę zmianę warto rozważyć, jeśli pasażerowie nadal zdążą na przesiadki.
- Autobus rezerwowy pomaga przede wszystkim osobom, które musiałyby długo czekać. To, czy stały dyżur ma sens, zależy od tego, jak często zdarzają się takie przerwy i ilu pasażerów dotyczą.
- W Libertowie nowa linia daje lepszy dojazd do Czerwonych Maków, a częstsza 235 do Borku Fałęckiego. Wybór zależy od tego, dokąd jeżdżą mieszkańcy, oraz od kosztów pracy kierowców i dojazdów z zajezdni.

### Slajd 24. Panel wyników symulacji (9 s)

- Przygotowaliśmy też panel, w którym można porównać wyniki symulacji z GPS, obejrzeć trasy na mapie i sprawdzić, co zmieniają poszczególne warianty rozkładu.

### Slajd 25. Nagranie z Unity (12 s, bez video)

- W Unity przygotowaliśmy kilka scen. Można w nich śledzić autobusy na mapie Krakowa, porównać ruch z symulacji z danymi GPS i zobaczyć, co dzieje się po utrudnieniu albo po wysłaniu autobusu rezerwowego. Na nagraniu załączonym do repozytorium widać, jak to działa.

*Odtwórz gotowe nagranie z Unity. [Folder projektu z nagraniem](https://drive.google.com/drive/folders/1Ou5NgUdetd-nhAqDQBy03UHO1_KZZ-WL?usp=drive_link).*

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
