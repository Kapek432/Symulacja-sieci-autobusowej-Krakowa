# M3 — kalibracja, warstwy i zamrożona walidacja

Etap A przygotowuje split, samowystarczalną migawkę i wektor statystyk S. Etap B dodaje skale, wagi i lokalny fit pilota w Optunie; cały pipeline M3 jest ukończony. Aktualne warstwy i prognozy opisano w końcowej sekcji oraz WYNIKI_M3; wcześniejsze sekcje zachowują historię eksperymentów.

## Pierwsze przygotowanie

M4 dodaje niezależną ocenę zamrożonego modelu. Kontrola danych i pochodzenia przed uruchomieniem porównań:

```bash
uv run validate-model --snapshot data/processed/calib/m3-a-corridor-v2 \
  --registry configs/calib --output data/processed/validation/m4-audit-v1 --stage audit
```

Polecenie zapisuje manifest oraz zweryfikowane wejścia w niezmiennej partycji `audit`. Wznowienie wymaga `--resume` i zgodnych hashy danych, modeli, konfiguracji oraz kodu. Zmiana protokołu wymaga nowego katalogu. Sam audit nie wykonuje fitu ani oceny jakości modelu. Dane valid nie trafiają do banku warunków brzegowych.

### Przygotowanie M3

```bash
uv run prepare-calibration
uv run prepare-calibration --freeze --snapshot m3-a-corridor-v2
uv run prepare-calibration --verify-snapshot m3-a-corridor-v2
```

Pierwsza komenda jest podglądem: niczego nie zapisuje. Wymaga `build-events`, kompletnych events/chains i manifestu. Do M3 kwalifikują się wyłącznie pełne dni robocze spoza listy specjalnej. Provisional nie jest trwale wykluczany.

Zamrożenie zapisuje niezmienną wersję `configs/calib/splits/<split_id>.yaml` oraz pełną aktywną kopię `configs/days_split.yaml`. Obecny split: calib 05/07/09/12/13.10.2026, valid 06/08/14.10.2026. Pokolenie 20261010 ma tylko jeden dzień calib, bez osobnego valid. Dane były eksplorowane w M1; nie jest to nigdy wcześniej nieoglądany hold-out.

Migawka pod `data/processed/calib/<id>/` zawiera kopie events/chains wybranych dni, Network dni calib, plan, kanoniczne obserwacje, wsparcie odcinków i pętli, dobre obserwowane końce kursów dla boundary, konfiguracje i S. `snapshot.json` przypina split, fingerprinty pipeline, SHA wejść i przygotowanych plików oraz SHA kodu. Dane valid są kontrolowane/kopiowane, ale nie służą do liczenia S ani wyboru cech.

Weryfikacja starej migawki i odczyt przez `load_support`/`load_network` używają wyłącznie jej kopii. Zmiana aktywnego splitu lub źródeł nie unieważnia starego eksperymentu. Ponowne **przygotowanie** pod tym samym ID wymaga identycznych wejść i kodu; zmiana wymaga nowego ID. Przerwany zapis nie publikuje niepełnego katalogu eksperymentu.

## Gdy przyjdą kolejne dni

Po wgraniu danych:

```bash
uv run build-events
uv run prepare-calibration --dry-run
```

Podgląd pokazuje nowe valid, aktualne calib, pokolenia GTFS i dni poza próbą. Dotyczy to także przejścia provisional → complete. Następnie wybierz jedną z dwóch ścieżek, zanim zapiszesz nowe role.

**Dodatkowa walidacja, bez ponownego fitu:**

```bash
uv run prepare-calibration --refresh --dry-run
uv run prepare-calibration --refresh --snapshot validation-inputs-v2
```

Calib pozostaje bez zmian. Powstaje potomna wersja splitu i nowa migawka wejść. W etapie B będzie można ocenić na nowych valid wcześniej dopasowane parametry; samo `--refresh` nie uruchamia takiej oceny ani optymalizacji.

**Nowa kalibracja na większej próbie:** wskaż nowe daty, które nie były jeszcze zapisane jako valid, np. po uzyskaniu pełnych danych 15 października:

```bash
uv run prepare-calibration --extend-calib 2026-10-15 --dry-run
uv run prepare-calibration --extend-calib 2026-10-15 --snapshot fit-inputs-v2
```

Rozszerzenie tworzy dziecko dotychczasowej wersji i nowy eksperyment. Całe wcześniej zapisane valid pozostaje chronione, konserwatywnie również przed pierwszą oceną. Nie uruchamiaj więc najpierw `--refresh`, jeśli świadomie chcesz wykorzystać nową datę do fitu. Użycie wcześniejszego hold-outu do trenowania wymaga osobnego projektu badania z nowym hold-outem; ta komenda tego nie obsługuje. Nie przenosimy starych trialów ani skal na nowe dane.

Powrót do zapisanej wersji (jawna aktywacja; bez modyfikacji starych eksperymentów):

```bash
uv run prepare-calibration --activate-split s-2a3c21f60441e1b2 --dry-run
uv run prepare-calibration --activate-split s-2a3c21f60441e1b2
```

## Sprawdzenie DES na tych samych parach

```bash
uv run check-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --routes 179 --output data/processed/calib_checks/179-v2
uv run check-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --routes 169 --output data/processed/calib_checks/169-v2
```

Smoke używa konfiguracji i sieci utrwalonych w migawce, seed=0 i silnika fast (gamma=0). Nie potrzebuje aktualnego GTFS. Wynik zapisuje w osobnym katalogu z sumami kontrolnymi; nie nadpisuje migawki. Można podać wiele linii, ale muszą należeć do zakresu jej wsparcia. Domyślny zakres przygotowania to korytarz 179/169/174/173/144/124, opcjonalnie `prepare-calibration --snapshot <nowe-id> --routes 179 169`.

## Definicje i ograniczenia

Klucz porównania: dzień, kurs, pozycja w rozkładzie. `vehicle_id` symulacji może się różnić. W obserwacjach wybieramy pierwszy dobry przyjazd i ostatni dobry odjazd; niejednoznaczne przypisania kursu do pojazdów pomijamy. Odcinek wymaga sąsiadów w planie; brak środkowego przystanku nie tworzy skrótu. Pary pętli wymagają zgodności obserwowanego i planowego bloku oraz tego samego pojazdu. Poprzednika spoza zakresu użytego jako boundary nie punktujemy jako niezależnej pary.

S obejmuje kwantyle przyrostów, medianę pochłoniętego opóźnienia i udział punktualnych startów w przedziałach zapasu, korelację łańcucha oraz wspólne u. Pory według czasu planowego modulo 24 h; zachowana data obsługi. Residuale u są centrowane medianą linia × skierowany odcinek × pora w ocenianym zbiorze. Korelacje między różnymi liniami liczymy na wspólnych odcinkach/oknach, osobno dla każdego dnia, ze średnią po dniach. Aktywne dni ustalone z obs; zerowa wariancja kandydata w aktywnym dniu unieważnia cechę, zamiast zmniejszać próbę.

Parametry S w `calibration` w `configs/config.yaml`; pory i okno u w `configs/sim.yaml`. Brak wsparcia i zerowa wariancja dają NaN, bez zamiany na zero. Wynik podaje `n`, `n_days` i jednostki; to liczebności pokrycia, a nie przedziały ufności. Przed optymalizacją etap B zamraża aktywne klucze, skale i wagi na calib. Pełny wzór dobowy, slope sigma_e i korelacje poza korytarzem zostają do M4.

