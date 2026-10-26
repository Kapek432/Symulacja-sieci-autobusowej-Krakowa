# Google docstrings i objaśnienia wzorów

**Cel:** Ujednolicić formatowanie produkcyjnego Pythona i dokumentację interfejsów oraz objaśnić mniej oczywiste obliczenia bez zmiany zachowania modelu.

**Zakres:** `src/krakbus/` i starszy eksporter `src/viz/export_unity.py` - Google-style docstringi po polsku dla publicznych funkcji, metod i klas oraz istniejących docstringów, z Args/Returns/Yields/Raises/Attributes tam, gdzie mają zastosowanie. Komentarze wyjaśniają jednostki, sens równań i ograniczenia w modelu, kalibracji, scenariuszach, walidacji i eksporcie. Ruff formatuje produkcyjny Python. C# zachowuje swój dotychczasowy format i semantykę; nie wprowadzamy do niego Pythonowych docstringów.

## Kroki

- [x] Zachować stan wyjściowy źródeł, tożsamości funkcji z odnośników konspektu i SHA chronionych assetów. Pracować na `feature/google-docstrings` w istniejącym checkoutcie, bez przenoszenia lokalnych zmian Unity.
- [x] Uzupełnić dokumentację w rozłącznych pakietach: sim/scenarios, calib, validation/observed/ingest oraz viz i moduły główne.
- [x] Ustawić konwencję Google dla Ruff, sprawdzić styl istniejących docstringów i sformatować produkcyjny Python. Nie zmieniać kodu obliczeń, sygnatur, typów ani wartości konfiguracji.
- [x] Porównać AST po usunięciu docstringów ze stanem wyjściowym, sprawdzić pokrycie publicznych interfejsów i odświeżyć numery linii w konspekcie na podstawie nazw funkcji.
- [x] Uruchomić pełny pytest i Ruff, sprawdzić wzory/komentarze, dopisać dziennik i checklistę. Commit/PR dopiero na osobne polecenie.

## Weryfikacja i ograniczenia

- Zmieniają się fizyczne SHA źródeł. Nie nadpisujemy historycznych snapshotów/cache ani ich fingerprintów; zachowanie obliczeń sprawdzamy niezależnie przez AST i testy.
- Nie zmieniać TEMAT.md, data/, lokalnego materiału/fontu Unity i nie usuwać cache.
- Markdown bez łamania akapitów, nowy tekst ze zwykłym znakiem -. Nie tworzyć komentarzy powtarzających oczywiste instrukcje ani zgadywanych gwarancji.
