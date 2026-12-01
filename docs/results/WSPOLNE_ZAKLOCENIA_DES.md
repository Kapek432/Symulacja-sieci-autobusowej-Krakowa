# Wspólne zakłócenia na odcinkach w DES

> **Aktualizacja 11.11.2026.** Porównanie przeliczono z nowymi parametrami i czekaniem do rozkładowego początku każdego kursu. Zachowano odłożone doby, próby GPS, graf par i treningowe mediany odniesienia.

Sprawdziliśmy, czy wspólny składnik zakłócenia czasu jazdy pomaga odtworzyć współzmienność opóźnień autobusów różnych linii na wspólnych odcinkach. Osobno zmierzyliśmy dokładność pojedynczych przyjazdów w całej sieci.

## Porównanie

Wykorzystaliśmy pięć odłożonych dni roboczych: 28-30 października oraz 3 i 4 listopada 2026 r. Zastosowaliśmy wariant chronologiczny scheduled-start-v2 i nowy rejestr 148 indywidualnych dopasowań. Wykonaliśmy po 10 sparowanych replikacji na dobę. W obu przebiegach zachowaliśmy ten sam rozkład, obiegi, parametry i losowania. W wariancie uproszczonym wyzerowaliśmy składnik wspólny dla odcinka i okna modelu. Pary linii i mediany odniesienia pochodzą z wcześniejszej walidacji. [Protokół dób i skrót grafu par](../../configs/experiments/city-20261107/city-evaluation.json)

Dla obserwowanych przejazdów po odcinku odejmowaliśmy opóźnienie odjazdu od opóźnienia przyjazdu na następny przystanek. Następnie odejmowaliśmy medianę przyrostu z danych kalibracyjnych, ustaloną dla linii, skierowanego odcinka i godziny. Jeśli taka mediana była niedostępna, używaliśmy mediany wszystkich centrów kalibracyjnych. Dla każdej linii uśrednialiśmy reszty w obrębie odcinka i dwugodzinnego okna rozkładowego. Korelację Pearsona liczyliśmy dla każdej pary linii i doby, łącząc komórki odcinek-okno, w których występowały obie linie. Wymagaliśmy co najmniej 10 takich komórek. Każdy przebieg DES ocenialiśmy na tych samych kluczach odcinków co GPS.

Dla każdego powtórzenia liczyliśmy bezwzględną różnicę między korelacją DES a GPS. Wynik uśrednialiśmy z równą wagą dla każdej kwalifikującej się pary linii w danej dobie. MAE czasów przyjazdu w całej sieci uśrednialiśmy z wagami według liczby obserwacji. Obie różnice między wariantami opisaliśmy 95-procentowymi przedziałami bootstrapowymi ze wspólnego losowania indeksów replikacji (5000 prób, ziarno 37). Przedziały opisują zmienność między replikacjami dla tych samych dób i par.

## Wyniki

![Korelacje dla poszczególnych par linii i dni w GPS oraz w obu wariantach DES](../figures/network-experiments/scheduled-refit-shared.png)

Próg liczebności spełniło 19 zestawień pary linii i doby, łącznie 1232 komórki odcinek-okno zliczone w obrębie par i dób. W próbie znalazły się cztery pary: 102/126, 102/134, 102/192 i 102/194. Dla 102/126 4 listopada było tylko osiem komórek, więc ta obserwacja nie weszła do oceny korelacji.

- **Korelacja na wspólnych odcinkach.** Średni bezwzględny błąd względem GPS wyniósł 0,516 dla pełnego DES i 0,418 po wyzerowaniu wspólnego składnika. Różnica wyniosła 0,097 (95% przedział bootstrapowy 0,085-0,108). Wariant uproszczony miał mniejszy błąd w 16 z 19 zestawień.
- **Różnice między parami.** Wariant bez wspólnych zakłóceń miał niższy średni błąd dla każdej z czterech par. Dla 102/192 było to 0,464 wobec 0,520 w pełnym DES; kierunek wcześniejszego wniosku o tej parze zmienił się po dopasowaniu.
- **Czasy przyjazdu.** Dla 704 844 obserwacji MAE wyniósł 312,3 s dla pełnego DES i 298,7 s po wyłączeniu składnika. Różnica wyniosła 13,7 s (95% przedział bootstrapowy 13,1-14,3 s). Te przedziały opisują losowość przebiegów przy ustalonych dobach. W [porównaniu z rozkładem](POROWNANIE_MODELI_CALEJ_SIECI.md) osobno losujemy całe doby, aby pokazać także zmienność między dniami.

Wszystkie kwalifikujące się pary obejmują linię 102. Wartości dotyczą wybranego rejestru i korelacji zebranych po wspólnych odcinkach w obrębie doby. Korelacja może odzwierciedlać także powtarzalne różnice między odcinkami. Dlatego porównanie ocenia trafność obecnego składnika w tej próbie. Ocena poszczególnych odcinków wymagałaby osobnych estymat z odpowiednią liczbą okien. [Agregaty, liczebności i wyniki każdej pary](../benchmarks/scheduled-refit-shared.json)

## Odtworzenie

```bash
uv run python tools/network_experiments/evaluate_scheduled_shared.py
uv run python tools/reports/render_shared_ablation.py \
  --protocol data/processed/scheduled-start-refit-v1/evaluation-spec/city-evaluation.json \
  --results data/processed/scheduled-start-refit-v1/shared-ablation-v2 \
  --summary docs/benchmarks/scheduled-refit-shared.json \
  --figure docs/figures/network-experiments/scheduled-refit-shared.png
```
