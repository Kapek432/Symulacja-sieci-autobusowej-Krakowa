# Eksperymenty M5

`run-scenarios` porównuje baseline z interwencjami na wspólnych seedach. Parametry pochodzą z jawnego zamrożonego rejestru, a rozkład z konkretnego dnia usługi GTFS. Obserwacje ocenianego dnia nie sterują przebiegiem; poprzednik spoza zakresu korzysta z empirycznego banku calib.

## Uruchomienie S1

Konfiguracja `configs/scenarios/s1-layover.yaml` wskazuje migawkę `m3-a-corridor-v2`, rejestr po fitach M4 `m4-scaleout-v2/registries/batch-017`, sześć linii korytarza i trzy dni valid. Wymagane artefakty są lokalne i ignorowane przez Git. Brak plików wymaga odtworzenia ich według dokumentacji M3/M4; klon repozytorium sam ich nie zawiera.

```bash
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage audit
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage all
```

Wznowienie identycznego eksperymentu wymaga `--resume`. Runner sprawdza konfigurację, hashe danych/modeli/kodu i biblioteki. Kompletna partycja obejmuje dzień, replikację i wszystkie warianty. Uszkodzone pliki są odrzucane; przerwany zapis bez manifestu partycji jest zachowywany pod nazwą techniczną i obliczany ponownie. Nie uruchamiać równocześnie dwóch procesów piszących do tego samego katalogu.

```bash
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage all --resume
```

Smoke przygotowujemy jako osobny YAML z `smoke: true`, `replications: 2` i inną nazwą oraz katalogiem wyjściowym. Nie jest to pełny wynik badawczy. Pełny eksperyment wymaga minimum 30 replikacji. Zmiana silnika, dni, modeli albo konfiguracji wymaga nowego katalogu.

## Metryki i raport bez ponownej symulacji

```bash
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage metrics
uv run run-scenarios --scenario configs/scenarios/s1-layover.yaml --output data/processed/scenarios/m5-s1-v1 --stage report
```

Etapy te odczytują kompletne partycje zdarzeń i plany. Nie wymagają ponownego wywołania silnika. `analysis.json` wskazuje bieżącą wersję metryk w `analyses/metrics-<hash>/`; zapisane analizy mają własne manifesty. HTML i PNG trafiają do `reports/metrics-<hash>/`. Zmiana kodu raportowania może utworzyć nową analizę, zachowując zdarzenia i stare wyniki. Protokół raportowania musi odpowiadać protokołowi symulacji.

## Definicje i ograniczenia

- Efekt = scenariusz minus wskazana referencja (domyślnie baseline; w S3 także kontrola przebudowy obiegów). Dla opóźnienia, sigma_e i oczekiwania wartość ujemna oznacza obniżenie miary; dla pochłaniania dodatnia oznacza większą redukcję opóźnienia między końcem a następnym startem.
- Mediana i p90 dotyczą opóźnień zdarzeń w ustalonym oknie czasu rozkładowego. `sigma_e` to odchylenie standardowe błędu odstępu między sąsiadami rozkładowymi zgodnie z definicją M4, z filtrem odstępów i osobnymi przedziałami pozycji na trasie.
- Czas oczekiwania `W = E[h²]/(2E[h])` wykorzystuje odstępy rzeczywistych przyjazdów w grupach linia/kierunek/przystanek, także po wyprzedzaniu. Oba końce odstępu muszą być we wspólnym oknie analizy. Jest to przybliżenie dla losowo przychodzących pasażerów, bez ograniczeń pojemności i bez planowania przyjścia według rozkładu. Połączenie odstępów grup oznacza ważenie długością objętych odstępów, nie popytem pasażerskim. Nie uwzględniamy oczekiwania przed pierwszym i po ostatnim przyjeździe okna.
- Metryki pętli obejmują pełną dobę usługi (pozostałe miary korzystają z ustawionego okna analizy). Pochłanianie na pętli = opóźnienie końca poprzednika minus opóźnienie odjazdu następnego kursu. Korelacja przenoszenia używa par poprzedników planu danego wariantu obecnych w zakresie; przejścia spoza zakresu mają diagnostykę zapasu, lecz nie są traktowane jako pełne symulowane pary.
- Miara zależności linii to korelacja średnich reszt przyrostów opóźnienia w oknach na wspólnych skierowanych odcinkach. Centrowanie jest wykonywane osobno dla realizacji i linii/odcinka. Nie jest to estymacja przyczynowego kierunku kontagionu.
- Najpierw liczymy miary dnia/replikacji/wariantu, następnie równo ważymy dni w replikacji. Bootstrap losuje całe sparowane replikacje. CI Monte Carlo opisuje niepewność średniego efektu symulacji warunkowo na modelu i wybranych dniach; nie obejmuje niepewności fitu ani reprezentatywności dni. Brak danych lub zerowa wariancja korelacji ma jawny status. Brak choćby jednego wymaganego dnia nie jest usuwany przez zmianę wag.

