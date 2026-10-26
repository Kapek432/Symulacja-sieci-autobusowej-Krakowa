# Analiza sieci autobusowej i propagacji opóźnień

**Spotkanie: 30.10.2026. Czas pokazu: 10 minut; pytania po prezentacji.** Markdown jest głównym materiałem prezentacyjnym. Po części o modelu i dopasowaniu przechodzimy do Unity: najpierw całe miasto z rzeczywistym ruchem, potem porównanie GPS/DES na 179.

> Wersja robocza uzgodnionego układu. Pola **[UZUPEŁNIĆ 28.10]** wymagają rzeczywistych wyników nowej kalibracji. Nie odczytywać ich jako gotowych rezultatów. Zadanie kalibracji: [#66](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/66); plan spotkania pozostaje w tym dokumencie i rozmowie.

## 1. Cel i model - 0:00-1:00

Chcemy zbadać, jak opóźnienia autobusów narastają podczas przejazdu i przechodzą na kolejne kursy tego samego pojazdu. Interesuje nas również, kiedy zapas czasu na pętli wystarcza do ograniczenia tego przenoszenia. Model dopasowujemy do obserwacji rzeczywistego ruchu.

Dwa mechanizmy:

**Przejazd do kolejnego przystanku:**

$$
\Delta_{i,s+1}=\Delta_{i,s}+\max\!\left(q_{i,s},\ \tau_{\min}-t_s\right).
$$

$\Delta$ oznacza opóźnienie, $t_s$ - rozkładowy czas odcinka, a $q$ - modelowany przyrost: dryf zależny od pory dnia, efekt dnia, zakłócenie wspólne i szum indywidualny, ewentualnie sprzężenie od odstępu między autobusami. Ograniczenie zapewnia co najmniej $\tau_{\min}$ czasu przejazdu w wariancie chronologicznym; obecnie jest to techniczne 1 s, a nie empiryczny czas jazdy odcinka.

**Co oznacza techniczne minimum 1 s?** Ograniczamy czas między odjazdem z jednego przystanku a przyjazdem na następny. Bez ograniczenia modelowany czas wynosiłby $t_s+q_{i,s}$. Wariant chronologiczny stosuje:

$$
T_{i,s}=\max\!\left(t_s+q_{i,s},\ \tau_{\min}\right).
$$

Przykład: rozkładowy przejazd trwa 60 s, a model proponuje zmniejszenie opóźnienia o 80 s. Dałoby to czas przejazdu $60-80=-20$ s, czyli przyjazd przed odjazdem. Dla $\tau_{\min}=1$ s przyrost zostaje ograniczony do $-59$ s, a przejazd trwa 1 s. To zabezpieczenie kolejności zdarzeń, nie założenie, że autobus zwykle pokonuje odcinek w sekundę. Minimum dotyczy czasu przejazdu, nie wartości opóźnienia.

„Empiryczny czas jazdy” oznaczałby czas oszacowany z obserwacji rzeczywistych przejazdów. Obecne 1 s jest wartością techniczną; częste osiąganie tego minimum może oznaczać nierealistycznie szybkie przejazdy i wymaga kontroli przy ocenie modelu.

*Objaśnienie ustne: „Nie pozwalamy autobusowi przyjechać przed odjazdem. Jedna sekunda jest zabezpieczeniem, a nie czasem przejazdu wyznaczonym z danych.”*

**Implementacja przejazdu i minimum czasu:** [`chronological_increment`](../../../src/krakbus/sim/model.py#L10) ogranicza przyrost przez `max(step, min_travel_s - travel_s)`, co w przykładzie daje `max(-80, 1 - 60) = -59`. [`base_increments`](../../../src/krakbus/sim/model.py#L31) składa dryf, efekt dnia, wspólne zakłócenie i szum. [`run_simpy`](../../../src/krakbus/sim/engine.py#L19) dodaje ewentualny składnik gamma i stosuje ograniczenie przed aktualizacją opóźnienia.

**Odjazd kolejnego kursu tego samego pojazdu:**

$$
\Delta^{\mathrm{odj}}_{i^+}=\max\!\left(\Delta_{i,\mathrm{koniec}}+\ell_{\min}-L_i,\ \delta_{i^+}\right).
$$

$L_i$ to rozkładowy postój na pętli, $\ell_{\min}$ - minimalny postój, a $\delta$ - resztkowe opóźnienie startu. Zapas może pochłonąć opóźnienie; gdy jest niewystarczający, część przechodzi na następny kurs, również w przeciwnym kierunku.

**Implementacja pętli i losowań:** [`loop_departure`](../../../src/krakbus/sim/model.py#L68) realizuje bezpośrednio powyższe maksimum. [`draw_noise`](../../../src/krakbus/sim/noise.py#L55) przygotowuje losowania efektu dnia, wspólnego zakłócenia, szumu indywidualnego i resztkowego opóźnienia startu. [`chain_order`](../../../src/krakbus/sim/network.py#L155) ustala kolejność kursów w blokach.

*Do powiedzenia krótko: „Model pamięta opóźnienie z poprzedniego przystanku i poprzedniego kursu - kolejne odjazdy nie są niezależnymi losowaniami.”*

## 2. Dane rzeczywiste - 1:00-2:00

Łączymy dwa źródła:

- **GTFS:** rozkład, przystanki, przebieg tras i planowe łańcuchy kursów.
- **Zapis GTFS-RT/GPS:** pozycje i informacje o rzeczywistym ruchu zbierane przez logger.

Dopasowujemy obserwacje do właściwej wersji rozkładu i dnia obsługi, a następnie wyznaczamy zdarzenia przyjazdu/odjazdu i opóźnienia. Braki lub niejednoznaczne dopasowania są częścią kontroli jakości.

**Stan danych do przedstawienia:**

- Początek zbierania: **[UZUPEŁNIĆ 28.10: faktyczna data, nie data pierwszego pliku wybranego do fitu]**.
- Ostatni kompletny dzień i luki: **[UZUPEŁNIĆ 28.10]**.
- Dni użyte do kalibracji 179: **[UZUPEŁNIĆ 28.10]**.
- Osobne dni walidacyjne i liczba wykorzystanych zdarzeń: **[UZUPEŁNIĆ 28.10]**.

*Do powiedzenia: „Zbieramy dane dla sieci, ale ponowne dostrojenie prezentowanego modelu wykonujemy teraz tylko dla 179. Zakres danych nie jest tym samym co zakres skalibrowanej symulacji.”*

### Odnośniki do kodu danych

- [`logger_autobusy.main`](../../../sandbox/gtfs-experiments/logger_autobusy.py#L237) - pętla zbierania danych; [`parse_vehicle_positions`](../../../sandbox/gtfs-experiments/logger_autobusy.py#L94) - odczyt pozycji.
- [`load_schedule`](../../../src/krakbus/ingest/gtfs_versions.py#L189) - łączenie wersji GTFS; [`assign_service_date`](../../../src/krakbus/ingest/gtfs_versions.py#L259) - przypisanie dnia obsługi.
- [`build_events`](../../../src/krakbus/observed/events.py#L220) - wyznaczanie zdarzeń; [`build_chains`](../../../src/krakbus/observed/chains.py#L67) - łączenie obserwowanych kursów w łańcuchy.

## 3. Jak dopasowujemy parametry - 2:00-4:00

### Co dobieramy

Parametry opisują m.in. tempo narastania opóźnienia w różnych porach dnia, rozrzut zakłóceń i zachowanie na pętli. Dla eksperymentu 179 ustalamy, które parametry można dopasować z tych danych, a które pozostają ustalone. Na jednej linii trudno osobno zidentyfikować wszystkie źródła zmienności.

**Faktycznie optymalizowane parametry, pozostawione wartości i status gamma:** **[UZUPEŁNIĆ 28.10]**.

### Pętla dopasowania

**Parametry → symulacja → statystyki wyniku → porównanie z danymi → kolejna próba parametrów.**

Nie oczekujemy, że losowy model odtworzy każdą pozycję GPS. Porównujemy cechy ruchu: kwantyle przyrostów opóźnienia, pochłanianie opóźnienia na pętlach, udział punktualnych startów i zależność między kolejnymi kursami. Dokładny zestaw cech, ich skale i wagi ustalamy przed optymalizacją.

Schematycznie:

$$
\theta^*=\arg\min_{\theta}D\!\left(S_{\mathrm{obs}},\widehat S_{\mathrm{sim}}(\theta)\right).
$$

$\theta$ to parametry, $S$ - zestaw statystyk, a $D$ - miara rozbieżności. Optuna sprawdza kolejne zestawy parametrów; kandydatów oceniamy przy ustalonych seedach i protokole replikacji, aby ograniczyć wpływ przypadkowego losowania na porównanie. To schemat idei funkcji celu; jej konkretny skład, budżet i liczba replikacji muszą odpowiadać wykonanemu eksperymentowi.

**Budżet optymalizacji, replikacje i krótki wynik:** **[UZUPEŁNIĆ 28.10]**.

### Osobne sprawdzenie

Parametry wybieramy na dniach kalibracyjnych. Potem oceniamy zamrożony model na odłożonych dniach, bez ponownego dopasowania. Pokazujemy osobno wynik kalibracji i walidacji, również rozbieżności oraz pokrycie danych.

**Miejsce na jeden wykres obserwacje-symulacja:** **[UZUPEŁNIĆ 28.10: obraz, dzień/zbiór calib lub valid, jednostki, liczebności i 1-2 zdania interpretacji]**. Wykres ma dotyczyć nowej konfiguracji, a nie historycznego modelu. Jego rodzaj dobierzemy w rozmowie.

### Odnośniki do kodu kalibracji

- [`build_snapshot`](../../../src/krakbus/calib/prepare.py#L83) - przygotowanie wersjonowanej migawki wejść z podziałem dni.
- [`summarize_canonical`](../../../src/krakbus/calib/summary.py#L252) - statystyki porównywane między obserwacjami i symulacją.
- [`freeze_objective`](../../../src/krakbus/calib/objective.py#L84) - wybór aktywnych cech, skal i wag; [`FrozenObjective.distance`](../../../src/krakbus/calib/objective.py#L23) - ważona suma bezwzględnych różnic statystyk podzielonych przez skale.
- [`fit_study`](../../../src/krakbus/calib/fit.py#L250) - pętla Optuny: propozycja parametrów, ocena symulacji i zapis wyniku próby; [`RouteSpace`](../../../src/krakbus/calib/fit.py#L114) - lokalna przestrzeń parametrów linii.
- [`CalibrationContext.evaluate`](../../../src/krakbus/calib/context.py#L125) - symulacje dla dni i seedów oraz agregacja statystyk; ta ścieżka używa silnika fast przy gamma=0. Referencyjny DES pokazu jest uruchamiany w SimPy.
- [`validate_run`](../../../src/krakbus/calib/validation.py#L165) - ocena zamrożonego fitu na osobnych danych walidacyjnych.

To odnośniki do istniejącego pipeline'u. Zgodność celu, cache i konfiguracji z nowym eksperymentem chronological-v1 wymaga sprawdzenia w #66; sam odnośnik nie oznacza, że ponowna kalibracja została wykonana.

## 4. Unity: całe miasto na podstawie danych - 4:00-6:00

**Otwórz `BusReplayCity`.** Scenę warto uruchomić przed prezentacją i poczekać na gotowość mapy oraz sieci.

1. Zacznij od całego miasta i uruchom ruch. Pokaż zegar, zmianę prędkości i suwak czasu.
2. Przybliż centrum. Zademonstruj rozmiar autobusów ×1/×2/×4 i wybierz jeden pojazd, pokazując jego informacje.
3. Przy okazji pokaż teren NMT, przełączenie ortofotomapy/OSM, budynki LoD1 oraz modele autobusów. Wyjaśnij, że szczegół zależy od odległości kamery, aby ograniczyć koszt szerokiego widoku.

*Do powiedzenia: „Tutaj odtwarzamy zarejestrowany ruch rzeczywisty. To pokaz skali danych i warstwy wizualnej; nie jest to symulacja DES całego Krakowa.”*

**Dzień i okno nagrania oraz liczba trajektorii do podania:** **[POTWIERDZIĆ PRZED SPOTKANIEM]**. Sprawdzona paczka z 24.10 zawierała zapis 14.10.2026 07:30-07:59:59, 537 trajektorii, 397 kafelków mapy i 91257 budynków. Liczba trajektorii nie oznacza, że wszystkie autobusy są widoczne równocześnie. Jeśli zmienimy paczkę, aktualizujemy te liczby.

### Odnośniki do kodu miasta i widoku

- [`ReplayApp.Start`](../../../unity/Assets/Scripts/Runtime/ReplayApp.cs#L68) - inicjalizacja danych, warstw i wspólnego zegara.
- [`CityView.Tick`](../../../unity/Assets/Scripts/Runtime/CityView.cs#L98) - dobór kafelków i szczegółowości miasta; [`BuildingsView.ApplyCamera`](../../../unity/Assets/Scripts/Runtime/BuildingsView.cs#L102) - widoczność kafelków budynków i ich cieni.
- [`ReplayControls.Init`](../../../unity/Assets/Scripts/Runtime/ReplayControls.cs#L54) - kontrolki odtwarzania; [`SetBusDisplayScale`](../../../unity/Assets/Scripts/Runtime/ReplayApp.cs#L271) - wspólne skalowanie autobusów.
- [`BusView.Apply`](../../../unity/Assets/Scripts/Runtime/BusView.cs#L39) - pozycja, obrót, widoczność i kolor autobusu; [`DelayColors.For`](../../../unity/Assets/Scripts/Core/DelayColors.cs#L24) - progi kolorów opóźnień.

## 5. Unity: obserwacje i symulacja 179 - 6:00-9:00

**Otwórz `BusReplayComparison179`, pozostaw wariant bazowy.** Użyj dnia i okna wspólnego dla GPS oraz nowego eksportu DES; dokładną godzinę i kadr dobierzemy po kalibracji. W tym pokazie pomijamy przełączanie scenariuszy zakłóceń.

### Skąd bierze się symulacja

1. Z właściwego GTFS odczytujemy przystanki, czasy rozkładowe i łańcuchy kursów 179.
2. W Pythonie/SimPy uruchamiamy model z nowo dopasowanymi parametrami, ustalonym seedem oraz opisanym warunkiem początkowym/brzegowym. Powstają zdarzenia przyjazdów i odjazdów z opóźnieniami; wynik jednego kursu wpływa na następny w jego bloku.
3. Eksporter wyznacza pozycję pomiędzy zdarzeniami na geometrii trasy i zapisuje replay. Unity odtwarza eksport, nie dopasowuje parametrów ani nie oblicza DES.

**Implementacja tworzenia i odtwarzania DES:** [`simulate`](../../../src/krakbus/sim/run.py#L114) wybiera silnik i przygotowuje przebieg, a [`to_events`](../../../src/krakbus/sim/run.py#L76) zapisuje czasy jako rozkład + opóźnienie. [`build_positions`](../../../src/krakbus/viz/des_replay.py#L17) przekształca zdarzenia na pozycje na trasie i kontroluje spójność eksportu. Po stronie Unity [`VehicleTrack.Sample`](../../../unity/Assets/Scripts/Core/VehicleTrack.cs#L38) odczytuje/interpoluje trajektorię na zegarze replayu, a [`BusFleet.Tick`](../../../unity/Assets/Scripts/Runtime/BusFleet.cs#L61) aktualizuje widoki floty.

**Konfiguracja, run_id, seed, data oraz warunek brzegowy nowego przebiegu:** **[UZUPEŁNIĆ PO KALIBRACJI I EKSPORCIE]**. Nie przedstawiać starego eksportu jako wyniku strojenia z 28.10. Aktualizację eksportu uzgodnimy osobno; issue #66 dotyczy kalibracji i jej oceny.

### Warunek początkowy i warunek brzegowy

**Warunek początkowy** określa stan, od którego rozpoczynamy symulację, np. opóźnienie pierwszego kursu w łańcuchu. Nie musi ono wynosić zero.

**Warunek brzegowy** opisuje wpływ części systemu, której nie symulujemy. W naszym modelu jest to sposób ustalenia opóźnienia startowego kursu, którego poprzedni kurs tego samego pojazdu znajduje się poza wybranym zakresem symulacji. Chodzi o granicę zakresu modelu, a nie krawędź mapy w Unity.

Przykład: hipotetycznie autobus przed kursem 179 realizował kurs innej linii. Jeśli symulujemy tylko 179, nie wyznaczyliśmy opóźnienia tamtego kursu. Musimy zatem dostarczyć stan wejściowy. Gdy oba kursy należą do symulacji, opóźnienie przechodzi między nimi bezpośrednio przez regułę pętli.

W implementacji dostępne są dwa sposoby ustalenia stanu na granicy:

- Z obserwowanego opóźnienia na końcu poprzedniego kursu, po zastosowaniu reguły pętli uwzględniającej zapas i minimalny postój.
- Z modelowego losowania resztkowego opóźnienia startu $\delta$, gdy nie korzystamy z obserwacji poprzednika lub ich brakuje.

Wybrany sposób i źródło danych zapisujemy w konfiguracji przebiegu. Nie wolno opisywać wyniku jako niezależnej prognozy, jeśli na wejściu wykorzystano obserwacje, które nie byłyby dostępne w chwili prognozowania. Dla danego zakresu może nie być kursów wymagających takiego warunku brzegowego.

**Implementacja warunku brzegowego:** [`boundary_starts`](../../../src/krakbus/sim/boundary.py#L26) wykrywa kursy z poprzednikiem spoza wybranego zakresu i wyznacza ich opóźnienie wejściowe z obserwacji poprzednika oraz reguły pętli albo z `noise.delta`. W [procesie `vehicle` silnika SimPy](../../../src/krakbus/sim/engine.py#L58) kurs bez symulowanego poprzednika dostaje `starts.get(p, noise.delta[p])`; dla poprzednika obecnego w symulacji działa `loop_departure`. Różnica dotyczy źródła stanu wejściowego, a nie sposobu rysowania mapy.

**Warunek zastosowany w nowym przebiegu i liczba kursów na granicy:** **[UZUPEŁNIĆ PO KALIBRACJI I EKSPORCIE]**.

*Objaśnienie ustne: „Jeśli zaczynamy śledzić autobus dopiero od 179, musimy określić, z jakim opóźnieniem przyjechał z wcześniejszego kursu poza naszym modelem.”*

### Co pokazać

1. Uruchom obie warstwy na jednym zegarze: **koło = GPS, romb = DES**; kolor oznacza opóźnienie zgodnie z legendą.
2. Zatrzymaj czas, wyłącz i włącz każdą warstwę. Wybierz po jednym autobusie GPS i DES, wskaż źródło oraz run_id w panelu. Numery GPS i identyfikatory bloków DES nie są mapowaniem jeden do jednego.
3. Pokaż jeden przygotowany przykład zgodności i jedną widoczną rozbieżność. Odnieś je do wyniku oceny z części 3. Różnica pojedynczej pozycji losowego przebiegu nie jest samodzielnym testem jakości modelu.
4. Zbliż się do przystanku i pokaż model słupka/wiaty oraz autobus w otoczeniu budynków. Wyposażenie sześciu modelowanych przystanków jest umowne; nie deklarujemy wiernej rekonstrukcji wszystkich przystanków.

**Wybrane przykłady, godziny i objaśnienie:** **[UZUPEŁNIĆ PO NOWYM EKSPORCIE; nie wyszukiwać seeda wyłącznie dla efektownego dopasowania]**.

### Odnośniki do kodu porównania i modeli

- [`SetSourceVisible`](../../../unity/Assets/Scripts/Runtime/ReplayApp.cs#L280) - niezależna widoczność GPS i DES; [`ReadLayer`](../../../unity/Assets/Scripts/Runtime/ReplayApp.cs#L173) - odczyt warstwy i jej metadanych.
- [`SourceMarker.Init`](../../../unity/Assets/Scripts/Runtime/SourceMarker.cs#L14) - rozróżnienie źródła przez koło/romb.
- [`BusAppearance.Refresh`](../../../unity/Assets/Scripts/Runtime/BusAppearance.cs#L27) - wygląd modelu autobusu i oznaczenia opóźnienia.
- [`StopFurniture.Init`](../../../unity/Assets/Scripts/Runtime/StopFurniture.cs#L26) - umowne warianty słupków i wiat z nazwami i wysokością na terenie.

## 6. Podsumowanie - 9:00-10:00

„Mamy pipeline od danych rzeczywistych przez model i dopasowanie parametrów do porównania w Unity. Całe miasto pokazuje skalę obserwacji, a 179 pozwala przyjrzeć się modelowi. Najważniejszy wynik nowego dopasowania to **[UZUPEŁNIĆ: jedna liczba lub obserwacja z valid]**, a istotna rozbieżność/ograniczenie to **[UZUPEŁNIĆ]**. Dalszy plan obejmuje ocenę scenariuszy operacyjnych na zaktualizowanym modelu, scenariusze warunkowe przytrzymywania i priorytetu, analizę kaskad i zbijania autobusów oraz rozszerzanie kalibracji i porównania Unity na kolejne linie.”

Zakończ pokaz i przejdź do pytań. Nie deklaruj ukończenia kalibracji całej sieci ani dobrej walidacji, jeżeli wyniki jej nie potwierdzą.

---

## Notatki organizacyjne - poza głównym pokazem

- Po kalibracji 28.10 wpisać faktyczne daty, konfigurację, wyniki i ograniczenia. Nowy eksport, wykres oraz panel Unity muszą wskazywać ten sam model.
- Zachować przygotowane materiały historyczne poza głównym przebiegiem prezentacji; obecny wykres zakłócenia nie zastępuje porównania obserwacji z nowym dopasowaniem.

Dokumentacja pomocnicza: [kalibracja](../../model/KALIBRACJA.md), [wariant chronologiczny](../../model/DES_179_CHRONOLOGY.md), [porównanie GPS/DES](../../unity/UNITY_COMPARISON.md), [mapa całego miasta](../../unity/UNITY_CITY.md), [modele autobusów i przystanków](../../unity/UNITY_MODELS.md), [odbiór i ograniczenia wydajności](../../unity/UNITY_DEMO_ACCEPTANCE.md).
