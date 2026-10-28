# Analiza sieci autobusowej Krakowa i propagacji opóźnień

Spotkanie projektowe - 30 października 2026 r.

Stan na 28.10.2026: zakończono ponowne dopasowanie 179 na danych dostępnych do 27.10 i sprawdzono osobny pokaz nowego modelu. Wynik treningowy poprawił się, natomiast ocena poza treningiem jest niepełna i daje mieszany obraz zgodności z obserwacjami.

## Cel projektu

Badamy, jak opóźnienia autobusów narastają podczas przejazdu i przenoszą się na kolejne kursy tego samego pojazdu. Analizujemy również, kiedy zapas czasu na pętli ogranicza dalszą propagację. Model dopasowujemy do obserwacji rzeczywistego ruchu, a wyniki przedstawiamy w Unity.

Dane obejmują sieć autobusową Krakowa. Ponowne dopasowanie i porównanie symulacji z obserwacjami wykonano dla linii **179**.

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

**Co oznacza techniczne minimum 1 s?** Ograniczamy czas między odjazdem z jednego przystanku a przyjazdem na następny. Bez ograniczenia modelowany czas wynosiłby $t_s+q_{i,s}$. Wariant chronologiczny stosuje:

$$
T_{i,s}=\max\!\left(t_s+q_{i,s},\ \tau_{\min}\right).
$$

Przykład: rozkładowy przejazd trwa 60 s, a model proponuje zmniejszenie opóźnienia o 80 s. Dałoby to czas przejazdu $60-80=-20$ s, czyli przyjazd przed odjazdem. Dla $\tau_{\min}=1$ s przyrost zostaje ograniczony do $-59$ s, a przejazd trwa 1 s. To zabezpieczenie kolejności zdarzeń, nie założenie, że autobus zwykle pokonuje odcinek w sekundę. Minimum dotyczy czasu przejazdu, nie wartości opóźnienia.

„Empiryczny czas jazdy” oznaczałby czas oszacowany z obserwacji rzeczywistych przejazdów. Obecne 1 s jest wartością techniczną; częste osiąganie tego minimum może oznaczać nierealistycznie szybkie przejazdy i wymaga kontroli przy ocenie modelu.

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

### Parametry i identyfikowalność

Parametry opisują m.in. tempo narastania opóźnienia w różnych porach dnia, rozrzut zakłóceń i zachowanie na pętli. Część wielkości można dopasować na podstawie danych jednej linii; rozdzielenie wszystkich źródeł zmienności wymaga dodatkowych informacji i założeń.

Ponownie optymalizowano **8 parametrów lokalnych**: dryf trzech pór dnia, skalę i liczbę stopni swobody szumu indywidualnego oraz minimalny postój, średnią i odchylenie resztkowego opóźnienia startu. Wspólne zakłócenie odcinka i efekt dnia pozostawiono z wcześniejszego wspólnego dopasowania, a sprzężenie od odstępu między autobusami pozostaje wyłączone, gamma=0. To dopasowanie warunkowe linii, z jawnym ograniczeniem identyfikowalności składników globalnych.

Wybrany model ma dryf 2,16 s/min rano, 9,29 s/min po południu i 11,99 s/min poza szczytem. Skala szumu wynosi 12,43 s przy 8,61 stopniach swobody; minimum postoju to 119,41 s, a resztkowy start ma średnią 24,32 s i odchylenie 36,83 s. Skala rozkładu t-Studenta nie jest jego odchyleniem standardowym. Dryf poza szczytem dochodzi do górnej granicy poszukiwania, co ogranicza interpretację tego punktu jako jednoznacznego oszacowania parametrów.

### Procedura optymalizacji

**Parametry → symulacja → statystyki wyniku → porównanie z danymi → kolejna próba parametrów.**

Porównujemy statystyki zachowania ruchu: kwantyle przyrostów opóźnienia, pochłanianie opóźnienia na pętlach, udział punktualnych startów i zależność między kolejnymi kursami. Zestaw cech, ich skale i wagi ustalamy przed optymalizacją.

Ideę dopasowania opisuje:

$$
\theta^*=\arg\min_{\theta}D\!\left(S_{\mathrm{obs}},\widehat S_{\mathrm{sim}}(\theta)\right),
$$

gdzie $\theta$ to parametry modelu, $S$ - wektor porównywanych statystyk, a $D$ - miara rozbieżności między obserwacjami a symulacją.

