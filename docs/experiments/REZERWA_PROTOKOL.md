# M5 #33 - protokół skanu zapasu i siły zakłócenia

Status: implementacja runnera i diagnostyczny smoke ukończone; pełny eksperyment wstrzymany z powodu naruszeń chronologii. [Wynik bramki](../results/REZERWA_SMOKE.md). Poniższe wybory pozostają zapisem pierwotnego protokołu historycznego i wymagają nowej wersji przed pełnym N=30. Protokół ustala wybory bez odczytu efektów symulacji. Nie jest wynikiem ani zamknięciem #33. Powiązany [audyt](../audits/DOBOR_LINII_DO_SCENARIUSZY.md) i [specyfikacja parametrów](REZERWA_PROTOKOL.yaml).

Pełna realizacja po rewizjach jest zapisana osobno: [protokół C4](REZERWA_SKAN_ZAKLOCEN.md), [wyniki N=30](../results/REZERWA_SKAN_ZAKLOCEN.md). Poniższy wariant historyczny pozostaje wstrzymany; jego status nie oznacza braku ukończenia nowego C4.

## Pytanie i estymandy

Sprawdzamy, jak efektywny zapas reguły pętli i amplituda lokalnego dodatniego skoku u zmieniają zasięg dodatkowych opóźnień. Główne porównanie: szok minus brak szoku przy tym samym mnożniku zapasu, źródle, dniu, replikacji i zakresie sieci. Zmiana zapasu sama zmienia baseline; porównanie wszystkich wariantów wyłącznie do zapasu x1 mieszałoby te dwa efekty.

Dodatkowo pokażemy brak-szoku(m) minus brak-szoku(1), a pełny efekt szok(m,A) minus brak-szoku(1) tylko jako osobną dekompozycję. Mnożnik skaluje efektywne layover_in_s użyte w modelu, bez przebudowy rozkładu i bloków. To eksperyment z regułą pochłaniania, a nie propozycja wykonalnego rozkładu z krótszymi postojami. Minimum obrotu, delta i wszystkie dopasowane parametry pozostają stałe.

## Model i zakres sieci

Główny zakres city obejmuje wszystkie aktywne linie i kursy pełnej sieci każdego dnia, bez filtrowania według liczebności obserwacji lub wielkości efektu. Spodziewane liczby z zamrożonych rozkładów: 154/155/154 linie i 10279/10287/10279 kursów dla 06/08/14.10.2026. Dokładne listy i liczby zostaną zapisane w wejściach. Brak aktywności linii w jednym dniu nie jest błędem ani powodem usuwania dnia. Mianownik zasięgu wyznaczamy osobno dla dnia, następnie dni ważymy równo.

Rejestr historyczny batch-017: 27 indywidualnych modeli oraz jawny fallback grupowy dla pozostałych linii. Raport pokazuje udział kursów i zdarzeń według pochodzenia modelu, osobno dla bezpośrednio eksponowanych i pośrednich następców. Nie deklarujemy indywidualnej kalibracji ani walidacji całej aktywnej sieci. Grupy, przypisania i bank calib pozostają niezmienne; nie dopasowujemy nic do valid ani do efektów skanu.

Pomocniczy zakres network27 obejmuje dokładnie linie z lokalnymi modelami historycznego S2. Własny baseline i bank dla uciętych poprzedników zachowują dotychczasową semantykę. Wynik city minus subset nie izoluje tylko liczby linii: obejmuje również zastąpienie uciętych poprzedników rzeczywistą propagacją i różnicę warunku brzegowego. Raportujemy bezpośrednią ekspozycję i utracone ścieżki w obu zakresach.

Silnik fast, gamma=0, u.spatial=independent, min_travel_s=None zgodnie z historycznymi modelami M4. Nie podstawiamy nowego candidate179 ani nie zmieniamy po cichu minimum jazdy. Ujemne rzeczywiste odcinki lub inne naruszenia chronologii mogą wystąpić w historycznym wariancie: raportujemy ich liczby i udział dla całej sieci i źródeł przed interpretacją. Wynik nie jest wtedy dowodem fizycznej wykonalności. Jeśli naruszenia uniemożliwiają interpretację, zatrzymujemy pełne wykonanie i przygotowujemy osobny protokół chronologiczny, z ponowną oceną parametrów; nie przycinamy czasów ani nie wymieniamy modelu pod tym samym run_id.

## Zamrożone źródła i dni

- Calib: `data/processed/calib/m3-a-corridor-v2`, manifest SHA `1405ee98407ee2165efeb33ac2df14c5386dbc78b2bc472c52738a1d0dd5fed9`; dni 05/07/09/12/13.10.2026.
- Ocena: `data/processed/validation/m4-evaluation-inputs-v1`, manifest SHA `5ac134f53fa349e584dc2983774532e904a6c8ebfebb6027ddf8114f710df6ba`; dni 06/08/14.10.2026. To znane dni walidacji, nie nowy hold-out.
- Rejestr: `data/processed/validation/m4-scaleout-v2/registries/batch-017`, manifest SHA `6804a220a712dee4261f3b268056075dab28ea50a7a693c4998bf7f43efc7954`.

