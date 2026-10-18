# M3 B2 — lokalne dopracowanie fitu

**Goal:** Poprawić fit od dotychczasowego best w zbadanym zakresie i ocenić postęp bez przedwczesnego zamrożenia.
**Spec:** ../specs/2026-10-18-m3-calibration-design.md; kontynuacja B/B2 po lokalnym screeningu i sprawdzeniu MC.
**Execution:** Native, feat/m3-implementatntion, bez commit/push.

## Projekt przed wynikami

- Źródło fit519 i jego local Morris morris-local10-v1/report: baseline pełny best model, identyczne 51 zmiennych, wszystkie lokalne bounds z już utrwalonego promienia 0.1. Nie odrzucamy słabszych parametrów i nie ogłaszamy globalnej identyfikowalności.
- Dwa nowe niezależne samplery 617/618 po 96 prób (razem z baseline), od identycznego środka, bez przenoszenia starych trialów. Historyczne joby nienaruszone. Nowe study kontrakty przypinają ancestry i runtime.
- Frozen objective i skale/klucze/wagi ze źródłowego fitu (122 cechy). Calib 05/07/09/12/13.10.2026, seedy DES 101/202/303. Nie używać valid i nie optymalizować na MC 404/505/606.
- Ocena budżetu 48/96, okno końca 24; istniejące progi diagnostyki 2% późnej poprawy, 10% rozrzutu score, 20% rozstępu parametrów względem efektywnych bounds i 5% bliskości granic. Dodatkowe DES 404/505/606 wyłącznie ocena finalistów i baseline po wyborze na treningu.
- CLI refine-calibration wymaga zgodnego źródłowego fitu i kompletnego lokalnego raportu, identycznego center/bounds/objective/runtime; pełny best jako nowy baseline. Crash-safe fit_study, jawne resume, warstwy provisional.
- Żaden status diagnostyczny nie zamraża automatycznie warstw. Późny postęp/granice/rozrzut mogą uzasadnić kolejne prace, nie globalną zbieżność.

## Zadania

- [x] RED → GREEN: reuse objective bez rebootstrapu, baseline z best, bounds/ancestry z raportu, odrzucenie obcego/niekompletnego raportu, resume i read_run/ocena kompatybilne z runnerem.
- [x] refine-calibration + config i CLI; dwa realne joby 96, zapisany runtime identyczny między samplerami.
- [x] assess-calibration z własnym configiem samplerów/budżetu; SHA/wykres, testy/lint/review, docs/dziennik/checklisty.

## Ledger

- Ruling: lokalne dopracowanie B2 przed kosztownym Sobolem — wcześniejszy fit miał późny postęp i zaledwie 64 próby; stabilny lokalny screening daje uzasadniony zakres do dalszego dopasowania. Koszt: ten eksperyment nie rozwiąże identyfikowalności całej przestrzeni.
- Pre-flight: read_run i assess_runs potrzebują CorridorSpace.stage oraz baseline zgodnego z contract.sim_config, a nie baseline starego snapshotu. Nowy contract przechowuje pełny dotychczasowy best jako sim_config.

- Zadania 1–2: RED → GREEN; dekodowany baseline nowego fitu identyczny ze źródłowym best, frozen objective/bounds właściwe, resume/read_run działają. Odrzucony obcy/niekompletny raport i zmienione bounds.
- Pierwsza asercja porównująca surowy JSON z dataclass miała różnicę list/tuple; poprawiona na sprawdzenie dekodowanych konfiguracji (bez zmiany modelu). Pełne testy 226 passed, ruff czysty. Świeży review bez istotnych błędów.
- Oba kontrakty realnych jobów porównane: różnią się tylko sampler_seed; 51 wolnych parametrów i DES 101/202/303. Osobny config diagnozy utrwalony przed oceną; bez zmian source/runtime podczas jobów.

- Zadania 2–3 zakończone: 192 COMPLETE, brak wspólnych kandydatów poza baseline. Best617=3.9027951275588175 (trial91), best618=3.9520427215613276 (trial83), baseline=4.455642974615088. Poprawa 12.41%/11.30%, rozrzut minimów1.26%.
- Extra DES: baseline 4.552465789403881, modele 4.035804916747813/4.056449320881658 (poprawa 11.35%/10.90%), brak braków i zmiany rankingu. Trening nadal wybiera617.
- Diagnoza needs_further_work: późna poprawa 617=3.64%, rozstępy globalnych parametrów względem lokalnego zakresu >20%; bez flagi globalnej bliskości granicy. Modele poprawiają S, ale nie ma podstaw do zamrożenia ani wniosku o globalnej zbieżności.
- SHA/PNG/PDF zweryfikowane; pełna weryfikacja po rozszerzeniu testu: 226 passed, ruff/git diff --check czysto. Dziennik/checklisty/instrukcja uzupełnione, bez commit/push.