S1 skaluje efektywny zapas na kwalifikowanych przejściach do kursów wskazanych linii. Mnożnik 1 jest kontrolą tożsamości. Brak poprzednika, niefinitywna lub ujemna przerwa pozostają bez zmian. Nie przebudowujemy rozkładu ani obiegów. Sekundy zmienionego zapasu nie są kosztem floty i nie dowodzą wykonalności operacyjnej.

CRN jest dokładne dla S1: te same tablice szumu i te same losowania banku. Dla nadpisań liczbowych parametrów zachowujemy bazowe losowania istniejącego `draw_noise`; zrealizowane wartości zmieniają się wraz ze skalą lub korelacją. Nadpisania drift/eta/loop dotyczą też rozstrzygniętych warstw per linia, wspólne parametry pozostają globalne. Nadpisania parametrów nie obsługują zmiany topologii, rozkładu, `eta.df` ani struktury okien; osobny mechanizm S3 opisany poniżej obsługuje zmianę liczby kursów przy zachowanej siatce `u`. Fast wymaga gamma=0; dodatnie gamma wymaga SimPy.

## Nowe dane i nowa kalibracja

Nowe dni można najpierw ocenić przez mechanizm refresh M4 bez zmiany modelu. Sam napływ danych nie uruchamia fitu i nie nadpisuje wcześniejszego podziału calib/valid.

Nowa kalibracja oznacza nową tożsamość treningu, rejestr i walidację. Kopiujemy YAML scenariusza, wskazujemy zgodną nową migawkę/rejestr/dni oraz nowy katalog i ponawiamy baseline i interwencje razem. Nie porównujemy baseline starego modelu ze scenariuszem nowego. Dotychczasowy runner, metryki i konfiguracje interwencji pozostają do ponownego użycia.

## S2 — lokalne zakłócenie korytarza i szerszej sieci

`configs/scenarios/s2-corridor.yaml` obejmuje sześć linii i odcinek Konopnickiej (10560) → Jubilat (11248). `configs/scenarios/s2-network27.yaml` obejmuje 27 linii z indywidualnymi modelami M4 i odcinek Muzeum Narodowe (12940) → Jubilat (12967). Zakres 27 linii jest dużym skalibrowanym podzbiorem, nie pełną siecią Krakowa. Wyboru odcinków dokonano na GTFS dnia calib 05.10 według liczby obsługujących linii i przejazdów: odpowiednio pięć i 14 linii w całej dobie. Ekspozycję w konkretnym oknie wyznacza się osobno; nie każda z tych linii musi przejeżdżać wtedy przez odcinek.

Każdy YAML ma baseline, kontrolę zerową `identity` oraz warianty `plus120` i `plus300`. Do wspólnego składnika `u` dodaje się odpowiednio 0/120/300 s na wybranym skierowanym odcinku w oknie 07:00–07:30 czasu usługi GTFS. Przynależność do okna zależy od rozkładowego odjazdu z początku odcinka, zgodnie z istniejącym modelem M3; nie jest to model korka reagującego na rzeczywisty czas wjazdu. Końce okna muszą pasować do siatki `u.window_s`; końcowa granica jest wyłączona. Efekt dotyczy każdego przejazdu tego odcinka w oknie, nie każdego dalszego odcinka trasy.

```bash
uv run run-scenarios --scenario configs/scenarios/s2-corridor.yaml --output data/processed/scenarios/m5-s2-corridor-v1 --stage all
uv run run-scenarios --scenario configs/scenarios/s2-network27.yaml --output data/processed/scenarios/m5-s2-network27-v1 --stage all
```

Oba eksperymenty używają zamrożonych wejść M4, dni 06/08/14.10.2026, po 30 replikacji na dzień i tych samych seedów wariantów. Nie zmieniają dopasowanych parametrów. Skok jest deterministycznie dodawany do kopii `u`; wszystkie pozostałe szumy oraz losowania banku pozostają wspólne. Identyfikatory odcinków w YAML są parami identyfikatorów przystanków, nie niestabilnymi numerami wierszy `seg_id`.

