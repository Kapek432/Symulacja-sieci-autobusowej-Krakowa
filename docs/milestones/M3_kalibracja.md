# M3 — Kalibracja (skalowalna → per linia)

**Najpóźniej:** 21.11.2026  
**Tor:** M (+ start batchy N — [N_siec_krakow.md](N_siec_krakow.md))  
**Wymaga:** M1 (czyste opóźnienia + łańcuchy), M2 (silnik + szybka ścieżka z testem równoważności)

**Status:** In progress (18.10.2026). Etap A ukończony; działa fit Optuny per linia i wspólny fit korytarza, checkpoint/resume oraz osobna walidacja pilota. Wykonano ocenę 3 × 64 prób, lokalnego Morrisa z kontrolą MC, dopracowanie fitu 2 × 96 prób i pilot profilu `u.sigma` (288 prób). Wybrany model B2: `refinement617-v1`, d=3.9027951276; warstwy nadal **provisional**. Późna poprawa i różne parametry przy podobnych wynikach wymagają dalszej diagnostyki. Pełny ranking globalnego Morrisa pozostaje niewyznaczony z powodu brakujących statystyk. Otwarte: profile rho/efektu dnia, identyfikowalność, Sobol, gamma, warstwa grupowa/batche i leave-line-out.

[Wyniki i wnioski](../WYNIKI_M3.md) · [Instrukcja](../KALIBRACJA.md) · [Specyfikacja](../superpowers/specs/2026-10-18-m3-calibration-design.md).

## Cel

Dopasować parametry na pilocie **i wspólne `u` na korytarzu** (i domknąć metodę) z uczciwą niepewnością; porównać γ=0 vs γ>0. **API kalibracji od razu per `route_id`**, żeby tor N mógł odpalać batche na całą sieć — nie „jednorazowy skrypt tylko dla 179”. Przed startem batchy N zamrozić prognozy **leave-line-out** dla linii walidacyjnych. Nie zużywać miar walidacyjnych w funkcji celu.

## Wejście

- Zdarzenia (`data/processed/events/`, `load_events`) + `vehicle_chains` (po M1, z flagą `cross_route`)
- Uruchamialny DES (M2) i szybka ścieżka `sim.fast`
- Lista dni kalibracyjnych vs hold-out, lista dni specjalnych (`configs/special_days.yaml`)
- Lista linii walidacyjnych z TEMAT: 194, 494, 139, 138, 123 (+ 704 porównawczo)

## Wyjście

- `configs/calib/global.yaml` — warstwa globalna (`u`, `e_d`, γ) skalibrowana na korytarzu
- `configs/calib/groups.yaml` — warstwa grupowa (pooling dla linii bez własnego fitu i `low_n`)
- `configs/calib/routes/179.yaml` (+ szablon pod inne linie)
- Artefakt Optuna/ABC (best + trials); tabela γ=0 vs γ>0
- Raport wrażliwości (Morris / Sobol)
- `data/processed/calib/leave_line_out/` — zamrożone symulacje i metryki linii walidacyjnych z warstwy global/grupa
- CLI: `calibrate-route --route <id>` oraz `calibrate-batch` (choćby batch=[179])

## Kolejność

### A. Split i wektor S

- [x] Ustawić dni kalibracji vs walidacji (zapisane w YAML; nie tylko w głowie), zbalansowane względem wersji rozkładu; dni specjalne poza próbą; tylko dni ze statusem `complete` w `days.csv`
- [x] **Zamrozić listę dni kalibracyjnych** w `configs/days_split.yaml` (data zamrożenia + hash `manifest.json`) przy starcie pierwszego runu kalibracji. Reguła dla dni, które przyjdą później: każdy nowy dzień `complete` dostaje automatycznie rolę `valid` (walidacja out-of-time), nigdy `calib`
- [x] Każdy artefakt kalibracji zapisuje migawkę danych: listę użytych dni i hash `manifest.json`. Ponowna kalibracja na większej liczbie dni = świadoma decyzja z nową migawką, opisana w raporcie
- [x] Aktualizacja po dopływie danych: raport nowych dni complete i przejść provisional → complete, odświeżenie valid bez fitu oraz jawne rozszerzenie calib do nowej wersji splitu/eksperymentu; dry-run, zachowany pierwotny hold-out i odtwarzalność starych snapshotów (decyzja 8, spec M3 A1)
- [x] Zaimplementować funkcję `summarize(events) → S` wspólną dla obs i sim
- [x] Składowe S (minimum):
  - kwantyle przyrostu opóźnienia na odcinkach (np. po okresie dnia)
  - krzywa pochłaniania / reset na pętli (vs zapas)
  - korelacja opóźnień kolejnych kursów w łańcuchu
  - (tylko dla warstwy `u`) korelacja opóźnień różnych linii na wspólnych odcinkach korytarza, uśredniona po dniu
- [x] **Nie wkładać do S:** slope σ_e, pełny wzór dobowy σ_e, wzór dobowy korelacji między liniami, korelacje na liniach spoza korytarza — zostają na M4
- [x] Skale `s_k` (np. std z danych) i wagi `w_k` w configu

