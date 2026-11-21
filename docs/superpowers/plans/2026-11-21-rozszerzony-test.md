# Rozszerzenie końcowego TEST o dane z 15-19 listopada

Dopisujemy pięć zakwalifikowanych dób do jednego TEST. Zwykły TEST liczy 10 dób (6 roboczych i 4 weekendowe). Osobna grupa nietypowa obejmuje 10-12 listopada. Dobę 20 listopada wykluczono z powodu końca raportów o 00:20:44 następnego dnia i luki 36 min w ciągu dnia. Lista pochodzi z kontroli jakości, bez użycia błędów modeli.

CALIB, SELECT, dopasowania indywidualne i wybór wariantu są zamrożone. Poprzedni katalog `data/processed/final-v1` zachowuje wcześniejsze wyniki i ich pochodzenie. Rozszerzone artefakty powstają w `data/processed/final-v1-extended-test`. Dawne daty zachowują przypisania GTFS z pierwotnej migawki. Nowe doby korzystają z archiwum GTFS uzupełnionego przez import. Można ponownie użyć zweryfikowanego wyniku tej samej doby, gdy nie zmieniają się jego dane, rozkład, model ani protokół. Podsumowania i przedziały między dniami przeliczamy dla nowej kohorty.

## Wyniki do przeliczenia

- [x] Główne porównanie sześciu modeli: średnia prognoza, RMSE, MAE, pokrycie, rodzaje dób, korytarz i rankingi linii. Wyniki poszczególnych realizacji wchodzą też do oddzielnej analizy rozkładów poniżej.
- [x] Audyt chronologii: nowe pary GPS, zestaw według kohort, przykłady ze źródeł i przecięcie ze wsparciem zamrożonej kalibracji.
- [x] Propagacja między kursami: przerwy, wyłączenie linii 704, maski chronologii i losowanie całych dób.
- [x] Porównanie transferu parametrów sześciu linii: nowe prognozy z istniejącej migawki i tego samego banku CALIB, 30 replikacji, rozkład i lokalny DES.
- [ ] Rozkłady GPS i realizacji, rozkłady średniej prognozy, ogony oraz pokrycie.
- [ ] Wspólne odcinki: te same pary i profile CALIB, korelacje i kowariancje, pokrycie, sparowane różnice i kontrola stałego składu.
- [ ] Szczegółowa ocena: linie, kierunki, godziny i części kursu, maski z audytu, liczebności, rankingi i przedziały.
- [x] Audyt rozkładów dla nowych dób: potwierdzona ekspozycja wszystkich lokalizacji zakłóceń, aktywne kursy 301 i trzy linie rezerwy na wskazanym terminalu.
- [ ] Sześć lokalizacji i trzy dawki zakłócenia, odtwarzane wskaźniki rankingów, zapas linii 301, rezerwa i oferta do Areny. Uwzględnij wyłącznie doby spełniające warunki danego scenariusza. Opisz nieobecne linie lub relacje na podstawie protokołu. Wyniki scenariuszy agreguj na zwykłych dobach.
- [ ] Tabele, wykresy, wyniki Markdown, rozdziały i streszczenie LaTeX oraz konspekt spotkania. Zaktualizuj indeksy, instrukcję publikacji i kontrolę SHA. Skompiluj i obejrzyj PDF. Wyniki zbiorcze mają opisywać jeden rozszerzony TEST; porównanie wersji pozostaje tylko w dokumentacji pochodzenia.

## Analizy o ustalonym zakresie

Powtórzenia Monte Carlo i diagnostyka optymalizacji korzystają z CALIB. Październikowe studium podróży do Areny nadal korzysta z osobnego rozkładu i tych samych punktów dojścia. Sceny Unity i audyt liczników pozostają ilustracją 9 listopada, seeda 60101. Ich dane i odnośniki sprawdzamy według identyfikatora tego przebiegu. Wszystkie te elementy trzeba przejrzeć w redakcji pod kątem ewentualnych odwołań do ogólnego zakresu TEST.

## Odtworzenie i kontrola

Katalog wejściowy `data/processed/test-extension-2026-11-21` zawiera `qualification.csv`, `candidate-test-split.yaml`, ustawienia i odtworzone obserwacje. Surowy import znajduje się w `data/raw_A/imports/2026-11-15-20`.

```bash
uv run python tools/calibration/run_extended_test.py \
  --intake data/processed/test-extension-2026-11-21 \
  --target data/processed/final-v1-extended-test
```

Każdy wynik musi mieć pełny zestaw partycji i zgodność z aktualnym manifestem przed publikacją. Uruchomienia i logi pozostają lokalne. Publikator `tools/reports/publish_extended_test.py` zapisuje tabele, wykresy i raporty do osobnego katalogu, z którego dopiero aktualizujemy sprawozdanie i indeks wydania.