## Etap B — lokalne dopasowanie parametrów

```bash
uv run calibrate-route --snapshot data/processed/calib/m3-a-corridor-v2 --route 179 --output data/processed/calib_runs/pilot179-v2 --trials 20
uv run calibrate-route --snapshot data/processed/calib/m3-a-corridor-v2 --route 179 --output data/processed/calib_runs/pilot179-v2 --trials 22 --resume
```

`--trials` oznacza **łączną** liczbę prób (w tym baseline i nieudane), a nie liczbę do dopisania. Druga komenda zwiększa istniejący budżet o dwie próby. Można użyć tej samej ścieżki dla `--route 169` i nowego katalogu wyniku. Samo ponowienie bez `--resume` nie nadpisuje istniejącego eksperymentu.

CLI korzysta z sieci, boundary i wsparcia utrwalonych w migawce. Ładuje je raz, przed trialami. Parametry statystyk pozostają przypięte do migawki; nowa sekcja `calibration.fit` z `configs/config.yaml` określa bootstrap, skale, wagi, seedy i granice fitu. Własny config można przekazać przez `--config`. Default to 20 prób; jest to budżet startowy, bez gwarancji zbieżności.

Pilot dopasowuje dryf okresów, scale/df eta i parametry pętli przy gamma=0. `u` i efekt dnia pozostają ustalone z konfiguracji migawki. Wynik jest warunkowym fitem lokalnym; nie identyfikuje globalnego `u` ani interakcji gamma. To nie jest jeszcze finalna warstwa `configs/calib/global.yaml` lub gotowy fit całej sieci.

Skale są SD wektorów S z 100 losowań **całych dni calib**, z dolnymi granicami według jednostki. Aktywne klucze ustalamy przed optymalizacją, na podstawie skończonego S i udziału poprawnych replik bootstrapu. Odrzucone cechy z pokryciem pozostają w `prepared/excluded.parquet`. Pooled statystyki, np. kwantyle, są przeliczane po powieleniu wszystkich obserwacji wybranych dni; to nie bootstrap pojedynczych odcinków. Przy pięciu dniach oszacowanie skal jest wstępne.

Wagi z configu normalizują rodziny do łącznej masy 1, a wewnątrz rodziny dzielą jej masę równo na aktywne cechy. Rodzina z większą liczbą kluczy nie dominuje przez samą liczebność. Odległość to `sum(weight * abs(S_sim - S_obs) / scale)`.

Każdy kandydat jest oceniany na trzech ustalonych seedach. S_sim jest średnią wektorów S replikacji. Seedy poszczególnych dni wyprowadzamy z pary (seed replikacji, data obsługi), żeby dobom nie narzucać identycznych realizacji szumu. NaN/brak aktywnej cechy w dowolnej replikacji unieważnia trial; średnia nie pomija takich wartości. Baseline z konfiguracji migawki oceniany jest na tych samych seedach i uczestniczy w wyborze najlepszego wyniku.

W katalogu eksperymentu:

- `prepared/`: niezmienne skale/wagi/klucze, wykluczone cechy, baseline, kontrakt z SHA migawki i kodu, wersjami bibliotek oraz pełnymi ustawieniami;
- `study.sqlite3`: trwałe triale Optuny, także nieudane;
- `trials.parquet`: wygodny eksport historii;
- `best.yaml`: konfiguracja najlepszego kandydata, możliwa do odczytu przez loader symulacji;
- `comparison.parquet`: observed/baseline/fitted na aktywnych cechach, skale i błędy;
- `result.json`: budżet i odległości baseline/best.

Każdy plik eksportu zapisywany jest atomowo; po przerwaniu między eksportami źródłem historii pozostaje SQLite. Wznowienie sprawdza niezmienne przygotowanie i kontrakt; zmiana danych, linii, kodu, seedów lub ustawień wymaga nowego eksperymentu. Rozszerzenie samego budżetu jest dozwolone. Przerwane triale RUNNING zostają FAIL. Deterministyczny seed samplera według numeru trialu umożliwia odtworzenie sekwencji przy wznowieniu bez serializacji RNG. Job ma wyłączną blokadę pliku (lokalny system Unix/macOS); nie uruchamiamy równocześnie dwóch procesów na jednym katalogu.

Przerwanie jeszcze przed zapisaniem baseline nie publikuje katalogu eksperymentu — wtedy ponawiamy pierwszą komendę bez `--resume`. Stare, kompletne przygotowanie pozwala wznowić triale. Nowe dane oznaczają nową migawkę i nowy fit; triali/skali starego badania nie przenosimy automatycznie.

Wynik pilota i rozrzut trialów nie są przedziałem ufności parametrów. W tej ścieżce nie oglądamy valid przy wyborze parametrów. Osobna walidacja, wspólny fit korytarza, warstwy global/group/route, wrażliwość i leave-line-out zostały następnie ukończone (sekcja końcowa).

## Osobna walidacja wybranego pilota

```bash
uv run validate-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/pilot179-v2 --output data/processed/calib_validation/pilot179-valid-v2
uv run validate-calibration --output data/processed/calib_validation/pilot179-valid-v2 --verify
```

Komenda przypina już wybrany model, odczytując best.yaml, SQLite i kontrakt fitu pod blokadą. Sprawdza zgodność wybranego trialu i eksportu, SHA migawki treningowej, implementacji silnika/statystyk i wersji bibliotek numerycznych z czasem fitu. Nie wykonuje optymalizacji. Seedy, klucze, skale i wagi pochodzą z zamrożonego przygotowania calib.

Obserwacje/chains valid pochodzą wyłącznie z kopii źródłowej migawki. Ponieważ starsze migawki A nie materializowały sieci valid, podczas pierwszej oceny komenda korzysta z zachowanych lokalnych feedów GTFS (opcjonalnie `--static-dir`). Wymaga pokrycia poprawnych kluczy obserwacji oraz zgodności route_id, stop_id i czasów planowych. Usunięcie kursu lub przystanku nie może po cichu skrócić próby. Feedom przypisuje SHA, a gotowe sieci valid utrwala we własnej migawce; późniejszy `--verify` i odczyt `CalibrationContext.load(path, routes, partition='valid')` nie wymagają już bieżącego pipeline/GTFS. Domyślny kontekst calib odrzuca migawkę oznaczoną jako valid.

Referencją w raporcie jest S_obs z valid. Skale/wagi/aktywne klucze pozostają z calib; nie estymujemy ich ponownie na hold-out. Raport daje odległość baseline i wybranego modelu, wartości i liczebności każdej cechy oraz listę braków. Jeżeli brakuje aktywnej wartości obs lub sim, odpowiedni pełny score jest niedostępny. Nie obliczamy wygodniejszego wyniku na podzbiorze cech. Dostępny score dla drugiego wariantu pozostaje opisany jako taki; `complete` wymaga kompletności wszystkich wariantów.

