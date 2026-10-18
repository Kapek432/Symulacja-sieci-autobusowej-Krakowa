# Wyniki i wnioski M3

Aktualizacja: 18.10.2026. To zbiorczy rejestr badań; po kolejnych eksperymentach dopisujemy wynik, ograniczenia i dalszą decyzję. Historia prac: [DZIENNIK](DZIENNIK.md). Komendy i metody: [KALIBRACJA](KALIBRACJA.md). Surowe artefakty w `data/` pozostają poza Git.

## Stan na dziś

- Działa powtarzalna kalibracja per linia i wspólna kalibracja korytarza z checkpoint/resume.
- Aktualnie wybrany treningowo model B2: `refinement617-v1`, d=3.9027951276; model nadal **provisional**.
- Nie zamrożono global/group/route. Zbliżone score przy różnych parametrach i późna poprawa wymagają dalszego sprawdzenia identyfikowalności/budżetu.
- Ukończony pilotaż profilu u.sigma_s; profile u.rho i efektu dnia pozostają otwarte. To nie profil log-likelihood i nie CI parametrów.

## Wspólna podstawa eksperymentów

- Migawka: `data/processed/calib/m3-a-corridor-v2`; manifest dd5a166abd0e2966, split s-2a3c21f60441e1b2.
- Calib: 05/07/09/12/13.10.2026; valid: 06/08/14.10.2026.
- Korytarz: 124/144/169/173/174/179; 122 aktywne cechy, 51 parametrów, gamma=0. Uwaga: lokalny pilot179 miał inny zestaw cech, więc jego d nie porównujemy bezpośrednio z d korytarza.
- Dopasowanie: DES 101/202/303; dodatkowa ocena MC: 404/505/606. Bez dobierania parametrów na valid. Ocena warunkowa używa obserwowanych boundary spoza zakresu linii.

## Rejestr ukończonych badań

### Pilot179 i osobna walidacja

- Artefakty: `calib_runs/pilot179-v2`, `calib_validation/pilot179-valid-v2` (pod `data/processed/`).
- Valid, 19 cech: baseline d=5.9689114010, model d=4.9166535499, pełne cechy.
- Wniosek: lokalna poprawa na trzech dniach valid; nie identyfikacja globalnego u ani dowód generalizacji na całą sieć. Bez refitu na valid.

### Globalne B2: multistart 3 × 64

- Artefakty: `calib_runs/corridor-independent-{517,518,519}-v2`; diagnoza `calib_stability/b2-budget64-independent-v2/report`.
- Baseline d=5.7371070979; minima 4.6544580559 / 4.4903487812 / 4.4556429746. Na dodatkowych seedach: 5.0674764223 / 4.8474417286 / 4.5524657894, baseline=5.5722885563.
- Wniosek: poprawa, ale późny postęp i różne parametry globalne; needs_further_work. Rozrzut restartów nie jest CI parametrów.
- Wyłączone dowody: wcześniejsze restarty z sumowaniem master_seed+trial_number miały nakładające się strumienie. Naprawione SeedSequence[master_seed,trial_number]; nowe restarty bez wspólnych kandydatów poza baseline.

### Morris na pełnych granicach

- Artefakty: `calib_sensitivity/morris-parallel-v2/report`, `morris-diagnosis-v1`.
- 416 ocen: 321 kompletne, 95 nieważnych; tylko 3/8 kompletnych trajektorii. Pełny ranking niewyznaczony, bez imputacji lub wycinania trajektorii.
- Odtworzony punkt 163, seed 101: chain/173/correlation niewyznaczona; 456 początków kolejnych kursów zawsze 120 s (SD=0). Nie udowodniono, że wszystkie inne braki mają tę samą przyczynę.
- Wniosek: pełna prostokątna przestrzeń dopuszcza nieokreślone korelacje. Dziedzina globalnych statystyk pozostaje otwarta.

### Lokalny Morris i odporność MC