Przed wykonaniem weryfikujemy wszystkie pliki manifestów, tożsamość treningu global/groups, lokalne pochodzenie i LOO. Sieci oceny bierzemy z cache migawki oceny, a bank tylko z calib. Nie odbudowujemy sieci z bieżących archiwów GTFS. Tworzymy własną migawkę #33 obejmującą modele, oba zakresy, bank, plany i ekspozycję. Kopie związane są z wcześniej zweryfikowanymi SHA, także podczas zapisu. Migawka scaleout-support nie zastępuje historycznego calib.

## Źródła zakłócenia

Trzy niezależnie raportowane skierowane odcinki i jedno stałe okno rozkładowych odjazdów [07:00,07:30), czyli [25200,27000) s. Granice odpowiadają u.window_s=900. Skok jest dodawany do wspólnego u odcinka: dotyczy wszystkich przejazdów w oknie, nie tylko linii kotwiczącej. Nie jest losowym szokiem pojedynczego autobusu; ten mechanizm należy do osobnego #34.

Reguła doboru bez wyników: dla każdej kotwicy 194, 494, 179 w rozkładzie 06.10 wybieramy odcinek z największą liczbą kursów tej kotwicy w oknie, potem najmniejszą medianą stop_sequence, a remisy rozstrzygamy leksykograficznie po from_stop/to_stop jako tekstach. Otrzymane odcinki utrwalamy i sprawdzamy we wszystkich dniach, bez ponownego wyboru po efektach. Brak ekspozycji oznacza odmowę audytu i jawne nowe wydanie protokołu.

- Kotwica 194: `17546 -> 8328`; każdego dnia 5 bezpośrednio eksponowanych kursów linii 168/194/290, w tym 2 kursy 194.
- Kotwica 494: `18346 -> 8669`; każdego dnia 10 kursów linii 104/151/191/194/494, w tym 2 kursy 494.
- Kotwica 179: `14166 -> 9916`; każdego dnia 13 kursów linii 124/139/179/192/199/469, w tym 5 kursów 179.

Kotwica 179 ma brak przejść międzyliniowych we własnych blokach, lecz jej odcinek jest współdzielony przez inne linie. Dlatego cały scenariusz tego odcinka nie stanowi czystej kontroli bez propagacji między liniami. Oprócz pełnej ekspozycji pokażemy osobno następców bezpośrednio eksponowanych kursów kotwicy; nie przypiszemy im wyłącznej odpowiedzialności, gdy zbiory potomków kilku źródeł się nakładają. Porównania surowych zasięgów trzech odcinków nie dowodzą przewagi jednego miejsca, bo różnią się liczbą ekspozycji i osiągalnych następców.

## Siatka i wspólne losowania

Mnożnik zapasu m: 0,25/0,5/0,75/1/1,25/1,5/1,75/2. Amplituda dodatkowych sekund u A: 0/60/120/300/600. Punkt (m=1,A=0) to historyczny baseline. A=0 jest dopasowaną kontrolą każdego m; dodatkowy identity odtwarza (1,0) z włączoną transformacją zerową. Nie mnożymy całego losowego u ani jego wariancji; skanujemy amplitudę deterministycznego skoku zgodnie z S2.

N=30 na dzień, wspólne seedy bazowe 408 i te same bazowe losowania we wszystkich komórkach danej replikacji: delta, eta, efekt dnia, u oraz losowania banku. Nowe warianty nie wykonują dodatkowych losowań. Lista seedów powstaje istniejącą funkcją replication_seeds i jest archiwizowana. Network27 i city korzystają z losowania na tej samej pełnej sieci oraz zgodnych identyfikatorów, ale bank graniczny i wynik mogą się różnić. Nie zakładamy równości wyników między zakresami.

Łącznie 2 zakresy x 3 odcinki x 3 dni x 30 replikacji = 540 jednostek parowania, każda 40 komórek i identity, czyli 22140 logicznych realizacji. Powtarzające się A=0 pomiędzy źródłami można przechowywać raz tylko przy jawnej mapie pochodzenia; nie są dodatkowymi niezależnymi obserwacjami. Runner powinien zapisywać skalarne metryki wszystkich komórek, ekspozycję i diagnostykę; pełne zdarzenia dla replikacji 0 wszystkich komórek i dni oraz odtwarzalność pozostałych z seedów. Kompletność, skróty i atomowe wznowienie obejmują każdą komórkę. Nie zapisujemy dziesiątek milionów niepotrzebnych kopii zdarzeń bez pomiaru kosztu.

## Metryki i horyzont

Symulujemy pełną dobę GTFS. Miary zasięgu obserwujemy od początku szoku do 23:00; mianownik obejmuje wszystkie kursy z co najmniej jednym planowym przyjazdem w tym przedziale, a nie tylko obserwowane lub osiągalne. Kurs jest dotknięty, gdy maksimum sparowanego przyrostu opóźnienia przyjazdu na jego planowych zdarzeniach w tym horyzoncie wynosi co najmniej 30 s. Próg to praktyczna definicja wielkości, nie test istotności. Pomocniczo obliczamy 10 i 60 s na tych samych danych; nie wybieramy po wynikach korzystniejszego progu.