`u.spatial=independent` oznacza niezależne bazowe procesy na różnych odcinkach. Wymuszony skok jest wspólną przyczyną dla autobusów przejeżdżających przez ten sam odcinek, ale nie generuje automatycznie fali na sąsiednich ulicach. Przy gamma=0 dalsze skutki biegną przez pozostałe przystanki dotkniętych kursów i ich następców w blokach. Powiązania przez kursy spoza wybranego zakresu są ucięte: bank calib zastępuje taki warunek brzegowy i nie przenosi interwencji z niewłączonego kursu. Wyniku podzbioru nie należy przedstawiać jako pełnego zasięgu miejskiego.

### Miary zasięgu i wygasania

Dodatkowe miary powstają z różnicy zdarzenie po zdarzeniu scenariusz minus baseline w jednej replikacji. Liczby i odsetki są wynikiem symulacji na ustalonym modelu, nie liczbą empirycznie potwierdzonych poszkodowanych kursów.

- `affected_courses`: kursy z maksymalnym przyrostem opóźnienia przyjazdu ≥30 s w przedziale od początku zakłócenia do 23:00. Mianownik `affected_fraction` obejmuje kursy z co najmniej jednym zdarzeniem w tym przedziale. `affected_lines` liczy unikalne linie tych kursów.
- `direct_affected_courses`: dotknięte kursy przejeżdżające odcinek w oknie. `indirect_affected_courses`: dotknięci następcy w symulowanym grafie bloków, bez własnego przejazdu odcinka w oknie. `other_affected_courses` pozostawia osobną kategorię dla skutków poza tym grafem; przy użytym gamma=0 oczekiwane jest zero.
- `mean_extra_s` i `max_extra_s`: odpowiednio średni i maksymalny przyrost opóźnienia na wszystkich zdarzeniach ustalonego zakresu i horyzontu. Średnia jest ważona zdarzeniami, nie pasażerami ani długością kursu.
- `block_spread_courses`: macierz linia bezpośredniej ekspozycji × linia docelowa; komórka liczy dotknięte kursy docelowe osiągalne od eksponowanych kursów danej linii w blokach. Zbiory różnych źródeł mogą się nakładać. To opis strukturalnego zasięgu wymuszenia w modelu, nie identyfikacja przyczynowej siły przenoszenia między liniami z danych obserwowanych.

Powrót jest oceniany w kursach bezpośrednio eksponowanych i ich symulowanych następcach, osobno dla całego zakresu i linii. W kolejnych 15-minutowych oknach od końca interwencji liczymy średni przyrost opóźnienia zdarzeń; okno musi zawierać minimum 10 zdarzeń. `recovery_time_s` oznacza początek pierwszej serii trzech kolejnych obserwowanych okien ze średnim przyrostem ≤10 s, po ostatnim obserwowanym przekroczeniu 10 s. Późniejszy nawrót unieważnia wcześniejszą serię, a brakujące okno przerywa ciąg. Czas jest wyrażony w sekundach od 07:30. Przebieg identyczny z baseline ma czas 0; linia poza grafem ekspozycji ma status `not_exposed`.

Jeśli nie uda się potwierdzić takiej serii przed końcem pełnych okien horyzontu, czas ma NaN i status `right_censored`, zamiast zera lub deklaracji powrotu. `recovery_censored` zapisuje wskaźnik cenzury, a `recovery_restricted_s` podstawia czas do końca horyzontu — to wielkość ograniczona horyzontem, nie estymacja rzeczywistego późniejszego powrotu. Brak liczebności do potwierdzenia powrotu również oznacza brak potwierdzenia; zanik obserwowanych kursów nie dowodzi zaniku skutków.

Bootstrap obejmuje całe sparowane replikacje z równymi wagami dni, tak jak w S1. CI dla rzeczywistego czasu powrotu jest niezdefiniowane, gdy wymagana replikacja/dzień ma czas cenzurowany lub brak ekspozycji; nie usuwamy tych przypadków, by otrzymać węższy przedział. Osobno raportujemy odsetek cenzury i czas ograniczony horyzontem.

### Artefakty S2

Runner archiwizuje współrzędne przystanków i plan w partycji wejść oraz ekspozycję w `exposure.parquet` każdej pary. Analiza dodaje `impact-profiles.parquet`, skalary zasięgu i macierz bloków do tabel metryk. Raport zawiera `shock-map.png` (lokalny GTFS, bez zewnętrznych kafelków) oraz `shock-recovery.png`. Przed rysowaniem mapa sprawdza nie tylko integralność bieżącej migawki, lecz również zgodność jej SHA z wejściem zapisanym w analizie. Dotychczasowe protokoły S1 zachowują format bez nowych pustych pól; rygor sprawdzania kodu przy wznowieniu nadal obowiązuje.

