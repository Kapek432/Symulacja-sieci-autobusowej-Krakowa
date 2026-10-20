# Instrukcje dla agentów (cały zespół)

- Po każdej zakończonej implementacji dopisz wpis na górze `docs/DZIENNIK.md` (szablon w pliku): data, autor (`git config user.name`), commity, co zrobione, decyzje z uzasadnieniem, co sprawdzone, co otwarte. Nie zmieniaj cudzych wpisów. Zaznacz zrobione punkty w `docs/milestones/*.md`.
- Commity: bez stopek AI (`Co-authored-by: Cursor`, `Co-authored-by: Claude`, `Generated-by` itp.). Format tematu: `(feat|fix|docs|style|chore) opis`.
- Narzędzia: `uv run` zamiast `python`; testy `uv run pytest`, lint `uv run ruff check src tests`. Kod w `src/krakbus/`, progi w `configs/config.yaml`, `logging` zamiast `print` w `src/`.
- Nie commitować `data/` (surowe ani przetworzone). Nie edytować `TEMAT.md`.
- Plan i kamienie milowe: `docs/PLAN_REALIZACJI.md`, `docs/milestones/`.

## Formatowanie Markdown

Nie wolno stosować automatycznego łamania fizycznych linii w plikach Markdown (`.md`). Każdy akapit musi pozostawać w jednej fizycznej linii, niezależnie od jej długości. Nie należy dzielić zdań ani akapitów w celu zachowania limitu znaków w wierszu; zawijanie ma odbywać się wyłącznie wizualnie w edytorze (soft wrap). Reguła dotyczy zarówno tworzenia nowych plików, jak i modyfikowania istniejących. Należy zachować podziały linii wymagane przez składnię Markdown, w tym granice akapitów, nagłówki, elementy i zagnieżdżenia list, tabele, bloki kodu oraz jawne przełamania wiersza. Przy użyciu formattera wyłącz fizyczne zawijanie prozy.
