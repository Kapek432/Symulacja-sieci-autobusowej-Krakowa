# M5 #33 - implementacja i diagnostyczny smoke

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Stan: runner i smoke wykonane; pełny eksperyment #33 wstrzymany przez bramkę chronologii. Wynik nie jest końcową analizą progu. [Protokół](../experiments/M5_33_PROTOKOL.md), [uruchomienie](../experiments/M5_33_URUCHOMIENIE.md).

## Wykonany zakres

Powstały cztery moduły: threshold_inputs (źródła i aktywność per dzień), threshold_runner (atomowa siatka i CRN), threshold_metrics (dopasowane referencje i zasięg), threshold_report (bootstrap, kontrasty sąsiadów i raport). Istniejące protokoły S1-S5 i silniki nie zostały zmienione. Parametry per linia są rozwiązywane z historycznego rejestru; nie uruchamiano kalibracji.

Smoke N=1 wykonał 18 jednostek parowania, po 41 realizacji: oba zakresy, trzy odcinki, trzy dni, osiem mnożników zapasu, pięć amplitud oraz identity. Razem 738 logicznych realizacji. Źródła to wskazane w protokole zamrożone migawki; YAML próby jest zapisany w inputs/design.yaml. To próba techniczna, bez wnioskowania o wykryciu progu i skuteczności interwencji.

## Bramki i diagnostyka

Wszystkie partycje sprawdzono po SHA. We wszystkich 738 realizacjach zachowano kompletne, unikalne klucze planu i skończone czasy. Identity jest dokładnie zgodne z (m=1,A=0), a A=0 ma dokładnie zerowy efekt wobec referencji o tym samym m. Nie wykryto dodatniego zasięgu poza grafem bezpośredniej ekspozycji i jej następców. Wznowienie ukończonego run zachowało wszystkie pliki partycji i ich mtime.

Bramka chronologii ma status requires_protocol_revision. Poniżej opis baseline m=1,A=0; każdy dzień/zakres jest liczony raz, ponieważ bazowy przebieg powtarza się dla trzech źródeł. Brak szoku oznacza, że problem nie wynika z amplitudy interwencji.

- `city_active_per_day`, 2026-10-06: 5442 ujemnych czasów jazdy z 208479 odcinków (2.610%); 0 nakładających się kursów w baseline.
- `city_active_per_day`, 2026-10-08: 4975 ujemnych czasów jazdy z 208723 odcinków (2.384%); 0 nakładających się kursów w baseline.
- `city_active_per_day`, 2026-10-14: 5857 ujemnych czasów jazdy z 208459 odcinków (2.810%); 0 nakładających się kursów w baseline.
- `network27`, 2026-10-06: 1668 ujemnych czasów jazdy z 86777 odcinków (1.922%); 0 nakładających się kursów w baseline.
- `network27`, 2026-10-08: 1590 ujemnych czasów jazdy z 86777 odcinków (1.832%); 0 nakładających się kursów w baseline.
- `network27`, 2026-10-14: 1934 ujemnych czasów jazdy z 86777 odcinków (2.229%); 0 nakładających się kursów w baseline.

Przy zmniejszonym efektywnym zapasie dochodzą nakładające się kursy pojazdu. To konsekwencja historycznej reguły pętli i skalowania jej layover_in_s bez przesuwania rozkładu. Tablice pełnych wyników i diagnostyka pozostają zachowane; nie przycinano czasów, nie podmieniono modelu i nie powtarzano pod tym samym identyfikatorem innego założenia.

Historyczne modele gamma=0 mają min_travel_s=None, więc podpisany szum i dryf mogą dawać ujemny czas odcinka. Użycie nowego chronologicznego kontekstu 179 tylko dla jednej linii nie rozwiązuje problemu wspólnego porównania sieci. Pełny N=30 nie został uruchomiony. Smoke nie unieważnia historycznych artefaktów, lecz ujawnia ograniczenie, które musi być jawne przy ich interpretacji.

## Koszt i artefakty

Artefakty smoke zajmują około 3.20 GiB. Pełne zdarzenia zachowano dla replikacji 0 wszystkich komórek; kolejne replikacje zapisują metryki i diagnostykę. Pomiar jednej siatki bez zdarzeń: city 23.74 s, network27 22.28 s, podczas równoległego trwania smoke. Prosta estymacja kolejnych 29 replikacji wynosi 3.34 h samego wykonania siatek, bez zapisu, hashów i raportowania; nie jest gwarancją czasu. Koszt nie jest powodem zatrzymania: bramka chronologii nie przeszła.

Katalog lokalny: data/processed/scenarios/m5-threshold-smoke-v1. Zawiera run.json, partycje wejść i wszystkich siatek, analysis-v1, raport HTML, sześć PNG, summary.csv i adjacent.csv, chronology-gate.json, checks.json, cost-estimate.json, execution.log oraz kopię verify_smoke.py. Dane i obrazy są ignorowane przez Git. Analiza scalarów nie zastępuje kontroli pełnych zdarzeń; tę wykonano dla całego smoke.

## Weryfikacja i dalsza decyzja

686 testów przeszło, w tym 11 nowych dotyczących referencji, granic grafu, monotoniczności dodatniego szoku, diagnostyki ujemnych jazd, CRN, identity, brakujących dni w CI, loadera zamrożonych sieci, SHA i resume. Pierwsze sześć testów odtworzyło brak nowej implementacji (RED), następnie przeszło po jej dodaniu. Ruff, format produkcji i zmienionego testu oraz git diff --check bez uwag. Test toy wykazał różnicę między poprawną referencją przy tym samym zapasie a błędnym porównaniem tylko z m=1.

Następny wymagany krok: osobny projekt kontekstu chronologicznego dla całej sieci. Powinien zachować dodatnie minimum jazdy i dostępność pojazdu przy przejściu między kursami oraz jawnie ustalić, co oznacza zmiana efektywnego zapasu przy niezmiennym rozkładzie. Potem należy sprawdzić nowy baseline i zgodność parametrów z danymi przed skanem. Nie wystarczy ustawić min_travel_s=1 i zachować interpretację historycznej kalibracji. W razie zmiany założeń runner, protokół i wynik otrzymają nową wersję. #33 pozostaje otwarte; #34/#35, S6 i rozszerzenie S4/S5 nie były wykonywane.
