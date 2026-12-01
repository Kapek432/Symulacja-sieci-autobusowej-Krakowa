# Uruchamianie eksperymentów

Scenariusz porównujemy z symulacją kontrolną tej samej doby i dla tych samych losowań. Zmiana dotyczy wskazanego odcinka, rozkładu lub decyzji dyspozytora. Każdy opis przypadku określa własne miary, zakres i koszty. [Wyniki według tematów](../results/README.md)

## Tabele i wykresy z zapisanych przebiegów

~~~bash
uv run --frozen python tools/reproduce_final.py --phase report --output data/processed/final-report-nowy
~~~

Polecenie weryfikuje sumy źródeł i tworzy publikacje w osobnym katalogu. Wymaga [obu migawek](../data/zamrozenie.md#migawki-i-odtwarzanie). W katalogu wynikowym znajdziesz pełne raporty Markdown, CSV, wykresy i manifest. [Indeks opublikowanych tabel i wykresów](../benchmarks/final-v1/publication-index.json)

## Przebiegi scenariuszy

Poniższe polecenia uruchamiają obliczenia bazowej serii. W pierwszej kolejności wymagają bazowej migawki z wybranym modelem i przygotowanych wejść scenariuszy. Procesy zapisują partycje i weryfikują tożsamość istniejących wyników. Do nowej konfiguracji wybierz osobny katalog za pomocą opcji podanych przez `--help`. Gdy chcesz tylko obejrzeć opublikowane wyniki, użyj panelu lub polecenia odtwarzania.

~~~bash
uv run --frozen python tools/calibration/audit_final_scenarios.py
uv run --frozen python tools/calibration/run_final_disruptions.py
uv run --frozen python tools/calibration/run_final_buffer_301.py
uv run --frozen python tools/calibration/run_final_reserve_bus.py
uv run --frozen python tools/calibration/prepare_final_arena.py
uv run --frozen python tools/calibration/run_final_arena.py --mode smoke
uv run --frozen python tools/calibration/run_final_arena.py --mode full --smoke-reference data/processed/final-v1/scenario-arena-smoke
~~~

[Arena](../results/agh-arena.md), [Libertów](../results/libertow.md), [Górka Narodowa](../results/gorka-narodowa.md) i [Płaszów](../results/krakow-plaszow.md) mają osobne wejścia do porównań podróży. [Linia 301](../results/linia-301.md) zawiera też osobny pilotaż korekty godzin odjazdu w stałych obiegach.

Przy wznawianiu wcześniejszych skanów zapasu, kaskad lub odstępów użyj wersji kodu i protokołu zgodnych z sumami w zapisanym `run.json`. Kontrola wznowienia obejmuje cały plik protokołu, w tym nagłówki.
