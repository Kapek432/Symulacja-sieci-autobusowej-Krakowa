# Odtworzenie końcowych wyników

## Zakres

Narzędzie `tools/reproduce_final.py` sprawdza pliki, odtwarza 15 publikacji i tworzy lokalne archiwum analiz. Nie dopasowuje parametrów i nie uruchamia nowych symulacji. Zamrożone dane pozostają w `data/processed/final-v1`, poza Git. Pakiet obejmuje końcowe publikacje `final-v1`, nie całą historię projektu ani odrębne historyczne studium planowych podróży do Areny.

Wymagane są Python >=3.14 zgodnie z `pyproject.toml` (wersja wykonania jest zapisana w manifeście), `uv` oraz zależności z `uv.lock`. W katalogu projektu wykonaj `uv sync --frozen`. Pełna kontrola i publikacja wymagają prywatnych danych. Same pliki Git wystarczają tylko do kontroli części publicznej.

## Weryfikacja i publikacja

```bash
uv run python tools/reproduce_final.py --phase verify
uv run python tools/reproduce_final.py --phase report --output data/processed/final-v1-report-nowy
```

Pierwsze polecenie porównuje SHA-256 kodu, dokumentacji i lokalnych danych z `docs/benchmarks/final-v1/reproduction-manifest.json`. Brak lub zmiana pliku przerywa kontrolę. Drugie wykonuje tę samą kontrolę, kopiuje źródła i dane do katalogu tymczasowego i uruchamia publikatory. Wynik zawiera `docs/`, `reproduction.log` i `report-manifest.json`. Katalog wyjściowy musi być nowy i znajdować się poza `src/`, `tools/`, `configs/`, `docs/` oraz katalogiem danych źródłowych. Oryginalne dane i bieżący dokument pozostają bez zmian. Na czas publikacji potrzeba dodatkowo około rozmiaru danych analiz wolnego miejsca; kopia danych jest usuwana po udanym wykonaniu. Kompilacja PDF jest osobna: `tectonic --keep-logs main.tex` w `docs/raport`.

```bash
uv run python tools/reproduce_final.py --phase verify --public-only
```

Kontrola publiczna nie potwierdza obecności ani poprawności prywatnych danych i nie jest dowodem pełnej odtwarzalności.

## Archiwum dla zespołu

```bash
uv run python tools/reproduce_final.py --phase bundle --output data/exports/final-v1-analysis.tar.gz
uv run python tools/reproduce_final.py --archive data/exports/final-v1-analysis.tar.gz
```

Archiwum zawiera źródła Python, narzędzia, testy, konfiguracje, dokumentację i fizyczne artefakty analiz. Wewnętrzny `bundle-manifest.json` podaje SHA-256 każdej pozycji. Weryfikacja czyta całe archiwum bez rozpakowania i sprawdza kompletność, sumy i dozwolone ścieżki. Narzędzie niczego nie wysyła do zewnętrznych usług. Lokalny plik trzeba przekazać pozostałym autorom osobno; nie ma publicznego adresu pobrania.

Po otrzymaniu pliku sprawdź jego zewnętrzną sumę SHA-256 przekazaną osobno, rozpakuj go do nowego katalogu i wykonaj `uv sync --frozen`, a następnie `verify` i `report`. Pakiet nie zawiera projektu Unity, dużych replayów ani map; [instrukcja Unity](../unity/UNITY_FINAL.md) opisuje je oddzielnie. Pominięto też dowiązania robocze workerów, których publikatory nie potrzebują.

## Dowód wykonania i aktualizacja inwentarza

18 listopada 2026 r. wszystkie 15 publikatorów zakończyło działanie w `data/processed/final-v1-report-20261118`. Wszystkie 81 porównanych tabel CSV i figur PNG miało identyczne SHA-256 jak bieżąca publikacja. Potwierdza to odtworzenie publikacji z zapisanych wyników, a nie ponowną kalibrację lub symulację.

Tryb `--phase lock` służy do świadomego zapisania nowego inwentarza po zmianie kodu lub dokumentacji. Nie używaj go do obejścia błędu weryfikacji otrzymanego pakietu. Nie zmienia manifestów i parametrów zamrożonych badań.