Wynik jest niezmienny: nowa ocena wymaga nowego katalogu, a dotychczasowy można weryfikować. Zawiera kopię modeli, frozen objective, stanu wyboru, surowych valid, sieci, boundary/wsparcia, podsumowań i porównania. `snapshot.json` zapisuje daty, SHA, pokrycie i raport. Obserwowane boundary oznacza ocenę warunkową z rzeczywistymi końcami kursów spoza zakresu; nie jest prognozą bez takich wejść.

Wynik hold-outu raportujemy, ale nie dobieramy na nim parametrów ani budżetu pilota. Dalszy fit korytarza jest osobnym, zaplanowanym badaniem na calib. Przed B2 trzeba dodać parametry lokalne per linia pod wspólnym u; jeden lokalny ModelParams dla całego zakresu byłby dodatkowym założeniem równości, którego dotychczasowy projekt nie przyjmuje. Na obecnym calib 14 par linii ma skończoną korelację u z pięciu dni, a para 124–174 pozostaje nieaktywna z braku wsparcia.

Sprawdzenie 18.10.2026, `pilot179-valid-v2`: valid 06/08/14.10.2026, 15089 odcinków, 463 pary pętli, wszystkie 19 aktywnych cech dostępne. Odległość baseline 5.96891, wybranego pilota 4.91665. To wynik na trzech wcześniej eksplorowanych w M1 dniach, przy obserwowanych boundary; nie jest gwarancją generalizacji ani zakończeniem M3. Modelu i budżetu nie zmieniano na podstawie tego wyniku.

## B2 — wspólny fit korytarza

```bash
uv run calibrate-corridor --snapshot data/processed/calib/m3-a-corridor-v2 --output data/processed/calib_runs/corridor-v2 --warm-start 179=data/processed/calib_runs/pilot179-v2/best.yaml --trials 30
uv run calibrate-corridor --snapshot data/processed/calib/m3-a-corridor-v2 --output data/processed/calib_runs/corridor-v2 --warm-start 179=data/processed/calib_runs/pilot179-v2/best.yaml --trials 32 --resume
```

Domyślne linie: 124/144/169/173/174/179. `--routes` pozwala wskazać inny podzbiór należący do zakresu migawki. Korytarz wymaga co najmniej dwóch linii i aktywnych statystyk u. Granice parametrów lokalnych są kopiowane z `calibration.fit.bounds`, globalnych z `calibration.corridor.global_bounds`. Pozostałe ustawienia objective/seedów są wspólne z pilotem; osobny seed samplera i budżet korytarza są w configu.

Przestrzeń ma odrębny dryf okresów, eta.scale/df i l_min/delta dla każdej linii, oraz wspólne u.sigma/rho i SD efektu dnia. Przy sześciu liniach to 51 parametrów. Okno u=900 s, struktura independent i gamma=0 pozostają ustalone. Wszystkie linie są liczone w **jednym przebiegu sieci** na seed/dzień; nie składamy niezależnych symulacji linii i nie niszczymy wspólnego u.

Opcjonalny `--warm-start ROUTE=BEST_YAML` przekazuje tylko jawnie wybrane parametry lokalne, oceniane ponownie na nowej konfiguracji. Nie przenosi trialów, skal ani ocen. W przykładzie wykorzystano wcześniejszy wybór 179 na calib; nie zmieniano go na podstawie późniejszej walidacji. Pozostałe linie startują z ustawień migawki i mają własne wolne parametry. Przy resume trzeba zachować identyczne argumenty warm-start i ustawienia.

W YAML symulacji opcjonalna sekcja `model.routes` zawiera pełne lokalne `drift_s_per_min`, `eta`, `loop` dla route_id. Wspólne u/e_d/gamma nie mogą znajdować się w lokalnej sekcji. Brak nadpisania zachowuje dotychczasowe losowania bitowo. Różne df lokalne używają deterministycznych strumieni per linia; zmiana df jednej linii nie przelosowuje u ani innych linii. Przy zmianie linii w bloku minimalny postój i delta pochodzą z linii nadchodzącego kursu. Reguły wspólne dla fast, SimPy i observed boundary.

Runner Optuny, immutable prepared, budżet, seedy i resume są takie same jak w pilocie. Objective ma 122 aktywne cechy na obecnym calib, w tym 14 cech u; brakująca para 124–174 jest nieaktywna przed optymalizacją. Wagi są nadal normalizowane w rodzinach. Nie czytamy valid w objective.

`best.yaml` zawiera kompletną konfigurację do DES, a dodatkowo `layers/global.yaml` i `layers/routes/<route>.yaml` zapisują warstwy z oznaczeniem **provisional** i SHA pochodzenia. Nie zastępują jeszcze `configs/calib/global.yaml` ani nie tworzą dopasowanej warstwy grupowej. Trzydzieści prób przy 51 parametrach jest testem workflow i pierwszym budżetem, nie dowodem identyfikacji lub zbieżności. Przed zamrożeniem globalnego modelu potrzebne są ocena budżetu/stabilności i dalsze etapy M3.

`calibrate-route` obsługuje również migawki przygotowane z modelem zawierającym `routes`: zmienia nadpisanie wybranej linii, zachowując pozostałe linie i kontekst globalny. Nowe lokalne joby zapisują `parameter_space=route`; walidator sprawdza właściwy sposób aplikacji parametrów. Stare raporty pilota/valid nie są nadpisywane. Zmiana runtime silnika oznacza nowy eksperyment; porównanie starych raportów nie uprawnia do oceny ich parametrów zmienionym silnikiem pod tym samym identyfikatorem.

Sprawdzenie B2 (18.10.2026), corridor-v2: 30 → 32 prób przez resume, wszystkie COMPLETE; baseline d=5.7371071, best d=4.6795010 (trial 19). Trzy seedy, pięć dni calib, 122 aktywne cechy, 51 parametrów. Dwie dodatkowe próby nie poprawiły wyniku. Warstwy mają status provisional; nie porównujemy tego d z pilotem/valid o innym zestawie cech. Testy całego projektu: 207 passed.


## B2 — stabilność i budżet

`assess-calibration` porównuje niezależne restarty na tym samym calib, objective i seedach fitu. Wymaga zgodnych kontraktów, wersji bibliotek i SHA runtime, kompletnych budżetów oraz zgodności SQLite/best/result. Odrzuca powtórzone seedy samplera. Zapisuje niezmienną migawkę: krzywe best-so-far, historię wszystkich prób, parametry, zamrożone objective/modele i wykres PNG/PDF. FAIL liczy się do budżetu; niedokończone RUNNING/WAITING nie są gotowym eksperymentem.

```bash
uv run assess-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --runs data/processed/calib_runs/corridor-independent-517-v2 data/processed/calib_runs/corridor-independent-518-v2 data/processed/calib_runs/corridor-independent-519-v2 --output data/processed/calib_stability/b2-budget64-independent-v2/report
uv run assess-calibration --output data/processed/calib_stability/b2-budget64-independent-v2/report --verify
```

Trzy joby uruchomiono od identycznego baseline z wcześniejszym warm-startem 179, po 64 próby, z `calibration.corridor.sampler_seed` równym odpowiednio 517/518/519 (osobne kopie configu). Dni calib: 05/07/09/12/13.10.2026, manifest `dd5a166abd0e2966`, DES 101/202/303; 51 parametrów, 122 cechy. Progi ustalone przed oceną w `calibration.stability`: końcowa poprawa <=2%, rozrzut score <=10%, rozstęp parametrów globalnych <=20% zakresu, bliskość granicy <=5%. Log-parametry porównywane w skali log. Są to flagi diagnostyczne, nie test zbieżności.

