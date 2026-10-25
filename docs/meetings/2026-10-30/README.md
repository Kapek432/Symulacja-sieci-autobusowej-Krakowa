# Analiza sieci autobusowej Krakowa i propagacji opóźnień

Spotkanie projektowe - 30 października 2026 r.

> **Do uzupełnienia po kalibracji 28.10:** zakres danych, dopasowane parametry, wyniki walidacji oraz konfiguracja symulacji wykorzystanej w porównaniu z obserwacjami.

## Cel projektu

Badamy, jak opóźnienia autobusów narastają podczas przejazdu i przenoszą się na kolejne kursy tego samego pojazdu. Analizujemy również, kiedy zapas czasu na pętli ogranicza dalszą propagację. Model dopasowujemy do obserwacji rzeczywistego ruchu, a wyniki przedstawiamy w Unity.

Dane obejmują sieć autobusową Krakowa. Obecny etap ponownego dopasowania i porównania symulacji z obserwacjami dotyczy linii **179**.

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

- Początek zbierania danych: **[UZUPEŁNIĆ 28.10: faktyczna data rozpoczęcia zbierania]**.
- Ostatni kompletny dzień i istotne luki: **[UZUPEŁNIĆ 28.10]**.
- Dni kalibracyjne dla 179: **[UZUPEŁNIĆ 28.10]**.
- Osobne dni walidacyjne: **[UZUPEŁNIĆ 28.10]**.
- Liczba wykorzystanych zdarzeń i pokrycie danych: **[UZUPEŁNIĆ 28.10]**.

## Dopasowanie parametrów

### Parametry i identyfikowalność

Parametry opisują m.in. tempo narastania opóźnienia w różnych porach dnia, rozrzut zakłóceń i zachowanie na pętli. Część wielkości można dopasować na podstawie danych jednej linii; rozdzielenie wszystkich źródeł zmienności wymaga dodatkowych informacji i założeń.

**Parametry ponownie optymalizowane, wartości pozostawione bez zmian oraz status sprzężenia od odstępu między autobusami:** **[UZUPEŁNIĆ 28.10]**.

### Procedura optymalizacji

**Parametry → symulacja → statystyki wyniku → porównanie z danymi → kolejna próba parametrów.**

Porównujemy statystyki zachowania ruchu: kwantyle przyrostów opóźnienia, pochłanianie opóźnienia na pętlach, udział punktualnych startów i zależność między kolejnymi kursami. Zestaw cech, ich skale i wagi ustalamy przed optymalizacją.

Ideę dopasowania opisuje:

$$
\theta^*=\arg\min_{\theta}D\!\left(S_{\mathrm{obs}},\widehat S_{\mathrm{sim}}(\theta)\right),
$$

gdzie $\theta$ to parametry modelu, $S$ - wektor porównywanych statystyk, a $D$ - miara rozbieżności między obserwacjami a symulacją.

Optuna sprawdza kolejne zestawy parametrów. Ustalone seedy generatora losowego i protokół replikacji ograniczają wpływ przypadkowych losowań na porównanie kandydatów. Celem jest odtworzenie statystycznych właściwości ruchu; pojedynczy losowy przebieg nie musi pokrywać się z każdą zaobserwowaną pozycją autobusu.

**Skład funkcji celu, budżet optymalizacji, liczba replikacji i wynik dopasowania:** **[UZUPEŁNIĆ 28.10]**.

### Walidacja

Parametry wybieramy na dniach kalibracyjnych. Zamrożony model oceniamy następnie na osobnych dniach, bez ponownego dopasowania. Wyniki kalibracji i walidacji raportujemy oddzielnie, wraz z liczebnościami, brakami i rozbieżnościami.

**Porównanie obserwacji i symulacji - wykres:** **[UZUPEŁNIĆ 28.10: wykres dla nowego modelu, oznaczenie zbioru kalibracyjnego lub walidacyjnego, daty, jednostki i liczebności]**.

**Interpretacja wyniku:** **[UZUPEŁNIĆ 28.10: najważniejsza zgodność i rozbieżność modelu względem obserwacji]**.

## Wizualizacja całego miasta

Scena **`BusReplayCity`** odtwarza zarejestrowany ruch rzeczywisty w kontekście przestrzennym Krakowa.

Wizualizacja obejmuje:

- teren z numerycznego modelu terenu oraz ortofotomapę;
- warstwy OpenStreetMap, w tym ulice, wodę i zieleń;
- budynki LoD1 i modele autobusów;
- sterowanie czasem, prędkością odtwarzania i wyborem pojazdu;
- oznaczenia opóźnienia oraz regulację widocznego rozmiaru autobusów;
- poziomy szczegółowości i ograniczenie wyświetlania dalekiej zabudowy.

**Zakres zestawu prezentowanego 30.10:** **[POTWIERDZIĆ: dzień, okno nagrania i liczba trajektorii; zaktualizować powyższe dane, jeśli paczka zostanie zmieniona]**.

Widok całego miasta przedstawia obserwacje GPS. Zakres symulacji porównywanej z rzeczywistością obejmuje obecnie linię 179.