Optuna sprawdza kolejne zestawy parametrów. Ustalone seedy generatora losowego i protokół replikacji ograniczają wpływ przypadkowych losowań na porównanie kandydatów. Celem jest odtworzenie statystycznych właściwości ruchu; pojedynczy losowy przebieg nie musi pokrywać się z każdą zaobserwowaną pozycją autobusu.

Zamrożono 21 aktywnych statystyk, z równą łączną wagą trzech rodzin: przyrostów na odcinkach, zachowania na pętlach i korelacji między kolejnymi kursami. Rozbieżności dzielimy przez skale ustalone z bootstrapu całych dni calib. Mediana całych opóźnień przyjazdu jest sprawdzana dodatkowo i nie jest bezpośrednim składnikiem tej funkcji celu.

Wykonano dwa restarty Optuny po 64 próby, łącznie 128 zakończonych prób. Każdy kandydat był oceniany przy trzech ustalonych seedach symulacji. Wybrano minimum na calib: **2,5603 -> 2,0806, poprawa o 18,7%**. Jest to poprawa konkretnego celu treningowego, a nie procentowa poprawa całego ruchu ani wynik walidacji.

### Walidacja

Parametry wybieramy na dniach kalibracyjnych. Zamrożony model oceniamy następnie na osobnych dniach, bez ponownego dopasowania. Wyniki kalibracji i walidacji raportujemy oddzielnie, wraz z liczebnościami, brakami i rozbieżnościami.

Pełny wynik valid jest **niedostępny**: dwie z 21 zamrożonych statystyk dotyczą zapasu na pętli od 2400 s, dla którego valid ma jedną parę przy wymaganych co najmniej 10. Nie usuwano tych cech ani nie przeliczano wag po ocenie. W 19 dostępnych cechach nowy fit zmniejsza błąd w 10 i zwiększa w 9.

![Mediana i kwantyl 0,95 opóźnienia dla 179 na nowym dniu valid 26.10.2026](../../figures/recalibration_179_valid_20261026.png)

Na nowym dniu 26.10 mediana obserwowana wynosi 162 s, punkt odniesienia daje średnio 199,3 s, a nowy model 208,2 s. Dla kwantyla 0,95 wartości wynoszą odpowiednio 700,2 s, 499,6 s i 554,1 s. Symulację przedstawiono jako średnią statystyki z 10 replikacji; kreski oznaczają odchylenie Monte Carlo. Nie są przedziałami ufności parametrów ani niepewnością między dniami. Ocena liczbowa dotyczy całego dnia i 5217 dobrych przyjazdów, a poniższy pokaz Unity - jego 30-minutowego fragmentu.

**Interpretacja:** nowy fit lepiej odtwarza część prawego ogona, lecz pogarsza medianę. Odcinki równe technicznemu minimum 1 s stanowią w sprawdzonych replikacjach valid 0,682% wobec 0,337% dla punktu odniesienia. Nie znaleziono naruszeń chronologii ani nakładania sąsiednich wybranych kursów bloku. Model zachowuje status kandydata z ograniczoną oceną, bez stwierdzenia ogólnej przewagi poza treningiem.

## Wizualizacja całego miasta

Scena **`BusReplayCity`** odtwarza zarejestrowany ruch rzeczywisty w kontekście przestrzennym Krakowa.

Wizualizacja obejmuje:

- teren z numerycznego modelu terenu oraz ortofotomapę;
- warstwy OpenStreetMap, w tym ulice, wodę i zieleń;
- budynki LoD1 i modele autobusów;
- sterowanie czasem, prędkością odtwarzania i wyborem pojazdu;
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

**Model wykorzystany w porównaniu:** wybrany na calib kandydat po dopasowaniu na danych dostępnych do 27.10, wariant chronologiczny z minimum 1 s, SimPy, seed 0. W interfejsie ma etykietę **„Kalibracja 27.10 - kandydat”**. GPS i DES zawierają po 15 trajektorii; aktywna liczba pojazdów zmienia się w czasie. Dzień, seed i okno ustalono przed oglądaniem animacji. Dotychczasowe sceny pozostają dostępne jako historyczne przykłady.

### Warunek początkowy i warunek brzegowy

**Warunek początkowy** określa stan, od którego rozpoczynamy symulację, np. opóźnienie pierwszego kursu w łańcuchu. Nie musi ono wynosić zero.

