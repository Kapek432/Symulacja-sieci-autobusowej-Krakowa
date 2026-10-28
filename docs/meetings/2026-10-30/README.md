# Analiza sieci autobusowej Krakowa i propagacji opóźnień

Spotkanie projektowe - 30 października 2026 r.

Stan na 28.10.2026: przygotowano model linii 179 na danych dostępnych do 27.10 oraz pokaz porównujący symulację z rzeczywistym ruchem. Model lepiej odtwarza część dużych opóźnień, ale gorzej typowe opóźnienie; ocena wymaga dalszych danych.

## Cel projektu

Badamy, jak opóźnienia autobusów narastają podczas przejazdu i przenoszą się na kolejne kursy tego samego pojazdu. Analizujemy również, kiedy zapas czasu na pętli ogranicza dalszą propagację. Model dopasowujemy do obserwacji rzeczywistego ruchu, a wyniki przedstawiamy w Unity.

Dane obejmują sieć autobusową Krakowa. Dopasowanie prezentowanego modelu i porównanie symulacji z obserwacjami wykonano dla linii **179**.

## Model propagacji

### Przejazd między przystankami

Opóźnienie na kolejnym przystanku zależy od dotychczasowego opóźnienia i przyrostu wyznaczonego przez model:

$$
\Delta_{i,s+1}=\Delta_{i,s}+\max\!\left(q_{i,s},\ \tau_{\min}-t_s\right).
$$

- $\Delta_{i,s}$ - opóźnienie kursu $i$ na przystanku $s$.
- $q_{i,s}$ - przyrost opóźnienia uwzględniający dryf zależny od pory dnia, efekt dnia, zakłócenie wspólne i szum indywidualny; opcjonalnie także sprzężenie od odstępu między autobusami.
- $t_s$ - rozkładowy czas odcinka.
- $\tau_{\min}$ - minimalny czas przejazdu, obecnie techniczne **1 s** w wariancie chronologicznym.

Ograniczenie czasu przejazdu zapewnia chronologię zdarzeń. Wartość 1 s jest zabezpieczeniem technicznym, a nie empirycznym oszacowaniem czasu przejazdu odcinka.

### Przejście na kolejny kurs

Dla następnego kursu $i^+$ tego samego pojazdu:

$$
\Delta^{\mathrm{odj}}_{i^+}=\max\!\left(\Delta_{i,\mathrm{koniec}}+\ell_{\min}-L_i,\ \delta_{i^+}\right).
$$

$L_i$ oznacza rozkładowy postój na pętli, $\ell_{\min}$ - minimalny postój, a $\delta_{i^+}$ - resztkowe opóźnienie startu. Dostępny zapas może pochłonąć część opóźnienia; pozostała część przechodzi na następny kurs. Łańcuchy kursów pozwalają uwzględnić propagację również między przeciwnymi kierunkami linii.

## Dane rzeczywiste

Łączymy dwa źródła:

- **GTFS:** rozkład jazdy, przystanki, geometria tras i planowe łańcuchy kursów.
- **Zapis GTFS-RT/GPS:** pozycje i informacje o rzeczywistym ruchu zbierane przez logger.

Obserwacje przypisujemy do właściwej wersji rozkładu i dnia obsługi. Następnie wyznaczamy zdarzenia przyjazdu i odjazdu oraz odpowiadające im opóźnienia. Kontrola jakości obejmuje luki i niejednoznaczne dopasowania.

- Zapis loggera rozpoczyna się **4.10.2026**; pierwszym pełnym dniem roboczym jest 5.10.
- Dostępne dane sięgają 27.10, godz. 21:54:58 CET. Ostatnim kompletnym dniem jest **26.10**; niepełny 27.10 pozostaje poza dopasowaniem i oceną.
- **Calib, 11 dni:** 05/07/09/12/13/15/16/19/20/21/22.10.2026.
- **Valid, 4 dni:** 06/08/14/26.10.2026. Pierwsze trzy były oceniane historycznie; 26.10 jest nowym dniem oceny.
- **Wsparcie 179:** na calib 57 165 dobrych przyjazdów, 54 745 odcinków i 1679 par kolejnych kursów; na valid 20 968 dobrych przyjazdów, 20 113 odcinków i 619 par.

