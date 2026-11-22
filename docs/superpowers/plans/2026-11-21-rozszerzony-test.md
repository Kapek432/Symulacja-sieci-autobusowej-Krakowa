# Rozszerzenie końcowego TEST o dane z 15-19 listopada

Dopisujemy pięć zakwalifikowanych dób do jednego TEST. Zwykły TEST liczy 10 dób (6 roboczych i 4 weekendowe). Osobna grupa nietypowa obejmuje 10-12 listopada. Dobę 20 listopada wykluczono z powodu końca raportów o 00:20:44 następnego dnia i luki 36 min w ciągu dnia. Lista pochodzi z kontroli jakości, bez użycia błędów modeli.

CALIB, SELECT, dopasowania indywidualne i wybór wariantu są zamrożone. Poprzedni katalog `data/processed/final-v1` zachowuje wcześniejsze wyniki i ich pochodzenie. Rozszerzone artefakty powstają w `data/processed/final-v1-extended-test`. Dawne daty zachowują przypisania GTFS z pierwotnej migawki. Nowe doby korzystają z archiwum GTFS uzupełnionego przez import. Można ponownie użyć zweryfikowanego wyniku tej samej doby, gdy nie zmieniają się jego dane, rozkład, model ani protokół. Podsumowania i przedziały między dniami przeliczamy dla nowej kohorty.

## Wyniki do przeliczenia

- [x] Główne porównanie sześciu modeli: średnia prognoza, RMSE, MAE, pokrycie, rodzaje dób, korytarz i rankingi linii. Wyniki poszczególnych realizacji wchodzą też do oddzielnej analizy rozkładów poniżej.
- [x] Audyt chronologii: nowe pary GPS, zestaw według kohort, przykłady ze źródeł i przecięcie ze wsparciem zamrożonej kalibracji.
- [x] Propagacja między kursami: przerwy, wyłączenie linii 704, maski chronologii i losowanie całych dób.
- [x] Porównanie transferu parametrów sześciu linii: nowe prognozy z istniejącej migawki i tego samego banku CALIB, 30 replikacji, rozkład i lokalny DES.
- [x] Rozkłady GPS i realizacji, rozkłady średniej prognozy, ogony oraz pokrycie.
- [x] Wspólne odcinki: te same pary i profile CALIB, korelacje i kowariancje, pokrycie, sparowane różnice i kontrola stałego składu.
- [x] Szczegółowa ocena: linie, kierunki, godziny i części kursu, maski z audytu, liczebności, rankingi i przedziały.
- [x] Audyt rozkładów dla nowych dób: potwierdzona ekspozycja wszystkich lokalizacji zakłóceń, aktywne kursy 301 i trzy linie rezerwy na wskazanym terminalu.
- [x] Zapas linii 301 i autobus rezerwowy: 10 zwykłych dób TEST, po 30 powtórzeń na dobę. Opublikowano tabele w katalogu przeglądu.
- [x] Sześć lokalizacji, trzy dawki zakłócenia i wskaźniki rankingów: 5400 porównań interwencji z kontrolą. Predyktory rozkładowe zapisano w osobnej migawce.
- [x] Bezpośrednia oferta do Areny: 130 przebiegów technicznych i 3900 przebiegów pełnej serii dla dziesięciu zwykłych dób. Różnica trajektorii istniejących kursów wyniosła 0 s.
- [x] Zaktualizowano tabele, wykresy, wyniki Markdown, rozdziały i streszczenie LaTeX, materiał na spotkanie i instrukcję odtwarzania. Skontrolowano daty oraz liczebności analiz, odświeżono indeks publikacji i sprawdzono PDF.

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

Po przygotowaniu głównego TEST dalsze polecenia uruchamiamy z `--root data/processed/final-v1-extended-test`. W katalogu rozszerzenia narzędzia przestrzenne korzystają z bazowych migawek `local-training`, `training`, `spatial-loo`, `spatial-parts` i `spatial-predictions`. Lokalne dowiązania prowadzą do odpowiednich katalogów w `data/processed/final-v1`.

- Obserwacje i transfer: `audit_final_chronology.py`, `run_final_propagation.py` i `score_final_spatial.py` w `tools/calibration`.
- Diagnostyka modeli: `run_final_distributions.py`, `run_final_shared.py` i `run_final_detailed.py` w `tools/calibration`. Szczegółowa ocena wymaga ukończonego audytu chronologii.
- Scenariusze: `audit_final_scenarios.py`, `run_final_disruptions.py`, `run_final_buffer_301.py`, `run_final_reserve_bus.py` w `tools/calibration`. Predyktory rozkładowe zapisuje `tools/reports/final_disruption_rankings.py --plan-only`.
- Arena: `prepare_final_arena.py` oraz `run_final_arena.py --mode smoke` w `tools/calibration`, potem `run_final_arena.py --mode full --smoke-reference data/processed/final-v1-extended-test/scenario-arena-smoke` z tym samym parametrem `--root`.
