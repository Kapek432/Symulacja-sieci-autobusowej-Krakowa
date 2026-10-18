# M3 B2 — stabilność i budżet na calib

**Goal:** Ocena powtarzalności optymalizacji przed zamrożeniem warstw; nie analiza CI parametrów.
**Spec:** ../specs/2026-10-18-m3-calibration-design.md
**Execution:** Native, kontynuacja użytkownika na feat/m3-implementatntion.

## Zamrożony eksperyment (przed obejrzeniem wyników)

- Samplery 517/518/519, po 64 próby, te same pięć dni calib i objective/bootstrap/seedy DES 101/202/303; baseline/warm-start 179 bez zmian. Pierwotnie 517 rozszerzony z 32; ten eksperyment wyłączono z oceny niezależności po wykryciu nakładania strumieni RNG (patrz ledger).
- Ostateczne trzy joby od wspólnego baseline, po poprawce mapowania seedów, na identycznym kodzie fitu. Diagnostyka ma osobne SHA; kontrola runtime dopuszcza późniejszą zmianę wyłącznie dwóch modułów raportowania, nie solvera/objective/statystyk.
- Diagnostyka: best-so-far przy 32/64, względna poprawa ostatnich 16 prób, rozrzut minimów między restartami i parametrów w jednostkach granic (dla log parametrów po logarytmie), pozycje blisko granic.
- Progi diagnostyczne w configu: względna poprawa końca <=2%, rozrzut score względem najlepszego <=10%, rozstęp globalnych parametrów <=20% zakresu; blisko granicy <=5%. To flagi do przeglądu, nie testy statystyczne ani dowód zbieżności.
- Dodatkowe DES seedy 404/505/606 na tych samych calib: baseline i trzej zwycięzcy, bez optymalizacji na nowych seedach. Raportować ewentualną zmianę rankingu; nie dobierać seedów po wyniku. Nie używać valid.
- Żadnej automatycznej publikacji finalnych configs/calib. Warstwy pozostają provisional; diagnoza może wprost odradzić zamrożenie.

## Implementacja i testy

1. RED → GREEN: krzywe z nieudanymi trialami, diagnoza budżetu/parametrów (w tym log), porównywalność kontraktów i frozen objective, duplikaty seedów i brakujące budżety.
2. CLI assess-calibration: read-only fit pod blokadą, wybór zgodny z SQLite/best/result, samowystarczalna immutable migawka raportu z krzywymi i SHA; niezależna kontrola runtime; ocena na dodatkowych seedach.
3. Raport i wykres naukowy PNG/PDF, weryfikacja wizualna, realne trzy restartowane joby, pełne pytest/ruff, końcowy review, dziennik i checklisty. Bez commit/push.

## Ledger

- Wstępne joby z mapowaniem master_seed + trial_number nie były niezależne: samplery 518/519 współdzieliły 54 kandydatów poza baseline. Zachowane lokalnie, wyłączone z dowodów stabilności.
- Poprawka SeedSequence[master_seed,trial_number] i test regresji deterministycznego resume. Nowe joby corridor-independent-{517,518,519}-v2: 192 COMPLETE; zero wspólnych kandydatów poza baseline między każdą parą.
- Best: 4.6544581 / 4.4903488 / 4.4556430; rozrzut 4.46%. Poprawa ostatnich 16 prób: 7.76% / 10.82% / 0%. Rozstępy globalnych parametrów przekraczają próg; wynik needs_further_work, bez zamrożenia.
- Dodatkowe seedy: baseline 5.5722886, modele 5.0674764 / 4.8474417 / 4.5524658; ranking bez zmian i bez braków cech. Wybór modelu nadal według treningowego objective.
- Końcowy review: dodano ochronę przed przegraną z baseline na nowych seedach, także gdy ranking finalistów pozostaje bez zmian; regresja RED → GREEN. Pełne testy 213 passed, ruff i SHA raportu poprawne, PNG obejrzany.
- Ruling: badamy trzy ograniczone restarty zamiast kosztownego deklarowania zbieżności w 51 wymiarach; koszt: wynik może wskazać potrzebę redukcji przestrzeni i osobnego kolejnego badania.
