# Symulacja sieci autobusowej Krakowa

Propagacja opóźnień w sieci autobusowej Krakowa: symulacja zdarzeń dyskretnych z łańcuchami kursów, kalibrowana i walidowana na danych GTFS-Realtime ZTP.

- Indeks dokumentacji: [docs/README.md](docs/README.md).
- Temat (dla prowadzącego): [`TEMAT.md`](TEMAT.md)
- Plan realizacji i kamienie milowe: [`docs/PLAN_REALIZACJI.md`](docs/PLAN_REALIZACJI.md)
- Zbiorcze wyniki i wnioski M3: [`docs/results/WYNIKI_M3.md`](docs/results/WYNIKI_M3.md).
- Dziennik prac (co zrobione, decyzje; wpis po każdej implementacji): [`docs/DZIENNIK.md`](docs/DZIENNIK.md)
- Opis skryptów danych: [`sandbox/gtfs-experiments/README_skrypty.md`](sandbox/gtfs-experiments/README_skrypty.md)
- Kalibracja M3 i aktualizacja po dopływie dni: [`docs/model/KALIBRACJA.md`](docs/model/KALIBRACJA.md). Przygotowanie/fit: `prepare-calibration`, `calibrate-route`, `calibrate-corridor`, `refine-calibration`; diagnostyka: `validate-calibration`, `assess-calibration`, `screen-calibration`, `compare-sensitivity`, `profile-calibration`. Komendy uruchamiamy przez `uv run`.
- NMT i ortofotomapa do Unity: [`docs/data/GEOPORTAL.md`](docs/data/GEOPORTAL.md), komenda `uv run --group geodata fetch-geoportal --bbox XMIN YMIN XMAX YMAX` (EPSG:2180).
- [Sceny Unity i instrukcje uruchomienia](docs/unity/UNITY_PRESENTATION.md#sceny-do-pokazu) - porównania GPS i DES, replay całego miasta, zakłócenie oraz proponowane linie do Areny i przez Libertów.
- Warstwy OSM na tym terenie: [`docs/unity/UNITY_OSM.md`](docs/unity/UNITY_OSM.md), `uv run --group geodata export-osm` (po `export-terrain`).
- Budynki LoD1 na tym terenie: [`docs/unity/UNITY_BUILDINGS.md`](docs/unity/UNITY_BUILDINGS.md), `uv run --group geodata export-buildings` (po `export-terrain`).

## Szybki start

Wymagania: [uv](https://docs.astral.sh/uv/), Python 3.14.

```
uv sync
```

Dane surowe nie są w repo. Pobierz folder `raw_A` (z `vehicle_positions/`, `trip_updates/`, `static/`) ze wspólnego Google Drive i scal go z `data/raw_A/` w katalogu projektu (procedura: [`docs/milestones/M0_fundament.md`](docs/milestones/M0_fundament.md)), potem:

```
uv run build-events
uv run events-quality
uv run sandbox/gtfs-experiments/week_analysis.py 179
```

`build-events` przelicza tylko dni, których dotyczą nowe pliki (`--dry-run` pokazuje które, `--full` liczy wszystko od zera). Wyniki: `data/processed/events/YYYY-MM-DD.parquet` (zdarzenia per data obsługi), `data/processed/chains/YYYY-MM-DD.parquet` (łańcuchy kursów pojazdów), `data/processed/days.csv` (status dni: `complete` / `provisional` / `gap` / `special`), `data/processed/manifest.json`, raport w `data/processed/week_report/`.

Kod pakietu: `src/krakbus/` (`ingest/` rozkład GTFS i surowe partycje, `observed/` zdarzenia i rejestr dni), progi w `configs/config.yaml`.

Diagnostyka pokrycia raportami postoju: `uv run audit-headway-coverage` analizuje lokalne pełne dni robocze, zapisując liczniki, odstępy, wykresy i manifest bez zmiany wejść. [Wyniki i odtworzenie #21](docs/data/POKRYCIE_STATUSU_1.md).

## Testy i lint

```
uv run pytest
uv run ruff check .
```

## Odtworzenie zamrożonej serii

[Instrukcja verify/report i lokalnego archiwum](docs/data/ODTWARZANIE_FINAL.md). Kontrola: `uv run python tools/reproduce_final.py --phase verify`. Dane analiz pozostają poza Git; `--public-only` sprawdza wyłącznie część publiczną.

## Panel walidacji i eksperymentów

Panel porównuje błędy sześciu modeli względem GPS dla całej sieci lub wybranej linii. W zakładce **Eksperymenty** można obejrzeć sześć przypadków z porównaniem wariantów i wnioskami dla organizatora transportu. [Uruchomienie lokalnego panelu](apps/panel-walidacji/README.md).
