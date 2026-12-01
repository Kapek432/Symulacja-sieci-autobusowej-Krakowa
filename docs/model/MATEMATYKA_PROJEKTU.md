# Matematyka projektu: od danych GPS do propagacji opóźnień i obrazu w Unity

Stan opisu: 29.10.2026. To materiał do zrozumienia projektu, oparty na kodzie, konfiguracjach i zapisanych raportach. Przykłady liczbowe oznaczone jako przykłady służą nauce i nie są nowymi wynikami empirycznymi. Wyniki eksperymentów mają osobno wskazaną wersję modelu i zakres danych.

Późniejsze wyniki dla całej sieci i pilotażu chronologicznego opisuje [raport M6](../results/WYNIKI_M6.md).

<a id="rozdzial-01"></a>

## Jak czytać ten dokument

Projekt odpowiada na pytanie, jak opóźnienia narastają podczas kursu, jak przechodzą na następne kursy tego samego pojazdu i jak zmieniają się po interwencji w rozkład lub warunki przejazdu. Nie wystarczy narysować autobusów na mapie: trzeba oddzielić pomiar ruchu, model matematyczny, dopasowanie jego parametrów, ocenę na innych danych oraz prezentację wyniku.

Najważniejszy łańcuch zależności jest następujący: **raporty GTFS-RT + rozkład GTFS -> zdarzenia przyjazdu i odjazdu -> wiarygodne obserwacje -> statystyki danych -> model opóźnień -> kalibracja -> walidacja -> scenariusze -> eksport -> odtwarzanie w Unity**. Błąd daty obsługi lub pomylenie wersji rozkładu na początku może zafałszować wszystkie dalsze wzory, mimo poprawnego działania samej symulacji.

Czytając po raz pierwszy, warto przejść kolejno przez podstawy, dane, równanie odcinka, regułę pętli i kalibrację. Przy dalszej pracy można wracać do wybranej części przez spis treści. Odnośniki „Kod” wskazują rzeczywistą implementację. Dodatkowe wyprowadzenia pomagające zrozumieć model są oznaczone jako wyprowadzenia; nie oznacza to, że istnieje osobna funkcja obliczająca każdą taką zależność.

Dokument obejmuje istniejące metody oraz najważniejsze plany. Każdorazowo rozróżniamy: **założenie modelu**, **wielkość oszacowaną z danych**, **techniczne zabezpieczenie**, **zakończony eksperyment historyczny** i **funkcjonalność planowaną**. Implementacja metody nie oznacza automatycznie, że została ona skutecznie zwalidowana dla całego Krakowa.

## Spis treści