Wyniki 18.10.2026:

- Sampler 517: best przy 32 próbach 5.4010492, przy 64 — 4.6544581; poprawa ostatnich 16 prób 7.76%.
- Sampler 518: odpowiednio 5.0350337 i 4.4903488; późna poprawa 10.82%.
- Sampler 519: 4.4556430 przy obu budżetach; późna poprawa 0%.
- Baseline 5.7371071. Rozrzut minimów względem najlepszego 4.46%, ale globalne parametry różne: u.sigma 20.1822–29.9893 s, u.rho 0.426064–0.644855, SD efektu dnia 0.811227–5.425438 s/odcinek. Rozstępy to odpowiednio 24.52%, 23.03% i 76.90% granic przestrzeni; bez sygnału bliskości granicy globalnej.
- Dodatkowe seedy DES 404/505/606: baseline 5.5722886, modele 517/518/519 — 5.0674764 / 4.8474417 / 4.5524658. Ranking bez zmian, wszystkie aktywne cechy dostępne. Wybór pozostaje z treningowego objective; nie wykonano fitu na nowych seedach ani odczytu valid.

Werdykt: **needs_further_work** przez późną poprawę i rozrzut parametrów globalnych. Warstwy nadal provisional; następny krok to screening wrażliwości i identyfikowalności przed dalszym budżetem. Podobne score przy różnych parametrach nie dowodzą jednoznacznego oszacowania. Rozrzut restartów nie jest CI parametrów. Komenda nigdy sama nie zamraża finalnych configs; flaguje też pogorszenie treningowego zwycięzcy względem baseline na nowych seedach, zmianę rankingu lub brak cech.

Podczas przygotowania eksperymentu wykryto błąd mapowania seedów samplera: `master_seed + trial_number` dawał nakładające się strumienie przy sąsiednich restartach (518/519: 54 wspólne kandydatury poza baseline). Wstępne corridor-v2/corridor-s518-v1/corridor-s519-v1 zachowano, ale wyłączono z oceny niezależności. Nowe joby używają `SeedSequence([master_seed, trial_number])`, wpisanego do kontraktu; zero wspólnych kandydatów poza baseline między każdą parą restartów. Zmiana schematu wymaga nowego eksperymentu, nie resume starego fitu. Testy potwierdzają deterministyczne resume i brak kolizji w badanej siatce seedów.

Kontrola runtime raportu obejmuje historyczne źródła poza dwoma modułami diagnostycznymi (`stability.py`, `stability_metrics.py`); ich bieżące SHA są zapisywane osobno. Pozwala to dodać diagnostykę do gotowego fitu bez dopuszczania zmienionego solvera, modelu, objective lub definicji S. SHA raportu sprawdzone, PNG obejrzany; cały projekt: 213 testów zaliczonych, ruff czysty.

## C — screening wrażliwości Morrisa

```bash
uv run screen-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/corridor-independent-519-v2 --output data/processed/calib_sensitivity/morris-parallel-v2
# Po przerwaniu, z identycznym kodem/ustawieniami/źródłami:
uv run screen-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/corridor-independent-519-v2 --output data/processed/calib_sensitivity/morris-parallel-v2 --resume
uv run screen-calibration --output data/processed/calib_sensitivity/morris-parallel-v2 --verify
```