**Warunek brzegowy** opisuje wpływ części systemu, której nie symulujemy. W naszym modelu jest to sposób ustalenia opóźnienia startowego kursu, którego poprzedni kurs tego samego pojazdu znajduje się poza wybranym zakresem symulacji.
Przykład: hipotetycznie autobus przed kursem 179 realizował kurs innej linii. Jeśli symulujemy tylko 179, nie wyznaczyliśmy opóźnienia tamtego kursu. Musimy zatem dostarczyć stan wejściowy. Gdy oba kursy należą do symulacji, opóźnienie przechodzi między nimi bezpośrednio przez regułę pętli.

W implementacji dostępne są dwa sposoby ustalenia stanu na granicy:

- Z obserwowanego opóźnienia na końcu poprzedniego kursu, po zastosowaniu reguły pętli uwzględniającej zapas i minimalny postój.
- Z modelowego losowania resztkowego opóźnienia startu $\delta$, gdy nie korzystamy z obserwacji poprzednika lub ich brakuje.

Wybrany sposób i źródło danych zapisujemy w konfiguracji przebiegu. Nie wolno opisywać wyniku jako niezależnej prognozy, jeśli na wejściu wykorzystano obserwacje, które nie byłyby dostępne w chwili prognozowania. Dla danego zakresu może nie być kursów wymagających takiego warunku brzegowego.

**Warunek w pokazie:** konfiguracja dopuszcza obserwowany koniec poprzednika spoza zakresu, lecz dla wybranych kursów 179 dnia 26.10 liczba kursów brzegowych wynosi **0**. Pełny run obejmuje 246 kursów i 6027 zdarzeń; powiązania kursów obecnych w symulacji realizuje reguła pętli.

### Zgodności i rozbieżności

**Przykład zgodności mechanizmu:** dla kursu z planowym przyjazdem do Jubilatu o 07:36 oba źródła wskazują opóźnienie: GPS 92 s, DES około 42 s. Kierunek odchylenia jest zgodny, a jego wielkość nadal różni się o około 50 s.

**Przykład rozbieżności:** dla innego kursu z planowym przyjazdem do Jubilatu o 07:44 obserwacje dają 512 s opóźnienia, a DES około 141 s. Ten przebieg zaniża duże opóźnienie o około 371 s. Są to ilustracje z ustalonego okna i seeda; ocenę jakości opieramy na całej próbie, a nie wybranych przypadkach.

Porównanie wizualne uzupełnia ocenę statystyczną. Różnica pojedynczej pozycji losowego przebiegu nie jest samodzielną miarą jakości modelu.

Otoczenie linii zawiera także modele przystanków: słupki oraz warianty z wiatą. Wyposażenie sześciu modelowanych przystanków jest umowne.

## Wyniki i dalsze prace

Zakończono odtwarzalny eksperyment i przygotowano odpowiadającą mu demonstrację. Poprawa celu treningowego o 18,7% współistnieje z mieszanym wynikiem mediany i ogona poza treningiem. Pełny score valid pozostaje niedostępny przez brak wsparcia rzadkich długich postojów, a nowy dzień oceny jest tylko jeden.

### Dalsze prace

Plan dalszych badań obejmuje kontrolowane eksperymenty dotyczące propagacji opóźnień oraz rozszerzanie zakresu modelu:

- **Kryteria dopasowania i dalsza ocena:** na calib zbadać kompromis między korelacją kursów, statystykami pętli i rozkładem całych opóźnień; kolejne zmiany protokołu oceniać na nowych, niezależnych dniach. Obecnego valid nie używać do strojenia.
- **Scenariusze operacyjne:** zmiana zapasu na pętli, lokalne zakłócenia i zmiana częstotliwości.
- **Scenariusze warunkowe:** przytrzymywanie autobusów oraz priorytet na odcinkach. Plan obejmuje analizę wrażliwości na przyjęte założenia; uzyskane efekty będą wynikami modelowymi, a nie empirycznym pomiarem skuteczności tych interwencji.
- **Zachowanie zbiorowe:** zależność zasięgu zaburzeń od zapasu i siły zakłócenia, wielkość kaskad oraz zbijanie się autobusów przy różnych wartościach sprzężenia od odstępu.
- **Rozszerzenie sieci:** dalsza kalibracja i walidacja kolejnych linii, docelowo pełnej sieci, oraz rozszerzenie porównania DES/GPS w Unity z 179 na korytarz i większy obszar.