23.10 wykluczono przez przerwę około 5,5 godziny, a 25.10 jako dzień specjalny ze zmianą czasu. Kontrola wykryła w części nocnych raportów całej sieci z 25.10 znaczniki pojazdów przesunięte do przodu o około godzinę; w skontrolowanych danych 179 i partycjach 26-27.10 takiej anomalii nie stwierdzono. Nie przesuwano automatycznie wszystkich znaczników ani nie włączano dnia specjalnego do treningu.

## Dopasowanie parametrów

### Dopasowywane parametry

Pierwsze dopasowanie oparto na pięciu dniach: 05/07/09/12/13.10.2026. Drugie rozszerzono do 11 dni z okresu 05-22.10, wymienionych powyżej jako calib. Korzysta ono z danych dostępnych do 27.10, po odłożeniu dni do oceny i pominięciu niekompletnych lub problematycznych zapisów.

Optymalizowano **8 parametrów linii 179**: tempo narastania opóźnienia w trzech porach dnia, skalę i liczbę stopni swobody szumu indywidualnego oraz trzy parametry postoju i rozpoczęcia kolejnego kursu. Liczba stopni swobody określa, jak często szum daje skrajnie duże zakłócenia: mniejsza wartość oznacza częstsze skrajności.

Wspólne zakłócenia odcinka i efekt dnia pozostawiono z pierwszego dopasowania. Podobne wahania opóźnień mogą wynikać zarówno z gorszych warunków całego dnia, problemów na konkretnym odcinku, jak i pojedynczego przejazdu. Na jednej linii trudno ustalić osobno udział każdej z tych przyczyn. Sprzężenie zależne od odstępu między autobusami jest w tym pokazie wyłączone.

Dopasowane tempo narastania opóźnienia wynosi około **2,16 s na minutę jazdy rano, 9,29 s po południu i 11,99 s poza szczytem**. Minimalny postój na pętli wynosi około **2 minut**. Są to parametry modelu, a nie bezpośrednie pomiary przyczyn opóźnień. Wartość poza szczytem jest bliska dopuszczonej granicy i wymaga dalszego sprawdzenia.

### Procedura optymalizacji

**Parametry → symulacja → statystyki wyniku → porównanie z danymi → kolejna próba parametrów.**

Ideę dopasowania opisuje:

$$
\theta^*=\arg\min_{\theta}D\!\left(S_{\mathrm{obs}},\widehat S_{\mathrm{sim}}(\theta)\right),
$$

gdzie $\theta$ to parametry modelu, $S$ - wektor porównywanych statystyk, a $D$ - miara rozbieżności między obserwacjami a symulacją.

Optuna sprawdza kolejne zestawy parametrów. Ustalone seedy generatora losowego i protokół replikacji ograniczają wpływ przypadkowych losowań na porównanie kandydatów. Celem jest odtworzenie statystycznych właściwości ruchu; pojedynczy losowy przebieg nie musi pokrywać się z każdą zaobserwowaną pozycją autobusu.

Porównujemy **21 statystyk**, np. medianę i wysokie kwantyle zmiany opóźnienia na odcinku, udział punktualnych startów po postoju oraz zależność opóźnienia następnego kursu od poprzedniego. Odcinki, pętle i zależność między kursami mają po jednej trzeciej łącznej wagi. Różnice przeliczamy do wspólnej skali, aby można było połączyć je w jeden wynik. Osobno sprawdzamy też poziom opóźnień przyjazdu.

Wykonano dwie serie po 64 próby, łącznie **128 zestawów parametrów**. Każdy sprawdzono przy trzech losowych realizacjach symulacji. Wynik dopasowania zmalał z **2,5603 do 2,0806**, czyli o **18,7%**. Niższa wartość oznacza mniejszą różnicę między wybranymi statystykami symulacji i danych użytych do dopasowania. Nie oznacza to skrócenia opóźnień autobusów o 18,7%.

### Walidacja

Parametry wybieramy na dniach kalibracyjnych. Zamrożony model oceniamy następnie na osobnych dniach, bez ponownego dopasowania. Wyniki kalibracji i walidacji raportujemy oddzielnie, wraz z liczebnościami, brakami i rozbieżnościami.

