# Sprawozdanie AGH SSD

Zachowujemy [wzorzec AGH SSD](../templates/agh-ssd/AGH____SSD____dokumentacja_projektu.pdf): okładkę, ośmiorozdziałową strukturę i bibliografię. Autorzy: Kacper Lipiec, Bartosz Lech i Kamil Trojan. Istniejący dokument wejściowy to `main.tex`.

Rozdziały korzystają z [końcowej serii po zamrożeniu danych](../results/FINAL_WYNIKI.md), tabel CSV w `docs/benchmarks/final-v1` i figur w `docs/figures/final-v1`. Indeks wyników zawiera polecenia publikacji i sumy kontrolne. Historyczne studium planowych podróży do Areny jest jawnie oddzielone. Stary eksport korytarza w `generated` nie jest źródłem aktualnych tabel.

```bash
cd docs/raport
mkdir -p build
tectonic --keep-logs --outdir build main.tex
```

Wynik kompilacji to `docs/raport/build/main.pdf`. PDF zapisany w repozytorium i objęty publicznym manifestem jest dostępny jako [main.pdf](main.pdf).

Przy kompilowaniu w edytorze z ograniczonym dostępem do plików ustaw katalog projektu na `docs`, a plik główny na `raport/main.tex`, aby obrazy z `docs/figures` należały do tego samego projektu. Nie trzeba kopiować figur ani tworzyć drugiego dokumentu. Wszystkie tabele i figury używają `[H]`. Wstępna wersja końcowego sprawozdania zawiera przegląd literatury i [zestawienie źródeł oraz dowodów](ZRODLA_I_DOWODY.md). Końcowy przegląd autorów i próba prezentacji pozostają otwarte. [Materiał na spotkanie 27.11.2026](../meetings/spotkanie-3/README.md) streszcza zakres i wnioski.
