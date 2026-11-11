# Wspólne zakłócenia na odcinkach w DES

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

Sprawdziliśmy, czy wspólny składnik zakłócenia czasu jazdy pomaga odtworzyć współzmienność opóźnień autobusów różnych linii na wspólnych odcinkach. Osobno zmierzyliśmy dokładność pojedynczych przyjazdów w całej sieci.

## Porównanie

Wykorzystaliśmy pięć odłożonych dni roboczych: 28-30 października oraz 3 i 4 listopada 2026 r. Zastosowaliśmy ten sam wariant chronologiczny i rozszerzony rejestr parametrów co w eksperymencie zakłóceń. Wykonaliśmy po 10 sparowanych replikacji na dobę. W obu przebiegach zachowaliśmy ten sam rozkład, obiegi, parametry i losowania. W wariancie uproszczonym wyzerowaliśmy składnik wspólny dla odcinka i okna modelu. Pary linii i mediany odniesienia pochodzą z wcześniejszej walidacji. [Protokół dób i skrót grafu par](../../configs/experiments/m6_20261107/city-evaluation.json)

Dla obserwowanych przejazdów po odcinku odejmowaliśmy opóźnienie odjazdu od opóźnienia przyjazdu na następny przystanek. Następnie odejmowaliśmy medianę przyrostu z danych kalibracyjnych, ustaloną dla linii, skierowanego odcinka i godziny. Jeśli taka mediana była niedostępna, używaliśmy mediany wszystkich centrów kalibracyjnych. Dla każdej linii uśrednialiśmy reszty w obrębie odcinka i dwugodzinnego okna rozkładowego. Korelację Pearsona liczyliśmy dla każdej pary linii i doby, łącząc komórki odcinek-okno, w których występowały obie linie. Wymagaliśmy co najmniej 10 takich komórek. Każdy przebieg DES ocenialiśmy na tych samych kluczach odcinków co GPS.

Dla każdego powtórzenia liczyliśmy bezwzględną różnicę między korelacją DES a GPS. Wynik uśrednialiśmy z równą wagą dla każdej kwalifikującej się pary linii w danej dobie. MAE czasów przyjazdu w całej sieci uśrednialiśmy z wagami według liczby obserwacji. Obie różnice między wariantami opisaliśmy 95-procentowymi przedziałami bootstrapowymi ze wspólnego losowania indeksów replikacji (5000 prób, ziarno 37). Przedziały opisują zmienność między replikacjami dla tych samych dób i par.

## Wyniki

![Korelacje dla poszczególnych par linii i dni w GPS oraz w obu wariantach DES](../figures/m6/shared-ablation.png)

Próg liczebności spełniło 19 zestawień pary linii i doby, łącznie 1232 komórki odcinek-okno zliczone w obrębie par i dób. W próbie znalazły się cztery pary: 102/126, 102/134, 102/192 i 102/194. Dla 102/126 4 listopada było tylko osiem komórek, więc ta obserwacja nie weszła do oceny korelacji.

- **Korelacja na wspólnych odcinkach.** Średni bezwzględny błąd względem GPS wyniósł 0,544 dla pełnego DES i 0,474 po wyzerowaniu wspólnego składnika. Różnica wyniosła 0,070 (95% przedział bootstrapowy 0,058-0,083). Wariant uproszczony miał mniejszy błąd w 13 z 19 zestawień.
- **Różnice między parami.** Dla pary 102/192 pełny DES był bliżej GPS we wszystkich pięciu dobach. Średni błąd wyniósł 0,596 wobec 0,623 po wyłączeniu składnika. W trzech pozostałych parach wariant uproszczony miał mniejszy średni błąd.
- **Czasy przyjazdu.** Dla 704 844 obserwacji przyjazdu średni błąd bezwzględny wyniósł 320,8 s dla pełnego DES i 308,7 s dla wariantu uproszczonego. Różnica wyniosła 12,1 s (95% przedział bootstrapowy 11,2-13,1 s). W każdej z pięciu dób wariant uproszczony miał niższy średni MAE.

Wszystkie kwalifikujące się pary obejmują linię 102. Wartości dotyczą wybranego rejestru i korelacji zebranych po wspólnych odcinkach w obrębie doby. Korelacja może odzwierciedlać także powtarzalne różnice między odcinkami. Dlatego porównanie ocenia trafność obecnego składnika w tej próbie. Ocena poszczególnych odcinków wymagałaby osobnych estymat z odpowiednią liczbą okien. [Agregaty, liczebności i wyniki każdej pary](../benchmarks/shared-ablation.json)

## Odtworzenie

```sh
uv run python tools/m6/evaluate_shared_ablation.py \
  --static data/raw_A/static \
  --m6 data/processed/m6-20261107-v1 \
  --graph data/processed/validation/m4-city-reviewed-v1/partitions/block-graph \
  --out data/processed/m6-20261107-v1/shared-ablation-v2

uv run python tools/reports/render_shared_ablation.py \
  --protocol configs/experiments/m6_20261107/city-evaluation.json \
  --results data/processed/m6-20261107-v1/shared-ablation-v2 \
  --summary docs/benchmarks/shared-ablation.json \
  --figure docs/figures/m6/shared-ablation.png
```