## Porównanie obserwacji i symulacji na 179

Scena **`BusReplayComparison179`** przedstawia obie warstwy na wspólnym zegarze:

- **koło - GPS:** odtworzenie obserwowanego ruchu;
- **romb - DES:** odtworzenie wyniku symulacji;
- **kolor - opóźnienie:** zgodnie z legendą.

Warstwy można niezależnie ukrywać. Panel pojazdu przedstawia m.in. kurs, opóźnienie, źródło i identyfikator przebiegu. Identyfikatory pojazdów GPS i bloków DES nie stanowią mapowania jeden do jednego.

### Powstawanie symulowanego ruchu

1. Z GTFS odczytujemy przystanki, czasy rozkładowe i łańcuchy kursów 179.
2. Model w Pythonie/SimPy wyznacza zdarzenia przyjazdu i odjazdu z opóźnieniami, korzystając z dopasowanych parametrów, ustalonego seeda oraz warunków początkowych i brzegowych. Wynik kursu wpływa na następny kurs tego samego bloku.
3. Eksporter wyznacza pozycje pomiędzy zdarzeniami na geometrii trasy i zapisuje dane do odtwarzania. Unity wizualizuje zapisany wynik.

**Model wykorzystany w porównaniu:** **[UZUPEŁNIĆ PO KALIBRACJI I EKSPORCIE: konfiguracja z nowymi parametrami, run_id, seed, dzień, wspólne okno GPS/DES i warunek brzegowy]**.

### Warunek początkowy i warunek brzegowy

**Warunek początkowy** określa stan, od którego rozpoczynamy symulację, np. opóźnienie pierwszego kursu w łańcuchu. Nie musi ono wynosić zero.

**Warunek brzegowy** opisuje wpływ części systemu, której nie symulujemy. W naszym modelu jest to sposób ustalenia opóźnienia startowego kursu, którego poprzedni kurs tego samego pojazdu znajduje się poza wybranym zakresem symulacji.
Przykład: hipotetycznie autobus przed kursem 179 realizował kurs innej linii. Jeśli symulujemy tylko 179, nie wyznaczyliśmy opóźnienia tamtego kursu. Musimy zatem dostarczyć stan wejściowy. Gdy oba kursy należą do symulacji, opóźnienie przechodzi między nimi bezpośrednio przez regułę pętli.

W implementacji dostępne są dwa sposoby ustalenia stanu na granicy:

- Z obserwowanego opóźnienia na końcu poprzedniego kursu, po zastosowaniu reguły pętli uwzględniającej zapas i minimalny postój.
- Z modelowego losowania resztkowego opóźnienia startu $\delta$, gdy nie korzystamy z obserwacji poprzednika lub ich brakuje.

Wybrany sposób i źródło danych zapisujemy w konfiguracji przebiegu. Nie wolno opisywać wyniku jako niezależnej prognozy, jeśli na wejściu wykorzystano obserwacje, które nie byłyby dostępne w chwili prognozowania. Dla danego zakresu może nie być kursów wymagających takiego warunku brzegowego.

**Warunek zastosowany w nowym przebiegu i liczba kursów na granicy:** **[UZUPEŁNIĆ PO KALIBRACJI I EKSPORCIE]**.

### Zgodności i rozbieżności

**Przykład zgodności z obserwacjami:** **[UZUPEŁNIĆ PO NOWYM EKSPORCIE]**.

**Przykład rozbieżności i jego interpretacja:** **[UZUPEŁNIĆ PO NOWYM EKSPORCIE]**.

Porównanie wizualne uzupełnia ocenę statystyczną. Różnica pojedynczej pozycji losowego przebiegu nie jest samodzielną miarą jakości modelu.

Otoczenie linii zawiera także modele przystanków: słupki oraz warianty z wiatą. Wyposażenie sześciu modelowanych przystanków jest umowne.

## Wyniki i dalsze prace

**Najważniejszy wynik walidacji nowego modelu:** **[UZUPEŁNIĆ PO KALIBRACJI]**.

**Najważniejsze ograniczenie:** **[UZUPEŁNIĆ PO KALIBRACJI]**.

### Dalsze prace

Plan dalszych badań obejmuje kontrolowane eksperymenty dotyczące propagacji opóźnień oraz rozszerzanie zakresu modelu:

- **Scenariusze operacyjne:** zmiana zapasu na pętli, lokalne zakłócenia i zmiana częstotliwości.
- **Scenariusze warunkowe:** przytrzymywanie autobusów oraz priorytet na odcinkach. Plan obejmuje analizę wrażliwości na przyjęte założenia; uzyskane efekty będą wynikami modelowymi, a nie empirycznym pomiarem skuteczności tych interwencji.
- **Zachowanie zbiorowe:** zależność zasięgu zaburzeń od zapasu i siły zakłócenia, wielkość kaskad oraz zbijanie się autobusów przy różnych wartościach sprzężenia od odstępu.
- **Rozszerzenie sieci:** dalsza kalibracja i walidacja kolejnych linii, docelowo pełnej sieci, oraz rozszerzenie porównania DES/GPS w Unity z 179 na korytarz i większy obszar.
