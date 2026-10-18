# M3 C — odporność lokalnego rankingu na Monte Carlo

**Goal:** Porównać lokalny Morris na identycznych punktach przy rozłącznych grupach seedów DES.
**Spec:** ../specs/2026-10-18-m3-calibration-design.md; kontynuacja lokalnego planu i zaakceptowanego w rozmowie sprawdzenia stabilności rankingu.
**Execution:** Native, feat/m3-implementatntion, bez commit/push.

## Projekt przed wynikami

- Referencja morris-local10-v1 (101/202/303), nowy eksperyment morris-local10-mc2-v1 (404/505/606). Nowa grupa z wcześniejszego configu oceny, bez dobierania po wynikach rankingu.
- Te same 416 punktów/8 trajektorii/4 poziomy, seedy design/bootstrap 731/732, promień 0.1 pierwotnych bounds i środek z best fit519. Calib 05/07/09/12/13.10; frozen objective, wsparcie, solver i model bez zmian. Brak valid/refitu/nowego wyboru modelu.
- Najpierw odtworzyć anchor na seedach treningu i sprawdzić score trialu; potem osobno ocenić ten sam anchor na nowych seedach. Metadane rozróżniają training_seeds, faktyczne seeds, training_anchor_distance i anchor_distance. Nie porównywać nowego score z treningowym jak identycznych replikacji.
- CLI --evaluation-seeds jako jawne nadpisanie wyłącznie dla diagnostyki; seedy całkowite nieujemne, unikalne i rozłączne z treningiem. Resume sprawdza faktyczne seedy i pełny kontrakt.
- Porównanie: zgodność danych/objective/design/physical/bounds/center/fit/runtime; pełne cechy w obu raportach. Spearman z rangami średnimi dla remisów oraz top10 overlap dla μ* d i sumy ważonych μ* cech. Remisy top10 rozstrzygane nazwą (jawne ograniczenie opisowe).
- Wyłącznie miary opisowe, bez arbitralnego progu „zbieżny”, bez CI parametrów lub automatycznej selekcji do Sobola. Dwie grupy seedów nie dowodzą odporności na dowolną realizację ani identyfikowalności.

## Zadania

- [x] RED → GREEN: wybór seedów, odrzucenie nakładania/duplikatów/niepoprawnych typów, anchor trening vs dodatkowe seedy, local resume z nowymi seedami. Rozszerzyć sensitivity.py bez zmian S/solver.
- [x] RED → GREEN: ranking/ties, zgodność wejść i odrzucenie niekompletnego raportu; immutable compare-sensitivity z PNG/PDF i kopiami danych analizy.
- [x] Nowe 416 ocen, porównanie, SHA i weryfikacja wykresu, pełne testy/lint/review, docs/dziennik/checklisty.

## Ledger

- Ruling: jedna dodatkowa grupa trzech seedów to ograniczone sprawdzenie MC przy stałym projekcie, nie repliki losowania trajektorii ani niepewność danych; koszt: wnioski pozostają lokalne i warunkowe.
- Pre-flight: anchor zgodności musi używać treningu, callback punktów i zapisany anchor eksperymentu faktycznych seedów oceny. Porównanie dopuszcza zmianę wyłącznie kontrolera diagnostycznego sensitivity.py; kod generowania/statystyk musi być identyczny.

- Zadania 1–2: RED → GREEN; 12 testów targeted passed. Dodatkowe pokrycie: przerwanie i resume na niezależnych seedach, zmiana seedów odrzucona; zmienione wagi/brak indeksu/nakładające się grupy odrzucone.
- Świeży reviewer bez actionable findings, niezależnie 12 passed. Pierwszy testowy przebieg wykrył edycję źródła podczas testu; ponowiony po ustabilizowaniu źródeł poprawny (kontrola runtime zadziałała).
- Nowe 416 punktów uruchomione przed dodaniem modułu porównania (diagnostyka nie wpływa na solver); kod generujący trajektorie i równania/statystyki bez zmian.

- Zadanie 3: morris-local10-mc2-v1 kompletne 416/416, 122 cechy/6477 indeksów; nowe seedy 404/505/606, anchor trening=4.455642974615088, anchor oceny=4.552465789403881. Potwierdzono SHA tego samego design/objective i center/bounds/fit.
- local10-mc-comparison-v1: Spearman d=0.9186425339366516, top10 overlap 10/10; ważone cechy=0.9766515837104072, overlap 9/10. Bez progu automatycznej zbieżności lub selekcji parametrów.
- Oba raporty --verify poprawne, PNG/PDF obejrzane. Pełne testy 225 passed, ruff/git diff --check czysto. Docs/dziennik/checklista uzupełnione; bez commit/push.
- Ruling: podobieństwo rankingu dotyczy dwóch grup DES przy stałych trajektoriach i lokalnym zakresie; pozwala projektować dalszą analizę, ale nie zamraża parametrów, nie usuwa warstw, nie zastępuje identyfikowalności ani pełnego screeningu C.