## S3 — częstotliwość i wykonalne obiegi (#31)

`configs/scenarios/s3-frequency.yaml` obejmuje sześć linii, a `s3-frequency-network27.yaml` — 27 linii z parametrami M4. W obu zmieniamy tylko 179, oba kierunki, odjazdy 05:00–23:00 w sekundach usługi GTFS. Grupujemy po linii, kierunku i pełnej sekwencji przystanków. Wariant `fewer` usuwa co czwarty kurs wewnętrzny grupy, zachowując skrajne kursy okna; `more` dodaje kurs w połowie co czwartej dodatniej przerwy, z geometrią wcześniejszego kursu i jednakowym przesunięciem wszystkich czasów. Raport podaje rzeczywistą zmianę liczebności, zamiast zakładać dokładne ±25%.

```bash
uv run run-scenarios --scenario configs/scenarios/s3-frequency.yaml --output data/processed/scenarios/m5-s3-corridor-v1 --stage audit
uv run run-scenarios --scenario configs/scenarios/s3-frequency.yaml --output data/processed/scenarios/m5-s3-corridor-v1 --stage all
uv run run-scenarios --scenario configs/scenarios/s3-frequency-network27.yaml --output data/processed/scenarios/m5-s3-network27-v1 --stage all
```

`baseline` zachowuje oryginalny GTFS. `reblock_control` zachowuje rozkład i przebudowuje obiegi. `fewer` i `more` zmieniają rozkład i przebudowują te same oryginalne bloki. Główne efekty częstotliwości liczymy wobec `reblock_control`; tabela `reference=baseline` pokazuje efekt całkowity i wpływ samego przeplanowania. Przebudowa nie jest kontrolą tożsamości i może zmienić trajektorie nawet bez zmiany rozkładu.

Dotknięty zbiór wyznaczamy przed usuwaniem: wszystkie kursy wszystkich oryginalnych bloków zawierających linię interwencji, także innych linii. Audyt odrzuca zakres, który nie obejmuje całego tego zbioru. Chronologiczny algorytm wybiera najpóźniej gotowy pojazd kończący na dokładnie tym samym terminalu, z co najmniej 360 s obrotu; w przeciwnym razie tworzy nowy blok. Nie zakłada przejazdów technicznych. Liczba bloków jest kosztem tego algorytmu, nie minimalną flotą, a szczyt jednocześnie trwających kursów nie obejmuje obrotów i dojazdów. Suma zajęcia bloków obejmuje przerwy pomiędzy pierwszym i ostatnim kursem w danym zakresie, bez dojazdów z zajezdni. Statystyki obejmują całą dobę rozkładową, choć sama interwencja ma ograniczone okno.

S3 losuje szum raz na oryginalnej pełnej sieci. Zachowane kursy otrzymują tę samą `delta` po `trip_id` i `eta` po `(trip_id, stop_sequence)`. Nowe kursy mają niezależne stabilne strumienie SHA-256 z lokalnymi parametrami modelu; nie kopiują szumu wzorca. Efekt dnia i tablica `u` pozostają wspólne. Przesunięty odjazd może trafić do innego okna `u`; przekroczenie horyzontu oryginalnej sieci jest odrzucane. Czasy GTFS ponad 24:00 pozostają sekundami usługi, bez zawijania do początku doby. W S3 nie łączymy zmiany częstotliwości z szokiem S2 ani nadpisaniem parametrów S1.

Każdy wariant ma własny plan w `partitions/inputs/plans/<dzień>/<wariant>.parquet`. Metryki wymagają kompletu zdarzeń względem tego planu; różne warianty mogą mieć różne klucze i liczby zdarzeń. `lineage/`, `audit/` i `resources/` archiwizują pochodzenie, obiegi i zasoby. Plany i tabele są objęte fingerprintem uruchomienia i SHA migawki. Wznowienie i raport odrzucają zmienione pliki. Raport dodaje `resources.csv`, `frequency-headways.png` i `frequency-blocks.png`; CSV podaje wyniki osobno dla każdego dnia, wariantu, linii i całego zakresu.

Warianty korzystają z tych samych zamrożonych modeli, dni i sparowanych seedów; porównania wymagają ponowienia całego kompletu po nowej kalibracji. CI ma tę samą warunkową interpretację Monte Carlo co S1/S2. Gamma=0 nie przewiduje wpływu liczby autobusów na korki. Bez modelu popytu, pojemności i wymiany pasażerów nie interpretujemy różnicy W jako prognozy rzeczywistego zachowania pasażerów ani zmiany czasu obsługi. Nie wyliczamy kosztów pieniężnych, kierowców czy pracy zajezdni.