Zapisujemy liczbę i odsetek dotkniętych kursów, liczbę dotkniętych linii, średni i maksymalny przyrost opóźnienia oraz zasięg ważony kursami w całej sieci. Rozdzielamy bezpośrednio eksponowane kursy, pośrednich następców i pozostałe. Potomków wyznaczamy na grafie konkretnych trip_id i prev_trip w czasie, nie na zagregowanym grafie linii. Raportujemy także liczbę strukturalnie osiągalnych następców i odsetek dotkniętych wśród nich, bez zastępowania głównego mianownika sieciowego. Bezpośrednio eksponowany kurs nie jest ponownie liczony jako pośredni.

Przy nieujemnym szoku i gamma=0 sparowane przyrosty powinny być nieujemne do tolerancji numerycznej; naruszenie jest błędem kontroli. Brak szoku ma dokładnie zerowy efekt względem własnego baseline. Identity jest dokładnie zgodne z baseline m=1. Dodatkowo liczymy rozkład efektywnego zapasu m*L i margines m*L-l_min oraz udział wejść poniżej minimum, bez nazywania m=1 optimum lub bezpieczną granicą.

## Niepewność i interpretacja progu

Dni mają równe wagi. Bootstrapujemy całe sparowane replikacje, wspólnymi indeksami w całej siatce; 1000 losowań, seed 1421, 95% CI Monte Carlo warunkowe na modelu, źródłach i dniach. Brak dnia/wsparcia pozostaje NaN, a nie przeważeniem dostępnych dni. Źródła i zakresy mają osobne krzywe; nie traktujemy komórek siatki ani powtórzonego baseline jako niezależnych próbek.

Raport główny: krzywe odsetka dotkniętych kursów vs m dla każdej A i źródła, mapa m x A, rozdzielenie bezpośrednich i pośrednich efektów, obok rozkład marginesu zapasu. Dodatkowo sąsiednie różnice zasięgu mają CI sparowanego kontrastu. Nie ogłaszamy prawa fazowego ani progu z największego pojedynczego skoku na ośmiopunktowej siatce. Można opisać obszar szybszej zmiany i zaznaczyć m=1. Formalne szukanie punktu zmiany lub zagęszczenie siatki wymaga osobnego, jawnie eksploracyjnego wydania protokołu. Brak ostrego przejścia pozostaje poprawnym wynikiem.

## Kolejność wykonania i kryteria ukończenia

1. Dodać jawne źródło zamrożonych sieci oceny oraz dobór aktywnych linii per dzień. Audyt źródeł i pełnej ekspozycji, oznaczenie model_origin, rozdzielenie banku calib. Bez zmian fitów i historycznych artefaktów.
2. Dodać runner sparowanej siatki z kontrolą dopasowanego baseline, scalarnymi wynikami, CRN i restartem. Wspólne transformacje S1/S2 wykorzystać bez zmiany ich dotychczasowych protokołów.
3. Zweryfikować zerową transformację, pojedynczą zmianę layover, amplitudę u, graf następców, brak propagacji poza graf przy gamma=0, aktywność per dzień, brakujące dni i sparowane CI. Oddzielny mały przykład musi wykazać, że baseline m=1 daje inną interpretację niż baseline przy tym samym m.
4. Audyt strukturalny trzech odcinków, potem smoke N=1 wszystkich dni/zakresów/komórek. Osobne run_id i katalogi smoke. Zmierzyć czas przygotowania, symulacji, metryk i zapisu oraz wykorzystanie dysku; na tej podstawie zapisać koszt N=30 przed pełnym przebiegiem.
5. Sprawdzić diagnostykę historycznej chronologii i spełnienie ograniczeń zasobów. Przy konieczności zmiany modelu, dni, siatki, źródeł lub N zatrzymać pełne uruchomienie i zapisać nowy protokół; nie zmniejszać zakresu po obejrzeniu efektów.
6. Pełny run, audyt wszystkich komórek/SHA/kluczy i wznowienie bez zmiany plików. Wymagane N=30 na dzień, CI, wyniki obu zakresów i wszystkich źródeł, interpretacja także braku progu, instrukcja odtworzenia i aktualizacja dziennika/M5. Dopiero wtedy zamknąć #33.

## Granice i dalsze prace

Pełna aktywna sieć oznacza pokrycie rozkładu, nie pełną indywidualną kalibrację. Wynik jest warunkowy na modelach historycznych, bez interakcji ruchowych, popytu, pojemności i opóźnienia od wymiany pasażerów. Część linii nocnych nie ma bezpośredniej ekspozycji w porannym oknie; pozostają w pełnodobowej sieci i mogą być późnymi następcami. #34 będzie odrębnie badać wiele pojedynczych źródeł i rozkład kaskad; #35 wymaga SimPy dla gamma>0. S6 i rozszerzenie S4/S5 nie wchodzą do tego protokołu. Nowe dane lub nowy model oznaczają nowe wersje wejść i wspólne ponowienie całej siatki z jej baseline.
