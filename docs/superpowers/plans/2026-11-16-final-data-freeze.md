# Końcowe zamrożenie danych i przeliczenie wyników

> Plan wykonawczy do #92. Implementację prowadzić etapami z użyciem `superpowers:executing-plans`, z kontrolami przed uruchomieniem kosztownych obliczeń. Status: wykonanie zatwierdzone 16.11.2026. Użytkownik zamknął zbiór bez kolejnych dostaw dni. [Stan i rzeczywisty podział](../../data/FINAL_ZAMROZENIE.md).

**Cel:** przygotować jedną odtwarzalną końcową serię wyników dla sprawozdania, opartą na jawnym podziale danych, spójnym rejestrze modeli i tych samych zasadach oceny.

**Architektura:** osobny katalog `data/processed/final-v1/` z niezmiennymi migawkami danych, kodu, dopasowań i wyników oraz protokoły `configs/final/v1/`. Każdy wynik wskazuje SHA danych, modelu, kodu i protokołu. Nowe dane nie zmieniają ukończonej serii; później służą dodatkowej ocenie bez ponownego fitu.

**Narzędzia:** istniejący Python uruchamiany przez `uv`, pipeline zdarzeń, hierarchiczna kalibracja Optuną, silniki DES, protokoły walidacji i scenariuszy, eksport do Unity oraz LaTeX/Tectonic.