## S4/S5 - holding i selektywny priorytet (#32)

Protokoły `s4-holding-{reference,candidate}.yaml` i `s5-priority-{reference,candidate}.yaml` wykonują oddzielne eksperymenty na 179 w obu kierunkach. `reference` pochodzi z `configs/experiments/179_20261027/baseline.yaml`, a `candidate` z `fitted.yaml`. Są to dwa zamrożone konteksty wariantu chronologicznego (minimum jazdy 1 s, gamma=0), bez zmiany aktywnego rejestru modeli. Kandydat nie jest tutaj uznawany za empirycznie lepszy model. Cztery dni oceny 06/08/14/26.10.2026 były już dostępne podczas wcześniejszej walidacji; nie są nowym hold-outem. Bank brzegowy pochodzi wyłącznie z 11 dni calib. Loader sprawdza oba manifesty, rodzica oceny, SHA modelu i deklarowane pochodzenie jego treningu; kandydat musi mieć zgodne pochodzenie. Kopie archiwalne są związane z tymi samymi SHA, także gdy plik zmieni się po przygotowaniu danych.

S4 kontroluje Jubilat: słupek `11248` w kierunku `0` i `12967` w kierunku `1`. Rozkładowe odjazdy [05:00,23:00) wyznaczają ekspozycję. Dla gotowości R równej rzeczywistemu przyjazdowi plus planowy postój cel H jest dodatnim rozkładowym odstępem do poprzedniego kursu na tym samym słupku. P to ostatni rzeczywiście zakończony odjazd znany w R. Dodatkowy postój wynosi `min(cap, max(0, H-(R-P)))`, z cap=0/30/60/120 s. Brak poprzednika, remis rozkładowy lub terminal daje pominięcie z zapisaną przyczyną. Każda decyzja jest jednorazowa; historia odjazdów aktualizuje się dopiero po zakończeniu postoju. Model dopuszcza wyprzedzanie i nie symuluje kolejki do stanowiska. Wielokrotna wizyta w tym samym punkcie w obrębie jednego kursu jest odrzucana.

Nowy silnik `operational` zapisuje osobno przyjazdy i odjazdy. Zdarzenia o równych czasach mają kolejność odjazd, przyjazd, gotowość, następnie identyfikator kursu i sekwencja przystanku. Dzięki temu zakończony odjazd dokładnie w R jest znany przy decyzji. Przejście między kursami używa ostatniego przyjazdu poprzednika i reguły pętli. Przy dodatnim postoju na pierwszym przystanku początek kursu nie może poprzedzać dostępności pojazdu; zachowujemy cały planowy postój, więc faktyczny odjazd może przekroczyć minimum pętli. Dla zerowego postoju początkowego i wyłączonej polityki zachowana jest zgodność z dotychczasową chronologią SimPy.

S5 skaluje podpisane eta mnożnikiem q=1/0,75/0,5 tylko na odcinkach `10560 -> 11248` (kierunek `0`) i `12940 -> 12967` (kierunek `1`), według rozkładowych odjazdów [05:00,23:00). Zmniejszenie skali o połowę oznacza czterokrotnie mniejszą wariancję, o ile ta istnieje, i nie jest założeniem oszczędności średniego czasu jazdy. Pozostałe odcinki, efekt dnia, delta, u, dryf, df, gamma, rozkład i bloki pozostają wspólne. Eta ma oba znaki; przycięcie do minimum jazdy może powodować zmianę średniej. To analiza warunkowa przyjętej regularności, bez estymacji rzeczywistego efektu buspasa lub sygnalizacji.

Główne regiony obejmują trzy następne przystanki za kontrolą, osobno dla obu kierunków. Utrwalono je przed symulacją, wraz z krótszymi wzorcami i liczbą dostępnych pozycji. Dodatkowo liczymy cały kierunek, punkt kontroli i pełną trasę. W opiera się na rzeczywistych przyjazdach i kompletnych odstępach w [05:00,23:00); postój na danym słupku nie przesuwa jego przyjazdu wstecz. Raport zapisuje wsparcie i czas pokrycia. Pełny plan służy kontroli kompletności i metrykom pętli. Koszty S4 obejmują wizyty, aktywne decyzje, sumę/medianę/p90 postoju na kurs (także zera), czas kursu od pierwszego odjazdu do ostatniego przyjazdu i opóźnienie startów następców. S5 zapisuje faktyczne czasy jazdy i częstość osiągnięcia minimum, osobno na masce i poza nią.