Pełna ocena jest jeszcze **niekompletna**. Dwie z 21 statystyk dotyczą postojów z zapasem co najmniej 40 minut. W dniach oceny znaleziono tylko jedną taką parę kursów, a potrzebujemy co najmniej 10. Spośród pozostałych 19 statystyk nowy model lepiej odtwarza 10, a gorzej 9.

![Mediana i kwantyl 0,95 opóźnienia dla 179 na nowym dniu valid 26.10.2026](../../figures/recalibration_179_valid_20261026.png)

Na nowym dniu 26.10 mediana obserwowana wynosi 162 s, punkt odniesienia daje średnio 199,3 s, a nowy model 208,2 s. Dla kwantyla 0,95 wartości wynoszą odpowiednio 700,2 s, 499,6 s i 554,1 s. Symulację przedstawiono jako średnią statystyki z 10 replikacji; kreski oznaczają odchylenie Monte Carlo. Nie są przedziałami ufności parametrów ani niepewnością między dniami. Ocena liczbowa dotyczy całego dnia i 5217 dobrych przyjazdów, a poniższy pokaz Unity - jego 30-minutowego fragmentu.

**Interpretacja:** nowy model lepiej oddaje duże opóźnienia, ale typowe opóźnienie nadal zawyża, nawet nieco mocniej niż model bazowy. Symulacja zachowuje kolejność zdarzeń i kursów, lecz częściej generuje bardzo krótkie przejazdy. Nie uznajemy jeszcze nowego modelu za ogólnie lepszy.

## Wizualizacja całego miasta

Scena **`BusReplayCity`** odtwarza zarejestrowany ruch rzeczywisty w kontekście przestrzennym Krakowa.

Wizualizacja obejmuje:

- teren z numerycznego modelu terenu oraz ortofotomapę;
- warstwy OpenStreetMap, w tym ulice, wodę i zieleń;
- budynki LoD1 i modele autobusów;
- sterowanie czasem, prędkością odtwarzania i wyborem pojazdu;
- gotowe kadry kamery oraz etykietę wybranego autobusu i podświetlenie całej jego linii;
- oznaczenia opóźnienia oraz regulację widocznego rozmiaru autobusów;
- poziomy szczegółowości i ograniczenie wyświetlania dalekiej zabudowy.

**Sprawdzony zestaw:** 14.10.2026, 07:30-07:59:59, 537 trajektorii GPS, 397 kafelków mapy i 91 257 budynków. Liczba trajektorii oznacza zakres paczki, a nie równoczesną widoczność wszystkich pojazdów. Ta scena pozostaje pokazem skali obserwacji; nowy fit jest prezentowany osobno na 179.

Widok całego miasta przedstawia obserwacje GPS. Zakres symulacji porównywanej z rzeczywistością obejmuje obecnie linię 179.

## Porównanie obserwacji i symulacji na 179

Osobna scena **`BusReplayComparison179Calibrated`** przedstawia obie warstwy na wspólnym zegarze dla **26.10.2026, 07:30-07:59:59**:

- **koło - GPS:** odtworzenie obserwowanego ruchu;
- **romb - DES:** odtworzenie wyniku symulacji;
- **kolor - opóźnienie:** zgodnie z legendą.

Warstwy można niezależnie ukrywać. Panel pojazdu przedstawia m.in. kurs, opóźnienie, źródło i identyfikator przebiegu. Identyfikatory pojazdów GPS i bloków DES nie stanowią mapowania jeden do jednego.

### Powstawanie symulowanego ruchu

1. Z GTFS odczytujemy przystanki, czasy rozkładowe i łańcuchy kursów 179.
2. Model w Pythonie/SimPy wyznacza zdarzenia przyjazdu i odjazdu z opóźnieniami, korzystając z dopasowanych parametrów, ustalonego seeda oraz warunków początkowych i brzegowych. Wynik kursu wpływa na następny kurs tego samego bloku.
3. Eksporter wyznacza pozycje pomiędzy zdarzeniami na geometrii trasy i zapisuje dane do odtwarzania. Unity wizualizuje zapisany wynik.