- Artefakty: `calib_sensitivity/morris-local10-v1/report`, `morris-local10-mc2-v1/report`, `local10-mc-comparison-v1`.
- Promień 0.1 pierwotnych współrzędnych liniowych/log wokół fit519. Obie grupy seedów: 416/416 poprawnych punktów; 8 trajektorii.
- Spearman rankingu d=0.9186425339, top10 wspólne 10/10; dla sumy ważonych μ* cech=0.9766515837 i 9/10.
- Największy ważony wpływ na S: u.sigma i skale eta linii 173/174/124/169/144. Dla d także drift.poza 179.
- Wniosek: podobna czołówka lokalnego rankingu w dwóch grupach seedów. Brak NaN nie dowodzi poprawności każdego punktu otoczenia; wyniki lokalne, nie identyfikowalność. Bootstrap μ* dotyczy estymatora efektu, nie CI parametrów/danych.

### Lokalny fit B2: 2 × 96

- Artefakty: `calib_runs/refinement{617,618}-v1`; diagnoza `calib_stability/refinement-v1/report`.
- Nowy baseline=4.4556429746; minima 617=3.9027951276,618=3.9520427216 (poprawa 12.41%/11.30%). Dodatkowe seedy: baseline 4.5524657894, modele 4.0358049167/4.0564493209 (11.35%/10.90%). Wszystkie 192 próby COMPLETE, brak wspólnych kandydatów poza baseline.
- Wniosek: poprawa dopasowania utrzymuje się na dodatkowych realizacjach. Nadal needs_further_work: późna poprawa 617=3.64%, globalne parametry różne przy zbliżonych score. Rozstępy odnoszą się do lokalnych bounds, nie pierwotnych szerokich zakresów.
- Wybrany treningowo model 617: nie wybierano zwycięzcy na dodatkowych seedach ani valid. Osiem parametrów lokalnych blisko granicy badanego zakresu; dalszy budżet/granice wymagają jawnego projektu.

### Pilotaż profilu u.sigma_s

- Artefakt: `calib_profiles/u-sigma-v1/report` (pod `data/processed/`), [wykres](../data/processed/calib_profiles/u-sigma-v1/report/profile.png).
- Źródło: refinement617-v1; te same lokalne bounds, 50 pozostałych parametrów dopasowywanych w każdym punkcie. Trzy ustalone wartości × dwa restarty 817/818 × 48 prób = 288 COMPLETE, bez invalid/valid lub zmiany objective. DES 101/202/303, pięć calib.
- Wartości u.sigma_s: 16.354138 /19.328146 /24.354138; minima d: 4.138542 /3.826312 /3.808539. Bez dopasowania nuisance: 4.169801 /3.902795 /3.876488. Rozstępy dwóch restartów: 0.02905 /0.07631 /0.06795.
- Wniosek: w pilocie niski punkt daje gorszy wynik, a różnica dwóch wyższych (0.01777) jest mniejsza od rozstępów ograniczonej optymalizacji. Brak podstaw do jednoznacznego zamrożenia u.sigma. Trzy punkty i po 48 prób nie wyznaczają CI lub prawdziwego minimum po pozostałych parametrach.
- Ograniczenia: po 4–7 nuisance blisko lokalnych granic. Brak przekroczenia progu późnej poprawy 2% nie dowodzi zbieżności w 50 wymiarach. Nie utożsamiać rozstępu restartów z niepewnością danych.
- Decyzja: zachować jako diagnostykę, bez zastąpienia wybranego modelu B2 kandydatem z profilu. Dalej profile u.rho/efektu dnia i jawny projekt zwiększenia budżetu/gęstości siatki.

## Nierozstrzygnięte przed końcem M3

- Identyfikowalność i zamrożenie globalnego u/efektu dnia, warstwa grupowa i batche.
- Dziedzina statystyk globalnych, pogłębiona analiza wrażliwości (Sobol/profile) i zakres niepewności.
- Gamma0 vs gamma>0, prognozy leave-line-out przed dopasowaniem linii walidacyjnych.
- Wyniki mają wspierać te decyzje; sam dobry treningowy score nie zamyka M3.
