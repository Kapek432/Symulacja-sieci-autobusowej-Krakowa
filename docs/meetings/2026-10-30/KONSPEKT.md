# Analiza sieci autobusowej i propagacji opóźnień

**Spotkanie: 30.10.2026. Czas pokazu: 10 minut; pytania po prezentacji.** Markdown jest głównym materiałem prezentacyjnym. Po części o modelu i dopasowaniu przechodzimy do Unity: najpierw całe miasto z rzeczywistym ruchem, potem porównanie GPS/DES na 179.

> Stan na 28.10 po kalibracji, diagnozie i kontroli Unity. [#66](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/66) obejmuje dopasowanie i ocenę; przygotowanie nowego pokazu i materiałów wykonano na osobne polecenie. Nowy fit jest kandydatem z niepełnym score valid i mieszanym wynikiem, a nie potwierdzoną ogólną poprawą modelu.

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

- Początek zapisu loggera: **4.10.2026, 23:27 CEST**; pierwszy pełny dzień roboczy 5.10. Surowe dane są dostępne do 27.10, 21:54:58 CET.
- Ostatni kompletny dzień: **26.10**. 23.10 wykluczony przez lukę 327,9 min; 25.10 jako specjalny ze zmianą czasu; 27.10 niekompletny. Kontrola 25.10 wykryła przyszłe znaczniki części nocnych raportów całej sieci; nie znaleziono tej anomalii w odczytanych danych 179 i partycjach 26-27.10.
- **Calib, 11 dni:** 05/07/09/12/13/15/16/19/20/21/22.10.2026; 57 165 dobrych przyjazdów, 54 745 odcinków i 1679 par pętli.
- **Valid, 4 dni:** 06/08/14/26.10; 20 968 dobrych przyjazdów, 20 113 odcinków i 619 par. Pierwsze trzy dni są historyczne, nowy jest tylko 26.10. Liczby dotyczą całych dni, nie 30-minutowej animacji.

*Do powiedzenia: „Zbieramy dane dla sieci, ale ponowne dostrojenie prezentowanego modelu wykonujemy teraz tylko dla 179. Zakres danych nie jest tym samym co zakres skalibrowanej symulacji.”*

### Odnośniki do kodu danych

- [`logger_autobusy.main`](../../../sandbox/gtfs-experiments/logger_autobusy.py#L237) - pętla zbierania danych; [`parse_vehicle_positions`](../../../sandbox/gtfs-experiments/logger_autobusy.py#L94) - odczyt pozycji.
- [`load_schedule`](../../../src/krakbus/ingest/gtfs_versions.py#L189) - łączenie wersji GTFS; [`assign_service_date`](../../../src/krakbus/ingest/gtfs_versions.py#L259) - przypisanie dnia obsługi.
- [`build_events`](../../../src/krakbus/observed/events.py#L220) - wyznaczanie zdarzeń; [`build_chains`](../../../src/krakbus/observed/chains.py#L67) - łączenie obserwowanych kursów w łańcuchy.

## 3. Jak dopasowujemy parametry - 2:00-4:00

### Co dobieramy

Parametry opisują m.in. tempo narastania opóźnienia w różnych porach dnia, rozrzut zakłóceń i zachowanie na pętli. Dla eksperymentu 179 ustalamy, które parametry można dopasować z tych danych, a które pozostają ustalone. Na jednej linii trudno osobno zidentyfikować wszystkie źródła zmienności.

**Optymalizowano 8 parametrów:** trzy dryfy, eta.scale/df i trzy parametry pętli. Globalne u i efekt dnia pozostawiono z M3, gamma=0; jedna linia nie daje celu korelacji między liniami ani jednoznacznego rozdzielenia wszystkich wariancji. Wybrany dryf: rano 2,16, popołudnie 9,29, poza szczytem 11,99 s/min; ostatnia wartość blisko granicy 12. Minimum postoju 119,41 s; pełne parametry i pochodzenie w [konfiguracji](../../../configs/experiments/179_20261027/fitted.yaml).

### Objaśnienia ośmiu parametrów - do pytań i własnego przygotowania

Poniższe rozwinięcie służy do zrozumienia modelu i odpowiedzi na pytania; nie trzeba omawiać wszystkich szczegółów podczas dziesięciominutowego pokazu. Wartości dla 179 pochodzą z sekcji `model.routes.'179'` konfiguracji; zastępują wartości domyślne `model.drift_s_per_min`, `model.eta` i `model.loop`.

Na odcinku najpierw obliczamy proponowany przyrost opóźnienia:

$$
q=a_p\frac{t_s}{60}+e_d+u+\eta.
$$

$t_s$ jest rozkładowym czasem jazdy odcinka w sekundach, a $a_p$ to dryf wybranej pory dnia w s/min. Pozostałe składniki są w sekundach. Dodatnie $q$ zwiększa opóźnienie, ujemne pozwala je odrobić. Następnie wariant chronologiczny stosuje $q_{\mathrm{chron}}=\max(q,1-t_s)$, aby czas jazdy $t_s+q_{\mathrm{chron}}$ wynosił co najmniej techniczne 1 s. Przykłady dryfu poniżej pokazują jego wkład przed dodaniem losowości i ograniczeniem.

#### 1. Dryf rano: 2,1637 s/min

`drift_s_per_min.szczyt_rano` działa od 07:00 włącznie do 09:00 wyłącznie, według rozkładowego odjazdu z przystanku. Na każdą minutę rozkładowej jazdy model dodaje około 2,16 s opóźnienia. Dla odcinka trwającego w rozkładzie 5 minut wkład dryfu wynosi $2{,}1637\cdot5\approx10{,}82$ s. To tempo narastania opóźnienia, nie opóźnienie całego kursu ani liczba sekund dodawana raz na przystanek niezależnie od długości odcinka.

#### 2. Dryf po południu: 9,2869 s/min

`drift_s_per_min.szczyt_pop` działa od 15:00 włącznie do 18:00 wyłącznie. Dla pięciominutowego odcinka dodaje około $9{,}2869\cdot5=46{,}43$ s. Wyższa wartość niż rano oznacza silniejszy systematyczny przyrost w dopasowanym modelu; nie jest bezpośrednim pomiarem korków ani dowodem ich konkretnej przyczyny.

#### 3. Dryf poza szczytem: 11,9857 s/min

`drift_s_per_min.poza` dotyczy wszystkich pozostałych godzin, również nocy. Dla pięciominutowego odcinka wkład wynosi około $11{,}9857\cdot5=59{,}93$ s. Wartość jest bliska górnej granicy przeszukiwania 12 s/min. To sygnał do diagnozy: funkcja celu mogłaby preferować jeszcze większy dryf albo parametr może kompensować niedoskonałości innych składników. Nie stwierdzamy na tej podstawie, że poza szczytem ruch rzeczywiście jest najtrudniejszy ani że parametr został jednoznacznie zidentyfikowany.

#### 4. Skala indywidualnego szumu: `eta.scale_s = 12,4340 s`

Dla pojedynczego przejazdu odcinka losujemy $\eta=\text{scale}\cdot T_{\nu}$, gdzie $T_{\nu}$ ma standardowy rozkład t-Studenta z $\nu=\text{df}$. Szum opisuje indywidualne, nieprzewidziane różnice przejazdu, np. wymianę pasażerów czy trafienie na światła; model nie rozpoznaje osobno ich fizycznych przyczyn. Dodatnie losowanie zwiększa opóźnienie, ujemne umożliwia jego odrobienie. Większa skala daje większy rozrzut. Skala 12,43 s nie jest maksimum ani odchyleniem standardowym. Przy dopasowanym df odchylenie przed ograniczeniem chronologicznym wynosi $\text{scale}\sqrt{\nu/(\nu-2)}\approx14{,}19$ s.

#### 5. Stopnie swobody szumu: `eta.df = 8,6109`

Parametr jest bezwymiarowy i określa kształt rozkładu t-Studenta. Mniejsze df oznacza cięższe ogony, czyli częstsze bardzo duże zakłócenia obu znaków; większe df zbliża rozkład do normalnego. `scale` ustala skalę wahań, a `df` wpływa na częstość skrajności, ale oba parametry wspólnie określają wariancję. Nie interpretujemy df jako liczby autobusów, obserwacji ani minut. Przycięcie czasu przejazdu ogranicza skutki skrajnych ujemnych losowań, więc wynikowy przyrost nie ma już dokładnie tego samego rozkładu co samo $\eta$.

#### 6. Minimalny postój na pętli: `loop.l_min_s = 119,4117 s`

Jest to minimalny czas postoju wymagany przez model przed kolejnym kursem tego samego pojazdu. Reguła przekazywania opóźnienia ma postać:

$$
\Delta_{\mathrm{start}}=\max\left(\Delta_{\mathrm{koniec}}+L_{\min}-L_{\mathrm{rozkład}},\delta\right).
$$

$\Delta_{\mathrm{koniec}}$ to opóźnienie na końcu poprzedniego kursu, a $L_{\mathrm{rozkład}}$ to przerwa między jego rozkładowym końcem a rozkładowym początkiem kolejnego kursu. Wszystkie wielkości są w sekundach. Jeśli autobus przyjeżdża 300 s spóźniony, a przerwa rozkładowa wynosi 600 s, ograniczenie gotowości daje $300+119{,}41-600=-180{,}59$ s. Rezerwa wystarcza na odrobienie opóźnienia, ale odjazd ogranicza jeszcze losowe $\delta$. Gdy przerwa wynosi tylko 180 s, dostajemy $300+119{,}41-180=239{,}41$ s: kolejny kurs musi rozpocząć się co najmniej tyle po rozkładzie. Dopasowane 119,41 s nie jest zmierzoną średnią przerwą ani formalnym wymogiem odpoczynku kierowcy. To inne ograniczenie niż techniczne minimum 1 s jazdy odcinka.

#### 7. Średnia resztkowego opóźnienia startu: `loop.delta_mean_s = 24,3172 s`

Dla każdego kursu losujemy $\delta\sim\mathcal N(24{,}3172;36{,}8259^2)$ w sekundach. Średnia około 24,32 s opisuje tendencję do niewielkiego opóźnienia rozpoczęcia kursu nawet wtedy, gdy rezerwa na pętli wystarcza na odrobienie wcześniejszego opóźnienia. Nie dodajemy tej średniej do opóźnienia odziedziczonego: reguła wybiera maksimum ograniczenia gotowości i wylosowanego $\delta$. Jeśli pierwsze wynosi 239 s, a losowanie daje 30 s, start następuje z opóźnieniem 239 s, a nie 269 s. Dla kursu bez symulowanego poprzednika silnik korzysta z dostępnego warunku brzegowego albo z $\delta$.

#### 8. Zmienność resztkowego opóźnienia startu: `loop.delta_sd_s = 36,8259 s`

Jest to odchylenie standardowe tego samego losowania $\delta$, a nie szum dodawany na każdym odcinku. Określa rozrzut między kursami wokół średniej 24,32 s. Rozkład normalny dopuszcza ujemne wartości, dlatego przy wystarczającej rezerwie model dopuszcza również start przed rozkładem. Nie oznacza to odjazdu przed przyjazdem pojazdu: ograniczenie gotowości nadal obowiązuje dla kursów połączonych regułą pętli. Po wybraniu maksimum rzeczywiste opóźnienie startu nie ma już prostego rozkładu normalnego, ponieważ zależy także od wcześniejszego kursu i długości przerwy.

### Parametry pozostawione z M3 - co oznaczają

**Wspólne zakłócenie odcinka $u$.** Autobusy przejeżdżające ten sam odcinek w tym samym oknie rozkładowego czasu dostają ten sam składnik. Wspólne są realizacje zakłócenia odcinka, nie jedna liczba dla całego miasta. `window_s = 900 s` oznacza okna 15-minutowe. `sigma_s = 26,9442 s` jest stacjonarnym odchyleniem standardowym tego składnika. `rho = 0,7329` to korelacja sąsiednich okien: zakłócenie częściowo utrzymuje się w czasie. Rekurencja to $u_k=\rho u_{k-1}+\sigma\sqrt{1-\rho^2}Z_k$, gdzie $Z_k\sim\mathcal N(0,1)$. Ustawienie `spatial: independent` oznacza niezależne szeregi różnych odcinków; nie modeluje rozchodzenia się korka między sąsiednimi odcinkami.

**Efekt dnia $e_d$.** Raz na symulowaną dobę losujemy $e_d\sim\mathcal N(0;1{,}5220^2)$ s i tę samą wartość dodajemy na każdym odcinku. Dodatnia oznacza systematycznie trudniejszy dzień, ujemna łatwiejszy. Wartość 1,52 s opisuje odchylenie składnika dodawanego na każdym odcinku, nie łączne opóźnienie całej doby; jego wpływ może kumulować się w kursie.

**Sprzężenie przez odstęp, `gamma = 0`.** W tym eksperymencie jest wyłączone. Przy dodatniej wartości w silniku SimPy do przyrostu dochodzi $\gamma(h_{\mathrm{rzecz}}-h_{\mathrm{rozkład}})$, czyli bezwymiarowe wzmocnienie błędu odstępu od poprzedniego autobusu tej samej linii i kierunku na danym przystanku. Większa od rozkładu luka zwiększa przyrost, mniejsza go zmniejsza. Zero nie wyłącza przekazywania opóźnień między kursami pojazdu ani wspólnych zakłóceń $u$.

**Dlaczego ich nie dopasowywaliśmy?** Model 179 dopasowano warunkowo, przy ustalonym tle z M3. Jedna linia nie pozwala wyznaczyć celu korelacji między liniami, a podobny rozrzut wyników może pochodzić z różnych kombinacji efektu dnia, $u$ i $\eta$. Nie oznacza to, że z jednej linii nie można oszacować żadnej cechy $u$; oznacza ograniczoną możliwość osobnego rozpoznania wszystkich źródeł wariancji. Zachowanie części parametrów ogranicza zakres optymalizacji, ale nie usuwa niepewności ani nie gwarantuje jednoznacznego rozwiązania.

**Implementacja parametrów:** [`base_increments`](../../../src/krakbus/sim/model.py#L31) składa dryf i składniki losowe; [`chronological_increment`](../../../src/krakbus/sim/model.py#L10) ogranicza czas jazdy; [`loop_departure`](../../../src/krakbus/sim/model.py#L68) przenosi opóźnienie przez pętlę. [`draw_noise`](../../../src/krakbus/sim/noise.py#L55) losuje efekt dnia, $\delta$, $\eta$ i pole $u$, a [`ar1`](../../../src/krakbus/sim/noise.py#L30) tworzy jego zależność czasową. [`run_simpy`](../../../src/krakbus/sim/engine.py#L19) realizuje sprzężenie gamma i starty kursów. Wartości lokalne i pochodzenie są w [konfiguracji kandydata](../../../configs/experiments/179_20261027/fitted.yaml).

### Pętla dopasowania

**Parametry → symulacja → statystyki wyniku → porównanie z danymi → kolejna próba parametrów.**

Nie oczekujemy, że losowy model odtworzy każdą pozycję GPS. Porównujemy cechy ruchu: kwantyle przyrostów opóźnienia, pochłanianie opóźnienia na pętlach, udział punktualnych startów i zależność między kolejnymi kursami. Dokładny zestaw cech, ich skale i wagi ustalamy przed optymalizacją.

Schematycznie:

$$
\theta^*=\arg\min_{\theta}D\!\left(S_{\mathrm{obs}},\widehat S_{\mathrm{sim}}(\theta)\right).
$$

$\theta$ to parametry, $S$ - zestaw statystyk, a $D$ - miara rozbieżności. Optuna sprawdza kolejne zestawy parametrów; kandydatów oceniamy przy ustalonych seedach i protokole replikacji, aby ograniczyć wpływ przypadkowego losowania na porównanie. To schemat idei funkcji celu; jej konkretny skład, budżet i liczba replikacji muszą odpowiadać wykonanemu eksperymentowi.

**Wykonano:** 2 restarty po 64 COMPLETE, seedy samplera 179/180, symulacji 101/202/303. Wybór trialu 55 restartu 179 wyłącznie na calib; d 2,5603 -> 2,0806, **18,7% poprawy celu treningowego**. Zamrożono 21 cech, po 1/3 łącznej wagi na odcinki, pętle i korelację kursów; skale z bootstrapu całych dni calib.

**Wniosek z diagnozy:** 90,5% poprawy na seedach fitu pochodzi z korelacji kursów i pochłaniania opóźnienia w najdłuższym przedziale postoju. Mediana całych opóźnień przyjazdu nie jest bezpośrednim składnikiem S. Dodatkowe 10 seedów na tych samych dniach calib potwierdza spadek średniej odległości 2,9062 -> 2,2528; to odporność na losowanie Monte Carlo, nie nowe dane. Nie zmieniano celu, wag ani wybranego modelu po valid.

### Osobne sprawdzenie

Parametry wybieramy na dniach kalibracyjnych. Potem oceniamy zamrożony model na odłożonych dniach, bez ponownego dopasowania. Pokazujemy osobno wynik kalibracji i walidacji, również rozbieżności oraz pokrycie danych.

![Nowy dzień valid 26.10: mediana i kwantyl 0,95 opóźnienia](../../figures/recalibration_179_valid_20261026.png)

**Powiedz:** „Na nowym dniu 26.10 mamy 5217 dobrych przyjazdów. Nowy fit lepiej odtwarza duże opóźnienia, ale gorzej medianę. Spadek celu treningowego nie oznacza poprawy wszystkich własności ruchu.” Mediana: obs 162 s, punkt odniesienia 199,3 s, fit 208,2 s; q95: odpowiednio 700,2 / 499,6 / 554,1 s. Kreski: SD Monte Carlo 10 replikacji, nie CI parametrów ani między dniami.

**Pełny score valid: niedostępny.** Dwie cechy pętli od 2400 s mają tylko jedną parę valid przy progu 10, wobec 16 w calib. Pozostawiono 21 zamrożonych cech i wynik null; 19 dostępnych cech daje 10 popraw i 9 pogorszeń. Nie przedstawiać częściowego wyniku jako pełnego score. Minimum 1 s: 0,682% odcinków valid dla fitu wobec 0,337% punktu odniesienia; zero naruszeń chronologii w sprawdzonych przebiegach.

### Odnośniki do kodu kalibracji

- [`build_snapshot`](../../../src/krakbus/calib/prepare.py#L83) - przygotowanie wersjonowanej migawki wejść z podziałem dni.
- [`summarize_canonical`](../../../src/krakbus/calib/summary.py#L252) - statystyki porównywane między obserwacjami i symulacją.
- [`freeze_objective`](../../../src/krakbus/calib/objective.py#L84) - wybór aktywnych cech, skal i wag; [`FrozenObjective.distance`](../../../src/krakbus/calib/objective.py#L23) - ważona suma bezwzględnych różnic statystyk podzielonych przez skale.
- [`fit_study`](../../../src/krakbus/calib/fit.py#L312) - pętla Optuny: propozycja parametrów, ocena symulacji i zapis wyniku próby; [`RouteSpace`](../../../src/krakbus/calib/fit.py#L114) - lokalna przestrzeń parametrów linii.
- [`CalibrationContext.evaluate`](../../../src/krakbus/calib/context.py#L125) - symulacje dla dni i seedów oraz agregacja statystyk; ta ścieżka używa silnika fast przy gamma=0. Referencyjny DES pokazu jest uruchamiany w SimPy.
- [`validate_run`](../../../src/krakbus/calib/validation.py#L165) - ocena zamrożonego fitu na osobnych danych walidacyjnych.

Zgodność minimum 1 s i kontraktu/cache sprawdzono w #66: wznowienie odrzuca zmienione minimum lub SHA wejść. [Raport eksperymentu](../../results/REKALIBRACJA_179_20261027.md), [protokół](../../../configs/experiments/179_20261027/protocol.yaml) i [kontrola gotowości pokazu](../../benchmarks/meeting_fit179_readiness_20261028.json) zawierają liczby oraz pochodzenie.

## 4. Unity: całe miasto na podstawie danych - 4:00-6:00

**Otwórz `BusReplayCity`.** Scenę warto uruchomić przed prezentacją i poczekać na gotowość mapy oraz sieci.

1. Zacznij od całego miasta i uruchom ruch. Pokaż zegar, zmianę prędkości i suwak czasu.
2. Przybliż centrum. Zademonstruj rozmiar autobusów ×1/×2/×4 i wybierz jeden pojazd, pokazując jego informacje.
3. Przy okazji pokaż teren NMT, przełączenie ortofotomapy/OSM, budynki LoD1 oraz modele autobusów. Wyjaśnij, że szczegół zależy od odległości kamery, aby ograniczyć koszt szerokiego widoku.

*Do powiedzenia: „Tutaj odtwarzamy zarejestrowany ruch rzeczywisty. To pokaz skali danych i warstwy wizualnej; nie jest to symulacja DES całego Krakowa.”*

**Sprawdzone ponownie 28.10:** 14.10.2026 07:30-07:59:59, 537 trajektorii GPS, 397 kafelków i 91 257 budynków; mapa gotowa, zegar i klatki postępowały. Liczba trajektorii nie oznacza równoczesnej widoczności wszystkich autobusów. Ten pokaz zachowuje dzień 14.10; nowy fit i dane 26.10 są w osobnej scenie 179.

### Odnośniki do kodu miasta i widoku

- [`ReplayApp.Start`](../../../unity/Assets/Scripts/Runtime/ReplayApp.cs#L68) - inicjalizacja danych, warstw i wspólnego zegara.
- [`CityView.Tick`](../../../unity/Assets/Scripts/Runtime/CityView.cs#L98) - dobór kafelków i szczegółowości miasta; [`BuildingsView.ApplyCamera`](../../../unity/Assets/Scripts/Runtime/BuildingsView.cs#L102) - widoczność kafelków budynków i ich cieni.
- [`ReplayControls.Init`](../../../unity/Assets/Scripts/Runtime/ReplayControls.cs#L54) - kontrolki odtwarzania; [`SetBusDisplayScale`](../../../unity/Assets/Scripts/Runtime/ReplayApp.cs#L271) - wspólne skalowanie autobusów.
- [`BusView.Apply`](../../../unity/Assets/Scripts/Runtime/BusView.cs#L39) - pozycja, obrót, widoczność i kolor autobusu; [`DelayColors.For`](../../../unity/Assets/Scripts/Core/DelayColors.cs#L24) - progi kolorów opóźnień.

## 5. Unity: obserwacje i symulacja 179 - 6:00-9:00

**Otwórz `BusReplayComparison179Calibrated`.** Wybór ma nazwę **„Kalibracja 27.10 - kandydat”**. Dzień 26.10, seed 0, wspólne okno 07:30-07:59:59. Okno i seed ustalono przed oglądaniem animacji. Scena historyczna `BusReplayComparison179` pozostaje bez zmian; do nowego wyniku używamy osobnej sceny. W głównym pokazie pomijamy scenariusze zakłóceń.

### Skąd bierze się symulacja

1. Z właściwego GTFS odczytujemy przystanki, czasy rozkładowe i łańcuchy kursów 179.
2. W Pythonie/SimPy uruchamiamy model z nowo dopasowanymi parametrami, ustalonym seedem oraz opisanym warunkiem początkowym/brzegowym. Powstają zdarzenia przyjazdów i odjazdów z opóźnieniami; wynik jednego kursu wpływa na następny w jego bloku.
3. Eksporter wyznacza pozycję pomiędzy zdarzeniami na geometrii trasy i zapisuje replay. Unity odtwarza eksport, nie dopasowuje parametrów ani nie oblicza DES.

**Implementacja tworzenia i odtwarzania DES:** [`simulate`](../../../src/krakbus/sim/run.py#L114) wybiera silnik i przygotowuje przebieg, a [`to_events`](../../../src/krakbus/sim/run.py#L76) zapisuje czasy jako rozkład + opóźnienie. [`build_positions`](../../../src/krakbus/viz/des_replay.py#L17) przekształca zdarzenia na pozycje na trasie i kontroluje spójność eksportu. Po stronie Unity [`VehicleTrack.Sample`](../../../unity/Assets/Scripts/Core/VehicleTrack.cs#L38) odczytuje/interpoluje trajektorię na zegarze replayu, a [`BusFleet.Tick`](../../../unity/Assets/Scripts/Runtime/BusFleet.cs#L61) aktualizuje widoki floty.

**Wykorzystany przebieg:** `2026-10-26_179_fit_20261027_simpy_s0`, [fitted.yaml](../../../configs/experiments/179_20261027/fitted.yaml), SimPy, seed 0, chronological-v1/minimum 1 s. GPS `obs_20261026_0730_179`; oba źródła mają GTFS `GTFS_KRK_A_20261023_101324.zip`, ten sam origin, dzień i zegar. Paczka: `des_179_fit_20261027/`, po 15 trajektorii GPS/DES; 2606 próbek GPS i 6467 DES, zero pominiętych wierszy w Unity. Pełny DES przyjął 246/246 kursów; do okna pokazu wycięto 22 kursy z próbkami brzegowymi, zachowując interpolację i tekstowe identyfikatory. Nowy pokaz nie zmienia rejestru M3.

### Warunek początkowy i warunek brzegowy

**Warunek początkowy** określa stan, od którego rozpoczynamy symulację, np. opóźnienie pierwszego kursu w łańcuchu. Nie musi ono wynosić zero.

**Warunek brzegowy** opisuje wpływ części systemu, której nie symulujemy. W naszym modelu jest to sposób ustalenia opóźnienia startowego kursu, którego poprzedni kurs tego samego pojazdu znajduje się poza wybranym zakresem symulacji. Chodzi o granicę zakresu modelu, a nie krawędź mapy w Unity.

Przykład: hipotetycznie autobus przed kursem 179 realizował kurs innej linii. Jeśli symulujemy tylko 179, nie wyznaczyliśmy opóźnienia tamtego kursu. Musimy zatem dostarczyć stan wejściowy. Gdy oba kursy należą do symulacji, opóźnienie przechodzi między nimi bezpośrednio przez regułę pętli.

W implementacji dostępne są dwa sposoby ustalenia stanu na granicy:

- Z obserwowanego opóźnienia na końcu poprzedniego kursu, po zastosowaniu reguły pętli uwzględniającej zapas i minimalny postój.
- Z modelowego losowania resztkowego opóźnienia startu $\delta$, gdy nie korzystamy z obserwacji poprzednika lub ich brakuje.

Wybrany sposób i źródło danych zapisujemy w konfiguracji przebiegu. Nie wolno opisywać wyniku jako niezależnej prognozy, jeśli na wejściu wykorzystano obserwacje, które nie byłyby dostępne w chwili prognozowania. Dla danego zakresu może nie być kursów wymagających takiego warunku brzegowego.

**Implementacja warunku brzegowego:** [`boundary_starts`](../../../src/krakbus/sim/boundary.py#L26) wykrywa kursy z poprzednikiem spoza wybranego zakresu i wyznacza ich opóźnienie wejściowe z obserwacji poprzednika oraz reguły pętli albo z `noise.delta`. W [procesie `vehicle` silnika SimPy](../../../src/krakbus/sim/engine.py#L58) kurs bez symulowanego poprzednika dostaje `starts.get(p, noise.delta[p])`; dla poprzednika obecnego w symulacji działa `loop_departure`. Różnica dotyczy źródła stanu wejściowego, a nie sposobu rysowania mapy.

**Warunek w nowym przebiegu:** tryb `observed`, lecz **0 kursów brzegowych** dla 179 dnia 26.10. Pełny run: 246 kursów i 6027 zdarzeń. Powiązania obecnych kursów są modelowane bezpośrednio; nie twierdzić, że ten konkretny pokaz wymagał obserwowanego poprzednika spoza zakresu.

*Objaśnienie ustne: „Jeśli zaczynamy śledzić autobus dopiero od 179, musimy określić, z jakim opóźnieniem przyjechał z wcześniejszego kursu poza naszym modelem.”*

### Co pokazać

1. Uruchom obie warstwy na jednym zegarze: **koło = GPS, romb = DES**; kolor oznacza opóźnienie zgodnie z legendą.
2. Zatrzymaj czas, wyłącz i włącz każdą warstwę. Wybierz po jednym autobusie GPS i DES, wskaż źródło oraz run_id w panelu. Numery GPS i identyfikatory bloków DES nie są mapowaniem jeden do jednego.
3. Pokaż jeden przygotowany przykład zgodności i jedną widoczną rozbieżność. Odnieś je do wyniku oceny z części 3. Różnica pojedynczej pozycji losowego przebiegu nie jest samodzielnym testem jakości modelu.
4. Zbliż się do przystanku i pokaż model słupka/wiaty oraz autobus w otoczeniu budynków. Wyposażenie sześciu modelowanych przystanków jest umowne; nie deklarujemy wiernej rekonstrukcji wszystkich przystanków.

**Kadr:** przybliż Jubilat; kontrolny widok miał focus x=-740/z=-600, wysokość 1700, pitch 55. Nie trzeba podawać tych współrzędnych prowadzącemu. Przy 07:44:59 oba źródła miały po 14 widocznych pojazdów; licznik jest chwilowy, bez mapowania numerów źródeł.

**Przykład zgodnego kierunku odchylenia:** Jubilat, słupek 12967, plan 07:36, kurs `20261024_1_129663649_5`. GPS (pojazd `36`) 92 s, DES (blok `20261024_1|179-10`) 41,7 s; przyjazdy około 07:37:32 i 07:36:42. Oba są opóźnione, lecz różnią się o około 50 s. Nie nazywać tego dokładnym odtworzeniem.

**Wyraźna rozbieżność:** Jubilat, słupek 11248, plan 07:44, kurs `20261024_1_129663484_4`. GPS (pojazd `8`) 512 s, DES (blok `20261024_1|179-01`) 140,9 s; przyjazdy około 07:52:32 i 07:46:21. Przy około 07:46:20 DES dojeżdża do przystanku wcześniej od rzeczywistego autobusu. Przykłady są ilustracyjne; wniosek ilościowy pochodzi z całej próby i replikacji.

**Odbiór techniczny:** 183/183 testów Unity i 575/575 testów Python; poprawne znaki polskie, pauza, przewijanie, skale ×1/×2/×4, niezależne warstwy, zmiana stylu mapy i ponowne wczytanie kandydata. Zegar i klatki postępowały. Brak nowych błędów/ostrzeżeń od kursora kontrolnego; wcześniejsze ostrzeżenia kompilacji i błąd nieobsługiwanego polecenia CLI są zachowane w logu. To smoke funkcjonalny, nie nowy benchmark FPS.

### Odnośniki do kodu porównania i modeli

- [`SetSourceVisible`](../../../unity/Assets/Scripts/Runtime/ReplayApp.cs#L280) - niezależna widoczność GPS i DES; [`ReadLayer`](../../../unity/Assets/Scripts/Runtime/ReplayApp.cs#L173) - odczyt warstwy i jej metadanych.
- [`SourceMarker.Init`](../../../unity/Assets/Scripts/Runtime/SourceMarker.cs#L14) - rozróżnienie źródła przez koło/romb.
- [`BusAppearance.Refresh`](../../../unity/Assets/Scripts/Runtime/BusAppearance.cs#L27) - wygląd modelu autobusu i oznaczenia opóźnienia.
- [`StopFurniture.Init`](../../../unity/Assets/Scripts/Runtime/StopFurniture.cs#L26) - umowne warianty słupków i wiat z nazwami i wysokością na terenie.

## 6. Podsumowanie - 9:00-10:00

„Mamy pipeline od danych rzeczywistych przez model i dopasowanie do porównania w Unity. Nowe dopasowanie poprawia cel treningowy o 18,7%, lecz na nowym dniu lepiej odtwarza ogon, a gorzej medianę opóźnień. Dwie rzadkie cechy pętli uniemożliwiają pełny score valid. Kolejny krok to doprecyzowanie kryteriów dopasowania na calib i ocena na dalszych niezależnych dniach. Zachowujemy plan scenariuszy operacyjnych, warunkowych interwencji, kaskad i rozszerzania sieci.”

Zakończ pokaz i przejdź do pytań. Nie deklaruj ukończenia kalibracji całej sieci ani dobrej walidacji, jeżeli wyniki jej nie potwierdzą.

---

## Notatki organizacyjne - poza głównym pokazem

- Wykres, eksport i panel wskazują ten sam nowy kandydat; ocena liczbowa dotyczy pełnego dnia, a animacja wspólnego 30-minutowego fragmentu. Dzień całego miasta pozostaje osobno oznaczony jako 14.10.
- Zachować przygotowane materiały historyczne poza głównym przebiegiem prezentacji. Kalibracja i ocena #66 są wykonane; nie oznacza to pełnej identyfikacji globalnych parametrów ani udowodnienia przewagi na valid.
- Przed spotkaniem przećwiczyć przewijanie materiału i przejście do obu scen z timerem; ta próba prezentera nie jest zastępowana testami technicznymi.

Dokumentacja pomocnicza: [kalibracja](../../model/KALIBRACJA.md), [wariant chronologiczny](../../model/DES_179_CHRONOLOGY.md), [porównanie GPS/DES](../../unity/UNITY_COMPARISON.md), [mapa całego miasta](../../unity/UNITY_CITY.md), [modele autobusów i przystanków](../../unity/UNITY_MODELS.md), [odbiór i ograniczenia wydajności](../../unity/UNITY_DEMO_ACCEPTANCE.md).
