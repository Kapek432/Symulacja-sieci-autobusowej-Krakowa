# Ocena i aktualizacja modeli

Wyniki i ograniczenia: [WYNIKI_M4.md](WYNIKI_M4.md). Protokół eksperymentu jest
w sekcji `validation` konfiguracji. Parametry i progi ustalamy przed oceną;
zmiana po obejrzeniu valid wymaga osobnego eksperymentu.

## Uruchomienie

```bash
uv sync --group dev --group visualization
uv run validate-model \
  --snapshot data/processed/calib/m3-a-corridor-v2 \
  --registry configs/calib \
  --config configs/config.yaml \
  --output data/processed/validation/moj-nowy-run --stage all
```

`all` wykonuje audit, predykcje, porównanie i eksport HTML/PNG/CSV/parquet.
Etapy `audit`, `predict`, `compare` i `blocks` można wywołać oddzielnie.
`blocks` wymaga protokołu wszystkich aktywnych linii i wariantów
`m3`/`no_cross_route_blocks`. Eksport ukończonego runu:

```bash
uv run validate-model --snapshot data/processed/calib/m3-a-corridor-v2 \
  --registry configs/calib --output data/processed/validation/moj-nowy-run \
  --stage report
```

Raport otwieramy z `reports/final/index.html`. Mapy zawierają dane lokalnie,
ale bibliotekę JavaScript pobierają przez internet. Każda mapa przedstawia
osobny dzień i okno; nie wymaga tokenu mapowego. Kolory oznaczają różnicę
średnich przyrostów sim − obs w sekundach, na tych samych odcinkach.
Marey pokazuje pierwszy dzień i pierwszy seed każdej kohorty, wybrane bez
szukania najlepiej wyglądającej realizacji.

Wznowienie obliczeń wymaga `--resume` i identycznego kodu, konfiguracji, modeli
i danych. Partycje ukończone i zgodne z SHA są pomijane. Zmiana wejść wymaga
nowego katalogu. Sam eksport raportu korzysta z zachowanych wyników, bez
ponownego dopasowania lub uruchamiania symulacji.

## Gdy przyjdą nowe dane

Najpierw wykonujemy zwykłe przyrostowe przetwarzanie `uv run build-events`.
Tylko dni kompletne mogą wejść do oceny. Stan podziału można obejrzeć bez zmian:

```bash
uv run prepare-calibration --refresh --dry-run
```

Do oceny aktualnego modelu tworzymy migawkę potomną, kopiując trening M3
bez ponownego liczenia jego wsparcia:

```bash
uv run python -m krakbus.validation.refresh \
  --snapshot data/processed/calib/m3-a-corridor-v2 \
  --output data/processed/validation/nowe-wejscia-v1
uv run validate-model \
  --snapshot data/processed/validation/nowe-wejscia-v1 \
  --registry configs/calib \
  --config data/processed/validation/nowe-wejscia-v1/evaluation-protocol.yaml \
  --output data/processed/validation/nowa-ocena-v1 --stage all
```

Oryginalny valid pozostaje osobno. Nowe dni robocze późniejsze od zamrożonego
okresu trafiają do `out_of_time`; weekendy i dni specjalne do osobnych kohort.
Provisional/gap nie są oceniane. Dzień specjalny musi dodatkowo spełniać zwykłe
progi kompletności. Pusta kohorta ma status `unavailable`. SHA danych treningowych
musi nadal odpowiadać globalnemu modelowi M3. Odświeżenie **nie kalibruje modelu**.

Ponowna kalibracja jest osobną decyzją i eksperymentem: nowe dni treningowe
wybieramy jawnie przez istniejące `prepare-calibration --extend-calib ...`,
zachowując chronione dni valid. Powstają nowa migawka, nowe modele i nowa ocena;
nie podmieniamy historycznych wyników. Dni już ocenione nie mogą służyć do
wyboru parametrów tego samego raportowanego eksperymentu.

## Kalibracja kolejnych linii

```bash
uv run python -m krakbus.validation.scaleout_snapshot \
  --source data/processed/calib/m3-a-corridor-v2 \
  --output data/processed/validation/moje-wsparcie
uv run python -m krakbus.validation.scaleout_run \
  --snapshot data/processed/validation/moje-wsparcie \
  --output data/processed/validation/moj-scaleout
# Po przerwaniu: ta sama komenda z --resume.
```

Kolejka zachowuje kopię kodu i konfiguracji w `worker/`, budżet prób, ranking
wyłącznie calib, checkpointy, logi i `outcomes.csv`. Najpierw uzupełnia korytarz,
potem linie LOO po sprawdzeniu freeze, następnie ranking do celu coverage.
Nie zmieniamy `worker/` w trakcie joba. Aby przyjąć inny budżet lub kod, tworzymy
nowy eksperyment. `result.json` wskazuje końcowy rejestr artefaktu.

Nowy rejestr przekazujemy jawnie w `--registry`; aktywne `configs/calib/` nie
jest nadpisywane. Ocena lokalnie dopasowanych linii ma `model_mode=post_route_fit`.
Oryginalną ocenę przestrzenną nadal wykonujemy na zamrożonych prognozach M3
z `model_mode=spatial_loo` i oryginalnymi seedami z manifestu.

## Interpretacja

- RMSE dotyczy średniej prognozy po replikacjach, liczonej na dobrych przyjazdach.
- `sigma_e_s` oznacza odchylenie błędu odstępu między kolejnymi kursami,
  nie odchylenie opóźnienia pojedynczego autobusu.
- Bootstrap losuje całe sparowane dni. Trzy dni valid i dwa weekendowe dają
  przedziały opisowe; zwiększenie liczby seedów nie zwiększa liczby dni.
- Wariant A szacuje efekt ocenianego dnia z jego obserwacji, więc pozostaje
  osobną diagnostyką warunkową. Raport odmawia eksportu, jeśli zamówiona
  diagnostyka nie została ukończona.
- Pary pętli wymagają rzeczywistej zgodności pojazdu w obserwacjach. Symulacje
  porównujemy na tych samych kluczach, także po rozcięciu bloków w ablacji.
- Brak kontroli, mała liczebność, nieaktywna linia lub nieokreślona korelacja
  to jawny status. Nie zastępujemy ich zerem.
- Coverage oznacza udział dobrych przyjazdów calib na liniach z ukończonym
  indywidualnym fitem. Nie oznacza trafności modelu.
