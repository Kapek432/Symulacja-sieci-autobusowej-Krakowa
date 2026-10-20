# Draft sprawozdania AGH SSD

Osiem rozdziałów odpowiada dostarczonemu wzorcowi
[`../AGH __ SSD __ dokumentacja projektu/`](<../AGH __ SSD __ dokumentacja projektu/>).
Oryginalne pliki pozostają niezmienione. `agh_ssd.sty` zachowuje format A4,
marginesy, krój Times i interlinię 1,5; usuwa przykładowe metadane i nieużywane
dodatki. Dla Unicode używa fontspec, dla pdfLaTeX kodowania T1.

Liczby i figury odtwarzamy ze zweryfikowanego raportu:

```bash
uv run python -m krakbus.validation.latex_export \
  --report data/processed/validation/m4-weekend-reviewed-v1/reports/final \
  --output docs/raport/generated
```

`generated/sources.json` identyfikuje manifest źródła i SHA figur. Pliki generowane
i PDF nie trafiają do Git. Brak lokalnych artefaktów oznacza konieczność odtworzenia
oceny według [WALIDACJA.md](../WALIDACJA.md), a następnie eksportu. Nie wpisujemy
wyników ręcznie do tabel.

Otwórz ten katalog w edytorze LaTeX Codex i skompiluj `main.tex`. Alternatywnie:

```bash
cd docs/raport
tectonic --keep-logs main.tex
```

Draft obejmuje dane, model, realizację, kalibrację, weryfikację i aktualne
ograniczenia. Wyniki M5, końcowa redakcja oraz kompletna ocena nowych dni
out-of-time pozostają do uzupełnienia na podstawie rzeczywistych eksperymentów.
