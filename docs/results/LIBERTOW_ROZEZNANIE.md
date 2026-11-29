# Libertów - dojazd do Czerwonych Maków P+R

## Pytanie do eksperymentu

Czy mieszkańcy Libertowa zyskaliby więcej na bezpośrednim autobusie do Czerwonych Maków P+R, czy na dodatkowych kursach 235? Główną relacją jest Libertów - Czerwone Maki P+R. Dojazd do Borku Fałęckiego pozwoli sprawdzić, komu służy każdy wariant. Połączenie między samymi pętlami jest relacją kontrolną, bo już obsługuje je linia 204. [Zadanie #107](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/107)

Petycja nr 85/2026 wskazuje trasę i przystanki. W odpowiedzi z 30 września 2026 r. miasto uznało, że uzasadnienie uruchomienia nowej linii jest niewystarczające, oraz zapowiedziało ponowną rozmowę z gminą Mogilany o wzmocnieniu 235. Pismo wskazuje także ryzyko opóźnień przy węźle w Skawinie. Podane w nim napełnienia 235 opisują istniejące kursy. Brakuje pomiaru popytu na przejazdy z Libertowa do Czerwonych Maków. [Petycja i mapa](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=715012), [odpowiedź miasta, s. 1-3](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=715528)

Porównanie ofert i wnioski dla organizatora zebrano w sekcji „Studium przypadku linii przez Libertów” w [sprawozdaniu](../raport/main.pdf). Przejazdy proponowanej linii można odtworzyć w [scenie Unity](../unity/UNITY_LIBERTOW.md).

## Oferta w zamrożonym rozkładzie MPK

Sprawdzono piątek 13, sobotę 14 i niedzielę 15 listopada 2026 r. We wszystkich trzech dobach sześć przystanków od Libertowa Zgodnej do Drogi do Sidziny obsługiwała w tym źródle tylko linia 235. Kursy z Libertowa Szkoły do Borku Fałęckiego i z powrotem były bezpośrednie. Do Czerwonych Maków P+R z tego przystanku potrzebna była przesiadka. Dwie dostępne kombinacje to 235 i 204 na Borku Fałęckim oraz 235 i 233 na przystanku Skawina Korabniki. Dodatkowe kursy 235 mogą skrócić czekanie na pierwszą linię lub na przesiadkę, lecz zachowują konieczność zmiany autobusu.

| Doba | Kursy 235 w każdą stronę | Najdłuższa przerwa w stronę Borku | Najdłuższa przerwa z Borku do Libertowa |
| --- | ---: | ---: | ---: |
| Piątek 13.11 | 21 | 115 min | 130 min |
| Sobota 14.11 | 16 | 115 min | 113 min |
| Niedziela 15.11 | 12 | 153 min | 130 min |

Przerwy mierzono między kolejnymi planowymi odjazdami na początku każdej relacji (Libertów Szkoła albo Borek Fałęcki) w obrębie doby rozkładowej. Uwzględniono wszystkie warianty końca linii 235, o ile przejeżdżały przez oba punkty w badanym kierunku.

## Pierwsze obliczenie czasu podróży

Dla Libertowa Szkoły i Czerwonych Maków P+R wybrano najwcześniejszy planowy przyjazd spośród dwóch wymienionych kombinacji autobusów. W każdym kierunku było 84 startów na dobę, co 5 min w godzinach 6:00-9:00 i 15:00-19:00, z wyłączeniem końca obu przedziałów. Czas liczymy od wskazanej godziny do przyjazdu. Do przesiadki przyjęto umownie co najmniej 5 min od przyjazdu pierwszego autobusu. Początek i koniec podróży to zespoły przystanków, bez dojść od adresów i bez wytyczonych tras pieszych. Kierowca realizuje postoje na żądanie, gdy pasażer chce wsiąść lub wysiąść.

| Doba | Mediana do Czerwonych Maków | Mediana do Libertowa Szkoły |
| --- | ---: | ---: |
| Piątek 13.11 | 55 min | 62 min |
| Sobota 14.11 | 74 min | 72 min |
| Niedziela 15.11 | 84 min | 78,5 min |

W piątek oba miejsca przesiadki były najszybsze dla części godzin w obu kierunkach. Przy minimum 8 zamiast 5 min piątkowa mediana do Czerwonych Maków rośnie z 55 do 63,5 min. W dalszym porównaniu trzeba zatem uwzględnić obie drogi, przejścia między konkretnymi słupkami i inne dostępne środki transportu. Zakres powyższej tabeli obejmuje wyłącznie dwie kombinacje autobusów MPK, bez opóźnień i bez połączeń innych operatorów.

## Przebieg z petycji i wykonalność porównania

W stronę Czerwonych Maków petycja prowadzi przez następujące przystanki: Borek Fałęcki - Góra Borkowska - Judyma - Kąpielowa - Opatkowice Wiadukt - Opatkowice - Ważewskiego - Libertów Zgodna - Libertów Góra Libertowska - Libertów Szkoła - Libertów Działy - Libertów Krzyżówka - Libertów Droga do Sidziny - Brzyczyna - Skawina Korabniki - Skawina Graniczna - Nałkowskiej - Sidzina - Sapalskiego - Warchałowskiego - Wrony - Baczyńskiego - Skotniki - Babińskiego - Bunscha - Czerwone Maki P+R. Petycja oznacza część przystanków jako przystanki na żądanie.

Każda para kolejnych nazw występuje w piątkowym GTFS jako sąsiednie przystanki, również w przeciwnym kierunku. Odcinek Borek Fałęcki - Skawina Korabniki odpowiada trasie 235, a Skawina Korabniki - Czerwone Maki P+R trasie 233. W drodze do Czerwonych Maków autobus 235 przyjeżdża na Skawinę Korabniki 03, a 233 odjeżdża ze słupka 01. W powrocie 233 przyjeżdża na 03, a 235 odjeżdża z 01. Oba słupki są przy skrzyżowaniu ulic Korabnickiej, Leśnej i Granicznej. Geometrie z GTFS pokazują, że autobusy inaczej przejeżdżają przez to miejsce. Przed ustaleniem przebiegu nowej linii trzeba sprawdzić możliwe skręty w obu kierunkach i dobrać słupki, które autobus może obsłużyć po drodze.

Suma piątkowych median czasu jazdy dla dwóch części wynosi 38 min w stronę Czerwonych Maków i 40 min w stronę Borku. Te wartości pomagają oszacować skalę pracy taboru przed dobraniem taktu. Do rzeczywistej konstrukcji obiegu trzeba użyć czasów dla konkretnych pór dnia, dodać obsługę przystanku łączącego oraz przerwy na obu pętlach. Dla 235 można wycenić dodatkowe kursy na jednym z istniejących wariantów, np. do Skawiny Sąsiedzkiej Pętli, gdzie GTFS zawiera kursy kończące i rozpoczynające jazdę.

## Przejazd przez Korabniki

Skawina potwierdza, że łącznik między ul. Leśną i Korabnicką obsługuje autobusy. W lokalnym wycinku OpenStreetMap drogi przy pętli łączą się z ul. Graniczną, a łącznik przy peronach ma oznaczone dopuszczenie pojazdów komunikacji zbiorowej. Geometria i dotychczasowy przejazd 233 i 235 pozwalają wskazać miejsce łączenia odcinków. Dokładny skręt oraz obsługa docelowych słupków w obu kierunkach wymagają potwierdzenia oznakowania i możliwości wykonania manewru. W próbnym rozkładzie przyjęto jeden postój przy pętli (słupek 03 jako umowny punkt połączenia) i 2 min łącznie na obsługę i manewr. [Komunikat Skawiny o pętli](https://www.gminaskawina.pl/aktualnosci/2022/10/przywrocenie-kursowania-linii-233-i-korekta-rozkladow-jazdy), [łącznik w OpenStreetMap](https://www.openstreetmap.org/way/26625614)

Warianty omawiane przez gminę Skawina przewidują możliwość skrócenia regularnej linii 235 do Korabnik. W badaniu punktem odniesienia pozostaje zamrożona oferta z listopada. Dodatkowe kursy 235 zawracają na istniejącej Sąsiedzkiej Pętli, a dotychczasowe kursy do Skawiny i Ochodzy zachowują przebieg. [Warianty sieci Skawiny](https://karta.gminaskawina.pl/uploaded_files/1776743543_ap_1776710706_tabela-wariantow-w0-w1-w2.pdf)

## Pilotaż trzech ofert

Porównano plan 204, 233 i 235 w trzech dobach z tym samym planem i dodatkową ofertą. Nowa linia jedzie co 50 min trasą z petycji. W drugim wariancie dodatkowe 235 jadą co 40 min między Borkiem Fałęckim a Skawiną Sąsiedzką Pętlą. Dla obu dodatków użyto po dwóch autobusów. Każdy autobus zaczyna dzień na jednej pętli i po przyjeździe wykonuje następny kurs w przeciwną stronę. Skrypt sprawdza zgodność słupków i co najmniej 6 min na obrót przed każdym następnym kursem. Koszt to czas od pierwszego odjazdu do ostatniego przyjazdu każdego z dwóch autobusów, wraz z przerwami między kursami. Pomija dojazdy do zajezdni i grafik kierowców.

Dla dodatkowych 235 sprawdzono przesunięcia pierwszego odjazdu od 0 do 35 min z krokiem 5 min względem 6:00. W każdej dobie wybrano wariant, który skracał średnie oczekiwanie na 235 z obu słupków Libertów Szkoła, utrzymując różnicę kosztu w granicy 5% względem nowej linii. Wyboru godzin dokonano według rozkładu odjazdów, przed porównaniem czasów podróży do Czerwonych Maków. Dla kolejnych przystanków przyjęto mediany czasów rozkładowych od początku danej części trasy, z dominującej sekwencji słupków w tej dobie i kierunku.

W każdym wariancie użyto 84 godzin startu na dobę i kierunek, jak w pierwszym obliczeniu. Badano oba kierunki między dwoma rejonami Libertowa (Szkoła i Droga do Sidziny) a każdą z pętli oraz połączenie między pętlami. Za punkt startu i końca przyjęto zespół słupków, z maksymalnie jedną przesiadką i umownym czasem przejścia między słupkami wynoszącym 5 min. Dodatkowo sprawdzono 2 i 8 min. Pilotaż obejmuje wybrane autobusy MPK i czasy rozkładowe. Dojścia od adresów, inne linie i opóźnienia nie wchodzą do tej próby.

### Wyniki pilotażu

Mediany czasu podróży podano w minutach. Każda relacja i kierunek obejmują 252 wspólne godziny startu z trzech dób przy umownej przesiadce trwającej co najmniej 5 min.

| Relacja | Oferta bazowa | Dodatkowe kursy 235 | Nowa linia |
| --- | ---: | ---: | ---: |
| Libertów Szkoła - Czerwone Maki P+R | 70 | 54 | **44** |
| Czerwone Maki P+R - Libertów Szkoła | 71 | 51 | **47** |
| Libertów Droga do Sidziny - Czerwone Maki P+R | 70 | 58 | **44** |
| Czerwone Maki P+R - Libertów Droga do Sidziny | 70 | 54 | **47** |
| Libertów Szkoła - Borek Fałęcki | 48 | **24** | 30 |
| Borek Fałęcki - Libertów Szkoła | 46 | **21** | 26 |
| Libertów Droga do Sidziny - Borek Fałęcki | 50 | **28,5** | 33,5 |
| Borek Fałęcki - Libertów Droga do Sidziny | 49 | **24** | 29 |

W dojeździe spod szkoły do Czerwonych Maków nowa linia daje najkrótszą medianę. Była szybsza od dodatkowych kursów 235 w 139 z 252 godzin startu (55%). Dla 148 godzin startu (59%) najszybsza opcja po dodaniu nowej linii była bez przesiadki. Długie podróże także się skracały. Dziewięć na dziesięć badanych podróży zajmowało w przybliżeniu do 99 min w ofercie bazowej, do 75 min po wzmocnieniu 235 i do 59 min po dodaniu nowej linii. Przy założeniu 2 lub 8 min na przesiadkę mediana nowej oferty nadal była niższa niż przy dodatkowych 235, odpowiednio 44 wobec 48 min oraz 45 wobec 64,5 min.

Jeżeli celem jest lepszy dojazd z Libertowa do Czerwonych Maków, wynik uzasadnia dalsze sprawdzenie bezpośredniej linii. Jeśli organizator chce poprawić przede wszystkim dojazd do Borku, częstsze 235 dają krótszą medianę w obu kierunkach dla obu rejonów Libertowa. W relacji między samymi pętlami, już obsługiwanej przez 204, mediana pozostała na poziomie 29-30 min we wszystkich ofertach. O porównaniu na korzyść nowej linii decyduje więc poprawa połączeń z Libertowa, a wartość tej poprawy dla organizatora zależy od liczby pasażerów na tych relacjach.

Nowa linia dodawała 36 kursów na dobę i zajmowała od 29,65 do 29,72 pojazdogodziny. Wzmocnienie 235 dodawało 44 kursy w piątek i po 46 w weekend, zajmując od 29,09 do 30,40 pojazdogodziny. Różnica nakładu wyniosła najwyżej 2,53% w badanych dobach. Oba warianty miały dwa dodatkowe autobusy.

## Pilotaż z opóźnieniami DES

Te same trzy oferty uruchomiono na pełnej sieci w zamrożonym modelu DES dla 13, 14 i 15 listopada. Dla każdej doby wykonano 10 powtórzeń ze wspólnymi losowaniami dla istniejących kursów. Dodatkowe kursy 235 używają kalibracji tej linii. Dla nowej linii wykonano osobno wariant z parametrami 235 i wariant z parametrami 233. Pozwala to sprawdzić, czy wniosek zależy od tego, jak szybko na nowej trasie narastają opóźnienia. Oba warianty mają ten sam próbny rozkład, a czas zajęcia taboru podany wyżej pozostaje kosztem planowym.

Dla każdego kierunku i każdej doby sprawdzono 28 godzin startu co 15 min w dwóch wcześniejszych oknach. Wyszukiwanie dopuszczało te same trzy linie bazowe, maksymalnie jedną przesiadkę i minimum 5 min na zmianę autobusu. Dla każdego startu zapisano dwie rzeczy:

- Najwcześniejszy możliwy przyjazd po uwzględnieniu symulowanych czasów odjazdu i przyjazdu. Ta miara opisuje dostępną ofertę przy pełnej wiedzy o przebiegu ruchu.
- Czy konkretną podróż wybraną z rozkładu można nadal wykonać. Jeżeli pasażer zdążył na pierwszy autobus, ale między jego przyjazdem i odjazdem kolejnego pozostało mniej niż 5 min, liczymy utraconą przesiadkę. Przypadki, w których pierwszy autobus odjechał przed badaną godziną startu, liczymy osobno.

### Sprawdzenie szerszej oferty MPK

Kontrolę rozkładu bazowego powtórzono dla wszystkich autobusów MPK z tych samych archiwów, przy tych samych 28 godzinach startu na dobę i przy maksymalnie jednej przesiadce. Dla relacji Libertów Szkoła - Czerwone Maki P+R mediana czasu spadła z 69,5 do 58,5 min. Dodatkowe połączenia zmieniały najlepszy wynik w 29 z 84 godzin startu. W tym kierunku pojawiły się przesiadki z 235 na 223, 253 lub 283. W powrocie mediana spadła z 69 do 61 min. Dla dwóch rejonów Libertowa i Czerwonych Maków powtórzono więc porównanie DES na szerszej ofercie MPK. Zmiana zakresu dotyczy wyszukiwania podróży. Symulacja w obu porównaniach nadal obejmuje pełną sieć autobusów z archiwum.

### Dojazd do Czerwonych Maków w szerszej ofercie MPK

Mediany poniżej obejmują po 840 wyników na kierunek i wariant (28 godzin startu, trzy doby i 10 powtórzeń na dobę). Czas w minutach liczymy do najwcześniejszego przyjazdu możliwego w danym przebiegu.

| Relacja | Oferta bazowa | Dodatkowe kursy 235 | Nowa linia, parametry 233 | Nowa linia, parametry 235 |
| --- | ---: | ---: | ---: | ---: |
| Libertów Szkoła - Czerwone Maki P+R | 64,7 | 54,4 | **47,0** | 48,4 |
| Czerwone Maki P+R - Libertów Szkoła | 65,3 | 50,9 | **47,0** | 48,0 |
| Libertów Droga do Sidziny - Czerwone Maki P+R | 64,2 | 53,5 | **44,2** | 46,4 |
| Czerwone Maki P+R - Libertów Droga do Sidziny | 63,9 | 49,6 | **46,1** | 46,7 |

Przy porównywalnym nakładzie dwóch dodatkowych autobusów nowa linia dała niższą medianę dojazdu do Czerwonych Maków w obu kierunkach i dla obu punktów w Libertowie. Spod szkoły 90. percentyl w symulacji spadł ze 100,5 min w bazie do 71,8 min przy częstszej 235 i do 62,6-64,3 min przy nowym połączeniu. W tym kierunku nowa linia dawała krótszą podróż niż dodatkowe 235 w około 51% par godziny i przebiegu. Jej przewaga jest więc widoczna zarówno w medianie, jak i przy długich podróżach, chociaż część godzin sprzyja istniejącym połączeniom.

Jeżeli pasażer spod szkoły wybierze podróż tylko według rozkładu i zdąży na pierwszy pojazd, zaplanowana przesiadka wypadała w 238 z 839 prób w ofercie bazowej (28%) i w 500 z 837 po dodaniu 235 (60%). Wariant częstszej 235 dobrano według oczekiwania na pierwszy autobus. Skutkiem jest krótszy czas podróży w symulacji, chociaż wiele połączeń wybranych wcześniej z rozkładu wymaga zmiany dalszej podróży. Po dodaniu nowej linii najszybszy przejazd w danym przebiegu był bezpośredni w 58-60% przypadków. Dopilnowanie przesiadek pozostaje więc ważne przy wzmocnieniu 235, zwłaszcza gdy organizator chce poprawić właśnie dojazd do Czerwonych Maków.

W obu zakresach sprawdzono po 30 par doba i ziarno oraz po 120 realizacji ofert. W każdej realizacji trajektorie pierwotnych kursów były identyczne, a kontrola minimalnego czasu jazdy i obrotu nie wykazała naruszeń. Uwzględnienie dodatkowych linii MPK nie wydłużyło żadnej najkrótszej podróży liczonej wcześniej na trzech liniach.

### Dojazd do Borku w porównaniu trzech linii

W porównaniu z ograniczoną ofertą MPK mediana z Libertowa Szkoły do Borku Fałęckiego wyniosła 52,3 min w bazie, 29,8 min przy dodatkowych kursach 235 i 33,0-34,4 min przy nowej linii. W powrocie obie zmiany miały zbliżone mediany (26,0-27,2 min), a wzmocnienie 235 miało niższy 90. percentyl czasu podróży (46,6 min wobec 48,5-51,0 min dla nowej linii). Wynik wspiera dalsze sprawdzenie częstszej 235, jeżeli priorytetem jest dojazd do Borku i ograniczenie najdłuższych podróży.

### Czy lepsze zgranie 235 z przesiadkami wystarczy?

Sprawdzono, czy da się poprawić dojazd do Czerwonych Maków przez przesunięcie pakietu dodatkowych kursów 235 przy tej samej liczbie kursów, autobusów i pojazdogodzin co w poprzednim wariancie wzmocnienia. Pozostawiono takt 40 min, te same pętle i co najmniej 6 min na obrót. Dla każdej doby sprawdzono cztery przesunięcia rozkładu spełniające te warunki. Wybrano przesunięcie dające najmniejszy łączny planowy czas 112 podróży do i z Czerwonych Maków w przeliczeniu na dobę, przy przyjęciu co najmniej 8 min na przesiadkę. W przypadku remisu zachowywano dotychczasowy wariant. Zapas przy wyborze rozkładu miał chronić przesiadki przed spóźnieniami. W ocenie DES każda oferta nadal miała ten sam próg 5 min na przesiadkę.

Wybór przesunięcia oparto na rozkładzie, przed obliczeniem opóźnień. Ocenę wykonano na tych samych trzech dobach oraz 10 ziarnach na dobę co wcześniej, z tymi samymi trajektoriami istniejących autobusów. Do porównania wykorzystano całą dostępną ofertę autobusową z archiwum MPK oraz te same godziny startu, miejsca początku i końca oraz zasady wyszukiwania podróży.

| Doba | Pierwszy odjazd 235 w poprzednim wariancie | Po zgraniu przesiadek | Dodatkowe kursy | Pojazdogodziny w obu wariantach |
| --- | ---: | ---: | ---: | ---: |
| Piątek 13.11 | 6:20 | 6:25 | 44 | 29,09 |
| Sobota 14.11 | 6:05 | 6:00 | 46 | 30,40 |
| Niedziela 15.11 | 6:00 | 6:00 | 46 | 30,39 |

W symulacji przesunięcie pakietu 235 skróciło medianę podróży spod Libertowa Szkoły do Czerwonych Maków z 54,4 do 53,9 min. Największa różnica wystąpiła w sobotę (55,4 i 53,2 min). W niedzielę był to ten sam rozkład i uzyskano identyczne wyniki. W powrocie z Czerwonych Maków pod szkołę mediana pozostała blisko 51 min. W głównym kierunku odsetek utraconych przesiadek, liczony w próbach, w których można było zdążyć na pierwszy autobus z planu, zmienił się z 500/837 (59,7%) do 495/834 (59,4%).

Przy podobnym nakładzie bezpośrednia linia nadal dawała niższą medianę spod szkoły. Zależnie od parametrów DES było to 47,0-48,4 min wobec 53,9 min przy zgraniu kursów 235. Przesunięcie całego rozkładu dodatkowych odjazdów o kilka minut poprawiło wybrane przejazdy, ale nie wystarczyło do uzyskania takiej korzyści jak połączenie bez przesiadki. Wynik obejmuje jeden stały takt dla każdego wariantu wzmocnienia. Osobny dobór godzin poszczególnych kursów mógłby zmienić ocenę.

### Sprawdzenie dojść i przystanków

W publicznym wycinku OpenStreetMap z 28 listopada przybliżone przejścia między najbliższymi węzłami pieszymi, razem z domierzonymi odcinkami do punktów GTFS, dały około 150 m na Borku Fałęckim, 165 m w Czerwonych Makach i 30 m w Korabnikach. To rozpoznanie na mapie z umownym przyłączeniem słupków. Przy Libertowie Szkole po wschodniej stronie nie udało się znaleźć bliskiego przyłączenia do grafu pieszych. Ponadto słupek z kodem 03 w GTFS w Korabnikach odpowiada położeniem punktowi oznaczonemu w OSM jako 02. Do ostatecznego wyznaczenia dojść nadal potrzebne są sprawdzone przyłączenia do chodników i właściwe oznaczenia słupków. W obliczeniach pozostaje stałe minimum 5 min na przesiadkę. [Mapa Borku Fałęckiego](https://www.openstreetmap.org/#map=18/50.01150/19.92667), [mapa Czerwonych Maków](https://www.openstreetmap.org/#map=18/50.01785/19.88903), [mapa Korabnik](https://www.openstreetmap.org/#map=18/49.97480/19.85841)

Uchwała miejska wymienia Czerwone Maki P+R 04 jako stanowisko dworca dostępne dla przewoźników w granicach przepustowości. Borek Fałęcki 04 figuruje w wykazie przystanków przeznaczonych dla operatorów. Oba stanowiska są używane w zamrożonym rozkładzie, ale wykorzystanie pętli przez dodatkową linię wymaga przydziału miejsca i potwierdzenia możliwości postoju i obrotu. [Uchwała o przystankach i dworcach](https://ztp.krakow.pl/wp-content/uploads/2024/08/uchwala_VII10324_przystanki_ogolnodostepne.pdf), [wykaz przystanków dla operatorów](https://ztp.krakow.pl/wp-content/uploads/2024/01/zarzadzenie_82024_przystanki_dostepne_tylko_dla_operatorow.pdf)

### Połączenie odcinków w Korabnikach

Na ortofotomapie widać zatoki po obu stronach łącznika autobusowego, a jego oba końce łączą się z jezdnią ogólną. W kierunku Czerwonych Maków kandydat jedzie od Brzyczyny ul. Leśną, przejeżdża przez łącznik w kierunku zachodnim i opuszcza go w stronę ul. Granicznej. Kandydatem do obsługi jest stanowisko po północnej stronie łącznika w pobliżu słupka 03 z GTFS. W przeciwnym kierunku autobus wjeżdża od ul. Granicznej, jedzie łącznikiem na wschód przy stanowisku 01 i wyjeżdża ul. Leśną w stronę Brzyczyny. Taki przejazd prowadzi bez zawracania na łączniku. Na miejscu trzeba potwierdzić oznakowanie, skręt autobusu między łącznikiem a Graniczną i przypisanie peronów. W pilotażu DES pozostał umowny punkt obsługi Korabnik i wcześniejsze 2 min na manewr i postój. [Ortofotomapa Geoportalu](https://www.geoportal.gov.pl/pl/dane/ortofotomapa-orto/), [łącznik na mapie](https://www.openstreetmap.org/way/1106751480), [komunikat Skawiny o pętli](https://www.gminaskawina.pl/aktualnosci/2022/10/przywrocenie-kursowania-linii-233-i-korekta-rozkladow-jazdy)

Przy Libertowie Szkole ortofotomapa pokazuje oznakowane przejście przez ul. Jana Pawła II. Korony drzew zasłaniają fragment pobocza w stronę wschodniego stanowiska, a w grafie OSM brakuje ciągłego dojścia do słupka. Długość i czas marszu do tego stanowiska pozostają do ustalenia. Wniosek z porównania dotyczy startu w rejonie zespołu przystanków. [Mapa przejścia](https://www.openstreetmap.org/node/11144936089), [wykaz projektów organizacji ruchu ZDPK, poz. 69](https://zdpk.krakow.pl/zdpk2/wp-content/uploads/2025/06/BRD_Wykaz-projektow-SOR-2025-rok.pdf)

## Do pełnego porównania

- Potwierdzić przejazd między łącznikiem a ul. Graniczną w obu kierunkach, numery obsługiwanych stanowisk w Korabnikach oraz dostępność miejsc do obrotu i postoju na obu pętlach. W próbnym takcie 50 min przy 6 min na obrót przejazd od pętli do pętli może trwać najwyżej 44 min, aby utrzymać rozkład dwoma autobusami.
- Zweryfikować dojście do obu stanowisk Libertów Szkoła i rozszerzyć ocenę o połączenia poza dostępną ofertą MPK.

## Dane i odtworzenie kontroli

Piątek i sobota korzystają z archiwum `GTFS_KRK_A_20261113_122531.zip` (SHA-256 `091cfb588815756889ee1c159fe1c6f088194314a76ca5d55e8afb45d58277b8`), a niedziela z wersji zamrożonej dla rozszerzenia TEST `GTFS_KRK_A_20261119_183239.zip` (SHA-256 `c5465c49546f41df7ca2a7d18d613fb531793fbd0c7b0529482305a3dcb03e73`). Wynik dla niedzieli sprawdzono również w wersji z 13 listopada. Nazwy plików i sumy można porównać poleceniem `shasum -a 256 data/processed/final-v1*/raw-inputs/static/GTFS_KRK_A_202611*.zip`.

Z `calendar.txt` i `calendar_dates.txt` wyznaczono listę usług na każdą datę za pomocą `active_services`. Następnie wybrano ich kursy z `trips.txt`, połączono je z `routes.txt`, `stops.txt` i `stop_times.txt` oraz uporządkowano postoje wg `stop_sequence`. Dla każdej kombinacji odjazdu i przesiadki porównano czasy pierwszego odjazdu, pierwszego przyjazdu, drugiego odjazdu i końcowego przyjazdu. Pominięto miejsca bez prawa wsiadania lub wysiadania. Mediana obejmuje najlepszy wynik dla każdej z 84 godzin startu w danym kierunku. Profile jazdy to mediany różnicy między planowym odjazdem na pierwszym przystanku i przyjazdem na ostatnim przystanku danej części, osobno dla każdej linii i kierunku.

Pilotaż odtwarza poniższe polecenie. Skrypt zapisuje pojedyncze podróże w `journeys.csv`, koszt ofert w `resources.csv` oraz identyfikację archiwów w `sources.json`. Kontrola wykazała komplet 22 680 rekordów, zgodność skrótów GTFS i brak wydłużenia najkrótszej podróży po dodaniu kursów w każdej z porównanych godzin.

```bash
uv run python tools/journeys/compare_libertow_offers.py \
  --gtfs-13 data/processed/final-v1/raw-inputs/static/GTFS_KRK_A_20261113_122531.zip \
  --gtfs-19 data/processed/final-v1-extended-test/raw-inputs/static/GTFS_KRK_A_20261119_183239.zip \
  --output data/processed/scenarios/libertow-offers-v2
```

Do odtworzenia obliczeń z opóźnieniami potrzebne są te same dwa archiwa GTFS oraz lokalna migawka `selected-model` z zamrożonego TEST. Domyślny katalog źródłowy to `data/processed/final-v1-extended-test`. Skrypt wznawia obliczenia od pierwszej brakującej pary doba i ziarno. Dla każdej pary zapisuje `journeys.parquet` i `audit.parquet`. Wyniki rozkładowe i symulowane mają te same godziny startu. Mediany i percentyle liczymy po godzinach, dobach i powtórzeniach, a udział utraconych przesiadek po połączeniach planowych z przesiadką, w których pasażer zdążył na pierwszy autobus.

```bash
uv run python -m tools.journeys.compare_libertow_des --scope corridor --replications 10 \
  --output data/processed/scenarios/libertow-des-corridor
uv run python -m tools.journeys.compare_libertow_des --scope mpk-maki --replications 10 \
  --output data/processed/scenarios/libertow-des-mpk-v1
uv run python -m tools.journeys.compare_libertow_des --scope mpk-coordination --replications 10 \
  --output data/processed/scenarios/libertow-des-coordination-v1
```

W zakresie `mpk-coordination` plik `candidates.parquet` w partycji `plan-<data>` zawiera wszystkie warianty mieszczące się w budżecie danej doby, wynik planowy i wybór fazy odjazdów. Do porównania po opóźnieniach należy połączyć podróże z `mpk-maki` oraz `mpk-coordination` po dobie, ziarnie, relacji i godzinie startu.

Wycinki OpenStreetMap i ortofotomapy zapisano lokalnie w katalogu `data/processed/scenarios/libertow-walk-audit-20261128`. Kontrola piesza korzystała z połączeń węzłów dróg pieszych w OSM, z odcięciem dostępu prywatnego i punktów oznaczonych jako bariery. Ortofotomapa pochodzi z usługi WMS StandardResolution Geoportalu (warstwa `Raster`, EPSG:4326). BBOX Korabnik w kolejności zachód, południe, wschód, północ to `19.8575,49.97435,19.85945,49.9756`, a BBOX Libertowa Szkoły to `19.8979,49.97205,19.9005,49.97315`.
