# Odtworzenie końcowych wyników

## Zakres

Narzędzie `tools/reproduce_final.py` sprawdza sumy, odtwarza końcowe publikacje i tworzy lokalne archiwum. Do odtworzenia potrzebne są dwa katalogi: `data/processed/final-v1` dla zamrożonych źródeł i analiz o stałym zakresie oraz `data/processed/final-v1-extended-test` dla wyników na pełnym TEST. Narzędzie pracuje na zapisanych wynikach symulacji.

Wymagane są Python >=3.14 zgodnie z `pyproject.toml` (wersja wykonania jest zapisana w manifeście), `uv` oraz zależności z `uv.lock`. W katalogu projektu wykonaj `uv sync --frozen`. Pełna kontrola i publikacja wymagają prywatnych danych. Same pliki Git wystarczają tylko do kontroli części publicznej.

[Instrukcja dostępu do surowego archiwum](../../README.md#dostęp-do-archiwum-danych) opisuje dane potrzebne do odtworzenia obserwacji. Do odtworzenia końcowych tabel i wykresów potrzebujesz gotowych katalogów z zapisanymi wynikami przebiegów, wymienionych powyżej.

## Weryfikacja i publikacja

```bash
uv run python tools/reproduce_final.py --phase verify
uv run python tools/reproduce_final.py --phase report --output data/processed/final-v1-extended-report-nowy
```

Pierwsze polecenie porównuje SHA-256 kodu, dokumentacji i lokalnych danych z `docs/benchmarks/final-v1/reproduction-manifest.json`. Brak lub zmiana pliku przerywa kontrolę. Drugie wykonuje tę samą kontrolę, kopiuje źródła i dane do katalogu tymczasowego i uruchamia publikatory. Wynik zawiera `docs/`, `reproduction.log` i `report-manifest.json`. Katalog wyjściowy musi być nowy i znajdować się poza `src/`, `tools/`, `configs/`, `docs/` oraz katalogami danych źródłowych. Oryginalne dane i bieżący dokument pozostają bez zmian. Na czas publikacji potrzeba dodatkowo około łącznego rozmiaru obu katalogów analiz wolnego miejsca; kopia danych jest usuwana po udanym wykonaniu. Osobna [instrukcja kompilacji PDF](../raport/README.md) prowadzi do lokalnej kopii sprawozdania w `docs/raport/build/`.

```bash
uv run python tools/reproduce_final.py --phase verify --public-only
```

Kontrola publiczna nie potwierdza obecności ani poprawności prywatnych danych i nie jest dowodem pełnej odtwarzalności.

## Archiwum dla zespołu

```bash
uv run python tools/reproduce_final.py --phase bundle --output data/exports/final-v1-extended-analysis.tar.gz
uv run python tools/reproduce_final.py --archive data/exports/final-v1-extended-analysis.tar.gz
```

Archiwum zawiera źródła Python, narzędzia, testy, konfiguracje, dokumentację i fizyczne artefakty analiz. Wewnętrzny `bundle-manifest.json` podaje SHA-256 każdej pozycji. Weryfikacja czyta całe archiwum bez rozpakowania i sprawdza kompletność, sumy i dozwolone ścieżki. Narzędzie niczego nie wysyła do zewnętrznych usług. Lokalny plik trzeba przekazać pozostałym autorom osobno; nie ma publicznego adresu pobrania.

Po otrzymaniu pliku sprawdź jego zewnętrzną sumę SHA-256 przekazaną osobno, rozpakuj go do nowego katalogu i wykonaj `uv sync --frozen`, a następnie `verify` i `report`. Pakiet nie zawiera projektu Unity, dużych replayów ani map; [instrukcja Unity](../unity/UNITY_FINAL.md) opisuje je oddzielnie. Pominięto też dowiązania robocze workerów, których publikatory nie potrzebują.

## Dowód wykonania i aktualizacja inwentarza

Wersje tabel, figur i raportów zapisano w [indeksie publikacji](../benchmarks/final-v1/publication-index.json). Odtworzenie uruchamia diagnostyki o stałym zakresie z bazowej migawki oraz publikuje analizy TEST z rozszerzonego zestawu.

Tryb `--phase lock` służy do świadomego zapisania nowego inwentarza po zmianie kodu lub dokumentacji. Nie używaj go do obejścia błędu weryfikacji otrzymanego pakietu. Nie zmienia manifestów i parametrów zamrożonych badań.

Po zatwierdzonej aktualizacji inwentarz bieżącej serii można zapisać z opcją `--phase lock --extended-data-root data/processed/final-v1-extended-test`.