### B. Odległość i optymalizacja

- [x] d(S_sim, S_obs) = Σ w_k | (S_sim,k − S_obs,k) / s_k |
- [x] Wybrać narzędzie: **Optuna** (szybszy start) lub ABC-SMC (jeśli chcecie pełny bayesowski vibe)
- [ ] Przestrzeń parametrów: a (dryf / okres×odcinek uproszczone), skala/ogon η, parametry u, ℓ_min, rozkład δ, e_d (efekt dnia), opcjonalnie γ
- [ ] Osobne runy lub flaga: γ=0 (bazowy) vs γ wolne
- [ ] Multistart / wystarczająco dużo trialów; seed runów zapisany
- [ ] Joby przy γ=0 liczone szybką ścieżką; γ>0 tylko SimPy

Pierwszy budżet pilota obejmuje lokalne parametry (dryf, eta, pętla), stałe seedy i baseline; nie jest dowodem zbieżności ani dopasowaniem `u`/efektu dnia. Szczegóły i wznowienie: [instrukcja](../KALIBRACJA.md).

### Osobna ocena pilota

- [x] `validate-calibration`: wybrany model i frozen objective przypięte do fitu; ocena na trzech dniach valid bez refitu, pełne raportowanie braków i niezmienna migawka. [Instrukcja](../KALIBRACJA.md).
- [x] Kontrola runtime i GTFS: brak kursu/przystanku lub zmiana metadanych nie skraca po cichu próby; kontekst valid nie może być użyty jako calib.

### B2. Wspólne `u` na korytarzu

Na samym 179 `u` zlewa się z `a` i `η` — wyróżnia je korelacja między liniami. Obecne calib daje 14 aktywnych par u (po 5 dni); para 124–174 bez wsparcia. Model ma już parametry lokalne per linia pod wspólnym u. `calibrate-corridor` liczy jeden przebieg sieci i zapisuje warstwy provisional; nie uznajemy pierwszego budżetu za zbieżny fit globalny.

