# M5 #33 - pełny skan C4: rezerwa i siła zakłócenia

> **Wyniki historyczne DES - trwa przeliczenie.** Liczby z symulacji w tym raporcie powstały przed ujednoliceniem czekania na początku kursu i ponownym dopasowaniem. Nie są jeszcze oceną nowego modelu. Części oparte wyłącznie na GPS lub rozkładzie pozostają niezależne od tej poprawki. [Zakres i stan przeliczeń](PRZELICZENIE_STARTOW_DES.md).

## Zakres i znaczenie

[Protokół pełnego C4](../experiments/M5_33_PELNY_C4.md) rozwija kontrolowany C3 przy stałych źródłach i przyrostach tła. Osiem rzeczywistych rezerw m=0,25/0,5/0,75/1/1,25/1,5/1,75/2, amplitudy A=0/60/120/300/600 s, trzy dni 06/08/14.10.2026, dwa zakresy city/network27 i trzy odcinki kotwic 194/494/179. Pełne N=30/dzień daje 540 jednostek parowania i 21600 logicznych realizacji. Dni ważymy równo; baseline współdzielony nie jest dodatkową niezależną próbą.

Parametry rejestru pozostają historyczne, gamma=0, minimum jazdy 1 s, bez refitu i promocji modelu. Kontrola m=1 normalizuje przerwy jak C2, a wymuszenia i źródła zamrożono jak C3. To analiza pochłaniania w założonym modelu, nie ta sama przeszkoda drogowa stale 07:00-07:30 i nie ocena przewagi nowej oferty dla pasażerów. [Koszt przesunięć planu](M5_33_ROZKLAD_C2.md) nadal obowiązuje. [Diagnostyczny C3](M5_33_STALE_ZRODLA.md) i [szok infrastrukturalny C2](M5_33_C2_SMOKE.md) zachowują odrębne wyniki.

## Wynik i kontrole

Pełne N=30 ukończone: 540 jednostek i 21600 logicznych realizacji. Wszystkie 712800 wierszy metryk mają komplet 90 obserwacji dnia/replikacji na komórkę i miarę. Sprawdzono SHA 631 partycji wykonania oraz osobnej partycji analizy. Brak ujemnych jazd, nakładań kursów i naruszeń minimum obrotu; minimum jazdy 1 s, stałe źródła i dawka, nieujemny efekt, zerowy efekt poza grafem oraz stały mianownik kohorty. Wszystkie kontrole A=0 są zerowe.

Bramka obejmowała wszystkie 54 jednostki pierwszych trzech replikacji i 28512 wierszy metryk C3. Maksymalna różnica wynosi 5,82e-11 s. Wybrane trajektorie obejmują 619038 kompletnych zdarzeń; kontrola m=1 była dodatkowo porównana z C3. Wznowienie pozostawiło bez zmiany mtime 3628 plików partycji. 720 testów zaliczonych (89,14 s), Ruff i formatowanie produkcji oraz zmienionych testów bez uwag.

Run SHA-256: `46db5477cb5bc86d3a8fb25dcbd6a148c03804582c13353cddbdd5d2f7be769f`. Suma czasów obliczeń i przygotowania wyników jednostek przed zapisem wynosi 694,18 s, mediana 1,36 s; nie jest to całkowity czas wall-clock z wejściami, zapisem, bramką techniczną, bootstrapem i weryfikacją. Silnik macierzowy sprawdzono ze skalarnym C3 na postojach początkowych, uciętych poprzednikach, wszystkich amplitudach i ograniczeniu minimalnej jazdy.

## Co pokazuje pełna siatka

We wszystkich 24 krzywych zakres/źródło/A największy spadek średniego odsetka dotkniętych kursów przypada na m=0,25 -> 0,5. Jednoczesne pasma siedmiu sąsiednich różnic w obrębie każdej krzywej potwierdzają ujemną różnicę tego odcinka; nie są testem istnienia fizycznego punktu krytycznego. Dalej krzywe wygładzają się, a pełne empiryczne wygaszenie zależy od źródła i siły szoku. Nie zidentyfikowano jednego uniwersalnego progu.

