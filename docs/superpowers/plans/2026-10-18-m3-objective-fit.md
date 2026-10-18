# M3 B — objective i fit pilota

**Goal:** Dopasowanie lokalnych parametrów 179 z możliwością wznowienia i tą samą ścieżką dla 169.
**Spec:** ../specs/2026-10-18-m3-calibration-design.md
**Architecture:** Snapshot etapu A → cache sieci/wsparcia → zamrożone cechy i skale → wspólne replikacje DES → odległość → trwałe badanie Optuny. Valid nie uczestniczy w tej ścieżce.
**Execution:** Native, kontynuacja zatwierdzona przez użytkownika; gałąź feat/m3-implementatntion.

## Kontrakt

- Jednostką resamplingu jest cały dzień calib (100 bootstrapów, seed w configu); klucze cech z pełnego calib, skala = SD bootstrapowych S z dolną granicą według jednostki. Mało skończonych replik raportowane i wyłączane przed optymalizacją.
- Wagi rodzin z configu sumowane do 1, dzielone równo między aktywne cechy rodziny. Nieaktywnych rodzin nie udajemy jako celów.
- S_sim = średnia S z ustalonych seedów; brak aktywnej cechy lub NaN dowolnej replikacji unieważnia trial. Nie obcinamy wsparcia kandydata.
- Pilot gamma=0: dryf dla okresów, eta scale/df, l_min i delta mean/sd. u i day_effect stałe z migawki, bez interpretacji jako globalny fit. Bounds, seedy, bootstrap i budżet w calibration.fit configs/config.yaml.
- Przed optymalizacją: baseline z konfiguracji migawki na tych samych seedach; włączony jako kandydat odniesienia. Żaden wynik nie ma być gorszy od ocenionego baseline.
- Kontrakt eksperymentu przypina SHA snapshotu, kodu, konfiguracje, route, seedy, klucze/skale/wagi. Wznowienie wyłącznie jawne i z identycznym kontraktem; zmiana danych/route/config/kodu wymaga nowego ID. Budżet można jawnie zwiększać.
- SQLite ask/tell, jedno sekwencyjne badanie per katalog; zapis kontraktu atomowy. Przerwane RUNNING oznaczane jako FAIL przy resume. Deterministyczny seed samplera dla numeru trialu; żadnego pickle ani niesprawdzanego stanu RNG.
- Wyniki: baseline, frozen objective, study.sqlite3, trials, best-param config i porównanie cech. Eksport atomowy; historia triali w SQLite. Nie nadpisujemy configs/sim.yaml, global/group/route fitted dopiero po dalszych etapach.

## Zadania / weryfikacja

1. Testy RED → GREEN: obliczanie odległości, wagi rodzin, skale, bootstrap całych dni i brakująca cecha.
2. Cache kontekstu oraz replikacje; test zmiany parametru, stałych seedów, boundary poza zakresem i braku odczytu valid; reuse w check-calibration.
3. Testy kontraktu/wznowienia i mały fit syntetyczny; CLI calibrate-route i zależność Optuna; checkpointy, baseline i best.
4. Realny ograniczony budżet 179 i mały smoke 169. Pełne pytest, ruff, niezależny końcowy review, dokumentacja, checklisty i nowy wpis dziennika. Bez push/merge.

## Ledger

- Start: etap A ma 179 testów; lokalne zmiany etapu A zachowane, Unity poza zakresem.
- Ruling: kontynuacja M3 B rozwija zatwierdzoną specyfikację bez osobnego cyklu uzgodnień; budżet startowy jest ograniczony i zapisany, rozrzut trialów nie jest CI parametrów.

- Implementacja i testy RED → GREEN: objective, bootstrap dni, wagi rodzin; cache kontekstu i seedy per dzień; Optuna SQLite, baseline, resume, nieudane/przerwane triale i identyczna sekwencja wznowionej optymalizacji.
- Końcowy review znalazł publikację niepełnego katalogu przy przerwaniu baseline; test z wyjątkiem odtwarzał problem. Poprawione atomowym stagingiem i blokadą obok katalogu wyniku; zestaw celowanych testów ponownie zielony.

- Zakończenie: 189 testów passed, ruff i diff-check czysto. Realny pilot179-v2: 20 → 22 prób przez resume, d=6.08365 → 4.18593; pilot169-v2: 3 próby, best=baseline=3.37406. SHA przygotowania i best.yaml sprawdzone. Brak odroczonych usterek z review; wyniki są pilotem, nie ukończeniem M3. Zmiany bez commit/push.
