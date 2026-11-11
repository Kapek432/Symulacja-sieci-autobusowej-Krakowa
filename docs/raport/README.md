# Draft sprawozdania AGH SSD

Strona tytułowa, kolejność stron wstępnych, osiem rozdziałów i styl bibliografii odpowiadają [wzorcowi AGH SSD](../templates/agh-ssd/AGH____SSD____dokumentacja_projektu.pdf). Znak AGH na okładce pochodzi z pierwszej strony wzorca. Dodatkowe podsekcje i dodatek odpowiadają [planowi badawczemu](PLAN_BADAWCZY.md).

Liczby i figury odtwarzamy ze zweryfikowanego raportu:

```bash
uv run python -m krakbus.validation.latex_export \
  --report data/processed/scheduled-start-refit-v1/corridor-evaluation-v1/reports/final \
  --output docs/raport/generated
```

`generated/sources.json` identyfikuje manifest źródła i SHA figur. Pliki generowane i PDF nie trafiają do Git. Brak lokalnych artefaktów oznacza konieczność odtworzenia oceny według [WALIDACJA.md](../model/WALIDACJA.md), a następnie eksportu. Nie wpisujemy wyników ręcznie do tabel.

Otwórz ten katalog w edytorze LaTeX Codex i skompiluj `main.tex`. Alternatywnie:

```bash
cd docs/raport
tectonic --keep-logs main.tex
```

Draft obejmuje dane, model, realizację, kalibrację, weryfikację i aktualne ograniczenia. Do uzupełnienia pozostają wyniki scenariuszy, ocena na nowych dniach spoza kalibracji i końcowa redakcja.
