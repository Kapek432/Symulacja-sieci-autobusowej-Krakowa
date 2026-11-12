# Wyniki i wnioski M3

## Aktualizacja 12.11.2026

Nowy rejestr obejmuje 148 indywidualnych dopasowań i 99,94% poprawnych przyjazdów treningowych. Wspólny fit, grupy i prognozy leave-line-out powstały ponownie; pełną ocenę ich metryk oraz porównanie z lokalnymi fitami ukończono. [Wyniki przenoszenia modelu](PRZENOSZENIE_DES_NA_INNE_LINIE.md).

[Aktualne porównanie modeli](POROWNANIE_MODELI_CALEJ_SIECI.md) - [pełny stan i zakres przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Archiwum wyników sprzed poprawki startów

Poniższe liczby DES dokumentują wcześniejszą wersję modelu i nie opisują nowego rejestru. Części oparte wyłącznie na GPS lub rozkładzie nie zależą od reguły startów.

Aktualizacja: 18.10.2026. To zbiorczy rejestr badań; po kolejnych eksperymentach dopisujemy wynik, ograniczenia i dalszą decyzję. Historia prac: [DZIENNIK](../DZIENNIK.md). Komendy i metody: [KALIBRACJA](../model/KALIBRACJA.md). Surowe artefakty w `data/` pozostają poza Git.

## Stan na dziś

- Działa powtarzalna kalibracja per linia i wspólna kalibracja korytarza z checkpoint/resume.
- Aktualny kandydat wybrany na treningu: `expanded-v1/seed-1017`, d=3.6757599778; punkt operacyjny **frozen_for_validation** w `configs/calib/global.yaml`; nie jest unikalną estymatą parametrów.
- Ukończone profile 48→96 z identycznymi prefiksami, rozszerzony fit 2 × 128 i diagnoza 30 grup MC. Ranking bliskich modeli pozostaje niepewny; bez twierdzenia o globalnej zbieżności lub CI parametrów.
- Kompletny Morris na jawnej dodatniej dziedzinie (416/416), warunkowy Sobol 8 parametrów (1280/1280) oraz analiza danych i wariantów gamma/blokowania. Szczegóły i ograniczenia poniżej.

## Wspólna podstawa eksperymentów

- Migawka: `data/processed/calib/m3-a-corridor-v2`; manifest dd5a166abd0e2966, split s-2a3c21f60441e1b2.
- Calib: 05/07/09/12/13.10.2026; valid: 06/08/14.10.2026.
- Korytarz: 124/144/169/173/174/179; 122 aktywne cechy, 51 parametrów, gamma=0. Uwaga: lokalny pilot 179 miał inny zestaw cech, więc jego d nie porównujemy bezpośrednio z d korytarza.
- Dopasowanie: DES 101/202/303; dodatkowa ocena MC: 404/505/606. Bez dobierania parametrów na valid. Ocena warunkowa używa obserwowanych boundary spoza zakresu linii.

## Rejestr ukończonych badań

### Pilot 179 i osobna walidacja

- Artefakty: `calib_runs/pilot179-v2`, `calib_validation/pilot179-valid-v2` (pod `data/processed/`).
- Valid, 19 cech: baseline d=5.9689114010, model d=4.9166535499, pełne cechy.
- Wniosek: lokalna poprawa na trzech dniach valid; nie identyfikacja globalnego u ani dowód generalizacji na całą sieć. Bez refitu na valid.

### Globalne B2: multistart 3 × 64

- Artefakty: `calib_runs/corridor-independent-{517,518,519}-v2`; diagnoza `calib_stability/b2-budget64-independent-v2/report`.
- Baseline d=5.7371070979; minima 4.6544580559 / 4.4903487812 / 4.4556429746. Na dodatkowych seedach: 5.0674764223 / 4.8474417286 / 4.5524657894, baseline=5.5722885563.
- Wniosek: poprawa, ale późny postęp i różne parametry globalne; needs_further_work. Rozrzut restartów nie jest CI parametrów.
- Wyłączone dowody: wcześniejsze restarty z sumowaniem master_seed+trial_number miały nakładające się strumienie. Naprawione SeedSequence[master_seed, trial_number]; nowe restarty bez wspólnych kandydatów poza baseline.

### Morris na pełnych granicach

- Artefakty: `calib_sensitivity/morris-parallel-v2/report`, `morris-diagnosis-v1`.
- 416 ocen: 321 kompletne, 95 nieważnych; tylko 3/8 kompletnych trajektorii. Pełny ranking niewyznaczony, bez imputacji lub wycinania trajektorii.
- Odtworzony punkt 163, seed 101: chain/173/correlation niewyznaczona; 456 początków kolejnych kursów zawsze 120 s (SD=0). Nie udowodniono, że wszystkie inne braki mają tę samą przyczynę.
- Wniosek: pełna prostokątna przestrzeń dopuszcza nieokreślone korelacje. Dziedzina globalnych statystyk pozostaje otwarta.

### Pełna diagnoza nieważnych punktów Morrisa

Uzupełnienie diagnozy pełnej przestrzeni (18.10): `calib_sensitivity/morris-domain-audit-v1/report` odtwarza **wszystkie 95 invalid** na trzech pierwotnych seedach oraz pięć równomiernie rozmieszczonych poprawnych kontroli. Wszystkie braki odtworzone, kontrole poprawne. Łącznie 200 brakujących cech seed×punkt: chain correlation dla linii 124 (48), 144 (38), 173 (75), 174 (9), 179 (30). Każdy przypadek: SD startu = 0, SD końca > 0 i delta_sd = 0. Nie znaleziono innego mechanizmu w tych 95 punktach. Skrypt i tabela dowodów zapisane w artefakcie, SHA poprawne.

Osobny projekt `morris-positive-domain-v1` bada szerokie granice przy delta_sd ≥ 0.001 s (próg numeryczny z configu). Test punktu 163 przy 1e-6 i 1e-3 s daje komplet cech; korelacja 173/seed 101 około 0.042434 zamiast NaN. Pełne 416/416 punktów i 8/8 trajektorii ukończone; ranking tej dodatniej dziedziny jest dostępny. Definicja S, skale i wagi niezmienione; wykluczenie deterministycznego podmodelu jest jawne. Tego rankingu nie wolno przypisywać oryginalnej dziedzinie zawierającej delta_sd=0 ani interpretować jako CI/identyfikowalności.

### Lokalny Morris i odporność MC

- Artefakty: `calib_sensitivity/morris-local10-v1/report`, `morris-local10-mc2-v1/report`, `local10-mc-comparison-v1`.
- Promień 0.1 pierwotnych współrzędnych liniowych/log wokół fit 519. Obie grupy seedów: 416/416 poprawnych punktów; 8 trajektorii.
- Spearman rankingu d=0.9186425339, top 10 wspólne 10/10; dla sumy ważonych μ* cech=0.9766515837 i 9/10.
- Największy ważony wpływ na S: u.sigma i skale eta linii 173/174/124/169/144. Dla d także drift.poza 179.
- Wniosek: podobna czołówka lokalnego rankingu w dwóch grupach seedów. Brak NaN nie dowodzi poprawności każdego punktu otoczenia; wyniki lokalne, nie identyfikowalność. Bootstrap μ* dotyczy estymatora efektu, nie CI parametrów/danych.

### Lokalny fit B2: 2 × 96

- Artefakty: `calib_runs/refinement{617,618}-v1`; diagnoza `calib_stability/refinement-v1/report`.
- Nowy baseline=4.4556429746; minima 617=3.9027951276, 618=3.9520427216 (poprawa 12.41%/11.30%). Dodatkowe seedy: baseline 4.5524657894, modele 4.0358049167/4.0564493209 (11.35%/10.90%). Wszystkie 192 próby COMPLETE, brak wspólnych kandydatów poza baseline.
- Wniosek: poprawa dopasowania utrzymuje się na dodatkowych realizacjach. Nadal needs_further_work: późna poprawa 617=3.64%, globalne parametry różne przy zbliżonych score. Rozstępy odnoszą się do lokalnych bounds, nie pierwotnych szerokich zakresów.
- Wybrany treningowo model 617: nie wybierano zwycięzcy na dodatkowych seedach ani valid. Osiem parametrów lokalnych blisko granicy badanego zakresu; dalszy budżet/granice wymagają jawnego projektu.

### Pilotaż profilu u.sigma_s

- Artefakt: `calib_profiles/u-sigma-v1/report` (pod `data/processed/`), [wykres](../../data/processed/calib_profiles/u-sigma-v1/report/profile.png).
- Źródło: refinement617-v1; te same lokalne bounds, 50 pozostałych parametrów dopasowywanych w każdym punkcie. Trzy ustalone wartości × dwa restarty 817/818 × 48 prób = 288 COMPLETE, bez invalid/valid lub zmiany objective. DES 101/202/303, pięć calib.
- Wartości u.sigma_s: 16.354138 /19.328146 /24.354138; minima d: 4.138542 /3.826312 /3.808539. Bez dopasowania nuisance: 4.169801 /3.902795 /3.876488. Rozstępy dwóch restartów: 0.02905 /0.07631 /0.06795.
- Wniosek: w pilocie niski punkt daje gorszy wynik, a różnica dwóch wyższych (0.01777) jest mniejsza od rozstępów ograniczonej optymalizacji. Brak podstaw do jednoznacznego zamrożenia u.sigma. Trzy punkty i po 48 prób nie wyznaczają CI lub prawdziwego minimum po pozostałych parametrach.
- Ograniczenia: po 4–7 nuisance blisko lokalnych granic. Brak przekroczenia progu późnej poprawy 2% nie dowodzi zbieżności w 50 wymiarach. Nie utożsamiać rozstępu restartów z niepewnością danych.
- Decyzja: zachować jako diagnostykę, bez zastąpienia wybranego modelu B2 kandydatem z profilu. Dalej profile u.rho/efektu dnia i jawny projekt zwiększenia budżetu/gęstości siatki.

### Pilotaż profilu u.rho

- Artefakt: `calib_profiles/u-rho-v1/report` (pod `data/processed/`), [wykres](../../data/processed/calib_profiles/u-rho-v1/report/profile.png). Projekt: [profile globalne](../superpowers/plans/2026-10-18-m3-global-profiles.md).
- Źródło refinement617-v1, te same granice i frozen objective; 50 pozostałych parametrów wolnych. Trzy wartości × restarty 817/818 × 48 prób = 288 COMPLETE, zero FAIL. Seedy samplera jak w profilu sigma, więc osobnych profili nie traktujemy jako dodatkowych niezależnych restartów tego samego problemu.
- Wartości rho: 0.463423 / 0.618311 / 0.653423; minima d: 3.841460 / 3.871966 / 3.879653. Bez reoptymalizacji: 3.883872 / 3.902795 / 3.907675. Gorsze wyniki restartów: 3.848922 / 3.897567 / 3.907675; rozstępy 0.00746 / 0.02560 / 0.02802.
- Wniosek: oba ograniczone restarty w najniższym punkcie dały mniejsze d niż oba restarty w pozostałych punktach. Minimum znajduje się na dolnej granicy badanego lokalnego zakresu; nie ustala to optimum poza nim ani nie wyznacza CI. Różnica minimum środka względem dolnego punktu wynosi 0.03051.
- Ograniczenia: 1–7 pozostałych parametrów przy granicach; największa późna poprawa 0.90% (próg 2%), co nie dowodzi zbieżności w 50 wymiarach. Decyzja: wskazówka do przyszłego projektu granic/budżetu, bez zamrożenia rho i bez zmiany wybranego modelu B2. SHA poprawne, wykres obejrzany.

### Pilotaż profilu efektu dnia

- Artefakt: `calib_profiles/day-effect-v1/report` (pod `data/processed/`), [wykres](../../data/processed/calib_profiles/day-effect-v1/report/profile.png). Ten sam projekt i źródło jak rho/sigma: 3 punkty × 2 restarty × 48 prób, 288 COMPLETE, zero FAIL; 50 pozostałych parametrów wolnych.
- Stałe SD efektu dnia: 0.211227 / 0.809205 / 1.411227 s/odcinek. Minima d: 3.829910 / 3.778923 / 3.733120; bez reoptymalizacji: 3.921969 / 3.902795 / 3.885293. Gorsze restarty: 3.852517 / 3.829770 / 3.851710; rozstępy 0.02261 / 0.05085 / 0.11859.
- Wniosek: minima maleją w stronę górnej granicy, ale różnica minimum środka i górnego punktu (0.04580) jest mniejsza od rozstępu w górnym punkcie (0.11859). Kolejność środka/góry jest różna w obu restartach. Nie rozstrzygamy optymalnego SD.
- Ograniczenia: późna poprawa środkowego punktu/restartu 818 wynosi 2.20% (próg 2%), a 2–8 pozostałych parametrów jest blisko granic. Wymaga to dalszego budżetu, nie odczytywania CI z trzech punktów. SHA poprawne, wykres obejrzany.

### Łączna decyzja po trzech profilach

- Zweryfikowano wspólne źródło best (SHA `580748a680fcb735a92f2d42242533a7c8893c379574c8ff743d8cf7df26c6d1`), migawkę, ustawienia, granice i budżety wszystkich trzech profili. Pozostałe parametry są dopasowywane osobno, więc minima profili nie są trzema pomiarami tego samego modelu.
- Rho: sugestia dalszego sprawdzenia dolnej granicy. Sigma: nierozstrzygnięte dwa wyższe punkty. Efekt dnia: rozrzut i późna poprawa nie pozwalają rozstrzygnąć minimum. Żaden wynik nie uzasadnia zamrożenia globalnych parametrów.
- Następny projekt powinien najpierw ocenić większy budżet optymalizacji przy tej samej siatce/zakresach; zmianę granic (zwłaszcza rho) badać osobno, aby nie mieszać skutków. Dalszy budżet ustalić przed uruchomieniem. Bez dopasowania na valid i bez publikacji diagnostycznego kandydata d=3.733120 jako wybranego B2.

### Budżet profili 48 → 96

- Artefakty: `calib_profiles/{u-sigma,u-rho,day-effect}-budget96-v1/report`, porównanie `calib_profiles/budget96-comparison-v1/report`. 18 jobów po 96 COMPLETE, zero FAIL. Wszystkie 18 prefiksów po 48 prób są identyczne (params/state/value/details); powtórzony prefiks nie jest niezależnym dowodem.
- Sigma (16.354138 /19.328146 /24.354138): minima 4.032255 /3.779567 /3.681030. Górny punkt ma rozstęp restartów 0.00486 i oba wyniki lepsze od środkowego; sugeruje sprawdzenie szerszego zakresu.
- Rho (0.463423 /0.618311 /0.653423): minima 3.739634 /3.819047 /3.755471, rozstępy 0.05931 /0.00208 /0.04885. Różnica skrajnych minimów 0.01584 mniejsza od rozrzutów — wniosek pilota 48 o niższym rho nie rozstrzyga globalnego optimum.
- SD dnia (0.211227 /0.809205 /1.411227): minima 3.708192 /3.726960 /3.682137, rozstępy 0.00296 /0.03280 /0.10728. Jeden niski punkt/restart nadal poprawia się o 2.42% w ostatnich 12 próbach; bez ustalonego minimum/CI.
- Nuisance: 2–8 parametrów przy granicach. Wykres porównania obejrzany, SHA poprawne. Modele diagnostyczne posłużyły dopiero jako jawny warm-start nowego wspólnego fitu.

### Wspólny fit z przywróconymi szerokimi globalnymi granicami

- `calib_runs/expanded-v1/seed-{1017,1018}`: po 128 COMPLETE. Nuisance mają poprzednie lokalne bounds, u.sigma 0–40, rho 0–0.95, SD dnia 0–6 jak w pierwotnym projekcie. Baseline = najniższe treningowe d z 18 zweryfikowanych komórek profili 96 (3.6810295803); bez użycia valid/dodatkowych seedów do wyboru startu.
- Minima: 1017=3.6757599778 (trial 35), 1018=3.6810295803 (baseline); bez poprawy między 64 i 128. Kandydat 1017: sigma 26.944233, rho 0.732930, SD dnia 1.521984. To wyjście poza wcześniejsze lokalne granice, nie potwierdzenie sugestii prostego profilu rho.
- Diagnoza `calib_stability/expanded-v1/report`: needs_further_work z powodu odwrócenia rankingu na 404/505/606. Tam baseline 3.8477494616, 1017=3.8624417640. Bez flag późnego postępu, globalnych granic/rozstępu lub utraty cech. Próg rozstępu odnosi się do przywróconych szerokich granic, nie do starych lokalnych bounds.
- Obecny kandydat nadal wybrany na treningu; ta diagnoza nie zmienia zwycięzcy ani nie publikuje parametrów.

### Niepewność numeryczna: 30 nowych grup MC

- `calib_stability/expanded-mc30-v1/report`: 30 niezależnych grup po 3 nowe seedy (SeedSequence 1337), wspólne losowania pomiędzy trzema modelami. Bez refitu i bez wyboru nowego modelu. Dane calib i objective bez zmian.
- Średnia różnica d(winner 1017)−d(warm):−0.0156249; 95% bootstrap średniej po grupach MC [−0.0349945, 0.00406895]. Winner gorszy w 10/30 grup. To nie przedział parametrów/danych; pojedyncze odwrócenie rankingu nie dowodzi trwałej regresji ani jednoznacznego zysku.
- d dla S uśrednionego po 90 replikacjach: winner 3.71669696, warm 3.73757820, pierwotny baseline korytarza 5.71021620. Wyraźna poprawa względem modelu początkowego, niepewny ranking bardzo bliskich końcowych modeli. Wynik nie jest oceną out-of-time.

### Kompletny dodatni Morris i warunkowy Sobol

- `calib_sensitivity/morris-positive-domain-v1/report`: 416/416 punktów i 8/8 trajektorii, 6477 indeksów 51 × 127. S i objective niezmienione; sześć dolnych granic delta_sd=0.001 s. Deterministyczny podmodel delta_sd=0 ma nieokreśloną korelację i pozostaje poza tą jawnie opisaną dziedziną.
- Największy ważony μ* cech: u.sigma = 4.154891, eta.scale173=1.938211, eta.scale169=1.709339, drift179.poza=1.478749, eta.scale174=1.176352, eta.scale144=1.154962. μ* zależy od zakresów; nie porównywać wartości liczbowych bezpośrednio z lokalnym Morrisem.
- `calib_sobol/conditional-v1/report`: top 6 powyżej + obowiązkowe rho/SD dnia. Pozostałe 43 parametry ustalone na refinement617-v1; szerokie zakresy wybranych 8, niezależne współrzędne uniform/log, N128, 1280/1280 ocen. To warunkowa analiza, nie Sobol całych 51 parametrów przy wspólnej zmianie nuisance.
- Dla d: ST sigma≈0.44888, drift179.poza≈0.31984; rho≈0.00216, SD dnia≈0.04331. S1 rho≈−0.00135 to błąd estymacji skończonego projektu, bez obcinania do zera. Jedno stałe wyjście ma niewyznaczone indeksy, jawnie zapisane jako constant_output.
- Bootstrap Sobola/Morrisa dotyczy estymatorów projektu, nie CI parametrów/danych. Wpływ sigma jest duży, wpływ rho na ten warunkowy cel mały; nie ustala to jednoznacznie parametrów. SHA poprawne, PNG obejrzane.

### Interakcje w danych i modelu

- Analiza obserwacyjna `calib_interactions/corridor-v2/report`: tylko 6 linii treningowych i 5 calib, FE dzień×linia×kierunek×słupek×okno 2 h, bootstrap 1000 całych dni. Bez linii 194/494/139/138/123/704 przed wyborem poprzedników. GTFS audit wykazał także zero wejść do tych 6 linii z poprzednika jednej z linii walidacyjnych; globalny fit nie korzystał z ich observed boundary.
- Zmiana błędu odstępu: beta−0.003449 [−0.006807,−0.001035], n 81378. Wynik bliski zeru/lekko ujemny, z zastrzeżeniem błędu pomiaru i pięciu dni; nie jest bezpośrednią przyczynową estymatą gamma.
- Krótkie odstępy/postój: dla dowolnej i innej linii ujemna asocjacja około−0.0374 s/s; dla tej samej linii/kierunku po FE tylko 48 obserwacji — brak estymaty zamiast zera. Kontrast gap≤30 vs 120–600 s: dowolna linia +2.1956 s [1.3429, 3.1820], inna linia +1.9758 s [1.3122, 2.6323]. Mediana dodatniego postoju 20 s posłużyła do jawnego okna clearance modelu; nie dopasowano progu do największego efektu.
- Raport v1 zachowany: poprawne regresje, błędne zliczanie braków nullable w metadanych. v2 ma identyczne regresje i poprawne 4913 braków przyjazdu/1213 odjazdu. Testy obejmują NumPy, Arrow i nullable Float64.
- `calib_interactions/conditional-v1/report`: route/stop × 2 restarty × 16 prób, gamma[0, 0.1], 51 parametrów nuisance stałe. Baseline 3.675760 /MC 3.862442; najlepsze dodatnie route gamma≈0.000649: 3.674799 /3.872625; stop gamma≈0.000022: 3.675880 /3.862699. Dodatkowe seedy służą ocenie, nie wyborowi.
- Sweep blokowania przy oknie 20 s: gain 1 daje 3.630648 /3.818807 (około 1.23% poprawy treningowej), mniej niż ustalony wcześniej próg operacyjny 2%. To próg inżynierski, nie test statystyczny. Roboczy wariant bazowy pozostaje gamma=0/gain=0; warianty dodatnie służą porównaniu i scenariuszom. Warunkowe porównanie nie wyklucza kompensacji nuisance ani nie daje CI gamma.
- Nowy SimPy zapisuje odrębny odjazd przy blokowaniu i jawne zegary operacyjne. Zachowuje aproksymację nominalnych czasów z M2; korekty zegara są raportowane. Zerowe interakcje odtwarzają legacy/fast do 1e-6. Polityka route/stop i parametry kolejki są zapisane razem z modelem wariantu.

### Wydajność i API

- `calib_performance/m3-context-v1/report`: doba korytarza 23125 zdarzeń, profilowane 0.207 s (silnik 0.0945 s); pełne 5 dni/jeden seed 1.649 s. Pomiar pod współdzielonym obciążeniem i cProfile, nie benchmark produkcyjny. Istotny koszt zarówno symulacji, jak i pandas/statystyk.
- CalibrationAPI filtruje kontekst przed S/objective, nie zamraża celu na valid i utrzymuje pulę procesów dla replikacji. Test rzeczywistych małych przebiegów: sekwencyjnie/równolegle bitowo zgodne, cache grafu działa bez I/O w trialach. Empiryczny boundary, grupy/batche i leave-line-out ukończone — szczegóły poniżej.

## Pakiet operacyjny, grupy i batch

- `calib_runs/single179-global-v1/report`: dwa dopasowania po 64 próby dla linii 179 z wolnymi globalnymi dają sigma 13.315371/16.434273 s, rho 0.114318/0.062055, SD dnia 1.135236/2.409110 s. Dystans lokalny 3.057938/3.065872 (dodatkowe MC 3.109021/3.304432) ma inne cechy niż korytarz i nie służy porównaniu jakości z jego d. Wyraźnie inne globalne współczynniki bez korelacji między liniami potwierdzają potrzebę B2; nie są CI.
- `calib_groups/frequency-v1/report`: próg 1155 s z median GTFS treningowych 6 linii. Frequent 144/173/179, regular 124/169/174. Wspólne 16 lokalnych parametrów, globalne ustalone z expanded1017. Restarty 1317/1318 × 96: baseline 3.594472, minima 3.075264/3.339707, dodatkowe MC 3.252127/3.353705. Wybór 1317 wyłącznie po treningu; najlepszy trial 87 oznacza ograniczony budżet i możliwy dalszy postęp. Rozrzut optymalizacji nie jest CI. Pooled fallback = mediana parametrów lokalnych treningowych, nie osobny fit.
- Globalny punkt operacyjny nadal pochodzi z expanded1017: sigma 26.9442334661 s, rho 0.7329296895, SD dnia 1.5219844309 s, gamma=0/gain=0. Warstwy w `configs/calib/{global,groups}.yaml` mają role, pochodzenie i hashe. Kompensacje nuisance i niepewny ranking bliskich modeli z MC 30 pozostają ograniczeniem; nie ogłaszamy unikalnej identyfikacji ani globalnej zbieżności.
- `calib_batch/pilot179-v1/report`: 64 COMPLETE, baseline d 3.8331897973→2.2429502816 (−41.49%), najlepszy trial 62, globalne u/e_d/gamma niezmienione. Wyeksportowany `configs/calib/routes/179.yaml`. Wynik jest treningowy i nie jest nową niezależną oceną OOS. Korytarzowe locals pozostałych 5 zapisano z jawnie opisanym pochodzeniem joint fit.
- Rejestr czyta global→grupa→route, ale leave-line-out zawsze ignoruje route. Empiryczny bank zawiera tylko 6 linii treningowych; brak grupy daje pooled. Audyt obserwowanych warunków brzegowych wykluczył obserwacje poprzedników z heldout 6. CLI batch i publiczne calibrate-route wymagają prawidłowego lol_frozen przed kalibracją 194/494/139/138/123/**704**.

## Zamrożony leave-line-out

Artefakty `calib/leave_line_out/m3-v1-predictions` i `m3-v1`: wszystkie 6 linii × 8 dni × 3 replikacje 1501/1502/1503, **601872 symulowane zdarzenia**, 48/48 route×day ze wsparciem obserwacji. Prognozy global+grupa zapisane przed odczytem ich opóźnień do oceny; granica empiryczna wyłącznie z 6 treningowych linii. GTFS dla valid sprawdzony po kluczach/metadanych/czasach, sieci i prognozy utrwalone. Calib i valid są jawnie osobno; calib tych linii jest OOS przestrzennym, nie czasowym.

Średnie z trzech dziennych metryk **valid** (bez dobierania parametrów po ocenie):

- 123: RMSE 241.33 s, KS 0.2422, q95 obs 589.47 s vs sim 659.71 s.
- 138: RMSE 265.13 s, KS 0.1841, q95 obs 778.40 s vs sim 567.97 s.
- 139: RMSE 350.19 s, KS 0.1541, q95 obs 813.93 s vs sim 762.40 s.
- 194: RMSE 353.93 s, KS 0.1651, q95 obs 891.75 s vs sim 695.56 s.
- 494: RMSE 329.50 s, KS 0.1714, q95 obs 881.17 s vs sim 632.69 s.
- 704: RMSE 417.95 s, KS 0.1405, q95 obs 1147.03 s vs sim 735.74 s.

RMSE porównuje obserwacje ze średnią predykcyjną 3 MC, KS opisowo porównuje rozkłady obserwacji i 3 MC na identycznym wsparciu. To nie test p-value z niezależnymi próbkami. q95 to średnia dziennych kwantyli, nie kwantyl całej połączonej próby. Raport zawiera ogon>300 s, sigma błędu odstępu po pozycji/godzinie, 384 wyznaczone slopes (dzień × kierunek × źródło / replika), planowane pary bez mostkowania brakujących autobusów. Małe biny niewyznaczone, nie zero.

**Wniosek:** istnieje uczciwa prognoza OOS, ale te błędy nie dowodzą dobrej generalizacji. Model zaniża ogony większości linii, szczególnie 704. To materiał do M4 (baseline'y, ablacje, CI po dniach), nie powód do dostrojenia na tych samych OOS.

Zamrożone SHA:

- Commit modeli: `dda08506b0492e823de904e5d98d597f11f637e8`.
- Global: `47daa86e870777da8bb64ae5a02be84334127d1cc57995eaf4b13384e2d37cf9`.
- Grupy: `7f5f820d1ed0d637b34a6e312c0e683e959b10e9b62c9bec3e5754a9af1396ec`.
- Prognozy: `cc035ff5a6553570a2c95ad1289e85dc0f096f13476cd8d6d98292aa4d3cfca3`.
- Wynik: `aac3c6db808deee5416cc8fa9e163b30cef0043e4e9e87ac84602fe95a5ab365`.

`configs/calib/loo_freeze.yaml` łączy hashe, split i commit. Walidator sprawdza rzeczywistą zawartość global/groups w commicie; sam poprawnie wyglądający hash nie wystarcza. Dane są poza Git. Nowe valid dostają nowy katalog i zachowują calibration_identity; zmiana calib wymaga nowej wersji modelu, nie cichej aktualizacji.

## Ograniczenia przekazane do M4/M5

- Profile i MC pokazują kompensacje oraz słabe rozróżnienie bardzo bliskich modeli; brak CI parametrów.
- Sobol jest warunkowy na 8 parametrach, pozostałe 43 ustalone z historycznego 617; nie identyfikacja wspólnego modelu 51 parametrów.
- Gamma 0 jest roboczym wyborem prostoty; brak zidentyfikowanego CI. Gamma 0–0.1 do M5 jest zakresem eksploracji, nie przedziałem zgodności statystycznej.
- Nominalny zegar odziedziczony po M2 jest aproksymacją; interakcje raportują korekty zegara operacyjnego.
- Wersja grupowa ma ograniczony budżet i rozrzut restartów; zamrożenie służy powtarzalnej walidacji, nie deklaracji optimum.
- Trzy dni valid i wcześniejsza eksploracja M1 ograniczają siłę wniosków; nowe dni będą raportowane out-of-time bez refitu.

## Weryfikacja implementacji

Pełny zestaw: **274 testy passed**, `uv run --no-sync ruff check src tests` oraz `git diff --check` poprawne. Niezależny końcowy review po naprawie publicznego CLI: 20 dodatkowo uruchomionych testów passed, bez dalszych P1/P2. Sprawdzono SHA raportów grup, batcha i leave-line-out oraz zawartość global/groups w commicie modeli. Nowe polecenia CLI zainstalowane i sprawdzone przez --help.