**Powiązania:** [issue #92](https://github.com/Kapek432/Symulacja-sieci-autobusowej-Krakowa/issues/92), [pytania badawcze](../../raport/PLAN_BADAWCZY.md), [dotychczasowe przeliczenia](../../results/PRZELICZENIE_STARTOW_DES.md).

## 1. Co wiemy przed rozpoczęciem

- Rejestr `configs/calib/scheduled-start-v2` zawiera 148 indywidualnych dopasowań, wyznaczonych na pięciu dniach październikowych. Liczba końcowych dopasowań wynika z nowej próby i nie musi pozostać równa 148.
- Wiele aktualnych wyników oceniono na różnych dniach. Szczegóły korytarza i leave-line-out wykorzystują 6, 8 i 14 października, a porównanie całej sieci 28-30 października i 3-4 listopada. Końcowa seria ma wspólny podział tam, gdzie odpowiada na te same pytania.
- Analiza 301 używa osobnych parametrów z `configs/experiments/301.yaml`. Końcowy rejestr musi włączyć końcowy fit tej linii tak samo jak pozostałych; nie zostawiamy niewidocznej nakładki tylko w wybranych skryptach.
- W obejrzanych lokalnych rejestrach przetwarzania najnowszy `data/processed/m6-20261107-v1/days.csv` dochodzi do niepełnej doby 7 listopada; ostatnia oznaczona tam doba `complete` to 6 listopada. Główny `data/processed/days.csv` kończy się jeszcze wcześniej. To stan przetworzonych rejestrów, nie dowód braku nowszych plików surowych.
- Skrypty `refit_scheduled_start.py`, `prepare_scheduled_validation.py`, `complete_scheduled_experiments.py`, część ewaluatorów i publikatorów mają literalne katalogi, daty lub źródła historycznych migawek. Nie wolno traktować ich ponownego wywołania jako automatycznego końcowego przeliczenia nowych danych.
- #92 nadal opisuje dane do końca listopada. Ponieważ plan powstaje 16 listopada, przed wykonaniem trzeba ustalić faktyczną datę graniczną T. Zamrożenie teraz jest możliwe po synchronizacji i kontroli kompletności dostępnych dób; nie oznacza zbioru do końca miesiąca.

## 2. Co oznacza zamrożenie

Rozdzielamy zamrożenie zbioru i podziału, zamrożenie procedury kalibracji oraz zamrożenie wybranego modelu przed końcowym testem. Można obejrzeć jakość i rozkłady danych treningowych. Wyniki testowe nie służą do poprawiania parametrów, granic ani reguł doboru dni.

- [x] Wybrać T jako ostatnią uzgodnioną, kompletną dobę obsługi po synchronizacji: 14.11.2026. Nie przyjmować automatycznie dnia poprzedzającego datę pobrania: doba obsługi i okno odczytu plików D-1/D/D+1 mogą sięgać dalej.
- [ ] Zamrozić oddzielnie listę plików surowych i przetworzoną migawkę zdarzeń. Manifest obejmuje daty obsługi, strefę Europe/Warsaw, operatorów i rodzaje feedów, wersje GTFS obejmujące dane dni, SHA, ustawienia filtrów i wykluczenia z przyczyną.
- [ ] Zapisać wersję kodu przetwarzania, konfigurację, środowisko z `uv.lock`, reguły obserwacji przyjazdu/odjazdu oraz łączenia kursów pojazdu. Zdarzenie przystankowe ma jedną zagregowaną obserwację, niezależnie od liczby komunikatów GTFS-RT.
- [ ] Zachować nowsze dane poza końcową migawką. Logger może działać dalej. Kopie zamrożonych plików muszą być odporne na późniejszą zmianę plików źródłowych; sam hardlink do modyfikowanego pliku nie jest archiwum.

**Odbiór:** ponowna kontrola manifestu daje identyczne SHA; dodanie nowego dnia lub zmiana źródła nie podmienia istniejącej wersji.

## 3. Podział danych przed oglądaniem nowych wyników

Przyjęty podział chronologiczny po zamknięciu źródeł przez użytkownika; konkretne doby określa zamrożony rejestr jakości:

- **CALIB: 5-25 października 2026 r.** Uczenie parametrów, skal funkcji celu, grup, rozkładów warunków początkowych, AR i modelu empirycznego. Dni specjalne nie trafiają automatycznie do zwykłego treningu.
- **SELECT: 26 października-6 listopada.** Wybór wariantu, granic, budżetu, reguł postępowania z małą próbą i kontrola stabilności. Te dni mogą zawierać dane już oglądane podczas rozwoju projektu; pełnią rolę zbioru rozwojowego.
- **TEST: 7-14 listopada.** Końcowa ocena bez dopasowywania. Najpierw sprawdzamy dziennik użycia danych: jeśli wyniki z tych dni wpłynęły już na konstrukcję modelu, trzeba przesunąć niezależny test na kolejne nieużywane doby albo uczciwie nazwać ocenę retrospektywną.
- **Dni specjalne i weekendy:** osobne kohorty wewnątrz chronologicznego podziału, nie domieszka ukryta w średniej dni roboczych. Zmiana czasu 25 października wymaga kontroli doby 25-godzinnej. Nie kopiujemy bez sprawdzenia list `excluded` utworzonych, gdy część późniejszych dni jeszcze nie istniała.

Podział ma obejmować całe doby obsługi. Nie losujemy pojedynczych komunikatów, przystanków ani kursów między treningiem i testem. Zmiany generacji GTFS i składu linii raportujemy; przyszłych rozkładów nie wykorzystujemy do uczenia historycznej próby.

- [ ] Na podstawie jakości, przed scoringiem, zapisać konkretne daty i listę przyczyn odrzucenia.
- [x] Rozliczyć ograniczenie liczby dni po decyzji o zamknięciu źródeł: TEST ma dwa zwykłe dni robocze, trzy weekendowe i osobno trzy nietypowe. Pierwotnie proponowano co najmniej pięć dni roboczych i dwa weekendowe. To cel minimalnego pokrycia, nie gwarancja mocy statystycznej. Użytkownik zatwierdził mniejszy zakres bez czekania na dalsze doby; ograniczenie wniosków zapisano przed oglądaniem końcowych błędów. Nie zastępować dni na podstawie wyników DES.
- [ ] Kontrolować minimalną próbę linii nocnych, rzadkich i 610. Nieobecność linii w teście nie oznacza zwycięstwa ani błędu zerowego.
- [ ] Zamrozić zasady zastępowania dnia z brakującymi źródłami i minimalne liczebności przekrojów. Daty w tej sekcji są propozycją do protokołu, nie wykonanym zamrożeniem.

**Odbiór:** rozłączne CALIB/SELECT/TEST, znana historia wykorzystania TEST, jawne kohorty i liczebności. Nie rozpoczynamy końcowego scoringu przed tym odbiorem.

## 4. Przygotowanie danych i narzędzi

### Dane

- [ ] Zsynchronizować dane loggera i brakujące archiwa GTFS, bez utraty wcześniejszych wersji i bez nadpisywania konfliktujących plików bez kontroli SHA.
- [ ] Zbudować nowy rejestr dni, zdarzeń i powiązań kursów. Sprawdzić duplikaty, luki, strefę czasową, wersje rozkładu, dopasowania kursów i przystanków, przyjazdy/odjazdy oraz zgodność identyfikatora pojazdu między kursami.
- [ ] Zweryfikować skrajne obserwacje przyjazdów na poziomie źródłowych komunikatów i identyfikacji kursu. Reguły jakości wyprowadzić z CALIB i zamrozić przed TEST; nie usuwać obserwacji dlatego, że model ma na nich duży błąd.
- [ ] Ustalić zakres operatorów objętych GPS i modelowaniem. Dostępność statycznego rozkładu nie oznacza dostępności obserwacji do kalibracji. Braków innego operatora nie uzupełniać obserwacjami MPK pod tą samą etykietą.
- [ ] Zamrozić warunki brzegowe. W głównej ocenie pełnych obiegów korzenie używają rozkładów wyznaczonych z CALIB; nie korzystamy z przyszłego końca kursu z GPS dnia testowego. Ocena warunkowa z zadanym początkiem może istnieć osobno, z jawną etykietą.
- [ ] Przeliczyć empiryczne zależności opóźnień między kolejnymi kursami i ranking opóźnionych linii. Lokalizacje i kandydatów do eksperymentów wybierać na CALIB/SELECT albo zachować uzgodnione studia przypadków, nigdy wybierać korzystnych przypadków po obejrzeniu TEST.

### Narzędzia

- [ ] Dodać jawną obsługę `--protocol` i `--root` do ścieżki końcowego przebiegu. Nowy punkt wejścia, proponowany jako `tools/calibration/run_final_freeze.py`, ma sterować etapami prepare/fit/evaluate/scenarios/report i sprawdzać kompletność zależności. Tego skryptu obecnie nie ma.
- [ ] Nie nadpisywać `configs/days_split.yaml`, obecnych modeli ani historycznych wyników w trakcie przygotowania. Pipeline zdarzeń wymaga bezpiecznego wyboru konfiguracji/katalogu, ponieważ obecny `build-events` nie ma flagi wyboru konfiguracji.
- [ ] Utworzyć `configs/final/v1/data.yaml`, `split.yaml`, `calibration.yaml`, `evaluation.yaml` i osobne protokoły scenariuszy. Każdy ma identyfikator wersji i wskazane źródła.
- [ ] Dodać testy odrzucenia nakładających się kohort, niezgodnych SHA, zmiany kodu lub konfiguracji przy wznowieniu, niedokończonej partii oraz rozbieżności między wybranym rejestrem a eksporterem Unity.
- [ ] Przed serią zmierzyć czas i pamięć krótkiego rzeczywistego fitu na nowej wielkości próby. Ograniczyć kolejkę według tego pomiaru, zamiast kopiować historyczny limit procesów i pamięci.

**Odbiór:** syntetyczne kontrole, audyt rzeczywistych wejść i mały smoke przechodzą; próbne wznowienie nie zmienia ukończonych artefaktów. Dopiero wtedy zamrażamy kod obliczeniowy.

## 5. Co dopasowujemy od początku

### 5.1. Rodzina modelu i zasady kalibracji

- [ ] Wyznaczyć role linii i przestrzennie chroniony zbiór przed estymacją jakiejkolwiek warstwy, w tym skal, grup i statystyk pomocniczych. Kolejność zapisu gotowych prognoz LOO nie zastępuje tego wyłączenia z treningu.
- [ ] Zamrozić czekanie na rozkładowy odjazd na początku każdego kursu i minimum jazdy 1 s. Nie wprowadzać przy tej okazji czekania na wszystkich przystankach pośrednich.
- [ ] Rozstrzygnąć wspólną politykę ogona szumu dla rejestru. Punktem wyjścia jest minimum df=5, zastosowane w przyjętym modelu 301. Sprawdzić na CALIB/SELECT, czy zachowuje skalę rzeczywistych dużych opóźnień również na innych liniach; nie uznawać wyniku jednej linii za potwierdzenie całej sieci.
- [ ] Jeśli przyjmujemy df>=5, warunek obejmuje też grupy i fallback, a nie tylko bogate w dane linie. Nie przenosimy bez sprawdzenia parametrów globalnych/grupowych z inną polityką ogona. Rozkład nadal pozostaje nieograniczony; nie obcinamy niekorzystnych losowań.
- [ ] Sprawdzić parametry przy granicach i późną poprawę celu na CALIB/SELECT. Zmiany granic lub budżetu wprowadzać przed otwarciem TEST. Ewentualne dodatkowe próby dotyczą z góry zdefiniowanej reguły, nie wybranych linii z niekorzystnym wynikiem testowym.

### 5.2. Kolejność fitów

1. **Statystyki treningowe i warunki brzegowe.** Od nowa wsparcie, skale celu, wagi, rozkłady końca/początku kursu i parametry pomocnicze estymowane z danych.
2. **Wspólny fit korytarza.** Od nowa parametry sześciu linii 124/144/169/173/174/179 oraz wspólnego pola zakłóceń i efektu dnia. Z góry zamrozić, jakie linie uczą warstwę globalną i jakie wspólne odcinki są ocenialne.
3. **Kontrola interakcji.** Powtórzyć identyfikowalność i kalibrację wariantów gamma/blokowania na treningu. Bazowy gamma=0 pozostaje punktem wyjścia; dodatnia interakcja wymaga uzasadnienia na SELECT. Sam skan zbijania nie jest dowodem empirycznego dopasowania gamma.
4. **Grupy.** Od nowa parametry grup częstotliwościowych i fallback dla linii z małą próbą, z wyłączeniem linii przestrzennie chronionych.
5. **Zamrożenie leave-line-out przed fitami lokalnymi.** Utrzymać jawny zbiór chronionych linii 123/138/139/194/494/704, jeśli nowa jakość i aktywność pozwalają na ich ocenę. Ani ich obserwacje, ani statystyki pomocnicze nie mogą uczyć modelu przestrzennego. Wyznaczenie podziału musi poprzedzać uczenie warstw globalnej i grupowej; ten krok zapisuje gotowy model i prognozy przed dalszymi fitami.
6. **Wszystkie kwalifikujące się linie.** Od nowa osiem parametrów lokalnych każdej linii, także 301, 195 i 610 przy dostatecznych danych. Nie ograniczamy się do sześciu linii ani nie kopiujemy parametrów pozostałych 142. Przyjęto próg 200 dobrych przyjazdów w co najmniej trzech różnych dobach CALIB, z jawnym rozliczeniem linii bez danych, ze zbyt małą próbą lub liczbą dni oraz nieudanych fitów. Próg dni ogranicza dopasowanie na pojedynczej dobie; identyfikowalność wymaga osobnych diagnostyk. Kwalifikacja: 155 linii dopuszczonych, 7 z za małym N. Dwa lokalne restarty po 64 próby obejmą również sześć linii korytarza po zamrożeniu warstw wspólnych. [Protokół i ograniczenia](../../data/FINAL_ZAMROZENIE.md#kwalifikacja-do-fitów-lokalnych).
7. **AR i model empiryczny.** Dopasować ponownie na tym samym CALIB, z tą samą definicją obserwacji i bez danych końcowego testu. Rozkład jazdy jest odniesieniem bez kalibracji, ale jego wersje i wsparcie trzeba odtworzyć dla nowych dni.
8. **Złożenie jednego rejestru.** Ostateczne parametry, pochodzenie i coverage dla wszystkich linii; jedna definicja 301 we wszystkich ewaluatorach i eksportach. Wyniki SELECT wybierają konfigurację. Parametry pozostają uczone na CALIB; po obejrzeniu TEST nie robimy kolejnego fitu ani refitu na CALIB+SELECT+TEST.

**Proponowane budżety do zamrożenia przed serią:** wspólny fit dwa restarty po 128 prób; grupy dwa restarty po 96; linie dwa restarty po 64. Seedy oceny celu rozdzielone od seedów oceny SELECT i TEST. Retry ma osobny, skończony budżet i jawny powód. Są to propozycje dla końcowego protokołu, nie obietnica, że dotychczasowe granice i budżety wystarczą. Dla 148 linii sam lokalny etap oznacza 18 944 próby, więc najpierw potrzebny jest pomiar czasu i pamięci.

**Odbiór:** każde badanie ukończyło zamrożony budżet, ma historię prób z SHA i rozliczone nieudane próby. Wszystkie linie mają jednoznaczny status oraz pochodzenie parametrów. Rejestr nie jest publikowany jako kompletny, jeśli partia nadal trwa lub ma nierozstrzygnięte błędy.

**Decyzja na CALIB z 16.11:** po obu restartach 128 diagnostyka wykazała poprawę 2,81% w ostatnich 16 próbach drugiego, przy progu 2%. Przyjęto jednorazową kontynuację obu do 256 prób w osobnej wersji, bez zmiany celu, granic, źródeł ani kodu. Pierwotne fity pozostają niezmienione; kolejkę ich interakcji zatrzymano przed grupami. Po rozszerzeniu powtarzamy diagnostykę, a następnie interakcje i grupy, jeśli kontrola pozwoli. Kolejny sygnał późnej poprawy lub niepoprawnej oceny zatrzyma automatyczne wykonanie do rozstrzygnięcia; nie ma nieograniczonego dokładania prób. [Szczegóły i artefakty](../../data/FINAL_ZAMROZENIE.md#diagnostyka-wspólnego-fitu-i-rozszerzenie-budżetu).

## 6. Końcowa ocena modeli

- [ ] Porównać na wspólnych przyjazdach GPS: rozkład, pełny DES, DES bez wspólnego pola u, DES z rozciętymi obiegami, AR i model empiryczny. Ablacje stosują te same wybrane parametry i wyłączają pojedynczy mechanizm; osobno dopasowany wariant jest innym modelem, a nie czystą ablacją.
- [ ] Ujednolicić informacje dostępne modelom w chwili prognozy. AR wykorzystującego rzeczywiste wcześniejsze opóźnienie nie porównywać pod tą samą etykietą z bezwarunkowym DES, który takiej informacji nie otrzymał. Warunkowa ocena wszystkich modeli może być dodatkowym, oddzielnym zadaniem.
- [ ] Ustalić jedną definicję prognozy punktowej. Propozycja: główne MAE/RMSE/bias dla średniej prognozy po replikacjach. Osobno średnia błędów pojedynczych realizacji. Nie utożsamiać RMSE średniej prognozy ze średnim lub łącznym RMSE losowych trajektorii.
- [x] Liczyć osobno podobieństwo rozkładu opóźnień: mediana, 90. percentyl, duże odchylenia, udział spóźnień i przyjazdów przed czasem. Wspólne pole u i efekt dnia to różne składniki; wyłączenie u nie usuwa wszystkich zależności między autobusami. Ukończono [rozkłady ośmiu dób TEST](../../results/FINAL_ROZKLADY_OPOZNIEN.md), z P90/P99, sześcioma modelami, 30 seedami i weryfikacją odtworzenia głównych metryk. Mieszanina realizacji i średnia prognoza mają osobne wyniki; dobom nadano równe wagi.
- [x] Ponowić analizę przejścia opóźnienia na następny kurs, warunkową względem zapasu i opóźnienia przyjazdu, wraz z liczebnościami, zgodnością pojazdu i czułością na wyłączenie 704. Ukończono [analizę GPS ośmiu dób TEST](../../results/FINAL_PROPAGACJA_TEST.md), z kontrolą następstwa w raportach, audytem jakości i bootstrapem dni. Wynik nie zastępuje osobnej oceny propagacji DES.
- [x] Ponowić ocenę współzmienności linii na wspólnych odcinkach, z kontrolą liczby wspólnych okien i stałych różnic między odcinkami. Sam błąd przyjazdu nie odpowiada na to pytanie. Ukończono [390 par CALIB i osiem dób TEST](../../results/FINAL_WSPOLNE_ODCINKI.md), oba warianty po 30 seedów, dwie definicje korelacji, bootstrap dni i kontrolę stałego składu par.
- [x] Ocenić zamrożony model leave-line-out i modele lokalne na tych samych kwalifikujących się liniach i dniach TEST. Nie zamieniać tej analizy w ocenę modelu przestrzennego wyuczonego już na tych liniach.
- [ ] Pokazać wyniki według doby, linii, pory dnia, kierunku i położenia w kursie przy dostatecznym N. Osobno zwykłe dni robocze, weekendy i dni specjalne.
- [ ] Ponownie zliczyć zwycięstwa modeli według jawnego kryterium i wspólnej ocenialnej próby. Podać także remisy, liczebności, wielkość różnic i liczbę linii bez wyniku; zwycięstwo punktowe nie oznacza istotnej przewagi.

**Uzupełnienie propagacji GPS z 18.11, przed liczeniem TEST:** zachowujemy definicję CALIB (planowy poprzednik GTFS, dobry przyjazd na rzeczywisty ostatni przystanek i dobry odjazd z pierwszego, ten sam niepusty identyfikator pojazdu). Główne komórki: planowana przerwa [0,5), [5,10), [10,15), [15,+inf) min i opóźnienie poprzednika <5, [5,10), >=10 min; wynik to odjazd >=120 s po planie. Wyłączenie 704 dotyczy obu stron pary. Osobno audytujemy brak/zmianę pojazdu i kontrolę, czy para jest też kolejna w dostępnych raportach pojazdu (`follows_block` i zgodność obu identyfikatorów kursów). Główne odsetki ważą pary jak w CALIB, z osobną średnią odsetków dobowych; grupy to pięć zwykłych dób, dwie robocze, trzy weekendowe i trzy nietypowe. Bootstrap 5000 razy losuje całe doby (seed 69007) i liczy iloraz sum liczników; puste mianowniki mają jawny licznik, a przedział przy choć jednym pustym losowaniu pozostaje niedostępny. N<30 oznaczamy jako małą próbę. Jest to analiza obserwacyjna, bez fitu modelu i bez przypisywania różnic skutkowi wydłużenia przerwy.

**Kontrola jakości propagacji z 18.11 po przeglądzie:** stwierdzono 159 par tego samego pojazdu z ujemnym rzeczywistym odstępem między przyjazdem i odjazdem w ośmiu dobach TEST, w tym 90 w pięciu zwykłych dobach. Pierwotna definicja pozostaje jawnie oznaczona jako porównywalna z CALIB. Dodatkowo publikujemy `chronological_vehicle`: ten sam pojazd i `reserve_s + dep_delay_s - end_delay_s >= 0`, z własnymi liczebnościami, odsetkami i bootstrapem. Nie modyfikujemy niezmiennych zdarzeń ani ocen modeli. Audyt przyczyny odwróconych czasów w źródłowych znacznikach i rekonstrukcji końców pozostaje otwarty.

**Protokół wspólnych odcinków z 18.11, przed liczeniem ich wyników TEST:** oceniamy wszystkie pary linii z co najmniej 30 wspólnymi komórkami odcinek/okno i 10 różnymi oknami w co najmniej trzech dobach zwykłego CALIB. Okno 900 s odpowiada zamrożonemu polu u. Komórka obejmuje ten sam skierowany odcinek i planowe okno odjazdu obu linii. Przyrost oznacza opóźnienie przyjazdu na koniec minus opóźnienie odjazdu z początku. Centra to mediany route/segment/hour z zamrożonego banku CALIB przy N>=30; brak centrum zastępuje globalna mediana CALIB, ze zliczeniem fallbacków. Porównujemy pełny DES i no_u na dokładnie tych samych obserwowanych przejazdach, dla wszystkich ośmiu dób i 30 seedów głównego TEST. Osobno liczymy korelację po centrach CALIB i po dodatkowym usunięciu średniej każdego odcinka danej pary i doby. Kontrola wewnątrz odcinka pomija singletony i wymaga co najmniej 10 resztowych stopni swobody, 30 komórek oraz 10 różnych okien. Stała próba daje brak korelacji, nie zero. Główna różnica błędów korelacji to pełny minus no_u; pary mają równą wagę wewnątrz doby, doby równą wagę w grupie. Przedziały bootstrapu losują całe sparowane doby (5000, seed 69006). Dobór par jest teraz zamrażany na CALIB; jest to dodatkowa diagnostyka po wcześniejszych ocenach TEST, bez ponownego wyboru lub fitu modelu.

**Losowania i przedziały:** minimum 30 sparowanych replikacji na dobę dla głównej oceny i scenariuszy, z góry ustalone seedy. Stabilność Monte Carlo badać na 1000 dodatkowych ziaren dla reprezentatywnego zestawu linii i rozkładów wybranego bez użycia wyników TEST. Ukończono diagnostykę na trzech pierwszych dobach CALIB typu poniedziałek/sobota/niedziela i 10 liniach wybranych według wcześniejszych ról oraz liczebności CALIB; [wyniki i ograniczenia](../../results/FINAL_STABILNOSC_MC.md). Jeśli zwiększamy główny N, decyzja powstaje na CALIB/SELECT. Dla uogólnienia między dniami bootstrap losuje całe doby, zachowując parowanie modeli; zmienność losowań w ustalonej dobie raportować osobno. Setki tysięcy przyjazdów nie zastępują liczby obserwowanych dób.

**Odbiór:** identyczne klucze zdarzeń i liczebności wariantów, jawna reguła ważenia dni/zdarzeń, kontrola braku wycieku, zgodne jednostki oraz jedna nazwa dla jednej definicji metryki.

## 7. Jakie eksperymenty powtarzamy

### Seria główna

- [x] **Empiryczna propagacja w obiegach:** nowe pary kursów z GPS, wykres zapasu i opóźnienia poprzednika, wariant bez 704. To analiza danych, więc wymaga ponownego przetworzenia, nie dodatkowego dopasowania DES. Ukończono [CALIB](../../results/FINAL_PROPAGACJA_GPS.md) oraz [końcowy TEST](../../results/FINAL_PROPAGACJA_TEST.md), z jawnym podziałem dób i definicji.
- [ ] **Dokładność i rola mechanizmów:** pełna macierz modeli z sekcji 6, ocena całej sieci i korytarza na tych samych dniach, leave-line-out, błędy i rozkłady oraz aktualne zliczenie zwycięstw.
- [x] **Sześć lokalizacji zakłóceń:** ponowić scenariusze dodające 2, 5 i 10 min jazdy w uzgodnionym oknie, na kilku kwalifikujących się dniach TEST. Dla dnia sprawdzić kierunek, obsługę i aktywność odcinków. Próg główny dodatkowego opóźnienia 60 s; oddzielić kursy bezpośrednie i pośrednie, zasięg oraz czas ostatniego przekroczenia progu.
- [x] **Rankingi podatności:** oceniono wcześniejsze, niezmienione wzory liczby przejazdów i zapasu/obiegów wobec końcowych efektów DES. Nie dobierano formuły do TEST. Wartości dla końcowych rozkładów przeliczono retrospektywnie, bez osobnego nowego prospektywnego zamrożenia liczbowych prognoz; to ograniczenie jest jawne w [raporcie](../../results/FINAL_RANKINGI_PODATNOSCI.md).
- [x] **Linia 301 i przerwy:** bez zmiany oraz zapas +2/+5/+8 min przez przesunięcie planu i następnych kursów, ze spójnym końcowym modelem. Podawać opóźnienie względem własnego planu, rzeczywistą zmianę godziny przyjazdu i koszt pojazdogodzin.
- [x] **Autobus rezerwowy:** kontrola bez rezerwy, obie reguły decyzji i czasy reakcji 2/5/10 min, zachowanie wyłącznie informacji dostępnej w chwili decyzji. Zasady wyboru terminalu i dnia zamrozić wcześniej; jeśli pozostaje jeden terminal, wnioski mają zakres studium przypadku.
- [x] **Nowa linia do Areny - część DES:** ponowić baseline, nową linię i wzmocnienie 139/124, warianty odjazdów co 10/15/20 min oraz transfer parametrów frequent/139/124. Przebudować profile dawców wyłącznie z nowego CALIB, ponownie dopasować koszt i sprawdzić, czy niezmienione kursy zachowują trajektorie. Uzgodniona geometria i punkty dojścia pozostają definicją projektu, a nie wynikiem kalibracji.

Każdy scenariusz ma własny baseline na tym samym rozkładzie, modelu, dobie i losowaniach. Zmienione godziny i obiegi wymagają ponownego sprawdzenia chronologii, dostępności pojazdów, zasobów i wspólnych szumów. Nie usuwamy skrajnych przebiegów ani nie liczymy wyniku tylko z poprawnych replikacji nieważnego wariantu.

### Analizy dodatkowe i historyczne

- [ ] **Skan zapasu i dawki, kaskady oraz zbijanie:** powtórzyć pełne siatki, jeśli ich liczby, wykresy lub wnioski ilościowe zostają w finalnym dokumencie. W przeciwnym razie wycofać je z głównej serii i zostawić wyłącznie archiwalny opis wykonanych prac. Przy odrzuceniach domeny raportować ich częstość, a nie wyłącznie korzystne realizacje. Bez twierdzenia o rzeczywistym uniwersalnym progu.
- [ ] **Częstotliwość, holding i umowne skalowanie zakłóceń:** analogicznie powtarzamy tylko warianty pozostawione w finalnym raporcie. Nie przywracamy odrzuconego pomysłu przedstawiania mnożnika czasu jazdy jako efektu realnej inwestycji. Holding i modele z gamma mają oddzielne założenia i koszty.
- [ ] **Studium planowych podróży Studio-Arena (#83):** nie wymaga ponownego fitu DES. Może pozostać odtwarzalnym historycznym studium październikowym, zgodnie z #92. Jeśli przenosimy je na nowe dni, trzeba pozyskać spójne archiwa autobusów MPK/Mobilis i tramwajów, odtworzyć wszystkie oferty oraz te same zapytania i budżety. Nie wystarczy podmiana dni lub parametrów autobusów. Graf pieszy i zaakceptowane wejścia nie wymagają pobierania od początku bez zmiany źródeł, punktów lub geometrii.
- [ ] **Prospektywna ocena 195/301/610:** istniejący protokół przypina konkretny model i kod. Końcowy refit nie jest tym samym wcześniej zamrożonym modelem. Oddzielić rozliczenie istniejącego protokołu od końcowej oceny tych linii; jeżeli model protokołu używa nieprzyjętej reguły silnika, nie publikować go jako bieżącego DES ani po cichu zmieniać jego tożsamości.
- [ ] **Rzeczywisty incydent:** dołączyć weryfikację tylko przy udokumentowanym miejscu, czasie i dostatecznym GPS. Bez tych źródeł wyniki sztucznego zakłócenia pozostają eksperymentem w modelu, nie potwierdzonym skutkiem rzeczywistego zdarzenia.

**Zasada kompletności:** każda liczba pozostawiona jako końcowy wynik w sprawozdaniu ma wskazywać zaakceptowany końcowy run albo jawnie wydzielone historyczne studium. Nie ma obowiązku ponownego uruchomienia całej historii eksperymentów, których nie wykorzystamy w dokumencie.

## 8. Unity, wykresy i sprawozdanie

- [x] Ponownie wyeksportować GPS, rozkład i DES dla miejskiego replayu, porównania miejskiego oraz pokazu 179. Sceny `BusReplayCity`, `BusReplayDesCity`, `BusReplayComparisonCity` i odpowiedniki 179 muszą wskazywać końcowe paczki z tym samym zegarem.
- [x] Odświeżyć paczki `BusReplayCityIncident`, `BusReplayReserveBus` i `BusReplayNowaLinia` po powtórzeniu odpowiednich scenariuszy. Dni i seedy do pokazu wybrać jawnie jako ilustracje, bez przedstawiania ich jako całej oceny.
- [x] Powtórzyć audyt liczników GPS/DES, klasyfikacji postojów i wspólnych odcinków. Liczba widocznych pojazdów nie jest bezpośrednio miarą dopasowania czasów przyjazdu.
- [ ] Sprawdzić Play, konsolę, zmianę wariantów, etykiety, przystanki i zgodność manifestu sceny z finalnym modelem. Dostępność połączenia z Unity trzeba sprawdzić przy wykonaniu.
- [x] Podmienić aktualne tabele, figury, opisy danych i wnioski w `docs/raport/chapters/`, materiałach spotkania, raportach wynikowych i planie badawczym. W publikacji przedstawiać finalny model i jego odniesienia, bez porównań do odrzuconych dopasowań.
- [x] Wykonać kontrolę wszystkich wartości i jednostek względem maszynowego indeksu wyników. Oddzielić RMSE prognozy od RMSE realizacji oraz procenty, liczebności i jednostki czasu.
- [x] Skompilować istniejące `docs/raport/main.tex`, obejrzeć zmienione strony i sprawdzić kompletność odnośników do figur. Zachować strukturę wzoru AGH i fizyczne akapity Markdown/TeX bez automatycznego zawijania.

Modele autobusów, przystanków, teren, ortofotomapa, budynki, fotogrametria i wyszukiwarka przystanków nie wymagają przebudowy z powodu nowego fitu. Aktualizujemy je tylko, jeśli zmieniła się geometria/obszar albo wykryto osobny błąd. Nie zmieniamy lokalnych materiałów i fontów Unity przy pracach nad danymi.

## 9. Pliki i kolejność oddawania etapów

1. **Audyt danych i protokół:** `configs/final/v1/data.yaml`, `split.yaml` oraz krótki raport jakości. Odbiór: znana data T, zakres operatorów, lista dni i status niezależności testu.
2. **Ścieżka wykonawcza:** parametryzacja istniejących narzędzi lub nowy `tools/calibration/run_final_freeze.py`; testy izolacji, manifesty i smoke. Odbiór: brak ukrytych źródeł z poprzednich serii.
3. **Kalibracja i wybór:** `configs/final/v1/calibration.yaml`, niezmienne badania w `data/processed/final-v1/fit/`, pełny rejestr w `configs/calib/final-v1/`. Odbiór: budżety, wybór na SELECT, pokrycie, stabilność i zamrożone LOO.
4. **Ocena końcowa:** `configs/final/v1/evaluation.yaml` oraz wyniki w `data/processed/final-v1/evaluation/`. Odbiór: kompletność, wspólna próba, rozliczone brakujące linie i jednoznaczne metryki.
5. **Scenariusze:** osobne protokoły `configs/final/v1/scenarios/` i niezmienne wyniki. Odbiór: smoke, bramki referencji, pełne N, sparowane efekty i koszt.
6. **Publikacja:** `docs/benchmarks/final-v1/`, indeks w `docs/results/FINAL_WYNIKI.md`, odświeżony LaTeX i paczki Unity. Odbiór: każda liczba wskazuje konkretny run i źródła, sceny oraz PDF sprawdzone.
7. **Pakiet odtworzenia:** polecenie sterujące z trybem verify/report, instrukcja pobrania archiwum danych i lokalizacja pełnych artefaktów. W Git trafiają kod, konfiguracje, małe agregaty i dokumentacja; surowe dane, duże replaye i pełne badania pozostają w archiwum zespołu.

Każdy etap kończy się osobnym commitem i wpisem do dziennika. Przy nowych funkcjach runnera najpierw test odtwarzający brak lub błąd, potem implementacja i weryfikacja. Przed publikacją obowiązują `uv run pytest`, `uv run ruff check src tests`, formatowanie i kontrola zmienionych testów oraz kontrola artefaktów i SHA. Nie podajemy terminu całej serii przed pomiarem wydajności na nowej próbie.

## 10. Uzgodnienia przed wykonaniem i stan końcowy

Przed uruchomieniem potrzebne są: synchronizacja wszystkich źródeł, zatwierdzenie T i rzeczywistych dni, potwierdzenie nieużywanego testu, przyjęcie polityki ogona dla całego rejestru oraz wybór dodatkowych analiz pozostawianych w sprawozdaniu. Rekomendacja: wykonać serię główną z sekcji 7; pełne ciężkie skany dodatkowe uruchamiać wtedy, gdy zostają jako końcowe wyniki, a historyczne porównanie planowych podróży do Areny zachować w jego własnym protokole.

Do uzgodnienia przy aktualizacji #92: usunięcie wymogu publikacji porównania poprzedniego i końcowego zestawu parametrów, zgodnie z decyzją o prezentowaniu aktualnego modelu. Wewnętrzne artefakty pozostają dostępne do audytu; dokument przedstawia wyniki końcowe, modele odniesienia i ograniczenia.

Zamrożenie uznajemy za domknięte, gdy wszystkie etapy mają kompletne artefakty, wszystkie linie rozliczony status, nie istnieje ukryta nakładka parametrów w eksporcie, test nie wpłynął na model, wszystkie końcowe liczby są aktualne i można je odtworzyć bez sięgania po zmieniające się katalogi robocze. Kolejny dopływ danych uruchamia ocenę out-of-time, a nie automatyczny refit tej wersji.

## Wykonanie czterech uzgodnionych etapów - 18.11.2026

Ukończono audyt źródeł GPS i wsparcia CALIB na 40 dobach, szczegółowe porównanie sześciu modeli na ośmiu dobach TEST, aktualizację sprawozdania/materiałów oraz pakietów i dziewięciu scen Unity. [Indeks końcowej serii](../../results/FINAL_WYNIKI.md), [instrukcja Unity i zakres kontroli](../../unity/UNITY_FINAL.md). Sześć głównych scen sprawdzono w Play po wczytaniu mapy, z przełączaniem wszystkich wariantów i zerem błędów konsoli. Paneli nie klikano ręcznie; 255 testów EditMode i 1050 testów Python zaliczonych. Szerszy plan nadal ma osobne punkty audytu liczników/postojów, pakietu odtworzenia oraz finalnej redakcji. Niepowtórzone skany historyczne są jawnie wyłączone z końcowych wniosków liczbowych.

## Domknięcie szerszego zakresu - 18.11.2026

- [x] Audyt liczników, postojów i sparowanych czasów odcinków Unity: 1758 chwil i pięć kontroli rzeczywistej sceny.
- [x] Wspólne verify/report, izolowana publikacja i lokalny pakiet analiz z integralnością SHA: [instrukcja](../../data/ODTWARZANIE_FINAL.md). Wszystkie 81 porównanych tabel i figur odtworzono identycznie.
- [x] Redakcja możliwych do uzupełnienia części sprawozdania: abstrakt, literatura, zasoby, audyt replayu i dodatek matematyczny. Niewykonanych badań nie zastąpiono wynikami.
- [ ] Końcowy przegląd autorów, ręczny pokaz paneli i przekazanie archiwum pozostałym autorom. Rzeczywisty incydent i walidacja odstępów pozostają dalszymi badaniami.
