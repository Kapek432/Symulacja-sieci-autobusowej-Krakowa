# M3 — profile rho i efektu dnia

Kontynuacja zaakceptowanego projektu profili z 2026-10-18-m3-profiles.md i specyfikacji ../specs/2026-10-18-m3-calibration-design.md (B2/C). Cel: sprawdzić kompensację pozostałych parametrów przy zmianie dwóch pozostałych parametrów globalnych.

## Projekt przed wynikami

- Źródło: refinement617-v1 (wybrany na calib), migawka m3-a-corridor-v2, manifest dd5a166abd0e2966. Te same 5 dni calib, 122 cechy i frozen objective, DES 101/202/303. Bez valid i bez zastępowania wybranego modelu B2 modelem diagnostycznym.
- Osobne profile u.rho i day_effect_sd_s: dolna granica odziedziczonego lokalnego zakresu, wartość best, górna granica. Pozostałe 50 parametrów wolnych, te same bounds i identyczny start nuisance ze źródłowego best w każdym punkcie.
- Na punkt restarty 817/818 po 48 prób (baseline w budżecie), okno 12 prób, progi 2% późnej poprawy i 5% bliskości granic. Trzy workery; profile kolejno, bez zwiększania liczby procesów ponad 3. Razem 576 prób, seedy jak we wcześniejszym profilu sigma. Wspólne seedy między osobnymi profilami są jawne; nie są dodatkowym niezależnym dowodem.
- W każdym punkcie raportować oba restarty/minimum, wariant bez reoptymalizacji, późny postęp i nuisance przy granicach. Raporty immutable SHA, kopie modeli/SQLite i PNG/PDF. Rzadkie profile funkcji celu przy skończonej optymalizacji, bez CI lub testu identyfikowalności.

## Zadania

- [x] Uruchomić oba profile istniejącym runnerem i zweryfikować raporty SHA oraz kontrakty/stałe parametry/SQLite.
- [x] Obejrzeć wykresy i porównać różnice minimów z rozrzutem restartów i późnym postępem.
- [x] Zapisać wyniki/ograniczenia w WYNIKI_M3, KALIBRACJA, milestone, PLAN i DZIENNIK; sprawdzić testy/lint/diff i regułę ignorowania Unity.

## Ledger

- Decyzja: użyć istniejącego, przetestowanego runnera bez zmiany solvera; budżet porównywalny z pilotem sigma. Koszt ograniczenia: nawet płaski profil nie dowodzi nieidentyfikowalności; nierozstrzygnięte wyniki wymagają osobnej decyzji o większym budżecie.
- .gitignore obejmuje unity/.vscode/: lokalne ustawienia edytora zachowane na dysku.
- Oba raporty gotowe: 576 COMPLETE, zero FAIL. Wspólne źródło/snapshot/settings/bounds/options trzech profili porównane i zgodne. Każdy job sprawdził fixed param/model/baseline/SQLite; --verify obu raportów poprawne, PNG obejrzane.
- Rho: minima 3.841460 / 3.871966 / 3.879653, najlepsza dolna granica zakresu; maksymalny późny postęp 0.90%, 1–7 nuisance przy granicach. Efekt dnia: minima 3.829910 / 3.778923 / 3.733120, rozstęp górnego punktu 0.11859 większy od różnicy środka/góry 0.04580, późny postęp środka 2.20%, 2–8 nuisance przy granicach.
- Decyzja: profile pozostają diagnostyczne; wybrany model B2 bez zmian. Dalszy projekt większego budżetu przy stałych zakresach, zmiany granic osobno. Brak CI/zamrożenia; koszt skończonej optymalizacji zapisany w WYNIKI_M3.
- Testy 228 passed (45.12 s), ruff bez błędów, git diff --check poprawny. Kod solvera/runnera bez zmian względem 7e2cac4b.