CLI korzysta z [Morrisa w SALib](https://salib.readthedocs.io/en/latest/api/SALib.sample.morris.html). Dla każdego parametru porównuje wyjścia w parach punktów różniących się tylko tą współrzędną. Projekt obejmuje pełne granice dotychczasowego fitu B2: 8 losowych trajektorii przy 4 poziomach, seed 731, łącznie 416 ocen dla 51 parametrów. Ustawienia `calibration.sensitivity` zapisujemy przed obliczeniami. Seedy DES 101/202/303, cechy/skale/wagi, linie i dni pozostają z fitu. Wskazanie fitu 519 wynika z najlepszego treningowego score, nie z dodatkowych seedów ani valid; po nadpisaniu wszystkich badanych parametrów liczy się jego kontrakt i stały kontekst.

Analiza jest wykonywana we współrzędnych [0, 1] pełnych granic. Dla eta.scale/df log-interpolacja odpowiada log-granicom używanym w optymalizacji. μ* oznacza średnią wartość bezwzględną efektów elementarnych względem takiej współrzędnej; porównanie zależy od wybranych granic. μ zachowuje znak, sigma opisuje zmienność efektów między trajektoriami (możliwe interakcje/nieliniowość oraz wpływ realizacji stochastycznych); nie jest samodzielnym dowodem interakcji.

Wyjściami są: pełna odległość d, ważone wkłady rodzin do d oraz każda podpisana różnica `(S_sim − S_obs)/scale`. Dzięki temu kompensacja w d nie ukrywa wpływu na poszczególne cechy. Wykres porównuje μ* odległości z sumą ważonych μ* cech. SALib `mu_star_conf` to bootstrapowa połowa szerokości przedziału estymatora μ* (1000 resampli trajektorii, poziom 95%, seed 732); nie obejmuje niepewności danych, dni lub parametrów. Przy 8 trajektoriach ranking jest wstępny.

Katalog `prepared/` zamraża projekt, źródła, bounds, seedy i wersje bibliotek oraz SHA całego bieżącego kodu. Każdy punkt ma atomowy checkpoint z sumą kontrolną, współrzędnymi, nazwami wyjść i wynikiem/błędem. `--resume` sprawdza pełną zgodność i nie liczy ukończonych punktów ponownie. Brak aktywnej cechy unieważnia punkt; nie imputujemy zera i nie pomijamy punktów/trajektorii. Wtedy końcowy raport ma status `incomplete_features`, pełne dane i braki, ale bez rankingu dla niekompletnego projektu.

`report/` jest niezmienną migawką z projektem jednostkowym i fizycznym, macierzą wyjść, indeksami Morrisa dla każdego wyjścia, kopiami źródeł/kontraktu i checkpointów oraz wykresem PNG/PDF przy kompletnych cechach. `--verify` kontroluje SHA. Screening na calib nie dowodzi identyfikowalności, nie zamraża warstw i nie usuwa automatycznie parametrów. Sobol wymaga osobno uzasadnionego projektu i pozostaje kolejnym zadaniem.

Wariant równoległy używa `workers: 3` i osobnych procesów spawn. Każdy proces ładuje kontekst raz, ma własny model i te same jawne seedy; kolejność kończenia nie wpływa na wiersze wyników. Tylko proces główny zapisuje checkpointy. Sekwencyjny pomiar kosztu `morris-v1` zatrzymano po 70 punktach i zachowano; pełny projekt uruchomiono od nowa jako `morris-parallel-v2` z identycznymi trajektoriami/seedami, bez przenoszenia checkpointów i bez rozluźnienia kontroli runtime.

Wynik 18.10.2026 (`morris-parallel-v2`): wykonano wszystkie 416 ocen, 321 kompletnych i 95 nieważnych (22.84%). Liczba braków w trajektoriach 1–8: 0/0/0/15/30/28/17/5. Raport ma status **incomplete_features** i pusty `indices.parquet`; nie wyznaczono pełnego rankingu z trzech pozostałych trajektorii, bo byłaby to analiza wyselekcjonowanego podzbioru. To wynik kontroli dziedziny statystyk, a nie ukończony screening C.

Odtworzenie pierwszego nieważnego punktu (indeks 163, trajektoria 4) wykazało `chain/173/correlation=NaN` dla seeda 101, podczas gdy replikacje 202/303 miały komplet cech. W 456 parach początek kolejnego kursu miał zawsze dokładnie 120 s opóźnienia (SD=0), przy SD końca poprzednika 298.2473511 s. Przejście z punktu 162 zmieniało wyłącznie `route.173.drift.poza` z 4 do −12 s/min. Zerowa wariancja wyjaśnia nieokreśloną korelację; nie jest ubytkiem kursów w tym przykładzie. Nie przypisujemy automatycznie tej samej przyczyny wszystkim pozostałym nieważnym punktom.

Osobny, jawnie post-hoc artefakt `data/processed/calib_sensitivity/morris-diagnosis-v1/` zawiera tabelę/wykres kompletności PNG/PDF, kod wykresu, skrypt i log odtworzenia punktu 163 oraz odniesienie SHA do pierwotnego raportu. Weryfikacja: `uv run screen-calibration --output data/processed/calib_sensitivity/morris-parallel-v2 --verify`; dla diagnozy `verify_snapshot(Path('data/processed/calib_sensitivity/morris-diagnosis-v1'))` z modułu `krakbus.calib.snapshot`. Wykres obejrzany; wszystkie 70 wspólnych checkpointów starego i nowego uruchomienia identyczne bitowo.

Dalszy krok: ustalić metodologicznie obsługę konfiguracji z nieokreśloną korelacją (np. osobno analizować dziedzinę/wykonalność i uzasadniony lokalny zakres), bez zastępowania NaN zerem. Zmiana definicji S lub granic oznacza nowy jawny eksperyment; dotychczasowe wyniki pozostają niezmienne. Morris na pełnej przestrzeni, Sobol i identyfikowalność nadal pozostają otwarte. Valid i finalne warstwy nie zostały zmienione.

### Lokalny eksperyment wokół wybranego modelu

```bash
uv run screen-calibration --scope local --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/corridor-independent-519-v2 --output data/processed/calib_sensitivity/morris-local10-v1
# Ta sama komenda z --resume po przerwaniu; --verify do kontroli gotowego raportu:
uv run screen-calibration --output data/processed/calib_sensitivity/morris-local10-v1 --verify
```

`--scope global` pozostaje domyślne. `--scope local` używa środka z wybranego trialu SQLite i promienia `calibration.sensitivity.local_radius_fraction: 0.1`. Każdy parametr jest przeliczany do pierwotnej znormalizowanej współrzędnej fitu (liniowej albo logarytmicznej), a przedział center±0.1 przycinany do [0, 1]. To ±10% pierwotnego zakresu, nie ±10% liczbowej wartości parametru; blisko granicy otoczenie jest asymetryczne. Nie dobieramy promienia na podstawie kompletności kolejnych wyników.

Przed oceną trajektorii narzędzie odtwarza S i d wybranego modelu na seedach fitu oraz sprawdza zgodność z treningowym score. Zapisuje `anchor.parquet`, center, scope, promień, granice globalne i efektywne lokalne. Wszystkie podlegają kontroli resume. Wykres i metadane oznaczają analizę jako lokalną. Jej μ* opisuje zmianę względem efektywnego zakresu lokalnego; nie można porównywać go wprost z indeksem dla pełnych globalnych granic.

Projekt zamrożony przed wynikami: 8 trajektorii × 52 = 416 punktów, 4 poziomy, seed projektu 731 i bootstrapu 732 (1000 resampli, 95%), 3 procesy, DES 101/202/303 i ten sam frozen objective na pięciu calib. Bez odczytu valid, refitu lub wyboru nowego zwycięzcy spośród punktów screeningu. Anchor fitu 519: d=4.455642974615088, odtworzone zgodnie z SQLite. Przykładowe zakresy: u.sigma 16.3541–24.3541 s, u.rho 0.463423–0.653423, SD efektu dnia 0.211227–1.411227 s/odcinek.

Kompletność skończonego projektu potwierdza dostępność statystyk w **tych punktach i replikacjach**, nie w każdym punkcie otoczenia. Lokalne efekty nie dowodzą identyfikowalności i nie rozwiązują globalnej dziedziny nieokreślonej korelacji. Stary raport globalny i finalne warstwy pozostają bez zmian; pełny screening C i Sobol wymagają osobnego uzasadnienia.

Wynik lokalny 18.10.2026 (`morris-local10-v1`): **416/416 punktów kompletnych**, 8/8 trajektorii, wszystkie 122 aktywne cechy, status `screening_complete`, 6477 indeksów (51 parametrów × 127 wyjść). Promień każdego zaplanowanego punktu sprawdzony względem pierwotnych współrzędnych; cztery parametry mają przedział przycięty na granicy. Raport SHA poprawny, PNG/PDF rankingu obejrzany. Nie zmieniono wybranego modelu ani nie eksportowano nowego best z punktów screeningu.

Największa suma ważonych μ* standaryzowanych cech: u.sigma_s=1.126141, eta.scale_s linii 173=0.802602, 174=0.678661, 124=0.591974, 169=0.467652, 144=0.464526. Dla samego d najwyższe oszacowania to drift.poza linii 179: μ*=0.275328, bootstrap half-width=0.028701; eta.scale_s linii 173: 0.254403 i 0.097782. u.sigma_s ma μ* d=0.193822 i half-width=0.104689. To różne pytania: wpływ na poszczególne cechy może częściowo kompensować się w łącznym błędzie. W żadnym parametrze suma ważonych efektów cech nie była zerowa przy progu numerycznym 1e−12 — brak podstaw do automatycznego usunięcia parametru jako lokalnie nieaktywnego.

Wniosek: nieokreślone korelacje z badania globalnego nie wystąpiły w **zbadanych 416 lokalnych punktach**. Nie dowodzi to poprawności w każdym punkcie pudełka ani tezy, że problem występuje wyłącznie na skrajach całej przestrzeni. Ranking jest warunkowy względem trzech seedów DES i ośmiu trajektorii; szerokie przedziały części μ* ograniczają pewność kolejności. Przed selekcją parametrów/redukcją przestrzeni należy sprawdzić odporność lokalnego rankingu na inne realizacje symulacji i rozwiązać zakres wnioskowania o pełnej przestrzeni. Nie zamrażamy warstw na podstawie tego raportu.

### Odporność lokalnego rankingu na realizacje Monte Carlo

```bash
uv run screen-calibration --scope local --evaluation-seeds 404 505 606 --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/corridor-independent-519-v2 --output data/processed/calib_sensitivity/morris-local10-mc2-v1
uv run compare-sensitivity --reports data/processed/calib_sensitivity/morris-local10-v1/report data/processed/calib_sensitivity/morris-local10-mc2-v1/report --output data/processed/calib_sensitivity/local10-mc-comparison-v1
uv run compare-sensitivity --output data/processed/calib_sensitivity/local10-mc-comparison-v1 --verify
```

`--evaluation-seeds` jawnie zmienia wyłącznie losowania diagnostyki; nowe seedy muszą być unikalnymi nieujemnymi liczbami całkowitymi i być rozłączne z treningiem. Bez flagi obowiązują seedy fitu. Przy lokalnym scope najpierw odtwarzamy środek na `training_seeds` i sprawdzamy `training_anchor_distance` względem trialu, a następnie zapisujemy osobną `anchor_distance` i `anchor.parquet` na faktycznych `seeds` eksperymentu. Punkty używają wyłącznie tej drugiej grupy. Resume odrzuca zmianę seedów; nowy score środka nie musi być równy score z treningu.

Projekt odporności ustalony przed wynikami: grupa 101/202/303 jako referencja i 404/505/606 jako dodatkowa, te same 416 punktów/8 trajektorii, seedy projektu/bootstrapu, lokalne bounds/środek i wszystkie ustawienia objective. Bez refitu, używania valid lub wybrania nowego modelu. Nie zmieniamy definicji S, solvera ani pierwotnych granic fitu.

`compare-sensitivity` wymaga dwóch kompletnych lokalnych raportów calib. Sprawdza identyczność fitu, środka, zakresów, wersji bibliotek, dni, macierzy punktów jednostkowych/fizycznych i frozen objective oraz pełnych indeksów dla wszystkich parametrów/wyjść. W historycznych SHA dopuszcza zmianę tylko kontrolera `sensitivity.py`, który otrzymał override seedów; kod solvera/statystyk/generowania trajektorii musi być zgodny. Porównanie analizuje utrwalone dane, bez ponownej symulacji.

Raport podaje Spearmana dla całej kolejności oraz część wspólną pierwszej dziesiątki (`calibration.sensitivity_stability.top_k`) osobno dla μ* d i sumy ważonych μ* cech. Rangi Spearmana są średnie przy remisach; dla top-k remis graniczny rozstrzyga nazwa parametru. Gdy wszystkie parametry mają tę samą rangę, Spearman jest niewyznaczony; wspólna alfabetyczna top-k nie oznacza wtedy zgodności fizycznych efektów. To miary opisowe, bez arbitralnego progu „zbieżności” lub wnioskowania o CI parametrów. Dwie grupy seedów przy stałych trajektoriach nie obejmują niepewności danych ani dowolnych realizacji DES.

Wynik jest immutable: kopie źródłowych indeksów/objective/projektów i manifestów, tabele rang/efektów, kod analizy, metadane oraz PNG/PDF. Wykres pokazuje 12 parametrów według średniej rangi, a miary top-k obliczane są na pełnych rankingach. Komenda nie zamraża warstw i nie usuwa automatycznie parametrów.

Wynik 18.10.2026 (`morris-local10-mc2-v1`, `local10-mc-comparison-v1`): nowa grupa ma **416/416 poprawnych punktów** i komplet 122 aktywnych cech; oba raporty łącznie obejmują po jednym wyniku na tych samych 416 punktach dla dwóch rozłącznych grup seedów. SHA punktów projektu/objective i metadane środka/bounds/fit są zgodne. Anchor treningowy 4.455642974615088, anchor na nowych seedach 4.552465789403881; bez refitu i nowego wyboru parametrów.

- Ranking μ* d: Spearman **0.9186425339**, wspólne **10/10** parametrów top 10. Na obu pierwszych miejscach drift.poza 179 i eta.scale_s 173; zmienia się kolejność dalszych pozycji.
- Ranking sumy ważonych μ* cech: Spearman **0.9766515837**, wspólne **9/10** top 10. Pierwsze cztery pozycje identyczne: u.sigma_s i eta.scale_s linii 173/174/124. Do top 10 w drugiej grupie wchodzi eta.df 174, a drift.poza 174 przechodzi poza dziesiątkę.

To opisowe potwierdzenie podobieństwa czołówki lokalnego rankingu w dwóch badanych grupach seedów. Nie jest progiem „zbieżności” ani podstawą do automatycznego usuwania parametrów: pozostaje warunkowanie na jednym otoczeniu, stałych trajektoriach i pięciu dniach. Pełna dziedzina globalnych statystyk i identyfikowalność nadal wymagają osobnego projektu. Nowy raport i porównanie przeszły --verify; PNG/PDF obejrzane. Testy projektu: 225 passed, lint czysty.

## B2 — lokalne dopracowanie najlepszego fitu

```bash
uv run refine-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/corridor-independent-519-v2 --neighborhood data/processed/calib_sensitivity/morris-local10-v1/report --output data/processed/calib_runs/refinement617-v1 --sampler-seed 617 --trials 96
uv run refine-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/corridor-independent-519-v2 --neighborhood data/processed/calib_sensitivity/morris-local10-v1/report --output data/processed/calib_runs/refinement618-v1 --sampler-seed 618 --trials 96
```

`refine-calibration` tworzy nowe badanie od zweryfikowanego best ze źródłowego fitu. Nie przenosi trialów ani nie oblicza skal/wag ponownie. Dziedziczy frozen objective, bootstrap/exclusions i seedy treningowe. W przykładzie wszystkie 51 parametrów pozostaje wolnych, a bounds pochodzą z wcześniejszego, kompletnego lokalnego raportu Morrisa. CLI sprawdza fit/best/prepared SHA, źródłowy kontrakt, środek, granice i objective, a następnie ponownie wyznacza identyczne bounds z utrwalonego promienia. Nie przyjmuje obcego lub niekompletnego raportu.

Pełny dotychczasowy best staje się nowym `contract.sim_config` i baseline trialu 0 (d=4.455642974615088 na 101/202/303). Kontrakt zachowuje pochodzenie źródła i lokalnego zakresu oraz nowy runtime. Kontrola source fitu obejmuje historyczny kod solvera/statystyk; w SHA sąsiedztwa dopuszcza późniejsze zmiany tylko kontrolera diagnostycznego sensitivity.py. Źródło jest odczytywane pod blokadą i przypinane w pamięci, po czym blokada jest zwalniana przed nową optymalizacją. Pozwala to odpalić niezależne joby od tego samego źródła.

Nowy runner wykorzystuje checkpoint, baseline, deterministyczne strumienie samplera i jawne `--resume` z fit_study. Wznowienie wymaga identycznych argumentów źródła/otoczenia/samplera i kontraktu; `--trials` to łączny budżet razem z baseline i nieudanymi próbami. Eksport best/comparison i warstw pozostaje zgodny z read_run/assess-calibration; warstwy nadal **provisional**. Dotychczasowe artefakty są zachowane.

Projekt ustalony przed wynikami: samplery 617/618, po 96 prób od identycznego centrum, budżety diagnostyczne 48/96 i okno ostatnich 24 prób, dotychczasowe progi diagnostyczne. Calib 05/07/09/12/13.10.2026, frozen 122 cechy, DES 101/202/303. Dodatkowe DES 404/505/606 służą tylko do oceny finalistów i baseline po wyborze na treningu, bez optymalizacji na tych seedach lub valid. Brak poprawy/późna poprawa/rozrzut/bliskość lokalnych granic nie dowodzi globalnej identyfikowalności.

Ocena używa osobnej kopii configu z `calibration.stability.sampler_seeds=[617,618]`, `trial_budgets=[48,96]`, `late_window=24`; pozostałe progi i evaluation_seeds pozostają jak wcześniej:

```bash
uv run assess-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --runs data/processed/calib_runs/refinement617-v1 data/processed/calib_runs/refinement618-v1 --config data/processed/calib_stability/refinement-v1-config.yaml --output data/processed/calib_stability/refinement-v1/report
```

Samplery, budżety i okno są zapisane w `calibration.refinement`. Rozstęp i bliskość granicy w tej diagnozie dotyczą **efektywnych lokalnych bounds**, nie całych pierwotnych zakresów. Nawet poprawny technicznie wynik nie zamraża automatycznie global/group/route.

Wynik 18.10.2026 (`refinement617-v1`, `refinement618-v1`): oba po 96 COMPLETE, zero wspólnych kandydatów poza baseline. Sampler 617: best d=3.9027951276 (trial 91), poprawa 12.41% względem nowego baseline 4.4556429746; sampler 618: 3.9520427216 (trial 83), poprawa 11.30%. Przy 48 próbach wyniki wynosiły 4.1382886045 i 3.9520698675. Rozrzut końcowych minimów względem najlepszego: 1.26%.

Na dodatkowych DES 404/505/606 baseline=4.5524657894, modele 617/618=4.0358049167/4.0564493209, poprawa odpowiednio 11.35%/10.90%. Wszystkie cechy dostępne, ranking bez zmiany, wybrany sampler nadal 617 według treningu. Nie używano valid ani nie zmieniano budżetu po ocenie tych finalistów.

Diagnoza `refinement-v1/report`: **needs_further_work**. W ostatnich 24 próbach 617 poprawił score o 3.64%, 618 o 0.000687%. Parametry globalne między minimami: u.sigma=19.3281–22.8129 s, u.rho=0.523986–0.618311, day SD=0.809205–1.252738 s/odcinek. Ich rozstępy względem **lokalnych** bounds to 43.56%/49.65%/36.96%, powyżej progu 20%; brak flagi globalnej bliskości granicy. Nie są to przedziały ufności. Osiem parametrów lokalnych ma co najmniej jeden punkt blisko granicy badanego zakresu; lista w `parameters.parquet`.

Lokalny fit dał konkretną poprawę S przy tym samym objective, ale nadal nie wystarcza do ogłoszenia jednoznacznych parametrów globalnych lub zbieżności całej przestrzeni. Warstwy pozostają provisional; dalszy budżet/profile identyfikowalności i rola granic wymagają osobnego, jawnego projektu. SHA raportu poprawne, wykres PNG/PDF obejrzany, testy projektu 226 passed i lint czysty.

## Profile funkcji celu z dopasowaniem pozostałych parametrów

Zbiorcze wyniki i wnioski kolejnych eksperymentów zapisujemy w [WYNIKI_KALIBRACJI_PILOTAZOWEJ.md](../results/WYNIKI_KALIBRACJI_PILOTAZOWEJ.md); historia wdrożenia pozostaje w DZIENNIK.md.

```bash
uv run profile-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/refinement617-v1 --parameter u.sigma_s --output data/processed/calib_profiles/u-sigma-v1
# Po przerwaniu: ta sama komenda z --resume.
uv run profile-calibration --output data/processed/calib_profiles/u-sigma-v1 --verify
uv run profile-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/refinement617-v1 --parameter u.rho --output data/processed/calib_profiles/u-rho-v1
uv run profile-calibration --snapshot data/processed/calib/m3-a-corridor-v2 --fit data/processed/calib_runs/refinement617-v1 --parameter day_effect_sd_s --output data/processed/calib_profiles/day-effect-v1
```

Pilot ustala wybrany parametr kolejno na dolnej granicy odziedziczonego lokalnego zakresu, wartości źródłowego best i górnej granicy. Dla każdego punktu dwa niezależne joby (restart 817/818) dopasowują pozostałe 50 parametrów, każdy po 48 prób razem z baseline. Oba rozpoczynają od identycznych pozostałych parametrów źródłowego best; nie przenosimy dopasowań między punktami. Model utrzymuje ustaloną wartość, a Optuna nie ma jej w swoim zestawie zmiennych. CLI obsługuje u.sigma_s, u.rho i day_effect_sd_s; ich profile są osobnymi eksperymentami.

Seedy samplera są wyprowadzone z pary (restart_seed, grid_index), a seedy trialów jak w fit_study. DES 101/202/303, calib 05/07/09/12/13.10.2026, frozen objective/122 cechy i pozostałe lokalne bounds nie zmieniają się. Nie używamy valid ani nie publikujemy nowego best modelu z punktów diagnostycznych. Do 3 procesów inicjalizuje niezależny cache kontekstu; checkpoint SQLite i --resume podlegają pełnej kontroli projektu/runtime/wejść.

`prepared/` przypina źródłowy best, kontrakt, objective/exclusions i siatkę. `jobs/` przechowuje każdy fit; raport sprawdza zgodność SQLite/result/baseline/wyeksportowanego modelu i ustalonego parametru. `report/` kopiuje dane źródłowe i joby (w tym SQLite) i zapisuje `cells.parquet`, `profile.parquet`, PNG/PDF oraz SHA. Raport zawiera także ocenę bez reoptymalizacji, oba restarty, ich minimum, postęp ostatnich 12 prób i nuisance blisko granic (progi w calibration.profiles).

To **lokalny, rzadki profil funkcji celu przy skończonym budżecie**, a nie profil likelihood, CI lub dowód identyfikowalności. Minimum dwóch ograniczonych restartów może być wyższe od prawdziwego minimum po pozostałych parametrach. Różnice między punktami mogą wynikać z niedokończonej optymalizacji; koniecznie oglądać rozrzut restartów i późny postęp. Nie wyznaczamy progu akceptacji parametrów z samego kształtu takiego wykresu.

Wynik pilota 18.10.2026 (`data/processed/calib_profiles/u-sigma-v1/report`): sześć jobów × 48, wszystkie 288 próby COMPLETE. Dla u.sigma_s=16.354138 /19.328146 /24.354138 uzyskano minima 4.138542 /3.826312 /3.808539. Oceny bez dopasowania pozostałych parametrów wynosiły 4.169801 /3.902795 /3.876488. Drugi koniec zakresu wyników restartów: 4.167587 /3.902625 /3.876488.

Różnica minimów między 19.33 i 24.35 wynosi 0.01777, podczas gdy rozrzut dwóch ograniczonych restartów w tych punktach wynosi 0.07631 i 0.06795. W tym pilocie niższe u.sigma≈16.35 daje gorsze dopasowanie, lecz porównanie dwóch wyższych punktów nie rozstrzyga jednoznacznej wartości parametru. To porównanie opisowe przy skończonej optymalizacji, nie statystyczny test lub CI. Żaden job nie przekroczył progu 2% poprawy ostatnich 12 prób, jednak brak takiej flagi nie dowodzi osiągnięcia minimum przy 50 wymiarach nuisance. Po 4–7 parametrów nuisance leży blisko lokalnych granic.

Raport SHA poprawny, modele/SQLite/baseline/stały parametr sprawdzone dla każdego joba, wieloprocesowa ścieżka potwierdzona realnym pilotem. PNG/PDF zapisane, PNG obejrzany. Rejestr wyniku i dalszych kroków: WYNIKI_KALIBRACJI_PILOTAZOWEJ.md. Nie zastąpiono wybranego modelu B2 żadnym modelem diagnostycznym, nie zamrożono warstw.

Kontynuacja 18.10.2026: profile `u-rho-v1` i `day-effect-v1`, każdy 288 COMPLETE/zero FAIL, te same granice, źródło, ustawienia i budżety. W rho minima dla 0.463423 / 0.618311 / 0.653423 wyniosły 3.841460 / 3.871966 / 3.879653; najlepszy punkt leży na dolnej granicy badanego zakresu. Dla SD efektu dnia 0.211227 / 0.809205 / 1.411227 minima wyniosły 3.829910 / 3.778923 / 3.733120, ale rozstęp w górnym punkcie to 0.11859, większy od różnicy minimów środka/góry 0.04580. Środek ma późną poprawę 2.20%; przy 50 pozostałych parametrach nie uznajemy minimum za ustalone. Raporty SHA poprawne, PNG obejrzane. Seedy samplerów powtarzają schemat sigma — osobne profile nie są niezależnymi restartami tego samego zadania. Pełne wyniki, ograniczenia i decyzja o dalszym projekcie budżetu/granic: [WYNIKI_KALIBRACJI_PILOTAZOWEJ.md](../results/WYNIKI_KALIBRACJI_PILOTAZOWEJ.md#łączna-decyzja-po-trzech-profilach).

## Domknięcie M3: warstwy, batch i odłożone linie

Wersja operacyjna globalna pochodzi z treningowego `expanded-v1/seed-1017`. To punkt do zamrożonej walidacji, nie twierdzenie o jednoznacznej identyfikacji parametrów. Profile 96, dodatni Morris, warunkowy Sobol oraz MC 30 są opisane w [WYNIKI_M3](../results/WYNIKI_KALIBRACJI_PILOTAZOWEJ.md). Domyślny model ma gamma=0 i blocking_gain=0; warunkowe warianty interakcji dały mniej niż wcześniej ustalone 2% poprawy d. Nie ma zidentyfikowanego przedziału ufności gamma; zakres 0–0.1 jest zakresem eksploracji do M5, nie CI.

Grupy `frequent`/`regular` wyznaczamy z rozkładu: mediana dodatnich odstępów między odjazdami linii/kierunku, próg 1155 s ustalony wyłącznie na sześciu liniach treningowych. Fit grup ma 16 wspólnych parametrów lokalnych, globalne u/efekt dnia/gamma stałe, 2 × 96 prób. Brak własnej grupy daje jawny `pooled` — medianę parametrów treningowych, nie osobną MLE.

```bash
uv run --no-sync -m krakbus.calib.group_fit \
  --snapshot data/processed/calib/m3-a-corridor-v2 \
  --fit data/processed/calib_runs/expanded-v1/seed-1017 \
  --interaction-report data/processed/calib_interactions/conditional-v1/report \
  --output data/processed/calib_groups/frequency-v1
uv run --no-sync -m krakbus.calib.freeze layers \
  --snapshot data/processed/calib/m3-a-corridor-v2 \
  --fit data/processed/calib_runs/expanded-v1/seed-1017 \
  --groups-report data/processed/calib_groups/frequency-v1/report \
  --output configs/calib
uv run --no-sync -m krakbus.calib.batch \
  --snapshot data/processed/calib/m3-a-corridor-v2 --registry configs/calib \
  --routes 179 --output data/processed/calib_batch/pilot179-v1
uv run --no-sync -m krakbus.calib.leave_line_out \
  --snapshot data/processed/calib/m3-a-corridor-v2 --registry configs/calib \
  --output data/processed/calib/leave_line_out/m3-v1
```

Powyższe istniejące katalogi są niezmienne: do nowego eksperymentu użyj nowej nazwy. Grupy i batch mają checkpointy SQLite; batch wznawiamy jawnym `--resume`. Udany raport batch jest końcowy. Batch zapisuje coverage ze stanami `ok`, `low_n`, `failed`, `inactive`, `not_in_snapshot`; `low_n` zachowuje grupowy fallback. Nowy snapshot musi faktycznie zawierać wsparcie żądanych linii — brak w snapshotcie nie jest nieaktywnością w GTFS.

`ModelRegistry.resolve(..., leave_line_out=True)` używa tylko global+grupa, również po późniejszym dopasowaniu route-level. Zwykła symulacja może wczytać route overrides. `CalibrationAPI` filtruje route przed S/objective, cache'uje graf i utrzymuje procesy dla replikacji; nie wyznacza celu na valid. Warunek `observed` służy dopasowaniu na calib. Prognozy OOS dostają zamiast rzeczywistych końców kursów losowania z banku zbudowanego **wyłącznie z sześciu linii treningowych**; losowanie poprzednika jest niezależne od zakresu wybranych linii.

Leave-line-out zapisuje osobną migawkę `m3-v1-predictions` **przed** odczytaniem opóźnień odłożonych linii do oceny. Wynik `m3-v1` zawiera RMSE średniej MC, opisowy KS rozkładów, ogony, sigma błędu odstępu po pozycji/godzinie oraz slope. Poprzednicy są ustaleni w pełnym GTFS; brak autobusu nie tworzy pary z dalszym poprzednikiem. Małe biny są niewyznaczone. KS nie służy testowi z niezależnymi obserwacjami; krzywe na trzech dniach valid nie dają mocnego CI. Global i grupy nie były ponownie dobierane po tej ocenie.

Po nowych dniach zachowaj global/grupy i calib: `calibration_identity` porównuje SHA sieci, surowych dni calib, boundary i wsparcia, a nowe pliki valid nie zmieniają tej tożsamości. Nowa ocena dostaje nowy katalog; starych prognoz nie nadpisujemy. Przed nową prognozą valid sprawdzamy zgodność GTFS z utrwalonymi kluczami i czasami planowymi.

### Commit modeli i odblokowanie N

Aktualne `configs/calib/loo_freeze.yaml` ma `lol_frozen: true`, commit modeli `dda08506` i SHA wyniku. Poniższa komenda opisuje procedurę dla **nowej** wersji; istniejącego zamrożenia nie nadpisuje. Po commicie zawierającym global/groups tej wersji wykonaj:

```bash
uv run --no-sync -m krakbus.calib.freeze predictions \
  --registry configs/calib \
  --artifact data/processed/calib/leave_line_out/m3-v1 \
  --model-commit "$(git rev-parse HEAD)"
```

Polecenie sprawdza zawartość obu YAML w podanym commicie przez `git show` i zgodność SHA artefaktu, a dopiero potem tworzy `configs/calib/loo_freeze.yaml`. Ten plik należy także zacommitować. Batch oraz publiczne `calibrate-route`/`python -m krakbus.calib.route_cli` odmawiają dopasowania 194/494/139/138/123/**704** bez pasującego zamrożenia. `krakbus.calib.fit` jest wewnętrznym legacy implementatorem; publicznym wejściem jest `route_cli`.

Nowe polecenia konsolowe wymagają odświeżenia instalacji projektu (`uv sync --offline` przy dostępnych zależnościach). Odświeżenie zakończono poza sandboxem po przejściowym błędzie mechanizmu uprawnień; nowe wejścia CLI działają. Przywrócono także grupę geodata. Moduły podane wyżej działają przez `uv run --no-sync`.
