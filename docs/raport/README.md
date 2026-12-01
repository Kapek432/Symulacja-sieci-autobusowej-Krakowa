# Sprawozdanie AGH SSD

Zachowujemy [wzorzec AGH SSD](../templates/agh-ssd/AGH____SSD____dokumentacja_projektu.pdf): okładkę, ośmiorozdziałową strukturę i bibliografię. Autorzy: Kacper Lipiec, Bartosz Lech i Kamil Trojan. Istniejący dokument wejściowy to `main.tex`.

Rozdziały korzystają z [wyników końcowych](../results/README.md), tabel w `docs/benchmarks/final-v1` i wykresów w `docs/figures/`. Studium podróży do Areny na podstawie październikowych rozkładów ma osobny zakres. [Odtworzenie tabel i wykresów](../../README.md#odtworzenie-końcowych-wyników)

```bash
cd docs/raport
mkdir -p build
tectonic --keep-logs --outdir build main.tex
```

Wynik kompilacji to `docs/raport/build/main.pdf`. Opublikowaną kopię znajdziesz w [main.pdf](main.pdf).

Przy kompilowaniu w edytorze z ograniczonym dostępem do plików ustaw katalog projektu na `docs`, a plik główny na `raport/main.tex`, aby obrazy z `docs/figures` należały do tego samego projektu.
