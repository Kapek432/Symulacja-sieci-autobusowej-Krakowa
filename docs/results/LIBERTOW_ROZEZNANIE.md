# Libertów - dojazd do Czerwonych Maków P+R

## Pytanie do eksperymentu

Czy mieszkańcy Libertowa zyskaliby więcej na bezpośrednim autobusie do Czerwonych Maków P+R, czy na dodatkowych kursach 235? Główną relacją jest Libertów - Czerwone Maki P+R. Dojazd do Borku Fałęckiego pozwoli sprawdzić, komu służy każdy wariant. Połączenie między samymi pętlami jest relacją kontrolną, bo już obsługuje je linia 204. [Zadanie #107](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/107)

Petycja nr 85/2026 wskazuje trasę i przystanki. W odpowiedzi z 30 września 2026 r. miasto uznało, że uzasadnienie uruchomienia nowej linii jest niewystarczające, oraz zapowiedziało ponowną rozmowę z gminą Mogilany o wzmocnieniu 235. Pismo wskazuje także ryzyko opóźnień przy węźle w Skawinie. Podane w nim napełnienia 235 opisują istniejące kursy. Brakuje pomiaru popytu na przejazdy z Libertowa do Czerwonych Maków. [Petycja i mapa](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=715012), [odpowiedź miasta, s. 1-3](https://www.bip.krakow.pl/plik.php?mode=shw&new=t&wer=0&zid=715528)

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

## Do pełnego porównania

- Zweryfikować skręty i słupki w Korabnikach oraz przejazd i obrót na obu końcach trasy z petycji. Wyznaczyć dojścia do i między słupkami oraz sprawdzić pełniejszą ofertę przewoźników w badanych relacjach.
- Z użyciem DES sprawdzić, ile z rozkładowej korzyści zostaje po uwzględnieniu opóźnień i utraconych przesiadek. Jako punkt wyjścia wykorzystać kalibrację 235 i dane z odcinków 233. Wnioski dla organizatora dopisać do sprawozdania w ramach #106 po sprawdzeniu tych założeń.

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