Każdy kontekst ma 30 sparowanych replikacji na dzień, cztery dni i własny baseline. Seedy bazowe: 406 dla S4 i 407 dla S5; bootstrap: seed 1421, 1000 losowań, 95% CI. Bootstrapuje się całe sparowane replikacje po równym uśrednieniu dni. Brak dnia lub wsparcia zachowuje NaN, także na wykresach. Nie łączymy modeli w jeden CI; jednakowe seedy między modelami nie gwarantują tych samych losowań przy różnym df. CI opisuje wyłącznie niepewność Monte Carlo na ustalonym modelu i dniach. Nie obejmuje błędu kalibracji, doboru dni, popytu, pojemności ani kongestii; gamma=0 nie modeluje sprzężenia ruchowego.

### Uruchomienie i aktualizacja S4/S5

```bash
uv run run-scenarios --scenario configs/scenarios/s4-holding-reference.yaml --output data/processed/scenarios/m5-s4-reference-v1 --stage audit
uv run run-scenarios --scenario configs/scenarios/s4-holding-reference.yaml --output data/processed/scenarios/m5-s4-reference-v1 --stage all
uv run run-scenarios --scenario configs/scenarios/s4-holding-candidate.yaml --output data/processed/scenarios/m5-s4-candidate-v1 --stage all
uv run run-scenarios --scenario configs/scenarios/s5-priority-reference.yaml --output data/processed/scenarios/m5-s5-reference-v1 --stage all
uv run run-scenarios --scenario configs/scenarios/s5-priority-candidate.yaml --output data/processed/scenarios/m5-s5-candidate-v1 --stage all
```

Audyt nie wykonuje symulacji. `--resume` wznawia zgodne uruchomienie i odmawia wznowienia po zmianie kodu, źródeł lub polityki. Wyniki obejmują `partitions/inputs` z kopiami modelu, manifestów, sieci i masek; każda para ma `events.parquet`, `holding.parquet` i `chronology.parquet`. `analyses/<id>/summary.parquet` i CSV zawierają pełną siatkę regionów, wsparcie i CI. `reports/<id>/index.html`, `operational-sensitivity.png` oraz `operational-cost.png` pokazują wrażliwość i koszt. Lokalne `checks.json` zapisuje kontrolę wszystkich partycji, kluczy, chronologii, kontroli zerowych i wznowienia. Dane pozostają poza Gitem.

Po nowych danych lub nowej kalibracji zachowujemy kod, a tworzymy nowe niezmienne migawki calib/oceny oraz wersję protokołu z nowymi SHA i osobnym katalogiem wyników. Ponownie wykonujemy audyt, smoke i cały komplet baseline/wariantów dla obu kontekstów, bez mieszania starych replikacji z nowymi. Zmianę zestawu dni należy jawnie opisać. Nie trzeba implementować scenariuszy od początku; trzeba przeliczyć wyniki zależne od zmienionych wejść.

## Siatka zapasu i amplitudy #33

Dedykowany runner `uv run -m krakbus.scenarios.threshold_runner` korzysta z [protokołu](../experiments/M5_33_PROTOKOL.md) i [instrukcji uruchomienia](../experiments/M5_33_URUCHOMIENIE.md). Kontrola zakłócenia ma ten sam mnożnik zapasu co badany wariant; kontrasty reserve i total są zapisane osobno. City obejmuje aktywne linie per dzień, z jawnym pochodzeniem modeli, a network27 jest porównaniem pomocniczym. [Diagnostyczny smoke](../results/M5_33_SMOKE.md) wykazał naruszenia chronologii historycznego wariantu; przed pełnym N=30 wymagany jest nowy projekt kontekstu chronologicznego i ocena baseline. Nie zmienia to historycznych protokołów S1-S5.

## Baseline chronologiczny C1 sieci

`uv run -m krakbus.scenarios.chronology_baseline` wykonuje osobną ocenę bez zakłócenia i bez mnożnika zapasu. [Protokół](../experiments/M5_33_BASELINE_CHRONO.md) oraz [wyniki i odtworzenie](../results/M5_33_BASELINE_CHRONO.md) opisują minimum jazdy 1 s, dostępność pojazdu, bank calib i wspólne porównanie z historycznym modelem. `run_chronological` wymaga zgodności layover_in_s z oryginalnym rozkładem i nie służy do algebraicznego mnożenia L. Rejestr i historyczne wyniki pozostają zachowane.

