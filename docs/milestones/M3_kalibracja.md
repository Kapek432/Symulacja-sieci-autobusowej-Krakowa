# M3 — Kalibracja (skalowalna → per linia)

**Najpóźniej:** 21.11.2026  
**Tor:** M (+ start batchy N — [N_siec_krakow.md](N_siec_krakow.md))  
**Wymaga:** M1 (czyste opóźnienia + łańcuchy), M2 (silnik + szybka ścieżka z testem równoważności)

**Status:** Done (18.10.2026), wersja operacyjna do M4. Ukończone A–F: profile 96, rozszerzony fit 2 × 128, dodatni Morris 416/416 i warunkowy Sobol 1280/1280, interakcje, cache/parallel/API, grupy 2 × 96 i batch 179 × 64. Global/grupy i route 179 są w `configs/calib/`; prognozy 6 linii na 5 calib+3 valid mają SHA w `loo_freeze.yaml` oraz commit modeli `dda08506`. Zamrożenie punktu operacyjnego nie oznacza unikalnej identyfikacji parametrów ani dobrej walidacji: RMSE valid 241–418 s, zaniżone ogony (zwłaszcza 704). Ograniczenia i rozrzut optymalizacji/MC zachowane w raporcie.

[Wyniki i wnioski](../results/WYNIKI_M3.md) · [Instrukcja](../model/KALIBRACJA.md) · [Specyfikacja](../superpowers/specs/2026-10-18-m3-calibration-design.md).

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
- [x] Przestrzeń parametrów: a (dryf / okres×odcinek uproszczone), skala/ogon η, parametry u, ℓ_min, rozkład δ, e_d (efekt dnia), opcjonalnie γ
- [x] Osobne runy lub flaga: γ=0 (bazowy) vs γ wolne
- [x] Multistart / wystarczająco dużo trialów; seed runów zapisany
- [x] Joby przy γ=0 liczone szybką ścieżką; γ>0 tylko SimPy

Pierwszy budżet pilota obejmuje lokalne parametry (dryf, eta, pętla), stałe seedy i baseline; nie jest dowodem zbieżności ani dopasowaniem `u`/efektu dnia. Szczegóły i wznowienie: [instrukcja](../model/KALIBRACJA.md).

### Osobna ocena pilota

- [x] `validate-calibration`: wybrany model i frozen objective przypięte do fitu; ocena na trzech dniach valid bez refitu, pełne raportowanie braków i niezmienna migawka. [Instrukcja](../model/KALIBRACJA.md).
- [x] Kontrola runtime i GTFS: brak kursu/przystanku lub zmiana metadanych nie skraca po cichu próby; kontekst valid nie może być użyty jako calib.

### B2. Wspólne `u` na korytarzu

Na samym 179 `u` zlewa się z `a` i `η` — wyróżnia je korelacja między liniami. Obecne calib daje 14 aktywnych par u (po 5 dni); para 124–174 bez wsparcia. Model ma już parametry lokalne per linia pod wspólnym u. `calibrate-corridor` liczy jeden przebieg sieci i zapisuje warstwy provisional; nie uznajemy pierwszego budżetu za zbieżny fit globalny.

