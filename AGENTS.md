# Instrukcje dla agentów (cały zespół)

- `docs/DZIENNIK.md` jest lokalną notatką zespołu. Jeżeli prowadzisz dziennik, po zakończonej implementacji dopisz na górze datę, autora (`git config user.name`), commity, zakres prac, decyzje, wyniki sprawdzenia i otwarte sprawy. Zachowuj wpisy pozostałych osób, a pliku nie dodawaj do Git ani do paczki oddania. Jeśli masz lokalną checklistę kamienia milowego, zaznacz w niej ukończone punkty.
- Commity: bez stopek AI (`Co-authored-by: Cursor`, `Co-authored-by: Claude`, `Generated-by` itp.). Format tematu: `(feat|fix|docs|style|chore) opis`.
- Narzędzia: `uv run` zamiast `python`; testy `uv run pytest`, lint `uv run ruff check src tests`. Kod w `src/krakbus/`, progi w `configs/config.yaml`, `logging` zamiast `print` w `src/`.
- Nie commitować danych surowych ani wyników obliczeń z `data/`. Krótki opis tematu projektu utrzymywać w głównym `README.md`.
- Plany robocze przechowuj lokalnie w `local/plany/`. Checklisty kamieni milowych w `docs/milestones/` są lokalne.

## Styl Pythona i dokumentacja kodu

- Formatuj produkcyjny Python przez `uv run ruff format src`, a zmieniane testy przez `uv run ruff format <ścieżki_zmienionych_testów>`. Przed oddaniem zmian uruchom `uv run ruff check src tests`, `uv run ruff format --check src` oraz kontrolę formatowania zmienionych testów. Nie rozszerzaj zadania o masowe formatowanie niezmienianych testów. Konfiguracja Ruff w `pyproject.toml` jest źródłem reguł formatowania i konwencji Google.
- Publiczne funkcje, metody i klasy w produkcyjnym Pythonie dokumentuj docstringami w stylu Google, po polsku. Zacznij od krótkiego opisu działania, następnie dodaj sekcje `Args:`, `Returns:`, `Yields:`, `Raises:` i `Attributes:` tylko tam, gdzie mają zastosowanie. Zachowuj tę konwencję również przy edycji istniejących docstringów.
- Opisuj rzeczywisty kontrakt: znaczenie argumentów i wyniku, jednostki, kształty tablic, wymagane kolumny i klucze, istotne założenia oraz wyjątki. Nie powtarzaj samych typów z sygnatury i nie dodawaj ogólnikowych opisów, które nie pomagają użyć interfejsu.
- Przy wzorach i mniej oczywistych algorytmach dodawaj krótkie komentarze wyjaśniające sens obliczeń, jednostki, ograniczenia i powód zastosowanej metody. Rozróżniaj założenia modelu, techniczne zabezpieczenia i wielkości wyznaczone z danych. Przykład: przy `max(step, min_travel_s - travel_s)` wyjaśnij, że `travel_s + step >= min_travel_s`, a minimum jest ograniczeniem czasu jazdy, nie opóźnienia.
- Komentarze mają wyjaśniać „dlaczego” lub nieoczywiste „jak”; nie opisuj instrukcja po instrukcji oczywistego kodu. Aktualizuj dokumentację razem ze zmianą zachowania, aby zgadzała się z implementacją.
- Używaj zwykłego znaku `-` zamiast półpauz i pauz w nowych komentarzach, docstringach i dokumentacji. Po zmianach przesuwających linie odśwież odnośniki do kodu w dokumentacji.
- Reguła docstringów Google dotyczy Pythona; w C# zachowuj konwencje projektu. Nie zmieniaj zachowania obliczeń przy samym formatowaniu lub uzupełnianiu dokumentacji.

## Formatowanie Markdown

Nie wolno stosować automatycznego łamania fizycznych linii w plikach Markdown (`.md`). Każdy akapit musi pozostawać w jednej fizycznej linii, niezależnie od jej długości. Nie należy dzielić zdań ani akapitów w celu zachowania limitu znaków w wierszu; zawijanie ma odbywać się wyłącznie wizualnie w edytorze (soft wrap). Reguła dotyczy zarówno tworzenia nowych plików, jak i modyfikowania istniejących. Należy zachować podziały linii wymagane przez składnię Markdown, w tym granice akapitów, nagłówki, elementy i zagnieżdżenia list, tabele, bloki kodu oraz jawne przełamania wiersza. Przy użyciu formattera wyłącz fizyczne zawijanie prozy.