Opcjonalny argument `not_before_schedule=True` ogranicza początkowe opóźnienie każdego wybranego kursu od dołu zerem, po uwzględnieniu dostępności poprzednika i minimum obrotu. Przesuwa to cały kurs i może wpłynąć na dalszy obieg. Regułę sprawdzono w osobnej [ocenie 301 na wspólnej próbie GPS/DES](../results/STARTY_301.md). Domyślna wartość False odpowiada dotychczasowym przebiegom.

## Rzeczywista rezerwa C2

[Protokół C2](../experiments/M5_33_ROZKLAD_C2.md) zmienia godziny kursów w stałych obiegach, skalując wyłącznie rezerwę ponad minimum obrotu i pierwszy postój. Kontrola m=1 normalizuje za krótkie przerwy; nie jest tożsama z GTFS/C1. Audyt uruchamia moduł krakbus.scenarios.reserve_audit z parametrami --design i --output, opcjonalnie --resume. Nie wykonuje skanu szoku. [Wyniki 24 planów](../results/M5_33_ROZKLAD_C2.md) pokazują koszt i silną zmianę godzin oferty, którą trzeba uwzględnić przed pełnym #33.

## Sparowany smoke C2 z szokiem

Moduł krakbus.scenarios.reserve_smoke przyjmuje --design i --output, opcjonalnie --resume. Uruchamia wyłącznie N=1/dzień, A=0/300 s, oba zakresy i wszystkie mnożniki, z jednym wspólnym polem losowym na maksymalnym horyzoncie. Dawka jest liczona według nowych godzin, kohorta według oryginalnych; kontrasty clock obejmują także przesunięcie planu. [Protokół](../experiments/M5_33_C2_SMOKE.md), [wyniki i odtworzenie](../results/M5_33_C2_SMOKE.md). Smoke nie przechodzi automatycznie do N=30 i nie izoluje pochłaniania przy zmiennym zbiorze źródeł.

## C3 - stałe źródła i wymuszenia

Moduł krakbus.scenarios.fixed_source_runner przyjmuje --design i --output, opcjonalnie --resume. Wykonuje N=3/dzień, A=0/300 s, źródła wybrane w C2 m=1 i zamrożone przyrosty na zdarzeniach. Techniczna korekta eta zachowuje przyrosty, delta i bank reszt; nie jest nową kalibracją. Wymaga utrwalonej referencji C2 opisanej w [protokole](../experiments/M5_33_STALE_ZRODLA.md). [Wyniki i odtworzenie](../results/M5_33_STALE_ZRODLA.md) zawierają osobną interpretację warunkową, koszt planu i otwarty zakres pełnego #33.

## C4 - pełny skan #33

Pełne N=30 wykonuje krakbus.scenarios.full_fixed_runner z --design i --output, opcjonalnie --resume. Pierwsze trzy replikacje wszystkich dni/źródeł/zakresów są bramką zgodności z utrwalonym C3; --gate-only kończy wyłącznie na niej. Pozostałe replikacje startują dopiero po bramce. Osobny krakbus.scenarios.full_fixed_report --output sprawdza kompletność i zapisuje CI, jednoczesne pasma różnic, granice empiryczne, pochodzenie parametrów i wykresy. [Protokół](../experiments/M5_33_PELNY_C4.md), [wyniki i odtworzenie](../results/M5_33_PELNY_C4.md).

Skan zamraża zdarzenia źródłowe i przyrosty kontroli m=1, używając wspólnej rekursji macierzowej tych samych równań co C3. Wymaga wskazanej w protokole referencji C3 z SHA. Pełny wynik potwierdza verification.json i komplet partycji, nie gate.json. Nowe dni/model wymagają nowej tożsamości protokołu i ponowienia siatki wraz z baseline; niczego nie dopasowujemy do wyników scenariuszy.

## #34 - pojedyncze źródła i kaskady

Konfiguracja scenarios.cascades w configs/config.yaml ustala populację, źródła, rezerwy, dawkę, progi i warunki ogona. Moduł krakbus.scenarios.cascade_runner obsługuje --mode audit/smoke/full, --output i --resume; full wymaga --smoke-reference z tym samym kodem i źródłami. Audyt zapisuje pełne panele po 100 kursów, smoke korzysta z ich pierwszych 10 i N=1, full z 100 i N=30. Wymuszenia i delta są pobierane z zamrożonego C4, bez nowego fitu ani losowania tła po obejrzeniu wyników.

