# Dane i przygotowanie obserwacji

Rozkłady GTFS pochodzą z archiwum ZTP w Krakowie. Logger projektu zapisuje komunikaty GTFS-Realtime o pozycjach pojazdów i prognozach przejazdu oraz nowe wersje rozkładu. Używamy czasu z raportu pojazdu do odtworzenia zdarzeń i odpowiedniej wersji GTFS do przypisania kursów.

## Pobranie i scalanie danych

Pobierz folder `raw_A` zgodnie z [instrukcją dostępu](../../README.md#dostęp-do-archiwum-danych). Jeżeli Dysk Google podzielił pobranie na kilka ZIP-ów, rozpakuj je do jednego katalogu tymczasowego. W środku powinny być trzy podkatalogi.

~~~text
data/raw_A/
├── static/              # archiwa rozkładów GTFS i sumy kontrolne
├── trip_updates/        # komunikaty o kursach w partycjach date=YYYY-MM-DD
└── vehicle_positions/   # raporty pojazdów w partycjach date=YYYY-MM-DD
~~~

W przykładach katalog tymczasowy to `Downloads/raw_A_import/raw_A`. Uruchom polecenie z katalogu głównego projektu. Pliki obecne już w projekcie, których nie ma w nowym archiwum, pozostają na dysku.

macOS i Linux

~~~bash
mkdir -p data/raw_A
rsync -av --size-only ~/Downloads/raw_A_import/raw_A/ data/raw_A/
~~~

PowerShell

~~~powershell
robocopy "$HOME\Downloads\raw_A_import\raw_A" "data\raw_A" /E /XO
~~~

## Budowa zdarzeń i kontrola jakości

~~~bash
uv sync --frozen
uv run --frozen build-events
uv run --frozen events-quality --days 2026-10-14
~~~

`build-events` łączy raporty postoju tego samego pojazdu na danym przystanku. Pierwszy i ostatni raport postoju dają przybliżony czas przyjazdu i odjazdu. Odstępy od sąsiednich raportów określają niepewność. Domyślne progi są w [konfiguracji](../../configs/config.yaml).

Kursy nocne mogą kończyć się po północy. Dla każdej doby obsługi skrypt czyta partycje UTC z trzech sąsiednich dat i przypisuje zdarzenia do doby kursu. Przetwarza ponownie tylko doby, dla których zmieniły się wejścia, progi rekonstrukcji lub wersja przetwarzania albo brakuje plików wynikowych. Zapisuje zdarzenia w `data/processed/events/`, powiązania między kursami w `chains/` oraz rejestr i sumy wejść w `days.csv` i `manifest.json`.

`events-quality` podaje pokrycie, niepewność, luki i rozkład opóźnień. Gdy nie podasz dat, wybiera trzy ostatnie pełne doby. Wykres rozkładu i obserwacji dla jednej linii tworzy `uv run --frozen marey 179 2026-10-14`.

## Logger

~~~bash
OUT_DIR=data/logger/raw_A uv run --frozen --with requests --with gtfs-realtime-bindings python tools/observations/logger_autobusy.py
~~~

Logger domyślnie pobiera grupę autobusów `A`. `GROUP` wybiera grupę, `POLL_S` ustala odstęp pobierania w sekundach, a `FLUSH_S` reguluje zapis bufora. Ctrl+C kończy zbieranie z zapisem bufora. `OUT_DIR` kieruje nowy zapis do osobnego katalogu.

## Powiązane instrukcje

- [Podział i zamrożenie danych badania](zamrozenie.md)
- [Przykładowy przebieg DES i odtwarzanie wyników](../../README.md#przygotowanie-obserwacji-i-symulacja-linii-179)
- [Pobieranie NMT i ortofotomapy](geoportal.md) oraz [przygotowanie map do Unity](../unity/mapy.md)
