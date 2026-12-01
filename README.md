# Symulacja sieci autobusowej Krakowa

Badamy, jak opóźnienia rozchodzą się w sieci autobusowej Krakowa i jak zmiana rozkładu lub lokalne utrudnienie wpływa na ofertę dla pasażerów. Model symulacji zdarzeń dyskretnych (DES) odtwarza obiegi autobusów i pozwala śledzić przenoszenie opóźnień na kolejne kursy. Parametry dopasowaliśmy do danych GTFS-Realtime ZTP w Krakowie, a dokładność oceniliśmy na osobnych dobach.

- [Sprawozdanie PDF](docs/raport/main.pdf)
- [Końcowe wyniki i wykresy](docs/results/FINAL_WYNIKI.md)
- [Indeks dokumentacji](docs/README.md)

## Szybki start bez pobierania danych

Pobierz repozytorium i otwórz jego główny katalog. Polecenia poniżej uruchamiaj z tego katalogu, chyba że podano inną ścieżkę. Każdy z czterech przykładów można uruchomić osobno.

### Panel walidacji i eksperymentów

Zainstaluj Node.js 24 lub nowszy z npm. Przy pierwszym uruchomieniu pobierz zależności, następnie włącz panel.

```bash
npm --prefix apps/panel-walidacji ci
npm --prefix apps/panel-walidacji run dev
```

