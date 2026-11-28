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

## Zakres następnego porównania

1. Sprawdzić przejazd przez Korabniki i obsługę obu pętli. Ustalić dojścia dla Libertowa Szkoły i drugiego punktu w Libertowie oraz uwzględnić oba kierunki do Czerwonych Maków i Borku.
2. Zestawić trzy oferty na tych samych dobach i godzinach wyjścia: rozkład bazowy, nową linię z petycji i dodatkowe kursy 235. Dobrać dodawane kursy przy możliwie zbliżonej liczbie pojazdogodzin i porównać także wymagane autobusy w szczycie. Uwzględnić dojazd z Libertowa przez obie przesiadki.
3. Porównać czas podróży, liczbę przesiadek i długie oczekiwanie. Następnie użyć DES do sprawdzenia, jak opóźnienia i utracone przesiadki zmieniają wynik. Parametry dostrojone dla 235 oraz dane z odcinków 233 są punktem wyjścia do porównania wrażliwości nowej linii. Wnioski dla organizatora trafią do sprawozdania w ramach #106.

## Dane i odtworzenie kontroli

Piątek i sobota korzystają z archiwum `GTFS_KRK_A_20261113_122531.zip` (SHA-256 `091cfb588815756889ee1c159fe1c6f088194314a76ca5d55e8afb45d58277b8`), a niedziela z wersji zamrożonej dla rozszerzenia TEST `GTFS_KRK_A_20261119_183239.zip` (SHA-256 `c5465c49546f41df7ca2a7d18d613fb531793fbd0c7b0529482305a3dcb03e73`). Wynik dla niedzieli sprawdzono również w wersji z 13 listopada. Nazwy plików i sumy można porównać poleceniem `shasum -a 256 data/processed/final-v1*/raw-inputs/static/GTFS_KRK_A_202611*.zip`.

Z `calendar.txt` i `calendar_dates.txt` wyznaczono listę usług na każdą datę za pomocą `active_services`. Następnie wybrano ich kursy z `trips.txt`, połączono je z `routes.txt`, `stops.txt` i `stop_times.txt` oraz uporządkowano postoje wg `stop_sequence`. Dla każdej kombinacji odjazdu i przesiadki porównano czasy pierwszego odjazdu, pierwszego przyjazdu, drugiego odjazdu i końcowego przyjazdu. Pominięto miejsca bez prawa wsiadania lub wysiadania. Mediana obejmuje najlepszy wynik dla każdej z 84 godzin startu w danym kierunku. Profile jazdy to mediany różnicy między planowym odjazdem na pierwszym przystanku i przyjazdem na ostatnim przystanku danej części, osobno dla każdej linii i kierunku.