**Model wykorzystany w porównaniu:** wybrany na calib kandydat po dopasowaniu na danych dostępnych do 27.10, wariant chronologiczny z minimum 1 s, SimPy, seed 0. W interfejsie ma etykietę **„Kalibracja 27.10 - kandydat”**. GPS i DES zawierają po 15 trajektorii; aktywna liczba pojazdów zmienia się w czasie.

### Warunek początkowy i warunek brzegowy

**Warunek początkowy** określa stan, od którego rozpoczynamy symulację, np. opóźnienie pierwszego kursu w łańcuchu. Nie musi ono wynosić zero.

**Warunek brzegowy** opisuje wpływ części systemu, której nie symulujemy. W naszym modelu jest to sposób ustalenia opóźnienia startowego kursu, którego poprzedni kurs tego samego pojazdu znajduje się poza wybranym zakresem symulacji.

W implementacji dostępne są dwa sposoby ustalenia stanu na granicy:

- Z obserwowanego opóźnienia na końcu poprzedniego kursu, po zastosowaniu reguły pętli uwzględniającej zapas i minimalny postój.
- Z modelowego losowania resztkowego opóźnienia startu $\delta$, gdy nie korzystamy z obserwacji poprzednika lub ich brakuje.

**W tym pokazie** żaden kurs nie potrzebuje opóźnienia przejętego z kursu spoza symulacji. Pełna symulowana doba obejmuje 246 kursów; opóźnienia przechodzą między nimi przez postoje na pętlach.

### Zgodności i rozbieżności

**Przykład zgodności mechanizmu:** dla kursu z planowym przyjazdem do Jubilatu o 07:36 oba źródła wskazują opóźnienie: GPS 92 s, DES około 42 s. Kierunek odchylenia jest zgodny, a jego wielkość nadal różni się o około 50 s.

**Przykład rozbieżności:** dla innego kursu z planowym przyjazdem do Jubilatu o 07:44 obserwacje dają 512 s opóźnienia, a DES około 141 s. Ten przebieg zaniża duże opóźnienie o około 371 s. Są to ilustracje z ustalonego okna i seeda; ocenę jakości opieramy na całej próbie, a nie wybranych przypadkach.

Porównanie wizualne uzupełnia ocenę statystyczną. Różnica pojedynczej pozycji losowego przebiegu nie jest samodzielną miarą jakości modelu.

Otoczenie linii zawiera także modele przystanków: słupki oraz warianty z wiatą. Wyposażenie sześciu modelowanych przystanków jest umowne.

## Wyniki i dalsze prace

Przygotowano model i pokaz GPS/DES dla linii 179. Dopasowanie do danych treningowych jest lepsze, ale na osobnych dniach część wyników się poprawia, a część pogarsza. Do pełnej oceny brakuje przykładów długich postojów na pętlach i kolejnych nowych dni obserwacji.

### Dalsze prace

Plan dalszych badań obejmuje kontrolowane eksperymenty dotyczące propagacji opóźnień oraz rozszerzanie zakresu modelu:

- **Kryteria dopasowania i dalsza ocena:** na calib zbadać kompromis między korelacją kursów, statystykami pętli i rozkładem całych opóźnień; kolejne zmiany protokołu oceniać na nowych, niezależnych dniach. Obecnego valid nie używać do strojenia.
- **Scenariusze operacyjne:** zmiana zapasu na pętli, lokalne zakłócenia i zmiana częstotliwości.
- **Scenariusze warunkowe:** przytrzymywanie autobusów oraz priorytet na odcinkach. Plan obejmuje analizę wrażliwości na przyjęte założenia; uzyskane efekty będą wynikami modelowymi, a nie empirycznym pomiarem skuteczności tych interwencji.
- **Zachowanie zbiorowe:** zależność zasięgu zaburzeń od zapasu i siły zakłócenia, wielkość kaskad oraz zbijanie się autobusów przy różnych wartościach sprzężenia od odstępu.
- **Rozszerzenie sieci:** dalsza kalibracja i walidacja kolejnych linii, docelowo pełnej sieci, oraz rozszerzenie porównania DES/GPS w Unity z 179 na korytarz i większy obszar.