Dla city przy A=300 s średnia liczba dotkniętych kursów i punktowe 95% CI Monte Carlo, z równymi wagami dni:

- Kotwica 194: m=0.25: 74.19 [67.48; 80.35], m=1: 9.14 [8.87; 9.49], m=2: 8.10 [7.98; 8.24].
- Kotwica 494: m=0.25: 54.82 [50.98; 59.31], m=1: 10.58 [10.36; 10.84], m=2: 10.00 [10.00; 10.00].
- Kotwica 179: m=0.25: 108.22 [104.88; 111.56], m=1: 14.54 [14.31; 14.77], m=2: 13.19 [13.12; 13.26].

Zmniejszenie do ćwierci rezerwy nasila propagację; podwojenie względem kontroli daje znacznie mniejszy dodatkowy spadek. Porównania punktowych CI nie zastępują CI kontrastu - sąsiednie sparowane różnice i ich pasma zapisano osobno. Podwojenie rezerwy ma przy tym około 3056-3058 dodatkowych godzin obiegów dziennie względem kontroli i wielogodzinne przesunięcia kursów. Nie jest to rekomendacja wdrożenia takiej oferty.

Granice empirycznego wygaszenia pośredniej propagacji >=30 s są takie same w city i network27. Poniżej A=60/120/300/600 s, w tej kolejności; >2 oznacza brak granicy w badanej siatce, a nie interpolowane oszacowanie:

- Kotwica 194: >2, >2, >2, >2.
- Kotwica 494: 1.5, 1.75, 2, >2.
- Kotwica 179: 1.75, 2, >2, >2.

Brak pełnego wygaszenia nie oznacza dużej kaskady: nawet jeden pośredni kurs w jednej z 90 realizacji uniemożliwia potwierdzenie granicy. Z kolei zero zdarzeń nie dowodzi zerowego prawdopodobieństwa. Punktowa górna granica 95% wynosi 9,50% dla bloku trzech dni; po korekcie o wybór spośród ośmiu m wynosi 15,56%. Nie są to granice ryzyka dla nowego dnia rzeczywistego ruchu.

Kontrola m=1 leży powyżej odcinka najszybszej zmiany 0,25-0,5, ale poniżej części empirycznych granic wygaszenia. Nie umieszczamy rzeczywistego ZTP po określonej stronie uniwersalnego progu: m=1 zachowuje wejściową rezerwę ponad minimum, lecz normalizuje 507 zbyt krótkich przerw według minimum modelu i przesuwa dalsze kursy. Model nie był ponownie kalibrowany po dodaniu minimum jazdy, a CI nie obejmują niepewności parametrów. Poprawność chronologii nie dowodzi trafności empirycznej nowego kontekstu.

## Pochodzenie i granice modelu

City obejmuje cały aktywny plan, lecz nie oznacza indywidualnej kalibracji wszystkich linii. Przykładowo 06.10 kohorta ma 8866 kursów: 3586 z lokalnymi parametrami, 4314 z group:regular i 966 z group:frequent; group:pooled nie wnosi kursów do tego okna. Dla odcinka 179 spośród 13 źródłowych kursów 12 korzysta z parametrów lokalnych, jeden z grupowych. Osobna tabela provenance zachowuje te informacje dla każdej jednostki i zakresu.

City i network27 różnią się nie tylko mianownikiem, ale także źródłami i ucięciem obiegów oraz bankiem brzegowym. Różnica procentów nie izoluje wpływu liczby linii. Gamma=0, brak interakcji ruchowych/popytu/pojemności i zachowane łańcuchy bloków ograniczają interpretację krytyczności. Wnioskiem jest warunkowa krzywa pochłaniania i brak uniwersalnego progu, nie prawo fazowe ruchu Krakowa.

Zakres obliczeniowy #33 jest ukończony w repo: pełna siatka, N=30, sparowane CI, zakres city/network27, granice z jawnym brakiem wyniku, kontrola chronologii i odtwarzalności. Historyczny wariant z algebraicznym m*L pozostaje wstrzymany i nie jest łączony z C4. Nie wykonano refitu ani promocji rejestru. Kod, testy i dokumentacja są przygotowane do przeglądu; zamknięcie issue #33 nastąpi po scaleniu powiązanego PR. Kolejne niezrealizowane analizy to #34 (kaskady) i #35 (zbijanie z gamma).