1. [Jak czytać ten dokument](#rozdzial-01)
2. [Podstawowe obiekty, symbole i jednostki](#rozdzial-02)
3. [Minimum statystyki potrzebne do zrozumienia projektu](#rozdzial-03)
4. [Dane i rekonstrukcja obserwacji](#rozdzial-04)
5. [Fakty empiryczne: czego szukamy przed budową modelu](#rozdzial-05)
6. [Sieć i zależności, po których biegnie opóźnienie](#rozdzial-06)
7. [Podstawowy model przyrostu opóźnienia](#rozdzial-07)
8. [Chronologia: kiedy opóźnienie jest dopuszczalne](#rozdzial-08)
9. [Reguła pętli i pamięć między kursami](#rozdzial-09)
10. [Warunek brzegowy: skąd bierze się początek pominiętej historii](#rozdzial-10)
11. [Dwa silniki: zdarzenia dyskretne i szybka rekurencja](#rozdzial-11)
12. [Sprzężenie odstępów i eksperymentalne interakcje](#rozdzial-12)
13. [Co właściwie dopasowujemy](#rozdzial-13)
14. [Wspólne wsparcie porównania](#rozdzial-14)
15. [Cztery rodziny statystyk](#rozdzial-15)
16. [Bootstrap całych dni i zamrożenie celu](#rozdzial-16)
17. [Odległość i powtarzanie symulacji](#rozdzial-17)
18. [Wybór parametrów i restarty](#rozdzial-18)
19. [Parametry globalne, lokalne i grupowe](#rozdzial-19)
20. [Warunkowe dopasowanie interakcji](#rozdzial-20)
21. [Screening Morrisa i Sobol](#rozdzial-21)
22. [Refinement, profile i stabilność](#rozdzial-22)
23. [Co mierzy walidacja](#rozdzial-23)
24. [Baseline, ablacje i przenoszenie na nowe linie](#rozdzial-24)
25. [Co pokazała historyczna walidacja M4](#rozdzial-25)
26. [Niepewność: trzy różne pytania](#rozdzial-26)
27. [Co rzeczywiście pokazały badania M3](#rozdzial-27)
28. [Aktualny przykład 179 z odcięciem 27.10.2026](#rozdzial-28)
29. [Scenariusze, niepewność eksperymentów i rozszerzanie zakresu](#rozdzial-29)
30. [Matematyka eksportu i wizualizacji](#rozdzial-30)
31. [Dodatkowe elementy obrazu miasta i ich znaczenie matematyczne](#rozdzial-31)
32. [Koszt obliczeń, deterministyczność i odtwarzalność](#rozdzial-32)
33. [Jeden przykład łączący najważniejsze równania](#rozdzial-33)
34. [Najczęstsze pytania i granice interpretacji](#rozdzial-34)
35. [Mapa dalszej lektury](#rozdzial-35)

<a id="rozdzial-02"></a>

## Podstawowe obiekty, symbole i jednostki

**Linia** to np. 179. **Kierunek** rozróżnia przebieg w jedną i drugą stronę, a **wariant trasy** może mieć inny zestaw przystanków. **Kurs** jest jednym konkretnym przejazdem zapisanym jako `trip_id`. **Pojazd obserwowany** ma identyfikator z GPS. **Blok** to rozkładowa sekwencja kursów przypisana jednemu obiegowi (`block_id`), potencjalnie obejmująca kilka linii. Pojazd GPS i blok DES nie są tym samym identyfikatorem i nie zakładamy ich zgodności jeden do jednego.

Przystanek w obliczeniach to konkretny `stop_id`, czyli słupek, a nie tylko wspólna nazwa typu „Jubilat”. Skierowany odcinek to uporządkowana para słupków $(v_s,v_{s+1})$. Przejazd w przeciwną stronę jest innym odcinkiem. Dwie różne linie korzystające z dokładnie tej samej pary mogą dzielić wspólne zakłócenie.

W kolejnych rozdziałach stosujemy następującą notację:

- $d$: dzień obsługi. Aby nie mylić go z opóźnieniem, opóźnienie zapisujemy wielką literą $D$.
- $i$: kurs; $s$: pozycja przystanku w kursie; $j$: indeks odcinka; $r$: linia; $b$: blok; $k$: okno czasu; $m$: replikacja losowa.
- $A^0_{i,s}$ i $B^0_{i,s}$: rozkładowy czas przyjazdu i odjazdu. Litera $B$ oznacza tu odjazd, nie blok.
- $A_{i,s}$ i $B_{i,s}$: obserwowany lub symulowany czas przyjazdu i odjazdu, zależnie od kontekstu.
- $D^{arr}_{i,s}=A_{i,s}-A^0_{i,s}$ i $D^{dep}_{i,s}=B_{i,s}-B^0_{i,s}$: opóźnienia przyjazdu i odjazdu w sekundach. W podstawowym DES oba są równe $D_{i,s}$.
- $t_{i,s}=A^0_{i,s+1}-B^0_{i,s}$: rozkładowy czas jazdy od odjazdu do następnego przyjazdu, bez postoju na bieżącym przystanku.
- $w_{i,s}=B^0_{i,s}-A^0_{i,s}$: rozkładowy postój na przystanku.
- $L_i$: rozkładowa przerwa od końca poprzednika do początku kursu $i$ w bloku.
- $\theta$: cały zestaw parametrów modelu; $S$: wektor statystyk; $\mathcal D(\theta)$: funkcja celu kalibracji. To inne wielkości niż opóźnienie $D_{i,s}$.

Jednostki są częścią równania. W kodzie opóźnienia, czasy jazdy, postoje i skale szumu są w sekundach. Dryf ma jednostkę **s/min**, a $\rho$, $\gamma$ i korelacje są bezwymiarowe. Współrzędne wyeksportowane do Unity są lokalnymi metrami. Znaczniki `*_ts` oznaczają sekundy epoki; `arr_s` i `dep_s` oznaczają sekundy doby GTFS. Nie należy odejmować od siebie liczb z tych dwóch osi czasu bez przeliczenia początku doby.

Przykład: przyjazd planowany o 07:30:00, obserwowany o 07:32:15, daje $D^{arr}=135$ s. Przyjazd o 07:29:40 daje $-20$ s, czyli autobus przyjechał wcześniej. Ujemne opóźnienie samo w sobie nie jest błędem. Błędem chronologii byłby dopiero przyjazd na następny przystanek przed odjazdem z poprzedniego.

Kod: [`Network`](../../src/krakbus/sim/network.py#L13), [`ModelParams`](../../src/krakbus/sim/params.py#L78), [`to_events`](../../src/krakbus/sim/run.py#L76).

### Jak czytać operatory we wzorach

$\sum$ oznacza sumowanie po wskazanych elementach. $\min$ i $\max$ wybierają najmniejszą i największą liczbę. $\operatorname{argmin}$ wskazuje argument dający minimum: jeśli błąd wynosi 7 dla parametru 2 i 4 dla parametru 3, minimum błędu to 4, a argmin to parametr 3. $\lfloor x\rfloor$ zaokrągla w dół, więc $\lfloor2{,}9\rfloor=2$. Modulo zwraca resztę po podziale i pozwala zawijać godziny lub zegar replayu.

$\operatorname{clip}(x,a,b)=\max(a,\min(x,b))$ ogranicza liczbę do przedziału. Wektor jest uporządkowaną listą współrzędnych; jego norma euklidesowa $\|v\|=\sqrt{\sum_jv_j^2}$ mierzy długość. Iloczyn skalarny $u\cdot v=\sum_ju_jv_j$ pomaga wyznaczać rzut jednego kierunku na drugi. Te operatory pojawiają się później w dopasowaniu przystanków do łamanej i w geometrii terenu.

<a id="rozdzial-03"></a>

## Minimum statystyki potrzebne do zrozumienia projektu

### Próba, populacja i rozkład

Próba to zbiór zebranych obserwacji, np. opóźnienia dobrych przyjazdów linii 179 w wybranych dniach. Populacją mogłyby być wszystkie przyszłe przejazdy tej linii w danym typie dnia. Próba nie jest całą populacją: kilkanaście październikowych dni nie opisuje automatycznie wakacji, zimy i każdego remontu.

Zmienna losowa $X$ przypisuje wynik liczbowy zdarzeniu losowemu. W modelu takim wynikiem jest np. zakłócenie odcinka. Dystrybuanta $F(x)=P(X\leq x)$ mówi, jaka część rozkładu leży nie wyżej niż $x$. Jej empiryczna wersja dla danych $x_1,\ldots,x_n$ to:

$$
\widehat F_n(x)=\frac{1}{n}\sum_{j=1}^{n}\mathbf 1(x_j\leq x).
$$

Symbol $\mathbf 1$ ma wartość 1, gdy warunek jest spełniony, i 0 w przeciwnym przypadku. Dystrybuanta opóźnienia przy $x=180$ s mówi, jaki udział przyjazdów ma opóźnienie nie większe niż trzy minuty, łącznie z przyjazdami wcześniejszymi.

### Wartość oczekiwana a pojedyncze losowanie

Wartość oczekiwana $\mathbb E[X]$ jest średnią modelową: dla dyskretnych możliwości $x_i$ o prawdopodobieństwach $p_i$ wynosi $\sum_i p_ix_i$, a dla rozkładu ciągłego o gęstości $f$ jest całką $\int x f(x)\,dx$, jeśli ta wielkość istnieje. Losowanie $X=40$ s nie oznacza, że średnia rozkładu wynosi 40 s. Wiele losowań pozwala ją przybliżać średnią z próby, z błędem Monte Carlo.

Zapis $\mathbb E[Y\mid Z_i]$ oznacza średnią $Y$ po ustaleniu wartości $Z_i$ i uśrednieniu pozostałej losowości. Taka zależność występuje później w indeksach Sobola. Warunkowanie to matematyczna operacja „przy zadanej informacji”, a nie automatyczne twierdzenie przyczynowe.

### Średnia i mediana

Średnia arytmetyczna to:

$$
\overline x=\frac{1}{n}\sum_{j=1}^{n}x_j.
$$

Jest wrażliwa na duże wartości. Mediana jest kwantylem 0,5 i opisuje środek uporządkowanej próby. Dla opóźnień $[0,30,60,90,900]$ s średnia wynosi 216 s, a mediana 60 s. Jedno bardzo duże opóźnienie silnie podniosło średnią. Dlatego projekt osobno bada środek i prawy ogon rozkładu.

Mediana wszystkich przyjazdów nie jest średnią median dni. Jeśli jednego dnia jest 1000 przyjazdów, a innego 100, mediana po połączeniu próbek daje znacznie większy wpływ pierwszemu dniu. Średnia dwóch median dziennych waży oba dni jednakowo. W opisach wyników trzeba podać, którą agregację zastosowano.

### Kwantyle, IQR i ogon

Kwantyl $q_p$ jest wartością, poniżej której leży około $100p\%$ rozkładu. `p90` i `q90` oznaczają to samo: kwantyl 0,9. Powyżej p90 pozostaje około 10% wartości; powyżej p95 około 5%. „Model dobrze odtwarza p95” nie oznacza, że trafnie przewiduje każde z 5% najbardziej opóźnionych zdarzeń.

Rozstęp międzykwartylowy:

$$
\operatorname{IQR}(X)=q_{0.75}(X)-q_{0.25}(X)
$$

mierzy rozpiętość środkowych 50% wartości. Jest odporniejszy na pojedyncze skrajności niż odchylenie standardowe. Empiryczne kwantyle są wyznaczane numerycznie; przy małej próbie wynik zależy też od reguły interpolacji między uporządkowanymi obserwacjami.

### Wariancja i odchylenie standardowe

Wariancja opisuje średni kwadrat odchylenia od średniej. Dla próby często stosujemy:

$$
 s^2=\frac{1}{n-1}\sum_{j=1}^{n}(x_j-\overline x)^2,\qquad s=\sqrt{s^2}.
$$

Wariancja opóźnienia ma jednostkę s², a odchylenie standardowe jednostkę s. To drugie łatwiej interpretować na skali przejazdu. Mianownik $n-1$ jest używany m.in. w próbnych odchyleniach standardowych statystyk i bootstrapowych skalach kalibracji; nie wolno jednak zakładać, że każda funkcja w repo używa tej samej konwencji. Np. wzór na drugi moment odstępów w czasie oczekiwania nie ma poprawki $n-1$.

Duże odchylenie standardowe oznacza rozrzut. Nie mówi, czy autobus jest przeciętnie spóźniony, czy wcześniejszy. Dwa rozkłady mogą mieć tę samą medianę i bardzo różne p95 oraz rozrzut.

### Kowariancja i korelacja

Kowariancja $\operatorname{Cov}(X,Y)$ jest dodatnia, gdy duże wartości $X$ często współwystępują z dużymi wartościami $Y$. Korelacja Pearsona normalizuje tę wielkość:

$$
\operatorname{Corr}(X,Y)=\frac{\operatorname{Cov}(X,Y)}{\operatorname{SD}(X)\operatorname{SD}(Y)}.
$$

Jej zakres wynosi od -1 do 1. Dodatnia korelacja przyrostów opóźnienia dwóch linii na wspólnym odcinku jest wskazówką wspólnych warunków przejazdu. Sama korelacja nie rozstrzyga, która linia na którą oddziałuje. Jeśli jedna zmienna jest stała, jej odchylenie standardowe wynosi zero i korelacja jest **niezdefiniowana**. Wpisanie w jej miejsce zera zmieniłoby znaczenie wyniku.

Korelacja Spearmana jest korelacją rang, czyli pozycji po uporządkowaniu. W projekcie pomaga porównywać rankingi ważności parametrów pomiędzy badaniami wrażliwości. Wysoka zgodność rankingów nie dowodzi, że oszacowane wartości parametrów są jednoznaczne.

### Rozkład normalny i t-Studenta

Zapis $Z\sim\mathcal N(0,1)$ oznacza standardowy rozkład normalny o średniej 0 i wariancji 1. Przekształcenie $X=\mu+\sigma Z$ daje średnią $\mu$ i odchylenie standardowe $\sigma$. Normalność jest założeniem modelu efektu dnia i resztkowego startu, a nie twierdzeniem, że wszystkie obserwowane opóźnienia są normalne.

W szumie indywidualnym używamy rozkładu t-Studenta. Dla standardowego $T_\nu$ i skali $c$:

$$
\eta=cT_\nu,\qquad \operatorname{SD}(\eta)=c\sqrt{\frac{\nu}{\nu-2}}\quad\text{dla }\nu>2.
$$

Parametr $\nu$ to liczba stopni swobody. W tej roli steruje głównie ciężkością ogonów: mniejsze $\nu$ dopuszcza częstsze duże dodatnie i ujemne skoki. Nie oznacza liczby kursów ani liczby optymalizowanych parametrów. Skala $c$ ma jednostkę sekund i **nie jest** odchyleniem standardowym. Przy $\nu\leq2$ wariancja nie istnieje, a przy $\nu\leq1$ nie istnieje średnia rozkładu; skończona próbka nadal może mieć policzoną średnią liczbową.

Przykład: $c=15$ s i $\nu=3$ daje $\operatorname{SD}(\eta)=15\sqrt3\approx25{,}98$ s. Nie można zastąpić tego rozkładu normalnym o SD 15 s i twierdzić, że model pozostał taki sam.

### Niepewność danych, Monte Carlo i parametrów

W projekcie występują co najmniej cztery różne źródła niepewności: rekonstrukcja zdarzenia z dyskretnych raportów GPS, zmienność obserwowanych dni i kursów, losowość realizacji DES oraz niepewność doboru modelu i parametrów. Przedział z wielu seedów opisuje przede wszystkim losowość symulacji przy ustalonym modelu. Nie staje się przez to przedziałem obejmującym wszystkie możliwe przyszłe dni.

Bootstrap polega na wielokrotnym losowaniu próby z powtórzeniami i przeliczaniu statystyki. Jeśli losujemy całe dni, zachowujemy zależności zdarzeń wewnątrz dnia. Jeśli losujemy pojedyncze przyjazdy, udajemy znacznie większą niezależność niż ta, którą mają kolejne przystanki tego samego autobusu. Dlatego **jednostka bootstrapu** jest równie ważna jak liczba losowań.

Kod definicji statystyk i ich skal: [`calib/summary.py`](../../src/krakbus/calib/summary.py), [`calib/objective.py`](../../src/krakbus/calib/objective.py). Rozkłady i AR(1): [`sim/noise.py`](../../src/krakbus/sim/noise.py).

<a id="rozdzial-04"></a>

## Dane i rekonstrukcja obserwacji

### Co stanowi obserwację

Dane VehiclePositions to raporty, a nie ciągła trajektoria. Kolumny wejścia znajdują się w [src/krakbus/ingest/raw.py:17](../../src/krakbus/ingest/raw.py#L17): `fetched_at` jest czasem pobrania migawki, `veh_ts` jest czasem samej pozycji, a identyfikatory kursu, pojazdu, pozycji przystanku i status są częścią komunikatu GTFS-RT. Nie należy utożsamiać tych dwóch czasów. Migawki powtarzają wcześniejsze raporty, więc liczba surowych wierszy nie jest liczbą niezależnych pomiarów.

`clean_positions`, [src/krakbus/observed/events.py:100](../../src/krakbus/observed/events.py#L100), usuwa brakujące `veh_ts`, `trip_id`, `current_stop_sequence`, `current_status`, konwertuje potrzebne pola na całkowite, a potem deduplikuje po `(vehicle_id, veh_ts)`. Pozostaje pierwszy duplikat. Sortowanie po pojeździe i czasie wyznacza poprzedni i następny timestamp dla całego pojazdu, także na granicach kursów. Brak sąsiada pozostaje NaN. Braków nie zastępuje się zerem. Wśród wymaganych do odrzucenia pól nie ma `vehicle_id`, szerokości ani długości geograficznej. Współrzędne GPS nie są w tym kroku osobnym kryterium odrzucania.

`stop_episodes`, [events.py:133](../../src/krakbus/observed/events.py#L133), wybiera wyłącznie `current_status == STOPPED_AT`, gdzie stała wynosi 1. Grupowanie obejmuje `(vehicle_id, trip_id, current_stop_sequence)`. Różnica czasu między kolejnymi takimi raportami większa niż `events.episode_gap_s=600` s rozpoczyna nowy epizod. Równe 600 s nadal należy do tego samego epizodu. Z każdego epizodu powstaje jeden wiersz, więc wielokrotne wizyty na tej samej pozycji przystanku mogą pozostać osobnymi zdarzeniami.

Dla epizodu o chwilach raportowania $t_1,\ldots,t_m$ kod definiuje $\widehat A=\min_j t_j$ i $\widehat B=\max_j t_j$. Jest to pierwszy i ostatni zaobserwowany komunikat postoju. Przyjazd nie jest interpolowany w połowie przedziału; przypisanie wykorzystuje identyfikator i pozycję przystanku z raportu, a nie dopasowanie przestrzenne GPS. `lat`, `lon` są zachowane z pierwszego raportu, lecz nie uczestniczą w wyznaczaniu tych dwóch chwil. Dzięki temu wiadomo, które cechy są bezpośrednio wyznaczone z danych, a które pozostają przybliżeniem.

Niepewności są szerokościami przedziałów: $u_A=\widehat A-t_{\mathrm{prev}}$, $u_B=t_{\mathrm{next}}-\widehat B$. Przy idealnych statusach rzeczywisty przyjazd leży po poprzednim raporcie, a nie później niż $\widehat A$, więc $\widehat A$ jest górnym końcem przedziału. Rzeczywisty odjazd leży nie wcześniej niż $\widehat B$ i przed następnym raportem, więc $\widehat B$ jest dolnym końcem przedziału. Przykład: raport jazdy 12:00:00, postój 12:00:10 i 12:00:20, jazda 12:00:30 dają $\widehat A$=12:00:10, $\widehat B$=12:00:20, $u_A=u_B=10$ s; zaobserwowany postój wynosi 10 s, ale rzeczywisty postój może być dłuższy. Przy pojedynczym raporcie $\widehat A$=$\widehat B$, co nie dowodzi zerowego postoju. Przedziały te nie są probabilistycznymi przedziałami ufności.

### Rozkład i rachunek sekund

`hms`, [events.py:38](../../src/krakbus/observed/events.py#L38), oblicza $3600h+60m+s$. Godzina GTFS może przekraczać 24: `25:10:00` daje 90600 s i nadal oznacza poprzednią datę obsługi. Sekundy epoki opisują absolutny moment UTC; sekundy rozkładowe opisują pozycję na osi doby GTFS; data partycji UTC opisuje miejsce przechowywania. Te trzy pojęcia należy rozdzielić przed rachunkiem opóźnień.

`gtfs_day_start`, [src/krakbus/ingest/gtfs_versions.py:235](../../src/krakbus/ingest/gtfs_versions.py#L235), definiuje $t_0(d)$ jako znacznik epoki lokalnego południa dnia $d$ pomniejszony o 12 rzeczywistych godzin. To nie zawsze lokalna północ zegarowa. Lokalizowane jest południe, a dopiero potem odejmuje się 12 godzin. Dzięki temu w dniach zmiany czasu oś stop_times pozostaje osią sekund o jednolitym kroku. Naiwna lokalizacja północy albo odejmowanie jednej stałej strefy UTC przez cały rok zmieniłoby ten rachunek. `days._local_epoch`, [days.py:64](../../src/krakbus/observed/days.py#L64), jest celowo inną konstrukcją: określa lokalną godzinę zegarową okna jakości, np. 05:00 lub następne 04:00.

`assign_service_date`, [gtfs_versions.py:259](../../src/krakbus/ingest/gtfs_versions.py#L259), bierze lokalną datę zaobserwowanego przyjazdu i sprawdza kolejno tę datę, wczoraj, jutro. Dopuszcza tylko kandydatów, dla których para `(service_id,d)` należy do efektywnego kalendarza i istnieje czas planowy. Wybiera $d^*=\operatorname{argmin}_d |\widehat A-(t_0(d)+a_s)|$. Porównanie jest ścisłe, więc remis zachowuje pierwszego kandydata: dziś, następnie wczoraj, następnie jutro. Brak kandydata daje brak daty i brak podstawy czasu. To nie jest wybór najbliższej daty bez uwzględnienia kalendarza.

`attach_schedule`, [events.py:187](../../src/krakbus/observed/events.py#L187), łączy zdarzenia po `(trip_id,stop_sequence)`, dołącza linię i usługę, ustala pierwszy i ostatni przystanek jako minimum i maksimum pozycji kursu, po czym liczy $D^{arr}=\widehat A-[t_0(d^*)+a_s]$ i $D^{dep}=\widehat B-[t_0(d^*)+d_s]$. Dodatnia wartość oznacza spóźnienie, ujemna przyspieszenie. Przykład: plan 08:00:00, pierwszy raport postoju 08:02:18, ostatni 08:02:38 i planowy odjazd 08:00:20 dają oba opóźnienia równe 138 s. Różnica opóźnień przyjazdu i odjazdu nie jest bezpośrednio postojem: trzeba dodać planowy postój.

### Składanie wersji GTFS

`active_services`, [gtfs_versions.py:90](../../src/krakbus/ingest/gtfs_versions.py#L90), rozwija kalendarz regularny przez flagi dni tygodnia na zakresie dat, dodaje wyjątki typu 1 i usuwa wyjątki typu 2. Zbiór aktywnych usług jest sumą usług z kalendarza regularnego i wyjątków dodających, pomniejszoną o wyjątki usuwające. ZTP używa głównie `calendar_dates.txt`, ale kod obsługuje też `calendar.txt`.

`load_schedule`, [gtfs_versions.py:189](../../src/krakbus/ingest/gtfs_versions.py#L189), czyta ZIP-y od najnowszego. Dla każdego `trip_id` bierze pierwszy spotkany kurs i jego stop_times; dla każdego `stop_id` najnowszy wpis przystanku. Założenie zapisane w module mówi, że ten sam `trip_id` ma identyczne stop_times w kolejnych wersjach. `effective_calendar`, [gtfs_versions.py:120](../../src/krakbus/ingest/gtfs_versions.py#L120), działa inaczej: właścicielem całego dnia jest najnowsza wersja z aktywną parą na tę datę, a starsze usługi tego dnia są w całości odrzucane. Bezwarunkowe sklejenie kalendarzy utrzymałoby usługi zastąpione przez nowy rozkład. Właściciel dnia jest wybierany na podstawie aktywnych par po obsłużeniu wyjątków. Pusta wersja bez żadnej aktywnej pary dla dnia nie jest osobnym sygnałem zastąpienia całego dnia.

### Identyfikator z niewłaściwej doby i jakość

`actual_service_dates`, [src/krakbus/observed/wrong_day.py:77](../../src/krakbus/observed/wrong_day.py#L77), przybliża faktyczną datę przez lokalną datę momentu $\widehat A-a_s+43200$. Dodanie połowy doby sprawia, że umiarkowane opóźnienie nie przesuwa przybliżonej daty, a kursy po 24:00 pozostają związane ze swoją usługą. To heurystyka odporna na około +/-12 h, nie dowód dowolnej odporności na błędny timestamp.

`remap_wrong_day`, [wrong_day.py:106](../../src/krakbus/observed/wrong_day.py#L106), oznacza jako podejrzane grupy `(vehicle_id,trip_id,przypisana_data,faktyczna_data)` bez daty albo z $|\operatorname{med}(D^{arr})|>43200$ s. Przepina tylko gdy faktyczna data różni się od przypisanej. `find_equivalents`, [wrong_day.py:48](../../src/krakbus/observed/wrong_day.py#L48), wymaga tej samej linii, kierunku i godziny startu, aktywnej usługi w faktycznym dniu i dokładnie identycznej sygnatury całego kursu `seq:stop:arr:dep|...`. Musi istnieć dokładnie jeden odpowiednik. Brak lub wieloznaczność nie powodują zgadywania. Oryginał pozostaje w `rt_trip_id`; zmienione wiersze mają `trip_remapped=True`. Ponieważ sygnatury są identyczne, nie trzeba na nowo zmieniać czasów i pozycji przystanków.

Progi w [konfiguracji](../../configs/config.yaml#L36): `events.unc_ok_s=30`, `outlier_s=1800`, `wrong_day_min_s=43200`. `arr_ok=(u_A<=30) oraz nie is_first`, bo na pierwszym przystanku pierwszy postój zwykle oznacza podstawienie pojazdu. `dep_ok=(u_B<=30)`. NaN nie przechodzi tych porównań. `classify_delays`, [wrong_day.py:169](../../src/krakbus/observed/wrong_day.py#L169), ustala klasę przyjazdu: `ok` dla $|D^{arr}|\le1800$, `outlier` dla $1800<|D^{arr}|\le43200$, `wrong_service_day` dla $|D^{arr}|>43200$; brak $D^{arr}$ daje brak klasy. Zatem granice 1800 i 43200 należą do niższej klasy.

`arr_good=arr_ok oraz delay_class==ok`. Flaga odjazdu jest inna: `dep_good=dep_ok oraz |D^{dep}|<=1800 oraz delay_class!=wrong_service_day`. W szczególności odjazd może być dobry przy przyjeździe klasy outlier, jeśli odjazd mieści się w swoim limicie. Wymagania obu flag są więc różne: tylko flaga przyjazdu bezwzględnie wymaga klasy przyjazdu `ok`. Brakujące $D^{arr}$ nie nadaje automatycznie klasy wrong_service_day; implementacja jawnie dopuszcza różnicę flag.

### Braki i jakość doby

`window_dates`, [raw.py:60](../../src/krakbus/ingest/raw.py#L60), pobiera D-1,D,D+1 według dat UTC. Powodem są przesunięcie strefy i nocna obsługa. Partycja UTC nie jest próbką jednego dnia lokalnego. `build_day`, [events.py:240](../../src/krakbus/observed/events.py#L240), najpierw buduje zdarzenia z całego okna, dopiero potem filtruje service_date==D, co zachowuje sąsiadów raportów i nocne kursy.

`snapshot_gaps`, [days.py:70](../../src/krakbus/observed/days.py#L70), ogranicza unikalne fetched_at do lokalnego okna [05:00,23:00], dodaje oba końce jako sztuczne migawki i bierze różnice g_i. `max_gap_min=max(g_i)/60`; `gap_min_total=sum(g_i dla g_i>120)/60`. Suma obejmuje cały czas każdej dużej przerwy, nie tylko nadwyżkę ponad 120 s. Bez migawek całe 18 godzin jest dziurą. Ten rachunek kontroluje ciągłość loggera, nie kompletność raportów każdego pojazdu.

`classify_day`, [days.py:169](../../src/krakbus/observed/days.py#L169), najpierw daje provisional, jeżeli ostatnie dane okna nie sięgają 04:00 lokalnie w D+1. Następnie specjalna data daje special. Potem max_gap_min>30 lub n_events<500 daje gap, inaczej complete. Kolejność ma znaczenie: niepełny dzień specjalny nadal jest provisional. Max gap w statystykach jest zaokrąglony do 0.1 min przed klasyfikacją. Complete nie oznacza stuprocentowej obserwacji wszystkich przystanków.

`log_coverage`, [quality.py:61](../../src/krakbus/observed/quality.py#L61), mierzy udział pozycji przystanków ze zdarzeniem wyłącznie ściśle między najmniejszą i największą widzianą pozycją kursu pojazdu. Nie obejmuje niewidzianego początku i końca. Wartość 95% na takim mianowniku nie jest 95% wszystkich przystanków całego rozkładu. Powtarzanie identycznych współrzędnych jest osobną miarą diagnostyczną, nie filtrem usuwania.

`log_tripupdates_check`, [quality.py:99](../../src/krakbus/observed/quality.py#L99), porównuje zdarzenie z ostatnią prognozą pobraną przed $\widehat A$, maksymalnie 900 s wcześniej. Powtarzające się stop_id w kursie są pomijane jako niejednoznaczne. Błąd e=$\widehat A$-prognoza_arr, wyprzedzenie lead=$\widehat A$-fetched_at. Ujemny błąd oznacza prognozę późniejszą niż obserwacja. Raportuje medianę, kwartyle oraz MAE=średnia |e| w przedziałach lead; nie wykorzystuje prognozy pobranej po przyjeździe.

### Łańcuch obserwowany a planowy blok

`plan_blocks`, [events.py:75](../../src/krakbus/observed/events.py#L75), definiuje początek kursu jako planowy odjazd z pierwszej pozycji i koniec jako planowy przyjazd na ostatnią. Kolejność planowa jest w `(service_id,block_id)`, sortowana po początku i trip_id. `build_chains`, [src/krakbus/observed/chains.py:67](../../src/krakbus/observed/chains.py#L67), tworzy natomiast kolejność rzeczywistych kursów jednego pojazdu w jednym dniu, sortując po pierwszym zaobserwowanym czasie. Podmiana autobusu lub przejście między liniami sprawia, że te konstrukcje mogą się różnić.

`_trip_delays`, [chains.py:42](../../src/krakbus/observed/chains.py#L42), bierze ostatni odjazd z pierwszego przystanku i pierwszy przyjazd na ostatni, odpowiednio po filtrach dep_ok i arr_ok. Uwaga: to nie są filtry dep_good i arr_good; późniejsze analizy mogą dopiero dodatkowo odcinać skrajności. Planowy zapas L=start_next-end_current, obserwowana luka G=first_ts_next-last_ts_current. L może być ujemny. `follows_block` porównuje obserwowany następny kurs z planowym, `cross_route` porównuje linie. Brak następnika daje NA, a nie False.

$\mathrm{carried}=\mathbf{1}[d_{\mathrm{end}}>L-\ell_{\min}]$ z `chains.l_min_s=60`. Przykład: zapas 300 s, minimalny obrót 60 s i przyjazd spóźniony 250 s dają 250>240, więc flaga True; 240 s daje False. Flaga wykazuje wyczerpanie zapasu w przyjętym modelu, a nie zmierzone opóźnienie następnego odjazdu ani przyczynowość. `log_chains`, [quality.py:164](../../src/krakbus/observed/quality.py#L164), dla diagnostyki dodatkowo wymaga follows_block, obu opóźnień bezwzględnych <=1800 i L w [-600,7200]. Reset diagnostyczny to 1-mediana(d_next)/mediana(d_end), gdy mediana końca>0, oraz nachylenie OLS z `polyfit(a,b,1)`. Iloraz median nie jest medianą indywidualnych względnych resetów; przy małym dodatnim mianowniku może być niestabilny.

### Podział danych

`propose_split`, [src/krakbus/observed/split.py:67](../../src/krakbus/observed/split.py#L67), tworzy warstwy typ_dnia x dominujące_pokolenie_GTFS. Pokolenie to prefiks service_id o największej liczbie zdarzeń danego dnia, nie najnowszy ZIP. Dni są sortowane chronologicznie. Dla n dni w warstwie i f=0.34 liczba walidacyjna wynosi m=int(n*f+0.5), a pozycje to floor((k+0.5)*n/m), k=0,...,m-1. Przykład n=5 daje m=2 i pozycje 1 oraz 3 przy indeksowaniu od zera. n=1 daje m=0, więc cały singleton trafia do kalibracji. To deterministyczna stratyfikacja, nie losowanie wierszy. Podział po dniach ogranicza przeciek wspólnych efektów dnia między uczącą i walidacyjną częścią.

`assign_role`, [days.py:200](../../src/krakbus/observed/days.py#L200), wyklucza status inny niż complete i daty jawnie excluded. Przed zamrożeniem brak splitu daje unassigned. Po zamrożeniu każdy complete nieobecny w calib jest valid; lista valid nie jest tu whitelistą. Plik `configs/days_split.yaml` ma split_id `s-2a3c21f60441e1b2`, 5 dni calib: 05,07,09,12,13.10.2026 i 3 dni valid: 06,08,14.10.2026. Kod wyboru konkretnych eksperymentów może używać jawnej zamrożonej kohorty, więc nie utożsamiać reguły rejestru z każdą kohortą badania.

<a id="rozdzial-05"></a>

## Fakty empiryczne: czego szukamy przed budową modelu

### Narastanie opóźnienia wzdłuż kursu

Aby porównywać kursy o różnej liczbie przystanków, opisujemy położenie na trasie ułamkiem postępu. W analizach opartych na pozycji w uporządkowanym kursie ma on postać $f=s/(n_i-1)$, gdzie $s=0,\ldots,n_i-1$. Dzielimy go na pięć części:

$$
 g=\min(\lfloor5f\rfloor,4).
$$

Pierwsza część to $g=0$, ostatnia $g=4$. Numer części nie jest liczbą kilometrów. Odcinki mogą mieć różną długość i czas jazdy, więc taka normalizacja odpowiada pytaniu o postęp przez przystanki, a nie identyczny dystans fizyczny.

Miarą narastania może być różnica median:

$$
\Delta_{med}=\operatorname{med}(D\mid g=4)-\operatorname{med}(D\mid g=0).
$$

Jeśli mediana rośnie z 40 s do 160 s, różnica wynosi 120 s. To statystyka obserwowanego kursu lub zbioru kursów, a nie bezpośrednia wartość parametru dryfu $a$ w s/min. Do wyznaczenia tego parametru dochodzą czas jazdy, pozostałe składniki modelu i kalibracja.

Osobno badamy wzrost rozrzutu, np. stosunek $\operatorname{SD}(D\mid g=4)/\operatorname{SD}(D\mid g=0)$. Wynik 1,8 oznacza odchylenie standardowe większe o 80%, a nie większe o 80 s.

Kod historycznej analizy M1: [`s4`](../../tools/observations/week_analysis.py#L523). Produkcyjne statystyki do kalibracji mają własne reguły wsparcia w [`calib/summary.py`](../../src/krakbus/calib/summary.py); podobne nazwy nie oznaczają identycznego agregowania wszystkich dawnych analiz.

### Błąd odstępu i zbijanie autobusów

Odstęp rozkładowy dwóch kolejnych autobusów na tym samym słupku to $H^0=A^0_i-A^0_{i-1}$. Dla tej samej pary kursów odstęp rzeczywisty to $H=A_i-A_{i-1}$. Błąd odstępu:

$$
 e=H-H^0=D_i-D_{i-1}.
$$

Przykład: rozkładowo autobusy mają przyjechać co 600 s, a ich opóźnienia wynoszą odpowiednio 60 s i 180 s. Rzeczywista luka wynosi 720 s, więc $e=120$ s. Sama obecność dwóch opóźnionych autobusów nie oznacza nieregularności: jeśli oba mają po 180 s opóźnienia, luka nadal wynosi 600 s.

Rozrzut błędu odstępu oznaczamy $\sigma_e=\operatorname{SD}(e)$. Wzrost $\sigma_e$ w kolejnych częściach trasy jest wskazówką wzrostu nieregularności, nawet gdy średni odstęp pozostaje podobny. Do oceny fizycznego oczekiwania pasażerów trzeba dodatkowo uwzględnić rzeczywistą kolejność przyjazdów, opisaną w części scenariuszy.

### Regresja wzrostu luki i efekty stałe

Eksploracyjna analiza sprawdza zależność:

$$
 e_{s+1}-e_s=\beta e_s+\alpha_{grupa}+\varepsilon_s.
$$

Parametr $\alpha_{grupa}$ przechwytuje stały poziom grupy, np. konkretnej linii, kierunku, słupka, okna i dnia. Po odjęciu średnich grupowych otrzymujemy $\widetilde x=x-\overline x_{grupa}$ i $\widetilde y=y-\overline y_{grupa}$, a estymator nachylenia:

$$
\widehat\beta=\frac{\sum\widetilde x\widetilde y}{\sum\widetilde x^2}.
$$

Dodatnie $\beta$ sugeruje, że większa luka wiąże się z dalszym wzrostem luki. Ujemne może oznaczać powrót do regularności, lecz także efekt błędu pomiarowego: ten sam błąd $e_s$ występuje po prawej stronie i ze znakiem minus po lewej. Nie wolno automatycznie przepisać takiego wyniku do parametru $\gamma$ DES.

Kod szacuje klastrowy błąd standardowy jako $\sqrt{\sum_c(\sum_{j\in c}\widetilde x_j\widehat\varepsilon_j)^2}/\sum_j\widetilde x_j^2$, grupując zależne obserwacje po kursie i dniu. To konkretna implementacja bez wszystkich możliwych poprawek małopróbkowych, a nie pełne modelowanie przyczynowego efektu pasażerów.

Kod: [`fe_slope`](../../tools/observations/week_analysis.py#L118), [`s7`](../../tools/observations/week_analysis.py#L935).

### Kontrola permutacyjna zbliżeń

Eksploracyjny raport porównuje udział bardzo małych luk z przybliżonym modelem zerowym. W obrębie dnia, linii, kierunku, części trasy i godziny przetasowuje opóźnienia poprzedników, zachowując pozostałe składniki. Dla każdej permutacji tworzy sztuczną lukę $H^{perm}=H^0+D_{current}-D_{prev,permuted}$. Następnie porównuje udziały zdarzeń typu $H<0{,}25H^0$, $H<60$ s, $H<0$ albo $H>1{,}75H^0$.

Iloraz udziału obserwowanego i średniego udziału z permutacji większy od 1 wskazuje nadwyżkę danego zjawiska wobec tej konkretnej kontroli. Nie jest sam w sobie p-value ani dowodem mechanizmu pasażerskiego. Przetasowanie niszczy wybrane zależności i nie wyrównuje wszystkich różnic. Historyczny raport używa 20 takich permutacji. To istniejąca analiza eksploracyjna M1; planowane badania scenariuszy samoistnego zbijania w M5 są osobnym, szerszym zadaniem.

Kod: [`s8`](../../tools/observations/week_analysis.py#L1006).

### Wspólne zakłócenia i ciężkie ogony

Badamy przyrost opóźnienia na odcinku i odejmujemy typowy poziom tego odcinka w danej porze. Zostaje residuum, czyli część niewyjaśniona typowym profilem. Następnie porównujemy średnie residua różnych linii na tym samym odcinku i w tym samym oknie 15-minutowym. Dodatnia korelacja może uzasadniać wspólny składnik $u$.

W historycznej analizie M1 korelacja między liniami była wyraźniejsza na tym samym skierowanym odcinku niż na odcinkach sąsiednich. Na tej podstawie wybrano wspólne $u$ na danym odcinku, ale niezależne pola pomiędzy różnymi odcinkami. To uzasadnienie przyjętej prostoty, nie uniwersalny dowód braku zależności przestrzennych w Krakowie.

Ciężkie ogony badamy m.in. przez kwantyle i kurtozę. Nadwyżkowa kurtoza porównuje czwarty moment ze wzorcem normalnym; dla rozkładu normalnego wynosi zero. Duże dodatnie wartości wskazują większe znaczenie ekstremów. Pomiar jest bardzo wrażliwy na błędy danych i rzadkie skrajności, dlatego wybór t-Studenta wymaga równolegle kontroli jakości zdarzeń.

Kod: [`s10`](../../tools/observations/week_analysis.py#L1185), [`s13`](../../tools/observations/week_analysis.py#L1432). Uzasadnienie decyzji: [plan realizacji](../PLAN_REALIZACJI.md).

<a id="rozdzial-06"></a>

## Sieć i zależności, po których biegnie opóźnienie

### Dwa grafy o różnym znaczeniu

Graf przestrzenny $G=(V,E)$ ma słupki jako wierzchołki i skierowane odcinki między kolejnymi słupkami jako krawędzie. Dwie linie mogą mieć wspólną krawędź, mimo różnych początków i końców kursów. Ta krawędź jest jednostką wspólnego zakłócenia $u$; nie jest każdym dowolnym fragmentem geometrii OSM.

Graf następstw kursów łączy kurs z jego bezpośrednim następnikiem w rozkładowym bloku. Zależność ta jest czasowa i zasobowa: ten sam pojazd powinien wykonać następny kurs. Kolejność przestrzenna odcinków i kolejność kursów w bloku to dwa różne mechanizmy pamięci.

W symulacji blok jest zbudowany z rozkładu. W obserwacjach łańcuch kursów jest odtwarzany z identyfikatora faktycznego pojazdu. Podmiana taboru może sprawić, że te struktury się różnią. Współczynnik zgodności bloków i obserwowanych łańcuchów jest diagnostyką założenia, a nie tożsamością wynikającą z definicji.

### Bezpośredni poprzednik, a nie dowolny wcześniejszy kurs

Dla kursu $i$ określamy $prev(i)$ i $L_i=B^0_{i,0}-A^0_{prev(i),last}$. Jeśli symulujemy tylko wybrane linie, bezpośredni poprzednik może należeć do innej, pominiętej linii. Nie wolno wtedy automatycznie połączyć $i$ z dowolnym starszym kursem, który akurat znalazł się w wyborze. Zależność przez pominięty kurs trzeba zastąpić jawnym warunkiem brzegowym.

Brak `block_id` tworzy w kodzie osobny łańcuch kursu. Wspólny klucz uwzględnia też `service_id`, żeby identycznie nazwane bloki różnych usług nie łączyły się przypadkowo.

Kod: [`_day_trips`](../../src/krakbus/sim/network.py#L37), [`build_network`](../../src/krakbus/sim/network.py#L100), [`chain_order`](../../src/krakbus/sim/network.py#L155).

<a id="rozdzial-07"></a>

## Podstawowy model przyrostu opóźnienia

### Od czasu jazdy do równania opóźnienia

Jeżeli rozkładowy przejazd odcinka trwa $t_{i,s}$, a zmiana opóźnienia na nim wynosi $q_{i,s}$, to rzeczywisty czas jazdy wynosi:

$$
 T_{i,s}=t_{i,s}+q_{i,s}.
$$

Stąd podstawowa rekurencja:

$$
 D_{i,s+1}=D_{i,s}+q_{i,s}.
$$

Dodatni przyrost zwiększa spóźnienie, ujemny pozwala je odrobić. Opóźnienie jest stanem, który przenosimy z przystanku na przystanek. Nie losujemy od nowa niezależnego opóźnienia całego autobusu na każdym przystanku.

W podstawowym DES przyjazd i odjazd na danym przystanku mają to samo opóźnienie. Zatem:

$$
 A_{i,s}=A^0_{i,s}+D_{i,s},\qquad B_{i,s}=B^0_{i,s}+D_{i,s},\qquad B_{i,s}-A_{i,s}=w_{i,s}.
$$

Postój na zwykłym przystanku pozostaje rozkładowy. Model nie dodaje w tej wersji jawnego czasu wymiany pasażerów. Nie należy interpretować wszystkich zmian opóźnienia jako szczegółowej symulacji otwierania drzwi, wsiadania i wysiadania.

### Cztery składniki bazowego przyrostu

Przed sprzężeniem odstępów i ograniczeniem chronologii kod liczy:

$$
 q^{base}_{i,s}=a_{r,p}\frac{t_{i,s}}{60}+E_d+u_{j,k}+\eta_{i,s}.
$$

Każdy składnik ma jednostkę sekund:

- $a_{r,p}$: dryf linii $r$ w porze $p$, w sekundach dodatkowego opóźnienia na minutę rozkładowej jazdy.
- $E_d$: jeden wspólny efekt dnia, w sekundach **na odcinek**. Ta sama liczba jest dodawana przy kolejnych odcinkach całej realizacji dnia.
- $u_{j,k}$: zakłócenie wspólnego skierowanego odcinka $j$ w oknie czasu $k$.
- $\eta_{i,s}$: indywidualny szum danego przejazdu odcinka.

Dzielimy $t$ przez 60, ponieważ $t$ jest w sekundach, a dryf w s/min. Dla $t=120$ s i $a=3$ s/min część dryfowa wynosi $3\cdot120/60=6$ s. Pomnożenie po prostu $3\cdot120$ dałoby błędną jednostkę i wynik 60 razy za duży.

Przykład całego odcinka: $D_s=80$ s, $t_s=120$ s, $a=3$ s/min, $E_d=2$ s, $u=15$ s, $\eta=-8$ s. Przyrost wynosi $6+2+15-8=15$ s, więc $D_{s+1}=95$ s, a jazda trwa 135 s. Autobus stracił na odcinku 15 s względem rozkładu.

Na ostatnim przystanku nie ma odcinka wychodzącego; `seg_id=-1`, a bazowy przyrost jest zerowany. Nie dodajemy kolejnego fizycznego odcinka po końcu kursu.

Kod: [`base_increments`](../../src/krakbus/sim/model.py#L31), [`draw_noise`](../../src/krakbus/sim/noise.py#L55).

### Pora dnia i indeksowanie zakłóceń

Pora i okno są wyznaczane z **rozkładowego odjazdu**, a nie z aktualnego zegara opóźnionego autobusu:

$$
 h=\left\lfloor\frac{B^0_{i,s}}{3600}\right\rfloor\bmod24,\qquad k=\left\lfloor\frac{B^0_{i,s}}{W_u}\right\rfloor.
$$

Przy $W_u=900$ s jedno okno ma 15 min. Szczyt rano to $[7,9)$, po południu $[15,18)$, a pozostałe godziny dostają dryf `poza`. Nawias $[7,9)$ oznacza od 07:00 włącznie do 09:00 bez tej godziny. Kurs o 08:59, opóźniony do 09:10, nadal korzysta na tym odcinku z planowanej pory i okna 08:59. Jest to świadome uproszczenie i stabilizuje również parowanie scenariuszy.

### Efekt dnia i jego kumulacja

Losujemy:

$$
 E_d\sim\mathcal N(0,\sigma_d^2).
$$

Średnia po wielu dniach wynosi zero, lecz w konkretnej realizacji może wyjść np. $E_d=2$ s. Po 20 odcinkach taki efekt dodaje łącznie 40 s. Nie jest jednorazowym przesunięciem całej trajektorii o dwie sekundy. Wspólny efekt dodatni oznacza dzień, w którym każdy odcinek ma w modelu niewielką dodatkową stratę.

Wyprowadzenie pomocnicze: suma $n$ powtórzeń tej samej zmiennej ma wariancję $\operatorname{Var}(nE_d)=n^2\sigma_d^2$. Dla niezależnych szumów o tej samej wariancji byłoby $n\sigma_d^2$. Dlatego pozornie małe SD efektu dnia może istotnie wpływać na późny rozrzut całego kursu.

### Wspólne pole odcinka jako stacjonarny AR(1)

Dla każdego skierowanego odcinka losujemy niezależny szereg w kolejnych oknach:

$$
 u_{j,0}=\sigma_u Z_{j,0},\qquad u_{j,k}=\rho u_{j,k-1}+\sigma_u\sqrt{1-\rho^2}\,Z_{j,k},\qquad Z_{j,k}\sim\mathcal N(0,1).
$$

Parametr $\sigma_u$ jest **stacjonarnym** odchyleniem standardowym szeregu, a nie SD innowacji. Pierwszy punkt ma od razu wariancję $\sigma_u^2$. Jeśli poprzedni punkt również ma tę wariancję, to:

$$
 \operatorname{Var}(u_{j,k})=\rho^2\sigma_u^2+\sigma_u^2(1-\rho^2)=\sigma_u^2.
$$

Dla $|\rho|<1$ korelacja okien oddalonych o $\ell$ kroków wynosi $\rho^\ell$. Przykład: przy $\rho=0{,}7$ korelacja po jednym oknie wynosi 0,7, po dwóch 0,49, po czterech około 0,2401. Przy oknach 15-minutowych cztery kroki oznaczają godzinę. Nie jest to liniowy spadek o 0,3 na okno.

Wiele autobusów na tym samym odcinku i w tym samym planowanym oknie używa dokładnie tego samego $u_{j,k}$. Różne odcinki mają niezależne szeregi. Współdzielenie oznacza zależność statystyczną: dwa autobusy mogą złapać to samo zakłócenie bez bezpośredniego oddziaływania na siebie.

Kod: [`ar1`](../../src/krakbus/sim/noise.py#L30), [`UParams`](../../src/krakbus/sim/params.py#L18). Wariant przestrzenny obsługiwany obecnie to `independent`.

### Indywidualny szum i lokalne parametry

Indywidualne losowanie ma postać $\eta_{i,s}=c_rT_{\nu_r}$. Skala i liczba stopni swobody mogą różnić się między liniami. Zmiana $c$ zmienia typową szerokość skoków, a zmiana $\nu$ przede wszystkim częstość ekstremów. Normalny efekt dnia, AR(1) odcinka i t-Student przejazdu mają inne role, mimo że każdy może zwiększać rozrzut.

Parametry lokalne zastępują dryf, `eta` i regułę pętli danej linii. Wspólne $u$, efekt dnia i $\gamma$ pozostają globalne. Nie tworzymy osobnego niezależnego pola korków dla każdej linii, ponieważ zniknęłaby wtedy zamierzona wspólność zakłóceń na korytarzu.

W aktualnym dopasowaniu 179 skala szumu wynosi około 12,434 s, a $\nu\approx8{,}611$. Wynikające z tych parametrów SD samego szumu t-Studenta wynosi około 14,19 s. To nie SD całego opóźnienia autobusu, do którego dochodzą wszystkie pozostałe składniki i historia przejazdu.

### Co model przewiduje o narastaniu wariancji

Wyprowadzenie pomocnicze, przed ograniczeniem chronologii i bez $\gamma$: po $n$ odcinkach,

$$
 D_n=D_0+\sum_{s=0}^{n-1}a_{r,p(s)}\frac{t_s}{60}+nE_d+\sum_{s=0}^{n-1}u_{j(s),k(s)}+\sum_{s=0}^{n-1}\eta_s.
$$

Jeśli początek, efekt dnia, pole i szum są niezależne, to wariancja sumy jest sumą wariancji tych grup. W grupie $u$ trzeba jednak zachować kowariancje:

$$
\operatorname{Var}\left(\sum_su_s\right)=\sum_s\operatorname{Var}(u_s)+2\sum_{s<t}\operatorname{Cov}(u_s,u_t).
$$

Dla powrotu na ten sam odcinek w różnych oknach kowariancja wynosi $\sigma_u^2\rho^{|k(s)-k(t)|}$, a dla niezależnych różnych odcinków jest zerowa. Równania pokazują, dlaczego pamięć dnia i wspólne pola mogą dawać inny wzrost rozrzutu niż niezależny szum. Po zastosowaniu maksimum chronologicznego lub reguły pętli prosty liniowy wzór na średnią i wariancję przestaje być dokładny; wtedy oceniamy je symulacyjnie.

<a id="rozdzial-08"></a>

## Chronologia: kiedy opóźnienie jest dopuszczalne

### Dlaczego historyczny model dopuszczał ujemną jazdę

Ujemny przyrost jest potrzebny do odrabiania opóźnienia, ale musi być ograniczony czasem odcinka. Dla $t=60$ s i $q=-80$ s otrzymalibyśmy $T=-20$ s, czyli przyjazd przed odjazdem. Samo ograniczenie czasu oczekiwania procesu SimPy przez `max(0, nominal-env.now)` nie poprawia zapisanej wartości opóźnienia i eksportowanego czasu zdarzenia.

Historyczny wariant `legacy` pozostawia $q$ bez tego ograniczenia. Jest nadal dostępny, ponieważ dawne eksperymenty M3-M5 były na nim liczone. Nie można poprawić równania i jednocześnie traktować dawnych tabel jako wyników nowego wariantu.

### Ograniczenie wewnątrz modelu

W `chronological-v1` wybieramy dodatnie minimum $\tau_{min}$ i liczymy:

$$
 q^{chron}_{i,s}=\max\left(q_{i,s},\tau_{min}-t_{i,s}\right),\qquad T_{i,s}=\max(t_{i,s}+q_{i,s},\tau_{min}).
$$

Pierwsza postać jest wygodna w rekurencji opóźnienia, druga pokazuje sens fizyczny. Dla $t=60$, $q=-80$ i $\tau_{min}=1$ mamy dolną granicę przyrostu $1-60=-59$ s. Stąd bierze się **-59**, a czas przejazdu wynosi $60-59=1$ s. Minimum nie ogranicza wartości opóźnienia do jednej sekundy; ogranicza czas od odjazdu do kolejnego przyjazdu.

Obecne 1 s jest **technicznym zabezpieczeniem kolejności zdarzeń**, a nie empirycznie oszacowanym czasem jazdy odcinka. Autobus może fizycznie nie być w stanie pokonać danego odcinka w sekundę. Dlatego liczymy udział odcinków dochodzących do minimum i nie uznajemy braku ujemnych czasów za pełną realistyczność.

Operacja maksimum zmienia również rozkład. Po obcięciu bardzo ujemnych skoków ich średnia rośnie, a w czasie jazdy może pojawić się skupienie wyników dokładnie przy minimum. Ograniczenie wpływa na następne przystanki i końcowe opóźnienie, a następnie na kolejne kursy. To zmiana modelu, wymagająca osobnej oceny i ewentualnej kalibracji, nie kosmetyczna naprawa animacji.

Kod: [`chronological_increment`](../../src/krakbus/sim/model.py#L10). Historia diagnozy i osobne konfiguracje: [chronologia DES](DES_179_CHRONOLOGY.md), [wariant początkowy](../../configs/replay/179_m3_chronological.yaml), [nowy fit 179](../../configs/experiments/179_20261027/fitted.yaml).

<a id="rozdzial-09"></a>

## Reguła pętli i pamięć między kursami

### Wyprowadzenie z najwcześniejszej gotowości autobusu

Niech poprzedni kurs kończy się z opóźnieniem $D^{end}_{i-1}$, a planowana przerwa przed nowym kursem wynosi $L_i$. Wymagane minimum $l_{min,r}$ uwzględnia parametr obrotu danej linii oraz pełny planowy postój początkowy: bierzemy większą z tych dwóch wartości. Najwcześniejszy moment gotowości względem rozkładowego startu nowego kursu daje:

$$
 c_i=D^{end}_{i-1}+l_{min,r}-L_i.
$$

Drugi składnik, $\delta_i$, opisuje resztkowe opóźnienie startu niewyjaśnione samą gotowością pojazdu:

$$
 \delta_i\sim\mathcal N(\mu_{\delta,r},\sigma_{\delta,r}^2),\qquad D^{start}_i=\max(0,c_i,\delta_i).
$$

Maksimum uwzględnia trzy dolne granice: godzinę rozkładową, gotowość pojazdu i losową resztę. Każdy kurs, również pierwszy w obiegu albo za uciętym poprzednikiem, rozpoczyna się najwcześniej według rozkładu. Na przystankach pośrednich nie dodajemy wyrównywania. W nowym wariancie wszystkie silniki zachowują dostępność pojazdu i pełny planowy postój początkowy.

Kod: [`scheduled_start`](../../src/krakbus/sim/model.py#L114) nakłada granicę rozkładową; [`loop_departure`](../../src/krakbus/sim/model.py#L68) wyznacza gotowość i losową resztę; [`trip_l_min`](../../src/krakbus/sim/model.py#L90).

### Przykłady pochłaniania i przenoszenia

Przykład 1: $D^{end}=180$ s, $L=300$ s, $l_{min}=60$ s i wylosowane $\delta=20$ s. Gotowość daje $180+60-300=-60$ s, więc start wynosi $\max(-60,20)=20$ s. Zaplanowana przerwa pochłonęła dużą część wcześniejszego opóźnienia.

Przykład 2: ten sam autobus kończy 420 s po czasie. Wtedy $c=420+60-300=180$ s i start wynosi 180 s. Mimo postoju nadal przechodzi znaczne opóźnienie.

Przykład 3: zapas rozkładowy wynosi tylko 40 s przy $l_{min}=60$ s. Nawet zakończenie poprzednika punktualnie daje $c=20$ s. Założone minimum postoju samo wymusza co najmniej 20 s opóźnienia nowego startu. Dlatego $l_{min}$ nie jest abstrakcyjnym „parametrem kary”: ma konkretną interpretację czasową.

Od 11.11.2026 domyślna reguła `not_before_schedule=True` dodaje ograniczenie zerem. Przykładowo przy $c=-60$ s i $\delta=-20$ s autobus czeka do rozkładowego początku, czyli start ma opóźnienie 0 s. Jawne false odtwarza historyczną regułę bez tego ograniczenia. Trwa [ponowne dopasowanie i aktualizacja wyników](../results/PRZELICZENIE_STARTOW_DES.md).

### Dlaczego wpływ przerwy jest nieliniowy

Dla ustalonego $\delta$ pochodna startu względem końca poprzednika jest równa 1, gdy dominuje $c$, oraz 0, gdy dominuje $\delta$ albo granica 0. Na granicy maksimum funkcja ma załamanie. Dodatkowy zapas pomaga tylko tam, gdzie nadal ogranicza nas gotowość pojazdu; po przejściu na gałąź $\max(0,\delta)$ dalsze wydłużanie tej przerwy nie obniża już startu w danej realizacji.

Wyprowadzenie pomocnicze: jeśli $\delta$ jest normalna, a $c$ ustalone, oznaczmy $b=\max(0,c)$ i $z=(b-\mu_\delta)/\sigma_\delta$:

$$
\mathbb E[\max(0,c,\delta)]=b\Phi(z)+\mu_\delta\bigl(1-\Phi(z)\bigr)+\sigma_\delta\varphi(z),\qquad\sigma_\delta>0.
$$

$\Phi$ i $\varphi$ są dystrybuantą i gęstością standardowego rozkładu normalnego. Ten wzór wyjaśnia wygładzoną krzywą pochłaniania po wielu losowaniach; silniki obliczają bezpośrednio maksimum konkretnych realizacji, a nie tę wartość oczekiwaną.

### Empiryczne miary pętli

Krzywa pętli porównuje końcowe opóźnienie z początkiem kolejnego kursu i wielkością zapasu. Jedną z historycznych miar resetu jest:

$$
 X=1-\frac{\operatorname{med}(D^{start}_{next})}{\operatorname{med}(D^{end})},
$$

gdy mianownik jest dodatni. Wynik 0,8 oznacza relację median odpowiadającą redukcji o 80%. Nie oznacza, że każdy kurs odzyskuje dokładnie 80% opóźnienia. Mediana ilorazów i iloraz median to inne statystyki.

Inna miara to nachylenie regresji początku następnego kursu względem końca poprzedniego. Sama korelacja, nachylenie i reset z median mierzą różne aspekty. Zmiana składu par, zapasów i napływającego opóźnienia może zmienić każdą z nich w inny sposób.

Kod eksploracyjny: [`s6`](../../tools/observations/week_analysis.py#L739). Produkcyjna analiza par: [`validation/loops.py`](../../src/krakbus/validation/loops.py), [`calib/summary.py`](../../src/krakbus/calib/summary.py).

<a id="rozdzial-10"></a>

## Warunek brzegowy: skąd bierze się początek pominiętej historii

Warunek brzegowy to **stan wejściowy dostarczony tam, gdzie zależność wychodzi poza symulowany zakres**. Jeśli modelujemy tylko 179, a bezpośredni poprzednik w bloku należy do innej linii, nie obliczyliśmy jego końcowego opóźnienia. Potrzebujemy liczby zastępującej ten brakujący fragment historii.

Istnieją trzy praktycznie różne sytuacje:

1. Poprzednik jest w zakresie: używamy jego końca z tej samej symulacji i reguły pętli.
2. Poprzednik istnieje poza zakresem: `boundary=observed` może wprowadzić jego obserwowany koniec; bez obserwacji albo przy `boundary=delta` używamy startowego $\delta$.
3. Kurs nie ma poprzednika w rozkładowym bloku: silnik rozpoczyna go od $\delta$.

Obserwowane końce agregujemy medianą po `trip_id`, jeśli wystąpiło kilka obserwowanych pojazdów. W trybie obserwowanym start z zewnętrznego poprzednika jest obliczony przez tę samą regułę maksimum. Nie jest po prostu kopią jego końcowego opóźnienia.

Kod: [`observed_end_delays`](../../src/krakbus/sim/boundary.py#L12), [`boundary_starts`](../../src/krakbus/sim/boundary.py#L26).

### Ocena warunkowa i prognoza

Jeżeli znamy z danych koniec poprzednika z ocenianego dnia, oceniamy model **warunkowo na tej informacji**. Nie jest to w pełni niezależna prognoza całej doby. W porównaniach wymagających odcięcia obserwacji walidacyjnych istnieje bank empiryczny zbudowany wyłącznie z dozwolonych dni i linii calib. Losujemy z niego końcowe opóźnienie odpowiedniej grupy, a przy braku grupy z puli ogólnej.

Bank jest rozkładem empirycznym, a nie kolejnym dopasowaniem do ocenianego dnia. Dla danego poprzednika losowanie ma stabilny klucz zależny od dnia, identyfikatora i seedu, dzięki czemu zmiana kolejności linii nie zmienia przypadkowo wejścia.

W pokazie 179 z 26.10.2026 liczba kursów brzegowych wynosi 0. Nadal istnieją początki bloków i połączenia pomiędzy kursami wewnątrz 179. „Zero brzegowych” nie oznacza braku reguły pętli ani przyjęcia zerowego opóźnienia wszystkich autobusów.

Kod: [`EmpiricalBoundary`](../../src/krakbus/calib/empirical_boundary.py#L75). Zakres pokazu: [raport nowego dopasowania](../results/REKALIBRACJA_179_20261027.md).

<a id="rozdzial-11"></a>

## Dwa silniki: zdarzenia dyskretne i szybka rekurencja

### Co oznacza DES

DES to symulacja zdarzeń dyskretnych: stan zmienia się w istotnych chwilach, np. przy kolejnych przystankach. Nie przesuwamy autobusu co milisekundę w Pythonie. Każdy blok jest procesem realizującym kolejne kursy, a silnik wybiera następne zdarzenie z harmonogramu.

Dla nominalnego przyjazdu $A^0+D$ proces oczekuje:

$$
\Delta t=\max\bigl(0,A^0+D-t_{env}\bigr).
$$

To chroni zegar silnika przed cofnięciem. Nie zastępuje jednak ograniczenia czasu jazdy w samych równaniach. Zwłaszcza w `legacy` nominalny eksportowany czas mógł być wcześniejszy niż zegar procesu. To rozróżnienie było przyczyną osobnej diagnozy chronologii.

### Dlaczego można liczyć szybciej przy gamma równym zero

Przy $\gamma=0$ i bez dodatkowego blokowania każdy kurs po zadaniu startu jest sumą przyrostów:

$$
 D_{i,s}=D^{start}_i+\sum_{v=0}^{s-1}q^{chron}_{i,v}.
$$

Przyrosty są wcześniej wylosowane. Możemy więc policzyć sumy prefiksowe tablicą, a kolejne pozycje kursów w blokach obsłużyć warstwami: najpierw początki, potem ich następnicy itd. Kursy z tej samej warstwy, ale różnych bloków, nie wymagają wzajemnej synchronizacji.

Współdzielone $u$ nadal koreluje wyniki autobusów, lecz po wylosowaniu jest już znanym wejściem. Korelacja losowych wejść nie wymusza interakcyjnego rozwiązywania całego ruchu zdarzenie po zdarzeniu.

Szybki silnik nie jest osobnym uproszczonym modelem. Przy takich samych wejściach, szumie i brzegach ma odtwarzać te same równania co SimPy. Drobne rozbieżności rzędu precyzji zmiennoprzecinkowej mogą wynikać z innej kolejności sumowania, zwłaszcza po dodaniu opóźnienia do dużych sekund epoki.

Kod: [`run_simpy`](../../src/krakbus/sim/engine.py#L20), [`_offsets`](../../src/krakbus/sim/fast.py#L17), [`run_fast`](../../src/krakbus/sim/fast.py#L34). `run_fast` jawnie odrzuca niezerowe $\gamma$.

### Seed i wspólne liczby losowe

Seed określa deterministyczny strumień pseudolosowy. Ten sam seed i te same wejścia dają ten sam przebieg, ale seed nie oznacza obserwowanego dnia ani konkretnego „prawdziwego korka”. Kilka seedów pozwala sprawdzić, jak wynik zmienia się przez losowość modelu.

Szum losujemy dla całej sieci dnia przed wyborem kursów, w ustalonej kolejności: efekt dnia, starty $\delta$, indywidualne $\eta$, pole $u$. Dzięki temu wybór linii nie przesuwa po cichu losowań pozostałych. Przy zmianie liczby kursów ten prosty warunek już nie wystarcza; S3 ma dodatkowe mapowanie losowań po identyfikatorach, opisane dalej.

<a id="rozdzial-12"></a>

## Sprzężenie odstępów i eksperymentalne interakcje

### Składnik gamma

W silniku SimPy można rozszerzyć przyrost o błąd odstępu:

$$
 q_{i,s}=q^{base}_{i,s}+\gamma\bigl[(A_{i,s}-A_{prev,s})-(A^0_{i,s}-A^0_{prev,s})\bigr].
$$

Poprzednik w tym miejscu oznacza poprzedni zarejestrowany autobus tej samej linii i kierunku na słupku, a nie poprzedni kurs tego samego bloku. Są to dwie różne historie. Nawias jest algebraicznie równy różnicy opóźnień wskazanej pary; kolejność zdarzeń wpływa natomiast na to, który poprzednik został zapamiętany.

Dla $\gamma>0$ autobus z powiększoną luką dostaje dodatni dodatkowy przyrost, a autobus jadący zbyt blisko poprzednika może otrzymać ujemny. Przykład: luka jest o 100 s większa od rozkładowej, a $\gamma=0{,}05$. Przyrost zwiększa się o 5 s. Jest to uproszczony mechanizm narastania nierówności odstępów, bez jawnego liczenia liczby oczekujących pasażerów.

Ograniczenie chronologii działa **po** tym składniku. Niezerowe $\gamma$ wymaga obsługi zależności pomiędzy autobusami, dlatego nie jest obsługiwane przez szybką rekurencję.

Wybrany operacyjny model M3 i nowy fit 179 mają $\gamma=0$. Istnienie kodu i diagnostyki interakcji nie oznacza, że aktualne pokazy używają aktywnego sprzężenia odstępów.

Kod: [`run_simpy`](../../src/krakbus/sim/engine.py#L20), [`sim/interactions.py`](../../src/krakbus/sim/interactions.py).

### Osobny wariant z przybliżonym blokowaniem słupka

Wariant `InteractionPolicy` pozwala wybrać historię tej samej linii i kierunku (`route`) albo całego słupka (`stop`). Dodatkowe blokowanie odwołuje się do pojazdów innych bloków obecnych w historii słupka. Nie jest pełną symulacją kolejki o stanowiskach, długości peronu i manewrach.

Dla przyjazdu w chwili $t$ i zapamiętanych odjazdów innych pojazdów wyznaczamy:

$$
 t_{ready}=\max_{v\neq b}(B_v)+C,\qquad B^{block}=g\max(0,t_{ready}-t),\qquad 0\leq g\leq1.
$$

$C$ to `clearance_window_s`, a $g$ to `blocking_gain`. Np. ostatni odjazd był w 1000 s, wymagane rozdzielenie wynosi 20 s, a autobus przyjeżdża w 1010 s. Konflikt to 10 s; dla $g=0{,}5$ dodatkowe blokowanie wynosi 5 s. Kod stosuje je na wewnętrznych przystankach, a nie na pierwszym i ostatnim.

Opóźnienie odjazdu staje się $D^{dep}=D^{arr}+B^{block}$, a następny przyjazd uwzględnia blokowanie i przyrost. Wariant zapisuje osobno nominalne czasy zdarzeń i zegary procesu, a także liczniki korekt zegara i dodatniego blokowania. Pozwala to wykryć niespójności zamiast ukrywać je w eksporcie.

Ważne ograniczenie: historia przechowuje informacje o wcześniejszych zdarzeniach, a nie fizyczną liczbę stanowisk i pełną geometrię konfliktów. Wartość $g$ jest parametrem przybliżenia. Wybrany model nie ma aktywnego blokowania; diagnostyczne porównania interakcji nie wykazały podstaw do włączenia go w zamrożonym punkcie operacyjnym.

Kod: [`InteractionPolicy`](../../src/krakbus/sim/interactions.py#L21), [`run_interactions`](../../src/krakbus/sim/interactions.py#L81).

<a id="rozdzial-13"></a>

## Co właściwie dopasowujemy

Kalibracja to poszukiwanie parametrów modelu, dzięki którym wybrane własności symulacji przypominają własności obserwacji. Nie wymagamy, aby losowy autobus odtworzył sekundę po sekundzie pojedynczy rzeczywisty przejazd. Porównujemy wektor statystyk $S=(S_1,\ldots,S_J)$, na przykład kwantyle przyrostu opóźnienia albo korelację między opóźnieniem na końcu jednego kursu a początkiem następnego. Parametry oznaczamy $\theta$, obserwacje $Y$, a symulację z konkretnym losowaniem $X^{(m)}(\theta)$. Kalibracja rozwiązuje problem $\widehat\theta\in\arg\min_{\theta\in\Theta}\mathcal D(\theta)$, gdzie $\Theta$ to dozwolone granice parametrów. Znak $\in$, zamiast jednoznacznego znaku równości, przypomina, że różnych parametrów o podobnym wyniku może być wiele.

W lokalnym wariancie jest osiem dopasowywanych liczb: trzy dryfy dla pór dnia, skala i liczba stopni swobody rozkładu t-Studenta oraz trzy parametry pętli. Wariant korytarzowy dopasowuje oddzielne osiem liczb dla każdej linii i trzy liczby globalne: amplitudę $u$, jego współczynnik zależności czasowej oraz odchylenie efektu dnia. Przy sześciu liniach daje to $6\cdot8+3=51$ współrzędnych. Zwiększenie liczby współrzędnych zwiększa swobodę modelu i koszt badania, lecz samo nie oznacza lepszej identyfikacji. Kod: [parametry lokalne](../../src/krakbus/calib/fit.py#L32), [przestrzeń konkretnej linii](../../src/krakbus/calib/fit.py#L114), [przestrzeń korytarza](../../src/krakbus/calib/corridor.py#L10).

<a id="rozdzial-14"></a>

## Wspólne wsparcie porównania

Wsparcie oznacza zbiór konkretnych zdarzeń, na których można uczciwie obliczyć porównanie. Kluczem zdarzenia jest trójka `(service_date, trip_id, stop_sequence)`. Z obserwacji wybieramy pierwszy poprawny przyjazd i ostatni poprawny odjazd. Kurs z niejednoznacznym pojazdem jest odrzucany. Symulacja nie korzysta z filtrów jakości obserwacji, ale nie może mieć zduplikowanych kluczy. Kod: [normalizacja](../../src/krakbus/calib/summary.py#L67).

Odcinek musi łączyć sąsiednie przystanki w pełnym rozkładzie GTFS. Najpierw wyznaczamy następnik w rozkładzie, następnie sprawdzamy dostępność dobrych obserwacji obu końców. Jeśli brak środkowego przystanku, nie wolno udawać, że dwa odległe przystanki tworzą jeden zwykły odcinek. Dla pętli wymagamy obserwowanego `follows_block`, zgodności poprzednika z planem, tego samego pojazdu oraz skończonych opóźnień końca i początku. Zapas rozkładowy musi być nieujemny. Poprzednik spoza wybranego zakresu stanowi warunek brzegowy; nie staje się automatycznie cechą pętli w funkcji celu. Kod: [budowanie wsparcia](../../src/krakbus/calib/summary.py#L113).

Wsparcie powstaje z obserwacji przed ocenianiem parametrów. Gdy model nie zwróci wymaganej wartości, dostajemy błąd, a nie mniejszą tabelę. Inaczej zły model mógłby poprawiać wynik przez opuszczanie trudnych przypadków. Brak statystyki z powodu małej liczebności lub zerowej wariancji zapisujemy jako `NaN`, czyli wartość nieokreśloną. Zero jest konkretną wartością: zerowa korelacja oznacza brak liniowego związku, a `NaN` oznacza, że korelacji nie dało się wiarygodnie policzyć. Kod: [pobranie wymaganych wartości](../../src/krakbus/calib/summary.py#L217), [korelacja i progi](../../src/krakbus/calib/summary.py#L229).

<a id="rozdzial-15"></a>

## Cztery rodziny statystyk

Dla odcinka kursu $i$ po przystanku $s$ liczymy $\Delta D_{i,s}=D^{arr}_{i,s+1}-D^{dep}_{i,s}$. Jeżeli autobus odjechał 60 s po czasie, a na następnym przystanku przyjechał 95 s po czasie, odcinek dołożył 35 s opóźnienia. Wynik nie jest czasem przejazdu; jest różnicą rzeczywistego i rozkładowego czasu przejazdu. Dla każdej linii i pory dnia obliczamy kwantyle poziomów 0,1; 0,5; 0,9; 0,95. Kwantyl 0,95 opisuje prawy ogon: około 95% wartości leży nie wyżej od niego. Kod: [przyrosty i kwantyle](../../src/krakbus/calib/summary.py#L268).

Na pętli oznaczamy opóźnienie końca przez $E$, opóźnienie startu następnego kursu przez $B$, a zapas rozkładowy przez $L$. Dla koszyków zapasu $[0,600),[600,1200),[1200,2400),[2400,\infty)$ statystyki to mediana pochłoniętego opóźnienia $\operatorname{med}(E-B)$ i udział punktualnych startów $\frac1n\sum_i\mathbf1\{|B_i|\le60\}$. Przykładowo koniec spóźniony o 420 s i następny start o 80 s dają pochłonięcie 340 s. Start -50 s mieści się w tolerancji bezwzględnej 60 s; start -70 s już nie. To symetryczna definicja przyjęta w kodzie, nie jednostronne kryterium wyłącznie spóźnień. Kod: [rodzina pętli](../../src/krakbus/calib/summary.py#L301).

Rodzina `chain` mierzy współczynnik Pearsona między $E$ a $B$ na zgodnych parach kursów danej linii: $r=\sum(E_i-\bar E)(B_i-\bar B)/\sqrt{\sum(E_i-\bar E)^2\sum(B_i-\bar B)^2}$. Duża wartość oznacza, że bardziej spóźnione końce zwykle łączą się z bardziej spóźnionymi startami. Nie dowodzi przyczynowości ani nie mówi, jaki procent sekund opóźnienia przenosi się dalej. Przy stałych $E$ albo $B$ mianownik jest równy zero i korelacja jest nieokreślona. Kod: [korelacja łańcucha](../../src/krakbus/calib/summary.py#L321).

Rodzina `u` bada wspólną zmienność różnych linii na tym samym skierowanym odcinku w tym samym oknie czasu. Od przyrostu odejmujemy medianę właściwą linii, odcinkowi i porze dnia: $R_i=\Delta d_i-\operatorname{med}(\Delta d\mid\text{linia, odcinek, pora})$. Następnie uśredniamy reszty w komórkach dzień-odcinek-okno-linia. Dla par linii liczymy korelacje osobno w dniach i uśredniamy je zwykłą średnią. Obserwacje ustalają aktywne komórki i dni. Kandydat nie może pomijać niewygodnego dnia z nieokreśloną korelacją; `np.mean` propaguje `NaN`. Usunięcie typowego poziomu pomaga odróżnić wspólne zakłócenia od stałej trudności konkretnej trasy. Pojedyncza linia nie daje żadnej pary linii. Kod: [reszty i wspólne komórki](../../src/krakbus/calib/summary.py#L331).

<a id="rozdzial-16"></a>

## Bootstrap całych dni i zamrożenie celu

Statystyki mają różne jednostki i naturalną zmienność. Błędu 10 s nie można bezpośrednio dodać do błędu korelacji 0,1 i uznać wyniku za sensowną miarę. Każdą cechę dzielimy przez ustaloną skalę. Skalę wyznaczamy wyłącznie ze zbioru `calib`, przed optymalizacją.

Załóżmy, że trening obejmuje $m$ dni. Jedna próbka bootstrapowa losuje $m$ całych dni z powtórzeniem. Dla dni A, B, C można wylosować C, A, C. Zachowujemy wszystkie powiązania wewnątrz każdego dnia; obie kopie C otrzymują różne techniczne identyfikatory, aby klucze się nie zderzały. Dla każdej próbki ponownie liczymy cały wektor statystyk. Dzięki temu skala opisuje zmienność funkcji podsumowującej wobec zmiany dni, a nie sztuczną niezależność tysięcy zdarzeń tego samego dnia. Kod: [resampling dni](../../src/krakbus/calib/objective.py#L51).

Dla cechy $j$ i $B_j$ poprawnych replik skala surowa wynosi $\widehat s_j=\sqrt{\frac1{B_j-1}\sum_b(S_j^{*(b)}-\bar S_j^*)^2}$. W kodzie użyto odchylenia z `ddof=1`. Finalnie $s_j=\max(\widehat s_j,f_{\mathrm{unit}(j)})$, gdzie dolne granice to 5 s dla sekund oraz 0,05 dla udziałów i korelacji. Jeśli bootstrap da 1,2 s, mianownik wynosi 5 s; chroni to przed ogromną karą za małe różnice w prawie stałej statystyce. Skali nie dzielimy ponownie przez $\sqrt m$. Nie jest ona przedziałem ufności parametrów. W konfiguracji użyto 100 replik i minimum 80% poprawnych replik cechy; co najmniej dwa dni są konieczne. Kod: [zamrożenie skal i aktywnych cech](../../src/krakbus/calib/objective.py#L84).

Cecha jest aktywna, jeśli jej wartość obserwowana jest skończona, udział poprawnych replik osiąga próg i skala surowa jest skończona. Dopiero aktywne cechy otrzymują wagi. Jeśli rodzina $f$ ma względną wagę $\alpha_f$ i $n_f$ aktywnych cech, pojedyncza cecha z tej rodziny dostaje $w_j=\alpha_f/(n_f\sum_{g\text{ aktywna}}\alpha_g)$. Przy równych wagach czterech rodzin każda ma łącznie 1/4, niezależnie od liczby cech. Jeśli aktywne są tylko trzy rodziny, każda ma 1/3. Przykładowo trzy rodziny o liczebnościach 12, 8 i 1 dają wagi cech odpowiednio 1/36, 1/24 i 1/3. Pojedyncza korelacja może więc silnie wpływać na wynik. Kod: [wagi rodzin](../../src/krakbus/calib/objective.py#L150).

<a id="rozdzial-17"></a>

## Odległość i powtarzanie symulacji

Dla $R$ seedów najpierw liczymy średnią każdej statystyki, a następnie odległość od danych:

$$
\bar S_j(\theta)=\frac{1}{R}\sum_{m=1}^{R}S_j(X^{(m)}(\theta)),\qquad \mathcal D(\theta)=\sum_j w_j\frac{|\bar S_j(\theta)-S_j(Y)|}{s_j}.
$$

 To ważona odległość L1 po standaryzacji. Bezwzględna wartość uniemożliwia znoszenie dodatnich i ujemnych błędów między cechami. Wynik jest bezwymiarowy; nie ma interpretacji jako liczba sekund ani procent poprawnych autobusów. Kod: [średnia statystyk](../../src/krakbus/calib/context.py#L134), [odległość](../../src/krakbus/calib/objective.py#L23).

Kolejność operacji ma znaczenie. Dla obserwacji 10, dwóch replik statystyki 6 i 14 oraz skali 2 odległość średniej wynosi $|(6+14)/2-10|/2=0$. Średnia odległości wynosi $(|6-10|/2+|14-10|/2)/2=2$. Kalibracja implementuje pierwszą wersję. Z kolei dodatkowy audyt może świadomie badać rozkład odległości pojedynczych replik; takich liczb nie należy utożsamiać bez sprawdzenia definicji.

Przykład dydaktyczny całej odległości: załóżmy trzy aktywne cechy. Dwie pierwsze z jednej rodziny mają wagi po 0,25, a trzecia, jedyna w drugiej rodzinie, wagę 0,5. Obserwacje wynoszą 20 s, 80 s i korelację 0,3; średnie statystyki modelu 25 s, 100 s i 0,2; skale 5 s, 10 s i 0,05. Znormalizowane błędy bezwzględne to 1, 2 i 2. Wynik wynosi $0{,}25\cdot1+0{,}25\cdot2+0{,}5\cdot2=1{,}75$. To liczba bez jednostki. Wskazuje łączny błąd w ustalonych skalach i wagach, nie 1,75 s ani 1,75%.

Te same seedy symulacji wykorzystujemy dla wszystkich kandydatów. To metoda wspólnych liczb losowych: porównanie mniej zależy od tego, że jeden kandydat przypadkiem dostał łatwiejsze zakłócenia. Seed dnia powstaje z pary seed replikacji-data przez `SeedSequence`, więc zmiana kolejności iterowania po dniach nie zmienia strumienia. Dodatkowe seedy sprawdzają podatność na losowanie; nie stają się automatycznie nowym kryterium wyboru. Kod: [seed dnia](../../src/krakbus/calib/context.py#L116), [dodatkowe seedy i odwrócenia rankingu](../../src/krakbus/calib/stability_metrics.py#L180).

<a id="rozdzial-18"></a>

## Wybór parametrów i restarty

Implementacja korzysta z Optuny i `TPESampler`. Ogólna intuicja TPE polega na dzieleniu dotychczasowych prób według jakości i proponowaniu parametrów sprzyjających dobrym wynikom. Intuicję wyraża stosunek $l(\theta)/g(\theta)$: $l$ opisuje parametry związane z lepszymi dotychczasowymi wynikami, a $g$ z pozostałymi. Proponowanie punktów o dużym stosunku sprzyja obszarom obiecującym. Te rozkłady są narzędziem szukania parametrów, a nie posteriorami prawdziwych parametrów modelu. Ich estymacją zajmuje się biblioteka, nie osobny kod napisany w repozytorium. Konkretne jądra, reguły podziału i ustawienia domyślne należą do zainstalowanej biblioteki. Kod jawnie ustawia seed i `n_startup_trials`; nie ustawia `multivariate=True`. Nie ma podstaw, by przypisywać tej implementacji wielowymiarowy TPE. Kod: [pętla badania](../../src/krakbus/calib/fit.py#L415).

Próbą numer 0 jest rzeczywiście oceniony model początkowy, dodany do historii jako COMPLETE. Budżet 64 obejmuje ten punkt oraz ewentualne próby nieudane. Osiem parametrów jest proponowanych przez `suggest_float`, z flagą `log` dla wybranych skal. Jeśli model utraci aktywną cechę, próba otrzymuje FAIL, a nie zero, arbitralną karę lub zmianę celu. Każda próba ma seed samplera zależny od głównego seedu i numeru próby, co umożliwia odtwarzalne wznowienie bez przechowywania wewnętrznego generatora TPE. Nie oznacza to, że przerwana próba nie zużyła budżetu: pozostawione RUNNING są zamieniane na FAIL. Kod: [seed próby](../../src/krakbus/calib/fit.py#L82), [kontrakt i wznowienie](../../src/krakbus/calib/fit.py#L312).

Dla liniowego parametru $x=a+z(b-a)$, $z\in[0,1]$. Dla logarytmicznego $x=\exp(\log a+z(\log b-\log a))$, zatem środek wynosi $\sqrt{ab}$. Przy granicach 1 i 100 środek logarytmiczny to 10, a liniowy 50,5. Taka transformacja zmienia rozkład przeszukiwanych fizycznych wartości, co trzeba pamiętać w interpretacji czułości. Kod: [transformacje współrzędnych](../../src/krakbus/calib/sensitivity_design.py#L53).

<a id="rozdzial-19"></a>

## Parametry globalne, lokalne i grupowe

Parametry lokalne określają charakter konkretnej linii; globalne próbują wyjaśnić zależności wspólne. Jedna linia nie pozwala mierzyć korelacji między liniami, dlatego wspólne dopasowanie korytarza wymaga aktywnych cech `u`. Nawet przy wielu liniach parametr może kompensować inny parametr: większy dryf i silniejsze pochłanianie na pętli mogą dać podobne statystyki. Dobra wartość funkcji celu nie wystarcza do twierdzenia, że znaleziono jedyny prawdziwy mechanizm. Kod: [kontrola aktywnych cech u](../../src/krakbus/calib/corridor.py#L271), [zastrzeżenie identyfikowalności](../../configs/calib/global.yaml#L100).

W pooling grupowym linie dzielą lokalny wektor parametrów. Deskryptorem jest mediana dodatnich rozkładowych odstępów między odjazdami według linii i kierunku. Próg podziału jest medianą deskryptorów wyłącznie linii treningowych. Linie z odstępem nie większym od progu trafiają do `frequent`, pozostałe do `regular`, a brak użytecznych danych do `pooled`. W zamrożonej konfiguracji próg to 1155 s, czyli 19,25 min; `frequent` obejmuje 144, 173, 179, a `regular` 124, 169, 174. Obce linie można przypisać z ich GTFS bez oglądania ich opóźnień. Kod: [deskryptory](../../src/krakbus/calib/groups.py#L11), [reguła grupowania](../../src/krakbus/calib/groups.py#L56).

Dla każdej grupy dopasowujemy wspólny zestaw ośmiu parametrów, utrzymując globalne $u$, efekt dnia i gamma. Startem jest mediana składowych indywidualnych modeli grupy. Późniejszy wariant awaryjny `pooled` to mediana składowych dopasowanych parametrów treningowych, a nie osobny estymator największej wiarygodności. Wybór między restartami nadal następuje po treningowej odległości, zaś dodatkowe seedy mają rolę diagnostyczną. Kod: [przestrzeń grupowa](../../src/krakbus/calib/groups.py#L117), [warstwa i fallback](../../src/krakbus/calib/group_fit.py#L54), [wybór restartu](../../src/krakbus/calib/group_fit.py#L225).

<a id="rozdzial-20"></a>

## Warunkowe dopasowanie interakcji

Gamma bada siłę mechanizmu oddziaływań przy ustalonych pozostałych parametrach. To problem warunkowy: $\widehat\gamma(\theta_0)=\arg\min_\gamma \mathcal D(\theta_0,\gamma)$. Nie jest równoważny wspólnemu $\arg\min_{\theta,\gamma}\mathcal D(\theta,\gamma)$. Repozytorium porównuje zakres interakcji route/stop, kilka restartów gamma oraz osobny sweep współczynnika blokowania. Dla zerowej gamma i zerowego blokowania adapter używa szybkiego silnika; pozostałe przypadki przechodzą przez silnik zdarzeniowy. Kod: [GammaSpace](../../src/krakbus/calib/interaction_fit.py#L13), [wybór silnika](../../src/krakbus/calib/interaction_fit.py#L107), [komórka fitu](../../src/krakbus/calib/interaction_study.py#L72).

Względna poprawa to $I=(\mathcal D_0-\mathcal D_{\mathrm{best}})/\mathcal D_0$. Przekroczenie zadanego progu materialności 0,02 sygnalizuje potrzebę wspólnego ponownego dopasowania parametrów nuisance. To reguła operacyjna, a nie test statystyczny o poziomie 2%. Badanie nie zamraża automatycznie modelu i nie dostarcza przedziału ufności gamma ani efektu przyczynowego. Historyczny model globalny zachował gamma=0 i blokowanie=0 po porównaniu poniżej tego progu. Kod: [decyzja warunkowa](../../src/krakbus/calib/interaction_study.py#L349), [model globalny](../../configs/calib/global.yaml#L98).

<a id="rozdzial-21"></a>

## Screening Morrisa i Sobol

Analiza czułości pyta, które zmiany parametrów najbardziej zmieniają wyjście modelu. Nie pyta bezpośrednio, które parametry najlepiej znamy. Morris bada trajektorie, gdzie w jednym kroku zmienia się tylko jedna współrzędna $z_i$. Efekt elementarny to $EE_i=[f(z+\Delta e_i)-f(z)]/\Delta$. Średnia $\mu_i$ zachowuje znak, $\mu_i^*=\operatorname{mean}|EE_i|$ opisuje rozmiar efektu, a odchylenie $\sigma_i$ jego zmienność między miejscami przestrzeni. Duże $\sigma_i$ może oznaczać nieliniowość, interakcje albo oba zjawiska. Nie rozdziela ich samodzielnie. Kod: [projekt Morrisa](../../src/krakbus/calib/sensitivity_design.py#L10), [analiza efektów](../../src/krakbus/calib/sensitivity_design.py#L176).

Repozytorium bada nie tylko całkowitą odległość, ale także wkłady rodzin oraz podpisane reszty $z_j=(S_j^{\mathrm{sim}}-S_j^{\mathrm{obs}})/s_j$. Ostatnie zachowują kierunek błędu, który zanika po wzięciu modułu w D. Projekt musi być kompletny i skończony; nie wolno usuwać nieudanych punktów albo imputować cech, bo trajektoria przestałaby odpowiadać założeniom metody. Przy ośmiu trajektoriach i $p$ parametrach koszt to $8(p+1)$ punktów, przed uwzględnieniem replik symulacji. Kod: [wyjścia screeningu](../../src/krakbus/calib/sensitivity_design.py#L142), [pełność projektu](../../src/krakbus/calib/sensitivity_design.py#L195).

Indeksy Sobola rozkładają wariancję wyjścia przy określonym rozkładzie niezależnych wejść. Pierwszy rząd $S_i=\operatorname{Var}(\mathbb E[Y\mid Z_i])/\operatorname{Var}(Y)$ opisuje samodzielny efekt. Całkowity $S_{T_i}=\mathbb E[\operatorname{Var}(Y\mid Z_{-i})]/\operatorname{Var}(Y)$ uwzględnia wszystkie interakcje z parametrem i. Przykład teoretyczny: dla $Y=Z_1+2Z_2$ i niezależnych jednostajnych wejść oba rzędy wynoszą 1/5 i 4/5; nie ma interakcji. Duża różnica $S_{T_i}-S_i$ wskazuje udział interakcji. W estymacji skończonej próby mogą pojawić się nieidealne wartości i niepewność numeryczna.

Kod tworzy projekt Saltellego z bazą potęgi dwójki i bez indeksów drugiego rzędu. Koszt to $N(p+2)$, np. przy N=128 i sześciu parametrach 1024 punkty. Współrzędne jednostkowe są niezależne i jednostajne; parametr logarytmiczny po transformacji ma rozkład log-jednostajny. Pozostałe parametry pozostają ustalone, więc indeksy są warunkowe względem tej decyzji i podanych granic. Stałe wyjście ma nieokreślone indeksy, ponieważ wariancja w mianowniku wynosi zero. Kod: [projekt Sobola](../../src/krakbus/calib/sobol.py#L26), [analiza i kontrola bloków](../../src/krakbus/calib/sobol.py#L63).

<a id="rozdzial-22"></a>

## Refinement, profile i stabilność

Lokalne zawężenie granic wybiera otoczenie we współrzędnych jednostkowych: $[\max(0,z_0-r),\min(1,z_0+r)]$, po czym przelicza je na jednostki fizyczne. Radius 0,1 oznacza dziesiątą część całego zakresu z każdej strony, a nie 10% bieżącej fizycznej wartości. Przy granicy otoczenie jest jednostronne. Refinement uruchamia osobny eksperyment z tym samym zamrożonym celem; nie przelicza bootstrapu. Kod: [lokalne granice](../../src/krakbus/calib/sensitivity_design.py#L102), [osobny fit refinement](../../src/krakbus/calib/refinement.py#L26).

Profil parametru utrzymuje wybraną współrzędną na kolejnych ustalonych poziomach i ponownie dopasowuje pozostałe. Przybliża więc $P_i(c)=\min_{\theta:\theta_i=c}\mathcal D(\theta)$. Płaski profil sugeruje, że inne parametry potrafią skompensować zmianę. Ponieważ D nie jest tu udokumentowanym ujemnym logarytmem wiarygodności, nie należy automatycznie stosować progów ilorazu wiarygodności i nazywać wykresu przedziałem ufności. Ponadto ograniczony budżet daje przybliżone minima. Kod: [FixedSpace](../../src/krakbus/calib/profiles.py#L33), [wykonanie profilu](../../src/krakbus/calib/profiles.py#L250).

Krzywa incumbent to najlepszy dotąd wynik $b_t=\min_{k\le t,\mathrm{COMPLETE}}\mathcal D_k$. Porównujemy restarty, budżety, względną późną poprawę $(b_{T-w}-b_T)/\max(|b_{T-w}|,10^{-12})$, rozrzut parametrów w skali jednostkowej i bliskość granic. Płaska końcówka jednej krzywej nie dowodzi globalnej zbieżności. Podobne wyniki przy różnych parametrach są wskazówką kompensacji. Dodatkowe seedy mogą odwrócić ranking, ujawniając zależność wyboru od Monte Carlo. Kod: [krzywa i diagnostyka budżetu](../../src/krakbus/calib/stability_metrics.py#L10), [rozrzut parametrów](../../src/krakbus/calib/stability_metrics.py#L80), [zgodność restartów](../../src/krakbus/calib/stability_metrics.py#L153).

<a id="rozdzial-23"></a>

## Co mierzy walidacja

Valid porównuje zamrożone modele z nowymi obserwacjami. Referencją wartości staje się $S(Y_{\mathrm{valid}})$, ale zbiór aktywnych kluczy, skale i wagi nadal pochodzą z calib: $\mathcal D_{\mathrm{valid}}=\sum_jw_j^{\mathrm{calib}}|\bar S_j(X_{\mathrm{valid}})-S_j(Y_{\mathrm{valid}})|/s_j^{\mathrm{calib}}$. Jeżeli któregokolwiek wymaganego składnika brakuje, pełna odległość jest niedostępna. Nie wolno usuwać cechy i ponownie normalizować pozostałych wag, a potem porównywać wyniku z treningiem. Kod: [score walidacyjny](../../src/krakbus/calib/validation.py#L27).

RMSE dotyczy prognozy średniej Monte Carlo w każdym zdarzeniu: $\mathrm{RMSE}=\sqrt{n^{-1}\sum_i(\bar d_i^{\mathrm{sim}}-d_i^{\mathrm{obs}})^2}$. Kwadraty mocniej karzą duże błędy; wynik ma jednostkę sekund. Dla błędów 0 i 10 s RMSE wynosi około 7,07 s. Natomiast KS i kwantyle rozkładu symulacji liczone są z połączonych replik. Statystyka KS to $D_{KS}=\sup_x|F_{\mathrm{obs}}(x)-F_{\mathrm{sim}}(x)|$. Jest miarą różnicy dystrybuant; repozytorium nie interpretuje jej jako niezależnego testu z p-value, bo powtarza to samo wsparcie obserwacji w replikacjach. Raport zawiera też q95 i udział opóźnień większych niż 300 s. Kod: [metryki dzienne](../../src/krakbus/calib/loo_metrics.py#L109).

Dla kolejnych autobusów rzeczywisty odstęp minus rozkładowy odstęp wynosi $e_i=d_i-d_{i-1}$. Przy rozkładowym odstępie 600 s, opóźnieniu bieżącego autobusu 180 s i poprzedniego 60 s rzeczywisty odstęp wynosi 720 s, a błąd 120 s. Poprzednika wyznaczamy z pełnego GTFS w grupie dzień-linia-kierunek-przystanek; luki obserwacji nie mogą tworzyć sztucznych sąsiadów. Wykluczamy ten sam kurs, blok i pojazd oraz filtrujemy rozkładowe odstępy 180-3600 s. Pozycja na trasie służy do krzywych odchylenia błędów i q95 z modułu błędu. Nachylenie regresji odchylenia względem pozycji mierzymy w sekundach na pełną długość trasy; mniej niż trzy poprawne koszyki daje NaN. Kod: [pary odstępów](../../src/krakbus/calib/loo_metrics.py#L11), [nachylenia](../../src/krakbus/calib/loo_metrics.py#L201).

<a id="rozdzial-24"></a>

## Baseline, ablacje i przenoszenie na nowe linie

Baseline rozkładowy przewiduje opóźnienie zero. Baseline AR korzysta z $d_{i+1}=a+\phi d_i+\varepsilon_i$, gdzie $\phi=\sum(x-\bar x)(y-\bar y)/\sum(x-\bar x)^2$, ograniczone do [-0,99;0,99], a $a=\bar y-\phi\bar x$. Reszty losuje się empirycznie z calib. Przy stałym x przyjmowane jest phi=0. W prognozie rekurencja korzysta z własnego poprzedniego opóźnienia, nie z kolejnych obserwacji dnia valid. Dopasowanie treningowe wykorzystuje bieżący przyjazd i następny przyjazd; empiryczne przyrosty wykorzystują bieżący odjazd i następny przyjazd. To ważne rozróżnienie. Kod: [fit baseline](../../src/krakbus/validation/baselines.py#L15), [rekurencyjna predykcja](../../src/krakbus/validation/baselines.py#L202).

Baseline empiryczny losuje przyrost z dostępnej puli, od najbardziej szczegółowej linia-odcinek-godzina do linia-godzina, grupa-godzina, wszystkie linie-godzina i puli całkowitej. Każdy szczegółowy poziom wymaga minimalnego wsparcia treningowego. Początkowe opóźnienie losowane jest z osobnych pul startów z calib; fallback jest zapisany w wyniku. Ta hierarchia zabezpiecza przed pozorną szczegółowością w miejscach z kilkoma przykładami. Kod: [pule](../../src/krakbus/validation/baselines.py#L109), [wybór puli predykcji](../../src/krakbus/validation/baselines.py#L212).

Ablacja wyłącza jeden mechanizm przy pozostałych zachowanych: łańcuchy, połączenia między liniami, wspólny u, efekt dnia albo interakcje. Po przecięciu grafu bloków kod odbudowuje klucze i mapuje szum według tożsamości kursów i odcinków, aby porównanie nie zmieniło przypadkiem losowań innych elementów. `m3_known_day` to osobna diagnostyka warunkowa: szacuje efekt dnia jako średnią $d_{i+1}^{arr}-d_i^{dep}-\mu_p t_i/60$ z obserwacji właśnie ocenianego dnia. Korzysta więc z wiedzy niedostępnej w prognozie przed tym dniem. Nie wolno interpretować jej jako zwykłej prognozy ex ante. Kod: [graf ablacji](../../src/krakbus/validation/ablations.py#L29), [szum](../../src/krakbus/validation/ablations.py#L66), [znany dzień](../../src/krakbus/validation/ablations.py#L124).

Leave-line-out sprawdza transfer na linie wyłączone z treningu bez lokalnego dopasowywania do ich opóźnień. Jest to osobny wymiar generalizacji względem nowych dni. Nazwa w repozytorium nie oznacza automatycznie pełnej krzyżowej walidacji ze świeżym refitem dla każdej linii; implementacja ocenia wskazany zbiór wyłączonych linii z zamrożonego rejestru. Warunki brzegowe dla tej oceny są konstruowane z empirycznego banku danych treningowych, a audyt chroni przed użyciem wyłączonych linii w tym banku. Kod: [ocena wyłączonych linii](../../src/krakbus/calib/leave_line_out.py#L201), [audyt granic](../../src/krakbus/calib/empirical_boundary.py#L25).

<a id="rozdzial-25"></a>

## Co pokazała historyczna walidacja M4

Dla korytarza sześciu linii zamrożona ocena czasowa obejmowała 61 710 poprawnych przyjazdów valid i dziesięć replikacji. Baseline AR miał niższe RMSE średniej prognozy na pięciu z sześciu linii. Na 179 M3 uzyskał 195,08 s wobec 221,88 s dla AR. Jest to porównanie konkretnej miary punktowej na tych dniach; nie rozstrzyga równocześnie jakości ogonów, korelacji i przebiegu pętli.

W badaniu bloków całej sieci tylko jedna para linii, 229-310, miała skończoną sparowaną różnicę korelacji M3 minus wariant z rozcięciem bloków we wszystkich trzech dniach. Efekt wynosił -0,00405, z opisowym przedziałem [-0,01071; 0,00032]. Wynik nie potwierdza przekonującego zaniku korelacji po rozcięciu bloków. Pozostałe braki wynikały ze wsparcia i nie zostały zamienione na zero.

Po rozszerzeniu do 27 modeli indywidualnych oceniono je osobno od pierwotnego LOO. Lepszy fit treningowego zestawu statystyk nie gwarantował niższego RMSE poza treningiem. Przykładowo na 704 opisowe porównanie dało 417,95 s przed lokalnym fitem i 522,78 s po nim. Oba zespoły prognoz miały inną liczbę seedów, dlatego nie jest to ablacja z idealnie wspólnymi losowaniami. Ukończony protokół i ukończony fit nie oznaczają potwierdzenia dobrej generalizacji.

Źródło liczb i historycznych zakresów: [wyniki M4](../results/WYNIKI_M4.md). Powyższych ocen modelu legacy nie przypisujemy nowemu kandydatowi chronologicznemu 179.

<a id="rozdzial-26"></a>

## Niepewność: trzy różne pytania

Odchylenie między seedami przy stałych parametrach i dniach mierzy zmienność symulacji. Bootstrap dni mierzy zmienność średniej metryki względem zmiany ocenianych dni. Niepewność parametrów dotyczyłaby zmiany dopasowania przy zmianie danych i wymagałaby osobnej procedury ponownego estymowania. Te trzy obiekty nie są wymienne.

Walidacja najpierw ma jedną wartość metryki dla każdego dnia i wariantu. Dla porównania modeli tworzymy sparowane różnice $\delta_d=m_d(A)-m_d(B)$, następnie bootstrapujemy całe dni i liczymy $\bar\delta^*$. Percentyle $\alpha/2$ oraz $1-\alpha/2$ dają przedział percentylowy, np. 0,025 i 0,975 dla 95%. Parowanie zachowuje fakt, że oba modele oceniamy w ten sam trudny albo łatwy dzień. Kod raportuje zarówno zwykłą średnią po dniach, jak i dodatkową średnią ważoną liczebnością zdarzeń; przedział dotyczy zwykłej średniej. Mniej niż pięć dni dostaje status `few_days`. Braki niefinitywne są jawnie pomijane w tabeli agregacji, zatem liczba użytych dni wymaga kontroli. Kod: [bootstrap i różnice](../../src/krakbus/validation/uncertainty.py#L9).

Przykład: różnice RMSE w trzech dniach wynoszą -10, -20 i +5 s. Średnia to -8,33 s, lecz nie wszystkie dni poprawiają się. Nie wolno zastąpić tych trzech dni trzydziestoma niezależnymi obserwacjami tylko dlatego, że każdy model miał dziesięć seedów. Dziesięć seedów zmniejsza szum Monte Carlo, ale nie tworzy dziesięciu nowych rzeczywistych poniedziałków.

<a id="rozdzial-27"></a>

## Co rzeczywiście pokazały badania M3

Historia M3 jest dobrym przykładem, dlaczego analiza matematyczna musi sprawdzać dziedzinę swoich wzorów. Początkowy Morris dla 51 parametrów miał 416 punktów, lecz tylko 321 poprawnych i trzy kompletne trajektorie z ośmiu. Późniejszy audyt odtworzył wszystkie 95 niepoprawnych punktów. W każdym zaobserwowanym przypadku opóźnienia startu były stałe przy zerowym odchyleniu resztki pętli, podczas gdy opóźnienia końca miały dodatnią zmienność. Wtedy korelacja chain ma zerowy mianownik. To matematyczna nieokreśloność statystyki w części dziedziny, a nie dowód braku związku. Nie obliczono rankingu przez wstawienie zer lub usunięcie trajektorii. Źródło: [audyt dziedziny Morrisa](../results/WYNIKI_M3.md#L34).

Osobno zaplanowano projekt z dolną granicą `delta_sd` równą 0,001 s. Ukończył wszystkie 416 punktów i osiem trajektorii. Ten bardzo mały próg usuwa deterministyczny podmodel i zabezpiecza konkretną statystykę; nie dowodzi, że rzeczywiste odchylenie fizyczne musi być większe od 0,001 s. Ranking dotyczy nowej jawnie zawężonej dziedziny. Lokalny Morris wokół wybranego dopasowania był zgodny między dwiema grupami seedów: korelacja Spearmana rankingu celu wyniosła około 0,9186, a czołowe dziesiątki miały 10/10 wspólnych parametrów. Spearman to korelacja rang; kod stosuje rangi średnie dla remisów, a przy remisie na granicy top-k porządek alfabetyczny. Taka zgodność dotyczy rankingu efektów w tym otoczeniu, nie unikalności parametrów. Źródło: [dodatnia dziedzina i lokalna odporność](../results/WYNIKI_M3.md#L41), [reguły rankingu](../../src/krakbus/calib/sensitivity_stability.py#L19).

Lokalny refinement dał minima 3,902795 i 3,952043 przy baseline 4,455643, ale diagnostyka nadal wskazywała późny postęp i różne parametry globalne. Profile przy większym budżecie zmieniały wcześniejsze sugestie. Po przywróceniu szerokich globalnych granic wspólny fit osiągnął 3,675760, blisko baseline warm-start 3,681030, przy sigma=26,944233 s, rho=0,732930 i SD dnia=1,521984 s. Na trzech dodatkowych seedach kolejność tych dwóch bliskich modeli odwróciła się. W osobnym badaniu 30 grup po trzy nowe seedy średnia różnica odległości zwycięzca-warm-start wyniosła -0,0156249 z przedziałem MC [-0,0349945;0,00406895]; zwycięzca był gorszy w 10/30 grup. Przedział obejmuje zero, zatem tak małej przewagi nie da się uczciwie przedstawiać jako stabilnej we wszystkich losowaniach. Źródło: [refinement](../results/WYNIKI_M3.md#L55), [szerszy fit i MC30](../results/WYNIKI_M3.md#L100).

Warunkowy Sobol zmieniał osiem parametrów, nie wszystkie 51: czołowe sześć ze screeningu oraz obowiązkowo rho i efekt dnia; pozostałe 43 pozostawały ustalone. Przy N=128 wykonano 1280 ocen. Dla całkowitej odległości ST sigma wyniosło około 0,44888, ST dryfu poza szczytem 179 około 0,31984, ST rho około 0,00216, a ST efektu dnia około 0,04331. Estymata S1 rho około -0,00135 nie oznacza fizycznie ujemnego udziału wariancji; jest błędem estymacji skończonego projektu i nie została obcięta do zera. Mały wpływ rho w tej warunkowej analizie nie dowodzi, że rho jest nieistotne dla wszystkich celów, zakresów i modeli. Źródło: [warunkowy Sobol M3](../results/WYNIKI_M3.md#L113).

Zamrożone leave-line-out obejmowało sześć wyłączonych linii, osiem dni i trzy replikacje. Średnie dzienne RMSE valid wyniosły od 241,33 s dla 123 do 417,95 s dla 704. Dla 704 średnie dzienne q95 wyniosło 1147,03 s w obserwacjach i 735,74 s w symulacji. To średnie kwantyli dni, nie kwantyle jednej połączonej próby. Prognozy zapisano przed odczytem opóźnień wyłączonych linii do oceny. Procedura dostarcza uczciwej oceny przenoszenia modelu, ale wartości wskazują zaniżanie ogonów większości linii. Zakończenie protokołu oceny nie oznacza potwierdzenia dobrej generalizacji. Źródło: [wyniki przestrzennego hold-outu](../results/WYNIKI_M3.md#L144).

<a id="rozdzial-28"></a>

## Aktualny przykład 179 z odcięciem 27.10.2026

Protokół obejmuje 11 dni calib i cztery dni valid: 06, 08, 14 i 26 października. Trzy pierwsze dni valid były oglądane historycznie; jedynym nowym dniem jest 26.10. Dnia 23.10 nie dopuszczono z powodu luki 327,9 min wobec limitu 30 min. Dzień zmiany czasu 25.10 jest specjalny, a 27.10 był niepełny. Nie poluzowano progów jakości. Kod i źródło liczb: [protokół](../../configs/experiments/179_20261027/protocol.yaml#L9), [raport danych](../results/REKALIBRACJA_179_20261027.md#L5).

Dopasowywano osiem parametrów lokalnych przy zachowanym M3 dla wspólnego u, efektu dnia i gamma=0. Dwa uprzednio zaplanowane restarty miały po 64 próby oraz seedy samplera 179 i 180; wspólne seedy symulacji wynosiły 101,202,303. Zwyciężył trial 55 pierwszego restartu: D spadło z 2,560305 do 2,080602, czyli o 18,74%. Drugi restart osiągnął 2,189292. Wszystkie 128 prób było COMPLETE. To poprawa treningowej miary przy ustalonych składnikach globalnych i budżecie. Kod i źródło liczb: [wybór](../../configs/experiments/179_20261027/selection.yaml#L1), [wyniki](../results/REKALIBRACJA_179_20261027.md#L35).

Było 21 aktywnych cech. Pełny wynik valid pozostaje niedostępny: najdłuższy koszyk zapasu ma tylko jedną parę zamiast minimum 10, więc brak pochłaniania opóźnienia i udziału punktualnych startów. Na calib były 16 par. Nie zmieniono kluczy ani wag. W 19 dostępnych cechach fit jest bliższy obserwacji w dziesięciu, a dalszy w dziewięciu; nie jest to zastępczy score ani test przewagi. Valid zawiera 20 968 dobrych przyjazdów, 20 113 porównywalnych odcinków i 619 par pętli. Źródło: [brak kompletnego score](../results/REKALIBRACJA_179_20261027.md#L39).

Na całym valid mediana obserwowana wynosi 142 s, baseline 197,1 ±14,1 s, a fit 205,6 ±15,6 s. Obserwowane q95 to 623 s, baseline 501,4 ±24,0 s, fit 561,2 ±27,3 s. Na nowym dniu 26.10 mediana wynosi 162 s wobec 199,3 ±28,2 i 208,2 ±29,5 s; q95 wynosi 700,2 s wobec 499,6 ±35,6 i 554,1 ±58,3 s. Znak ± oznacza odchylenie Monte Carlo statystyki z dziesięciu replikacji, nie przedział ufności danych lub parametrów. Fit poprawia część ogona, a pogarsza medianę. Źródło: [diagnostyka walidacji](../results/REKALIBRACJA_179_20261027.md#L41).

Dryf poza szczytem 11,9857 s/min niemal osiąga granicę 12. Dryfy rano i po południu to 2,1637 i 9,2869 s/min. Skala t-Studenta to 12,4340 s przy 8,6109 stopnia swobody; jej nie należy nazywać odchyleniem standardowym. Minimum postoju wynosi 119,4117 s, średnia resztki startu 24,3172 s, a jej SD 36,8259 s. Zapis efektywnych parametrów 179 jest w `model.routes['179']`; globalne wartości są zachowanym kontekstem. Źródło: [fitted.yaml](../../configs/experiments/179_20261027/fitted.yaml#L33), [interpretacja granicy](../results/REKALIBRACJA_179_20261027.md#L54).

W tym dopasowaniu 90,5% łącznego zysku funkcji celu wynika z korelacji kursów i jednej cechy pochłaniania przy najdłuższym postoju. Mediana pełnych opóźnień przyjazdu nie jest bezpośrednim składnikiem S, więc poprawa celu może współistnieć z jej pogorszeniem. Dodatkowe dziesięć seedów calib dało średnie odległości 2,9062 i 2,2528 oraz sparowaną różnicę -0,65345 z przedziałem bootstrapu replikacji MC [-0,83898;-0,48364]. To diagnoza stałych dni treningowych, nie dowód generalizacji. Źródło: [analiza wkładów](../results/REKALIBRACJA_179_20261027.md#L74).

W wariancie chronological-v1 minimum jazdy 1 s jest technicznym ograniczeniem chronologii, a nie empirycznie wyznaczonym czasem odcinka. Na valid przy dziesięciu seedach fit osiągnął minimum na 1577/231240 odcinków, czyli 0,682%, wobec 780/231240=0,337% baseline. Częstsze dotykanie ograniczenia ujawnia problem realizmu części przejazdów. Mianowniki sumują replikacje tego samego rozkładu i nie oznaczają tylu niezależnych obserwacji. Model pozostaje kandydatem; nie zastąpił automatycznie rejestru M3. Źródło: [chronologia i ograniczenia](../results/REKALIBRACJA_179_20261027.md#L63).

<a id="rozdzial-29"></a>

## Scenariusze, niepewność eksperymentów i rozszerzanie zakresu

### Co oznacza eksperyment ze scenariuszem

Pojedyncza realizacja to jedna symulacja konkretnego dnia i wariantu przy konkretnym losowaniu szumu. Dzień ma własny rozkład, a wariant modyfikuje wybrane wejścia modelu. Oznaczmy przez $M_{d,r,v}$ wynik miary dla dnia $d$, replikacji $r$ i wariantu $v$. Porównujemy $M_{d,r,v}$ z wynikiem referencji o tym samym dniu i indeksie replikacji. W ten sposób pytamy, jak zmienia się działanie zamrożonego modelu po interwencji. Nie jest to automatycznie pomiar skutku w rzeczywistym Krakowie.

Wspólne liczby losowe, czyli CRN, oznaczają, że porównywane warianty otrzymują tę samą realizację wspólnego efektu dnia, zakłóceń i warunków brzegowych wszędzie tam, gdzie tożsamość zdarzeń na to pozwala. Jeżeli zwykły dzień jest pechowy, obie porównywane symulacje mają ten sam pech. Matematyczne uzasadnienie daje $\operatorname{Var}(X-Y)=\operatorname{Var}(X)+\operatorname{Var}(Y)-2\operatorname{Cov}(X,Y)$. Dodatnia współzmienność może zmniejszać wariancję różnicy. Nie gwarantuje jednak zmniejszenia jej w każdym możliwym modelu. Implementacja: [interventions.py:89](../../src/krakbus/scenarios/interventions.py#L89).

### S1: zmiana efektywnego zapasu na pętli

Wariant S1 mnoży istniejący zapas $L_i$ przez współczynnik $q$, zatem $L'_i=qL_i$, a zmiana wynosi $\Delta L_i=(q-1)L_i$. Operacja obejmuje wybrane linie, kursy z poprzednikiem i skończonym nieujemnym zapasem. Nie obejmuje brakującej lub ujemnej przerwy. Dla $L_i=600$ s wariant połowy zapasu daje 300 s, a wariant $q=1{,}5$ daje 900 s. Kontrola $q=1$ powinna zachować realizacje i jest testem poprawności eksperymentu. Implementacja: [interventions.py:42](../../src/krakbus/scenarios/interventions.py#L42).

To zmiana parametru przenoszenia opóźnienia między kursami. Rozkładowe czasy odjazdów nie przesuwają się, a bloki nie są przebudowywane. Dlatego suma dodatkowego zapasu nie jest liczbą roboczogodzin ani potrzebnych autobusów. Długie postoje GTFS są mnożone tak samo jak krótkie, co daje szeroki eksperyment wrażliwości, lecz nie gotowy projekt organizacji transportu. Historyczna konfiguracja używa mnożników 0,5; 1; 1,5, trzech dni i 30 replikacji na dzień. Źródło ograniczeń: [WYNIKI_M5.md:53](../results/WYNIKI_M5.md#L53).

### S2: lokalne zakłócenie wspólnego pola

Pole $u_{s,k}$ opisuje zakłócenie skierowanego odcinka $s$ w oknie czasu rozkładowego $k$. S2 realizuje $u'_{s,k}=u_{s,k}+c$ dla wskazanego odcinka i okien pomiędzy początkiem włącznie a końcem wyłącznie. Dla innych komórek $u'=u$. Granice muszą leżeć na siatce okien modelu, odcinek ma być jednoznaczny, a horyzont musi obejmować interwencję. Przy przedziale 07:00-07:30 i skoku 120 s każdy objęty przejazd otrzymuje dodatkowe dwie minuty w tej składowej. Nie oznacza to pojedynczej sumy 120 s rozdzielanej między autobusy. Implementacja: [shocks.py:8](../../src/krakbus/scenarios/shocks.py#L8), [shocks.py:48](../../src/krakbus/scenarios/shocks.py#L48).

Ekspozycję określa odjazd rozkładowy, a nie przesunięty rzeczywisty czas przejazdu. To jawne założenie eksperymentu zapobiega temu, żeby samo powstanie opóźnienia zmieniało przynależność kursu do interwencji. Zerowy skok jest kontrolą tożsamości. Przy zamrożonym $\gamma=0$ późniejsze skutki mogą przenosić się przez kolejnych poprzedników i następców w blokach, lecz dodatkowe autobusy nie tworzą nowego korka przez model ruchu ulicznego. Implementacja ekspozycji: [shocks.py:72](../../src/krakbus/scenarios/shocks.py#L72).

### Zasięg i wygasanie zakłócenia

Dla każdego zdarzenia liczy się sparowany przyrost $\Delta D_i=D_i^{v}-D_i^{baseline}$. Kurs jest dotknięty, jeżeli największy przyrost jego opóźnienia w ocenianym horyzoncie osiągnie próg, historycznie 30 s. Zbiór bezpośredni wynika z ekspozycji odcinka, a zbiór osiągalny otrzymujemy przez przechodzenie po relacji poprzednik-następca. Kurs dotknięty pośrednio leży w zbiorze osiągalnym, lecz poza bezpośrednim. Odsetek dotkniętych to liczba dotkniętych podzielona przez liczbę kursów kwalifikujących się do zakresu i horyzontu. Macierz źródłowa linia-docelowa linia zawiera nakładające się zbiory osiągalności, więc jej pól nie należy sumować jako rozłącznego podziału skutków. Implementacja: [shock_metrics.py:58](../../src/krakbus/scenarios/shock_metrics.py#L58), [shock_metrics.py:83](../../src/krakbus/scenarios/shock_metrics.py#L83).

Powrót bada średni przyrost w kolejnych oknach po końcu skoku. Konfiguracje wymagają trzech kolejnych okien 900 s o dostatecznej liczebności i średnim przyroście co najwyżej 10 s. Potwierdzony spokojny odcinek musi leżeć po ostatnim zaobserwowanym przekroczeniu progu; późniejsze odbicie unieważnia wcześniejszą pozorną poprawę. Jeżeli pierwsze trzy kwalifikujące się okna zaczynają się 30, 45 i 60 minut po końcu skoku, raportowany czas wynosi 30 minut, a jego potwierdzenie następuje później. Brak potwierdzenia daje cenzurę prawostronną: czas właściwy jest nieznany, a wartość ograniczona odpowiada długości dostępnej obserwacji. Nie wolno opisywać jej jako zmierzonego czasu powrotu. Implementacja: [shock_metrics.py:10](../../src/krakbus/scenarios/shock_metrics.py#L10).

### S3: zmiana częstotliwości

Kursy grupuje się po linii, kierunku i pełnej sekwencji przystanków. Wariant `thin` usuwa co określony kurs wewnętrzny grupy, pozostawiając skrajne kursy. Wariant `insert` w wybranych dodatnich przerwach tworzy kopię wcześniejszego kursu i przesuwa wszystkie jego czasy o $\delta=(t_b-t_a)/2$. Nowy start wypada więc w połowie przerwy. Przykładowo między 08:00 a 08:10 pojawia się start o 08:05, z czasami jazdy i postojów odziedziczonymi po 08:00. To nie nowa optymalizacja trasy ani estymacja zmienionego popytu. Implementacja: [frequency.py:53](../../src/krakbus/scenarios/frequency.py#L53).

Historyczne S3 dotyczy 179 w obu kierunkach, startów 05:00-23:00 i wyboru co czwartego kursu lub co czwartej dodatniej przerwy. Nie należy zamieniać tego opisu na dokładnie -25% i +25% wszystkich kursów: działają skrajne kursy, wzorce i granice czasu. Raport podaje odpowiednio 188 zamiast 246 oraz 305 zamiast 246 kursów całej doby. Procenty to $(188/246-1)100\%=-23{,}58\%$ i $(305/246-1)100\%=23{,}98\%$. Źródło: [WYNIKI_M5.md:119](../results/WYNIKI_M5.md#L119).

### Wykonalne obiegi i kontrola przebudowy

Po zmianie liczby kursów algorytm przydziela pojazdy zachłannie. Kurs $j$ może kontynuować kurs $i$, jeśli terminal końcowy $i$ jest terminalem początkowym $j$ oraz $t_j^{start}\ge t_i^{end}+T_{min}$. Historycznie $T_{min}=360$ s. Wybierany jest najpóźniej gotowy dostępny pojazd; jeżeli nie ma odpowiedniego, powstaje nowy blok. To konstrukcja wykonalna według podanych reguł, bez dowodu minimalnej liczby pojazdów. Zakres musi obejmować wszystkie linie dotkniętych oryginalnych bloków. Implementacja: [frequency_blocks.py:13](../../src/krakbus/scenarios/frequency_blocks.py#L13).

`baseline` używa oryginalnych obiegów. `reblock_control` zachowuje ten sam rozkład kursów, lecz stosuje powyższy algorytm obiegów. Dlatego $M_{more}-M_{baseline}$ łączy skutki częstotliwości i przebudowy, a $M_{more}-M_{reblock}$ jest właściwym głównym porównaniem częstotliwości w przyjętej metodzie konstruowania obiegów. Nadal nie izoluje wszystkich możliwych decyzji organizacyjnych od częstotliwości. Historycznie sama kontrola ma 13 bloków na 179 wobec 15 w GTFS, a wariant częstszy 17. Źródło: [WYNIKI_M5.md:125](../results/WYNIKI_M5.md#L125).

### Jak zachować CRN po dodaniu kursów

Tablice szumu nie mogą być łączone według pozycji, bo wstawienie jednego kursu przesuwa następne indeksy. Zachowane kursy dostają poprzednie $\delta$ według `trip_id`, a zdarzenia poprzednie $\eta$ według `(trip_id, stop_sequence)`. Nowy kurs ma osobny generator zależny od ziarna replikacji, stabilnego identyfikatora kursu i rodzaju szumu, z kluczem wyznaczonym przez SHA-256. Jego $\delta$ ma lokalny rozkład normalny parametrów pętli, a $\eta$ jest lokalnie skalowanym rozkładem Studenta. Wspólne $e_d$ i pole $u$ pozostają niezmienione. Hash służy stabilnej tożsamości strumienia, a nie dopasowaniu statystycznemu. Implementacja: [frequency_noise.py:34](../../src/krakbus/scenarios/frequency_noise.py#L34), [frequency_noise.py:51](../../src/krakbus/scenarios/frequency_noise.py#L51).

### Odstępy, błąd odstępu i oczekiwanie

Dla planowych przyjazdów $a_i$ i opóźnień $D_i$ rzeczywisty przyjazd wynosi $A_i=a_i+D_i$. Dla par kolejnych w rozkładzie $H_i^{plan}=a_i-a_{i-1}$, a błąd odstępu $e_i=(A_i-A_{i-1})-H_i^{plan}=D_i-D_{i-1}$. Miara $\sigma_e$ jest próbkowym odchyleniem standardowym tych błędów. Nie jest odchyleniem samych opóźnień ani współczynnikiem zmienności odstępów. Pary są wybierane z planu w obrębie dnia, linii, kierunku i przystanku, z progami planowego odstępu i wyłączeniem tego samego pojazdu. Implementacja: [loo_metrics.py:10](../../src/krakbus/calib/loo_metrics.py#L10).

Oczekiwanie $W$ używa innej konstrukcji: rzeczywiste czasy są sortowane na każdym przystanku i kierunku, również po wyprzedzeniu. Kod bierze kompletne odstępy, których oba końce są w oknie. Dla niezależnych, równomiernych przyjść pasażerów i braku ograniczeń pojemności $W=E[H^2]/(2E[H])$, estymowane jako $\sum_i H_i^2/(2\sum_i H_i)$. Przedziały dłuższe są częściej trafiane przez losowego pasażera. Przy odstępach 300 i 900 s średnia to 600 s, lecz $W=(300^2+900^2)/(2(300+900))=375$ s, wobec 300 s dla stałego odstępu 600 s. Równoważnie przy momentach populacyjnych $W=E[H]/2+\operatorname{Var}(H)/(2E[H])$. Implementacja: [metrics.py:14](../../src/krakbus/scenarios/metrics.py#L14), [metrics.py:153](../../src/krakbus/scenarios/metrics.py#L153).

Wyprowadzenie wzoru jest proste. Gdy przyjście jest równomierne w konkretnej luce długości $H_i$, średnie czekanie wynosi $H_i/2$. Prawdopodobieństwo trafienia tej luki jest jednak równe $H_i/\sum_jH_j$, a nie $1/n$. Dlatego średnia ważona wynosi $\sum_i[H_i/(\sum_jH_j)](H_i/2)=\sum_iH_i^2/(2\sum_iH_i)$. Długie luki mają podwójne znaczenie: czeka się w nich dłużej i częściej się do nich trafia.

Kod łączy kompletne odstępy z przystanków danej linii i kierunków bez wag popytu. Wynik jest wskaźnikiem opartym na obserwowanych odstępach, nie średnim doświadczeniem wszystkich pasażerów. Nie uwzględnia osób znających rozkład, pozostania na przystanku z powodu pełnego pojazdu ani niekompletnych odstępów na brzegach okna. Dane puste, nieskończone, ujemne albo o niedodatniej średniej dają brak wyniku.

### Pozostałe KPI i agregacja

Mediana i p90 są liczone z opóźnień przyjazdu w oknie planowym. Pochłonięcie opóźnienia na pętli ma znak $B=D^{koniec\ poprzednika}-D^{odjazd\ następcy}$: dodatnie oznacza poprawę. Przykładowo spadek z 240 do 90 s daje 150 s pochłonięcia. Korelacja przenoszenia porównuje opóźnienie końca poprzednika z odjazdem następcy. Korelacja Pearsona to kowariancja podzielona przez iloczyn odchyleń standardowych; stały szereg nie ma zdefiniowanej korelacji. Implementacja: [loops.py:10](../../src/krakbus/validation/loops.py#L10), [metrics.py:37](../../src/krakbus/scenarios/metrics.py#L37).

Miary zasobów obejmują sumę długości kursów $\sum_i(t_i^{end}-t_i^{start})$, zajęcie bloków $\sum_b(\max_{i\in b}t_i^{end}-\min_{i\in b}t_i^{start})$ i maksimum równoczesnych kursów. Maksimum wyznacza uporządkowany ciąg zdarzeń +1 na starcie i -1 na końcu; przy tym samym czasie koniec jest rozpatrywany wcześniej. Kursy są więc traktowane jak przedziały półotwarte. Zajęcie bloków zawiera przerwy między ich skrajnymi kursami. Nie opisuje całej pracy kierowców i zajezdni. Implementacja: [frequency_blocks.py:104](../../src/krakbus/scenarios/frequency_blocks.py#L104).

### Sparowany bootstrap M5 i bootstrap M4

M5 najpierw wyznacza $\Delta_{d,r}=M_{d,r,v}-M_{d,r,ref}$, potem dla każdej replikacji $\bar\Delta_r=D^{-1}\sum_d\Delta_{d,r}$, a końcowy efekt $R^{-1}\sum_r\bar\Delta_r$. Bootstrap losuje z powtórzeniami całe indeksy replikacji, wyznacza średnie i bierze kwantyle 2,5% i 97,5% dla poziomu 95%. Te same indeksy służą dniom, wariantom i miarom. Przy trzech dniach i 30 replikacjach istnieje 90 par dzień-replikacja, ale rozkład bootstrap jest tworzony z 30 wartości uśrednionych po stałych dniach. Brak miary w którymkolwiek dniu nie jest po cichu zastępowany zmianą wag. Implementacja: [uncertainty.py:9](../../src/krakbus/scenarios/uncertainty.py#L9).

To niepewność Monte Carlo warunkowa na konkretnych dniach i modelu. Nie uwzględnia błędu parametrów ani reprezentatywności dni. W M4 walidacyjnym jednostką resamplingu jest cały dzień po uzyskaniu jego miary; kod wylicza także osobno wartość ważoną liczbą zdarzeń i oznacza mniej niż pięć dni jako `few_days`. Miliony zdarzeń i wiele seedów nie zamieniają trzech dat w milion niezależnych dni. Nie wolno stosować jednego opisu bootstrapu do obu etapów. Implementacja M4: [validation/uncertainty.py:10](../../src/krakbus/validation/uncertainty.py#L10).

### Skala, coverage i zależności między liniami

Ranking scaleout sortuje linie według liczby poprawnych przyjazdów tylko w partycji kalibracyjnej. Dla linii $l$ udział wynosi $p_l=n_l/\sum_jn_j$. Wybierany jest najkrótszy prefiks rankingu osiągający cel skumulowany. Jeżeli liczebności wynoszą 50, 30, 20, a celem jest 60%, potrzebne są dwie pierwsze linie i 80% zdarzeń. Coverage zaakceptowanych modeli indywidualnych jest sumą udziałów ich zdarzeń, a nie procentem liczby linii. Historyczne 27 modeli i 50,3612% przyjazdów calib nie oznacza trafności przewidywania 50,3612%. Implementacja: [scaleout.py:31](../../src/krakbus/validation/scaleout.py#L31), [scaleout.py:149](../../src/krakbus/validation/scaleout.py#L149).

City buduje graf linii wyłącznie z dni calib. Relacje oznaczają wspólny skierowany odcinek, wspólny blok albo obie naraz. Dla par powiązanych tylko blokiem dobiera kontrole bez obu relacji, o zbliżonych częstościach $f=3600/\operatorname{mediana}(H)$; warunek ma postać $|f_c/f_a-1|\le\tau$ dla każdej strony pary. Współzależność ocenia się korelacją średnich opóźnień linii w tych samych planowych oknach czasu. Nadwyżka blokowa to korelacja pary blokowej minus średnia korelacja jej kontroli w tej samej replikacji. Nie jest to automatycznie identyfikacja przyczynowa: kontrole częstotliwości nie wyrównują wszystkich różnic. Implementacja: [blocks.py:24](../../src/krakbus/validation/blocks.py#L24), [blocks.py:119](../../src/krakbus/validation/blocks.py#L119), [city.py:23](../../src/krakbus/validation/city.py#L23).

Wariant `no_cross_route_blocks` przecina relacje poprzedników tylko przy zmianie linii, zachowując inne następstwa. City porównuje go z M3 na aktywnych liniach całego zakresu, a model może korzystać z parametrów lokalnych i grupowych. Z kolei `network27` scenariuszy jest podzbiorem 27 linii. Przestrzenne LOO wymaga oryginalnych zamrożonych predykcji bez późniejszego dopasowania ocenianej linii; `post_route_fit` jest odrębnym trybem. Implementacja: [ablations.py:26](../../src/krakbus/validation/ablations.py#L26), [predict.py:78](../../src/krakbus/validation/predict.py#L78).

### S4 i S5: scenariusze warunkowe zaplanowane do wykonania

Planowane S4 ma badać przytrzymywanie do rozkładu lub według odstępu, z parametrem siły i oceną oczekiwania oraz czasu przejazdu. Matematycznie trzeba będzie jawnie określić regułę dodatkowego postoju, jego ograniczenia i to, na których przystankach działa. Obecna lista etapów nie zawiera ukończonego eksperymentu S4, więc żadnej konkretnej takiej reguły nie należy przedstawiać jako już zastosowanej implementacji.

Planowane S5 ma reprezentować priorytet lub wydzielony pas przez założone zmniejszenie wariancji $\eta$ albo dryfu $a$ na wybranych odcinkach. Plan przewiduje siatkę dwóch lub trzech wartości założenia i wykres wrażliwości. Jeśli przyszły wariant przyjmie mniejszy rozrzut, lepszy wynik będzie warunkowy właśnie na przyjętej skuteczności priorytetu. Sam eksperyment nie dowiedzie, o ile prawdziwy buspas zmniejsza szum ruchu. S4 i S5 są jawnymi planami, a nie ukończonymi wynikami. Źródło: [M5_scenariusze.md:38](../milestones/M5_scenariusze.md#L38).

### Granice wniosków z dotychczasowych rezultatów

Dokumentacja historycznego S3 z 22.10.2026 podaje dla częstszego wariantu 179 względem kontroli skrócenie $W$ o 18,70 s, wzrost mediany opóźnienia o 23,90 s i wzrost $\sigma_e$ o 77,72 s. Rzadszy wariant wydłuża $W$ o 134 s mimo spadku mediany opóźnienia. To przykład różnych celów jakości: mniejsze opóźnienie rozkładowe nie musi oznaczać krótszego oczekiwania. Liczby dotyczą trzech zamrożonych dni, modeli po fitach M4, 30 replikacji na dzień i silnika fast przy $\gamma=0$. Nie są pomiarem wpływu dodatkowych autobusów na kongestię, cenę obsługi ani minimalną flotę. Źródło: [WYNIKI_M5.md:132](../results/WYNIKI_M5.md#L132).

S1-S3 są zaimplementowane i opisane w wynikach, natomiast S4-S5 i badania progu, kaskad oraz samoistnego zbijania pozostają otwarte w planie M5. W szczególności miar planowanych do zbijania, takich jak $CV_H$ i udział par z odstępem poniżej jednej czwartej rozkładowego, nie należy przedstawiać jako już ukończonych wyników scenariuszy. Grafika Unity pokazuje zapisane trajektorie i ich przybliżenia geometryczne; sam realistyczny obraz nie potwierdza kalibracji modelu transportowego. Źródła: [WYNIKI_M5.md:5](../results/WYNIKI_M5.md#L5), [M5_scenariusze.md:80](../milestones/M5_scenariusze.md#L80).

<a id="rozdzial-30"></a>

## Matematyka eksportu i wizualizacji

### Współrzędne geograficzne jako lokalne metry

Wspólny początek to szerokość $\varphi_0=50{,}0617^\circ$ i długość $\lambda_0=19{,}9373^\circ$. Eksport wyznacza $x=R\cos\varphi_0\,(\lambda-\lambda_0)\pi/180$ oraz $z=R(\varphi-\varphi_0)\pi/180$, przy $R=6\,371\,000$ m. Oś $x$ wskazuje wschód, $z$ północ, a Unity używa $y$ jako wysokości. Różnica 0,001 stopnia szerokości daje około 111,19 m, a długości w Krakowie około 71,4 m. Cosinus uwzględnia zwężenie równoleżnika. To lokalne przybliżenie equirectangular, nie pełna geodezyjna reprojekcja. Implementacja: [geo.py:15](../../src/krakbus/viz/geo.py#L15).

### Rzutowanie przystanków na trasę

Dla odcinka od $a$ do $b$ i punktu $p$ współczynnik rzutu to $t=\operatorname{clip}_{[0,1]}((p-a)\cdot(b-a)/\|b-a\|^2)$, a stopa rzutu $q=a+t(b-a)$. Ograniczenie do [0,1] jest ważne: szukamy na odcinku, a nie nieskończonej prostej. Dla $a=(0,0)$, $b=(100,0)$, $p=(40,15)$ otrzymujemy $t=0{,}4$, $q=(40,0)$ i błąd 15 m. Długość łuku to suma długości przebytych fragmentów łamanej. Implementacja: [polyline.py:24](../../src/krakbus/viz/polyline.py#L24).

Niezależny najbliższy rzut może pomylić powracające fragmenty trasy. Kod wybiera do pięciu lokalnych minimów odległości i używa programowania dynamicznego z warunkiem niemalejącej długości łuku $s_j\ge s_{j-1}$. Rekurencja to $C_j(k)=d_j(k)+\min_{m:s_{j-1}(m)\le s_j(k)}C_{j-1}(m)$. Minimalizowana jest suma odległości, nie kwadratów. Dodatkowe kandydatury przy poprzednim $s$ podtrzymują wykonalność bez cofania. To dopasowanie przystanków do kształtu GTFS, nie pełny probabilistyczny map matching GPS. Implementacja: [polyline.py:51](../../src/krakbus/viz/polyline.py#L51).

Fragmenty między przystankami wycina się po długości łuku i upraszcza metodą Douglasa-Peuckera z tolerancją 2 m. Najdalszy punkt zostaje zachowany, jeśli jego odległość od odcinka łączącego końce przekracza tolerancję; operacja powtarza się na podfragmentach. Gdy brak kształtu albo przystanek leży dalej niż 100 m, eksport sieci używa odcinka prostego i zlicza przyczynę. Uczciwy opis mapy powinien wspominać to przybliżenie. Implementacja: [polyline.py:131](../../src/krakbus/viz/polyline.py#L131), [export_network.py:103](../../src/krakbus/viz/export_network.py#L103).

### Czas, pozycja i kierunek replayu

Eksport DES rozkłada ruch ze stałą prędkością względem długości łuku między odjazdem i przyjazdem: $s(t)=L(t-t_a)/(t_b-t_a)$. Potem interpoluje na fragmencie łamanej zawierającym tę odległość. Dla długości 600 m i czasu 120 s prędkość prezentacji to 5 m/s; po 30 s pojazd jest na 150. metrze łuku. Wierzchołki łamanej stają się dodatkowymi próbkami czasowymi, aby późniejsza interpolacja Unity nie ścinała zakrętów. Kierunek ma postać $\operatorname{atan2}(\Delta x,\Delta z)$ w stopniach modulo 360. Odpowiada to zeru na północ i 90 stopniom na wschód. Postój utrzymuje pozycję; brak połączenia może ukrywać przejazd. Implementacja: [des_replay.py:17](../../src/krakbus/viz/des_replay.py#L17).

Unity między próbkami używa $f=(T-t_i)/(t_{i+1}-t_i)$ oraz $p(T)=(1-f)p_i+fp_{i+1}$. Kąty interpoluje po krótszym obrocie: między 350 a 10 stopniami środek wypada na 0, nie 180. Opóźnienie, linia, kurs i postój pochodzą z lewej próbki bez interpolacji. Luka ponad 120 s, czas poza zakresem lub próbka jawnie ukryta powodują niewidoczność. Przy powtórzonym czasie wybierana jest ostatnia próbka, co zapobiega dzieleniu przez zero. Implementacja: [VehicleTrack.cs:38](../../unity/Assets/Scripts/Core/VehicleTrack.cs#L38).

Zegar prezentacji przesuwa czas o $\Delta T=v\Delta t_{real}$. Prędkość 10 oznacza dziesięć sekund danych na sekundę czasu rzeczywistego. Pauza zatrzymuje zegar, a przewinięcie ogranicza go do zakresu. Po przekroczeniu końca stosowane jest modulo długości replayu, z zachowaniem dostępności dokładnie ostatniej próbki. Zmiana prędkości odtwarzania nie zmienia wyników symulacji. Implementacja: [PlaybackClock.cs:39](../../unity/Assets/Scripts/Core/PlaybackClock.cs#L39).

### Przybliżone opóźnienie przy raporcie GPS w pokazie

Odtwarzanie surowych pozycji ma dodatkowy historyczny eksporter w `tools/unity/export_gps_positions.py`. Jego zadaniem jest również oszacowanie koloru opóźnienia pomiędzy przystankami. To **inna konstrukcja niż dobre zdarzenia przystankowe używane do kalibracji**. Nie można przenieść jego uproszczeń na definicję obserwacji w `observed/events.py`.

Dla odległości $d_{prev}$ od poprzedniego słupka i $d_{cur}$ od bieżącego wyznacza udział $f=d_{prev}/(d_{prev}+d_{cur})$, ograniczony do $[0,1]$, i planowany czas w miejscu raportu $t^0=B^0_{prev}+f(A^0_{cur}-B^0_{prev})$. Są to proste odległości w lokalnych metrach, a nie postęp po łuku drogi. Na zakręcie albo w bocznej ulicy taki kolor jest przybliżeniem.

Na przystanku planowany moment jest przedziałem $[A^0,B^0]$. Wzór $D_{display}=t_{local}-\operatorname{clip}(t_{local},A^0,B^0)$ daje wartość ujemną przed planowanym przyjazdem, zero w planowym postoju oraz dodatnią po odjeździe. Tutaj $t_{local}=t_{epoch}-t_{midnight}$ oznacza sekundy od wybranej lokalnej północy, a $A^0,B^0$ są sekundami rozkładu względem tej samej doby; wyeksportowane pole JSON `t` zawiera natomiast $t_{epoch}$, czyli sekundy epoki. Przykład: plan 08:00:00-08:00:20; raport o 07:59:50 daje -10 s, o 08:00:10 daje 0, a o 08:00:35 daje 15 s. W ruchu przedział redukuje się do jednego interpolowanego czasu.

Ten samodzielny eksporter wybiera bieżącą lub poprzednią lokalną datę według mniejszej rozbieżności, używając lokalnych północy. Nie zastępuje to wersjonowanego dopasowania usług i początku doby GTFS w głównym pipeline. Pobyt przy początku trasy przed odjazdem jest oznaczany jako `layover`, z nieznanym opóźnieniem zamiast mylącego dużego przyspieszenia. Brak dopasowanego kursu również pozostawia opóźnienie nieznane. Opis dotyczy tej ścieżki eksportu GPS, a nie wszystkich formatów eksportu zdarzeń.

Kod: [`scheduled_offset`](../../tools/unity/export_gps_positions.py#L141), [`build`](../../tools/unity/export_gps_positions.py#L207), [kontrakt eksportu GPS](../unity/EXPORT_UNITY.md#pozycje-gps-obs_peak30jsonl). Kontrola jakości i walidacja matematyczna nadal korzystają z osobno opisanych zdarzeń kanonicznych.

### Wykres Mareya

Wykres Mareya zestawia poziomą oś czasu z pionową osią odległości wzdłuż wybranego wzorca trasy. Każdy kurs jest linią, której nachylenie przy osiach godziny-kilometry odpowiada prędkości w km/h. Równoległe przesunięcie w prawo pokazuje opóźnienie, a zmiana odstępu między liniami wskazuje zmianę regularności. Wykres zestawia rozkład z obserwacją i symulacją na wspólnej osi.

Repo wybiera najczęstszy pełny wzorzec przystanków dla kierunku i sumuje odległości po wielkim kole między kolejnymi słupkami. Dla szerokości $\varphi$ i długości $\lambda$ w radianach używa:

$$
 q=\sin^2\frac{\Delta\varphi}{2}+\cos\varphi_1\cos\varphi_2\sin^2\frac{\Delta\lambda}{2},\qquad l=2R\arcsin\sqrt q.
$$

To odległość geograficzna pomiędzy słupkami, a nie długość faktycznie krętej ulicy. Wykres może więc zaniżać dystans drogowy. Powtórzony słupek dostaje pierwszą pozycję we wzorcu; warianty z innym przebiegiem wymagają ostrożnej interpretacji. Tego wykresu nie należy utożsamiać z dokładną geometrią łamanej używaną w replayu DES.

Kod: [`pattern_km`](../../src/krakbus/viz/marey.py#L35), [`_draw_layers`](../../src/krakbus/viz/marey.py#L69).

### Teren: wysokość i trójkąty

Wysokość Unity to $y=h_{NMT}-h_0$. Odjęcie wspólnego poziomu odniesienia nie zmienia różnic wysokości. Siatka ma regularne węzły, ale rysowane są trójkąty, dlatego sampler wysokości musi zgadzać się z ich płaszczyznami. Dla względnego położenia $(f_x,f_z)$ w komórce i wysokości narożników SW, SE, NW, NE kod stosuje $h=SW+f_x(SE-SW)+f_z(NE-SE)$, gdy $f_x\ge f_z$, a w drugiej połowie $h=SW+f_z(NW-SW)+f_x(NE-NW)$. To interpolacja trójkątna przy przekątnej SW-NE, nie interpolacja biliniowa. Implementacja: [TerrainSurface.cs:103](../../unity/Assets/Scripts/Core/TerrainSurface.cs#L103).

Przy SW=0, SE=0, NW=0, NE=10 i środku komórki wynik trójkątny wynosi 5, podczas gdy biliniowy dałby 2,5. Ta różnica wyjaśnia, dlaczego pozornie poprawny inny interpolator może zanurzać autobus w rysowanej powierzchni. Cztery narożniki komórki muszą mieć ważne dane; zapisane zero w pustym węźle nie staje się pomiarem zerowej wysokości. Eksport zachowuje maskę NoData i obraca kierunek wierszy wysokości do porządku południe-północ. Źródła: [TerrainSurface.cs:84](../../unity/Assets/Scripts/Core/TerrainSurface.cs#L84), [export_terrain.py:209](../../src/krakbus/viz/export_terrain.py#L209).

Na zszywanych granicach kafelków city używa rzeczywistych trójkątów opublikowanej geometrii i współrzędnych barycentrycznych: $p=u a+v b+w c$, $u+v+w=1$, następnie $y=u a_y+v b_y+w c_y$. Małe ujemne tolerancje kompensują błąd numeryczny. Degeneracja rzutu trójkąta daje brak wyniku. Indeks komórek brzegowych ogranicza liczbę sprawdzanych trójkątów; nie zmienia wzoru wysokości. Implementacja: [CitySurface.cs:83](../../unity/Assets/Scripts/Core/CitySurface.cs#L83), [CitySurface.cs:107](../../unity/Assets/Scripts/Core/CitySurface.cs#L107).

### Mosty i podświetlenie trasy

NMT przedstawia grunt, więc przejazd mostem wymaga dodatkowego profilu. Eksport mostów dopasowuje obiekt OSM do konkretnego odcinka sieci i wyznacza liniową wysokość po długości łuku między punktami oparcia: $h(s)=h_0+(h_1-h_0)s/L$. Przy 204 i 208 m oraz połowie łuku otrzymujemy 206 m. Bez ważnych wysokości końców zapisuje nierozwiązany przypadek. Profil jest oznaczony jako przybliżenie, a nie pomiar pomostu. Unity wymaga bliskości profilu, zwykle do 12 m, oraz zgodności odcinka; przy wyszukiwaniu po linii odrzuca niejednoznaczny najbliższy odcinek. Nie stosuje globalnego podniesienia całego obszaru mostu. Implementacja: [bridges.py:74](../../src/krakbus/viz/city/bridges.py#L74), [BridgeProfiles.cs:85](../../unity/Assets/Scripts/Core/BridgeProfiles.cs#L85).

Podświetlenie linii to pas zbudowany z odcinków. Dla wektora $(\Delta x,\Delta z)$ prostopadła jednostkowa to $n=(-\Delta z,\Delta x)/\sqrt{\Delta x^2+\Delta z^2}$. Krawędzie leżą 7 m na każdą stronę, a każdy mały fragment tworzą dwa trójkąty. Wysokości czterech narożników pobiera się z mostu albo terenu i podnosi o 0,8 m. Segment jest dzielony na tyle części, by krok wynikał z lokalnej siatki, najwyżej około 20 m z technicznym minimum 1 m. Brak wysokości któregokolwiek narożnika pomija fragment. Przebudowa postępuje po 32 porcje pracy na klatkę; poprzednia gotowa geometria pozostaje widoczna do atomowej wymiany. Implementacja: [SelectedRouteOverlay.cs:95](../../unity/Assets/Scripts/Runtime/SelectedRouteOverlay.cs#L95).

### LOD, widoczność i rozmiar na ekranie

Przybliżony rozmiar kafelka w pikselach kamery perspektywicznej wynosi $P=S H/(2d\tan(\theta/2))$, gdzie $S$ jest rozmiarem kafelka, $H$ wysokością obrazu, $d$ odległością od jego środka, a $\theta$ pionowym kątem widzenia. Dla 1000 m, 1080 px, 10 km i 60 stopni otrzymujemy około 93,5 px. Większy $P$ uzasadnia drobniejszy LOD. Histereza modyfikuje próg przez $1-h$ albo $1+h$ zależnie od poprzedniego LOD, ograniczając przełączanie przy granicy. Sąsiednie kafelki są wyrównywane do różnicy najwyżej jednego poziomu. Implementacja: [CityTileSelection.cs:10](../../unity/Assets/Scripts/Core/CityTileSelection.cs#L10).

Dodatkowe ograniczenie zasobów uwzględnia liczbę szczegółowych kafelków i estymowane bajty tekstur oraz geometrii, z limitem 85% budżetu i miejscem na największą wymianę. Estymacja tekstur RGBA to $4(N_{foto}^2+N_{map}^2)$ bajtów. Dla siatki $n\times n$ występuje składnik $32n^2+24(n-1)^2$ bajtów. To oszacowania do sterowania zasobami, nie pomiar całej pamięci procesu. Odrzucanie poza kadrem sprawdza bryłę względem płaszczyzn widzenia. Autobus może być dostępny w replayu i jednocześnie niewyświetlany, bo jest poza kadrem. Brak ważnego terenu w city może natomiast unieważnić dostępność pozycji. Implementacja: [CityTileSelection.cs:57](../../unity/Assets/Scripts/Core/CityTileSelection.cs#L57), [BusView.cs:41](../../unity/Assets/Scripts/Runtime/BusView.cs#L41).

### Kolory i znaczniki źródła

Kolor koduje opóźnienie: postój albo NaN daje szary, wynik poniżej -60 s niebieski, od -60 do 60 s zielony. Między 60 a 180 s kolor interpoluje od zielonego do żółtego z wagą $(D-60)/120$, a między 180 a 300 s od żółtego do czerwonego z wagą $(D-180)/120$. Od 300 s jest czerwony. Dla 120 s waga pierwszej mieszanki wynosi 0,5. To skala graficzna, nie próg jakości walidacji. Implementacja: [DelayColors.cs:24](../../unity/Assets/Scripts/Core/DelayColors.cs#L24).

Źródło danych ma dodatkowy kod kształtu: symulacja używa czterech wierzchołków, tworząc romb, a obserwacje 32, przybliżając koło. Znacznik obraca się do kamery i ma kolor opóźnienia. Dla perspektywy wysokość widocznego przekroju na głębokości $d$ to $2d\tan(\theta/2)$, a jednostki świata na piksel to ta wartość podzielona przez wysokość obrazu. Bazowy promień znacznika wynosi 12 m. Kod mnoży go przez skalę $\max(1,14u/12)$, więc promień w świecie wynosi $\max(12,14u)$; szerokości linii wynoszą $3u$ i $7u$, gdzie $u$ to jednostki na piksel. Ograniczenie dolne zachowuje minimalny rozmiar świata, więc nie jest to idealnie stały rozmiar ekranu w każdym zbliżeniu. Dla ortografii używa wysokości $2\,orthographicSize$. Implementacja: [SourceMarker.cs:14](../../unity/Assets/Scripts/Runtime/SourceMarker.cs#L14), [SourceMarker.cs:43](../../unity/Assets/Scripts/Runtime/SourceMarker.cs#L43).

<a id="rozdzial-31"></a>

## Dodatkowe elementy obrazu miasta i ich znaczenie matematyczne

### Obrysy budynków, bryły LoD1 i dziedzińce

W danych LoD1 budynek jest uproszczoną bryłą o obrysie poziomym, podstawie i płaskim dachu. Obrys może być wielokątem z otworami. Otwór oznacza np. dziedziniec, więc nie powinien zostać wypełniony dachem ani ścianą przez środek. Eksport tworzy pionowe ściany na krawędziach zewnętrznych i wewnętrznych oraz dach z triangulacji ograniczonej obrysem. Nie dodaje automatycznie szczegółowych połaci, okien i geometrii kondygnacji.

Dla wysokości bezwzględnych budynku $H_{base},H_{top}$ i wspólnego odniesienia $H_0$ dach otrzymuje $y_{top}=H_{top}-H_0$. Podstawa jest obniżana do bezpiecznej wartości:

$$
 y_{base}=\min(H_{base},H_{ground,min})-m_{base}-H_0.
$$

$H_{ground,min}$ to najmniejsze ważne podłoże z komórek przecinających obrys, sprawdzane na dostępnych poziomach szczegółowości, a $m_{base}$ jest technicznym marginesem. Celem jest ukrycie dolnej części ścian pod terenem i uniknięcie unoszenia budynku po zmianie LOD. Nie wyznaczamy w ten sposób rzeczywistego fundamentu. Różnica $y_{top}-y_{base}$ może być większa niż źródłowa wysokość bryły przez to zabezpieczenie.

Każda dotknięta komórka wymaga ważności czterech węzłów. NoData nie jest wysokością 0 m. Brak pokrycia lub ważnej wysokości powoduje pominięcie budynku i zapis licznika, a nie ustawienie go na arbitralnej płaszczyźnie. Źródłowe wysokości LoD1 i NMT muszą być zgodne w pionowym układzie odniesienia. Odejmowanie tego samego $H_0$ nie naprawiłoby niezgodności dwóch różnych układów wysokości.

Kod: [`_parse_building`](../../src/krakbus/ingest/lod1.py#L146), [`prism`](../../src/krakbus/viz/export_buildings.py#L44), [`BuildingGround.minimum`](../../src/krakbus/viz/buildings_ground.py#L87), [`export_buildings`](../../src/krakbus/viz/export_buildings.py#L147).

### Widoczność budynków i cienie

Dla kafelka zabudowy kod oblicza przybliżony względny rozmiar ekranowy $q\approx R_b/[d\tan(\theta/2)]$, gdzie $R_b$ jest promieniem kuli obejmującej bounds kafelka, a $d$ odległością kamery od jego środka. Dla ortografii mianownik zależy od `orthographicSize`. To przybliżenie rozmiaru całego kafelka, a nie dokładny pomiar każdego budynku na ekranie.

Są dwa progi: niższy do widoczności i wyższy do cieni. Daleka bryła może być widoczna, ale już nie rzucać cienia. Histereza oznacza inny próg utrzymania już widocznego kafelka niż jego pierwszego włączenia. Jeżeli próg wejścia wynosi 0,02, a mnożnik histerezy 0,8, istniejący kafelek utrzyma widoczność do 0,016. Mały ruch kamery wokół 0,02 nie powoduje ciągłego migania.

Wyłączenie renderera zmniejsza pracę rysowania, ale samo nie usuwa siatki z pamięci. Dlatego wzrost płynności po ukryciu zabudowy nie oznacza równoważnego spadku zajętości RAM. Ręczny przełącznik budynków nadal może ukryć całą warstwę.

Kod: [`BuildingsView.ApplyCamera`](../../unity/Assets/Scripts/Runtime/BuildingsView.cs#L101), [`BuildingManifest.RenderingData`](../../unity/Assets/Scripts/Core/BuildingPackage.cs#L28).

### Ulice, woda i zieleń z OSM

Oś ulicy jest linią, a rysowana jezdnia obszarem powstałym przez buforowanie jej o połowę szerokości. Szerokość bierze się kolejno z poprawnego tagu `width`, liczby pasów pomnożonej przez założoną szerokość pasa, a w dalszej kolejności z tabeli klas dróg. Dla dwóch pasów po 3 m bufor ma promień 3 m i daje pas szerokości 6 m. To estymacja do prezentacji; nie stanowi modelu przepustowości drogi.

Obszary wody i zieleni pochodzą z wielokątów, są porządkowane geometrycznie i docinane do zakresu. Poszczególne warstwy mogą zostać zrasteryzowane do tekstury mapy. Ortofotomapa i stylizowana mapa OSM są dwiema prezentacjami przestrzeni, a nie dwiema różnymi symulacjami transportu.

Kod: [`road_width`](../../src/krakbus/viz/osm_layers.py#L61), [`build_layers`](../../src/krakbus/viz/osm_layers.py#L122), [`city/rasters.py`](../../src/krakbus/viz/city/rasters.py).

### Zaznaczony autobus poza kadrem

Stan „pojazd ma dostępną próbkę” różni się od „jego model znajduje się w bryle widzenia kamery”. Odrzucanie poza kadrem może wyłączyć model bez usuwania jego aktualnych danych. Panel i podświetlenie wybranej linii powinny zależeć od dostępności próbki i włączenia warstwy, a ramka przy autobusie dodatkowo od widoczności jego pozycji na ekranie.

Obecna implementacja zachowuje panel i linię po wyjeździe poza ekran. Ukrywa ramkę i etykietę przypiętą do modelu, którego transformacja może nie być aktualizowana podczas cullingu. Po powrocie do kadru oznaczenia wracają. Wyłączenie warstwy lub brak ważnej próbki nadal usuwa zaznaczenie. Nie wymaga to rysowania autobusów poza kadrem.

Podświetlenie pokazuje **całą linię obecną w geometrii sieci**, również warianty i oba kierunki, a nie prognozowaną przyszłą drogę konkretnego pojazdu. Turkusowa wstęga jest graficznym wyborem geometrii, nie wynikiem oddzielnego modelu ruchu.

Kod: [`BusView.IsAvailableInReplay`](../../unity/Assets/Scripts/Runtime/BusView.cs#L29), [`SelectionPanel`](../../unity/Assets/Scripts/Runtime/SelectionPanel.cs), [`ReplayPresentation.LateUpdate`](../../unity/Assets/Scripts/Runtime/ReplayPresentation.cs#L89).

<a id="rozdzial-32"></a>

## Koszt obliczeń, deterministyczność i odtwarzalność

### Od czego rośnie koszt eksperymentu

Oznaczmy liczbę wierszy zdarzeń przez $N$, liczbę kursów przez $T$, liczbę odcinków przez $J$, liczbę okien przez $K$, liczbę dni przez $D_n$, liczbę replikacji przez $R$ i liczbę ocen kandydatów przez $Q$. Samo pole $u$ jest tablicą $J\times K$ dla dnia. Większa sieć zwiększa zarówno liczbę zdarzeń, jak i pamięć szumu. Fast operuje głównie na tablicach, ale część pętli przechodzi po pozycjach kursów w blokach; nie należy utożsamiać wektoryzacji z zerowym kosztem liczby kursów.

W przybliżeniu koszt oceny parametrów mnoży się przez liczbę dni i seedów, a całego fitu dodatkowo przez liczbę prób: $Q\cdot D_n\cdot R\cdot C_{sim}$, plus przygotowanie statystyk, wsparcia, serializacja i kontrola tożsamości. Dla dwóch restartów po 64 próby, 11 dni i trzech seedów otrzymujemy do 4224 dziennych realizacji dla ocen kandydatów, jeśli każda próba wykonuje pełen zestaw. Nie oznacza to 4224 niezależnych dni obserwacji.

Dodatkowe badania bywają kosztowniejsze niż właściwy fit. Morris dla $p$ parametrów i $L$ trajektorii wymaga $L(p+1)$ punktów. Warunkowy Sobol bez drugiego rzędu wymaga $N_b(p+2)$ punktów; każdy punkt znowu obejmuje dni i replikacje. Profile wymagają ponownej optymalizacji pozostałych współrzędnych na każdym poziomie, a nie tylko jednego dodatkowego uruchomienia.

### Równoległość nie może zmieniać wyniku

Kolejka linii uruchamia niezależne dopasowania przy zamrożonych wspólnych parametrach. Jednoczesne joby przyspieszają pracę, lecz założeniem jest, że tożsamość wyniku nie zależy od tego, który proces skończył wcześniej. Seed powinien wynikać ze stabilnego identyfikatora zadania, a publikacja wyników powinna zachowywać deterministyczną kolejność tam, gdzie wcześniejszy rejestr służy jako wejście następnego kroku.

Tryb automatycznej liczby jobów szacuje limit CPU jako $\max(1,\lfloor C/(w+1)\rfloor)$, gdzie $w$ to liczba procesów replikacji wewnątrz joba; dodatkowa jedynka uwzględnia jego proces główny. Limit pamięci to $\max(1,\lfloor M f/m_{job}\rfloor)$, a wybierane jest minimum obu limitów. Przy braku odczytu pamięci pozostaje ograniczenie CPU i jawny komunikat. To heurystyka sterowania zasobami, nie dowód braku ryzyka wyczerpania RAM.

Retry może zaczynać od zaakceptowanej linii o największej liczbie wspólnych skierowanych odcinków, a przy braku odpowiedniego sąsiada od mediany parametrów korytarza. Wybór korzysta z calib i rejestru, nie z błędów valid. Warm-start jest propozycją punktu początkowego; nie nadaje automatycznie ocenianej linii jakości sąsiada.

Kod: [`run_ordered`](../../src/krakbus/validation/queue.py#L43), [`resolve_route_jobs`](../../src/krakbus/validation/queue.py#L182), [`choose_warm_start`](../../src/krakbus/calib/warm_start.py#L70).

### Migawki, hashe i wznowienie

Matematyczny eksperyment opisuje nie tylko $\theta$, ale też dane, rozkład, definicje statystyk, skale, wagi, wybór zakresu, seedy, wariant równania i kod. Wygodnie myśleć o jego tożsamości jako:

$$
 \mathcal I=\operatorname{hash}(\mathrm{dane},\mathrm{GTFS},\mathrm{split},\theta,\mathrm{cel},\mathrm{seedy},\mathrm{kod}).
$$

To zapis idei kontraktu; konkretne manifesty w repo mają własne pola i poziomy kontroli. Hash nie jest miarą jakości modelu. Pozwala stwierdzić, czy porównujemy te same wejścia i produkty.

Przyrostowy pipeline identyfikuje dzień na podstawie listy plików z okna D-1..D+1, ich rozmiarów, właścicieli kalendarza, progów i wersji pipeline'u. Taki odcisk zakłada niezmienność istniejących plików loggera: podmiana zawartości bez zmiany rozmiaru nie musi zmienić tego odcisku. Zamrożone eksperymenty stosują ponadto kontrole SHA zawartości utrwalonych artefaktów.

Wznowienie jest dopuszczalne dla tego samego kontraktu, a nie jako sposób przeniesienia dobrych prób do nowej definicji celu. Zmiana filtrów, minimum chronologii, kohorty dni albo aktywnych wag wymaga nowej identyfikacji eksperymentu. Po nowej kalibracji scenariusze należy uruchomić ponownie wraz z ich baseline i kontrolami, aby nie mieszać źródeł różnic.

Kod: [`day_fingerprint`](../../src/krakbus/observed/manifest.py#L32), [`snapshot.py`](../../src/krakbus/calib/snapshot.py), [`fit_study`](../../src/krakbus/calib/fit.py#L312), [`validation/artifacts.py`](../../src/krakbus/validation/artifacts.py).

### Weryfikacja, walidacja i oglądanie animacji

Weryfikacja sprawdza, czy program realizuje zamierzone równania: równoważność fast-SimPy, poprawność maksimum na pętli, brak cofania czasu w wariancie chronologicznym, zachowanie identyczności zerowej interwencji, stabilność seedów po zmianie kolejności zadań. Walidacja pyta, czy te równania użyte z wybranymi parametrami wystarczająco opisują obserwacje poza treningiem.

Test funkcjonalny Unity potwierdza, że warstwy się wczytują, zegar i klatki postępują, a czas, pozycja i kolor są poprawnie odtwarzane. Nie potwierdza trafności statystycznej prognozy. Płynna animacja może prezentować słaby model, a model o poprawnych statystykach może być narysowany nieprawidłowo.

Podobnie mediana czasu klatki, p95 i najgorsza klatka to różne statystyki. FPS jest odwrotnością czasu: dla stałego czasu $t_{ms}$ mamy $FPS=1000/t_{ms}$, np. 16,67 ms to około 60 FPS. Średnia odwrotności nie musi być odwrotnością średniej. Pojedynczy krótki benchmark w stałym kadrze nie dowodzi płynnego startu, braku skoków podczas ładowania ani małej latencji interakcji. Raporty wydajności opisują warunki pomiaru, a nie gwarancję na każdej maszynie.

Źródła kontroli: [`tests`](../../tests/), [`unity/Assets/Tests/EditMode`](../../unity/Assets/Tests/EditMode/), [raporty benchmarków](../benchmarks/), [opis prezentacji i ograniczeń pomiarów](../unity/UNITY_PRESENTATION.md).

<a id="rozdzial-33"></a>

## Jeden przykład łączący najważniejsze równania

To przykład dydaktyczny, nie odtworzenie rzeczywistego kursu. Przyjmijmy pierwszy kurs bloku z początkowym opóźnieniem $D_0=30$ s. Ma dwa odcinki po 120 s. Dla obu ustawmy dryf 3 s/min, efekt dnia 2 s i brak gamma.

Na pierwszym odcinku wspólne zakłócenie wynosi 10 s, a indywidualny szum -3 s. Dostajemy $q_0=3\cdot2+2+10-3=15$ s. Opóźnienie na następnym przystanku to 45 s, a przejazd trwa 135 s.

Na drugim odcinku przyjmijmy $u=4$ s i $\eta=-160$ s. Surowy przyrost to $q_1=6+2+4-160=-148$ s. Bez ograniczenia czas przejazdu wyniósłby -28 s. Przy minimum 1 s dozwolony przyrost to $\max(-148,1-120)=-119$ s. Końcowe opóźnienie kursu wynosi więc $45-119=-74$ s, czyli przyjazd 74 s przed rozkładem, ale po odjeździe z poprzedniego przystanku.

Następny kurs ma zapas $L=180$ s, minimum postoju 60 s i wylosowane $\delta=20$ s. Gotowość daje $-74+60-180=-194$ s, zatem start to $\max(-194,20)=20$ s. Zabezpieczenie chronologii nie oznacza tu realistycznej jazdy: jednosekundowy przejazd nadal jest podejrzanie szybki. Dlatego przykład przechodzi kontrolę kolejności, a zarazem pokazuje potrzebę sprawdzania realizmu.

Załóżmy teraz inną parę autobusów przyjeżdżających według rozkładu w odstępie 600 s. Pierwszy ma 20 s opóźnienia, drugi 140 s, więc rzeczywista luka to 720 s i błąd odstępu 120 s. Jeśli scenariusz zmieni oba opóźnienia o te same 100 s, luka i błąd odstępu nie zmienią się. Jeśli zmieni tylko drugi autobus, zmienią się również regularność i potencjalne oczekiwanie.

Do kalibracji nie porównujemy pojedynczego wylosowanego $\eta=-160$ s z jedną rzeczywistą obserwacją i nie uznajemy tego za ocenę całego modelu. Powtarzamy symulacje, liczymy cechy przyrostów i pętli na wspólnym wsparciu, a następnie ważoną odległość od obserwacji. Do walidacji przechodzimy z zamrożonymi parametrami. Do Unity trafiają wyliczone czasy i geometria, po czym animacja interpoluje pozycje pomiędzy próbkami.

<a id="rozdzial-34"></a>

## Najczęstsze pytania i granice interpretacji

### Czy model symuluje ruch samochodów, pasażerów i sygnalizację?

Podstawowy model opisuje czasy i opóźnienia autobusów na rozkładowych odcinkach. Wspólne pole jest statystycznym przybliżeniem warunków przejazdu. Nie symuluje indywidualnych samochodów, kolejek na każdym pasie ani potoków pasażerów. Osobny wariant blokowania przystanku również nie jest pełnym modelem stanowisk i manewrów.

### Czy opóźnienia dwóch linii są niezależne przy gamma równym zero?

Nie. Mogą dzielić efekt dnia, pole wspólnego odcinka oraz następstwo w tym samym bloku. Gamma równe zero wyłącza konkretny mechanizm wzmacniania błędu odstępów, a nie wszystkie zależności w sieci.

### Czy korelacja na wspólnym odcinku oznacza przeniesienie korka na odcinek sąsiedni?

Nie wynika to z obecnej struktury `u.spatial=independent`. Pole jest niezależne pomiędzy różnymi odcinkami. Dalsze skutki lokalnej interwencji przenoszą autobusy przez kolejne przystanki i kursy bloków. „Fala” przestrzennie skorelowanych korków wymagałaby odrębnego modelu pola.

### Czy mniejsze opóźnienie zawsze jest korzystniejsze dla pasażera?

Nie. Rzadsze kursy mogą być bliższe rozkładowi, a zarazem dawać znacznie dłuższe oczekiwanie. Dlatego oceniamy różne miary: opóźnienie, ogon, regularność, oczekiwanie i zasoby. Nie istnieje w projekcie jedna udowodniona miara zastępująca wszystkie cele organizatora i pasażera.

### Czy dobre dopasowanie oznacza prawdziwe wartości wszystkich parametrów?

Nie. Inne kombinacje dryfu, wspólnego szumu i pochłaniania na pętli mogą dawać zbliżone statystyki. Identyfikowalność wymaga, żeby dane i cel odróżniały takie kombinacje. Profile, restarty i screening pomagają wykryć problem, ale same nie dostarczają gwarancji unikalności.

### Czy 27 dopasowanych linii oznacza model całej sieci na takim samym poziomie jakości?

Nie. Pełna sieć może być uruchomiona z mieszanką parametrów indywidualnych i grupowych. Odsetek zdarzeń pokrytych parametrami lokalnymi jest miarą postępu kalibracji, a nie dokładności predykcji. Geograficzny zasięg sceny Unity również nie jest procentem skalibrowanej sieci.

### Czy można połączyć najlepszy parametr z jednego eksperymentu z najlepszym wynikiem innego?

Tylko jako nowy, jawnie opisany model wymagający oceny. Wynik dotyczy całego kontraktu: parametrów, wersji równania, danych, celu, seedów i zakresu. Zmiana jednego składnika może zmienić pozostałe zależności. Z tego powodu historyczne M3-M5, wariant chronologiczny i nowe dopasowanie 179 mają osobne artefakty.

### Co faktycznie pozostało do rozwinięcia?

W planach pozostają m.in. pełniejsze pokrycie kalibracją indywidualną całej sieci, dalsza ocena na nowych niezależnych dniach, scenariusze S4-S5 oraz badania progów i kaskad. Szczegóły należy czytać w aktualnych checklistach, a nie wyprowadzać z samego istnienia funkcji lub efektownej sceny. Ten przewodnik nie oznacza zakończenia całego projektu ani wszystkich badań.

Źródła statusu: [M3](../milestones/M3_kalibracja.md), [M4](../milestones/M4_walidacja.md), [M5](../milestones/M5_scenariusze.md), [M6](../milestones/M6_cala_siec.md), [tor sieci](../milestones/N_siec_krakow.md), [tor Unity](../milestones/U_unity_mcp.md).

<a id="rozdzial-35"></a>

## Mapa dalszej lektury

- Dane, kalendarz, jakość i początek eksperymentów: [M1](../milestones/M1_dane.md), [`configs/config.yaml`](../../configs/config.yaml), [`observed`](../../src/krakbus/observed/).
- Równania, silniki i warianty: [`sim`](../../src/krakbus/sim/), [chronologia](DES_179_CHRONOLOGY.md).
- Kalibracja i interpretacja jej badań: [instrukcja](KALIBRACJA.md), [historyczne wyniki M3](../results/WYNIKI_M3.md), [nowy fit 179](../results/REKALIBRACJA_179_20261027.md).
- Walidacja i generalizacja: [instrukcja](WALIDACJA.md), [wyniki M4](../results/WYNIKI_M4.md).
- Interwencje i koszty ich założeń: [instrukcja](SCENARIUSZE.md), [wyniki M5](../results/WYNIKI_M5.md), [`configs/scenarios`](../../configs/scenarios/).
- Geometria i odtwarzanie: [Unity](../unity/README.md), [dane przestrzenne](../data/README.md), [`viz`](../../src/krakbus/viz/), [`Unity Core`](../../unity/Assets/Scripts/Core/).
- Syntetyczny materiał na spotkanie jest w [wersji dla prowadzącego](../meetings/2026-10-30/README.md); ten dokument jest znacznie szerszym materiałem do zrozumienia matematyki i implementacji.