Osobny krakbus.scenarios.cascade_report --output sprawdza kompletność, liczy skrzyżowany bootstrap źródeł i wspólnych replikacji oraz zapisuje rozkłady, ogon i wykresy. N=1 nie ma naukowych CI, a brak wsparcia ogona daje jawny status. S dotyczy całej dostępnej ścieżki; boundary_limited nie oznacza potwierdzonego wygaszenia poza historią. [Protokół](../experiments/M5_34_PROTOKOL.md), [wyniki i polecenia odtworzenia](../results/M5_34_KASKADY.md).

## #35 - interakcje gamma i odstępy w SimPy

Sekcja scenarios.bunching w configs/config.yaml definiuje siatkę gamma, panele, stałą kohortę odstępów, N i jawną granicę zastosowania modelu. Osobny chronologiczny silnik SimPy zachowuje zgodność zegara, pełny postój, minimum jazdy oraz dostępność poprzednika. Przy gamma=0 jest sprawdzany względem C1; nie zastępuje historycznego silnika M3 i nie promuje nowych parametrów.

```bash
uv run -m krakbus.scenarios.bunching_runner --mode audit --output data/processed/scenarios/m5-bunching-audit-v1
uv run -m krakbus.scenarios.bunching_runner --mode smoke --output data/processed/scenarios/m5-bunching-smoke-v6
uv run -m krakbus.scenarios.bunching_report --output data/processed/scenarios/m5-bunching-smoke-v6
uv run -m krakbus.scenarios.bunching_runner --mode full --output data/processed/scenarios/m5-bunching-full-v2 --smoke-reference data/processed/scenarios/m5-bunching-smoke-v6
uv run -m krakbus.scenarios.bunching_report --output data/processed/scenarios/m5-bunching-full-v2
```

Istniejący przebieg runnera wymaga --resume i identycznej tożsamości kodu, protokołu, konfiguracji i źródeł. Nowe dane lub parametry oznaczają nowy projekt i katalog oraz ponowienie baseline/smoke/pełnej siatki, nie dopisywanie dni do historycznej tabeli. Raport zapisuje summary.csv, paired.csv, coverage.csv, kontrolę checks.json oraz wykresy PNG/PDF i schematyczny pokaz Mareya GIF z jednym zegarem. Dane i trajektorie pozostają w data/.

Miary są liczone w stałych grupach linia/kierunek/przystanek/przedział planowej pory dnia. scope=stop rozszerza mechanizm interakcji, nie miesza ofert linii w mianowniku odstępów. W wariancie korytarza historia obejmuje wyłącznie sześć linii, a w panelu dense wyłącznie 179. Udział bliskich par nie jest prognozą liczby pasażerów ani bezpośrednią oceną korków.

Przekroczenie opóźnienia 86400 s odrzuca całą realizację bez obcinania zegara. Raport zachowuje takie komórki i podaje ich częstość; jeśli choć jedna realizacja wariantu jest nieważna, jego średnie odstępów i CI pozostają NaN. Nie liczymy ich tylko z poprawnej części próby. Granica domeny jest decyzją inżynierską, nie krytyczną wartością gamma. [Protokół z jawną historią rewizji smoke](../experiments/M5_35_PROTOKOL.md), [wyniki](../results/M5_35_ZBIJANIE.md).

## Ilustracje do materiałów

Zbiór [punktów do późniejszego materiału na spotkanie](../materialy/PUNKTY_DO_SPOTKANIA.md) można rozszerzać wraz z kolejnymi wynikami. Nie jest konspektem wystąpienia ani ustaloną agendą. Tytuły wykresów opisują zjawisko i parametry, bez numerów zadań GitHuba.

```bash
uv run python tools/reports/render_m5_figures.py
# Inny katalog wyjściowy:
uv run python tools/reports/render_m5_figures.py --output /tmp/m5-figures
```

Polecenie sprawdza manifesty ukończonych eksperymentów oraz migawki tabel analiz i renderuje figury z istniejących wyników. Nie uruchamia ponownie symulacji ani nie nadpisuje historycznych run.json, checks.json i tabel. Korzysta z m5-cascades-full-v1 i m5-bunching-full-v2 oraz kopii figur rezerwy i trajektorii. Zapisuje osobny sources.json z SHA źródeł, kodu renderowania i wynikowych grafik. Zmiana tytułów z 04.11.2026 jest korektą prezentacji; historyczne hashe kodu eksperymentów pozostają zachowane i nie powinny być zastępowane nowymi hashami renderera. Pełny runner/raport nadal wymaga własnej zgodnej tożsamości i nie służy do aktualizacji samej prezentacji starych wyników.
