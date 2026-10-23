# Chronologia DES 179 — kontrola przed aktualizacją replayu

Stan: 23.10.2026, po scaleniu #60 (`2ba27cda`). Celem kontroli jest zastąpienie roboczego przebiegu M2 aktualnym przebiegiem M3 bez ukrywania problemów modelu w eksporcie lub Unity. Oba dotychczasowe pliki replayu i ustawienia scen pozostawiono bez zmian.

## Wykonany przebieg

Z rejestru `configs/calib` rozwiązano warstwy global → grupa → linia dla `179`; lokalne parametry pochodzą z `routes/179.yaml`, wspólne `u`, efekt dnia i gamma z warstwy globalnej. Nie dopasowywano parametrów ponownie i nie korzystano z obserwacji dnia walidacyjnego do strojenia. Dzień obsługi to 14.10.2026, seed 0, silnik SimPy, gamma 0. Warunek brzegowy pozostaje zgodny z rejestrem (`observed`), ale pilot tego dnia ma zero kursów brzegowych.

Nowy przebieg zapisano jako `2026-10-14_pilot_m3_replay_v1_simpy_s0`. Pełny wynik, pochodzenie modeli, rozwinięta konfiguracja, diagnostyka i próbny eksport znajdują się lokalnie w `data/processed/sim/` oraz `data/processed/replay_audit/des179-m3-v1/`. Dane nie są wersjonowane. Małe podsumowanie kontroli jest w [raporcie JSON](benchmarks/des179_chronology_2026-10-23.json).

## Wyniki

- Roboczy M2: 246 kursów i 6027 zdarzeń, 48 odcinków o ujemnym czasie przejazdu w 46 kursach; minimum −408,368 s. Eksport przyjmował 200 kursów.
- Aktualne parametry M3, seed 0: te same 246 kursów i 6027 zdarzeń, 15 ujemnych odcinków w 15 kursach; minimum −31,859 s. Próbny eksport przyjął 231 kursów i zapisał 199273 próbki; nadal nie spełnia warunku poprawnej chronologii.
- We wszystkich 15 problematycznych odcinkach M3 rozkładowy przejazd trwa 60 s. W danych wejściowych nie ma ujemnych ani zerowych czasów odcinków pilota. Nie stwierdzono nakładania sąsiednich kursów tego samego bloku w żadnym z dwóch przebiegów.
- Problem występuje także dla innych seedów M3: 0 → 15 niepoprawnych kursów, 1 → 21, 2 → 17, 3 → 13, 4 → 19. To kontrola diagnostyczna, nie estymacja jakości modelu ani ponowna kalibracja.
- Dla seed 0 szybka ścieżka i SimPy dały maksymalną różnicę zapisanych czasów 2,3842 × 10⁻⁷ s. Problem nie jest skutkiem wyboru jednego silnika.

## Przyczyna

Model wyznacza opóźnienie na kolejnym przystanku przez dodanie przyrostu. Zapisany czas przejazdu jest równy rozkładowemu czasowi odcinka powiększonemu o zmianę opóźnienia. Suma efektu dnia, wspólnego zakłócenia i szumu może być mniejsza niż ujemność całego rozkładowego czasu przejazdu. Rekurencja nie ogranicza tego przypadku.

`sim.engine.run_simpy` ogranicza oczekiwanie procesu przez `max(0, t - env.now)`, ale do wyniku zapisuje wcześniejsze, niepoprawione opóźnienie `d`. `sim.run.to_events` oblicza czas jako rozkład + to opóźnienie, a nie rzeczywisty zegar procesu SimPy. Zegar procesu nie cofa się, ale zapisane zdarzenia mogą się cofać. `sim.fast` odtwarza tę samą nieograniczoną rekurencję. Oddzielny wariant interakcji zapisuje oba rodzaje czasów, lecz historycznie również rozdziela zegar procesu od opóźnienia nominalnego.

Eksporter DES poprawnie odrzuca takie kursy zamiast przesuwać ich zdarzenia lub łączyć pojazdy przez lukę. Zmienianie wyłącznie JSONL, ukrywanie diagnostyki albo zwiększenie tolerancji w Unity nie naprawiłoby modelu.

## Odtworzenie konfiguracji M3 i przebiegu

Przy pierwszej kontroli poniższe polecenie tworzy osobną konfigurację, bez zmiany rejestru kalibracji. Istniejącego katalogu kontroli nie należy nadpisywać; dla nowego eksperymentu trzeba nadać nową nazwę katalogowi, zakresowi i przebiegowi.

```bash
uv run python - <<'PY'
from pathlib import Path
from dataclasses import asdict
import yaml
from krakbus.calib.registry import ModelRegistry

out = Path('data/processed/replay_audit/des179-m3-v1')
cfg, origins = ModelRegistry.load(Path('configs/calib')).resolve(['179'])
raw = asdict(cfg)
raw['periods'] = raw['model'].pop('periods')
raw['scopes']['pilot_m3_replay_v1'] = ['179']
out.mkdir(parents=True, exist_ok=True)
with (out / 'resolved.yaml').open('x') as file:
    yaml.safe_dump(raw, file, sort_keys=False)
PY
uv run simulate --date 2026-10-14 --scope pilot_m3_replay_v1 --seed 0 --engine simpy --config data/processed/replay_audit/des179-m3-v1/resolved.yaml
uv run export-unity --replay --sim 2026-10-14_pilot_m3_replay_v1_simpy_s0 --routes 179 --network unity/Assets/StreamingAssets/data/des_179/network.json --out data/processed/replay_audit/des179-m3-v1/export
```

Negatywne odcinki można sprawdzić bez eksportu:

```bash
uv run python - <<'PY'
import pandas as pd

events = pd.read_parquet('data/processed/sim/2026-10-14_pilot_m3_replay_v1_simpy_s0/events.parquet')
events = events.sort_values(['trip_id', 'stop_sequence'])
events['travel_s'] = events.groupby('trip_id').arr_ts.shift(-1) - events.dep_ts
bad = events.loc[events.travel_s.lt(-1e-6)]
print(bad[['trip_id', 'stop_id', 'travel_s']].to_string(index=False))
PY
```

## Decyzja wymagana przed zmianą modelu

Proponowany wariant chronologiczny ogranicza czas każdego odcinka do co najmniej 1 s, wewnątrz silnika, przed propagacją do dalszych przystanków i pętli. Minimum jest techniczne i konfigurowalne; nie jest empirycznym pomiarem najszybszego przejazdu. Musi działać spójnie w SimPy i szybkiej ścieżce oraz mieć regresję z silnym ujemnym przyrostem, kontrolę pętli i równoważności silników.

Taka zmiana definiuje inny wariant modelu. Propozycja zakłada zachowanie domyślnego wariantu historycznego, jawne oznaczenie nowego wariantu w konfiguracji i metadanych, osobne przebiegi i brak nadpisywania zamrożonych wyników M3–M5. Parametry M3 byłyby punktem startowym nowego wariantu; wcześniejsza ocena kalibracji i walidacji nie przechodzi na niego automatycznie. Obecnie wariantu nie wdrożono i nie podłączono niepoprawnego przebiegu M3 do scen Unity.

Kontrola bazowa repozytorium przed ewentualną zmianą modelu: `uv run pytest -q`, 518/518 zaliczonych.
