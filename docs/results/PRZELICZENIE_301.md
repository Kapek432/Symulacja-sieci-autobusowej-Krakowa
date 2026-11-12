# Linia 301 po ponownym dopasowaniu DES

Po korekcie początkowych odjazdów ponowiliśmy analizę 301 na 20 i 27 października oraz 6 listopada 2026 r. Nowy rejestr korzysta wyłącznie z pięciu dni treningowych. Próba oceny obejmuje te same 229 poprawnych odjazdów z pierwszego przystanku i 6197 przyjazdów co poprzednia diagnoza startów. Każdy z czterech wariantów oceniliśmy na 30 wspólnych ziarnach w każdej dobie, łącznie 360 przebiegów. [Agregaty i wyniki według ziaren](../benchmarks/scheduled-refit-301.json).

## Dokładność i skrajny przebieg

Nowy DES miał średni błąd bezwzględny początkowego odjazdu 898,8 s i przyjazdu 1190,5 s. Są to średnie po replikacjach, z równymi wagami trzech dób. We wszystkich przebiegach początkowe odjazdy odbywały się najwcześniej o godzinie rozkładowej.

Duży średni błąd wiąże się ze skrajnym losowaniem dla ziarna 21. W dobie 6 listopada szum indywidualny jednego odcinka 301 wyniósł 148 764,3 s, czyli ponad 41 godzin. Pochodził z dopasowanego rozkładu t-Studenta o 2,122 stopnia swobody i skali 37,79 s. Skala rozkładu nie jest jego odchyleniem standardowym. Rozkład ma ciężki, nieograniczony ogon, więc dopuszcza bardzo duże wartości. To źródło ekstremalnego opóźnienia, a nie sama reguła czekania. [Dane diagnostyczne i tożsamość źródeł](../benchmarks/scheduled-refit-301-tail.json).

W każdej z trzech dób ziarno 21 dało średni błąd przyjazdu ponad 20 tys. sekund. Mediana błędu pojedynczej replikacji doby wyniosła 517,2 s, a 90. percentyl tych błędów 624,6 s. To rozkład błędów przebiegów, a nie percentyle opóźnień autobusów. Średnie obejmują wszystkie ustalone ziarna, również skrajny przebieg.

Wynik pokazuje wrażliwość nowego dopasowania na ogon rozkładu i wybór losowań. Porównanie całej sieci na pięciu odłożonych dniach korzystało z innego, wcześniej ustalonego zestawu dziesięciu ziaren. Jego wyniki pozostają poprawne dla tej próby, ale nie wystarczają do oceny stabilności względem losowań. Przed uznaniem kalibracji za końcową potrzebna jest osobna kontrola stabilności parametrów i skrajnych przebiegów. W tej analizie zachowaliśmy dopasowane parametry i pełny zestaw losowań.

## Wydłużenie przerw w oryginalnych obiegach

Po tej diagnozie wykonaliśmy [osobny pilotaż lżejszego ogona](PILOT_OGONA_301.md). Obejmuje ponowne dopasowanie 301 i 1000 dodatkowych powtórzeń, z poprawą stabilności i MAE, ale gorszą wartością treningowej funkcji celu. Parametry pilotażu nie zastępują rejestru użytego w poniższych interwencjach.

Zachowaliśmy przypisanie pojazdów i następstwo kursów. Dla kursów 301 rozpoczynających się w ustalonym oknie dodaliśmy 2, 5 lub 8 min przerwy przed kursem, a wynikające z tego przesunięcie przenosiliśmy na dalszy plan pojazdu. To zmiana oferty rozkładowej: autobus dostaje więcej czasu przed odjazdem, ale rusza później. Bezpośrednie porównanie dotyczy skutków w modelu, przy tych samych losowaniach. Dla zmienionych rozkładów nie przedstawiamy błędu względem GPS jako oceny dokładności prognozy.

| Wariant | Średnie dodatnie opóźnienie wobec pierwotnego planu [s] | Wobec zmienionego planu [s] | Średnie przesunięcie przyjazdu względem kontroli [s] |
| --- | ---: | ---: | ---: |
| Bez zmiany przerw | 964,4 | 964,4 | 0,0 |
| Przerwa +2 min | 1054,7 | 958,9 | +98,7 |
| Przerwa +5 min | 1203,5 | 953,3 | +249,5 |
| Przerwa +8 min | 1356,6 | 950,1 | +403,0 |

Dłuższe przerwy lekko zmniejszyły opóźnienie liczone względem przesuniętego planu, ale przyjazdy względem niezmienionej oferty następowały później. Sam spadek opóźnienia wobec nowego rozkładu nie oznacza zatem szybszej podróży. Skrajny przebieg występuje we wszystkich sparowanych wariantach, co dodatkowo ogranicza praktyczną interpretację średnich. Liczba bloków pozostała taka sama. Średni planowy czas zajęcia pojazdów całej sieci wzrósł odpowiednio o 0,8, 2,0 i 3,2 godziny na dobę. To rozpiętość od pierwszego do ostatniego kursu bloku, bez modelu pracy kierowcy.

## Odtworzenie

```bash
uv run python tools/m6/evaluate_scheduled_301.py
uv run python tools/reports/summarize_scheduled_301.py
uv run python tools/m6/diagnose_scheduled_301_tail.py
```

Wyniki są w `data/processed/scheduled-start-refit-v1/reserve-301-v2`, a nieudane uruchomienie sprzed pierwszej partycji zachowano osobno jako `reserve-301-v1-incomplete`. Naprawiono w nim techniczną próbę modyfikacji tablicy NumPy tylko do odczytu; ukończone wyniki powstały po poprawce. [Wcześniejsza diagnoza startów](STARTY_301.md) pozostaje historią poprzednich parametrów. W nowym przeliczeniu uwzględniono wyłącznie przerwy, zgodnie z decyzją o pominięciu arbitralnego skracania jazdy o 10% lub 20%.