## Definicje i niepewność

Kurs dotknięty ma co najmniej jeden sparowany przyrost przyjazdu >=30 s względem własnego A=0, na zdarzeniach oryginalnego planu [07:00,23:00). Główny odsetek odnosi się do wszystkich kursów kohorty, nie tylko do obserwowanych lub osiągalnych. Progi 10/60 s są pomocnicze. Źródło jest odcinkiem wspólnym dla linii; nazwa kotwicy nie ogranicza szoku do tej linii.

Punktowe 95% CI Monte Carlo pochodzą z 1000 wspólnych bootstrapów całego sparowanego wektora 30 replikacji, obejmującego trzy dni i wszystkie komórki. Nie obejmują niepewności dopasowania parametrów ani innych dni. Sąsiednie różnice mają także jednoczesne pasmo 95% w obrębie siedmiu odcinków jednej krzywej. Przedział najszybszego spadku jest opisem badanej siatki, nie fizycznym punktem krytycznym.

Granica empirycznego wygaszenia to najmniejsze badane m, przy którym żaden pośredni kurs nie przekroczył 30 s we wszystkich 90 realizacjach oraz wszystkich większych badanych m. Brak granicy do m=2 jest prawostronnym ograniczeniem >2. Zero w próbie nie dowodzi zerowego ryzyka. Blok replikacji oznacza jakąkolwiek propagację w trzech dniach; przy zerze na 30 blokach punktowa jednostronna górna granica 95% wynosi około 9,5%, a po korekcie wyboru spośród ośmiu m jest większa. Granice te dotyczą założonego modelu, nie bezpieczeństwa eksploatacji.

## Odtworzenie

Finalny katalog: `data/processed/scenarios/m5-full-fixed-c4-v2`. Techniczny v1 był osobną bramką przed dodaniem finalnego kodu raportu; jego artefaktów nie łączymy z finalnym N=30. W v2 bramkę C3 wykonujemy ponownie z finalną tożsamością kodu. Wejścia obejmują źródłowe plany/modele/bank i protokoły, forcing przechowuje przyrosty i delta wszystkich 90 replikacji dnia, a każda z 540 jednostek ma metryki, chronologię, ekspozycję, pochodzenie modeli i timing. Pełne zdarzenia wybranej kontroli mają ten sam zakres co C3; pozostałe komórki są odtwarzalne z wymuszeń i planu.

```bash
uv run -m krakbus.scenarios.full_fixed_runner --design docs/experiments/M5_33_PROTOKOL.yaml --output data/processed/scenarios/m5-full-fixed-c4-v2
uv run -m krakbus.scenarios.full_fixed_report --output data/processed/scenarios/m5-full-fixed-c4-v2
# Wznowienie wyłącznie tej samej tożsamości:
uv run -m krakbus.scenarios.full_fixed_runner --design docs/experiments/M5_33_PROTOKOL.yaml --output data/processed/scenarios/m5-full-fixed-c4-v2 --resume
```

Implementacja: [fixed_grid.py](../../src/krakbus/scenarios/fixed_grid.py), [runner C4](../../src/krakbus/scenarios/full_fixed_runner.py), [raport C4](../../src/krakbus/scenarios/full_fixed_report.py). Dane pozostają poza Gitem; finalną kompletność, SHA i wynik wznowienia potwierdza verification.json, nie sam gate.json bramki.

Artefakty analizy: `reports/index.html`, dwa wykresy krzywych z CI i `reports/heatmaps.png`, `summary.csv`, `adjacent.csv`, `simultaneous-bands.csv`, `transitions.csv`, `checks.json` i `verification.json`. Partycja analysis-v1 zawiera także pochodzenie parametrów, ekspozycję, chronologię, timing i SHA kodu analizy. Wszystkie trzy wykresy obejrzano. Skrypt verify_full.py i logi zachowano w katalogu wyników.