- [x] Wspólny job fitu u.sigma/rho i SD efektu dnia na 179/169/174/173/144/124 naraz, z wolnymi parametrami route-level i opcjonalnym warm-startem. Pierwszy budżet 30 prób; okno i struktura przestrzenna ustalone jak w M2, warstwy nadal provisional.
- [x] Diagnostyka budżetu/stabilności: 3 niezależne restarty × 64 próby, krzywe 32/64, rozrzut parametrów i dodatkowe seedy DES na calib. Wynik pierwszego badania needs_further_work; później wykonano profile 96, fit 128 i MC 30. Wersję operacyjną zamrożono bez twierdzenia o globalnej zbieżności. [Wyniki i odtworzenie](../model/KALIBRACJA.md#b2--stabilność-i-budżet).
- [x] Lokalne dopracowanie od treningowego best: nowe niezależne 617/618 × 96, wszystkie 51 parametrów zmienne w zakresie poprzedniego Morrisa; ten sam frozen objective. Poprawa d 12.41%/11.30%, na dodatkowych seedach 11.35%/10.90%. Diagnoza nadal needs_further_work (późna poprawa i rozstęp parametrów); warstwy provisional.
- [x] Porównanie: `u` z samego 179 vs `u` z korytarza — jeśli się różnią, raportujemy to jako argument za decyzją
- [x] Zamrozić warstwę globalną (`global.yaml`) do reuse w jobach per linia

### C. Wrażliwość (SALib)

- [x] CLI screen-calibration: SALib, frozen objective, mapowanie log, checkpoint/resume, równoległe oceny i niezmienny raport; pierwszy projekt 8 × 52 wykonany w całości.
- [x] Morris na jawnie dodatniej dziedzinie delta_sd≥0.001 s: 416/416, 8/8 trajektorii, pełny ranking warunkowy. Wszystkie 95 nieważnych punktów pierwotnego projektu odtworzone: zerowa wariancja startu i nieokreślona korelacja. Pierwotna dziedzina zawierająca deterministyczny reset nadal nie ma pełnego rankingu; bez imputacji i wybierania trajektorii; [szczegóły](../model/KALIBRACJA.md#c--screening-wrażliwości-morrisa).
- [x] Lokalny Morris wokół treningowego best: promień 10% pierwotnych zakresów (log tam, gdzie fit), 416/416 poprawnych punktów, wstępny ranking wpływu na S i d. Nie dowodzi poprawności całej przestrzeni ani identyfikowalności; bez automatycznej redukcji parametrów.
- [x] Odporność lokalnego rankingu na MC: dodatkowe 416 poprawnych punktów dla DES 404/505/606 przy tym samym projekcie. W porównaniu z 101/202/303: Spearman d=0.919, top 10 wspólne 10/10; ważone cechy=0.977 i 9/10. Dwie grupy dają opisowy wynik lokalny, bez automatycznej selekcji/zamrożenia.
- [x] Pilot profilu u.sigma z reoptymalizacją pozostałych 50 parametrów: 3 wartości × 2 restarty × 48 prób, 288 COMPLETE. Niski punkt gorszy; dwie wyższe wartości nierozstrzygnięte przy rozrzucie optymalizacji. To nie CI/pełna identyfikowalność. [Zbiorcze wyniki](../results/WYNIKI_M3.md).
- [x] Pilotaże profili u.rho i SD efektu dnia: po 288 COMPLETE, zero FAIL, ten sam source/objective/budżet. Rho lepsze na dolnej granicy lokalnego zakresu; efekt dnia z dużym rozrzutem restartów i późną poprawą 2.20%. Bez zamrożenia; dalszy budżet i granice otwarte. [Wyniki i decyzja](../results/WYNIKI_M3.md#łączna-decyzja-po-trzech-profilach).
- [x] Sobol na istotnych (kosztowne — mniej parametrów, mniej N jeśli trzeba)
- [x] Wynik: które parametry realnie ruszają S; które są płaskie / niezidentyfikowalne

### D. Wydajność + API pod sieć

- [x] Profil jednego runu doby: wąskie gardło?
- [x] Równoległe replikacje; cache grafu GTFS
- [x] `summarize` i objective przyjmują filtr `route_id`
- [x] Zapis/odczyt parametrów route-level + warstwa grupowa + warstwa globalna
- [x] Warunek brzegowy łańcuchów międzyliniowych: w jobie jednej linii kurs, który w łańcuchu następuje po kursie innej linii, startuje z obserwowanym opóźnieniem końca tamtego kursu (dni kalibracyjne) albo z rozkładu empirycznego (scenariusze)
- [x] Smoke: ten sam job na drugiej linii z rankingu (np. 169) — nawet jeśli wynik wstępny
- [x] Checkpoint trialów (crash-safe) pod długie batche N

### E. Identyfikowalność γ i interakcje autobus–autobus (decyzja 9 A)

- [x] Przypomnienie z danych: FE okno×odcinek dawało γ≈0 — powtórzyć na czystym M1
- [x] Postój a odstęp w danych: obserwowany postój `dep_ts − arr_ts` (zdarzenia `dep_good`, bez pierwszego i ostatniego przystanku) vs odstęp do poprzedniego autobusu na tym słupku, w trzech wariantach: ta sama linia i kierunek, dowolna linia, tylko inna linia. Efekty stałe słupek × okno (żeby nie mylić z ruchliwością przystanku i porą dnia), osobno krótkie i długie odstępy
- [x] Blokowanie na przystanku: czy przyjazd w ciągu kilkudziesięciu sekund po innym autobusie na tym samym słupku wydłuża postój albo opóźnia odjazd (próg z danych, do configu)
- [x] Rozszerzenie silnika SimPy: `gamma_scope: route | stop` (odstęp liczony do poprzedniego autobusu tej samej linii albo dowolnej linii na słupku) i opcjonalny składnik blokowania; testy D z M2 dla nowych wariantów (zerowy szum, γ = 0 → wynik bez zmian; jeden opóźniony autobus → następny innej linii na wspólnym słupku dostaje składnik)
- [x] W symulacji: czy γ>0 (oba zakresy) poprawia S na hold-in bez psucia prostoty?
- [x] Werdykt roboczy do raportu: bazowo γ=0 / γ>0 z uzasadnieniem (nie musi być „sensacyjny”); przedział γ zgodny z danymi idzie do scenariusza zbijania w M5 E

### F. Leave-line-out (przed batchami N na liniach walidacyjnych)

- [x] Warstwa grupowa (`groups.yaml`) skalibrowana bez danych linii walidacyjnych; reguła przypisania linii do grupy jawna (np. częstotliwość, długość, udział wspólnych odcinków z korytarzem)
- [x] Dla 194, 494, 139, 138, 123, 704: symulacja z warstwy global + grupa na dniach kalibracyjnych i walidacyjnych, metryki z M4 C; zapis do `data/processed/calib/leave_line_out/` z hashem configu
- [x] Zamrożenie: commit configu + hash wyników; tor N może kalibrować te linie dopiero po tym kroku (rejestr N ma flagę `lol_frozen`)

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

## Dowody zamknięcia i ograniczenia

- Global: expanded1017, d 3.675760; sigma 26.944233 s, rho 0.732930, SD dnia 1.521984 s. Profile wskazują kompensacje, MC 30 nie rozstrzyga bliskich modeli. Dla 90 replikacji d 3.716697 vs pierwotny 5.710216. To jawnie wersjonowany punkt operacyjny, nie CI parametrów.
- Osobny 179 z wolnymi globalnymi: sigma 13.315/16.434 s, rho 0.114/0.062, SD dnia 1.135/2.409 s. Brak cech między liniami; różnice wspierają wspólny fit korytarza. Cel lokalny ma inne cechy, więc wartości d nieporównywalne.
- Grupy frequent/regular: próg GTFS 1155 s z treningu 6, budżet 2 × 96; d 3.075264/3.339707, dodatkowe seedy 3.252127/3.353705. Początkowa mediana: 3.594472; rozrzut/późny postęp jawne. Pooled fallback jest medianą locals, nie osobną MLE. Bez heldout 6 w fit/banku.
- Batch 179: 64 COMPLETE, d 3.833190→2.242950, globalne parametry stałe. Global+group+route zapis/odczyt i blokada kalibracji odłożonych linii mają testy.
- Gamma: warunkowe route/stop, cztery joby × 16, oraz porównanie wariantów blokowania. Maksimum zysku 1.23% < próg 2%; roboczo gamma=0/gain=0. **Nie wyznaczono CI gamma zgodnego z danymi**; zakres 0–0.1 do M5 jest eksploracją, nie przedziałem ufności. Stwierdzenie tego ograniczenia zastępuje pozorną precyzję.
- Leave-line-out: 601872 zdarzenia MC, 48/48 route×day ze wsparciem, wszystkie 6 na calib/valid. Wynik `data/processed/calib/leave_line_out/m3-v1`, SHA `aac3c6db808deee5416cc8fa9e163b30cef0043e4e9e87ac84602fe95a5ab365`. Predykcje SHA `cc035ff5a6553570a2c95ad1289e85dc0f096f13476cd8d6d98292aa4d3cfca3` zapisane przed oceną opóźnień. Rejestr `loo_freeze.yaml` pozwala rozpocząć N, także 704 przeniesioną do batcha 3.
- M4 pozostaje osobnym etapem: baseline'y, ablacje, CI całych dni, wzór korelacji i rzetelna ocena błędów poza treningiem. Nie dostrajano modelu po wynikach OOS.

## Dodatkowy eksperyment chronological-v1 dla 179 - dane do 27.10.2026 (#66)

- [x] Odrębne dane przetworzone, kontrola jakości/DST, zamrożony split 11 calib / 4 valid i protokół przed optymalizacją; stare M3-M5 pozostają bez zmian.
- [x] Ponowne dopasowanie 8 parametrów lokalnych: dwa restarty po 64 triale, wybór na calib, minimum czasu odcinka 1 s zachowane w silnikach i kontrakcie fitu.
- [x] Niezależna ocena valid i diagnostyka 10 seedów, ogonów, mediany, pętli, chronologii oraz częstości technicznego minimum; zapis konfiguracji i [raportu](../results/REKALIBRACJA_179_20261027.md).

Ograniczenie: pełny score valid jest niedostępny przez dwie rzadkie cechy pętli (19/21 dostępnych), a wynik mediany i ogona jest mieszany. To kandydat warunkowy, bez automatycznej aktywacji; globalne składniki i gamma pozostają ustalone. Powyższe punkty potwierdzają wykonanie eksperymentu i jawnej oceny, nie udowodnienie przewagi ani identyfikacji parametrów. Dalsze niezależne dni i pełniejsze wsparcie pętli wymagają odrębnej oceny bez refitu na dotychczasowym valid.
