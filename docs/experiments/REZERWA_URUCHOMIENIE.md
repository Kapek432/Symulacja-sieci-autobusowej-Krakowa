# Uruchomienie siatki M5 #33

Runner `krakbus.scenarios.threshold_runner` obsługuje projekt [REZERWA_PROTOKOL.yaml](REZERWA_PROTOKOL.yaml), niezależnie od historycznego CLI run-scenarios. Nie zmienia protokołów S1-S5. Kod wykonuje pełną siatkę zapasu i amplitudy, a kontrast shock ma referencję A=0 przy tym samym m. Dodatkowe kontrasty reserve i total odnoszą się do (m=1,A=0).

## Audyt

```bash
uv run -m krakbus.scenarios.threshold_runner --design docs/experiments/REZERWA_PROTOKOL.yaml --output data/processed/scenarios/m5-threshold-audit --stage audit
```

Audyt nie tworzy run ani nie losuje szumów. Sprawdza manifesty, źródła, model, zakres city/network27 i ekspozycję wszystkich odcinków. Wymaga istniejących migawek wskazanych w projekcie; nie odtwarza danych z aktualnego GTFS. City obejmuje linie aktywne osobno każdego dnia, a nie stałą listę wymuszającą obecność każdej linii we wszystkich dniach.

## Smoke

Utwórz osobny YAML z kopii projektu: ustaw `smoke: true`, `replications: 1`, `expected_pair_units: 18`, `logical_realizations: 738`, zachowując dni, zakresy, źródła i całą siatkę. Zapisz go w ignorowanym `data/processed/scenarios-configs/`, poza katalogiem docelowego run. Zmiana N bez jawnego smoke jest odrzucana.

```bash
uv run -m krakbus.scenarios.threshold_runner --design data/processed/scenarios-configs/m5-threshold-smoke.yaml --output data/processed/scenarios/m5-threshold-smoke-v1 --stage all
```

Polecenie wykonuje symulacje, zapisuje metryki i raport. `--stage run` pomija raport, a `--stage report` tworzy go ponownie wyłącznie z kompletnych zapisanych partycji i zgodnego protokołu. Raport N=1 ma status SMOKE; przedziały takiej próby technicznej nie są podstawą wniosków naukowych. Aktualny smoke rozpoczęto z techniczną kopią YAML; jej dokładne bajty są zachowane w `partitions/inputs/design.yaml`.

## Archiwum i wznowienie

`run.json` wiąże protokół, kod produkcyjny, wersje bibliotek, hashe źródeł, model i zakres linii każdego dnia. `partitions/inputs` archiwizuje pełne sieci dni, bank calib, modele, manifesty rodziców, ekspozycję i pochodzenie parametrów. Każda partycja zakres-źródło-dzień-replikacja zapisuje kompletną siatkę atomowo: `metrics.parquet`, `chronology.parquet`, `timing.parquet`; replikacja 0 dodatkowo pełne `events.parquet` wszystkich komórek i identity. Kolejne replikacje można odtworzyć z modelu i seeda. Pełne zdarzenia nie są kopiowane dla wszystkich N.

Do wznowienia użyj tego samego polecenia i `--resume`. Można wskazać zachowany `partitions/inputs/design.yaml`, ponieważ tożsamość wiąże treść projektu, a nie ścieżkę technicznej kopii YAML. Wznowienie odrzuca zmienione źródła, kod i protokół oraz weryfikuje SHA istniejących partycji. Częściowo zapisane partycje są zachowywane pod nazwą `.incomplete-*`, następnie odtwarzane. Nie nadpisuj istniejących wyników po zmianie modelu.

`partitions/analysis-v1` zawiera metryki, średnie i CI oraz sąsiednie kontrasty mnożników. `reports/summary.csv`, `adjacent.csv`, sześć PNG i `index.html` prezentują oba zakresy i wszystkie źródła. Bootstrap zachowuje parowanie, równe wagi dni i NaN. Liczba bezpośrednich ekspozycji różni się między źródłami i zakresami, więc surowe krzywe nie są rankingiem miejsc interwencji.

## Bramka pełnego wykonania

`reports/chronology-gate.json` zapisuje ujemne rzeczywiste czasy jazdy i nakładanie się kolejnych kursów pojazdu. Sumy obejmują komórki/replikacje, a nie unikalne zdarzenia; baseline należy oceniać osobno. Status `requires_protocol_revision` oznacza, że pełnego N=30 nie uruchamiamy na tej podstawie. Runner pozostawia diagnostyczny historyczny wynik bez przycinania czasów. Nie zmienia minimum jazdy ani reguły pętli po cichu.

Przed pełnym uruchomieniem wymagane są przejście testów, kontrola artefaktów smoke, odtworzenie identity, zgodność A=0 z własną referencją, brak propagacji poza graf, wznowienie bez zmiany mtime, pomiar czasu/dysku i ocena bramki chronologii. Jeśli konieczna jest zmiana modelu, trzeba opisać nowe założenie w osobnym protokole i ocenić baseline przed interpretacją skanu. Sama implementacja i smoke nie zamykają #33.