Otwórz [panel w przeglądarce](http://localhost:5180/). W zakładce **Walidacja modeli** porównasz sześć wariantów względem GPS dla całej sieci lub wybranej linii i zobaczysz jej trasę. W zakładce **Eksperymenty** jest siedem przypadków z wynikami i wnioskami dla organizatora transportu. Panel korzysta z wyników zapisanych w repozytorium. [Instrukcja panelu](apps/panel-walidacji/README.md)

Jeśli port 5180 jest zajęty, użyj `npm --prefix apps/panel-walidacji run dev -- --port 5181` i otwórz [panel na porcie 5181](http://localhost:5181/).

### Przykład DES i kontrola opublikowanych wyników

Zainstaluj [uv](https://docs.astral.sh/uv/). Projekt wymaga Pythona 3.14 lub nowszego. Uruchom próbę na małym przykładowym rozkładzie zapisanym w testach.

```bash
uv sync --frozen
uv run --frozen pytest -q tests/sim/test_run.py::test_fast_engine_gives_same_events_as_simpy
uv run --frozen python tools/reproduce_final.py --phase verify --public-only
```

Pierwsze sprawdzenie uruchamia dwa silniki DES na tych samych kursach i porównuje symulowane opóźnienia. Oczekiwany wynik to `1 passed`. Drugie sprawdza sumy kontrolne opublikowanych plików. Powinno zakończyć się komunikatem `Zakończono verify; zakres publiczny`.

### Przykładowe odtwarzanie GPS w Unity

1. W Unity Hub dodaj projekt z istniejącego katalogu `unity/`. Wybierz Unity **6000.6.6f1**, wersję zapisaną w [`ProjectVersion.txt`](unity/ProjectSettings/ProjectVersion.txt), i poczekaj na import pakietów.
2. W oknie **Project** otwórz `Assets/Scenes/BusReplay.unity` i kliknij **Play**.
3. W oknie **Game** zobaczysz ruch autobusów na podstawie półgodzinnego nagrania GPS. Użyj suwaka czasu lub kliknij wybrany autobus. Dane tego przykładu są w `unity/Assets/StreamingAssets/data/`.

Do obejrzenia sceny wystarczy edytor. Przy pracy nad projektem przydadzą się [instrukcja sterowania w Unity](docs/unity/UNITY_PRESENTATION.md#sterowanie) i [konfiguracja Unity MCP](docs/unity/UNITY_MCP.md).

### Sprawozdanie

[Gotowy PDF](docs/raport/main.pdf) zawiera końcowe wyniki i wnioski. Aby zbudować go ze źródeł, zainstaluj Tectonic i wykonaj poniższe polecenia. Pierwsza kompilacja może pobrać pakiety LaTeX. Lokalna kopia PDF trafi do `docs/raport/build/main.pdf`. [Szczegóły kompilacji](docs/raport/README.md)

```bash
cd docs/raport
mkdir -p build
tectonic --outdir build main.tex
```

## Dostęp do archiwum danych

Otwórz [folder projektu na Dysku Google](https://drive.google.com/drive/folders/1Ou5NgUdetd-nhAqDQBy03UHO1_KZZ-WL?usp=drive_link). Jeśli pojawi się informacja o braku dostępu, zaloguj się na konto Google i wybierz **Poproś o dostęp**, a następnie wyślij prośbę. Dostęp zatwierdza właściciel folderu.

### Przygotowanie obserwacji i symulacja linii 179

Po otrzymaniu dostępu pobierz surowe dane autobusowe i umieść je w `data/raw_A/`. W środku powinny być katalogi `vehicle_positions/`, `trip_updates/` i `static/` z archiwami rozkładów GTFS. [Szczegółowy układ i scalanie danych](docs/milestones/M0_fundament.md#rutyna-po-każdym-wgraniu-danych-z-maszyny-loggera)

Z głównego katalogu repozytorium przygotuj zdarzenia, sprawdź ich jakość i uruchom przykładowy przebieg dla doby obsługi 14 października 2026 r. Przykład wymaga danych z tej doby, a przyrostowe `build-events` przetwarza wszystkie dostępne nowe lub zmienione doby. Wariant symulacji poniżej korzysta z parametrów startowych zapisanych w repozytorium.

```bash
uv sync --frozen
uv run --frozen build-events
uv run --frozen events-quality --days 2026-10-14
uv run --frozen simulate --date 2026-10-14 --scope pilot --engine fast --seed 0 --config configs/final/v1/initial-model.yaml
uv run --frozen marey 179 --sim 2026-10-14_pilot_fast_s0
```

`build-events` zapisuje przyjazdy i odjazdy w `data/processed/events/`, obiegi w `data/processed/chains/` oraz rejestr dni w `data/processed/days.csv`. Symulowany przebieg znajdziesz w `data/processed/sim/2026-10-14_pilot_fast_s0/` (`events.parquet`, `run.json`). Wykres rozkładu, GPS i DES trafia do `data/processed/week_report/figures/`. [Diagnostyka obserwacji i pozostałe polecenia](docs/data/SKRYPTY_DANYCH.md)

### Zbieranie nowych danych

Logger zapisuje bieżące komunikaty ZTP oraz kolejne wersje rozkładu. Jeśli chcesz zacząć osobny zapis, ustaw katalog wyjściowy i uruchom go z głównego katalogu repozytorium. Dane pojawią się w `data/logger/raw_A/`. Do zakończenia zbierania użyj Ctrl+C. [Parametry loggera](docs/data/SKRYPTY_DANYCH.md#logger_autobusypy)

```bash
OUT_DIR=data/logger/raw_A uv run --frozen --with requests --with gtfs-realtime-bindings python tools/observations/logger_autobusy.py
```

### Odtworzenie końcowych wyników

Do pełnej kontroli i ponownego wygenerowania tabel oraz wykresów potrzebujesz obu katalogów z zapisanymi wynikami przebiegów. `data/processed/final-v1/` zawiera zamrożone źródła i analizy o stałym zakresie, a `data/processed/final-v1-extended-test/` wyniki dla pełnego TEST.

```bash
uv run --frozen python tools/reproduce_final.py --phase verify
uv run --frozen python tools/reproduce_final.py --phase report --output data/processed/final-v1-extended-report-nowy
```

Tryb `verify` sprawdza sumy kontrolne plików projektu i obu katalogów danych. Tryb `report` po weryfikacji odtwarza tabele i wykresy z zapisanych przebiegów w kopii roboczej. Wybierz nowy katalog wyjściowy poza katalogami wejść, kodu i dokumentacji. Wynik zawiera `docs/`, `reproduction.log` i `report-manifest.json`. Do utworzenia kopii roboczej potrzeba dodatkowego miejsca o rozmiarze zbliżonym do obu katalogów danych razem. Wersje tabel i wykresów są w [indeksie publikacji](docs/benchmarks/final-v1/publication-index.json).

Do ponownego dopasowania modelu, walidacji na nowych danych lub uruchamiania innych scenariuszy skorzystaj z instrukcji [kalibracji](docs/model/KALIBRACJA.md), [walidacji](docs/model/WALIDACJA.md) i [eksperymentów](docs/model/SCENARIUSZE.md).

#### Archiwum robocze dla zespołu

```bash
uv run --frozen python tools/reproduce_final.py --phase bundle --output data/exports/final-v1-extended-analysis.tar.gz
uv run --frozen python tools/reproduce_final.py --archive data/exports/final-v1-extended-analysis.tar.gz
```

Archiwum zawiera kod, testy, konfiguracje, dokumentację i lokalne artefakty analiz. Z drugiego polecenia dowiesz się, czy zawartość jest zgodna z wewnętrznym manifestem. Po otrzymaniu archiwum sprawdź również sumę SHA-256 całego pliku przekazaną przez nadawcę, rozpakuj je do nowego katalogu i wykonaj `uv sync --frozen`, a potem `verify` i `report`. Projekt Unity, replaye i mapy przygotuj według instrukcji Unity poniżej.

Tryb `--phase lock` aktualizuje listę plików i sumy kontrolne po świadomych zmianach w kodzie lub dokumentacji. Przy aktualizacji inwentarza końcowej serii wskaż też `--extended-data-root data/processed/final-v1-extended-test`.

### Sceny Unity z wynikami i mapami

Porównanie GPS z DES na 179 i w całym mieście, pokaz zakłócenia oraz sceny rezerwy i proponowanych linii korzystają z osobnych pakietów replayu lub map. Po przygotowaniu pakietu we wskazanej ścieżce otwórz właściwą scenę i kliknij **Play**.

- [Lista scen i sposobów uruchomienia](docs/unity/UNITY_PRESENTATION.md#sceny-do-pokazu) obejmuje także Arenę, Libertów i autobus rezerwowy.
- [Przygotowanie paczek końcowych](docs/unity/UNITY_FINAL.md) opisuje eksport GPS i DES z zamrożonej serii.
- [Ortofotomapa i model terenu dla 179](docs/unity/UNITY_TERRAIN.md), [mapa całego miasta](docs/unity/UNITY_CITY.md) i [fotogrametria MSIP](docs/unity/UNITY_MSIP_CITY.md) mają osobne instrukcje pozyskania i przygotowania plików.
- [Indeks Unity](docs/unity/README.md) prowadzi również do instrukcji warstw OpenStreetMap, budynków, modeli autobusów i mebli przystankowych.

## Struktura repozytorium

~~~text
.
├── apps/
│   └── panel-walidacji/      # panel wyników i eksperymentów
├── configs/                  # parametry modelu i konfiguracje eksperymentów
│   └── final/                # ustawienia końcowej serii badań
├── data/                     # lokalne dane i wyniki obliczeń
├── docs/
│   ├── data/                 # źródła danych i instrukcje przygotowania
│   ├── raport/               # źródła LaTeX i sprawozdanie PDF
│   ├── results/              # wyniki, metody i wnioski
│   └── unity/                # instrukcje scen i eksportów
├── src/
│   └── krakbus/              # przetwarzanie danych, model DES i walidacja
├── tests/                    # testy Pythona
├── tools/
│   ├── calibration/          # skrypty dopasowania i oceny modelu
│   ├── geodata/              # obróbka danych mapowych
│   ├── journeys/             # porównanie czasów podróży
│   ├── network_experiments/  # eksperymenty w skali sieci
│   ├── observations/         # logger GPS i analiza obserwacji
│   ├── reports/              # generatory tabel, raportów i wykresów
│   └── unity/                # przygotowanie pakietów do odtwarzania
└── unity/
    └── Assets/
        ├── Scenes/           # sceny GPS, DES i eksperymentów
        └── StreamingAssets/  # dane odtwarzania
~~~

## Testy

```bash
uv run --frozen pytest
uv run --frozen ruff check src tests
npm --prefix apps/panel-walidacji test
npm --prefix apps/panel-walidacji run build
```

Testy panelu uruchom po instalacji jego zależności.

- [Plan realizacji](docs/PLAN_REALIZACJI.md)
- [Dziennik prac](docs/DZIENNIK.md)