- [x] Wspólny job fitu u.sigma/rho i SD efektu dnia na 179/169/174/173/144/124 naraz, z wolnymi parametrami route-level i opcjonalnym warm-startem. Pierwszy budżet 30 prób; okno i struktura przestrzenna ustalone jak w M2, warstwy nadal provisional.
- [x] Diagnostyka budżetu/stabilności: 3 niezależne restarty × 64 próby, krzywe 32/64, rozrzut parametrów i dodatkowe seedy DES na calib. Wynik needs_further_work; punkt „wystarczająco dużo trialów” pozostaje otwarty. [Wyniki i odtworzenie](../KALIBRACJA.md#b2--stabilność-i-budżet).
- [x] Lokalne dopracowanie od treningowego best: nowe niezależne 617/618 × 96, wszystkie 51 parametrów zmienne w zakresie poprzedniego Morrisa; ten sam frozen objective. Poprawa d 12.41%/11.30%, na dodatkowych seedach 11.35%/10.90%. Diagnoza nadal needs_further_work (późna poprawa i rozstęp parametrów); warstwy provisional.
- [ ] Porównanie: `u` z samego 179 vs `u` z korytarza — jeśli się różnią, raportujemy to jako argument za decyzją
- [ ] Zamrozić warstwę globalną (`global.yaml`) do reuse w jobach per linia

### C. Wrażliwość (SALib)

- [x] CLI screen-calibration: SALib, frozen objective, mapowanie log, checkpoint/resume, równoległe oceny i niezmienny raport; pierwszy projekt 8 × 52 wykonany w całości.
- [ ] Morris (screening) na parametrach — pierwszy projekt ma 95/416 nieważnych punktów i 3/8 kompletnych trajektorii, więc pełny ranking niewyznaczony. Odtworzony przykład: zerowa wariancja początku kursu → nieokreślona korelacja łańcucha. Najpierw rozwiązać dziedzinę statystyk, bez imputacji lub wybierania poprawnych trajektorii; [szczegóły](../KALIBRACJA.md#c--screening-wrażliwości-morrisa).
- [x] Lokalny Morris wokół treningowego best: promień 10% pierwotnych zakresów (log tam, gdzie fit), 416/416 poprawnych punktów, wstępny ranking wpływu na S i d. Nie dowodzi poprawności całej przestrzeni ani identyfikowalności; bez automatycznej redukcji parametrów.
- [x] Odporność lokalnego rankingu na MC: dodatkowe 416 poprawnych punktów dla DES 404/505/606 przy tym samym projekcie. W porównaniu z 101/202/303: Spearman d=0.919, top10 wspólne 10/10; ważone cechy=0.977 i 9/10. Dwie grupy dają opisowy wynik lokalny, bez automatycznej selekcji/zamrożenia.
- [x] Pilot profilu u.sigma z reoptymalizacją pozostałych 50 parametrów: 3 wartości × 2 restarty × 48 prób, 288 COMPLETE. Niski punkt gorszy; dwie wyższe wartości nierozstrzygnięte przy rozrzucie optymalizacji. To nie CI/pełna identyfikowalność; profile rho/efektu dnia otwarte. [Zbiorcze wyniki](../WYNIKI_M3.md).
- [ ] Sobol na istotnych (kosztowne — mniej parametrów, mniej N jeśli trzeba)
- [ ] Wynik: które parametry realnie ruszają S; które są płaskie / niezidentyfikowalne

### D. Wydajność + API pod sieć

- [ ] Profil jednego runu doby: wąskie gardło?
- [ ] Równoległe replikacje; cache grafu GTFS
- [ ] `summarize` i objective przyjmują filtr `route_id`
- [ ] Zapis/odczyt parametrów route-level + warstwa grupowa + warstwa globalna
- [ ] Warunek brzegowy łańcuchów międzyliniowych: w jobie jednej linii kurs, który w łańcuchu następuje po kursie innej linii, startuje z obserwowanym opóźnieniem końca tamtego kursu (dni kalibracyjne) albo z rozkładu empirycznego (scenariusze)
- [x] Smoke: ten sam job na drugiej linii z rankingu (np. 169) — nawet jeśli wynik wstępny
- [x] Checkpoint trialów (crash-safe) pod długie batche N

### E. Identyfikowalność γ i interakcje autobus–autobus (decyzja 9 A)

- [ ] Przypomnienie z danych: FE okno×odcinek dawało γ≈0 — powtórzyć na czystym M1
- [ ] Postój a odstęp w danych: obserwowany postój `dep_ts − arr_ts` (zdarzenia `dep_good`, bez pierwszego i ostatniego przystanku) vs odstęp do poprzedniego autobusu na tym słupku, w trzech wariantach: ta sama linia i kierunek, dowolna linia, tylko inna linia. Efekty stałe słupek × okno (żeby nie mylić z ruchliwością przystanku i porą dnia), osobno krótkie i długie odstępy
- [ ] Blokowanie na przystanku: czy przyjazd w ciągu kilkudziesięciu sekund po innym autobusie na tym samym słupku wydłuża postój albo opóźnia odjazd (próg z danych, do configu)
- [ ] Rozszerzenie silnika SimPy: `gamma_scope: route | stop` (odstęp liczony do poprzedniego autobusu tej samej linii albo dowolnej linii na słupku) i opcjonalny składnik blokowania; testy D z M2 dla nowych wariantów (zerowy szum, γ = 0 → wynik bez zmian; jeden opóźniony autobus → następny innej linii na wspólnym słupku dostaje składnik)
- [ ] W symulacji: czy γ>0 (oba zakresy) poprawia S na hold-in bez psucia prostoty?
- [ ] Werdykt roboczy do raportu: bazowo γ=0 / γ>0 z uzasadnieniem (nie musi być „sensacyjny”); przedział γ zgodny z danymi idzie do scenariusza zbijania w M5 E

### F. Leave-line-out (przed batchami N na liniach walidacyjnych)

- [ ] Warstwa grupowa (`groups.yaml`) skalibrowana bez danych linii walidacyjnych; reguła przypisania linii do grupy jawna (np. częstotliwość, długość, udział wspólnych odcinków z korytarzem)
- [ ] Dla 194, 494, 139, 138, 123, 704: symulacja z warstwy global + grupa na dniach kalibracyjnych i walidacyjnych, metryki z M4 C; zapis do `data/processed/calib/leave_line_out/` z hashem configu
- [ ] Zamrożenie: commit configu + hash wyników; tor N może kalibrować te linie dopiero po tym kroku (rejestr N ma flagę `lol_frozen`)

## Definition of Done

- Parametry 179 (γ=0) odtwarzają S na dniach kalibracyjnych w akceptowalnym d; jest wariant γ>0.
- Lista dni kalibracyjnych zamrożona w `configs/days_split.yaml`, artefakty mają migawkę danych.
- `u` skalibrowane wspólnie na korytarzu i zamrożone w `global.yaml`.
- Morris (+ komentarz identyfikowalności).
- Istnieje **powtarzalny** job per `route_id` (nie tylko notebook „dla 179”) z warunkiem brzegowym dla łańcuchów międzyliniowych.
- Prognozy leave-line-out dla linii walidacyjnych zamrożone.
- Tor N może wystartować batch korytarza bez przepisywania calib.

## Pułapki

- Kalibracja na slope σ_e = brak niezależnej walidacji później.
- Za bogaty wektor a_{p,s} na każdy odcinek → overfitting; grupy (okres × typ odcinka).
- Nie ruszać dni walidacyjnych „żeby poprawić fit”.
- Nie dokładać nowych dni do kalibracji przy każdym wgraniu — wyniki przestają być porównywalne i powtarzalne.
- Nie odkładać API per-route „na M6” — wtedy nie zdążycie city-wide.
- Kalibracja linii walidacyjnej przed zamrożeniem leave-line-out = utrata walidacji przestrzennej z TEMAT.
- `u` z jednej linii przeniesione na miasto = zakłócenia wspólne niezidentyfikowane, a korelacje między liniami w sim przypadkowe.
